// modules/plot.js · the series along time, each with its limit as a hairline, the playhead shared with the stage; a drag scrubs (MODULES.md)
export default {
  id: 'plot', name: 'plot', live: 'frame',   // repainted every frame: it carries the playhead
  paint(el, ctx) {
    const { S, T, C, fmt, limit, css, fit, DPR, scrub } = ctx;
    let pl = el.querySelector('canvas');
    if (!pl) { el.innerHTML = '<canvas></canvas>'; pl = el.querySelector('canvas'); scrub(pl, (u) => { const r = pl.getBoundingClientRect(), L = 14, R = r.width - 10; T.f = Math.max(0, Math.round(Math.max(0, Math.min(1, (u * r.width - L) / (R - L))) * ((S.n || C.rows.length) - 1))); }); }
    const pg = pl.getContext('2d');
    const [W, H] = fit(pl); pg.setTransform(DPR, 0, 0, DPR, 0, 0); pg.clearRect(0, 0, W, H);
    const c = css(), N = S.n || C.rows.length, rows = [
      { k: 'crown', get: (F) => F.crown * 1000, lim: limit('crown'), unit: 'mm' },
      { k: 'stress', get: (F) => F.smax / 1e6, lim: limit('fatigue'), unit: 'MPa' },
      { k: 'torque', get: (F) => Math.max(Math.abs(F.tA || 0), Math.abs(F.tB || 0)) * 1000, lim: (limit('torque') || 0) * 1000, unit: 'mN·m' },
      { k: 'overlap', get: (F) => F.deep * 1000, lim: limit('overlap'), unit: 'mm' },
    ];
    const rh = H / rows.length, L = 14, R = W - 10, x = (i) => L + (R - L) * i / Math.max(1, N - 1);
    pg.font = `11px ${c.mono}`; pg.textBaseline = 'top';
    rows.forEach((r, j) => {
      const y0 = j * rh, vals = []; let vmax = r.lim || 0, vmin = 0;
      for (let i = 0; i < S.done; i++) { const v = r.get(S.frames[i]); vals.push(v); if (v > vmax) vmax = v; if (v < vmin) vmin = v; }
      vmax *= 1.08; if (vmax === vmin) vmax = vmin + 1;
      const y = (v) => y0 + rh - 10 - (v - vmin) / (vmax - vmin) * (rh - 24);
      pg.fillStyle = c.rule; pg.fillRect(L, y0 + rh - 0.5, R - L, 1);
      pg.fillStyle = c.quiet; pg.fillText(`${r.k}${vals.length ? ' ' + fmt(vals[Math.min(T.f, vals.length - 1)], r.k === 'overlap' ? 1 : 0) + ' ' + r.unit : ''}`, L, y0 + 4);
      if (r.lim != null) { const yl = y(r.lim); pg.strokeStyle = S.phase === 'idea' ? c.faint : c.warn; pg.setLineDash([3, 4]); pg.beginPath(); pg.moveTo(L, yl); pg.lineTo(R, yl); pg.stroke(); pg.setLineDash([]); pg.fillStyle = c.faint; pg.textAlign = 'right'; pg.fillText(`${r.lim}`, R, yl - 13); pg.textAlign = 'left'; }
      if (vmin < 0) { const yz = y(0); pg.fillStyle = c.ruleStrong; pg.fillRect(L, yz, R - L, 1); }
      pg.beginPath(); vals.forEach((v, i) => (i ? pg.lineTo(x(i), y(v)) : pg.moveTo(x(i), y(v)))); pg.strokeStyle = c.fg; pg.lineWidth = 1; pg.stroke();
    });
    pg.fillStyle = c.fg; pg.fillRect(x(T.f) - 0.5, 0, 1, H);
  },
};
