// modules/presets.js · the presets, the long list (Edson 14:00 · 14:41): the row above the stage switches; here they are named, dropped,
// made into a version, or made from one. Naming is never a step: a preset is born with its number; the name is an appendix, any time.
export default {
  id: 'presets',
  name: 'presets',
  live: null,
  paint(el, ctx) {
    const { S, esc, pre } = ctx;
    if (el.contains(document.activeElement) && document.activeElement.tagName === 'INPUT') return;   // never repaint under a typing finger
    const ps = pre.list().slice().reverse(), on = pre.active(), vs = S.sim.versions || [];
    el.innerHTML = `<div class="prsave"><button data-save>save the bench as preset</button>
      ${vs.length ? `<span class="from">from a version ${vs.map((v) => `<button data-fromv="${esc(v.v)}">${esc(v.v)}</button>`).join('')}</span>` : ''}</div>`
      + (ps.length ? ps.map((p) => { const d = pre.diff(pre.P(p)), r = pre.result(p);
        return `<div class="prs ${p.n === on ? 'on' : ''}" data-n="${p.n}" style="${pre.hue(p.n)}"><span class="k">${p.n}</span><input value="${esc(p.name || '')}" placeholder="add a name">
          <span class="d">${esc(d.join(' · ') || 'as the version')}<br>${esc(r.text)} · ${esc(String(p.at || '').slice(11, 16))}</span>
          <span class="acts">${p.n === on ? '<button disabled>on the stage</button>' : '<button class="go" data-load>show</button>'}<button data-ver>make it a version</button><button data-drop>drop</button></span></div>`; }).join('')
      : `<p class="empty">none yet · play, then save the bench: it gets a number, the name can come later</p>`);
    el.querySelector('[data-save]').onclick = () => pre.save();
    el.querySelectorAll('[data-fromv]').forEach((b) => b.onclick = () => pre.fromVersion(b.dataset.fromv));
    el.querySelectorAll('.prs').forEach((row) => {
      const n = +row.dataset.n, inp = row.querySelector('input'), q = (s) => row.querySelector(s);
      inp.onchange = () => pre.name(n, inp.value); inp.onkeydown = (e) => { e.stopPropagation(); if (e.key === 'Enter') inp.blur(); };
      if (q('[data-load]')) q('[data-load]').onclick = () => pre.load(n);
      q('[data-ver]').onclick = () => pre.toVersion(n);
      q('[data-drop]').onclick = () => pre.drop(n);
    });
  },
};
