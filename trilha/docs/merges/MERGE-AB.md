# MERGE-AB · trilha-fast (A) + trilha-fastroute (B) into a staging copy (2026-11-04)

Edson approved merging both forks. This folder, `studio/trilha-stage`, is the merged tool.

- **The live tool was not touched.** `studio/trilha` on port 8481 was not edited, restarted or called while its gambiarra search ran.
- **Staging ran only on port 8490.** It answers https and http there, through the same BothServer as live. Every staging server and node worker was stopped at the end.
- **Boards.** Only scratch copies of the forks' sandbox boards were used, all in the session scratchpad.

Sources: `studio/trilha-fast/FORK.md`, `studio/trilha-fastroute/FORK.md`, `system/optimize/research/2026-11-04-forks-results.md`.

## What staging does now

- **`/ghost` uses fastroute by default.**
  - It gives fewer jumpers than KRT on both boards, as the table below shows.
  - `?engine=krt` (on `/ghost`, or on the page's address) keeps the old router, now fast.
  - The other engines are `fastroute-j`, `freerouting` and `freerouting-j`.
  - `TRILHA_GHOST_ENGINE` changes the default.
- **`/place` is fork A's.**
  - The candidates run side by side in the node pool, and each one is judged by KRT with 3 tries.
  - The ghost the page then shows comes from the chosen engine:
    - **fastroute (the default):** the ghost is remade on the winner's moves, about 10 s on rev3.
    - **`engine=krt`:** the winner's KRT ghost is reused, so nothing is routed twice.
- **GND is never a plane.**
  - `make_ghost`, `run_place` and fastghost ignore any `"plane"` in a drawing or a placement file, and route GND like every net.
  - The drawing's `plane` key is left as it is: not added, not removed. Fork A's code removed it on `/place`, and I took that out.
  - The laser converter (`circuit2lbrn.py --moat`) and verify's pour still read the key as before. I did not change them, because that would change laser files. That is Edson's decision.

## File by file (staging against live as cloned at 06:41)

| file | from | change |
|---|---|---|
| `geom.mjs` | A step 1 | `mstPairs` is O(n²), with the same pairs in the same order |
| `placelib.mjs` (new), `place.mjs` | A step 1 | the placer as a library. The CLI is unchanged. |
| `ghostlib.mjs` (new), `ghost.mjs` | A step 2 | the ghost as a library. Windows (5, then 20 mm, then the full board) are on only for boards of 60 pairs or more. New flags: `--win`, `--patience`. ghost.json gains `try_log` and `win`. |
| `worker.mjs` (new) | A step 2 | the persistent node worker (`@@TRILHA` JSON lines) |
| `incremental.mjs` (new) | A step 5 | the incremental evaluator module. The loop that would use it is not built. |
| `server.py` | A step 3 + B | **A:** NodePool (`TRILHA_POOL`, default 8; worker log `$TMPDIR/trilha-worker.log`), `node_job`, `ghost_job`, parallel tries 2..N, `place_endpoint`, `_placement_conf` (`?placement=placement*.json`), parallel `_place_candidates`, the reused winner ghost, and the plane ignored. **B:** `GHOST_ENGINES`, `GHOST_ENGINE_DEFAULT`, `make_ghost_specctra`, `engine=` on `make_ghost`, `/ghost` and `/place`. **Kept from live:** `DEFAULT_PORT = 8481`, the real `raio_load` (both forks stubbed it), `/fresh.js`, the 3D routes. **Changed while merging:** `run_place(reuse_ghost=)`. The KRT winner ghost is copied in only when the engine is krt. `place_endpoint` reports `ghost_secs`. |
| `fastghost.py` (new) | B | the DSN exporter, the engine runner, and SES → ghost.json. **Changed while merging:** (1) `TOOLS` defaults to `trilha/tools`, not the fork's private folder. (2) A clear error when the fastroute binary or the Freerouting jar is missing. (3) **Pills are routed as their bounding rect** (`TRILHA_PILL_AS=pill` undoes it). (4) **The router keeps 0.31 mm** where the rule is 0.3 mm (`TRILHA_CLEAR_MARGIN`). ghost.json still says 0.3. See "verify.py found" below for why. |
| `netmap.py` | B | the ghost dict carries `engine` and `layers` |
| `ui.html` | B + merge | `?engine=` on the page's address goes to `/ghost` (B) and to `/place` (merge). The ghost line ends with the engine's name. |
| `node_modules/@tscircuit/krt-wasm/pkg-node` | A step 4 | the patched 0.1.9 (dedupe), copied from `~/.local/share/trilha-fast`. The npm original is beside it as `pkg-node.orig/`. |
| `tools/` (new) | B | `fastroute-0.1.14/fastroute` (sha256 `f83633fe…bdbe6`, checked), its `LICENSE` and `NOTICE`, `krt-wasm-0.1.9-dedupe/dedupe.patch`, and `README.md` (versions, sha256, the GPL note: subprocess only) |
| `tests/js/geom.test.mjs`, `place.test.mjs`, `worker.test.mjs`, `incremental.test.mjs`, `fixtures/rev3.*` | A | fork A's tests and the rev3 golden |
| `tests/test_fast.py` (new) | A + merge | fork A's tests. The ones that assert a reused ghost now pass `engine=krt`. New check: the default `/place` remakes a fresh fastroute ghost, and an unknown engine is refused. |
| `tests/test_fastghost.py` (new) | B | fork B's DSN, SES and end-to-end tests. The rule line expects the margin. |
| `tests/test_server.py` | merge | `test_ghost` runs both krt and fastroute and checks that the engine is stamped. An unknown engine is refused. |
| `sandbox/` (new) | A | fork A's sandbox gambiarra (with `placement-anchors.json`) and rev3, plane removed. `test_fast.py` needs them and skips without them. |
| `bench/`, `research/fastroute/` (new) | A, B | the forks' bench and measure scripts. `research/fastroute/bench.py` still writes its runs to `~/.local/share/trilha-fastroute/runs`. |
| `current-board` | staging only | points at `sandbox/ss-gambiarra`, so a staging server started by hand can never write to a real board. **Restore it at the swap** (see below). |
| `LIVE-AT-CLONE.sha256` (new) | staging only | sha256 of every live file at clone time (node_modules and `__pycache__` excluded), for the drift check |

## Tests

Python: `~/.venvs/trilha/bin/python -m unittest discover -s tests`. Node: `node --test tests/js/`.

| point | Python | Node |
|---|---|---|
| baseline (staging = live) | 104 OK | 23 pass |
| A1, the placer | 104 OK (this run's summary line was cut off; step 2's run is the proof) | 25 pass |
| A2, ghostlib + worker | 104 OK | 26 pass |
| A3, server.py | 104 OK | 26 pass |
| A4, patched krt-wasm | 104 OK | 26 pass |
| A5, incremental + test_fast + sandbox | 108 OK | 27 pass |
| B, fastroute engine | 112 OK | 27 pass |
| final (rect pills + margin) | **112 OK, 0 skipped** | **27 pass, 0 skipped** |

## Numbers (staging on :8490, scratch copies, GND routed, load average 10–15 throughout: the live search was running)

Every route was checked two ways:
- **verify.py** `check()` at `min_gap=0.3`, plus `check_smd`'s keep-out code. This is trilha's own checker, which models pills as their bounding rects.
- **`research/fastroute/measure.py`**, which uses the exact pad copper, with vias, holes and keep-outs.

| board · engine | pairs | jumpers | wall | verify shorts / gaps < 0.3 | measure violations / shorts |
|---|---|---|---|---|---|
| gambiarra (fork B copy) · fastroute | **30/31** | **1** | 1.1 s | 0 / 0 | 0 / 0 |
| gambiarra (B) · krt, 3 tries | 25/31 | 6 | 2.0 s | 0 / 0 | 0 / 0 |
| gambiarra (B) · krt, 6 tries | 25/31 | 6 | 1.7 s | 0 / 0 | 0 / 0 |
| gambiarra (B) · fastroute-j | 28/31 | 3 | 1.0 s | 0 / 0 | 0 / 0 |
| gambiarra (fork A copy) · fastroute | **31/31** | **0** | 0.2 s (after the margin; 30/31 before it) | 0 / 0 | 0 / 0 |
| gambiarra (A) · krt, 6 tries | 28/31 | 3 | 2.1 s | 0 / 0 | 0 / 0 |
| rev3 · fastroute (rect pills, final) | **121/134** | **13** | 10.3 s | **0 / 0** | 0 / 0 |
| rev3 · fastroute (exact pills, as in fork B) | 122/134 | 12 | 10.2 s | 0 / **5** | 0 / 0 |
| rev3 · fastroute-j (rect pills) | 120/134 | 14 | 10.1 s | 0 / 0 | 0 / 0 |
| rev3 · krt, 3 tries | 98/134 | 36 | 8.7 s | 0 / **1** | 0 / 0 (2 keep-out hits) |
| rev3 · krt, 6 tries | 103/134 | 31 | 8.5 s | 0 / **1** | 0 / 0 (2 keep-out hits) |

Against the results page:
- **Gambiarra.** fastroute's 30/31 with 1 jumper matches the page. KRT's 25/31 (fork B's copy) and 28/31 (fork A's copy) match each fork's own count.
- **rev3.** The 122/134 with 12 jumpers is reproduced exactly with the exact pills. KRT's 98 and 103 match fork A.
- **The two gambiarra copies differ.** Fork B's copy has HL/HR's I2 and I5 swapped and SW_R on D0 instead of D10. The live search has moved the real board on since then.

**/place, rev3, 4 candidates, 150k iterations:**

| engine of the final ghost | total | the placer + 4 KRT-judged candidates | final ghost |
|---|---|---|---|
| fastroute (the default) | **41.5 s** | ≈31.3 s | 10.2 s → 118/134, 16 jumpers, verify 0 / 0 |
| krt (`&engine=krt`) | **31.6 s** | 31.6 s (the winner's ghost is reused) | → 110/134, 24 jumpers, verify 0 shorts / 1 gap (J1's pill, as above) |

- The moves are identical in both runs and match fork A's: 147 → 25 crossings, 1562 → 1425 mm, 45 parts moved, KRT winner at 24 jumpers.
- The live tool takes 552 s for the same job.

### verify.py found: fastroute against pills as trilha cuts them

**What verify flagged.** With the exact pills, verify.py flagged 5 gaps on rev3's fastroute route:
- `CC1 to J1.pin7 0.106 mm`
- `GND to J1.pin7 0.112 mm`
- `V5_BUCK to U3.ON 0.222 mm`
- `GND to U3.VIN 0.258 mm`
- `GND to JP1.pin2 0.300 mm`, which is a rounding artefact

measure.py and fork B's own check showed 0 for the same route, because they measure the round-ended pill.

**Why this is a real problem.** trilha's laser converter draws a pill as its **bounding rect** (`circuit2lbrn.copper_shapes`: "so its ring is copper we keep"). verify.py and netmap measure it the same way. On a board cut by trilha, those corners are copper, so these gaps are real.

**The fix.** I changed `fastghost.py` so the router sees each pill as its rect, and keeps 0.31 mm, because netmap rounds pad sizes up by as much as 0.005 mm.
- Result on rev3: **121/134, 13 jumpers, 0 gaps by verify and by measure**, against the fork's 122/134 with 5 gaps.
- Do not read the one pair as the price of the rect pills. On fork A's gambiarra, which has no pills, the 0.01 mm margin alone moved fastroute from 30/31 to 31/31. A small change in the input moves this router by about ±1 pair, and each of these numbers comes from a single run.
- Both changes switch off: `TRILHA_PILL_AS=pill` and `TRILHA_CLEAR_MARGIN=0`.

**KRT has the same problem, and live has it today.** KRT's route has a 0.218 mm gap to J1's pill on rev3, in both 3 and 6 tries and in the `/place` ghost. KRT has the same model gap, and live trilha has it today. Its traces also enter the U1 keep-out by 0.055 mm in 2 places. I did not fix KRT. See the open problems.

## Left out, and why

- **The Freerouting jar** (64 MB in Dropbox). It only feeds two engines that lose to fastroute everywhere. The engines stay wired: point `TRILHA_FREEROUTING_JAR` at `~/.local/share/trilha-fastroute/tools/freerouting-2.5.0/freerouting-2.5.0.jar`. Without it they refuse with a clear message.
- **Both forks' `raio_load` stubs and port numbers.** Live's are kept.
- **Fork A's removal of the drawing's `plane` key on `/place`.** "Ignored" should not mean deleted (see above).
- **Fork A's FORK.md and fork B's FORK.md/html.** They stay in the forks. The forks are not deleted.
- **README / FILES / CHANGELOG.** I did not update them for the new files. That is for the Trilha session after the swap.
- **Not built in either fork, and not built here:** the placer judging candidates with fastroute, 3D silhouettes (O21), the adaptive loop, and pin swaps and hubs as variables.

## Open problems

1. **`/place` makes fastroute's result worse on rev3.** The placer picks the candidate KRT likes best. fastroute then routes that placement at 118/134 with 16 jumpers, against 121/134 with 13 on the drawing as it is. The next step both forks name is to judge candidates with fastroute: at about 10 s per candidate on rev3, 4 candidates fit in the pool.
2. **KRT's pill gap** (0.218 mm at J1 pin 7) and its 0.055 mm intrusion into the U1 keep-out. They are in live trilha today and are not caused by this merge. The fix would be to pass pills to KRT as rects too, in ghostlib's obstacle list.
3. **`tries` means nothing to fastroute.** The page still says "routing the ghost … (N orderings)" when fastroute routes. fastroute's own effort is fixed: multi-start 4, max-time 10 s.
4. **A fresh `npm i` drops the krt-wasm patch.** It costs speed, not correctness. `tools/README.md` says how to restore it, and the patch is worth sending upstream to tscircuit/krt-wasm.
5. **fastroute is a binary built on this Mac** (arm64). Another Mac needs its own build from the tarball named in `tools/README.md`.
6. **The /place timings carry contention** from the live search (load 10–15). Pair and jumper counts are exact. The seconds may be 15–30 % high.

## How to swap staging into live

Only when the gambiarra search on 8481 has finished, and on Edson's go. Oraculo's runner (`studio/oraculo/supervisor.py`) restarts a tool that dies within seconds, and its `/restart` restarts a tool rather than stopping it, so killing the 8481 process would only bring the old server back in the old folder. The runner does stop for good a tool that leaves `tools.json` (it re-reads the file when it changes). So the swap takes trilha out of `tools.json` for a minute:

1. **Check for drift** (from `studio/`):
   ```bash
   cd trilha && shasum -a 256 -c archive/merge-20261104/LIVE-AT-CLONE.sha256 | grep -v ': OK$'; cd ..
   ```
   *(Since the 2026-11-04 cleanup the hash list lives in `trilha/archive/merge-20261104/`; at swap time it was `../trilha-stage/LIVE-AT-CLONE.sha256`.)*
   Also look for files new in live since 06:41. Port every change into staging by hand, reading both copies. `current-board`, `projects.json` and `recent-boards.json` are the exception: step 5 copies them back.
2. **Stop trilha for good.** Copy `studio/oraculo/tools.json` to `tools.json.bak`, then delete the `{"id": "trilha", ...}` entry from `tools.json`. Within a few seconds the runner stops it.
3. **Guard.** `lsof -iTCP:8481 -sTCP:LISTEN` must print nothing. Wait until it does, and do not go on while it prints anything.
4. **Rename** (in `studio/`): `mv trilha trilha-pre-AB && mv trilha-stage trilha`.
5. **Put live's pointer files back:** `cp trilha-pre-AB/current-board trilha-pre-AB/projects.json trilha-pre-AB/recent-boards.json trilha/`
6. **Start it.** Put `tools.json.bak` back as `tools.json`, so the trilha entry returns unchanged. The runner starts `python3 server.py --port 8481` in `studio/trilha`, which is now the merged tool.
7. **Check it:**
   - `~/.venvs/trilha/bin/python -m unittest discover -s tests` should give 112 OK, and `node --test tests/js/` should give 27 pass.
   - Open the page and **press ghost once**. The ghost already on disk carries no engine, so the line reads "krt" until a new ghost is made. After the press it should end in "fastroute".
   - That press is also the first run under Oraculo's `python3`. The staging runs used `~/.venvs/trilha`. It proves that node, the pool and `tools/fastroute-0.1.14/fastroute` all start there.
   - `?engine=krt` on the page address routes with KRT.

`sandbox/` and `tools/` come along in the rename. Nothing outside the folder is needed: node_modules is part of the folder, holds the patched krt-wasm, and is Dropbox-ignored like live's.

**Memory.** The always-on server now keeps up to 8 node workers of about 300 MB each, alive after the first ghost or /place, so about 2.4 GB at most. `TRILHA_POOL=<n>` in the tool's environment lowers that.

## How to roll back

1. Take trilha out of `studio/oraculo/tools.json`, as in swap step 2.
2. Wait until `lsof -iTCP:8481 -sTCP:LISTEN` prints nothing.
3. In `studio/`: `mv trilha trilha-AB && mv trilha-pre-AB trilha`.
4. If `current-board`, `projects.json` or `recent-boards.json` changed after the swap, copy them from `trilha-AB`.
5. Put the trilha entry back in `tools.json`.

The old tool stays untouched in `trilha-pre-AB` until someone deletes it. Mind the Dropbox delete quirk: an `rm` right after a move gets restored.

Partial rollbacks, without the rename:
- **KRT as the default ghost again:** set `TRILHA_GHOST_ENGINE=krt` in the tool's environment.
- **The npm krt-wasm again:** in `node_modules/@tscircuit/krt-wasm`, run `rm -rf pkg-node && mv pkg-node.orig pkg-node`.
