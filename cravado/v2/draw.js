// draw.js · cravado 0.2's drawing half: rascunho's graphite engine, minimal, on black.
//
// The engine (served read-only from studio/rascunho by the cravado server: one engine, never a copy) draws dark
// pencil on light paper and composites by multiply. Here the canvas is shown through `filter: invert(1)`: the paper
// turns near-black, graphite turns to chalk, the tooth stays. Each colour is drawn as its complement so it inverts back
// to itself (white, yellow, green, blue: the interface's --fg --warn --ok --busy). A picture under the sheet (a frozen
// 3D view, a dimension's drawing) is inverted once on the way in, so it too shows as itself.
//
// Input: the Pencil draws with pressure and tilt; the mouse draws at 0.5; one finger draws until a Pencil has been
// seen (then fingers only pan); two fingers pan and pinch; a trackpad scrolls to pan and pinches (ctrl+wheel) to zoom.

import { createSheet, SS, TILE_DEV, PAPER_RGB, TOOLS, tiltToSpherical } from '/rascunho/sheet.js';

export const COLOURS = [            // name, the colour as seen, the element it comes from
  { id: 'white', css: '--fg' }, { id: 'yellow', css: '--warn' }, { id: 'green', css: '--ok' }, { id: 'blue', css: '--busy' },
];
// colour fix (2026-10-23): blue read --ext, which studio.css never defines, so it fell back to white; --busy is jeitinho's blue
const ZOOM_MIN = 0.15, ZOOM_MAX = 6;

const hex = (rgb) => '#' + rgb.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');
const parse = (s) => { s = s.trim(); if (s.startsWith('#')) return [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16)); const m = s.match(/\d+/g); return m ? m.slice(0, 3).map(Number) : [232, 228, 220]; };
const complement = (rgb) => hex(rgb.map((v) => 255 - v));

/** an image (or canvas) → a canvas with its pixels inverted, so the page's invert shows it as it is */
function inverted(img) {
  const c = document.createElement('canvas'); c.width = img.naturalWidth || img.width; c.height = img.naturalHeight || img.height;
  const x = c.getContext('2d'); x.drawImage(img, 0, 0);
  const d = x.getImageData(0, 0, c.width, c.height), p = d.data;
  for (let i = 0; i < p.length; i += 4) { p[i] = 255 - p[i]; p[i + 1] = 255 - p[i + 1]; p[i + 2] = 255 - p[i + 2]; }
  x.putImageData(d, 0, 0);
  return c;
}

export function createDrawing(host, { onChange, onView } = {}) {
  let rev = 0;                       // goes up on every stroke, undo, picture, pan or zoom: the page sends a board only once per revision
  const bump = () => { rev++; onView && onView(); };
  const canvas = document.createElement('canvas');
  canvas.className = 'draw-canvas';
  canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;filter:invert(1);touch-action:none;display:block';
  host.prepend(canvas);
  const ctx = canvas.getContext('2d', { alpha: false });
  const sheet = createSheet();
  const dpr = Math.min(window.devicePixelRatio || 1, 3);
  const styles = getComputedStyle(document.documentElement);
  const paperCss = complement(parse(styles.getPropertyValue('--bg') || '#000'));   // the paper is drawn as the complement of --bg, so the board inverts to the page's own black
  const palette = Object.fromEntries(COLOURS.map((c) => {
    const seen = parse(styles.getPropertyValue(c.css) || '#e8e4dc');
    return [c.id, { seen: hex(seen), drawn: complement(seen) }];
  }));
  const GRADES = { '2H': 1.6, HB: 1.8, '4B': 2.0 };     // the three pencils of Edson's 03:21 sketch, a little wider than rascunho's: chalk on a board
  const state = { view: { x: 0, y: 0 }, zoom: 1, colour: 'white', tool: 'pencil', grade: 'HB', underlay: null, strokes: 0, penSeen: false };

  function applyTool() {
    if (state.tool === 'eraser') sheet.setTool('eraser', { size: TOOLS.eraser.size * SS / 4 });
    else { sheet.setTool(state.grade, { size: TOOLS[state.grade].size * GRADES[state.grade] * SS / 4 }); sheet.setColour(palette[state.colour].drawn); }
  }
  applyTool();

  // ---- view
  function resize() {
    const r = host.getBoundingClientRect();
    canvas.width = Math.max(1, Math.round(r.width * dpr)); canvas.height = Math.max(1, Math.round(r.height * dpr));
    redraw();
  }
  new ResizeObserver(resize).observe(host);
  const toDev = (cx, cy) => { const r = canvas.getBoundingClientRect(); return { x: state.view.x + (cx - r.left) * dpr / state.zoom, y: state.view.y + (cy - r.top) * dpr / state.zoom }; };

  function drawUnderlay(rect) {
    const u = state.underlay; if (!u) return;
    const z = state.zoom;
    ctx.drawImage(u.img, (u.x - state.view.x) * z, (u.y - state.view.y) * z, u.w * z, u.h * z);
  }
  function redraw() {
    ctx.globalCompositeOperation = 'source-over';
    ctx.fillStyle = paperCss; ctx.fillRect(0, 0, canvas.width, canvas.height);
    sheet.flush();
    drawUnderlay();
    ctx.globalCompositeOperation = 'multiply';
    const z = state.zoom, v = state.view;
    for (const t of sheet.tiles.values()) ctx.drawImage(t.canvas, (t.tx * TILE_DEV - v.x) * z, (t.ty * TILE_DEV - v.y) * z, TILE_DEV * z, TILE_DEV * z);
    ctx.globalCompositeOperation = 'source-over';
  }
  function drawTileRect(t, r) {
    const z = state.zoom, w = r.x1 - r.x0, h = r.y1 - r.y0;
    const sx = t.tx * TILE_DEV + r.x0, sy = t.ty * TILE_DEV + r.y0;
    const dx = (sx - state.view.x) * z, dy = (sy - state.view.y) * z;
    ctx.save(); ctx.beginPath(); ctx.rect(dx, dy, w * z, h * z); ctx.clip();
    ctx.fillStyle = paperCss; ctx.fillRect(dx, dy, w * z, h * z);
    drawUnderlay();
    ctx.globalCompositeOperation = 'multiply';
    ctx.drawImage(t.canvas, r.x0, r.y0, w, h, dx, dy, w * z, h * z);
    ctx.restore();
  }
  const flush = () => sheet.flush(drawTileRect);
  let queued = false;
  const queue = () => { if (queued) return; queued = true; requestAnimationFrame(() => { queued = false; redraw(); }); };

  // ---- strokes
  function sample(ev, kind) {
    const d = toDev(ev.clientX, ev.clientY);
    let alt, az;
    if (typeof ev.altitudeAngle === 'number') { alt = ev.altitudeAngle; az = ev.azimuthAngle; }
    else ({ altitude: alt, azimuth: az } = tiltToSpherical(ev.tiltX || 0, ev.tiltY || 0));
    return [d.x * SS, d.y * SS, kind === 'pen' ? (ev.pressure || 0.5) : 0.8, alt, az];
  }
  let drawId = null, last = null;
  const touches = new Map();
  let gesture = null;

  // iOS: a touch on the board is never a scroll, a zoom of the page, or the start of a selection
  for (const ev of ['touchstart', 'touchmove']) canvas.addEventListener(ev, (e) => e.preventDefault(), { passive: false });
  canvas.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'pen') state.penSeen = true;
    if (e.pointerType === 'touch') {
      touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (touches.size === 2) {                          // two fingers: pan and pinch; a stroke a finger started is dropped
        if (drawId !== null && last) { sheet.strokeEnd(last[0], last[1], 0, last[3], last[4]); sheet.undo(); flush(); drawId = null; queue(); }
        const [a, b] = [...touches.values()];
        gesture = { cx: (a.x + b.x) / 2, cy: (a.y + b.y) / 2, d: Math.hypot(a.x - b.x, a.y - b.y), view: { ...state.view }, zoom: state.zoom };
        return;
      }
      if (state.penSeen || touches.size > 1) return;     // with a Pencil around, a finger only pans
    }
    if (drawId !== null || (e.pointerType === 'mouse' && e.button !== 0)) return;
    drawId = e.pointerId; try { canvas.setPointerCapture(e.pointerId); } catch {}
    last = sample(e, e.pointerType); sheet.strokeBegin(...last); flush();
  });
  canvas.addEventListener('pointermove', (e) => {
    if (e.pointerType === 'touch' && touches.has(e.pointerId)) {
      touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (gesture && touches.size >= 2) {
        const [a, b] = [...touches.values()];
        const cx = (a.x + b.x) / 2, cy = (a.y + b.y) / 2, d = Math.hypot(a.x - b.x, a.y - b.y);
        const z = Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, gesture.zoom * d / (gesture.d || 1)));
        const r = canvas.getBoundingClientRect();
        const wx = gesture.view.x + (gesture.cx - r.left) * dpr / gesture.zoom, wy = gesture.view.y + (gesture.cy - r.top) * dpr / gesture.zoom;
        state.zoom = z; state.view.x = wx - (cx - r.left) * dpr / z; state.view.y = wy - (cy - r.top) * dpr / z;
        queue(); bump(); return;
      }
    }
    if (e.pointerId !== drawId) return;
    const list = e.getCoalescedEvents ? e.getCoalescedEvents() : [];
    for (const ev of list.length ? list : [e]) { last = sample(ev, e.pointerType); sheet.strokeMove(...last); }
    flush();
  });
  const up = (e) => {
    if (e.pointerType === 'touch') { touches.delete(e.pointerId); if (touches.size < 2) gesture = null; }
    if (e.pointerId !== drawId) return;
    sheet.strokeEnd(last[0], last[1], 0, last[3], last[4]); flush();
    drawId = null; last = null; state.strokes++; rev++;
    onChange && onChange(api);
  };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    const r = canvas.getBoundingClientRect();
    if (e.ctrlKey) {                                     // trackpad pinch
      const z = Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, state.zoom * Math.exp(-e.deltaY * 0.01)));
      const wx = state.view.x + (e.clientX - r.left) * dpr / state.zoom, wy = state.view.y + (e.clientY - r.top) * dpr / state.zoom;
      state.zoom = z; state.view.x = wx - (e.clientX - r.left) * dpr / z; state.view.y = wy - (e.clientY - r.top) * dpr / z;
    } else { state.view.x += e.deltaX * dpr / state.zoom; state.view.y += e.deltaY * dpr / state.zoom; }
    queue(); bump();
  }, { passive: false });

  const api = {
    palette, state,
    setColour(id) { state.colour = id; if (state.tool === 'eraser') state.tool = 'pencil'; applyTool(); },
    setTool(t) { state.tool = t; applyTool(); },
    setGrade(g) { state.grade = g; state.tool = 'pencil'; applyTool(); },
    GRADES: Object.keys(GRADES),
    get rev() { return rev; },
    undo() { rev++; if (sheet.undo()) { flush(); queue(); state.strokes = Math.max(0, state.strokes - 1); onChange && onChange(api); return true; } return false; },
    redo() { rev++; if (sheet.redo()) { flush(); queue(); onChange && onChange(api); return true; } return false; },
    clear() { rev++; sheet.clear(); state.strokes = 0; state.underlay = null; queue(); onChange && onChange(api); },
    get empty() { return !sheet.bounds() && !state.underlay; },
    get hasStrokes() { return !!sheet.bounds(); },
    /** put a picture under the drawing (an Image or canvas, as it should be seen), fitted into the current view */
    setUnderlay(img, { fit = 0.94 } = {}) {
      if (!img) { state.underlay = null; queue(); return; }
      const inv = inverted(img);
      const vw = canvas.width / state.zoom, vh = canvas.height / state.zoom;
      const s = Math.min(vw * fit / inv.width, vh * fit / inv.height);
      const w = inv.width * s, h = inv.height * s;
      state.underlay = { img: inv, x: state.view.x + (vw - w) / 2, y: state.view.y + (vh - h) / 2, w, h }; rev++;
      queue(); onChange && onChange(api);
    },
    get hasUnderlay() { return !!state.underlay; },
    /** back to 100% at the origin: a frozen view lies on the board exactly as the viewer showed it */
    resetView() { state.zoom = 1; state.view.x = 0; state.view.y = 0; queue(); },
    /** the drawing (and the picture under it) as it is seen: light lines on black, a PNG blob */
    async png() {
      const blob = await sheet.exportPng({ underlay: state.underlay });
      if (!blob) return null;
      const img = await createImageBitmap(blob);
      const c = inverted(img);
      // the engine exports on its own paper; re-base every pixel on the board's black so the file looks as the screen does:
      // seen = 255 − paper·t  →  255 − (255 − bg)·t, t the pencil's multiply factor per channel
      const x = c.getContext('2d'), id = x.getImageData(0, 0, c.width, c.height), p = id.data, bg = parse(styles.getPropertyValue('--bg') || '#000');
      const k = [0, 1, 2].map((i) => (255 - bg[i]) / PAPER_RGB[i]);
      for (let i = 0; i < p.length; i += 4) for (let j = 0; j < 3; j++) p[i + j] = Math.max(0, Math.min(255, 255 - (255 - p[i + j]) * k[j]));
      x.putImageData(id, 0, 0);
      return new Promise((res) => c.toBlob(res, 'image/png'));
    },
    resize, redraw: queue,
  };
  resize();
  return api;
}
