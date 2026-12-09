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
  let where = null, greet = '', list = [], n = 0, timer = null, ctx = '', stick = true;
  let onScreen = [], shownWhere = null;   // study: what is on screen, so a render appends only what is new (nothing re-enters on a poll)   // stick: the thread follows its end until he scrolls up
  host.innerHTML = `<div class="head"><span class="label">${words('chat')}</span><span class="note" id="cnote"></span></div>
    <div class="msgs" id="msgs"></div>
    <div class="compose"><input id="ctext" placeholder="${words('say')}" autocomplete="off"><button class="mic" id="cmic" title="${words('hold')}">${MIC}</button></div>`;
  const msgs = host.querySelector('#msgs'), input = host.querySelector('#ctext'), mic = host.querySelector('#cmic'), note = host.querySelector('#cnote');
  msgs.addEventListener('scroll', () => { stick = msgs.scrollHeight - msgs.scrollTop - msgs.clientHeight < 40; });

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
    // study: the same markup, appended instead of rewritten. A message from the session arrives (6 px up, --t); Edson's own is a cut
    // (it is his hand); the wait (the thinking line, busy blue) stays one node while only its status word changes (a fade) and is
    // gone the frame the answer lands. A new thread (open) is a cut.
    const one = (m) => m.kind === 'thinking' ? `<div class="m it thinking"><span class="who">cravado · ${words('thinking')} <span class="dots"><i></i><i></i><i></i></span></span><span class="st">${esc(m.text)}</span></div>` : `<div class="m ${m.who} ${m.kind === 'voice' ? 'voice' : ''}"><span class="who">${m.who === 'me' ? 'Edson' : 'cravado'} · ${esc(m.at)}${m.pending ? ' · …' : ''}</span>${
      m.src ? `<img src="${esc(m.src)}" alt="">` : ''}${esc(m.text)}</div>`;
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
    msgs.querySelectorAll('img').forEach((im) => im.onclick = () => {
      const lb = document.createElement('div'); lb.className = 'lightbox'; lb.innerHTML = `<img src="${im.src}" alt="">`; lb.onclick = () => lb.remove(); document.body.append(lb);
    });
    if (stick || atEnd || all.length && all[all.length - 1].who === 'me') msgs.scrollTop = msgs.scrollHeight;
    // pictures grow the thread after they load: keep the end in view while it is stuck there (07:08: open at the end)
    msgs.querySelectorAll('img').forEach((im) => { if (!im.complete) im.addEventListener('load', () => { if (stick) msgs.scrollTop = msgs.scrollHeight; }, { once: true }); });
  }
  async function poll() {
    clearTimeout(timer);
    if (!where) return;
    const w = where;
    try {
      const r = await fetch(`/api/chat?${w}&after=${n}&t=${Date.now()}`).then((x) => x.json());
      if (w === where && r && r.messages) {
        if (r.messages.length) { list = list.filter((m) => !m.pending).concat(r.messages); n = r.n; render(); }
        motion.say(note, '');
      }
    } catch { motion.say(note, words('offline')); }   // study: the note's word fades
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
    send({ kind: 'text', text: input.value.trim() }); input.value = '';
  });

  // the mic: hold to talk (a tap toggles, for the mouse)
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let rec = null, heard = '', t0 = 0;
  function start() {
    if (!SR) { input.focus(); note.textContent = words('dictate'); return; }   // no recognition here: the keyboard's dictation key
    heard = ''; t0 = Date.now();
    rec = new SR(); rec.lang = document.documentElement.lang === 'pt' ? 'pt-BR' : (navigator.language || 'en-US'); rec.interimResults = true; rec.continuous = true;
    rec.onresult = (e) => { heard = [...e.results].map((x) => x[0].transcript).join(' '); input.value = heard; };
    rec.onerror = (e) => { note.textContent = e.error === 'not-allowed' ? words('dictate') : e.error; stop(true); if (e.error === 'not-allowed') input.focus(); };
    rec.onend = () => { if (rec) finish(); };
    try { rec.start(); mic.classList.add('on'); } catch { rec = null; input.focus(); }
  }
  function stop(silent) { if (!rec) return; const r = rec; if (silent) { rec = null; mic.classList.remove('on'); } try { r.stop(); } catch {} }
  function finish() {
    mic.classList.remove('on'); rec = null;
    const text = (heard || input.value).trim(); input.value = '';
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
    close() { where = null; clearTimeout(timer); },
    add(m) { send(m); },
    /** a drawing from the board, as Edson's message */
    async postDrawing(blob, context) {
      const image = await new Promise((res) => { const r = new FileReader(); r.onload = () => res(r.result); r.readAsDataURL(blob); });
      send({ kind: 'image', image, text: context || '' });
    },
    relabel() { host.querySelector('.head .label').textContent = words('chat'); input.placeholder = words('say'); },
  };
}
