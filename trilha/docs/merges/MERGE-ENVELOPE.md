# MERGE-ENVELOPE · the 3D body envelope in trilha's placer, judged by fastroute (2026-11-04)

Edson's rule: moves act on **whole components** (pins + 3D body). Bodies never overlap and keep 0.5 mm apart.

This folder, `studio/trilha-stage2`, is an APFS clone of live `studio/trilha` made at 07:12, with:

- `studio/trilha-envelope/place_hook.md` implemented;
- `/place` judging its candidates with the same engine as the final ghost, which was open problem 1 of `MERGE-AB.md`.

**The live tool was not touched.**
- `studio/trilha` on 8481 was not edited, restarted or called (no `/place`, no GET either).
- Staging ran only on 8491, plus the test suites' own scratch ports (8497, 8498).
- Every staging server and node worker was stopped at the end.

**Boards.**
- No real board was read or written. `artworks/sunrise-sunset/pcb/gambiarra` was not touched.
- `current-board` points at `sandbox/ss-gambiarra`.
- The benches and the `/place` tests run on temp copies of the sandbox boards.

## What it does now

1. **Every component has a body.** `envelope.py` (from trilha-envelope) builds it:
   - the silhouette, in plan view, of the part's `parts.glb` mesh (else the card box, the silkscreen, or the pads);
   - its face (copper or bare) and its z range.

   Keep-outs, anchors, face limits and part overrides come from `envelope.json`, which sits beside `circuit.json` or in the project folder. With no `envelope.json`, the defaults apply: gap 0.5 and no keep-outs.
2. **The placer sees the bodies.** `server.py` hands `place.mjs` (`placelib.mjs`) every body's convex hull as `bd.env`.
   - Between two parts that both have a body, the old 1.2 mm pad-box test is replaced by three tests:
     - a body test: hull SAT depth + gap, on the same face with overlapping z;
     - an outline test: the body's distance outside the real outline polygon, from a precomputed distance field (any outline edge that crosses the body also counts);
     - a pad-to-pad test: copper 0.3 mm.
   - Keep-outs are tested against the body: circle, ring (the dog sweep), rect and poly, with face, z band, owner and except.
   - **Acceptance.** Once the moved parts are clean, any move or swap that gives them a clash is **rejected** (Edson's rule). While they are not clean (an invalid start, which is the case on the sandbox gambiarra), the clash is a steep cost (400 × (depth² + 50)) that pulls them apart.
   - Swaps trade **body centres**, not pivots.
   - The final 0.5 mm snap is kept only when it adds no crossing **and** no body cost.
   - `left` gains: `body_overlaps`, `body_overlap_depth_mm`, `body_gap_violations`, `pads_closer_than_0_3`, `body_outside`, `body_in_keepout`, `moves_rejected`.
3. **Python is the final gate.** Each `/place` candidate's moves go through `envelope.py` `layout_problems`, on the exact polygons.
   - A candidate with problems is not routed and loses to every clean one.
   - If no candidate is clean, **nothing is saved**: `ok: false`, with the best candidate's problems in the note and in `report.problems`.
   - Leftovers that the placer cannot fix are accepted as drawn, as `envelope.py` already did for pairs. This means a one-part problem (outside, keepout, too_tall, anchor) of a fixed part that is still at its design pose. They are listed in `report.candidates[].as_drawn`.
4. **The candidates are routed by the engine of the ghost.**
   - fastroute by default (`specctra_job`, one `fastghost.py` per candidate, all at once, no global lock).
     - The place jobs run in the node worker pool, as before.
     - Each fastroute judge is a separate `fastghost.py` subprocess, started from that candidate's thread. fastroute is a GPL binary that trilha runs only as a separate program, so it does not run inside the node workers.
   - KRT with `?engine=krt` (`ghost_job` in the node pool, as before).
   - The winner's ghost was made for exactly its moves and is stamped, so it **is** the board's ghost for every engine. Nothing is routed twice.
   - The note says `best of N placements by fastroute's count: J jumpers, bodies clear (0.5 mm)`.
   - The report adds `engine`, `envelope`, `problems` and `candidates` (seed, jumpers, crossings, length, problems, place_secs, route_secs).
5. **The page (Components view).**
   - Silhouettes are drawn solid for bodies on the copper face and dashed for bodies hanging on the bare face. A moved part is drawn in aurum.
   - Keep-out zones are drawn faintly in their face's dash. Height-banded zones show `z > …`.
   - Broken rules are filled red:
     - an overlap, at the intersection of the two silhouettes;
     - a keep-out, at the intersection of the body and the zone;
     - an outside, on the part past the edge;
     - a gap, as a red hairline between the closest points, with the mm beside it.
   - The pad rect stays as a thinner grab handle.
   - The panel shows a **Bodies** list. It reads "clear" or lists each problem; tapping a row selects the part.
   - During a drag, the dragged part's own red comes from a JS hull SAT, at 60 fps.
   - On pointerup, turn, flip, home or undo, the page sends `POST /envelope-check {moves, faces}` and draws the exact answer.
   - If the moved part breaks the rule, the toast names it, for example `C_BULK on U_CAN: 1.036 mm²`, followed by: "the move stays, /place treats it as an invalid start".
6. **New routes.**
   - `GET /envelopes.json`: the board's bodies, plus `problems` for the saved moves.
   - `POST /envelope-check {moves, only, faces}` returns `{ok, problems, ms}`.

### Where shapely runs (place_hook open question 1)

- **shapely 2.2.0 is now installed in `~/.venvs/trilha`** (`pip install shapely`; numpy 2.5.4 was already there). Under that Python, the check runs in-process: about 5 ms per check, and about 0.6 s per build, which is cached.
- **The live server runs on Homebrew `python3`** (Oraculo's `tools.json` cmd), which has neither numpy nor shapely. `server.py` therefore imports `envelope` inside a try. When the import fails, it runs `envelope.py job` as a subprocess under `~/.venvs/trilha/bin/python` (`CONVERTER_PY`, the converter's own pattern).
- I proved this path on 8491 with `/opt/homebrew/bin/python3`:
  - `/envelopes.json` reports `mode: subprocess`;
  - `/envelope-check` takes about 630 ms;
  - `/place` produced the numbers below.
- The HTTP tests (`test_fast.HttpPlace`) also run the server on Homebrew python3, so they cover this path.

### The gambiarra sandbox (`sandbox/ss-gambiarra`, staging only)

- **`dist/index/envelope.json`**: a copy of `trilha-envelope/fixtures/gambiarra/envelope.json` with the `kind: fixed` anchors cut to the three anchors, SW_L, SW_R and U_PD. U1, HL and HR were dropped. The U_PD edge anchor is kept. An `_fixed` note says why.
- **`placement.json`** `fixed`: `[SW_L, SW_R, U_PD]`, the same list as `placement-anchors.json`.
  - Removed as parts that no longer exist: PWR_L/R, CAN_L/R, V5_L/R and D_5V_L.
  - No longer fixed: U1, U_CAN, C_BULK and D_5V_R. They are placed by their bodies now.
- **`parts.glb`** was rebuilt (offline, from the sandbox's own models) for the sandbox gambiarra and rev3.
  - The old gambiarra glb was stale: U_CAN's mesh sat at its 06:47 pose, and `envelope.py` flagged it `STALE?`.
- **The sandbox design is this morning's layout.** It has U1 at 270, the diode at (9, −8) and the cap at (−20, 6), so it starts **invalid**, with 3 problems:
  - D_5V_R on U1, 3.4 mm²;
  - D_5V_R on U_PD, 1.5 mm²;
  - U1 at the (38, −11) standoff, 0.37 mm.

## Numbers

**Conditions.**
- Staging was on :8491, with scratch copies of the sandbox boards.
- Default `/place`: 4 candidates, 150k iterations, 1 restart each.
- `bench/place_envelope.py` copies a board, POSTs `/place`, then runs `envelope.py` on the saved moves.
- Load average was 6 to 10: the live search was running.

**What the columns mean.**
- Wall time is the whole `/place` request.
- Jumpers are counted on the board's ghost after `/place`.
- The "problems" column is `envelope.py` `layout_problems` of the **saved** layout, with the board's fixed list.

| board · run | wall | ghost (engine) | jumpers | body problems in the saved layout |
|---|---|---|---|---|
| gambiarra · **before** (live code: pads only, KRT judge, fastroute re-route) | 5.6 s | 30/31 (fastroute) | 1 | **9**: C_BULK on U_CAN 40.3 mm², C_BULK on U_PD 2.0, D_5V_R 0.76 from U1, HR 54 mm² past the edge, U1 in both right standoffs (50.2, 1.5), U_CAN and HL in the left standoffs |
| gambiarra · **after** (bodies, fastroute judge) | 6.0 s | **31/31** (fastroute) | **0** | **0** |
| gambiarra · after, `engine=krt` | 7.3 s | 28/31 (krt) | 3 | 0 |
| gambiarra · after, server on Homebrew python3 (subprocess envelope) | 6.8 s | 31/31 (fastroute) | 0 | 0 |
| rev3 · **before** | 40.8 s | 118/134 (fastroute) | 16 | **6**: C_BULK_A on C_BULK_B 62.7 mm², C_BOUT on C_SWR1, D_5V and L1, gaps C_BOUT–D_FW 0.02 and R_VS1–U1 0.05 |
| rev3 · **after** | **29.7 s** | 119/134 (fastroute) | **15** | **0** |
| rev3 · after, `engine=krt` | 30.2 s | 108/134 (krt) | 26 | 0 |

**The placer alone** (`node place.mjs`, 150k iterations, 1 restart, seed 1, same machine):
- gambiarra: 2.5 s pad-only against 3.8 s with bodies. 91k moves were rejected by the rule, and there were 0 body problems in Python.
- rev3: 19.1 s pad-only against 16.3 s with bodies. 39k moves were rejected, and there were 0 body problems in Python.
- The first version of the body cost took 43 s per gambiarra candidate. The time went into the point-in-polygon test against the 110-vertex round outline. The precomputed distance field brought it down to 3.8 s.

**What the numbers say.**
- **Bodies.** Before, the pad-only placer saved 9 body problems on gambiarra and 6 on rev3. After, it saves 0 on both, in every run. All 4 candidates came out clean in every run: the rule is met in the annealer, and the Python gate had nothing to drop.
- **Judging by fastroute fixes MERGE-AB open problem 1.** On rev3, the four candidates scored as follows (jumpers):

  | seed | fastroute | KRT |
  |---|---|---|
  | 1 | **15** | 30 |
  | 8 | 20 | 38 |
  | 15 | 18 | 27 |
  | 22 | 19 | 26 |

  - KRT's pick (seed 22) would have shipped 19 jumpers under fastroute. fastroute's pick (seed 1) ships 15.
  - The drawing as it stands routes at 13 (MERGE-AB). The placer still loses 2 jumpers against it, but no longer 3.
  - On gambiarra, fastroute's judge picks a 31/31, 0-jumper layout. KRT's judge picks 28/31.
- **Wall time.**
  - rev3 dropped from 40.8 to 29.7 s, because the winner's fastroute ghost is reused instead of being routed again (10 s).
  - gambiarra rose from 5.6 to 6.0 s: the body cost adds about 1.4 s per candidate, and the candidates run at once.
  - Each fastroute judge takes about 10 s on rev3 and under 1 s on gambiarra, with 4 at once in parallel.
- Each number comes from one run. The load from the live search adds noise to the seconds; the counts are exact.

## Tests

Python: `~/.venvs/trilha/bin/python -m unittest discover -s tests`. Node: `node --test tests/js/`.

| point | Python | Node |
|---|---|---|
| baseline (staging = live at 07:12) | 112 OK | 27 pass |
| server + placer wired, before the test edits | 110 OK, 2 FAIL (below) | 27 pass |
| final | **149 OK** (112 + 30 + 7) | **34 pass** (27 + 7) |

New tests:
- **`tests/test_envelope.py`**: trilha-envelope's 30 unit tests, with their fixtures in `tests/fixtures/envelope/` (gambiarra at 06:47 and rot90, 5.7 MB).
  - The 6 cards that the fixture matches are frozen in `tests/fixtures/envelope/library/`. Live's library moves on: new hubcap cards, and the CAN card at 07:21.
  - They skip without shapely.
- **`tests/test_envelope_hook.py`** (7 tests):
  - the fixture design is clean;
  - **a move of C_BULK onto U_CAN is rejected** (overlap), 0.2 mm off it is a `gap` problem with `dist_mm` 0.2, and 0.6 mm clear is accepted;
  - the page's unsaved face flip changes the answer;
  - **the morning layout `index.circuit.split-30of31.tsx`**, loaded as trilha moves, is flagged with exactly these four problems: C_BULK/U_CAN, D_5V_R/U_PD and D_5V_R/U1 overlaps, and U1 in `spacer-38--11`. The old placement.json fixed list does not hide them, because those parts moved;
  - `as_drawn` leftovers;
  - **`/place` on a copy of the sandbox gambiarra with only the anchors fixed**, run with the default engine (2 candidates, 20k iterations).
    - It returns `problems: []`.
    - The saved moves give 0 problems.
    - The anchors are not moved.
    - The ghost is fastroute's, fresh, and is the winner's reused.
    - The pad-only placer on the same seed **does** break the rule.
  - **a rejected candidate is never saved**: with every candidate failing the gate, `/place` returns `ok: false` with "nothing saved", and `board.handroute` and `ghost.json` stay byte-identical. No candidate is routed.
- **`tests/js/envelope.test.mjs`** (7 tests):
  - `rotA`, `satDepth`, the outline field with a notch biting a body;
  - **a clean start stays clean**: `moves_rejected > 0`, the bodies are ≥ 0.5 mm apart, and the pad-only run on the same seed overlaps;
  - an invalid start is pulled apart;
  - a swap trades body centres, with no body outside;
  - the page's `envLiveProblems` (via ui-harness): clear, gap, overlap, and no clash on the other face.

Existing tests whose assertions changed (`tests/test_fast.py`):
- **`_copy`** now also copies `envelope.json` and `parts.glb` when the sandbox has them, so the board's envelope travels with it.
  - Without them, the switches' 0.3 mm notch overhang (accepted by `outside_ok_mm` in `envelope.json`) failed the gate. That was the cause of the 2 FAILs.
  - With `as_drawn`, it would be accepted anyway, because both switches are fixed and unmoved.
- **`HttpPlace`**: with `placement.json` the test asserted `moves ⊆ {HL, HR}`. That was the old fixed list, in which everything but the hubs was fixed. It now asserts that the anchors SW_L, SW_R and U_PD are not moved and that `report.problems == []`.
- **`HttpPlace`**: the default engine asserted `ghost_reused` **False**, because the KRT-judged winner was re-routed by fastroute. It now asserts **True**, with `report.engine == "fastroute"`: the candidates are judged by fastroute and the winner's ghost is kept.

## FILE LIST: code to copy into live, file by file

From `studio/trilha-stage2/` to `studio/trilha/`. **Drift check at 07:37:** none of these files changed in live after the 07:12 clone. Live's newest code file is `fastghost.py` at 06:53, and it is not in this list. Check again before copying:

```bash
cd "studio/trilha" && ls -l -D "%H:%M" server.py ui.html geom.mjs placelib.mjs tests/test_fast.py   # all older than 07:12?
```

New files:
1. `envelope.py`: trilha-envelope's, with `TRILHA_LIB` defaulting to its own `library/`, plus `moves_to_poses()`, `job()` and the CLI `job` door (JSON on stdin).
2. `envelope.schema.json`: as in trilha-envelope.
3. `tests/test_envelope.py`
4. `tests/test_envelope_hook.py`
5. `tests/js/envelope.test.mjs`
6. `tests/fixtures/envelope/` (the folder: `gambiarra/`, `rot90/` and `library/`)
7. `bench/place_envelope.py` (optional: the bench behind the numbers above)
8. `sandbox/ss-gambiarra/dist/index/envelope.json`: test data, needed by `test_envelope_hook.PlaceKeepsBodies`

Changed sandbox data (test data, replace whole):
9. `sandbox/ss-gambiarra/placement.json`: `fixed` = the anchors; the dead names are gone

Changed files (replace whole):
10. `server.py`
11. `placelib.mjs`
12. `geom.mjs` (additions only)
13. `ui.html`
14. `tests/test_fast.py`

**Not to copy:**
- `current-board` (it points at the sandbox).
- The rest of `sandbox/`: the rebuilt `parts.glb*` and the `envelopes.json` caches. `parts.glb.key` names the path and mtimes, so live's sandbox rebuilds its own glb offline on first use, which takes about 0.2 s. A copied glb would only be rebuilt again.
- The docs (README, FILES, CHANGELOG, BACKLOG), which another agent is updating in live.
- `library/`: live has newer cards (hubcap-gambiarra, hubcap-gambiarra-left, the waveshare card at 07:21). envelope.py will read live's own cards.

**The merge was simulated.**
- I cloned live as it was at 07:50 into the scratchpad, repointed its `current-board` at its own sandbox, and copied exactly items 1 to 14 into it.
- **Python: 149 run, 2 FAIL, 6 skipped. Node: 32 pass, 2 skipped.**
- A pristine live clone in the same scratch place gives the same 2 FAILs (`test_module3d` composed paths, `test_server3d` figure3d) and the same skips: 112 run, 2 FAIL, 6 skipped, and 25 pass with 2 skipped in Node. They come from tests that need `studio/`'s sibling folders, so they are artefacts of the location.
- In `studio/` itself, staging gives 149 OK and 34 pass.

After copying:
1. `~/.venvs/trilha/bin/python -m unittest discover -s tests` should give **149 OK**, and `node --test tests/js/` should give **34 pass**.
2. Restart trilha through Oraculo, because server.py changed. MERGE-AB's swap section says how: the runner restarts a tool that dies, and its `/restart` restarts a tool rather than stopping it.
3. Open the Components view. The silhouettes should appear and the Bodies list should read clear, or list the problems.
   - **New side effect:** the first visit to the Components view, and every `/place`, builds the board's envelope.
     - That calls `parts_glb`, which may build `parts.glb` and fetch models, as the 3D view already does.
     - It also writes `envelopes.json` beside `circuit.json`. On the real gambiarra that means `dist/index/`.
     - Opening the board does not do this. Only the Components view does.

**Not in any file: the real gambiarra has no `envelope.json` yet.**
- Until it gets one, `/place` on it uses the defaults: gap 0.5, no standoffs, no dog sweep, no switch-arm zones, and no `outside_ok` for the switches. Its switch overhang is then accepted only as drawn.
- The file is ready: `sandbox/ss-gambiarra/dist/index/envelope.json` (the fixture, with its fixed anchors corrected). It goes to `artworks/sunrise-sunset/pcb/gambiarra/dist/index/envelope.json` on the Trilha session's word.
- Its real `placement.json` still lists the dead names, and still fixes U1, U_CAN, C_BULK and D_5V_R.

## Open problems

1. **The live server's Python has no shapely.**
   - Every hand-move check is a subprocess, about 0.6 s on gambiarra and about 1.2 s on rev3, because each check rebuilds the board. That is fine on pointerup, and the drag itself uses the JS hull guess.
   - Two cures, both Edson's call:
     - run trilha's Oraculo cmd under `~/.venvs/trilha/bin/python`, which has numpy for the converter too;
     - or keep one `envelope.py` worker alive, the way the node pool does.
2. **The real gambiarra has no `envelope.json`.** Without it there are no standoffs, no dog sweep and no switch arms. Its `placement.json` still names dead parts and fixes U1, U_CAN, C_BULK and D_5V_R. Both files are ready in the sandbox, for the Trilha session to adopt.
3. **The hulls are conservative.**
   - They are convex, and SAT finds only edge-normal separations. An L-shaped body's inner corner is therefore blocked, and two bodies may be held slightly further apart than 0.5 mm.
   - Python, on the exact polygons, is the final gate. A move that the hulls reject but the polygons would accept is lost; the reverse cannot happen.
   - No placement failed because of this on either board.
4. **Pads are checked in JS only.** The new pad-to-pad rule (0.3 mm between two parts' pad boxes) is not in `envelope.py`'s gate. The ghost and verify still catch copper shorts. It replaces the old 1.2 mm pad-box gap, which held whole parts apart, including their bodies.
5. **The page's red has not been seen on the iPad.** It was checked headless only: a Playwright screenshot of the Components view, silhouettes dashed, C_BULK's part past the edge filled red, and the Bodies list and toast.
   - place_hook test-plan step 5 still stands: Edson compares the silhouettes with the 3D view, part by part.
6. **place_hook's open questions 2 to 7 stay open:**
   - no `parts3d.map.json` for gambiarra;
   - bare-face handedness;
   - keep-out sizes (dog sweep r 32.5–50 against 38–58, the M3 heads, the switch-arm zone);
   - a through-hole part's pins on the other face;
   - the source of truth for fixed parts (here: the union of placement.json `fixed` and the envelope's fixed anchors);
   - z as a prism.
7. **A fixed part's one-part leftovers are accepted as drawn.**
   - This applies only to a fixed part at its design pose: for example, the switches 0.3 mm over the notch when `envelope.py` has no `outside_ok_mm` for them.
   - This is an extension of envelope.py's rule for pairs, and the report lists the leftovers. If Edson wants them to fail `/place` instead, delete `as_drawn()` in `server.py`.
