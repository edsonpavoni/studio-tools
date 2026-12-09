// modules/livekeys.js · Live Keyframes: timelines of keyframes for the two drums, played on the real mechanism.
// Move the head, set values, they become keys (REC), play and the values are interpolated between them (linear · ease in · ease out · in/out).
// A timeline is {name, dur, lo, hi, loop, keys: {a: [{t, v, ease}], b: [...]}}, kept in the browser for now (where they live is open).
// The player is live.js (kfPlay): it sends a goto every 200 ms for the pose a quarter-second ahead, with the speed the slope needs up to your ceiling.
// ease is the segment arriving at a key: in = slow start, out = slow end. The bridge takes whole degrees, so the path steps by 1 °.
let drag = null, lastSend = 0, scrubSpd = false;
const EASES = [['linear', 'linear'], ['in', 'ease in'], ['out', 'ease out'], ['inout', 'in / out']];
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

export default {
  id: 'livekeys', name: 'live keyframes', live: null,
  paint(el, ctx) {
    const { esc, fit, DPR, css, hw } = ctx, KS = hw.keys, save = hw.keysSave, mk = hw.newTimeline, tl = () => KS.list[KS.cur], sample = hw.sample;

    const q = (s) => el.querySelector(s), qa = (s) => el.querySelectorAll(s);
    const val = (k) => { const v = sample(tl().keys[k], KS.head); return v == null ? (hw.last && hw.last.status ? hw.last.status[k].deg : 0) : v; };
    const real = (k) => (hw.last && hw.last.status ? Math.round(hw.last.status[k].deg) : null);
    const sorted = (k) => tl().keys[k].sort((x, y) => x.t - y.t);
    function setKey(k, t, v, ease) {   // a key at t (replacing one within 50 ms), kept in order
      const ks = tl().keys[k], at = ks.find((x) => Math.abs(x.t - t) < 0.05);
      v = hw.clamp(k, Math.round(v));
      if (at) { at.v = v; if (ease) at.ease = ease; KS.sel = { k, key: at }; } else { const key = { t: Math.round(t * 100) / 100, v, ease: ease || KS.ease }; ks.push(key); sorted(k); KS.sel = { k, key }; }
      save();
    }
    const fitLanes = (T) => { const a = hw.winOf('a'), b = hw.winOf('b'); T.lo = Math.min(a[0], b[0]); T.hi = Math.max(a[1], b[1]); return T; };   // the lanes and the sliders are the range, whatever it is now
    function preview(k) {   // the head moves the drums (only when asked, and armed): a goto at the ceiling's pace, at most 4 a second
      if (!KS.scrub || !hw.armed || hw.kf.on) return; const t = Date.now(); if (t - lastSend < 250) return; lastSend = t;
      const ks = k ? [k] : ['a', 'b']; for (const x of ks) { if (!tl().keys[x].length && k !== x) continue; if (!scrubSpd) hw.send(`${x} speed ${Math.min(KS.ceiling, 40)}`); hw.send(`${x} goto ${Math.round(val(x))}`); } scrubSpd = true;
    }

    function build() {
      el.innerHTML = `<div class="lk">
        <div class="lkrow fgrid lk1"><label class="fld s2"><span>timeline</span><select data-tl></select></label><label class="fld s2"><span>name</span><input type="text" data-name></label><label class="fld"><span>length s</span><input type="number" data-dur step="1"></label>
          <label class="ck"><input type="checkbox" data-loop> loop</label></div>
        <div class="lkrow"><button class="act quiet" data-new>new</button><button class="act quiet" data-dup>duplicate</button><button class="act quiet" data-del>delete</button></div>
        <div class="lkrow fgrid"><button class="act" data-play>play</button><button class="act quiet" data-start title="back to the start"><svg class="glyph" viewBox="0 0 24 24"><path d="M20 12H4.5M10.5 6l-6 6 6 6"/></svg></button><button class="act rec" data-rec>REC</button>
          <label class="fld"><span>head s</span><input type="number" data-head step="0.1"></label>
          <label class="fld"><span>speed ×</span><input type="number" data-rate step="0.01" min="0.01" max="20"></label><span class="nud"><button class="act quiet" data-rt="0.5">×½</button><button class="act quiet" data-rt="1">1:1</button><button class="act quiet" data-rt="2">×2</button></span></div>
        <div class="lkrow"><span class="help" data-ratehelp></span></div>
        <div class="lkrow"><button class="act quiet" data-export title="writes every timeline as JSON on the Mac, beside the band bench">export timelines</button><span class="help" data-exporthelp></span></div>
        <details class="lkrow"><summary>extremes of every timeline</summary><pre class="help" data-extremes style="white-space:pre-wrap"></pre></details>
        <div class="lkrow"><button class="act quiet" data-key>key both</button><button class="act quiet" data-grab>key from the drums</button></div>
        <div class="lkrow fgrid"><label class="ck"><input type="checkbox" data-scrub> the head moves the drums</label><label class="fld"><span>speed ceiling °/s</span><input type="number" data-ceil></label></div>
        <div class="lkrow"><span class="help" data-msg></span></div>
        <div class="lkrow vals">${['a', 'b'].map((k) => `<div class="lkv" data-v="${k}"><b>${k.toUpperCase()}</b><input type="number" data-n="${k}"><input type="range" data-r="${k}" min="-180" max="180" step="1"></div>`).join('')}</div>
        <div class="lkc"><canvas></canvas></div>
        <div class="lkrow selrow" data-selrow></div>
        <div class="lkrow"><label class="ck"><input type="checkbox" data-sync> the sim follows the keys</label></div>
        <div class="lkrow maprow">${['a', 'b'].map((k) => `<span class="mapg"><span>${k.toUpperCase()} in the sim =</span><button class="act quiet" data-sign="${k}"></button><span>payout +</span><input type="number" data-off="${k}" step="0.1" aria-label="${k.toUpperCase()} offset"></span>`).join('')}</div>
        <div class="lkrow"><span class="help">The sim counts absolute degrees; the firmware counts payout degrees. These two numbers per drum turn one into the other (the default is v3's sliders). The direction is confirmed (core + is CW from the front for both motors; core A = +payout, core B = −payout), so in core degrees both signs are − and the offset is the rest pose (44.3, −44.3); B's payout is minus its core angle, so it reads +. Re-measure the rest with the band on.</span></div></div>`;
      q('[data-tl]').onchange = (e) => { KS.cur = e.target.value; KS.sel = null; KS.head = 0; save(); update(); };
      q('[data-new]').onclick = () => { mk(); KS.sel = null; KS.head = 0; update(); };
      q('[data-dup]').onclick = () => { const c = JSON.parse(JSON.stringify(tl())); let i = 2; while (KS.list[c.name + ' ' + i]) i++; c.name += ' ' + i; KS.list[c.name] = c; KS.cur = c.name; save(); update(); };
      q('[data-del]').onclick = () => { delete KS.list[KS.cur]; const n = Object.keys(KS.list)[0]; if (n) KS.cur = n; else mk(); KS.sel = null; save(); update(); };
      q('[data-name]').onchange = (e) => { hw.renameTimeline(KS.cur, e.target.value.trim()); update(); };
      q('[data-dur]').onchange = (e) => { tl().dur = clamp(+e.target.value || 1, 1, 3600); save(); update(); };
      q('[data-loop]').onchange = (e) => { tl().loop = e.target.checked; save(); };
      q('[data-sync]').onchange = (e) => { KS.sync = e.target.checked; save(); };
      qa('[data-sign]').forEach((b) => b.onclick = () => { KS.map[b.dataset.sign].sign *= -1; save(); update(); });
      qa('[data-off]').forEach((i) => i.onchange = () => { KS.map[i.dataset.off].off = +i.value || 0; save(); });
      q('[data-ceil]').onchange = (e) => { KS.ceiling = clamp(Math.round(+e.target.value) || 60, 1, 360); save(); };
      q('[data-scrub]').onchange = (e) => { KS.scrub = e.target.checked; scrubSpd = false; save(); };
      q('[data-head]').onchange = (e) => { KS.head = clamp(+e.target.value || 0, 0, tl().dur); scrubSpd = false; preview(); update(); };
      q('[data-start]').onclick = () => { KS.head = 0; preview(); update(); };
      let stoppedAt = 0;   // stop acts on the touch itself (a click can be lost when the panel repaints under the finger) and the same tap's click must never start it again
      const stopNow = () => { stoppedAt = Date.now(); hw.kfStop('stopped', true); update(); };
      q('[data-play]').onpointerdown = (e) => { if (hw.kf.on) { e.preventDefault(); stopNow(); } };
      q('[data-play]').onclick = () => { if (hw.kf.on) stopNow(); else if (Date.now() - stoppedAt > 900) { hw.kfPlay(tl(), KS.head >= tl().dur - 0.05 ? 0 : KS.head, KS.ceiling, KS.rate || 1); update(); } };
      q('[data-rate]').onchange = (e) => { KS.rate = clamp(+e.target.value || 1, 0.01, 20); save(); update(); };
      el.querySelectorAll('[data-rt]').forEach((b) => b.onclick = () => { KS.rate = +b.dataset.rt; save(); update(); });
      q('[data-export]').onclick = async () => { const h = q('[data-exporthelp]'); h.textContent = 'writing…'; try { const r = await fetch('/api/timelines', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ timelines: KS.list, map: KS.map, ceiling: KS.ceiling }) }), j = await r.json(); h.textContent = j.ok ? `${j.count} timelines written to ${j.file}` : `not written: ${j.error || r.status}`; } catch (e) { h.textContent = 'not written: ' + e.message; } };
      q('[data-rec]').onclick = () => { KS.rec = !KS.rec; if (KS.rec) grab(); update(); };
      q('[data-key]').onclick = () => { for (const k of ['a', 'b']) setKey(k, KS.head, val(k)); update(); };
      q('[data-grab]').onclick = () => { grab(); update(); };
      for (const k of ['a', 'b']) {
        const n = q(`[data-n="${k}"]`), r = q(`[data-r="${k}"]`);
        const put = (v, send) => { v = hw.clamp(k, Math.round(+v || 0)); n.value = r.value = v; if (KS.rec) setKey(k, KS.head, v); if (send) preview(k); draw(); if (KS.rec) sels(); };
        n.onchange = () => put(n.value, true); r.oninput = () => put(r.value, true);
        r.onchange = () => { if (KS.scrub && hw.armed) { lastSend = 0; preview(k); } };
      }
      const cv = q('canvas'), W = () => cv.getBoundingClientRect(), L = 40;
      const tOf = (e) => clamp((e.clientX - W().left - L) / (W().width - L - 8) * Math.max(tl().dur, 1), 0, tl().dur);
      const hit = (e) => { const r = W(), lane = lanes(r.height); for (const k of ['a', 'b']) for (const key of tl().keys[k]) { const X = L + (r.width - L - 8) * key.t / tl().dur, Y = lane[k].y(key.v); if (Math.hypot(e.clientX - r.left - X, e.clientY - r.top - Y) < 12) return { k, key }; } const r2 = W(), X0 = e.clientX - r2.left; let best = null;
        for (const k of ['a', 'b']) for (const key of tl().keys[k]) { const dx = Math.abs(X0 - (L + (r2.width - L - 8) * key.t / tl().dur)); if (dx < 8 && (!best || dx < best.dx || (dx === best.dx && k === (e.clientY - r2.top < r2.height / 2 ? 'a' : 'b')))) best = { k, key, dx, line: true }; }
        return best; };
      cv.onpointerdown = (e) => { cv.setPointerCapture(e.pointerId); const h = hit(e); if (h) { KS.sel = h; drag = { ...h, moved: false }; } else { KS.sel = null; KS.head = Math.round(tOf(e) * 20) / 20; scrubSpd = false; drag = { head: true }; preview(); } update(); };
      cv.onpointermove = (e) => { if (!drag) return; const r = W(), lane = lanes(r.height);
        if (drag.head) { KS.head = Math.round(tOf(e) * 20) / 20; preview(); update(); return; }
        drag.moved = true; drag.key.t = Math.round(tOf(e) * 20) / 20; if (!drag.line) /* from the red line only the time moves */ drag.key.v = hw.clamp(drag.k, Math.round(lane[drag.k].inv(e.clientY - r.top))); sorted(drag.k); update(); };
      cv.onpointerup = () => { if (drag && !drag.head && drag.moved) save(); drag = null; };
    }
    function grab() {   // the drums' real angles become keys at the head
      for (const k of ['a', 'b']) { const v = real(k); if (v != null) setKey(k, KS.head, v); } }

    // ---- lanes: each drum a band; value → y
    function lanes(H) {
      const T = fitLanes(tl()), top = 6, bot = 22, h = (H - top - bot) / 2, o = {};
      ['a', 'b'].forEach((k, i) => { const y0 = top + i * h; o[k] = { y0, h, y: (v) => y0 + h - 4 - (h - 10) * (v - T.lo) / (T.hi - T.lo), inv: (y) => T.lo + (T.hi - T.lo) * (y0 + h - 4 - y) / (h - 10) }; });
      return o;
    }
    function draw() {
      const cv = q('canvas'), g = cv.getContext('2d'), c = css(), T = fitLanes(tl()), [W, H] = fit(cv), L = 40, R = 8, dur = Math.max(T.dur, 1);
      g.setTransform(DPR, 0, 0, DPR, 0, 0); g.clearRect(0, 0, W, H);
      const x = (t) => L + (W - L - R) * t / dur, lane = lanes(H);
      g.font = `10px ${c.mono}`; g.textBaseline = 'top';
      const step = [0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300].find((s) => dur / s <= 10) || 600;
      g.strokeStyle = c.rule; g.fillStyle = c.faint; g.lineWidth = 1; g.textAlign = 'center';
      for (let t = 0; t <= dur + 1e-6; t += step) { g.beginPath(); g.moveTo(x(t), 6); g.lineTo(x(t), H - 22); g.stroke(); g.fillText(`${t % 1 ? t.toFixed(1) : t} s`, x(t), H - 16); }
      const at = new Set(); for (const k of ['a', 'b']) for (const key of T.keys[k]) at.add(key.t);   // a red line for every key time, through both lanes: tap it to open the key
      for (const t of at) { const on = KS.sel && KS.sel.key.t === t; g.strokeStyle = c.bad; g.lineWidth = on ? 2 : 1; g.globalAlpha = on ? 1 : 0.65; g.beginPath(); g.moveTo(x(t), 6); g.lineTo(x(t), H - 22); g.stroke(); }
      g.globalAlpha = 1; g.lineWidth = 1;
      for (const k of ['a', 'b']) {
        const ln = lane[k]; g.strokeStyle = c.ruleStrong; g.beginPath(); g.moveTo(L, ln.y0 + ln.h); g.lineTo(W - R, ln.y0 + ln.h); g.stroke();
        g.fillStyle = c.fg; g.textAlign = 'left'; g.fillText(k.toUpperCase(), 6, ln.y0 + 4); g.fillStyle = c.faint; g.fillText(String(T.hi), 6, ln.y0 + 16); g.fillText(String(T.lo), 6, ln.y0 + ln.h - 14);
        if (T.lo < 0 && T.hi > 0) { g.strokeStyle = c.rule; g.beginPath(); g.moveTo(L, ln.y(0)); g.lineTo(W - R, ln.y(0)); g.stroke(); }
        // the drums' real angle during the last play, under the commanded line
        if (hw.kf.run && hw.hist.length) { g.strokeStyle = c.quiet; g.lineWidth = 1; g.beginPath(); let on = false; for (const s of hw.hist) { if (s.t < hw.kf.run.t0) continue; const t = hw.kf.run.base + (hw.kf.run.rate || 1) * (s.t - hw.kf.run.t0) / 1000; if (t > dur) break; const X = x(t), Y = ln.y(s[k][0]); on ? g.lineTo(X, Y) : g.moveTo(X, Y); on = true; } g.stroke(); }
        const keys = T.keys[k]; if (keys.length) {
          g.strokeStyle = c.fg; g.lineWidth = 1.6; g.beginPath(); for (let i = 0; i <= 240; i++) { const t = dur * i / 240, v = sample(keys, t); i ? g.lineTo(x(t), ln.y(v)) : g.moveTo(x(t), ln.y(v)); } g.stroke(); g.lineWidth = 1;
          for (const key of keys) { const X = x(key.t), Y = ln.y(key.v), on = KS.sel && KS.sel.key === key; g.beginPath(); g.moveTo(X, Y - 6); g.lineTo(X + 6, Y); g.lineTo(X, Y + 6); g.lineTo(X - 6, Y); g.closePath(); g.fillStyle = on ? c.fg : c.bg; g.strokeStyle = c.fg; g.fill(); g.stroke(); }
        }
      }
      const hd = hw.kf.on && hw.kf.phase === 'play' ? hw.kf.head : KS.head; g.strokeStyle = c.fg; g.beginPath(); g.moveTo(x(hd), 2); g.lineTo(x(hd), H - 22); g.stroke();
      g.fillStyle = c.fg; g.textAlign = hd > dur * 0.85 ? 'right' : 'left'; g.fillText(`${hd.toFixed(2)} s`, x(hd) + (hd > dur * 0.85 ? -4 : 4), 2);
    }
    function sels() {
      const row = q('[data-selrow]'), s = KS.sel && tl().keys[KS.sel.k].includes(KS.sel.key) ? KS.sel : null; if (!s) { KS.sel = null; row.innerHTML = '<span class="help">tap a key (the diamond or its red line) to edit it: its time, its value and the ease into it. Drag a key to move it. Tap anywhere else to move the head.</span>'; return; }
      row.classList.add('keyed'); row.innerHTML = `<b class="keyk">${s.k.toUpperCase()}</b><label class="fld"><span>time s</span><input type="number" data-st value="${s.key.t}" step="0.05"></label><label class="fld"><span>value °</span><input type="number" data-sv value="${s.key.v}"></label>
        <span class="seg">${EASES.map(([e, w]) => `<button data-e="${e}" class="${(s.key.ease || 'linear') === e ? 'on' : ''}">${w}</button>`).join('')}</span><button class="act quiet" data-kdel>delete key</button><span class="help">ease = the move arriving at this key</span>`;
      row.querySelector('[data-st]').onchange = (e) => { s.key.t = clamp(+e.target.value || 0, 0, 3600); sorted(s.k); save(); update(); };
      row.querySelector('[data-sv]').onchange = (e) => { s.key.v = hw.clamp(s.k, Math.round(+e.target.value)); save(); update(); };
      row.querySelectorAll('[data-e]').forEach((b) => b.onclick = () => { s.key.ease = b.dataset.e; KS.ease = b.dataset.e; save(); update(); });
      row.querySelector('[data-kdel]').onclick = () => { tl().keys[s.k].splice(tl().keys[s.k].indexOf(s.key), 1); KS.sel = null; save(); update(); };
    }
    let selSig = '';
    function update() {
      const T = fitLanes(tl()), kf = hw.kf, playing = kf.on, focus = document.activeElement;
      const sig = Object.keys(KS.list).join('|') + '#' + KS.cur; const sl = q('[data-tl]'); if (sl.dataset.sig !== sig) { sl.innerHTML = Object.keys(KS.list).map((n) => `<option ${n === KS.cur ? 'selected' : ''}>${esc(n)}</option>`).join(''); sl.dataset.sig = sig; }
      const set = (s, v) => { const i = q(s); if (i !== focus && i.value !== String(v)) i.value = v; };
      set('[data-rate]', KS.rate || 1);
      { const ex = q('[data-extremes]'), rng = (keys) => keys.length ? `${Math.round(Math.min(...keys.map((x) => x.v)) * 100) / 100} … ${Math.round(Math.max(...keys.map((x) => x.v)) * 100) / 100}` : 'no keys';   // key values, board payout degrees, against whichever zero was set when they were keyed (the page does not record it)
        ex.textContent = Object.values(KS.list).map((t) => `${t.name} · ${t.dur} s · A ${rng(t.keys.a)} · B ${rng(t.keys.b)}`).join('\n'); } set('[data-name]', T.name);
      { const rt = KS.rate || 1, mx = hw.kfMaxRate(T, KS.ceiling), fl = Math.floor(mx * 100) / 100, real = T.dur / rt, rh = q('[data-ratehelp]'); rh.className = 'help' + (rt > mx ? ' bad' : ''); rh.textContent = `plays in ${real >= 100 ? Math.round(real) : Math.round(real * 10) / 10} s` + (isFinite(mx) ? ` · fastest this timeline allows: ×${fl} (its steepest slope against the ${KS.ceiling} °/s ceiling)` : '') + (rt > mx ? ` · ×${rt} is held to ×${fl} when you play` : '') + '. The motors are told the same curve read faster or slower, with their speeds scaled. The current they need is not checked: a move that stalled slow may stall faster.'; } set('[data-dur]', T.dur); set('[data-ceil]', KS.ceiling);
      const hd = playing && kf.phase === 'play' ? kf.head : KS.head; if (playing) KS.head = hd; set('[data-head]', Math.round(hd * 100) / 100);
      q('[data-sync]').checked = KS.sync; for (const k of ['a', 'b']) { q(`[data-sign="${k}"]`).textContent = KS.map[k].sign < 0 ? '−' : '+'; set(`[data-off="${k}"]`, KS.map[k].off); }
      q('[data-loop]').checked = T.loop; q('[data-scrub]').checked = KS.scrub;
      for (const k of ['a', 'b']) { const v = Math.round(val(k)), r = q(`[data-r="${k}"]`); r.min = T.lo; r.max = T.hi; set(`[data-n="${k}"]`, v); if (r !== focus) r.value = v; }
      const pl = q('[data-play]'); pl.textContent = playing ? 'stop' : 'play'; pl.disabled = !hw.armed && !playing; pl.classList.toggle('on', playing);
      q('[data-rec]').classList.toggle('on', KS.rec);
      q('[data-grab]').disabled = !(hw.last && hw.last.status); q('[data-key]').disabled = false;
      q('[data-msg]').textContent = playing || kf.msg ? `${T.name} · ${kf.msg}` : (hw.on ? (hw.armed ? '' : 'locked: playing and the head moving the drums need the motors armed (in live hardware)') : 'switch to LIVE to play on the mechanism');
      draw();
      const ssig = KS.sel ? JSON.stringify(KS.sel.key) + KS.sel.k : ''; if (ssig !== selSig || !q('[data-selrow]').innerHTML) { selSig = ssig; sels(); }
    }
    if (!el.querySelector('.lk')) build();
    update();
  },
};
