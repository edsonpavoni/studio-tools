// modules/hardware.js · live hardware: the desk for the built sculpture (LIVE.md). Top to bottom: the device with its Link and ARM buttons · three go-to sliders (A, B, A + B) with
// their send mode · the current cap · the tabs jog / motion / path / setup · the board's log. GimLink only: the wall bridge is retired from the UI, so the piece's own programs
// (sweep, swing, film, loop, real, nights, soft, zero) are not here. Everything is prepared while locked; nothing is sent until the motors are armed (ARM = take). STOP lives in the
// top bar (app.js), never locked. Angles are payout degrees (core A, minus core B), every one held to the angle window (live-window.js). It talks only through ctx.hw (live.js).
const KEY = 'capitu.hw';
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
const ST = Object.assign({ tab: 'jog', target: 'both', send: 'go', path: [], moves: {}, loops: 1, bnc: { x: -30, y: 30, dwell: 1, loops: 0 }, range: { lo: -70, hi: 35 }, v: { pa: 0, pb: 0, pab: 0, spd: 10, cap: 600, kp: 5, kd: 0.2, ki: 8 } }, load());
ST.v = Object.assign({ pa: 0, pb: 0, pab: 0, spd: 10, cap: 600, kp: 5, kd: 0.2, ki: 8 }, ST.v);
const STEP = { kp: 0.1, kd: 0.01, ki: 0.5 };   // the hold's dials are fractional; the others whole numbers
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(ST)); } catch {} };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const TABS = ['jog', 'motion', 'path', 'setup'];
const POS = [['pa', 'a', 'A', 'drum A'], ['pb', 'b', 'B', 'drum B'], ['pab', 'ab', 'A + B', 'both drums']];   // slider id · drums · label · what it moves
let lastFollow = {};

export default {
  id: 'hardware', name: 'live hardware', live: null,
  paint(el, ctx) {
    const { esc, fmt, hw } = ctx;
    const sub = (sel) => el.querySelector(sel), subs = (sel) => el.querySelectorAll(sel), send = (c) => hw.send(c);
    const ks = () => (ST.target === 'both' ? ['a', 'b'] : [ST.target]), pre = () => (ST.target === 'both' ? '' : ST.target + ' ');
    const winOfDrums = (w) => { const a = hw.winOf('a'), b = hw.winOf('b'); return w === 'a' ? a : w === 'b' ? b : [Math.max(a[0], b[0]), Math.min(a[1], b[1])]; };
    const rangeOf = (id) => { if (id === 'spd') return [1, hw.speedMax]; if (id === 'cap') return [50, 800]; if (id === 'kp') return [0, 15]; if (id === 'kd') return [0, 1]; if (id === 'ki') return [0, 20]; return winOfDrums(id.slice(1)); };
    const val = (id) => ST.v[id];
    const motorOf = (k) => (hw.gl.motors || []).find((m) => m.name === k.toUpperCase());

    // ---- a dial: a number you type, nudges, a slider (the position ones carry ticks for where the drums are and where they were sent)
    function dialHTML(id, label, unit, nud, marks, go) {
      const nb = (list) => list.map((n) => `<button data-nud="${n}">${n > 0 ? '+' : '−'}${Math.abs(n)}</button>`).join('');
      return `<div class="dial" data-d="${id}"><div class="dline"><span class="dlabel">${label}</span><input type="number" data-n value="${val(id)}" inputmode="decimal"><span class="unit">${unit}</span>${go || ''}</div>
        <div class="trow"><span class="nud">${nb(nud.filter((n) => n < 0))}</span><div class="track"><input type="range" data-r step="${STEP[id] || 1}">${(marks || []).map((m) => `<i class="mk ${m.length > 1 ? 'to' : ''}" data-mk="${m}">${m.length > 1 ? '' : m.toUpperCase()}</i>`).join('')}</div><span class="nud">${nb(nud.filter((n) => n > 0))}</span></div></div>`;
    }
    const touched = {};
    function wireDial(id, use) {
      const root = sub(`.dial[data-d="${id}"]`), r = root.querySelector('[data-r]'), n = root.querySelector('[data-n]');
      const fit = () => { const [lo, hi] = rangeOf(id); r.min = lo; r.max = hi; const st = STEP[id] || 1; ST.v[id] = clamp(Math.round((+ST.v[id] || 0) / st) * st, lo, hi); ST.v[id] = +ST.v[id].toFixed(3); r.value = n.value = ST.v[id]; };
      const setV = (v) => { ST.v[id] = v; touched[id] = Date.now(); fit(); save(); };
      fit(); root._fit = fit;
      r.oninput = () => { setV(r.value); use('drag'); }; r.onchange = () => use('release');
      n.onchange = () => { setV(n.value); use('type'); };
      root.querySelectorAll('[data-nud]').forEach((b) => b.onclick = () => { setV(val(id) + +b.dataset.nud); use('nudge'); });
    }
    const fitAll = () => subs('.dial').forEach((d) => d._fit && d._fit());

    function build() {
      el.innerHTML = `<div class="hw">
        <div class="hwhead"><div class="dev"><b>GIM bench</b><small data-devline></small></div><button class="act" data-link title="drop the link to the hardware, or take it up again: while unlinked the page reads nothing and commands nothing">unlink</button><button class="act" data-arm>take & arm</button></div>
        <div class="hwhead2"><button class="act quiet" data-settle title="the core's settle: releases the drums, waits until they are still, zeroes at the rest pose, holds">settle</button><button class="act" data-release title="lets both drums turn freely: with the band on, they can drop or coast">release</button><button class="act quiet" data-back title="hand the motors back to the piece: it takes over from where the drums are and may move them">hand back</button></div>
        <div class="rangeblk"><div class="rgl"><span class="label">range</span><span class="help" data-rghelp></span></div><div class="fgrid" data-rgrows></div></div>
        <div class="help bad" data-guard hidden></div>
        <div class="help bad" data-relwarn hidden></div>
        <div class="hwstat" data-stat></div>
        <div class="gotos"><div class="gh"><span class="label">go to</span><div class="seg" data-sendmode>${[['go', 'on go'], ['release', 'on release'], ['follow', 'follow']].map(([k, w]) => `<button data-sm="${k}">${w}</button>`).join('')}</div></div>
          <div class="help" data-smhelp></div>
          ${POS.map(([id, w, L, what]) => dialHTML(id, `<b>${L}</b> <small data-dn="${w}">${what}</small>`, '°', [-10, -1, 1, 10], w === 'ab' ? ['a', 'b', 'ta', 'tb'] : [w, 't' + w], `<button class="act" data-goto="${w}">go to <b data-gv="${w}"></b>°</button>`)).join('')}
          ${dialHTML('cap', '<b>Current cap</b> <small>running, both drums</small>', 'mA', [-50, -10, 10, 50], null, '<button class="act" data-send="cap">set cap</button>')}<div class="help" data-caphelp></div>
          <div class="gh" style="margin-top:10px"><span class="label">hold</span><small class="quiet">how hard the motors keep the pose against the weight</small></div>
          ${dialHTML('kp', '<b>Stiffness</b> <small>kp · force per degree off</small>', 'A/rad', [-1, -0.1, 0.1, 1])}${dialHTML('kd', '<b>Damping</b> <small>kd · resists speed, calms swing</small>', 'A/(rad/s)', [-0.1, -0.01, 0.01, 0.1])}${dialHTML('ki', '<b>Sag removal</b> <small>ki · builds force against a steady load</small>', 'A/(rad·s)', [-5, -0.5, 0.5, 5], null, '<button class="act" data-send="hold">set hold</button>')}<div class="help" data-holdhelp>Stiffness lifts a heavy drum back to its pose; sag removal fixes what stiffness leaves; damping stops the bounce. Too much stiffness buzzes. The force limit above caps all three.</div>
        <div class="views hwtabs">${TABS.map((t) => `<button data-tab="${t}">${t}</button>`).join('')}</div>
        <div data-body></div>
        <span class="label">the board's log</span><div class="hwlog" data-log></div></div>`;
      sub('[data-link]').onclick = () => { hw.setLink(!hw.linked); update(); };
      sub('[data-arm]').onclick = () => { hw.arm(!hw.armed); update(); };
      sub('[data-back]').onclick = () => { hw.handBack(); update(); };
      sub('[data-settle]').onclick = () => { hw.settle(); update(); };
      sub('[data-release]').onclick = () => { send('release'); update(); };
      subs('[data-sm]').forEach((x) => x.onclick = () => { ST.send = x.dataset.sm; save(); update(); });
      for (const [id, w] of POS) wireDial(id, (how) => {
        sub(`[data-gv="${w}"]`).textContent = val(id);
        if (ST.send === 'follow' && how === 'drag') { const t = Date.now(); if (t - (lastFollow[w] || 0) > 250) { lastFollow[w] = t; send(`${w === 'ab' ? '' : w + ' '}goto ${val(id)}`); } }
        else if (ST.send !== 'go' && (how === 'release' || how === 'nudge' || how === 'type')) goPos(w);
      });
      for (const [id, w] of POS) { sub(`[data-gv="${w}"]`).textContent = val(id); sub(`[data-goto="${w}"]`).onclick = () => goPos(w); }
      rangeRows();
      wireDial('cap', () => {}); ['kp', 'kd', 'ki'].forEach((id) => wireDial(id, () => {}));
      sub('[data-send="hold"]').onclick = () => { const h = sub('[data-holdhelp]'); hw.setGains({ kp: val('kp'), kd: val('kd'), ki: val('ki') }, (k, f) => { if (!f.ok) h.textContent = `${k.toUpperCase()} refused: ${f.why}`; else if (f.applied) { const a = f.applied; h.textContent = `${k.toUpperCase()} holds with kp ${a.kp} · kd ${a.kd} · ki ${a.ki}` + (a.kp < val('kp') || a.kd < val('kd') || a.ki < val('ki') ? ' (the core held one to its limit)' : ''); } }); }; sub('[data-send="cap"]').onclick = () => send(`cap ${val('cap')}`);
      subs('[data-tab]').forEach((b) => b.onclick = () => { ST.tab = b.dataset.tab; save(); body(); update(); });
      body();
    }
    function goPos(w) { for (const id of w === 'ab' ? ['pa', 'pb', 'pab'] : ['p' + w, 'pab']) delete touched[id]; const p = w === 'ab' ? '' : w + ' '; send(`${p}speed ${val('spd')}`); send(`${p}goto ${val('p' + w)}`); }

    const targetSeg = () => `<div class="seg" data-target>${['both', 'a', 'b'].map((t) => `<button data-t="${t}">${t === 'both' ? 'A + B' : 'drum ' + t.toUpperCase()}</button>`).join('')}</div>`;
    const wireTarget = () => subs('[data-t]').forEach((b) => b.onclick = () => { ST.target = b.dataset.t; save(); update(); });
    const field = (label, attrs) => `<label class="fld"><span>${label}</span><input type="number" ${attrs}></label>`;

    function body() {
      const b = sub('[data-body]'); subs('[data-tab]').forEach((x) => x.classList.toggle('on', x.dataset.tab === ST.tab));
      if (ST.tab === 'jog') {
        b.innerHTML = `${dialHTML('spd', '<b>Speed</b> <small>for the go-to sliders</small>', '°/s', [-10, -1, 1, 10])}
          <div class="help">The three sliders move drum A, drum B, or both. The <i>range</i> fields next to <i>go to</i> shrink what they can reach (never past the angle window). The A and B ticks are where the drums are now; the small ticks are where they were sent. Speed applies to the next move; the core holds it to its own limit.</div>`;
        wireDial('spd', (how) => { if (ST.send !== 'go' && how !== 'drag') send(`speed ${val('spd')}`); });
      } else if (ST.tab === 'motion') {
        const bn = ST.bnc;
        b.innerHTML = `<div class="tabfor"><span class="label">for</span>${targetSeg()}</div>
          <div class="card"><span class="label">bounce between two points</span><div class="help">The selected drum(s) go to <i>x</i>, rest, go to <i>y</i>, rest, and again, at the jog tab's speed. Stops by itself if a drum does not arrive, is released or trips.</div>
          <div class="fgrid">${field('x °', `data-bx value="${bn.x}"`)}${field('y °', `data-by value="${bn.y}"`)}${field('rest s', `data-bd value="${bn.dwell}" step="0.5"`)}${field('laps (0 = until stop)', `data-bl value="${bn.loops}"`)}</div>
          <div class="row"><button class="act" data-bgo>bounce</button><span class="help" data-brun></span></div></div>`;
        wireTarget();
        const num = (s, f) => sub(s).onchange = (e) => { ST.bnc[f] = +e.target.value; save(); };
        num('[data-bx]', 'x'); num('[data-by]', 'y'); num('[data-bd]', 'dwell'); num('[data-bl]', 'loops');
        sub('[data-bgo]').onclick = () => { const o = ST.bnc, spd = val('spd'); const st = (v) => Object.fromEntries([...ks().map((k) => [k, hw.clamp(k, v)]), ['speed', spd], ['dwell', o.dwell]]); hw.play([st(o.x), st(o.y)], Math.max(0, Math.round(o.loops)), 'bounce'); update(); };
      } else if (ST.tab === 'path') {
        b.innerHTML = `<div class="tabfor"><span class="label">for</span>${targetSeg()}</div>
          <div class="help">Steps move one or both drums. Leave a cell empty to leave that drum where it is. <i>+ step here</i> records where the selected drum(s) are now, so you can move them by hand (released) or with the sliders and keep what you like.</div>
          <div class="row"><button class="act" data-rec>+ step here</button><button class="act quiet" data-blank>+ blank</button><button class="act" data-play>play</button>${field('laps (0 = until stop)', `data-pl value="${ST.loops}"`)}</div>
          <div class="help" data-prun></div><div data-steps></div>
          <div class="row mname"><label class="fld grow"><span>name this movement</span><input type="text" data-mname placeholder="a name"></label><button class="act quiet" data-msave>save</button><button class="act quiet" data-mclear>clear</button></div><div data-moves></div>`;
        wireTarget();
        const tbl = () => {
          sub('[data-steps]').innerHTML = ST.path.length ? `<div class="stp head"><span>#</span><span>A °</span><span>B °</span><span>°/s</span><span>rest s</span><span></span></div>` +
            ST.path.map((s, i) => `<div class="stp" data-i="${i}"><span>${i + 1}</span>${['a', 'b', 'speed', 'dwell'].map((f) => `<input type="number" data-f="${f}" value="${s[f] ?? ''}" inputmode="decimal">`).join('')}<button class="quiet" data-del>✕</button></div>`).join('') : '<p class="help">no steps yet.</p>';
          subs('.stp[data-i] input').forEach((inp) => inp.onchange = () => { const s = ST.path[+inp.closest('.stp').dataset.i]; s[inp.dataset.f] = inp.value === '' ? null : +inp.value; save(); });
          subs('[data-del]').forEach((x) => x.onclick = () => { ST.path.splice(+x.closest('.stp').dataset.i, 1); save(); tbl(); });
          const mv = Object.keys(ST.moves);
          sub('[data-moves]').innerHTML = mv.map((n) => `<div class="mv"><span class="w">${esc(n)}</span><span class="help">${ST.moves[n].length} steps</span><button class="quiet" data-load="${esc(n)}">load</button><button class="quiet" data-rm="${esc(n)}">delete</button></div>`).join('');
          subs('[data-load]').forEach((x) => x.onclick = () => { ST.path = JSON.parse(JSON.stringify(ST.moves[x.dataset.load])); save(); tbl(); });
          subs('[data-rm]').forEach((x) => x.onclick = () => { delete ST.moves[x.dataset.rm]; save(); tbl(); });
          update();
        };
        sub('[data-rec]').onclick = () => { const s = hw.last && hw.last.status; if (!s) return; const o = { a: null, b: null, speed: val('spd'), dwell: 1 }; ks().forEach((k) => { o[k] = Math.round(s[k].deg); }); ST.path.push(o); save(); tbl(); };
        sub('[data-blank]').onclick = () => { ST.path.push({ a: null, b: null, speed: val('spd'), dwell: 1 }); save(); tbl(); };
        sub('[data-pl]').onchange = (e) => { ST.loops = Math.max(0, Math.round(+e.target.value)); save(); };
        sub('[data-play]').onclick = () => { const st = ST.path.filter((s) => s.a != null || s.b != null).map((s) => ({ a: s.a, b: s.b, speed: s.speed, dwell: s.dwell || 0 })); hw.play(st, ST.loops, 'path'); update(); };
        sub('[data-msave]').onclick = () => { const n = sub('[data-mname]').value.trim(); if (!n || !ST.path.length) return; ST.moves[n] = JSON.parse(JSON.stringify(ST.path)); save(); tbl(); };
        sub('[data-mclear]').onclick = () => { ST.path = []; save(); tbl(); };
        tbl();
      } else {
        b.innerHTML = `<div class="tabfor"><span class="label">for</span>${targetSeg()}</div>
          <span class="label">modes</span><div class="seg wrapseg">${['hold', 'release', 'home'].map((c) => `<button data-cmd="${c}">${c}</button>`).join('')}</div>
          <div class="help">hold keeps the position. release lets the drum turn freely. home goes to 0.</div>`;
        wireTarget();
        subs('[data-cmd]').forEach((x) => x.onclick = () => send(`${pre()}${x.dataset.cmd}`));
      }
    }

    // ---- the one range: every control here (the go-to sliders, jog, bounce, paths, the keys and the head) is held to it, and it never passes the board's own window
    const same = () => hw.win.a[0] === hw.win.b[0] && hw.win.a[1] === hw.win.b[1];
    function rangeRows() {
      const rows = same() ? [['ab', 'a']] : [['a', 'a'], ['b', 'b']], box = sub('[data-rgrows]');
      box.innerHTML = rows.map(([w, k]) => `${field((w === 'ab' ? 'both drums · ' : w.toUpperCase() + ' · ') + 'from °', `data-rg="lo" data-k="${w}" value="${hw.win[k][0]}"`)}${field('to °', `data-rg="hi" data-k="${w}" value="${hw.win[k][1]}"`)}`).join('') + (same() ? '<button class="act quiet" data-rgsplit title="a different range for each drum">A / B apart</button>' : '<button class="act quiet" data-rgjoin title="one range for both: takes A\'s">both together</button>');
      box.querySelectorAll('[data-rg]').forEach((i) => i.onchange = () => {
        const ks = i.dataset.k === 'ab' ? ['a', 'b'] : [i.dataset.k], v = Math.round(+i.value), j = i.dataset.rg === 'lo' ? 0 : 1;
        for (const k of ks) { const w = hw.win[k].slice(); w[j] = clamp(v, -360, 360); if (w[0] < w[1]) hw.win[k] = w; }
        hw.win.auto = false; hw.winSave(); rangeRows(); fitAll(); mark(); update();
      });
      const sp = box.querySelector('[data-rgsplit]'), jn = box.querySelector('[data-rgjoin]');
      if (sp) sp.onclick = () => { hw.win.b = hw.win.a.slice(); hw.win.auto = false; hw.winSave(); rangeRows(); };   // (the same range, now editable apart)
      if (jn) jn.onclick = () => { hw.win.b = hw.win.a.slice(); hw.win.auto = false; hw.winSave(); rangeRows(); fitAll(); mark(); update(); };
    }
    function rangeHelp() {   // what holds now: the page's range inside the board's window, said out loud when the board is the one that cuts it
      const e = hw.env, cut = ['a', 'b'].filter((k) => e[k] && (hw.win[k][0] < e[k][0] || hw.win[k][1] > e[k][1]));
      const h = sub('[data-rghelp]'); h.classList.toggle('bad', !!cut.length);
      h.textContent = !e.a || !e.b ? 'the board\'s window is not known until it welcomes the link' : cut.length ? `the board's window is ${e.a[0]}…${e.a[1]}° (A) and ${e.b[0]}…${e.b[1]}° (B): the range stops there. Ask ss to raise it.` : `inside the board's window (${e.a[0]}…${e.a[1]}°)`;
    }

    // the sliders' ticks: where the drums are (letters) and where they were sent (small)
    function mark() {
      const s = hw.last && hw.last.status;
      for (const [id] of POS) {
        const root = sub(`.dial[data-d="${id}"]`); if (!root) continue; const r = root.querySelector('[data-r]'), lo = +r.min, hi = +r.max;
        root.querySelectorAll('[data-mk]').forEach((i) => { const m = i.dataset.mk, k = m.slice(-1), v = s && (m.length > 1 ? s[k].to : s[k].deg), f = (v - lo) / (hi - lo); i.hidden = v == null || !(f >= 0 && f <= 1) || !s; if (!i.hidden) i.style.left = `calc(8px + (100% - 16px) * ${f})`; });
      }
    }

    function update() {
      const s = hw.last, st = s && s.status, on = hw.on, run = hw.run, gl = hw.gl;
      const lk = sub('[data-link]'); lk.textContent = hw.linked ? 'unlink' : 'link'; lk.disabled = !on; lk.classList.toggle('on', !hw.linked);
      sub('[data-devline]').textContent = !on ? 'not in LIVE' : !hw.linked ? 'unlinked' : !hw.ok ? 'no connection' : `GimLink · ${gl.via || '?'} · ${gl.rtt < 1e8 ? gl.rtt + ' ms' : '—'} · ${gl.mine ? 'capitu has the motors' : gl.owner ? 'owned by ' + esc(String(gl.owner)) : 'the piece has the motors'}`;
      for (const k of ['a', 'b']) { const m = motorOf(k), d = sub(`[data-dn="${k}"]`); if (d && m) d.textContent = `drum ${k.toUpperCase()}${m.side ? ' · ' + m.side : ''}`; }
      sub('[data-stat]').innerHTML = !on ? '<p class="help">switch to LIVE in the bar to connect to the mechanism.</p>' : !hw.linked ? '<p class="help">unlinked: the page is not connected to the mechanism. Press link to connect again.</p>' : !hw.ok ? `<p class="help">no GimLink at ${esc(gl.where)}. ${esc(gl.err || '')} Start the bridge (from the 0000 AI folder): <span class="mono">${esc(gl.start)}</span>. Power first (15 V, then the XIAO).</p>`
        : !s.online ? '<p class="help">the bridge is up, the mechanism is not answering.</p>' : `<p class="help">${esc(s.word)}${gl.stopped ? ' · STOPPED' : ''} · angles are payout degrees (core A, minus core B)</p>`
          + (!gl.zero.a || !gl.zero.b ? '<p class="help bad">zero lost on ' + ['a', 'b'].filter((k) => !gl.zero[k]).join(' and ').toUpperCase() + ': moves are refused until a settle (it releases the drums, then zeroes at the rest pose). <button class="act" data-settle2>' + (hw.armed ? 'settle first' : 'take & arm, then settle') + '</button></p>' : '')
          + (gl.mine && hw.armed && st && /RELEASED/.test(st.a.word + ' ' + st.b.word) ? '<p class="help">armed, and the drums are free (released): press <b>go to</b> to engage and move them, or <b>hold</b> in the setup tab to hold them where they are.</p>' : '')
          + (gl.mine && !hw.armed ? '<p class="help">capitu has the motors but this page is locked: press <b>take & arm</b> to command them.</p>' : '')
          + (gl.orphaned && !gl.mine ? '<p class="help bad">orphaned: ' + esc(gl.ownerWhy || 'the owner was lost') + '. The drums hold and the piece stays paused. Take again to continue.</p>' : '')
          + (st && /STALLED|OVERSPEED|TOO_WARM|RESET/.test(st.a.word + ' ' + st.b.word) ? '<p class="help bad">a drum tripped: every move is refused until a settle clears it. <button class="act" data-settle2>' + (hw.armed ? 'settle to clear' : 'take & arm, then settle') + '</button></p>' : '')
          + (gl.settle ? `<p class="help">settle: ${esc(gl.settle)}</p>` : '');
      subs('[data-settle2]').forEach((s2) => { s2.onclick = () => { if (hw.armed) hw.settle(); else hw.arm(true); update(); }; });
      const sb = sub('[data-settle]'), bb = sub('[data-back]'); sb.disabled = !hw.armed; bb.disabled = !gl.mine;
      const sr = sub('[data-prun]'), br = sub('[data-brun]'), line = run.on || run.msg ? `${run.name ? run.name + ' · ' : ''}${run.msg}` : '';
      [sr, br].forEach((x) => { if (x) x.textContent = line; });
      const ab = sub('[data-arm]'); ab.textContent = hw.armed ? 'lock' : 'take & arm'; ab.classList.toggle('on', hw.armed); ab.disabled = !on || !hw.ok || !(s && s.online);
      sub('[data-release]').disabled = !hw.armed;
      { const NIGHT = -16, TOL = 5, rw = sub('[data-relwarn]'), away = s && hw.armed && ['a', 'b'].some((k) => s[k] && Math.abs(s[k].deg - NIGHT) > TOL);   // release is only safe at the night pose (−16/−16): away from it the band can drop (06:55, from −40). A warning, not a block (Edson, 07:10)
        rw.hidden = !away; if (away) rw.textContent = `The drums are not at the night pose (−16 / −16): release here lets the band drop.${s.a && s.b ? ` Now A ${Math.round(s.a.deg)}°, B ${Math.round(s.b.deg)}°.` : ''}`; }
      subs('[data-t]').forEach((b) => b.classList.toggle('on', b.dataset.t === ST.target));
      subs('[data-sm]').forEach((b) => b.classList.toggle('on', b.dataset.sm === ST.send));
      sub('[data-smhelp]').textContent = { go: 'Nothing moves until you press a go to button.', release: 'Moves when you let go of a slider, press a nudge or type a number.', follow: 'The drum follows the slider while you drag (four commands a second at most).' }[ST.send];
      sub('[data-caphelp]').textContent = hw.armed && hw.gl && hw.gl.capSent == null ? 'the core may still be at the piece\'s 400 mA after a power-up: press set cap, or big moves stall. ' + (val('cap') > 500 ? 'above 500 mA continuous: watch the heat.' : '') : val('cap') > 500 ? 'above the 500 mA continuous rating: watch the heat (the core holds it to its own limit)' : '';
      subs('[data-goto],[data-send],[data-cmd],[data-rec],[data-bgo]').forEach((b) => { b.disabled = !hw.armed || (b.matches('[data-rec]') && !st) || (hw.settling && !b.matches('[data-cmd="hold"],[data-cmd="release"]')); });
      const pl = sub('[data-play]'); if (pl) pl.disabled = !hw.armed || run.on;
      const bg = sub('[data-bgo]'); if (bg) bg.disabled = !hw.armed || run.on;
      subs('.stp[data-i]').forEach((r) => r.classList.toggle('now', run.on && run.name === 'path' && +r.dataset.i === run.i));
      const gd = gl.guard, gel = sub('[data-guard]'), fresh = gd && Date.now() - gd.at < 60000;   // the core let a drum go: said plainly for a minute, with the likely reason
      gel.hidden = !fresh; if (fresh) gel.textContent = `${new Date(gd.at).toTimeString().slice(0, 8)} · the core released ${gd.who ? 'drum ' + gd.who : 'a drum'}: ${gd.msg}.` + (/stalled/.test(gd.msg) ? ' The weight was more than the current cap could hold or lift: raise the cap or the hold, or take a lighter pose. The drum hangs where gravity left it.' : '');
      rangeHelp(); { const lo = sub('[data-rg="lo"]'), hi = sub('[data-rg="hi"]'); if (lo && hi && !lo.matches(':focus') && !hi.matches(':focus')) { const k = lo.dataset.k === 'b' ? 'b' : 'a'; if (+lo.value !== hw.win[k][0] || +hi.value !== hw.win[k][1]) rangeRows(); } }   // a welcome may have moved the range if (!sub('[data-rgrows] input:focus')) { const want = same() ? 1 : 2; if (subs('[data-rg]').length !== want * 2) rangeRows(); }
      if (st) for (const [id, w] of POS) {   // the knobs show where the drums are, unless a number was just set and not sent yet (10 s)
        if (touched[id] && Date.now() - touched[id] < 10000) continue; if (sub(`.dial[data-d="${id}"]`).contains(document.activeElement)) continue;
        const v = w === 'ab' ? (Math.abs(st.a.deg - st.b.deg) < 1.5 ? (st.a.deg + st.b.deg) / 2 : null) : st[w].deg; if (v != null) ST.v[id] = Math.round(v);
      }
      subs('.dial').forEach((d) => d._fit && !d.contains(document.activeElement) && d._fit());
      for (const [id, w] of POS) sub(`[data-gv="${w}"]`).textContent = val(id);   // the go-to button names the number on the knob   // the window or the core's envelope may have changed the reach
      mark();
      const lines = [...(s && s.lines ? s.lines : []), ...hw.sent.map((x) => `${new Date(x.at).toTimeString().slice(0, 8)} > ${x.c}  (from capitu)`)];
      sub('[data-log]').innerHTML = lines.slice(-12).map((l) => `<div>${esc(l)}</div>`).join('') || '<div>—</div>';
    }

    if (!el.querySelector('.hw')) build();   // built once (the sliders must survive the 4 Hz updates); the shell's own repaint clears el and rebuilds from ST
    update();
  },
};
