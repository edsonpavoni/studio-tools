# dfm: print checks and optimizations

The print session runs the final checks on every part another session designs for the P2S (Edson, 2026-10-20).

## plate.py: slice a set, check it, put it on the board
```
~/.venvs/dfm/bin/python dfm/plate.py NAME drum.stl lid.stl key.stl:8 --preset draft --slot A2 --budget 80 --for "sunrise/sunset"
```
- **Plate:** slices every part on one plate with `--arrange 1`. Parts print exactly as their STL lies.
- **Presets:**
  - `draft`: 0.28 mm layers, 2 walls, 10% infill, top and bottom 3 layers.
  - `standard`: 0.20 mm layers, 2 walls, 15% infill.
- **Options:** `--set key=value` sets any Bambu process setting; `--supports` turns on tree supports from the plate only.
- **Output:** writes `slices/<time>_<NAME>_<MAT>/`, holding the 3mf, `result.json`, `plate-*.png` and `check.json`, and `board/next.json`. `--no-board` skips the board.
- **Exit code:** 1 when a check fails.

| Check | Fails when | Why (the night it bit us) |
|---|---|---|
| gate | no P2S start G-code, Textured PEI or AMS load | cube #2: nothing stuck |
| one plate | the arranger puts parts on plate 2 | 2026-10-20: drum + base silently split; only plate 1 prints |
| mesh | not watertight, larger than 256 mm, under 30 mm² on the plate | |
| supports | each part sliced alone with supports allowed: more than 120 s of support or an overhang above 300 mm² fails; less is a warning (droop, chamfer it) | v1 drum radial holes, base counterbores toward the bed |
| gap fill | gap infill above 10% of extrusion time (warning) | v2 drum 6 mm rim: 17% gap fill. Walls should be 0.84 / 1.26 / 1.68 mm (whole 0.42 lines) |
| budget | plate minutes above `--budget` | "5 hours for 2 drums" |

Tested 2026-10-20:
- **v3 set** (drum, lid, 8 keys): passes, with a warning on the lid's 1.5 mm bearing ledge at z 7.
- **v1 drum + base with counterbores down:** fails on supports.
- **Flipped base:** passes.

The fixtures are in `research-2026-10-20/fixtures/`.

Venv: `~/.venvs/dfm` (trimesh, numpy, scipy, networkx). Add scikit-fem + pyamg when the FEA check comes (lid hub first).

## Research
- **Proof scripts:** `research-2026-10-20/` holds the sunrise/sunset sweep (`slice-test/sweep.py`, which reads result.json), the voxel FEA (`fea/drum_fea.py`) and PyTopo3D trials (`topo/`). Requirement lists for their venvs are there too.
- **Report:** `artworks/sunrise-sunset/band-bench/research/PRINT-OPTIMIZATION-2026-10-20.md`.

## Cravado gate (Edson, 2026-10-21)
No slice of a part whose mating dimensions are not `measured` or `datasheet ✓anchored` in the project's cravado ledger (`<project>/parts/cravado.json` is canonical; every row the part touches must read green at http://localhost:8874/api/job). Without a ledger, reply "cravado: unmeasured interface, waiting for the caliper facts" and hold the part. Unstamped STLs (no ledger hash) are refused. The full rules are in `studio/cravado/PROTOCOL.md`. **Built 2026-10-21:** before slicing, `plate.py` asks cravado for every assembly (`/api/assemblies`, then `/api/assembly?a=<id>`). Each STL that an assembly lists as a part must be `green`. Red or amber stops the slice with the line above. `none` (no rows named) is a warning. An STL that is in no assembly is not a project part and passes, unless it sits under an `assembly.json` whose folder cravado did not list: that fails, since a missing assembly must not let its parts through (cravado dropped two-drum from the list for 20 min on 2026-10-21). A part's `print_file` (its print pose) is judged as the part. Any other STL in an assembly folder is matched to a listed part by geometry (same volume and principal moments); no match fails right in the folder and passes in its subfolders (exports, versions). If cravado is down, an STL inside a `parts/` folder fails. It also needs `stamped: true` (the file's `.stl.stamp` matches the live `ledger_hash`). Unstamped or stale fails (PROTOCOL rule 18): green AND stamped → slice.

## Backlog (Edson 2026-10-20: "put on the backlog and lets make it soon")
1. **Fit calibration: built 2026-10-21 as `dfm/fits.py` (see `fit-test/README.md`).** The original plan is kept below for the record. A ~10 min test plate: pegs Ø4.40–4.80 and holes Ø4.60–5.00 in 0.05 mm steps, plus M3 clearance holes. It measures what this P2S actually makes with the draft and standard presets. The check then flags every peg-in-hole fit against the measured numbers. (2026-10-20: base towers Ø4.7 in Ø4.85 were caught by eye; changed to Ø4.6.)
2. **Strength check on loaded parts.** Voxel FEA (scikit-fem + pyamg, from `research-2026-10-20/fea/`). Run the lid hub first: the disc's weight on the bearing seats, fixed at the 3 M3 holes. It needs the disc's mass.
3. **Default time budgets per kind of part** (drum, lid, key, base), so a slow plate is flagged without setting a number each time.
4. **Small-feature check:** slots, pins and walls thinner than 2 lines (0.84 mm) are caught before slicing. Also an orientation check (Tweaker-3 or Bambu `--orient`).

- **Slender check (2026-10-22):** height over the footprint's narrowest width (minimum rectangle around the first-layer section). Warn past 8:1, fail past 12:1. Added after the camera-bracket arm was sliced standing 62 mm tall on a 3 mm edge (21:1) and only Edson's question caught it.

- **Thin-feature check (from 2026-10-22):** the camera-bracket rod's 24 grooves left 0.044 mm lands between them; nothing under the 0.42 mm line prints, so the Ø8 rod came out ~Ø7.4 and the hinge was loose. plate.py should flag any wall or ridge thinner than one line width (morphological opening of each layer's section by r 0.21, area lost > 2 %).
