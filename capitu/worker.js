// worker.js · capitu's solver thread. The page never solves: it sends the sim's parameters and the choreography here, and frames come back
// in order, in batches, with the progress. A new 'run' cancels the one before (the solver follows a branch, so every run starts from rest).
//   in:  {type: 'run', run, engine: {module, adapter, global}, P, C} · {type: 'stop'} (the page has left the sim; two of these run: the bench's and the presets')
//   out: {type: 'ready', run, n, strips, limitNm} · {type: 'frames', run, from, frames: [...]} · {type: 'done', run} · {type: 'error', run, message}
"use strict";
let loaded = null, current = 0;
self.onmessage = (e) => {
  const m = e.data; if (m.type === 'stop') { current = 0; return; } if (m.type !== 'run') return;
  current = m.run;
  try {
    if (loaded !== m.engine.module + '|' + m.engine.adapter) { importScripts(m.engine.module, m.engine.adapter); loaded = m.engine.module + '|' + m.engine.adapter; }
    const E = self[m.engine.global || 'RibbonArch'];   // the adapter's global, named by the sim file (engine.global; ribbon-arch by default)
    const info = E.prep(m.P, m.C);
    postMessage({ type: 'ready', run: m.run, ...info });
    let f = 0;
    const slice = () => {
      if (current !== m.run) return;
      const t0 = Date.now(), from = f, out = [], tr = [];
      while (f < info.n && Date.now() - t0 < 40) { const F = E.solve(f); out.push({ tA: F.tA, tB: F.tB, smax: F.smax, sPer: F.sPer, deep: F.deep, crown: F.crown, shown: F.shown, ok: F.ok, snap: !!F.snap, pts: F.pts }); f++; }
      // points go by copy (a cached frame is shared between repeated poses, so it cannot be transferred)
      postMessage({ type: 'frames', run: m.run, from, frames: out });
      if (f < info.n) setTimeout(slice, 0); else postMessage({ type: 'done', run: m.run });
    };
    slice();
  } catch (err) { postMessage({ type: 'error', run: m.run, message: String(err && err.message || err) }); }
};
