/* motion.js · jeitinho · the register of gestures as six verbs (MOTION.md) · copied beside studio.css by: python3 studio/jeitinho/transmute.py sync <folder> · do not edit the copy
   show(el)        the arrival: unhide, 6px up + opacity, --t, ease-out
   hide(el, then?) the leaving: opacity only, 160 ms, ease-in, then hidden (then() runs after)
   swap(a, b)      one control becomes another in the same place: leaving, then arrival, never both at once
   become(el, fn)  one thing changes kind in place: leaving, fn() rewrites it, arrival
   say(el, text)   a word changes: cross-fade, --t-quick (same text = nothing)
   construct(root) the page on first load: children arrive in reading order, 40 ms apart; the class is dropped after 700 ms
   Every gesture is interruptible (the second call wins) and every end has a timer fallback, so a page never waits on an animationend. */
const motion = (() => {
  const gen = new WeakMap();                                   // one counter per element: the latest call wins, older timers do nothing
  const tick = el => { const g = (gen.get(el) || 0) + 1; gen.set(el, g); return () => gen.get(el) === g; };
  const end = (el, cls, ms, live, fn) => {
    let done = false;
    const go = () => { if (done || !live()) return; done = true; el.classList.remove(cls); fn && fn(); };
    el.addEventListener('animationend', go, { once: true });
    setTimeout(go, ms);
  };
  function show(el) {
    if (!el) return;
    const live = tick(el);
    el.classList.remove('leave');
    if (!el.hidden && !el.classList.contains('arrive')) return;
    el.hidden = false;
    el.classList.remove('arrive'); void el.offsetWidth;        // restart the arrival if one was running
    el.classList.add('arrive');
    end(el, 'arrive', 320, live);
  }
  function hide(el, then) {
    if (!el || el.hidden) { then && then(); return; }
    const live = tick(el);
    el.classList.remove('arrive');
    el.classList.add('leave');
    end(el, 'leave', 200, live, () => { el.hidden = true; then && then(); });
  }
  function swap(a, b) { hide(a, () => show(b)); }
  function become(el, change) { hide(el, () => { change && change(); show(el); }); }   // one thing changes kind in place (a card becomes a line): leaving, change, arrival                 // the arrival starts the frame the leaving ends: never both in the layout
  function say(el, text) {
    if (!el || el.textContent === text) return;
    const live = tick(el);
    el.classList.add('fade');
    el.style.opacity = '0';
    setTimeout(() => { if (!live()) return; el.textContent = text; el.style.opacity = ''; }, 120);
  }
  function construct(root = document.body) {
    root.classList.add('construct');
    setTimeout(() => root.classList.remove('construct'), 700);
  }
  return { show, hide, swap, become, say, construct };
})();
