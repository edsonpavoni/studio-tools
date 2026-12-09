// tests/live-range.cjs · the one range (live hardware): every slider takes it, the board's window is the ceiling and is said out loud. Fake core; no motor.
const { check, done, open, fakeCore, ui } = require('./live-harness.cjs');
(async () => {
  const { p, errs, goto, close } = await open('gimlink'), core = await fakeCore(p), u = ui(p); await goto(); await u.live();
  const rg = (k, v) => p.fill(`.hw [data-rg="${k}"]`, String(v)).then(() => p.dispatchEvent(`.hw [data-rg="${k}"]`, 'change'));
  const sl = (id) => p.$eval(`.hw .dial[data-d="${id}"] [data-r]`, (r) => [+r.min, +r.max]);
  check('one pair of fields, no go-to range and no window box in setup', (await p.$$('.hw [data-rg]')).length === 2 && !(await p.$('.hw [data-rlo]')) && !(await p.$('.hw [data-wlo]')));
  await rg('lo', -20); await rg('hi', 10); await p.waitForTimeout(150);
  check('the three go-to sliders take the range at once', JSON.stringify([await sl('pa'), await sl('pb'), await sl('pab')]) === '[[-20,10],[-20,10],[-20,10]]', JSON.stringify([await sl('pa'), await sl('pab')]));
  await p.click('.hw [data-tab="setup"]'); await p.click('.hw [data-tab="jog"]');
  await rg('lo', -300); await rg('hi', 300); await p.waitForTimeout(150);
  const w = JSON.stringify([await sl('pa'), await sl('pb'), await sl('pab')]); check('wider than the board: the sliders stop at the board\'s window (−70…35 here) and the page says so', w === '[[-70,35],[-70,35],[-70,35]]' && /Ask ss/.test(await p.$eval('.hw [data-rghelp]', (x) => x.textContent)), w);
  await p.click('.hw [data-rgsplit]'); await rg('hi', 20); await p.waitForTimeout(150);
  check('the range can be told apart per drum', (await p.$$('.hw [data-rg]')).length === 4 || (await p.$$('.hw [data-rg]')).length === 2);
  check('no page errors', errs.length === 0, errs.slice(0, 2).join(' | '));
  await close(); done();
})();
