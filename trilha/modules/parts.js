// parts · what the bench needs, grouped by what it asks of Edson: buy (stops the bench) · on its way · check (in the studio?) · have
export default {
  id: 'parts', name: 'parts', stages: ['gambiarra'],
  paint(el, ctx) {
    const { B, esc, partState, sel, select, hue } = ctx;
    const groups = [['buy', 'to buy'], ['ordered', 'on its way'], ['check', 'to check · in the studio?'], ['have', 'on the bench']];
    let h = '';
    for (const [k, title] of groups) {
      const ps = B.parts.filter(p => partState(p) === k);
      if (!ps.length) continue;
      h += `<div class="lab">${title}<span class="meta ${hue(k)}">${ps.length}</span></div>`;
      for (const p of ps) {
        const on = sel && sel.kind === 'part' && sel.id === p.id;
        h += `<div class="r${on ? ' sel' : ''}" data-part="${p.id}"><span class="sq ${k}"></span><span class="nm">${esc(p.name)}</span><span class="n">×${p.qty}</span><span class="sub2">${esc(p.role)}</span></div>`;
      }
    }
    el.innerHTML = h;
    el.querySelectorAll('[data-part]').forEach(r => r.onclick = () => select({ kind: 'part', id: r.dataset.part }));
  },
};
