// tests/live-harness.cjs · what the LIVE tests share: a headless Chromium page (Playwright from ~/grants/scrapers, never Edson's browser), a FAKE GimLink core
// (it answers the protocol's framing and records what the page sends; it is not trilha's reference client, gimlink_mock.py, and proves nothing about the real board),
// a FAKE wall bridge (:8824), and the PASS / FAIL reporter. Used by live-fake.cjs and live-wall.cjs; live-board.cjs (the real board) has its own.
const os = require('os'), fs = require('fs');
const { chromium } = require(process.env.PLAYWRIGHT || os.homedir() + '/grants/scrapers/node_modules/playwright-core');
const HOST = process.env.CAPITU_HOST || '127.0.0.1:8885', SIM = process.env.CAPITU_SIM || 'v5-disc480';
const exe = process.env.CHROME || (() => { const d = os.homedir() + '/Library/Caches/ms-playwright/'; for (const n of fs.readdirSync(d).filter((x) => x.startsWith('chromium_headless_shell')).sort().reverse()) for (const sub of fs.readdirSync(d + n)) { const f = `${d}${n}/${sub}/chrome-headless-shell`; if (fs.existsSync(f)) return f; } })();

const results = [];
const check = (what, ok, info = '') => { results.push(!!ok); console.log(`${ok ? 'PASS' : 'FAIL'}  ${what}${info ? '  ' + info : ''}`); };
const done = () => { const n = results.filter(Boolean).length; console.log(`\n${n}/${results.length} passed`); process.exit(n === results.length ? 0 : 1); };   // the fake core's timers would keep node alive: exit explicitly

// a fresh page on the bench: tr = 'gimlink' | 'bridge', a clean localStorage each time
async function open(tr, https = false) {
  const b = await chromium.launch({ executablePath: exe }), ctx = await b.newContext({ viewport: { width: 1500, height: 1000 }, ignoreHTTPSErrors: true }), p = await ctx.newPage(); p.setDefaultTimeout(8000);
  const errs = []; p.on('pageerror', (e) => errs.push(String(e))); p.on('console', (m) => m.type() === 'error' && !/ERR_CONNECTION_REFUSED|ERR_FAILED/.test(m.text()) && errs.push(m.text()));
  const goto = async () => { await p.goto(`http${https ? 's' : ''}://${HOST}/?t=${Date.now()}${tr === 'bridge' ? '&tr=bridge' : ''}#/s/${SIM}`); /* the wall bridge is retired from the UI: a test reaches it with ?tr=bridge */ await p.waitForTimeout(2500); };
  return { b, p, errs, goto, close: () => b.close() };
}

// the fake core. opts: zeroLostA (A's zero is lost until a settle), settleMs. Everything the page sends lands in `rx`.
async function fakeCore(p, opts = {}) {
  const f = { rx: [], owner: null, conns: 0, closed: 0, tgt: { 1: 0, 2: 0 }, deg: { 1: 0, 2: 0 }, settleUntil: 0, zeroA: !opts.zeroLostA, lastState: null };
  await p.routeWebSocket(/:888[67]\/gimlink/, (ws) => {
    f.conns++; f.url = ws.url(); let n = 0; const OFF = Date.now() - 5000, core = () => Date.now() - OFF, send = (o) => ws.send(JSON.stringify(o));
    const iv = setInterval(() => {
      const setl = Date.now() < f.settleUntil; if (f.settleUntil && !setl && !f.zeroA) { f.zeroA = true; send({ op: 'event', kind: 'settle', id: 1, phase: 'zeroed', n: ++n }); send({ op: 'event', kind: 'settle', id: 2, phase: 'zeroed', n: ++n }); }
      for (const i of [1, 2]) f.deg[i] += Math.max(-2, Math.min(2, f.tgt[i] - f.deg[i]));
      send({ op: 'state', t: core(), owner: f.owner, stopped: false, orphaned: false, bus: 'ok', en: 1, m: [1, 2].map((i) => ({ id: i, deg: f.deg[i], tgt: f.tgt[i], dps: 0, mA: 40, irms_mA: 80, state: setl ? 'settling' : 'holding', abs: 0, zero_ok: i === 1 ? f.zeroA : true, path_ms: 0, flags: [''] })) });
    }, 100);
    ws.onMessage((m) => {
      const fr = JSON.parse(m); f.rx.push(fr); const ack = (ok = true, why = '') => send({ op: 'ack', seq: fr.seq, ok, why });
      if (fr.op === 'hello') send({ op: 'welcome', t: core(), v: 1, fw: 'fake core', owner: f.owner, via: 'usb', envelope: { motors: [{ id: 1, speed_dps: 60, accel_dps2: 120, imax_mA: 800, window_deg: [-70, 35] }, { id: 2, speed_dps: 60, accel_dps2: 120, imax_mA: 800, window_deg: [-35, 70] }] }, motors: [{ id: 1, name: 'A', zero_ok: f.zeroA }, { id: 2, name: 'B', zero_ok: true }] });
      else if (fr.op === 'ping') send({ op: 'pong', t_page: fr.t_page, t: core() });
      else if (fr.op === 'take') { f.owner = fr.client; ack(); } else if (fr.op === 'give') { f.owner = null; ack(); }
      else if (fr.op === 'goto') { f.tgt[fr.id] = fr.deg; ack(); }
      else if (fr.op === 'gains') send({ op: 'ack', seq: fr.seq, ok: true, why: '', applied: { kp: Math.min(fr.kp ?? 5, 15), kd: fr.kd ?? 0.2, ki: fr.ki ?? 8, ff_mA: 100, imax_mA: 800 } });
      else if (fr.op === 'settle') { ack(); f.settleUntil = Date.now() + (opts.settleMs || 1500); send({ op: 'event', kind: 'settle', id: 1, phase: 'waiting', n: ++n }); }
      else if (fr.seq) ack();
    });
    ws.onClose(() => { f.closed++; clearInterval(iv); });
  });
  f.ops = (...names) => f.rx.filter((x) => names.includes(x.op));
  return f;
}

// the fake wall bridge (:8824): /status moves the drums toward the last goto, /cmd records the command words
async function fakeWall(p) {
  const w = { cmds: [], a: 0, b: 0, ta: 0, tb: 0, sp: 20, last: Date.now() };
  const step = () => { const n = Date.now(), dt = (n - w.last) / 1000; w.last = n; const mv = (x, t) => x + Math.max(-w.sp * dt, Math.min(w.sp * dt, t - x)); w.a = mv(w.a, w.ta); w.b = mv(w.b, w.tb); };
  await p.route(/:8824\/status/, (r) => { step(); r.fulfill({ headers: { 'access-control-allow-origin': '*' }, json: { online: true, ago: 0.2, ip: '1.2.3.4', word: 'RUNNING', lines: [], status: { fw: 'x', v: 0, a: { deg: w.a, to: w.ta, ma: 40, c: -1, swing: 150, word: 'HOLDING', speed: 10 }, b: { deg: w.b, to: w.tb, ma: 38, c: -1, swing: 150, word: 'HOLDING', speed: 10 } } } }); });
  await p.route(/:8824\/cmd/, (r) => { const c = new URL(r.request().url()).searchParams.get('c'); w.cmds.push(c); let m = c.match(/^(a |b )?goto (-?\d+)/); if (m) { if (m[1] !== 'b ') w.ta = +m[2]; if (m[1] !== 'a ') w.tb = +m[2]; } m = c.match(/^(a |b )?speed (\d+)/); if (m) w.sp = +m[2]; r.fulfill({ body: '{}' }); });
  return w;
}

// the page's controls, as a person uses them
const ui = (p) => ({
  live: async () => { await p.click('#mode [data-m=live]'); await p.waitForTimeout(1500); },
  sim: async () => { await p.click('#mode [data-m=sim]'); await p.waitForTimeout(500); },
  colour: () => p.$eval('#mode [data-m=live]', (x) => (x.dataset.s || 'plain')),
  why: () => p.$eval('#mode [data-m=live]', (x) => x.title),
  stopShown: () => p.$eval('#stopbtn', (x) => !x.hidden),
  arm: async () => { await p.click('.hw [data-arm]'); await p.waitForTimeout(500); },
  pos: async (v, w = 'ab') => { await p.fill(`.hw .dial[data-d="p${w}"] [data-n]`, String(v)); await p.dispatchEvent(`.hw .dial[data-d="p${w}"] [data-n]`, 'change'); },   // w: 'a' | 'b' | 'ab', the three go-to sliders
  go: async (w = 'ab') => { await p.click(`.hw [data-goto="${w}"]`); await p.waitForTimeout(400); },
  key: async (sel, v) => { await p.fill('.lk ' + sel, String(v)); await p.dispatchEvent('.lk ' + sel, 'change'); },
});

module.exports = { HOST, SIM, check, done, open, fakeCore, fakeWall, ui, results };
