// engines/ribbon-arch.js · capitu's adapter for sunrise/sunset's ribbon physics (tools/ribbon-2d-v3/arch.js, the planar elastica with its
// own weight, wrapping on the drums). One file per physics is capitu's contract: it gives
//   prep(P, C)                 the strips from the parameters; walks the drums from 0° to the first row (the solver follows a branch)
//   solve(f)                   frame f in order → {pts: Float32Array, tA, tB, smax, sPer, deep, crown, shown, ok}
//   draw(g, W, H, F, P, css)   the picture of a frame (points only; runs in the page, never solves)
// The solve half runs in a Worker after importScripts of arch.js (its globals: prepRibbon, solveAll, setSpacing, setDrum, GEO, MAT, MOTORS).
// Nothing of sunrise/sunset is copied: the warm-up, the contact settle and the resampling are the driver's part (band-bench/viz/shapes_v3.js),
// re-written here as the fit test did (studio/cravado/v2/sims/orbit2.js). Units in: mm and degrees (the sim file); inside: metres and radians.
"use strict";
const RibbonArch = (() => {
  const D = Math.PI / 180, NP = 200;
  let S = null;   // {P, C, ribbons, last, cache}

  function resample(pts) {            // NP points evenly along the polyline
    const s = [0]; for (let i = 1; i < pts.length; i++) s.push(s[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const out = new Float32Array(NP * 2); let j = 0;
    for (let k = 0; k < NP; k++) {
      const target = s[s.length - 1] * k / (NP - 1);
      while (j < s.length - 2 && s[j + 1] < target) j++;
      const u = (target - s[j]) / Math.max(1e-12, s[j + 1] - s[j]);
      out[2 * k] = pts[j][0] + (pts[j + 1][0] - pts[j][0]) * u; out[2 * k + 1] = pts[j][1] + (pts[j + 1][1] - pts[j][1]) * u;
    }
    return out;
  }
  function settle(rs, ribbons) {      // contact: each strip is pushed out of the one under it by their mean thickness; returns the deepest overlap (m)
    let deepest = 0;
    for (let k = 1; k < rs.length; k++) {
      const out = rs[k - 1], p = rs[k], gapT = (ribbons[k - 1].t + ribbons[k].t) / 2;
      const near = (q) => {             // the outer strip's point nearest p[q], its normal, the signed distance along it
        let bi = 0, bd = Infinity;
        for (let i = 0; i < NP; i++) { const d = (p[2 * q] - out[2 * i]) ** 2 + (p[2 * q + 1] - out[2 * i + 1]) ** 2; if (d < bd) { bd = d; bi = i; } }
        const a = Math.max(0, bi - 1), b = Math.min(NP - 1, bi + 1), L = Math.hypot(out[2 * b] - out[2 * a], out[2 * b + 1] - out[2 * a + 1]) || 1;
        const nx = (out[2 * b + 1] - out[2 * a + 1]) / L, ny = -(out[2 * b] - out[2 * a]) / L;
        return [nx, ny, (p[2 * q] - out[2 * bi]) * nx + (p[2 * q + 1] - out[2 * bi + 1]) * ny];
      };
      // which side the inner strip lies on: the median side (an arch hung under the drums is walked the other way round, Oct 27)
      const ds = []; for (let q = 0; q < NP; q += 4) ds.push(near(q)[2]); ds.sort((x, y) => x - y);
      const side = ds[ds.length >> 1] < 0 ? -1 : 1;
      for (let q = 0; q < NP; q++) {
        let [nx, ny, d] = near(q); nx *= side; ny *= side; d *= side;
        if (d < gapT) { p[2 * q] += (gapT - d) * nx; p[2 * q + 1] += (gapT - d) * ny; deepest = Math.max(deepest, -d); }
      }
    }
    return deepest;
  }
  const ramp = (a, b, step = 5) => { const n = Math.max(1, Math.ceil(Math.abs(b - a) / step)); return Array.from({ length: n + 1 }, (_, i) => a + (b - a) * i / n); };

  // P: the sim's parameters as {id: value}; C: the choreography json (rows [t, A, B] in absolute degrees)
  function prep(P, C) {
    setSpacing(P.gap / 1000); setDrum(P.dia / 1000);
    const slots = P.slots || P.lengths.map(() => 0);
    const ribbons = P.lengths.map((L, k) => prepRibbon({ L: L / 1000, w: P.width / 1000, t: P.t / 1000, slot: slots[k] || 0 }));
    const r0 = C.rows[0], phi0 = (r0[1] - r0[2]) / 2;
    for (const p of ramp(0, P.day_deg)) solveAll(ribbons, p * D, -p * D);
    for (const p of ramp(P.day_deg, phi0)) solveAll(ribbons, p * D, -p * D);
    S = { P, C, ribbons, last: null, cache: new Map(), discR: (P.disc ? P.disc[0] : 420) / 2000, discY: (P.disc ? P.disc[1] : 25) / 1000 };
    return { n: C.rows.length, strips: ribbons.length, limitNm: (MOTORS[P.motor === 'roller485-lite' ? 'roller' : 'gim'] || MOTORS.gim).limitNm };
  }
  function solve(f) {
    const [, A, B] = S.C.rows[f], key = A + ',' + B;
    if (S.cache.has(key)) return S.cache.get(key);   // the breathing repeats poses along the same path (keyed on the path's start, as the fit test)
    const s = solveAll(S.ribbons, A * D, B * D);
    let out;
    if (s.ok) {
      const rs = s.res.map((r) => resample(r.pts));
      const deep = S.P.contact ? settle(rs, S.ribbons) : 0;
      let top = -1, shown = -1e9;
      for (const r of rs) for (let i = 0; i < NP; i++) { const x = r[2 * i], y = r[2 * i + 1]; if (y > top) top = y; const d = Math.hypot(x, y - S.discY) - S.discR; if (d > shown) shown = d; }
      const pts = new Float32Array(rs.length * NP * 2); rs.forEach((r, k) => pts.set(r, k * NP * 2));
      out = { pts, tA: s.tA, tB: s.tB, smax: s.smax, sPer: s.res.map((r) => r.stress || 0), deep, crown: top - (S.discY + S.discR), shown, ok: true };
    } else out = Object.assign({}, S.last || { pts: new Float32Array(0), sPer: [] }, { ok: false });
    S.cache.set(key, out); S.last = out;
    return out;
  }

  // the picture: drums, strips, the disc in front dimming what it hides. F: a solved frame, A/B its angles (deg), P the parameters
  function draw(g, W, H, F, A, B, P, css, hue) {
    const discR = (P.disc ? P.disc[0] : 420) / 2000, discY = (P.disc ? P.disc[1] : 25) / 1000;
    const k = Math.min(W / 0.66, H / 0.78), cx = W / 2, cy = H * 0.64, X = (x) => cx + x * k, Y = (y) => cy - y * k;
    g.lineCap = 'round'; g.lineJoin = 'round';
    const n = F && F.pts ? F.pts.length / (NP * 2) : 0;
    for (let s = 0; s < n; s++) {
      g.beginPath();
      for (let i = 0; i < NP; i++) { const x = F.pts[(s * NP + i) * 2], y = F.pts[(s * NP + i) * 2 + 1]; i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y)); }
      g.strokeStyle = hue ? hue(s) : css.accent; g.lineWidth = 1.4; g.stroke();
    }
    for (const [i, sx] of [[0, -P.gap / 2000], [1, P.gap / 2000]]) {
      g.beginPath(); g.arc(X(sx), Y(0), P.dia / 2000 * k, 0, Math.PI * 2); g.strokeStyle = css.quiet; g.lineWidth = 1; g.stroke();
      if (P._noSlot) continue;   // the stack engine draws its own clamp
      const a = (i ? B : 180 - A) * Math.PI / 180;   // the slot's mouth, roughly, so the turning reads
      g.beginPath(); g.moveTo(X(sx), Y(0)); g.lineTo(X(sx + P.dia / 2000 * Math.cos(a)), Y(P.dia / 2000 * Math.sin(a))); g.stroke();
    }
    g.beginPath(); g.arc(X(0), Y(discY), discR * k, 0, Math.PI * 2); g.globalAlpha = 0.82; g.fillStyle = css.bg; g.fill(); g.globalAlpha = 1;
    g.strokeStyle = css.fg; g.lineWidth = 1; g.stroke();
    return { k, X, Y, discR, discY };   // the transform, so the page can write on the picture (scale, labels, a target)
  }
  return { prep, solve, draw, NP };
})();
self.RibbonArch = RibbonArch;   // a top-level const is not a property of the global; the worker and the page both read it here
if (typeof module !== 'undefined') module.exports = RibbonArch;
