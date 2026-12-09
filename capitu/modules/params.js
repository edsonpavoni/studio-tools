// modules/params.js · the typed parameters as controls, a line of help under each, provenance behind a tap (always shown in build);
// a change is a what-if: the module calls ctx.changed() and the shell does the rest (keep · fork · drop) (MODULES.md)
const openProv = new Set();
export default {
  id: 'params', name: 'params', live: null,
  paint(el, ctx) {
    const { S, MATS, esc, changed, repaint } = ctx;
    const sim = S.sim, build = S.phase === 'build';
    const fromLine = (p) => {
      const f = p.from || 'assumed', cls = /^fact:/.test(f) ? 'measured' : /^(intent|design|choreography|rule)$/.test(f) || /^(part|studio):/.test(f) ? f.split(':')[0] : f;
      return `<div class="from" ${build || openProv.has(p.id) ? '' : 'hidden'}><span class="f ${cls}">${esc(f)}</span>${p.words ? ` · <i>“${esc(p.words)}”</i>${p.who ? ` ${esc(p.who)}` : ''}${p.at ? `, ${esc(p.at)}` : ''}` : ''}${p.source ? ` · ${esc(p.source)}` : ''}${p.provisional ? ` · <span class="warn">provisional</span>: ${esc(p.provisional)}` : ''}${p.note && !p.provisional ? ` · ${esc(p.note)}` : ''}</div>`;
    };
    const row = (p) => {
      const v = S.P[p.id], ch = JSON.stringify(v) !== JSON.stringify(S.base[p.id]) ? 'changed' : '';
      let ctl = '';
      if (p.kind === 'number') ctl = `<input type="range" min="${p.min}" max="${p.max}" step="${p.step || 1}" value="${v}" data-p="${p.id}">`;
      else if (p.kind === 'list') ctl = `<div class="lst">${v.map((x, i) => `<input type="number" inputmode="decimal" value="${x}" min="${p.min}" max="${p.max}" step="${p.step || 1}" data-p="${p.id}" data-i="${i}">`).join('')}</div>`;
      else if (p.kind === 'bool') ctl = `<div class="seg"><button data-p="${p.id}" data-set="true" class="${v ? 'on' : ''}">yes</button><button data-p="${p.id}" data-set="false" class="${v ? '' : 'on'}">no</button></div>`;
      else if (p.kind === 'choice') ctl = `<div class="seg">${(p.options || []).map((o) => `<button data-p="${p.id}" data-set="${esc(o)}" class="${o === v ? 'on' : ''}">${esc(o)}</button>`).join('')}</div>`;
      const shown = p.kind === 'list' ? v.join(' · ') : p.kind === 'bool' ? (v ? 'yes' : 'no') : String(v);
      return `<div class="prm ${ch}" data-row="${p.id}"><span class="w">${esc(p.what)}</span><span class="v">${esc(shown)}${p.unit ? `<small>${esc(p.unit)}</small>` : ''}</span>${ctl}${p.help ? `<div class="help">${esc(p.help)}</div>` : ''}${fromLine(p)}</div>`;
    };
    const mats = Object.keys(MATS);
    const mat = `<div class="matrow"><span class="label">material · ${sim.material && sim.material.pinned && S.P.material === sim.material.family ? 'pinned to ' + esc(sim.material.pinned) : 'extrapolated, a family'}</span>
      <div class="seg" style="flex-wrap:wrap;gap:4px 0">${mats.map((m) => `<button data-mat="${m}" class="${m === S.P.material ? 'on' : ''}">${m}</button>`).join('')}</div>
      <div class="help">${MATS[S.P.material] ? `${esc(MATS[S.P.material].name)} · E ${MATS[S.P.material].E} GPa · ρ ${MATS[S.P.material].rho} · fatigue ${MATS[S.P.material].fatigue} MPa · ${esc(MATS[S.P.material].sure)}` : ''}</div></div>`;
    el.innerHTML = sim.params.map(row).join('') + mat;
    el.querySelectorAll('input[type=range]').forEach((i) => { i.oninput = () => { S.P[i.dataset.p] = +i.value; i.closest('.prm').querySelector('.v').firstChild.textContent = i.value; }; i.onchange = () => changed(); });
    el.querySelectorAll('.lst input').forEach((i) => { i.onchange = () => { S.P[i.dataset.p][+i.dataset.i] = +i.value; changed(); }; });
    el.querySelectorAll('.seg button[data-p]').forEach((b) => { b.onclick = () => { const p = sim.params.find((x) => x.id === b.dataset.p); S.P[p.id] = p.kind === 'bool' ? b.dataset.set === 'true' : b.dataset.set; changed(); }; });
    el.querySelectorAll('button[data-mat]').forEach((b) => { b.onclick = () => { S.P.material = b.dataset.mat; changed(); }; });
    el.querySelectorAll('.prm .w').forEach((w) => { w.onclick = () => { const id = w.closest('.prm').dataset.row; openProv.has(id) ? openProv.delete(id) : openProv.add(id); repaint('params'); }; });
  },
};
