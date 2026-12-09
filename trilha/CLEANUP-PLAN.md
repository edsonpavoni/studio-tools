# CLEANUP-PLAN · trilha after the three 2026-11-04 merges

*Read-only audit, 2026-11-04 08:00–08:40.*
- *Nothing in the tool was edited. The only file written is this one.*
- *No HTTP server was started, and port 8481 was not called.*
- *`studio/trilha-stage3` was not read.*
- *For timings, I ran the 100 non-HTTP Python tests and the node suite in place, with `-B`. They spawned node workers and fastroute subprocesses, opened no port, and wrote nothing into the tool: `find -newermt 08:15` was empty afterwards.*

**Apply this only after the stage3 merge (the search loop) has landed.** Then re-run the grep checks marked "re-check".

## How to read this

- **Tags**
  - **[safe]** means files move or a doc changes, and no running code reads that path.
  - **[needs a restart]** means `server.py` or a file it serves changes, so trilha needs a restart through Oraculo (see MERGE-AB "How to swap": take the `trilha` entry out of `studio/oraculo/tools.json`, wait for `lsof -iTCP:8481 -sTCP:LISTEN` to print nothing, put the entry back).
  - **[risky]** means the change can break other sessions, tests or the merge workflow.
- **Risk** is rated small, medium or high.
- **Use plain `mv`, never `git mv`.** `studio/` is a git repo that holds the Trilha session's uncommitted work, and the forks' rule is no git commands there.
- **Dropbox delete quirk.** An `rm` right after a `mv` gets restored. Delete in a later sitting than the move, and check a few minutes later that the folder did not come back.
- **T** = the two suites, run from `studio/trilha` after every step:
  ```bash
  cd "/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/trilha"
  ~/.venvs/trilha/bin/python -m unittest discover -s tests     # 149 OK today, plus stage3's
  node --test tests/js/                                          # 34 pass today, plus stage3's
  ```
  Record the new baseline right after the stage3 merge, and compare every step against it.

---

## 0 · Headline findings

1. **The engine files must stay at the tool root.** Every core resolves its paths from `HERE` = the root:
   - `server.py` has about 30 `os.path.join(HERE, …)` calls.
   - `ghostlib.mjs:26-28` hard-codes `HERE/node_modules/@tscircuit/...`.
   - `circuit2lbrn.py`, `gerber2lbrn.py` and `fastghost.py` put `dirname(__file__)` on `sys.path`.
   - Other sessions import these files by their root paths (section 2).

   An `engine/` folder would mean edits in about 40 places and in 4 external callers, for no gain in behaviour. The proposed tidy-up therefore moves only one-offs, records and caches.
2. **Production and the HTTP tests run different Pythons.**
   - `studio/oraculo/tools.json` (07:53) now starts trilha with `~/.venvs/trilha/bin/python server.py --port 8481`. Live therefore runs `envelope` **in-process**.
   - `tests/common.py:27` still sets `SERVER_PY = /opt/homebrew/bin/python3`. So `test_server`, `test_server3d` and `test_fast.HttpPlace` exercise the **subprocess** envelope path, which production no longer uses.
   - MERGE-ENVELOPE "Where shapely runs" describes the old state.
3. **`MERGE-ENVELOPE.md` exists only in `studio/trilha-stage2`, and `place_hook.md` only in `studio/trilha-envelope`.**
   - Live code comments cite both: `ui.html:824`, `tests/test_envelope_hook.py:1`, `tests/js/envelope.test.mjs:1` and `server.py:896`.
   - Copy them in before those folders go.
4. **stage2 is fully merged.** `server.py`, `ui.html`, `placelib.mjs`, `geom.mjs`, `envelope.py`, the tests, `fastghost.py`, `netmap.py` and `shapes3d.py` are byte-identical to live. Its only unique files are `MERGE-ENVELOPE.md` and 4 rebuildable caches in `sandbox/`.
   - `trilha-pre-AB` holds **no file that live lacks** (`node_modules` and `__pycache__` excluded).
5. **No `raio_load` stub is in live.**
   - `server.py:1337-1357` is the real loader. It runs `../raio/raio.py load` with `RAIO_NO_USB=1`, and the page calls it from `ui.html:3261`.
   - The stubs were only in the forks (`trilha-fast`, `trilha-fastroute`, `trilha-3d`), which are gone, and MERGE-AB "Left out" confirms that live's loader was kept.
   - The fork notes that remain in live are comments: `server.py:397, 618, 1883`.
6. **The Python suite is dominated by 6 tests, about 57 s of the 61 s measured.** See section 4.

---

## 1 · Dead, dormant or duplicated code

### 1a · Files: who uses each one

Evidence: grep of the import, subprocess and serve calls inside `studio/trilha`, plus the external grep in section 2.

| file | used by | verdict |
|---|---|---|
| `server.py` | Oraculo (`tools.json` cmd), sessions (`python3 studio/trilha/server.py <cj>`), tests, `bench/*`, `research/fastroute/*` | core, stays at root |
| `netmap.py`, `verify.py` | server, circuit2lbrn, fastghost, tests, bench | core |
| `lbrn.py` | circuit2lbrn, gerber2lbrn, the `make_*` scripts, **`studio/raio/tests/lbrn_pwrow.py`** (`parents[2]/"trilha"`), memory `raio-*` | core, **pinned by raio** |
| `negative.py` | `circuit2lbrn.py:468,510,608` (lazy import), `tests/test_negative.py` | **core, not a one-off** |
| `gerber2lbrn.py` | `circuit2lbrn.py:39` imports `parse_svg_polylines, auto_register, bbox, near` | **core** (the helpers live here). The Gerber route itself is rarely used. |
| `circuit2lbrn.py` | `server.py:289,1279` (subprocess), tests | core |
| `fastghost.py` | `server.py:642` (subprocess), tests, `research/fastroute/*`, **`artworks/sunrise-sunset/pcb/gambiarra/tools/search-scratch/fasteval/fast.py:16-18`** (`sys.path.insert(0, ROOT + "/studio/trilha")`, `import fastghost`) | core, **pinned by the gambiarra search** |
| `envelope.py` + `envelope.schema.json` | `server.py:905` (in-process import, else subprocess), tests, `bench/place_envelope.py` | core. Keep the schema id string `trilha-envelope/envelope@1`: it is a constant inside real boards' `envelope.json`, not a path. |
| `shapes3d.py`, `shapes3d.mjs`, `board3d.mjs`, `parts3d.mjs`, `module3d/` | server, `shapes3d.py:47,51,53,422,769,1008` | core (3D) |
| `geom.mjs` | placelib, ghostlib, incremental, tests | core, shared, **no duplicate helpers among the .mjs files** |
| `placelib.mjs` / `place.mjs` | worker.mjs; `place.mjs` is the CLI that `server.py:556` falls back to, plus tests and benches | keep both |
| `ghostlib.mjs` / `ghost.mjs` | worker.mjs; `ghost.mjs` is the `_cli_ghost` fallback (`server.py:516-536`), plus tests | keep both |
| `worker.mjs` | `server.py:418` (NodePool) | core |
| `incremental.mjs` | tests and `bench/incbench.mjs` only, today | **not dead.** It was built for the adaptive loop, and stage3's search loop is likely its first consumer. Re-check after the merge. |
| `ui.html`, `home.html`, `home.js`, `home-draw.js`, `view3d.js`, `vendor/*`, `studio.css`, `motion.js`, `fresh.js`, `icon-180.png`, `manifest.webmanifest` | served by name from root (`server.py:1551-1611`, `STATIC_3D`/`VENDOR_3D` at 357-358) | stay at root. The served allowlist pins them. |
| `studio.css` + `motion.js` | refreshed by `studio/jeitinho/transmute.py sync`, which finds every `studio.css` that starts with its header and drops `motion.js` beside it | fine anywhere for the sync, but the server allowlist pins them |
| `gambiarra.html` + `modules/*.js` + `/api/bench`, `/api/event` | `server.py:1577` serves it; nothing in the home or `ui.html` links to it (reached by URL only); data in `artworks/sunrise-sunset/sunrise-sunset.trilha/` (`server.py:1502`) | **dormant page** (the 0.3 bench, 2026-10-27). Keep it, and ask Edson whether it lives. |
| `components.json` | `server.py:1421` (LCSC → name) | keep (a 1-entry table) |
| `notes/` (empty) | `server.py:1363` (`NOTES`, the blackboard notes) | keep, it is the notes store |
| `asks.json` | `shapes3d.py:47` | keep (real data) |
| `projects.json`, `recent-boards.json`, `current-board` | server pointer files; tests hash them | keep, **never move** |
| `make_holes5.py`, `make_mount_coupon.py`, `make_width_coupon.py` | **nothing imports them.** The docs call them **live**: README:82 "the live coupon generators", `archive/README.md:19-21` "Still live in the tool root", BACKLOG:127 and :211 (open tasks: the S85 square, the unrun width coupon), `MATERIAL-QIMOO-FR4.md:57`, `coupon/SCORE-HOLES4.md:8`. They put `dirname(__file__)` on `sys.path` for `lbrn` and write **cwd-relative** `coupon/…`. | **Not superseded, so not `archive/`.** Either leave them at root, or move them to `scripts/coupons/`, with the `sys.path` changed to the parent and `coupon/` made relative to the tool root. That is the Trilha session's call (optional step 2b). |
| `LIVE-AT-CLONE.sha256` (60 KB) | MERGE-AB swap step 1 only | staging leftover. Move it to `archive/merge-20261104/`. |
| `B6-PCB-RECIPE.md`, `MATERIAL-QIMOO-FR4.md`, `COUPON-RUN-2026-08-18.md` | pinned by `studio/raio/research/materials.json` (lines 1638, 2414-2582) and `raio/research/0{1,4,5}-*.md` | **stay at root** |
| `PLAN-SMD.md`, `PROBLEMS.md`, `README.md`, `FILES.md`, `BACKLOG.md`, `CHANGELOG.md`, `PLAN.md` | memory pins (`trilha-own-3d-viewer`, `rascunho-tool-state`), `studio/README.md:62`, `.claude/commands/tools.md:16`, the BACKLOG/README cross-links | **stay at root** |
| `PLAN-BOARD.md` | cited in `circuit2lbrn.py`, `verify.py` (comments), README, BACKLOG | stays. Moving it means editing code comments, for nothing. |
| `MERGE-AB.md`, `UI-REVIEW-2026-10-22.md/.html` | cited only by trilha's own README/BACKLOG/CHANGELOG | can go to `docs/` (step 3) |

### 1b · Endpoints with no HTTP test

These are **not dead.** `/parts.glb` is returned inside `/parts3d`'s JSON, and `/export?kind=…` is built by a template string at `ui.html:3330-3338`.

| route | the page calls it from | HTTP test? |
|---|---|---|
| GET `/draw` | home.js, home-draw.js, gambiarra.html | no |
| GET `/modules/…`, `/api/bench`, `/gambiarra` | gambiarra.html | no |
| POST `/api/event` | gambiarra.html, modules/ledger.js | no (writes `ledger.jsonl` in artworks) |
| GET `/recents` | nothing in the pages; it is for sessions | no |
| GET `/export?kind=lbrn\|fittest\|handroute\|raio` | ui.html burn screen | no |
| GET `/traces` | ui.html | no |
| GET and POST `/ghost` over HTTP | ui.html | only the in-process `make_ghost` (`test_server.Direct.test_ghost`) |
| GET `/envelopes.json` | ui.html | no (in-process `envelope_check` only) |
| GET `/parts.glb` | view3d via `/parts3d` | no |
| static allowlist (`/fresh.js`, `/motion.js`, `/studio.css`, `/view3d.js`, `/vendor/*`) | every page | no |
| POST `/raio/load` | ui.html | deliberately never called (it changes what raio holds) |

### 1c · Dormant or duplicated code inside files

| where | what | proposal | tag / risk |
|---|---|---|---|
| `server.py:1948-1983` | `_tls_context`, `_BothMixin` and `BothServer` are a copy of cravado's mixin. The comment says "move to studio/oraculo/both.py once that shared module exists", and **it exists now** (`studio/oraculo/both.py`, `BothMixin`, `BothServer`, `tls_context`, same certs). | Replace it with `sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "oraculo")); from both import BothServer`, which removes about 35 lines. | [needs a restart] · medium (TLS on the iPad: check https://edsons-macbook-pro.local:8481 and plain http after the restart) |
| `ui.html:2610-3083` (about 470 lines, 13 % of the page) | the schematic / legend view, **DORMANT since 2026-10-22**. Its only door is `probe()` → `setView("schem")`. Hooks outside the block: `draw()` at 1435, the `schemPan` pointer handlers, `setView`/`#flipWrap`, `showPanels` "Legend", `fitView`'s `SILK_MARGIN`/`SILK_FOOT`. | Leave it unless Edson retires it. If he does, cut the block plus the 5 hooks in one step, and keep a copy in `archive/ui-schem-20261104.html`. | [needs a restart: page reload only] · medium |
| `ui.html:825-846` `envRot` / `envSat` | the same maths as `geom.mjs` `rotA` / `satDepth` | **Keep.** The page is one file on purpose, because the server serves an allowlist, and `tests/js/envelope.test.mjs` checks that the page's guess agrees with geom. | none |
| `placelib.mjs:42` | the pin-swap path, "NOT USED IN PRODUCTION" | Keep: it is tested (`place.test.mjs`), and stage3's search may use swaps. Re-check after the merge. | none |
| `server.py:134, 227, 252, 280, 1261` `legacy_path` (`traces.json`, before 2026-08-25) | read when no `.handroute` exists | Keep. FILES.md says that old drawings are history and stay readable. | none |
| `server.py:516-536` `_cli_ghost`, `556` place CLI | one-shot fallbacks when the NodePool is unavailable | Keep. They are the safety net when node workers die. They have no test of the fallback itself (section 4). | none |

### 1d · Splitting `server.py` (2021 lines)

| lines | section | candidate module | shared state / coupling | risk |
|---|---|---|---|---|
| 1-56 | docstring, imports, `VERSION`, `HERE`, `POINTER`, `RECENTS`, `DEFAULT_PORT` | stays | n/a | n/a |
| 57-124 | `lan_ip`, `local_name`, the pointer (`read_pointer`, `read_recents`, `project_name`, `set_pointer`) | `trilha_board.py` | `POINTER`, `RECENTS` | medium |
| 126-339 | `class Board`, `_cache`, `CONVERTER_PY`, `current_board()` | `trilha_board.py` | `_cache` is read by `main()` (2000); tests use `server.Board` and `server.CONVERTER_PY` | high |
| 341-396 | the 3D helpers: `find_node`, `plated_drills`, `STATIC_3D`, `VENDOR_3D` | `trilha_3d.py` | `find_node` is used by the pool and by tests (`server.find_node`) | medium |
| 397-617 | NodePool, `_Worker`, `POOL`, `_cli_ghost`, `node_job`, `ghost_job` | `trilha_pool.py` | `POOL` is a module singleton with an `atexit` hook; tests call `server.node_job` | high |
| 618-711 | `GHOST_ENGINES`, `specctra_job`, `make_ghost_specctra`, `make_ghost` | `trilha_route.py` | tests call `server.make_ghost` | high |
| 712-894 | `place_endpoint`, `_placement_conf`, `run_place`, `_place_candidates` | `trilha_route.py` | **calls `parts_glb` and `envelope_check` through module globals**, which `tests/test_envelope_hook.py:42,199,211` monkeypatch on `server` | **high: a split silently un-patches the tests** |
| 895-1008 | the envelope glue (`ENVELOPE_PY`, `_env_cache`, `envelope_check`, `as_drawn`) | `trilha_envelope_glue.py` | monkeypatched, as above | high |
| 1009-1087 | `parts_glb` | `trilha_3d.py` | monkeypatched, as above | high |
| 1088-1359 | burn preview + raio bridge (`_RAIO_BRIDGE`, `burn_build`, `burn_public`, `raio_load`) | `trilha_burn.py` | `_burn_cache`; tests read `server.RAIO_DIR`, `server._RAIO_VENV`, `server.burn_build` (`test_server.py:266-282`) | medium |
| 1360-1453 | the home's lists (`projects_list`, `components_list`, `_plist`) | `trilha_home.py` | **uses `netmap.extract`, `verify.check` and `project_name`** (block lines 30, 39, 70) | medium |
| 1454-1497 | `WAIT_PAGE`, `wait_page()` | `trilha_home.py` | **reads `_cache["error"]`, `read_pointer()` and `read_recents()`** (block lines 120-133) | **high**: needs server's live `_cache` |
| 1498-1531 | the gambiarra bench (`GAMBIARRA_DIR`, `gambiarra_read`, `gambiarra_append`) | `trilha_home.py` | none | small |
| 1532-1936 | `class H`: GET at 1545-1739, POST at 1740-1935 | stays | everything | n/a |
| 1937-1946 | `running_server` | stays | n/a | n/a |
| 1948-1983 | TLS mixin | **delete**, use `../oraculo/both.py` (1c) | n/a | medium |
| 1985-2021 | `main()` | stays | `_cache` | n/a |

**Recommendation.** Do only the cheap parts:
- the TLS swap, which removes 35 lines;
- at most, the gambiarra bench (1498-1531) and `components_list`.

Do **not** move `wait_page` or `projects_list` into a new module that does `import server`. Oraculo runs `server.py` as `__main__`, so `import server` loads a **second copy** of the module, with its own `_cache` and its own `POOL` of node workers. If they move, pass `_cache`, `read_pointer` and the rest in as arguments.

**Defer the rest.** Two reasons:

1. **Monkeypatching.** The tests patch `server.parts_glb` and `server.envelope_check`. Once those functions move, callers in the new module no longer see the patch, and the tests would rebuild `parts.glb` and call the real envelope **without failing**.
2. **The fork-merge workflow.** Every merge so far was "replace `server.py` whole" plus a `LIVE-AT-CLONE.sha256` drift check. A split makes every fork cloned before it unmergeable that way.

If the full split is ever done:
- do it only when **no fork of trilha is open**;
- keep `server.py` re-exporting every name the tests and benches use;
- change the monkeypatches to patch the defining module.

---

## 2 · Structure: external references that pin a path

Method: grep of the whole `0000 AI` tree for `studio/trilha`, `../trilha` and `trilha/<file>`, skipping `node_modules`, the trilha folders, and Dropbox *dataless* (online-only) files, which hang `grep`. Then `~/.claude/projects/*/memory/`.

| external file | pins | kind |
|---|---|---|
| `studio/oraculo/tools.json:27-33` | `dir: ../trilha`, `cmd: [~/.venvs/trilha/bin/python, server.py, --port, 8481]` | **code**: the start command |
| `studio/oraculo/make_icons.py:8` | `../trilha/icon-180.png` | code |
| `studio/jeitinho/augury.py:8` | `studio/trilha/ui.html` | code (the design audit) |
| `studio/raio/tests/lbrn_pwrow.py:10-11` | `parents[2]/"trilha"` → `from lbrn import LbrnDoc, Layer` | **code** |
| `artworks/sunrise-sunset/pcb/gambiarra/tools/search-scratch/fasteval/fast.py:16-18` | `ROOT + "/studio/trilha"` → `import fastghost` (which imports `netmap`) | **code** (the gambiarra search). Re-check after stage3: the new loop may add more. |
| `server.py:1099` → `../raio`, `:1502` → `../../artworks/sunrise-sunset/sunrise-sunset.trilha`, `:1566` → `../rascunho`, `:1953` → `../oraculo/certs` | trilha's own pins on its siblings | code: `server.py` must stay at `studio/trilha/server.py` |
| `tests/common.py:19-20` → `research/smd-3d/smd-test/…`, `../instrument/versions/2026_the-source/pcb-v3`; `tests/js/ghost.test.mjs:13` → `../../artworks/sunrise-sunset/pcb/rev2`; `test_server.py:185` → `../rascunho`; `test_module3d` → `studio/cravado/figures.py` | test data inside `research/` and in sibling folders | **`research/smd-3d` is test data and cannot move** without editing `common.py` and `tests/js/ghost.test.mjs:57` |
| `artworks/sunrise-sunset/pcb/rev2/placement.json`, `rev3/placement.json` | `studio/trilha/place.mjs` | text in a `"_"` comment |
| `artworks/sunrise-sunset/pcb/gambiarra/dist/index/parts3d.map.json` | `studio/trilha/docs/PART-SHAPES.md` | text |
| `studio/cravado/parts/gim4305-10/part.json:404`, `artworks/sunrise-sunset/sunrise-sunset.trilha/profissa/rev3/board.json:40` | `studio/trilha/library/gim4305-10/…` | data (cravado is read-only for us). **`library/` cannot move.** |
| `studio/raio/research/materials.json` (1638, 2414-2583) + `raio/research/01,04,05-*.md` | `B6-PCB-RECIPE.md`, `MATERIAL-QIMOO-FR4.md`, `COUPON-RUN-2026-08-18.md`, `lbrn.py`, `circuit2lbrn.py`, `reference/ToR_008-REFERENCE.lbrn2` | data/docs. **`reference/` cannot move.** |
| `_next.md:153` | `studio/trilha/research/0.3/found/2025-steadywin-can/` | doc. **`research/0.3` cannot move.** |
| `.claude/commands/tools.md:16`, `studio/README.md:62-75` | `python3 studio/trilha/server.py <circuit.json>`, `README.md`, `BACKLOG.md`, `PLAN.md`, `B6-PCB-RECIPE.md`, `gerber2lbrn.py` | docs/commands |
| memory (`~/.claude/projects/*/memory/`) | `studio/trilha/server.py`, `current-board`, `lbrn.py`, `PLAN-SMD.md`, `PROBLEMS.md`, `vendor/` | the session's memory pins |
| `system/optimize/BACKLOG.md`, `system/optimize/research/*`, the `artworks/sunrise-sunset/pcb/*/LOG.md` and `PROMPT-*.md` files | many file names | history; do not rewrite |
| `studio/oraculo/strays-ledger.json:862-930` | `studio/trilha-3d`, `studio/trilha-fast` (gone) | stale ledger rows (Oraculo's file; tell the Oraculo session) |

| **not checked: online-only (dataless) files** | 189 code files (`.py/.sh/.js/.mjs/.json`) in `studio/cravado` (7: e.g. `glossary.py`, `serve.sh`, `v2/*`), `studio/capitu/tests` (3), `studio/jeitinho/research` (about 12), and `artworks/sunrise-sunset` (the rest: `band-bench/*`, `bloom-bench/*`, `pcb/rev1,rev2/.tscircuit/cache`). Grep hangs on them until Dropbox downloads them. | Before any move, list them with `find studio/cravado studio/capitu studio/raio studio/oraculo studio/jeitinho artworks/sunrise-sunset -type f -flags +dataless \( -name '*.py' -o -name '*.sh' -o -name '*.js' -o -name '*.mjs' -o -name '*.json' \) -not -path '*/node_modules/*'`, make them available offline, and re-grep. |

Among the files that **could** be read, no code in `studio/capitu` or `studio/cravado` pins a trilha path (cravado appears only in the two data rows above). The online-only files listed in the last row are unchecked.

### The proposed layout (minimal, by plain `mv`)

```
studio/trilha/
  server.py ui.html home.* view3d.js fresh.js motion.js studio.css vendor/ icon-180.png manifest.webmanifest   (served, pinned)
  netmap.py verify.py lbrn.py negative.py gerber2lbrn.py circuit2lbrn.py fastghost.py envelope.py(+schema)
  shapes3d.py shapes3d.mjs board3d.mjs parts3d.mjs geom.mjs placelib.mjs place.mjs ghostlib.mjs ghost.mjs worker.mjs incremental.mjs
  module3d/ modules/ library/ tools/ reference/ coupon/ notes/ sandbox/ tests/ research/ node_modules/
  current-board projects.json recent-boards.json components.json asks.json package*.json gambiarra.html
  README FILES BACKLOG CHANGELOG PROBLEMS PLAN PLAN-SMD PLAN-BOARD B6-PCB-RECIPE MATERIAL-QIMOO-FR4 COUPON-RUN (.md + .html twins)
  docs/  PART-SHAPES.md  place_hook.md  merges/MERGE-AB.md  merges/MERGE-ENVELOPE.md  merges/MERGE-STAGE3.md  reviews/UI-REVIEW-2026-10-22.md(.html)
  bench/ (kept where it is: bench/*.py compute the tool root as dirname(dirname(__file__)), so moving one level deeper breaks them)
  archive/  merge-20261104/LIVE-AT-CLONE.sha256  (+ what is there now)
  scripts/coupons/  make_holes5.py make_mount_coupon.py make_width_coupon.py   (optional, step 2b, with a 2-line path fix; else they stay at root)
```

What stays out of `engine/`, and why: `ghostlib.mjs:26-28` (node_modules from `HERE`), the `sys.path` pins in 4 external and 3 internal callers, the server's allowlist served from root, and every fork's "replace the file whole" merge.

---

## 3 · Leftovers, caches, sibling copies

### 3a · Inside `studio/trilha`

| path | size | what | action | tag / risk |
|---|---|---|---|---|
| `node_modules/` | 793 MB | Dropbox-ignored (`com.apple.fileprovider.ignore#P: 1`), so local disk only. It holds the **patched** krt-wasm (`pkg-node`, the npm original in `pkg-node.orig/`). | keep. Never `npm i` without re-applying `tools/krt-wasm-0.1.9-dedupe/dedupe.patch`. | none |
| `sandbox/ss-gambiarra` | 19 MB | test board copy. Besides what the tests need (`dist/index/{circuit.json, board.handroute, ghost.json, envelope.json, parts.glb*}`, `placement*.json`, `models3d/`), it carries 23 `*.tsx.bak`, `climb-best.json`, `sweep2/3.json`, 55 `handroute-history/` snapshots (written by staging servers whose pointer was the sandbox), 8 prompt/log `.md/.html`, `board-95-3d.stl` | slim it later: move the extras to `archive/sandbox-extras-20261104/`. First confirm by grep that no test reads them (`grep -rn "sweep\|climb\|\.bak\|handroute-history" tests`). | [safe] · small |
| `sandbox/ss-rev3` | 13 MB | test board copy, including 3 datasheet PDFs (2.9 MB) | the PDFs could go to `archive/` | [safe] · small |
| `sandbox/*/dist/index/parts.glb`, `parts.glb.json`, `parts.glb.key`, `envelopes.json` | 11.7 MB | rebuildable caches (MERGE-ENVELOPE: "a copied glb would only be rebuilt again") | ignore them, and keep the files (`test_fast._copy` copies `parts.glb` when present, which saves a rebuild) | [safe] |
| `research/` | 27 MB | `smd-3d/` (**test data**), `0.3/` (**pinned by `_next.md`**), `connectors/` 14 MB (a gallery), `ghost-krt/` 2.5 MB (the KRT study, superseded by fastroute), `fastroute/` (the bench scripts: they compute the tool root as `dirname(dirname(HERE))`, so do not move them; `bench.py` writes to `~/.local/share/trilha-fastroute/runs`, which no longer exists) | stays. Note in `research/fastroute/` that the runs folder is gone. | none |
| `archive/` | 608 KB | old coupons, `docs-20261104/`, `pre-part-shapes-20261104-004537/` (gitignored) | keep | none |
| `coupon/` | 340 KB | the measurement record (laser files + score sheets) | keep (`archive/README` points at it) | none |
| `bench/` | 24 KB | the forks' bench (`bench.py`, `boardjson.py`, `clearance.py`, `place_envelope.py`, `incbench.mjs`) | keep where it is | none |
| `tests/fixtures/` | 24 MB | `board3d-gambiarra` 16 MB, `envelope` 5.7 MB, 4 glbs | keep (they are what the tests read) | none |
| `__pycache__/`, `tests/__pycache__/`, `research/fastroute/__pycache__/` | 552 KB+ | ignored | none | none |
| `module3d/cache/` | 1.7 MB | ignored | none | none |
| `LIVE-AT-CLONE.sha256` | 60 KB | staging leftover | → `archive/merge-20261104/` (step 2) | [safe] |

**`.gitignore` additions.** Generated files that are not ignored today:

```
# rebuildable caches beside any circuit.json (sandbox and tests)
**/dist/index/parts.glb
**/dist/index/parts.glb.json
**/dist/index/parts.glb.key
**/dist/index/envelopes.json
sandbox/*/dist/index/handroute-history/
```

The real boards live outside this repo, so these patterns touch only `sandbox/` here. **`.gitignore` does not untrack files that are already committed.** Git was not used in this audit, so whether they are tracked is unknown. If they are, the Trilha session decides about `git rm --cached` (it owns the uncommitted work in `studio/`). The README/BACKLOG `.html` twins are rendered from the `.md` (jeitinho `render.py`), but Edson reads them. Keep them tracked.

### 3b · Sibling folders in `studio/`

`du` numbers include `node_modules`. That folder is Dropbox-ignored and in the APFS clones partly shared, so the freed space is an **upper bound**.

| folder | size (non-node_modules) | state | when it can go | how | tag / risk |
|---|---|---|---|---|---|
| `studio/trilha-stage2` | 906 MB (about 113 MB) | **merged.** Every code file is byte-identical to live. Its unique files are `MERGE-ENVELOPE.md` and 4 caches. | as soon as `MERGE-ENVELOPE.md` is copied into live (step 1) | step 6 | [safe] · small |
| `studio/trilha-envelope` | 5.8 MB | the envelope fork, merged via stage2. Unique: `place_hook.md`, which live cites, and `envelope.py.bak-before-turnover`. | after `place_hook.md` is copied into `docs/` (step 1) | step 6 | [safe] · small |
| `studio/trilha-pre-AB` | 863 MB (about 70 MB) | the rollback copy from before A+B. It holds no file that live lacks. It predates the 3D-envelope merge too, so a rollback to it also loses the bodies. | when **all** of these hold: (1) the stage3 merge is in and T is green; (2) Edson has pressed ghost and `/place` on the real gambiarra under Oraculo's venv python and kept the result; (3) 7 days with no rollback asked, or the next real board burned, whichever comes first. Then Edson says go. | step 7 | [risky] · medium: it is the only full rollback |
| `studio/trilha-stage3` | 908 MB | **not audited** (the search loop being built) | after its merge, by the same test as stage2: byte-compare its code against live, copy its MERGE record into `docs/merges/`, then delete | step 6b | [safe] once merged |
| `~/.venvs/trilha-3d` | n/a | build123d for `module3d` | **never delete** (PART-SHAPES header) | none | none |

---

## 4 · Tests

### 4a · Timings

Measured at 08:16 with load average 8-11, while another agent was running. Non-HTTP Python classes ran one test at a time. The HTTP classes were **not** run, because they start servers on 8496-8498.

| test | seconds |
|---|---|
| `test_fast.PlaceReusesGhost.test_winner_ghost_is_make_ghost` (`place_endpoint` iters 3000 × 3 cands + `make_ghost(tries=3)`, KRT, gambiarra) | **11.3** |
| `test_converter.Golden.test_pcb_v3_byte_identical` (The Source, numpy raster at 0.05 mm) | **10.9** |
| `test_fast.Windowed.test_windowed_never_fewer_one_try` (rev3, windowed and full ghost) | **10.8** |
| `test_module3d.Compose.test_rebuild_from_module_json` (build123d cold start) | 6.4 |
| `test_module3d.Compose.test_half_written_meta_is_rebuilt` (build123d cold start again) | 6.3 |
| `test_envelope_hook.PlaceKeepsBodies` (iters 20000 × 2 cands + a fastroute judge) | 5.3 |
| `test_fast.PoolEqualsCli` | 2.7 |
| `test_envelope_hook.RejectedIsNotSaved` | 1.6 |
| everything else in those 11 modules (92 tests) | about 6 |
| **subtotal: 100 tests** | **61.2** |
| `test_server`, `test_server3d`, `test_shapes3d`, `test_fast.HttpPlace` (49 tests, not run) | **about 30, estimated** as 95 − 61 − 4. `test_server` alone does `/api/projects` (timeout 180, reads the real boards), `/preview` through raio, `run_place`, and `make_ghost` × 2 engines. |
| `node --test tests/js/` (34 tests) | **4.0** (`worker.test` 3.9 s, `ghost.test` rev2 1.9 s, `place.test` rev3 golden 1.8 s) |

Six tests make up about 57 of the 95 s. Node is not the problem.

### 4b · Safe ways to make the suite faster

| # | change | expected | tag / risk |
|---|---|---|---|
| S1 | **Run the modules in parallel.** Each HTTP module has its own port (8496 server3d, 8497 fast, 8498 server), so they do not collide with each other. Command: `cd tests && ls test_*.py \| sed 's/\.py$//' \| TRILHA_POOL=2 xargs -P 6 -n 1 ~/.venvs/trilha/bin/python -m unittest 2>&1 \| grep -E "^(Ran\|OK\|FAILED)"`. Put it in `tests/run-fast.sh` and keep `discover` as the reference. | **estimate, not run:** 95 s → about 30-35 s, bound by `test_fast`. The gate is that it gives the same counts as `discover`. | [safe] · small (more CPU at once) |
| S2 | **Set `TRILHA_POOL=2` for test processes** (`setUpModule` or `common.quiet`). Each test process now spawns up to 8 node workers of about 300 MB, which is wasteful at 2-3 candidates. | less memory, and a faster first job | [safe] · small |
| S3 | **`test_module3d.Compose`: build once per class** (`setUpClass`) and let both tests read the same build. The half-written-meta test can corrupt a copy of the meta. | −6 s | [safe] · small |
| S4 | **`PlaceReusesGhost`: `cands=2`, `tries=2`.** What it proves (the winner's ghost equals `make_ghost`) does not depend on 3. | −4 s | [safe] · small |
| S5 | **`Windowed` on gambiarra plus a window forced on with `winMinPairs: 0`**, instead of rev3. Keep one rev3 check behind `TRILHA_SLOW=1`. | −8 s | [safe] · medium (less coverage of the big board) |
| S6 | **Golden behind `TRILHA_SLOW=1`** for the inner loop only. It must run before any converter, `lbrn.py` or `negative.py` change, and before every merge. | −11 s locally | [risky] · medium: the golden is the one byte-exact proof that cut boards still convert. Recommended only together with S1, or not at all. |

### 4c · Flaky patterns

| pattern | where | fix |
|---|---|---|
| **Fixed ports 8496/8497/8498** are shared with every fork's copy of the same suite (stage2 used 8497/8498, and stage3 almost certainly does). Two suites running at once fail with "test server did not come up", or worse, talk to the other suite's server. | `test_server.py:27`, `test_server3d.py:25`, `test_fast.py:132` | Bind port 0 in the test (`socket.bind(('127.0.0.1',0))`, then pass that port with `--port`). [safe] · small |
| A fixed 0.1 s poll loop up to a deadline, checking `/current` path equality | `test_server.py:66-80`, `test_server3d.py:68-80`, `test_fast.py:148-158` | fine on its own. Combined with the fixed ports, it is the collision above. |
| **Fastroute is sensitive to ±1 pair** under tiny input changes (MERGE-AB). Any test that asserts an exact routed count on fastroute is fragile. | check `test_fastghost.FastrouteEndToEnd`, `test_envelope_hook.PlaceKeepsBodies`, `test_fast.HttpPlace` | assert ranges or invariants (`routed + jumpers == pairs`, no gap), not exact counts. |
| **Tests read the real neighbours**: `../instrument/.../pcb-v3` (golden), `artworks/.../rev2` (`ghost.test`), `/api/projects` reads every registered board, `../raio` + `~/.venvs/raio` (burn preview), `studio/cravado/figures.py` (`test_module3d.Figures`), `../rascunho`. Another session editing them can turn T red with no trilha change. MERGE-ENVELOPE saw the same thing: 2 FAILs when the suite runs outside `studio/`. | `tests/common.py:19-20`, `tests/js/ghost.test.mjs:13`, `test_module3d.py:143` | say so in `tests/README.md`, and skip with a reason when the neighbour has changed (hash or mtime) rather than fail |
| `RealHashes` / `test_99_live_files_untouched` hash `asks.json`, `current-board`, `projects.json` and `recent-boards.json`. **If Edson uses the live page during a test run** (a measure ask, opening a board), the test fails although nothing is wrong. | `tests/common3d.py`, `test_server.py:197` | run the suite when the page is idle, or compare with a retry |
| `SERVER_PY = /opt/homebrew/bin/python3` (common.py:27) while production runs `~/.venvs/trilha/bin/python` | the HTTP tests | set `SERVER_PY = CONVERTER_PY` (venv first), or read the cmd from `../oraculo/tools.json`. Keep one Homebrew run for the subprocess fallback. [safe] · small |

### 4d · Gaps (no test today)

| what | why it matters | suggested test |
|---|---|---|
| HTTP `/ghost` GET+POST, `/envelopes.json`, `/export?kind=lbrn\|fittest\|handroute\|raio`, `/traces`, `/recents`, `/draw`, the static allowlist (`/fresh.js`, `/motion.js`, `/studio.css`, `/vendor/*`) | the page's real doors; a typo in the allowlist blanks the page | add to `test_server.Http`: one GET each, the status code and the content type |
| NodePool failure: a worker dies → `PoolUnavailable` → the `_cli_ghost` / place CLI fallback | the safety net when node misbehaves under the launchd PATH | kill the worker's pid in a test and assert the next `node_job` still answers |
| `make_ghost_specctra` timeout, and a missing fastroute binary ("clear error", MERGE-AB) | the fallback message on another Mac | run with `TRILHA_FASTROUTE=/nonexistent` (or patch `fastghost.FASTROUTE`), and assert `ok: False` plus the message |
| `freerouting` / `freerouting-j` engines without the jar | "refuse with a clear message" is promised and not tested | as above, with `TRILHA_FREEROUTING_JAR` unset |
| TLS: `BothServer` answering https and http on one port | the iPad uses https; step 4 below touches it | one https GET with `ssl._create_unverified_context()` when `../oraculo/certs` exists, else skip |
| `gerber2lbrn.py`'s own route | only its helpers run, through circuit2lbrn | one small Gerber fixture, or document it as untested |
| `gambiarra.html` + `/api/bench` + `/api/event` (writes `artworks/.../ledger.jsonl`) | it writes into an artwork folder | point `GAMBIARRA_DIR` at a temp folder and test the append |
| front-end JS: `home.js`, `home-draw.js`, `view3d.js`, `fresh.js`, `modules/*.js` | no coverage beyond `ui.html`'s pure functions | low priority; the `ui-harness` pattern extends to `home.js` |

### Doc drift to fix with these steps

- **`tests/README.md`**
  - It says the run takes "about 15 s". It is about 95 s.
  - Its table lacks `test_fast`, `test_fastghost`, `test_envelope`, `test_envelope_hook`, and the 8497 port.
- **`tests/js/README.md`**: its table lacks `worker`, `incremental` and `envelope`.
- **`FILES.md`**: its envelope row says "*not yet* … once `studio/trilha-envelope` is merged". It is merged, and `dist/index/envelopes.json` is a new cache beside `circuit.json`.
- **README "What is here"**
  - It misses `envelope.py`, `docs/`, `bench/` and `CLEANUP-PLAN.md`.
  - It still lists `make_*.py` as "live coupon generators".

---

## 5 · Steps, in order

Precondition for every step: the stage3 merge is in, T is green, and the new baseline counts are recorded here. **Run T after each step. If T is not green, undo that step with the reverse `mv` before going on.**

```bash
cd "/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/trilha"
```

| # | step | commands | tag | risk |
|---|---|---|---|---|
| 1 | **Bring the two missing records in** | `mkdir -p docs/merges && cp ../trilha-stage2/MERGE-ENVELOPE.md docs/merges/ && cp ../trilha-envelope/place_hook.md docs/` and, if stage3 wrote one, `cp ../trilha-stage3/MERGE-*.md docs/merges/` | [safe] | small |
| 2 | **Move the staging leftover** | `mkdir -p archive/merge-20261104 && mv LIVE-AT-CLONE.sha256 archive/merge-20261104/`, then change MERGE-AB swap step 1's path to match | [safe] | small |
| 2b | *(optional, the Trilha session's call)* **Coupon generators to `scripts/coupons/`** | `mkdir -p scripts/coupons && mv make_holes5.py make_mount_coupon.py make_width_coupon.py scripts/coupons/`. In each file, change `sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))` to `…dirname(dirname(dirname(abspath(__file__))))`, and prefix `"coupon/…"` with that root (`os.path.join(ROOT, "coupon", …)`). Then update README:82, `archive/README.md:19-21`, BACKLOG:127 and :211, and `MATERIAL-QIMOO-FR4.md:57`. Test: `python3 scripts/coupons/make_width_coupon.py` from any cwd, then `cmp` its output with the existing `coupon/B6-WIDTH-COUPON.lbrn2`. | [safe] | small, but it touches 5 docs. Skipping it costs nothing. |
| 3 | **Move the merge record and the UI review into docs/** | `mv MERGE-AB.md docs/merges/ && mkdir -p docs/reviews && mv UI-REVIEW-2026-10-22.md UI-REVIEW-2026-10-22.html docs/reviews/`. Then fix the links in README.md, BACKLOG.md and CHANGELOG.md (`grep -n "MERGE-AB\|UI-REVIEW" README.md BACKLOG.md CHANGELOG.md`), and re-render the `.html` twins with jeitinho's `render.py`. | [safe] | small: only trilha's own docs cite them. **Do not move** README, FILES, BACKLOG, CHANGELOG, PROBLEMS, PLAN*, B6-PCB-RECIPE, MATERIAL-QIMOO-FR4 or COUPON-RUN: memory, raio and the commands pin them. |
| 4 | **`.gitignore` the rebuildable caches** | append the block in 3a to `.gitignore` | [safe] | small |
| 5 | **Test hygiene, no production code touched** | (a) In `test_server.py`, `test_server3d.py` and `test_fast.py`: a free port instead of 8498/8496/8497. (b) `tests/common.py:27`: `SERVER_PY` = venv python first. (c) `TRILHA_POOL=2` in the test env. (d) S3 and S4 from 4b. (e) Add `tests/run-fast.sh` (S1). (f) Fix the two test READMEs. | [safe] | small. Run T **and** `tests/run-fast.sh`; both must give the same counts. |
| 6 | **Retire the merged forks** (a later sitting than any `mv`) | First re-verify: `for f in server.py ui.html placelib.mjs geom.mjs envelope.py; do cmp -s ../trilha-stage2/$f $f \|\| echo DIFF $f; done` (expect nothing). Then, from `studio/`: `rm -rf trilha-stage2/node_modules && rm -rf trilha-stage2 && rm -rf trilha-envelope`. A few minutes later, `ls -d trilha-stage2 trilha-envelope` must fail. | [safe] | small. Deleting `node_modules` first avoids the Dropbox restore of a big tree. Nothing references these folders except comments and the schema id string. |
| 6b | **Retire stage3** once its merge is proven | the same as 6, with stage3's own file list | [safe] | small |
| 7 | **Retire `trilha-pre-AB`** on Edson's go only (conditions in 3b) | from `studio/`: `rm -rf trilha-pre-AB/node_modules && rm -rf trilha-pre-AB`. Then delete MERGE-AB's "How to roll back" section, or mark it historical. | [risky] | medium: it is the only full rollback |
| 8 | **TLS: use the shared `both.py`** | In `server.py:1948-1983`, keep a fallback, because a clone outside `studio/` (MERGE-ENVELOPE's simulated merge) must still start on plain http: `sys.path.append(os.path.join(HERE, "..", "oraculo"))` (**append**, not insert, so `studio/oraculo` never shadows trilha's own modules; today it holds `both.py hand_hook.py make_icons.py next.py supervisor.py`, so there are no clashes), then `try: from both import BothServer` / `except ImportError: class BothServer(http.server.ThreadingHTTPServer): daemon_threads = True`. Delete `_tls_context` and `_BothMixin`, then drop the imports that are now dead (`grep -n "_ssl\|_pathlib\|MSG_PEEK" server.py`). `both.BothServer` already sets `daemon_threads = True` (`both.py:58-59`). | [needs a restart] | medium. After the restart, check http **and** https://edsons-macbook-pro.local:8481 on the iPad. |
| 9 | **Split off the gambiarra bench only** (`server.py:1498-1531` → `trilha_home.py`) | Move `GAMBIARRA_DIR`, `gambiarra_read` and `gambiarra_append` (and `components_list` if wanted: check it first with `grep -nw "_cache\|current_board\|project_name" `) into `trilha_home.py`, then `from trilha_home import gambiarra_read, gambiarra_append` in `server.py`. **Leave `wait_page` and `projects_list` in `server.py`**: they use `_cache`, `read_pointer`, `read_recents`, `project_name`, `netmap` and `verify` (1d). | [needs a restart] | medium: only when no trilha fork is open. The gain is small (about 35 lines), so skipping it is fine. |
| 10 | **Retire the dormant schematic view** (`ui.html:2610-3083` + the 5 hooks), only if Edson says the legend is gone | first copy `ui.html` to `archive/ui-schem-20261104.html`, then cut it; `node --test tests/js/` (the `ui.test` "page script parses") must pass | [needs a restart: page reload] | medium |
| 11 | **The full `server.py` split** (1d) | not recommended now. Only with no fork open, with re-exports, and with the monkeypatches moved to the defining module. | [risky] | high |

Re-check after the stage3 merge, before step 1:
- `grep -rn "studio/trilha" artworks/sunrise-sunset/pcb/gambiarra/tools` (new imports from the search loop);
- `grep -n "incremental\|swapGroups\|swaps" server.py placelib.mjs` (whether `incremental.mjs` and the pin-swap path are now used);
- the new test counts, and whether stage3 added a port or a fixture.

## The five most valuable steps

1. **Step 1: copy `MERGE-ENVELOPE.md` and `place_hook.md` into `docs/`.** Without it, step 6 would delete the only copies of two records that live code cites.
2. **Step 5a+b: free ports in the HTTP tests, and `SERVER_PY` = the venv python.** This removes the collision with every fork's suite, and makes the tests run the interpreter production runs.
3. **Step 5c-e: `TRILHA_POOL=2`, the build-once module3d, and the parallel runner.** The suite goes from about 95 s to about 30-35 s with no loss of coverage.
4. **Step 6: delete `trilha-stage2` and `trilha-envelope`.** Their code is proven identical to live. This frees up to about 1 GB of local disk and about 120 MB of Dropbox.
5. **Step 8: replace the copied TLS mixin with `studio/oraculo/both.py`.** It removes the one real code duplicate in the tool, the one its own comment asked to remove.

---

## Result (2026-11-04, staging in `studio/trilha-stage4`)

Applied: steps 1, 2, 3, 4, 5 (a–e) and 8.

Skipped:
- 2b (optional, and it needs doc edits);
- 5f (the READMEs belong to the docs session, so the text is proposed instead);
- 6, 6b and 7 (Edson deletes the folders);
- 9 (medium risk, and forks are open);
- 10 (`probe()` is an external door from chat, so the view cannot be proven unreachable);
- 11.

Counts unchanged: 161 OK and 38 pass. `tests/run_all.sh` runs both suites in 25 s at load 12, and in 45 s at load 51, where the old serial run took 188 s.

Details and the file-by-file list: `CLEANUP-RESULT.md`.
