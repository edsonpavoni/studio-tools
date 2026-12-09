// modules/readouts.js · the values of the frame in hand, each against its limit, in the hue the phase allows (MODULES.md)
export default {
  id: 'readouts', name: 'readouts', live: 100,   // repainted every 100 ms while the clip plays
  paint(el, ctx) {
    const { S, T, esc, fmt, frameAt, rowAt, phaseAt, limit, hueFor } = ctx;
    const F = frameAt(T.f), [t, A, B] = rowAt(T.f);
    const stress = F ? F.smax / 1e6 : null, torque = F ? Math.max(Math.abs(F.tA || 0), Math.abs(F.tB || 0)) : null;
    const crown = F ? F.crown * 1000 : null, deep = F ? F.deep * 1000 : null;
    const lim = { fatigue: limit('fatigue'), torque: limit('torque'), overlap: limit('overlap') };
    const solving = S.state === 'solving' ? `solving ${Math.round(100 * S.done / Math.max(1, S.n))} %` : '';
    const R = [
      ['frame', `${T.f + 1}<small>/ ${S.n || '…'}</small>`, `${fmt(t, 2)} s of the clip`, ''],
      ['phase', esc(phaseAt(t)) + (F && F.ok === false ? '<small>no shape, last held</small>' : ''), solving || 'of the orbit', S.state === 'solving' ? 'busy' : ''],
      ['drums', `${fmt(A, 1)}°<small>A</small> ${fmt(B, 1)}°<small>B</small>`, 'absolute, ccw +, 0 = mouths up', ''],
      ['crown', `${fmt(crown)}<small>mm</small>`, crown == null ? '' : crown >= 0 ? 'top of the outer strip above the disc edge' : 'top of the outer strip below the disc edge', ''],
      ['stress', `${fmt(stress)}<small>MPa</small>`, lim.fatigue ? `peak bending, of the ${lim.fatigue} fatigue rule · ${S.P.material}` : '', hueFor(stress, lim.fatigue)],
      ['torque', `${fmt(torque == null ? null : torque * 1000)}<small>mN·m</small>`, lim.torque ? `the busier drum, of ${fmt(lim.torque * 1000)} (motor ${fmt(S.limitNm * 1000)})` : '', hueFor(torque, lim.torque)],
      ['overlap', `${fmt(deep, 1)}<small>mm</small>`, lim.overlap ? `strips into each other, ${lim.overlap} counts as through` : '', hueFor(deep, lim.overlap)],
    ];
    el.innerHTML = `<div class="reads">${R.map(([l, v, of, h]) => `<div class="read ${h}"><span class="label">${l}</span><div class="v ${h === 'busy' ? 'busy' : ''}">${v}</div><div class="of">${esc(of)}</div></div>`).join('')}</div>`;
  },
};
