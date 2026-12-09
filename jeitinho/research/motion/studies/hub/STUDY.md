Approved: lit (Edson, 2026-10-23). Implemented on the real page.

# hub · motion study

**What is this thing?** A study: a copy of Oraculo's wall of plaques with jeitinho's motion applied. The status is a mock inside the page, and the restart, stop and forget buttons move only the mock. The real page, `studio/oraculo/index.html`, is untouched.

Open: http://edsons-macbook-pro.local:8875/jeitinho/research/motion/studies/hub/ · the strip at the top switches the one element (`warm` · `lit` · `none`) and plays the scenes (`rest` · `restart` · `done` · `down` · `stray` · `stop` · `reload`). You can link to a state with `?one=lit` or `?scene=down`.

## Gestures applied
- **construction**: on first load the eleven plaques arrive in reading order, 40 ms apart, all landed by 640 ms. The services and strays lists then arrive as two blocks. This replaces the real page's own 0.7 s rise. It runs once per visit and never on a poll.
- **fade**: every lamp's change of hue, a plaque going off (its sigil dims, its name goes quiet), and every word that changes (state line, row meta, restart › restarting…, stop › stop…, forget › forget…) through `motion.say`.
- **arrival / leaving**: service and stray rows are diffed by key. A new stray arrives and a stopped one leaves. A forgotten link leaves. The "Strays" heading arrives with the first stray and leaves with the last.
- **lift**: a plaque pressed scales to .98 and takes the hair-lighter surface. A row's link drops to .6 opacity. Buttons use the base lift.
- **stillness**: the mock polls every 3 s like the real wall. Nothing re-enters and nothing moves unless the state changed.

## The one element: the lamps
- **warm** *(recommended)*: when a tool's state changes, its lamp swells like a filament heating, over about 1 s, then settles over about 1.5 s, once. The new hue shows from the first frame; only the glow grows and returns. *Reason: the lamps are what this wall is for, and the one moment worth the eye is a lamp that just changed. It moves only when the world moved.*
- **lit**: on arrival the lamps start dark, and a lamplighter lights them one by one, 90 ms apart. The ones that call you come first: red, yellow, green, blue, then plain. *Reason: the wall is lit once per visit, and your eye is led to the red first.* If a state changes before its lamp is lit, that lamp lights at once.

## Questions
1. **warm or lit?** Or both, which would make two elements and so zero?
2. **Restarting is yellow, not blue.** The real page maps "starting" to warn (wants a look). By the hue code it may be busy (hands off, working). This study keeps the real logic. Change it in the real page?
3. **Restart and stop are now 44 px tall boxes.** The real ones are small and reach 44 px through an invisible hit area. Keep the visible 44 px, or go back to the invisible extension?

## Verified
Playwright (Chromium headless) drove every scene and all three one-element settings, plus reduced motion:
- no console errors and no 404s;
- the `construct` class is gone by 850 ms;
- every button is at least 44 px;
- a plaque and a stray row are the same DOM node after two polls;
- in `restart`, the lamp goes warn then plain, with the glow peaking near 1 s;
- `done` goes busy to ok, and `down` goes plain to bad (the plaque goes off);
- a stray arrives, then stops with a leaving and is removed;
- `lit` lights trilha (red) and borogodo (yellow) first, and all lamps are lit by 2.3 s;
- `?scene=reload` rebuilds once on the page, with no navigation loop;
- under reduced motion, nothing warms and nothing starts unlit.

`augury.py` reports one element, every target at least 44 px, and a fresh studio.css. The two sizes off the scale (12 and 44) are inherited from the real page.
