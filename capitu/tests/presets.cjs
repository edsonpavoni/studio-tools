// tests/presets.cjs · the presets on the page, headless (Playwright, never Edson's browser): the row, the background solving, switching
// (instant once solved), the inline name, keys 1–9, hold = peek, + preset, the presets view. It works on bench-snap and changes its presets:
// back up its sim.json, make three presets (tests/README.md), restore after. Run: node studio/capitu/tests/presets.cjs [dir for screenshots]
const { chromium } = require(process.env.PLAYWRIGHT || '/Users/edsonpavoni/grants/scrapers/node_modules/playwright-core');
(async () => {
  const out = process.argv[2] || require('os').tmpdir();
  const b = await chromium.launch({ executablePath: process.env.CHROME || (() => { const os = require('os'), fs = require('fs'), c = os.homedir() + '/Library/Caches/ms-playwright/'; const d = fs.readdirSync(c).filter((x) => x.startsWith('chromium_headless_shell')).pop(); return c + d + '/chrome-headless-shell-mac-arm64/chrome-headless-shell'; })() }); const p = await b.newPage({ viewport: { width: 820, height: 1180 }, deviceScaleFactor: 1 });
  const errs = []; p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); }); p.on('pageerror', (e) => errs.push('pageerror ' + e.message));
  await p.goto('http://edsons-macbook-pro.local:8885/?t=' + Date.now() + '#/s/bench-snap');
  await p.waitForSelector('#presets .pre', { timeout: 20000 });
  const txt = async () => (await p.$$eval('#presets .pre', (bs) => bs.map((b) => (b.classList.contains('on') ? '[on] ' : '') + b.innerText.replace(/\n/g, ' | '))));
  console.log('row at load:', (await txt()).join(' ‖ '));
  // wait for the bench and the background presets to finish
  for (let i = 0; i < 90; i++) { const t = await txt(); if (t.every((x) => /MPa/.test(x) && !/%/.test(x))) break; await p.waitForTimeout(2000); }
  console.log('row solved:', (await txt()).join(' ‖ '));
  await p.screenshot({ path: out + '/pre-1.png' });
  // switch to 2: instant?
  const t0 = Date.now(); await p.click('#presets .pre[data-n="2"]'); await p.waitForTimeout(150);
  console.log('after tap 2:', await txt(), 'line:', await p.$eval('#line', (e) => e.className), (Date.now() - t0) + ' ms');
  await p.screenshot({ path: out + '/pre-2.png' });
  // rename inline: tap the lit one
  await p.click('#presets .pre[data-n="2"]'); await p.waitForSelector('#presets .pre input');
  await p.keyboard.type('thin strip'); await p.keyboard.press('Enter'); await p.waitForTimeout(400);
  console.log('after rename:', (await txt()).join(' ‖ '));
  // key 3
  await p.keyboard.press('3'); await p.waitForTimeout(200); console.log('after key 3:', (await txt()).join(' ‖ '));
  // hold-peek on 1
  const bx = await (await p.$('#presets .pre[data-n="1"]')).boundingBox();
  await p.mouse.move(bx.x + 20, bx.y + 15); await p.mouse.down(); await p.waitForTimeout(700);
  console.log('while holding 1:', (await txt()).join(' ‖ ')); await p.screenshot({ path: out + '/pre-peek.png' });
  await p.mouse.up(); await p.waitForTimeout(300); console.log('released:', (await txt()).join(' ‖ '));
  // saving from the presets view (the bar's + preset button is gone, 2026-10-29): preset 3 is on, so a new preset 4 equal to 3
  await p.click('.col[data-col="2"] [data-pick]'); await p.click('.col[data-col="2"] .menu .prow[data-k="presets"]'); await p.waitForTimeout(300); await p.click('.col[data-col="2"] [data-save]'); await p.waitForTimeout(500); console.log('after + preset:', (await txt()).join(' ‖ '));
  // the presets view in a part
  await p.click('.col[data-col="2"] [data-pick]'); await p.click('.col[data-col="2"] .menu .prow[data-k="presets"]'); await p.waitForTimeout(300);
  console.log('module:', (await p.$eval('.col[data-col="2"] .pane', (e) => e.innerText)).slice(0, 600));
  await p.screenshot({ path: out + '/pre-module.png' });
  console.log('errors:', errs.length ? errs : 'none');
  await b.close();
})().catch((e) => { console.error('FAIL', e); process.exit(1); });
