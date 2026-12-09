// app.js · cravado 0.2: four screens from Edson's map (2026-10-22 04:20): home, product, part, new. Routes below, at the screens.
// Projects > assemblies > parts, by URL hash:
//   #/                      the projects (home)          #/new                       a new project: draw first
//   #/p/<key>               a project                    #/p/<key>/a/<folder>        an assembly
//   #/p/<key>/a/<folder>/part/<id>                       a part (a studio part id, or a project part's name)
//   #/p/<key>/a/<folder>/part/<id>/m/<dim>               measuring one dimension of it (its own screen)
// Wired 2026-10-22 05:15: chat (/api/chat + tools/say.py), new project (/api/newproject), drawn part (/api/drawnpart), studio part (/api/newpart), measure (/api/measure, /api/undo), boards (/api/board).

import { mount } from '../viz.js?v=20261022e';
import { createDrawing, COLOURS } from './draw.js';
import { createChat } from './chat.js';
import { fmt, trust } from './inspector.js';
import { SIGNS, card as signCard, play as signPlay, CHALK } from './gestures.js';
import { createFlat, mockFlat } from './flat.js';
import { createSim, mockSims } from './sim.js';

const $ = (s) => document.querySelector(s);
const WORDS = {
  en: { projects: 'projects', open: 'to measure', assemblies: 'assemblies', drawings: 'drawings', local: 'not saved yet', noProjects: 'no project yet', newProject: 'new project',
    startsOnDrawing: 'A project starts on a drawing.', startsOnDrawingP: 'Draw the idea on the left, with the Pencil, a finger or the mouse. The name comes after the first line.',
    projectName: 'name', startProject: 'start the project →', superseded: 'superseded', studioParts: 'studio parts', parts: 'parts', drawn: 'drawn', noAssembly: 'no assembly yet: it comes from the drawing',
    tapDrawing: 'tap a drawing to put it under the board and draw on it', newDrawing: 'new drawing', noDrawings: 'nothing drawn here yet', versions: 'versions', studioPart: 'studio part', ask: 'ask', measuredByMe: 'measured by me', part: 'part', file: 'file',
    orient: 'prints', gate: 'gate', contacts: 'contacts', measure: 'measure', expect: 'expect', now: 'now', why: 'why', serves: 'serves', answered: 'answered', localOnly: 'kept on this screen until the back end',
    ok: 'ok →', nextAsk: 'next ask →', chat: 'cravado', notConnected: 'not connected yet', say: 'say something', hold: 'hold to talk', voice: 'voice', voiceLater: 'transcribed once connected',
    send: 'send →', clearPicture: 'clear picture', freeze: 'freeze · draw on it', frozen: 'frozen under the drawing', pencil: 'pencil', eraser: 'eraser', undo: 'undo', clear: 'clear',
    hintHome: 'draw the idea', hintHomeS: 'every project starts here', hintNew: 'draw the idea', hintNewS: 'then name it', hintMeasure: '', empty3d: 'the model appears here', sent: 'sent to the chat' },
  pt: { projects: 'projetos', open: 'a medir', assemblies: 'montagens', drawings: 'desenhos', local: 'ainda não salvo', noProjects: 'nenhum projeto ainda', newProject: 'projeto novo',
    startsOnDrawing: 'Um projeto começa num desenho.', startsOnDrawingP: 'Desenhe a ideia à esquerda, com o Pencil, o dedo ou o mouse. O nome vem depois do primeiro traço.',
    projectName: 'nome', startProject: 'começar o projeto →', superseded: 'superada', studioParts: 'peças do estúdio', parts: 'peças', drawn: 'desenhadas', noAssembly: 'nenhuma montagem ainda: ela vem do desenho',
    tapDrawing: 'toque num desenho para pô-lo sob a lousa e desenhar em cima', newDrawing: 'desenho novo', noDrawings: 'nada desenhado aqui ainda', versions: 'versões', studioPart: 'peça do estúdio', ask: 'pergunta', measuredByMe: 'medido por mim', part: 'peça', file: 'arquivo',
    orient: 'imprime', gate: 'portão', contacts: 'contatos', measure: 'medir', expect: 'esperado', now: 'agora', why: 'por quê', serves: 'serve', answered: 'respondido', localOnly: 'guardado nesta tela até o back end',
    ok: 'ok →', nextAsk: 'próxima pergunta →', chat: 'cravado', notConnected: 'ainda não conectado', say: 'diga algo', hold: 'segure para falar', voice: 'voz', voiceLater: 'transcrita quando conectar',
    send: 'enviar →', clearPicture: 'tirar a imagem', freeze: 'congelar · desenhar', frozen: 'congelada sob o desenho', pencil: 'lápis', eraser: 'borracha', undo: 'desfazer', clear: 'limpar',
    hintHome: 'desenhe a ideia', hintHomeS: 'todo projeto começa aqui', hintNew: 'desenhe a ideia', hintNewS: 'depois dê o nome', hintMeasure: '', empty3d: 'o modelo aparece aqui', sent: 'enviado ao chat' },
};
let lang = 'en'; try { lang = localStorage.getItem('cravado.lang') || 'en'; } catch {}
const W = (k) => (WORDS[lang] && WORDS[lang][k]) || WORDS.en[k] || k;

// ---- data (live where the API has it)
const api = (u) => fetch(u + (u.includes('?') ? '&' : '?') + 't=' + Date.now()).then((r) => r.ok ? r.json() : null);
const keyOf = (path) => path.split('/').slice(-3, -2)[0];          // .../<project folder>/parts/cravado.json → the folder name
let PROJECTS = [];
async function loadProjects() {
  const j = await api('/api/job');
  const asm = (await api('/api/assemblies')) || [];
  const live = await Promise.all(((j && j.projects) || []).map(async (p) => {
    const q = 'project=' + encodeURIComponent(p.path);
    const job = await api('/api/job?' + q), sk = (await api('/api/sketches?' + q)) || [];
    const mine = asm.filter((a) => a.project_path === p.path);
    const worst = mine.filter((a) => !a.stale).map((a) => a.worst);
    return { key: keyOf(p.path), path: p.path, name: lang === 'pt' && p.name_pt ? p.name_pt : p.name, open: job ? job.open : 0, assemblies: mine.length, drawings: sk.length,
             worst: worst.includes('red') ? 'red' : worst.includes('amber') || worst.includes('check') ? 'amber' : worst.length ? 'green' : '', asm: mine, sketches: sk, job };
  }));
  PROJECTS = live;                    // projects are real since 05:15 (made on the Mac by /api/newproject); nothing lives only in a browser
}
const project = (key) => PROJECTS.find((p) => p.key === key);

// ---- the three quarters
const draw = createDrawing($('#left'), { onChange: () => { refreshDrawUi(); scheduleSave(); renderInspector(); handMoved(); }, onView: () => { refreshDrawUi(); dropFixed(); } });
const viz = mount($('#viz'), { models: [], lang, view: 7 });

// ═══ motion (jeitinho, MOTION.md; Edson 2026-10-23): the register's gestures come from motion.js (a classic script before this module);
// the page's one element, chalk, is below. Approved in studio/jeitinho/research/motion/studies/cravado/. ═══
const H = document.documentElement;
// the model's wait: the session is turning a drawing into a part. The register's wait runs (the sliding busy hairline on the 3D's top
// rule, .waitbar) and the chat's dots hold still meanwhile: one loop at a time
function modelWait(on) { if (on) H.dataset.busy = 'model'; else delete H.dataset.busy; }
let MAKING = null;                       // {key, kind: 'project' | 'part', sig}: a drawing the session is turning into a part
function land() {                        // the part landed in the 3D and the list: the drawing has become a thing
  // ink only the drawing that was sent: a stroke, undo, pan, zoom or another board since then means the board is no longer
  // that drawing, and the ink stays off (the motion session's open gap, 2026-10-23 22:57)
  const same = MAKING && MAKING.rev === draw.rev && MAKING.board === board.id;
  MAKING = null; modelWait(false); if (same) chalkFix();
}
function handMoved() {                   // undo, clear or the eraser: the ink goes with the chalk (a new stroke keeps it)
  if (FIXED && (draw.state.strokes < FIXED.strokes || draw.state.tool === 'eraser' || !draw.hasStrokes)) dropFixed();
}
// THE ONE ELEMENT, chalk (data-one="chalk" on <html>): the strokes that became the part fix once, chalk → the model's ink (aurum,
// --accent). A canvas over the board with the board's own pixels recoloured, fading in over 1.2 s (fixative settling), never taking the
// Pencil; dropped the moment the view moves (pan, zoom, a new board, a resize). Reason: the hand's line taken up by the machine, at the
// moment it is. It breaks "the chalk never animates" once, after the hand has left.
let FIXED = null;
new ResizeObserver(() => dropFixed()).observe($('#left'));   // a board resized (the iPad turned) redraws itself: the ink would no longer sit on it
function dropFixed() { if (FIXED) { FIXED.el.remove(); FIXED = null; } }
function chalkFix() {
  dropFixed();
  const cv = $('#left canvas.draw-canvas'); if (!cv || !(draw.hasStrokes || draw.hasUnderlay)) return;
  const w = cv.width, h = cv.height, src = cv.getContext('2d').getImageData(0, 0, w, h).data;
  const css = getComputedStyle(H), rgb = (n) => { const v = css.getPropertyValue(n).trim(); return [1, 3, 5].map((i) => parseInt(v.slice(i, i + 2), 16)); };
  const ink = rgb('--accent'), bg = Math.max(...rgb('--bg')), fg = Math.max(...rgb('--fg'));
  const o = document.createElement('canvas'); o.width = w; o.height = h; o.className = 'one fixed';
  const x = o.getContext('2d'), img = x.createImageData(w, h), d = img.data;
  for (let i = 0; i < src.length; i += 4) {                 // the board is drawn inverted: seen = 255 − stored
    const seen = 255 - Math.min(src[i], src[i + 1], src[i + 2]), t = Math.max(0, Math.min(1, (seen - bg) / (fg - bg)));
    if (t < 0.05) continue;
    d[i] = ink[0]; d[i + 1] = ink[1]; d[i + 2] = ink[2]; d[i + 3] = Math.round(255 * t);
  }
  x.putImageData(img, 0, 0);
  $('#left').append(o);
  FIXED = { el: o, strokes: draw.state.strokes };
  requestAnimationFrame(() => requestAnimationFrame(() => o.classList.add('on')));
}
const SEEN = new Map();                  // project → the part ids already listed: only a part that lands arrives; a tap or a poll re-enters nothing
let LANDED = null;                       // {key, n, sq, kind: 'measure' | 'undo'}: the number that lands in the inspector after go()
let constructed = false;
const chat = createChat($('#chat'), { words: W });
// the window's three panes (Edson 2026-10-24): 3d is the viewer above; 2d the flat; sim the moving model. Both mocked in the UI phase
const flat = createFlat($('#q2d'));
const sim = createSim($('#qsim'), { words: W, onParams: () => renderSimInsp() });

// drawing tools
function buildTools() {
  // rascunho's row (Edson 03:38): undo redo · 2H HB 4B eraser · four dots · clear, in words. No boxes: the active tool is full ink
  // with a hairline under it, the others half; the chosen colour grows and wears a ring
  const pen = draw.state.tool === 'pencil';
  const UNDO = '<svg viewBox="0 0 24 24"><path d="M5 9.5h9.5a4.75 4.75 0 0 1 0 9.5H9"/><path d="M8.5 6 5 9.5 8.5 13"/></svg>';
  const REDO = '<svg viewBox="0 0 24 24"><path d="M19 9.5H9.5a4.75 4.75 0 0 0 0 9.5H15"/><path d="M15.5 6 19 9.5 15.5 13"/></svg>';
  // two lines at the bottom right (Edson 04:50 / 05:05, option X): the inks alone above; undo redo, the grades, the eraser, the signs and the
  // pages (history) below, all icons but the grades. The + is gone from the row (05:05): a new board comes from the pages, where the + is
  // the first tile (Edson 2026-10-25). 05:08: the signs sit at the
  // left of the inks, and there is no redo
  const SIGN = '<svg viewBox="0 0 24 24"><path d="M4 16c3-8 6-8 8 0s5 8 8 0"/><circle cx="4" cy="16" r="1.3" style="fill:currentColor;stroke:none"/></svg>';   // one gesture: a stroke and where it starts
  const ERASER = '<svg viewBox="0 0 24 24"><path d="M3.8 15.2 13 6a2 2 0 0 1 2.8 0l3.2 3.2a2 2 0 0 1 0 2.8L11.5 19.5H7.3l-3.5-3.5a.6.6 0 0 1 0-.8z"/><path d="m8.5 10.5 6 6"/></svg>';   // a rubber, its band
  $('#dtools').innerHTML = `<div class="drow">`
    + `<button class="dctl" data-t="signs" title="${W('signs')}">${SIGN}</button><span class="dgap"></span>`   // the signs at the left of the inks (05:08)
    + COLOURS.map((c) => `<button class="dcol ${draw.state.colour === c.id ? 'on' : ''}" data-c="${c.id}" title="${c.id}" style="color:var(${c.css})"><i></i></button>`).join('')
    + `</div><div class="drow">`
    + `<button class="dctl" data-t="undo" title="${W('undo')}">${UNDO}</button>`   // no redo (05:08)
    + `<span class="dgap"></span>`
    + draw.GRADES.map((g) => `<button class="dtool ${pen && draw.state.grade === g ? 'on' : ''}" data-g="${g}">${g}</button>`).join('')
    + `<button class="dtool ico ${draw.state.tool === 'eraser' ? 'on' : ''}" data-t="eraser" title="${W('eraser')}">${ERASER}</button>`
    + `<span class="dgap"></span>`
    + `<button class="dctl" data-t="history" title="${W('drawings')}"><svg viewBox="0 0 24 24" class="dots"><circle cx="7.5" cy="8.5" r="1.5"/><circle cx="16.5" cy="8.5" r="1.5"/><circle cx="7.5" cy="15.5" r="1.5"/><circle cx="16.5" cy="15.5" r="1.5"/></svg></button>`
    + `</div>`;
  const press = (b) => { b.classList.add('pressed'); setTimeout(() => b.classList.remove('pressed'), 120); };   // the lift, 120 ms (motion)
  $('#dtools').querySelectorAll('[data-g]').forEach((b) => b.onclick = () => { draw.setGrade(b.dataset.g); buildTools(); });
  $('#dtools').querySelectorAll('[data-c]').forEach((b) => b.onclick = () => { draw.setColour(b.dataset.c); buildTools(); });
  $('#dtools').querySelectorAll('[data-t]').forEach((b) => b.onclick = () => {
    const t = b.dataset.t;
    if (t === 'eraser') { draw.setTool(draw.state.tool === 'eraser' ? 'pencil' : 'eraser'); buildTools(); }
    if (t === 'undo') { draw.undo(); press(b); }
    if (t === 'redo') { draw.redo(); press(b); }
    if (t === 'new') { newBoard(); press(b); }                                   // + (Edson 04:21): a new drawing; this one stays in the dots
    if (t === 'clear') { clearTimeout(saveTimer); board.dirty = false; const u = draw.state.underlay; draw.clear(); if (u) { draw.state.underlay = u; draw.redraw(); } press(b); }   // clear (Edson 04:22): really clear, nothing saved; the next line drawn overwrites this board in the dots; the picture under it stays
    if (t === 'signs') { $('#signsov').classList.contains('on') ? $('#signsov').classList.remove('on') : openSigns(); }   // a toggle (05:11)
    if (t === 'history') { $('#history').classList.contains('on') ? $('#history').classList.remove('on') : openHistory(); }
    refreshDrawUi();
  });
}
// a stroke on the board folds the open terminal (05:11): the Pencil, or the mouse on the Mac, landing on the canvas
$('#left').addEventListener('pointerdown', (e) => {
  if (chat.isOpen && e.target.classList.contains('draw-canvas') && (e.pointerType === 'pen' || e.pointerType === 'mouse')) chat.show(false);
}, true);
let sentRev = -1;              // the board's revision when it was last sent: send stays off until the board changes (Edson 06:58)
function refreshDrawUi() {
  $('#send').disabled = draw.empty || draw.rev === sentRev; $('#send').title = W('send'); $('#send').classList.remove('lift');
  $('#hint').style.opacity = draw.empty ? 1 : 0;
}
// ---- the history (Edson 03:47): every board is kept. A board is saved as he draws (a moment after each stroke); freeze,
// clear, opening a drawing or leaving the project starts a new board and the old one stays in the four dots. A board
// with no stroke on it (a bare frozen view) is not kept.
const pad2 = (n) => String(n).padStart(2, '0');
const newId = () => { const d = new Date(); return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}_${pad2(d.getHours())}-${pad2(d.getMinutes())}-${pad2(d.getSeconds())}`; };
function spaceOf(r) {                      // where a board lives: the project's sketches/, or cravado's boards/<key>/
  const p = project(r.p);
  return p && p.path ? 'project=' + encodeURIComponent(p.path) : 'space=' + encodeURIComponent((r.p || 'home').toLowerCase().replace(/[^a-z0-9-]/g, '-'));
}
let board = { id: newId(), space: 'space=home', dirty: false }, saveTimer = null, saving = Promise.resolve();
function scheduleSave() { if (!draw.hasStrokes) return; board.dirty = true; clearTimeout(saveTimer); saveTimer = setTimeout(saveBoard, 1200); }
function saveBoard() {
  clearTimeout(saveTimer);
  if (!board.dirty || !draw.hasStrokes) return saving;
  const b = { ...board }; board.dirty = false;
  saving = saving.then(async () => {
    const png = await draw.png(); if (!png) return;
    const r = await fetch(`/api/board?id=${b.id}&${b.space}`, { method: 'POST', body: png }).catch(() => null);
    if (!r || !r.ok) { board.dirty = true; return; }   // kept dirty: the next save tries again
    if ($('#history').classList.contains('on')) openHistory();
  });
  return saving;
}
async function newBoard(space) {            // keep the board in hand, then a clean one
  await saveBoard();
  dropFixed(); draw.clear(); board = { id: newId(), space: space || spaceOf(route), dirty: false };
  if (board.id === lastBoardId) board.id += '-' + Date.now() % 1000;   // two boards in one second
  lastBoardId = board.id;
}
let lastBoardId = '';
// thumbnails: light paper turns to chalk (class light, inverted in CSS); a dark picture stays as it is
function lightThumbs(root) {
  root.querySelectorAll('img').forEach((im) => {
    const judge = () => { try { const c = document.createElement('canvas'); c.width = c.height = 16; const g = c.getContext('2d'); g.drawImage(im, 0, 0, 16, 16);
      const d = g.getImageData(0, 0, 16, 16).data; let s = 0; for (let i = 0; i < d.length; i += 4) s += d[i] + d[i + 1] + d[i + 2];
      im.classList.toggle('light', s / 768 > 128); } catch {} };
    im.complete ? judge() : im.addEventListener('load', judge, { once: true });
  });
}
// the gestures (Edson 07:21, renamed 07:29): all twelve over the board at once, drawing themselves; any tap closes them
document.body.insertAdjacentHTML('beforeend', CHALK);
function openSigns() {
  const o = $('#signsov');
  o.innerHTML = SIGNS.map(signCard).join('');
  o.classList.add('on');
  o.querySelectorAll('.sign').forEach((el, i) => signPlay(el, i * 160));
  o.onclick = () => o.classList.remove('on');
}
// the four dots: every drawing of this project (his sheets and the boards), newest first
async function openHistory() {
  const h = $('#history'); h.classList.add('on');
  const list = (await api('/api/sketches?' + spaceOf(route))) || [];
  h.innerHTML = `<div class="hhead"><span class="label">${W('drawings')} · ${list.length}</span><button class="dctl" id="hclose" title="close"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>
    <div class="hgrid"><button class="hnew" id="hnew" title="${W('newDrawing')}">${PLUS}</button>${list.map((s) => `<button data-open="${s.url}" class="${s.name === 'board_' + board.id + '.png' ? 'now' : ''} ${s.board ? 'board' : 'sheet'}" title="${s.name}"><img src="${s.url}" alt="" loading="lazy"><span>${s.at.slice(5)}</span></button>`).join('')}</div>${list.length ? '' : `<p class="faint">${W('noDrawings')}</p>`}`;
  h.querySelector('#hclose').onclick = () => h.classList.remove('on');
  // the + (Edson 2026-10-25, back from 05:05): the first page is a clean sheet. The board in hand is kept in the dots, nothing under the new one
  h.querySelector('#hnew').onclick = async () => { h.classList.remove('on'); await newBoard(); refreshDrawUi(); };
  lightThumbs(h);
  h.querySelectorAll('[data-open]').forEach((b) => b.onclick = async () => { h.classList.remove('on'); await newBoard(); under(b.dataset.open); });
}
$('#send').onclick = async () => {
  const blob = await draw.png(); if (!blob) return;
  sentRev = draw.rev;
  await chat.postDrawing(blob, crumbText());
  $('#send').classList.add('lift'); setTimeout(refreshDrawUi, 900);
};
// freeze the 3D view under the drawing
$('#freeze').onclick = async () => {
  // whichever pane is up goes under the drawing (Edson 2026-10-24 01:37: the snap is always there). The 3D: the same camera rendered at
  // the board's size and the same scale on screen, laid at 100% over the whole board (07:59). The flat and the sim: their pixels as
  // seen, centred on a board-sized black, so a line he draws over them means the same millimetres it meant in the pane
  const b = $('#left').getBoundingClientRect(), W = Math.round(b.width), H = Math.round(b.height);
  const view = route.screen === 'product' ? route.view : '3d';
  let src;
  if (view === '2d') src = await flat.snapshot();
  else if (view === 'sim') src = sim.snapshot();
  else { const url = viz.snapshot({ width: W, height: H }); src = await new Promise((res) => { const im = new Image(); im.onload = () => res(im); im.src = url; }); }
  if (!src) return;
  await newBoard();
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const x = c.getContext('2d'); x.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg') || '#000'; x.fillRect(0, 0, W, H);
  const sw = src.naturalWidth || src.width, sh = src.naturalHeight || src.height;
  const dpr = src.dpr || 1;                                   // a canvas drawn at device pixels comes back to CSS pixels: the same size on screen
  const dw = sw / dpr, dh = sh / dpr;
  x.drawImage(src, Math.round((W - dw) / 2), Math.round((H - dh) / 2), dw, dh);
  draw.resetView(); draw.setUnderlay(c, { fit: 1 }); refreshDrawUi();
  const f = $('#freeze'); f.classList.add('lift'); setTimeout(() => f.classList.remove('lift'), 120);   // motion: the lift on the seam, never a white flash (vow 9)
};
// the frozen view laid on the page's black (the viewer renders on transparent)
function onBlack(img) {
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const x = c.getContext('2d'); x.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg') || '#000'; x.fillRect(0, 0, c.width, c.height);
  x.drawImage(img, 0, 0); return c;
}
// the frozen view cropped to the model (the viewer's empty margin and faint floor grid left out), so it fills the board
function cropToModel(img) {
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const x = c.getContext('2d');
  // the viewer renders on a transparent background: lay it on the page's black first (iPad Safari turned a transparent
  // freeze into a white board, 06:32)
  x.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--bg') || '#000'; x.fillRect(0, 0, c.width, c.height);
  x.drawImage(img, 0, 0);
  const d = x.getImageData(0, 0, c.width, c.height).data, bg = [d[0], d[1], d[2]];
  let x0 = c.width, y0 = c.height, x1 = -1, y1 = -1;
  for (let y = 0; y < c.height; y += 2) for (let i = 0; i < c.width; i += 2) {
    const o = (y * c.width + i) * 4;
    if (Math.abs(d[o] - bg[0]) + Math.abs(d[o + 1] - bg[1]) + Math.abs(d[o + 2] - bg[2]) > 70) { if (i < x0) x0 = i; if (i > x1) x1 = i; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  }
  if (x1 < 0) return img;
  const m = Math.round(Math.max(x1 - x0, y1 - y0) * 0.06);
  x0 = Math.max(0, x0 - m); y0 = Math.max(0, y0 - m); x1 = Math.min(c.width, x1 + m); y1 = Math.min(c.height, y1 + m);
  const o = document.createElement('canvas'); o.width = x1 - x0; o.height = y1 - y0;
  o.getContext('2d').drawImage(c, x0, y0, o.width, o.height, 0, 0, o.width, o.height);
  return o;
}
// a picture (a drawing from the inspector, a dimension's figure) under the board
function under(url) {
  const img = new Image(); img.crossOrigin = 'anonymous';
  img.onload = () => {
    const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
    const x = c.getContext('2d'); x.drawImage(img, 0, 0);
    const s = x.getImageData(0, 0, c.width, c.height), d = s.data; let sum = 0;
    for (let i = 0; i < d.length; i += 400) sum += d[i] + d[i + 1] + d[i + 2];
    if (sum / (d.length / 400) / 3 > 128) {                  // light paper: invert it so the sheet lies on the board as chalk
      for (let i = 0; i < d.length; i += 4) { d[i] = 255 - d[i]; d[i + 1] = 255 - d[i + 1]; d[i + 2] = 255 - d[i + 2]; }
      x.putImageData(s, 0, 0);
    }
    draw.setUnderlay(c); refreshDrawUi();
  };
  img.src = url;
}
async function underSvg(url) {
  const r = await fetch(url); if (!r.ok) return;
  let svg = await r.text();
  // the figure's own lines in the board's colours, then rasterised: bone lines, the asked dimension in aurum
  const css = getComputedStyle(document.documentElement), c = (n) => css.getPropertyValue(n).trim();
  svg = svg.replace('<svg ', `<svg style="background:${c('--bg')}" `).replace('>', `><style>line,rect,circle,path{fill:none;stroke:${c('--fg')};stroke-width:1.2;vector-effect:non-scaling-stroke}.q,.dim,.hid{stroke:${c('--quiet')}}.hid{stroke-dasharray:4 3}.cl{stroke:${c('--faint')};stroke-dasharray:9 3 2 3}.lit{stroke:${c('--warn')};stroke-width:2}text{font:11px ui-monospace,Menlo,monospace;fill:${c('--quiet')};stroke:none}text.lit{fill:${c('--warn')};font-size:13px}text.q,text.cap{fill:${c('--faint')}}</style>`);
  const img = new Image();
  img.onload = () => { const cv = document.createElement('canvas'); cv.width = 1200; cv.height = 1200; const x = cv.getContext('2d'); x.drawImage(img, 0, 0, 1200, 1200); draw.setUnderlay(cv); refreshDrawUi(); };
  img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
}

// ---- the four screens (Edson's map, 2026-10-22 04:20)
//   #/                                home: the latest product, big | products · studio parts
//   #/p/<key>[/a/<folder>]            product home: board | 3D (assemblies across its top) over chat | parts
//   #/p/<key>/a/<folder>/part/<id>    a part in its assembly        #/s/<id>   a studio part from the shelf
//   …/d/<dim>                         the same part with one size open (measuring lives here now)
//   #/new  ·  #/p/<key>/new           new: draw a product part | dump a studio part, and the chat
Object.assign(WORDS.en, { products: 'products', newProduct: 'new product', productPart: 'a product part', productPartS: 'draw it here, then send it', studioPart: 'a studio part',
  dumpBig: 'drop it here', dumpS: 'photos, PDFs, links, a page of text, anything about the part', dumpName: 'its name (a few words)', dumpNotes: 'links or notes', dumpGo: 'make the studio part →',
  dumpWorking: 'making it…', dumpDone: 'made. cravado is reading it now.', noParts: 'no part yet: draw one, or +', next: 'next', source: 'source', noteWord: 'note', partDrawings: 'drawings', noAsm: 'no assembly yet', signs: 'gestures', thinking: 'thinking', offline: 'the Mac is not answering', notSent: 'not sent: try again', sessionAway: 'saved; cravado is away, it reads it when back', dictate: 'use the keyboard’s mic to dictate', reading: 'cravado is reading the drawing…', newPart: 'new part', newStudioPart: 'new studio part', hintHome: 'a new project starts here', hintHomeS: 'draw it, then +', projName: 'the project\'s name', measureBtn: 'measure', newPartHint: 'draw the new part', newPartHintS: 'then +: I make it and put it in the list', newPartSay: 'new part: ',
  // the three panes (2026-10-24)
  t3d: '3d', t2d: '2d', tsim: 'sim', flat: 'flat', sizes: 'sizes', simulations: 'simulations', parameters: 'parameters', play: 'play', pause: 'pause', newSim: 'new simulation', newSimSay: 'new simulation: ', noSim: 'no simulation yet: tell me what should move', noFlat: 'no flat yet: it comes from the assembly', fromLedger: 'from the ledger · a what-if here changes nothing', mock: 'mock' });
Object.assign(WORDS.pt, { products: 'produtos', newProduct: 'produto novo', productPart: 'uma peça do produto', productPartS: 'desenhe aqui e envie', studioPart: 'uma peça do estúdio',
  dumpBig: 'solte aqui', dumpS: 'fotos, PDFs, links, uma página de texto, tudo sobre a peça', dumpName: 'o nome (poucas palavras)', dumpNotes: 'links ou notas', dumpGo: 'criar a peça do estúdio →',
  dumpWorking: 'criando…', dumpDone: 'criada. o cravado está lendo agora.', noParts: 'nenhuma peça ainda: desenhe uma, ou +', next: 'próxima', source: 'fonte', noteWord: 'nota', partDrawings: 'desenhos', noAsm: 'nenhuma montagem ainda', signs: 'gestos', thinking: 'pensando', offline: 'o Mac não responde', notSent: 'não enviado: tente de novo', sessionAway: 'guardado; o cravado está fora, lê quando voltar', dictate: 'use o microfone do teclado para ditar', reading: 'o cravado está lendo o desenho…', newPart: 'peça nova', newStudioPart: 'peça do estúdio nova', hintHome: 'um projeto novo começa aqui', hintHomeS: 'desenhe, depois +', projName: 'o nome do projeto', measureBtn: 'medir', newPartHint: 'desenhe a peça nova', newPartHintS: 'depois +: eu crio e ponho na lista', newPartSay: 'peça nova: ',
  t3d: '3d', t2d: '2d', tsim: 'sim', flat: 'planificada', sizes: 'medidas', simulations: 'simulações', parameters: 'parâmetros', play: 'tocar', pause: 'pausa', newSim: 'simulação nova', newSimSay: 'simulação nova: ', noSim: 'nenhuma simulação ainda: diga o que deve se mover', noFlat: 'nenhuma planificação ainda: ela vem da montagem', fromLedger: 'da tabela · um e-se aqui não muda nada', mock: 'simulado' });
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const enc = encodeURIComponent;
const wireGo = (root) => root.querySelectorAll('[data-go]').forEach((b) => b.onclick = () => { location.hash = b.dataset.go; });
const PLUS = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.5v19M2.5 12h19"/></svg>';
const SOURCED = ['measured', 'extrapolated', 'intent'];

let route = { screen: 'home' };
function parse() {
  const h = decodeURIComponent(location.hash.replace(/^#\/?/, '')).split('/').filter(Boolean);
  const r = { screen: 'home' };
  if (h[0] === 'new') return { screen: 'new' };
  if (h[0] === 's') return { screen: 'part', studio: h[1], part: h[1], dim: h[2] === 'd' ? h[3] : null };
  if (h[0] !== 'p') return r;
  r.screen = 'product'; r.p = h[1]; r.view = '3d';
  let i = 2;
  if (h[i] === 'new') return { screen: 'newpart', p: h[1] };
  if (h[i] === 'a') { r.a = h[i + 1]; i += 2; }
  if (h[i] === 'v') { r.view = ['3d', '2d', 'sim'].includes(h[i + 1]) ? h[i + 1] : '3d'; if (r.view === 'sim' && h[i + 2] && h[i + 2] !== 'part') { r.sim = h[i + 2]; i += 1; } i += 2; }   // …/v/2d · …/v/sim/<folder>
  if (h[i] === 'part') { r.screen = 'part'; r.part = h[i + 1]; i += 2; }
  if (h[i] === 'd') r.dim = h[i + 1];
  return r;
}
// the three panes of a project's window (Edson 2026-10-24): the words on the strip, each a link that keeps the project and the assembly
function renderTabs() {
  const el = $('#tabs');
  if (route.screen !== 'product') { el.innerHTML = ''; return; }
  el.innerHTML = [['3d', ''], ['2d', '/v/2d'], ['sim', '/v/sim']].map(([v, h]) => `<button class="${(route.view || '3d') === v ? 'on' : ''}" data-go="${productBase(route)}${h}">${W('t' + v)}</button>`).join('');
  wireGo(el);
}
let ASM = null, PART = null, ITEM = null, ASKS = [], lastProject = '', STUDIO = [];
const productBase = (r) => `#/p/${r.p}` + (r.a ? `/a/${r.a}` : '');
const partBase = (r) => r.studio && !r.p ? `#/s/${enc(r.studio)}` : `${productBase(r)}/part/${enc(r.part)}`;
function crumbText() { return [project(route.p)?.name, ASM?.name, PART?.name || ITEM?.name, route.dim].filter(Boolean).join(' › '); }
function crumbs() {
  const out = [], p = project(route.p);
  if (p) out.push([p.name, `#/p/${p.key}`]);
  if (route.screen === 'part') out.push([(PART && PART.name) || (ITEM && ITEM.name) || route.part, partBase(route)]);
  if (route.screen === 'new') out.push([W('newStudioPart'), location.hash]);
  $('#crumbs').innerHTML = out.map(([t, h], i) => `${i ? '<i>›</i>' : ''}<a href="${h}">${esc(t)}</a>`).join('');
}
const renderInspector = () => newpState();   // the board's onChange calls this

async function go() {
  route = parse(); ASM = null; PART = null; ITEM = null; ASKS = [];
  const p = project(route.p);
  const was = $('main').dataset.screen;
  $('main').dataset.screen = route.screen;
  $('main').dataset.view = route.screen === 'product' ? (route.view || '3d') : '3d';
  if (!(route.screen === 'product' && route.view === 'sim')) sim.close();   // the stage runs only while it is the pane up
  // motion: a screen change is a cut; the right-hand quarters fade in over 120 ms, usable at once. The board never: it is the board.
  if (constructed && was !== route.screen) ['#q3d', '#chat', '#insp', '#lists', '#drawings', '#dump', '#hero'].forEach((s) => { const c = $(s); c.classList.remove('enter'); void c.offsetWidth; c.classList.add('enter'); setTimeout(() => c.classList.remove('enter'), 200); });
  if (MAKING && route.p !== MAKING.key) modelWait(false);   // the wait is shown where it happens; it comes back with the project
  $('#history').classList.remove('on');
  if (p && p.job) ASKS = p.job.asks || [];
  // the assembly in hand: the one named, else the product's newest
  if (p && p.path && (route.screen === 'product' || (route.screen === 'part' && !route.studio))) {
    const live = p.asm.filter((x) => !x.stale);
    const a = route.a || (live.sort((x, y) => String(y.updated || '').localeCompare(String(x.updated || '')))[0] || {}).folder;
    if (a) { ASM = await api(`/api/assembly?a=${enc(a)}&project=${enc(p.path)}`); if (ASM && !route.a) route.a = ASM.folder || a; }
  }
  if (route.screen === 'part') {
    ITEM = ASM ? ASM.items.find((i) => (i.kind === 'studio' ? i.studio : i.name) === route.part) : null;
    const sid = route.studio || (ITEM && ITEM.kind === 'studio' ? ITEM.studio : null);
    if (sid) PART = await api(`/api/part?id=${enc(sid)}`);
  }
  crumbs(); renderTabs();
  // a board belongs to a product: a fresh one when the product changes
  if (route.screen === 'product' || route.screen === 'home' || route.screen === 'newpart') {
    // a fresh board on every screen change that is not inside one project (home → project included: the home drawing stays home)
    const key = route.screen + ':' + (route.p || '');
    if (key !== lastProject && !lastProject && draw.hasStrokes) {
      // the first opening: what he drew while the page was still loading stays on this screen's board (Edson 20:10: the
      // Pencil seemed dead for a while after opening; the strokes were drawn, then wiped by this first fresh board)
      board.space = spaceOf(route); scheduleSave();
    } else if (key !== lastProject) {
      await newBoard(spaceOf(route));
      // opening a project puts its last drawing on the board, as a picture to draw over (07:08); a new stroke makes a new board
      const p = project(route.p);
      const sk = (p && p.sketches) || [];
      const last = route.screen === 'product' && (sk.find((f) => /^board_|^part_|^rascunho/.test(f.name)) || null);   // his own drawing, not a picture of cravado's
      if (last && !draw.hasStrokes) under(last.url);
    }
    lastProject = key;
    const hint = route.screen === 'home' ? [W('hintHome'), W('hintHomeS')] : route.screen === 'newpart' ? [W('newPartHint'), W('newPartHintS')] : null;
    $('#hint').innerHTML = hint ? `${hint[0]}<small>${hint[1]}</small>` : '';
    refreshDrawUi();
  }
  if (route.screen === 'home') renderHome();
  if (route.screen === 'product' && route.view === '2d') { render3d(ASM, null); flat.load(ASM ? mockFlat(ASM) : null); renderFlatInsp(); }   // MOCK: the flat is stubbed until the back end sections the parts
  else if (route.screen === 'product' && route.view === 'sim') { renderSims(); }
  else if (route.screen === 'product') { LIT = null; SOLO = false; render3d(ASM, null); renderParts(); }
  if (route.screen === 'part') { render3d(ASM, route.part); renderPart(); }
  if (route.screen === 'new' || route.screen === 'newpart') renderDump();
  newpState();
  if (!['product', 'new', 'newpart'].includes(route.screen)) chat.close();
  if (route.screen === 'product' || route.screen === 'new' || route.screen === 'newpart') {
    const greet = route.screen === 'new' ? (lang === 'pt' ? 'Uma peça do estúdio nova. Solte à esquerda tudo o que tiver sobre ela, e me diga o que importa.' : 'A new studio part. Drop on the left everything you have about it, and tell me what matters.')
      : (lang === 'pt' ? `Estamos em ${crumbText()}. Desenhe por cima do modelo (congelar) ou me escreva.` : `We are in ${crumbText()}. Draw on top of the model (freeze) or write to me.`);
    chat.open(route.screen === 'new' ? 'space=new-studio-part' : spaceOf(route), greet, crumbText());
  }
  if (route.screen === 'product' && !ASM) waitForModel();
  // motion: the drawing the session was turning into a part has landed (a project's first model), or a new part is still being made
  if (MAKING && MAKING.key === route.p && route.screen === 'product' && ASM) {
    if (MAKING.kind === 'project') land();
    else { if (!MAKING.sig) MAKING.sig = sig(ASM); modelWait(true); }
  }
}

// ---- home: a blank board for a new project | projects (bigger) · studio parts (+ → the new part page)
async function renderHome() {
  STUDIO = (await api('/api/parts')) || [];
  const dot = (s) => s.flag ? 'flag' : (s.counts && s.counts.low ? 'low' : 'green');
  $('#lists').innerHTML = `<div class="cols">
    <div class="col"><span class="label">${W('projects')}</span>
      ${PROJECTS.map((p) => `<div class="row" data-go="#/p/${p.key}"><i class="sq ${p.worst || ''}"></i><span class="nm serif">${esc(p.name)}</span><span class="n">${p.open ? p.open + ' ' + W('open') : ''}</span><span class="sub">${p.assemblies} ${W('assemblies')} · ${p.drawings} ${W('drawings')}${p.mock ? ` <i>· ${W('local')}</i>` : ''}</span></div>`).join('')}</div>
    <div class="col"><span class="label">${W('studioParts')}</span>
      ${STUDIO.map((s) => `<div class="row" data-go="#/s/${enc(s.id)}"><i class="sq ${dot(s)}"></i><span class="nm">${esc(s.sku || s.name)}</span><span class="n">${esc(s.reason || '')}</span></div>`).join('')}
      <button class="plus" data-go="#/new" title="${W('studioPart')}">${PLUS}</button></div></div>`;
  wireGo($('#lists'));
}
// the + on the board: on home it makes a project of the drawing, on a project's new part page a part (no name asked:
// the session names it from what he drew or wrote, and makes a first rough model so the 3D is never empty)
function newpState() { const b = $('#pstart'); if (b) b.disabled = !draw.hasStrokes; }
$('#pstart').onclick = async () => {
  if (!draw.hasStrokes) return;
  const b = $('#pstart'); b.disabled = true;
  const png = await draw.png(), id = newId();
  clearTimeout(saveTimer); board.dirty = false;                // the drawing goes to the project, not to the board history
  if (route.screen === 'home') {
    const r = await fetch(`/api/newproject?id=${id}`, { method: 'POST', body: png }).then((x) => x.json()).catch(() => null);
    if (!r || !r.ok) { b.disabled = false; return; }
    await loadProjects();
    // the drawing stays on the board (Edson 05:05): it is now the project's first sketch, and further strokes save into it
    board = { id, space: 'project=' + enc(r.path), dirty: false }; lastBoardId = id;
    MAKING = { key: r.key, kind: 'project', rev: draw.rev, board: board.id };   // motion: the session is turning this drawing into the project's first model
    lastProject = 'product:' + r.key;
    location.hash = `#/p/${r.key}`;
  } else if (route.screen === 'newpart') {
    const p = project(route.p);
    const r = await fetch(`/api/drawnpart?id=${id}&project=${enc(p.path)}`, { method: 'POST', body: png }).then((x) => x.json()).catch(() => null);
    if (!r || !r.ok) { b.disabled = false; return; }
    draw.clear();
    MAKING = { key: p.key, kind: 'part', rev: draw.rev, board: board.id };      // motion: the session is turning this drawing into a new part (the board is cleared: nothing to ink)
    location.hash = `#/p/${p.key}`;
  }
};
// a project born a moment ago has no model yet: the 3D says so and looks again until the session has made one
let waiting = null;
function waitForModel() {
  clearTimeout(waiting);
  motion.say($('#empty3d'), W('reading'));   // motion: the word fades in; the wait itself is the sliding hairline
  if (MAKING && MAKING.key === route.p) modelWait(true);
  waiting = setTimeout(async () => {
    if (route.screen !== 'product' || ASM) return;
    await loadProjects(); const p = project(route.p);
    if (p && p.asm.some((a) => !a.stale)) go(); else waitForModel();
  }, 6000);
}

// ---- project: the inspector lists the parts. A tap lights the part in the 3D (the rest ghosted); measure opens the part
// screen; + starts a new part on the board (the chat can also make parts: back-end phase)
let LIT = null, SOLO = false;   // tap 1: lit in context · tap 2: the part alone, filling the view · tap 3: back to all (Edson 20:09: small parts are lost in the context)
function renderParts() {
  const el = $('#insp'), p = project(route.p);
  if (!p) { el.innerHTML = ''; return; }
  const items = ASM ? ASM.items.filter((i) => i.kind !== 'drawn') : [];
  const idOf = (it) => it.kind === 'studio' ? it.studio : it.name;
  const dotOf = (it) => it.kind === 'part' ? it.status : (it.shelf && it.shelf.flag ? 'flag' : 'green');
  el.innerHTML = `<span class="label">${W('parts')}</span>
    ${items.map((it) => `<div class="row ${LIT === idOf(it) ? 'lit' : ''} ${LIT === idOf(it) && SOLO ? 'solo' : ''}" data-lit="${esc(idOf(it))}"><i class="sq ${dotOf(it)}"></i><span class="nm">${esc(it.name)}</span>
      <button class="meas" data-go="${productBase(route)}/part/${enc(idOf(it))}">${W('measureBtn')}</button>
      <span class="sub">${it.kind === 'part' && (it.rows || []).length ? it.rows.map((r) => `<span class="${it.row_status[r] === 'green' ? 'ok' : it.row_status[r] === 'red' ? 'bad' : 'warn'}">${r}</span>`).join(' ') : `<i>${it.kind === 'studio' ? W('studioPart') : esc(it.make || '')}</i>`}</span></div>`).join('') || `<p>${W('noParts')}</p>`}
    <button class="plus" data-go="#/p/${p.key}/new" title="${W('newPart')}">${PLUS}</button>`;
  // motion: the first list of a project comes with the page (construction or the screen's fade); after that only a part that lands
  // arrives (6 px up, --t, 40 ms apart). A tap re-renders this list and nothing re-enters.
  const seen = SEEN.get(p.key);
  if (!seen) SEEN.set(p.key, new Set(items.map(idOf)));
  else { let k = 0; el.querySelectorAll('[data-lit]').forEach((r) => { if (seen.has(r.dataset.lit)) return; seen.add(r.dataset.lit); r.style.animationDelay = (40 * k++) + 'ms'; r.classList.add('arrive'); }); }
  el.querySelectorAll('[data-lit]').forEach((r) => r.onclick = (e) => {
    if (e.target.closest('.meas')) return;
    if (LIT !== r.dataset.lit) { LIT = r.dataset.lit; SOLO = false; }
    else if (!SOLO) SOLO = true;
    else { LIT = null; SOLO = false; }
    render3d(ASM, LIT); renderParts();
  });
  el.querySelectorAll('.meas').forEach((b) => b.onclick = (e) => { e.stopPropagation(); location.hash = b.dataset.go; });
  wireGo(el);
}

// ---- 2d: the flat of the assembly on the grid | its sizes (a tap lights one on the drawing)
let FLATLIT = null;
function renderFlatInsp() {
  const el = $('#insp'), p = project(route.p), d = flat.data;
  if (!p) { el.innerHTML = ''; return; }
  if (!d) { el.innerHTML = `<span class="label">${W('flat')}</span><p>${W('noFlat')}</p>`; return; }
  el.innerHTML = `<span class="label">${W('sizes')} · ${esc(ASM ? ASM.name : '')}${d.mock ? ` · ${W('mock')}` : ''}</span>
    ${d.parts.map((pt) => `<span class="label" style="margin-top:10px;color:var(--faint)">${esc(pt.name)} · ${esc(pt.make || '')}</span>` + (pt.dims || []).map((x) => `<div class="row ${FLATLIT === x.id ? 'lit' : ''}" data-dim="${esc(x.id)}"><i class="sq ${trust(x)}"></i><span class="nm">${esc(x.what)}</span><span class="n">${fmt(x.value)} mm</span><span class="sub"><i>${esc(x.source === 'measured' ? W('measuredByMe') : x.source)}</i></span></div>`).join('')).join('')}
    <button class="plus" data-go="#/p/${p.key}/new" title="${W('newPart')}">${PLUS}</button>`;
  el.querySelectorAll('[data-dim]').forEach((r) => r.onclick = () => { FLATLIT = FLATLIT === r.dataset.dim ? null : r.dataset.dim; flat.light(FLATLIT); renderFlatInsp(); });
  wireGo(el);
}
// ---- sim: the simulations across the top (switch), the stage, its parameters in the inspector (MOCK: stubbed in sim.js)
let SIMS = [];
function renderSims() {
  const p = project(route.p);
  if (!p) SIMS = []; else if (SIMS.key !== p.key) { SIMS = mockSims(); SIMS.key = p.key; }   // the stubs live as long as the project is open: a tab or a poll never restarts a stage
  const cur = SIMS.find((s) => s.folder === route.sim) || SIMS[0];
  $('#model').innerHTML = SIMS.length ? `<div class="asms">${SIMS.map((s) => `<a class="${cur && cur.folder === s.folder ? 'on' : ''}" href="${productBase(route)}/v/sim/${enc(s.folder)}">${esc(lang === 'pt' && s.name_pt ? s.name_pt : s.name)}</a>`).join('')}<span class="mono">${esc(cur ? cur.version || '' : '')}</span></div>` : '';
  if (!cur) { sim.close(); $('#insp').innerHTML = `<span class="label">${W('simulations')}</span><p>${W('noSim')}</p>${newSimPlus()}`; wireSimPlus(); return; }
  if (sim.sim !== cur) sim.open(cur); else renderSimInsp();
}
const newSimPlus = () => `<button class="plus" id="newsim" title="${W('newSim')}">${PLUS}</button>`;
function wireSimPlus() { const b = $('#newsim'); if (b) b.onclick = () => { const i = $('#ctext'); if (i) { i.value = W('newSimSay'); i.focus(); } }; }   // a new simulation is asked for in the chat, like a part made by words
function renderSimInsp() {
  const el = $('#insp'), s = sim.sim, P = sim.params;
  if (!s) return;
  el.innerHTML = `<span class="label">${W('parameters')} · ${esc(lang === 'pt' && s.name_pt ? s.name_pt : s.name)}</span>
    <p>${esc(s.note || '')}</p>
    ${(s.params || []).map((x) => `<div class="prm ${x.from ? 'ledger' : ''}"><div class="top"><span class="nm">${esc(x.what)}</span>${x.from ? `<span class="from" title="${W('fromLedger')}">${esc(x.from)}</span>` : ''}<span class="val" data-v="${esc(x.id)}">${fmt(P[x.id])} ${esc(x.unit || '')}</span></div>
      <input type="range" data-p="${esc(x.id)}" min="${x.min}" max="${x.max}" step="${x.step || 1}" value="${P[x.id]}"></div>`).join('')}
    ${newSimPlus()}`;
  el.querySelectorAll('[data-p]').forEach((i) => i.oninput = () => { const v = Number(i.value), u = (s.params.find((x) => x.id === i.dataset.p) || {}).unit || ''; sim.set(i.dataset.p, v); el.querySelector(`[data-v="${i.dataset.p}"]`).textContent = `${fmt(v)} ${u}`; });
  wireSimPlus();
}

// ---- 3D: the assembly, or one part lit inside it; a studio part alone; the assemblies across the top
function render3d(asm, focus, keepView) {
  $('#freeze').title = W('freeze');
  const p = project(route.p);
  const asms = p ? p.asm.filter((x) => !x.stale) : [];
  const tail = route.screen === 'product' && route.view === '2d' ? '/v/2d' : '';   // the pane stays when the assembly changes
  $('#model').innerHTML = route.screen === 'product' && asms.length ? `<div class="asms">${asms.map((a) => `<a class="${ASM && (ASM.folder || route.a) === a.folder ? 'on' : ''}" href="#/p/${p.key}/a/${a.folder}${tail}">${esc(a.name)}</a>`).join('')}<span class="mono">${esc(ASM ? ASM.version || '' : '')}</span></div>` : '';
  if (!asm && route.studio) {
    motion.say($('#empty3d'), '');
    viz.load([{ src: `/api/model?part=${enc(route.studio)}`, name: PART ? (PART.sku || PART.name) : route.studio, color: 'accent' }]);
    return;
  }
  if (!asm) { viz.load([]); if (!(route.screen === 'product' && MAKING && MAKING.key === route.p)) motion.say($('#empty3d'), route.screen === 'product' ? W('noAsm') : W('empty3d')); return; }
  const bust = enc(asm.version || '') + '.' + enc(asm.updated || '');
  // a hidden item (a test coupon) still shows when it is the one tapped (07:08: the corner test never appeared)
  const solo = route.screen === 'product' && SOLO && focus;
  const models = asm.items.map((i) => solo && !i.url && i.solo_url ? { ...i, url: i.solo_url, at: undefined, places: undefined } : i)
    .filter((i) => i.url && (i.visible !== false || (focus && (i.kind === 'studio' ? i.studio : i.name) === focus))
    && (!solo || (i.kind === 'studio' ? i.studio : i.name) === focus)).map((i) => {
    const id = i.kind === 'studio' ? i.studio : i.name, dim = focus && id !== focus;
    return { src: i.url + (i.url.includes('?') ? '&' : '?') + 'v=' + bust, name: i.name, color: dim ? 'ash' : (solo ? i.color : focus ? 'accent' : i.color), opacity: dim ? 0.12 : i.opacity, places: i.places, at: i.at, rot: i.rot, marks: focus ? undefined : i.marks };
  });
  motion.say($('#empty3d'), '');
  const lit = focus ? asm.items.find((i) => (i.kind === 'studio' ? i.studio : i.name) === focus) : null;
  return viz.load(models, keepView ? { keep: false, fitAfter: false } : undefined).then(() => {
    if (!keepView) viz.fitTo(lit ? lit.name : null);                                  // any tapped part fills the view, on the project and the part screen   // a lit part fills the view (06:44: a 1 mm fillet was invisible beside the shield)
  });
}

// ---- part: 3D over its drawings | its sizes, one open with its drawing, number, note and → next
const local = {};          // what is being typed for each size (the answer itself goes to the ledger: POST /api/measure)
function renderPart() {
  const el = $('#insp'), dr = $('#drawings');
  if (PART && PART.dims) {
    const dims = PART.dims, cur = dims.find((d) => d.id === route.dim);
    const askOf = (d) => ASKS.find((a) => a.part === PART.id && a.dim === d.id);
    el.innerHTML = `<h2 class="ptitle">${esc(PART.sku || PART.name)}</h2><p class="quiet" style="font-size:var(--fs-meta);margin:0 0 10px">${esc(PART.name)} · ${esc(PART.status || '')}</p>
      ${dims.map((d) => `<div class="row ${cur && cur.id === d.id ? 'sel' : ''}" data-go="${partBase(route)}/d/${enc(d.id)}"><i class="sq ${trust(d)}"></i><span class="nm">${esc(d.what)}${askOf(d) && !SOURCED.includes(d.source) ? ` <span class="warn mono" style="font-size:var(--fs-label)">${W('ask')}</span>` : ''}</span><span class="n">${fmt(d.value)} ${esc(d.unit || '')}</span></div>
        ${cur && cur.id === d.id ? dimPanel(d, askOf(d)) : ''}`).join('')}`;
    dr.innerHTML = `<span class="label">${W('partDrawings')}</span><div class="dgrid">${dims.filter((d) => PART.has_shape !== false).map((d) => `<button data-go="${partBase(route)}/d/${enc(d.id)}" class="${cur && cur.id === d.id ? 'on' : ''}" data-fig="${enc(d.id)}"><span>${esc(d.id)}</span></button>`).join('')}</div>`;
    dr.querySelectorAll('[data-fig]').forEach((b) => figure(PART.id, decodeURIComponent(b.dataset.fig)).then((url) => { if (url) b.insertAdjacentHTML('afterbegin', `<img src="${url}" alt="">`); }));
    if (cur) { figure(PART.id, cur.id).then((url) => { const f = el.querySelector('.dimsel .fig'); if (url && f) f.src = url; }); wireAsk(PART.id + ':' + cur.id, askOf(cur)); }
    if (cur && LANDED && LANDED.key === PART.id + ':' + cur.id) { landValue(el, LANDED); LANDED = null; }
  } else if (ITEM) {
    el.innerHTML = `<h2 class="ptitle">${esc(ITEM.name)}</h2><p class="quiet" style="font-size:var(--fs-meta);margin:0 0 10px">${W('part')} · ${esc(ITEM.make || '')}</p>
      <div class="kv2"><span class="k">${W('file')}</span><span class="v mono">${esc(ITEM.print_file || ITEM.file || '')}</span>
        <span class="k">${W('orient')}</span><span class="v">${esc(ITEM.orient || '')}</span>
        <span class="k">${W('gate')}</span><span class="v ${ITEM.status === 'green' ? 'ok' : ITEM.status === 'red' ? 'bad' : 'warn'}">${esc(ITEM.status || '')}${ITEM.stamped ? ' · stamped' : ''}</span>
        <span class="k">${W('contacts')}</span><span class="v">${(ITEM.rows || []).map((r) => `${r} ${esc(ITEM.row_status[r])}`).join(' · ') || '—'}</span></div>
      <p style="font-size:var(--fs-meta);color:var(--quiet);line-height:1.5">${esc(ITEM.note || '')}</p>`;
    const p = project(route.p);
    dr.innerHTML = `<span class="label">${W('partDrawings')}</span><div class="dgrid">${(p ? p.sketches : []).slice(0, 12).map((s) => `<button data-open="${esc(s.url)}"><img src="${esc(s.url)}" alt="" loading="lazy"><span>${esc(s.at.slice(5))}</span></button>`).join('')}</div>`;
    lightThumbs(dr);
    dr.querySelectorAll('[data-open]').forEach((b) => b.onclick = () => window.open(b.dataset.open, '_blank'));
  } else { el.innerHTML = ''; dr.innerHTML = ''; }
  wireGo(el); wireGo(dr);
}
// motion: a measure answered, the number lands. The row's value fades to it, its square's hue fades, the big number arrives with the
// undo under it (the keypad left the moment ok was tapped: the swap). Undo is the swap back: the number returns as a fade, the keypad arrives.
function landValue(el, L) {
  const row = el.querySelector('.row.sel'), n = row && row.querySelector('.n'), sq = row && row.querySelector('.sq'), big = el.querySelector('.dimsel .big');
  if (n && L.n != null && L.n !== n.textContent) { const now = n.textContent; n.textContent = L.n; motion.say(n, now); }
  if (sq && L.sq && L.sq !== sq.className) { const now = sq.className; sq.className = L.sq; void sq.offsetWidth; sq.className = now; }
  if (L.kind === 'measure') { big && big.classList.add('arrive'); const u = el.querySelector('#aundo'); u && u.closest('.nav').classList.add('arrive'); }
  else { if (big) { big.style.opacity = '0'; void big.offsetWidth; big.style.opacity = ''; } const ask = el.querySelector('.dimsel .ask'); ask && ask.classList.add('arrive'); }
}
const before = (el) => ({ n: el.querySelector('.row.sel .n')?.textContent, sq: el.querySelector('.row.sel .sq')?.className });
function dimPanel(d, a) {
  const k = PART.id + ':' + d.id, st = local[k] = local[k] || {};
  const open = !!a && !SOURCED.includes(d.source);
  const order = PART.dims.map((x) => x.id), nxt = order[(order.indexOf(d.id) + 1) % order.length];
  return `<div class="dimsel"><img class="fig" alt="">
    <div class="big">${`${fmt(d.value)}<span class="u">${esc(d.unit || '')} · ${esc(d.source === 'measured' ? W('measuredByMe') : d.source || '')}</span>`}</div>
    <div class="note">${esc(a ? a.ask : '')}${a && a.why ? ` · ${esc(a.why)}` : ''}${d.note ? `<br>${esc(d.note)}` : ''}${st.err ? `<br><span class="bad">${esc(st.err)}</span>` : ''}</div>
    ${d.source === 'measured' ? `<div class="nav" style="justify-content:center"><button class="dctl text" id="aundo">${W('undo')}</button></div>` : ''}
    ${open ? `<div class="ask"><div class="val ${st.val ? '' : 'empty'}">${esc(st.val || '0.00')} <span class="faint" style="font-size:var(--fs-label)">${esc(a.unit || 'mm')}</span></div>
      ${a.kind === 'choice' ? `<div class="opts">${a.options.map((o) => `<button data-opt="${esc(o)}" class="${st.val === o ? 'on' : ''}">${esc(o)}</button>`).join('')}</div>`
        : `<div class="pad">${['7','8','9','4','5','6','1','2','3','.','0','⌫'].map((x) => `<button data-k="${x}">${x}</button>`).join('')}</div>`}
      <button class="act" id="aok" ${st.val ? '' : 'disabled'}>${W('ok')}</button></div>` : ''}
    <div class="nav"><button data-go="${partBase(route)}/d/${enc(nxt)}" title="${W('next')}">→</button></div></div>`;
}
// a size's drawing, in the board's colours (bone lines, the asked size in yellow), as an image URL
const figCache = new Map();
async function figure(part, dim) {
  const key = part + ':' + dim; if (figCache.has(key)) return figCache.get(key);
  const r = await fetch(`/api/figure?part=${enc(part)}&dim=${enc(dim)}`).catch(() => null);
  if (!r || !r.ok) { figCache.set(key, null); return null; }
  const css = getComputedStyle(document.documentElement), c = (n) => css.getPropertyValue(n).trim();
  const svg = (await r.text()).replace('>', `><style>line,rect,circle,path{fill:none;stroke:${c('--fg')};stroke-width:1.2;vector-effect:non-scaling-stroke}.q,.dim,.hid{stroke:${c('--quiet')}}.hid{stroke-dasharray:4 3}.cl{stroke:${c('--faint')};stroke-dasharray:9 3 2 3}.lit{stroke:${c('--warn')};stroke-width:2}text{font:11px ui-monospace,Menlo,monospace;fill:${c('--quiet')};stroke:none}text.lit{fill:${c('--warn')};font-size:13px}text.q,text.cap{fill:${c('--faint')}}</style>`);
  const url = 'data:image/svg+xml;charset=utf-8,' + enc(svg); figCache.set(key, url); return url;
}
function wireAsk(k, a) {
  const st = local[k], el = $('#insp');
  el.querySelectorAll('.pad button').forEach((b) => b.onclick = () => {
    const key = b.dataset.k; let v = st.val || '';
    if (key === '⌫') v = v.slice(0, -1); else if (key === '.') { if (!v.includes('.')) v = (v || '0') + '.'; } else if (v.replace('.', '').length < 6) v += key;
    st.val = v; renderPart();
  });
  el.querySelectorAll('.opts button').forEach((b) => b.onclick = () => { st.val = b.dataset.opt; renderPart(); });
  const ok = el.querySelector('#aok');
  if (ok) ok.onclick = async () => {
    const [part, dim] = k.split(':'), p = project(route.p);
    const value = a && a.kind === 'choice' ? st.val : Number(st.val);
    ok.disabled = true;
    const was = before(el); motion.hide(el.querySelector('.dimsel .ask'));   // motion: the swap starts at once, the keypad leaves: the hand was heard
    const r = await fetch('/api/measure', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ part, dim, value, status: 'measured', project: p ? p.path : undefined }) }).then((x) => x.json()).catch(() => null);
    if (!r || r.error) { st.err = (r && r.error) || W('notSent'); ok.disabled = false; renderPart(); return; }
    delete local[k]; LANDED = { key: k, ...was, kind: 'measure' }; await loadProjects(); go();
  };
  const un = el.querySelector('#aundo');
  if (un) un.onclick = async () => {
    const [part, dim] = k.split(':'), p = project(route.p);
    const was = before(el); motion.hide(un.closest('.nav'));   // motion: undo leaves at once (the swap back)
    await fetch('/api/undo', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ part, dim, project: p ? p.path : undefined }) }).catch(() => null);
    LANDED = { key: k, ...was, kind: 'undo' }; await loadProjects(); go();
  };
}

// ---- new: the dump for a studio part (the 0.1 flow: make the part, upload each thing, ask the session to read it)
const dumped = [];
function renderDump() {
  const el = $('#dump');
  el.innerHTML = `<span class="label">${W('studioPart')}</span>
    <div class="drop" id="drop"><span class="big">${W('dumpBig')}</span><span>${W('dumpS')}</span></div>
    <div class="dumped" id="dumped">${dumped.map((f) => `<span>${esc(f.name)}</span>`).join('')}</div>
    <textarea id="dnotes" placeholder="${W('dumpNotes')}" style="margin-top:8px"></textarea>
    <button class="act" id="dgo" disabled>${W('dumpGo')}</button><div class="status" id="dstatus"></div>`;
  const drop = el.querySelector('#drop'), notes = el.querySelector('#dnotes'), goB = el.querySelector('#dgo');
  const ready = () => { goB.disabled = !(dumped.length || notes.value.trim()); };
  const take = (files) => { for (const f of files) dumped.push(f); el.querySelector('#dumped').innerHTML = dumped.map((f) => `<span>${esc(f.name)}</span>`).join(''); ready(); };
  drop.ondragover = (e) => { e.preventDefault(); drop.classList.add('over'); };
  drop.ondragleave = () => drop.classList.remove('over');
  drop.ondrop = (e) => { e.preventDefault(); drop.classList.remove('over'); take(e.dataTransfer.files); const t = e.dataTransfer.getData('text/uri-list') || e.dataTransfer.getData('text/plain'); if (t && !e.dataTransfer.files.length) { notes.value += (notes.value ? '\n' : '') + t; ready(); } };
  drop.onclick = () => { const i = document.createElement('input'); i.type = 'file'; i.multiple = true; i.onchange = () => take(i.files); i.click(); };
  el.onpaste = (e) => { if (e.clipboardData.files.length) { take(e.clipboardData.files); e.preventDefault(); } };
  notes.oninput = ready;
  goB.onclick = async () => {
    // an automatic name (the first file's, else the time); he renames it on the drawing or in the chat
    const first = dumped[0] ? dumped[0].name.replace(/\.[^.]+$/, '') : '';
    const id = ((first || 'part') + '-' + newId().slice(5, 16)).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48);
    const st = el.querySelector('#dstatus'); st.textContent = W('dumpWorking'); goB.disabled = true;
    const post = (u, b) => fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) }).then((r) => r.json().then((j) => ({ ok: r.ok, ...j })));
    const r0 = await post('/api/newpart', { id, name: first || id, notes: notes.value.trim() });
    if (!r0.ok) { st.textContent = r0.error || 'error'; goB.disabled = false; return; }
    for (const f of dumped) await fetch(`/api/drawing?part=${id}&quiet=1`, { method: 'POST', headers: { 'Content-Type': f.type || 'application/octet-stream', 'X-Filename': enc(f.name || '') }, body: f });
    await post('/api/solve', { part: id });
    dumped.length = 0; st.textContent = W('dumpDone');
    setTimeout(() => { location.hash = `#/s/${enc(id)}`; }, 1200);
  };
}

// ---- language
$('#lang').textContent = lang === 'en' ? 'pt' : 'en';
$('#lang').onclick = async () => { lang = lang === 'en' ? 'pt' : 'en'; try { localStorage.setItem('cravado.lang', lang); } catch {} $('#lang').textContent = lang === 'en' ? 'pt' : 'en'; chat.relabel(); buildTools(); sim.close(); await loadProjects(); go(); };

window.addEventListener('hashchange', go);
// the model follows the session: when it rebuilds a part or bumps the assembly, the 3D and the parts list refresh by
// themselves (Edson 06:44 did not see a fillet made while he looked). The view keeps its angle.
const sig = (a) => a ? (a.version || '') + '|' + a.items.map((i) => i.url || '').join(',') : '';
setInterval(async () => {
  if (document.hidden || !ASM || !['product', 'part'].includes(route.screen)) return;
  const p = project(route.p); if (!p) return;
  const fresh = await api(`/api/assembly?a=${enc(ASM.folder || route.a)}&project=${enc(p.path)}`);
  if (MAKING && MAKING.kind === 'part' && MAKING.key === route.p && MAKING.sig && fresh && sig(fresh) !== MAKING.sig) land();   // motion: the new part is in
  if (!fresh || sig(fresh) === sig(ASM)) return;
  ASM = fresh;
  if (route.screen === 'product' && route.view === '2d') { flat.load(mockFlat(ASM)); renderFlatInsp(); }
  else if (route.screen === 'product' && route.view === 'sim') { /* the sim keeps running; its ledger sizes follow on the next open */ }
  else if (route.screen === 'product') { render3d(ASM, LIT, true); renderParts(); } else render3d(ASM, route.part, true);
}, 4000);
// iPad Safari: no selection anywhere but in a text field, no long-press menu
document.addEventListener('selectstart', (e) => { if (!e.target.closest || !e.target.closest('input,textarea')) e.preventDefault(); });
document.addEventListener('contextmenu', (e) => { if (!e.target.closest('input,textarea')) e.preventDefault(); });
buildTools();
// motion: the construction, once per visit (the class is set in the HTML, so nothing shows before it arrives); dropped 700 ms after the first screen
loadProjects().then(go).finally(() => { constructed = true; setTimeout(() => $('main').classList.remove('construct'), 700); });
window.cravado2 = { draw, viz, chat };
