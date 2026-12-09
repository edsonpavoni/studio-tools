# capitu · tests

Three layers. Run them before saying a change is done; `run.sh` runs the first two and tells how to run the third.

| test | what | how |
|---|---|---|
| `engine.mjs` | the physics path without a browser: arch.js + the adapter in one scope (as the worker), the whole orbit solved in order, the numbers against the batch report of 2026-10-27 00:55 (stress 274 on strip 5 at night, night hidden, drums 76 mm inside, overlap 0.8, lowest day crown 10, torque 171, every pose solved, the cache) | `node studio/capitu/tests/engine.mjs [sim id]` · ~15 s |
| `server.sh` | the server's doors (`/`, `/file/` incl. refusing `..`, `/api/sims`, `/api/sim` GET/POST round trip, CORS, no-store, `/oraculo.json`) and the CLI (`list`, `status`, `new` with `--set`, `phase`); makes and removes a sim under `tests/tmp-project` | `studio/capitu/tests/server.sh` · starts the server if needed |
| `page.js` | the page, from inside itself: load and solve, the line, every module in every part, the pickers, what-if → drop, fork → view v1 → make current, the three phases, play/pause, scrub, step, the paper, the capture shade, console errors. Restores sim.json as found | evaluate the file in the open bench: a browser console, or from a session with a Superset pane: `code="$(cat tests/page.js)"; superset browser eval --workspace <ws> --pane <pane> --code "window.__t=null; window.__p=${code}
window.__p.then(r=>{window.__t=r})"`, then read `window.__t` (~2 min; the orbit solves five times) |

| `presets.cjs` | the presets on the page, headless (Playwright from `~/grants/scrapers`, the cached chromium headless shell; never Edson's browser): the row, background solving, instant switch, inline name, keys, hold-peek, + preset, the presets view | back up `band-bench/sims/bench-snap/sim.json`, `capitu.py preset bench-snap save` ×3 (one with `--set t=0.2`), `node studio/capitu/tests/presets.cjs`, restore the file · ~1 min |

| `live.sh` | LIVE without a motor (LIVE.md): `live-fake.cjs` (28 checks: the page against a fake GimLink core: LIVE word and STOP, take, jog with B's sign and the window, the timeline streamed as `path`, STOP · release · give, unlink / link, leaving LIVE, a lost zero and settle, no motion while settling, the timelines row) and `live-wall.cjs` (8: the retired wall bridge, opened with `?tr=bridge`, a path held to the window, the sim solved from the keys, a key opened from the shell's timeline). `live-harness.cjs` holds the fake core, the fake bridge and the reporter | `studio/capitu/tests/live.sh` · ~2 min · the bench up on :8885 |
| `live-board.cjs` | LIVE against the **real board** through trilha's bridge. **It moves the motors** (a few degrees, inside the window): only with Edson at the mechanism, the board free (ss, trilha told), `CAPITU_BOARD_OK=1`. 16 checks | `CAPITU_BOARD_OK=1 node studio/capitu/tests/live-board.cjs` · ~1.5 min |

The page test forks and removes a version through the page's own doors. If a run is interrupted (the pane navigated away), the sim file may keep a `v2 … on the bench`: remove it by hand (`versions`, `current`), or run the test again to the end.
