// app.js — the rascunho app: the graphite sheet (sheet.js) under the interface (ui.js),
// gestures, view, autosave, gallery, and the send → seen → reply loop (client.js).
//
// Gestures: Pencil draws with the active tool · one finger smudges · two fingers pan
// and zoom · no tap gestures (two-finger undo and three-finger redo removed 2026-10-22: too easy to hit; the ↶ ↷ buttons do it). Mouse draws; shift+mouse
// acts as a finger (desktop testing). Keys (desktop): arrows pan, +/- zoom, z/y undo/redo.

import { createSheet, SS, TILE_DEV, PAPER_RGB, TOOLS, tiltToSpherical } from './sheet.js';
import { api, subscribe } from './client.js';

const ui = window.rascunhoUI;
const dpr = Math.min(window.devicePixelRatio || 1, 3);
const TOOL_IDS = { '2h': '2H', hb: 'HB', '4b': '4B', eraser: 'eraser' };   // ui id → engine tool
const SIZE_STEPS = [0.6, 1, 1.6, 2.4];                                    // S M L XL
const ZOOM_MIN = 0.25, ZOOM_MAX = 6;
const SMUDGE_START_CSS = 5;        // one finger must travel this far before it smudges (two-finger gestures start clean)
const AUTOSAVE_MS = 3000;
const THUMB_PX = 160000;
const SESSIONS_REFRESH_MS = 20000;

const store = {
  get(k, fallback) { try { const v = localStorage.getItem('rascunho.' + k); return v === null ? fallback : JSON.parse(v); } catch { return fallback; } },
  set(k, v) { try { localStorage.setItem('rascunho.' + k, JSON.stringify(v)); } catch { /* private mode */ } },
};
const debug = new URLSearchParams(location.search).has('debug');

// ---------------------------------------------------------------- canvas + view
const host = document.getElementById('sheet');
const canvas = document.createElement('canvas'); canvas.id = 'paper';
host.appendChild(canvas);
const ctx = canvas.getContext('2d', { alpha: false });
let rect = canvas.getBoundingClientRect();
const state = {
  view: { x: 0, y: 0 },            // device-px sheet coordinate at the screen's top-left
  zoom: 1,
  tool: 'hb', colour: '#2a2a2a', sizes: { '2h': 1, hb: 1, '4b': 1, eraser: 1 },
  sheetId: store.get('sheet', null),
};
const sheet = createSheet({ paper: 'noise' });

function resize() {
  canvas.width = Math.round(innerWidth * dpr); canvas.height = Math.round(innerHeight * dpr);
  canvas.style.width = innerWidth + 'px'; canvas.style.height = innerHeight + 'px';
  rect = canvas.getBoundingClientRect();
  redrawAll();
}
const toDev = (cx, cy) => ({     // client → device-px sheet space
  x: (cx - rect.left) * (canvas.width / rect.width) / state.zoom + state.view.x,
  y: (cy - rect.top) * (canvas.height / rect.height) / state.zoom + state.view.y,
});
const DAY_PAPER = `rgb(${PAPER_RGB.join(',')})`;
let paperCss = DAY_PAPER;
// night (ui.js setNight): the canvas is shown through invert(1) (style.css), so it is painted in the complement: white paper (→ black),
// each ink as its complement (→ itself), the picture under the sheet inverted once (→ itself). The tiles on disk never change face.
let night = false;
let pinsHook = () => {};
// the sheet's tiles carry the cream paper's tooth (createSheet paper 'noise'); at night that cream would invert to navy. A colour-dodge by
// the paper's complement divides it out (base / paper): untouched paper → white → black on screen, the inks lose the paper's tint only
const NIGHT_DODGE = `rgb(${PAPER_RGB.map((v) => 255 - v).join(',')})`;
const complement = (hex) => { const h = String(hex).replace('#', ''); const v = h.length === 3 ? h.split('').map((c) => c + c).join('') : h;
  return '#' + [0, 2, 4].map((i) => (255 - parseInt(v.slice(i, i + 2), 16)).toString(16).padStart(2, '0')).join(''); };
function invertedCopy(img) {
  const c = document.createElement('canvas'); c.width = img.naturalWidth || img.width; c.height = img.naturalHeight || img.height;
  const x = c.getContext('2d'); x.drawImage(img, 0, 0);
  const d = x.getImageData(0, 0, c.width, c.height), p = d.data;
  for (let i = 0; i < p.length; i += 4) { p[i] = 255 - p[i]; p[i + 1] = 255 - p[i + 1]; p[i + 2] = 255 - p[i + 2]; }
  x.putImageData(d, 0, 0); return c;
}

// ---------------------------------------------------------------- underlay: a picture under the sheet, drawn over
// A session puts a PNG/JPEG under a sheet (POST /underlay, tools/place.py). It sits at the sheet origin,
// fitted into UNDERLAY_FIT device px (the same on every device, so the drawing stays registered), and the
// graphite multiplies over it like pencil on a print. Sends and thumbnails include it.
const UNDERLAY_FIT = { w: 2180, h: 1640 };
let underlay = null;             // {img, url, x, y, w, h} device px in sheet space
function drawUnderlay(clip) {    // the part of the underlay inside a sheet-space rect (device px)
  if (!underlay) return;
  const u = underlay, z = state.zoom;
  const x0 = Math.max(u.x, clip.x0), y0 = Math.max(u.y, clip.y0), x1 = Math.min(u.x + u.w, clip.x1), y1 = Math.min(u.y + u.h, clip.y1);
  if (x0 >= x1 || y0 >= y1) return;
  const src = night ? (u.inv || (u.inv = invertedCopy(u.img))) : u.img;
  const k = u.img.naturalWidth / u.w;                    // image px per device px
  ctx.drawImage(src, (x0 - u.x) * k, (y0 - u.y) * k, (x1 - x0) * k, (y1 - y0) * k,
    (x0 - state.view.x) * z, (y0 - state.view.y) * z, (x1 - x0) * z, (y1 - y0) * z);
}
const loadImage = (url) => new Promise((res, rej) => { const img = new Image(); img.onload = () => res(img); img.onerror = rej; img.src = url; });
async function setUnderlay(url) {
  underlay = null;
  if (url) {
    try {
      const img = await loadImage(`${url}?t=${Date.now()}`);
      const s = Math.min(UNDERLAY_FIT.w / img.naturalWidth, UNDERLAY_FIT.h / img.naturalHeight);
      underlay = { img, url, x: 0, y: 0, w: img.naturalWidth * s, h: img.naturalHeight * s };
    } catch { ui.toast('could not load the picture'); }
  }
  queueRedraw();
}
// the view button: first tap centres and fits the drawing (and its picture), the next tap goes to 100% on the same centre
const fitEl = document.getElementById('fitbtn');
let fitted = null;                // the view the last fit produced; any pan/zoom since clears the toggle
function setFitted(v) { fitted = v; if (fitEl) fitEl.dataset.view = v ? 'fit' : 'free'; }
function isFitted() { return fitted && fitted.zoom === state.zoom && fitted.x === state.view.x && fitted.y === state.view.y; }
function fitView() {
  if (isFitted()) {               // second tap: 100%, same centre
    const cx = state.view.x + canvas.width / state.zoom / 2, cy = state.view.y + canvas.height / state.zoom / 2;
    state.zoom = 1; state.view.x = Math.round(cx - canvas.width / 2); state.view.y = Math.round(cy - canvas.height / 2);
    setFitted(null); queueRedraw(); return;
  }
  let b = sheet.bounds();
  if (underlay) { const u = { x0: underlay.x, y0: underlay.y, x1: underlay.x + underlay.w, y1: underlay.y + underlay.h }; b = b ? { x0: Math.min(b.x0, u.x0), y0: Math.min(b.y0, u.y0), x1: Math.max(b.x1, u.x1), y1: Math.max(b.y1, u.y1) } : u; }
  if (!b) { ui.toast('nothing drawn yet'); return; }
  const w = Math.max(1, b.x1 - b.x0), h = Math.max(1, b.y1 - b.y0);
  state.zoom = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, Math.min(canvas.width * 0.92 / w, canvas.height * 0.82 / h)));
  state.view.x = b.x0 + (w - canvas.width / state.zoom) / 2;
  state.view.y = b.y0 + (h - canvas.height / state.zoom) / 2;
  setFitted({ zoom: state.zoom, x: state.view.x, y: state.view.y });
  queueRedraw();
}
function showWhole(u) {           // zoom out if needed and centre a sheet rect on the screen
  state.zoom = Math.min(1, canvas.width * 0.92 / u.w, canvas.height * 0.86 / u.h);
  state.view.x = u.x + (u.w - canvas.width / state.zoom) / 2;
  state.view.y = u.y + (u.h - canvas.height / state.zoom) / 2;
  settleView();
}

function drawTileRect(t, r) {    // r: device px within the tile
  const z = state.zoom, w = r.x1 - r.x0, h = r.y1 - r.y0;
  const sx = t.tx * TILE_DEV + r.x0, sy = t.ty * TILE_DEV + r.y0;      // sheet device px
  const dx = (sx - state.view.x) * z, dy = (sy - state.view.y) * z;
  ctx.fillStyle = paperCss; ctx.fillRect(dx, dy, w * z, h * z);        // paper, the picture if any, then the tile multiplied over both
  drawUnderlay({ x0: sx, y0: sy, x1: sx + w, y1: sy + h });
  ctx.globalCompositeOperation = 'multiply';
  ctx.drawImage(t.canvas, r.x0, r.y0, w, h, dx, dy, w * z, h * z);
  if (night) { ctx.globalCompositeOperation = 'color-dodge'; ctx.fillStyle = NIGHT_DODGE; ctx.fillRect(dx, dy, w * z, h * z); }
  ctx.globalCompositeOperation = 'source-over';
}
function redrawAll() {
  ctx.fillStyle = paperCss; ctx.fillRect(0, 0, canvas.width, canvas.height);
  sheet.flush();                                           // composite anything pending first
  const z = state.zoom, v = state.view;
  drawUnderlay({ x0: v.x, y0: v.y, x1: v.x + canvas.width / z, y1: v.y + canvas.height / z });
  ctx.globalCompositeOperation = 'multiply';               // tiles are white where untouched
  const x0 = Math.floor(v.x / TILE_DEV), y0 = Math.floor(v.y / TILE_DEV);
  const x1 = Math.ceil((v.x + canvas.width / z) / TILE_DEV), y1 = Math.ceil((v.y + canvas.height / z) / TILE_DEV);
  for (const t of sheet.tiles.values()) {
    if (t.tx < x0 || t.tx >= x1 || t.ty < y0 || t.ty >= y1) continue;
    ctx.drawImage(t.canvas, (t.tx * TILE_DEV - v.x) * z, (t.ty * TILE_DEV - v.y) * z, TILE_DEV * z, TILE_DEV * z);
  }
  if (night) { ctx.globalCompositeOperation = 'color-dodge'; ctx.fillStyle = NIGHT_DODGE; ctx.fillRect(0, 0, canvas.width, canvas.height); }
  ctx.globalCompositeOperation = 'source-over';
  pinsHook();                     // the notes ride the view (set once the notes code below has run)
}
const flush = () => sheet.flush(drawTileRect);
let redrawQueued = false;
function queueRedraw() { if (redrawQueued) return; redrawQueued = true; requestAnimationFrame(() => { redrawQueued = false; if (fitted && !isFitted()) setFitted(null); redrawAll(); }); }
function settleView() {           // snap near-1 zoom to exactly 1 and integer offsets: crisp tiles
  if (Math.abs(state.zoom - 1) < 0.04) { state.zoom = 1; state.view.x = Math.round(state.view.x); state.view.y = Math.round(state.view.y); }
  queueRedraw();
}

// ---------------------------------------------------------------- tools
function applyTool() {
  const name = TOOL_IDS[state.tool] || 'HB';
  // at night the pencils are cravado's board widths (2H ×1.6, HB ×1.8, 4B ×2): chalk on black reads about half as thick as graphite on
  // paper (Edson 2026-10-26 23:57: "2x thinner"). The eraser keeps its size
  const chalk = night && name !== 'eraser' ? ({ '2H': 1.6, HB: 1.8, '4B': 2.0 }[name] || 1) : 1;
  sheet.setTool(name, { size: TOOLS[name].size * SIZE_STEPS[state.sizes[state.tool] ?? 1] * chalk * SS / 4 });
  sheet.setColour(night ? complement(ui.nightOf(state.colour)) : state.colour);   // at night: the colour's twin, painted as its complement
}
function useSmudge() { sheet.setTool('smudge', { size: TOOLS.smudge.size * SS / 4 }); }

// ---------------------------------------------------------------- pencil (and mouse)
let penId = null, penLast = null, timing = { ms: 0, n: 0 };
function sample(ev, pointerType) {
  const d = toDev(ev.clientX, ev.clientY);
  let altitude, azimuth;
  if (typeof ev.altitudeAngle === 'number') { altitude = ev.altitudeAngle; azimuth = ev.azimuthAngle; }
  else ({ altitude, azimuth } = tiltToSpherical(ev.tiltX || 0, ev.tiltY || 0));
  const pressure = pointerType === 'pen' ? ev.pressure : 0.5;
  return [d.x * SS, d.y * SS, pressure, altitude, azimuth];
}
function capture(e) { try { canvas.setPointerCapture(e.pointerId); } catch { /* synthetic pointer */ } }
function penDown(e) {
  if (penId !== null) return;
  if (touches.size) { endSmudge(); touches.clear(); gesture = null; }   // the Pencil wins over a resting finger
  penId = e.pointerId; capture(e);
  applyTool();
  penLast = sample(e, e.pointerType);
  sheet.strokeBegin(...penLast);
  flush();
}
function penMove(e) {
  if (e.pointerId !== penId) return;
  const t0 = performance.now();
  const list = (e.getCoalescedEvents && e.getCoalescedEvents()) || [];
  for (const ev of list.length ? list : [e]) { penLast = sample(ev, e.pointerType); sheet.strokeMove(...penLast); }
  flush();
  tick(performance.now() - t0);
}
function penUp(e) {
  if (e.pointerId !== penId) return;
  const s = e.type === 'pointercancel' ? penLast : sample(e, e.pointerType);   // a cancel may carry no position
  sheet.strokeEnd(s[0], s[1], 0, s[3], s[4]);
  flush(); penId = null; penLast = null;
  scheduleAutosave();
}

// ---------------------------------------------------------------- fingers: smudge, pan/zoom
const touches = new Map();         // pointerId → {x, y} device px
let smudge = null, gesture = null;
function touchDown(e) {
  if (penId !== null) return;                                 // Pencil is down: fingers are the palm
  if (!touches.size && ui.inRowBand(e.clientY)) return;      // a finger on the menu row: the swipe that hides it, never a smudge
  capture(e);
  const p = { x: e.clientX * dpr, y: e.clientY * dpr };
  touches.set(e.pointerId, p);
  if (touches.size === 1) smudge = { pending: true, id: e.pointerId, x: p.x, y: p.y, cx: e.clientX, cy: e.clientY };
  else { endSmudge(); startGesture(); }                        // two fingers pan/zoom; a third re-anchors, no jump
}
function touchMove(e) {
  const p = touches.get(e.pointerId); if (!p) return;
  const nx = e.clientX * dpr, ny = e.clientY * dpr;
  p.x = nx; p.y = ny;
  if (gesture) { if (touches.size >= 2) updateGesture(); return; }
  if (!smudge || smudge.id !== e.pointerId) return;
  if (smudge.pending) {
    if (Math.hypot(nx - smudge.x, ny - smudge.y) < SMUDGE_START_CSS * dpr) return;
    useSmudge();
    const s = sample({ clientX: smudge.cx, clientY: smudge.cy }, 'touch');
    sheet.strokeBegin(s[0], s[1], 0.5, Math.PI / 2, 0);
    smudge = { id: e.pointerId, active: true, last: s };
  }
  const t0 = performance.now();
  const list = (e.getCoalescedEvents && e.getCoalescedEvents()) || [];
  for (const ev of list.length ? list : [e]) { const s = sample(ev, 'touch'); smudge.last = s; sheet.strokeMove(s[0], s[1], 0.5, Math.PI / 2, 0); }
  flush();
  tick(performance.now() - t0);
}
function touchUp(e) {
  if (!touches.has(e.pointerId)) return;
  touches.delete(e.pointerId);
  if (smudge && smudge.id === e.pointerId) endSmudge();
  if (gesture) { if (touches.size < 2) { gesture = null; settleView(); } else startGesture(); }   // a finger left: re-anchor on the pair that stays
  if (touches.size === 0) smudge = null;
}
function endSmudge() {
  if (smudge && smudge.active) {
    const l = smudge.last;                                   // lift where the finger is (ending at 0,0 streaked toward the corner)
    sheet.strokeEnd(l[0], l[1], 0, Math.PI / 2, 0); flush(); applyTool(); scheduleAutosave();
  }
  smudge = null;
}
function twoTouches() { const it = touches.values(); return [it.next().value, it.next().value]; }
function startGesture() {
  const [a, b] = twoTouches();
  const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  gesture = { zoom0: state.zoom, d0: Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)), anchor: toDev(mid.x / dpr, mid.y / dpr) };
}
function updateGesture() {        // the sheet point under the first midpoint stays under the current midpoint
  const [a, b] = twoTouches();
  const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, d = Math.hypot(a.x - b.x, a.y - b.y);
  state.zoom = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, gesture.zoom0 * d / gesture.d0));
  state.view.x = gesture.anchor.x - mid.x / state.zoom;
  state.view.y = gesture.anchor.y - mid.y / state.zoom;
  queueRedraw();
}

function undo() { if (sheet.undo()) { flush(); scheduleAutosave(); } else ui.toast('nothing to undo'); }
function redo() { if (sheet.redo()) { flush(); scheduleAutosave(); } }

// ---------------------------------------------------------------- pointer routing
const isFinger = (e) => e.pointerType === 'touch' || (e.pointerType === 'mouse' && e.shiftKey);
// motion (jeitinho, 2026-10-23): the Pencil or a finger landing on the sheet ends every motion on the sheet that frame: the wash of a new sheet, the copy rising
canvas.addEventListener('pointerdown', () => {
  const w = document.getElementById('wash');
  if (w.classList.contains('on') || getComputedStyle(w).opacity !== '0') { w.classList.add('cut'); w.classList.remove('on'); }
  dropHanded();
}, { capture: true });
canvas.addEventListener('pointerdown', (e) => { e.preventDefault(); if (isFinger(e)) touchDown(e); else penDown(e); });
canvas.addEventListener('pointermove', (e) => { if (touches.has(e.pointerId)) touchMove(e); else penMove(e); });
canvas.addEventListener('pointerup', (e) => { if (touches.has(e.pointerId)) touchUp(e); else penUp(e); });
canvas.addEventListener('pointercancel', (e) => { if (touches.has(e.pointerId)) touchUp(e); else penUp(e); });
for (const type of ['touchstart', 'touchmove', 'touchend', 'gesturestart', 'gesturechange', 'gestureend']) {
  document.addEventListener(type, (e) => { if (!e.target.closest || !e.target.closest('#grid')) e.preventDefault(); }, { passive: false });
}
document.addEventListener('contextmenu', (e) => e.preventDefault());
document.addEventListener('visibilitychange', () => {       // app switch / lock within 3 s of a stroke: save now
  if (document.hidden) { clearTimeout(autosaveTimer); autosaveTimer = 0; autosave(); saveThumb(); }
});
window.addEventListener('resize', resize);
window.visualViewport?.addEventListener('resize', resize);
window.addEventListener('keydown', (e) => {               // desktop testing
  const step = 120 / state.zoom;
  if (e.key === 'ArrowLeft') state.view.x -= step; else if (e.key === 'ArrowRight') state.view.x += step;
  else if (e.key === 'ArrowUp') state.view.y -= step; else if (e.key === 'ArrowDown') state.view.y += step;
  else if (e.key === '+' || e.key === '=') zoomAbout(1.25); else if (e.key === '-') zoomAbout(0.8);
  else if (e.key === 'z') return undo(); else if (e.key === 'y') return redo();
  else return;
  settleView();
});
function zoomAbout(f) {
  const cx = canvas.width / 2, cy = canvas.height / 2, a = toDev(cx / dpr, cy / dpr);
  state.zoom = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, state.zoom * f));
  state.view.x = a.x - cx / state.zoom; state.view.y = a.y - cy / state.zoom;
}

// ---------------------------------------------------------------- debug readout (?debug)
let debugEl = null;
function tick(ms) {
  timing.ms = timing.ms * 0.9 + ms * 0.1; timing.n++;
  if (!debug) return;
  if (!debugEl) { debugEl = document.createElement('div'); debugEl.style.cssText = 'position:fixed;left:8px;top:8px;font:11px ui-monospace,monospace;color:#777;pointer-events:none;z-index:60'; document.body.appendChild(debugEl); }
  if ((timing.n & 7) === 0) debugEl.textContent = `${sheet.tool.name} ${ms.toFixed(2)} ms/event (avg ${timing.ms.toFixed(2)}) tiles ${sheet.tiles.size} zoom ${state.zoom.toFixed(2)}`;
}

// ---------------------------------------------------------------- sheets: autosave, load, new, gallery
let autosaveTimer = 0, savePromise = null;
function scheduleAutosave() { if (!autosaveTimer) autosaveTimer = setTimeout(autosave, AUTOSAVE_MS); }
function autosave() {               // one upload pass at a time; returns a promise that resolves true when the pass succeeded
  autosaveTimer = 0;
  if (!savePromise) savePromise = savePass().finally(() => { savePromise = null; });
  return savePromise;
}
async function savePass() {
  const id = state.sheetId, work = sheet.unsaved();
  if (!work.length) return true;
  try {
    for (const { t, k, gen } of work) {
      const blob = await sheet.layerPng(t, k);
      if (!blob) continue;
      await api.putTile(id, t.tx, t.ty, blob, k.slice(1));
      if (id === state.sheetId) sheet.markSaved(t, k, gen);    // a stroke that landed meanwhile keeps the layer unsaved
    }
    if (id === state.sheetId && sheet.hasUnsaved) scheduleAutosave();
    return true;
  } catch (err) { ui.toast('autosave failed: ' + err.message); scheduleAutosave(); return false; }
}
async function loadSheet(id) {
  loadNotes(id);
  try {
    const info = await api.sheet(id);
    if (id !== state.sheetId) return;
    if (Array.isArray(info.notes) && info.notes.length) loadNotes(id, info.notes);   // the Mac's copy wins
    await setUnderlay(info.underlay || null);
    if (underlay && id === state.sheetId) showWhole(underlay);
    const stillWanted = () => id === state.sheetId;
    await Promise.all((info.tiles || []).map(async ([tx, ty, layer]) => {    // all tiles in parallel, paint as they land
      const r = await fetch(api.tileUrl(id, tx, ty, layer));
      if (!r.ok) return;
      const blob = await r.blob();
      if (!stillWanted()) return;
      const how = await sheet.loadLayer(tx, ty, '#' + layer, blob, stillWanted);
      if (how === 'loaded') { const t = sheet.tiles.get(`${tx},${ty}`); if (t) sheet.markSaved(t, '#' + layer); }   // what we loaded is what is saved
      flush();
    }));
    if (stillWanted()) redrawAll();
  } catch (err) { ui.toast('could not load the sheet'); console.error(err); }
}
const newId = () => { const d = new Date(), p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}_${p(d.getHours())}-${p(d.getMinutes())}-${p(d.getSeconds())}`; };
async function saveThumb() {
  try { const png = await sheet.exportPng({ maxPx: THUMB_PX, underlay }); if (png) await api.putThumb(state.sheetId, png); } catch { /* gallery only */ }
}
async function leaveSheet() {     // flush everything of the current sheet to the server before switching
  clearTimeout(autosaveTimer); autosaveTimer = 0;
  for (let pass = 0; pass < 3 && sheet.hasUnsaved; pass++) {   // a pass already in flight may miss the newest strokes
    if (!(await autosave())) break;
  }
  await saveThumb();
}
async function newSheet() {
  await leaveSheet();
  sheet.clear(); underlay = null; state.sheetId = newId(); store.set('sheet', state.sheetId);
  state.view = { x: 0, y: 0 }; state.zoom = 1;
  loadNotes(state.sheetId);          // + : the notes stay with the drawing they were written on; the new sheet starts with none
  redrawAll(); refreshGallery();
}
async function openSheet(id) {
  if (id === state.sheetId) return;
  await leaveSheet();
  sheet.clear(); underlay = null; state.sheetId = id; store.set('sheet', id);
  state.view = { x: 0, y: 0 }; state.zoom = 1;
  loadNotes(id);
  redrawAll(); await loadSheet(id);
}
async function refreshGallery() {
  try {
    const list = await api.sheets();
    ui.setSheets(list.map((s) => ({
      id: s.id,
      date: new Date(s.updated * 1000).toISOString().slice(0, 10),
      src: s.thumb ? `${api.thumbUrl(s.id)}?t=${Math.round(s.updated)}` : (s.underlay || undefined),   // a placed picture not yet drawn on shows itself
    })));
  } catch { /* offline: the gallery keeps what it has */ }
}

// ---------------------------------------------------------------- send → seen → reply
const pendingSends = new Map();
let askedTo = new URLSearchParams(location.search).get('to');
async function refreshSessions() {
  try {
    // the session to send to: ?to= from the page around it (cravado keeps the choice in its own storage: an embedded page's can be
    // kept apart by Safari, a home-screen app's even more), else this page's own memory (03:32)
    const asked = askedTo; askedTo = null;   // only at the start: later refreshes keep what he picks
    const names = (await api.sessions()).map((s) => s.name), last = (asked && names.includes(asked) ? asked : null) || store.get('lastSession', null);
    ui.setSessions(names, names.includes(last) ? last : null);     // a remembered session that is gone must not stay selected
  } catch { /* server down: keep the old list */ }
}
// a send is what is on screen: the current view at the screen's own resolution, whatever the zoom,
// so the session sees exactly the part being talked about (2026-10-22, was the whole drawing)
function pinsOnto(c) {             // the numbered rings onto the picture that is sent, where they sit in the view
  const g = c.getContext('2d'), k = c.width / rect.width, red = night ? '#e8e4dc' : '#211f24';   // notes take the paper's ink (23:59): white at night, black by day
  notes.forEach((n, i) => {
    const p = toScreen(n.x, n.y), x = (p.x - rect.left) * k, y = (p.y - rect.top) * k;
    if (x < 0 || y < 0 || x > c.width || y > c.height) return;
    g.strokeStyle = red; g.fillStyle = red; g.lineWidth = 1.5 * k;
    g.beginPath(); g.arc(x, y, 11 * k, 0, Math.PI * 2); g.stroke();
    g.font = `${10 * k}px ui-monospace, Menlo, monospace`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(String(i + 1), x, y + .5 * k);
  });
}
function notesText() {            // the words appended to the message: the number on the picture and the note, nothing else (Edson 00:08)
  const k = canvas.width / rect.width, lines = [];
  notes.forEach((n, i) => {
    if (!n.text || !n.text.trim()) return;
    const p = toScreen(n.x, n.y), x = (p.x - rect.left) * k, y = (p.y - rect.top) * k;
    const inPic = x >= 0 && y >= 0 && x <= canvas.width && y <= canvas.height;
    lines.push(`${i + 1} · ${n.text.trim()}${n.sent ? ' (sent before)' : ''}${inPic ? '' : ' (outside this view)'}`);   // an old note stays as context, marked (02:30)
  });
  return lines.length ? `Notes (the numbers on the drawing):\n${lines.join('\n')}` : '';
}
function viewPng() {
  const z = state.zoom, v = state.view, x1 = v.x + canvas.width / z, y1 = v.y + canvas.height / z;
  const b = sheet.bounds(), u = underlay;
  const inView = (r) => r && r.x0 < x1 && r.x1 > v.x && r.y0 < y1 && r.y1 > v.y;
  if (!inView(b) && !inView(u && { x0: u.x, y0: u.y, x1: u.x + u.w, y1: u.y + u.h })) return Promise.resolve(null);
  redrawAll();                    // the canvas is the view: paper, the picture, the graphite (the grid aid is a separate layer, left out)
  if (night) {                    // at night the session gets what he sees: the canvas is held in the complement, so invert a copy
    const c = document.createElement('canvas'); c.width = canvas.width; c.height = canvas.height;
    // the pixels turned by hand: Safari has no canvas filter, and accepts x.filter = '…' silently, so a check on it lies (00:42, the sent
    // picture came out in the complement)
    const x = c.getContext('2d'); x.drawImage(canvas, 0, 0);
    const d = x.getImageData(0, 0, c.width, c.height), p = d.data; for (let i = 0; i < p.length; i += 4) { p[i] = 255 - p[i]; p[i + 1] = 255 - p[i + 1]; p[i + 2] = 255 - p[i + 2]; } x.putImageData(d, 0, 0);
    pinsOnto(c);
    return new Promise((res) => c.toBlob(res, 'image/png'));
  }
  if (!notes.length) return new Promise((res) => canvas.toBlob(res, 'image/png'));
  const c = document.createElement('canvas'); c.width = canvas.width; c.height = canvas.height; c.getContext('2d').drawImage(canvas, 0, 0); pinsOnto(c);
  return new Promise((res) => c.toBlob(res, 'image/png'));
}
// THE ONE ELEMENT · handed (jeitinho motion, approved by Edson 2026-10-23: "make the drawing go up, not down").
// Its reason: the only thing with mass on this page is the sheet the hand sends; your sheet stays under the hand. A copy of the view
// (what was sent) is taken at the tap and rises off the paper only when the session has it (delivered): it lifts, then goes up toward
// the top of the screen, shrinking and fading, ~520 ms, a page lifted off the desk (index.html, .handed.one). A failure drops it unseen;
// reduced motion never flies it; the Pencil or a finger on the sheet removes it that frame.
let handed = null;
function dropHanded() { if (handed) { handed.remove(); handed = null; } }
function takeHanded() {           // right after viewPng() redrew the canvas as the view it sends
  dropHanded();
  const c = document.createElement('canvas');
  c.width = canvas.width; c.height = canvas.height; c.getContext('2d').drawImage(canvas, 0, 0);
  c.className = 'handed one'; c.hidden = true; c.setAttribute('aria-hidden', 'true');
  document.body.appendChild(c); handed = c;
}
function flyHanded() {
  const c = handed; if (!c) return;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) { dropHanded(); return; }
  c.hidden = false; c.classList.add('go');
  const gone = () => { c.remove(); if (handed === c) handed = null; };
  c.addEventListener('animationend', (e) => { if (e.animationName === 'handed') gone(); }); setTimeout(gone, 700);
}
async function send(name) {
  try {
    const shot = viewPng();       // redraws the canvas as the view synchronously, then encodes
    takeHanded();                 // the copy is that same frame, before a new stroke can touch the canvas
    const png = await shot;
    if (!png) { dropHanded(); ui.setSent(false, 'nothing on screen'); return; }
    const said = notesText();
    const r = await api.send(png, name, { sheet: state.sheetId, note: said || undefined });
    if (r.ok && r.delivered && said) { notes.forEach((n) => { if (n.text && n.text.trim()) n.sent = true; }); saveNotes(); placePins(); }
    ui.setSent(!!(r.ok && r.delivered), r.detail);
    if (r.ok && r.delivered) flyHanded(); else dropHanded();
    if (r.delivered) { store.set('lastSession', name); pendingSends.set(r.id, name); }
    saveThumb();
  } catch (err) { dropHanded(); ui.setSent(false, err.message); }
}
function showReply(reply) {       // a quiet card top-right: the session's words, and its picture if it sent one
  // motion: the reply arrives (6 px up, 240 ms, ease-out); a newer reply replaces it in place (motion.become: leaving, then arrival);
  // a tap dismisses it (the leaving, 160 ms)
  const fill = () => {
    box.textContent = '';
    const who = document.createElement('div'); who.className = 'who'; who.textContent = `${reply.from} · ${reply.time.slice(11, 16)}`;
    box.appendChild(who);
    if (reply.text) { const p = document.createElement('div'); p.textContent = reply.text; box.appendChild(p); }
    if (reply.image) { const img = document.createElement('img'); img.src = reply.image; img.alt = ''; box.appendChild(img); }
  };
  let box = document.getElementById('reply');
  if (!box) {
    box = document.createElement('div'); box.id = 'reply'; box.hidden = true;
    box.addEventListener('pointerdown', (e) => { e.stopPropagation(); if (e.target.tagName !== 'IMG') motion.hide(box, () => box.remove()); });
    document.body.appendChild(box);
    fill(); motion.show(box);
  } else motion.become(box, fill);
  store.set('lastReply', reply.id);
}
async function onUnderlay(e) {    // a session placed a picture: on this sheet, refresh; elsewhere, open it unless a hand is on the glass
  const who = e.from || 'claude';
  if (e.sheet === state.sheetId) { await setUnderlay(e.url); if (underlay) showWhole(underlay); ui.toast(`${who} put a picture under this sheet`); return; }
  if (penId !== null || touches.size) { ui.toast(`${who} sent a picture to draw on: it is in ::`); refreshGallery(); return; }
  await openSheet(e.sheet);
  ui.toast(`${who} sent a picture to draw on` + (e.note ? `: ${e.note}` : ''));
  refreshGallery();
}
// a capture from the page around it (cravado's blue circle, Edson 2026-10-26): {rabisco:'underlay', png: data URL} goes under THIS sheet,
// through the same door a session uses (POST /underlay), so it is kept with the sheet and arrives by the event like any placed picture
addEventListener('message', async (e) => {
  if (!e.data || e.data.rabisco !== 'underlay' || !String(e.data.png || '').startsWith('data:image/')) return;
  try {
    // each capture starts a new drawing (Edson 00:33); the one in hand is saved and stays in :: (an empty sheet is reused, not left blank)
    if (sheet.bounds() || underlay || notes.length) await newSheet();
    const blob = await (await fetch(e.data.png)).blob();
    const r = await fetch(`/underlay?sheet=${encodeURIComponent(state.sheetId)}`, { method: 'POST', body: blob, headers: { 'X-From': e.data.from || 'cravado', 'X-Note': encodeURIComponent(e.data.note || 'capture'), 'X-Note-Encoding': 'uri' } });   // headers are latin-1: '›' broke it (00:18)
    if (!r.ok) throw new Error(r.status);
    const j = await r.json(); if (j.url) { await setUnderlay(j.url); if (underlay) showWhole(underlay); }
  } catch (err) { ui.toast('the capture did not land: ' + err.message); }
});
subscribe((e) => {
  if (e.type === 'seen' && pendingSends.has(e.id)) { pendingSends.delete(e.id); ui.toast(`${e.session} saw your drawing`); }
  if (e.type === 'reply') showReply(e);
  if (e.type === 'underlay') onUnderlay(e);
});

// ---------------------------------------------------------------- bind the interface
ui.onTool((id) => { state.tool = id; store.set('tool', id); applyTool(); });
ui.onSize((id, step) => { state.sizes[id] = step; applyTool(); });
ui.onNight((on) => { night = on; paperCss = on ? '#ffffff' : DAY_PAPER; applyTool(); redrawAll(); });
if (ui.night) { night = true; paperCss = '#ffffff'; }   // ui.js may have turned night on while this module was still loading (palette.json lands first)
ui.onColour((hex) => { state.colour = hex; store.set('colour', hex); applyTool(); });
ui.onUndo(undo);
ui.onRedo(redo);
ui.onFit(fitView);
ui.onNew(newSheet);
ui.onOpenSheet(openSheet);
ui.onGrid((mode) => store.set('grid', mode));
ui.onSession((name) => { store.set('lastSession', name); if (parent !== window) parent.postMessage({ rabisco: 'session', name }, '*'); });
ui.onSend(send);
document.getElementById('gridbtn')?.addEventListener('pointerup', () => { leaveSheet().then(refreshGallery); });   // fresh thumbnails when the gallery opens
document.getElementById('session')?.addEventListener('pointerup', refreshSessions);                                  // fresh names when the list opens

// ---------------------------------------------------------------- notes (Edson 2026-10-26 23:48: a rabisco thing, on the paper only;
// a note stays on its sheet and goes only with a send, numbered on the picture, its words appended to the message). Kept per sheet on
// this iPad for now (localStorage), in sheet coordinates so a pin rides the pan and the zoom.
const notesEl = document.getElementById('notes'), noteBtn = document.getElementById('notebtn');
const hintEl = Object.assign(document.createElement('div'), { id: 'notehint', className: 'caption' }); document.body.appendChild(hintEl);
let notes = [], noteArmed = false, openNote = -1;
const NW = { del: 'delete', done: 'done', mic: 'dictate', say: 'type or dictate…', aim: 'tap where the note goes · tap the pin to leave', dictate: 'use the keyboard mic', keyboard: 'tap the keyboard’s mic to dictate' };
function toScreen(x, y) { const k = rect.width / canvas.width; return { x: rect.left + (x - state.view.x) * state.zoom * k, y: rect.top + (y - state.view.y) * state.zoom * k }; }
// kept with the sheet on the Mac (meta.json, Edson 2026-10-27: "stored together with it"); this iPad's copy is only for the moment between
function loadNotes(id, fromServer) { id = id || state.sheetId; closeCard(); notes = fromServer || store.get('notes.' + id, []); openNote = -1; placePins(); }
let notesTimer = null;
function saveNotes() {
  const id = state.sheetId, list = notes.map((n) => ({ x: n.x, y: n.y, text: n.text || '', sent: !!n.sent }));
  store.set('notes.' + id, list);
  clearTimeout(notesTimer); notesTimer = setTimeout(() => api.saveNotes(id, list).catch(() => {}), 600);
}
function placePins() {
  if (!notesEl) return;
  const keep = notesEl.querySelector('.ncard');
  notesEl.querySelectorAll('.npin').forEach((p) => p.remove());
  notes.forEach((n, i) => {
    const p = toScreen(n.x, n.y), el = document.createElement('div');
    el.className = 'npin' + (n.sent ? ' sent' : ''); el.textContent = i + 1; el.style.left = p.x + 'px'; el.style.top = p.y + 'px';
    el.addEventListener('pointerdown', (e) => e.stopPropagation());
    el.addEventListener('pointerup', (e) => { e.stopPropagation(); openCard(i); });
    notesEl.appendChild(el);
  });
  if (keep && openNote >= 0) positionCard(keep, openNote);
}
function positionCard(card, i) {
  const n = notes[i]; if (!n) return; const p = toScreen(n.x, n.y), W = 270;
  const x = p.x + 18 + W > innerWidth - 8 ? p.x - 18 - W : p.x + 18;
  card.style.left = Math.max(8, x) + 'px'; card.style.top = Math.max(8, Math.min(p.y - 10, innerHeight - card.offsetHeight - 90)) + 'px';
}
function closeCard() { notesEl.querySelector('.ncard')?.remove(); openNote = -1; }
function openCard(i) {
  closeCard(); const n = notes[i]; if (!n) return; openNote = i;
  const card = document.createElement('div'); card.className = 'ncard';
  card.innerHTML = `<div class="where">note ${i + 1}${n.sent ? ' · sent' : ''}</div><textarea placeholder="${NW.say}"></textarea>
    <div class="acts"><span class="w" data-a="del">${NW.del}</span><span class="state"></span><span class="r"><span class="mic" data-a="mic" title="${NW.mic}"><svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg></span><span class="w ink" data-a="done">${NW.done}</span></span></div>`;
  ['pointerdown', 'pointermove', 'pointerup'].forEach((t) => card.addEventListener(t, (e) => e.stopPropagation()));
  notesEl.appendChild(card); positionCard(card, i);
  const ta = card.querySelector('textarea'); ta.value = n.text || ''; ta.focus();
  ta.oninput = () => { n.text = ta.value; n.sent = false; saveNotes(); };
  card.querySelector('[data-a=del]').addEventListener('pointerup', () => { notes.splice(i, 1); saveNotes(); closeCard(); placePins(); });
  card.querySelector('[data-a=done]').addEventListener('pointerup', () => { if (!(n.text || '').trim()) { notes.splice(i, 1); saveNotes(); } closeCard(); placePins(); });
  dictation(card, ta);
}
// the mic, as cravado's: tap to start and tap to stop, or hold and talk; what is heard goes into the note, never out by itself
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
function dictation(card, ta) {
  // Safari's speech recognition when it can; otherwise the keyboard's own dictation. A page saved to the home screen (cravado's icon,
  // 2026-10-27 03:29) runs as its own app over http, and iOS does not give it speech recognition: it errors or never starts. So any
  // error, or no sound of it starting within 1.5 s, hands over to the keyboard: the field takes the focus and a line says where the mic is.
  const mic = card.querySelector('[data-a=mic]'), st = card.querySelector('.state'); let rec = null, base = '', t0 = 0, started = false, watch = null;
  const standalone = (() => { try { return window.navigator.standalone === true || window.top.navigator.standalone === true || matchMedia('(display-mode: standalone)').matches; } catch { return matchMedia('(display-mode: standalone)').matches; } })();
  const keyboard = () => { clearTimeout(watch); rec = null; mic.classList.remove('on'); ta.focus(); st.textContent = NW.keyboard; };
  const stop = () => { clearTimeout(watch); if (!rec) return; const r = rec; rec = null; mic.classList.remove('on'); try { r.stop(); } catch {} };
  function start() {
    if (!SR) return keyboard();   // over https the home-screen app may have it: try first, fall back on an error or silence
    base = ta.value ? ta.value.replace(/\s*$/, ' ') : ''; t0 = Date.now(); started = false;
    rec = new SR(); rec.lang = navigator.language || 'pt-BR'; rec.interimResults = true; rec.continuous = true;
    rec.onstart = rec.onaudiostart = () => { started = true; };
    rec.onresult = (e) => { started = true; ta.value = base + [...e.results].map((x) => x[0].transcript).join(' '); ta.dispatchEvent(new Event('input')); };
    rec.onerror = () => { const r = rec; rec = null; try { r && r.abort(); } catch {} keyboard(); };
    rec.onend = () => { if (rec) { rec = null; mic.classList.remove('on'); } };
    try { rec.start(); mic.classList.add('on'); st.textContent = ''; } catch { return keyboard(); }
    watch = setTimeout(() => { if (rec && !started) { try { rec.abort(); } catch {} keyboard(); } }, standalone && location.protocol !== 'https:' ? 1500 : 6000);   // time for the permission prompt
  }
  mic.addEventListener('pointerdown', (e) => { e.preventDefault(); rec ? stop() : start(); });
  mic.addEventListener('pointerup', () => { if (rec && started && Date.now() - t0 > 700) stop(); });
}
function placeNote(cx, cy) {
  const p = toDev(cx, cy); notes.push({ x: p.x, y: p.y, text: '', sent: false }); saveNotes(); placePins(); openCard(notes.length - 1);
}
function arm(on) { noteArmed = on; noteBtn?.classList.toggle('on', on); hintEl.textContent = on ? NW.aim : ''; hintEl.classList.toggle('on', on); }
// the pin: drag it onto the paper, or tap it and then tap the paper (the tap that places a note never draws)
let ndrag = null;
noteBtn?.addEventListener('pointerdown', (e) => { e.preventDefault(); e.stopPropagation(); try { noteBtn.setPointerCapture(e.pointerId); } catch {} ndrag = { x: e.clientX, y: e.clientY, ghost: null }; });
noteBtn?.addEventListener('pointermove', (e) => {
  if (!ndrag) return;
  if (!ndrag.ghost && Math.hypot(e.clientX - ndrag.x, e.clientY - ndrag.y) > 8) { ndrag.ghost = Object.assign(document.createElement('div'), { className: 'npin ghost' }); notesEl.appendChild(ndrag.ghost); }
  if (ndrag.ghost) Object.assign(ndrag.ghost.style, { left: e.clientX + 'px', top: (e.clientY - 28) + 'px' });   // above the finger
});
noteBtn?.addEventListener('pointerup', (e) => { e.stopPropagation(); const d = ndrag; ndrag = null; if (!d) return;
  if (!d.ghost) { arm(!noteArmed); return; } d.ghost.remove(); placeNote(e.clientX, e.clientY - 28); });
noteBtn?.addEventListener('pointercancel', () => { const d = ndrag; ndrag = null; if (d && d.ghost) d.ghost.remove(); arm(true); });
host.addEventListener('pointerdown', (e) => {            // capture phase, on the sheet's container: an armed tap places a note instead of a stroke; a tap closes an open card
  if (noteArmed) { e.stopImmediatePropagation(); e.preventDefault(); arm(false); placeNote(e.clientX, e.clientY); return; }
  if (openNote >= 0) { const n = notes[openNote]; if (n && !(n.text || '').trim()) { notes.splice(openNote, 1); saveNotes(); } closeCard(); placePins(); }
}, true);

pinsHook = placePins;
async function start() {
  resize();
  await new Promise((r) => setTimeout(r, 0));          // let ui.js restore its localStorage state first
  const s = ui.state;
  state.tool = store.get('tool', s.tool || 'hb');
  state.colour = store.get('colour', s.colour || '#2a2a2a');
  state.sizes = { ...state.sizes, ...ui.sizes };
  ui.setTool(state.tool); ui.setColour(state.colour);
  const grid = store.get('grid', null); if (grid) ui.setGrid(grid);
  applyTool();
  if (!state.sheetId) { state.sheetId = newId(); store.set('sheet', state.sheetId); }
  await loadSheet(state.sheetId);
  refreshSessions(); refreshGallery();
  setInterval(refreshSessions, SESSIONS_REFRESH_MS);
  api.replies(1).then((list) => { if (list[0] && list[0].id !== store.get('lastReply', null)) showReply(list[0]); }).catch(() => {});
}
start();

window.rascunho = { sheet, state, api, redrawAll, undo, redo, send, viewPng, get underlay() { return underlay; } };   // for tests
