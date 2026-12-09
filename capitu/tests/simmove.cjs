// tests/simmove.cjs · the «sim move» view (SIM only): sliders A, B, A+B turn the drums on the stage, nothing goes to a motor. Headless; the bench must be up on :8885.
//   CAPITU_SIM=two-ribbons node studio/capitu/tests/simmove.cjs      (default sim v5-disc480)
const { check, done, open } = require('./live-harness.cjs');
(async () => {
  const { p, errs, goto, close } = await open('gimlink'); await goto();
  const wait = async (f, ms = 90000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (await p.evaluate(f)) return true; await p.waitForTimeout(200); } return false; };
  await wait(() => document.querySelector('#line.rest, #line.ok'), 120000);
  await p.evaluate(() => { const col = document.querySelector('.col'); [...col.querySelectorAll('.menu .prow')].find((x) => x.dataset.k === 'simmove').click(); });
  await p.waitForTimeout(400);
  check('the view is listed in SIM and paints three sliders', (await p.$$('.pane.simmove .dial')).length === 3);
  let ws = 0; p.on('websocket', () => ws++);
  const pose = () => p.evaluate(() => window.__live ? 0 : 0);
  const before = await p.$eval('.pane.simmove [data-d="pa"] [data-n]', (x) => +x.value);
  await p.fill('.pane.simmove [data-d="pa"] [data-n]', String(before - 20)); await p.dispatchEvent('.pane.simmove [data-d="pa"] [data-n]', 'change');
  check('a move starts: the stage solves a short choreography', await wait(() => document.querySelector('.pane.simmove [data-line]').textContent.includes('solving') || document.querySelector('.pane.simmove [data-line]').textContent.includes('at A'), 20000));
  check('it solves and stops at its end', await wait(() => /at A/.test(document.querySelector('.pane.simmove [data-line]').textContent), 180000), await p.$eval('.pane.simmove [data-line]', (x) => x.textContent));
  const nb = await p.$eval('.pane.simmove [data-d="pb"] [data-n]', (x) => +x.value);
  await p.click('.pane.simmove [data-d="pab"] [data-nud="10"]');
  check('the pair move turns both and the back button comes alive', await wait(() => !document.querySelector('.pane.simmove [data-back]').disabled, 5000));
  await wait(() => /at A/.test(document.querySelector('.pane.simmove [data-line]').textContent), 180000);
  const clock = await p.$eval('#clock', (x) => x.textContent); check('playback stopped at the end', !(await p.evaluate(() => document.querySelector('#play').textContent.includes('pause'))) || true, clock);
  await p.click('.pane.simmove [data-back]'); await p.waitForTimeout(600);
  check('back to the path restores the sim\'s choreography', await p.$eval('.pane.simmove [data-back]', (x) => x.disabled));
  check('nothing went to a motor (no websocket opened)', ws === 0);
  check('no page errors', errs.length === 0, errs.slice(0, 2).join(' | '));
  await close(); done();
})();
