// gestures.js · the board's gestures (Edson 2026-10-22 07:14 "I love the signs"; renamed gestures 07:29): one list for /v2/gestures.html and the board's overlay.
// one small part, the same in every drawing: an L bracket in iso with a hole and a slot, drawn as the frozen 3D shows it
export const PART = `<g class="part">
  <path class="face" d="M70 150 L170 100 L250 140 L150 190 Z"/>
  <path d="M70 150 L170 100 L250 140 L150 190 Z"/>
  <path d="M70 150 L70 165 L150 205 L150 190 M150 205 L250 155 L250 140"/>
  <path class="face" d="M170 100 L170 40 L250 80 L250 140 Z"/>
  <path d="M170 100 L170 40 L250 80 L250 140"/>
  <path d="M170 40 L182 34 L262 74 L262 134 L250 140 M250 80 L262 74"/>
  <ellipse cx="135" cy="152" rx="15" ry="8"/>
  <ellipse cx="212" cy="88" rx="8" ry="13" transform="rotate(26 212 88)"/>
  <path class="hid" d="M70 150 L150 110 L170 100"/>
</g>`;
export const SIGNS = [
  ['X', 'X', 'yellow', '<path d="M118 136 L152 168 M152 136 L118 168"/>', 'an X over the hole', 'removes the hole', '<path d="M120 152 L150 152"/>'],
  ['ring', 'O', 'white', '<ellipse cx="250" cy="138" rx="30" ry="22" transform="rotate(-8 250 138)"/>', 'a ring around the corner', 'this one: the next sign or words are about it', ''],
  ['arrow', '→', 'yellow', '<path d="M140 150 Q170 128 200 140 M188 130 L201 140 L187 149"/>', 'an arrow from the hole', 'moves the hole that way', '<ellipse cx="205" cy="142" rx="15" ry="8"/>'],
  ['size', '|—|', 'yellow', '<path d="M72 175 L150 214 M70 166 L72 184 M150 205 L150 223"/><text class="yellow" x="88" y="218">40</text>', 'a line with two ticks and a number along an edge', 'makes that edge 40 mm', ''],
  ['equal', '=', 'yellow', '<path d="M122 132 L146 132 M122 138 L146 138 M200 64 L222 64 M200 70 L222 70"/>', 'the same two strokes on both holes', 'makes them the same size', ''],
  ['wave', '⌒', 'yellow', '<path d="M160 36 Q168 26 178 34 Q186 42 192 36"/>', 'a small arc on an edge', 'rounds that edge (a fillet)', '<path d="M170 46 Q170 38 178 37"/>'],
  ['cut corner', '⌐', 'yellow', '<path d="M60 146 L76 136"/>', 'a short stroke across a corner', 'cuts the corner (a chamfer)', '<path d="M70 158 L80 145"/>'],
  ['dash', '- -', 'white', '<path d="M60 120 L270 170" stroke-dasharray="10 8"/>', 'a dashed line across the part', 'cuts through it here: shows the section', ''],
  ['check', '✓', 'green', '<path d="M190 170 L205 185 L232 152"/>', 'a check on the part', 'keeps it as it is', ''],
  ['?', '?', 'white', '<path d="M262 46 Q262 32 274 32 Q286 32 286 44 Q286 52 274 56 L274 64"/><path d="M274 72 L274 73"/>', 'a question mark beside a feature', 'asks you, in one line, before touching it', ''],
  ['box', '▭', 'white', '<path d="M40 70 L110 70 L110 98 L40 98 Z"/><text class="white" x="52" y="90">foot</text><path d="M110 84 L150 120"/>', 'a box with a word, pointing at the part', 'names the part: foot', ''],
  ['cut away', '- - ✕', 'blue', '<path d="M150 30 L200 92 Q230 104 238 130 L276 144" stroke-dasharray="9 7"/><path d="M236 52 L250 66 M250 52 L236 66"/>', 'a cut line (dashed where it leaves the part) and an X on one side', 'cuts along the line, through the part, and removes the X side (07:35)', '<path d="M200 92 Q230 104 238 130"/>'],
  ['hatch', '///', 'blue', '<path d="M182 92 L198 70 M196 100 L214 76 M210 108 L228 84 M224 116 L240 94"/>', 'hatching over a region', 'makes it solid, fills it', ''],
];
export function card(s, i) {
  const [nm, k, col, g, says, does, after] = s;
  return `<div class="sign" data-i="${i}"><div class="head"><span class="nm">${nm}</span><span class="k">${k}</span></div>
    <svg class="board" viewBox="0 0 320 240">${PART}<g class="after">${after}</g><g class="chalk ${col}">${g.replace(/<path /g, `<path class="${col}" `).replace(/<ellipse /g, `<ellipse class="${col}" `)}</g></svg>
    <div class="says">you draw: <b>${says}</b></div><div class="does">cravado: ${does}</div></div>`;
}

// the strokes draw themselves, one after another, then the result shows in green
export function play(el, delay = 0) {
  el.classList.remove('done');
  const strokes = [...el.querySelectorAll('.chalk path, .chalk ellipse')];
  let t = delay;
  strokes.forEach((p) => {
    const L = p.getTotalLength ? p.getTotalLength() : 200;
    p.style.transition = 'none'; p.style.strokeDasharray = p.getAttribute('stroke-dasharray') ? p.getAttribute('stroke-dasharray') : `${L} ${L}`;
    if (!p.getAttribute('stroke-dasharray')) p.style.strokeDashoffset = L;
    const d = Math.max(250, L * 4);
    setTimeout(() => { p.style.transition = `stroke-dashoffset ${d}ms cubic-bezier(.4,0,.2,1)`; p.style.strokeDashoffset = 0; }, t);
    t += d * 0.8;
  });
  el.querySelectorAll('.chalk text').forEach((x) => { x.style.opacity = 0; x.style.transition = 'opacity .4s'; setTimeout(() => x.style.opacity = 1, t); });
  setTimeout(() => el.classList.add('done'), t + 250);
}

/** the chalk filter (straight strokes need a fixed region, or they vanish); put it in the page once */
export const CHALK = '<svg width="0" height="0" style="position:absolute"><filter id="chalk" filterUnits="userSpaceOnUse" x="-100" y="-100" width="1000" height="700"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="1" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="1.6"/></filter></svg>';
