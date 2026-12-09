/* deixa · the cue card under the lens — the instrument's logic. index.html holds the markup and the face; server.py the Mac side.
   Sections, in reading order: state · settings · the script · the roll · the voice · the camera · the take · keep · the screen · first load.
   Everything here runs on the phone (Safari, iOS); what it learns about the camera and the mic it reports to /log. */

const $ = id => document.getElementById(id);
const cam = $('cam'), T = $('t'), col = $('col'), card = $('card'), word = $('word'), pilot = $('pilot'), clock = $('clock'), rail = $('rail');
const sleep = ms => new Promise(r => setTimeout(r, ms));
const report = s => fetch('/log', {method: 'POST', body: s}).catch(() => {});
const esc = s => s.replace(/[&<>]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;'}[c]));
const mmss = s => `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
// the recorder's container, first one the browser takes: mp4/avc1 on iOS (2026-10-24), webm elsewhere
const MIMES = ['video/mp4;codecs=avc1,mp4a.40.2', 'video/mp4;codecs=avc1', 'video/mp4', 'video/webm;codecs=vp9', 'video/webm'];
const pickMime = () => window.MediaRecorder ? MIMES.find(m => MediaRecorder.isTypeSupported(m)) || '' : '';

/* ── state: what the instrument is doing, in one place */
let stream = null, facing = 'user';                     // the camera
let md = '', title = '', scriptMtime = 0;               // the script on the card
let y = 0, last = 0, manual = false;                    // the roll: px scrolled, last frame, the scroll toggle
let voiceOpen = false, hangUntil = 0, deaf = false;     // the voice gate
let holdUntil = 0;                                      // the word above the panel stays until then (the take line)
let recState = 'idle';                                  // idle | recording | ending
let rec = null, take = null, t0 = 0, clockTimer = null, lastBlob = null;

/* ── settings, remembered on the phone (localStorage deixa.set). S.v migrates old phones to new defaults once. */
const DEF = {size: 34, col: 74, band: 0, mirror: 0, count: 1, fit: 'cover', ask: 'land', speed: 30, thr: 0.25, thrHand: false, voice: 0, script: ''};
let S = {...DEF};
try { Object.assign(S, JSON.parse(localStorage.getItem('deixa.set') || '{}')); } catch (e) {}
if ((S.v || 0) < 2) { S.size = DEF.size; S.col = DEF.col; S.band = DEF.band; S.v = 2; }   // 2026-10-24 19:11: the words moved onto the picture (no band, wider column)
if ((S.v || 0) < 3) { S.thr = DEF.thr; S.thrHand = false; S.v = 3; }                       // 19:51: the threshold became automatic; a drag on the rail makes it the hand's, a tap gives it back
const saveS = () => { try { localStorage.setItem('deixa.set', JSON.stringify(S)); } catch (e) {} };
function apply() {
  const root = document.documentElement.style;
  root.setProperty('--size', S.size + 'px');
  root.setProperty('--col', S.col + '%');
  root.setProperty('--band', (S.band / 100).toFixed(2));
  col.classList.toggle('mirror', !!+S.mirror);
  cam.classList.toggle('fit', S.fit === 'contain');
  $('speed-n').textContent = S.speed;
  $('voice').classList.toggle('on', !!+S.voice);
  rail.classList.toggle('off', !+S.voice);
  rail.querySelector('.thr').style.bottom = (S.thr * 100).toFixed(1) + '%';
  document.querySelectorAll('#settings [data-k]').forEach(el => {
    const k = el.dataset.k;
    if (el.tagName === 'INPUT') { el.value = S[k]; const v = document.querySelector(`[data-v=${k}]`); if (v) v.textContent = k === 'size' ? S[k] + 'px' : S[k] + '%'; }
    else el.querySelectorAll('button').forEach(b => b.classList.toggle('on', String(b.dataset.x) === String(S[k])));
  });
}
document.querySelectorAll('#settings input[type=range]').forEach(el => el.addEventListener('input', () => { S[el.dataset.k] = +el.value; apply(); saveS(); }));
document.querySelectorAll('#settings .tog').forEach(t => t.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  const k = t.dataset.k, was = S[k]; S[k] = isNaN(+b.dataset.x) ? b.dataset.x : +b.dataset.x; apply(); saveS();
  if (k === 'ask' && was !== S[k] && stream) openCamera();                   // the lens ask changes what iOS hands over: reopen and log it
}));
$('up').onclick = () => { S.speed = Math.min(150, S.speed + 5); apply(); saveS(); };
$('dn').onclick = () => { S.speed = Math.max(5, S.speed - 5); apply(); saveS(); };
$('fold').onclick = () => { motion.hide($('panel'), () => motion.show($('unfold'))); };
$('unfold').onclick = () => { motion.hide($('unfold'), () => motion.show($('panel'))); };
$('gear').onclick = () => { $('edit').value = md; motion.show($('settings')); };
$('back').onclick = () => { listScripts(); motion.show($('scripts')); };
document.querySelectorAll('.sheet .close').forEach(b => b.onclick = () => motion.hide(b.parentElement));

/* ── the script: markdown from the Mac, one spoken line per line.
   "# Title" names it · "#### 3" (or ##, ###) is a block mark, faint mono · "*subtitle*" alone on a line is meta, off the card ·
   **words** weigh (aurum) · a line "---" ends what the card shows. **bold** is matched before the single-* meta line. */
function render(src) {
  const out = [];
  for (let raw of src.split('\n')) {
    const l = raw.replace(/\s+$/, '');
    if (/^---\s*$/.test(l)) break;
    if (!l.trim()) continue;
    const t = l.match(/^#\s+(.+)/); if (t) { title = t[1].trim(); continue; }
    const m = l.match(/^#{2,4}\s*(.+)/); if (m) { out.push(`<p class="mark">${esc(m[1])}</p>`); continue; }
    const i = l.match(/^\*([^*].*[^*])\*$/); if (i) { out.push(`<p class="meta">${esc(i[1])}</p>`); continue; }
    out.push('<p>' + esc(l).replace(/\*\*(.+?)\*\*/g, '<span class="w">$1</span>') + '</p>');
  }
  T.innerHTML = out.join('');
  $('gate-name').textContent = title || S.script;
}
async function loadScript(id) {
  try {
    const r = await fetch('/script?id=' + encodeURIComponent(id)); if (!r.ok) throw 0;
    const j = await r.json(); md = j.md; S.script = j.id; saveS(); render(md); scriptMtime = j.mtime; return true;
  } catch (e) { return false; }
}
async function listScripts() {
  const list = $('script-list'); list.innerHTML = '';
  try {
    const items = await (await fetch('/scripts')).json();
    for (const s of items) {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'item' + (s.id === S.script ? ' on' : '');
      b.innerHTML = esc(s.title) + `<small>${s.id}</small>`;
      b.onclick = async () => { if (await loadScript(s.id)) { y = 0; T.style.transform = ''; motion.hide($('scripts')); } };
      list.appendChild(b);
    }
    const takes = await (await fetch('/takes?script=' + encodeURIComponent(S.script))).json();
    $('takes-list').textContent = takes.length ? `${takes.length} take${takes.length > 1 ? 's' : ''} on the Mac · ` + takes.slice(0, 3).map(t => `${t.name.replace(/^take-|\.\w+$/g, '')} ${mmss(t.secs || 0)}${t.text ? ' · transcribed' : ''}${t.stab === 'done' ? ' · stabilized' : ''}`).join(' · ') : '';
  } catch (e) { list.innerHTML = '<div class="hint">the Mac did not answer</div>'; }
}
$('save').onclick = async () => {
  const body = $('edit').value;
  try { const r = await fetch('/script?id=' + encodeURIComponent(S.script), {method: 'POST', body}); if (!r.ok) throw 0;
    md = body; render(md); motion.say(word, 'saved'); motion.hide($('settings')); }
  catch (e) { motion.say(word, 'save failed'); }
};
// the script session rewrites the file while he works: when the page comes back to the front, the card picks the new text up
async function refreshIfChanged() {
  if (!S.script || recState !== 'idle') return;
  try { const j = await (await fetch('/script?id=' + encodeURIComponent(S.script))).json();
    if (j.mtime && j.mtime !== scriptMtime) { md = j.md; scriptMtime = j.mtime; render(md); motion.say(word, 'script updated'); } } catch (e) {}
}

/* ── the roll: px per second, only while the gate is open (the scroll toggle on, and the voice above the threshold if voice is on) */
function tick(t) {
  const dt = Math.min(0.1, (t - last) / 1000); last = t;
  const go = manual && (!+S.voice || voiceOpen || deaf);
  if (go) { y += S.speed * dt; T.style.transform = `translateY(${-y}px)`; }
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
function setManual(on) {
  holdUntil = 0; manual = on; $('scroll').classList.toggle('on', on);
  $('scroll-play').style.display = on ? 'none' : ''; $('scroll-pause').style.display = on ? '' : 'none';
  sayState();
}
// the word above the panel: what the machine is doing. A hue only when it is a call (ok: come and get it · warn: wants a look · bad: stop)
function sayState(force) {
  if (recState !== 'idle') return;
  if (!force && performance.now() < holdUntil) return;              // the take line stays until he touches something
  if (!manual) motion.say(word, 'paused');
  else if (+S.voice && !voiceOpen) motion.say(word, 'waiting for voice…');
  else motion.say(word, 'rolling');
  word.className = 'word fade';
}
$('scroll').onclick = () => setManual(!manual);
// tapping the text pauses or resumes; dragging it moves it
let drag = null;
card.addEventListener('pointerdown', e => { drag = {y0: e.clientY, start: y, moved: false, id: e.pointerId}; card.setPointerCapture(e.pointerId); });
card.addEventListener('pointermove', e => { if (!drag) return; const d = e.clientY - drag.y0; if (Math.abs(d) > 6) drag.moved = true;
  if (drag.moved) { y = Math.max(0, drag.start - d); T.style.transform = `translateY(${-y}px)`; } });
card.addEventListener('pointerup', () => { if (!drag) return; if (!drag.moved) setManual(!manual); drag = null; });
card.addEventListener('pointercancel', () => drag = null);

/* ── the voice: an AnalyserNode on the same stream the recorder uses (speech recognition would fight it for the mic).
   level 0..1 from dBFS (-60 → 0, 0 → 1). The threshold is automatic: the room's floor (drops at once, climbs slowly) + STEP,
   unless the hand set it (S.thrHand). ~400 ms of hangover between words. Each take counts its open fraction for the log. */
let ac, analyser, buf, level = 0, peak = 0, floor = 1, tkMax = 0, tkOpen = 0, tkAll = 0;
const STEP = 0.12;                                                      // ≈7 dB above the floor
function listen(stream) {
  // the context is made AFTER the mic is open, so it takes the mic's own sample rate: on iOS a context made before
  // getUserMedia (44.1 k) fed from a 48 k mic reads silence, and the gate never opens (the 19:44 take: empty rail)
  try { ac && ac.close(); } catch (e) {}
  const at = stream.getAudioTracks()[0], sr = at && at.getSettings().sampleRate;
  ac = new (window.AudioContext || window.webkitAudioContext)(sr ? {sampleRate: sr} : undefined);
  if (ac.state !== 'running') ac.resume().catch(() => {});
  analyser = ac.createAnalyser(); analyser.fftSize = 1024; analyser.smoothingTimeConstant = 0.5;
  ac.createMediaStreamSource(stream).connect(analyser);
  buf = new Float32Array(analyser.fftSize);
  const me = ac, lv = rail.querySelector('.level'), th = rail.querySelector('.thr');
  setTimeout(() => report(`audio ctx=${me.state}@${me.sampleRate} mic=${sr || '?'} peak=${peak.toFixed(2)}`), 2500);
  (function meter() {
    if (!analyser || ac !== me) return;
    if (ac.state !== 'running') { try { ac.resume(); } catch (e) {} }
    analyser.getFloatTimeDomainData(buf);
    let s = 0; for (let i = 0; i < buf.length; i++) s += buf[i] * buf[i];
    const db = 20 * Math.log10(Math.sqrt(s / buf.length) + 1e-9);
    level = Math.max(0, Math.min(1, (db + 60) / 60));
    if (level > peak) peak = level;
    floor = level < floor ? level : floor + (level - floor) * 0.002;
    if (!S.thrHand) { const t = Math.max(0.06, Math.min(0.7, floor + STEP)); if (Math.abs(t - S.thr) > 0.005) { S.thr = t; th.style.bottom = (t * 100).toFixed(1) + '%'; } }
    if (recState === 'recording') { tkAll++; if (level > tkMax) tkMax = level; }
    const now = performance.now();
    if (level > S.thr) { hangUntil = now + 400; if (recState === 'recording') tkOpen++; }
    const openNow = now < hangUntil;
    if (openNow !== voiceOpen) { voiceOpen = openNow; if (+S.voice) sayState(); }
    lv.style.height = (level * 100).toFixed(1) + '%'; lv.classList.toggle('hot', openNow);
    requestAnimationFrame(meter);
  })();
}
document.addEventListener('pointerdown', () => { if (ac && ac.state !== 'running') ac.resume().catch(() => {}); }, {capture: true, passive: true});
$('voice').onclick = () => { S.voice = +S.voice ? 0 : 1; apply(); saveS(); sayState(); };
// the rail: a drag sets the threshold (the hand's from then on), a tap gives it back to the room; the level fills the same rail
function railSet(e) { const r = rail.getBoundingClientRect(); S.thr = Math.max(0.02, Math.min(0.98, 1 - (e.clientY - r.top) / r.height)); apply(); }
rail.addEventListener('pointerdown', e => { rail.setPointerCapture(e.pointerId); rail.dragging = {y0: e.clientY, moved: false}; });
rail.addEventListener('pointermove', e => { const d = rail.dragging; if (!d) return; if (Math.abs(e.clientY - d.y0) > 6) d.moved = true; if (d.moved) { S.thrHand = true; railSet(e); } });
rail.addEventListener('pointerup', () => { const d = rail.dragging; rail.dragging = null; if (d && !d.moved) { S.thrHand = false; motion.say(word, 'threshold: auto'); setTimeout(sayState, 1200); } saveS(); });

/* ── the camera. The lens ask: iOS hands a landscape sensor frame; asked for a portrait size (v0: 1080×1920) it centre-crops
   that frame to the portrait aspect and scales it up: the "crazy zoom", 3× and soft. Ask landscape and let CSS crop. */
async function openCamera() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    $('err').textContent = location.protocol === 'https:' ? 'this browser has no camera for web pages' : `the live camera needs the secure address: https://${location.hostname}:8884/`;
    return false;
  }
  if (stream) stream.getTracks().forEach(t => t.stop());
  const video = {facingMode: facing};
  if (S.ask === 'land') { video.width = {ideal: 1920}; video.height = {ideal: 1080}; }
  if (S.ask === 'port') { video.width = {ideal: 1080}; video.height = {ideal: 1920}; }
  try { stream = await navigator.mediaDevices.getUserMedia({video, audio: true}); }   // audio defaults: iOS gain control on, so the phone's own mic at arm's length reaches the gate like the AirPods do
  catch (e) { $('err').textContent = e.name + ' · ' + e.message; report('camera fail ' + e.name + ' ' + e.message); return false; }
  cam.srcObject = stream; cam.classList.toggle('mirror', facing === 'user');
  await new Promise(res => { if (cam.videoWidth) res(); else cam.addEventListener('loadedmetadata', res, {once: true}); });
  try { await cam.play(); } catch (e) {}
  const vt = stream.getVideoTracks()[0], st = vt.getSettings();
  const info = `ask=${S.ask} facing=${facing} track=${st.width}×${st.height}@${st.frameRate || '?'} video=${cam.videoWidth}×${cam.videoHeight} screen=${innerWidth}×${innerHeight} mime=${pickMime() || 'none'} label=${vt.label}`;
  $('caminfo').textContent = info; report('camera ok · ' + info);
  listen(stream);
  $('rec').disabled = !window.MediaRecorder;
  if (!window.MediaRecorder) motion.say(word, 'no recorder in this browser');
  return true;
}
$('open').onclick = async () => {
  $('err').textContent = '';
  if (await openCamera()) { motion.hide($('gate')); wake(); sayState(); }
};
$('flip').onclick = async () => { if (recState !== 'idle') return; facing = facing === 'user' ? 'environment' : 'user'; await openCamera(); };

/* ── the take: MediaRecorder slices of 2 s, each POSTed in order with retry, so a take survives a dead tab.
   The blob is kept too (keep → share sheet). The line (#pilot) says: framing = hot, firing = chunks still travelling, done, failed, rest. */
function pilotIs(cls) { pilot.className.baseVal = 'one ' + cls; }
$('rec').onclick = async () => {
  if (recState === 'recording') { stopTake(); return; }
  if (recState !== 'idle' || !stream) return;
  startTake();
};
/* the slate, like in the films (Edson, 2026-10-24 19:37, silent since 19:42): the tap starts the recorder at once; the
   screen shows "gravando", one second later "go", and only then the words start to roll, so every take opens with a
   breath of him still. No sound: a spoken slate (speechSynthesis) changed iOS's audio session mid-take and froze the
   mic analyser, so the voice gate never opened again (the 19:40 take). */
async function slate() {
  $('count').textContent = 'gravando'; $('count').hidden = false;
  await sleep(1000); if (recState !== 'recording') { $('count').hidden = true; return; }
  $('count').textContent = 'go';
  await sleep(450); $('count').hidden = true;
  if (recState === 'recording' && !manual) setManual(true);
}
async function startTake() {
  recState = 'recording';
  const mime = pickMime();
  take = {id: null, seq: 0, queue: [], blobs: [], sending: false, ended: false, sent: 0, total: 0, mime};
  try { const j = await (await fetch('/take/start?script=' + encodeURIComponent(S.script), {method: 'POST'})).json(); take.id = j.id; }
  catch (e) { take.id = null; }                                            // the Mac is away: record on the phone, offer keep
  try { rec = new MediaRecorder(stream, mime ? {mimeType: mime, videoBitsPerSecond: 8e6, audioBitsPerSecond: 128e3} : {}); }
  catch (e) { recState = 'idle'; motion.say(word, 'recorder failed · ' + e.name); report('recorder fail ' + e.name + ' ' + e.message); return; }
  rec.ondataavailable = e => { if (!e.data.size || !take) return; take.blobs.push(e.data); take.total++; if (take.id) { take.queue.push(e.data); pump(); } };
  rec.onstop = () => { if (!take) return; take.ended = true; lastBlob = new Blob(take.blobs, {type: rec.mimeType || take.mime || 'video/mp4'}); if (!take.sending) finish(); };
  rec.onerror = e => report('recorder error ' + (e.error && e.error.name));
  tkMax = 0; tkOpen = 0; tkAll = 0;
  rec.start(2000);
  t0 = performance.now(); clock.classList.add('hot'); clockTimer = setInterval(() => clock.textContent = mmss((performance.now() - t0) / 1000), 250);
  $('rec').classList.add('on'); $('keep').hidden = true; $('flip').disabled = true;
  pilotIs('framing');
  word.className = 'word fade'; motion.say(word, take.id ? 'recording' : 'recording · Mac unreachable');
  report('take start ' + (take.id || 'local') + ' mime=' + (rec.mimeType || mime));
  if (+S.count) slate(); else if (!manual) setManual(true);
  // the net: if the mic has heard nothing by 3 s into the take, the words roll anyway and the word says so (warn)
  deaf = false; const peak0 = peak;
  setTimeout(() => { if (recState !== 'recording' || !+S.voice) return;
    if (peak - peak0 < 0.02 && level < 0.02) { deaf = true; word.className = 'word fade warn'; motion.say(word, 'mic silent · rolling'); report('mic silent in take: level=' + level.toFixed(3) + ' ctx=' + (ac && ac.state)); } }, 3000);
}
function stopTake() {
  if (!rec || rec.state === 'inactive') return;
  recState = 'ending'; rec.stop(); clearInterval(clockTimer); clock.classList.remove('hot');
  $('rec').classList.remove('on'); $('flip').disabled = false; setManual(false);
  if (take && take.id) { pilotIs('firing'); motion.say(word, 'sending…'); }
}
async function pump() {
  if (!take || take.sending) return;
  take.sending = true;
  while (take && take.queue.length) {
    const b = take.queue[0]; let tries = 0, ok = false;
    while (!ok && take) {
      try {
        const r = await fetch(`/take/chunk?id=${take.id}&seq=${take.seq}`, {method: 'POST', body: b});
        if (r.ok || r.status === 409) { const j = await r.json(); take.seq = j.seq != null ? j.seq : (j.want != null ? j.want : take.seq + 1); ok = r.ok || j.dup; }
        else if (r.status === 404) { take.id = null; break; }               // the Mac lost the take (restarted): keep it on the phone
      } catch (e) {}
      if (!ok) { tries++; await sleep(Math.min(8000, 400 * 2 ** tries)); }
    }
    if (!take || !take.id) break;
    take.queue.shift(); take.sent++;
    if (take.ended) { pilot.style.setProperty('--p', (1000 * take.sent / Math.max(1, take.total)).toFixed(0)); motion.say(word, `sending ${take.sent}/${take.total}`); }
  }
  if (take) { take.sending = false; if (take.ended) finish(); }
}
async function finish() {
  const tk = take; if (!tk) return; take = null; recState = 'idle';
  const secs = (performance.now() - t0) / 1000;
  const ext = (lastBlob.type || '').includes('webm') ? 'webm' : 'mp4';
  $('keep').hidden = false;
  holdUntil = performance.now() + 60000;
  if (!tk.id) { pilotIs('failed'); motion.say(word, `${mmss(secs)} · on the phone only`); word.className = 'word fade warn'; setTimeout(() => pilotIs('rest'), 6000); return; }
  try {
    const j = await (await fetch(`/take/end?id=${tk.id}&ext=${ext}&secs=${secs.toFixed(1)}`, {method: 'POST'})).json();
    if (!j.ok) throw 0;
    let n = 0; try { n = (await (await fetch('/takes?script=' + encodeURIComponent(S.script))).json()).length; } catch (e) {}
    pilotIs('done'); word.className = 'word fade ok'; holdUntil = performance.now() + 60000;
    motion.say(word, `take ${String(n).padStart(2, '0')} · ${mmss(secs)} · on the Mac`);
    report(`take end ${j.name} ${(j.size / 1e6).toFixed(1)} MB ${secs.toFixed(1)} s · voice=${+S.voice} floor=${floor.toFixed(2)} thr=${S.thr.toFixed(2)}${S.thrHand ? ' (hand)' : ''} max=${tkMax.toFixed(2)} open=${tkAll ? Math.round(100 * tkOpen / tkAll) : 0}%${deaf ? ' deaf' : ''}`);
  } catch (e) { pilotIs('failed'); word.className = 'word fade bad'; motion.say(word, `${mmss(secs)} · the Mac did not close it · keep`); }
  setTimeout(() => pilotIs('rest'), 6000);
}

/* ── keep: the last take, from the phone's own copy, to the share sheet (→ Photos) */
$('keep').onclick = async () => {
  const b = lastBlob; if (!b) return;
  const f = new File([b], 'deixa-' + new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-') + (b.type.includes('mp4') ? '.mp4' : '.webm'), {type: b.type});
  if (navigator.canShare && navigator.canShare({files: [f]})) { try { await navigator.share({files: [f]}); } catch (e) {} }
  else { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = f.name; a.click(); }
};

/* ── the screen stays on while the page is open; coming back to the front wakes the mic and re-reads the script */
let lock = null;
async function wake() { try { lock = await navigator.wakeLock.request('screen'); } catch (e) {} }
document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') { if (stream) wake(); if (ac && ac.state === 'suspended') ac.resume(); refreshIfChanged(); } });
window.addEventListener('pagehide', () => { if (recState === 'recording') stopTake(); });

/* ── first load: the remembered script, or the newest on the Mac */
apply();
report(`open · secure=${window.isSecureContext} · ${innerWidth}×${innerHeight} · ${navigator.userAgent.slice(0, 70)}`);
(async () => {
  let ok = S.script && await loadScript(S.script);
  if (!ok) { try { const items = await (await fetch('/scripts')).json(); if (items.length) ok = await loadScript(items[0].id); } catch (e) {} }
  if (!ok) $('gate-name').textContent = 'no script on the Mac';
})();
