// app.js · cravado 0.2: four screens from Edson's map (2026-10-22 04:20): home, product, part, new. Routes below, at the screens.
// Projects > assemblies > parts, by URL hash:
//   #/                      the projects (home)          #/new                       a new project: draw first
//   #/p/<key>               a project                    #/p/<key>/a/<folder>        an assembly
//   #/p/<key>/a/<folder>/part/<id>                       a part (a studio part id, or a project part's name)
//   #/p/<key>/a/<folder>/part/<id>/m/<dim>               measuring one dimension of it (its own screen)
// Wired 2026-10-22 05:15: chat (/api/chat + tools/say.py), new project (/api/newproject), drawn part (/api/drawnpart), studio part (/api/newpart), measure (/api/measure, /api/undo), boards (/api/board).

import { mount } from './viz.js';   // study: the one viewer, copied beside the page with its vendor/ (the real page imports ../viz.js)
import { createDrawing, COLOURS } from './draw.js';
import { createChat } from './chat.js';
import { fmt, trust } from './inspector.js';
import { SIGNS, card as signCard, play as signPlay, CHALK } from './gestures.js';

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
let viz;
try { viz = mount($('#viz'), { models: [], lang, view: 7 }); }
catch (e) {   // study: a browser without WebGL gets a stand-in so the rest of the page runs (the real page assumes WebGL)
  viz = { load: async () => ({ failed: [] }), fitTo() {}, view() {}, snapshot: () => '' }; $('#empty3d').textContent = 'no WebGL in this browser';
}

// ═══ study: the motion helpers. The register's gestures come from motion.js; the one element is below (the line · chalk). ═══
const H = document.documentElement;
function setLine(st) { clearTimeout(setLine.t); H.dataset.line = st; if (st === 'ok') setLine.t = setTimeout(() => setLine('rest'), 60000); }   // green holds 60 s, as raio's
// the model's wait: the session is turning a drawing into a part. The line laps (variant line) or the register's sliding hairline runs
// (variant chalk); either way the chat's dots hold still meanwhile, one loop at a time
function modelWait(on) { if (on) { H.dataset.busy = 'model'; setLine('lap'); } else { delete H.dataset.busy; if (H.dataset.line === 'lap') setLine('rest'); } }
let MAKING = null;                       // {key, kind: 'project' | 'part', sig}: a drawing the session is turning into a part
function land() {                        // the part landed in the 3D and the list: the drawing has become a thing
  MAKING = null; modelWait(false);
  if (H.dataset.one === 'line') setLine('ok'); else chalkFix();
}
function handMoved() {                   // the hand drew, undid or cleared: green and red go back to the rule; ink stays unless strokes went
  if (H.dataset.line === 'ok' || H.dataset.line === 'bad') setLine('rest');
  if (FIXED && (draw.state.strokes < FIXED.strokes || draw.state.tool === 'eraser' || !draw.hasStrokes)) dropFixed();   // undo, clear or the eraser: the ink goes with the chalk
}
// THE ONE ELEMENT, variant chalk: the strokes that became the part fix once, chalk → the model's ink (aurum). A canvas over the board
// with the board's own pixels recoloured, fading in over 1.2 s (fixative settling), never taking the Pencil; dropped the moment the
// view moves (pan, zoom, a new board). Reason: the hand's line taken up by the machine, at the moment it is.
let FIXED = null;
new ResizeObserver(() => dropFixed()).observe($('#left'));   // a board resized (the iPad turned) redraws itself: the ink overlay would no longer sit on it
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

// drawing tools
function buildTools() {
  // rascunho's row (Edson 03:38): undo redo · 2H HB 4B eraser · four dots · clear, in words. No boxes: the active tool is full ink
  // with a hairline under it, the others half; the chosen colour grows and wears a ring
  const pen = draw.state.tool === 'pencil';
  const UNDO = '<svg viewBox="0 0 24 24"><path d="M5 9.5h9.5a4.75 4.75 0 0 1 0 9.5H9"/><path d="M8.5 6 5 9.5 8.5 13"/></svg>';
  const REDO = '<svg viewBox="0 0 24 24"><path d="M19 9.5H9.5a4.75 4.75 0 0 0 0 9.5H15"/><path d="M15.5 6 19 9.5 15.5 13"/></svg>';
  $('#dtools').innerHTML = `<button class="dctl" data-t="undo" title="${W('undo')}">${UNDO}</button><button class="dctl" data-t="redo" title="redo">${REDO}</button>`
    + `<span class="dgap"></span>`
    + draw.GRADES.map((g) => `<button class="dtool ${pen && draw.state.grade === g ? 'on' : ''}" data-g="${g}">${g}</button>`).join('')
    + `<button class="dtool ${draw.state.tool === 'eraser' ? 'on' : ''}" data-t="eraser">${W('eraser')}</button>`
    + `<span class="dgap"></span>`
    + COLOURS.map((c) => `<button class="dcol ${draw.state.colour === c.id ? 'on' : ''}" data-c="${c.id}" title="${c.id}" style="color:var(${c.css})"><i></i></button>`).join('')
    + `<span class="dgap"></span>`
    + `<button class="dctl text" data-t="signs" title="${W('signs')}">${W('signs')}</button>`
    + `<button class="dctl" data-t="new" title="${W('newDrawing')}" style="margin-left:auto"><svg viewBox="0 0 24 24"><path d="M12 4.5v15M4.5 12h15"/></svg></button>`
    + `<button class="dctl" data-t="history" title="${W('drawings')}"><svg viewBox="0 0 24 24" class="dots"><circle cx="7.5" cy="8.5" r="1.5"/><circle cx="16.5" cy="8.5" r="1.5"/><circle cx="7.5" cy="15.5" r="1.5"/><circle cx="16.5" cy="15.5" r="1.5"/></svg></button>`;
  const press = (b) => { b.classList.add('pressed'); setTimeout(() => b.classList.remove('pressed'), 120); };   // study: the lift, 120 ms
  $('#dtools').querySelectorAll('[data-g]').forEach((b) => b.onclick = () => { draw.setGrade(b.dataset.g); buildTools(); });
  $('#dtools').querySelectorAll('[data-c]').forEach((b) => b.onclick = () => { draw.setColour(b.dataset.c); buildTools(); });
  $('#dtools').querySelectorAll('[data-t]').forEach((b) => b.onclick = () => {
    const t = b.dataset.t;
    if (t === 'eraser') { draw.setTool(draw.state.tool === 'eraser' ? 'pencil' : 'eraser'); buildTools(); }
    if (t === 'undo') { draw.undo(); press(b); }
    if (t === 'redo') { draw.redo(); press(b); }
    if (t === 'new') { newBoard(); press(b); }                                   // + (Edson 04:21): a new drawing; this one stays in the dots
    if (t === 'clear') { clearTimeout(saveTimer); board.dirty = false; const u = draw.state.underlay; draw.clear(); if (u) { draw.state.underlay = u; draw.redraw(); } press(b); }   // clear (Edson 04:22): really clear, nothing saved; the next line drawn overwrites this board in the dots; the picture under it stays
    if (t === 'signs') openSigns();
    if (t === 'history') { $('#history').classList.contains('on') ? $('#history').classList.remove('on') : openHistory(); }
    refreshDrawUi();
  });
}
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
    <div class="hgrid">${list.map((s) => `<button data-open="${s.url}" class="${s.name === 'board_' + board.id + '.png' ? 'now' : ''} ${s.board ? 'board' : 'sheet'}" title="${s.name}"><img src="${s.url}" alt="" loading="lazy"><span>${s.at.slice(5)}</span></button>`).join('') || `<p class="faint">${W('noDrawings')}</p>`}</div>`;
  h.querySelector('#hclose').onclick = () => h.classList.remove('on');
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
  // the same camera rendered at the board's size and the same scale on screen, laid at 100% over the whole board (07:59)
  const b = $('#left').getBoundingClientRect();
  const url = viz.snapshot({ width: Math.round(b.width), height: Math.round(b.height) }); await newBoard(); const img = new Image();
  img.onload = () => { draw.resetView(); draw.setUnderlay(onBlack(img), { fit: 1 }); refreshDrawUi(); };
  img.src = url;
  const f = $('#freeze'); f.classList.add('lift'); setTimeout(() => f.classList.remove('lift'), 120);   // study: the lift on the seam, never a white flash (vow 9)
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
  dumpWorking: 'making it…', dumpDone: 'made. cravado is reading it now.', noParts: 'no part yet: draw one, or +', next: 'next', source: 'source', noteWord: 'note', partDrawings: 'drawings', noAsm: 'no assembly yet', signs: 'gestures', thinking: 'thinking', offline: 'the Mac is not answering', notSent: 'not sent: try again', sessionAway: 'saved; cravado is away, it reads it when back', dictate: 'use the keyboard’s mic to dictate', reading: 'cravado is reading the drawing…', newPart: 'new part', newStudioPart: 'new studio part', hintHome: 'a new project starts here', hintHomeS: 'draw it, then +', projName: 'the project\'s name', measureBtn: 'measure', newPartHint: 'draw the new part', newPartHintS: 'then +: I make it and put it in the list', newPartSay: 'new part: ' });
Object.assign(WORDS.pt, { products: 'produtos', newProduct: 'produto novo', productPart: 'uma peça do produto', productPartS: 'desenhe aqui e envie', studioPart: 'uma peça do estúdio',
  dumpBig: 'solte aqui', dumpS: 'fotos, PDFs, links, uma página de texto, tudo sobre a peça', dumpName: 'o nome (poucas palavras)', dumpNotes: 'links ou notas', dumpGo: 'criar a peça do estúdio →',
  dumpWorking: 'criando…', dumpDone: 'criada. o cravado está lendo agora.', noParts: 'nenhuma peça ainda: desenhe uma, ou +', next: 'próxima', source: 'fonte', noteWord: 'nota', partDrawings: 'desenhos', noAsm: 'nenhuma montagem ainda', signs: 'gestos', thinking: 'pensando', offline: 'o Mac não responde', notSent: 'não enviado: tente de novo', sessionAway: 'guardado; o cravado está fora, lê quando voltar', dictate: 'use o microfone do teclado para ditar', reading: 'o cravado está lendo o desenho…', newPart: 'peça nova', newStudioPart: 'peça do estúdio nova', hintHome: 'um projeto novo começa aqui', hintHomeS: 'desenhe, depois +', projName: 'o nome do projeto', measureBtn: 'medir', newPartHint: 'desenhe a peça nova', newPartHintS: 'depois +: eu crio e ponho na lista', newPartSay: 'peça nova: ' });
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
  r.screen = 'product'; r.p = h[1];
  let i = 2;
  if (h[i] === 'new') return { screen: 'newpart', p: h[1] };
  if (h[i] === 'a') { r.a = h[i + 1]; i += 2; }
  if (h[i] === 'part') { r.screen = 'part'; r.part = h[i + 1]; i += 2; }
  if (h[i] === 'd') r.dim = h[i + 1];
  return r;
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
  // study: a screen change is a cut; the right-hand quarters fade in over 120 ms, usable at once. The board never: it is the board.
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
  crumbs();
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
  if (route.screen === 'product') { LIT = null; SOLO = false; render3d(ASM, null); renderParts(); }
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
  // study: the drawing the session was turning into a part has landed (a project's first model), or a new part is still being made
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
    if (!r || !r.ok) { b.disabled = false; setLine('bad'); return; }   // study: the session could not take it: the line rests red until the hand moves
    MAKING = { key: r.key, kind: 'project' };
    await loadProjects();
    // the drawing stays on the board (Edson 05:05): it is now the project's first sketch, and further strokes save into it
    board = { id, space: 'project=' + enc(r.path), dirty: false }; lastBoardId = id;
    lastProject = 'product:' + r.key;
    location.hash = `#/p/${r.key}`;
  } else if (route.screen === 'newpart') {
    const p = project(route.p);
    const r = await fetch(`/api/drawnpart?id=${id}&project=${enc(p.path)}`, { method: 'POST', body: png }).then((x) => x.json()).catch(() => null);
    if (!r || !r.ok) { b.disabled = false; setLine('bad'); return; }
    MAKING = { key: p.key, kind: 'part' };
    draw.clear(); location.hash = `#/p/${p.key}`;
  }
};
// a project born a moment ago has no model yet: the 3D says so and looks again until the session has made one
let waiting = null;
function waitForModel() {
  clearTimeout(waiting);
  motion.say($('#empty3d'), W('reading'));   // study: the word fades in; the wait itself is the line (or the register's hairline)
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
  // study: the first list of a project comes with the page (construction or the screen's fade); after that only a part that lands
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

// ---- 3D: the assembly, or one part lit inside it; a studio part alone; the assemblies across the top
function render3d(asm, focus, keepView) {
  $('#freeze').title = W('freeze');
  const p = project(route.p);
  const asms = p ? p.asm.filter((x) => !x.stale) : [];
  $('#model').innerHTML = route.screen === 'product' && asms.length ? `<div class="asms">${asms.map((a) => `<a class="${ASM && (ASM.folder || route.a) === a.folder ? 'on' : ''}" href="#/p/${p.key}/a/${a.folder}">${esc(a.name)}</a>`).join('')}<span class="mono">${esc(ASM ? ASM.version || '' : '')}</span></div>` : '';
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
// study: a measure answered: the number lands. The row's value fades to it, its square's hue fades, the big number arrives with the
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
    const was = before(el); motion.hide(el.querySelector('.dimsel .ask'));   // study: the swap starts at once, the keypad leaves: the hand was heard
    const r = await fetch('/api/measure', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ part, dim, value, status: 'measured', project: p ? p.path : undefined }) }).then((x) => x.json()).catch(() => null);
    if (!r || r.error) { st.err = (r && r.error) || W('notSent'); ok.disabled = false; renderPart(); return; }
    delete local[k]; LANDED = { key: k, ...was, kind: 'measure' }; await loadProjects(); going = go();
  };
  const un = el.querySelector('#aundo');
  if (un) un.onclick = async () => {
    const [part, dim] = k.split(':'), p = project(route.p);
    const was = before(el); motion.hide(un.closest('.nav'));   // study: undo leaves at once (the swap back)
    await fetch('/api/undo', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ part, dim, project: p ? p.path : undefined }) }).catch(() => null);
    LANDED = { key: k, ...was, kind: 'undo' }; await loadProjects(); going = go();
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
$('#lang').onclick = async () => { lang = lang === 'en' ? 'pt' : 'en'; try { localStorage.setItem('cravado.lang', lang); } catch {} $('#lang').textContent = lang === 'en' ? 'pt' : 'en'; chat.relabel(); buildTools(); await loadProjects(); go(); };

let going = Promise.resolve();   // study: the scenes wait for the screen they asked for
window.addEventListener('hashchange', () => { going = go(); });
// the model follows the session: when it rebuilds a part or bumps the assembly, the 3D and the parts list refresh by
// themselves (Edson 06:44 did not see a fillet made while he looked). The view keeps its angle.
const sig = (a) => a ? (a.version || '') + '|' + a.items.map((i) => i.url || '').join(',') : '';
setInterval(async () => {
  if (document.hidden || !ASM || !['product', 'part'].includes(route.screen)) return;
  const p = project(route.p); if (!p) return;
  const fresh = await api(`/api/assembly?a=${enc(ASM.folder || route.a)}&project=${enc(p.path)}`);
  if (!fresh || sig(fresh) === sig(ASM)) return;
  ASM = fresh;
  if (route.screen === 'product') { render3d(ASM, LIT, true); renderParts(); } else render3d(ASM, route.part, true);
  if (MAKING && MAKING.kind === 'part' && MAKING.key === route.p && MAKING.sig && sig(fresh) !== MAKING.sig) land();   // study: the new part is in
}, 4000);
// iPad Safari: no selection anywhere but in a text field, no long-press menu
document.addEventListener('selectstart', (e) => { if (!e.target.closest || !e.target.closest('input,textarea')) e.preventDefault(); });
document.addEventListener('contextmenu', (e) => { if (!e.target.closest('input,textarea')) e.preventDefault(); });
buildTools();
if (!location.hash) history.replaceState(null, '', location.pathname + location.search + '#/p/p-shield');   // study: open on the project, the page's main screen
loadProjects().then(() => (going = go())).then(() => { constructed = true; setTimeout(() => $('main').classList.remove('construct'), 700); studyStart(); });   // study: the construction, once per visit (class set in the HTML, so nothing shows before it arrives)
window.cravado2 = { draw, viz, chat };

// ═══ study: the strip. The one element (chalk, approved 2026-10-23) and the scenes, also as links: ?one=chalk · ?scene=open|draw|part|ask|measure|undo.
// The scenes play a hand on the copy (strokes are real pointer events on the board's canvas, taps are real clicks); the mock answers. ═══
const MEASURE = '#/p/p-shield/a/shield-foot/part/commarker-b6-shield/d/bend_ri';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let sceneGen = 0;
function setOne(v) {
  if (v !== 'chalk') return;   // the line was dropped (Edson, 2026-10-23): chalk is the one element; ?one=line is ignored
  H.dataset.one = v;
  document.querySelectorAll('#ones button').forEach((b) => b.classList.toggle('on', b.dataset.one === v));
  if (v !== 'chalk') dropFixed();
  if (v !== 'line' && H.dataset.line !== 'lap') setLine('rest');
}
async function nav(hash) {
  if (location.hash === hash) { going = go(); await going; return; }
  const changed = new Promise((r) => { const f = () => { removeEventListener('hashchange', f); r(); }; addEventListener('hashchange', f); setTimeout(r, 400); });
  location.hash = hash; await changed; await going;
}
// a stroke as the hand makes it: pointer events on the board's canvas, one sample a frame (the board draws it like any other)
async function stroke(pts, live) {
  const cv = $('#left canvas.draw-canvas'), r = cv.getBoundingClientRect();
  const dense = []; for (let i = 0; i < pts.length - 1; i++) { const [a, b] = [pts[i], pts[i + 1]], n = Math.max(2, Math.ceil(Math.hypot((b[0] - a[0]) * r.width, (b[1] - a[1]) * r.height) / 9)); for (let k = 0; k < n; k++) dense.push([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]); }
  dense.push(pts[pts.length - 1]);
  const ev = (type, [fx, fy]) => cv.dispatchEvent(new PointerEvent(type, { pointerId: 41, pointerType: 'mouse', isPrimary: true, button: 0, buttons: type === 'pointerup' ? 0 : 1, pressure: type === 'pointerup' ? 0 : 0.5, clientX: r.left + fx * r.width, clientY: r.top + fy * r.height, bubbles: true, cancelable: true }));
  ev('pointerdown', dense[0]);
  for (let i = 1; i < dense.length; i++) { if (!live()) break; await sleep(16); ev('pointermove', dense[i]); }
  ev('pointerup', dense[dense.length - 1]);
}
const ellipse = (cx, cy, rx, ry, a0 = -0.4, turn = 1.08) => Array.from({ length: 40 }, (_, i) => { const t = a0 + turn * 2 * Math.PI * i / 39; return [cx + rx * Math.cos(t), cy + ry * Math.sin(t)]; });
const SCENES = {
  // open: the project, constructed as on a first visit (the board is live and still from frame 0; the right half arrives in order)
  async open() { MOCK.reset(); setLine('rest'); await nav('#/p/p-shield'); motion.construct($('main')); },
  // draw: chalk on the board over the last drawing. Nothing on the page moves with it; the hint, send and + only fade when the stroke ends
  async draw(live) {
    await nav('#/p/p-shield'); await sleep(350);
    await stroke(ellipse(0.55, 0.46, 0.11, 0.08), live); await sleep(160);
    if (live()) await stroke([[0.58, 0.62], [0.6, 0.55], [0.62, 0.5]], live);
    if (live()) await stroke([[0.595, 0.53], [0.62, 0.5], [0.635, 0.535]], live);
  },
  // part: a new project is drawn on the home board, + gives it to the session; the model it becomes lands top right (the one element)
  async part(live) {
    MOCK.reset(); setLine('rest');
    await nav('#/'); dropFixed(); draw.clear(); refreshDrawUi(); newpState(); await sleep(350);
    await stroke([[0.28, 0.40], [0.28, 0.62], [0.66, 0.62], [0.66, 0.56], [0.34, 0.56], [0.34, 0.40], [0.28, 0.40]], live); await sleep(140);
    if (live()) await stroke([[0.31, 0.43], [0.31, 0.59], [0.62, 0.59]], live); await sleep(140);
    if (live()) await stroke([[0.70, 0.36], [0.70, 0.66]], live);
    await sleep(500); if (live()) $('#pstart').click();
  },
  // ask: a message to the session (a cut: his hand), the wait (busy blue), the answer arrives
  async ask(live) {
    await nav('#/p/p-shield'); await sleep(400); if (!live()) return;
    const i = $('#ctext'); i.value = 'make the slot 3.10 on the straights?'; i.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
  },
  // measure: one size asked, typed on the keypad (keys snap), ok: the keypad leaves, the number lands in the inspector
  async measure(live) {
    MOCK.reset(); await nav(MEASURE);
    for (const k of ['3', '.', '2']) { await sleep(380); if (!live()) return; $('#insp').querySelector(`.pad [data-k="${k}"]`)?.click(); }
    await sleep(450); if (live()) $('#aok')?.click();
  },
  // undo: the measure withdrawn; the number returns as a fade and the keypad arrives (the swap back)
  async undo(live) {
    if (MOCK.part.dims.find((d) => d.id === 'bend_ri').source !== 'measured') MOCK.measured(3.2);
    await loadProjects(); await nav(MEASURE); await sleep(700); if (live()) $('#aundo')?.click();
  },
  reload() { location.reload(); },
};
function play(name) {
  if (!SCENES[name]) return;
  document.querySelectorAll('#scenes button').forEach((b) => b.classList.toggle('on', b.dataset.scene === name));
  const g = ++sceneGen, live = () => g === sceneGen;
  SCENES[name](live);
}
function studyStart() {
  $('#ones').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) setOne(b.dataset.one); });
  $('#scenes').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) play(b.dataset.scene); });
  const q = new URLSearchParams(location.search);
  if (q.get('one')) setOne(q.get('one'));
  const sc = q.get('scene');
  if (sc && sc !== 'reload') play(sc);   // reload from the URL would loop
  window.studyReady = true;
}

