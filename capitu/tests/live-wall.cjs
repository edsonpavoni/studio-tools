// tests/live-wall.cjs · LIVE over the WALL BRIDGE (:8824, whole-degree commands) against a FAKE bridge, headless (live-harness.cjs), and the sim driven from the keyframes.
// The wall bridge is the legacy transport (ss's server.py gim); GimLink is the default, see live-fake.cjs. No motor is involved.
//   node studio/capitu/tests/live-wall.cjs        (the bench must be up on :8885)
const { check, done, open, fakeWall, ui } = require('./live-harness.cjs');
(async () => {
  const { p, errs, goto, close } = await open('bridge'), wall = await fakeWall(p), u = ui(p);
  await goto(); await u.live();
  check('wall bridge: the LIVE word is green and STOP shows', (await u.colour()) === 'ok' && (await u.stopShown()), await u.why());
  await u.arm(); await u.pos(150); await u.go();
  check('a go-to of 150° goes out as `goto 35` (the window), with its speed first', JSON.stringify(wall.cmds.slice(-2)) === '["speed 10","goto 110"]', JSON.stringify(wall.cmds.slice(-2)));
  // a path of two steps from the desk, the second beyond the window
  await p.click('.hw [data-tab=path]'); await p.click('.hw [data-rec]'); await p.fill('.hw .stp[data-i="0"] [data-f=a]', '10'); await p.dispatchEvent('.hw .stp[data-i="0"] [data-f=a]', 'change');
  await p.click('.hw [data-blank]'); for (const [f, v] of [['a', 112], ['dwell', 0]]) { await p.fill(`.hw .stp[data-i="1"] [data-f=${f}]`, String(v)); await p.dispatchEvent(`.hw .stp[data-i="1"] [data-f=${f}]`, 'change'); }
  wall.cmds.length = 0; await p.click('.hw [data-play]'); await p.waitForTimeout(14000);   // 10 → 110° at 10°/s
  check('a path runs to its end and its out-of-window step is held to 110', /done/.test(await p.$eval('.hw [data-prun]', (x) => x.textContent)) && wall.cmds.some((c) => c === 'a goto 110') && !wall.cmds.some((c) => /goto 112/.test(c)), JSON.stringify(wall.cmds));
  wall.cmds.length = 0; await p.click('.hw [data-release]'); await p.click('#stopbtn'); await p.waitForTimeout(300);
  check('release → `release`, STOP → `pause`', JSON.stringify(wall.cmds) === '["release","pause"]', JSON.stringify(wall.cmds));
  // keyframes: the sim is solved from the keys, the shell's timeline holds them, a tap on a key's line opens it
  await p.click('.lk [data-rec]'); await u.key('[data-head]', 3); await u.key('[data-n="a"]', 30); await u.key('[data-n="b"]', 30); await u.key('[data-head]', 6); await u.key('[data-n="a"]', 0); await u.key('[data-n="b"]', 0); await p.click('.lk [data-rec]'); await u.key('[data-head]', 0);
  await p.waitForFunction(() => /ok|rest/.test(document.querySelector('#line').className), null, { timeout: 90000 }); await p.waitForTimeout(500);
  check('the sim is solved from the keys (the line rests, the clock says keys)', /keys/.test(await p.$eval('#clock', (x) => x.innerText)), await p.$eval('#clock', (x) => x.innerText));
  const tlb = await p.$eval('#tl', (c) => { const r = c.getBoundingClientRect(); return { x: r.left, y: r.top, w: r.width }; });
  await p.mouse.click(tlb.x + tlb.w * 3 / 6, tlb.y + 20); await p.waitForTimeout(400);
  check('a tap on a key\'s red line on the shell timeline opens that key', /time/.test(await p.$eval('.lk [data-selrow]', (x) => x.innerText)));
  await u.sim(); check('back in SIM: the sim\'s own choreography returns, no STOP', !(await u.stopShown()) && !/keys/.test(await p.$eval('#clock', (x) => x.innerText)), await p.$eval('#clock', (x) => x.innerText));
  check('no page errors', errs.length === 0, errs.join(' | ')); await close(); done();
})();
