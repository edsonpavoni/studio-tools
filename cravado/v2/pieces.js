/* pieces.js · the project page's order for its pieces (cravado 2.5, 2026-12-24; reviewed 2026-12-26): the grouped parts panel and the pieces
   page. The study Edson approved ("looks good on the ipad. we can implement for sure"): system/optimize/cravado-2.5/panel/.

   It reads what an assembly already carries and holds no project's rules:
     group      the panel's group (steel, peroba, hardware…)            size_mm    "30 × 90 × 1200": sizes, one-offs, listed against drawn
     material   shown on the card                                       make       cut | print | engrave = a piece to make · buy = a fixing
     mark       the piece's own letter or mark (the jirau's VG2)        count      how many one item stands for
     visible    false = it starts hidden                                places     one shape in several places: counted that many times
   size_mm is section first, length last. An optional kinds.json beside the assembly folders names the kinds: letters, titles, and a rule on
   the piece's name (see the kitchen's); cuts_in names the groups that are cut, where a drawn notch also touches what passes through it.
   With neither group nor mark there is nothing to order: sorted is false, and the page keeps its plain list.

   What cannot be read is said on the page (M.trouble, a card's "check"), never guessed and never left out: people cut from these numbers.
   The viewer owns the selection (viz.js: 1 lights the piece with its screws and cuts · 2 alone, framed · 3 back). This file only asks for it. */
import { weld } from '../fastgeo.js';

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const fmt = (n) => String(+n.toFixed(3));                       // as it was listed: 0.127 is not 0.1
const cap = (s) => s ? s[0].toUpperCase() + s.slice(1) : s;
const up = (a, b) => a - b;
const CUT = /counterbore|notch|rebate|drill on site/i;            // drawn helpers that show what is taken away
const COLORS = { bone: '#4a4742', ash: '#8a867e', quiet: '#8a867e', ink: '#e8e4dc', accent: '#8a6420' };
const paint = (c) => COLORS[c] || (/^(#[0-9a-f]{3,8}|[a-z]+|(rgb|hsl)a?\([\d.,%\s/]+\))$/i.test(c || '') ? c : COLORS.bone);
const sum = (l, f) => l.reduce((n, x) => n + f(x), 0);
function tally(l, key, n = () => 1) { const m = new Map(); for (const x of l) m.set(key(x), (m.get(key(x)) || 0) + n(x)); return [...m]; }

/** "30 × 90 × 1200" → [30, 90, 1200], or a reason it cannot be read */
function readSize(text) {
  const t = String(text).replace(/\([^)]*\)/g, ' ').trim(), no = (odd) => ({ dims: [], odd });
  if (/\(\s*(?:\d+\s*[x×]|[x×]\s*\d+)\s*\)/i.test(text)) return no('a count beside the size: write it in "count"');
  if (!String(text).trim() || /^×\s*\d+$/.test(t)) return no('');       // "×4 (sizes per catalogue)": how many, not a size
  if (/(^|[^\d.,])[1-9]\d{0,2}[.,]\d{3}(?!\d)/.test(t)) return no('thousands or decimals?');   // "1.200" is 1200 to one hand and 1.2 to another
  const got = t.split(/[×x*]/i).map((x) => x.trim().match(/^(?:Ø|[LHW](?=[\s\d]))?\s*(\d+(?:[.,]\d+)?)\s*(?:mm)?$/i));       // anything else in it (cm, a slash, a space inside a number) is said, not guessed
  if (got.length > 3 || got.some((m) => !m)) return no(/\d/.test(t) ? 'not a section × length in mm' : 'no size in it');
  const dims = got.map((m) => parseFloat(m[1].replace(',', '.'))), dia = got.findIndex((m) => /^Ø/i.test(m[0])); if (dims.some((n) => !(n > 0))) return no('no size in it');
  if (dia >= 0 && dims.length === 1) return no('a Ø without a length'); return { dims, odd: '', round: dia >= 0 ? dims[dia] : 0 };       // round: the Ø number itself
}
/** section and length, as a saw needs them. Two numbers (15 × 1195) are a sheet or a strip: its other side comes from the drawing, when the
    drawing is one piece and is not itself in doubt; known: false when there is none to ask. All the numbers listed are always in sec + long */
function asSawn(p) {
  const d = p.dims, s = d.slice().sort(up); if (s.length < 2) return { sec: [], long: s[0] || 0, area: 0, known: true };
  if (p.round) { const rest = d.slice(); rest.splice(d.indexOf(p.round), 1); rest.sort(up); return { sec: [p.round, ...rest.slice(0, -1)], long: rest[rest.length - 1], area: 0, known: true, round: true }; }      // a bar Ø × length, a tube Ø × wall × length
  let t = s; if (s.length === 2) {
    if (!p.size || p.differs || !p.alone) return { sec: [s[0]], long: s[1], area: 0, known: false };
    const other = Math.abs(s[1] - p.size[2]) <= Math.abs(s[1] - p.size[1]) ? p.size[1] : p.size[2]; if (other <= s[0] + 0.75) return { sec: [s[0]], long: s[1], area: 0, known: true };
    t = [s[0], other, s[1]].sort(up);
  }
  if (t[1] > t[0] * 6) return { sec: t.slice(0, 2), long: t[2], area: t[1] * t[2] / 1e6, known: true };        // a sheet
  // the length is the last number of a listing that starts with its section (a block 40 × 90 × 60 is 60 long); written another way round, the largest
  return d.length === 3 && d[0] <= d[1] && d[1] < d[2] * 8 ? { sec: d.slice(0, 2), long: d[2], area: 0, known: true } : { sec: t.slice(0, 2), long: t[2], area: 0, known: true };
}
const secOf = (p) => { const x = asSawn(p); return (x.round ? 'Ø' : '') + x.sec.map(fmt).join(' × '); };
const HOLD = [/\b(?:not|nothing (?:\w+ ){0,3}?(?:is|are)) (?:(?:yet|ready|released|cleared|approved) )*(?:for|to(?: be)?) (?:cut(?:ting)?|production|fabrication|manufactur\w*|fabricated|produced)\b/, /\b(?:do not|don't|never) (?:use (?:this |it )?for )?(?:cut(?:ting)?|make|build|fabricat\w*|produce|production)\b(?= ?(?:$|[.,:;!]|(?:anything|any|it|this|these|from|yet|until|before|now)\b)|.*\b(?:until|before|yet)\b)/,
  /^\W*(?:[\w ]{0,20}: )?(?:please )?(?:do not|don't|never) (?:cut|fabricate|build)\b(?! (?:the |into |through )(?:post|wall|floor|ceiling|plaster)\b)/, /\b(?:quote|quotation|budget) only\b/, /\bnao (?:\w+ ){0,3}?(?:cort(?:ar|e)|fabricar|produzir|producao|fabricacao)\b/, /\bproibido (?:cortar|produzir|fabricar)\b/, /\bso (?:para|p\/) orcamento\b/];
const plainly = (t) => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/’/g, "'").toLowerCase();
/** the sentences that say a version is not to be cut: always on the page, above any number. They come from its own "hold", from its notes in both
    languages, and from the notes of the versions whose drawings it shows (full.borrowed) */
export const holds = (full) => {
  const out = [], add = (t, who) => { t = (who ? who + ': ' : '') + t; if (!out.includes(t)) out.push(t); };
  for (const [f, who] of [[full || {}, ''], ...((full && full.borrowed) || []).map((b) => [b, b.id])]) {
    if (f.hold) add(typeof f.hold === 'string' ? f.hold : 'NOT FOR CUTTING', who);
    const n = out.length; for (const note of [f.note, f.note_pt]) if (out.length === n) for (const t of String(note || '').replace(/\s+/g, ' ').replace(/([.;!?])\s/g, '$1\n').split('\n')) { const x = plainly(t); if (!/\b(?:no longer|not any more|ja nao)(?: \w+){0,2} (?:not|nao)\b/.test(x) && HOLD.some((re) => re.test(x))) add(t, who); }
  }
  return out.slice(0, 3);
};
/** "×9" at the end of a name or before a " · ": how many. 40×40, 40 × 40 and ×400×60 are sizes */
const howMany = (name) => { const m = name.match(/(?:^|\s)×(\d+)\s*(?=$|[·(])/) || name.match(/[^\d\s]\s+×\s+(\d+)\s*(?=$|[·(])/); return m && !/(?:^|\s)(?:[ØM]?[\d.,]+\s*(?:mm|cm|m)?|mm|cm)$/i.test(name.slice(0, name.indexOf('×', m.index)).trimEnd()) ? m : null; };      // "40 mm × 1200", "40 ×40", "M6 ×70" are sizes too
const uncount = (t) => { t = t.replace(/\s+×\s*\?\s*$/, ''); const m = howMany(t); return m && /^\D*\d+\s*$/.test(t.slice(t.indexOf('×', m.index))) ? t.slice(0, t.indexOf('×', m.index)).trimEnd() : t; };

/** the assembly in order: groups → kinds → pieces, with the counts */
export function order(full, rules) {
  const raw = (full.items || []).filter((x) => x && typeof x === 'object'), grouped = raw.some((i) => i.group), marked = raw.some((i) => i.mark), trouble = [];
  const names = (rules && rules.groups) || {}, kinds = [];
  for (const k of ((rules && Array.isArray(rules.kinds) && rules.kinds) || []).filter((x) => x && typeof x === 'object')) {
    try { kinds.push({ ...k, title: String(k.title || k.mark || ''), mark: k.mark ? String(k.mark) : null, re: new RegExp(k.name || ''), eachRe: k.each && new RegExp(k.each.replace(/\(\\d\)/g, '(\\d+)')) }); }
    catch (e) { trouble.push(`kinds.json: the rule for ${k.title || k.mark || 'a kind'} cannot be read`); }
  }
  const seen = {}, items = [], ran = {};         // "hinge 1", "hinge 2" are hinges; "× 70", "× 40", "angle 200", "angle 300" are other things
  for (const x of raw) { const m = String(x.name ?? '').split(' · ')[0].match(/^(.*\S)\s+(\d+)$/); if (m) (ran[m[1]] = ran[m[1]] || new Set()).add(+m[2]); }
  const running = (t) => { const m = t.match(/^(.*\S)\s+(\d+)$/), l = m && !/(?:×|\sx)$/.test(m[1]) && ran[m[1]]; return l && Math.max(...l) <= l.size * 2 + 1 ? m[1] : t; };
  raw.forEach((x, i) => {
    const id = (full.items || []).indexOf(x, i), name = String(x.name ?? x.file ?? `piece ${id + 1}`), group = x.group ? String(x.group).replace(/\|/g, '/') : '', mark = x.mark ? String(x.mark) : '';
    seen[name] = (seen[name] || 0) + 1;
    const size = readSize(x.size_mm || ''), said = Number(x.count), places = Array.isArray(x.places) ? x.places.length : 0;
    const p = { id, name, raw: String(x.name ?? ''), round: size.round, tag: `${name}#${seen[name]}`, color: paint(x.color), listed: x.size_mm ? String(x.size_mm) : '', dims: size.dims, odd: size.odd, material: String(x.material || ''), note: String(x.note || ''),
                status: x.kind === 'part' ? x.status : x.shelf && x.shelf.flag ? 'amber' : '', drawn: !!(x.url || x.part), opens: x.kind === 'studio' || !!(x.rows && x.rows.length), show: x.visible !== false, count: said > 0 ? said : places || 1, placed: !(said > 0) && places > 1 };
    if (x.count !== undefined && !(said > 0)) p.odd = `count "${x.count}" cannot be read`;
    const scale = /^escala humana/i.test(name);
    p.group = group || (scale ? 'people' : x.kind === 'studio' ? 'studio parts' : mark ? 'pieces' : x.kind === 'part' ? 'parts' : CUT.test(name) ? 'holes and notches' : 'around');
    p.buy = x.make === 'buy' || group === 'hardware' || x.kind === 'studio';
    p.make = !p.buy && !/^(none|no|false|-|—)$/i.test(String(x.make ?? '')) && !!(group || mark || x.kind === 'part');
    if (!p.drawn && !(p.make || p.buy)) return;       // a drawn helper without a drawing is nothing
    if (x.shown === false) { p.aside = true; p.count = 0; }   // the session keeps it out of the assembled view (a cut sheet, a test): listed, not counted
    const k = (group || mark) ? kinds.find((r) => (!r.group || r.group === group) && r.re.test(name)) : null, tail = mark && howMany(name);
    if (mark) {
      const head = name.startsWith(mark) && /^\s*[·:–-]\s*/.exec(name.slice(mark.length));   // "VG2 · Vigota" → "Vigota"; "HB1 + HB2 · …" stays whole
      p.mark = p.kind = mark; p.title = uncount(head ? name.slice(mark.length + head[0].length) : name === mark ? '' : name) || mark;
      if (tail && x.count === undefined && !p.aside) p.count = +tail[1]; p.counted = !!(tail || x.count !== undefined); if (!tail && x.count === undefined && /\s×\d+\s*(?=$|[·(])/.test(name)) p.odd = p.odd || 'a count or a size at the end of its name? write "count"';
    } else if (k) {
      const m = name.match(k.re); p.mark = k.mark; p.title = k.title.replace(/\$(\d)/g, (_, i) => m[i] ?? ''); p.kind = k.mark || p.title;
      if (k.eachRe) { const e = name.match(k.eachRe); if (e && +e[1] > 0) p.count *= +e[1]; }
    } else if (p.make && p.listed) { p.title = p.listed; p.kind = p.listed; }
    else if (p.group === 'holes and notches') p.kind = p.title = /counterbore/i.test(name) ? 'Counterbores' : /notch|rebate/i.test(name) ? 'Notches' : 'Drill on site';
    else p.kind = p.title = running(name.replace(/^bought · /i, '').split(' · ')[0]) || name;
    const s = name.replace(/^bought · /i, '').split(' · '); p.short = ((/^(top|apartment|jirau)/i.test(s[0]) && s.length > 1) || (s[0] === mark && s.length > 1) ? s[1] : s[0]).replace(/\s*\(.*/, ''); p.short = uncount(p.short) || name;
    items.push(p);
  });
  // two items under one mark: when one of them states how many, the other is the same piece drawn again (the jirau's gate), not one more
  for (const m of new Set(items.filter((p) => p.mark && p.counted !== undefined).map((p) => p.mark))) {
    const l = items.filter((p) => p.mark === m && !p.aside), bare = l.filter((p) => !p.counted); const as = (p) => p.dims.slice().sort(up).join(), said = new Set(l.filter((p) => p.counted).map(as));
    if (l.length > 1 && bare.length && bare.length < l.length) bare.forEach((p) => { if (p.dims.length && !said.has(as(p))) return; p.count = 0; p.again = true; });      // another size is another piece
  }
  const by = Object.fromEntries(items.map((p) => [p.id, p])), last = ['holes and notches', 'people', 'around'];
  const rank = (g) => items.some((p) => p.group === g && p.make) ? 0 : 1;
  const gids = [...new Set(items.map((p) => p.group))].sort((a, b) => (last.indexOf(a) - last.indexOf(b)) || (rank(a) - rank(b)));
  const groups = gids.map((id) => {
    const l = items.filter((p) => p.group === id);
    const ks = [...new Set(l.map((p) => p.kind))].map((k) => { const pp = l.filter((p) => p.kind === k), lead = pp.find((p) => !p.again) || pp[0]; return { id: `${id}|${k}`, kind: k, mark: lead.mark, title: lead.title, items: pp, n: sum(pp, (p) => p.count), counted: pp.some((p) => p.counted) ? true : lead.counted }; });
    ks.sort((a, b) => a.mark && b.mark ? a.mark.localeCompare(b.mark, 'en', { numeric: true }) : a.mark ? -1 : b.mark ? 1 : b.n - a.n);
    return { id, name: names[id] ? String(names[id]) : id === 'around' ? (grouped ? 'Around it' : 'The rest') : cap(id), items: l, kinds: ks, make: l.some((p) => p.make), color: tally(l, (p) => p.color).sort((a, b) => b[1] - a[1])[0][0] };
  });
  const make = items.filter((p) => p.make), sized = make.filter((p) => p.dims.length), key = (p) => p.group + '|' + p.dims.slice().sort(up).join(), times = new Map(tally(sized, key, (p) => p.count));
  sized.forEach((p) => { p.one = times.get(key(p)) === 1 && p.count === 1; });
  const old = raw.filter((x) => x.error); if (old.length) trouble.push(`${old.slice(0, 3).map((x) => `${x.name || x.studio || x.file}: ${x.error}`).join(' · ')}${old.length > 3 ? ` · and ${old.length - 3} more` : ''}`);   // the 3D shows its last good shape, or none
  for (const e of (full.errors || []).slice(0, 2)) trouble.push(String(e.error || e));
  const odd = items.filter((p) => p.odd); if (odd.length) trouble.push(`${odd.length === 1 ? 'one piece has' : odd.length + ' pieces have'} a size or a count that cannot be read: ${odd.slice(0, 3).map((p) => p.short).join(', ')}${odd.length > 3 ? '…' : ''}`);
  return { sorted: grouped || marked, cutsIn: (rules && Array.isArray(rules.cuts_in) && rules.cuts_in) || null, grouped, items, by, groups, make, trouble, kindOf: Object.fromEntries(groups.flatMap((g) => g.kinds.map((k) => [k.id, k]))),
           cards: groups.filter((g) => g.make).flatMap((g) => g.kinds.filter((k) => k.items.some((p) => p.make)).map((k) => ({ ...k, group: g }))),
           total: sum(make, (p) => p.count), sizes: [...times.values()].filter((n) => n > 0).length, ones: sized.filter((p) => p.one).length, sized: sized.length > 0, version: full.version ? String(full.version) : '' };
}

/* ---- what the drawing itself says: its own angle on the floor, each piece's drawn size, and which screws and cuts touch which piece */
const UPRIGHT = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
const turned = (deg) => { const c = Math.cos(deg * Math.PI / 180), s = Math.sin(deg * Math.PI / 180); return [[c, s, 0], [-s, c, 0], [0, 0, 1]]; };
function boxIn(q, F, list) {                          // the box of the points (all, or the corners listed) along three axes
  const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity], n = list ? list.length : q.length / 3;
  for (let j = 0; j < n; j++) { const i = (list ? list[j] : j) * 3, x = q[i], y = q[i + 1], z = q[i + 2]; for (let k = 0; k < 3; k++) { const f = F[k], v = x * f[0] + y * f[1] + z * f[2]; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v; } }
  return [lo, hi];
}
const spans = (b) => [0, 1, 2].map((k) => b[1][k] - b[0][k]), size = (b) => spans(b).map((n) => Math.round(n * 10) / 10).sort(up), volume = (b) => { const s = spans(b); return s[0] * s[1] * s[2]; };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
/** the smallest box that stands along `axis`: its foot is a rectangle on one side of the outline seen from there */
function tight(q, axis) {
  const h = Math.abs(axis[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0]; let u = cross(h, axis); const l = Math.hypot(...u); u = u.map((n) => n / l); const v = cross(axis, u), P = [];
  for (let i = 0; i < q.length; i += 3) P.push([q[i] * u[0] + q[i + 1] * u[1] + q[i + 2] * u[2], q[i] * v[0] + q[i + 1] * v[1] + q[i + 2] * v[2]]);
  P.sort((a, b) => a[0] - b[0] || a[1] - b[1]); const half = (L) => { const H = []; for (const p of L) { while (H.length > 1 && (H[H.length - 1][0] - H[H.length - 2][0]) * (p[1] - H[H.length - 2][1]) - (H[H.length - 1][1] - H[H.length - 2][1]) * (p[0] - H[H.length - 2][0]) <= 1e-6) H.pop(); H.push(p); } H.pop(); return H; };
  const hull = [...half(P), ...half(P.reverse())]; if (hull.length < 3) return null; const step = Math.max(1, Math.floor(hull.length / 180)); let best = null;
  for (let i = 0; i < hull.length; i += step) { const a = hull[i], b = hull[(i + 1) % hull.length], dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy); if (d < 0.05) continue; const c = dx / d, s = dy / d; let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const p of hull) { const x = p[0] * c + p[1] * s, y = p[1] * c - p[0] * s; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    const area = (x1 - x0) * (y1 - y0); if (!best || area < best.area - 1e-6) best = { area, c, s }; }
  return best && [u.map((n, k) => n * best.c + v[k] * best.s), v.map((n, k) => n * best.c - u[k] * best.s), axis];
}
function longest(q, say) {                            // the horizontal edges, their direction folded into 0–90 degrees
  for (let i = 0; i + 8 < q.length; i += 9) for (const [a, b] of [[0, 3], [3, 6], [6, 0]]) { const dx = q[i + a] - q[i + b], dy = q[i + a + 1] - q[i + b + 1], dz = q[i + a + 2] - q[i + b + 2], len = Math.hypot(dx, dy); if (len < 5 || Math.abs(dz) > 0.01) continue; let d = Math.atan2(dy, dx) * 180 / Math.PI; d = ((d % 90) + 90) % 90; say(d, len); }
}
/** the separate bodies in one mesh (a file of six screws has six): lists of corners */
function bodies(q) {
  const n = q.length / 3, { id, ids } = weld(q, n, 100, true), up1 = Int32Array.from({ length: ids }, (_, i) => i), top = (a) => { while (up1[a] !== a) a = up1[a] = up1[up1[a]]; return a; };
  for (let i = 0; i + 2 < n; i += 3) { const a = top(id[i]), b = top(id[i + 1]); up1[b] = a; up1[top(id[i + 2])] = a; }
  const m = new Map(); for (let i = 0; i < n; i++) { const t = top(id[i]); let l = m.get(t); if (!l) m.set(t, l = []); l.push(i); } return [...m.values()];
}
// the listed size against the drawn one: the length to 0.75 mm, the section to 2 (a bought profile is drawn with its fold outside)
function agrees(p, q) {
  const l = p.dims.slice().sort(up); if (!l.length) return true;
  if (l.length === 1) return Math.abs(l[0] - q[2]) <= 0.75;
  if (l.length === 2 && !p.round) return Math.abs(l[0] - q[0]) <= 2 && (Math.abs(l[1] - q[2]) <= 0.75 || Math.abs(l[1] - q[1]) <= 0.75);   // a sheet's thickness and one side
  const x = asSawn(p), want = [...(x.round ? [x.sec[0], x.sec[0]] : x.sec).map((n) => [n, 2]), [x.long, 0.75]].sort((a, b) => a[0] - b[0]);
  return want.every(([n, tol], i) => Math.abs(n - q[i]) <= tol);
}
function measure(M, w) {
  const T = w.three, parts = new Map(w.parts().map((p) => [p.id, p])), turns = new Float64Array(900), v = new T.Vector3(), pts = new Map();
  for (const p of M.items) {
    p.size = p.box = p.units = p.frame = null; p.differs = p.absent = p.compared = false; p.alone = p.count === 1 || p.placed; p.fix = []; p.cuts = [];
    const it = parts.get(p.id), m = it && it.meshes[0]; if (!m) { p.absent = true; continue; } if (p.group === 'around') continue;
    const a = m.geometry.attributes.position; if (a.count > 60000) continue;
    m.updateWorldMatrix(true, false); const q = new Float32Array(a.count * 3);
    for (let i = 0; i < a.count; i++) { v.fromBufferAttribute(a, i).applyMatrix4(m.matrixWorld); q[i * 3] = v.x; q[i * 3 + 1] = v.y; q[i * 3 + 2] = v.z - it.group.position.z; }
    pts.set(p.id, q);
    if (p.make && a.count <= 3600) longest(q, (deg, len) => { turns[Math.round(deg * 10) % 900] += len; });
  }
  let best = 0, all = 0; const near = (i) => turns[i] + turns[(i + 1) % 900] + turns[(i + 899) % 900]; for (let i = 0; i < 900; i++) { all += turns[i]; if (near(i) > near(best)) best = i; }
  M.turn = all && near(best) / all > 0.5 ? (best > 450 ? best - 900 : best) / 10 : 0;
  const F = turned(M.turn);
  for (const p of M.items) {
    const q = pts.get(p.id); if (!q) continue; p.frame = F; let b = p.box = boxIn(q, F); p.size = size(b);
    if (p.make) {
      const better = (axis) => { const G = tight(q, axis), c = G && boxIn(q, G); if (c && volume(c) < volume(b) * 0.995) { b = c; p.frame = G; p.size = size(b); } };
      const one = (p.count === 1 || p.placed) && p.dims.length > 0;      // one shape in several places is drawn once: it is compared too
      if (!agrees(p, p.size) || !p.dims.length) better(UPRIGHT[2]);
      if (one && !agrees(p, p.size)) for (const e of edges3(q)) better(e);   // it leans: along its own longest edges
      p.compared = p.dims.length > 0 && (one || agrees(p, p.size)); p.differs = one && !agrees(p, p.size);
    }
    p.units = (p.make || p.buy) ? bodies(q) : null; p.pts = q; if (p.units && p.units.length === 1) p.alone = true;       // six in one file: the box round them all is no one's width
  }
  // a screw holds a piece when one of its bodies reaches into it, or lies flat against it (a fastener under a top: by its broad face, not by its
  // rim, or a leveller would hold the post it stands beside), seen along the piece's own sides
  const fix = M.items.filter((p) => p.buy && p.units), cuts = M.items.filter((p) => p.group === 'holes and notches' && p.box);
  const room = (a, b) => [0, 1, 2].map((i) => Math.min(a[1][i], b[1][i]) - Math.max(a[0][i], b[0][i])), into = (r) => r.every((n) => n > 0.3), against = (r, c) => { const s = spans(c); return [0, 1, 2].some((k) => r[k] > -0.05 && r[k] <= 0.3 && [0, 1, 2].every((j) => j === k || (r[j] > 2 && s[k] < s[j] * 0.8))); };
  for (const p of M.make) {                           // an angle or a notched post is written as two to four plain blocks: each by itself, or its hollow side would count
    if (!p.pts) continue; const G = p.frame, n = p.pts.length / 3, plain = n % 36 === 0 && n <= 144, mine = plain ? Array.from({ length: n / 36 }, (_, i) => boxIn(p.pts.subarray(i * 108, i * 108 + 108), G)) : p.units.map((u) => boxIn(p.pts, G, u)), whole = boxIn(p.pts, G);
    for (const x of fix) {
      if (!room(p.box, x.box).every((n) => n > -40)) continue;
      const rooms = x.units.map((u) => { const c = boxIn(x.pts, G, u); return room(whole, c).every((n) => n > -0.05) && mine.some((s) => { const r = room(s, c); return into(r) || against(r, c); }); }), hit = rooms.filter(Boolean).length; if (!hit) continue;
      const per = x.units.length / x.count; p.fix.push({ id: x.id, n: hit === x.units.length ? x.count : Number.isInteger(per) ? Math.max(1, Math.round(hit / per)) : null });   // null: it holds, how many of them cannot be told
    }
    if (!M.cutsIn || M.cutsIn.includes(p.group)) p.cuts = cuts.filter((x) => into(room(whole, boxIn(x.pts, G)))).map((x) => x.id);
  }
  for (const p of M.items) { p.pts = null; p.units = null; }
  M.differs = M.make.filter((p) => p.differs); M.blind = M.make.filter((p) => p.count && !p.compared).length; M.seen = M.make.some((p) => p.compared); M.measured = true;
  const as = (p) => { const x = asSawn(p); return p.group + '|' + (x.known && !p.differs ? [...x.sec, x.long].map((n, i, l) => p.dims.includes(n) ? n : Math.round(n)) : p.dims).slice().sort(up).join(); }, sized = M.make.filter((p) => p.dims.length);
  if (sized.some((p) => p.dims.length === 2 && !p.round)) {       // boards listed 15 × 820 with other widths in the drawing are other sizes
    const n = new Map(tally(sized, as, (p) => p.count)); M.sizes = [...n.values()].filter((x) => x > 0).length; sized.forEach((p) => { p.one = n.get(as(p)) === 1 && p.count === 1; }); M.ones = sized.filter((p) => p.one).length;
  }
}
function edges3(q) {                                  // the few longest edge directions of a piece, in space
  const l = []; for (let i = 0; i + 8 < q.length; i += 9) for (const [a, b] of [[0, 3], [3, 6], [6, 0]]) { const d = [q[i + a] - q[i + b], q[i + a + 1] - q[i + b + 1], q[i + a + 2] - q[i + b + 2]], n = Math.hypot(...d); if (n > 5) l.push([n, d.map((x) => x / n)]); }
  l.sort((a, b) => b[0] - a[0]); const out = []; for (const [, d] of l) { if (out.every((o) => Math.abs(o[0] * d[0] + o[1] * d[1] + o[2] * d[2]) < 0.9999)) out.push(d); if (out.length > 5) break; } return out;
}

/** the panel and the pieces page over one viewer. side = where the lists go, over = the layer over the 3D, title = the version's name,
    prev = asks for the version before (only when the pieces page is looked at) */
export class Pieces {
  constructor(full, rules, { side, over, memory, prev, title, trouble, sheet }) {
    this.sheet = sheet; this.only = null;      // only: a piece chosen in the list that the 3D does not have
    this.M = order(full, rules); this.rules = rules; this.side = side; this.over = over; this.memory = memory; this.prevOf = prev; this.title = title || ''; this.mode = 'parts'; this.find = ''; this.want = null; this.pick = null; this.pics = {}; this.at = new Map(); this.w = null; this.seenOf = null;
    if (trouble) this.M.trouble.unshift(trouble);
    this.open = (this.M.groups.find((g) => g.make) || this.M.groups[0] || {}).id;
    // what he hid or showed, kept by name: { id: true hidden | false shown }. The first 2.5 kept a list of everything hidden
    const kept = memory.get(); this.choice = Array.isArray(kept) ? Object.fromEntries([...['around', 'holes and notches'].map((g) => [g, false]), ...kept.map((g) => [g, true])]) : kept && typeof kept === 'object' ? { ...kept } : {};
  }
  /** a session saved, the same version: the new list takes over what the old one held (the 3D, the search, what is open and lit) */
  inherit(old) { for (const k of ['open', 'find', 'apart', 'want', 'pics', 'seenOf', 'was', 'wasSig', 'lit', 'mode', 'owed']) this[k] = old[k]; if (this.open !== null && !this.M.groups.some((g) => g.id === this.open)) this.open = (this.M.groups[0] || {}).id; }
  /** a viewer has loaded this assembly (again, after a refresh). The list and the 3D arrive apart: until both speak of the same pieces, no tap
      goes through, or it would light one piece under another's name */
  attach(w) {
    if (this.dead) return; if (!w.parts().every((p) => { const m = this.M.by[p.id]; return m && (m.raw === String(p.name ?? '') || !m.raw); })) { this.w = null; this.render(); clearTimeout(this.apartAt); this.apartAt = setTimeout(() => { if (this.dead || this.w) return; this.unread = 'the list and the 3D do not name the same pieces: taps wait until they do'; this.render(); }, 8000); return; }
    clearTimeout(this.apartAt); this.unread = '';
    const again = this.seenOf === w; this.w = this.seenOf = w; this.at.clear(); this.stale = true;
    try { measure(this.M, w); } catch (e) { console.warn('pieces: not measured', e); this.unread = 'the drawing could not be measured: sizes are only the listed ones'; }
    w.kin((id) => { const p = this.M.by[id]; if (!p || !p.make) return {}; return { with: [...p.fix.map((f) => f.id), ...p.cuts], near: this.M.items.filter((q) => q.kind === p.kind && q.group === p.group && q !== p).map((q) => q.id) }; });
    if (!again) { this.show(); w.turn(this.M.turn); w.view(7); w.fit(); } else { w.turn(this.M.turn); if (!w.selected()) this.show(); }
    if (this.apart) this.pull(true, again && !this.owed); else if (this.owed) this.pull(false);
    this.sync();
  }
  gone() { clearTimeout(this.apartAt); cancelAnimationFrame(this.raf); clearTimeout(this.rest); clearTimeout(this.drawing); this.easel?.stop(); this.dead = true; }
  off(id) { const c = this.choice[id]; if (c !== undefined) return c; if (!id.includes('|')) return this.M.grouped && (id === 'around' || id === 'holes and notches'); const k = this.M.kindOf[id]; return !!k && k.items.every((p) => !p.show); }
  hidden(p) { const k = `${p.group}|${p.kind}`; return this.off(p.group) || this.off(k) || (!p.show && this.choice[k] === undefined); }
  show() { this.w && this.w.visible((id) => { const p = this.M.by[id]; return !p || !this.hidden(p); }); }

  // ---- what is lit. want = the asking ({ p: tag } | { k: kind id } | { set } | { sec }), kept over a save; pick = what it means in the list as
  //      it is now ({ key, ids, title, lines, mark, kind }); the viewer's selected() is the truth
  read(want) {
    const M = this.M; if (!want) return null;
    if (want.p !== undefined) { const p = M.items.find((x) => x.tag === want.p); return p && { key: 'P' + p.tag, ids: [p.id], id: p.id, kind: `${p.group}|${p.kind}`, mark: p.make ? p.mark : null, title: p.short, lines: [esc([p.mark && p.make ? p.mark : '', p.listed, p.make && p.dims.length === 2 && asSawn(p).sec.length === 2 && !p.round ? `the other side ${fmt(asSawn(p).sec.concat(asSawn(p).long).find((n) => !p.dims.includes(n)) ?? asSawn(p).sec.concat(asSawn(p).long).sort(up)[1])}` : ''].filter(Boolean).join(' · ')), ...this.says([p])].filter(Boolean) }; }
    if (want.k !== undefined) { const k = M.kindOf[want.k]; return k && { key: 'K' + want.k, ids: k.items.map((p) => p.id), kind: want.k, mark: k.mark, title: (k.mark ? k.mark + ' · ' : '') + k.title, lines: [this.lengths(k.items) || (k.counted === false ? '' : `${k.n} in all`), ...this.says(k.items)].filter(Boolean) }; }
    if (want.set) {
      const one = want.set === 'one', l = one ? M.make.filter((p) => p.one) : M.differs || []; if (!l.length) return null;
      const t = [...new Set(l.map((p) => one ? `${esc(p.short)} · ${esc(p.listed)}` : `${esc(p.mark || p.short)} · listed ${esc(p.listed)}, drawn ${p.size.map(fmt).join(' × ')}`))];
      return { key: want.set, ids: l.map((p) => p.id), all: true, title: one ? 'Exist only once' : 'Drawn ≠ listed', lines: t.length > 12 ? [...t.slice(0, 11), `and ${t.length - 11} more`] : t };
    }
    if (want.sec) { const [g, s] = want.sec.split('|'), l = M.make.filter((p) => p.group === g && secOf(p) === s); return l.length ? { key: 'S' + want.sec, ids: l.map((p) => p.id), all: true, title: `${cap(g)} ${s}`, lines: [this.lengths(l)] } : null; }
    return null;
  }
  choose(want) {
    const w = this.w; if (!w) return; const pick = this.read(want), was = this.only; this.only = null; if (!pick) return;
    const there = new Set(w.parts().map((p) => p.id)), ids = pick.ids.filter((i) => there.has(i)); if (!ids.length) {      // nothing of it in the 3D: its sheet when it has measures, else its row and what is known of it
      const one = pick.id !== undefined ? pick.id : pick.ids.length === 1 ? pick.ids[0] : undefined; if (one !== undefined && (this.M.by[one] || {}).opens && this.sheet) return this.sheet(one);
      w.select(null, null, true); this.only = was && JSON.stringify(was) === JSON.stringify(want) ? null : want; return this.sync();
    }
    const s = w.selected(), same = !!s && s.list.length === ids.length && ids.every((i) => s.list.includes(i)); this.want = want;   // the same pieces, by whatever door: the next step of the cycle
    if (!(same ? w.tapSelect(s.list) : w.select(ids, 'select'))) this.want = null; this.sync();
  }
  sync() {                                            // after any tap, here or in the 3D, and after a save
    const s = this.w && this.w.selected(), M = this.M; let pick = this.w ? this.read(this.want) : null;
    if (this.w) {
      if (!s) { this.want = null; pick = this.only ? this.read(this.only) : null; } else this.only = null;
      if (!s) ;
      else if (s.id !== null && !(pick && pick.ids.length === 1 && pick.ids[0] === s.id)) { const p = M.by[s.id]; this.want = p ? { p: p.tag } : null; pick = this.read(this.want); if (p) this.open = p.group; }
      else if (!pick) { this.want = null; this.w.select(null, null, true); }
      else if (s.id === null) { const there = new Set(this.w.parts().map((p) => p.id)), ids = pick.ids.filter((i) => there.has(i)); if (ids.length !== s.list.length || ids.some((i) => !s.list.includes(i))) this.w.select(ids, s.step === 2 ? 'isolate' : 'select', true); }   // a save added one more of them, or took one
    }
    this.pick = pick;
    const h = this.over.querySelector('.hand'); if (h) { h.classList.toggle('all', !!(pick && pick.all)); h.innerHTML = pick ? `<b>${esc(pick.title)}</b>${pick.lines.map((t) => `<div>${t}</div>`).join('')}` : ''; }
    this.render(); const on = this.side.querySelector('.on[data-p],.on[data-card],.krow.on'); const lit = pick ? this.mode + pick.key : ''; if (on && lit !== this.lit) on.scrollIntoView({ block: 'nearest' }); this.lit = lit;      // only when what is lit changed: a save does not move his list
  }
  lengths(l) { const s = l.filter((p) => p.dims.length && p.count); return s.length ? tally(s, (p) => fmt(asSawn(p).long), (p) => p.count).sort((a, b) => b[0] - a[0]).map(([L, n]) => `${n} × ${L}`).join(' + ') : ''; }
  says(l) {
    const out = [], fx = new Map(), cu = [...new Set(l.flatMap((p) => p.cuts || []))].map((i) => this.M.by[i]), d = l.filter((p) => p.differs);
    const mine = new Map(); for (const p of l) for (const f of p.fix || []) { const x = this.M.by[f.id], was = mine.get(f.id) || 0; mine.set(f.id, f.n === null || was === null ? null : l.length === 1 ? f.n : Math.min(x.count, was + f.n)); }   // one screw through two of them is still one screw
    for (const [id, n] of mine) { const t = this.M.by[id].title, was = fx.get(t); fx.set(t, n === null || was === null ? null : (was || 0) + n); }
    if (fx.size) out.push(`held by ${[...fx].sort((a, b) => (b[1] || 0) - (a[1] || 0)).map(([t, n]) => n === null ? esc(t) : `${n} × ${esc(t)}`).join(', ')}`);
    if (cu.length) out.push(`cuts: ${tally(cu, (p) => ((p.name.match(/(counterbore|notch|hole|slot) ?(Ø?\d+(?: × \d+)?)?/i) || []).slice(1).filter(Boolean).join(' ')) || p.title, (p) => p.count).sort((a, b) => b[1] - a[1]).map(([t, n]) => `${n} × ${esc(t)}`).join(', ')}`);
    for (const [t, n] of (() => { const a = tally(d, (p) => `listed ${esc(p.listed)}, drawn ${p.size.map(fmt).join(' × ')}`); return a.length > 6 ? [...a.slice(0, 5), [`and ${sum(a.slice(5), (x) => x[1])} more: tap “drawn ≠ listed”`, 1]] : a; })()) out.push(`<span class="look">${t}${n > 1 ? ` · ${n} pieces` : ''}</span>`);
    const flag = (f, t) => { const n = l.filter(f).length; if (n) out.push(`<span class="look">${l.length > 1 ? n + ' ' : ''}${t}</span>`); };
    flag((p) => p.odd, `not read: ${esc((l.find((p) => p.odd) || {}).odd)}`); flag((p) => p.aside, 'kept out of this view, not counted'); flag((p) => !p.aside && (!p.drawn || p.absent), 'not drawn'); flag((p) => p.again, 'drawn a second time, counted once');
    if (l.length === 1 && l[0].note && !l[0].listed && l[0].mark) out.push(...notes(l[0]).map(esc));
    return out;
  }

  // ---- the lists. The search field is made once and stays: a field made again under his finger loses the keyboard and the dictation
  render() {
    const el = this.side; if (this.dead || !this.active || !el.isConnected || el.querySelector('#ppanel')) return;
    let list = el.querySelector(':scope > .plist'); const key = this.mode + (this.canPull() ? '+' : '');
    if (!list || el.dataset.pc !== key) {
      el.dataset.pc = key; el.scrollTop = 0;
      el.innerHTML = (this.mode === 'parts' ? `<div class="ftop"><input class="find" placeholder="find a piece" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="find a piece"><button data-clear hidden>clear</button>${this.canPull() ? '<button data-apart>pull apart</button>' : ''}</div>` : '') + '<div class="plist"></div>';
      list = el.querySelector('.plist'); const f = el.querySelector('.find'); if (f) f.value = this.find;
    }
    const top = el.scrollTop, html = this.head() + (this.mode === 'pieces' ? this.pieces() : this.parts()); if (list.said !== html) { list.innerHTML = html; list.said = html; el.scrollTop = top; }
    const c = el.querySelector('[data-clear]'), a = el.querySelector('[data-apart]'); if (c) c.hidden = !this.find; if (a) { a.hidden = !!this.find; a.classList.toggle('on', !!this.apart); }
    if (this.mode === 'pieces') { this.before(); this.pictures(); }
    this.drawTags(); this.stir();
  }
  canPull() { return this.M.groups.filter((g) => g.id !== 'around').length > 1; }
  head() { return `${this.title ? `<p class="vname">${esc(this.title)}</p>` : ''}${[...this.M.trouble, this.unread].filter(Boolean).map((t) => `<p class="trouble">${esc(t)}</p>`).join('')}`; }
  dot(p) { return p.status && p.status !== 'none' ? `<i class="sq ${esc(p.status)}"></i>` : ''; }   // the gate's colour, as in the plain list
  parts() {
    const plain = (t) => t.toLowerCase().replace(/(\d),(?=\d)/g, '$1.').replace(/(\d)\s*x\s*(?=\d|$)/g, '$1×').replace(/\s*×\s*/g, '×'), q = plain(this.find.trim()), P = this.pick; let h = '';
    const gone = (p) => p.aside || !p.drawn || p.absent, chip = (p) => `<button data-p="${p.id}" class="${P && P.id === p.id ? 'on' : ''}${gone(p) ? ' none' : ''}">${this.dot(p)}${esc(p.short)}${p.one ? ' · only one' : ''}${p.aside ? ' · not in this view' : gone(p) ? ' · not drawn' : ''}</button>`;
    if (q) { const l = this.M.items.filter((p) => { const t = plain(`${p.name} ${p.listed} ${p.mark || ''} ${p.title}`); return q.split(/\s+/).every((x) => t.includes(x)); }); return `<div class="chips found">${l.slice(0, 60).map(chip).join('') || '<p>nothing by that name</p>'}${l.length > 60 ? `<p>and ${l.length - 60} more</p>` : ''}</div>`; }
    for (const g of this.M.groups) {
      const off = this.off(g.id), open = this.open === g.id;
      h += `<div class="grow ${off ? 'off' : ''}"><button class="sw" data-off="${esc(g.id)}" aria-label="show or hide ${esc(g.name)}"><i style="background:${g.color}"></i></button><button class="nm" data-open="${esc(g.id)}">${esc(g.name)}</button><span class="c">${g.items.some((p) => p.counted !== undefined) ? g.kinds.length : sum(g.items, (p) => p.count)}</span></div>`;
      if (!open) continue;
      for (const k of g.kinds) {
        const on = P && P.kind === k.id, worst = k.items.find((p) => p.status === 'red') || k.items.find((p) => p.status && p.status !== 'none');
        h += `<div class="grow krow ${on ? 'on' : ''} ${off || this.off(k.id) ? 'off' : ''}"><button class="sw" data-off="${esc(k.id)}" aria-label="show or hide ${esc(k.title)}"><i style="background:${k.items[0].color}"></i></button><button class="nm" data-k="${esc(k.id)}">${k.mark ? `<span class="L ${on ? 'on' : ''}">${esc(k.mark)}</span>` : ''}<span class="tx">${esc(k.title)}</span>${worst ? this.dot(worst) : ''}</button><span class="c">${k.counted === false ? '' : k.n}</span></div>`;
        if (on && k.items.length > 1) h += `<div class="chips">${k.items.map(chip).join('')}</div>`;
      }
    }
    return h;
  }
  /** the version before, read once and only for the pieces page */
  before() { if (this.asked || !this.prevOf) return; this.asked = true; this.prevOf().then((f) => { if (this.dead) return; if (!f) { setTimeout(() => { if (this.dead) return; this.asked = false; if (this.active && this.mode === 'pieces') this.before(); }, 4000); return; } this.wasSig = JSON.stringify(f.items); const P = order(f, this.rules); this.was = P.sorted ? P : null; this.render(); }).catch(() => {}); }
  /** the version before was saved too, perhaps: asked again, and said only when it says something else */
  reask() { if (!this.prevOf || !this.asked) return; this.prevOf().then((f) => { if (this.dead || !f || JSON.stringify(f.items) === this.wasSig) return; this.wasSig = JSON.stringify(f.items); const P = order(f, this.rules); this.was = P.sorted ? P : null; this.render(); }).catch(() => {}); }
  pieces() {
    const M = this.M, W = this.was, P = this.pick, on = (k) => P && P.key === k ? 'on' : '', old = W ? esc(W.version || 'before') : '', was = (n) => W ? `<em>${old}: ${n}</em>` : '', n = M.differs && M.seen ? M.differs.length : null, blind = M.blind ? `<em>${M.blind} not compared</em>` : '';
    const set = (id, num, word, warn) => num ? `<button data-set="${id}" class="${on(id)}"><b class="${warn ? 'look' : ''}">${num}</b>${word}<em>tap to see</em>${warn ? blind : ''}</button>` : `<span><b>${num ?? '–'}</b>${word}${warn ? blind : ''}</span>`;
    let h = `<div class="tot">${M.sized ? `<span><b>${M.total}</b>${M.total === 1 ? 'piece' : 'pieces'} to make${was(W && W.total)}</span><span><b>${M.sizes}</b>different sizes${was(W && W.sizes)}</span>${set('one', M.ones, 'exist only once')}${set('differs', n, 'drawn ≠ listed', true)}` : `<span><b>${M.cards.length}</b>${M.cards.length === 1 ? 'mark' : 'marks'}${was(W && W.cards.length)}</span><span><b>–</b>drawn ≠ listed<em>the lengths come from the notes, not compared with the drawing</em></span>`}</div>`;
    h += `<div class="cards">${M.cards.map((c) => this.card(c, W)).join('')}</div>`;
    const left = W ? W.cards.filter((x) => !M.cards.some((c) => c.id === x.id)) : []; if (left.length) h += `<h2>In ${old}, not here</h2><div class="buy">${left.map((c) => `<p><span>${c.mark ? esc(c.mark) + ' · ' : ''}${esc(c.title)}</span><em>${c.counted === false ? '' : '× ' + c.n}</em></p>`).join('')}</div>`;
    for (const g of M.groups.filter((x) => x.make)) {
      const sec = tally(g.items.filter((p) => p.make && p.count && (asSawn(p).sec.length === 2 || asSawn(p).round)), secOf, (p) => p.count * asSawn(p).long / 1000).sort((a, b) => b[1] - a[1]); if (sec.length < 2) continue;
      h += `<h2>${esc(g.name)}, by section</h2><div class="buy">${sec.map(([s, m]) => `<button data-sec="${esc(g.id)}|${s}" class="${on('S' + g.id + '|' + s)}"><span>${s}</span><em>${m.toFixed(1)} m</em></button>`).join('')}</div>`;
    }
    for (const g of M.groups.filter((x) => !x.make && x.items.some((p) => p.buy))) h += `<h2>${esc(g.name)} in the model</h2><div class="buy">${g.kinds.map((k) => `<button data-k="${esc(k.id)}" class="${on('K' + k.id)}"><span>${esc(k.title)}</span><em>× ${k.n}</em></button>`).join('')}</div>`;
    return h;
  }
  card(c, W) {
    const l = c.items, on = this.pick && this.pick.kind === c.id ? 'on' : '', dl = [], sized = l.filter((p) => p.dims.length && p.count), face = l.find((p) => (p.cuts || []).length) || l[0];
    const sec = secOf, runs = (l) => tally(l, (p) => fmt(asSawn(p).long), (p) => p.count).sort((a, b) => b[0] - a[0]).map(([L, n]) => `${n} × ${L}`).join(' + ');
    const secs = tally(sized, sec, (p) => p.count).sort((a, b) => b[1] - a[1]), len = sized.length ? runs(sized) : '', say = (t, k) => { const m = t.match(k); return m ? t.slice(m[0].length) : null; };
    if (secs.length > 1) for (const [s] of secs) dl.push(['', `${s || 'no section'}: ${runs(sized.filter((p) => sec(p) === s))}`]);   // which piece has which section: one line each
    else if (len) { dl.push(['length', len]); if (secs[0][0]) dl.push(['section', secs[0][0]]); }
    if (len) { const S = sized.map((p) => [p.count, asSawn(p)]), area = sum(S, ([n, x]) => n * x.area), run = sum(S, ([n, x]) => x.area ? 0 : n * x.long / 1000); dl.push(['in all', S.every(([, x]) => x.known) ? [area && `${area < 0.01 ? area.toFixed(4) : area.toFixed(2)} m²`, run && `${run.toFixed(1)} m`].filter(Boolean).join(' + ') : 'the width is not listed, and cannot be read from the drawing']); }
    const of = [...new Set(l.map((p) => p.material.split(/[,;·]/)[0].trim()).filter(Boolean))]; if (of.length) dl.push(['of', esc(of.join(', '))]);
    for (const p of l) if (!p.listed && p.note) notes(p).forEach((t) => { const m = t.match(/^([^:\d]{2,14}): (.+)$/); dl.push(m ? [esc(m[1]), esc(m[2])] : ['', esc(t)]); });
    for (const t of this.says(l)) { const held = say(t, /^held by /), cuts = say(t, /^cuts: /); if (held) dl.push(['held by', held]); else if (cuts) dl.push(['cuts', cuts]); else if (t.startsWith('<')) dl.push(['check', t]); }
    const none = sum(l.filter((p) => p.make && !p.dims.length && !p.odd && p.count), (p) => p.count); if (none && sized.length) dl.push(['check', `<span class="look">${none} without a size</span>`]);
    if (W) {
      const old = W.cards.find((x) => x.id === c.id), v = esc(W.version || 'before'); if (!old) dl.push(['new', `not in ${v}`]);
      else { const was = before(old, c); if (was) dl.push([v, esc(was)]); }
    }
    const shape = sized.length ? sized.includes(face) && sec(face) === secs[0][0] ? face : sized.find((p) => sec(p) === secs[0][0]) : null;
    return `<div class="pcard ${on}" data-card="${esc(c.id)}"><h3>${c.mark ? `<span class="L ${on}">${esc(c.mark)}</span>` : ''}<span class="tx">${esc(c.title)}</span><span class="x">${c.counted === false ? '' : `× ${c.n}`}</span></h3><div class="pic">${this.pics[c.id] ? `<img src="${this.pics[c.id]}" alt="">` : '<span></span>'}${shape ? section(shape, asSawn(shape).round ? [] : asSawn(shape).sec) : '<span></span>'}</div><dl>${dl.map(([a, b]) => a ? `<dt>${a}</dt><dd>${b}</dd>` : `<dd class="all">${b}</dd>`).join('')}</dl></div>`;
  }
  tap(e) {
    const b = e.target.closest('button,[data-card]'); if (!b || !this.side.contains(b)) return false; const d = b.dataset;
    if (d.off !== undefined) {
      const w = this.w, free = w && w.untouched(); this.choice[d.off] = !this.off(d.off); this.memory.set(this.choice); this.want = null; this.show(); if (free) w.fit(); this.sync();   // the frame follows only while he has not moved the view himself
    } else if (d.open !== undefined) { this.open = this.open === d.open ? null : d.open; this.render(); }
    else if (d.k !== undefined) this.choose({ k: d.k });
    else if (d.p !== undefined) { const p = this.M.by[+d.p]; if (p) this.choose({ p: p.tag }); }
    else if (d.card !== undefined) this.choose({ k: d.card });
    else if (d.set) this.choose({ set: d.set });
    else if (d.sec) this.choose({ sec: d.sec });
    else if (d.clear !== undefined) { const f = this.side.querySelector('.find'); this.find = f.value = ''; this.render(); f.focus(); }
    else if (d.apart !== undefined) this.pull(!this.apart);
    else return false;
    return true;
  }
  typed(e) { if (!e.target.classList.contains('find')) return; this.find = e.target.value; this.render(); }
  pull(on, quiet) {                                   // by group, straight up, in the list's own order; what is bought goes down. quiet: after a save, his view stays
    this.apart = on; this.owed = !quiet; const w = this.w; if (!w) return; const M = this.M, l = M.make.filter((p) => p.box), h = l.length ? Math.max(...l.map((p) => p.box[1][2])) - Math.min(...l.map((p) => p.box[0][2])) : 1000, step = Math.max(h * 0.5, 1);
    const lift = {}; let n = 0; for (const g of M.groups) lift[g.id] = g.id === 'around' || g.id === 'people' ? 0 : g.make ? step * n++ : g.id === 'holes and notches' ? 0 : -step;
    const home = {}; for (const p of M.make) for (const c of p.cuts || []) home[c] = lift[p.group];
    w.raise(on ? (id) => home[id] ?? lift[(M.by[id] || {}).group] ?? 0 : null).then(() => { if (this.dead || this.w !== w) return; this.owed = false; if (!quiet) w.fit(); this.eye = ''; this.stir(); }); this.render();
  }

  // ---- one picture per card, drawn from the real piece, a few at a time so the page never stops; the old ones stay until the new are ready
  pictures() {
    if (!this.w || !this.stale) return; this.stale = false; this.easel?.stop(); const todo = [...this.M.cards], me = this.easel = easel(this.w); clearTimeout(this.drawing);
    const next = () => {
      if (this.dead || this.easel !== me) return me.stop(); const t0 = performance.now();
      while (todo.length && performance.now() - t0 < 12) { const c = todo.shift(); try { const url = me.draw(c, this.M); if (url) { this.pics[c.id] = url; const im = this.side.querySelector(`[data-card="${CSS.escape(c.id)}"] .pic`); if (im && im.firstElementChild) { if (im.firstElementChild.tagName === 'IMG') im.firstElementChild.src = url; else im.firstElementChild.outerHTML = `<img src="${url}" alt="">`; } } } catch (e) { console.warn('pieces: no picture for', c.title, e); } }
      if (todo.length) this.drawing = setTimeout(next, 0); else { me.stop(); const l = this.side.querySelector('.plist'); if (l) l.said = null; }
    };
    this.drawing = setTimeout(next, 30);
  }

  // ---- the letters over the model, on the pieces page
  drawTags() {
    const box = this.over.querySelector('.tags'), on = this.mode === 'pieces' && !!this.w && this.active; if (!box) return; box.hidden = !on; if (!on) return;
    const cards = this.M.cards.filter((c) => c.mark), few = cards.length <= 26 ? cards : cards.filter((c) => this.pick && this.pick.kind === c.id), key = few.map((c) => c.id).join();   // more letters than the edge can hold: only the one in hand
    if (box.dataset.key !== key || !this.tagList) { box.dataset.key = key; box.innerHTML = '<svg></svg>' + few.map((c) => `<button data-card="${esc(c.id)}"><span class="L">${esc(c.mark)}</span></button>`).join(''); this.tagList = few.map((c, i) => { const el = box.querySelectorAll('button')[i]; el.onclick = () => this.choose({ k: c.id }); return { id: c.id, items: c.items, el }; }); this.eye = ''; }
    this.fresh = false;
  }
  /** where each letter points: a spot on one of its pieces that the eye really sees. A kind wholly behind others keeps its letter, without a line */
  seek() {
    const w = this.w; if (!w || this.dead || !(this.tagList || []).length || this.mode !== 'pieces') return; const T = w.three, cam = w.camera(), { w: W, h: H, ids } = w.seen(320), owner = new Map(), spots = new Map();
    for (const t of this.tagList) for (const p of t.items) owner.set(p.id, t.id);
    for (let i = 0; i < ids.length; i++) { const t = owner.get(ids[i]); if (t === undefined) continue; let m = spots.get(t); if (!m) spots.set(t, m = new Map()); let s = m.get(ids[i]); if (!s) m.set(ids[i], s = []); s.push(i); }
    const parts = new Map(w.parts().map((p) => [p.id, p])), ray = new T.Raycaster(), inside = (i, id) => { const x = i % W, y = (i / W) | 0; let n = 0; for (let r = 1; r < 6; r++) { if (x < r || y < r || x >= W - r || y >= H - r || ids[i - r] !== id || ids[i + r] !== id || ids[i - r * W] !== id || ids[i + r * W] !== id) break; n = r; } return n; };
    this.at.clear();
    for (const t of this.tagList) {
      const m = spots.get(t.id); if (!m) continue; const [id, px] = [...m].sort((a, b) => b[1].length - a[1].length)[0], cx = sum(px, (i) => i % W) / px.length, cy = sum(px, (i) => (i / W) | 0) / px.length;
      const good = px.map((i) => [i, inside(i, id) * 40 - Math.hypot(i % W - cx, ((i / W) | 0) - cy)]).sort((a, b) => b[1] - a[1]).slice(0, 6);   // well inside the piece, near its middle
      for (const [i] of good) { ray.setFromCamera(new T.Vector2(((i % W) + 0.5) / W * 2 - 1, 1 - (((i / W) | 0) + 0.5) / H * 2), cam); const hit = ray.intersectObjects(parts.get(id).meshes, false)[0]; if (hit) { this.at.set(t.id, hit.point.clone()); break; } }
    }
    this.fresh = false; this.stir();
  }
  stir() { this.still = 0; if (!this.raf) this.follow(); }   // a tap, a list or the 3D woke: a little clock, then quiet again
  follow() {
    this.raf = 0; const box = this.over.querySelector('.tags'); if (this.dead || this.mode !== 'pieces' || !this.active || !this.w || !box || !(this.tagList || []).length || !box.offsetParent) return;
    const cam = this.w.camera(), cv = this.w.el.querySelector('canvas'), W = cv.clientWidth, H = cv.clientHeight, s = this.w.selected(), eye = [...cam.matrixWorld.elements.map((n) => n.toFixed(2)), W, H, cam.zoom, s ? s.list.length + ':' + s.step : ''].join();
    if (eye !== this.eye) { this.eye = eye; this.fresh = false; this.still = 0; clearTimeout(this.rest); this.rest = setTimeout(() => this.seek(), 180); }
    if (this.still++ < 12) this.raf = requestAnimationFrame(() => this.follow());
    if (this.fresh) return; this.fresh = true; const here = new Set(this.w.parts().filter((p) => p.visible).map((p) => p.id)), T = this.w.three;
    const pts = this.tagList.map((t) => { const shown = t.items.find((p) => here.has(p.id)); t.el.hidden = !shown; if (!shown) return null; const a = this.at.get(t.id), it = a ? null : this.w.parts().find((p) => p.id === shown.id), q = (a ? a.clone() : new T.Box3().setFromObject(it.meshes[0]).getCenter(new T.Vector3())).project(cam); t.el.classList.toggle('far', !a); return { t, seen: !!a, x: (q.x + 1) / 2 * W, y: (1 - q.y) / 2 * H }; }).filter(Boolean).sort((a, b) => a.x - b.x), half = Math.ceil(pts.length / 2), lines = [];
    for (const [col, x] of [[pts.slice(0, half), 24], [pts.slice(half), W - 24]]) { if (!col.length) continue; col.sort((a, b) => a.y - b.y); const top = 78, gap = Math.min(46, (H - top - 40) / col.length), mid = sum(col, (p) => p.y) / col.length, y0 = Math.max(top, Math.min(H - 34 - gap * (col.length - 1), mid - gap * (col.length - 1) / 2));
      col.forEach((p, i) => { const y = y0 + i * gap, on = this.pick && this.pick.kind === p.t.id, c = on ? 'on' : ''; p.t.el.style.left = x + 'px'; p.t.el.style.top = y + 'px'; p.t.el.classList.toggle('on', !!on); if (p.seen) lines.push(`<line class="${c}" x1="${x + (x < W / 2 ? 13 : -13)}" y1="${y}" x2="${p.x}" y2="${p.y}"/><circle class="${c}" cx="${p.x}" cy="${p.y}" r="2"/>`); }); }
    box.querySelector('svg').innerHTML = lines.join('');
  }
}

/** a small stage for the cards' pictures: the real shapes, seen from the front corner */
function easel(w) {
  const T = w.three, parts = new Map(w.parts().map((p) => [p.id, p])), sc = new T.Scene(), cam = new T.OrthographicCamera(-1, 1, 1, -1, 1, 60000); let r = null, done = false;
  const shell = (g) => { const x = new T.BufferGeometry(); x.attributes = g.attributes; x.index = g.index; x.boundingBox = g.boundingBox; x.boundingSphere = g.boundingSphere; return x; };   // the same points, but this stage leaves nothing hanging on the viewer's shapes
  cam.up.set(0, 0, 1); sc.add(new T.AmbientLight(0xffffff, 1.6)); const k = new T.DirectionalLight(0xffffff, 1.9); k.position.set(-1, -2, 4); sc.add(k);
  return {
    draw(c, M) {
      if (done) return null; if (!r) { r = new T.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); r.setPixelRatio(2); r.setSize(200, 120); }
      const p = c.items.find((x) => (x.cuts || []).length) || c.items.find((x) => parts.has(x.id)); if (!p) return null; const g = new T.Group();
      for (const id of [p.id, ...(p.cuts || [])]) { const src = parts.get(id); if (!src) continue; const own = id === p.id, col = new T.Color(own ? p.color : '#8a6420'); if (own && col.r + col.g + col.b < 0.35) col.addScalar(0.12);
        src.meshes.forEach((s, i) => { s.updateWorldMatrix(true, false); const m = new T.Mesh(shell(s.geometry), new T.MeshStandardMaterial({ color: col, roughness: .7, polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 })); m.matrixAutoUpdate = false; m.matrix.copy(s.matrixWorld); g.add(m); const e = src.edges[i]; if (e) { const L = new T.LineSegments(shell(e.geometry), new T.LineBasicMaterial({ color: own ? 0x1a1814 : 0x8a6420 })); L.matrixAutoUpdate = false; L.matrix.copy(s.matrixWorld); g.add(L); } }); }
      if (!g.children.length) return null;
      g.rotation.z = -(M.turn || 0) * Math.PI / 180; const h = new T.Group(); h.add(g); sc.add(h); h.updateMatrixWorld(true); let b = new T.Box3().setFromObject(g); const s = b.getSize(new T.Vector3());
      if (s.z > s.x * 2 && s.z > s.y * 2) { h.rotation.y = Math.PI / 2; h.updateMatrixWorld(true); b = new T.Box3().setFromObject(g); }
      const ce = b.getCenter(new T.Vector3()), far = b.getSize(new T.Vector3()).length() + 100; cam.position.copy(ce).add(new T.Vector3(1, -1.6, 1).normalize().multiplyScalar(far)); cam.far = far * 3; cam.lookAt(ce); cam.updateMatrixWorld(); const inv = cam.matrixWorld.clone().invert(); let hw = 0, hh = 0;
      for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) { const q = new T.Vector3(x, y, z).applyMatrix4(inv); hw = Math.max(hw, Math.abs(q.x)); hh = Math.max(hh, Math.abs(q.y)); }
      const kf = Math.max(hw / 100, hh / 60) * 1.08 || 1; cam.left = -100 * kf; cam.right = 100 * kf; cam.top = 60 * kf; cam.bottom = -60 * kf; cam.updateProjectionMatrix(); r.render(sc, cam); const url = r.domElement.toDataURL(); sc.remove(h);
      h.traverse((o) => { if (o.material) { o.material.dispose(); o.geometry.dispose(); } }); return url;
    },
    stop() { done = true; if (r) { r.dispose(); r.forceContextLoss(); r = null; } },
  };
}
const splits = (a, b) => (/[\p{L}\d]$/u.test(a) && /^[\p{L}\d]/u.test(b)) || (/\d[.,×x\s]*$/i.test(a) && /^[.,×x\s]*\d/i.test(b));      // a cut here would break a word or a number (+3,545 · 40 × 3)
/** a note written as "title · section · length · qty …": the first word repeats the title, "model:" is for the generator, and a quantity that
    says no more than the count is dropped ("qtd 15 + 2 de reserva" says more) */
function notes(p) {
  const all = p.note.split(' · '), same = (t) => t.toLowerCase().replace(/[\s.,;:]+/g, ' ').trim(), head = all[0], t = same(p.title || ''); let first = head;
  if (all.length > 1) { let k = 0; while (k < head.length && same(head.slice(0, k + 1)) === t.slice(0, same(head.slice(0, k + 1)).length)) k++; first = same(head) === t ? '' : same(head.slice(0, k)) === t && !splits(head.slice(0, k), head.slice(k)) ? head.slice(k).replace(/^[\s,;:.]+/, '').replace(/^\(([^()]*)\)$/, '$1') : head; }
  const l = [first, ...all.slice(1)].filter(Boolean);
  return l.filter((t) => { const q = t.match(/^qtd\s*(.*)$/i); return !/^model:/i.test(t) && t !== '?' && !/: ?[—?]$/.test(t) && !(q && (q[1] === '' || q[1] === '?' || q[1] === String(p.count))); });
}
/** what the version before says of the same kind, when it says something else: section and length both count. The old one is not drawn here, so a
    listing of two numbers is given as it was written: its larger number need not be the length */
function before(old, now) {
  const L = (c) => c.items.filter((p) => p.dims.length && p.count), a = L(old), b = L(now), as = (p) => p.dims.map((n) => (n === p.round ? 'Ø' : '') + fmt(n)).join(' × '), bare = (c) => sum(c.items.filter((p) => p.make && !p.dims.length && !p.odd), (p) => p.count), all = (l) => tally(l, as, (p) => p.count).sort((x, y) => x[0].localeCompare(y[0], 'en', { numeric: true }));
  if (a.length && b.length) {
    const odd = old.items.filter((p) => p.odd && p.count).length, more = (odd ? ` · ${odd} without a size that can be read` : '') + (bare(old) !== bare(now) ? ` · ${bare(old)} without a size` : ''), key = (p) => (p.round ? 'Ø' : '') + p.dims.slice().sort(up).join(), said = (l) => tally(l, key, (p) => p.count).sort().join('|');
    if (said(a) === said(b)) return more ? more.slice(3) : a.some((p) => p.dims.length === 2 && !p.round) ? 'the same listing, its width not compared' : ''; const secs = new Set([...a, ...b].map((p) => p.dims.length === 3 ? secOf(p) : '')), run = (l) => tally(l, (p) => fmt(asSawn(p).long), (p) => p.count).sort((x, y) => y[0] - x[0]).map(([m, n]) => `${n} × ${m}`).join(' + ');
    if (secs.size === 1 && !secs.has('')) return run(a) + more;
    return [...tally(a.filter((p) => p.dims.length === 3), secOf).map(([s]) => `${s}: ${run(a.filter((p) => p.dims.length === 3 && secOf(p) === s))}`), ...all(a.filter((p) => p.dims.length < 3)).map(([s, n]) => `${n} of ${s}`)].join(' · ') + more;
  }
  if (a.length || b.length) return a.length ? all(a).map(([s, n]) => `${n} of ${s}`).join(' · ') : 'sizes only in its notes, not compared';
  const facts = (c) => [...new Set(c.items.filter((p) => !p.again).flatMap((p) => { const l = p.note.split(' · ').slice(1), q = l.findIndex((t) => /^qtd/i.test(t)); return q < 0 ? l : l.slice(0, q); }).map((t) => t.replace(/\s*\([^)]*\)/g, '').trim()).filter((t) => /\d/.test(t) && !/^model:/i.test(t)))];
  const x = facts(old), y = facts(now), gone = x.filter((t) => !y.includes(t)), many = old.n !== now.n && old.counted !== false && now.counted !== false ? `× ${old.n}` : '';
  return [many, ...(gone.length ? gone : y.length && !x.length ? ['no size in its note, not compared'] : [])].filter(Boolean).join(' · ');
}
function section(p, d) {
  if (d.length < 2) return '<span></span>'; const [a, b] = d, flat = b > a * 6, k = Math.min(50 / a, 66 / b), w = Math.max(3, a * k), h = b * k, x = 6, y = 6;
  if (flat) return `<svg width="84" height="56"><rect x="6" y="22" width="60" height="4"/><text x="6" y="15">${fmt(a)} thick</text><text x="6" y="42">${fmt(b)} wide</text></svg>`;
  const L = /\bL\d|\bangle\b|cantoneira/i.test(p.material + ' ' + p.name);
  return `<svg width="84" height="${h + 26}">${L ? `<path d="M${x},${y} h${w} v2 h${-(w - 2)} v${h - 2} h-2 z"/>` : `<rect x="${x}" y="${y}" width="${w}" height="${h}"/>`}<text x="${x + w + 5}" y="${y + h / 2 + 4}">${fmt(b)}</text><text x="${x}" y="${y + h + 13}">${fmt(a)}</text></svg>`;
}
