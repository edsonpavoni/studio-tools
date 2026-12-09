# trilha · modules

*Edson, 2026-10-27 06:34: "use cravado and capitu as UI UX framework… panels on the top, divide by the columns, and let me choose what I want to see together… capitu modules can be important for this tool, because we can create modules as we go."*

Capitu's law, kept (`studio/capitu/MODULES.md`): a **module** is one view for one column. The shell owns the bar, the columns, the pickers, the stage at the bottom (wiring now, the board later), the ledger and the files. A module owns only the inside of its column.

```js
export default {
  id: 'parts',          // the file's name; the key the picker and the layout use
  name: 'parts',        // the word in the picker
  stages: ['gambiarra'],// where it is offered (sonho · gambiarra · profissa)
  paint(el, ctx) { … }  // draws inside el from ctx, nothing else
};
```

`ctx`: `B` (bench.json) · `EV` (the ledger) · `esc` · `partState(p)` · `fold()` (`{st, rd, acc}`) · `closed(step)` · `nextStep()` · `missing(step)` · `verdict(step, reading)` · `sel` and `select({kind, id})` (part · wire · step) · `post(event)` (appends to the ledger, then every column repaints) · `hue(name)` (the class for have · check · buy · ordered · ok · bad).

The standard: jeitinho's elements only; the hue code is the shell's (`ctx.hue`); read, never own (a module changes the world only through `ctx.post`, which appends one event); still (no idle loop); one file, no imports from the shell.

Add one: copy a module, give it an id, add it to `index.js`, reload. A piece's own modules can live in its `.trilha/modules/` later.
