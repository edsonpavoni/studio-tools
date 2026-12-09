// live.js · LIVE: the page connected to the built mechanism: the links, the commands, the runs and the keyframe player. The views paint it through ctx.hw (app.js builds that object).
// Files: live-window.js (the angle window) · live-keys.js (the keyframe timelines and their interpolation) · this file (below) · LIVE.md (what it is, the rules, the tests).
// In this file, top to bottom: the wall bridge (poll, ingest, send) · movement runs (jog, bounce, paths) · the keyframe player (seek, play, GimLink path streaming) · arm, hand back, settle ·
// LIVE's status colour · modes and links (setMode, setLink) · the GimLink client (connect, frames, commands, the path). The motors answer only while armed; STOP is never locked.
// The wall bridge is ss's server (artworks/sunrise-sunset/tools/control/server.py gim, :8824): /status has CORS open, /cmd?c= sends the command (UDP 5517) and allows only its own list.
// GimLink is trilha's protocol (core-gim/GIMLINK.md) through bridge/gimlink_bridge.py on :8886. Later the link will come from a `live` block in sim.json so the next sculpture plugs in the same way.
import { WIN, ENV, winOf, clampDeg, winSave } from './live-window.js';
import { KEYS, sample, keysSave, newTimeline, renameTimeline } from './live-keys.js';
export { WIN, ENV, winOf, clampDeg, winSave, KEYS, sample, keysSave, newTimeline, renameTimeline };   // the page and the modules import them from here, as before
const BRIDGE = `http://${location.hostname}:8824`;

export const LIVE = { on: false, linked: true, last: null, ok: false, armed: false, sent: [], bridge: BRIDGE, hist: [], runs: [] };   // hist: what the mechanism reported, [{t, w, a:[deg,to,mA,°C], b:[…]}], kept in memory for this page load (the bridge's own gim.log keeps the disk record)
let timer = 0, tick = () => {};

async function poll() {
  try { const r = await fetch(BRIDGE + '/status', { cache: 'no-store' }); LIVE.last = await r.json(); LIVE.ok = true; } catch { LIVE.ok = false; }
  ingest();
}
function ingest() {   // one reading of the mechanism, from either link: the history, the runs, the strip, the views
  if (LIVE.ok && LIVE.last && LIVE.last.online && LIVE.last.status) {
    const st = LIVE.last.status, h = LIVE.hist, t = Date.now(), m = (x) => [x.deg, x.to, x.ma, x.c];
    if (!h.length || t - h[h.length - 1].t > 150) { h.push({ t, w: LIVE.last.word, a: m(st.a), b: m(st.b) }); if (h.length > 40000) h.splice(0, 4000); }
  }
  advance(); tick();
}

// one command, only when armed; the bridge's own list decides what is allowed. no-cors: /cmd carries no CORS header, so the answer is
// not readable here; the next /status (and the bridge's log lines) say what happened.
function inWindow(c) {   // goto / sweep / swing never leave the window, whoever asks (a jog, a path, the keys, the head)
  const m = c.match(/^(a |b )?(goto|sweep|swing) (-?\d+(?:\.\d+)?)$/); if (!m) return c;
  const ks = m[1] ? [m[1].trim()] : ['a', 'b'], lo = Math.max(...ks.map((k) => winOf(k)[0])), hi = Math.min(...ks.map((k) => winOf(k)[1])); let v = +m[3];
  if (m[2] === 'swing') v = Math.max(10, Math.min(v, hi)); else if (m[2] === 'sweep') v = Math.abs(v) < 10 ? v : Math.max(lo, Math.min(v, hi)); else v = Math.max(lo, Math.min(v, hi));
  if (TR === 'bridge') v = Math.round(v);   // the wall bridge takes whole degrees; GimLink takes fractions
  return `${m[1] || ''}${m[2]} ${+v.toFixed(3)}`;
}
export function send(c0) {
  if (!LIVE.on || !(LIVE.armed || /^([ab] )?pause$/.test(c0))) return false;   // stopping is never locked
  const c = inWindow(c0);
  LIVE.sent.push({ at: Date.now(), c: c === c0 ? c : `${c}  (asked ${c0}: held to the window)` }); LIVE.sent.splice(0, LIVE.sent.length - 12);
  if (TR === 'gimlink') return glSend(c);
  fetch(`${BRIDGE}/cmd?c=${encodeURIComponent(c)}`, { mode: 'no-cors', cache: 'no-store' }).catch(() => {});
  setTimeout(poll, 250);
  return true;
}
// a movement run: steps [{a, b, speed, dwell}] (a drum left out stays where it is), each sent when the one before has arrived and rested.
// It lives here, not in a view, so it keeps going whichever view is on screen; it ends on its own when the link, the arm or a drum is lost.
export const RUN = { on: false, name: '', steps: [], i: 0, phase: '', t0: 0, limit: 0, loops: 1, lap: 0, msg: '', tol: 1.5 };
// a drum that tripped, on either link: the wall bridge says TRIP; GimLink's core reports its guards as flags, and a guard releases the
// drum (trilha review, Oct 29: a run that kept sending after a core trip re-engaged a stalled motor). Under GimLink a run also stops
// when one of its drums is released or settling (released by the core, by the release button, or by the guardian).
const TRIPW = /TRIP|STALLED|OVERSPEED|TOO_WARM|RESET|ZERO_LOST|SILENT/;
let goAt = 0;   // when the last run or timeline started: the first state frames may still show the drums released, before the core engages them
const tripped = (s, ks) => ks.some((k) => TRIPW.test(s[k].word) || (TR === 'gimlink' && Date.now() - goAt > 1500 && /^(RELEASED|SETTLING|OFFLINE)/.test(s[k].word)));
const r = Math.round, dist = (st) => { const s = LIVE.last && LIVE.last.status; return s ? Math.max(0, ...['a', 'b'].filter((k) => st[k] != null).map((k) => Math.abs(st[k] - s[k].deg))) : 0; };
function enter(i) {
  const st = RUN.steps[i], ks = ['a', 'b'].filter((k) => st[k] != null), sp = st.speed != null ? st.speed : (LIVE.last.status.a.speed || 10);
  const cur = LIVE.runs[LIVE.runs.length - 1]; if (cur && !cur.t1) cur.marks.push({ t: Date.now(), i });
  RUN.i = i; RUN.phase = 'moving'; RUN.t0 = Date.now(); RUN.limit = dist(st) / Math.max(1, sp) * 1.5 + 4;
  if (st.speed != null) send(`${ks.length === 2 ? '' : ks[0] + ' '}speed ${r(st.speed)}`);
  ks.forEach((k) => send(`${k} goto ${r(st[k])}`));
  RUN.msg = `step ${i + 1} of ${RUN.steps.length}${RUN.loops !== 1 ? ` · lap ${RUN.lap + 1}${RUN.loops ? ' of ' + RUN.loops : ''}` : ''} · moving`;
}
export function stopRun(msg, pause) { if (RUN.on && pause) send('pause'); const cur = LIVE.runs[LIVE.runs.length - 1]; if (RUN.on && cur && !cur.t1) { cur.t1 = Date.now(); cur.end = msg; } RUN.on = false; RUN.msg = msg || ''; tick(); }
export function stopAll() { kfStop('stopped', false); stopRun('stopped', false); send('pause'); }
export function play(steps, loops = 1, name = '') {
  if (!LIVE.armed || !steps.length || !LIVE.last || !LIVE.last.status) return false;
  if (settling()) { RUN.msg = 'the core is settling: wait for it to end'; tick(); return false; }
  steps = steps.map((st) => ({ ...st, a: st.a == null ? null : clampDeg('a', st.a), b: st.b == null ? null : clampDeg('b', st.b) }));
  LIVE.runs.push({ name: name || 'run', t0: Date.now(), t1: null, marks: [], steps, loops }); LIVE.runs.splice(0, LIVE.runs.length - 30);
  Object.assign(RUN, { on: true, name, steps, loops, lap: 0 }); goAt = Date.now(); enter(0); tick(); return true;
}
function advance() {
  if (!RUN.on) return;
  const s = LIVE.last && LIVE.last.status;
  if (!LIVE.armed || !LIVE.ok || !LIVE.last.online || !s) return stopRun('stopped: the link or the arm was lost', false);
  const st = RUN.steps[RUN.i], ks = ['a', 'b'].filter((k) => st[k] != null);
  if (TR === 'gimlink' && (!GL.zero.a || !GL.zero.b)) return stopRun('stopped: zero lost, settle first', false);
  if (tripped(s, ks)) return stopRun('stopped: a drum tripped or was released', true);
  if (RUN.phase === 'moving') {
    if (ks.every((k) => Math.abs(s[k].deg - st[k]) <= RUN.tol)) { RUN.phase = 'dwell'; RUN.t0 = Date.now(); RUN.msg = `step ${RUN.i + 1} of ${RUN.steps.length} · resting`; }
    else if ((Date.now() - RUN.t0) / 1000 > RUN.limit) return stopRun(`stopped: ${ks.map((k) => k.toUpperCase()).join(' ')} did not reach step ${RUN.i + 1} in ${Math.round(RUN.limit)} s`, true);
  }
  if (RUN.phase === 'dwell' && (Date.now() - RUN.t0) / 1000 >= (st.dwell || 0)) {
    if (RUN.i + 1 < RUN.steps.length) enter(RUN.i + 1);
    else { RUN.lap++; if (!RUN.loops || RUN.lap < RUN.loops) enter(0); else stopRun('done', false); }
  }
}
// keyframes: a timeline {dur, loop, keys: {a: [{t, v, ease}], b: […]}} played on the drums. GimLink: the curve itself goes out as `path` points (glPath). Wall bridge: every 200 ms the pose
// a quarter-second ahead is sent as a goto with the speed the slope needs (a ceiling you set); it takes whole degrees only, so that path steps by 1 °.
// ease is the segment arriving at the key: linear · in (slow start) · out (slow end) · inout.
const kv = (k, keys, t) => clampDeg(k, sample(keys, t));   // the key curve, held to the window
export const KF = { on: false, phase: '', tl: null, rate: 1, rateMsg: '', base: 0, t0: 0, head: 0, msg: '', ceiling: 60, sent: {}, spd: {}, run: null, seekT: 0 };
let kfStopTimer = () => {};
function metronome(fn, ms) {   // a worker's timer: a hidden tab throttles the page's own timers but not this one's messages
  try { const u = URL.createObjectURL(new Blob([`setInterval(()=>postMessage(0),${ms})`], { type: 'text/javascript' })), w = new Worker(u); w.onmessage = fn; return () => { w.terminate(); URL.revokeObjectURL(u); }; }
  catch { const id = setInterval(fn, ms); return () => clearInterval(id); }
}
export function kfStop(msg, pause) {
  const was = KF.on; KF.on = false; kfStopTimer(); KF.msg = msg || '';
  if (was && pause) { send('pause'); for (const ms of [200, 700]) setTimeout(() => { if (!KF.on && !RUN.on) send('pause'); }, ms); }   // a hold is idempotent: said again in case one datagram is lost (Wi-Fi), unless something new has started
  const cur = LIVE.runs[LIVE.runs.length - 1]; if (was && KF.run && cur && !cur.t1) { cur.t1 = Date.now(); cur.end = msg; }
  tick();
}
// playback rate: a timeline authored once plays ×rate. Timeline time runs rate times faster than the clock, so the positions are the same
// curve read faster, and every velocity the motors are told (feed-forward, the wall bridge's speed) is the curve's slope × rate.
export function kfPeak(tl) {   // the steepest the curve is, °/s of timeline, over both lanes
  let p = 0; for (const k of ['a', 'b']) { const keys = tl.keys[k]; if (!keys.length) continue; for (let t = 0.02; t < tl.dur; t += 0.05) p = Math.max(p, Math.abs(kv(k, keys, t + 0.02) - kv(k, keys, t - 0.02)) / 0.04); }
  return p;
}
export function kfMaxRate(tl, ceiling = 60) {   // the fastest ×rate the drums can be told to follow: the steepest slope × rate stays under the speed ceiling and the board's own limit
  const pk = kfPeak(tl), lim = Math.min(ceiling, TR === 'gimlink' ? (ENV.speed || 60) : 360); return pk > 0 ? lim / pk : Infinity;
}
export function kfPlay(tl, from = 0, ceiling = 60, rate = 1) {
  const s = LIVE.last && LIVE.last.status; if (!LIVE.armed || !s || KF.on || RUN.on) return false;
  if (settling()) { KF.msg = 'the core is settling: wait for it to end'; tick(); return false; }
  if (TR === 'gimlink' && (!GL.zero.a || !GL.zero.b)) { KF.msg = 'zero lost: settle first'; tick(); return false; }
  if (TR === 'gimlink' && !GL.offAt) { KF.msg = 'waiting for the clock sync with the core (a second)'; tick(); return false; }   // path times are core time
  rate = Math.max(0.01, Math.min(20, +rate || 1)); const mx = kfMaxRate(tl, ceiling), capped = rate > mx; if (capped) rate = Math.max(0.01, Math.floor(mx * 100) / 100);   // asked faster than the motors can follow: held to the fastest that works, said out loud
  goAt = Date.now();
  Object.assign(KF, { rate, rateMsg: capped ? `held to ×${rate}: faster would need more than ${Math.min(ceiling, TR === 'gimlink' ? ENV.speed || 60 : 360)} °/s` : '', on: true, phase: 'seek', tl, base: from, head: from, ceiling, sent: {}, spd: {}, run: null, seekT: Date.now(), msg: 'going to the first pose' });
  for (const k of ['a', 'b']) if (tl.keys[k].length) { send(`${k} speed ${r(Math.min(ceiling, 30))}`); send(`${k} goto ${r(kv(k, tl.keys[k], from))}`); }
  kfStopTimer(); kfStopTimer = TR === 'gimlink' ? metronome(kfTick, 100) : (() => { const id = setInterval(kfTick, 200); return () => clearInterval(id); })(); tick(); return true;
}
function kfTick() {
  if (!KF.on) return kfStopTimer();
  const s = LIVE.last && LIVE.last.status, tl = KF.tl;
  if (!LIVE.armed || !LIVE.ok || !LIVE.last.online || !s) return kfStop('stopped: the link or the arm was lost', false);
  const ks = ['a', 'b'].filter((k) => tl.keys[k].length);
  if (TR === 'gimlink' && (!GL.zero.a || !GL.zero.b)) return kfStop('stopped: zero lost, settle first', false);
  if (TR === 'gimlink' && !GL.offAt) return kfStop('stopped: the clock sync with the core was lost', true);
  if (tripped(s, ks)) return kfStop('stopped: a drum tripped or was released', true);
  if (KF.phase === 'seek') {
    if (ks.every((k) => Math.abs(s[k].deg - kv(k, tl.keys[k], KF.base)) <= 2)) {
      KF.phase = 'play'; KF.t0 = Date.now(); KF.run = { t0: Date.now(), base: KF.base, rate: KF.rate }; KF.msg = 'playing' + (KF.rate !== 1 ? ` ×${KF.rate}` : '') + (KF.rateMsg ? ` · ${KF.rateMsg}` : '');
      const marks = tl.keys.a.concat(tl.keys.b).filter((q) => q.t >= KF.base).map((q, i) => ({ t: KF.t0 + (q.t - KF.base) * 1000 / KF.rate, i }));
      LIVE.runs.push({ name: tl.name || 'timeline', t0: KF.t0, t1: null, marks, steps: [], loops: 1 }); LIVE.runs.splice(0, LIVE.runs.length - 30);
    } else if (Date.now() - KF.seekT > 15000) return kfStop('stopped: the drums did not reach the first pose', true);
    return;
  }
  let t = KF.base + KF.rate * (Date.now() - KF.t0) / 1000;
  if (t >= tl.dur) { if (tl.loop) { KF.base = 0; KF.t0 = Date.now(); KF.run = { t0: Date.now(), base: 0, rate: KF.rate }; t = 0; } else { for (const k of ks) send(`${k} goto ${r(kv(k, tl.keys[k], tl.dur))}`); KF.head = tl.dur; return kfStop('done', false); } }
  KF.head = t; let hot = false;
  if (TR === 'gimlink') hot = glPath(ks);   // the curve itself, 0.1 to 0.9 s ahead in core time, refilled every 100 ms
  else for (const k of ks) {
    const keys = tl.keys[k], slope = KF.rate * Math.abs(kv(k, keys, t + 0.5) - kv(k, keys, t)) / 0.5, need = Math.ceil(slope * 1.3) + 3, spd = Math.max(1, Math.min(KF.ceiling, need));
    if (need > KF.ceiling) hot = true;
    if (KF.spd[k] == null || Math.abs(spd - KF.spd[k]) >= 3) { KF.spd[k] = spd; send(`${k} speed ${spd}`); }
    const g = r(kv(k, keys, t + 0.25 * KF.rate)); if (g !== KF.sent[k]) { KF.sent[k] = g; send(`${k} goto ${g}`); }
  }
  KF.msg = (hot ? 'playing · too fast for the speed ceiling: the drums will lag' : 'playing') + (KF.rate !== 1 ? ` ×${KF.rate}` : '') + (KF.rateMsg ? ` · ${KF.rateMsg}` : '');
  tick();
}
export function arm(on) {
  if (TR === 'gimlink') {   // arm = take the motors (the piece pauses); lock = only the local gate (the core keeps the owner and holds), handing back is its own action
    if (!on) { LIVE.armed = false; if (RUN.on) stopRun('stopped: locked', true); if (KF.on) kfStop('stopped: locked', true); tick(); return false; }
    if (!GL.ok || !LIVE.on) return false;
    if (GL.mine) { LIVE.armed = true; tick(); return true; }
    if (GL.taking) return false; GL.taking = true; setTimeout(() => { GL.taking = false; }, 5000);   // a lost ack must not lock take forever (the callback never fires)
    glCmd({ op: 'take', client: GL.name }, (a) => { GL.taking = false; if (a.ok) { GL.mine = true; GL.ownerWhy = ''; GL.tookAt = Date.now(); LIVE.armed = true; glLog('took the motors'); let c = NaN; try { c = +localStorage.getItem('capitu.cap'); } catch (e) {} if (c >= 50 && c <= 800) { glSend(`cap ${c}`); glLog(`current cap ${c} mA sent again (the last one set here)`); } } tick(); });
    return false;
  }
  LIVE.armed = !!on && LIVE.on && LIVE.ok && !!(LIVE.last && LIVE.last.online); if (!LIVE.armed && RUN.on) stopRun('stopped: locked', true); if (!LIVE.armed && KF.on) kfStop('stopped: locked', true); tick(); return LIVE.armed;
}
export function setGains(g, cb) {   // the hold: stiffness kp, damping kd, integral ki, to both drums in one `gains` each; the core clamps to its envelope and the ack says what it applied
  if (TR !== 'gimlink' || !LIVE.armed) return false;
  for (const k of ['a', 'b']) glCmd({ op: 'gains', id: ID[k], kp: g.kp, kd: g.kd, ki: g.ki }, (f) => { if (cb) cb(k, f); if (f.ok && f.applied) glLog(`${k.toUpperCase()} hold: kp ${f.applied.kp} · kd ${f.applied.kd} · ki ${f.applied.ki}`); });
  return true;
}
export function handBack() {   // `give`: the piece takes over again, from where the drums are (it may move them)
  if (TR !== 'gimlink' || !GL.mine) return; arm(false); glCmd({ op: 'give' }, (a) => { if (a.ok) { GL.mine = false; glLog('handed back to the piece'); } tick(); });
}
// the core's state word says SETTLING per motor 20-50 times a second: the page's own flag only bridges the first 3 s (a lost ack and lost events must not block the jog until a reload, trilha r7)
export const settling = () => TR === 'gimlink' && ((LIVE.last && LIVE.last.status && /SETTLING/.test(LIVE.last.status.a.word + ' ' + LIVE.last.status.b.word)) || ((GL.settle === 'releasing' || GL.settle === 'waiting') && Date.now() - (GL.settleAt || 0) < 3000));
export function settle() {   // the core's single settle: release, wait still, zero at the rest pose, hold
  if (TR !== 'gimlink' || !LIVE.armed) return; if (RUN.on) stopRun('stopped: settling', false); if (KF.on) kfStop('stopped: settling', false); GL.settle = 'releasing'; GL.settleAt = Date.now(); glCmd({ op: 'settle', id: 'all' }, (a) => { if (!a.ok) GL.settle = ''; tick(); }); tick();
}

// LIVE's status for the colour of its word in the bar: [state, why] (the hue code: busy · ok · warn · bad; '' = plain)
export function liveStatus() {
  if (!LIVE.on) return ['', ''];
  if (!LIVE.linked) return ['', 'unlinked from the mechanism'];
  const w = LIVE.last && LIVE.last.status ? LIVE.last.status.a.word + ' ' + LIVE.last.status.b.word : '';
  if (!LIVE.ok) return TR === 'gimlink' && GL.ws && !GL.ok ? ['busy', 'connecting to GimLink'] : ['warn', TR === 'gimlink' ? `${GL.err || 'no GimLink at ' + GL.where}: start the bridge: ${GL.start}` : location.protocol === 'https:' ? 'the wall bridge speaks http only: open capitu over http' : 'no bridge at :8824: python3 artworks/sunrise-sunset/tools/control/server.py gim'];
  if (LIVE.last && !LIVE.last.online) return ['warn', 'the mechanism is not answering'];
  if (TR === 'gimlink' && (!GL.zero.a || !GL.zero.b)) return ['bad', 'zero lost: settle first'];
  if (TR === 'gimlink' && GL.orphaned && !GL.mine) return ['warn', `orphaned: ${GL.ownerWhy || 'the owner was lost'} (take again to continue)`];
  if (TRIPW.test(w)) return ['bad', 'a drum tripped or is flagged: ' + w + ' (settle to clear)'];
  return ['ok', `connected${TR === 'gimlink' ? ' via ' + (GL.via || '?') : ''}${LIVE.armed ? ' · armed' : ''}`];
}

export function setMode(on, onTick) {
  if (LIVE.on && !on) stopAll();   // leaving LIVE stops: the motion halts and the drums hold before the page lets go (Edson, 2026-10-29 03:31)
  LIVE.on = on; LIVE.armed = false; { const c = LIVE.runs[LIVE.runs.length - 1]; if (RUN.on && c && !c.t1) { c.t1 = Date.now(); c.end = 'mode switched'; } } RUN.on = false; RUN.msg = ''; kfStop('', false); if (onTick) tick = onTick;
  document.querySelectorAll('#mode button').forEach((b) => b.classList.toggle('on', (b.dataset.m === 'live') === on));
  startTransport(on);
}
function startTransport(on) {
  clearInterval(timer); glClose(); LIVE.last = null; LIVE.ok = false;
  if (!on || !LIVE.linked) { return tick(); }
  if (TR === 'bridge') { poll(); timer = setInterval(poll, 250); } else glConnect();
}
export function setLink(on) {   // drop the link to the hardware (or take it up again): the page stops reading and cannot command; LIVE and its views stay
  if (on === LIVE.linked) return;
  if (!on) { if (LIVE.armed || GL.mine) send('pause'); if (RUN.on) stopRun('stopped: unlinked', true); if (KF.on) kfStop('stopped: unlinked', true); }   // hold first; then the core sees the owner go and holds (it never hands back to the piece by itself)
  LIVE.linked = on; LIVE.armed = false; if (LIVE.on) startTransport(true); tick();
}

// ---------------------------------------------------------------- GimLink (trilha, core-gim/GIMLINK.md v0.4): the core's own link, through gimlink_bridge.py on the Mac (USB or Wi-Fi, the page never knows)
// The page speaks the bridge's payout degrees everywhere; core degrees are payout × SG, so B changes sign here and only here.
export const TR = new URLSearchParams(location.search).get('tr') === 'bridge' ? 'bridge' : 'gimlink';   // the wall bridge is retired from the UI (Edson, 2026-10-29): GimLink always, unless a test opens the page with ?tr=bridge
export const GL = { ws: null, ok: false, via: '', fw: '', owner: null, mine: false, name: 'capitu-' + Math.random().toString(36).slice(2, 6), zero: { a: true, b: true }, motors: [], off: 0, rtt: 1e9, offAt: 0, dps: { a: 10, b: 10 }, seq: 0, log: [], settle: '', stopped: false, err: '', env: null, pend: new Map(), where: location.protocol === 'https:' ? ':8887 (wss)' : ':8886', start: '~/.venvs/gimlink/bin/python artworks/sunrise-sunset/band-bench/core-gim/bench/gimlink_bridge.py' };   // start: how the bridge is started by hand (from 0000 AI) until Oraculo runs it
const HTTPS = location.protocol === 'https:', GLURL = HTTPS ? `wss://${location.hostname}:8887/gimlink` : `ws://${location.hostname}:8886/gimlink`,   // an https page needs wss (the bridge serves it on :8887 with the studio certificate, same cert as every tool); http pages keep ws on :8886
   ID = { a: 1, b: 2 }, KOF = { 1: 'a', 2: 'b' }, SG = { a: 1, b: -1 };
let glLastN = null;   // GimLink v0.5: over UDP an event can arrive twice, back to back, with the same `n` (the bridge already drops repeats, this is the page's own belt).
// Only the last n is kept: the board's counter restarts at 1 after a reboot, and a set of seen numbers swallowed the fresh events (trilha r3)
let glPingStop = () => {}, glRetry = 0, glSeen = 0, glHist = 0, glCoreT = 0;
function glClockReset(why) { GL.offAt = 0; GL.rtt = 1e9; GL.off = 0; if (why) glLog('clock sync restarted: ' + why); }
const glLog = (l) => { GL.log.push(`${new Date().toTimeString().slice(0, 8)} ${l}`); GL.log.splice(0, GL.log.length - 40); };
function glClose() { glPingStop(); clearTimeout(glRetry); glClockReset(); const w = GL.ws; GL.ws = null; GL.ok = false; GL.mine = false; GL.taking = false; GL.orphaned = false; GL.settle = ''; GL.zero = { a: true, b: true } /* nothing of the last session is believed by the next */; if (w) { w.onclose = w.onmessage = w.onerror = null; try { w.close(); } catch {} } }
function glConnect() {
  if (!LIVE.on || TR !== 'gimlink') return;
  let w; try { w = new WebSocket(GLURL); } catch (e) { GL.err = String(e); return; }
  GL.ws = w; GL.err = '';
  // the ping is also the owner's keepalive (the core drops a silent owner after 2 s): it runs on a worker's timer, which a hidden tab does not throttle to once a minute (trilha review)
  w.onopen = () => { glClockReset(); glLastN = null; glCoreT = 0; glSeen = Date.now(); w.send(JSON.stringify({ op: 'hello', client: GL.name, v: 1 })); glPingStop = metronome(() => { try { w.send(JSON.stringify({ op: 'ping', t_page: Date.now() })); } catch {} glWatch(); }, 1000); };
  w.onmessage = (e) => { try { glOn(JSON.parse(e.data)); } catch (x) { glLog('bad frame: ' + x); } };
  w.onclose = () => { glPingStop(); GL.ok = false; GL.mine = false; GL.taking = false; LIVE.ok = false; LIVE.armed = false; GL.ws = null; if (RUN.on) stopRun('stopped: the link was lost', false); if (KF.on) kfStop('stopped: the link was lost', false); tick(); if (LIVE.on && TR === 'gimlink') glRetry = setTimeout(glConnect, 2000); };
  w.onerror = () => { GL.err = 'cannot reach ' + GLURL; };
}
function glWatch() {   // frames stopped while the socket is open: the page must not keep believing the numbers, nor the motors
  if (!GL.ok && GL.ws && Date.now() - glSeen > 6000) { try { GL.ws.close(); } catch {} return; }   // no welcome after 6 s: close it, onclose retries
  if (GL.ok && LIVE.ok && Date.now() - glSeen > 2500) { LIVE.ok = false; LIVE.armed = false; glLog('no frames from the core for 2.5 s'); if (RUN.on) stopRun('stopped: no frames from the core', false); if (KF.on) kfStop('stopped: no frames from the core', false); tick(); }
}
function glRaw(o, noAck) { const w = GL.ws; if (!w || w.readyState !== 1) return 0; if (!noAck) o.seq = ++GL.seq; w.send(JSON.stringify(o)); return o.seq || -1; }
function glCmd(o, cb) { const q = glRaw(o); if (q && cb) { GL.pend.set(q, cb); setTimeout(() => GL.pend.delete(q), 5000); } return q; }
function glOn(f) {
  if (f.op === 'event' && f.n != null) { if (f.n === glLastN) return; glLastN = f.n; }
  switch (f.op) {
    case 'welcome': {
      GL.ok = true; GL.via = f.via || ''; GL.fw = f.fw || ''; GL.owner = f.owner; GL.env = f.envelope || null; GL.motors = f.motors || [];
      for (const m of f.motors || []) GL.zero[KOF[m.id]] = m.zero_ok !== false;
      for (const m of (f.envelope && f.envelope.motors) || []) { const k = KOF[m.id], w = m.window_deg; if (!k || !w) continue; ENV[k] = SG[k] > 0 ? [w[0], w[1]] : [-w[1], -w[0]]; ENV.speed = Math.min(ENV.speed || 360, m.speed_dps || 360); }
      if (WIN.auto && ENV.a && ENV.b) { WIN.a = ENV.a.slice(); WIN.b = ENV.b.slice(); winSave(); }   // the range follows the board's window until it is set by hand
      GL.capSent = null; glLog(`welcome · ${GL.fw} · via ${GL.via || '?'}`); break; }
    case 'pong': { if (f.t < glCoreT - 1000) { glClockReset('the core clock went backwards (a reboot)'); glLastN = null; } glCoreT = f.t; const now = Date.now(), rtt = now - f.t_page; if (f.t_page > 0 && rtt >= 0 && (rtt < GL.rtt || now - GL.offAt > 20000)) { GL.rtt = rtt; GL.off = f.t + rtt / 2 - now; GL.offAt = now; } break; }
    case 'ack': { const cb = GL.pend.get(f.seq); if (cb) { GL.pend.delete(f.seq); cb(f); } if (!f.ok) glLog(`refused: ${f.why}`); break; }
    case 'clamped': glLog(`clamped ${KOF[f.id]} ${f.limit}: asked ${f.asked} got ${f.got}`); break;
    case 'event':
      if (f.kind === 'owner') { glLog(`owner ${f.who == null ? 'none' : f.who}${f.why ? ' · ' + f.why : ''}`); GL.ownerWhy = f.why || ''; if (GL.mine && f.who !== GL.name) { GL.mine = false; LIVE.armed = false; } }
      else if (f.kind === 'settle') { if (f.phase === 'zeroed') GL.guard = null; GL.settle = f.phase === 'zeroed' ? '' : f.phase; GL.settleAt = Date.now(); glLog(`settle ${KOF[f.id] || ''} ${f.phase}`); }
      else if (f.kind === 'arrived') glLog(`arrived ${KOF[f.id]} · err ${f.err_deg}°`);
      else if (f.kind === 'zero_lost') { GL.zero[KOF[f.id]] = false; glLog(`zero lost ${KOF[f.id] || ''}`); }
      else { if (f.kind === 'guard') GL.guard = { at: Date.now(), who: KOF[f.id] || '', msg: f.msg || '' }; glLog(`${f.kind}${f.msg ? ' · ' + f.msg : ''}${f.phase ? ' · ' + f.phase : ''}`); }
      break;
    case 'state': {
      if (f.t < glCoreT - 1000) { glClockReset('the core clock went backwards (a reboot)'); glLastN = null; glCoreT = f.t; } else glCoreT = Math.max(glCoreT, f.t || 0);   // after a reboot follow the new clock (it re-reset on every frame until a pong)
      if (GL.settle === 'failed' && Date.now() - (GL.settleAt || 0) > 20000) GL.settle = '';   // a failed settle is said for 20 s, not forever
      GL.owner = f.owner; GL.stopped = !!f.stopped; GL.orphaned = !!f.orphaned;   // orphaned: the owner was lost, the drums hold, the piece stays paused until a take, a give or a piece command
      if (f.owner === GL.name) GL.mine = true; else if (Date.now() - (GL.tookAt || 0) > 1000) { GL.mine = false; if (LIVE.armed) LIVE.armed = false; }   // the core echoes the client string of the take; a second of grace after our own take
      const mo = {}; for (const m of f.m || []) mo[KOF[m.id]] = m;
      for (const k of ['a', 'b']) if (mo[k]) GL.zero[k] = mo[k].zero_ok !== false;
      const conv = (k) => { const m = mo[k]; if (!m) return null; const g = SG[k]; return { deg: g * m.deg, to: g * m.tgt, ma: g * m.mA, c: -1, swing: null, word: String(m.state || '').toUpperCase() + ((m.flags || []).filter(Boolean).length ? ' ' + m.flags.filter(Boolean).join(' ') : ''), speed: GL.dps[k], cap: null, hold: null, irms: m.irms_mA, dps: g * m.dps, path_ms: m.path_ms }; };
      const a = conv('a'), b = conv('b'); if (!a || !b) break;
      LIVE.ok = true; glSeen = Date.now();
      LIVE.last = { online: true, ago: 0, ip: `GimLink via ${GL.via || '?'}`, word: GL.stopped ? 'STOPPED' : a.word === b.word ? a.word : `A ${a.word} · B ${b.word}`, lines: GL.log.slice(-14), status: { fw: 'gimlink', v: f.vmot || 0, a, b } };
      const n = Date.now(); if (n - glHist > 100) { glHist = n; ingest(); } break; }
  }
}
function glSend(c) {   // the page's command words, said to the core; what only the piece's program or the wall bridge can do is refused here, out loud
  const m = c.match(/^(a |b )?(\w+)(?: (-?\d+(?:\.\d+)?))?$/); if (!m) return false;
  const ks = m[1] ? [m[1].trim()] : ['a', 'b'], v = m[3] == null ? null : +m[3], cmd = m[2], sp = ENV.speed || 60;
  if (['speed', 'goto', 'cap'].includes(cmd) && !Number.isFinite(v)) { glLog(`${c}: needs a number`); return false; }
  if (cmd === 'speed') { ks.forEach((k) => { GL.dps[k] = Math.max(1, Math.min(sp, v)); }); return true; }
  if ((cmd === 'goto' || cmd === 'home') && settling()) { glLog(`${c}: settling, wait for the settle to end`); return false; }
  if (cmd === 'goto' || cmd === 'home') { ks.forEach((k) => glCmd({ op: 'goto', id: ID[k], deg: SG[k] * (cmd === 'home' ? 0 : v), dps: GL.dps[k] })); return true; }
  if (cmd === 'pause' || cmd === 'hold' || cmd === 'release') { glCmd({ op: cmd === 'release' ? 'release' : 'hold', id: ks.length === 2 ? 'all' : ID[ks[0]] }); return true; }
  if (cmd === 'cap') { ks.forEach((k) => glCmd({ op: 'gains', id: ID[k], imax_mA: v })); GL.capSent = v; if (ks.length === 2) try { localStorage.setItem('capitu.cap', String(v)); } catch (e) {} return true; }   // the core forgets gains on a reboot (and sits at the piece's 400 mA): the last cap pressed is re-sent when a take succeeds
  glLog(`${c}: not on GimLink (the piece's program, on the wall bridge)`); return false;
}
function glPath(ks) {   // the keyframe curve for the next 0.8 s, in core time, one point every 40 ms, position and feed-forward speed
  const now = Date.now(), sp = ENV.speed || 60; let hot = false;
  if (!GL.offAt || settling()) return false;   // never before the clock sync (page epoch ms are not core ms), never while the core settles
  for (const k of ks) {
    const keys = KF.tl.keys[k], pts = [];
    for (let tau = now + 100; tau <= now + 900; tau += 40) {
      let tp = KF.base + KF.rate * (tau - KF.t0) / 1000;
      if (KF.tl.loop && KF.tl.dur > 0) tp %= KF.tl.dur;   // a loop's look-ahead wraps to its start (it used to hold the last pose, then jump at full speed)
      const v = kv(k, keys, tp), dv = KF.rate * (kv(k, keys, tp + 0.02) - kv(k, keys, tp - 0.02)) / 0.04;   // slope per timeline second × rate = degrees per real second
      if (Math.abs(dv) > Math.min(KF.ceiling, sp)) hot = true;
      pts.push([Math.round(tau + GL.off), +(SG[k] * v).toFixed(3), +Math.max(-sp, Math.min(sp, SG[k] * dv)).toFixed(2)]);
    }
    glRaw({ op: 'path', id: ID[k], pts }, true);   // no seq: a path frame needs no ack (20 a second); a refusal shows as zero lost / owner / trip state
  }
  return hot;
}
