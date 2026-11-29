/// <reference lib="webworker" />
// Decodes the journey video off the page's main thread (see journeyVideo.ts). The page asks for one group of
// frames at a time; each wanted frame is cropped to an ImageBitmap here and handed over as soon as it is ready.
//
// Messages in:  init {url, cfg, samples}, decode {g, e, want, crop}
// Messages out: bytes {received}, frame {i, bitmap}, done {g}, fail {}

import { cropBitmap, type Crop } from './crop';

type Sample = [number, number, number];
type In =
  | { type: 'init'; url: string; cfg: VideoDecoderConfig; samples: Sample[] }
  | { type: 'decode'; g: number; e: number; want: number[]; crop: Crop };

const scope = self as unknown as DedicatedWorkerGlobalScope;
let samples: Sample[] = [];
let cfg: VideoDecoderConfig;
let bytes = new Uint8Array(0);
let received = 0;
let decoder: VideoDecoder | null = null;
let want = new Set<number>();
let crop: Crop;
let crops: Promise<void>[] = [];
let failed = false;

function fail() {
  if (failed) return;
  failed = true;
  if (decoder && decoder.state !== 'closed') decoder.close();
  scope.postMessage({ type: 'fail' });
}

function onFrame(frame: VideoFrame) {
  const i = Math.round(frame.timestamp / 1000);
  if (!want.has(i)) return frame.close();
  crops.push(
    cropBitmap(frame, crop)
      .then((bitmap) => scope.postMessage({ type: 'frame', i, bitmap }, [bitmap]))
      .catch(fail)
      .finally(() => frame.close()),
  );
}

function ensureDecoder() {
  if (decoder && decoder.state === 'configured') return decoder;
  decoder = new VideoDecoder({ output: onFrame, error: fail });
  decoder.configure(cfg);
  return decoder;
}

async function decode(g: number, e: number) {
  const dec = ensureDecoder();
  crops = [];
  for (let i = g; i < e; i++) {
    const [o, s] = samples[i];
    dec.decode(new EncodedVideoChunk({ type: i === g ? 'key' : 'delta', timestamp: i * 1000, data: bytes.subarray(o, o + s) }));
  }
  await dec.flush();
  await Promise.all(crops);
  if (!failed) scope.postMessage({ type: 'done', g });
}

async function stream(url: string) {
  const r = await fetch(url);
  if (!r.ok || !r.body) throw new Error('fetch');
  const reader = r.body.getReader();
  let last = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    const room = Math.min(value.length, bytes.length - received);
    bytes.set(value.subarray(0, room), received);
    received += room;
    if (received === bytes.length) {
      // Everything after the last frame is the MP4's own index, which is not needed.
      void reader.cancel();
      break;
    }
    // Tell the page whenever another group may have arrived, not on every network chunk.
    if (received - last > 150_000) {
      last = received;
      scope.postMessage({ type: 'bytes', received });
    }
  }
  if (received < bytes.length) throw new Error('short');
  scope.postMessage({ type: 'bytes', received });
}

scope.onmessage = (ev: MessageEvent<In>) => {
  const m = ev.data;
  if (failed) return;
  if (m.type === 'init') {
    samples = m.samples;
    cfg = m.cfg;
    const [o, s] = samples[samples.length - 1];
    bytes = new Uint8Array(o + s);
    if (typeof VideoDecoder !== 'function') return fail();
    void stream(m.url).catch(fail);
  } else {
    want = new Set(m.want);
    crop = m.crop;
    void decode(m.g, m.e).catch(fail);
  }
};
