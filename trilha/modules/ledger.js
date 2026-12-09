// ledger · every event, newest on top: who, when, what it touched
export default {
  id: 'ledger', name: 'ledger', stages: ['sonho', 'gambiarra', 'profissa'],
  paint(el, ctx) {
    const { EV, esc } = ctx;
    if (!EV.length) { el.innerHTML = `<p class="note">Empty. Every tap that changes the bench lands here, with who and when. Agents append with POST /api/event.</p>`; return; }
    el.innerHTML = [...EV].reverse().slice(0, 80).map(e =>
      `<div class="ev">${esc(e.at.slice(5, 16))} · <b>${esc(e.type)}</b> ${esc(e.target)} → <span class="v">${esc(e.value)}</span><br>${esc(e.who)}${e.words ? ' · ' + esc(e.words) : ''}</div>`).join('');
  },
};
