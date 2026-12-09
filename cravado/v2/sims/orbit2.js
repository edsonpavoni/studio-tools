// sims/orbit2.js · sunrise/sunset's last simulation (contact-orbit2, Oct 25) fitted into cravado's sim pane, as a test of the pane's
// contract (Edson 2026-10-27 00:45: "get the last simulation we did and try to fit it in this UI to see what we are missing").
//
// Nothing is copied: the physics is the sunrise/sunset engine itself, tools/ribbon-2d-v3/arch.js, loaded from its own server (:8822)
// as a classic script; the spec (band-bench/viz/spec-contact-orbit2.json) and the choreography (research/CHOREOGRAPHY-2-2026-10-25.json)
// are read in place through cravado's /file/ door. What is written here is only the driver's part (band-bench/viz/shapes_v3.js, Node):
// the warm-up ramp, the frame → drum angles lookup, the contact settle (strips resting on each other), the resampling, the readouts.
// Read-only on the sunrise/sunset side (their session owns every file named above).
//
// The pane's contract (sim.js): {folder, name, params[{id, what, unit, value, min, max, step, from}], readouts[keys], step(st, dt),
// draw(g, W, H, st, P) → {readout: text}}. Every place this sim needed more than that is marked GAP below; the list is in the page's
// panel and in research/5-sim-fit.md.

const ROOT = 'artworks/sunrise-sunset';
const D = Math.PI / 180, NP = 200, DISC_R = 0.21, DISC_DY = 0.025, HZ = 60;

let engine = null;                 // the globals arch.js defines, once loaded
function loadEngine() {
  if (engine) return engine;
  engine = new Promise((res, rej) => {
    const s = document.createElement('script');
    s.src = `//${location.hostname}:8822/tools/ribbon-2d-v3/arch.js`;
    s.onload = () => {
      try { res(new Function('return { prepRibbon, solveAll, setSpacing, setDrum, GEO, MOTORS, MAT }')()); }   // its top-level consts live in the global scope
      catch (e) { rej(e); }
    };
    s.onerror = () => rej(new Error('the sunrise/sunset server (:8822) is not answering'));
    document.head.appendChild(s);
  });
  return engine;
}
const json = (rel) => fetch(`/file/${ROOT}/${rel}`).then((r) => { if (!r.ok) throw new Error(rel + ' ' + r.status); return r.json(); });

function resample(pts) {           // NP points evenly along the polyline (shapes_v3.js)
  const s = [0]; for (let i = 1; i < pts.length; i++) s.push(s[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const out = []; let j = 0;
  for (let k = 0; k < NP; k++) {
    const target = s[s.length - 1] * k / (NP - 1);
    while (j < s.length - 2 && s[j + 1] < target) j++;
    const u = (target - s[j]) / Math.max(1e-12, s[j + 1] - s[j]);
    out.push([pts[j][0] + (pts[j + 1][0] - pts[j][0]) * u, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * u]);
  }
  return out;
}
function settle(res, ribbons) {    // contact: each strip is pushed out of the one under it by their mean thickness (shapes_v3.js)
  let deepest = 0;
  for (let k = 1; k < res.length; k++) {
    const out = res[k - 1], gapT = (ribbons[k - 1].t + ribbons[k].t) / 2;
    for (const p of res[k]) {
      let bi = 0, bd = Infinity;
      for (let i = 0; i < out.length; i++) { const d = (p[0] - out[i][0]) ** 2 + (p[1] - out[i][1]) ** 2; if (d < bd) { bd = d; bi = i; } }
      const a = out[Math.max(0, bi - 1)], b = out[Math.min(out.length - 1, bi + 1)], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      const nin = [(b[1] - a[1]) / L, -(b[0] - a[0]) / L];
      const d = (p[0] - out[bi][0]) * nin[0] + (p[1] - out[bi][1]) * nin[1];
      if (d < gapT) { p[0] += (gapT - d) * nin[0]; p[1] += (gapT - d) * nin[1]; deepest = Math.max(deepest, -d); }
    }
  }
  return deepest;
}

export function orbit2Sim() {
  const S = { state: 'idle', err: '', spec: null, C: null, V: null, ribbons: null, cache: new Map(), key: '', last: null };
  async function load() {
    S.state = 'loading';
    try {
      const [V, spec] = await Promise.all([loadEngine(), json('band-bench/viz/spec-contact-orbit2.json')]);
      const C = await json('band-bench/research/CHOREOGRAPHY-2-2026-10-25.json');
      Object.assign(S, { V, spec, C, state: 'ready' });
    } catch (e) { S.state = 'error'; S.err = e.message; }
  }
  // the strips for the current parameters; a change of gap or Ø rebuilds them and walks the drums up from 0 to the day pose in 5° steps
  // (the solver follows a branch: it must be led there, as shapes_v3.js does)
  function build(P) {
    const key = `${P.gap}|${P.dia}|${P.t}`;
    if (key === S.key) return;
    const { V, spec } = S;
    V.setSpacing(P.gap / 1000); V.setDrum(P.dia / 1000);
    S.ribbons = spec.lengths.map((L, k) => V.prepRibbon({ L: L / 1000, w: spec.width / 1000, t: P.t / 1000, slot: spec.slots ? spec.slots[k] : 0 }));
    const ramp = (a, b) => { const n = Math.max(1, Math.ceil(Math.abs(b - a) / 5)); return Array.from({ length: n + 1 }, (_, i) => a + (b - a) * i / n); };
    for (const p of ramp(0, spec.day_deg)) V.solveAll(S.ribbons, p * D, -p * D);
    const r0 = S.C.rows[0], phi0 = (r0[1] - r0[2]) / 2;
    for (const p of ramp(spec.day_deg, phi0)) V.solveAll(S.ribbons, p * D, -p * D);
    S.cache.clear(); S.key = key; S.last = null; S.frames = new Array(S.C.rows.length); S.done = 0;
    pass(key);
  }
  // GAP 5 · the solver follows a branch: every pose must be reached from the one before, so the orbit is solved IN ORDER once, in slices
  // between frames, before it can be scrubbed (a jump to 30 s straight from the warm-up lands on the wrong shape: 214 mm of overlap).
  // The pane has no notion of a sim that is still computing; here the readout says how far it is and the stage shows the last solved frame
  function pass(key) {
    const N = S.C.rows.length, t0 = performance.now();
    while (S.done < N && performance.now() - t0 < 12) { S.frames[S.done] = solveFrame(S.done); S.done++; }
    if (S.done < N && S.key === key) setTimeout(() => pass(key), 0);
  }
  function solveFrame(f) {
    const [, A, B] = S.C.rows[f], k = `${A},${B}`;
    if (S.cache.has(k)) return S.cache.get(k);
    const s = S.V.solveAll(S.ribbons, A * D, B * D);
    let out;
    if (s.ok) {
      const rs = s.res.map((r) => resample(r.pts));
      const deep = S.spec.contact ? settle(rs, S.ribbons) : 0;
      out = { rs, tA: s.tA, tB: s.tB, smax: s.smax, deep, ok: true };
    } else out = { ...(S.last || { rs: [] }), ok: false };
    S.cache.set(k, out); S.last = out;
    return out;
  }
  const phaseAt = (t) => (S.C.phases.find((m) => m.t0 <= t && t <= m.t1) || {}).phase || '';

  return {
    folder: 'contact-orbit2', name: 'contact orbit 2', name_pt: 'órbita 2 com contato', version: 'Oct 25',
    note: 'five bronze strips, one row, on two drums, through orbit 2 · physics: ribbon v3 (sunrise/sunset)',
    // GAP 1 · params are numbers on a slider only. The spec's five lengths (850/790/730/670/610) are a LIST, the slots a list, contact a
    // yes/no, the motor a CHOICE, the choreography a FILE: none has a home, so here they are fixed and only these four move
    params: [
      { id: 'gap', what: 'drums, axis to axis', unit: 'mm', value: 190, min: 150, max: 260, step: 5, from: 'spec' },
      { id: 'dia', what: 'drum Ø', unit: 'mm', value: 72, min: 53, max: 90, step: 1, from: 'spec' },
      { id: 't', what: 'strip thickness', unit: 'mm', value: 0.254, min: 0.127, max: 0.254, step: 0.127, from: 'spec' },
      { id: 'scrub', what: 'GAP 2 · scrub (a slider standing in for a timeline)', unit: 's', value: 0, min: 0, max: 60.4, step: 0.1 },
    ],
    readouts: ['frame', 'phase', 'drums', 'torque', 'stress', 'crown', 'overlap'],
    step(st, dt) { st.t = (st.t || 0) + dt; },
    draw(g, W, H, st, P) {
      const css = st.css;
      if (S.state === 'idle') load();
      if (S.state !== 'ready') {
        g.fillStyle = S.state === 'error' ? css.bad : css.faint; g.font = '13px ui-monospace, Menlo, monospace'; g.textAlign = 'center';
        g.fillText(S.state === 'error' ? S.err : 'loading the ribbon engine and orbit 2…', W / 2, H / 2);
        return { frame: '—' };
      }
      build(P);
      const N = S.C.rows.length;
      // GAP 2 · the pane's clock only runs forward at rates for slow sims (real · ×60 · ×300 · ×1200); a 60 s clip wants real, slower and
      // a timeline to scrub. Here a moved scrub slider takes over the clock
      if (P.scrub !== S.lastScrub) { S.lastScrub = P.scrub; st.t = P.scrub; }
      const t = ((st.t || 0) % (N / HZ) + N / HZ) % (N / HZ), f = Math.min(N - 1, Math.floor(t * HZ));
      const fr = S.frames[Math.min(f, S.done - 1)] || { rs: [] }, [, A, B] = S.C.rows[f];
      const solving = S.done < N ? ` · solving ${Math.round(100 * S.done / N)} %` : '';
      // the view: the drums and the disc, metres → px, y up
      const k = Math.min(W / 0.66, H / 0.78), cx = W / 2, cy = H * 0.62, X = (x) => cx + x * k, Y = (y) => cy - y * k;
      g.lineCap = 'round'; g.lineJoin = 'round';
      for (const r of fr.rs || []) { g.beginPath(); r.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y)))); g.strokeStyle = css.accent; g.lineWidth = 1.4; g.stroke(); }
      for (const [i, sx] of [[0, -P.gap / 2000], [1, P.gap / 2000]]) {
        g.beginPath(); g.arc(X(sx), Y(0), P.dia / 2000 * k, 0, Math.PI * 2); g.strokeStyle = css.quiet; g.lineWidth = 1; g.stroke();
        const a = (i ? B : 180 - A) * D;   // the slot's mouth, roughly, so the turning reads
        g.beginPath(); g.moveTo(X(sx), Y(0)); g.lineTo(X(sx + P.dia / 2000 * Math.cos(a)), Y(P.dia / 2000 * Math.sin(a))); g.stroke();
      }
      // the disc stands in front: what it hides is dimmed, its edge one rule
      g.beginPath(); g.arc(X(0), Y(DISC_DY), DISC_R * k, 0, Math.PI * 2); g.globalAlpha = 0.82; g.fillStyle = css.bg; g.fill(); g.globalAlpha = 1;
      g.strokeStyle = css.fg; g.lineWidth = 1; g.stroke();
      // GAP 3 · no second canvas: the torque along the whole orbit is drawn here as a strip at the foot of the stage
      const lim = (S.V.MOTORS.gim || {}).limitNm || 1;
      const ty = H - 26, th = 18; g.strokeStyle = css.rule; g.beginPath(); g.moveTo(12, ty); g.lineTo(W - 12, ty); g.stroke();
      g.fillStyle = css.quiet;
      for (let i = 0; i < S.done; i += 3) { const q = S.frames[i]; const v = Math.max(Math.abs(q.tA || 0), Math.abs(q.tB || 0)); const x = 12 + (W - 24) * i / N; g.fillRect(x, ty - Math.min(1, v / lim) * th, 1, Math.min(1, v / lim) * th); }
      g.fillStyle = css.fg; g.fillRect(12 + (W - 24) * f / N, ty - th - 4, 1, th + 8);
      const top = Math.max(...(fr.rs || []).flatMap((r) => r.map((q) => q[1])), -1) - (DISC_DY + DISC_R);
      const fmt = (x, n = 2) => (x == null || Number.isNaN(x) ? '—' : x.toFixed(n));
      return {
        frame: `${f + 1} / ${N} · ${t.toFixed(2)} s`,
        phase: phaseAt(t) + (fr.ok === false ? ' · no shape, last held' : '') + solving,
        drums: `A ${A.toFixed(1)}° · B ${B.toFixed(1)}°`,
        // GAP 4 · a readout is text only: no hue against a limit (torque vs the motor's 1 N·m, stress vs the 200 MPa fatigue rule)
        torque: `${fmt(Math.abs(fr.tA || 0) * 1000, 0)} / ${fmt(Math.abs(fr.tB || 0) * 1000, 0)} mN·m of ${fmt(lim * 1000, 0)}`,
        stress: `${fmt((fr.smax || 0) / 1e6, 0)} MPa of 200`,
        crown: `${fmt(top * 1000, 0)} mm ${top >= 0 ? 'above' : 'below'} the disc`,
        overlap: `${fmt((fr.deep || 0) * 1000, 1)} mm (3 = through)`,
      };
    },
  };
}
