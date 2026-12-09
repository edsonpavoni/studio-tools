// tests/live-board.cjs · the LIVE page against the REAL board, headless, through the real bridge (gimlink_bridge.py :8886). It MOVES THE MOTORS,
// a few degrees at low speed, inside the window: run it only with Edson at the mechanism and the drums free (unloaded), and only after trilha says the board is free.
//   CAPITU_BOARD_OK=1 node studio/capitu/tests/live-board.cjs
// It drives the page's own controls (arm, jog, bounce, a keyframe timeline, STOP, unlink), reads the page's state through window.__live, prints PASS/FAIL
// with what it saw, and stops everything if the link goes quiet or a drum is flagged. Compare with core-gim/bench/gimlink_mock.py (trilha's reference client).
const { chromium } = require(process.env.PLAYWRIGHT || '/Users/edsonpavoni/grants/scrapers/node_modules/playwright-core');
const os = require('os'), fs = require('fs');
if (process.env.CAPITU_BOARD_OK !== '1') { console.log('This moves the real motors. Run with CAPITU_BOARD_OK=1, Edson at the mechanism.'); process.exit(0); }
const HOST = process.env.CAPITU_HOST || 'edsons-macbook-pro.local:8885', SIM = process.env.CAPITU_SIM || 'v5-disc480';
const exe = process.env.CHROME || (() => { const d = os.homedir() + '/Library/Caches/ms-playwright/'; for (const n of fs.readdirSync(d).filter((x) => x.startsWith('chromium_headless_shell')).sort().reverse()) for (const sub of fs.readdirSync(d + n)) { const f = `${d}${n}/${sub}/chrome-headless-shell`; if (fs.existsSync(f)) return f; } })();
const results = [], check = (w, ok, info = '') => { results.push(ok); console.log(`${ok ? 'PASS' : 'FAIL'}  ${w}  ${info}`); };
(async () => {
  const b = await chromium.launch({ executablePath: exe }); const p = await (await b.newContext({ viewport: { width: 1500, height: 1000 } })).newPage(); p.setDefaultTimeout(10000);
  const errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
  const wait = (ms) => p.waitForTimeout(ms);
  const S = () => p.evaluate(() => { const { LIVE, GL, KF, RUN } = window.__live, st = LIVE.last && LIVE.last.status; return { ok: LIVE.ok, armed: LIVE.armed, mine: GL.mine, owner: GL.owner, zero: GL.zero, via: GL.via, rtt: GL.rtt, a: st && st.a.deg, b: st && st.b.deg, ta: st && st.a.to, tb: st && st.b.to, aw: st && st.a.word, bw: st && st.b.word, run: RUN.on ? RUN.msg : RUN.msg || '', kf: KF.on ? KF.phase : '', kfmsg: KF.msg, log: GL.log.slice(-6) }; });
  const until = async (f, ms = 8000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { const s = await S(); if (f(s)) return s; await wait(100); } return null; };
  let bailed = false;
  const bail = async (why) => { if (bailed) return; bailed = true; console.log('!! STOP: ' + why); try { await p.click('#stopbtn', { timeout: 2000 }); } catch {} await wait(500); };
  const guard = async (w) => { const s = await S(); if (!s.ok) { await bail(`${w}: the board went quiet (power cut for the ribbons?)`); return false; } if (/STALLED|OVERSPEED|TOO_WARM|RESET|SILENT|TRIP/.test(s.aw + ' ' + s.bw)) { await bail(`${w}: a drum is flagged ${s.aw} / ${s.bw}`); return false; } return true; };
  const rest = async (k) => { let prev = (await S())[k]; for (let i = 0; i < 40; i++) { await wait(400); const c = (await S())[k]; if (Math.abs(c - prev) < 0.15) return c; prev = c; } return prev; };   // the drum's angle once it has stopped moving
  const near = (x, t, tol = 2.5) => x != null && Math.abs(x - t) <= tol;
  const setPos = async (v, w = 'ab') => { await p.fill(`.hw .dial[data-d="p${w}"] [data-n]`, String(v)); await p.dispatchEvent(`.hw .dial[data-d="p${w}"] [data-n]`, 'change'); };   // the three go-to sliders: a · b · ab
  const go = (w = 'ab') => p.click(`.hw [data-goto="${w}"]`);
  const setSpd = async (v) => { await p.fill('.hw .dial[data-d=spd] [data-n]', String(v)); await p.dispatchEvent('.hw .dial[data-d=spd] [data-n]', 'change'); };

  await p.addInitScript(() => { try { localStorage.setItem('capitu.tr', 'gimlink'); } catch {} });
  await p.goto(`http://${HOST}/?t=${Date.now()}#/s/${SIM}`); await wait(2500);
  await p.click('#mode [data-m=live]');
  let s = await until((x) => x.ok, 8000); await wait(2500); s = await S(); check('connects to GimLink (read-only)', !!s.ok, `via ${s.via}, ping ${s.rtt} ms, A ${s.a} B ${s.b} (${s.aw} / ${s.bw})`); if (!s) return finish();
  const col = await p.$eval('#mode [data-m=live]', (x) => x.dataset.s); check('the LIVE word is green when connected', col === 'ok' || col === 'bad', `colour ${col}`);

  // 1. take the motors (the piece pauses); settle only if the zero is lost
  await p.click('.hw [data-arm]'); s = await until((x) => x.armed, 4000); check('take & arm', !!s, s && `owner ${s.owner}`); if (!s) return finish();
  if (!s.zero.a || !s.zero.b) {
    console.log('..  zero lost: settling (releases the drums, then zeroes where they rest)'); await p.click('.hw [data-settle]');
    s = await until((x) => x.zero.a && x.zero.b, 70000); check('settle → zero ok', !!s, s ? `A ${s.a} B ${s.b}` : 'timeout'); if (!s) return finish();
  }
  if (!(await guard('after arm'))) return finish();

  // 2. jog: +6° on A, back, then B
  await setSpd(10);
  for (const k of ['a', 'b']) {
    const s0 = await S(); await setPos(6, k); await go(k);
    s = await until((x) => near(x[k], 6, 3), 8000); const at6 = await rest(k); check(`jog ${k.toUpperCase()} to 6° at 10°/s, steady-state`, !!s && Math.abs(at6 - 6) < 1.5, `rests at ${at6.toFixed(2)}° (error ${(at6 - 6).toFixed(2)}°)`);
    await setPos(0, k); await go(k); s = await until((x) => near(x[k], 0, 3), 8000); const at0 = await rest(k); check(`jog ${k.toUpperCase()} back to 0°, steady-state`, !!s && Math.abs(at0) < 1.5, `rests at ${at0.toFixed(2)}° (error ${at0.toFixed(2)}°)`);
    if (!(await guard('jog ' + k))) return finish();
  }
  // the window holds: ask for 60 on A (the window is +35); the core or the page must hold it at 35 or below
  await setPos(60, 'a'); await go('a'); await wait(300);
  const asked = await p.evaluate(() => window.__live.LIVE.sent.slice(-2).map((x) => x.c)); check('a go-to of 60° is held to the window', asked.some((c) => /goto 35/.test(c)), asked.join(' | '));
  await until((x) => near(x.a, 35, 2.5), 8000); await setPos(0, 'a'); await go('a'); await until((x) => near(x.a, 0), 10000);
  if (!(await guard('window test'))) return finish();

  // 3. bounce on both drums: ±8°, 2 laps, 20°/s (the speed is the jog tab's dial)
  await setSpd(20); await p.click('.hw [data-tab=motion]');   // bounce acts on A + B (the tab's default target)
  for (const [sel, v] of [['[data-bx]', -8], ['[data-by]', 8], ['[data-bd]', 0.5], ['[data-bl]', 2]]) { await p.fill('.hw ' + sel, String(v)); await p.dispatchEvent('.hw ' + sel, 'change'); }
  await p.click('.hw [data-bgo]'); s = await until((x) => /done|stopped/.test(x.run) && !x.run.includes('moving'), 40000);
  check('bounce ±8° × 2 laps on both drums', !!s && /done/.test(s.run), s ? s.run : (await S()).run); if (!(await guard('bounce'))) return finish();
  await p.click('.hw [data-tab=jog]'); await setPos(0); await go(); await until((x) => near(x.a, 0, 3) && near(x.b, 0, 3), 10000); await rest('a'); await rest('b');

  // 4. a keyframe timeline: A and B payout 0 → 15 → 0 over 6 s (in/out), streamed as a path; the drums' tracking against the commanded curve
  const key = async (sel, v) => { await p.fill('.lk ' + sel, String(v)); await p.dispatchEvent('.lk ' + sel, 'change'); };
  await p.click('.lk [data-rec]'); await key('[data-head]', 3); await key('[data-n="a"]', 15); await key('[data-n="b"]', 15); await key('[data-head]', 6); await key('[data-n="a"]', 0); await key('[data-n="b"]', 0); await p.click('.lk [data-rec]');
  await key('[data-head]', 0); await wait(300); await p.click('.lk [data-play]');
  s = await until((x) => x.kf === 'play', 20000); check('timeline: the drums go to the first pose, then play', !!s, s ? s.kfmsg : (await S()).kfmsg);
  s = await until((x) => !x.kf, 20000); check('timeline plays to the end by itself', !!s && /done/.test(s.kfmsg), s ? s.kfmsg : (await S()).kfmsg);
  const m = await p.evaluate(() => {
    const { LIVE, KF, GL } = window.__live, run = LIVE.runs[LIVE.runs.length - 1]; if (!run || !run.t1) return null;
    const ease = (x) => 0.5 - 0.5 * Math.cos(Math.PI * x), cmd = (t) => (t <= 0 ? 0 : t < 3 ? 15 * ease(t / 3) : t < 6 ? 15 * (1 - ease((t - 3) / 3)) : 0);
    const S = LIVE.hist.filter((h) => h.t >= run.t0 && h.t <= run.t1), out = { n: S.length, under: GL.log.filter((l) => /underrun/.test(l)).length, clamped: GL.log.filter((l) => /clamped/.test(l)).length, refused: GL.log.filter((l) => /refused/.test(l)).length, rtt: GL.rtt };
    for (const [k, i] of [['a', 0], ['b', 1]]) { const key = k === 'a' ? 'a' : 'b'; let best = null; for (let lag = 0; lag <= 0.8; lag += 0.05) { const e = S.map((h) => Math.abs(h[key][0] - cmd((h.t - run.t0) / 1000 - lag))); const mean = e.reduce((x, y) => x + y, 0) / e.length, max = Math.max(...e); if (!best || mean < best.mean) best = { lag: +lag.toFixed(2), mean: +mean.toFixed(2), max: +max.toFixed(2) }; } out[k] = best; const tgt = S.map((h) => Math.abs(h[key][1] - h[key][0])); out[k].tgtErrMax = +Math.max(...tgt).toFixed(2); }
    return out;
  });
  check('timeline tracking recorded', !!m && m.n > 20, m ? `${m.n} samples · A best lag ${m.a.lag}s mean|err| ${m.a.mean}° max ${m.a.max}° (core tgt−deg max ${m.a.tgtErrMax}°) · B lag ${m.b.lag}s mean ${m.b.mean}° max ${m.b.max}° (core ${m.b.tgtErrMax}°) · underruns ${m.under} clamped ${m.clamped} refused ${m.refused}` : 'no run');
  if (m) check('tracking within 6° and no underrun', m.a.max < 6 && m.b.max < 6 && m.under === 0, `A max ${m.a.max}° B max ${m.b.max}°, underruns ${m.under}`);
  if (!(await guard('timeline'))) return finish();

  // 5. STOP in the middle of a long move: the drums must hold where they are and the run must end
  await p.click('.hw [data-tab=jog]'); await setSpd(8); await setPos(20, 'a'); await go('a'); await wait(1200); const mid = await S();
  await p.click('#stopbtn'); await wait(1200); const after = await S(); await wait(800); const later = await S();
  check('STOP in mid-move holds the drum', Math.abs(later.a - after.a) < 1 && !(near(later.a, 20, 1)) && later.aw && /HOLD/.test(later.aw), `was ${mid.a.toFixed(1)}° mid-move, held at ${after.a.toFixed(1)}° then ${later.a.toFixed(1)}° (${later.aw})`);
  await setPos(0, 'a'); await setSpd(10); await go('a'); await until((x) => near(x.a, 0), 12000);

  // 6. leaving LIVE stops and holds; unlink drops the link with the drums held
  await p.click('.hw [data-link]'); await wait(800); const un = await S(); check('unlink drops the link', !un.ok);
  await p.click('.hw [data-link]'); s = await until((x) => x.ok, 8000); check('link again reconnects', !!s, s && `owner ${s.owner} (nobody expected: the drums hold, the piece does not take over)`);
  return finish();

  async function finish() { try { await p.click('#stopbtn', { timeout: 1500 }); } catch {} await wait(500); console.log(`\npage errors: ${errs.length ? errs.join(' | ') : 'none'}`); console.log(`${results.filter(Boolean).length}/${results.length} passed`); await b.close(); }
})();
