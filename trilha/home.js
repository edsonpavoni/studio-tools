// home.js · trilha's home (2026-10-22, after cravado 0.2's): the blackboard on the left, the boards and the parts on the right.
// A project row opens the board under the lamp (/draw). A note (drawing + words, or either) lands in studio/trilha/notes/
// for the trilha session to read; the page only says when it did.

import { createDrawing, COLOURS } from '/home-draw.js';

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const now = () => new Date().toTimeString().slice(0, 5);

const draw = createDrawing($('#sheet'), { onChange: refresh });

// ---- rascunho's row: undo redo · 2H HB 4B eraser · four dots · clear
function buildTools() {
  const pen = draw.state.tool === 'pencil';
  const UNDO = '<svg viewBox="0 0 24 24"><path d="M5 9.5h9.5a4.75 4.75 0 0 1 0 9.5H9"/><path d="M8.5 6 5 9.5 8.5 13"/></svg>';
  const REDO = '<svg viewBox="0 0 24 24"><path d="M19 9.5H9.5a4.75 4.75 0 0 0 0 9.5H15"/><path d="M15.5 6 19 9.5 15.5 13"/></svg>';
  $('#dtools').innerHTML = `<button class="dctl" data-t="undo" title="undo">${UNDO}</button><button class="dctl" data-t="redo" title="redo">${REDO}</button>`
    + `<span class="dgap"></span>`
    + draw.GRADES.map((g) => `<button class="dtool ${pen && draw.state.grade === g ? 'on' : ''}" data-g="${g}">${g}</button>`).join('')
    + `<button class="dtool ${draw.state.tool === 'eraser' ? 'on' : ''}" data-t="eraser">eraser</button>`
    + `<span class="dgap"></span>`
    + COLOURS.map((c) => `<button class="dcol ${draw.state.colour === c.id ? 'on' : ''}" data-c="${c.id}" title="${c.id}" style="color:var(${c.css})"><i></i></button>`).join('')
    + `<span class="dgap"></span><button class="dctl text" data-t="clear">clear</button>`;
  const press = (b) => { b.classList.add('pressed'); setTimeout(() => b.classList.remove('pressed'), 160); };
  $('#dtools').querySelectorAll('[data-g]').forEach((b) => b.onclick = () => { draw.setGrade(b.dataset.g); buildTools(); });
  $('#dtools').querySelectorAll('[data-c]').forEach((b) => b.onclick = () => { draw.setColour(b.dataset.c); buildTools(); });
  $('#dtools').querySelectorAll('[data-t]').forEach((b) => b.onclick = () => {
    const t = b.dataset.t;
    if (t === 'eraser') { draw.setTool(draw.state.tool === 'eraser' ? 'pencil' : 'eraser'); buildTools(); }
    if (t === 'undo') { draw.undo(); press(b); }
    if (t === 'redo') { draw.redo(); press(b); }
    if (t === 'clear') { draw.clear(); press(b); }
    refresh();
  });
}
buildTools();

// ---- the words: write, or hold the mic. Enter or send ships drawing + words as one note.
const input = $('#ctext'), mic = $('#cmic'), sendB = $('#csend'), said = $('#said'), note = $('#note');
function refresh() {
  $('#hint').style.opacity = draw.empty ? 1 : 0;
  sendB.disabled = draw.empty && !input.value.trim();
}
input.addEventListener('input', refresh);
input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !sendB.disabled) send(); });
sendB.onclick = send;
async function send() {
  if (sending) return;              // Enter twice while the PNG is made used to send the note twice
  sending = true; sendB.disabled = true;
  try { await sendRun(); } finally { sending = false; refresh(); }
}
let sending = false;
async function sendRun() {
  const text = input.value.trim();
  const body = { text, kind: heardLast ? 'voice' : 'text' };
  if (draw.hasStrokes) {
    const blob = await draw.png().catch(() => null);
    if (blob) body.image = await new Promise((res) => { const r = new FileReader(); r.onload = () => res(r.result); r.readAsDataURL(blob); });
  }
  const r = await fetch('/api/note', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then((x) => x.json()).catch(() => null);
  if (!r || !r.ok) { note.textContent = 'not sent'; return; }
  note.textContent = `noted · ${now()}`;
  input.value = ''; heardLast = false; draw.clear(); refresh();
}

// the mic: hold to talk (a tap toggles, for the mouse). Where the browser has no recognition, the keyboard's own dictation key does it.
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let rec = null, heard = '', t0 = 0, heardLast = false;
function start() {
  if (!SR) { input.focus(); said.textContent = 'use the keyboard’s mic'; return; }
  heard = ''; t0 = Date.now();
  rec = new SR(); rec.lang = navigator.language || 'en-US'; rec.interimResults = true; rec.continuous = true;
  rec.onresult = (e) => { heard = [...e.results].map((x) => x[0].transcript).join(' '); input.value = heard; refresh(); };
  rec.onerror = (e) => { said.textContent = e.error === 'not-allowed' ? 'use the keyboard’s mic' : e.error; stop(true); if (e.error === 'not-allowed') input.focus(); };
  rec.onend = () => { if (rec) finish(); };
  try { rec.start(); mic.classList.add('on'); said.textContent = 'listening'; } catch { rec = null; input.focus(); }
}
function stop(silent) { if (!rec) return; const r = rec; if (silent) { rec = null; mic.classList.remove('on'); } try { r.stop(); } catch {} }
function finish() { mic.classList.remove('on'); rec = null; said.textContent = ''; if ((heard || input.value).trim()) { heardLast = true; input.value = (heard || input.value).trim(); refresh(); } }
mic.addEventListener('pointerdown', (e) => { e.preventDefault(); rec ? stop() : start(); });
mic.addEventListener('pointerup', () => { if (rec && Date.now() - t0 > 700) stop(); });

// ---- the lists: the boards (tap → under the lamp) · the parts the studio has footprints and models for
const ago = (t) => { if (!t) return ''; const s = (Date.now() / 1000 - t); if (s < 3600) return `${Math.max(1, Math.round(s / 60))} min ago`; if (s < 86400) return `${Math.round(s / 3600)} h ago`; return `${Math.round(s / 86400)} d ago`; };
async function renderLists() {
  const [projects, comps] = await Promise.all([
    fetch('/api/projects').then((r) => r.json()).catch(() => []),
    fetch('/api/components').then((r) => r.json()).catch(() => []),
  ]);
  const dot = (p) => !p.exists ? 'red' : p.nets && p.drawn === p.nets ? 'green' : p.drawn ? 'amber' : '';
  $('#lists').innerHTML = `<div class="cols">
    <div class="col"><span class="label">projects</span>
      ${projects.map((p) => `<div class="row" data-path="${esc(p.path)}"><i class="sq ${dot(p)}"></i><span class="nm serif">${esc(p.name)}</span><span class="n">${p.exists ? `${p.drawn}/${p.nets} nets` : 'missing'}</span><span class="sub">${esc(p.where || '')}${p.exists ? ` · ${p.parts} parts${p.smd ? ` <i>· ${p.smd} smd</i>` : ''}${p.saved ? ` · drawn ${ago(p.saved)}` : ' · not drawn yet'}` : ''}</span></div>`).join('')
      || '<div class="empty">no boards yet</div>'}</div>
    <div class="col"><span class="label">components</span>
      ${comps.map((c) => `<div class="row static"><i class="sq ${c.model ? 'green' : ''}"></i><span class="nm">${esc(c.name)}</span><span class="n">${esc(c.lcsc)}</span><span class="sub">${c.pads} pads${c.holes ? ` · ${c.holes} holes` : ''} <i>· ${esc(c.used.join(', '))}</i></span></div>`).join('')
      || '<div class="empty">none yet: a board written with LCSC parts fills this shelf</div>'}</div></div>`;
  $('#lists').querySelectorAll('.row[data-path]').forEach((r) => r.onclick = async () => {
    r.querySelector('.nm').style.color = 'var(--accent)';
    const ok = await fetch('/open?path=' + encodeURIComponent(r.dataset.path), { method: 'POST' }).then((x) => x.json()).catch(() => null);
    if (ok && ok.ok) location.href = '/draw'; else note.textContent = 'cannot open that board';
  });
}
renderLists();
refresh();
