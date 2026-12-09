# trilha tests

The Python side of trilha, checked with the standard library's `unittest`. No installs
beyond what trilha already uses.

```bash
cd studio/trilha          # or studio/trilha-3d (the fork: the same suite + the 3D tests, ~45 s)
~/.venvs/trilha/bin/python -m unittest discover -s tests -v
```

`~/.venvs/trilha` carries numpy and shapely, which the board job and the envelope need.
Under another python those tests skip and say why. (LightBurn retired 2026-11-05: the converter tests, the negative tests and
the golden .lbrn2 are in `archive/2026-11-05-lightburn/tests/`.)

## What each file covers

| File | Covers |
|---|---|
| `common.py` | Paths, the scratch-board helper (`board_dir`, always in the system temp dir, never Dropbox), the clean smd-test variant. |
| `test_netmap.py` | `apply_moves`: translate, 90/180/270 turns and the rect pad's w/h swap, -90 and 45 rounding as the page rounds, a pill hole turning, a keep-out following its owner and staying when another part moves, an unknown part refusing. `extract`: kind and face per part, the faces override, nets, keep-outs from the circuit and from the drawing, the drawn board, the ghost fresh / stale / broken. |
| `test_verify.py` | `check`: complete, incomplete, short, gap, the plane left undrawn. `check_smd`: each code (pitch FAIL and WARN, neck, iron, pull, keepout) fires on a built case and none on the clean drawing; round pads measured as circles; a trace's width counted against a keep-out. `check_board`: self-crossing, pad outside and near the edge, trace off the board, hole web and clearance. |
| `test_server.py` | `server.py` on port 8498 with `TRILHA_BOARD` on a scratch copy of smd-test: `/board`, `/checks`, `/autoroute` and `?clear=1`, `/save` with 2- and 3-number moves keeping the plane and faces, bad payloads, the ghost going stale with a move and coming back when it is undone, `/api/projects`, `/api/components`, the `/rascunho/` allow-list, an empty note. Then `make_ghost` and `run_place` (need node and `npm i`), each skipped when its tool is absent. |
| `common3d.py` | a local HTTP stub (cravado / maker / KiCad, counts GETs, refuses POSTs), a scratch `library/` + `asks.json` that `shapes3d`'s `LIB / ASKS / CRAVADO / KICAD_RAW` are pointed at (or `TRILHA3D_*` env for a server), a small board built by hand, and `RealHashes` (the real asks, cards, figures, pointer files, sandbox inputs: hashed before and after every test). |
| `test_shapes3d.py` | trilha-3d: the ladder per rank (studio, maker, composed, kicad, lcsc, tscircuit, box) offline from stubs; the map before `identity.match`, empty strings never matching; cravado down or answering HTML; a failed fetch not retried at once; one bad rung or placement costing only its part; the footprint box in the footprint frame; asks (refusals, board scope, 24 threads = 24 ids); `cravado_plan`; `check_model` (atomic, traversal refused); `apply_report`; a board with no cards = the same bodies as live (`fixtures/smd-test.glb`) and no `models3d/`. |
| `test_server3d.py` | trilha-3d over HTTP on port 8496 (scratch copy of sandbox/ss-gambiarra, `OFFLINE=1`, scratch library + asks): `/parts3d` ranks and old fields, cache hit; `/assembly3d.json` shape, `?fmt=stl|glb`, bad fmt; `/library/` traversal (dots, encoded, symlink, NUL); `/figure3d` (and its escaping); `/measure-ask`; `/check-model`; `/send-to-cravado?dry=1` only. |
| `test_module3d.py` | trilha-3d module3d: `compose.py` rebuilding the PD from `module.json` (cache, a measured number moving the build, a half-written meta), `composed_file` reading a library that moved (the merge), the PD's measure sheet and a plain box through cravado's engine (no `__pycache__` written in studio/cravado), SVG escaping. Needs `~/.venvs/trilha-3d` for the compose tests (skipped without it). |
| `fixtures/mixed.circuit.json` | 3 parts by hand: R1 (two SMD pads), J1 (two round holes), U1 (an SMD pad and a pill hole, so mixed) with a keep-out over it; nets NET_1 and GND. |

## What the tests never touch

The live pointer `current-board`, `projects.json` and `recent-boards.json` are hashed
before and after; a test that changes them fails. Nothing POSTs `/open` or `/boardjob?drop=1`,
and `/api/note` only gets an empty note. Boards under `artworks/` and `studio/instrument/`
are only ever read (`/api/projects` reads them as the home does).
