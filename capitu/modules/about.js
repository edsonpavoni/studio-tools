// modules/about.js · the words: what is simulated, how, the orbit, the material, the limits, the engine, the versions (MODULES.md)
export default {
  id: 'about', name: 'about', live: null,
  paint(el, ctx) {
    const { S, C, MATS, esc, fmt, verOf, current, HZ } = ctx;
    const sim = S.sim, e = sim.engine || {}, mat = MATS[S.P.material];
    const dur = C.rows[C.rows.length - 1][0];
    el.innerHTML = `<div class="about">
      <p><b>${esc(sim.what || sim.name)}</b></p>
      ${sim.how ? `<p>${esc(sim.how)}</p>` : ''}
      <span class="label">the orbit</span><p>${esc(C._doc || '')} <b>${C.rows.length} frames at ${HZ()} Hz, ${fmt(dur, 1)} s</b>: ${(C.phases || []).map((p) => `${p.phase} ${fmt(p.t1 - p.t0, 1)} s`).join(' · ')}.</p>
      <span class="label">material</span><p>${mat ? `<b>${esc(S.P.material)}</b>, ${esc(mat.name)}: E ${mat.E} GPa, ρ ${mat.rho} kg/m³, fatigue ${mat.fatigue} MPa (${esc(mat.sure)}). ` : ''}${sim.material && sim.material.pinned ? `Pinned to ${esc(sim.material.pinned)} on cravado's shelf.` : 'Extrapolated from the family; pin it to a bought roll when the project gets serious.'}</p>
      <span class="label">limits</span><div class="kvl">${(sim.limits || []).map((l) => `<i>${esc(l.id)} ${l.value} ${esc(l.unit || '')}</i><span>${esc(l.what)} · ${esc(l.source || l.from || '')}${l.sure ? ` (${esc(l.sure)})` : ''}${l.waived ? ` · <b>waived</b> by ${esc(l.waived.who)}, ${esc(l.waived.at)}: ${esc(l.waived.why)}` : ''}</span>`).join('')}</div>
      ${(sim.provisional || []).length ? `<span class="label">provisional</span><p>${sim.provisional.map(esc).join(' · ')}</p>` : ''}
      <span class="label">engine</span><p><b>${esc(e.id)}</b> · ${esc(e.module)} · ${esc(e.model || '')}</p>
      <span class="label">versions</span><div class="kvl">${(sim.versions || []).slice().reverse().map((v) => `<i>${esc(v.v)}${v.v === current() ? ' ·' : ''}</i><span>${esc(v.note || '')} <span class="faint">${esc(String(v.at || '').slice(0, 16))}</span></span>`).join('')}</div>
      ${sim.note ? `<span class="label">note</span><p>${esc(sim.note)}</p>` : ''}
    </div>`;
  },
};
