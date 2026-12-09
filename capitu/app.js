// app.js · capitu, the bench. One sim at a time: #/s/<id>. The page reads sim.json and the choreography through the server's /file door,
// hands them to the worker (which imports the engine through the same door), and draws the frames as they come. The phase word sets how
// loud the limits are (PLAN.md §1.1): idea = plain sentences, study = warn, build = the hue code with ✓ ✗ · not tested · waived.
// Under the timeline, three parts, each choosing its view from the words at its top (Edson 03:05). A view is a MODULE (Edson 03:34):
// the shell's own live in modules/ (about · readouts · plot · params · checks); a simulation adds its own through sim.json "modules".
// The shell owns the stage, the line, the timeline, the transport, the bar (versions, phase, what-if) and the paper; a module owns
// only the inside of its part, through the context the shell hands it (MODULES.md).
// Versions as cravado's (Edson 03:05): the version in the bar is the button; a what-if is kept into the version in hand, dropped, or forked
// into a new one; a tap on a version views it, "make current" promotes it.
// LIVE (LIVE.md) lives in live.js, live-window.js, live-keys.js and four modules; this file holds only what needs the shell: the sections «LIVE drives the sim from the keyframes» (the shell's timeline holds the keys,
// the stage solves the sim from them: kfApply / kfTick / paintKeys), «paintTimelines» (the row above the stage in LIVE), «STOP lives in the top bar» (liveTick: the LIVE word's colour, STOP, Esc) and
// «SIM / LIVE» (the mode buttons and the parts each mode shows). window.__live is a read-only handle for tests/live-*.cjs.
import { SHELL } from './modules/index.js';
import { setMode, setLink, liveStatus, settling, handBack, setGains, settle, TR, GL, ENV, winOf, LIVE, RUN, KF, KEYS, keysSave, newTimeline, renameTimeline, WIN, clampDeg, winSave, send, arm, play, stopAll, kfPlay, kfStop, kfMaxRate, sample } from './live.js';
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const api = (u, body) => fetch(u, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : { cache: 'no-store' }).then((r) => r.ok ? r.json() : null).catch(() => null);
const HOST = location.hostname;
const css = () => { const c = getComputedStyle(document.documentElement), v = (n) => c.getPropertyValue(n).trim(); return { bg: v('--bg'), fg: v('--fg'), quiet: v('--quiet'), faint: v('--faint'), rule: v('--rule'), ruleStrong: v('--rule-strong'), accent: v('--accent'), ok: v('--ok'), warn: v('--warn'), bad: v('--bad'), busy: v('--busy'), mono: v('--mono') }; };
const store = { get: (k, d) => { try { const v = localStorage.getItem('capitu.' + k); return v === null ? d : JSON.parse(v); } catch { return d; } }, set: (k, v) => { try { localStorage.setItem('capitu.' + k, JSON.stringify(v)); } catch {} } };
const fmt = (x, n = 0) => (x == null || Number.isNaN(x) ? '—' : (+x).toFixed(n));
const clone = (o) => JSON.parse(JSON.stringify(o));
const now = () => { const d = new Date(), z = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())} ${z(d.getHours())}:${z(d.getMinutes())}`; };   // local time, as the ledger's

// ---------------------------------------------------------------- state
let SIMS = [], MATS = {}, MODS = {};   // MODS: id → module, the shell's plus the sim's own
const S = { id: null, path: '', sim: null, C: null, P: {}, base: {}, viewing: null, phase: 'idea', n: 0, done: 0, frames: [], failed: 0, limitNm: 1, run: 0, state: 'empty', err: '' };
const T = { f: 0, playing: false, rate: 1, last: 0 };
// Runs (Edson 14:59, presets): every solve is a run, kept by its parameters, so a preset solved once comes back at once. Two workers: the
// bench's (what is on the stage now) and the presets' (solves the saved presets one by one in the background). S mirrors the run on show.
const worker = new Worker('worker.js'), bgWorker = new Worker('worker.js');
const RUNS = new Map(), RUNBY = new Map(); let RID = 0, ACTIVE = null;
const PH = { idea: 'a toy: sliders, play, draw over it · limits as information, nothing red',
             study: 'a bench: candidates compared · warn near a limit, nothing blocks',
             build: 'the proof before the real thing · the full hue code, what cravado will consult' };
let COLS = store.get('cols', ['about', 'readouts', 'params']);

// ---------------------------------------------------------------- the sim and its versions
const verOf = (v) => (S.sim.versions || []).find((x) => x.v === v);
const current = () => S.sim.current || (S.sim.versions && S.sim.versions.length ? S.sim.versions[S.sim.versions.length - 1].v : 'v1');
function paramsOf(v) {    // a version's parameters, else the file's top-level values (a sim written before versions carried params)
  const ver = verOf(v), top = Object.fromEntries(S.sim.params.map((p) => [p.id, clone(p.value)]));
  const P = ver && ver.params ? { ...top, ...clone(ver.params) } : top;
  P.material = (ver && ver.material) || (S.sim.material && S.sim.material.family) || 'bronze';
  return P;
}
async function loadModules(sim) {   // the shell's, then the sim's own (<sim folder>/modules/<id>.js, through the /file door)
  MODS = Object.fromEntries(SHELL.map((m) => [m.id, m]));
  for (const id of sim.modules || []) {
    try { const m = (await import(`/file/${S.path}/modules/${id}.js`)).default; if (m && m.id && m.paint) MODS[m.id] = m; else console.warn('module without id/paint', id); }
    catch (e) { console.warn('module failed', id, e); }
  }
  COLS = COLS.map((v) => (MODS[v] ? v : SHELL[0].id));
}
async function openSim(id) {
  const row = SIMS.find((s) => s.id === id); if (!row) return home();
  if (S.id !== id) {
    forgetRuns();
    S.KC = null; S.MV = null; S.C0 = null; KFSIG = '';   // another sim: the keyframe choreography of the one before is not this one's (leaving LIVE would restore the wrong path)
    S.id = id; S.path = row.path; S.sim = null; S.C = null; S.frames = []; S.done = 0; S.n = 0; S.state = 'loading'; S.err = '';
    const sim = await api(`/file/${row.path}/sim.json`); if (!sim) { S.state = 'error'; S.err = 'sim.json not found'; paint(); return; }
    S.sim = sim; S.phase = sim.phase || 'idea';
    S.viewing = current(); S.base = paramsOf(S.viewing); S.P = clone(S.base);
    await loadModules(sim);
    // every choreography the sim names (inputs `choreography`, `choreography-…`); a choice param `choreography` picks one per run, so a preset
    // can carry its own path (sunrise/sunset 17:37: v4.20's night and a provisional day beside orbit 2)
    S.CH = {};
    for (const i of (sim.inputs || []).filter((x) => /^choreography/.test(x.id))) S.CH[i.id] = await api(`/file/${i.path}`);
    S.C = S.CH.choreography || Object.values(S.CH)[0] || null;
    if (!S.C) { S.state = 'error'; S.err = 'choreography not found'; paint(); return; }
    T.f = 0; T.playing = true; paintTransport();
    solve(); nextBg();
  }
  paint();
}
// ---------------------------------------------------------------- runs: a solve, kept by its parameters
const keyOf = (P) => JSON.stringify(P);
const choreoOf = (P) => S.KC || (S.CH && S.CH[P.choreography]) || S.C;   // S.KC: the keyframes' choreography, while LIVE drives the sim from the keys
const runKey = (P) => keyOf(P) + (S.KC ? '#' + S.KCSIG : '');
function solve() {        // what is on the bench now: a kept run if one has these parameters, else a new one (every run walks from rest)
  const r = RUNS.get(runKey(S.P)) || startRun(worker, S.P);
  show(r);
}
function startRun(w, P) {
  if (w.run && w.run.state === 'solving') { RUNS.delete(w.run.key); RUNBY.delete(w.run.id); }   // a run cut short is not kept
  const sim = S.sim, r = { id: ++RID, key: runKey(P), C: choreoOf(P), w, frames: [], done: 0, n: 0, failed: 0, snaps: 0, peak: 0, state: 'solving', ready: false, limitNm: 1, err: '', used: Date.now() };
  RUNS.set(r.key, r); RUNBY.set(r.id, r); w.run = r;
  w.postMessage({ type: 'run', run: r.id, engine: { module: `${location.origin}/file/${sim.engine.module}`, adapter: `${location.origin}/${sim.engine.adapter}`, global: sim.engine.global }, P: { ...P, _mat: MATS[P.material] || null }, C: r.C });
  trimRuns();
  return r;
}
function show(r) {        // the stage shows this run; the playhead keeps its second (the choreography is the same)
  ACTIVE = r; r.used = Date.now();
  if (r.C && r.C !== S.C) { S.C = r.C; T.f = Math.min(T.f, r.C.rows.length - 1); }   // a preset with its own path: the stage takes its choreography
  sync();
  line(r.state === 'solving' ? 'busy' : r.state === 'error' || r.failed ? 'bad' : 'ok'); if (r.state === 'solving' && r.n) line('fill', r.done / r.n);
  repaint(); paintPresets();
}
function sync() { const r = ACTIVE; Object.assign(S, { run: r.id, frames: r.frames, done: r.done, n: r.n, failed: r.failed, state: r.state, ready: r.ready, limitNm: r.limitNm, err: r.err }); }
function trimRuns() {     // keep the presets' runs and the last few others (a five-strip run is ~20 MB of points)
  const keep = new Set(presetList().map((p) => keyOf(presetP(p))));
  const others = [...RUNS.values()].filter((r) => r !== ACTIVE && r.state !== 'solving' && !keep.has(r.key)).sort((a, b) => a.used - b.used);
  while (others.length > 4) { const r = others.shift(); RUNS.delete(r.key); RUNBY.delete(r.id); }
}
function forgetRuns() { RUNS.clear(); RUNBY.clear(); ACTIVE = null; worker.run = bgWorker.run = null; worker.postMessage({ type: 'stop' }); bgWorker.postMessage({ type: 'stop' }); }
function nextBg() {       // the presets' worker: the first saved preset with no run yet
  if (!S.sim || !S.C || S.KC || (bgWorker.run && bgWorker.run.state === 'solving')) return;
  const p = presetList().find((x) => !RUNS.has(keyOf(presetP(x))));
  if (p) { startRun(bgWorker, presetP(p)); paintPresets(); }
}
function onRun(e) {
  const m = e.data, r = RUNBY.get(m.run); if (!r || r.w.run !== r) return;
  if (m.type === 'ready') { r.n = m.n; r.limitNm = m.limitNm; r.ready = true; }
  if (m.type === 'frames') for (const F of m.frames) { r.frames[r.done++] = F; if (!F.ok) r.failed++; if (F.snap) r.snaps++; if (F.smax > r.peak) r.peak = F.smax; }
  if (m.type === 'done') r.state = 'ready';
  if (m.type === 'error') { r.state = 'error'; r.err = m.message; }
  if (r === ACTIVE) {
    sync();
    if (m.type === 'frames') { line(r.failed ? 'bad' : 'fill', r.done / r.n); if (r.done % 240 < m.frames.length) repaint(); }
    if (m.type === 'done') { line(r.failed ? 'bad' : 'ok'); repaint(); }
    if (m.type === 'error') { line('bad'); paint(); }
  }
  if (m.type === 'done' || m.type === 'error' || (m.type === 'frames' && r.done % 120 < m.frames.length)) paintPresets();
  if (m.type === 'done' || m.type === 'error') { nextBg(); trimRuns(); }
}
worker.onmessage = onRun; bgWorker.onmessage = onRun;

// ---------------------------------------------------------------- presets (Edson 14:00 · 14:41): play, save, play, save, toggle between them.
// One tap saves the bench; a preset is born with its number (never reused) and may carry an appendix name, added any time ("3 · longest
// that hides"). Naming is never a step. Presets live in sim.json `presets[]`; versions stay the record of decisions (keep · fork).
const presetList = () => (S.sim && S.sim.presets) || [];
const presetOf = (n) => presetList().find((p) => p.n === n);
const presetP = (p) => ({ ...clone(p.params), material: p.material });
const presetHue = (n) => `--pc:var(--p${(n - 1) % 8 + 1})`;   // the preset's colour, by its number (index.html --p1…--p8)
const activePreset = () => { const k = keyOf(S.P); const p = presetList().find((x) => keyOf(presetP(x)) === k); return p ? p.n : null; };
function diffOf(P, ref = paramsOf(current())) {   // what makes these parameters differ from the version in hand, in a few words
  const out = [], show = (v) => Array.isArray(v) ? v.join('/') : typeof v === 'boolean' ? (v ? 'yes' : 'no') : String(v);
  for (const k of Object.keys(P)) if (JSON.stringify(P[k]) !== JSON.stringify(ref[k])) out.push(`${k} ${show(P[k])}`);
  return out;
}
function resultOf(p) {    // the headline of a preset's run: its peak stress and whether it snaps; progress while it solves
  const r = RUNS.get(keyOf(presetP(p)));
  if (!r) return { text: 'waiting', state: 'wait' };
  if (r.state === 'error') return { text: 'failed', state: 'bad' };
  const pct = r.n ? Math.round(100 * r.done / r.n) : 0;
  if (!r.done) return { text: 'solving', state: 'solving', pct: 0 };
  const s = `${fmt(r.peak / 1e6)} MPa${r.snaps ? ' · snap' : ''}${r.failed ? ` · ${r.failed} unsolved` : ''}`;
  return r.state === 'ready' ? { text: s, state: 'ready' } : { text: `${pct}% · ${s}`, state: 'solving', pct };
}
async function savePreset(name = '') {
  const ps = S.sim.presets = S.sim.presets || [];
  const n = Math.max(S.sim.preset_next || 1, ...ps.map((p) => p.n + 1));
  ps.push({ n, name, at: now(), ...versionParams() }); S.sim.preset_next = n + 1;
  if (ACTIVE && ACTIVE.key === keyOf(S.P)) ACTIVE.used = Date.now();   // the run on the stage is this preset's: kept from now
  await writeSim(); paintPresets(); repaint('presets'); nextBg();
  return n;
}
function loadPreset(n) { const p = presetOf(n); if (!p) return; S.P = presetP(p); paintBar(); repaint('params', 'about'); solve(); }
async function namePreset(n, name) { const p = presetOf(n); if (!p) return; p.name = String(name || '').trim(); await writeSim(); paintPresets(); repaint('presets'); }
async function dropPreset(n) { S.sim.presets = presetList().filter((p) => p.n !== n); await writeSim(); paintPresets(); repaint('presets'); }
async function presetToVersion(n) { const p = presetOf(n); if (!p) return; S.P = presetP(p); await fork(`preset ${n}${p.name ? ' · ' + p.name : ''}`); solve(); }
async function versionToPreset(v) { const P = paramsOf(v), { material, ...rest } = P; const ps = S.sim.presets = S.sim.presets || [];
  const n = Math.max(S.sim.preset_next || 1, ...ps.map((p) => p.n + 1)); ps.push({ n, name: v, at: now(), params: clone(rest), material }); S.sim.preset_next = n + 1;
  await writeSim(); paintPresets(); repaint('presets'); nextBg(); }
const PRE = { hue: presetHue, list: presetList, of: presetOf, P: presetP, active: activePreset, diff: diffOf, result: resultOf, save: savePreset, load: loadPreset, name: namePreset, drop: dropPreset, toVersion: presetToVersion, fromVersion: versionToPreset };

// the row above the stage (ribbon-2d v3's compare.html): one button per preset; tap = switch; hold = peek while held; tap the one shown = name it
let peek = null;
// In LIVE the same row holds the keyframe timelines instead (Edson, 2026-10-29: "what we should have here are not presets anymore, but timelines"): one tile per
// timeline, tap = switch, tap the lit one = rename, + = a new one; keys 1–9 switch. Each timeline carries as many poses as keys.
const tlNames = () => Object.keys(KEYS.list);
function paintTimelines(force) {
  const nav = $('#presets'); nav.hidden = !S.sim; if (nav.hidden || (!force && nav.contains(document.activeElement) && document.activeElement.tagName === 'INPUT')) return;
  const names = tlNames();
  nav.innerHTML = names.map((nm, i) => ({ nm, n: i + 1 })).reverse().map(({ nm, n }) => { const t = KEYS.list[nm], on = nm === KEYS.cur, nk = t.keys.a.length + t.keys.b.length;
    return `<div class="pre ${on ? 'on' : ''}" role="button" tabindex="0" data-tl="${esc(nm)}" style="${presetHue(n)}" aria-pressed="${on}"><span class="nm"><b>${n}</b> · ${esc(nm)}</span>
      <span class="sub">${t.keys.a.length} A · ${t.keys.b.length} B keys</span><span class="res">${t.dur} s${t.loop ? ' · loop' : ''}${nk ? '' : ' · empty'}</span></div>`; }).join('') + `<div class="pre add" role="button" tabindex="0" title="a new timeline"><span class="nm">+ timeline</span></div>`;
  nav.querySelectorAll('.pre[data-tl]').forEach((b) => b.onclick = (e) => { if (e.target.tagName === 'INPUT') return; const nm = b.dataset.tl;
    if (nm !== KEYS.cur) return pickTimeline(nm);
    const nmEl = b.querySelector('.nm'); nmEl.innerHTML = `<input value="${esc(nm)}" maxlength="40">`; const inp = nmEl.querySelector('input'); inp.focus(); inp.select(); let done = false;
    const fin = (save) => { if (done) return; done = true; const v = inp.value.trim(); if (save && v && v !== nm) renameTimeline(nm, v); paintTimelines(true); repaint('livekeys'); };
    inp.onkeydown = (ev) => { ev.stopPropagation(); if (ev.key === 'Enter') fin(true); if (ev.key === 'Escape') fin(false); }; inp.onblur = () => fin(true); inp.onclick = (ev) => ev.stopPropagation(); });
  nav.querySelector('.pre.add').onclick = () => { newTimeline(); KEYS.head = 0; KEYS.sel = null; paintTimelines(); repaint('livekeys'); };
}
function pickTimeline(nm) { KEYS.cur = nm; KEYS.head = 0; KEYS.sel = null; T.f = 0; keysSave(); paintTimelines(); repaint('livekeys'); }
function paintPresets() {
  const nav = $('#presets'); if (!nav) return;
  if (LIVE.on) return paintTimelines();
  const ps = presetList(); nav.hidden = !S.sim || !ps.length;
  if (nav.hidden || nav.contains(document.activeElement) && document.activeElement.tagName === 'INPUT') return;
  const on = activePreset();
  // the newest on the left, the old ones pushed right (Edson 16:45)
  nav.innerHTML = ps.slice().reverse().map((p) => { const d = diffOf(presetP(p)), r = resultOf(p);
    return `<div class="pre ${p.n === on ? 'on' : ''} ${r.state}" role="button" tabindex="0" data-n="${p.n}" style="${presetHue(p.n)}" aria-pressed="${p.n === on}"${r.err ? ` title="${esc(r.err)}"` : ''}><span class="nm"><b>${p.n}</b>${p.name ? ` · ${esc(p.name)}` : d.length ? ` · ${esc(d.slice(0, 2).join(' · '))}` : ' · as the version'}</span>
      <span class="sub">${p.name ? esc(d.slice(0, 3).join(' · ')) || 'as the version' : d.length > 2 ? esc(d.slice(2, 4).join(' · ')) : ''}</span><span class="res">${esc(r.text)}</span>${r.state === 'solving' ? `<i class="bar" style="width:${r.pct}%"></i>` : ''}</div>`; }).join('');
  nav.querySelectorAll('.pre').forEach((b) => {
    const n = +b.dataset.n;
    b.onpointerdown = (e) => { if (e.target.tagName === 'INPUT') return; clearTimeout(press.timer); press.n = n; press.held = false;
      press.timer = setTimeout(() => { press.held = true; peek = { P: clone(S.P), n }; loadPreset(n); }, 380); };
    b.onclick = (e) => { if (e.target.tagName === 'INPUT') return; if (press.wasHeld) { press.wasHeld = false; return; } if (n === activePreset()) return renameInline(b, n); loadPreset(n); };
  });
  if (peek) { const b = nav.querySelector(`.pre[data-n="${peek.n}"]`); if (b) b.classList.add('peek'); }
}
// the press lives outside the buttons: a load repaints the row under the finger, so the release is heard on the window
const press = { timer: 0, n: null, held: false, wasHeld: false };
addEventListener('pointerup', () => { clearTimeout(press.timer); if (press.held) { press.held = false; press.wasHeld = true; setTimeout(() => { press.wasHeld = false; }, 400);
  if (peek) { S.P = peek.P; peek = null; paintBar(); repaint('params', 'about'); solve(); } } });
addEventListener('pointercancel', () => { clearTimeout(press.timer); if (press.held) { press.held = false; if (peek) { S.P = peek.P; peek = null; paintBar(); repaint('params', 'about'); solve(); } } });
function renameInline(b, n) {     // the appendix, typed on the button itself
  const p = presetOf(n), nm = b.querySelector('.nm');
  nm.innerHTML = `<b>${n}</b> · <input value="${esc(p.name || '')}" placeholder="a name" maxlength="40">`;
  const inp = nm.querySelector('input'); inp.focus(); inp.select();
  let done = false; const fin = (save) => { if (done) return; done = true; const v = inp.value; nm.innerHTML = `<b>${n}</b>${(save ? v : p.name) ? ' · ' + esc(save ? v : p.name) : ''}`;   // the input leaves first, so the row can repaint and the keys work again
    if (save) namePreset(n, v); else paintPresets(); };
  inp.onkeydown = (e) => { e.stopPropagation(); if (e.key === 'Enter') fin(true); if (e.key === 'Escape') fin(false); };
  inp.onblur = () => fin(true); inp.onclick = (e) => e.stopPropagation(); inp.onpointerdown = (e) => e.stopPropagation();
}
addEventListener('keydown', (e) => {     // 1–9 with a keyboard: the preset of that number
  if (!S.sim || e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test((document.activeElement || {}).tagName || '')) return;
  if (LIVE.on) { if (/^[1-9]$/.test(e.key) && tlNames()[+e.key - 1]) { pickTimeline(tlNames()[+e.key - 1]); e.preventDefault(); } return; }
  if (/^[1-9]$/.test(e.key) && presetOf(+e.key)) { loadPreset(+e.key); e.preventDefault(); }
});
const dirty = () => S.sim && JSON.stringify(S.P) !== JSON.stringify(S.base);
async function writeSim() { await api('/api/sim', { id: S.id, sim: S.sim }); }
function versionParams() { const { material, ...rest } = S.P; return { params: clone(rest), material }; }
async function keep() {             // the what-if goes into the version in hand
  const ver = verOf(S.viewing); if (!ver) return fork();
  Object.assign(ver, versionParams(), { kept: now() });
  if (S.viewing === current()) for (const p of S.sim.params) p.value = clone(S.P[p.id]);
  S.base = clone(S.P); await writeSim(); paintBar();
}
async function fork(note) {         // a new version from the what-if, current from now (note: a preset's words when it comes from one)
  const n = (S.sim.versions || []).length + 1, v = 'v' + n;
  (S.sim.versions = S.sim.versions || []).push({ v, at: now(), note: note || `from ${S.viewing}, on the bench`, ...versionParams() });
  S.sim.current = v; for (const p of S.sim.params) p.value = clone(S.P[p.id]);
  S.sim.material = { ...(S.sim.material || {}), family: S.P.material };
  S.viewing = v; S.base = clone(S.P); await writeSim(); paintBar(); repaint('about');
}
function drop() { S.P = clone(S.base); solve(); paintBar(); repaint('params'); }
function view(v) { S.viewing = v; S.base = paramsOf(v); S.P = clone(S.base); solve(); paint(); }
async function makeCurrent() { S.sim.current = S.viewing; for (const p of S.sim.params) p.value = clone(S.base[p.id]); S.sim.material = { ...(S.sim.material || {}), family: S.base.material }; await writeSim(); paintBar(); }
async function setPhase(ph) { S.phase = ph; S.sim.phase = ph; await writeSim(); paint(); }
let changeTimer = 0;
function changed() { paintBar(); clearTimeout(changeTimer); changeTimer = setTimeout(() => { solve(); repaint('params', 'about'); }, 250); }

// ---------------------------------------------------------------- the phase and the hue
function hueFor(value, lim, over = true) {   // over: past the limit is the bad side (stress); below it when false (crown)
  if (lim == null || value == null) return '';
  const past = over ? value > lim : value < lim, near = over ? value > lim * 0.9 : value < lim * 1.1;
  if (S.phase === 'idea') return '';
  if (S.phase === 'study') return past || near ? 'warn' : '';
  return past ? 'bad' : near ? 'warn' : '';
}
const limitOf = (id) => (S.sim.limits || []).find((x) => x.id === id) || {};
const limit = (id) => limitOf(id).value ?? null;
const frameAt = (f) => S.frames[Math.min(f, S.done - 1)] || null;
const rowAt = (f) => S.C.rows[Math.min(f, S.C.rows.length - 1)];
const phaseAt = (t) => ((S.C.phases || []).find((m) => m.t0 <= t && t <= m.t1) || {}).phase || '';
const HZ = () => (S.C && S.C.hz) || 60;

// ---------------------------------------------------------------- checks: four results, never three (✓ · ✗ · not tested · waived)
function checks() {
  const night = [], day = []; const fr = S.frames.slice(0, S.done);
  fr.forEach((F, i) => { const ph = phaseAt(S.C.rows[i][0]); if (ph === 'night') night.push(F); if (ph === 'day') day.push(F); });
  const max = (arr, k) => arr.reduce((m, F) => Math.max(m, F[k] || 0), -Infinity);
  const where = (arr, k, test) => { let b = -1, bv = -Infinity; fr.forEach((F, i) => { const v = (test ? test(F) : F[k]); if (v > bv) { bv = v; b = i; } }); return b; };
  const partial = S.done < S.n ? ' so far' : '';
  const out = [];
  if (night.length) { const shown = max(night, 'shown') * 1000, m = limit('night') || 0; out.push({ id: 'night', pass: shown <= -m, what: `every strip hidden behind the disc at night${partial}`, value: shown <= -m ? `${fmt(-shown)} mm inside` : `${fmt(shown)} mm showing`, f: where(night, 'shown') }); }
  { const discR = (S.P.disc ? S.P.disc[0] : 420) / 2, discY = S.P.disc ? S.P.disc[1] : 25; const d = Math.hypot(S.P.gap / 2, discY) + S.P.dia / 2 - discR; out.push({ id: 'drums', pass: d <= 0, what: 'drums inside the disc edge', value: `${fmt(Math.abs(d))} mm ${d <= 0 ? 'inside' : 'out'}` }); }
  if (fr.length) { const deep = max(fr, 'deep') * 1000, lim = limit('overlap'); out.push({ id: 'overlap', pass: deep <= lim, what: `deepest overlap of resting strips${partial}`, value: `${fmt(deep, 1)} of ${lim} mm`, f: where(fr, 'deep') }); }
  if (fr.length) { const i = where(fr, 'smax'), F = fr[i], s = F.smax / 1e6, lim = limit('fatigue'), strip = F.sPer.indexOf(Math.max(...F.sPer)) + 1;
    out.push({ id: 'stress', pass: s <= lim, what: `peak bending stress against the fatigue rule${partial}`, value: `${fmt(s)} of ${lim} MPa`, f: i, sub: `strip ${strip}, ${fmt(S.C.rows[i][0], 1)} s, ${phaseAt(S.C.rows[i][0])} · per strip ${F.sPer.map((x) => fmt(x / 1e6)).join(' / ')} · ${esc(limitOf('fatigue').source || '')}` }); }
  if (fr.length) { const tq = (F) => Math.max(Math.abs(F.tA || 0), Math.abs(F.tB || 0)); const i = where(fr, null, tq), v = tq(fr[i]), lim = limit('torque'); out.push({ id: 'torque', pass: v <= lim, what: `peak torque per drum${partial}`, value: `${fmt(v * 1000)} of ${fmt(lim * 1000)} mN·m`, f: i, sub: esc(limitOf('torque').source || '') }); }
  if (day.length) { const c = day.reduce((m, F) => Math.min(m, F.crown), Infinity) * 1000, lim = limit('crown'), w = limitOf('crown').waived; out.push({ id: 'crown', pass: c >= lim, waived: w, what: `outer crown above the disc edge all day, at its lowest${partial}`, value: `${fmt(c)} of ${lim} mm`, f: where(day, null, (F) => -F.crown), sub: `highest ${fmt(max(day, 'crown') * 1000)} mm` + (w ? ` · waived · ${esc(w.who)}, ${esc(w.at)}: ${esc(w.why)}` : '') }); }   // the batch's rule: the lowest day crown (report: 10 mm), never the highest
  out.push({ id: 'crossings', tested: false, what: 'no two strips cross', value: 'not tested', sub: 'the batch skips it for contact sets; the overlap line guards this' });
  out.push({ id: 'solved', pass: S.failed === 0, what: `every pose solved${partial}`, value: `${S.done - S.failed} of ${S.n || '…'}` });
  return out;
}

// ---------------------------------------------------------------- the modules and their context
const DPR = Math.min(devicePixelRatio || 1, 2);
function fit(c) { const r = c.getBoundingClientRect(); const w = Math.round(r.width * DPR), h = Math.round(r.height * DPR); if (c.width !== w || c.height !== h) { c.width = w; c.height = h; } return [r.width, r.height]; }
function scrub(el, toFrame) { let on = false; const at = (e) => { const r = el.getBoundingClientRect(); return Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)); };
  el.addEventListener('pointerdown', (e) => { on = true; el.setPointerCapture(e.pointerId); T.playing = false; toFrame(at(e)); paintTransport(); });
  el.addEventListener('pointermove', (e) => { if (on) { toFrame(at(e)); } });
  el.addEventListener('pointerup', () => { on = false; }); el.addEventListener('pointercancel', () => { on = false; }); }
// what a module may read and call. Nothing else of the shell is reachable from a module on purpose (MODULES.md)
const ctx = { S, T, get C() { return S.C; }, get MATS() { return MATS; }, esc, fmt, css, fit, DPR, scrub, frameAt, rowAt, phaseAt, HZ, limit, limitOf, hueFor, checks, verOf, current, changed, repaint, paintTransport, api, pre: PRE, simPose, simMove, simReset, simRange, hw: { get on() { return LIVE.on; }, get ok() { return LIVE.ok; }, get last() { return LIVE.last; }, get armed() { return LIVE.armed; }, get sent() { return LIVE.sent; }, get bridge() { return LIVE.bridge; }, get run() { return RUN; }, get kf() { return KF; }, kfPlay, kfStop, kfMaxRate, sample, get keys() { return KEYS; }, get tr() { return TR; }, get settling() { return settling(); }, get linked() { return LIVE.linked; }, setLink, get gl() { return GL; }, handBack, setGains, settle, winOf, get speedMax() { return TR === 'gimlink' ? ENV.speed : 360; }, keysSave, newTimeline, renameTimeline, win: WIN, env: ENV, clamp: clampDeg, winSave, get hist() { return LIVE.hist; }, get runs() { return LIVE.runs; }, send, arm, play, stopAll } };
function repaint(...ids) {   // repaint the parts showing these modules (none = every part)
  if (!S.sim || !S.C) return;
  $('#below').querySelectorAll('.pane').forEach((el) => { const v = el.dataset.v; if (ids.length && !ids.includes(v)) return; const m = MODS[v]; if (m) try { m.paint(el, ctx); } catch (e) { el.innerHTML = `<p class="err">${esc(v)}: ${esc(e.message)}</p>`; console.warn(v, e); } });
}

// ---------------------------------------------------------------- painting
function paint() {
  paintBar();
  const has = !!S.sim;
  $('#paperbtn').hidden = !has; paintPresets();
  $('#stagemsg').textContent = S.state === 'error' ? S.err : S.state === 'loading' ? 'reading the sim…' : has ? '' : 'pick a simulation';
  if (!has) { $('#below').innerHTML = `<div class="col" style="grid-column:1/4"><div class="pane">${homeList()}</div></div>`; return; }
  document.body.className = 'phase-' + S.phase + (LIVE.on ? ' live' : '');
  $('#below').style.gridTemplateColumns = COLS.map((v) => (v === 'hardware' ? '1.4fr' : v === 'livekeys' ? '1.7fr' : v === 'liveplot' ? '1.2fr' : '1fr')).join(' ');
  const LIVEIDS = ['livekeys', 'liveplot', 'livereads', 'hardware'], rest = Object.keys(MODS).filter((k) => !LIVEIDS.includes(k) && !(LIVE.on && k === 'simmove')), liv = LIVEIDS.filter((k) => MODS[k]);
  const ids = LIVE.on ? [...liv, ...rest] : rest;   // LIVE offers every view, its own first (the sim runs beside the hardware); SIM offers only the sim's, the live views need the mechanism
  if (!LIVE.on) COLS = COLS.map((v, i) => (LIVEIDS.includes(v) ? ['about', 'readouts', 'params', 'checks', 'plot'].find((d) => MODS[d] && !COLS.includes(d)) || SHELL[0].id : v));   // a part still on a live view (an older layout) falls back
  $('#below').innerHTML = COLS.map((v, i) => `<div class="col" data-col="${i}"><div class="pick"><button class="ph" data-pick>${esc(MODS[v] ? MODS[v].name : v)}<i>▾</i></button></div>
    <div class="menu">${ids.map((k) => `<div class="prow ${k === v ? 'current' : ''}" data-k="${k}"><i class="cur"></i><span class="n">${esc(MODS[k].name)}</span></div>`).join('')}</div><div class="pane ${v}" data-v="${v}"></div></div>`).join('');
  $('#below').querySelectorAll('[data-pick]').forEach((b) => b.onclick = () => { const m = b.closest('.col').querySelector('.menu'), on = m.classList.contains('on'); document.querySelectorAll('.col .menu.on').forEach((x) => x.classList.remove('on')); if (!on) m.classList.add('on'); });
  $('#below').querySelectorAll('.menu .prow').forEach((r) => r.onclick = () => { COLS[+r.closest('.col').dataset.col] = r.dataset.k; store.set(LIVE.on ? 'livecols' : 'cols', COLS); paint(); });
  repaint();
}
function paintBar() {
  const sim = S.sim;
  if (!sim) { $('#crumb').innerHTML = ''; $('#acts').innerHTML = ''; return; }
  const d = dirty(), cur = current(), viewingOld = S.viewing !== cur;
  $('#crumb').innerHTML = `<span class="sep">›</span><span>${esc(sim.project_name || sim.project)}</span><span class="sep">›</span><b>${esc(sim.name)}</b><span class="sep">›</span>
    <button class="ph" id="verbtn">${esc(S.viewing)}<i>▾</i></button>${viewingOld && !d ? `<span class="viewing">viewing</span><button class="word" id="mkcur">make current</button>` : ''}<span class="sep">·</span>
    <button class="ph ${S.phase}" id="phbtn">${S.phase}<i>▾</i></button>`;
  $('#acts').innerHTML = d ? `<span class="whatif">what-if</span><button class="act" id="keep">keep</button><button class="act fork" id="fork">fork</button><button class="act quiet" id="drop">drop</button>` : '';
  $('#phbtn').onclick = () => { const p = $('#phpanel'); $('#verpanel').classList.remove('on'); if (p.classList.contains('on')) { p.classList.remove('on'); return; }
    p.innerHTML = ['idea', 'study', 'build'].map((ph) => `<div class="prow ${ph === S.phase ? 'current' : ''}" data-ph="${ph}"><i class="cur"></i><span class="n">${ph}</span><span class="t">${PH[ph]}</span></div>`).join('');
    p.querySelectorAll('.prow').forEach((r) => r.onclick = () => { p.classList.remove('on'); setPhase(r.dataset.ph); });
    p.classList.add('on'); };
  $('#verbtn').onclick = () => { const p = $('#verpanel'); $('#phpanel').classList.remove('on'); if (p.classList.contains('on')) { p.classList.remove('on'); return; }
    const vs = (sim.versions || []).slice().reverse();
    p.innerHTML = vs.map((v) => `<div class="vrow ${v.v === cur ? 'current' : ''} ${v.v === S.viewing ? 'view' : ''}" data-v="${v.v}"><i class="cur"></i><span class="n">${esc(v.v)}</span><span class="t">${esc(v.note || '')}</span><span class="d">${esc(String(v.at || '').slice(5, 16))}</span></div>`).join('') || '<p class="empty">no versions yet</p>';
    p.querySelectorAll('.vrow').forEach((r) => r.onclick = () => { p.classList.remove('on'); view(r.dataset.v); });
    p.classList.add('on'); };
  const on = (id, fn) => { const b = $('#' + id); if (b) b.onclick = fn; };
  on('keep', keep); on('drop', drop); on('fork', () => fork()); on('mkcur', makeCurrent);
}
addEventListener('pointerdown', (e) => { for (const id of ['#phpanel', '#verpanel']) { const p = $(id); if (p.classList.contains('on') && !p.contains(e.target) && !e.target.closest('.ph')) p.classList.remove('on'); }
  document.querySelectorAll('.col .menu.on').forEach((m) => { if (!m.contains(e.target) && !e.target.closest('[data-pick]')) m.classList.remove('on'); }); });
function homeList() {
  return `<span class="label">simulations</span>` + (SIMS.length ? SIMS.map((s) => `<div class="chk" data-go="#/s/${s.id}"><span class="m">·</span><span class="w">${esc(s.name || s.id)}</span><span class="v">${esc(s.project || '')} · ${esc(s.phase || '')}</span></div>`).join('') : `<p class="empty">none yet · python3 studio/capitu/capitu.py new …</p>`);
}

// ---------------------------------------------------------------- the stage and the timeline (the shell's own)
const cv = $('#cv'), g = cv.getContext('2d'), tl = $('#tl'), tg = tl.getContext('2d');
function paintStage() {
  const [W, H] = fit(cv); g.setTransform(DPR, 0, 0, DPR, 0, 0); g.clearRect(0, 0, W, H);
  if (!S.sim || !S.C) return;
  const F = frameAt(T.f), [, A, B] = rowAt(T.f), c = css();
  const lim = limit('fatigue');
  const on = activePreset(), pc = on ? getComputedStyle(document.documentElement).getPropertyValue(`--p${(on - 1) % 8 + 1}`).trim() : null;
  const hue = S.phase === 'idea' || !F ? (pc ? () => pc : null) : (s) => { const h = hueFor((F.sPer[s] || 0) / 1e6, lim); return h === 'bad' ? c.bad : h === 'warn' ? c.warn : c.accent; };   // the strip itself carries its stress, from the study phase
  const tr = (self[S.sim.engine.global] || RibbonArch).draw(g, W, H, F, A, B, S.P, c, hue);
  if (!tr) return;
  // the words on the picture (v3 had them): the scale, the disc, the crown target as a dashed hairline
  g.font = `11px ${c.mono}`; g.textBaseline = 'top'; g.fillStyle = c.faint;
  const x0 = 16, y0 = H - 22; g.fillRect(x0, y0, 0.1 * tr.k, 1); g.fillText('100 mm', x0, y0 - 14);
  g.fillText(`disc Ø${S.P.disc ? S.P.disc[0] : 420}`, tr.X(0) - 26, tr.Y(tr.discY - tr.discR) + 6);
  const crown = limit('crown');
  if (crown != null) { const y = tr.Y(tr.discY + tr.discR + crown / 1000); g.strokeStyle = c.faint; g.setLineDash([3, 5]); g.beginPath(); g.moveTo(tr.X(-0.3), y); g.lineTo(tr.X(0.3), y); g.stroke(); g.setLineDash([]); g.textAlign = 'right'; g.fillText(`crown ${crown} mm above the disc${limitOf('crown').waived ? ' · waived' : ''}`, tr.X(0.3), y - 14); g.textAlign = 'left'; }
}
function paintTimeline() {
  const [W, H] = fit(tl); tg.setTransform(DPR, 0, 0, DPR, 0, 0); tg.clearRect(0, 0, W, H);
  if (!S.C) return;
  const c = css(), N = S.C.rows.length, dur = S.C.rows[N - 1][0], x = (t) => (t / dur) * W;
  tg.font = `11px ${c.mono}`; tg.textBaseline = 'top';
  for (const p of S.C.phases || []) { tg.fillStyle = p.phase === 'night' ? c.rule : 'transparent'; tg.fillRect(x(p.t0), 14, x(p.t1) - x(p.t0), H - 26); tg.fillStyle = c.faint; if (x(p.t1) - x(p.t0) > 44) tg.fillText(p.phase, x(p.t0) + 4, 0); }
  if (S.KC && !S.MV) paintKeys(c, x, H);
  tg.fillStyle = c.ruleStrong; tg.fillRect(0, H - 8, W, 1);                               // the cache bar: what is solved so far
  tg.fillStyle = S.state === 'solving' ? c.busy : c.quiet; tg.fillRect(0, H - 8, x(S.done ? S.C.rows[Math.min(S.done, N) - 1][0] : 0), 1);
  const px = x(S.C.rows[T.f][0]); tg.fillStyle = c.fg; tg.fillRect(px - 0.5, 10, 1, H - 14);   // the playhead
}
// ---------------------------------------------------------------- LIVE drives the sim from the keyframes: the shell's timeline holds the keys, the stage draws the sim for the pose at the head
let KFSIG = '', kfT = 0, lastRev = -1, lastF = 0, lastHead = 0, kdrag = null;
const kfOn = () => !!(LIVE.on && KEYS.sync && S.sim && S.state !== 'loading' && S.C);
function kfBuild() {   // the timeline sampled at 10 Hz and turned into the sim's absolute degrees: a choreography like any other
  const t = KEYS.list[KEYS.cur]; if (!t) return null; const hz = t.dur <= 120 ? 10 : t.dur <= 600 ? 2 : 1, n = Math.round(t.dur * hz) + 1, rows = [];   // a long timeline is sampled more coarsely: the sim solves every row
  for (let i = 0; i < n; i++) { const row = [i / hz]; for (const k of ['a', 'b']) { const v = t.keys[k].length ? clampDeg(k, sample(t.keys[k], i / hz)) /* the pose the hardware will take: held to the window */ : 0; row.push(+(KEYS.map[k].sign * v + KEYS.map[k].off).toFixed(3)); } rows.push(row); }
  return { absolute: true, hz, columns: ['t_s', 'A_deg', 'B_deg'], rows, phases: [{ phase: 'keys', t0: 0, t1: rows[n - 1][0] }], _doc: 'the live keyframes, sampled (capitu)' };
}
function kfApply() {
  if (!kfOn()) { if (S.KC) { S.KC = null; if (S.C0) { S.C = S.C0; S.C0 = null; } T.f = Math.min(T.f, S.C.rows.length - 1); solve(); paint(); } return; }
  const C = kfBuild(); if (!C) return; const sig = C.rows.map((r) => r[1] + ',' + r[2]).join(';') + '|' + C.rows.length;
  if (S.KC && sig === KFSIG) return;
  if (!S.KC) { S.C0 = S.C; T.playing = false; T.f = 0; KEYS.head = 0; lastF = 0; lastHead = 0; }   // the keys start at their own 0, not wherever the sim was playing
  KFSIG = S.KCSIG = sig; S.KC = S.C = C; T.f = Math.min(T.f, C.rows.length - 1); solve(); paintTransport(); repaint();
}
// ---------------------------------------------------------------- SIM move: turn a drum by hand (the «sim move» view), the strips only
let MVN = 0;
function simPose() { const r = S.C ? rowAt(T.f) : [0, 0, 0], m = KEYS.map; return [(r[1] - m.a.off) / m.a.sign, (r[2] - m.b.off) / m.b.sign]; }   // payout degrees of the pose on the stage
function simRange(k) {   // payout degrees a drum may be dragged to in SIM: the sim's own choreographies' reach (min/max of the drum) and 20° either side, not the hardware window
  const m = KEYS.map[k], col = k === 'a' ? 1 : 2, Cs = [S.C0 || S.C, ...Object.values(S.CH || {})].filter(Boolean); let lo = Infinity, hi = -Infinity;
  for (const C of Cs) for (const r of C.rows) { const v = (r[col] - m.off) / m.sign; if (v < lo) lo = v; if (v > hi) hi = v; }
  return isFinite(lo) ? [Math.floor(lo - 20), Math.ceil(hi + 20)] : [-90, 55];
}
function simMove(pa, pb) {   // a choreography from the pose on the stage to this one, rows at most 2° apart (the engine continues each from the one before), then held a second to settle
  if (!S.sim || !S.C || LIVE.on || S.state === 'loading') return;
  T.playing = false; const [, A0, B0] = rowAt(T.f), m = KEYS.map;
  const rg = (k, v) => Math.max(simRange(k)[0], Math.min(simRange(k)[1], v)), A1 = m.a.sign * rg('a', pa) + m.a.off, B1 = m.b.sign * rg('b', pb) + m.b.off, hz = 10, n = Math.max(1, Math.ceil(Math.max(Math.abs(A1 - A0), Math.abs(B1 - B0)) / 2)), rows = [];
  for (let i = 0; i <= n; i++) rows.push([i / hz, +(A0 + (A1 - A0) * i / n).toFixed(3), +(B0 + (B1 - B0) * i / n).toFixed(3)]);
  for (let i = 1; i <= hz; i++) rows.push([(n + i) / hz, rows[n][1], rows[n][2]]);
  const C = { absolute: true, hz, columns: ['t_s', 'A_deg', 'B_deg'], rows, phases: [{ phase: 'move', t0: 0, t1: rows[rows.length - 1][0] }], _doc: 'a sim move (capitu)' };
  if (!S.KC) S.C0 = S.C;
  S.MV = { a: pa, b: pb }; KFSIG = ''; S.KCSIG = 'mv' + (++MVN); S.KC = S.C = C; T.f = 0; T.playing = true; solve(); paintTransport(); repaint();
}
function simReset() { if (!S.MV) return; S.MV = null; kfApply(); }
let lastRowRev = -1;
function kfTick() {   // once a frame: the mode on/off, the keys changed (the sim re-solves a moment after the last edit), the head shared by the timeline and the keyframes view
  if (S.MV && LIVE.on) { S.MV = null; S.KC = null; S.KCSIG = ''; if (S.C0) { S.C = S.C0; S.C0 = null; } KFSIG = ''; }   // LIVE takes the stage back from a sim move
  if (!S.MV && kfOn() !== !!S.KC) kfApply();
  if (S.MV && T.playing && S.C && T.f >= S.C.rows.length - 1) { T.playing = false; paintTransport(); }   // a sim move stops at its end
  if (LIVE.on && KEYS.rev !== lastRowRev) { lastRowRev = KEYS.rev; paintTimelines(); }
  if (!S.KC || S.MV) return;
  if (KEYS.rev !== lastRev) { lastRev = KEYS.rev; clearTimeout(kfT); kfT = setTimeout(kfApply, 350); }
  const hz = S.C.hz || 10, top = S.C.rows.length - 1;
  if (KF.on && KF.phase === 'play') KEYS.head = KF.head;
  if (T.f !== lastF) KEYS.head = Math.round(T.f / hz * 100) / 100; else if (KEYS.head !== lastHead) T.f = Math.max(0, Math.min(top, Math.round(KEYS.head * hz)));
  lastF = T.f; lastHead = KEYS.head;
}
function paintKeys(c, x, H) {   // the keys on the timeline: a red line through the time of each, a small diamond on the A row and the B row
  const t = KEYS.list[KEYS.cur]; if (!t) return; const at = new Set(); for (const k of ['a', 'b']) for (const key of t.keys[k]) at.add(key.t);
  for (const k0 of at) { const on = KEYS.sel && KEYS.sel.key.t === k0; tg.strokeStyle = c.bad; tg.lineWidth = on ? 2 : 1; tg.globalAlpha = on ? 1 : 0.7; tg.beginPath(); tg.moveTo(x(k0), 12); tg.lineTo(x(k0), H - 10); tg.stroke(); }
  tg.globalAlpha = 1; tg.lineWidth = 1;
  [['a', 24], ['b', 38]].forEach(([k, y]) => { for (const key of t.keys[k]) { const X = x(key.t), on = KEYS.sel && KEYS.sel.key === key; tg.beginPath(); tg.moveTo(X, y - 4); tg.lineTo(X + 4, y); tg.lineTo(X, y + 4); tg.lineTo(X - 4, y); tg.closePath(); tg.fillStyle = on ? c.fg : c.bg; tg.strokeStyle = c.fg; tg.fill(); tg.stroke(); } });
  tg.fillStyle = c.faint; tg.textAlign = 'right'; tg.fillText(`keys · ${t.name}`, x(S.C.rows[S.C.rows.length - 1][0]) - 4, 0); tg.textAlign = 'left';
}
tl.addEventListener('pointerdown', (e) => {   // a tap on a key's red line opens it (the keyframes view shows it); drag moves it in time
  if (!S.KC || S.MV) return; const r = tl.getBoundingClientRect(), t = KEYS.list[KEYS.cur], dur = S.C.rows[S.C.rows.length - 1][0], X = e.clientX - r.left; let best = null;
  for (const k of ['a', 'b']) for (const key of t.keys[k]) { const dx = Math.abs(X - key.t / dur * r.width); if (dx < 9 && (!best || dx < best.dx || (dx === best.dx && k === (e.clientY - r.top < r.height / 2 ? 'a' : 'b')))) best = { k, key, dx }; }
  if (!best) return; e.stopImmediatePropagation(); KEYS.sel = { k: best.k, key: best.key }; kdrag = { ...best, moved: false }; tl.setPointerCapture(e.pointerId); repaint('livekeys');
}, true);
tl.addEventListener('pointermove', (e) => { if (!kdrag) return; const r = tl.getBoundingClientRect(), dur = S.C.rows[S.C.rows.length - 1][0]; kdrag.moved = true; kdrag.key.t = Math.max(0, Math.min(KEYS.list[KEYS.cur].dur, Math.round((e.clientX - r.left) / r.width * dur * 20) / 20)); KEYS.list[KEYS.cur].keys[kdrag.k].sort((p, q) => p.t - q.t); repaint('livekeys'); });
tl.addEventListener('pointerup', () => { if (kdrag && kdrag.moved) keysSave(); kdrag = null; });
scrub(tl, (u) => { if (S.C) T.f = Math.round(u * (S.C.rows.length - 1)); });

// ---------------------------------------------------------------- transport
const RATES = [1, 0.25, 4];
$('#play').onclick = () => { T.playing = !T.playing; paintTransport(); };
$('#back').onclick = () => { T.playing = false; T.f = Math.max(0, T.f - 1); paintTransport(); };
$('#fwd').onclick = () => { T.playing = false; T.f = Math.min((S.n || 1) - 1, T.f + 1); paintTransport(); };
$('#rate').onclick = () => { T.rate = RATES[(RATES.indexOf(T.rate) + 1) % RATES.length]; $('#rate').textContent = T.rate === 0.25 ? '¼×' : T.rate + '×'; };
function paintTransport() { motion.say($('#play'), T.playing ? 'pause' : 'play'); if (S.C) { const [t] = rowAt(T.f); $('#clock').innerHTML = `<b>${fmt(t, 2)} s</b> · ${esc(phaseAt(t))}`; } }
let acc = 0;
function tick(now) {
  requestAnimationFrame(tick);
  if (!S.C) return;
  const dt = Math.min(0.1, (now - (T.last || now)) / 1000); T.last = now;
  if (T.playing && S.done > 0) { acc += dt * T.rate * HZ(); const step = Math.floor(acc); if (step) { acc -= step; const top = Math.max(0, S.done - 1); T.f = (T.f + step) > top ? (S.state === 'ready' ? 0 : top) : T.f + step; } }
  kfTick(); paintStage(); paintTimeline();
  const slow = now - (tick.lastSlow || 0) > 100; if (slow) tick.lastSlow = now;
  $('#below').querySelectorAll('.pane').forEach((el) => { const m = MODS[el.dataset.v]; if (!m || !m.live) return; if (m.live === 'frame' || (slow && typeof m.live === 'number')) try { m.paint(el, ctx); } catch (e) { console.warn(el.dataset.v, e); } });
  if (slow) { const [t] = rowAt(T.f); $('#clock').innerHTML = `<b>${fmt(t, 2)} s</b> · ${esc(phaseAt(t))}`; }
}
requestAnimationFrame(tick);

// ---------------------------------------------------------------- the line (the one element)
let lineTimer = 0;
function line(state, p) {
  const el = $('#line'); clearTimeout(lineTimer);
  el.classList.remove('busy', 'ok', 'bad', 'rest');
  if (state === 'busy') { el.classList.add('busy'); el.querySelector('.fill').style.width = '0'; }
  else if (state === 'fill') { el.querySelector('.fill').style.width = (100 * p) + '%'; }
  else if (state === 'ok') { el.classList.add('ok'); el.querySelector('.fill').style.width = '100%'; lineTimer = setTimeout(() => { el.classList.add('rest'); }, 1200); }
  else if (state === 'bad') { el.classList.add('bad'); }
  else { el.classList.add('rest'); }
}

// ---------------------------------------------------------------- the paper, when pressed (cravado's, verbatim)
$('#rabisco').src = `//${HOST}:8880/?night=1&send=top`;
addEventListener('message', (e) => { if (e.data && e.data.rabisco === 'night') $('#paper').classList.toggle('day', !e.data.on); });
$('#paperbtn').onclick = () => { const p = $('#paper'), open = p.hidden; if (open) motion.show(p); else motion.hide(p); $('#paperbtn').classList.toggle('on', open); };
// capture, as cravado's: a shade over the page, drag a box over what you want to draw on, the picture goes under the pencil.
// What can be read here: every canvas (the stage, the timeline, the plots). Words and lists stay black (Safari cannot photograph HTML).
const shade = $('#shade'), sbox = shade.querySelector('.box');
const CAPW = { hint: 'drag a box over what you want to draw on · tap to leave' };
async function picture(box) {           // box: {x, y, w, h} in page CSS px → PNG data URL
  const c = document.createElement('canvas'); c.width = Math.round(box.w * DPR); c.height = Math.round(box.h * DPR);
  const g2 = c.getContext('2d'); g2.fillStyle = css().bg || '#000'; g2.fillRect(0, 0, c.width, c.height);
  const hit = (r) => r.width && r.left + r.width > box.x && r.left < box.x + box.w && r.top + r.height > box.y && r.top < box.y + box.h;
  for (const el of document.querySelectorAll('#work canvas')) { const r = el.getBoundingClientRect(); if (!hit(r)) continue; try { g2.drawImage(el, (r.left - box.x) * DPR, (r.top - box.y) * DPR, r.width * DPR, r.height * DPR); } catch (e) { console.warn('capture', e); } }
  return c.toDataURL('image/png');
}
$('#capture').onclick = () => { shade.querySelector('.hint').textContent = CAPW.hint; sbox.style.display = 'none'; sbox.classList.remove('go'); shade.classList.add('on'); };
let cap0 = null;
shade.addEventListener('pointerdown', (e) => { cap0 = { x: e.clientX, y: e.clientY }; try { shade.setPointerCapture(e.pointerId); } catch {} });
shade.addEventListener('pointermove', (e) => {
  if (!cap0) return;
  const x = Math.min(cap0.x, e.clientX), y = Math.min(cap0.y, e.clientY), w = Math.abs(e.clientX - cap0.x), h = Math.abs(e.clientY - cap0.y);
  Object.assign(sbox.style, { display: 'block', left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' });
  sbox.querySelector('span').textContent = `${Math.round(w)} × ${Math.round(h)}`;
});
shade.addEventListener('pointerup', async (e) => {
  const a = cap0; cap0 = null; if (!a) return;
  const box = { x: Math.min(a.x, e.clientX), y: Math.min(a.y, e.clientY), w: Math.abs(e.clientX - a.x), h: Math.abs(e.clientY - a.y) };
  if (box.w < 12 || box.h < 12) { shade.classList.remove('on'); return; }          // a tap leaves
  shade.style.background = 'transparent'; shade.querySelector('.hint').textContent = '';
  const png = await picture(box);
  $('#rabisco').contentWindow.postMessage({ rabisco: 'underlay', png, from: 'capitu', note: `capitu · ${S.sim ? S.sim.name : ''} · ${S.viewing || ''} · ${S.C ? fmt(rowAt(T.f)[0], 2) + ' s' : ''}` }, '*');
  sbox.classList.add('go');                                                           // the box fades: it has gone under the pencil
  setTimeout(() => { shade.classList.remove('on'); shade.style.background = ''; }, 320);
});

// ---------------------------------------------------------------- routing
function home() { S.id = null; S.sim = null; S.C = null; S.state = 'empty'; paint(); }
async function route() {
  const h = location.hash.replace(/^#\/?/, '').split('/').filter(Boolean);
  if (h[0] === 's' && h[1]) return openSim(decodeURIComponent(h[1]));
  home();
}
addEventListener('hashchange', route);
addEventListener('resize', () => { paintStage(); paintTimeline(); });
document.addEventListener('click', (e) => { const go = e.target.closest('[data-go]'); if (go) location.hash = go.dataset.go; });
(async () => {
  const [sims, mats] = await Promise.all([api('/api/sims'), api('materials.json')]);
  SIMS = (sims && sims.sims) || []; MATS = mats || {}; delete MATS._note;
  motion.construct($('#work'));
  if (!location.hash && SIMS.length === 1) location.hash = `#/s/${SIMS[0].id}`; else route();
})();

// ---------------------------------------------------------------- SIM / LIVE (live.js): LIVE connects to the built mechanism; the hardware view shows its data and sends commands, only while armed
// STOP lives in the top bar, right of SIM / LIVE, whenever a connection is active: it stops the motion and holds the drums, never locked (Edson, 2026-10-29 03:27). Esc is the same.
const stopShown = () => !!(LIVE.on && LIVE.linked && LIVE.ok);
function liveTick() {   // the LIVE word in the bar says the link's state by its colour; STOP shows with a connection; the live views repaint
  const [st, why] = liveStatus(), b = $('#mode [data-m=live]'); b.dataset.s = st; b.title = why || 'live: the mechanism';
  $('#stopbtn').hidden = !stopShown(); guardBar(); repaint('hardware', 'livereads', 'liveplot', 'livekeys');
}
function guardBar() {   // a core trip (stall, overspeed, silent...) stays on screen in every view until dismissed or a settle clears it (ss, Nov 1: the drum fell and the page had only said it in the hardware block for a minute)
  const g = GL.guard, el = $('#guardbar'), show = !!(LIVE.on && g && !g.seen);
  el.hidden = !show; if (!show) return;
  const msg = `${new Date(g.at).toTimeString().slice(0, 8)} · the core released ${g.who ? 'drum ' + g.who : 'a drum'}: ${g.msg}. The drum hangs where gravity left it. Re-lay the arch on the drum marks, then settle; a settle in the fallen pose would zero there.`;
  if (el.dataset.k !== msg) { el.dataset.k = msg; el.innerHTML = `<span></span><button type="button">dismiss</button>`; el.firstChild.textContent = msg; el.lastChild.onclick = () => { g.seen = true; guardBar(); }; }
}
$('#stopbtn').onclick = () => { stopAll(); liveTick(); };
addEventListener('keydown', (e) => { if (e.key === 'Escape' && stopShown()) { stopAll(); liveTick(); e.preventDefault(); } });
window.__live = { LIVE, GL, KF, RUN, KEYS };   // read-only handle for the headless tests (tests/live-board.cjs); nothing in the page uses it
let COLS0 = null;
document.querySelectorAll('#mode button').forEach((b) => b.onclick = () => {
  const on = b.dataset.m === 'live'; if (on === LIVE.on) return;   // a second tap on the lit word does nothing (it used to restart the link)
  setMode(on, liveTick); liveTick();
  store.set('mode', b.dataset.m);
  if (on && !COLS0) { COLS0 = COLS.slice(); COLS = store.get('livecols', ['livekeys', 'liveplot', 'hardware']).filter((v) => MODS[v]); }   // LIVE has its own parts, remembered apart from the sim's
  if (!on && COLS0) { COLS = COLS0; COLS0 = null; }
  if (S.sim) { paint(); setTimeout(kfApply, 0); }
});
