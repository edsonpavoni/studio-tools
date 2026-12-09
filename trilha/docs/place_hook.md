# place_hook · how trilha uses the envelope (2026-11-04)

Edson's rule: every placer, search or hand move acts on **whole components**, meaning the pins plus the 3D body as the components view shows them. No two bodies overlap. Bodies keep `gap` mm apart (0.5 by default). With `gap = 0`, touching plastic is allowed, but overlap never is.

Today `place.mjs` sees pad boxes 1.2 mm apart (`GAP`, `bboxOf`, `overlap`) and keep-outs tested against pads. Gambiarra's modules got stacked that way.

This file says what to change in `studio/trilha`, file by file. Nothing in `studio/trilha` was edited. Everything lives in `studio/trilha-envelope/`.

## The pieces

| file | what |
|---|---|
| `envelope.py` | `load_board()`, `silhouette()`, `layout_problems()`, `Board.problems()`, CLI `build` / `check`. Python 3 + shapely 2 + numpy (`~/.venvs/dfm`). |
| `envelope.schema.json` | the `envelope.json` schema: keep-outs (rect, circle, ring, poly; face; z band; owner; except), anchors (fixed, edge, region), face limits (hang room) and per-part overrides (z, face, box, body_offset, outside_ok_mm). |
| `fixtures/gambiarra/envelope.json` | gambiarra's keep-outs, from LOG.md and placement.json. To copy to `dist/index/envelope.json` once the Trilha session agrees. |
| `fixtures/gambiarra/envelopes.json` | `envelope.py build` output: every component's local polygon, convex hull, face, z, pivot, origin and body centre, plus the outline, keep-outs and anchors. This is what `place.mjs` reads. |

**Frames** (the one thing to get right):

- A component's silhouette is stored in its **local footprint frame about trilha's pivot**. The pivot is `pcb_component.center`, the centre of the pads' bbox. trilha's moves (`netmap.apply_moves`) and `place.mjs` (`c.cx, c.cy`) turn parts about it. Turns are CCW, as in `geom.mjs rot()`.
- A pose `(x, y, rot)` can name the pivot (`at="pivot"`, the default), the footprint origin (`"origin"`, which is the tsx `pcbX/pcbY`) or the body centre (`"body"`).
- On gambiarra, the PD's body is 10.1 mm from its pivot, the cap's is 6 mm, and the CAN module's real STEP body sits 1.45 mm off its drawn outline.
- A trilha move `[dx, dy, r]` → pose `(design.x + dx, design.y + dy, design.rot + r)` with `at="pivot"`. This is what `envelope.py check --moves` does.

## Acceptance rule (placer, search, hand moves)

**A move is accepted only if `layout_problems(new_layout)` is empty** (Edson's rule).

- `only=M`, the names of the moved parts, is a speed shortcut. It is valid because the start is clean: a move can only add problems that involve the parts it moved.
- Gambiarra's design layout comes back empty with `fixtures/gambiarra/envelope.json`. The switch corners over the notch are covered by `outside_ok_mm`. Accepted leftovers belong there, never in the rule.
- **`fixed` means the placer may not move the part. It does not mean "trusted wherever it is."** A problem between two fixed parts is dropped only while **both are still at their design pose**.
  - gambiarra's `placement.json` lists U1, U_CAN, D_5V_R and C_BULK as fixed, and this morning's search moved all four anyway.
  - Moved, they are checked in full. Test `test_morning_with_placement_fixed_still_flags` covers this.
- **The starting layout is already invalid** (design or saved moves): the rule cannot be met move by move. The placer then runs with the penalty pulling the parts apart.
  - Its result is saved as moves only if it is empty.
  - Otherwise it is reported with its problems and not saved. The page shows them in red.
  - As a fallback, and only in this case, a hand move may be accepted when it adds no problem that the old layout did not already have.

## File by file in `studio/trilha`

### 1. `envelope.py` → `studio/trilha/envelope.py`

Copy it as is. It reads `library/*/card.json` through `TRILHA_LIB` (default `../trilha/library`). After the merge, set `TRILHA_LIB = HERE/library`.

shapely is not in trilha's server Python (stdlib) or in `~/.venvs/trilha`. Two choices: run it as a subprocess under `~/.venvs/dfm/bin/python -B -I`, the way module3d runs under `~/.venvs/trilha-3d`, or add `shapely` to `~/.venvs/trilha`. **Open question: Edson's call.** The rest of this file assumes the subprocess.

### 2. `server.py`

- `ENVELOPE_PY = [os.path.expanduser("~/.venvs/dfm/bin/python"), "-B", "-I", os.path.join(HERE, "envelope.py")]`.
- `envelopes_json(b)`: after `parts_glb(b)` (the silhouettes need the GLB built from the **same** circuit.json), run `envelope.py build <cj> --glb <dist>/parts.glb --envelope <dist>/envelope.json --handroute <dist>/board.handroute -o <dist>/envelopes.json`.
  - Cache key: sha1 of circuit.json + parts.glb.key + envelope.json + board.handroute `faces` + the cards used. Rebuild costs about 0.6 s (the exact triangle union of 6 meshes).
  - Any line in a component's `notes` starting with `STALE?` means the GLB is from another layout. Rebuild the GLB first.
- `run_place`: write `envelopes.json` next to `board.json` in `tmpd`, and pass `--envelope <path>` to `place.mjs`. After each candidate, run `envelope.py check <cj> --layout <cand.json> --fixed <placement.json fixed…>`, where `cand.json` holds the candidate's moves as pivot poses. `--fixed` drops pairs only while both parts are unmoved, so a moved "fixed" part is still checked. Drop any candidate whose problem list is not empty. Add `res["problems"]` to the report. Never save a rejected candidate's moves.
- New `POST /envelope-check {moves, only}` → `{ok, problems}` for the page's hand moves: subprocess `envelope.py check --layout` with `only`. It takes about 5 ms in-process and about 250 ms with the subprocess start. That is fine on pointerup, but not during a drag (see the view).
- `GET /envelopes.json` → the cached file, for the view.
- Optional: `netmap.extract` adds `comps[i].body = true` when an envelope exists, so `place.mjs` knows to look for it.

### 3. `place.mjs`

The annealer calls `partCost(c)` about 450k times, so it cannot call Python. It reads `--envelope envelopes.json` and does its own convex check. Python stays the final gate.

- Per component, keep `hull` (local convex polygon, about the pivot), `face`, `z`, and `poly` if you want exact final scoring. On each `place(c)`, turn the hull by `c.r` about the pivot and translate it to `(c.x, c.y)` (`rot()` from geom.mjs, CCW). Cache the world hull and its bbox.
- Replace `400 * overlap(bboxOf(c), bboxOf(o), GAP)` with `400 * bodyClash(c, o)`. It is 0 if the faces differ or the z ranges don't overlap. Otherwise it is the penetration depth (SAT) of the two hulls, each grown by `gap/2`, squared, plus a constant 50 when the hulls themselves overlap. Depth gives the annealer a gradient where area alone would not. Bbox prefilter first.
- `GAP = 1.2` → `env.gap` (0.5). `MARGIN = 1.5` from the rim stays for pads (copper), and bodies use the outline: the penalty is the distance by which the hull pokes outside the board polygon (not its bbox), minus `outside_ok`.
- Keep-outs: test the **body hull** against each keep-out of `envelopes.json` on the same face whose z band the body reaches (`except`, `owner` as in envelope.py). Keep the old pad test for copper keep-outs (antenna copper and the like).
- Face limits: a body taller than `face_limits[face].z_max` costs a constant. It cannot be fixed by moving, so only report it.
- A swap ("two parts trade places") swaps **body centres**, not pivots. Otherwise the PD's 10 mm offset sends its body off the board. `a.tx = (b.bodyX - a.bodyOffX(r)) - a.cx`, and so on.
- `out.left` gains `body_overlap_mm2` and `body_gap_violations` next to the pad numbers.
- Hulls are conservative: the convex hull of an L-shaped body covers the L's inner corner. The exact `poly` check stays in Python. A move the hulls reject but the polygons accept is lost (rare). The reverse cannot happen.

### 4. `ui.html` (components view)

- Load `/envelopes.json` with the board (`B.env`). In `compMode`, draw each component's **silhouette**: `poly` turned and translated by its live move about its pivot.
  - Copper-face bodies: solid outline. Bare-face bodies: dashed outline, with "↓ hangs" in the info layer.
  - Fill rgba(111,179,199,.08), stroke as the handles. A moved part gets the aurum stroke, as now.
  - Keep the pad rectangle (`compCorners`) as the grab handle, drawn thinner, so the body reads as the part.
- **Red overlap:** every `overlap` problem fills the intersection of the two silhouettes in `--bad` red at 0.45 alpha. A `gap` problem draws a red hairline between the closest points (`dist_mm` beside it). `keepout` fills the intersection with the zone. `outside` fills the part outside the outline.
  - Keep-out zones are drawn faintly in their face's dash style. Height-banded zones (the dog sweep) get their `z` written on them.
- During a drag, test the moved part against the others in JS with the same hull SAT as `place.mjs` (share it through `geom.mjs`), so the red follows the finger at 60 fps. On `pointerup`, `POST /envelope-check {moves, only:[name]}`, and draw the exact problems the server returns. If they break the acceptance rule, the toast says so (`U_CAN on C_BULK: 40 mm²`). The move stays, so Edson owns it, but `/place` will treat it as an invalid start.
- `turn`, `flip face` and `home` call the same check. Flipping the face changes which bodies can clash.
- The 3D view (`view3d.js`) needs nothing new. It already draws the bodies. Its bare-face turn-over is close to what `envelope.py` uses (see open question 3).

### 5. `geom.mjs`

Add `hullWorld(hull, x, y, r)`, `satDepth(A, B)` (convex polygons, ≤ 64 vertices) and `polyOutside(A, outline)`, used by `place.mjs` and `ui.html`.

### 6. `placement.json` / `envelope.json`

Keep `placement.json` for the placer's own settings (plane, edge, fixed, swaps). Move its zone sentences into `envelope.json` keep-outs. For gambiarra: the switch-arm zone, re-based onto SW_L / SW_R as owner keep-outs (confidence low), the dog sweep rings, the Ø8 spacers and the M3 heads. `anchors` with `kind: fixed` repeat `placement.json` `fixed`. Before merging, decide which file is the source of truth (open question 6).

### 7. `tests/`

Copy `tests/test_envelope.py` with its fixtures and add a `place.mjs` test, `test_place_bodies`:

- Run the placer on the gambiarra fixture with `fixed = []` except the hubs and switches, `--iters 20000`.
- Assert that `envelope.py check` of the result is empty.
- Assert that the old pad-only placer (no `--envelope`) on the same seed is **not** empty. That proves the hook is what fixed it.

## Test plan

1. **Unit (done):**
   - Run `cd studio/trilha-envelope && ~/.venvs/dfm/bin/python -B -m unittest discover -s tests -v`. All 30 pass in about 1.7 s, and the same 30 pass under pytest (pytest installed into a scratch `--target`, no venv changed).
   - It covers the two morning mistakes, every flag in that layout, the clean design, the rot-90 extent swap and CCW sign (checked against a real rot-90 part), the offset PD body under moves and turns, clearance 0.5 against 0 (touch, gap, overlap), faces, z-banded and owner keep-outs, the outline with `outside_ok`, the anchors, the JSON round trip, the CLI and speed (under 50 ms per check).
2. **Hook, offline:** `place.mjs --envelope` on fixture copies only, never the live board, never port 8481. Check: 0 body problems; crossings no worse than +2 against the pad-only run; time under 2× today's.
3. **Server, on a fork port (8496, as the 3D review did):** `/envelopes.json` is cached and rebuilt when circuit.json, parts.glb or envelope.json change. `/envelope-check` gives the same answer as the CLI. `/place` refuses a candidate that fails.
4. **Page:** drag the cap onto the CAN module in the components view. The red fill shows during the drag, and the server's toast appears on release. Drag it 0.3 mm off: the red hairline shows `0.30`. At 0.6 nothing shows. Flip the switch's face: no clash with the hanging PD. Load `index.circuit.split-30of31` as moves: three red overlaps plus the spacer. This is what Edson saw at 06:30, plus the XIAO on the diode's lead.
5. **Edson's eye:** on the iPad, compare the silhouettes with the 3D view, part by part. Do this before trusting a placement to cut.

## Open questions

1. **Where shapely runs:** a subprocess under `~/.venvs/dfm`, or shapely added to `~/.venvs/trilha`? Neither `~/.venvs/trilha` (no shapely, no pytest) nor dfm (no pytest) could run the requested `pytest` command, so the tests are unittest classes run with dfm. pytest collects them too: 30 passed, with pytest from a scratch `--target` install. No venv was changed.
2. **Gambiarra has no `dist/index/parts3d.map.json`.** Only trilha's test fixture has one. So shapes3d's `box_at` for C_BULK is its pads, which are the legs: the morning's first cause. envelope.py avoids this by centring card boxes on the part's silkscreen outline. The 3D view still draws the cap on its legs until the map gets `"C_BULK": {"card": "cap-bulk", "offset": [0, -6, 0]}` (or shapes3d learns the silkscreen rule). This is for the Trilha session.
3. **Bare-face handedness:** silhouettes are the parts.glb projection as the converter placed them, which is the lead fit in the board's top view. `view3d.js` turns bare-face bodies over about their long axis or their pin-1 axis. Measured on gambiarra, that changes the plan view by 0.1 mm² (U1), 0 (U_PD, D_5V_R) and 11.6 mm² (U_CAN, out of 274). That is small, and both the view and envelope.py inherit the open mirror question in PART-SHAPES.md (the PD's VBUS on the GND pad).
4. **Keep-out sizes:**
   - The dog sweep: r 32.5–50 (LOG message) or 38–58 (cravado's JSON)? 32.5–50 is used.
   - The M3 heads: Ø5.5 × 3 is assumed.
   - The switch-arm zone: placement.json's old band, re-based onto each switch, confidence low. cravado should give the real lever/finger envelope.
   - Hubs: silkscreen y ±15.6 against the comment's ±13.55. The silkscreen is used.
   - Hub height: 2.8, from hubcap.tsx.
5. **Through-hole joints use both faces.** A hanging part's pins and solder poke out on the copper face, but the face rule only compares bodies on the same face. Pins here sit under their own body, so nothing was missed on gambiarra, but a copper-face part over another part's pins would not be flagged. A "pin zone" on the opposite face is the fix, if Edson wants it.
6. **Source of truth for fixed parts:** `placement.json` `fixed` or `envelope.json` anchors? Today they repeat each other.
   - gambiarra's `placement.json` `fixed` still names parts that no longer exist: PWR_L/R, CAN_L/R, V5_L/R and D_5V_L.
   - Its note still describes the Ø95 round board and the switches at ±41.
7. **Z is a prism:** a body is one silhouette from z0 to z1. A part that is low under another's overhang (a diode lead under the XIAO's raised board) still counts as a clash. That is conservative, so nothing is missed. The XIAO's +2.5 mm pin-strip standoff is not in the live GLB (no map), so its z is 0–4.5 here.
