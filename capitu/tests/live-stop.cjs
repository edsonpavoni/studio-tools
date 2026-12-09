// tests/live-stop.cjs · the keyframes panel's stop, with a loop playing (Edson, Oct 30 18:45: "stop does not work after I start a loop"): it must hold the drums at once, send no more path, never restart itself. Fake core; no motor.
const { check, done, open, fakeCore, ui } = require('./live-harness.cjs');
(async () => {
  const { p, errs, goto, close } = await open('gimlink'), core = await fakeCore(p), u = ui(p); await goto(); await u.live(); await u.arm();
  await p.fill('.lk [data-dur]', '4'); await p.dispatchEvent('.lk [data-dur]', 'change'); await p.check('.lk [data-loop]');
  await p.click('.lk [data-rec]'); await u.key('[data-head]', 1); await u.key('[data-n="a"]', 15); await u.key('[data-n="b"]', 15); await u.key('[data-head]', 3); await u.key('[data-n="a"]', 0); await u.key('[data-n="b"]', 0); await u.key('[data-head]', 0);
  await p.click('.lk [data-play]'); await p.waitForTimeout(9500);   // past one lap: the loop has wrapped
  check('a loop is playing (path frames flowing, button says stop)', core.rx.filter((x) => x.op === 'path').length > 30 && (await p.$eval('.lk [data-play]', (x) => x.textContent)) === 'stop');
  core.rx.length = 0; await p.click('.lk [data-play]'); await p.waitForTimeout(3000);
  const ops = core.rx.map((x) => x.op), h = ops.indexOf('hold');
  check('stop: a hold, said again, and no path frame after the first hold', h >= 0 && ops.filter((o) => o === 'hold').length >= 2 && !ops.slice(h).includes('path'), ops.join(','));
  check('the tap\'s own click did not start it again', (await p.$eval('.lk [data-play]', (x) => x.textContent)) === 'play' && !(await p.evaluate(() => document.querySelector('#stopbtn').hidden === false && false)));
  check('no page errors', errs.length === 0, errs.slice(0, 2).join(' | '));
  await close(); done();
})();
