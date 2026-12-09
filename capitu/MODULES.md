# capitu · modules (the law, 2026-10-27)

*Edson, 03:34: "readouts, plot, checks are modules. Others can be built if the simulation needs. Capitu should have a proper way to build those modules so new sessions in the future maintain the standard, but have freedom to do whatever they want inside the modules."*

## What a module is
A **module** is one view for one of the three parts under the timeline. The shell owns everything else: the stage, the line, the timeline, the transport, the bar (versions · phase · what-if), the paper, the solving, the files. A module owns only the inside of its part.

The shell's own modules, in `studio/capitu/modules/`: **about · readouts · plot · params · checks · presets**, and LIVE's four (LIVE.md): **hardware** (picker word *live hardware*) · **livekeys** (*live keyframes*) · **liveplot** (*live plot*) · **livereads** (*live readouts*). One more is SIM's: **simmove** (*sim move*): sliders A, B and A + B turn the drums on the stage by hand (the strips only, nothing reaches a motor; `tests/simmove.cjs`). The picker lists the views of the mode in hand: SIM's menu has no live view, LIVE's lists them first. They are the standard and the examples. A simulation may add its own: `<sim folder>/modules/<id>.js`, listed in its `sim.json` as `"modules": ["<id>", …]`. They appear in every part's picker beside the shell's.

## The contract
One file, one default export, one object:
```js
export default {
  id: 'heat',           // the file's name; the key the picker and sim.json use
  name: 'heat',         // the word in the picker: lowercase, one word if it can be
  live: null,           // when it is repainted: null = on open, on each solve step, when the sim changes · 100 = every 100 ms while playing · 'frame' = every frame (only if it carries the playhead)
  paint(el, ctx) { … }  // draws the view inside el, from ctx, and nothing else
};
```
`paint` may keep its own state in the module's closure (params.js keeps which provenance lines are open). It may put a canvas in `el` and use `ctx.fit` and `ctx.scrub`. It may attach handlers inside `el`. A thrown error is shown inside the part and never stops the bench.

## The context, `ctx` (all a module can see)
| key | what |
|---|---|
| `S` | the bench: `sim` (sim.json as read), `P` (the parameters in hand, `material` included), `base` (the version's values), `viewing`, `phase`, `frames[]`, `done`, `n`, `failed`, `state` (`loading · solving · ready · error`), `limitNm` |
| `T` | the transport: `f` (the frame in hand), `playing`, `rate`. A module may set `T.f` (a tap that jumps there) |
| `C` | the choreography json: `rows[[t, A, B]]`, `phases[{phase, t0, t1}]`, `hz` |
| `MATS` | the material families (`materials.json`) |
| `frameAt(f)`, `rowAt(f)`, `phaseAt(t)`, `HZ()` | the frame, its row, its phase |
| `limit(id)`, `limitOf(id)` | a limit's value, or the whole limit (with `source`, `sure`, `waived`) |
| `hueFor(value, limit, over = true)` | the one way to colour a value: `'' · 'warn' · 'bad'` as the phase allows. **A module never picks a hue itself.** |
| `checks()` | the shell's list of checks (`{id, pass, waived, tested, what, value, f, sub}`), the same list a report uses |
| `changed()` | a parameter in `S.P` was changed by the hand: the shell re-solves and shows what-if · keep · fork · drop |
| `repaint(...ids)` | repaint the parts showing these modules |
| `paintTransport()` | after setting `T.f` or `T.playing` |
| `esc`, `fmt`, `css()`, `fit(canvas)`, `DPR`, `scrub(el, toFrame)`, `api` | helpers; `css()` gives the elements as colours (`fg quiet faint rule accent ok warn bad busy mono`) |

## The standard (what keeps every module capitu's)
1. **jeitinho.** The page's `studio.css` is already there: use its classes (`.label .mono .quiet .faint .ok .warn .bad .busy`) and the page's own (`.reads .read`, `.prm`, `.chk`, `.about`). No colour, size or font of its own; a hairline is 1px; 44 px under a finger.
2. **The hue code is the shell's.** Plain · busy · ok · warn · bad mean one thing each, and the phase (idea · study · build) decides which may appear. A module asks `ctx.hueFor`; it never writes `color:` or picks `--bad` itself. In the idea phase a module speaks in plain sentences.
3. **Read, don't own.** A module reads `S`, `T`, `C`; it changes only `S.P` (through a control, then `ctx.changed()`) and `T.f` / `T.playing` (a jump, then `ctx.paintTransport()`). It never writes files, never talks to the worker, never touches another part, the bar, the stage or the timeline.
4. **Words.** Every value says what it is and against what (`readouts.js`). A check says what it tested and on how many frames; *not tested* is a state, never a ✓ (`checks.js`).
5. **Still.** No idle loop, no animation: `live` is the only clock. A module that carries the playhead is `'frame'`; a module of values is `100`; a module of words is `null`.
6. **One file, no imports from the shell.** Everything a module needs comes in `ctx`. A module that needs something more asks for it to be added to `ctx` (here, with the reason), so the next module finds it too.

**Reserved attribute:** `data-go` belongs to the shell (a click on it navigates to `#/s/<id>`); a module never uses it for its own buttons (live hardware's go-to buttons are `data-goto`).

## The freedom (what a module may do inside its part)
Anything the simulation needs: a different picture (a heat map of stress along the strip, a top view, the wrap angle on the drum), a table per strip, a comparison of two versions, a sweep, a sound. Its own canvas, its own layout, its own words. The engine's frames carry whatever the adapter puts in them (`engines/<id>.js › solve`), so a module and an adapter grow together for an artwork.

## How to add one (a session)
1. Copy `modules/_template.js` to `<sim folder>/modules/<id>.js` (a sim's own) or `studio/capitu/modules/<id>.js` (for every sim; then add it to `modules/index.js`).
2. Give it `id`, `name`, `live`, `paint`.
3. For a sim's own: add `"modules": ["<id>"]` to its `sim.json`. Reload the page; the word appears in every part's picker.
4. Say in NOTES.md what it shows and why it was needed.

## `ctx.pre` · the presets (2026-10-27)
`list() · of(n) · P(preset) → params · active() → n or null · diff(P) → words that differ from the current version · result(preset) → {text, state, pct} · save(name?) · load(n) · name(n, text) · drop(n) · toVersion(n) · fromVersion(v)`. The shell's `presets` module is the long list; the row above the stage is the shell's own. A module that wants a preset never writes `sim.json` itself: it calls these.

## `ctx.hw` · the real mechanism (2026-10-28)
`on` (LIVE is selected) · `ok` (the bridge answers) · `last` (the bridge's /status: `online`, `word`, `ip`, `ago`, `status.{a,b}`: `deg to ma c swing word cap hold speed`, `status.v`, `lines[]`) · `armed` · `sent[]` · `bridge` (url) · `send(cmd) → bool` (only while armed; `pause` is never locked) · `arm(bool)` · `stopAll()` · `run` (the movement in progress: `on name i phase msg`) · `hist` (what the mechanism reported, `[{t, w, a:[deg,to,mA,°C], b:[…]}]`, a sample every 250 ms, kept for this page load) · `runs` (`[{name, t0, t1, marks:[{t,i}], steps, end}]`, the last 30 movements) · `tr` (`gimlink`; `bridge` only for a test opened with `?tr=bridge`) · `gl` (GimLink: `via owner mine zero{a,b} rtt settle stopped err env log`) · `handBack()` · `settle()` · `winOf(k)` (the effective angle window, ours ∩ the core's) · `speedMax` · `keys` (the shared keyframe state: `list cur head sel sync map rev`) · `keysSave()` · `newTimeline()` · `kf` (the keyframe player: `on phase head msg run`) · `kfPlay(timeline, fromSeconds, speedCeiling)` · `kfStop(msg, pause)` · `sample(keys, t)` (the interpolation, `ease` linear · in · out · inout) · `play(steps, laps, name)` (steps `[{a, b, speed, dwell}]`, a drum left null stays put; each step goes when the one before has arrived and rested; ends by itself if the link, the arm or a drum is lost). Added for the `hardware` module (the one module that talks to something outside the bench, through live.js, never directly). The page is locked at every load and every switch to LIVE.
