// tests/live-fake.cjs · LIVE over GimLink against a FAKE core, headless (live-harness.cjs): the page's own controls and what it sends. It proves the page's behaviour and framing,
// not the board's: for the real thing see live-board.cjs, and trilha's gimlink_mock.py as the reference client. No motor is involved.
//   node studio/capitu/tests/live-fake.cjs        (the bench must be up on :8885)
const { check, done, open, fakeCore, ui } = require('./live-harness.cjs');
(async () => {
  // 1 · connect, take, jog, the window, a streamed timeline, STOP / release / give, unlink, leaving LIVE
  {
    const { p, errs, goto, close } = await open('gimlink'), core = await fakeCore(p), u = ui(p);
    await goto(); check('SIM: no live strip, no STOP, LIVE word plain', !(await p.$('#live')) && !(await u.stopShown()) && (await u.colour()) === 'plain');
    await u.live(); check('LIVE: the word is green and says how it is connected', (await u.colour()) === 'ok' && /connected via usb/.test(await u.why()), await u.why());
    check('STOP shows in the top bar with a connection', await u.stopShown());
    await u.arm(); const take = core.ops('take')[0]; check('take & arm sends take with the page\'s client name', !!take && /^capitu-/.test(take.client) && (await p.$eval('.hw [data-arm]', (x) => x.innerText)) === 'lock', take && take.client);
    core.rx.length = 0; await p.fill('.hw [data-d="kp"] [data-n]', '9.5'); await p.dispatchEvent('.hw [data-d="kp"] [data-n]', 'change'); await p.fill('.hw [data-d="kd"] [data-n]', '0.35'); await p.dispatchEvent('.hw [data-d="kd"] [data-n]', 'change'); await p.click('.hw [data-send="hold"]'); await p.waitForTimeout(300);
    const gn = core.ops('gains'); check('set hold: one gains per drum with kp 9.5, kd 0.35, ki 8', gn.length === 2 && gn.every((x) => x.kp === 9.5 && x.kd === 0.35 && x.ki === 8) && gn[0].id === 1 && gn[1].id === 2, JSON.stringify(gn.map((x) => [x.id, x.kp, x.kd, x.ki])));
    check('the core\'s answer is shown', /holds with kp 9.5/.test(await p.$eval('.hw [data-holdhelp]', (x) => x.textContent)));
    core.rx.length = 0;
    await u.pos(20); await u.go(); let g = core.ops('goto'); check('jog 20°: A 20, B −20 (B changes sign in the core)', g.length === 2 && g[0].id === 1 && g[0].deg === 20 && g[1].id === 2 && g[1].deg === -20, JSON.stringify(g.map((x) => [x.id, x.deg, x.dps])));
    core.rx.length = 0; await u.pos(50); await u.go(); g = core.ops('goto'); check('a go-to of 50° is held at 35 (the window)', g.length === 2 && g[0].deg === 35 && g[1].deg === -35, JSON.stringify(g.map((x) => x.deg)));
    // a timeline of 4 s: payout A, B 0 → 15 → 0, streamed as path points
    await p.fill('.lk [data-dur]', '4'); await p.dispatchEvent('.lk [data-dur]', 'change');
    await p.click('.lk [data-rec]'); await u.key('[data-head]', 2); await u.key('[data-n="a"]', 15); await u.key('[data-n="b"]', 15); await u.key('[data-head]', 4); await u.key('[data-n="a"]', 0); await u.key('[data-n="b"]', 0); await p.click('.lk [data-rec]');
    await u.key('[data-head]', 0); core.rx.length = 0; await p.click('.lk [data-play]'); await p.waitForTimeout(9000);
    const paths = core.ops('path'), p1 = paths.filter((x) => x.id === 1), p2 = paths.filter((x) => x.id === 2);
    check('timeline streams path frames, no seq, strictly increasing core times', paths.length > 20 && paths.every((x) => x.seq === undefined && x.pts.every((q, i) => i === 0 || q[0] > x.pts[i - 1][0])), `${paths.length} frames`);
    check('path points: B is the minus of A, positions fractional, speed signed', p1.length && p2.length && p1[10].pts.every((q, i) => q[1] === -p2[10].pts[i][1] && q[2] === -p2[10].pts[i][2]), JSON.stringify(p1[10].pts.slice(0, 2)));
    check('the timeline plays to its end by itself', /done/.test(await p.$eval('.lk [data-msg]', (x) => x.textContent)), await p.$eval('.lk [data-msg]', (x) => x.textContent));
    // the same timeline at ×2 plays in half the time with twice the feed-forward speed; at an absurd rate it is held to what the speed ceiling allows
    const pk = (ps) => Math.max(0, ...ps.flatMap((x) => x.pts.map((q) => Math.abs(q[2])))), pk1 = pk(p1);
    await u.key('[data-head]', 0); await p.fill('.lk [data-rate]', '2'); await p.dispatchEvent('.lk [data-rate]', 'change'); core.rx.length = 0; await p.click('.lk [data-play]'); await p.waitForTimeout(6500);
    const pk2 = pk(core.ops('path').filter((x) => x.id === 1));
    check('×2: done well inside the real 4 s + seek, feed-forward speed doubles', /done/.test(await p.$eval('.lk [data-msg]', (x) => x.textContent)) && pk2 > pk1 * 1.7 && pk2 < pk1 * 2.3, `${pk1} → ${pk2}`);
    await p.fill('.lk [data-rate]', '20'); await p.dispatchEvent('.lk [data-rate]', 'change'); await u.key('[data-head]', 0); core.rx.length = 0; await p.click('.lk [data-play]'); await p.waitForTimeout(1500);
    check('×20 is held to the ceiling and said so', /held to ×/.test(await p.$eval('.lk [data-msg]', (x) => x.textContent)) && pk(core.ops('path').filter((x) => x.id === 1)) <= 60.01, await p.$eval('.lk [data-msg]', (x) => x.textContent));
    await p.fill('.lk [data-rate]', '1'); await p.dispatchEvent('.lk [data-rate]', 'change');
    core.rx.length = 0; await p.click('#stopbtn'); await p.click('.hw [data-release]'); await p.click('.hw [data-back]'); await p.waitForTimeout(400);
    check('STOP → hold all, release → release all, hand back → give', JSON.stringify(core.ops('hold', 'release', 'give').map((x) => [x.op, x.id])) === '[["hold","all"],["release","all"],["give",null]]', JSON.stringify(core.ops('hold', 'release', 'give').map((x) => x.op)));
    await u.arm(); core.rx.length = 0; await p.click('.hw [data-link]'); await p.waitForTimeout(700);   // armed again (the piece had the motors after hand back)
    check('unlink: hold first, the socket closes, the word goes plain, STOP hides', core.ops('hold').length === 1 && core.closed === 1 && (await u.colour()) === 'plain' && !(await u.stopShown()));
    await p.waitForTimeout(3000); check('unlinked: it does not reconnect by itself', core.conns === 1, `${core.conns} connection(s)`);
    await p.click('.hw [data-link]'); await p.waitForTimeout(1500); check('link again reconnects and the word is green', core.conns === 2 && (await u.colour()) === 'ok');
    core.rx.length = 0; await u.sim(); check('leaving LIVE sends a hold before it lets go', core.ops('hold').length >= 1 && !(await u.stopShown()), JSON.stringify(core.ops('hold').map((x) => x.id)));
    check('no page errors', errs.length === 0, errs.join(' | ')); await close();
  }
  // 2 · a lost zero: the warning, take & arm then settle, no motion while the core settles
  {
    const { p, errs, goto, close } = await open('gimlink'), core = await fakeCore(p, { zeroLostA: true, settleMs: 1500 }), u = ui(p);
    await goto(); await u.live();
    check('zero lost: the LIVE word is red and says why', (await u.colour()) === 'bad' && /zero lost/.test(await u.why()), await u.why());
    check('the zero-lost line offers "take & arm, then settle"', /take & arm, then settle/.test(await p.$eval('.hw [data-stat]', (x) => x.innerText)));
    await p.click('.hw [data-settle2]'); await p.waitForTimeout(600); await p.click('.hw [data-settle2]'); await p.waitForTimeout(400);
    check('armed, the same button settles: settle all is sent', core.ops('settle').length === 1 && core.ops('settle')[0].id === 'all');
    const r1 = await p.evaluate(async () => { const m = await import('/live.js'); return { go: m.send('a goto 5'), settling: m.settling(), play: m.kfPlay({ dur: 5, loop: false, keys: { a: [{ t: 0, v: 3, ease: 'linear' }], b: [] } }, 0, 30) }; });
    check('during the settle: a goto and a play are refused', r1.settling && !r1.go && !r1.play, JSON.stringify(r1));
    await p.waitForTimeout(2600);
    const r2 = await p.evaluate(async () => { const m = await import('/live.js'); return { go: m.send('a goto 5'), settling: m.settling(), zero: m.GL.zero }; });
    check('after the settle: the zero is back and moves are accepted again', !r2.settling && r2.go && r2.zero.a && r2.zero.b, JSON.stringify(r2));
    check('no page errors', errs.length === 0, errs.join(' | ')); await close();
  }
  // 3 · the row above the stage holds timelines in LIVE (presets in SIM): new, switch by key, rename in place keeping the order
  {
    const { p, errs, goto, close } = await open('gimlink'), u = ui(p); await fakeCore(p);
    await goto(); const row = () => p.$$eval('#presets .pre', (bs) => bs.map((x) => (x.classList.contains('on') ? '[on] ' : '') + x.innerText.replace(/\n/g, ' | ')));
    const sim = (await row()).length; await u.live(); const r0 = await row();
    check('LIVE: the row holds timelines and a + timeline tile (SIM held presets)', sim >= 1 && r0.length === 2 && /timeline 1/.test(r0[0]) && /\+ timeline/.test(r0[1]), JSON.stringify(r0));
    await p.click('#presets .pre.add'); await p.waitForTimeout(400); await p.keyboard.press('1'); await p.waitForTimeout(400);
    await p.click('#presets .pre.on'); await p.waitForTimeout(200); await p.keyboard.type('night walk'); await p.keyboard.press('Enter'); await p.waitForTimeout(500);
    const r1 = await row(); check('+ adds a timeline, key 1 switches, a tap on the lit one renames it in place (order kept)', r1.length === 3 && /\[on\] 1 · night walk/.test(r1[1]) && /2 · timeline 2/.test(r1[0]), JSON.stringify(r1));
    await u.sim(); check('back in SIM: the presets row returns', (await row()).length === sim);
    check('no page errors', errs.length === 0, errs.join(' | ')); await close();
  }
  // 4 · over https the page speaks wss (the bridge's studio-certificate port, :8887) and everything else is the same
  {
    const { p, errs, goto, close } = await open('gimlink', true), core = await fakeCore(p), u = ui(p);
    await goto(); await u.live();
    check('https page: GimLink over wss on :8887', /^wss:\/\/.*:8887\/gimlink$/.test(core.url || '') && (await u.colour()) === 'ok', core.url);
    await u.arm(); await u.pos(10); await u.go(); check('https page: take and a go-to work as over http', core.ops('take').length === 1 && core.ops('goto').length === 2);
    check('no page errors', errs.length === 0, errs.join(' | ')); await close();
  }
  done();
})();
