# trilha — changelog

## 2026-11-05 · 0.4 · LightBurn retired

Edson: "retire the Lightburn exporter, everything connected to the Lightburn, make a new version without it." The board job (`boardjob.py` -> raio) is the one laser route.
- Archived to `archive/2026-11-05-lightburn/` (kept, not deleted): `circuit2lbrn.py`, `lbrn.py`, `gerber2lbrn.py`, `negative.py`, `make_holes5.py`, `make_mount_coupon.py`, `make_width_coupon.py`, `tests/test_converter.py`, `tests/test_negative.py`, `tests/golden/pcb-v3.lbrn2`, every `coupon/*.lbrn2`.
- New `circuitgeom.py`: the circuit.json readers the board job and the tests still need (`elements`, `board_outline`, `holes`, `copper_shapes`), copied verbatim from the converter.
- server.py: removed `/preview`, `/raio/load`, `/export?kind=lbrn|fittest|raio`, `burn_build`/`burn_public`/`raio_load` and the raio-import bridge (about 280 lines); `/export?kind=handroute` stays; `CONVERTER_PY` is now `VENV_PY`. A removed export kind answers 410.
- ui.html: the Burn screen is the Board job panel (write job, drop in raio's inbox with confirm, raio's answer) + a picture of the board as sent (outline, the server's clipped copper from `POST /clip`, pads, holes) + the `.handroute` download. Gone: the legacy converter section, full clear / plane switches, layers, time, checks, log, send to raio, download .raio / .lbrn2, cardboard fit test.
- Not built: a cardboard fit test through raio (needs a small board-job variant with a cardboard material).
- Tests: the converter, negative and golden tests archived; `test_server` loses the burn preview test, `/preview` must answer 404; `ui.test.mjs` loads `strokeBB`; the scratch-dir tests wait for in-flight dirs of parallel modules. Before 220 python + 44 node; after see the swap note in the gambiarra LOG.
- Rollback copy: `studio/trilha-pre-lightburn`.

## 2026-11-05 · versions of a board (merged from trilha-versions)

Edson: a version tag top-left of the draw page; each version is one `.trilha` file; ideas become versions, shown fast.
- `versions.py` (storage), `tools/version.py` (session door), `tests/test_versions.py` (20). server.py: `GET /versions`, `/versions/file`, `POST /versions/{view,current,new,import}`, 409 on `/save /autoroute /place /search/start /search/apply` while viewing, `/save` re-checks view and a stale page (`?v=`) under an RLock and mirrors into the current version. ui.html: `v2.10 ▾` list, read-only view, `save()` and the beacon send `?v=`.
- Merged by 3-way (git merge-file; bases = the live files the fork started from), no conflicts; search.py, README, archive and cable-output doc NOT taken from the fork. Rollback copy: studio/trilha-pre-versions. 220 python + 44 node.

## 2026-11-05 · board job for raio (boardjob.py), converter marked legacy

Edson: LightBurn is gone, raio drives the laser and owns the recipe; trilha owns the board. Protocol: studio/raio/BOARD-PROTOCOL.md.
- `boardjob.py`: the board job (outline, holes at FINISHED d with kind plated|peg|mount, copper_keep = pads + all strokes unioned with a 0.05 closing, `copper_keep_holes` = inner rings (extra key), clear "full", rules, stamp {hash = raio's stamp_of, verify = check summary, drawing = trilha's own hash}). Refuses when the check is not clean. No kerf, no pullback: raio does those. Recipe floors read from studio/raio/recipes/<material>.json (`recipe_warnings`, `light_warnings`).
- Server: `POST /boardjob` (writes cut/<name>.board.json, read-only on the drawing), `POST /boardjob?drop=1` (also copies into studio/raio/job/inbox; the page button asks first), `GET /boardjob/reply?name=`; the full Check lists raio's recipe floors (informational).
- Page: Burn screen "Board job for raio" (summary, write job, drop button with confirm, raio's answer: status, recipe + "not proven yet", warnings, steps, estimate); the old converter section is labelled legacy. `circuit2lbrn.py` header: LEGACY.
- Tests: `tests/test_boardjob.py` (10: valid job, 53 holes 43/6/4, stamp, regions >= 0.271 apart, refuses open nets, read-only, raio dry run on a scratch copy). 200 python + 44 node.

## 2026-11-05 · one check (verify.py), Check button, live alerts, art exemption

Edson: GND sat in two islands while the page looked connected; the checks should be a button he can press and alerts when a stroke is finished; strokes that touch no pad are composition, not circuit.
- `verify.full_check(board, strokes, ...)` is THE check: per-net islands (named pads + where), shorts, gaps (with places), edge/hole problems (`check_board(detail=True)`), the count of art strokes. `check()` is unchanged; `pad_touch_groups` / `stroke_connected` share one union-find. Bounding-box prefilters: 0.25 s on the 236-stroke gambiarra (was 2.6 s unfiltered).
- ART EXEMPTION (single source: `verify.check_board`, the converter prints "N art stroke(s) ... exempt"): the edge margin and the stroke-to-hole clearance apply only to strokes connected to a pad, directly or through other strokes. Art touching two nets is still a short; art leaving the board is still reported. The page's `boardCheck` mirrors it.
- Server: `POST /verify` (body = the drawing as on screen, or empty = as saved; `?env=0` skips the 3D bodies). READ-ONLY: writes nothing. `Board.verify_full`.
- Page: net rows turn red "N islands" once a net is begun and not closed; "open net" alert rows (tap = fly to the island); a `check` button (full: islands, shorts, gaps at the 0.3 design rule with the 0.171 floor marked fail, edge, holes, bodies) and a `live` switch (runs 0.4 s after each change, no bodies, toasts only what is NEW, never saves or blocks; default on, remembered per browser).
- Why the page had not shouted: its connection logic equalled verify.py (reproduced headless on the 04:22 drawing: GND false), but an incomplete net was drawn as a neutral "·". Now it is red as soon as it is begun.
- Tests: `tests/test_verify.py` (FullCheckAndArt), `tests/test_server.py` (verify read-only), `tests/js/ui.test.mjs` (islands, art exemption, debounce).

## 2026-11-05 · free-angle rotation

A part can turn to ANY angle: the Components panel has a rotation slider (0–360°, magnet to 0/90/180/270/360 within 3°, live while dragging, one undo entry on release). `netmap.split_turn` splits a turn into the nearest quarter (swaps a rect's w/h as before) and a residual tilt; tilted rect/pill pads carry `rot`, `pad_w0`/`pad_h0` (true size) and `pad_w`/`pad_h` = bounding box; tilted rect keep-outs become polygons; verify, the DSN (polygon padstacks), the converter and `negative.py` carry the tilt; `geom.mjs` `rot`/`turnWH` take any angle. Multiples of 90 behave exactly as before. Still approximate at odd angles: the page's own connection checks and the placer's pad overlap use the bounding box (conservative). Tests: `tests/test_freeangle.py`, geom tests.

## 2026-11-04 · fastroute, the forks merged, real part shapes

Two forks (trilha-fast = A, trilha-fastroute = B) merged in a staging copy and swapped
into live at 07:25 on Edson's go; the trilha-3d fork merged at 00:45. Record:
`docs/merges/MERGE-AB.md`. Tests: 112 Python OK, 27 node pass. Rollback: `studio/trilha-pre-AB`.

- **fastroute is the default ghost** (`fastghost.py`, B): DSN out, `tools/fastroute-0.1.14/fastroute` run as a separate GPL-3.0 program, SES back to `ghost.json` (now stamped with `engine` and `layers`). Pills are routed as their bounding rect and the clearance kept at 0.31 mm, so verify.py agrees with the route. Gambiarra 31/31 pairs, 0 jumpers; rev3 121/134, 13 jumpers, 0 gaps.
- **`?engine=krt`** on `/ghost`, `/place` or the page's address keeps the old router. `TRILHA_GHOST_ENGINE` sets the default; `fastroute-j`, `freerouting`, `freerouting-j` are wired (the Freerouting jar is not in the folder: those refuse).
- **Node worker pool** (A): `worker.mjs` loads core and the KRT wasm once; `server.py` keeps up to `TRILHA_POOL` (8) workers. KRT tries 2..N run in parallel. `ghostlib.mjs` and `placelib.mjs` are the ghost and the placer as libraries; the CLIs are unchanged. Windowed routing only on boards of 60 pairs or more.
- **Parallel `/place`** (A): candidates side by side, each judged by KRT (3 tries); `?placement=` picks the file; the final ghost from the chosen engine (krt reuses the winner's). rev3 placing: 552 s → about 32–42 s.
- **Incremental evaluator** (`incremental.mjs`, A): how many jumpers after one move or one pin swap, in a live process. The loop that uses it is not built.
- **Patched krt-wasm 0.1.9** (dedupe, A): same traces, a failing pair about 4× cheaper; the npm build kept in `pkg-node.orig/`.
- **`tools/`** (B): fastroute's binary, LICENSE and NOTICE, the krt patch, and `tools/README.md` (versions, sha256, the GPL note: subprocess only).
- **Rule: GND is never a plane** for the ghost, `/place` and fastghost: a `"plane"` key is ignored, not deleted. The laser converter's `--moat`, verify's pour and the burn screen still read it (Edson's decision to change).
- **Real part shapes in 3D** (trilha-3d fork, 00:45): `shapes3d.py` / `shapes3d.mjs` / `board3d.mjs` / `module3d/`, a ladder per part from the cravado shelf down to an honest box, cards in `library/`; design log `docs/PART-SHAPES.md`. Backup `archive/pre-part-shapes-20261104-004537/`.
- **Pull-to-refresh** (`fresh.js`, `/fresh.js` route, 32 px `#freshStrip` over the canvas; canvases never start a pull).
- **Tests**: fork A's node tests and rev3 golden, `tests/test_fast.py`, `tests/test_fastghost.py`, `test_ghost` on both engines; `sandbox/` holds the scratch boards they need.
- **Beside the tool, not merged:** `studio/trilha-envelope` (whole components: pins + 3D body, no two bodies overlap, `gap` 0.5 mm) with its `place_hook.md` for the Trilha session.
- **Known:** the KRT-chosen `/place` candidate routes worse with fastroute on rev3; KRT's own 0.218 mm gap to a pill and 0.055 mm into the U1 keep-out (live before the merge too); fastroute is an arm64 build of this Mac; `tools/README.md` still points at fork folders deleted in cleanup round 2.

## 0.3a · gambiarra, first slice (2026-10-27)

- Bench pins settled with the s/s tech: CAN on D6/D7 (GPIO43 TX, GPIO44 RX), as in 2025. firmware-gim changes its one line. A new read-only step s2c (Pmax; the CAN ID is s1) in the same RS485 menu visit.

- `/gambiarra` on :8481: the bench page for Sunrise/Sunset prototype 2 (one GIM4305-10 on CAN). Three views of one `bench.json` (parts have · check · buy · ordered, the wiring sheet drawn from the same modules and wires, the bring-up asks with expected bands and a keypad), the bench-now summary, the ledger thread.
- `GET /api/bench`, `POST /api/event`: an append-only `ledger.jsonl` beside the bench file (`artworks/sunrise-sunset/sunrise-sunset.trilha/`). The page folds events over the file and never edits it.
- The server answers http and https on the same port (cravado's mixin; Edson, Oct 27).
- 14:40, the **look** module (Edson: "I go into the component, take a look, search images, see one diagram or pinout, open it in the browser and consult as I go"): the selected part's photos, pinout and drawings (open full size in a new tab), its wires on this bench, facts, links, an image search. Cards in `library/` (11 so far: XIAO, Waveshare CAN, WCMCU-1051, ZK-U485, GIM4305, GIM4310, and the five parts still to check). Default columns: parts · bring-up · detail · look.
- Same morning, Edson's layout: cravado's bar (the stages and the bench as ▾ menus), capitu's columns on top (2 · 3 · 4, each column picks its module), the table at the bottom (wiring now, board later). Panels are modules after capitu's law: `modules/` (now · parts · detail · bring-up · ledger · open), README there. Bring-up starts with the 15 V polarity check before the driver is powered; a reading outside its band keeps the ask lit until read again or accepted.

## 0.2 · 2026-10-22 · SMD

One day, built against the sunrise/sunset board as it went from 58 parts and 11
connectors (rev 1) to 22 parts and 6 (rev 2), and from no ghost at all to 38/38 pairs
routed on one layer with no jumper. Research first (`research/`), then the tool.

### The board
- **A face per part**: `smd` sits on the copper face, holes come in from the bare face,
  `mixed` (an SMD body with anchor legs) on copper. Override in the drawing (`faces`),
  double-tap in Move. `netmap.extract()` carries `kind`, `face`, `value`, `lcsc`, `pin1`.
- **Keep-outs**: from the circuit (`pcb_keepout`) and drawn in Board view; a trace
  through one refuses the laser file; in `--moat` the keep-out is cleared over the plane.
  A keep-out travels with its owner (the XIAO's underside).
- **Moves turn**: `[dx, dy, rot]` in 90° steps about the design centre, one arithmetic in
  `netmap.apply_moves`, the page and the 3D; a rect pad turned 90° swaps w/h.
- **GND as a plane**: a board choice saved in the drawing (`plane`); the page treats it as
  the pour, the burn session's minimal-isolation mode follows it.
- **The SMD rules** (`verify.check_smd`): pitch, neck, iron room, pull, keep-out. One
  source for the page (`/checks`) and the converter. Numbers provisional until the coupons.

### The guides
- **The ghost, made here** (`ghost.mjs`): KRT (KiCad's router, wasm, local) one pair at a
  time on one layer at 0.3/0.3, GND last or left to the plane; the unroutable pairs are
  the **jumper map** on the canvas and in the alerts. Fresh per circuit and per placement.
- **The placer** (`place.mjs`): simulated annealing on ratsnest crossings + length + rim +
  connectors on an edge + keep-outs, with **routing in the loop**: best of N placements
  by the router's jumper count. `placement.json` says what it may do.
- **Auto-route (test)**: the ghost's lines become strokes marked `auto`, to check and
  export a board before drawing it; one tap clears them.

### The pages
- **The home** (`/`): cravado's blackboard for boards (rascunho's engine, read-only), a
  note to the session (write or say it), the projects (`projects.json`), the components
  the studio has footprints and models for.
- **Four views, an inspector each** (`/draw`): board · connections · components · 3D,
  contextual bottom bar, one inspector vocabulary (tool · act · primary act · row ·
  switch · field), one scroll per inspector, the Info layer (names, pin 1, polarity,
  values) on 2D and 3D. The legend view is dormant.
- **3D** (`view3d.js`): trilha's own viewer (three.js vendored), tscircuit package bodies
  (`parts3d.mjs`, cached per board, model cache per project), our board at 1.6 mm with
  the hand-drawn copper, bodies on their face, the flip, labels never occluded.
- **The burn screen**: the trilha sigil at the right of the bar; full screen with the job
  as it will be cut (raio's preview), facts, layers in run order, estimate, checks, the
  mode switch, and **send to raio** (`/preview`, `/export?kind=raio`, `/raio/load`).
  raio replaced LightBurn in the pipeline.
- **The loading sign**: one hairline and one line for every wait (`busy`/`unbusy`).

### Research (in `research/`)
- `../PLAN-SMD.md`: the plan; `THT-SAME-SIDE.md`: through-hole on the copper face
  (nine methods, 46 sources); `CONNECTOR-ALTERNATIVES.md` + `CONNECTOR-PRICES.md`;
  `ghost-krt/`: the router trial on rev 1; `smd-3d/`: the 3D prototype.

### Fixed along the way
- `/save` refused three-number moves (every autosave 400 for an hour).
- The page's saves dropped the plane; the server now keeps board choices a save omits.
- Stand-in 3D boxes were turned twice by a rotation.
- The burn session opened the wrong panel from components/3D.

### The review (same evening)
Two reviews, 25 bugs fixed, tests in `tests/` (66 Python, `unittest`) and `tests/js/`
(23, `node --test`), a golden LightBurn file for The Source that must stay byte-identical.
The ones that mattered: a 90°-turned part's handle lay across its pads (the design
rotation counted twice); undo could not reach a placement (history saved the new
drawing, not the old); the placer never saw the drawn outline and keep-outs; pill
holes (USB-C legs) had no copper ring and were cleared; round pads were measured as
squares (a false pitch FAIL); `--moat` ignored the drawing's plane.

### Known
- J1's 3D body sits 1.6 mm off its pads in y (unexplained).
- The XIAO has no 3D model (a box).
- The job facts show tscircuit's 1.4 mm thickness; the Qimoo board is 1.6.
- No SMD board has been cut: PLAN-SMD "The order", step 3, the coupons.
- USB-C shell legs: the footprint wants a 0.6×1.3 slot; the converter drills a 0.6
  round hole. A slot shape and its kerf need a coupon.
- tscircuit's `qfn16_w3_h3_p0.5mm` has overlapping corner pads; any board using it is
  refused (0.5 mm pitch is out of range anyway).
- The burn-preview cache has no size limit; `/place` and `/autoroute` have small
  windows where an autosave in between can be lost.

## 0.1 · 2026-08-24 · proven end to end

tscircuit source → iPad hand-routed artwork → one LightBurn file → a working board
(The Source P1b). The recipe measured on six coupon runs; the Board tool (outline,
holes) on 2026-08-25. History in `PLAN.md`.
- 2026-11-05: component-owned holes (cap pegs) carry an owner in netmap.extract and move/turn with the part in the page; envelope silhouettes include a part's own holes and pad rings (envelope.with_own_holes).
