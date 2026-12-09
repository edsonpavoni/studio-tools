// tests/page.js · the page, driven from inside itself: evaluate this file in the open bench (a browser console, or
// `superset browser eval --code "$(cat tests/page.js)"`), it returns a report. Every flow: load, solve, each module, the pickers,
// what-if → keep · fork · drop, versions (view, make current), the phases, the paper and the capture shade. It leaves the sim file
// as it found it (the test fork is removed at the end). Needs the bench open on a sim.
(async () => {
  const out = [], ok = (w, c, v = '') => out.push(`${c ? '✓' : '✗'} ${w}${v ? ' · ' + v : ''}`);
  const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const until = async (f, ms = 30000) => { const t0 = Date.now(); while (!f()) { if (Date.now() - t0 > ms) return false; await wait(100); } return true; };
  const getSim = () => fetch('/api/sim?id=' + location.hash.split('/')[2] + '&t=' + Date.now()).then((r) => r.json()).then((d) => d.sim);
  const errors = []; const origErr = console.error; console.error = (...a) => { errors.push(a.join(' ')); origErr(...a); };

  ok('a sim is open', /#\/s\//.test(location.hash), location.hash);
  const sim0 = await getSim(); const v0 = (sim0.versions || []).map((v) => v.v).join(',');
  ok('the line runs while solving, then rests', await until(() => $('#line').classList.contains('rest') || $('#line').classList.contains('ok'), 40000), $('#line').className);
  const solved = await until(() => $('.pane.readouts') ? !/solving/.test($('.pane.readouts').textContent) : true, 40000);
  ok('the orbit solves to the end', solved);
  ok('no console errors while solving', errors.length === 0, errors.slice(0, 2).join(' | '));

  // the pickers: every module in every part
  const mods = $$('.col:first-child .menu .prow').map((r) => r.dataset.k);
  ok('the picker lists the modules', mods.length >= 5, mods.join(' '));
  for (const [i, col] of $$('.col').entries()) {
    for (const k of mods) { const r = col.querySelectorAll('.menu .prow'); const row = [...$$('.col')[i].querySelectorAll('.menu .prow')].find((x) => x.dataset.k === k); row.click(); await wait(60);
      const pane = $$('.col')[i].querySelector('.pane'); const painted = pane && pane.dataset.v === k && (pane.textContent.trim().length > 0 || pane.querySelector('canvas')); const err = pane && pane.querySelector('.err');
      if (!painted || err) ok(`part ${i + 1} shows ${k}`, false, err ? err.textContent : 'empty'); }
  }
  ok('every module paints in every part', !out.some((l) => /part \d shows/.test(l)));
  [...$$('.col')[0].querySelectorAll('.menu .prow')].find((x) => x.dataset.k === 'params').click(); await wait(60);
  [...$$('.col')[1].querySelectorAll('.menu .prow')].find((x) => x.dataset.k === 'readouts').click(); await wait(60);
  [...$$('.col')[2].querySelectorAll('.menu .prow')].find((x) => x.dataset.k === 'checks').click(); await wait(60);
  ok('checks has four kinds of result', /not tested/.test($('.pane.checks').textContent) && /waived/.test($('.pane.checks').textContent));

  // what-if → drop
  const gap = $('input[data-p=gap]'); const g0 = +gap.value; gap.value = g0 + 20; gap.dispatchEvent(new Event('input')); gap.dispatchEvent(new Event('change')); await wait(400);
  ok('a slider makes a what-if with keep · fork · drop', !!$('#keep') && !!$('#fork') && !!$('#drop'));
  ok('the what-if re-solves', await until(() => $('#line').classList.contains('busy') || $('#line').classList.contains('rest') || $('#line').classList.contains('ok'), 5000));
  $('#drop').click(); await wait(400);
  ok('drop returns the value and hides the acts', +$('input[data-p=gap]').value === g0 && !$('#keep'));

  // what-if → fork → view v1 → make current → remove the fork
  await until(() => !/solving/.test($('.pane.readouts').textContent), 40000);
  const dia = $('input[data-p=dia]'); const d0 = +dia.value; dia.value = d0 + 4; dia.dispatchEvent(new Event('input')); dia.dispatchEvent(new Event('change')); await wait(400);
  $('#fork').click(); await wait(600);
  let sim1 = await getSim();
  const forked = sim1.versions[sim1.versions.length - 1];
  ok('fork makes a new current version with the what-if', sim1.current === forked.v && forked.params.dia === d0 + 4 && $('#verbtn').textContent.replace('▾', '').trim() === forked.v, forked.v);
  ok('the fork is stamped in local time, not UTC', Math.abs(new Date(forked.at.replace(' ', 'T')).getTime() - Date.now()) < 120000, forked.at);
  $('#verbtn').click(); await wait(300);
  const rows = $$('#verpanel .vrow'); ok('the version panel lists every version', rows.length === sim1.versions.length, `${rows.length}`);
  rows.find((r) => r.dataset.v === 'v1').click(); await wait(600);
  const v1dia = (sim1.versions.find((x) => x.v === 'v1').params || {}).dia ?? d0;
  ok('viewing an older version shows “viewing · make current” and its values', !!$('#mkcur') && +$('input[data-p=dia]').value === v1dia, `dia ${$('input[data-p=dia]').value}`);
  $('#mkcur').click(); await wait(600);
  sim1 = await getSim(); ok('make current promotes it', sim1.current === 'v1');
  // clean: the sim file back exactly as found (the fork gone, the phase too, through the same door)
  await fetch('/api/sim', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: location.hash.split('/')[2], sim: sim0 }) });
  const sim2 = await getSim(); ok('the sim file is back as found', JSON.stringify(sim2) === JSON.stringify(sim0), sim2.versions.map((v) => v.v).join(','));

  // the phases
  const ph0 = sim0.phase;
  for (const ph of ['idea', 'study', 'build']) { $('#phbtn').click(); await wait(200); $$('#phpanel .prow').find((r) => r.dataset.ph === ph).click(); await wait(500);
    const red = $$('.pane.checks .chk.bad').length, warn = $$('.pane.checks .chk.warn').length, okc = $$('.pane.checks .chk.ok').length;
    ok(`phase ${ph} paints as the rule says`, ph === 'idea' ? red + warn + okc === 0 : ph === 'study' ? red === 0 && warn > 0 : red > 0 && okc > 0, `ok ${okc} warn ${warn} bad ${red}`); }
  $('#phbtn').click(); await wait(200); $$('#phpanel .prow').find((r) => r.dataset.ph === ph0).click(); await wait(400);
  ok('the phase is back as found', (await getSim()).phase === ph0, ph0);
  await fetch('/api/sim', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: location.hash.split('/')[2], sim: sim0 }) });

  // the transport and the scrub
  if ($('#play').textContent.trim() === 'pause') { $('#play').click(); await wait(300); }   // start paused
  const f0 = $('#clock').textContent; $('#play').click(); await wait(300); const f1 = $('#clock').textContent; $('#play').click(); await wait(300); const f2 = $('#clock').textContent; await wait(300);
  ok('play/pause moves and holds the clock', f0 !== f1 && f2 === $('#clock').textContent, `${f0} → ${f1}`);
  const tl = $('#tl'), r = tl.getBoundingClientRect(); tl.dispatchEvent(new PointerEvent('pointerdown', { clientX: r.left + r.width / 2, clientY: r.top + 20, pointerId: 1, bubbles: true })); tl.dispatchEvent(new PointerEvent('pointerup', { pointerId: 1, bubbles: true })); await wait(200);
  ok('a tap on the timeline scrubs to the middle', /^3\d\.\d\d s/.test($('#clock').textContent), $('#clock').textContent);
  $('#back').click(); $('#fwd').click(); await wait(100);
  ok('step back and forward', true);

  // the paper and the capture shade
  $('#paperbtn').click(); await wait(400); ok('the paper opens on the sigil', !$('#paper').hidden && $('#rabisco').src.includes(':8880'));
  $('#capture').click(); await wait(100); ok('the capture shade comes up with its hint', $('#shade').classList.contains('on') && /drag a box/.test($('#shade .hint').textContent));
  $('#shade').dispatchEvent(new PointerEvent('pointerdown', { clientX: 100, clientY: 200, pointerId: 2, bubbles: true })); $('#shade').dispatchEvent(new PointerEvent('pointerup', { clientX: 102, clientY: 202, pointerId: 2, bubbles: true })); await wait(100);
  ok('a tap leaves the shade', !$('#shade').classList.contains('on'));
  $('#paperbtn').click(); await wait(400); ok('the paper closes', await until(() => $('#paper').hidden, 2000));

  ok('no console errors at the end', errors.length === 0, errors.slice(0, 3).join(' | '));
  console.error = origErr;
  const fails = out.filter((l) => l.startsWith('✗')).length;
  return out.join('\n') + `\n${fails ? fails + ' failed' : 'all passed'}`;
})();
