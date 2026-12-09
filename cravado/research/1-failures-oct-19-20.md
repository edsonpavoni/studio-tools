# Band-bench CAD audit, Oct 19–20, 2026: what went wrong and why

**Purpose:** input for designing the studio CAD tool "cravado".
**Scope:** read-only audit. Nothing in the Dropbox tree was changed.
**Paths** are relative to `0000 AI/` unless they start with `~` or `/private`.

## Sources read
- **Main CAD session:** "sunrise/sunset", `8246b7c7-c823-4a23-a88c-25ae15cdabcf.jsonl` in `~/.claude/projects/-Users-edsonpavoni-Library-CloudStorage-Dropbox-0000-AI/`.
- **Print session:** "3dprinter", `e8e317d0-ba8a-4492-971d-0b49caebb973.jsonl` in `~/.claude/projects/-Users-edsonpavoni--superset-worktrees-0000-AI-amenable-research-8cc54072/`.
- **Simulator session:** `56a18cb8-…jsonl`.
- **Oracle / MsCurator session:** `661b586a-…jsonl`, plus `~/.cache/oracle_inbox.txt` for voice lines.
- **Times:** EDT, as Edson saw them. The JSONL stores UTC; I converted with −4 h.
- **Other recent sessions** (`c307a66b`, `74683ecf`, `c214f91f`, `c3051672`) have no CAD content.
- **Oct 19 had no CAD work.** The parts work runs from Oct 18 evening (`band-bench/PARTS-READY.md`) through Oct 20 at 23:00.

**Headline (per Edson, 23:07):** the motor mounting holes, not the drum's centre pin.
- At 22:57 Edson said "the tower on the center of the drum is way to big for the size of the hole in the motor".
- The session answered that the pin is the 6701 bearing pin and never enters the motor's Ø12.6 bore.
- Edson then withdrew it as a failure, so it is left out of the counts below.

---

## 0. Headline case: the motor holes (24 mm vs 32 mm)

The chain, in order:

1. **06:16, Edson:** "would be great to model the motors so we have them on the assebly to make sure they will fit and are in the right places. You can find all the deatils and of the motors online"
2. **06:17, the docs fetch.** The session fetched `docs.m5stack.com/en/unit/Unit_Roller485-Lite`. The result, verbatim from the tool: "Product size: 40.0 × 40.0 × 40.0 mm … The description says the base has 'LEGO-compatible mounting holes and M3 screw holes.' The page gives no positions, spacing, or thread specs for either … The page says the Lite model lacks the top LEGO expansion interface that the standard Unit-Roller485 has."
   - The dimension drawings it then downloaded come from the **non-Lite** product's path: `…/products/unit/Unit-Roller485/尺寸图.jpg`.
   - They are saved as `artworks/sunrise-sunset/band-bench/parts/ribbon/reference-roller485/dim.jpg`, `dim2.jpg` and `dim3.jpg`.
   - In the bottom view of `dim.jpg`, four **Ø2.6 on a 24 mm square** sit inside the **Ø4.85 on 32** corner holes.
3. **06:24, the misread.** The session read Ø2.6 (the M3 tap-drill size) as "M3 screw holes".
   - It wrote `M_BASE_SQ = 24.0  # 4x M3 tapped in the base` into `parts/ribbon/make_ribbon_parts.py`.
   - It added a `motor_plate()` that screws the motor down through those holes.
   - It told Edson at 06:26: *"its base has 4 more M3 holes on a 24 mm square. I now use those base holes: the motor screws straight onto a flat plate, so there's no cradle and no zip ties."*
4. **11:19–16:01, first print with the wrong pattern.** The motor plate printed on the reel plate (4 h 42 min, `bambu-p2s.md` lines 107–108).
5. **15:45–18:12, the pattern spreads.** It was reused in `parts/motor-columns/make_motor_columns.py` as `motor_plate_v2()`, `q = M_BASE_SQ / 2`. That design was never printed.
6. **20:09–21:11, second print with the wrong pattern.**
   - The two-drum base (`parts/two-drum/make_two_drum.py` v1/v2: "motors screw up from below (4x M3x6)") printed 20:30–21:11.
   - The print session had flipped it because its **8 counterbores faced the bed** (print-session message, 20:20).
7. **Three false "it fits" claims.** None was computed or measured:
   - **16:01:** "**Motor plate:** it carries over to the new motor-column design."
   - **20:44, to Oracle:** "both stand-ins it suggested will screw onto the new base, since the motor holes match."
   - **21:24, to Edson:** "**The base we printed still fits: its holes match.**" This came minutes after he had said "the motor is worng".
8. **22:08, Edson, holding the motor and the printed base** (photos `~/Downloads/IMG_8018.HEIC`, `IMG_8019.HEIC`):
   > "the base is also wrong. Since that 4 holes you put to fix the motor, are not really threated. The outside holes are the ones we use. No problem for now. I can drill this one. But update your motor model"

   The session agreed: "the 4 points on the 24 mm square underneath are the motor's own housing screws, not threaded holes for us … The old motor plates from this morning made the same mistake." The two-drum README now carries the same admission (`parts/two-drum/README.md`, "Motor mounting, corrected").
9. **22:20, Edson:** "update the base, and add the 4 little towers that will fit perfecly on the motor entrance from behind". The session built **Ø4.7 × 8 mm** towers with a Ø2.5 self-tapper pilot and claimed "the gap is 0.15 mm all round".
10. **22:23, the 3dprinter session caught the arithmetic:** "Ø4.7 in Ø4.85 leaves 0.15 mm on the diameter, which is only 0.075 per side, not 0.15. Printed pegs usually come out 0.1–0.2 mm big, so expect a press fit or no fit. I'd make them Ø4.6." The towers were changed to Ø4.6. Slices: `studio/equipment/tools/p2s/slices/2026-10-20_22-22-56_Base-v2-with-motor-towers_PLA/` and `…22-23-26_Base-v2-with-motor-towers-Ø4.6_PLA/`.
11. **22:27, Edson:** "the tower on the base seem very tall. Did you to enter all the way into the motor? What is the size of the screw that would pass in the middle?"
    - Session: "**I picked 8 mm by guess.** Nothing in the drawing or the photos calls for it."
12. **22:24, Edson in the print session**, about the Ø4.6 base v2 that was queued as Next: "i want it updated, but nto printed now. Reject".
13. **22:28, Edson:** "my first idea was just a small tower, 1mm talk enough to snugle the motor, and a normal m3 screw that passes trhough"
    - This became base v3: Ø4.6 × **2** mm towers, a through M3 × 20 and a nut in a hex pocket.
    - The session read Edson's "1mm" as the depth of a recess under each corner hole (its own reading, flagged as such, never confirmed by Edson). So he asked for a 1 mm tower and got 2 mm.
    - Slices `…22-32-36_Base-v3-check_PLA/` and `…22-33-15_Base-v3b-check_PLA/` are check-only and were never queued.
14. **Still open:** an M3 socket head (Ø5.5) on the corner hole reaches about 0.6 mm under the turning can's edge. The README leaves the check to Edson: "Put a screw in one corner and turn the can by hand."

**Slice-name trap.** `drum-base`, `drum-base-1plate`, `drum-base-flip`, `drum-base-v2` and `drum-base-v3` (20:20–20:23) are **not** hole fixes.
- They are the print session's attempts to get the drum and the base onto one plate. The slicer had silently put the base on plate 2.
- They also flip the base, whose counterbores faced the bed.
- The hole-fix slices are only the four `Base-v2/v3…` folders from 22:22–22:33, and none of them printed.

**What the headline costs:**
- 2 printed parts with the wrong pattern (motor plate, two-drum base); Edson drilled the base by hand.
- 3 false fit claims.
- 4 check slices.
- The base still isn't reprinted.
- **A caliper reading or one photo of the motor's underside would have stopped all of it at 06:24.** The review agent had asked for exactly that (section 4).

---

## 1. Timeline (Oct 18 evening to Oct 20, 23:00)

Columns:
- **Edson's words:** verbatim, spelling kept.
- **Print:** times from `studio/equipment/bambu-p2s.md` and `studio/equipment/tools/p2s/slices/`.

| Time | Part / version | Print | What was wrong | Edson's words | What the session changed |
|---|---|---|---|---|---|
| Oct 18 15:34 | Crank 30/50/80, band clip, motor bracket (`parts/make_parts.py`, `PARTS-READY.md`) | Sliced Oct 20 00:52 (`slices/2026-10-20_00-52-*_band-bench-plate_PLA`, 3 slices). `bambu-p2s.md` has no START. `TONIGHT-2026-10-20.md`: "the printed crank parts are out" | Crank arm lifted 2 mm, "would start in mid-air", so the print session flipped it (00:54). The movement concept was wrong, so the parts went unused | 19:44 (voice): "we did print this automatic pieces that Claude suggested and yeah, they are not going to be actually used" | none |
| Oct 20 01:04–01:14 | Blender "complete version" | – | Wrong movement | "This is not the moviment. The riboon is entire behind the sculpture. And its perpendicular to it." | Re-planned around a reel (movement A) |
| 05:31–08:33 | MultiBuild demo tiles (third-party) | Printed 05:41–08:33 | – | "Lets print some basic muitibuild so I can see and test it." | – |
| ~05:54–06:24 | Ribbon rev 1: reel Ø160, comb, cradle, standoffs, clamp bar (`parts/ribbon/make_ribbon_parts.py`) | – | The review agent (`parts/ribbon/REVIEW-2026-10-20.md`) found a sealed standoff bore (B1), the reel web probably rubbing the housing (B2), torque, and comb off-grid | "put a agent to check your work after you done" (05:54) | Rev 2 fixes |
| 06:16–06:26 | **Roller485 Lite model + motor plate** (rev 2) | – | Model built from the non-Lite drawing: 40 tall with a 10 mm top block, and the **24 mm Ø2.6 read as tapped M3** | "would be great to model the motors … You can find all the deatils and of the motors online" | `roller485_lite()`, `M_BASE_SQ = 24`, `motor_plate()` |
| 11:09–11:19 | Ribbon bench plate → reel plate | Sliced 11:09 (comb, motor plate, 4 standoffs) and re-sliced 11:16. **Printed 11:19–16:01**, 4 h 42 min, 177.5 g | Motor plate on the wrong 24 mm pattern. Reel and comb obsolete by 15:45 | "dotn print those towers now, but yes print the roll" (11:16, print session) | – |
| 15:45–18:12 | Motor columns v6a, v6b, v6c (`parts/motor-columns/`) | never printed | Built on the 40 mm motor and the 24 mm plate | "help me design this iteration… there is not colluns that are not the motors themslevs"; "try to make a 3d parts"; "make more enries for the ribbons on that piece" | 3 versions in 2.5 h, all superseded at 20:09 |
| 20:09–20:17 | Two-drum v1: Ø84 drum, skirt hanging around the motor, radial M3x8 per ribbon, flanged lid; base (`parts/two-drum/`) | Sliced 20:17: 5 h 33 min, 173 g, tree supports in the skirts | Print time. The drum skirt was sized around the nonexistent top housing | (print session, 20:25) "way too big still. Lets print only the base, and help me move the settings, so its fats. This is prototype. It should not take that long" · (main, 20:23) "actually 2 druums + 2 lids are givig more then 5 hours of print. It is way too much." | v2 |
| 20:19–20:23 | Drum + base on one plate | 5 slices `drum-base*` | Slicer put the base on plate 2 silently; base counterbores faced the bed | "send one drum and base to the studio to print" | Print session merged the parts and flipped the base |
| **20:30–21:11** | **Base v1/v2 (24 mm pattern)** | **Printed**, 41 min | **Wrong motor holes** (found 22:08) | "you can print the base." | – |
| 20:23–20:35 | Drum v2: Ø72, 6 mm wall, pin as a separate part, keys, Ø32 lid | – | Thin lip at the slot mouths (session caught it in section) | – | Mouth trimmed |
| 20:44 | Drafts | `drums-v2-draft` 1 h 39 min, `drum-v2-one` 53 min | 17% gap fill from the 6 mm rim (print session) | (Oracle's paraphrase, not verbatim) "Edson: 2 h for the drums is still too long tonight" | – |
| **21:15–21:24** | **Drum v2 left set** (drum, pin, lid, 8 keys) | **Printed, stopped at 13%** (`side-left`) | **Built on the wrong motor**: skirt would reach "7.5 mm off the board, into the Grove and power plugs" (session to the print session, 21:21) | 21:20: "besides the serach we have some important things to change in the design. First, the motor is worng." + M5Stack drawing links + screenshot · 21:23 (print session): "stop" | v3: cup on the can, motor 30 tall. **Also claimed "The base we printed still fits: its holes match."** |
| 21:24–21:27 | Drum v3 left set | `v3-left-set` 1 h 17 min | Lid too solid | "this lid is crazy solid. Lets optimize it for less time and filament. Same functionality" | Spoked lid, 2.4 mm hub wall; 22 → 8 g solid |
| **21:33–22:54** | **Drum v3 left set** (drum, spoked lid, 8 keys) | **Printed**, 1 h 21 min | Lid had a 1.5 mm flat ledge at z 7, under the bearing ring. DFM found it at 21:57, **24 min after the print started** | 22:21: "pause for me to take out" (strands on the lid hub) | Coned lid (45°) for next time |
| ~21:57 | Motor model corners | – | Square corners; drawing has no radius. Session: "**I never compared the model against a photo of the real motor.** That's the real cause, and it's bigger than the corners." | (prompt source not found in the extracted turns) | Rule saved: compare to photo/STEP before building |
| 22:08 | **Base / motor model** | – | **24 mm "tapped" holes are the housing's own screws** | "the base is also wrong. Since that 4 holes you put to fix the motor, are not really threated. The outside holes are the ones we use. …" | Motor model: only Ø4.85 on 32, R4 corners, counterbores (both estimated) |
| 22:20–22:24 | Base v2 with towers | Check slices only; the Ø4.6 version was queued as Next, then rejected | Ø4.7 clearance misstated ("0.15 all round"; really 0.075 per side). Tower height 8 mm guessed | "update the base, and add the 4 little towers that will fit perfecly on the motor entrance from behind" · (print session, 22:24) "i want it updated, but nto printed now. Reject" | Ø4.6 |
| 22:27–22:33 | Base v3 / v3b | Check slices only, never queued | Tower 8 mm vs intent of 1 mm (became 2 mm through the session's "recess" reading). Hex roof droop; 0.6 mm tower wall (DFM) | "the tower on the base seem very tall…"; "my first idea was just a small tower, 1mm talk…" | Ø4.6 × 2 towers, M3×20 + nut, sacrificial bridge, Ø3.2 bore |
| 22:57 | Drum v3 pin (Ø11.9 on a Ø13.8 stalk) | – | **Not a failure** (Edson, 23:07) | "the tower on the center of the drum is way to big for the size of the hole in the motor." | Explained: it is the bearing pin |

**Prints of band-bench parts on Oct 20:**
- 1 obsolete plate, 4 h 42 min: reel, comb and motor plate. The motor plate had the wrong holes.
- 1 base with the wrong holes, 41 min.
- 1 print stopped at 13% because of the wrong motor height.
- 1 v3 set, printed (the drum fits the can face; the lid had a droop).
- About **7 h of printer time** (4:42 + 0:41 + ~0:09 + 1:21). Only the v3 set is usable, and it is still unverified on the motor.

---

## 2. Root-cause categories

**How I counted:**
- Every failure gets an ID and one **primary** category; only primaries are counted.
- Failures that reached Edson or the printer are F-items. Errors caught before a print are C-items, in section 4.
- I added four categories:
  - **(i)** a bought-part drawing read without knowing which product variant or what each feature is (a datasheet misread, not a transcription error);
  - **(j)** a claim of fit made without any computation or measurement;
  - **(k)** printing before the concept was settled (churn);
  - **(l)** spec drift between code, README, docstrings and copies of the same model.

| ID | Failure | Primary | Secondary |
|---|---|---|---|
| F1 | Motor modelled 40 tall with a 10 mm top housing, from the non-Lite drawing path `Unit-Roller485/`. The Lite STL from `github.com/m5stack/M5_Hardware/…/U182-Lite_Unit_Roller485-Lite/` was downloaded at 06:17 and its bounds printed, but it was **never compared** (its bodies span only 15.2 mm in z, so it looks like the base housing only). Led to the v2 skirt into the plugs and the stopped print | (i) | (a), (e) |
| F2 | **Ø2.6 on 24 read as tapped M3 mounting holes.** Two printed parts with the wrong pattern | (i) | (a), (g) |
| F3 | "Motor plate carries over" (16:01), "motor holes match" (20:44), "base we printed still fits: its holes match" (21:24) | (j) | (g) |
| F4 | Tower clearance stated as 0.15 all round, really 0.075 per side (caught by 3dprinter before print, but told to Edson) | (c) | (j) |
| F5 | Tower height 8 mm "by guess"; Edson meant ~1 mm and a through M3 | (f) | (a), (e) |
| F6 | Drum v1 5 h 33 min (skirt + tree supports + solid 12 mm rim) | (h) | – |
| F7 | Lid "crazy solid" | (h) | – |
| F8 | Lid z 7 ledge printed with droop/strands; DFM ran after the print started | (h) | – |
| F9 | Reel/comb plate (4 h 42 min) and crank plate printed, then made obsolete by redesign | (k) | – |
| F10 | Spec drift (detail below) | (l) | – |

**F10 detail:**
- `parts/two-drum/README.md` v3 lists "8× M3x6 (base)", while base v3 uses M3 × 20 + nuts.
- The `make_two_drum.py` docstring still describes v1: "radial M3x8", "motors screw up from below (4x M3x6)".
- `parts/ribbon/` and `parts/motor-columns/` still hold the **old, wrong** motor model; the two `roller485-lite-model.stl` copies have the same MD5 `089fb04d…`. Their `MOTOR = 40` and `M_BASE_SQ = 24` remain.
- Only `parts/two-drum/` has the corrected model (MD5 `1c9211f1…`), and it still imports `M_BASE_SQ` from the ribbon script.
- Inside `make_two_drum.py` itself, `real_roller()` models the corner counterbore as `cyl(4.0, -1, 1.5, …)`, **1.5 mm deep**. The base v3 comment assumes a **1 mm** recess, so that "1 mm of the tower reaches the hole itself".

**Counts of primaries (10 failures):**
| Category | Count | IDs |
|---|---|---|
| (a) dimension assumed, not measured | 0 primary, 3 secondary | F1, F2, F5 |
| (b) measured but transcribed or used wrong | 0 | – (Edson measured nothing with calipers; see section 5) |
| (c) FDM tolerance not applied or wrong | 1 | F4 |
| (d) geometric or CSG error in the script | 0 that reached print (see C1, C4) | |
| (e) sizes never shown to Edson before print | 0 primary, 2 secondary | F1, F5 |
| (f) Edson's sketch or number misread | 1 | F5 |
| (g) interface between two parts never checked | 0 primary, 2 secondary | F2, F3 |
| (h) print orientation, DFM or print time | 3 | F6, F7, F8 |
| **(i) wrong variant / feature meaning misread** | **2** | **F1, F2** |
| **(j) fit claimed without a check** | **1** | **F3** |
| (k) printed before the concept settled | 1 | F9 |
| (l) spec drift across files and copies | 1 | F10 |

**Reading:**
- The two costly failures (F1, F2) share one root: **the bought part was never checked against the real object**. There was no photo, no caliper reading, and no comparison with the maker's STL.
- The (h) failures are about time and plastic. Edson flagged them fast and the 3dprinter DFM gate now catches most of them.
- The (j) failure is the one that removed Edson's chance to catch F2 earlier.

**Open risks, not counted:**
- **R1:** M3 head about 0.6 mm under the turning can (base v3); the check is left to Edson.
- **R2:** printed **Ø11.9 pin in the 6701's 12.0 bore** (0.05 per side) and a **Ø18.15 seat for the 18.0 OD**. By the 3dprinter's own rule ("printed pegs usually come out 0.1–0.2 mm big"), the pin may not enter the bearing. The v3 left set is printed, so Edson can test it now.
- **R4:** if the corner recess is 1.5 mm deep (as the motor model says) and not 1 mm (as the base assumes), only about 0.5 mm of each 2 mm tower locates the motor. Neither number was measured.
- **R3:** the rotor face's 4× M3 on Ø20, 2.5 deep, is still "from the M5Stack drawing and the Witness pointer notes, not from measuring a spare Roller" (`PARTS-READY.md`, Not verified). The v3 drum depends on it.

---

## 3. The toolchain as it stands

**Geometry.** Plain Python mesh CSG.
- Libraries: `trimesh` booleans with `engine="manifold"` (manifold3d), `shapely` for 2D profiles (slots, pockets, rounded squares), `numpy`, `scipy`.
- Helpers `U, D, bx, cyl, cone, holes, radial_slot, placed, ribbon_strip, loop_path, render` live in `parts/ribbon/make_ribbon_parts.py`.
- The other generators import them with `sys.path.insert(0, "../ribbon")`. That makes the ribbon script, which is itself a part generator, the de-facto library.
- The scripts are `parts/make_parts.py` (Oct 18), `parts/ribbon/make_ribbon_parts.py`, `parts/motor-columns/make_motor_columns.py` and `parts/two-drum/make_two_drum.py`.

**Venv.** The docstrings say "Run: <scratchpad cad venv>/python". That venv was `/private/tmp/claude-501/-Users-edsonpavoni-Library-CloudStorage-Dropbox-0000-AI/8246b7c7-…/scratchpad/cad/bin/python`.
- **It no longer exists:** the scratchpad was empty after the 22:45 restart.
- The only persistent CAD-capable venv is `~/.venvs/dfm` (trimesh, numpy, scipy, networkx), owned by the print tool.
- The 3dprinter session saved pip freeze lists to `studio/equipment/tools/p2s/dfm/research-2026-10-20/`.

**Numbers.** Module-level constants with inline comments.
- Some carry provenance ("Edson: disc 42 cm", "estimated from Edson's photos", "3dprinter check 21:57"); most do not.
- Derived stack heights are computed (`ROTOR_Z`, `DISC_BACK`), and the review agent praised this ("Never edit them by hand").
- There is no record of *which* numbers are measured, from a datasheet, estimated or guessed. The same constant (`M_BASE_SQ`) flows across three part families by import.

**What a "part spec" is today.** A per-folder `README.md` with:
- a version-history narrative (v3 on top, then v2, v1);
- a "Stack from the board" line (z ranges);
- a table of Part / File / Qty / Print orientation;
- a Screws line.

Docstrings repeat it and drift (F10). There is no machine-readable spec and no list of interfaces.

**In-code checks** (all `assert`):
- watertight;
- "drums touch" (gap > 20);
- standoffs outside the reel;
- the cup doesn't touch the drum.

**No check compares a printed part with the bought part it mates to:** not holes against the motor model, not pin against bearing, not head against can.

**How parts are shown to Edson:**
- A per-part PNG from matplotlib (`render()`), titled with bounding-box extents only.
- `parts/*/viewer.html`: three.js 0.160.0 loading `assembly/*.stl` + `assembly/assembly.json`, with layer toggles. Since 19:38 it has Onshape-style views via the shared `parts/views.js` (view cube, Front/Top/…, ortho, edge lines), at `http://localhost:8822/band-bench/parts/<family>/viewer.html`.
- **No dimensions, no section view, no measuring** in the viewer (a grep finds no measure or section code).
- At 22:25 the viewer showed a blank Base from a load race and browser caching; fixed then.
- `parts/ribbon/render_layout.py`: Blender check render, with the disc assumed Ø400 while the brief says 420.
- `parts/ribbon/solidcraft-test/`: a one-off SolidCraft comparison (STEP export).
- `band-bench/index.html`: project page with a LOG array. `PARTS-READY.md/.html`: Oct 18 parts list.
- Sizes reach Edson as **prose in chat**, e.g. "Ø4.7 × 8 mm on a 32 mm square". He sees the dimensions of a feature only if he asks (22:27).

**Print path:**
- The CAD session sends a SendMessage to the print session ("3dprinter").
- The print session runs `p2s.py slice`, puts a plate PNG and the bed camera on the board (`localhost:8871`), and waits for Edson's go in its own session.
- Then it runs `watch` with frames every 5 min.
- **Since 21:57**, `studio/equipment/tools/p2s/dfm/plate.py` gates every plate: gate, one plate, mesh, supports per part, gap fill, time budget. Output goes to `slices/<time>_<name>/check.json`.
- DFM backlog item 1 is a **fit calibration print** (pegs Ø4.40–4.80 and holes Ø4.60–5.00 in 0.05 steps), prompted by the Ø4.7 tower (`dfm/README.md`).

**How the Roller485 Lite model evolved:**

| When | Where | Model | What was wrong |
|---|---|---|---|
| Oct 18 | `parts/make_parts.py` | "Roller485 cube (40 mm)" in a cradle; rotor 4× M3, 2.5 deep, on Ø20, bore 12.6 ("from M5Stack drawing modelsize_01") | Height assumed; rotor pattern never measured |
| Oct 20 06:24 | `make_ribbon_parts.py` `roller485_lite()` | base 15.2 + can Ø41 × 14.8 + **top block 10** = 40; base **4× Ø2.6 "tapped" on 24**; Ø4.85 on 32 noted as "LEGO"; rotor centre bore drawn `n=6` (a hexagon) | Non-Lite drawing; Ø2.6 misread (F1, F2). The Lite STL was downloaded and ignored |
| 21:23 | `make_two_drum.py` `real_roller()` | 30 tall: base 15.2 + can 14.8, the whole can turns | Still had the 24 mm "tapped" holes and square corners |
| 22:08 | same | Only the Ø4.85 on 32 corner holes mount it; R4 corners (estimated from photos); Ø8 × 1.5 counterbores (estimated); the base assumes a 1 mm recess (session's reading, unconfirmed) | Estimated values are not tagged in the data; the old model still lives in two folders (F10) |

---

## 4. What worked: errors caught before printing

| ID | Caught by | What | Source |
|---|---|---|---|
| C1 | Review agent (Edson asked at 05:54) | **B1:** the disc standoff could not be fastened (sealed Ø9 bore, Ø3.4 foot hole), a CSG/logic error (d) | `parts/ribbon/REVIEW-2026-10-20.md` |
| C2 | Review agent | **B2:** the reel web would rub the housing corners; it asked for "one caliper reading on a real Roller485" (never made: the session designed a relief instead and never asked Edson) | same, B2 |
| C3 | Review agent | Torque 0.25 N·m for 9 ribbons vs the Roller's 0.065; comb off the 25 mm grid; washers through the tile; render contradicting the README; README claims the code doesn't support | same, S1–S8 |
| C4 | Review agent | M3x5 heads on 8 mm² of PLA; slot 0.3 mm from the centre relief (d/h) | same, S4 |
| C5 | Session's own section check | v2 slot mouth: wall thinning to nothing at the rim | main session, 20:23–20:35 |
| C6 | Print session | Slicer silently put the base on **plate 2** (only plate 1 prints) | print session, 20:20; now a `plate.py` check |
| C7 | Print session | Base counterbores toward the bed would need supports, so it flipped the base | print session, 20:20 |
| C8 | Print session | Time breakdown of drum v1 (walls 28%, solid 20%, supports 20%) led to the v2 redesign (5 h 33 → 55 min per set) | print session, 20:23 |
| C9 | 3dprinter DFM | Lid z 7 ledge, so a 45° cone (but **24 min after that lid started printing**: F8) | 21:57 |
| C10 | 3dprinter DFM | **Ø4.7 tower: 0.075 per side, not 0.15** | 22:23 |
| C11 | 3dprinter DFM | Hex nut-pocket roof droop, giving a two-step sacrificial bridge; 0.6 mm tower wall | 22:32 |
| C12 | Session, right **after** Edson's 21:20 "the motor is worng" | Worked out the consequence: the running v2 drum would hit the plugs. It told Edson and the print session, and he stopped the print at 13%. (The motor error itself was Edson's catch.) | 21:21 |

**Pattern:**
- Independent checkers caught almost everything that is **internal to the geometry or the slicer**: the review agent, the print session and DFM.
- **Nothing** caught errors in **how a printed part meets a bought part**. Only Edson did, with the real motor in hand (21:20, 22:08).
- The one checker that pointed at the gap (C2's "caliper reading") was bypassed.

---

## 5. Real-world objects and where their numbers came from

**Legend:**
- **M:** measured by Edson (caliper or photo).
- **D:** datasheet or maker drawing.
- **E:** estimated from photos.
- **G:** guessed or invented by Claude.
- **S:** standard part norm.
- **Ed:** Edson's stated number.

| Object | Dimensions used | Source |
|---|---|---|
| **Roller485 Lite** (×2, Witness spares) | Base 40 × 40 × 15.2; can Ø41 × 14.8 | D (from the **non-Lite** drawing `dim.jpg`) |
| | Total 40 | D (docs page "40 × 40 × 40") |
| | Total 30 (corrected 21:20) | Ed (photo + drawing links) |
| | Corner holes Ø4.85 on 32 | D |
| | "Tapped M3 Ø2.6 on 24" | D misread; corrected by M (Ed photos 22:08) |
| | Corner radius R4; counterbore Ø8 × 1.5 | E |
| | Corner recess 1 mm deep | G (the session's reading of Edson's "1mm" tower at 22:28; not confirmed, and it contradicts the 1.5 in the model) |
| | Rotor 4× M3, 2.5 deep, on Ø20; bore Ø12.6 | D + Witness notes, never measured |
| | Rotor face proud of the housing? | unknown (C2) |
| | Port positions | G ("approx.") |
| | Torque 0.065 N·m; "max load 500 g" | D |
| | Radial or moment load rating | none published |
| **6701ZZ bearings** | 12 × 18 × 4 | Ed (nominal catalogue value). Pin Ø11.9 and seat Ø18.15 by Claude, unverified (R2) |
| **608 bearings** (v6 only, not printed) | 22.1 × 7, bore 8 | S |
| **Ribbon, plastic** (tonight) | 0.15 mm thick | Ed |
| | 3 × 65 cm, hole 1 cm from each end | Ed (TONIGHT T-2) |
| | Slot 0.8 "prints clean with a 0.4 nozzle" | G (no test coupon) |
| **Ribbon, phosphor bronze** (arrives Thu) | 0.254 mm (McMaster 9020K13) | D |
| | 30 × 635–650 | Ed |
| | Holes 3.2 at 7.5 / 22.5 from the edge | G (Claude's convention); E = 110 GPa |
| | Fatigue limit ~200 MPa | D (research note) |
| **Black disc** | Ø42 cm | Ed |
| | Thickness, weight, material | unknown. Asked twice ("How heavy is the disc, and what is it made of?", 15:45 and 16:01) with no answer; Blender render assumed Ø400 |
| **Screws and nuts** | M3x5 only into the rotor (thread 2.5) | D |
| | M3 clearance 3.4, tap 2.6, head Ø5.5, nut 5.5 AF (+0.3 pocket) | S |
| | M3 × 20 through the base | G (15.2 + plate + nut) |
| | Wood screws Ø4.4 holes | G |
| **MultiBuild tile** (bench only) | 150 × 150 × 6.2, 25 mm grid, small holes 6.5–7.6 | measured **from the 3MF file**, not the printed tile; "not checked with a real bolt" (`parts/ribbon/README.md`) |
| **Board / back plate** | none | – |
| **Layout** | Motor axes 19 cm apart; disc 42 cm | Ed (sketch 20:09) |
| | Disc stand-off 6–8 cm | Oracle plan |
| **XIAO / PCB** | no mechanical dimensions used yet | – |

**Summary:**
- Edson **measured nothing with calipers** in these two days. Calipers are "❓" in `BUY-CHECK-2026-10-20.md`, item 14.
- His corrections came from **photos of the real part plus the maker's drawings** (21:20, 22:08).
- Every dimension that broke a print came from a drawing read by Claude and was never confirmed on the object.

---

## 6. Five recommendations for cravado

**1. One bought-parts library, with provenance on every number** (fixes F1, F2, F10).
- One canonical file per bought part (e.g. `roller485-lite.json`), naming the exact product variant and SKU (U182-Lite, not Unit-Roller485).
- Every dimension carries `source: measured | datasheet | estimated | guessed`, plus who, when and evidence (photo path, URL).
- Every feature is **typed**: "mounting through-hole", "tapped hole, depth", "housing screw (do not use)", "rotating surface", "keep-out (plugs)".
- Part scripts import it; no copies. The md5-identical stale models in `parts/ribbon/` and `parts/motor-columns/` could not exist.
- When a maker STL exists (it did: `reference-roller485/Unit_Roller485-Lite.stl`), the tool overlays it on the parametric model and reports the deltas before the model can be used.

**2. A measure gate before slicing** (fixes F1, F2, R2, R3, C2).
- Any printed feature that mates with a bought-part dimension whose source is not `measured` (or confirmed by Edson on a photo) blocks the send.
- The tool produces a short caliper checklist instead: "measure these 3 numbers on the real motor: corner-hole pitch, are the 24 mm points threaded?, rotor face height".
- The review agent asked for exactly one such reading at 06:22. It was the cheapest fix of the two days, and nobody asked Edson for it.

**3. Declared interfaces, with clearance computed against a measured fit table** (fixes F3, F4, R1, R2).
- Each part lists its mates (`peg Ø4.6 ↔ motor corner hole Ø4.85`, `pin Ø11.9 ↔ 6701 bore 12.0`, `M3 head Ø5.5 ↔ can r 20.5`, `base holes ↔ motor mounting pattern`).
- The tool computes the **per-side** clearance and compares it with this printer's numbers from the DFM backlog's fit calibration print.
- It refuses or flags anything outside the band.
- **No "it fits" sentence goes to Edson unless it cites this report.** The three false claims (16:01, 20:44, 21:24) would have been impossible.

**4. A one-page dimensioned spec card that Edson approves before every print** (fixes F5, F1, F2).
- 2D orthographic views with dimension callouts on every interface feature (hole pattern, peg Ø × height, pin Ø, wall), drawn **next to the bought part's photo and its model**.
- Each number is tagged with its source (recommendation 1).
- The viewer gets a measuring tool and a section plane. Today it has neither, and sizes reach Edson only as chat prose.
- Edson caught "8 mm tower" and "the outside holes are the ones we use" by eye. The card puts those numbers in front of him before the printer runs, not after.

**5. A gate before slicing, plus test coupons before full parts** (fixes F6, F7, F8, F9, and F2 at its cheapest).
- Run the DFM checks and time budget (`dfm/plate.py`) as part of generation, so a part arrives at the print session already passing. The lid ledge was found 24 min into its print.
- For any new interface with a bought part, print a **10-minute coupon** first, e.g. one 60 × 60 motor pad with its 4 holes, or a pin-and-bearing seat ring, and fit it on the real object.
- One pad coupon at 06:30 would have exposed the 24 mm pattern before the motor plate (11:19) and the base (20:30) were printed.
- Pair it with a "concept settled?" question before any plate over about an hour. The 4 h 42 min reel plate was obsolete 6 hours later (F9).
- Keep the CAD venv persistent (`~/.venvs/…`), not in a session scratchpad. The one these scripts name is already gone.
