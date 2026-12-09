// bring-up · the asks in order: one is lit; a reading outside its band keeps it lit until it is read again or accepted
export default {
  id: 'bringup', name: 'bring-up', stages: ['gambiarra'],
  paint(el, ctx) {
    const { B, esc, fold, closed, nextStep, missing, verdict, sel, select, hue } = ctx;
    const { rd } = fold(), nx = nextStep();
    let h = '';
    B.steps.forEach((s, i) => {
      const r = rd[s.id], v = verdict(s, r);
      const cls = closed(s) ? 'done' : v === 'bad' ? 'off' : (nx && nx.id === s.id) ? 'next' : 'wait';
      const on = sel && sel.kind === 'step' && sel.id === s.id;
      const val = r ? `<span class="n ${hue(v)}">${esc(r.value)}${s.unit ? ' ' + esc(s.unit) : ''}</span>`
                    : `<span class="n">${s.expect ? esc(s.expect.join('–')) + ' ' + esc(s.unit || '') : ''}</span>`;
      const wait = missing(s).length && !closed(s) ? `<span class="sub2">needs ${esc(missing(s).map(p => p.name.split(',')[0]).join(', '))}</span>` : '';
      h += `<div class="r${on ? ' sel' : ''}${cls === 'wait' ? ' quiet' : ''}" data-step="${s.id}"><span class="sq ${cls}"></span><span class="nm wrap">${i}. ${esc(s.ask)}</span>${val}${wait}</div>`;
    });
    el.innerHTML = h;
    el.querySelectorAll('[data-step]').forEach(r => r.onclick = () => select({ kind: 'step', id: r.dataset.step }));
  },
};
