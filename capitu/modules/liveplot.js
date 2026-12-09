// modules/liveplot.js · the real mechanism over time: what the firmware reported (angle, target, current, error) in the past X time or
// across one movement run, with the commands sent and the steps of a run marked on the time axis. The sim's own plot is plot.js; this is
// the measured side. Reads ctx.hw.hist / .runs / .sent (live.js keeps them for this page load; the bridge's gim.log is the disk record).
const WIN = { '30 s': 30, '2 min': 120, '10 min': 600, '1 h': 3600, all: 0 };
const PS = { win: '2 min', run: null, hold: false, at: 0, vars: { angle: true, current: true, error: false }, cur: null };
const VARS = [['angle', 'angle · target'], ['current', 'current'], ['error', 'error']];

export default {
  id: 'liveplot', name: 'live plot', live: null,
  paint(el, ctx) {
    const { esc, fit, DPR, css, hw } = ctx;
    if (!el.querySelector('.lp')) build();
    draw();

    function build() {
      el.innerHTML = `<div class="lp"><div class="lptop"><div class="seg" data-win>${Object.keys(WIN).map((w) => `<button data-w="${w}">${w}</button>`).join('')}</div>
        <select data-run></select><button class="act quiet" data-hold>hold</button><button class="act quiet" data-csv>csv</button></div>
        <div class="lptop"><span class="chips">${VARS.map(([k, w]) => `<button class="chip" data-v="${k}">${w}</button>`).join('')}</span><span class="help" data-info></span></div>
        <div class="lpc"><canvas></canvas></div></div>`;
      el.querySelectorAll('[data-w]').forEach((b) => b.onclick = () => { PS.win = b.dataset.w; PS.run = null; PS.at = 0; draw(); });
      el.querySelector('[data-run]').onchange = (e) => { PS.run = e.target.value === '' ? null : hw.runs[+e.target.value] || null; /* the run itself, not its index: the list drops its oldest runs */ draw(); };
      el.querySelector('[data-hold]').onclick = () => { PS.hold = !PS.hold; PS.at = PS.hold ? Date.now() : 0; draw(); };
      el.querySelectorAll('[data-v]').forEach((b) => b.onclick = () => { PS.vars[b.dataset.v] = !PS.vars[b.dataset.v]; draw(); });
      el.querySelector('[data-csv]').onclick = csv;
      const cv = el.querySelector('canvas'), at = (e) => { const r = cv.getBoundingClientRect(); PS.cur = (e.clientX - r.left) / r.width; draw(); };
      cv.onpointerdown = (e) => { cv.setPointerCapture(e.pointerId); at(e); }; cv.onpointermove = (e) => { if (e.buttons || e.pointerType === 'mouse') at(e); }; cv.onpointerleave = () => { PS.cur = null; draw(); };
    }

    function view() {   // the span on screen: a run (with 2 s either side) or the past X seconds, up to now or to where it was held
      const now = Date.now(), H = hw.hist;
      if (PS.run && hw.runs.includes(PS.run)) { const r = PS.run; return { t0: r.t0 - 2000, t1: (r.t1 || now) + 2000, run: r }; }
      const end = PS.hold ? PS.at : now, w = WIN[PS.win];
      return { t0: w ? end - w * 1000 : (H.length ? H[0].t : end - 1000), t1: end };
    }
    function slice(v) { const H = hw.hist; let i = 0; while (i < H.length && H[i].t < v.t0) i++; let j = i; while (j < H.length && H[j].t <= v.t1) j++; return H.slice(i, j); }

    function draw() {
      const cv = el.querySelector('canvas'), g = cv.getContext('2d'), c = css(), v = view(), S = slice(v);
      el.querySelectorAll('[data-w]').forEach((b) => b.classList.toggle('on', !PS.run && b.dataset.w === PS.win));
      el.querySelectorAll('[data-v]').forEach((b) => b.classList.toggle('on', !!PS.vars[b.dataset.v]));
      el.querySelector('[data-hold]').classList.toggle('on', PS.hold);
      const sel = el.querySelector('[data-run]'), opts = ['<option value="">past X time</option>', ...hw.runs.map((r, i) => `<option value="${i}">${esc(r.name)} · ${new Date(r.t0).toTimeString().slice(0, 8)} · ${Math.round(((r.t1 || Date.now()) - r.t0) / 1000)} s${r.t1 ? '' : ' · running'}</option>`).reverse()].join('');
      if (sel.dataset.sig !== opts) { sel.innerHTML = opts; sel.dataset.sig = opts; } sel.value = PS.run && hw.runs.includes(PS.run) ? String(hw.runs.indexOf(PS.run)) : '';
      const [W, Hh] = fit(cv), x = (t) => 8 + (W - 16) * (t - v.t0) / Math.max(1, v.t1 - v.t0);
      g.setTransform(DPR, 0, 0, DPR, 0, 0); g.clearRect(0, 0, W, Hh);
      const info = el.querySelector('[data-info]');
      if (!hw.on) { info.textContent = 'switch to LIVE in the bar'; return; }
      info.textContent = S.length ? `${S.length} samples${v.run ? ' · this run' : ''}${PS.hold ? ' · held' : ''}` : 'no data yet: the mechanism has not reported in this span';
      if (!S.length) return;
      const panels = [];
      if (PS.vars.angle) panels.push({ id: 'angle', unit: '°', ser: [['A', (s) => s.a[0], c.fg, 1.6], ['B', (s) => s.b[0], c.quiet, 1.6], ['A to', (s) => s.a[1], c.fg, 0.8, true], ['B to', (s) => s.b[1], c.quiet, 0.8, true]] });
      if (PS.vars.current) panels.push({ id: 'current', unit: 'mA', zero: true, ser: [['A', (s) => s.a[2], c.fg, 1.4], ['B', (s) => s.b[2], c.quiet, 1.4]] });
      if (PS.vars.error) panels.push({ id: 'error', unit: '° to go', sym: true, ser: [['A', (s) => s.a[1] - s.a[0], c.fg, 1.4], ['B', (s) => s.b[1] - s.b[0], c.quiet, 1.4]] });
      if (!panels.length) return;
      const top = 16, bot = 22, ph = (Hh - top - bot) / panels.length;
      // the time axis, and the marks that belong to all panels: a run's span and steps, the commands sent
      const sec = (v.t1 - v.t0) / 1000, step = [1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 1800].find((s) => sec / s <= 6) || 3600;
      g.font = `10px ${c.mono}`; g.textBaseline = 'top'; g.fillStyle = c.faint; g.strokeStyle = c.rule; g.lineWidth = 1;
      const rel = (t) => (v.run ? (t - v.run.t0) / 1000 : (t - v.t1) / 1000), lab = (r) => (v.run ? `${Math.round(r)} s` : `${r === 0 ? 'now' : '−' + (Math.abs(r) >= 120 ? Math.round(Math.abs(r) / 60) + ' min' : Math.round(Math.abs(r)) + ' s')}`);
      const r0 = Math.ceil(rel(v.t0) / step) * step;
      for (let r = r0; rel(v.t0) + sec >= r; r += step) { const t = (v.run ? v.run.t0 : v.t1) + r * 1000, X = x(t); g.beginPath(); g.moveTo(X, top); g.lineTo(X, Hh - bot); g.stroke(); g.textAlign = 'center'; g.fillText(lab(r), Math.min(W - 16, Math.max(16, X)), Hh - bot + 6); }
      for (const r of hw.runs) { if (r.t1 && r.t1 < v.t0 || r.t0 > v.t1) continue; g.fillStyle = c.rule; g.globalAlpha = 0.5; g.fillRect(x(Math.max(r.t0, v.t0)), top, x(Math.min(r.t1 || v.t1, v.t1)) - x(Math.max(r.t0, v.t0)), Hh - top - bot); g.globalAlpha = 1;
        g.strokeStyle = c.ruleStrong; for (const m of r.marks) { if (m.t < v.t0 || m.t > v.t1) continue; g.beginPath(); g.moveTo(x(m.t), top); g.lineTo(x(m.t), Hh - bot); g.stroke(); g.fillStyle = c.quiet; g.textAlign = 'left'; g.fillText(String(m.i + 1), x(m.t) + 3, top - 13); } }
      g.fillStyle = c.faint; for (const m of hw.sent) { if (m.at < v.t0 || m.at > v.t1) continue; g.fillRect(x(m.at), top - 6, 1, 5); }
      // the panels
      panels.forEach((p, k) => {
        const y0 = top + k * ph, vals = S.flatMap((s) => p.ser.map((q) => q[1](s))).filter((n) => n != null && !Number.isNaN(n));
        let lo = Math.min(...vals), hi = Math.max(...vals); if (p.zero) { lo = Math.min(lo, 0); } if (p.sym) { const m = Math.max(Math.abs(lo), Math.abs(hi), 1); lo = -m; hi = m; }
        if (hi - lo < 1) { hi += 0.5; lo -= 0.5; } const pad = (hi - lo) * 0.08; lo -= pad; hi += pad;
        const y = (n) => y0 + ph - 14 - (ph - 22) * (n - lo) / (hi - lo);
        g.strokeStyle = c.ruleStrong; g.beginPath(); g.moveTo(8, y0 + ph - 8); g.lineTo(W - 8, y0 + ph - 8); g.stroke();
        g.fillStyle = c.quiet; g.textAlign = 'left'; g.fillText(`${p.id} · ${p.unit}`, 10, y0 + 2); g.textAlign = 'right'; g.fillText(Math.round(hi * 10) / 10, W - 10, y0 + 2); g.fillText(Math.round(lo * 10) / 10, W - 10, y0 + ph - 22);
        if (p.sym || lo < 0 && hi > 0) { g.strokeStyle = c.rule; g.beginPath(); g.moveTo(8, y(0)); g.lineTo(W - 8, y(0)); g.stroke(); }
        for (const [name, f, col, lw, dash] of p.ser) {
          g.strokeStyle = col; g.lineWidth = lw; g.setLineDash(dash ? [4, 4] : []); g.beginPath(); let on = false;
          for (const s of S) { const n = f(s); if (n == null || Number.isNaN(n)) { on = false; continue; } on ? g.lineTo(x(s.t), y(n)) : g.moveTo(x(s.t), y(n)); on = true; }
          g.stroke();
        }
        g.setLineDash([]); g.lineWidth = 1;
      });
      // the cursor: a line and the values under it (the latest values when nothing is touched)
      const ct = PS.cur != null ? v.t0 + (v.t1 - v.t0) * Math.min(1, Math.max(0, (PS.cur * W - 8) / (W - 16))) : null;
      let near = S[S.length - 1]; if (ct != null) { near = S[0]; for (const s of S) if (Math.abs(s.t - ct) < Math.abs(near.t - ct)) near = s; g.strokeStyle = c.fg; g.beginPath(); g.moveTo(x(near.t), top); g.lineTo(x(near.t), Hh - bot); g.stroke(); }
      g.fillStyle = c.fg; g.textAlign = 'left'; g.textBaseline = 'top';
      const f1 = (n) => (n == null ? '—' : (Math.round(n * 10) / 10)), ago = ((near.t - v.t1) / 1000).toFixed(1);
      g.fillText(`${v.run ? ((near.t - v.run.t0) / 1000).toFixed(1) + ' s' : ago + ' s'} · A ${f1(near.a[0])}° → ${f1(near.a[1])}° ${near.a[2]} mA · B ${f1(near.b[0])}° → ${f1(near.b[1])}° ${near.b[2]} mA · ${near.w}`, 8, 0);
    }

    function csv() {
      const v = view(), S = slice(v); if (!S.length) return;
      const t0 = S[0].t, rows = ['seconds,state,A_deg,A_to,A_mA,B_deg,B_to,B_mA', ...S.map((s) => [((s.t - t0) / 1000).toFixed(2), s.w, s.a[0], s.a[1], s.a[2], s.b[0], s.b[1], s.b[2]].join(','))];
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([rows.join('\n')], { type: 'text/csv' })); a.download = `capitu-live-${new Date(t0).toISOString().slice(0, 19).replace(/[:T]/g, '-')}.csv`; a.click();
    }
  },
};
