// sim.js · the SIM tab (Edson's sketch, 2026-10-24 01:03: "simulation · sim uses"). A project has simulations the way an assembly has
// parts: each one a small model of the thing moving, its parameters as sliders in the inspector, its readouts under the picture, the
// real clock or a rate. The canvas is the machine's own (like the 3D): it is the one thing on the page that runs, and only while it plays.
//
// Made from the August studies (artworks/sunrise-sunset/draft-3d: Ways of Setting, One Cable Three Speeds) and the ribbon tool
// (artworks/sunrise-sunset/tools/ribbon-2d): a stage, a transport (play · rate), parameters, readouts measured off the model.
//
// UI phase (MOCK): two simulations are stubbed here, both for the band-bench project. The back end step is a file per simulation,
// <project>/sims/<folder>/sim.json (its parameters and readouts) + sim.js (its step and draw), written by the session; the page loads
// them the way it loads an assembly. A simulation's parameters that are also a part's sizes come from the ledger, never typed twice.

const TAU = Math.PI * 2;

/** MOCK · the two simulations of the band-bench project */
export function mockSims() {
  return [
    { folder: 'tide', name: 'tide', name_pt: 'maré', note: 'the brass on one line, slowing at both ends', version: 'v2',
      params: [
        { id: 'cycle', what: 'cycle', unit: 'min', value: 190, min: 60, max: 400, step: 5 },
        { id: 'stroke', what: 'stroke', unit: 'mm', value: 840, min: 400, max: 1200, step: 10, from: 'R2' },
        { id: 'earth', what: 'Earth Ø', unit: 'mm', value: 420, min: 200, max: 620, step: 10, from: 'intent' },
        { id: 'sun', what: 'Sun Ø', unit: 'mm', value: 360, min: 200, max: 600, step: 10, from: 'intent' },
      ],
      readouts: ['speed', 'peak', 'night', 'envelope'],
      step(st, dt) { st.t = (st.t || 0) + dt; },
      draw(g, W, H, st, P) {
        const f = TAU * ((st.t || 0) % (P.cycle * 60)) / (P.cycle * 60);
        const A = P.stroke / 2, y = A * Math.cos(f);
        const box = { w: Math.max(P.earth, P.sun), h: P.stroke + P.sun };
        const k = Math.min(W * 0.8 / box.w, H * 0.8 / box.h), cx = W / 2, cy = H / 2;
        g.setLineDash([2, 5]); g.strokeStyle = st.css.faint; g.lineWidth = 1; g.beginPath(); g.moveTo(cx, cy - A * k); g.lineTo(cx, cy + A * k); g.stroke(); g.setLineDash([]);
        g.beginPath(); g.arc(cx, cy - y * k, P.sun / 2 * k, 0, TAU); g.fillStyle = st.css.accent; g.fill();
        g.beginPath(); g.arc(cx, cy, P.earth / 2 * k, 0, TAU); g.fillStyle = st.css.bg; g.fill(); g.strokeStyle = st.css.fg; g.lineWidth = 1; g.stroke();
        const L = 2 * Math.PI * A, mean = L / (P.cycle * 60);
        const hidden = Math.abs(y) < (P.earth - P.sun) / 2;
        return { speed: `${mean.toFixed(2)} mm/s`, peak: `${(mean * Math.PI / 2).toFixed(2)} mm/s`, night: hidden ? 'now' : `${Math.round(Math.acos(Math.min(1, (P.earth - P.sun) / 2 / A)) / Math.PI * P.cycle / 2)} min`, envelope: `${box.w} × ${Math.round(box.h)} mm` };
      } },
    { folder: 'two-drum', name: 'two drums', name_pt: 'dois tambores', note: 'nine ribbons on two turning drums, seen from the front', version: 'v1',
      params: [
        { id: 'wl', what: 'left motor', unit: '°/s', value: 6, min: -20, max: 20, step: 0.1 },
        { id: 'wr', what: 'right motor', unit: '°/s', value: 4.7, min: -20, max: 20, step: 0.1 },
        { id: 'n', what: 'ribbons', unit: '', value: 9, min: 1, max: 18, step: 1 },
        { id: 'arm', what: 'drum radius', unit: 'mm', value: 42, min: 10, max: 80, step: 1, from: 'R6' },
        { id: 'spread', what: 'angle between ribbons', unit: '°', value: 20, min: 0, max: 60, step: 5 },
      ],
      readouts: ['left', 'right', 'highest', 'rate'],
      step(st, dt) { st.t = (st.t || 0) + dt; },
      draw(g, W, H, st, P) {
        // a sketch of the ribbon tool's picture, not its physics: each ribbon an arc from one drum rim to the other (the real one is XPBD)
        const t = st.t || 0, k = Math.min(W, H) / 640, cx = W / 2, cy = H / 2 + 70 * k;   // room above for the ribbons' crowns
        const hubs = [[-100, -25], [100, -25]].map(([x, z]) => [cx + x * k, cy - z * k]);
        const aL = Math.PI / 2 + P.wl * Math.PI / 180 * t, aR = Math.PI / 2 + P.wr * Math.PI / 180 * t;
        let top = -1e9;
        for (let i = 0; i < P.n; i++) {
          const o = (i - (P.n - 1) / 2) * P.spread * Math.PI / 180;
          const a = [hubs[0][0] + P.arm * k * Math.cos(aL + o), hubs[0][1] - P.arm * k * Math.sin(aL + o)];
          const b = [hubs[1][0] + P.arm * k * Math.cos(aR - o), hubs[1][1] - P.arm * k * Math.sin(aR - o)];
          // a quadratic's apex sits halfway between the chord and its control point: the control goes twice the rise up, so the
          // ribbons clear the rim as the real ones do (each one 12 mm lower than the one before, nested)
          const rise = (300 - i * 12) * k, mx = (a[0] + b[0]) / 2, mid = (a[1] + b[1]) / 2, my = mid - rise * 2;
          g.beginPath(); g.moveTo(...a); g.quadraticCurveTo(mx, my, ...b); g.strokeStyle = st.css.accent; g.lineWidth = 1.2; g.stroke();
          top = Math.max(top, cy - (mid - rise));
        }
        for (const [i, h] of hubs.entries()) { const a = i ? aR : aL; g.beginPath(); g.arc(h[0], h[1], P.arm * k, 0, TAU); g.strokeStyle = st.css.quiet; g.lineWidth = 1; g.stroke();
          g.beginPath(); g.moveTo(h[0], h[1]); g.lineTo(h[0] + P.arm * k * Math.cos(a), h[1] - P.arm * k * Math.sin(a)); g.strokeStyle = st.css.bad; g.lineWidth = 3; g.stroke(); }
        g.beginPath(); g.arc(cx, cy, 210 * k, 0, TAU); g.fillStyle = st.css.bg; g.fill(); g.strokeStyle = st.css.fg; g.lineWidth = 1; g.stroke();
        const deg = (a) => `${Math.round(((a * 180 / Math.PI) % 360 + 360) % 360)}°`;
        return { left: deg(aL), right: deg(aR), highest: `${((top / k - 210) / 10).toFixed(1)} cm ${top / k > 210 ? 'above' : 'below'} the rim`, rate: `×${st.rate}` };
      } },
  ];
}

const RATES = [1, 60, 300, 1200];

export function createSim(host, { words, onParams } = {}) {
  host.innerHTML = `<canvas class="simcv"></canvas>
    <div class="simbar"><button class="dctl text" data-play>${words ? words('pause') : 'pause'}</button><span class="rates"></span><span class="clock mono"></span><span class="simnote"></span></div>
    <div class="simread"></div>`;
  const cv = host.querySelector('canvas'), g = cv.getContext('2d'), bar = host.querySelector('.simbar'), rates = bar.querySelector('.rates'), clock = bar.querySelector('.clock'), note = bar.querySelector('.simnote'), read = host.querySelector('.simread');
  const st = { t: 0, rate: 300, playing: true, css: {} };
  let sim = null, P = {}, raf = null, last = 0, shown = {};
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const css = () => { const c = getComputedStyle(document.documentElement); for (const n of ['bg', 'fg', 'quiet', 'faint', 'accent', 'bad', 'rule']) st.css[n] = c.getPropertyValue('--' + n).trim(); };
  rates.innerHTML = RATES.map((r) => `<button class="dctl text ${r === st.rate ? 'on' : ''}" data-rate="${r}">${r === 1 ? 'real' : '×' + r}</button>`).join('');
  rates.querySelectorAll('[data-rate]').forEach((b) => b.onclick = () => { st.rate = +b.dataset.rate; rates.querySelectorAll('[data-rate]').forEach((x) => x.classList.toggle('on', x === b)); });
  bar.querySelector('[data-play]').onclick = (e) => { st.playing = !st.playing; e.currentTarget.textContent = words ? words(st.playing ? 'pause' : 'play') : (st.playing ? 'pause' : 'play'); if (st.playing) loop(); };
  const fmt = (s) => { const m = Math.floor(s / 60), x = Math.floor(s % 60); return `${String(m).padStart(2, '0')}:${String(x).padStart(2, '0')}`; };
  function size() { cv.width = Math.max(1, Math.round(cv.clientWidth * dpr)); cv.height = Math.max(1, Math.round(cv.clientHeight * dpr)); }   // the canvas takes what the column leaves it (flex); its pixels follow
  function frame(now) {
    raf = null;
    if (!sim) return;
    const dt = Math.min((now - last) / 1000, 0.1); last = now;
    if (st.playing) sim.step(st, dt * st.rate);
    css();
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.fillStyle = st.css.bg; g.fillRect(0, 0, cv.width / dpr, cv.height / dpr);
    const out = sim.draw(g, cv.width / dpr, cv.height / dpr, st, P) || {};
    clock.textContent = 'T+ ' + fmt(st.t);
    for (const k of sim.readouts) { const el = read.querySelector(`[data-r="${k}"] .v`); if (el && shown[k] !== out[k]) { el.textContent = out[k] ?? '—'; shown[k] = out[k]; } }
    if (st.playing) loop();
  }
  function loop() { if (!raf) raf = requestAnimationFrame(frame); }
  new ResizeObserver(() => { size(); if (!st.playing) loop(); }).observe(host);
  return {
    /** show one simulation: its readouts under the picture; the parameters go to the inspector through onParams */
    open(s) {
      sim = s; st.t = 0; shown = {}; P = Object.fromEntries((s.params || []).map((p) => [p.id, p.value]));
      read.innerHTML = (s.readouts || []).map((k) => `<span data-r="${k}"><span class="label">${k}</span><span class="v mono">—</span></span>`).join('');
      note.textContent = st.rate === 1 ? '' : '';
      size(); last = performance.now(); loop();
      onParams && onParams(s, P);
    },
    close() { sim = null; st.playing = true; if (raf) cancelAnimationFrame(raf); raf = null; },
    set(id, v) { P[id] = v; if (!st.playing) loop(); },
    get params() { return P; },
    get sim() { return sim; },
    get playing() { return st.playing; },
    pause() { st.playing = false; },
    /** the frame on the stage now, a copy of the canvas (freeze); dpr on it so the board lays it at the same size on screen */
    snapshot() { if (!sim) return null; const c = document.createElement('canvas'); c.width = cv.width; c.height = cv.height; c.dpr = dpr; c.getContext('2d').drawImage(cv, 0, 0); return c; },
  };
}
