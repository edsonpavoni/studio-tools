// open · the questions the bench cannot answer yet (each one decides a wire, an ID or a part)
export default {
  id: 'open', name: 'open', stages: ['gambiarra'],
  paint(el, ctx) {
    const { B, esc } = ctx;
    el.innerHTML = (B.open || []).map(o => `<div class="r quiet"><span class="sq check"></span><span class="nm wrap">${esc(o.text)}</span><span class="n"></span></div>`).join('')
      || `<p class="note">Nothing open.</p>`;
  },
};
