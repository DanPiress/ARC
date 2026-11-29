// Shared behaviour for both concepts: frame sequences, scroll scrub, drag-to-rotate with momentum, finish crossfade.
// Served from the ARC project root, so ARC's existing renders are at /public/...

export const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const phone = matchMedia('(max-width: 760px)').matches;

const pad = (n, w) => String(n).padStart(w, '0');

export const FINISHES = {
  graphite: { name: 'Graphite', body: 'Micro-textured graphite shell, satin titanium spine.' },
  silver: { name: 'Silver', body: 'Bead-blasted aluminium-look shell, dark titanium spine.' },
  ember: { name: 'Ember', body: 'Burnt-orange shell, graphite grips, titanium spine.' },
};

// Which renders to show: the shipped ones in /public, or the concept B re-render (design/concepts/frames-b).
// A page opts in with <html data-frames="b">; ?frames=current or ?frames=b overrides it, for side-by-side review.
export const frameSet = new URLSearchParams(location.search).get('frames') || document.documentElement.dataset.frames || 'current';
const root = frameSet === 'b' ? '/design/concepts/frames-b' : '/public';

export const spinUrl = (finish, i) => `${root}/${phone ? 'spin-s' : 'spin'}/${finish}/${pad(i, 2)}.webp`;
export const journeyUrl = (i) => `${root}/journey/${phone ? 'phone' : 'desktop'}/${pad(i, 3)}.webp`;

/** Loads a frame sequence; resolves with the first frame early so the page never waits on the whole set. */
export function loadSequence(count, url) {
  const frames = new Array(count);
  let first;
  const ready = new Promise((r) => (first = r));
  for (let i = 0; i < count; i++) {
    const img = new Image();
    img.decoding = 'async';
    img.src = url(i);
    frames[i] = img;
    if (i === 0) img.decode().then(() => first(frames), () => first(frames));
  }
  return { frames, ready };
}

/** Draws frame sequences into a canvas, sized to its box at device resolution. */
export class FrameCanvas {
  constructor(canvas, { fit = 'contain' } = {}) {
    this.c = canvas;
    this.g = canvas.getContext('2d');
    this.fit = fit;
    this.frames = [];
    this.index = 0;
    new ResizeObserver(() => this.resize()).observe(canvas);
    this.resize();
  }
  resize() {
    const r = this.c.getBoundingClientRect();
    const d = Math.min(devicePixelRatio || 1, 2);
    this.c.width = Math.max(1, Math.round(r.width * d));
    this.c.height = Math.max(1, Math.round(r.height * d));
    this.draw(this.index, true);
  }
  use(frames) {
    this.frames = frames;
    this.draw(this.index, true);
  }
  draw(i, force = false) {
    const n = this.frames.length;
    if (!n) return;
    i = ((Math.round(i) % n) + n) % n;
    if (i === this.index && !force) return;
    const img = this.frames[i];
    if (!img.complete || !img.naturalWidth) {
      img.addEventListener('load', () => this.index === i && this.draw(i, true), { once: true });
    }
    this.index = i;
    if (!img.naturalWidth) return;
    const { width: W, height: H } = this.c;
    const iw = img.naturalWidth;
    const ih = img.naturalHeight;
    const s = this.fit === 'cover' ? Math.max(W / iw, H / ih) : Math.min(W / iw, H / ih);
    const w = iw * s;
    const h = ih * s;
    this.g.clearRect(0, 0, W, H);
    this.g.drawImage(img, (W - w) / 2, (H - h) / 2, w, h);
  }
}

/** Progress (0..1) of a tall sticky section as it scrolls past. Calls back on every animation frame it changes. */
export function scrub(section, onProgress) {
  let last = -1;
  const tick = () => {
    const r = section.getBoundingClientRect();
    const span = r.height - innerHeight;
    const p = span > 0 ? Math.min(1, Math.max(0, -r.top / span)) : 0;
    if (p !== last) {
      last = p;
      onProgress(p);
    }
  };
  addEventListener('scroll', () => requestAnimationFrame(tick), { passive: true });
  addEventListener('resize', tick);
  tick();
}

/**
 * Drag to rotate: 1:1 with the pointer, then momentum on release (Emil's projection, d = 0.998), settling on a
 * whole frame. Arrow keys step one frame for keyboard users.
 */
export function rotator(el, view, { pxPerFrame = 9, onSettle } = {}) {
  let pos = view.index;
  let dragging = false;
  let lastX = 0;
  let lastT = 0;
  let v = 0; // frames per ms
  let raf = 0;

  const set = (p) => {
    pos = p;
    view.draw(p);
  };

  el.addEventListener('pointerdown', (e) => {
    cancelAnimationFrame(raf);
    dragging = true;
    el.setPointerCapture(e.pointerId);
    lastX = e.clientX;
    lastT = e.timeStamp;
    v = 0;
    el.dataset.dragging = '';
  });
  el.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const dx = e.clientX - lastX;
    const dt = Math.max(1, e.timeStamp - lastT);
    const df = -dx / pxPerFrame;
    v = 0.8 * (df / dt) + 0.2 * v;
    lastX = e.clientX;
    lastT = e.timeStamp;
    set(pos + df);
  });
  const release = () => {
    if (!dragging) return;
    dragging = false;
    delete el.dataset.dragging;
    if (reduced || Math.abs(v) < 0.002) {
      set(Math.round(pos));
      onSettle?.(Math.round(pos));
      return;
    }
    // Project where momentum would carry it, round to a frame, then glide there with an ease-out.
    const d = 0.998;
    const target = Math.round(pos + ((v * d) / (1 - d)) * 0.9);
    const from = pos;
    const dur = Math.min(1400, 360 + Math.abs(target - from) * 22);
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / dur);
      const e = 1 - Math.pow(1 - k, 4);
      set(from + (target - from) * e);
      if (k < 1) raf = requestAnimationFrame(step);
      else onSettle?.(target);
    };
    raf = requestAnimationFrame(step);
  };
  el.addEventListener('pointerup', release);
  el.addEventListener('pointercancel', release);
  el.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      e.preventDefault();
      set(Math.round(pos) + (e.key === 'ArrowRight' ? 2 : -2));
    }
  });
  return { set, get: () => pos };
}

/** Finish change: snapshot the current canvas, swap frames underneath, and crossfade the snapshot out with a 2px blur. */
export function crossfade(canvas, swap) {
  if (reduced) return swap();
  const ghost = document.createElement('canvas');
  ghost.width = canvas.width;
  ghost.height = canvas.height;
  ghost.getContext('2d').drawImage(canvas, 0, 0);
  ghost.className = 'ghost';
  ghost.setAttribute('aria-hidden', 'true');
  canvas.after(ghost);
  swap();
  ghost.animate(
    [
      { opacity: 1, filter: 'blur(0px)' },
      { opacity: 0, filter: 'blur(2px)' },
    ],
    { duration: 220, easing: 'cubic-bezier(.23,1,.32,1)', fill: 'forwards' },
  ).onfinish = () => ghost.remove();
}

/** The single hero entrance: headline lines rise from a mask, then supporting elements fade up 12px. */
export function entrance(root = document) {
  if (reduced) return;
  root.querySelectorAll('[data-rise] .line > span').forEach((s, i) => {
    s.animate([{ transform: 'translateY(105%)' }, { transform: 'none' }], {
      duration: 700,
      delay: 120 + i * 80,
      easing: 'cubic-bezier(.22,1,.36,1)',
      fill: 'backwards',
    });
  });
  root.querySelectorAll('[data-follow]').forEach((el, i) => {
    el.animate([{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }], {
      duration: 520,
      delay: 520 + i * 60,
      easing: 'cubic-bezier(.22,1,.36,1)',
      fill: 'backwards',
    });
  });
  root.querySelectorAll('[data-settle]').forEach((el) => {
    el.animate([{ opacity: 0, transform: 'scale(1.05)' }, { opacity: 1, transform: 'none' }], {
      duration: 1100,
      easing: 'cubic-bezier(.22,1,.36,1)',
      fill: 'backwards',
    });
  });
}

export const money = (n) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 }).format(n);
