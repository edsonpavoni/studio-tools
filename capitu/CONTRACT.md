# capitu · the contract (as implemented, 2026-10-27)

*The files a simulation is made of, exactly as the page, the CLI and the tests read them today. PLAN.md §3 is where they were designed; this is what exists. When the code and this page disagree, fix one of them the same day.*

## Where a simulation lives
```
<project>/sims/<id>/          e.g. artworks/sunrise-sunset/band-bench/sims/contact-orbit2/
  sim.json                    the simulation (below)
  NOTES.md                    dated words: Edson's, the sessions'
  modules/<id>.js             the sim's own views, if any (MODULES.md)
  chat/                       pictures sent from the page's paper (written by the server)
  report.json                 (slice three) the last recorded run with its stamps
```
The registry is `studio/capitu/sims.json`: `{"sims": [{"id", "project", "path"}]}`, `path` relative to `0000 AI`. `capitu.py new` writes both; the page reads the registry through `/api/sims`.

## `sim.json`
| key | what | who writes it |
|---|---|---|
| `sim`, `name`, `name_pt` | the id (= folder), the words in the bar | the session |
| `phase` | `idea` · `study` · `build`: how loud the limits are (PLAN §1.1) | Edson, from the bar; `capitu.py phase` |
| `what`, `how`, `note` | the sentences of the *about* view: what is simulated, how the engine models it, the note of origin | the session |
| `project`, `project_name` | the project folder (relative to 0000 AI) and its word in the bar | the session |
| `cravado` | `{ledger, assembly}`: the cravado files this sim belongs to (read later, slice three) | the session |
| `engine` | `{id, module, server, adapter, global?, model, doc}` (`global`: the adapter's global name, `RibbonArch` when absent; `ribbon-stack` gives `RibbonStack`): the physics file (relative to 0000 AI, read through `/file/`), capitu's adapter (`engines/<id>.js`), a sentence of its assumptions | the session |
| `inputs[]` | `{id, kind: file, path, what}`; `choreography` is the one the shell needs: rows `[t, A, B]` at `hz` with `phases[{phase, t0, t1}]` | the session |
| `material` | `{family, from: extrapolated, pinned?}`; `family` is a key of `materials.json`; `pinned` a studio part (`studio:<id>`) when the project is serious | the session; the bench changes `family` |
| `params[]` | the typed parameters, below | the session; the bench changes `value` |
| `limits[]` | `{id, what, unit, value, from, source?, sure?, waived?: {who, at, why}}` | the session |
| `readouts[]` | the readouts' order (informative) | the session |
| `versions[]` | `{v, at, note, params: {id: value}, material, kept?}`, oldest first; `current` names the one in hand | the bench (keep · fork · make current) |
| `provisional[]` | sentences naming values that are not yet measured | the session |
| `modules[]` | ids of the sim's own views in `modules/` | the session |
| `report_text` | the batch's text report, if one exists | the session |
| `presets[]` | `{n, name, at, params: {id: value}, material, by?}`: the playground's saved benches. `n` is born with the preset and never reused (`preset_next` is the next one); `name` is an optional appendix, added any time ("3 · longest that hides") | the bench (+ preset, the inline name), `capitu.py preset` |
| `preset_next` | the next preset number (so a dropped number never comes back) | the bench, `capitu.py preset` |

### A parameter
```json
{ "id": "gap", "what": "drums, axis to axis", "unit": "mm", "kind": "number", "value": 190, "min": 150, "max": 260, "step": 5,
  "help": "what this number does to the piece",
  "from": "design", "measured": "fact:F-016", "provisional": "spec 190 vs 193 measured …",
  "words": "…", "who": "Edson", "at": "2026-10-25 12:04", "source": "…", "note": "…" }
```
- `kind`: `number` (slider: min, max, step) · `list` (a row of numbers; min, max, step for each) · `bool` (yes/no) · `choice` (`options[]`).
- `from`, one word, the provenance (PLAN §3.1): `fact:F-016` (a measured fact in cravado's ledger) · `part:<part>:<dim>` · `studio:<id>:<dim>` · `design` · `datasheet` · `intent` (+ `words`, `who`, `at`) · `choreography` · `rule` · `assumed`. The page colours it (measured blue, intent aurum, assumed red) and shows it on a tap, always in *build*.
- `help`: one line under the control. `provisional`: a sentence; shown in warn.
- The value the bench uses is the **version's** (`versions[current].params`); the top-level `value` mirrors the current version so a cold reader sees it without resolving versions.

## What the bench computes (the checks)
From the frames, in `app.js › checks()`, shown by the *checks* module, the same list a report will carry: `night` (every strip ≥ `limits.night` mm inside the disc through the night) · `drums` (inside the disc edge) · `overlap` (≤ `limits.overlap`) · `stress` (peak ≤ `limits.fatigue`, with where) · `torque` (peak ≤ `limits.torque`) · `crown` (the lowest day crown ≥ `limits.crown`; waived on orbit 2) · `crossings` (not tested) · `solved`. Four results: ✓ · ✗ · not tested · waived.

## The engine adapter, `engines/<id>.js`
A classic script defining `self.<Name> = { prep(P, C) → {n, strips, limitNm}, solve(f) → frame, draw(g, W, H, F, A, B, P, css, hue) → transform, NP }`. A frame: `{pts: Float32Array (strips × NP × 2, metres), tA, tB (N·m), smax (Pa), sPer[] (Pa per strip), deep (m), crown (m above the disc edge), shown (m outside the disc, negative = inside), ok}`. The worker imports the physics then the adapter through `/file/`; the page loads the adapter for `draw` only. `P._mat` carries the material family's numbers for the engine to use.

## Presets and runs (the page)
Every solve is a run, kept in the page by its parameters (`JSON.stringify(P)`), so a preset solved once comes back at once. Two workers: the bench's (what is on the stage) and the presets' (the saved presets one by one, in the background). A run cut short is not kept; the presets' runs and the last four others are. The playhead keeps its second across a switch. A frame may carry `snap: true` (ribbon-stack: a jump > 25 mm since the frame before).

## The server's doors (`server.py`)
`GET /file/<path under 0000 AI>` (read-only, CORS) · `GET /api/sims` · `GET /api/sim?id=` · `POST /api/sim {id, sim}` (writes sim.json) · `POST /api/chat {id, text, png}` (a line into the capitu session) · `GET /oraculo.json`.

## `report.json` (slice three, not yet written by anything)
`{sim, run: {at, by, cmd, wall_s, frames, solved, failed}, stamp: {engine, inputs, params, ledger}, checks[], verdict: {pass, fail, waived, line}, series, outputs[]}` as in PLAN §3.2. The stamps name what is stale.

## LIVE's state (browser storage, 2026-10-29; LIVE.md)
Not part of a sim's files yet (where timelines and movements should live is open): `capitu.keys` (the keyframe timelines `{name, dur, lo, hi, loop, keys: {a: [{t, v, ease}], b: […]}}`, the current one, the speed ceiling, the payout → sim map) · `capitu.win` (the angle window) · `capitu.hw` (the live hardware desk: tab, target, dial ranges, saved paths) · `capitu.tr` (the link: `gimlink` | `bridge`) · `capitu.livecols` (the parts shown in LIVE; `capitu.cols` stays the SIM layout). Angles are payout degrees; the keys' `v` too.
