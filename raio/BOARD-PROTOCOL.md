# raio · board protocol (trilha → raio)

Agreed 2026-11-05 with the trilha session, on Edson's word: **trilha owns the board and how it should be; raio owns the
laser and the recipe.** trilha sends what the board must be, in finished sizes; raio decides how this laser makes it,
checks it can, builds the job and answers. Fire stays on the raio page, on Edson's go. LightBurn and `.lbrn2` are no
longer the handoff (the old gambiarra `.lbrn2` files in `artworks/sunrise-sunset/pcb/gambiarra/cut/` can still be
brought in with `raio import`).

## 1. What trilha sends: a board job

Dropped as `studio/raio/job/inbox/<name>.board.json`, all in mm:

```json
{
  "board": 1,
  "name": "gambiarra-2026-11-05",
  "material": "fr4-1.6-cu35-1s",
  "face_up": "copper",
  "outline": [[x, y], ...],
  "holes": [{"x": 0, "y": 0, "d": 0.9, "kind": "plated|peg|mount", "ref": "J1.1"}],
  "copper_keep": [[[x, y], ...], ...],
  "copper_keep_holes": [[[x, y], ...], ...],
  "clear": "full",
  "rules": {"min_trace": 0.30, "min_gap": 0.30},
  "tabs": null,
  "stamp": {"hash": "sha256, see below", "verify": "11/11 nets, 0 shorts"}
}
```

| key | meaning |
|---|---|
| coordinates | as seen **looking down at the copper face** (the face up on the bed). trilha mirrors if it draws from the component side. raio puts the outline's bounding-box centre at the field centre. |
| `holes[].d` | the **finished** diameter. trilha never shrinks or grows anything. |
| `copper_keep` | each connected copper region as **drawn** in trilha, one outer ring per region (a net's pad and traces as one polygon: two touching polygons read as a 0 mm gap). `copper_keep_holes`: clear islands enclosed by copper. |
| `clear` | `"full"`: all copper outside `copper_keep` goes. `{"isolate_mm": w}`: only a band of width w around each region. |
| `rules.min_trace` | the narrowest **drawn** stroke. |
| `tabs` | optional: `{...}` overrides the recipe's tabs, `false` turns them off. |
| `stamp` | `hash` = sha256 of `json.dumps({outline, holes, copper_keep, clear}, sort_keys=True)` (`job/board.py stamp_of`); `verify` = trilha's check. No stamp, no cut. |
| `coupon` | test pieces only: lets holes go below the floor (as warnings). Never on a real board. |
| `origin: "field"` | test pieces only: coordinates are already field coordinates (raio does not centre). |

## 2. What raio does (`raio board`, `job/board.py`, the recipe `recipes/<material>.json`)

1. **Holes**: drawn `d − hole_kerf` (0.24; a leg size Edson dialed has its own, `hole_fit_kerf_mm`: Ø1.0 → drawn 0.60),
   split on a 2.54 checkerboard into HOLES_A / HOLES_B so neighbours cool.
   **Off-centre holes are stretched toward the field centre** by `tilt.scale · thickness · tan(r / f)`: the f-theta lens
   brings the beam in slanted away from the centre. The full model (0.52 at 66 mm) took legs loose on the first board;
   coupons 7–8 set the scale to 0.5 (0.26 at 66), where a leg goes in upright and snug. **The pad of a plated hole grows the same way**: its copper
   within 0.8 mm of the hole is swept toward the centre by the stretch + 0.05 (where the stretch is ≥ 0.1), never closer
   to another region than the gap rule, so the ring survives on the side facing the centre.
2. **Copper**: `copper_keep` minus its islands, grown by the pullback (0.05 per side); CLEAR = the board minus that.
3. **Outline**: the cut line runs `outline_kerf_half` (0.105) **outside** the outline so the board finishes at its drawn
   size. **Part-depth tabs** (1.0 mm; 2 on boards under 40 mm, 4 above, on the longest edges): TABS cuts the tab lines
   2/3 deep first, CUTOUT the rest at full depth. The board stays held to the last pass; Edson snaps it out, the copper
   edge is cut by the beam, only the last third of the glass breaks.
4. **Checks**: refuses what the recipe cannot make (hole under the floor, copper regions closer than
   2 × pullback + isolation floor, a drawn trace under the floor, a hole outside the outline, no stamp, unknown
   material); warns where it is beyond what was proven (hole sizes, board size).
5. **Builds** `<name>.raio`: HOLES_A → HOLES_B → CLEAR → TABS → CUTOUT, plus a BOARD_REF frame layer.
6. **Answers** `<name>.reply.json` (and `<name>.preview.svg`) beside the drop, and **loads the job on the page** unless
   a red frame or a fire is on (then status `waiting`).

## 3. What raio answers: `<name>.reply.json`

```json
{
  "status": "accepted|refused|waiting", "reasons": [], "warnings": [{"feature": "mount1", "say": "..."}],
  "stamp": "the hash it read",
  "recipe": {"material": "fr4-1.6-cu35-1s", "version": 2, "proven_in_raio": true},
  "compensated": {
    "hole_kerf": 0.24, "pullback": 0.05, "outline_offset": 0.105,
    "holes": [{"ref": "J1.1", "d": 1.0, "drawn": 0.6, "tilt_mm": 0.16, "toward_centre": [-0.97, 0.24], "pad_grown_mm": 0.36, "ring_min_mm": 0.45}]
  },
  "tabs": {"count": 4, "width_mm": 1.0, "depth_frac": 0.667, "passes": 3, "at": [[x, y], ...]},
  "steps": [{"name": "HOLES_A", "passes": 4, "est_s": 32.2}, {"name": "CUTOUT", "passes": 5, "est_s": 126.5, "attend": true}],
  "estimate_s": 357.9, "loaded": true,
  "preview": ".../<name>.preview.svg", "raio_file": ".../<name>.raio"
}
```

Every laser peculiarity is raio's (Edson): trilha sends the true board and changes nothing for the laser. The reply only
says what raio did: `tilt_mm` and `toward_centre` (unit vector, board centred) for a stretched hole, `pad_grown_mm` and
`ring_min_mm` for its pad (a ring under 0.25 is a warning).

## 4. The recipe trilha reads while Edson draws

`studio/raio/recipes/fr4-1.6-cu35-1s.json` (v2, proven 2026-11-05): steps, compensation, tabs, tilt, **floors**
(hole Ø0.9 finished, drawn trace 0.30, gap 0.171, legend cap 1.2), the proven **envelope**, a **fit guide** (a 0.64
header pin: Ø0.9 snug for single legs, Ø1.0 for header rows), and every number's reason and evidence. Read it as a file.
`recipes/fr4-1.6-cu35-1s.v1.json` is the LightBurn set it replaced.

## 5. Commands

```bash
PY=~/.venvs/raio/bin/python
$PY studio/raio/raio.py board studio/raio/job/inbox/<name>.board.json            # check, build, answer, load (when idle)
$PY studio/raio/raio.py board <name>.board.json --no-load                        # dry run: no page change (trilha's tests)
```
Exit code 0 = accepted or waiting, 2 = refused. Tests: `tests/test_board.py`.

## 6. Fire

Only on the raio page, on Edson's go, with the red frame first; the outline is attended. trilha drops files; it never
frames or fires. A drop sits in the inbox until Edson says go.

## 7. How it was found

The recipe's numbers come from one sacrificed 150 × 100 blank (`tests/fr4-dial/`, PLAN.md and LOG.md 2026-11-05):
copper clear, holes, cutout pass by pass, a combined strip, the size and direction test, and a field map out to 66 mm.
The bare-face legend tests are in `tests/fr4-back/` (dark marks broken by the glass weave: 1.2 mm text is the floor).
