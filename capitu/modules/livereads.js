// modules/livereads.js · the readouts of the built mechanism, as the firmware reports them (through the bridge), apart from the sim's
// readouts: the two do not carry the same data. Values only, no limits and no hue (no sim limit applies to a measured motor).
export default {
  id: 'livereads', name: 'live readouts', live: null,
  paint(el, ctx) {
    const { esc, fmt, hw } = ctx, s = hw.last, st = s && s.status;
    if (!hw.on) { el.innerHTML = '<p class="help">switch to LIVE in the bar to read the mechanism.</p>'; return; }
    if (!hw.linked) { el.innerHTML = '<p class="help">unlinked from the mechanism.</p>'; return; }
    if (!hw.ok) { el.innerHTML = `<p class="help">${hw.tr === 'gimlink' ? `no GimLink at ${esc(hw.gl.where)}. Start the bridge: ${esc(hw.gl.start)}` : `no bridge at ${esc(hw.bridge)}.`}</p>`; return; }
    if (!s.online || !st) { el.innerHTML = '<p class="help">the mechanism is not answering.</p>'; return; }
    const card = (label, v, unit, of) => `<div class="read"><span class="label">${label}</span><div class="v">${v}${unit ? `<small>${unit}</small>` : ''}</div><div class="of">${of || ''}</div></div>`;
    const motor = (k, m) => {
      const gap = m.to != null ? m.to - m.deg : null;
      return card(`${k} · angle`, fmt(m.deg, 1), '°', `payout · ${esc(m.word)}`) + card(`${k} · target`, fmt(m.to, 1), '°', gap == null ? '' : `${fmt(gap, 1)}° to go`) +
        card(`${k} · current`, m.ma, 'mA', m.cap != null ? `cap ${m.cap} · hold ${m.hold}` : '') + card(`${k} · temperature`, m.c < 0 ? '—' : m.c, m.c < 0 ? '' : '°C', (m.c < 0 ? 'not reported by the drivers · ' : '') + (m.speed != null ? `speed ${m.speed} · swing ${m.swing}` : `swing ${m.swing}`));
    };
    el.innerHTML = `<div class="reads">${motor('A', st.a)}${motor('B', st.b)}${card('supply', st.v > 0 ? fmt(st.v, 1) : '—', st.v > 0 ? 'V' : '', `${esc(s.word)}`)}${card('link', fmt(s.ago, 1), 's', `${esc(s.ip || '')} · firmware ${esc(st.fw || '')}`)}</div>`;
  },
};
