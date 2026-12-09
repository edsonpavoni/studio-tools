// detail · the form the decision needs (cravado's inspector): a part (have · check · buy · ordered, where to buy),
// a wire (its net, from → to), an ask (one reading, a keypad, the band; outside it: read again or accept)
let entry = '';
export default {
  id: 'detail', name: 'detail', stages: ['gambiarra'],
  paint(el, ctx) {
    const { B, esc, partState, fold, closed, nextStep, missing, verdict, sel, post, select, hue } = ctx;
    const s = sel || (() => { const b = B.parts.find(p => partState(p) === 'buy'); const nx = nextStep(); return nx ? { kind: 'step', id: nx.id } : b ? { kind: 'part', id: b.id } : null; })();
    let h = '';
    if (!s) { el.innerHTML = `<p class="note">Tap a part, a wire or an ask.</p>`; return; }
    if (s.kind === 'part') {
      const p = B.parts.find(x => x.id === s.id), k = partState(p);
      h += `<div class="lab">part<span class="meta ${hue(k)}">${k}</span></div><h2>${esc(p.name)}</h2><p class="sub">${esc(p.role)} · ×${p.qty}</p>`;
      if (p.warn) h += `<p class="warnline">${esc(p.warn)}</p>`;
      h += `<div class="acts">` + ['have', 'check', 'buy', 'ordered'].map(v => `<button class="act${v === k ? ' on' : ''}" data-state="${v}">${v}</button>`).join('') + `</div>`;
      h += `<p class="note">${esc(p.source)}</p>`;
      if (p.buy && k !== 'have') {
        h += `<div class="lab">where · fastest to Brooklyn<span class="meta">Oct 27</span></div>`;
        for (const b of p.buy) h += `<div class="buyrow"><span class="p">${esc(b.price)}</span>${esc(b.name)}<span class="w">${esc(b.when)} · ${esc(b.note)}</span></div>`;
        h += `<p class="note">Payment is always Edson's tap. Mark "ordered" when it is.</p>`;
      }
    } else if (s.kind === 'wire') {
      const w = B.wires[s.id];
      const end = ref => { const [mi, pi] = ref.split('.'); const m = B.modules.find(x => x.id === mi); const pn = m.pins.find(x => x.id === pi); return `${m.name} · ${pn.label || pn.id}`; };
      h += `<div class="lab">wire<span class="meta">${esc(w.kind)}</span></div><h2>${esc(w.net)}</h2><p class="sub">${esc(end(w.from))} → ${esc(end(w.to))}</p>`;
      if (w.maybe) h += `<p class="warnline">Only if the CAN board does not carry its own 120 Ω and the bus reads ≈120 Ω instead of ≈60.</p>`;
      if (w.kind === 'setup') h += `<p class="note">Setup only: the settings menu over RS485. It never drives the motor.</p>`;
    } else {
      const st = B.steps.find(x => x.id === s.id), r = fold().rd[st.id], v = verdict(st, r), miss = missing(st);
      h += `<div class="lab">ask ${B.steps.indexOf(st)}<span class="meta">${closed(st) ? 'closed ' + esc(r.at.slice(11, 16)) : v === 'bad' ? 'outside the band' : 'open'}</span></div><h2 class="ask">${esc(st.ask)}</h2>`;
      if (miss.length) h += `<p class="warnline">needs ${esc(miss.map(p => p.name).join(', '))} (${esc(miss.map(p => partState(p)).join(', '))})</p>`;
      if (st.expect) h += `<p class="note">expect ${esc(st.expect[0])}–${esc(st.expect[1])} ${esc(st.unit || '')}</p>`;
      if (v === 'bad') h += `<p class="warnline ${hue('bad')}">${esc(r.value)} ${esc(st.unit || '')} is outside the band. Fix and read again, or accept it.</p><div class="acts"><button class="act" data-accept>accept anyway</button></div>`;
      if (st.options) h += `<div class="acts">` + st.options.map(o => `<button class="act${r && r.value === o ? ' on' : ''}" data-opt="${esc(o)}">${esc(o)}</button>`).join('') + `</div>`;
      else h += `<div class="val${entry ? '' : ' empty'}">${entry || (r ? esc(r.value) : '—')} <small>${esc(st.unit || '')}</small></div>
        <div class="pad">` + ['7', '8', '9', '⌫', '4', '5', '6', '−', '1', '2', '3', '.', '0'].map(k => `<button data-k="${k}">${k}</button>`).join('') + `</div>
        <button class="okb" data-ok ${entry && !isNaN(parseFloat(entry.replace('−', '-'))) ? '' : 'disabled'}>ok</button>`;
      h += `<p class="proves">proves: ${esc(st.proves)}${st.not ? `<br><i>does not prove: ${esc(st.not)}</i>` : ''}</p>`;
    }
    el.innerHTML = h;
    const next = () => { const nx = nextStep(); if (nx) select({ kind: 'step', id: nx.id }); };
    el.querySelectorAll('[data-state]').forEach(b => b.onclick = () => post({ type: 'state', target: s.id, value: b.dataset.state }));
    el.querySelectorAll('[data-opt]').forEach(b => b.onclick = () => post({ type: 'reading', target: s.id, value: b.dataset.opt }).then(next));
    el.querySelectorAll('[data-accept]').forEach(b => b.onclick = () => post({ type: 'note', target: s.id, value: 'accepted', words: 'outside the band, accepted by Edson' }).then(next));
    el.querySelectorAll('[data-k]').forEach(b => b.onclick = () => {
      const k = b.dataset.k;
      if (k === '⌫') entry = entry.slice(0, -1);
      else if (k === '−') entry = entry.startsWith('−') ? entry.slice(1) : '−' + entry;
      else if (!(k === '.' && entry.includes('.'))) entry += k;
      this.paint(el, ctx);
    });
    const ok = el.querySelector('[data-ok]');
    if (ok) ok.onclick = () => { const v = parseFloat(entry.replace('−', '-')); entry = ''; post({ type: 'reading', target: s.id, value: v }).then(next); };
  },
  busy() { return !!entry; },   // the shell skips its 5 s catch-up while a number is being typed
};
