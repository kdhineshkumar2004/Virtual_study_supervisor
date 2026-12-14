/* LBP frontal-face detector (port of OpenCV's lbpcascade_frontalface) + presence state machine.
   Runs fully on-device. No frames are stored or sent anywhere. */
(function (global) {
  'use strict';

  class LbpFaceDetector {
    constructor(cascade) {
      this.cw = cascade.w;
      this.ch = cascade.h;
      this.feats = cascade.feats; // [x,y,w,h]
      this.stages = cascade.stages; // [threshold, trees[[feat, leaf0, leaf1, s0..s7]]]
      this._intW = 0; this._intH = 0; this._ii = null;
    }

    static async load(url) {
      const res = await fetch(url);
      return new LbpFaceDetector(await res.json());
    }

    _integral(gray, W, H) {
      const iw = W + 1;
      if (!this._ii || this._intW !== W || this._intH !== H) {
        this._ii = new Int32Array(iw * (H + 1));
        this._intW = W; this._intH = H;
      }
      const ii = this._ii;
      for (let y = 0; y < H; y++) {
        let row = 0;
        const o = (y + 1) * iw, p = y * iw, g = y * W;
        for (let x = 0; x < W; x++) {
          row += gray[g + x];
          ii[o + x + 1] = ii[p + x + 1] + row;
        }
      }
      return ii;
    }

    /** Returns array of {x,y,w,h} face boxes. gray: Uint8Array/Uint8ClampedArray of W*H. */
    detect(gray, W, H, opts) {
      const o = Object.assign({ scaleFactor: 1.15, minNeighbors: 3, minSize: 30 }, opts || {});
      const ii = this._integral(gray, W, H);
      const iw = W + 1;
      const raw = [];
      const nFeat = this.feats.length;
      const stages = this.stages;
      const offs = new Int32Array(nFeat * 16);
      const vals = new Int32Array(nFeat); // per-window cache
      const seen = new Int32Array(nFeat);
      let stamp = 0;

      for (let s = Math.max(1, o.minSize / this.cw); this.cw * s <= Math.min(W, H); s *= o.scaleFactor) {
        const winW = Math.round(this.cw * s), winH = Math.round(this.ch * s);
        if (winW > W || winH > H) break;
        // scaled feature offsets
        for (let f = 0; f < nFeat; f++) {
          const r = this.feats[f];
          const x = Math.round(r[0] * s), y = Math.round(r[1] * s);
          const w = Math.round(r[2] * s), h = Math.round(r[3] * s);
          for (let k = 0; k < 16; k++) offs[f * 16 + k] = (y + (k >> 2) * h) * iw + x + (k & 3) * w;
        }
        const step = Math.max(2, Math.round(s));
        for (let wy = 0; wy + winH <= H; wy += step) {
          for (let wx = 0; wx + winW <= W; wx += step) {
            const base = wy * iw + wx;
            stamp++;
            let pass = true;
            for (let si = 0; si < stages.length && pass; si++) {
              const stage = stages[si];
              const trees = stage[1];
              let sum = 0;
              for (let t = 0; t < trees.length; t++) {
                const tr = trees[t];
                const f = tr[0];
                let c;
                if (seen[f] === stamp) c = vals[f];
                else {
                  const b = base + 0, fo = f * 16;
                  const p = (k) => ii[b + offs[fo + k]];
                  const cval = p(5) - p(6) - p(9) + p(10);
                  c = (p(0) - p(1) - p(4) + p(5) >= cval ? 128 : 0) |
                      (p(1) - p(2) - p(5) + p(6) >= cval ? 64 : 0) |
                      (p(2) - p(3) - p(6) + p(7) >= cval ? 32 : 0) |
                      (p(6) - p(7) - p(10) + p(11) >= cval ? 16 : 0) |
                      (p(10) - p(11) - p(14) + p(15) >= cval ? 8 : 0) |
                      (p(9) - p(10) - p(13) + p(14) >= cval ? 4 : 0) |
                      (p(8) - p(9) - p(12) + p(13) >= cval ? 2 : 0) |
                      (p(4) - p(5) - p(8) + p(9) >= cval ? 1 : 0);
                  vals[f] = c; seen[f] = stamp;
                }
                sum += (tr[3 + (c >> 5)] & (1 << (c & 31))) ? tr[1] : tr[2];
              }
              if (sum < stage[0]) pass = false;
            }
            if (pass) raw.push({ x: wx, y: wy, w: winW, h: winH });
          }
        }
      }
      return groupRects(raw, o.minNeighbors);
    }
  }

  function near(a, b, eps) {
    const d = eps * (Math.min(a.w, b.w) + Math.min(a.h, b.h)) * 0.5;
    return Math.abs(a.x - b.x) <= d && Math.abs(a.y - b.y) <= d &&
      Math.abs(a.x + a.w - b.x - b.w) <= d && Math.abs(a.y + a.h - b.y - b.h) <= d;
  }

  function groupRects(rects, minNeighbors) {
    const n = rects.length;
    if (!n) return [];
    const parent = Array.from({ length: n }, (_, i) => i);
    const find = (i) => { while (parent[i] !== i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
    for (let i = 0; i < n; i++)
      for (let j = i + 1; j < n; j++)
        if (near(rects[i], rects[j], 0.2)) parent[find(i)] = find(j);
    const groups = new Map();
    for (let i = 0; i < n; i++) {
      const r = find(i);
      if (!groups.has(r)) groups.set(r, []);
      groups.get(r).push(rects[i]);
    }
    const out = [];
    for (const g of groups.values()) {
      if (g.length <= minNeighbors) continue;
      const m = g.reduce((a, r) => ({ x: a.x + r.x, y: a.y + r.y, w: a.w + r.w, h: a.h + r.h }), { x: 0, y: 0, w: 0, h: 0 });
      const k = g.length;
      out.push({ x: Math.round(m.x / k), y: Math.round(m.y / k), w: Math.round(m.w / k), h: Math.round(m.h / k), n: k });
    }
    return out;
  }

  const PresenceState = Object.freeze({
    PRESENT: 'PRESENT', AWAY_WARNING: 'AWAY_WARNING', AWAY: 'AWAY', UNAVAILABLE: 'UNAVAILABLE'
  });

  /** Same state machine as the desktop app's presence_detector.py */
  class PresenceTracker {
    constructor(awayThresholdSeconds = 30, minConsecutiveMisses = 2, clock = () => performance.now() / 1000) {
      this.away = awayThresholdSeconds;
      this.minMiss = minConsecutiveMisses;
      this.clock = clock;
      this.reset();
    }
    setThreshold(s) { this.away = s; }
    reset() {
      this.state = PresenceState.PRESENT;
      this.absenceStart = null;
      this.misses = 0;
    }
    /** @returns {[string, number]} [state, secondsAbsent] */
    update(faceDetected) {
      if (faceDetected) {
        this.misses = 0; this.absenceStart = null;
        this.state = PresenceState.PRESENT;
        return [this.state, 0];
      }
      this.misses++;
      if (this.misses < this.minMiss && this.state === PresenceState.PRESENT) return [this.state, 0];
      const now = this.clock();
      if (this.absenceStart === null) this.absenceStart = now;
      const absent = now - this.absenceStart;
      this.state = absent >= this.away ? PresenceState.AWAY : PresenceState.AWAY_WARNING;
      return [this.state, absent];
    }
  }

  global.LbpFaceDetector = LbpFaceDetector;
  global.PresenceTracker = PresenceTracker;
  global.PresenceState = PresenceState;
})(typeof window !== 'undefined' ? window : globalThis);
