// now · the bench in one look: what can happen now, what waits on a part, the counts
export default {
  id: 'now', name: 'now', stages: ['gambiarra'],
  paint(el, ctx) {
    const { B, EV, esc, partState, closed, nextStep, missing, hue } = ctx;
    const c = { have: 0, check: 0, buy: 0, ordered: 0 };
    B.parts.forEach(p => c[partState(p)]++);
    const nx = nextStep(), nxi = nx ? B.steps.indexOf(nx) : -1;
    const blocked = B.steps.findIndex(s => !closed(s) && missing(s).length);
    const names = s => missing(s).map(p => p.name.split(',')[0]).join(', ');
    let word, cls = '';
    if (!nx) { word = 'day 1 done'; cls = hue('ok'); }
    else if (missing(nx).length) { word = 'waiting on ' + names(nx); cls = hue(c.buy ? 'buy' : 'ordered'); }
    else if (blocked > nxi) word = `steps ${nxi}–${blocked - 1} can start now`;
    else word = `step ${nxi} can start now`;
    const after = blocked > nxi ? `<p class="goal ${hue(c.buy ? 'buy' : 'ordered')}">${esc(names(B.steps[blocked]))} from step ${blocked} on</p>` : '';
    const lastR = [...EV].reverse().find(e => e.type === 'reading');
    el.innerHTML = `<div class="word ${cls}">${esc(word)}</div>${after}
      <p class="goal">${esc(B.goal)}</p>
      <div class="kv">
        <span class="k">on the bench</span><span class="v">${c.have} of ${B.parts.length}</span>
        <span class="k">to check</span><span class="v ${c.check ? hue('check') : ''}">${c.check}</span>
        <span class="k">to buy</span><span class="v ${c.buy ? hue('buy') : ''}">${c.buy}${c.ordered ? ` · ${c.ordered} on its way` : ''}</span>
        <span class="k">bring-up</span><span class="v">${B.steps.filter(closed).length} of ${B.steps.length}</span>
        <span class="k">last reading</span><span class="v">${lastR ? esc(lastR.value) + ' · ' + esc(lastR.at.slice(11, 16)) : 'none yet'}</span>
      </div>`;
  },
};
