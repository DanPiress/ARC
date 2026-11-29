// The scroll journey as one H.264 video, decoded with WebCodecs (design/arc-v4/encode_journey_video.py).
//
// Decoding a WEBP frame takes about 34 ms for a 1920 px frame; a frame of the video decodes in a few
// milliseconds, so the frames ahead of the scroll are ready before they are needed and nothing is skipped or
// blended over. The video has no B-frames and a key frame every 8 frames: any frame is reached by decoding at most
// 8, and a whole group of 8 is decoded at once, which serves scrolling in either direction; each frame is handed
// over as soon as it is ready. At about 175-200 frames a second that keeps up with fast wheel and trackpad
// scrolling; only a flick through the whole journey in well under a second outruns it, and the picture then shows
// the nearest decoded frame for a moment, as the image frames did sooner.
//
// Decoding and cropping run in a worker (journeyVideo.worker.ts). On the page's main thread they competed with
// drawing: on a high refresh rate screen the page draws up to 300 times a second, and in testing a busy main thread
// cut decoding from about 190 to about 100 frames a second, so the picture fell behind fast scrolling. In the
// worker it held 175-180 frames a second however busy the page was.
//
// Software decoding is asked for first: in Chrome on Windows the hardware decoder runs on the same thread that
// draws the page, and in testing its bursts held up drawing (slow animation frames while scrolling). Where only a
// hardware decoder is offered, it is used.
//
// The index (journey/<set>.json) lists each frame's byte range in the MP4, so no demuxer is needed. The file
// streams in once; frames become decodable as their bytes arrive (the frames are stored in order).

import type { Crop } from './crop';

export interface JourneyVideoIndex {
  codec: string;
  width: number;
  height: number;
  /** avcC box contents, base64. */
  description: string;
  /** [byte offset, byte size, 1 if key frame], one per frame in order. */
  samples: [number, number, number][];
}

type Accel = 'prefer-software' | 'no-preference';

function config(idx: JourneyVideoIndex, accel: Accel): VideoDecoderConfig {
  return {
    codec: idx.codec,
    codedWidth: idx.width,
    codedHeight: idx.height,
    description: Uint8Array.from(atob(idx.description), (c) => c.charCodeAt(0)),
    // Not optimised for latency: in Chrome that setting turns off the software decoder's multi-frame threading,
    // which halved throughput in testing (about 100 instead of about 200 frames a second at 1920 px, including the
    // crop). Whole groups are decoded and flushed at once, so the few frames of extra decoder delay never show:
    // the first frame of a group still arrived in about 10 ms either way.
    optimizeForLatency: false,
    hardwareAcceleration: accel,
  };
}

export interface OpenedJourneyVideo {
  idx: JourneyVideoIndex;
  accel: Accel;
}

/** Loads the index and checks this browser can decode it; resolves null when the video cannot be used. */
export async function openJourneyVideo(indexUrl: string): Promise<OpenedJourneyVideo | null> {
  if (typeof VideoDecoder !== 'function' || typeof EncodedVideoChunk !== 'function' || typeof Worker !== 'function') {
    return null;
  }
  try {
    const r = await fetch(indexUrl, { priority: 'high' } as RequestInit);
    if (!r.ok) return null;
    const idx = (await r.json()) as JourneyVideoIndex;
    if (!idx.samples?.length || !idx.samples[0][2]) return null;
    for (const accel of ['prefer-software', 'no-preference'] as const) {
      if ((await VideoDecoder.isConfigSupported(config(idx, accel))).supported) return { idx, accel };
    }
    return null;
  } catch {
    return null;
  }
}

type Out =
  | { type: 'bytes'; received: number }
  | { type: 'frame'; i: number; bitmap: ImageBitmap }
  | { type: 'done'; g: number }
  | { type: 'fail' };

export class JourneyVideo {
  readonly frames: number;
  private idx: JourneyVideoIndex;
  private worker: Worker | null = null;
  private received = 0;
  private group = -1; // first frame of the group being decoded, -1 when free
  private got: ((index: number, bitmap: ImageBitmap) => void) | null = null;
  private finish: (() => void) | null = null;
  private closed = false;
  private failed = false;

  constructor(
    opened: OpenedJourneyVideo,
    url: string,
    private onBytes: () => void,
    private onFail: () => void,
  ) {
    this.idx = opened.idx;
    this.frames = this.idx.samples.length;
    try {
      this.worker = new Worker(new URL('./journeyVideo.worker.ts', import.meta.url), { type: 'module' });
    } catch {
      // Reported after the caller has its reference, so its failure handler sees this instance.
      setTimeout(() => this.fail(), 0);
      return;
    }
    this.worker.onmessage = (e: MessageEvent<Out>) => this.receive(e.data);
    this.worker.onerror = () => this.fail();
    this.worker.postMessage({
      type: 'init',
      url: new URL(url, location.href).href,
      cfg: config(this.idx, opened.accel),
      samples: this.idx.samples,
    });
  }

  /** First frame of the group holding frame k. */
  gopStart(k: number) {
    let g = Math.max(0, Math.min(this.frames - 1, k));
    while (g > 0 && !this.idx.samples[g][2]) g--;
    return g;
  }

  /** Last frame + 1 of the group starting at g. */
  private gopEnd(g: number) {
    let e = g + 1;
    while (e < this.frames && !this.idx.samples[e][2]) e++;
    return e;
  }

  /** The group holding frame k has fully arrived. */
  available(k: number) {
    const [o, s] = this.idx.samples[this.gopEnd(this.gopStart(k)) - 1];
    return o + s <= this.received;
  }

  /** The group holding frame k is being decoded. */
  decoding(k: number) {
    return this.group === this.gopStart(k);
  }

  /** The decoder is free. */
  get idle() {
    return !this.closed && !this.failed && this.group < 0;
  }

  /**
   * Decodes the whole group holding frame k, in order, and hands each frame that want() asks for to got, cropped,
   * as soon as it is ready (got owns the bitmap). Resolves once the group is done. Call only while idle.
   */
  decodeGroup(k: number, want: (index: number) => boolean, crop: Crop, got: (index: number, bitmap: ImageBitmap) => void) {
    if (!this.idle || !this.worker || !this.available(k)) return Promise.resolve();
    const g = this.gopStart(k);
    const e = this.gopEnd(g);
    const list: number[] = [];
    for (let i = g; i < e; i++) if (want(i)) list.push(i);
    this.group = g;
    this.got = got;
    return new Promise<void>((resolve) => {
      this.finish = resolve;
      this.worker!.postMessage({ type: 'decode', g, e, want: list, crop });
    });
  }

  close() {
    this.closed = true;
    this.worker?.terminate();
    this.worker = null;
    this.release();
  }

  private receive(m: Out) {
    if (this.closed) {
      if (m.type === 'frame') m.bitmap.close();
      return;
    }
    if (m.type === 'bytes') {
      this.received = m.received;
      this.onBytes();
    } else if (m.type === 'frame') {
      if (this.got) this.got(m.i, m.bitmap);
      else m.bitmap.close();
    } else if (m.type === 'done') {
      this.release();
    } else {
      this.fail();
    }
  }

  /** Frees the decoder slot and settles the pending decodeGroup. */
  private release() {
    this.group = -1;
    this.got = null;
    const finish = this.finish;
    this.finish = null;
    finish?.();
  }

  private fail() {
    if (this.failed || this.closed) return;
    this.failed = true;
    this.close();
    this.onFail();
  }
}
