// chat.js · the conversation with the cravado session, inside the tool (Edson's layout sketch, 2026-10-22 02:14).
// Wired (05:15): the thread lives on the Mac (server /api/chat, one chat.jsonl per project, or per space for home and
// the new studio part page), so the iPad and the Mac see the same one. Edson's messages go to the session's inbox; the
// session answers with tools/say.py and the page shows it on the next poll (every 2.5 s while open).
// The mic: hold it and speak; the browser's speech recognition writes the words and they are sent as a voice message.
// Where the browser has none (Safari over plain http may not), the mic opens the keyboard: its own dictation key works.

const now = () => new Date().toTimeString().slice(0, 5);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const MIC = '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>';

export function createChat(host, { words }) {
  let where = null, greet = '', list = [], n = 0, timer = null, ctx = '', stick = true;   // stick: the thread follows its end until he scrolls up
  let onScreen = [], shownWhere = null;   // motion: what is on screen, so a render appends only what is new (nothing re-enters on a poll)
  host.innerHTML = `<div class="head"><span class="label">${words('chat')}</span><span class="note" id="cnote"></span></div>
    <div class="msgs" id="msgs"></div>
    <div class="compose"><span class="ps">❯</span><span class="sizer" id="csizer"></span><input id="ctext" placeholder="${words('say')}" autocomplete="off" autocapitalize="off" spellcheck="false"><span class="cur"></span><span class="hint" id="chint">${words('say')}</span><button class="fold" id="cfold" title="open"><svg viewBox="0 0 24 24"><path d="m6 14 6-6 6 6"/></svg></button><button class="mic" id="cmic" title="${words('hold')}">${MIC}</button></div>`;
  const msgs = host.querySelector('#msgs'), input = host.querySelector('#ctext'), mic = host.querySelector('#cmic'), note = host.querySelector('#cnote');
  // the prompt line: the input is as wide as what is typed, so the block cursor sits right after the last character, as in a shell
  const sizer = host.querySelector('#csizer'), hint = host.querySelector('#chint');
  const fit = () => { sizer.textContent = input.value || ' '; input.style.width = (sizer.offsetWidth + 2) + 'px'; hint.style.display = input.value ? 'none' : ''; };
  input.addEventListener('input', fit); fit();
  host.querySelector('.compose').addEventListener('click', (e) => { if (!e.target.closest('button')) input.focus(); });
  msgs.addEventListener('scroll', () => { stick = msgs.scrollHeight - msgs.scrollTop - msgs.clientHeight < 40; });
  // on the board (03:05) the chat has two states: at rest the last lines over the drawing, open the whole thread dropped over it.
  // The label is the handle; ` drops it from the keyboard (quake's key), Esc lifts it. Opening lands at the end of the thread.
  const open = (on) => { host.classList.toggle('open', on); if (on) { stick = true; msgs.scrollTop = msgs.scrollHeight; } else input.blur(); };
  host.querySelector('.head').addEventListener('click', () => open(!host.classList.contains('open')));
  // 05:07: no preview at rest, the board stays clean: the prompt line and its chevron. The chevron opens the thread to the board's height
  // and folds it; an answer from the session opens it by itself (in poll); the first stroke of the Pencil on it folds it (a finger scrolls,
  // a mouse drag folds, since on the Mac the mouse is the pencil)
  host.querySelector('#cfold').addEventListener('click', (e) => { e.stopPropagation(); open(!host.classList.contains('open')); });
  let p0 = null;
  host.addEventListener('pointerdown', (e) => { if (!host.classList.contains('open')) return; if (e.pointerType === 'pen') { open(false); return; } p0 = e.pointerType === 'mouse' ? [e.clientX, e.clientY] : null; });
  host.addEventListener('pointermove', (e) => { if (p0 && Math.hypot(e.clientX - p0[0], e.clientY - p0[1]) > 6) { p0 = null; open(false); } });
  host.addEventListener('pointerup', () => { p0 = null; });
  document.addEventListener('keydown', (e) => {
    const typing = e.target.closest && e.target.closest('input,textarea');
    if (e.key === '`' && !typing) { e.preventDefault(); open(!host.classList.contains('open')); }
    else if (e.key === 'Escape' && host.classList.contains('open')) open(false);
  });

  function render() {
    // status lines (tools/say.py --status) are not answers: only the newest one after Edson's last message shows, as the
    // thinking line. After his message and until an answer, the session is shown thinking (Edson 06:58)
    const real = list.filter((m) => m.kind !== 'status');
    const lastMe = real.map((m) => m.who).lastIndexOf('me'), lastIt = real.map((m) => m.who).lastIndexOf('it');
    const waiting = lastMe >= 0 && lastMe > lastIt;
    let status = '';
    if (waiting) { const iMe = list.indexOf(real[lastMe]); const st = list.slice(iMe + 1).filter((m) => m.kind === 'status').pop(); status = st ? st.text : ''; }
    const shown = real.length ? real : (greet ? [{ who: 'it', kind: 'text', text: greet, at: now() }] : []);
    const all = waiting ? shown.concat([{ who: 'it', kind: 'thinking', text: status, at: '' }]) : shown;
    const atEnd = msgs.scrollHeight - msgs.scrollTop - msgs.clientHeight < 40;
    // motion (jeitinho): the same markup, appended instead of rewritten. A message from the session arrives (6 px up, --t); Edson's own is a cut
    // (it is his hand); the wait (the thinking line, busy blue) stays one node while only its status word changes (a fade) and is
    // gone the frame the answer lands. A new thread (open) is a cut.
    // a terminal's lines (01:39): the time faint, then the prompt sign for Edson's or the process name for the session's
    // a shell's lines (01:42): the time in a faint gutter, his command after the prompt sign, the session's output plain beneath it
    const fname = (m) => m.kind === 'image' ? (m.name || 'board.png') : '';
    const one = (m) => m.kind === 'thinking' ? `<div class="m it thinking"><span class="t"></span><span class="b"><span class="who">${words('thinking')} <span class="dots"><i></i><i></i><i></i></span></span><span class="st">${esc(m.text)}</span></span></div>`
      : `<div class="m ${m.who} ${m.kind === 'voice' ? 'voice' : ''}"><span class="t">${esc(m.at)}</span><span class="b ${m.pending ? 'pend' : ''}">${
          m.src || m.kind === 'image' ? `${esc(m.text)}${m.text ? '\n' : ''}<span class="fn">▣ ${esc(fname(m))}</span>` : esc(m.text)}</span></div>`;   // text only (03:05): the picture stays on the board
    const keys = all.map((m) => m.kind === 'thinking' ? 'thinking' : one(m));
    const fresh = shownWhere !== where;
    let i = 0;
    if (fresh) { msgs.innerHTML = ''; onScreen = []; }
    else while (i < onScreen.length && i < keys.length && onScreen[i] === keys[i]) i++;
    const st = msgs.querySelector('.thinking .st');
    if (st && i > keys.indexOf('thinking') && keys.includes('thinking')) motion.say(st, status);
    while (msgs.children.length > i) msgs.lastElementChild.remove();
    onScreen.length = i;
    for (let k = i; k < all.length; k++) {
      msgs.insertAdjacentHTML('beforeend', one(all[k]));
      if (!fresh && all[k].who === 'it' && all[k].kind !== 'thinking') msgs.lastElementChild.classList.add('arrive');
      onScreen.push(keys[k]);
    }
    shownWhere = where;
    if (stick || atEnd || all.length && all[all.length - 1].who === 'me') msgs.scrollTop = msgs.scrollHeight;
  }
  async function poll() {
    clearTimeout(timer);
    if (!where) return;
    const w = where, fresh = n === 0;   // the first fetch of a thread brings the old answers: they do not open it
    try {
      const r = await fetch(`/api/chat?${w}&after=${n}&t=${Date.now()}`).then((x) => x.json());
      if (w === where && r && r.messages) {
        if (r.messages.length) { list = list.filter((m) => !m.pending).concat(r.messages); n = r.n; render();
          if (!fresh && r.messages.some((m) => m.who === 'it' && m.kind !== 'status')) open(true); }   // an answer landed: the thread opens (05:07)
        motion.say(note, '');
      }
    } catch { motion.say(note, words('offline')); }   // motion: the note's word fades
    timer = setTimeout(poll, document.hidden ? 8000 : 2500);
  }
  async function send(m) {
    if (!where) return;
    list.push({ ...m, who: 'me', at: now(), pending: true, src: m.image || m.src }); render();
    const body = { who: 'me', kind: m.kind, text: m.text || '', image: m.image, context: ctx };
    const r = await fetch(`/api/chat?${where}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then((x) => x.json()).catch(() => null);
    if (!r || !r.ok) { motion.say(note, words('notSent')); return; }
    motion.say(note, r.told ? '' : words('sessionAway'));
    poll();
  }

  input.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' || !input.value.trim()) return;
    send({ kind: 'text', text: input.value.trim() }); input.value = ''; fit();
  });

  // the mic: hold to talk (a tap toggles, for the mouse)
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let rec = null, heard = '', t0 = 0;
  function start() {
    if (!SR) { input.focus(); note.textContent = words('dictate'); return; }   // no recognition here: the keyboard's dictation key
    heard = ''; t0 = Date.now();
    rec = new SR(); rec.lang = document.documentElement.lang === 'pt' ? 'pt-BR' : (navigator.language || 'en-US'); rec.interimResults = true; rec.continuous = true;
    rec.onresult = (e) => { heard = [...e.results].map((x) => x[0].transcript).join(' '); input.value = heard; fit(); };
    rec.onerror = (e) => { note.textContent = e.error === 'not-allowed' ? words('dictate') : e.error; stop(true); if (e.error === 'not-allowed') input.focus(); };
    rec.onend = () => { if (rec) finish(); };
    try { rec.start(); mic.classList.add('on'); } catch { rec = null; input.focus(); }
  }
  function stop(silent) { if (!rec) return; const r = rec; if (silent) { rec = null; mic.classList.remove('on'); } try { r.stop(); } catch {} }
  function finish() {
    mic.classList.remove('on'); rec = null;
    const text = (heard || input.value).trim(); input.value = ''; fit();
    if (text) send({ kind: 'voice', text });
  }
  mic.addEventListener('pointerdown', (e) => { e.preventDefault(); rec ? stop() : start(); });
  mic.addEventListener('pointerup', () => { if (rec && Date.now() - t0 > 700) stop(); });

  return {
    /** switch to a conversation: q is 'project=<path>' or 'space=<key>'; greet shows while the thread is empty; context names where we are */
    open(q, greetText, context) {
      if (q !== where) { where = q; list = []; n = 0; stick = true; }
      greet = greetText || ''; ctx = context || ''; render(); poll();
    },
    close() { where = null; clearTimeout(timer); open(false); },
    add(m) { send(m); },
    /** a drawing from the board, as Edson's message */
    async postDrawing(blob, context) {
      const image = await new Promise((res) => { const r = new FileReader(); r.onload = () => res(r.result); r.readAsDataURL(blob); });
      send({ kind: 'image', image, text: context || '' });
    },
    /** option X: open or fold the terminal from outside; hit says whether a point lies on the thread's lines (they take no pointer) */
    show(on) { open(!!on); },
    get isOpen() { return host.classList.contains('open'); },
    hit(x, y) { const r = msgs.getBoundingClientRect(); if (x < r.left || x > r.right || y < r.top || y > r.bottom) return false; return [...msgs.children].some((m) => { const q = m.getBoundingClientRect(); return y >= q.top && y <= q.bottom; }); },
    relabel() { host.querySelector('.head .label').textContent = words('chat'); input.placeholder = words('say'); hint.textContent = words('say'); },
  };
}
