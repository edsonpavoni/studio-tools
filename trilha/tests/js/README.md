# trilha · JavaScript tests

```bash
cd "studio/trilha" && node --test tests/js/
```

These tests use Node's own test runner (Node 20 or later). They install nothing. The ghost tests need the
`node_modules` the tool already uses (`npm i --ignore-scripts`). Without them, those tests are skipped and
say why. Nothing writes into the tool's folders: every output goes to the system temp folder.

| file | what it holds to |
|---|---|
| `geom.test.mjs` | `geom.mjs`, the pure geometry that `place.mjs` and `ghost.mjs` share: `rot`, `keepoutBox`, `rotBox`, `mstPairs` (Prim), `segCross` (a proper crossing; a T counts, a shared end does not), `overlap`, the seeded `rng` |
| `place.mjs` (`place.test.mjs`) | the placer run as `server.py` runs it, on `fixtures/cross4.board.json` (two nets crossing once). It checks: 1 → 0 crossings; the output shape (`moves` as `[dx, dy, rot]` with rot in 90° steps, `before`, `after`, `left`, `swaps`); the same `--seed` gives the same moves; fixed parts stay fixed; keep-outs keep foreign pads out; the pin-swap path (not used in production) trades nets as a permutation |
| `ghost.mjs` (`ghost.test.mjs`) | `routed + jumpers === pairs`, the `ghost.json` shape `netmap.py` reads, and the same output for the same `--seed`. It runs on the empty smd-test and on the sunrise rev 2 when this Mac has it (read only). It also checks that a keep-out band is never crossed by a trace |
| `ui.test.mjs` | `ui.html`'s pure functions, taken from the page as it is served: `rdp`, `smooth`, `polySize`, `polyArea`, `primOutline`, `segSeg`. `applyMoves` is checked against `netmap.apply_moves` (pads, rect pads swapping w/h, a keep-out turning with its owner U5). `compCorners`/`compAt` are checked on a part designed at 90° |

`ui-harness.mjs` finds `function NAME(` (or `const NAME =`) in the page's inline `<script>` and matches its
braces, skipping strings, template literals and comments. It runs the functions in a `vm` context that
holds only the globals you hand it (`B`, `moves`, `boardTool`). No DOM is needed. The page stays one file:
`server.py` serves only the files it names, so a separate `geom2d.js` beside the page would get a 404.

A function that moves out of the top level of `ui.html`, or gets renamed, makes the harness fail loudly
("ui.html has no function X"). If that happens, update the names in the test.
