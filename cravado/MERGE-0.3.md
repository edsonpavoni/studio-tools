# cravado 0.3 · the merge of cravado-fast (decided 2026-11-05)

## Versions, by number (Edson 02:46: "get rid of all this nomenclature like v2 fast… let's just make it numerically")
| version | what | where |
|---|---|---|
| 0.1 | the pages: home, measure, shelf, part, assembly (Oct 21) | inside 0.2's folder (index.html, measure.html…) |
| 0.2 | the one screen, portrait (Oct 24–29) | **archived 2026-11-05 03:45: `archive/0.2/`** (code only; parts/ projects/ research/ are shared data, not versioned) |
| 0.3 | = cravado-fast promoted: instant status, 3D self-refresh, params tab + sliders, warm worker, build.py, tap-to-select in the 3D with the params of the selected piece | `studio/cravado` (in progress) |

Roll back: stop the server, copy `archive/0.2/*` back over the code files, restart (Oraculo).

## Who answers the drawings (Edson 03:19 / 03:41)
"Let's move on with the idea of a second agent that is under you, but do not receive the image before you, just after sending, after the operation is done. And you are the one like resetting it, doing what it needs to be done for it to be light and fast."
- The **drawing session** (fast's headless runner, Opus 5.5 medium) gets every drawing straight from the page, answers on the page.
- The **cravado session** (the project session) is NOT in that path. It reads what the drawing session did afterwards (ledger thread), writes and refreshes the drawing session's per-part **brief**, **resets** it (new part, drift, too long), and **reviews before any print** (the drawing session says "ready to print"; only the cravado session sends to 3dprinter).
- Evidence: the 11:52 replay: fresh + 1-page brief 4/4 PASS, first words ~9 s, answer ~49 s; the long-context session 12 s / 69 s. One drawing only: replay 3–4 more real drawings before trusting it.

## Done 2026-11-05 05:20 (Edson 05:16: "the plan is approved, so please move to merge")
0.3 is live on :8874 (+ its paper on :8490, started by the server itself). The fork is archived in `archive/fast-fork-2026-11-04/`
(its sandbox, test/ and RESULTS.md kept); :8489/:8490-fork are stopped. `VERSION` = 0.3.
What changed against the fork, to run on the real projects: fast.inside_fork → studio/cravado + every projects.json folder
(fast.ROOTS); worker.py builds anywhere under 0000 AI (the server gates); build.py/say.py → :8874; the runner: deny list
without the test/artworks walls, `--add-dir <project folder>`, session name cravado-draw-…, CLAUDE_BIN found without PATH
(Oraculo), RUNNER.on_done → notify_live (the cravado session, after the turn); the page opens a project → POST /api/project,
so the paper sends to the project on screen; sliders enabled on real projects; projects.json sunrise/sunset current proto52.
Checks: pages 200, /api/assembly stamps (drums stamped), /api/params + /api/changes on proto52, build.py on
make_cableout_v1.py (warm, 0.35 s), one runner turn (smoke test in the band-bench thread, 7 s, answer on the page).
Not tested in a browser yet: the tap-select cycle (viz.js unchanged from the fork, where it was tested), a drawing sent from
the paper.

## Steps (the original list)
1. ✓ freeze cravado-fast (responsable-68: never edited it; -76 asked).
2. ✓ archive 0.2.
3. bring fast's code into studio/cravado: fast.py, worker.py, tools/build.py (port 8874, scripts under artworks/ allowed), server.py (status line, /api/changes, /api/params*, t stamps), viz.js (select/isolate/deselect + the 11-05 dimming), view.html, v2/index.html. Keep 0.2's projects.json (real ledgers) and port 8874. The page's paper → the real rabisco (:8880) or the fork's rabisco carried in (decide when wiring the runner: the runner needs the paper to post to /api/chat, not to a session socket). Keep responsable's rascunho style.css line 208.
4. the runner: brief file per part (`<assembly>/briefs/<part>.md`), written by the cravado session; the runner reads it; it never sends prints or messages.
5. checks on every build: watertight, clearance vs the assembly's neighbours, the limit sweep when a drum changes.
6. test: every page, one slider, one drawing round trip, select cycle, 3dprinter's /api/assembly stamps.
7. retire :8489/:8490, archive cravado-fast (keep test/RESULTS).
8. drop "v2" from the address (keep /v2/ forwarding for the Home Screen icon).

## 2026-11-09 08:23 · the drawing session is OFF (Edson)
"this idea of having a specific session that just draws, it's not the best idea. Let's roll back to so I can be able to, you know, select any session that I want and send the drawing to that specific session, please."
- The page's paper is the studio rabisco again (:8880, its session picker), as in 0.2. The last session picked is remembered.
- `runner.json` `"drawing_session": false`: /api/chat messages go to the live cravado session (0.2's socket, `notify_live`); the
  headless runner, the cravado paper on :8490 and `to_paper` stay in the code, off. `true` turns the 0.3 drawing session back on.
- Everything else of 0.3 stays: params, tap-select, 3D self-refresh, instant status line, warm worker, build.py.

## 2026-11-09 12:30 · a tap on a name works again with a piece selected (Edson 12:21)
"if I click and select I cannot really click to make the object disappear. We need to fix that."
- viz.js `tapLayer`: a tap on a layer name first ends the selection (glow and ghosts off; after an isolate the others come back,
  camera untouched), then its own cycle runs: 1 hides · 2 alone · 3 back. On the page the part sheet closes with the selection.
- viz.js `bridge`: view.html opened by itself (no host page) posted its select/ready to itself and obeyed its own echo, so each
  tap was re-selected straight away. It ignores its own messages now and posts only when there is a host.
- Tested headless (Chromium): the standalone viewer and the v2 page, disc selected → name taps → hidden / alone / back.
