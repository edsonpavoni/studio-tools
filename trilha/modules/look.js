// look · everything the library knows about the selected thing, in the order Edson works (Oct 27 14:34: "I go into the
// component, take a look, then search on images, see one diagram or pin out, then open in the browser and consult as I go"):
// his own photo first, then the pinout and the drawings large (each opens full size in a new tab, to keep open while working),
// how it is wired on this bench, the facts, the links, and an image search for what the library does not have yet.
// Cards live in studio/trilha/library/<id>/card.json; a bench part names its card with "lib".
const cache = {};
const url = (id, src) => /^(https?:)?\/\//.test(src) || src.startsWith('/') ? src : `/library/${id}/${src}`;
function card(id, done) {
  if (cache[id] !== undefined) return cache[id] === 'loading' ? null : cache[id];
  cache[id] = 'loading';
  fetch(`/library/${id}/card.json`, { cache: 'no-store' }).then(r => r.ok ? r.json() : null).catch(() => null)
    .then(c => { cache[id] = c; done(); });
  return null;
}
const img = (id, p, esc, cls = '') => `<a class="lk ${cls}" href="${esc(url(id, p.src))}" target="_blank" rel="noopener"><img src="${esc(url(id, p.src))}" alt="" loading="lazy"><span>${esc(p.cap || '')}</span></a>`;

export default {
  id: 'look', name: 'look', stages: ['gambiarra'],
  paint(el, ctx) {
    const { B, esc, sel, nextStep } = ctx;
    const again = () => { if (el.isConnected) this.paint(el, ctx); };
    const s = sel || (() => { const nx = nextStep(); return nx ? { kind: 'step', id: nx.id } : null; })();
    if (!s) { el.innerHTML = `<p class="note">Tap a part, a wire or an ask.</p>`; return; }
    const partOf = id => B.parts.find(p => p.id === id);
    const modOf = pid => B.modules.find(m => m.part === pid);

    if (s.kind === 'part') {
      const p = partOf(s.id), id = p.lib;
      if (!id) { el.innerHTML = `<h2>${esc(p.name)}</h2><p class="note">No library card yet.</p>`; return; }
      const c = card(id, again);
      if (!c) { el.innerHTML = `<h2>${esc(p.name)}</h2><p class="note">${cache[id] === null ? 'No library card yet.' : 'reading the library…'}</p>`; return; }
      const m = modOf(p.id);
      const used = m ? B.wires.filter(w => w.from.startsWith(m.id + '.') || w.to.startsWith(m.id + '.')).map(w => {
        const mine = w.from.startsWith(m.id + '.') ? w.from : w.to, other = mine === w.from ? w.to : w.from;
        const pin = m.pins.find(x => x.id === mine.split('.')[1]); const om = B.modules.find(x => x.id === other.split('.')[0]); const op = om && om.pins.find(x => x.id === other.split('.')[1]);
        return `<div class="kvl"><i>${esc(pin ? pin.label || pin.id : mine)}</i><span>→ ${esc(om ? om.name : other)} · ${esc(op ? op.label || op.id : '')} <span class="faint">${esc(w.net)}</span></span></div>`;
      }).join('') : '';
      let h = `<h2>${esc(c.name)}</h2>`;
      if (c.photos && c.photos.length) h += img(id, c.photos[0], esc, 'big') + (c.photos.length > 1 ? `<div class="thumbs">${c.photos.slice(1).map(x => img(id, x, esc)).join('')}</div>` : '');
      else h += `<p class="note">No photo of ours yet: send one from the iPhone (DtMF › trilha).</p>`;
      if (c.pinout && c.pinout.length) h += `<div class="lab">pinout · drawings<span class="meta">tap to open</span></div>` + c.pinout.map(x => img(id, x, esc, 'big')).join('');
      if (used) h += `<div class="lab">on this bench</div>${used}`;
      if (c.facts && c.facts.length) h += `<div class="lab">facts</div>` + c.facts.map(([k, v]) => `<div class="kvl"><i>${esc(k)}</i><span>${esc(v)}</span></div>`).join('');
      const links = [...(c.links || []), { t: 'search images: ' + (c.search || c.name), url: 'https://www.google.com/search?tbm=isch&q=' + encodeURIComponent(c.search || c.name) }];
      h += `<div class="lab">open</div>` + links.map(l => `<a class="ln" href="${esc(url(id, l.url))}" target="_blank" rel="noopener">${esc(l.t)} ↗</a>`).join('');
      el.innerHTML = `<div class="look">${h}</div>`;
      return;
    }

    // a wire or an ask: the pictures of what it touches, small, one under the other
    let ids = [], title = '', sub = '';
    if (s.kind === 'wire') {
      const w = B.wires[s.id];
      const ends = [w.from, w.to].map(r => B.modules.find(m => m.id === r.split('.')[0]));
      ids = ends.map(m => m && m.part && partOf(m.part)).filter(Boolean);
      title = w.net; sub = [w.from, w.to].map((r, i) => { const m = ends[i]; const pn = m && m.pins.find(x => x.id === r.split('.')[1]); return `${m ? m.name : r} · ${pn ? pn.label || pn.id : ''}`; }).join('  →  ');
    } else {
      const st = B.steps.find(x => x.id === s.id);
      ids = (st.needs || []).map(partOf).filter(Boolean); title = st.ask; sub = 'what this ask touches';
    }
    let h = `<h2 class="ask">${esc(title)}</h2><p class="sub">${esc(sub)}</p>`;
    for (const p of ids) {
      const c = p.lib && card(p.lib, again);
      const pic = c && ((c.pinout && c.pinout[0]) || (c.photos && c.photos[0]));
      h += `<div class="lab">${esc(p.name)}</div>` + (pic ? img(p.lib, pic, esc, 'big') : `<p class="note">${c === null && p.lib && cache[p.lib] === 'loading' ? 'reading…' : 'no picture yet'}</p>`);
    }
    el.innerHTML = `<div class="look">${h}</div>`;
  },
};
