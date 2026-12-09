// modules/simmove.js · SIM only: turn drum A, drum B or both by hand and watch the strips respond. Nothing here reaches the motors.
// The sliders speak payout degrees like the hardware's; a move is a short choreography from the pose on the stage to the slider's pose
// (the shell builds it: ctx.simMove). The range is the sim's own choreography reach ±20° (ctx.simRange), not the hardware window., solved like any other, stopping at its end. The sim's own path comes back with «back to the path».
const POS = [['pa', 'a', 'A', 'drum A'], ['pb', 'b', 'B', 'drum B'], ['pab', 'ab', 'A + B', 'both drums']];
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

export default {
  id: 'simmove',
  name: 'sim move',
  live: 100,
  paint(el, ctx) {
    const { S, T, esc, fmt } = ctx;
    const win = (w) => { const a = ctx.simRange('a'), b = ctx.simRange('b'); return w === 'a' ? a : w === 'b' ? b : [Math.max(a[0], b[0]), Math.min(a[1], b[1])]; };
    const V = el._v || (el._v = { pa: 0, pb: 0, pab: 0 });
    const sub = (q) => el.querySelector(q), subs = (q) => [...el.querySelectorAll(q)];
    const pose = () => ctx.simPose();   // payout degrees of the pose on the stage now
    const go = (w) => {
      const [A, B] = pose(); let a = A, b = B;
      if (w === 'a' || w === 'ab') a = V[w === 'a' ? 'pa' : 'pab'];
      if (w === 'b' || w === 'ab') b = V[w === 'b' ? 'pb' : 'pab'];
      ctx.simMove(a, b);
    };
    if (!el._built || el._sim !== S.id) {
      el._built = true; el._sim = S.id;
      const [A, B] = pose(); V.pa = Math.round(A); V.pb = Math.round(B); V.pab = Math.round((A + B) / 2);
      const nb = (list) => list.map((n) => `<button data-nud="${n}">${n > 0 ? '+' : '−'}${Math.abs(n)}</button>`).join('');
      el.innerHTML = `<div class="hw">
        <div class="hwhead"><div class="dev"><b>Sim move</b><small>the strips only · nothing goes to the motors</small></div><button class="act quiet" data-back title="drop the move and play the sim's own path again">back to the path</button></div>
        ${POS.map(([id, w, L, what]) => `<div class="dial" data-d="${id}"><div class="dline"><span class="dlabel"><b>${L}</b> <small>${what}</small></span><input type="number" data-n inputmode="decimal"><span class="unit">°</span></div>
          <div class="trow"><span class="nud">${nb([-10, -1])}</span><div class="track"><input type="range" data-r step="1">${w === 'ab' ? ['a', 'b'] .map((m) => `<i class="mk" data-mk="${m}">${m.toUpperCase()}</i>`).join('') : `<i class="mk" data-mk="${w}">${w.toUpperCase()}</i>`}</div><span class="nud">${nb([1, 10])}</span></div></div>`).join('')}
        <div class="help" data-line></div></div>`;
      for (const [id, w] of POS) {
        const root = sub(`.dial[data-d="${id}"]`), r = root.querySelector('[data-r]'), n = root.querySelector('[data-n]');
        const fit = () => { const [lo, hi] = win(w); r.min = lo; r.max = hi; V[id] = clamp(Math.round(+V[id] || 0), lo, hi); r.value = n.value = V[id]; };
        const setV = (v) => { V[id] = v; fit(); };
        fit();
        r.oninput = () => { setV(r.value); };   // the sim solves a move a frame at a time: it goes when the slider is let go
        r.onchange = () => go(w);
        n.onchange = () => { setV(n.value); go(w); };
        root.querySelectorAll('[data-nud]').forEach((b) => b.onclick = () => { setV(V[id] + +b.dataset.nud); go(w); });
      }
      sub('[data-back]').onclick = () => ctx.simReset();
    }
    // every 100 ms: the ticks (where the drums are on the stage), the sliders follow the pose while no hand is on them, and the move's state
    const [A, B] = pose(), at = { a: A, b: B };
    for (const [id] of POS) {
      const root = sub(`.dial[data-d="${id}"]`), r = root.querySelector('[data-r]'), lo = +r.min, hi = +r.max;
      root.querySelectorAll('[data-mk]').forEach((i) => { const f = (at[i.dataset.mk] - lo) / (hi - lo); i.hidden = !(f >= 0 && f <= 1); if (!i.hidden) i.style.left = `calc(${f * 100}% + ${(0.5 - f) * 16}px)`; });
    }
    if (!S.MV && !el.contains(document.activeElement)) { V.pa = Math.round(A); V.pb = Math.round(B); V.pab = Math.round((A + B) / 2); for (const [id] of POS) { const root = sub(`.dial[data-d="${id}"]`); root.querySelector('[data-r]').value = root.querySelector('[data-n]').value = V[id]; } }
    sub('[data-back]').disabled = !S.MV;
    const line = sub('[data-line]');
    if (S.state === 'loading' || !S.sim) line.textContent = '';
    else if (S.state === 'solving') { line.className = 'help'; line.textContent = `solving ${S.done} of ${S.n} frames…`; }
    else if (S.failed) { line.className = 'help bad'; line.textContent = `${S.failed} of ${S.n} frames did not settle: the strips found no resting shape at those poses (the rest of the move is shown as it solved).`; }
    else line.textContent = S.MV ? `at A ${fmt(A, 1)}° · B ${fmt(B, 1)}°. Move a slider to turn a drum from here.` : `Let go of a slider, press a nudge or type a number: the drum turns from the pose on the stage and stops there.`;
  },
};
