// modules/_template.js · copy this to make a new view for a part under the timeline (MODULES.md has the law).
// A module is one object: an id, the word shown in the part's picker, how often it is repainted, and paint(el, ctx).
// It reads the bench through ctx and writes only inside its own element. Inside the element it does what the simulation needs.
export default {
  id: 'example',          // the folder word: shell modules live in studio/capitu/modules/<id>.js; a sim's own in <sim>/modules/<id>.js, listed in sim.json "modules"
  name: 'example',        // the word in the picker (lowercase, one word if it can be)
  live: null,             // null = painted on open, on a solve step and when the sim changes · 100 = every 100 ms while the clip plays · 'frame' = every frame (it carries the playhead)
  paint(el, ctx) {
    const { S, T, C, esc, fmt, frameAt, rowAt, phaseAt, limit, hueFor, css } = ctx;
    const F = frameAt(T.f), [t] = rowAt(T.f);
    // an example: one value against one limit, in the hue the phase allows (never pick a hue yourself; ask hueFor)
    const stress = F ? F.smax / 1e6 : null, lim = limit('fatigue');
    el.innerHTML = `<div class="reads"><div class="read ${hueFor(stress, lim)}"><span class="label">example</span><div class="v">${fmt(stress)}<small>MPa</small></div><div class="of">${esc(phaseAt(t))} · of ${lim}</div></div></div>`;
  },
};
