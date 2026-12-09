// study.js · the strip, the scenes, the yield to the Pencil and the one element 'handed' (approved, Edson 2026-10-23: the drawing goes up). Not part of rabisco.
// ?one=handed · ?scene=open|draw|new|send|grid|reply (reload is a strip button only: from the URL it would loop)

const ui = window.rascunhoUI, app = () => window.rascunho;
const $ = (id) => document.getElementById(id);
const html = document.documentElement;
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const canvas = $('paper');

setTimeout(() => $('row').classList.remove('construct'), 700);   // constructed once; from here on, arrivals and leavings

// ── the yield: the Pencil or a finger landing on the sheet ends every motion on the sheet that frame (the wash, the copy) ──
canvas.addEventListener('pointerdown', () => {
  const w = $('wash');
  if (w.classList.contains('on') || getComputedStyle(w).opacity !== '0') { w.classList.add('cut'); w.classList.remove('on'); }
  dropCopy();
}, { capture: true });

// ── THE ONE ELEMENT · handed ──
// the only thing with mass on this page is the sheet the hand sends: a copy of the view (what was sent) lifts off the paper and rises,
// ~520 ms, a page lifted off the desk. It is taken at the tap and flies only when the session has it (setSent ok); a failure drops it unseen.
let copy = null;
function dropCopy() { if (copy) { copy.remove(); copy = null; } }
function viewHasDrawing() {     // app.js returns 'nothing on screen' in this case and sends nothing: the copy must not fly either
  const r = app(), s = r.state, b = r.sheet.bounds(), u = r.underlay;
  const x1 = s.view.x + canvas.width / s.zoom, y1 = s.view.y + canvas.height / s.zoom;
  const inView = (q) => q && q.x0 < x1 && q.x1 > s.view.x && q.y0 < y1 && q.y1 > s.view.y;
  return inView(b) || inView(u && { x0: u.x, y0: u.y, x1: u.x + u.w, y1: u.y + u.h });
}
ui.onSend(() => {               // runs after app.js's own send hook, which has just redrawn the canvas as the view it sends
  dropCopy();
  if (html.dataset.one !== 'handed' || REDUCED || !viewHasDrawing()) return;
  const c = document.createElement('canvas');
  c.width = canvas.width; c.height = canvas.height; c.getContext('2d').drawImage(canvas, 0, 0);
  c.className = 'handed one'; c.hidden = true; c.setAttribute('aria-hidden', 'true');
  document.body.appendChild(c); copy = c;
});
const setSent0 = ui.setSent;
ui.setSent = (ok, detail) => {
  setSent0(ok, detail);
  if (!ok || !copy) { dropCopy(); return; }
  const c = copy; copy = null;
  c.hidden = false; c.classList.add('go');
  const gone = () => c.remove();
  c.addEventListener('animationend', gone, { once: true }); setTimeout(gone, 700);
  copy = null; canvas.addEventListener('pointerdown', gone, { once: true, capture: true });   // the hand wins mid-flight too
};

// ── pen strokes made of real pointer events (the same path the Pencil takes through app.js) ──
let penN = 40;
const pen = (type, id, x, y, p) => new PointerEvent(type, { bubbles: true, cancelable: true, pointerId: id, pointerType: 'pen', isPrimary: true, clientX: x, clientY: y, pressure: p, tiltX: 18, tiltY: 12, width: 1, height: 1 });
function strokeNow(pts) {       // instant: for the seed drawing
  const id = ++penN;
  canvas.dispatchEvent(pen('pointerdown', id, pts[0][0], pts[0][1], 0.3));
  for (const [x, y, p] of pts.slice(1)) canvas.dispatchEvent(pen('pointermove', id, x, y, p ?? 0.55));
  const l = pts[pts.length - 1]; canvas.dispatchEvent(pen('pointerup', id, l[0], l[1], 0));
}
function strokeLive(pts, ms = 900) {   // at the hand's pace, one move per frame: the line appears where the pen is and nowhere else
  return new Promise((done) => {
    const id = ++penN, t0 = performance.now(); let i = 1;
    canvas.dispatchEvent(pen('pointerdown', id, pts[0][0], pts[0][1], 0.3));
    const step = (t) => {
      const n = Math.min(pts.length - 1, Math.floor((t - t0) / ms * (pts.length - 1)));
      for (; i <= n; i++) canvas.dispatchEvent(pen('pointermove', id, pts[i][0], pts[i][1], pts[i][2] ?? 0.55));
      if (i < pts.length) requestAnimationFrame(step);
      else { const l = pts[pts.length - 1]; canvas.dispatchEvent(pen('pointerup', id, l[0], l[1], 0)); done(); }
    };
    requestAnimationFrame(step);
  });
}
const line = (x0, y0, x1, y1, n = 40, p = 0.55) => Array.from({ length: n + 1 }, (_, i) => [x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, p]);
const arc = (cx, cy, r, a0, a1, n = 60, p = 0.6) => Array.from({ length: n + 1 }, (_, i) => { const a = a0 + (a1 - a0) * i / n; return [cx + r * Math.cos(a), cy + r * Math.sin(a), p]; });
function seed() {               // a first sheet is not blank in the study: a small chapel, the ground, a little hatching
  const cx = innerWidth / 2, gy = innerHeight * 0.66, w = 120, h = 150;
  strokeNow(line(cx - 330, gy, cx + 330, gy + 4, 120, 0.5));
  strokeNow(line(cx - w, gy, cx - w, gy - h, 50, 0.65));
  strokeNow(line(cx + w, gy, cx + w, gy - h, 50, 0.65));
  strokeNow(arc(cx, gy - h, w, Math.PI, 2 * Math.PI, 90, 0.7));
  strokeNow(line(cx - 30, gy, cx - 30, gy - 80, 30, 0.45)); strokeNow(arc(cx, gy - 80, 30, Math.PI, 2 * Math.PI, 30, 0.45)); strokeNow(line(cx + 30, gy - 80, cx + 30, gy, 30, 0.45));
  for (let k = 0; k < 9; k++) strokeNow(line(cx + w + 14 + k * 9, gy - 4, cx + w + 44 + k * 9, gy - 44, 14, 0.35));
}
function scribble() {           // the draw scene: a loose spiral somewhere new each time
  const cx = innerWidth * (0.28 + Math.random() * 0.44), cy = innerHeight * (0.3 + Math.random() * 0.25), pts = [];
  for (let i = 0; i <= 140; i++) { const a = i / 140 * Math.PI * 5, r = 12 + i * 0.55; pts.push([cx + r * Math.cos(a) * 1.4, cy + r * Math.sin(a), 0.35 + 0.4 * Math.sin(i / 140 * Math.PI)]); }
  return strokeLive(pts, 1100);
}
const empty = () => !app().sheet.bounds();

// ── the strip ──
const tap = (id) => { const el = $(id); el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerType: 'touch', pointerId: 90 })); el.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerType: 'touch', pointerId: 90 })); };
const toDraw = () => { if (document.body.dataset.mode === 'grid') tap('back'); };
const scenes = {
  open() { toDraw(); const row = $('row'); row.classList.remove('construct'); void row.offsetWidth; motion.construct(row); },   // the sheet arrives: the paper at once, the row built once
  draw() { toDraw(); return scribble(); },
  new() { toDraw(); tap('new'); },
  async send() { toDraw(); if (empty()) seed(); await new Promise((r) => setTimeout(r, 60)); tap('send'); },
  grid() { if (document.body.dataset.mode === 'grid') { tap('back'); setTimeout(() => tap('gridbtn'), 260); } else tap('gridbtn'); },
  reply() { toDraw(); window.rabiscoMock.reply('the arch reads right. the north wall wants a second line at its base, a hair darker, and the hatching can stop at the door.'); },
  reload() { location.reload(); },
};
function setOne(name) {
  if (!['handed'].includes(name)) return;      // laid was dropped (Edson, 2026-10-23): ?one=laid falls back to handed
  html.dataset.one = name;
  for (const b of $('ones').querySelectorAll('button')) b.classList.toggle('on', b.dataset.one === name);
}
function run(name) {
  if (!scenes[name]) return;
  for (const b of $('scenes').querySelectorAll('button')) b.classList.toggle('on', b.dataset.scene === name);
  scenes[name]();
}
// pointerup, like rabisco's own controls: app.js cancels touchstart on the page, so a click never comes on the iPad
$('ones').addEventListener('pointerup', (e) => { const b = e.target.closest('button'); if (b) setOne(b.dataset.one); });
$('scenes').addEventListener('pointerup', (e) => { const b = e.target.closest('button'); if (b) run(b.dataset.scene); });
$('study').addEventListener('pointerdown', (e) => e.stopPropagation());

const q = new URLSearchParams(location.search);
setOne(q.get('one') || html.dataset.one);
document.addEventListener('rabisco:ready', () => {
  let first = false; try { first = !sessionStorage.getItem('rabisco-study.seeded'); sessionStorage.setItem('rabisco-study.seeded', '1'); } catch { first = true; }
  if (first && empty()) seed();
  const sc = q.get('scene');
  if (sc && sc !== 'reload') setTimeout(() => run(sc), 300);
}, { once: true });
window.study = { run, setOne, seed, strokeLive, scenes };   // for the tests
