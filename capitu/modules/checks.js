// modules/checks.js · the checks as lines with four results, never three: ✓ · ✗ · not tested · waived. The phase sets the hue;
// a tap on a line jumps the playhead to where it happened. The checks themselves are computed by the shell (ctx.checks()), so a
// report can use the same list; this module only shows them (MODULES.md)
export default {
  id: 'checks', name: 'checks', live: null,
  paint(el, ctx) {
    const { S, T, checks, paintTransport } = ctx;
    const cs = checks(), idea = S.phase === 'idea', study = S.phase === 'study';
    const mark = (c) => c.tested === false ? '·' : c.waived ? '~' : idea ? '·' : c.pass ? '✓' : '✗';
    const cls = (c) => c.tested === false || c.waived || idea ? '' : c.pass ? (study ? '' : 'ok') : (study ? 'warn' : 'bad');
    const n = { pass: cs.filter((c) => c.tested !== false && !c.waived && c.pass).length, fail: cs.filter((c) => c.tested !== false && !c.waived && !c.pass).length, waived: cs.filter((c) => c.waived).length, nt: cs.filter((c) => c.tested === false).length };
    const verdict = idea ? `${cs.length} things watched · ${n.fail ? `${n.fail} past a limit` : 'none past a limit'}` : `${n.pass} ✓ · ${n.fail} ✗${n.waived ? ` · ${n.waived} waived` : ''}${n.nt ? ` · ${n.nt} not tested` : ''}`;
    el.innerHTML = `<div class="verdict">${verdict}${S.state === 'solving' ? ` · solving ${Math.round(100 * S.done / Math.max(1, S.n))} %` : ''}</div>` +
      cs.map((c) => `<div class="chk ${cls(c)}" data-f="${c.f ?? ''}"><span class="m">${mark(c)}</span><span class="w">${c.what}</span><span class="v">${c.value}</span>${c.sub ? `<span class="s">${c.sub}</span>` : ''}</div>`).join('');
    el.querySelectorAll('.chk[data-f]').forEach((r) => { if (r.dataset.f !== '') r.onclick = () => { T.f = +r.dataset.f; T.playing = false; paintTransport(); }; });
  },
};
