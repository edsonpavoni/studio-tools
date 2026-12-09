# capitu · the simulation bench

**What is this thing?** A bench with the model running on it, under cravado's lamp: an artwork's motion computed, watched and tuned by hand, every run tied to its engine, its sizes and its checks, so any session can open it cold. Named by Edson 2026-10-27 ("tinha os olhos de cigana oblíqua e dissimulada", *Dom Casmurro*); sigil *empathy* (Alchemy, chinnan). **http://edsons-macbook-pro.local:8885**

**The rule (Edson, 2026-10-27 01:30):** a toy first and a gate never. Each simulation has a phase word, *idea · study · build*, set in the bar; it decides how loud the limits are (idea: plain sentences, nothing red; study: warn; build: the hue code with ✓ ✗ · not tested · waived). Provenance is always recorded and shown on a tap; in build it is always shown.

## Start here
| to | read |
|---|---|
| know what it is and why | this page, then `PLAN.md` (the research, the design, approved 2026-10-27 02:27) |
| know what happened and when | `LOG.md` |
| pick the next thing to build | `BACKLOG.md` (slices two and three, the engine, the shell, known limits) |
| write or read a simulation's files | `CONTRACT.md` (sim.json, the parameters, the checks, the adapter, the server's doors, as implemented) |
| add a view under the timeline | `MODULES.md` + `modules/_template.js` |
| change anything | run `tests/run.sh` first and after (`tests/README.md`) |
| run it on the built sculpture (SIM / LIVE, the link, the rules, the tests) | `LIVE.md` |
| see what others do | `research/github-kin.md` (40 repos, what to take from each) |

## Run
```
studio/capitu/serve.sh            → http://edsons-macbook-pro.local:8885   (Oraculo starts it from login; this is for now)
```
iPad portrait first (the shell of cravado's page): the bar (sigil · project › sim › **version ▾** · **phase ▾**; *what-if · keep · fork · drop* when a value moved; the paper on rabisco's sigil), the stage with its annotations, the line under it (the one element: busy dash while solving, fills with the progress, green when every pose solved, red on a failed pose), the timeline (scrub, phases, the cache bar), the transport (play · ‹ › · 1× ¼× 4×), then **three parts**, each choosing its view from the word at its top: about · readouts · plot · params · checks · presets (+ a sim's own modules). **Presets** (Edson 2026-10-27): *save the bench as preset* in the presets view (the bar's + preset button was dropped 2026-10-29) saves the bench with the next number; the row above the stage switches (tap), peeks (hold), names (tap the lit one: an appendix, never a step); keys 1–9; every preset solves once in the background and comes back at once. The paper is cravado's: capture at the left (drag a box over what you want to draw on), rabisco's send, pin and night at the right.

## From a session
```
python3 studio/capitu/capitu.py list
python3 studio/capitu/capitu.py status contact-orbit2                           one screen, cold
python3 studio/capitu/capitu.py new artworks/<work>/<project> <id> --name "…" --what "…" --set gap=193 --set lengths=850,790,730 --set material=steel
python3 studio/capitu/capitu.py phase <id> idea|study|build
python3 studio/capitu/capitu.py preset <id> list | save [--name "…"] [--from v2] [--set t=0.2] | name <n> "…" | drop <n>
```
"Use capitu to make a simulation of this idea as it is now" = `new` with `--set` for what the idea changes (a cravado assembly's sizes, a description), then send Edson the link. The page's chat and rabisco's sends reach the session named `capitu` (or the socket in `~/.cache/capitu/session.sock`) as `[capitu chat · <id>] …` and as drawings in `studio/rascunho/inbox/capitu/`; a session answers on the iPad with `studio/rascunho/tools/reply.py --from capitu`.

## Where things are
```
studio/capitu/
  README.md · PLAN.md · LOG.md · BACKLOG.md · CONTRACT.md · MODULES.md     the words (rendered .html beside each, render.py)
  index.html                     the shell (the naming in its <style>)
  app.js                         the bench: the sim, versions, phase, hue, checks, the stage, the timeline, the line, the paper
  modules/                       the views: about · readouts · plot · params · checks · presets · _template.js · index.js; LIVE's: hardware (live hardware) · livekeys · liveplot · livereads
  live.js · live-window.js · live-keys.js   LIVE: the links (GimLink, wall bridge), the commands, the runs, the keyframe player, the angle window, the timelines (LIVE.md)
  engines/ribbon-arch.js         the adapter for sunrise/sunset's physics (arch.js, read in place); one file per physics
  engines/ribbon-stack.js        capitu's own physics: every strip at once by energy, strips pressing on each other and on the drums, snaps
  worker.js                      the solver thread (imports the physics + the adapter through /file/, solves in order)
  server.py · serve.sh           :8885 · the /file door, /api/sims, /api/sim, /api/chat
  capitu.py                      the session's door: list · status · new · phase · open
  sims.json                      the registry of simulations (id → its folder in its project)
  materials.json                 the families for the idea phase (bronze, steel, PET…), typical numbers with how sure they are
  tests/                         engine.mjs · server.sh · page.js · presets.cjs · run.sh · README.md; LIVE: live.sh · live-fake.cjs · live-wall.cjs · live-board.cjs · live-harness.cjs
  research/                      github-kin.md (the survey); the plan's sources are in PLAN.md §9
  studio.css · motion.js         jeitinho's copies (never edited; transmute.py sync)
  icon-180.png                   the sigil, bone on black (make_icons.py)
```
A simulation lives in its project, never here: `artworks/sunrise-sunset/band-bench/sims/contact-orbit2/` (`sim.json`, `NOTES.md`; the engine, the spec and the choreography stay the sunrise/sunset session's, read in place). Registered beside the other tools: `studio/oraculo/tools.json`, `studio/README.md`, `/tools`, `studio/oraculo/icons/README.md`, `studio/jeitinho/MOTION.md`.

## Engines
One studio runtime, many physics. `engines/<id>.js` is a classic script giving `prep(P, C)`, `solve(f)` and `draw(…)`; the worker imports the artwork's physics and the adapter and solves in order (the solver follows a branch; every run walks from rest). The page only draws. First engine: `ribbon-arch`. The switch of arch.js to an ES module is the s/s tech session's step (the regression gate `node calc/orbit2-roots.js` must print PASS).

## Slices
1. **Done 2026-10-27 · play with contact-orbit2:** the page, the three faces, live solve in a worker, what-ifs with keep · fork · drop, versions, modules, the paper, the CLI, the tests.
2. **study:** two versions side by side, a material pinned to a studio part, `report.json` written by a run, the sweep, the snap margin.
3. **build:** the four stamps and *stale* named, the ledger's sizes read live from cravado (:8874), the cravado line that opens capitu.
