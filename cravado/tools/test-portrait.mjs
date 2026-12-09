// test-portrait.mjs · the battery for cravado's portrait page and rabisco as its paper (2026-10-27, after Edson's 8 iPad tests).
//
//   node --experimental-websocket studio/cravado/tools/test-portrait.mjs        (cravado :8874 and rabisco :8880 must be up)
//   SCHEME=https node --experimental-websocket studio/cravado/tools/test-portrait.mjs   (the same over https: both ports answer both)
//
// Drives a headless Chrome at the 12.9" iPad's portrait size (1024 × 1366) through every screen, asserts what each one must show,
// and records every page error. Read-only on the projects: it never sends a measurement, a capture or a drawing to a session.
// The one write is a note test in rabisco: it makes a sheet named zz-test-*, and deletes it at the end.
// Headless Chrome on this Mac never fires animation frames, so motion and rabisco's queued redraws are not tested here.

import { spawn } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const HOST = 'edsons-macbook-pro.local', SCHEME = process.env.SCHEME || 'http', CR = `${SCHEME}://${HOST}:8874`, RB = `${SCHEME}://${HOST}:8880`;   // SCHEME=https tests the home-screen app's way in
const CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', PORT = 9441;
const SHEETS = '/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/rascunho/sheets';
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const results = []; let errors = [];
const ok = (name, cond, detail = '') => { results.push({ name, pass: !!cond, detail }); console.log(`${cond ? 'PASS' : 'FAIL'}  ${name}${detail ? '  · ' + detail : ''}`); };

const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'cravado-test-'));
const chrome = spawn(CHROME, ['--headless=new', `--remote-debugging-port=${PORT}`, '--hide-scrollbars', '--window-size=1024,1366',
  '--use-angle=swiftshader', '--enable-unsafe-swiftshader', `--user-data-dir=${prof}`, 'about:blank'], { stdio: 'ignore' });
let ws, id = 0;
async function connect() {
  for (let i = 0; i < 40; i++) { try { const l = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json(); const p = l.find((t) => t.type === 'page'); if (p) { ws = new WebSocket(p.webSocketDebuggerUrl); break; } } catch {} await wait(250); }
  await new Promise((r) => ws.onopen = r);
  ws.addEventListener('message', (m) => { const d = JSON.parse(m.data);
    if (d.method === 'Runtime.exceptionThrown') errors.push(d.params.exceptionDetails.exception?.description?.split('\n')[0] || d.params.exceptionDetails.text);
    if (d.method === 'Runtime.consoleAPICalled' && d.params.type === 'error') errors.push(d.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 200));
    if (d.method === 'Log.entryAdded' && d.params.entry.level === 'error' && !/favicon|oraculo\.json/.test(d.params.entry.url || '')) errors.push(d.params.entry.text + ' ' + (d.params.entry.url || '')); });
  await call('Runtime.enable'); await call('Log.enable'); await call('Page.enable');
}
const call = (method, params = {}) => new Promise((res) => { const i = ++id; const h = (m) => { const d = JSON.parse(m.data); if (d.id === i) { ws.removeEventListener('message', h); res(d.result); } }; ws.addEventListener('message', h); ws.send(JSON.stringify({ id: i, method, params })); });
async function ev(expr) { const r = await call('Runtime.evaluate', { expression: `(async () => { ${expr} })()`, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) return { __err: r.exceptionDetails.exception?.description || r.exceptionDetails.text }; return r.result.value; }
async function go(url, ms = 7000) { errors = []; await call('Page.navigate', { url }); await wait(ms); }
async function hash(h, ms = 5000) { await ev(`location.hash = ${JSON.stringify(h)}`); await wait(ms); }
const until = (cond, ms = 15000) => ev(`for (let i = 0; i < ${ms / 250}; i++) { if (${cond}) return true; await new Promise((r) => setTimeout(r, 250)); } return false;`);
// a missing drawing (/api/figure 404) is expected: the page shows the part's 3d instead
const noErrors = (where) => { const e = errors.filter((x) => !/ResizeObserver loop/.test(x) && !/\/api\/figure\?/.test(x)); ok(`${where}: no page errors`, !e.length, e.slice(0, 3).join(' | ')); errors = []; };
const vis = (sel) => `(() => { const e = document.querySelector(${JSON.stringify(sel)}); if (!e) return false; const s = getComputedStyle(e); return s.display !== 'none' && s.visibility !== 'hidden' && e.getBoundingClientRect().width > 0; })()`;

try {
  await connect();
  // ———————————————————————————————————————————— cravado
  await go(`${CR}/`, 8000);
  ok('main address opens the portrait page', await ev(`return location.pathname === '/v2/' && !!document.getElementById('rabisco')`));
  ok('old portrait.html forwards', await (async () => { await go(`${CR}/v2/portrait.html#/p/ipad-wedge`, 8000); return ev(`return location.pathname === '/v2/' && location.hash === '#/p/ipad-wedge'`); })());
  await hash('#/', 4000);
  const home = await ev(`return { projects: document.querySelectorAll('.cols > div:first-child .row').length, studio: document.querySelectorAll('#slist .row').length,
    fold: ${vis('#fold')}, views: ${vis('#views')}, lang: ${vis('#lang')}, crumb: document.getElementById('crumb').textContent }`);
  ok('home lists projects and studio parts', home.projects > 0 && home.studio > 0, `${home.projects} projects · ${home.studio} studio parts`);
  ok('home shows no panel, views or language switch', !home.fold && !home.views && !home.lang);
  ok('home: "1 assembly" is singular', await ev(`return ![...document.querySelectorAll('.sub')].some((e) => /\\b1 assemblies/.test(e.textContent))`));
  noErrors('home');

  await hash('#/p/band-bench', 8000);
  const proj = await ev(`return { crumb: document.getElementById('crumb').textContent, ver: !!document.querySelector('#crumb .ver'), iframe: !!document.querySelector('#q3d.on iframe'),
    parts: document.querySelectorAll('#side .row').length, views: [...document.querySelectorAll('#views button')].map((b) => b.textContent).join(','), fold: ${vis('#fold')}, lang: ${vis('#lang')} }`);
  ok('project: bar shows the project and its version', proj.ver && proj.crumb.replace(/[›\s]/g, '').length > 3 && !/^cravado/.test(proj.crumb.trim()), proj.crumb);   // names change (band-bench became sunrise/sunset 04:10)
  ok('project: 3d viewer and parts panel', proj.iframe && proj.parts > 0, `${proj.parts} rows`);
  ok('project: views are 3d and 2d only (sim left cravado)', proj.views === '3d,2d', proj.views);
  ok('project: panel switch shown, language switch hidden', proj.fold && !proj.lang);
  ok('project: the 3d viewer has its layers and keys', await until(`(() => { const d = document.querySelector('#q3d iframe')?.contentDocument; return d && d.querySelectorAll('.cv-layers button').length > 0 && d.querySelectorAll('.cv-row button').length === 10; })()`, 25000));
  noErrors('project 3d');

  // the viewer's layer taps: hide · alone · back (a layer hidden before stays hidden)
  const cyc = await ev(`const d = document.querySelector('#q3d iframe').contentDocument, bs = () => [...d.querySelectorAll('.cv-layers button')], st = () => bs().map((b) => b.classList.contains('off') ? 0 : 1).join('');
    const out = [st()]; bs()[2].click(); out.push(st()); bs()[0].click(); out.push(st()); bs()[0].click(); out.push(st()); bs()[0].click(); out.push(st()); bs()[2].click(); return out;`);
  ok('3d layers: hide, alone, back, earlier hidden stays hidden', Array.isArray(cyc) && cyc[1][2] === '0' && cyc[2][0] === '0' && /^10*$/.test(cyc[3]) && cyc[4] === cyc[1], Array.isArray(cyc) ? cyc.join(' > ') : JSON.stringify(cyc));

  // versions
  await ev(`document.querySelector('.ver').click()`); await wait(800);
  const vp = await ev(`return { on: document.getElementById('verpanel').classList.contains('on'), majors: document.querySelectorAll('.vmaj').length, rows: document.querySelectorAll('.vrow').length, cur: document.querySelectorAll('.vrow.current').length, newline: !!document.querySelector('.vnew') }`);
  ok('version panel opens with groups and one current', vp.on && vp.majors >= 2 && vp.rows > 0 && vp.cur === 1, JSON.stringify(vp));
  ok('version panel has no "new version" line', !vp.newline);
  const other = await ev(`const r = [...document.querySelectorAll('.vrow')].find((x) => !x.classList.contains('current')); if (!r) return null; const f = r.dataset.v; r.click(); return f;`);
  await wait(6000);
  ok('viewing another version shows "viewing" and "make current"', other && await ev(`return !!document.querySelector('.viewing') && !!document.querySelector('.mkcur') && location.hash.includes(${JSON.stringify('/a/' + other)})`), other);
  ok('a tap outside closes the version panel', await ev(`document.querySelector('.ver').click(); await new Promise((r) => setTimeout(r, 400)); document.getElementById('side').dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); await new Promise((r) => setTimeout(r, 400)); return !document.getElementById('verpanel').classList.contains('on')`));
  ok('panel folds and unfolds', await ev(`const w = document.getElementById('work'); document.getElementById('fold').click(); const a = w.classList.contains('folded'); document.getElementById('fold').click(); return a && !w.classList.contains('folded')`));
  noErrors('versions');

  // 2d
  await hash('#/p/ipad-wedge/a/copper/v/2d', 7000);
  const f2 = await ev(`const s = document.querySelector('#q2d svg'); return { svg: !!s, vb: s && s.getAttribute('viewBox'), cap: document.querySelector('#q2d .cap2')?.textContent, layers: document.querySelectorAll('#side .lay').length, names: [...document.querySelectorAll('#side .lay span')].map((x) => x.textContent) }`);
  ok('2d: the copper flat pattern drawn from its file', f2.svg && /flat\.svg/.test(f2.cap || ''), f2.cap);
  ok('2d: layers named by meaning', f2.layers >= 2 && f2.names.includes('cut') && f2.names.includes('bend'), f2.names.join(', '));
  const pan = await ev(`const p = document.getElementById('q2d'), s = p.querySelector('svg'), v0 = s.getAttribute('viewBox');
    const P = (t, x, y) => p.dispatchEvent(new PointerEvent(t, { clientX: x, clientY: y, pointerId: 3, pointerType: 'mouse', bubbles: true, cancelable: true }));
    P('pointerdown', 300, 300); P('pointermove', 360, 330); P('pointerup', 360, 330); const v1 = s.getAttribute('viewBox');
    p.dispatchEvent(new WheelEvent('wheel', { deltaX: 0, deltaY: 30, clientX: 300, clientY: 300, bubbles: true, cancelable: true })); const v2 = s.getAttribute('viewBox');
    p.dispatchEvent(new WheelEvent('wheel', { deltaY: 10, ctrlKey: true, clientX: 300, clientY: 300, bubbles: true, cancelable: true })); const v3 = s.getAttribute('viewBox');
    const w = (v) => +v.split(' ')[2]; return { drag: v1 !== v0 && w(v1) === w(v0), scroll: v2 !== v1 && w(v2) === w(v1), pinch: w(v3) !== w(v2) };`);
  ok('2d: drag pans, two-finger scroll pans, pinch zooms', pan.drag && pan.scroll && pan.pinch, JSON.stringify(pan));
  ok('2d: a layer toggles', await ev(`const l = document.querySelector('#side .lay'); l.click(); const off = l.classList.contains('off'); l.click(); return off && !l.classList.contains('off')`));
  await hash('#/p/band-bench/a/proto3a/v/2d', 6000);
  ok('2d: a version with no cut parts says so', await ev(`return /no cut or engraved parts/.test(document.querySelector('#q2d .none')?.textContent || '')`));
  noErrors('2d');

  // a part: the sheet over the list, its measures
  await hash('#/p/ipad-wedge/a/copper/v/3d', 7000);
  await ev(`document.querySelector('#side .row[data-go*="/part/"]').click()`); await wait(4500);
  const pt = await ev(`const pp = document.getElementById('ppanel'); return { pp: !!pp, under: document.querySelectorAll('#side > .row').length, sq: !!pp?.querySelector('.ptop .sq'), rows: pp?.querySelectorAll('.mrow').length, open: pp?.querySelectorAll('.mh .label')[0]?.textContent, lang: ${vis('#lang')} }`);
  ok('part: its sheet lies over the parts list', pt.pp && pt.under > 0, `${pt.under} rows under`);
  ok('part: status square by its name, measures listed', pt.sq && pt.rows > 0, `${pt.rows} measures · ${pt.open}`);
  ok('part: language switch not in the bar', !pt.lang);
  ok('part: no measure listed twice among the open ones', await ev(`const pp = document.getElementById('ppanel'), seen = new Set(); let dup = false; let inOpen = true;
    for (const el of pp.querySelector('.mlist').children) { if (el.classList.contains('mh') && !/to measure|a medir/i.test(el.textContent)) inOpen = false; if (inOpen && el.classList.contains('mrow')) { const k = el.dataset.go; if (seen.has(k)) dup = true; seen.add(k); } } return !dup;`));
  // a measure
  await ev(`document.querySelector('#ppanel .mrow').click()`); await wait(4500);
  const ms = await ev(`const m = document.getElementById('measure'); return { m: !!m, fig: !!m?.querySelector('img.fig[src], iframe.fig'), q: m?.querySelector('.q')?.textContent, pad: m?.querySelectorAll('.pad button').length, opts: m?.querySelectorAll('.opts button').length, lng: m?.querySelector('.lng')?.textContent, close: !!m?.querySelector('.close svg') }`);
  ok('measure: opens over the stage with its drawing (or the 3d) and the question', ms.m && ms.fig && ms.q, ms.q);
  ok('measure: keypad or choices, PT switch, ">" back', (ms.pad === 12 || ms.opts > 0) && ms.lng === 'PT' && ms.close, JSON.stringify({ pad: ms.pad, opts: ms.opts, lng: ms.lng }));
  ok('measure: English until asked, Portuguese when asked', await ev(`const q0 = document.querySelector('#measure .q').textContent; document.querySelector('#measure .lng').click(); await new Promise((r) => setTimeout(r, 3500));
    const q1 = document.querySelector('#measure .q').textContent, l = document.querySelector('#measure .lng').textContent; document.querySelector('#measure .lng').click(); await new Promise((r) => setTimeout(r, 3500)); return q0 !== q1 && l === 'EN';`));
  ok('measure: typing fills the value, ok wakes', await ev(`const pad = document.querySelector('#measure .pad'); if (!pad) return 'choice';
    ['6','.','4'].forEach((k) => document.querySelector('#measure .pad [data-k="' + k + '"]').click()); const v = document.querySelector('#measure .val').textContent, okb = document.querySelector('#measure .vrow2 .ok');
    ['⌫','⌫','⌫'].forEach(() => document.querySelector('#measure .pad [data-k="⌫"]').click()); return /6\\.4/.test(v) && !okb.disabled;`));
  ok('the two ">" arrows sit on one line', await ev(`const a = document.querySelector('#measure .close svg').getBoundingClientRect(), b = document.querySelector('#ppanel .pback svg').getBoundingClientRect(); return Math.abs(a.top - b.top) < 1.5`));
  await ev(`document.querySelector('#measure .close').click()`); await wait(2500);
  ok('measure: ">" closes it, the part stays', await ev(`return !document.getElementById('measure') && !!document.getElementById('ppanel')`));
  await ev(`document.querySelector('#ppanel .pback').click()`); await wait(2500);
  ok('part: ">" returns to the parts list', await ev(`return !document.getElementById('ppanel') && /\\/v\\/3d$/.test(location.hash)`));
  ok('bar: the project name leads to the parts list', await ev(`location.hash = '#/p/ipad-wedge/a/copper/v/3d/part/copper%20sheet%20(formed)'; await new Promise((r) => setTimeout(r, 4500)); document.querySelector('#crumb .go').click(); await new Promise((r) => setTimeout(r, 3000)); return /\\/v\\/3d$/.test(location.hash) && !document.getElementById('ppanel')`));
  noErrors('part and measure');

  // a choice question in Portuguese, a studio part, a measure with no drawing
  await hash('#/s/apple-pencil-2/d/' + encodeURIComponent('apple-pencil-2:which'), 6000);
  ok('studio part: its name in the bar, its list headed "measures"', await ev(`return /Pencil/.test(document.getElementById('crumb').textContent) && [...document.querySelectorAll('.mh .label')].some((l) => /measures/i.test(l.textContent))`));
  ok('choice in Portuguese: choices, source and value translate', await ev(`document.querySelector('#measure .lng').click(); await new Promise((r) => setTimeout(r, 3500));
    const t = document.getElementById('measure').textContent; const r = /2ª geração/.test(t) && /(suposto|medido por mim)/.test(t) && /agora/.test(t); document.querySelector('#measure .lng').click(); await new Promise((r) => setTimeout(r, 3000)); return r;`));
  await hash('#/s/commarker-b6-shield/d/' + encodeURIComponent('commarker-b6-shield:sheet_t'), 7000);
  ok('a measure with no drawing shows the part in 3d, not an empty frame', await ev(`const m = document.getElementById('measure'); return !!m?.querySelector('iframe.fig') || !!m?.querySelector('img.fig[src]')`));
  await hash('#/p/nope-project', 3000);
  ok('an unknown project falls back to home', await ev(`return !!document.querySelector('.cols')`));
  await hash('#/p/ipad-wedge/a/copper/v/3d/part/no-such-part', 6000);
  ok('an unknown part falls back to the parts list', await ev(`return !document.getElementById('ppanel') && document.querySelectorAll('#side .row').length > 0`));
  noErrors('studio, choice, fallbacks');

  // capture (the shade and the box; nothing is sent)
  await hash('#/p/ipad-wedge/a/copper/v/3d', 7000);
  const cap = await ev(`document.getElementById('capture').click(); const sh = document.getElementById('shade'); const on = sh.classList.contains('on');
    const P = (t, x, y) => sh.dispatchEvent(new PointerEvent(t, { clientX: x, clientY: y, pointerId: 9, bubbles: true }));
    P('pointerdown', 150, 150); P('pointermove', 400, 380); const box = document.querySelector('#shade .box span').textContent;
    P('pointerup', 152, 152); /* a tap leaves */ await new Promise((r) => setTimeout(r, 300)); return { on, box, left: !sh.classList.contains('on') };`);
  ok('capture: arms, draws a sized box, a tap leaves', cap.on && /250 × 230/.test(cap.box) && cap.left, JSON.stringify(cap));
  noErrors('capture');

  // ———————————————————————————————————————————— rabisco
  await go(`${RB}/`, 7000);
  const rb = await ev(`const order = [...document.querySelectorAll('#left .ctl')].map((e) => e.id).join(','); return { order, night: !!document.querySelector('#nightbtn svg .fill'), notes: !!document.querySelector('#notebtn svg .bub'),
    eraser: !!document.querySelector('.tool[data-tool="eraser"] svg'), stroke: getComputedStyle(document.querySelector('#undo svg')).strokeWidth, send: ${vis('#sendgroup')}, colours: document.querySelectorAll('#colours .quick').length, more: ${vis('#more')} }`);
  ok('rabisco: the row in its order, night after fit', rb.order === 'undo,redo,aidbtn,fitbtn,nightbtn', rb.order);
  ok('rabisco: the shared glyphs (yin yang, notes, eraser) at 1.5', rb.night && rb.notes && rb.eraser && rb.stroke === '1.5px', JSON.stringify({ stroke: rb.stroke }));
  ok('rabisco: five colours, the full list, send in the row', rb.colours === 5 && rb.more && rb.send);
  ok('rabisco: the hidden session list takes no touch', await ev(`const it = document.querySelector('#sessions .item'); return !it || getComputedStyle(it).pointerEvents === 'none'`));
  noErrors('rabisco day');

  await go(`${RB}/?night=1&send=top`, 7000);
  const nt = await ev(`const c = document.getElementById('paper'); const px = [...c.getContext('2d').getImageData(200, 200, 1, 1).data];
    return { night: document.documentElement.hasAttribute('data-night'), top: document.documentElement.hasAttribute('data-send-top'), px, filter: getComputedStyle(c).filter,
      dots: [...document.querySelectorAll('#colours .quick')].map((e) => getComputedStyle(e).color), sendTop: document.getElementById('sendgroup').getBoundingClientRect().top }`);
  ok('rabisco night: paper is white under the inversion = black on screen', nt.night && nt.px.slice(0, 3).join() === '255,255,255' && /invert/.test(nt.filter), nt.px.join());
  ok('rabisco night: the inks are the night twins (white first)', nt.dots[0] === 'rgb(232, 228, 220)', nt.dots.join(' '));
  ok('rabisco in cravado: send at the top', nt.top && nt.sendTop < 60, String(nt.sendTop));
  ok('rabisco: the session list opens downward and hides the reply card', await ev(`document.getElementById('session').dispatchEvent(new PointerEvent('pointerup', { bubbles: true })); await new Promise((r) => setTimeout(r, 400));
    const s = document.getElementById('sessions'), r = document.getElementById('reply'); const res = s.classList.contains('on') && (!r || getComputedStyle(r).visibility === 'hidden');
    document.getElementById('session').dispatchEvent(new PointerEvent('pointerup', { bubbles: true })); return res;`));
  noErrors('rabisco night');

  // notes: arm, place, type, kept with the sheet on the Mac (a zz-test sheet, deleted after)
  await go(`${RB}/`, 7000);
  const note = await ev(`window.rascunho.state.sheetId = 'zz-test-' + Date.now(); const sid = window.rascunho.state.sheetId;
    const P = (el, t, x, y) => el.dispatchEvent(new PointerEvent(t, { clientX: x, clientY: y, pointerId: 7, pointerType: 'touch', bubbles: true, cancelable: true }));
    const b = document.getElementById('notebtn'), r = b.getBoundingClientRect(); P(b, 'pointerdown', r.x + 20, r.y + 20); P(b, 'pointerup', r.x + 20, r.y + 20);
    const armed = b.classList.contains('on'); P(document.getElementById('paper'), 'pointerdown', 400, 500); await new Promise((z) => setTimeout(z, 300));
    const ta = document.querySelector('.ncard textarea'); ta.value = 'battery'; ta.dispatchEvent(new Event('input')); await new Promise((z) => setTimeout(z, 1500));
    const meta = await (await fetch('/sheet?sheet=' + sid)).json(); const mic = !!document.querySelector('.ncard .mic'); document.querySelector('.ncard [data-a=done]').dispatchEvent(new PointerEvent('pointerup', { bubbles: true }));
    return { sid, armed, pins: document.querySelectorAll('.npin').length, saved: (meta.notes || [])[0]?.text, mic };`);
  ok('notes: tap arms, tap places, the card (with its mic) opens, the note is kept with the sheet', note.armed && note.pins === 1 && note.saved === 'battery' && note.mic, JSON.stringify(note));
  if (note.sid && /^zz-test-/.test(note.sid)) fs.rmSync(path.join(SHEETS, note.sid), { recursive: true, force: true });
  ok('notes: the test sheet is removed', !fs.existsSync(path.join(SHEETS, note.sid || 'x')));
  ok('rabisco: the gallery hides notes and the reply card', await ev(`document.getElementById('gridbtn').dispatchEvent(new PointerEvent('pointerup', { bubbles: true })); await new Promise((r) => setTimeout(r, 1200));
    const r = document.getElementById('reply'); return getComputedStyle(document.getElementById('notebtn')).display === 'none' && (!r || getComputedStyle(r).display === 'none');`));
  noErrors('rabisco notes and gallery');
} catch (e) { ok('the battery ran to the end', false, e.message); }
finally {
  const failed = results.filter((r) => !r.pass);
  console.log(`\n${results.length - failed.length} / ${results.length} pass`);
  try { chrome.kill(); } catch {} await wait(800); try { fs.rmSync(prof, { recursive: true, force: true }); } catch {}
  process.exit(failed.length ? 1 : 0);
}
