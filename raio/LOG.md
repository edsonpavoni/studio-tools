# raio · log

Newest first. Every live action on the machine is written here with its raw result; the plan's phase table points at these entries.

## 2026-12-01

### 20:18 · brass plate A done (73 min real vs 59 est, 1.24×), "almost cut" → finishing jobs D + E
- A fired 18:56→20:15 (4405 s). Edson: almost through; asked for a cut with less wobble to finish.
- make_plate_brass.py now writes D (10 passes, wobble 0.03/0.015, est 883 s ≈ 18 min real) and E (50 passes, no wobble, est 361 s ≈ 7.5 min real; about the same energy per mm as D). Same geometry, sheet not moved. A/B/C unchanged.
- D loaded on the page. Nothing fired.

### 2026-12-01 18:58 · viberater plate in brass 1.5: jobs A/B/C, plate A loaded

Edson 18:53: "now let's cut the same in brass 1.5mm". `tests/brass-1.5/make_plate_brass.py` reads cravado's plate.svg (v0.10,
read only) and writes three jobs with the studio's verified Brass 1.6 cut (Feb 2026: 50 mm/s 100 % 30 kHz wobble 0.06/0.03,
80 passes, dust blown at the half) and the OW1 brass poem engrave (300 mm/s 100 % 100 ns, 3 passes, 0.03):
A = words + 40/40, B = 40/40, C = 5/5 (repeat if still held). Planner ≈ 59 min each for A and B; the aluminium v0.3 ran
140 s real, ~1.3× its estimate, so ≈ 75 min each, 2½ h for the plate. Also `brass-fast-square.raio`: a 10 mm square with the
copper 1.1 fast recipe (400 mm/s 75 kHz 500 ns wobble 0.30, LOCKED on copper), 20 passes per run (~2–3 min), to see whether
brass 1.5 goes much faster. Plate A loaded.

### 2026-12-01 18:50 · 0.3 mm aluminium on the bed (viberater plate)

Edson: "we are cutting first in the 0.3mm aluminium for testing." On the page today: cravado's viberater plate
(`studio/cravado/projects/viberater/parts/plate/plate.raio`, v0.10, 80 × 25) and slider, 0.3 mm aluminium. Runs 17:47,
17:52 (notes: through in 6 passes at 100 % 800 mm/s 65 kHz 350 ns, wobble 0.15/0.025; words 50 % 1000 mm/s 2 passes
int 0.05), slider 18:13/18:14, 18:20 stopped at 104.9 s, 18:49 paused at 40.7 s then stopped at 41.9 s. No raio recipe for
aluminium yet; the outline has no tabs (the piece drops free), the FR4 lesson says passes after the drop burn it.

## 2026-11-09

### 2026-11-09 12:33 · lens-centre circle loaded

Edson: "send a small circle to raio, so I can measure the center of the lens to the column." `tests/centre/lens-centre.raio`:
a Ø2 mm circle at the field centre (20 %, 1 pass, 1000 mm/s if he fires it for a mark). Loaded. For the disc (BACKLOG 20).

### 2026-11-09 09:05 · disc engraving on hold

ss disc relays Edson (09:04, via ss script): disc engraving waits until the video script is finished; then he works it out
with the disc session. The anodise grid waits for his word. SVG import stays as built.

### 2026-11-09 08:05 · SVG part import (`raio import part.svg`, job/svg.py)

For the disc. Reads the agreed format: mm sizes and viewBox, paths only (M L H V Z, C Q flattened), `tone-N` → fill layer
TONE_N, `line` / open paths → LINE, y flipped (preview reads like the SVG; +y = toward the column = the disc's 12 o'clock
when the part sits unrotated), viewBox centre at the field centre, `<part>.json` kept in `source.part`. Refuses text,
images, transforms, clips, arcs, non-mm sizes, parts over 150. Settings are placeholders (30 % 2000 mm/s int 0.05) until
the anodise recipe. Checked on ss disc's tone patch (51 marks, 65.4 mm², same as their count) and their biggest part
p0_m1 (118 × 117, 770 marks, 4497 mm², planner 81 s per pass at 2000 mm/s, ~2× that real). tests/test_svg.py, 46 pass.

### 2026-11-09 07:47 · ss disc asks: black anodised 5052 parts ≤150 mm

The disc session (artworks/sunrise-sunset/briefs/4-DISC.md): 2 × Ø480 5052-H32 2.0 mm black anodised (SendCutSend) arrive Nov 11,
engrave on the B6 as separate parts ≤150 mm, target Nov 12. Answered: one SVG per part in mm (paths only, `<g id="tone-N">`
per tone, closed = fill) + `<part>.json` placement; raio centres each part. Tone = a fill layer per tone with its own
interval (works today; dot dither not built). Time ≈ 5–10 min per fully covered 140 mm part per pass (planner ~2× short).
Recipe test = a cell grid on the same anodise; disc B's back face near its rim is acceptable, an offcut first. Corner cell
added (no evidence past ±66 mm). Open for Edson: lens axis to column face (Ø480 needs ~240 free around the lens).
raio to build: SVG import (`raio import part.svg`) before Nov 11; the anodise coupon grid.

## 2026-11-05

### 2026-11-05 12:42 · coupon 9 read: Ø1.0 fits at drawn 0.60, recipe updated

Edson 12:40: "Fourth, from top to bottom, so not the last one, but the one before the last, is the best." In his turned
view the cleared square is first, so hole 3 of 4: drawn 0.60. Recipe: `compensation.hole_fit_kerf_mm [[1.0, 0.40]]`
(only Ø1.0 measured; other sizes keep 0.24), `tilt.scale 0.5`. board.py reads both; new test; 44/44 pass. Gambiarra
rebuilt with `--no-load` (inbox .raio/.reply now on the new recipe, not on the page): accepted, est 323 s (the first
cut took 636 s against 331: the planner still runs ~2× short on this board, to fix).

### 2026-11-05 12:35 · coupon 8 read, coupon 9 (snugger) loaded

Edson 12:33: "The third column is much better ... they are all straight, but ... even a little snuggier." So drawn 0.68
(kerf 0.32) beats 0.76 / 0.72, and every stretch row (¼ ½ ¾) goes in straight: `tilt.scale` will be 0.5, the middle of the
straight band. Coupon 9 (`make_dial.py 9`): five places at y +35, stretch ½, a row of Ø1.0 drawn 0.68 / 0.64 / 0.60 / 0.56.

### 2026-11-05 11:15 · coupon 7 read, coupon 8 (snug) loaded

Edson 11:13 on coupon 7: "They are all much better ... a little bit snuggy and also straight ... snug but a little bit loose,
they can be a little bit more snuggy." Straight = the slant is handled; the leftover looseness is the hole size, so coupon 8
crosses size and stretch: `make_dial.py 8`, the same five places mirrored to the strip below the board (y −21..−26), at each
a 3 × 3 of Ø1.0: columns drawn 0.76 / 0.72 / 0.68 (kerf 0.24 / 0.28 / 0.32), rows stretch ¼ / ½ / ¾. Est 40–64 s, loaded.
Answer → `tilt.scale` and the hole kerf (or a separate kerf for header rows if the centre stays right at 0.24).

### 2026-11-05 10:40 · edge holes loose: coupon 7 (slant scale) loaded

Edson 10:35: "all the holes outside the center are way too stretched, so they are loose ... the leg enters very loose."
He can use this board, but the recipe needs fixing. So the full lens-model stretch (1.6·tan(r/210)) overshoots.
`tests/fr4-dial/make_dial.py 7`: Ø1.0 holes (26 of the board's 53) at x −58/−40/0/+40/+58, y 21..31 (the strip above where the
board sat), five per place stretched by 0, ¼, ½, ¾, 1 of the model, hole 1 beside a cleared square. Holes only, est ~24–38 s.
Loaded on the page; Edson frames on scrap and fires. The answer becomes `tilt.scale` in the recipe (board.py multiplies the slant).
`tilt.scale` wired now (1.0 until the coupon says). Side fix: test_job imported trilha's LightBurn writer, which trilha retired
this morning; the writer is kept as `tests/fixtures/lbrn.py` for `raio import`'s tests. 43/43 pass.

### 2026-11-05 10:32 · first gambiarra board cut: meter clean

Edson fired 7dca04c512b8 at 09:43:33, done 09:54:09 (635.7 s against the 330.9 s estimate, ×1.92: the planner runs fast on
this job; pauses, if any, are not in the record). Edson 10:32: "The board is cut. I tested with the multimeter and the
result is beautiful." First real board on recipe v2 + slant stretch + raio-side pad growth. Still to hear: edge legs
upright or leaning (the slant model's check), how the tabs snapped. End photo `logs/raio-mark-2026-11-05_09-54-09-end.jpg`.
BACKLOG 19 (trilha ↔ raio review) can open once Edson calls the boards finished.

### 2026-11-05 05:50 · frame greys out when the laser is off USB

Edson: "If laser is disconnected, the button frame should be ... disabled." Page: frame disabled while RaioEye says laser false (an on red can still be ended), fire likewise, the line under says "The laser is off USB: switch the machine on and frame wakes." Server: /api/frame refuses 409 with the same reason (the page's guard has a backstop). Server not restarted yet: a red was on (strip coupon framing); restart when idle. Backups in scratchpad (*.before-laseroff).

### 2026-11-05 09:36 · gambiarra replaced by Edson's latest

trilha: Edson changed the board; hash 7dca04c512b8 replaces f44fd5725b05 (never fired). `raio board`: accepted, loaded (page was ready/idle). 4 tabs, 37 pads grown (max 0.52, min ring 0.45), 330.7 s. Same 4 x Ø3.2 warnings.

### 2026-11-05 09:28 · gambiarra accepted and loaded

trilha re-dropped (hash f44fd5725b05: art copper now yields to the circuit, ≥0.32 from electrical copper; trilha's build refuses gaps under 0.271 itself). `raio board`: accepted, loaded. 4 tabs at (21.7, 18.1), (39.5, 18.1), (19.4, -18.1), (-19.4, -18.1); 37 pads grown (max 0.52, min ring 0.45); estimate 330 s (holes 63, clear 140, tabs 1, cutout 127). Warnings: 4 x Ø3.2 mounts beyond the proven 1.8. Waiting for Edson's frame + go.

### 2026-11-05 09:25 · gambiarra dropped → refused on one gap

trilha (Edson's go): `job/inbox/gambiarra-2026-11-05.board.json`, hash c0d55c58b696, 139.5 x 36, 53 holes, 80 regions; trilha's LightBurn exporter retired (raio is the only laser route). `raio board`: refused, regions 3 and 18 0.227 apart at (1.89, -16.76)/(1.86, -16.98), floor 0.271; region 18 spans the outline (the long art stroke?). Sent the spot to trilha; nothing loaded.

### 2026-11-05 09:15 · tidy: board route, recipe, docs, tests; raio grows the slanted pads

Edson (08:56): while he adjusts the board, make everything tidy and ready for the next times with trilha; the learnings review goes in the backlog for after the boards. Done:
- `recipes/fr4-1.6-cu35-1s.json` rewritten in one structure (identity, setup, compensation incl. outline_kerf_half 0.105, steps, tabs, tilt, pad_grow, floors, envelope [140 x 40 after the field map], fit_guide, never, legend_bare_face, why, history); numbers unchanged. Backup: scratchpad recipe-v2-before-tidy.json.
- `job/board.py`: docstring says what raio adds; imports at the top; recipe fields; `tabbed()` rewritten by arc length (runs + spans trace the ring once); notes text. Backup: scratchpad board.py.before-tidy.
- trilha (09:00): Edson's rule, trilha sends the true board; it removed its pad stretch. raio now grows each plated hole's pad toward the centre by tilt + 0.05 (tilt >= 0.1; pad copper within 0.8 mm swept and hulled; clipped by 2 x pullback + gap floor to other regions), reply pad_grown_mm / ring_min_mm. Gambiarra (hash 507749005891, scratch copy): accepted, 37 pads grown, max 0.52, min ring 0.45; ~6 min.
- `tests/test_board.py` (11 tests: order, refusals, coupon floor, kerf, slant stretch, pad growth, outline offset + tabs, long board / tabs off, tabbed, islands, recipe); all 43 raio tests OK.
- `BOARD-PROTOCOL.md` rewritten as one spec; README (feature, quick start, folder); READMEs in tests/fr4-dial, fr4-back, fr4-parity; BACKLOG 19 = the post-board review.

### 2026-11-05 08:51 · recipe v2 proven

5bc fired 08:44:20 (139 s). Photo dtmf 08:48:12: every square open. Edson: "All tests have passed. All the cuts have been cut and the holes have more wiggle room now ... I can actually put the electronic leg in them." Recipe v2 `proven_in_raio: true`: clear 3 x 75 %/1500, holes 4 x 70 %/400 w0.10, cutout 5 x 100 %/400 w0.15 with 0.105 outside + 2/4 part-depth tabs (1.0 mm, 3 passes), holes stretched toward the field centre by 1.6 x tan(r/210), floor Ø0.9. Same passes across the field (no zones needed). Energy vs v1: clear 75 %, holes 50 %, cutout 83 % of the passes with a third of the groove. Not yet measured: the stretched-hole fit at the edges (first board will tell).

### 2026-11-05 08:45 · 5b + 5c in one

Edson: "include 5b and 5c in the same pass". fr4-dial-5bc-field: the 18 squares at 5 x 100 % w0.15 (the centre's release). Squares still in after = places needing more; then 1-pass runs on those. Loaded.

### 2026-11-05 08:44 · trilha: gambiarra pads lengthened

trilha: 34 plated pads with stretch > 0.15 lengthened toward the board centre by tilt + 0.05 (hull of pad and itself moved; centre = outline bbox centre, same as board.py). Smallest centre-side ring 0.43 mm against the stretched hole. Dry run on a scratch copy: accepted, hash c64247025cba, only proven-range warnings. C_BULK Ø0.9. Not in the inbox until Edson's go.

### 2026-11-05 08:42 · off-centre holes stretched toward the centre

Edson: holes at the margins "receive the legs just fine, but make the legs a little inclined". Cause: f-theta lens (f 210), beam at ~r/f rad → hole bottom shifted out by 1.6 x tan(r/210): 0.15 @20, 0.31 @40, 0.52 @66 mm. Edson picked option 2: board.py draws each hole as a stadium stretched toward the field centre by that shift (min 0.03), reply per hole tilt_mm / toward_centre / pad_extend_mm; recipe `tilt` {f 210, t 1.6}. Checked: 0 at centre, 0.153 @20, 0.318 @41, 0.526 @67. Model from the lens, not measured yet. Tests OK.

### 2026-11-05 08:36 · coupon 6 + 5a read; 5b loaded

5a: all 18 holes (Ø0.9, 4 passes) show light; no patch left coppery or brown → holes and clear hold out to x ±66, y ±18. Coupon 6 (W x H, triangle top-left = drawing x x y): R1 14.03 x 4.91 (14 x 5), R2 5.00 x 14.05 (5 x 14), R3 10.10 x 9.90 (10 x 10). Errors x +0.03/0/+0.10, y -0.09/+0.05/-0.10: no consistent direction, scatter about ±0.1. Compensation 0.105 holds. The 4c strip's +0.15 width (at y ≈ -38) stays the outlier: position? The field map sizes will say. 5b (18 squares, 4 x 100 % w0.15, 85.9 s) loaded.

### 2026-11-05 08:25 · coupon 6 (direction test) loaded

4c final width (Edson): 7.14 / 7.17. The 3b pieces were thrown away. Edson: rectangles, marked so each piece is known after it falls. Coupon 6 (`make_dial.py 6`): R1 14 x 5 along x (1 dot), R2 5 x 14 along y (2 dots), R3 10 x 10 (3 dots); cleared triangle = each piece's top-left in the drawing; v2 cutout as raio board cuts it (0.105 outside, 2 part-depth tabs); clean copper y 34..48, x -30..10; 35.4 s. Loaded (5a waits).

### 2026-11-05 08:20 · 4c read; size; field map loaded

4c (photos 08:08:10, 08:09:10): whole on its tabs, four pads intact, trace crisp. Size (Edson, away from the tabs): 22.45 long x 7.14/7.15/7.17 wide for 22.50 x 7.00 → long -0.05, short +0.15. Not the groove (the 3b squares were 5.21 both ways): direction or place in the field. Field map (`make_dial.py 5`): 18 cells x ±46/56/66, y -18/0/+18 (the gambiarra's reach), numbered in Edson's turned view (field-map.html). 5a holes Ø0.9 + clear (25.7 s); 5b squares 4 x 100 % w0.15 (85.9 s); 5c one pass per run on what is left. Each square and hole measured W x H after → separates scale (grows outward) from direction (same everywhere). 5a loaded.

### 2026-11-05 08:06 · coupon 4c loaded

Edson: "send the coupon 4 again". 4c = 4b moved 33 mm right on clean copper (x 5..27.5, y -42..-35), same v2 + 2 part-depth tabs, 26.9 s. Loaded.

### 2026-11-05 08:04 · the leg = 0.64 square header pin

Edson: 0.64 side, ~0.8 across the diagonal as measured (theory 0.905, rounded corners). Fits: not in "0.8", snug in "0.9", loose in "1.0" → holes finish at nominal or a few hundredths under at 4 passes; hole_kerf 0.24 stays. Advice to trilha: 0.9 for single legs/pins (snug), 1.0 for multi-pin header rows.

### 2026-11-05 08:02 · coupon 4b read (photos 07:56:35, 07:57:46)

Fired; came out whole on its 2 part-depth tabs, all four pads intact, trace crisp, no floor burn. Leg (Edson, photo order top to bottom = Ø1.2, 1.0, 0.9, 0.8): passes 1.2, 1.0, 0.9; "the third one is the best fit" (0.9); 0.8 does not pass. Same as coupon 2. Strip size, meter and tab break still to come.

### 2026-11-05 07:55 · part-depth tabs

Edson: "make the tabs in a way that we cut 2/3 of the material, and let just 1/3 to be break at the end. So the break is clean, and the copper side is cut by the machine". board.py: tabbed() also returns the tab spans; a TABS layer (CUTOUT settings, round(5 x 0.667) = 3 passes) runs them before the CUTOUT. Recipe tabs: width 1.0 (only a third holds), depth_frac 0.667. Coupon 4b rebuilt (TABS 0.5 s, total 26.9 s), reloaded. Tests OK.

### 2026-11-05 07:33 · hole floor 0.9

trilha: gambiarra takes 4 tabs, no keepout; C_BULK legs 0.8 → 0.9; asks the floor at 0.9. Recipe v2: min_hole_finished 0.9, proven 0.9-1.8 (coupon 2: through at 4 passes, leg tight). Open with Edson: the leg's diameter (sets hole compensation) and the motor wire gauge (18 AWG will not pass 0.9).

### 2026-11-05 07:31 · coupon 4 burned on the floor → tabs; 4b loaded

Coupon 4 (photos dtmf 07:25:23, 07:26:23): released before its last pass, fell, and the remaining passes burned two bands across it on the floor (Edson). Otherwise good: trace and the two middle pads clean, "a little burn in the margins". Edson: "let's go with tabs". board.py `tabbed()`: gaps of width + 2 x kerf_half in the cut, middles of the two longest edges (2 tabs) or 1/3, 2/3 of each (4 tabs, boards >= 40 mm); recipe `tabs` {0.5 mm}, job may override or set false; reply.tabs. Checked: path length = ring - gaps. Coupon 4b: same strip 12 mm lower on clean copper, 2 tabs, 26.7 s. Loaded. Tests OK.

### 2026-11-05 07:23 · every dial job turned 90 deg clockwise on the page

Edson: he turns each drawing 90 deg clockwise before framing (page ↻). Every tests/fr4-dial/*.raio has rotated_deg 270, including coupon 4 already. So photos match the drawing turned clockwise (as read), and the blank sits 100 wide x 150 deep on the bed. Jobs stay built unturned; he turns them, so the field map must be read the same way.

### 2026-11-05 07:22 · cutout → narrow wobble, outline compensated; coupon 4 rebuilt

Back side (photos dtmf 07:13:36, 07:14:02, 07:14:08): wide wobble leaves a white heat ring ~1 mm and rounder, bigger exits; narrow crisper. Edson: the narrow ones "have a sharper edge ... more true to their size". Measured holes, W x H, drawn 5.00: narrow (1,3,5,7) 5.20x5.18, 5.22x5.22, 5.23x5.18, 5.21x5.24 → groove 0.21; wide (2,4,6,8) 5.45x5.49, 5.44x5.46, 5.48x5.52, 5.49x5.54 → groove 0.48; no power trend. Recipe v2 CUTOUT: 5 x 100 %, wobble 0.15/0.04, kerf_half_mm 0.105. board.py: the CUTOUT line is the outline offset outward by kerf_half_mm (mitre corners), reply.compensated.outline_offset. Coupon 4 rebuilt (cut line 22.71 x 7.21 for a 22.50 x 7.00 strip), 27.1 s, loaded. Tests OK.

### 2026-11-05 07:16 · cutout picked; recipe v2 draft; coupon 4 loaded

Photos dtmf 07:11:09 (sooty), 07:12:26 and 07:13:04 (cleaned): soot wipes off; both rows clean-edged; wide wobble cuts a slightly wider groove; 100 % w0.30 cleanest, 70 % shows a faint ring and small blisters. Cutout v2: 3 x 100 %, w0.30/0.04 (v1 6). `recipes/fr4-1.6-cu35-1s.json` → v2 draft (clear 3 x 75, holes 4, cutout 3; proven_in_raio false until coupons 4 + 5); v1 kept as `recipes/fr4-1.6-cu35-1s.v1.json`. board.py: `"origin": "field"` keeps coordinates (coupons placed on a blank). Coupon 4 = the strip through `raio board` with v2, at x -28..-5.5, y -30..-23 (+ BLANK_REF), 30.4 s. Loaded. Tests OK.

### 2026-11-05 07:11 · 3b done: release map

Edson: "7 fell" = H4 (70 %, w0.15) on run 6. Release pass, 400 mm/s / 40 kHz / 200 ns / step 0.04: wobble 0.30 → 100 % 3, 90 % 3 (nudge), 80 % 4, 70 % 4; wobble 0.15 → 100 % 5, 90 % 5, 80 % 5 (nudge), 70 % 6. v1 (100 %, w0.30) used 6 = double what it needs. Edge char from the end photo decides 3 x 100 vs 4 x 70-80.

### 2026-11-05 07:10 · 3b run 5: H1, H2, H3 out

Edson: "now 1 and 3 fell, and 5 fell with a little nudge" = H1 (100 %, w0.15), H2 (90 %), H3 (80 %, nudge) on run 5. H4 (70 %, w0.15) left; reloaded with it alone.

### 2026-11-05 07:09 · 3b run 4: G3, G4 out

Edson: "6 and 8 fell" = G3 (80 %, w0.30), G4 (70 %, w0.30) on run 4. The whole wide-wobble row is out by pass 4 (v1 = 6); none of the narrow row yet. Removed; reloaded with H1-H4.

### 2026-11-05 07:06 · 3b: fallen squares out of the job

Edson reads the coupon as a book in his view (2 columns x 4 rows; right column = wide wobble, rows = 100/90/80/70): 2 = G1 (100 %, w0.30), 4 = G2 (90 %, w0.30). Both released on run 3 (G2 with a nudge). Edson: take them out so their borders are not over-burned by the next passes. G1, G2 removed from fr4-dial-3b-cut.raio; reloaded.

### 2026-11-05 07:03 · 3b run 3

Runs at 06:59:56, 07:00:51, 07:01:20 (18.5 s each). Edson after run 3: "square 2 fell, square 4 fell after a little nudge" (his numbering; mapping to G/H x power read from the end photo).

### 2026-11-05 07:00 · coupon 3 void, 3b loaded

Coupon 3 ran once (06:52:22, 22.2 s): all eight outlines cut clean, none released (photos dtmf 06:55:35, 06:56:10). Edson then moved the blank to clean it, so the pass count is void; and the two rows sat 0.5 mm apart ("so connected to each other"). 3b (`make_dial.py 3b`): same 8 settings, 5 x 5 squares 4 mm apart on fresh copper x 3..35, y 18..32. Rule now: the blank stays put between runs, one photo at the end. Loaded.

### 2026-11-05 06:50 · coupon 2 read (holes); coupon 3 (cutout, pass by pass) loaded

Coupon 2 fired (photo dtmf 06:42:02). Edson: every hole shows light except the 3-pass column (none of its three). With a component leg: Ø0.8 row will not take the leg; Ø0.9 takes it "tight ... feels good"; Ø1.0 takes it "a little loose". Rings intact at every pass count; 3 x 75 clear even and dark. Holes for v2: 4 passes (half of v1's 8) at 70 %/400, wobble 0.10/0.02, drawn d - 0.24 (finished sizes read small at 4 passes: the leg did not fit the 0.8). Coupon 3 (`make_dial.py 3`): 8 squares 6 x 6, wobble 0.30 / 0.15 x power 100/90/80/70, ONE pass per run, fired repeatedly; run number when a square falls = its release pass. Loaded.

### 2026-11-05 06:32 · clear re-picked: 3 x 75

Edson: "the best ones are 5 and 14 for the first bat" = D2 (4 x 55 %) and C4 (3 x 75 %), both ~75 % of v1's energy. Picked 3 x 75 %/1500 (fewer passes, power well above the 45-55 % threshold, margin for the field edges). Coupon 2 rebuilt with CLEAR_3x75 before it ran; reloaded.

### 2026-11-05 06:30 · clear picked (3 x 65); coupon 2 (holes) loaded

1b (photo dtmf 06:23:39) by Edson's meter: only 6 (E3, 1 x 100 %/1000) and 8 (E4, 1 x 100 %/750) isolate, and both are "overburned". All 2-pass fast cells fail (75-85 % at 2000-3000). Edson: best = 5, 9, 10, 13, 14 of coupon 1 (D2 4x55, D3 4x65, C3 3x65, D4 4x75, C4 3x75); B4 (2 x 75) not among them. Clear for v2: C3 = 3 x 65 %/1500 (least energy among his best, 65 % of v1). Coupon 2 (`make_dial.py 2`): holes Ø0.8/0.9/1.0 finished at 3/4/5/6/8 passes, 70 %/400/40k, wobble 0.10/0.02, drawn d - 0.24, surround cleared 3 x 65. x 3..14, y 0.5..14.5. 18.6 s. Loaded.

### 2026-11-05 06:22 · coupon 1 read, 1b loaded

Coupon 1 (photos dtmf 06:16:54, 06:17:56; photo turned 90 deg: rows = power, columns = passes 4..1). Edson's meter: "the 6 black ones worked. 5, 9, 10, 13, 14 and 15" = D2 (4 x 55), D3 (4 x 65), C3 (3 x 65), D4 (4 x 75 = v1), C4 (3 x 75), B4 (2 x 75). 45 % never clears; 1 pass never clears; B3 (2 x 65) half. Cheapest pass: 2 x 75 %/1500 = half v1's energy. Power per pass decides, not passes. 1b (`make_dial.py 1b`): 1 pass 85/100 % at 1500/1000/750, 2 passes 75/85 % at 2000-3000 mm/s, x -31..-1, y 16..28. Loaded.

### 2026-11-05 06:15 · dial coupon 1 (copper clear) loaded

Blank: Qimoo FR4 1.6, 150 x 100 (Edson 06:03), centred in the field, BLANK_REF frame. Edson: test cutting at the margins too; maybe less power in the centre, more passes at the edges. `tests/fr4-dial/make_dial.py 1` → `fr4-dial-1-clear.raio`: 16 cells 6 x 5 (x -31..-1, y -14..13), passes 1-4 x power 45/55/65/75 at 1500/40k/200ns/0.05/+13 deg; each cell two 1.5 pads + 0.30 trace. 17.6 s. Loaded. PLAN coupon 5 rewritten: field map with one-pass cutout runs repeated (release pass per place).

### 2026-11-05 06:08 · recipe v1 proven in raio (electrically)

Edson: "the measures work. So there is no short between the four pins that should have no short and between the traces that had to be shorted, they are shorted ... but it does look like it's burning the board unnecessarily too much". `recipes/fr4-1.6-cu35-1s.json`: proven_in_raio true + raio_parity block. Hole pin fit not yet tried; Ø0.8/0.9 open by eye, floor stays 1.0 until a pin/wire test. Dial-down to v2 per tests/fr4-dial/PLAN.md.

### 2026-11-05 06:05 · strip coupon read; dial-down plan

Strip coupon fr4-strip-1 (fired 05:49:25, 73.8 s, photos dtmf 05:54:40/44/52): released whole, clean edges; all four holes (Ø0.8–1.2) open with intact rings; 0.30 trace clean; clear area browner than the older Source board ("the cave"). Meter and pin checks not yet given. Edson: it worked but is overkill; sacrifice a new board to find the least-energy recipe, and account for centre vs field edges (cutting changes near the margins). Plan: `tests/fr4-dial/PLAN.md` (coupons 1 clear, 2 holes, 3 cutout, 4 combined check, 5 field map at 14 places across ±68 mm).

### 2026-11-05 05:55 · strip parity coupon on the board; trilha's first board job

Edson: a small linear coupon for the scrap (Aug LightBurn coupon board, photos dtmf 05:36/05:37), to check the LightBurn recipe works from raio, and the smallest hole. `tests/fr4-parity/fr4-strip-1` (22.5 x 7): holes Ø0.8 / 0.9 / 1.0 / 1.2 on 1.8 pads at 2.54, a 0.30 drawn trace between two probe pads, full clear, cutout; 56.7 s (cutout 42 s, release pass 6, attend). Board jobs may now carry `"coupon": true` (holes below the floor become warnings). Loaded via `raio board` (first real load through it).
trilha dry-ran the gambiarra board (139.5 x 36, 53 holes, 102 regions): refused for 11 x Ø0.9 + 2 x Ø0.8 holes (floor 1.0; Edson's call, the strip coupon answers it) and min_trace 0.30 read as finished. Fixed: min_trace is the DRAWN width (pullback adds copper); `copper_keep_holes` (enclosed clear islands) subtracted from the regions. Spec updated.

### 2026-11-05 05:45 · board protocol with trilha

Edson (via trilha, 05:29): trilha owns the board, raio owns the laser and the recipe; agree a protocol. Decided: trilha sends a board job (intent, finished sizes, stamped by its verify) to `studio/raio/job/inbox/`; raio holds the recipe (`recipes/fr4-1.6-cu35-1s.json` v1 = trilha's LightBurn-measured set ported: holes 70/400/40k/8 wobble 0.10/0.02 checkerboard, kerf 0.24 on d; clear 75/1500/40k/4 at 0.05 +13°/pass, pullback 0.05/side; cutout 100/400/40k/6 wobble 0.30/0.04, attended), compensates, checks, builds the .raio and answers with `<name>.reply.json`. Spec `BOARD-PROTOCOL.md`. Built `raio board` (`job/board.py`, `cmd_board`, `_busy`: no load while a red or a fire is on). Tested on a sample (accepted) and two bad boards (refused: no stamp; Ø0.6 hole + 0.2 copper gap); 32 unit tests OK. Recipe unproven in raio: parity coupon `tests/fr4-parity/fr4-parity-1` built (95 s), not loaded (strip job is on the board). Backup of raio.py before: scratchpad raio.py.before-board.

## 2026-11-04

### 2026-11-04 10:45 · thick strip job back on the board

Edson: "send to [raio] the previous drawing that we were cutting and making holes on this strip, thicker one". Loaded `artworks/sunrise-sunset/band-bench/parts/proto5/strip-tip-holes.raio` (holes + end cut line, 8 x 25 passes, 31.3 s + 21 s cooling). Coupon C (painted FR4) never ran; it is off the board, file kept.

### 2026-11-04 07:27 · coupon B read, C loaded

B fired 07:21:15 (done). Photo `studio/dtmf/inbox/raio/dtmf-2026-11-04_07-25-33-64b8.jpg`: every cell marks; darker and fuller with longer pulse (rows C/D, 200/350 ns) and more passes (columns 3-4); best C4, D4, B4. Strokes still dotted by the weave; 1.2 mm reads, 0.8 mm just, 0.6 mm blobs. Bare-FR4 best so far: 40 % / 750 mm/s / 75 kHz / 200-350 ns / 4 passes. Coupon C (painted face) loaded, no fire.

### 2026-11-04 07:20 · paint route, coupon C ready

Edson on A: "D1 and C3 are the most legible, but still very far from legible". The glass weave breaks every stroke into dots, so bare FR4 has a floor. Proposed paint-then-ablate (also rub-in fill, or bigger double strokes); Edson painted one board, running B on another scrap. C: `fr4-legend-coupon-C.raio` (`make_coupon.py C`), painted face, power 10/20/35/55 % x speed 500/1000/2000/3000 mm/s, freq = speed/0.01 mm, 100 ns, 1 pass, 7.8 s. Not loaded yet: B stays on the board until it has run.

### 2026-11-04 07:15 · coupon A read, coupon B loaded

Photo `studio/dtmf/inbox/raio/dtmf-2026-11-04_07-10-02-7e05.jpg` (A fired by Edson). Mark is dark brown, not white, and broken into dots along every stroke. Row A (8 %) left nothing; B (15 %) faint, B3/B4 almost gone; C, D readable, D1-D3 the strongest, C4/D4 lighter. Text: 1.2 mm ids read, 0.8 mm just, 0.6 and 0.4 mm lost. Line pairs: 0.30 separate, 0.15/0.20 run together. B: `fr4-legend-coupon-B.raio` (same cell, `make_coupon.py B`): 40 % / 750 mm/s / 75 kHz, rows = pulse 50/100/200/350 ns, columns = passes 1-4. Estimate 20.3 s. Loaded, no fire.

### 2026-11-04 06:55 · FR4 back-face legend coupon A

Edson: engrave the bare green FR4 side (Qimoo FR4 1.6) with very small, sharp text and symbols so parts and polarities are placed right. Web: nothing MOPA-specific for bare FR4; IPC notes 1064 nm heat bleaches uncoated FR4 to near white, CO2 chars it dark; FR4 chars easily. No recipe out there, so a coupon: `tests/fr4-back/fr4-legend-coupon-A.raio` (made by `make_coupon.py`, Hershey single-stroke font). 4 x 4 cells, 54 x 46 mm: power 8/15/25/40 % x speed 250/500/1000/2000 mm/s, freq = speed/0.01 mm, 200 ns, 1 pass. Each cell: id, text 1.2/0.8/0.6/0.4 mm cap, diode, polarised cap, pin-1 dot, line pairs 0.15/0.20/0.30. Estimate 8.8 s. Loaded on the board (no fire). Next: coupon B on pulse width / passes around the winner.

## 2026-10-25

- **2026-10-29 10:36 · cut to size on the hole job.** Edson: "I also want to cut to size on the laser, so Add this line to the actual cut" (screenshot: the TIP_REF end edge). proto5/strip-tip-holes.raio: the end line x=0, y -10.5..+10.5 (0.5 past each edge) added to every HOLES layer after the two holes, so the same 8 x 25 passes (0.254 recipe) cut the strip to length. 31 s per end + 21 s rest. Loaded on the board; nothing fired. Backup in the scratchpad (strip-tip-holes.raio.before-cutline).

- 2026-10-29 08:10 oracle (Edson 08:07): 0.127 doesn't hold its weight, strips now from the 0.254 roll. Loaded proto5/strip-tip-holes.raio again (0.254, 200 passes as 8×25, 3 s rest; strip along +x, end at x=0, holes x 12.5 y ±5). strip-tip-holes-thin(.raio, -test.raio) kept as the record. Ready, not fired.
- 2026-10-29 07:32 oracle (Edson 07:26): all four test pairs good, he picked 60 passes. Made + loaded proto5/strip-tip-holes-thin.raio: same holes/TIP_REF as strip-tip-holes, 0.127 material, 72 passes (60+20 %) as 4×18 with 3 s rest at 2000/100 %/50 kHz/200 ns; est 11 s per end; one end per run, 12 ends. Ready, not fired.
- 2026-10-29 07:40 Edson: the red frame 'is not as quick, so you can't see the entire drawing at once' (2 days). Cause: frame_outline traced every layer's shapes, and the cooling rounds (cool_s, 10-25) repeat the same holes in 8-18 layers: 788 jumps per loop on strip-tip-holes, 1769 on the thin test (notches was 84). Fix: each shape once (deduped), then geom.simplify (Douglas-Peucker, FRAME_TOL_MM 0.05; Ø3.3 circle 48 → 16 points). Now 38 / 141 points. 2 tests added, 32/32 pass. Next frame tap uses it; not yet seen on the machine.
- 2026-10-29 07:30 oracle (Edson 07:15): strips are 0.127 bronze (McMaster 9020K11), need a thin recipe for strip-tip-holes + a test on an offcut first. Made proto5/strip-tip-holes-thin-test.raio: 4 pairs of the real Ø3.3 hole (y ±5) at x 12.5/22.5/32.5/42.5, 60/80/100/120 passes at the 0.254 beam (2000/100 %/50 kHz/200 ns) in 20-pass rounds with 3 s rest, OFFCUT_REF 50×20 frame only; est 61 s. Loaded, ready, not fired. Real run = lowest clean count + ~20 %.
- 2026-10-27 15:00 Edson: header reads 'camera off' while the switch is off; the dot still shows the USB connection (green = plugged in).
- 2026-10-27 14:44 Edson: camera 'turn off' to the bottom (now bottom right) and the feed box to the picture's shape: .cam 4/3 → 16/9 (1280×720), no more black bands.
- 2026-10-27 14:45 Edson: 'a way to turn off the camera, without me having to take out the cable … a small btn … on top of the camera feed'. New cam-off.flag (flags folder): the eye's Live.start refuses, the guard stops a running capture within 1 s, /live.mjpg /snap.jpg /focus.json answer 423, state.json gains off. Board POST /api/camera?on=0|1 sets it. Page: small 'turn off' / 'turn on' on the feed's top-right (in the photos slot and in the live box; the tap does not zoom), feed shows 'camera off'. Both servers restarted under Oraculo; tested with curl: off → 423 on live + snap, state off=true; on → flag gone. The camera was unplugged at the time, so the stop of a running stream is untested on the device. USB power itself cannot be cut from macOS: off = no capture. Backups scratchpad *.before-off / *.before-camoff.
- 2026-10-27 05:53 Edson: '180 again' → /api/rotate?deg=180, rotated_deg 90; strip now runs along +x, end at x=0. Ready.
- 2026-10-27 05:50 Edson: 'our interface should have a rotate drawing, so I could easily rotate it to fit the piece inside the bed. For now, rotate the current drawing 180'. strip-tip-holes (proto3a) turned 180° (backup scratchpad strip-tip-holes.before-rot180.raio). New: model.rotate(job, deg) (points, dots, fill angle; job.rotated_deg keeps the total), `raio rotate <job> <deg>` (turns + loads), board POST /api/rotate?deg=, page button ↻ 90° on the drawing's corner (a quarter clockwise; asleep while red / starting / firing; preview cache key gains rotated_deg). Endpoint tested: 270 then 90 back = identical shapes, 45 refused, refused while red. 3 new tests, 30/30 pass. Not seen in a browser (Chrome extension offline); page script passes node --check.
- 2026-10-27 05:52 Edson (mid-turn): 'rotate 90 CCW the current view'. His frame was on: ended it with /api/stop (frame only, nothing fired), then /api/rotate?deg=90 → rotated_deg 270; strip now runs along −x, end at x=0. Ready; he frames.
- 2026-10-27 04:35 eye :8878 answers http AND https too (oracle, Edson's https standard), so raio on https no longer goes dark. Mixin now lives once in studio/raio/both.py (loads studio/oraculo/both.py by path when it exists, else the cravado copy); board/server.py and cam/cam.py import it. Both restarted under Oraculo; curl 200 on http and https for :8877 and :8878, /live.mjpg streams over https. Backup scratchpad cam.py.before-https.
- 2026-10-27 04:25 board :8877 answers http AND https on the same port (cravado's _BothMixin, imported from studio/oraculo/both.py once it exists, else the inline copy; oracle relaying Edson 'lets make https a standard'). Restarted under Oraculo; curl 200 both ways. Gap: over https the page's EYE = //host:8878 turns into https:8878, which the eye does not serve, so camera/laser state go dark on https until :8878 gets the same mixin (left alone as asked). Backup scratchpad server.py.before-https.
- 21:56 strip-tip-notches turned 180° more (Edson '180 now'): (x,y)→(−x,−y); strip now runs along −y (= 90° CW from the original), key-tooth notch on x=+10, floor-tab notch on x=−10. Loaded, ready; backup scratchpad strip-tip-notches.v4-rot90.raio.
- 21:55 strip-tip-notches rotated 90° CCW at Edson's ask: every shape (x,y)→(−y,x); strip now runs along +y, end at y=0, edges x=±10 (the +y-edge notch is now on x=−10, the floor-tab notch on x=+10). Both notches from the 21:50 change kept. Loaded, ready; backup scratchpad strip-tip-notches.v3-before-rotate.raio.

**16:48 · strip-tip-notches now CUTS with the bronze winner (Edson: "yes. Do it.").** NOTCHES (one notch on the +y edge, as the 16:05 redesign) → NOTCHES_1…8: 2000 mm/s / 100 % / 50 kHz / 200 ns, no wobble, 25 passes each, 3 s rest between = 200 passes. TIP_REF stays frame only, lengthened to 70 mm at 16:57 for aligning the strip. Loaded on the page (not fired). Previous (10× mark) file in the session scratchpad.

**16:30 · r2 fired 16:14:22, done 169.4 s (est 165), 13 lists. Winner: A3_200x_rest.** Edson: "top right is the winner" (as seen on the raio page's job drawing: +x right, +y up → x +22, y +7) = **2000 mm/s / 100 % / 50 kHz / 200 ns, no wobble, ×200 as 8 × 25 passes with 3 s rest**. Recipe written in `studio/B6-Mopa/MATERIAL-SETTINGS.md` (Phosphor bronze C51000, 0.254 shim). The bed camera saw the bed again (end photo `logs/raio-mark-2026-10-25_16-17-11-end.jpg`): its view has +x to the LEFT and row y −7 on TOP (r1's B row reads 32×, 16× burn, 8×, 4× left to right), not what 15:26 assumed from the red. Edson 16:35: the camera sits behind the B6, looking toward him, so the camera picture is the page drawing turned 180° (page top-right = camera bottom-left); confirms the winner is x +22, y +7.

**16:10 · bronze-cut-test-r1 fired 15:49:58, done 244.6 s (est 227.8): the first live multi-list run, all 8 lists + 7 coolings ran.** The bed camera was covered (something orange in front of the lens: all 7 cooling stills and the end photo show only that). Read from Edson's iPhone photo (DtMF 16:06, strip in the vise, +x = down in the photo, row A = right column): A1 ×25, A2 ×50, A3 ×100 outline only; **A4 ×200 through, light orange halo**. Row B: B1 ×4 through, B2 ×8 cut with the slug still in, B3 ×16 through with a large rainbow burn, B4 ×32 through with an orange halo. Edson: "none is perfect, but the bottom right seems to be one of the best" = **A4: 2000 mm/s / 100 % / 50 kHz / 200 ns ×200, no wobble (≈ 3.7 s for a 5 mm square)**.

**16:13 · r2 moved onto the r1 scrap (Edson: "make the cuts on the same scrap, on the parts you did not cut before").** Six squares midway between r1's (x −22/0/+22, y ±7): top ×120, ×150, ×200 in 8 × 25 with 3 s rest; bottom 30 kHz/500 ns ×120, 40 kHz/350 ns ×150, 4000 mm/s/100 kHz ×400. The ×200 repeat and ×175 dropped (no room). ≈ 3 min.

**16:12 · bronze-cut-test-r2 loaded (not fired).** Around A4: row A plain 2000/50k/200 ns ×120, ×150, ×175, and ×200 as 8 × 25 passes with 3 s rest (cool_s inside one cell); row B ×200 repeat, 40 kHz/350 ns ×150, 30 kHz/500 ns ×120, 4000 mm/s/100 kHz ×400. 25 s between cells, 15 lists, ≈ 3.7 min.

**15:55 · Cooling between lists: an official feature (Edson: "a single run can execute multiple cut lists with a cooling pause between them").** A layer's `cool_s` (0…600 s) ends a board list; one go runs every list. Between lists raio drops the laser-enable bit, closes the MO, takes a still named after the cell (`logs/raio-mark-…-coolN-<layer>.jpg`), waits, then arms again exactly as before the first list; every list re-sends its own settings. Each list first waits out a board pause (BUSY drops while paused) before cooling; stop.flag ends the cooling at once; a pause asked during cooling holds the next list. live.json stays `firing` (+ `list`, `lists`, `cooling_until`); the page shows "Cooling · N s · emission off", list k / n, and "then cool N s" per layer. est_s includes the cooling. Fake-board tests: `tests/test_cool.py` (5 tests: segments resend settings, emission off between lists, cancel in cooling, pause in cooling, board pause waited out). Not yet run on the machine.

**15:58 · bronze-cut-test-r1 loaded (not fired).** `artworks/sunrise-sunset/band-bench/parts/proto2/bronze-cut-test-r1.raio`: 90 × 30 scrap of the 0.254 bronze centred on the field (SCRAP_REF, frame only), eight 5 mm squares at 100 %, 25 s cooling after each. Row A (top, y +7) fast plain line 2000 mm/s / 50 kHz / 200 ns, ×25/50/100/200 left to right; row B (bottom, y −7) 1000 mm/s / 65 kHz / 350 ns / wobble 0.15/0.025, ×4/8/16/32. Measured streaming: the 0.15 wobble job ran 221 packets in 4.96 s (≈ 11.4k commands/s, est 3.7 s), so a 0.04 wobble at 2000 mm/s (60k cmd/s planned) cannot be streamed; row A dropped the wobble. Row B plans 13.6k cmd/s: expect it ~20 % slower than its estimate, as the verified wobble jobs were. Total ≈ 3.8 min (175 s of it cooling).

**15:32 · strip-tip-notches 10× (Edson: "mark it more. Way more. 10x").** The 15:29 run (40 % / 300 mm/s / 2 passes, 0.43 s, done) marked too light. NOTCHES now 100 % / 150 mm/s / 4 passes = energy per mm × 10 (power × passes ÷ speed), 30 kHz / 200 ns kept. Loaded on the page (`ready`, 77 commands, est 1.0 s); previous file kept in the session scratchpad. On 0.254 mm bronze this may cut through.

**15:26 · Reference layers join the red frame.** Job `strip-tip-notches` (NOTCHES marks, TIP_REF `output: false` = frame only): the red traced only the two 4 × 5 squares, TIP_REF never showed (camera still: one small square). Cause: `plan.frame_outline` read `run_order(job, include_hidden=False)`, which drops every `output: false` layer. Now those layers are reference layers: they join the frame (contour and box, whatever `--only` says) and are still never planned (plan: 45 commands, NOTCHES only, unchanged). Re-framed from the page API (red only, nothing fired): the stack of stills shows the long TIP_REF edge at y = −10 and the end at x = 0. Side note: `/api/frame` over a red already on answered "did not end" because the old raio took > 6 s to exit (end photo + log); a second tap framed.

## 2026-10-22

**02:11–02:12 · Pause + cancel from the page, three runs** (many-layer job). Paused at 2.3–2.5 s, cancelled while paused: stopped cleanly each time, board idle 0x220, a still at each pause (`logs/raio-mark-2026-10-22_02-1*-pause1.jpg`). The log's `pause_at` shows **all 143 packets were already sent at 2.5 s**: this job sits whole in the board's buffer, so the driver's pause-aware READY wait (streaming during a pause) is still untested; it needs a long job (trilha, 930 packets). Also: on such a job the page's layer/pass (from the last packet sent) runs far ahead of the beam.

**02:00 · Pause from the page, first time.** Paused at 3.2 s, held 32 s, resumed at 35.3 s, cancelled at 39 s; stopped cleanly, emission off. Page fixes after it: progress shown while paused (was "sent 0"), the clock stops during a pause, the end photo in the result.

**01:25 · Pause test 3 passed** (`lmc/pause_test.py --y 24`, `logs/pause-2026-10-22_01-26-02.json`). StopList at 8.0 s → status **0x228** for the whole 5 s hold (laser-enable bit low, MO closed); bit + MO back, RestartList at 13.2 s → **0x224** at once; all 20 lines finished at 45.8 s. Edson: "It works!"

**01:22 · Pause test 2** (`--y 12`). The board resumed (status 0x224 after RestartList) but the test's resume check read the wrong word (GetListStatus word 2 stays 9 in every state) and aborted it 1 s later. The state lives in the status word: 0x08 paused, 0x04 busy (`research/02-protocol.md`).

**01:21 · Pause test 1.** StopList at 8.0 s: the board **drops BUSY while paused**, so the run "ended" 0.2 s later (raio waits for BUSY low) and switched emission off; no resume sent. A pause looks like the end of a job unless the host knows it paused.

**00:29–01:12 · First jobs from the board page** (`tests/ui/many-layers.raio`, 7 layers at 5–8 %, ≈ 17 s): framed (contour) and fired by Edson from the page; done in 22.5 s, cancels clean.

**00:00 · The frame follows the contour** (Edson 23:56: "frame boundaried instead of contour"): every output shape's outline in turn; `--box` keeps the bounding rectangle.

## 2026-10-21

**23:02 · Side-by-side 5b (light fill) passed.** 10 mm square at the centre, 1000 mm/s, 50 %, 40 kHz, 200 ns, 0.05, bidir, 2 passes, +45°/pass; LightBurn on sheet A, raio on sheet B (and the two side by side on one plate). Microscope (Photo Booth 22:59–23:01): **the same matte grey texture, the same faint 45° second-pass lines, the same beaded edge** where the scan lines turn (dots at each line end, both programs). Fill, interval, bidirectional scanning and angle-per-pass match LightBurn. The beaded edge is a refinement for later (laser on/off delays at the turnarounds), shared by both.

**22:52 · Side-by-side 5 (fill), first attempt aborted by Edson.** The copper-engrave recipe (150 mm/s, 100 %, 20 kHz, 350 ns, 0.02, 3 passes) from LightBurn **obliterated the thin aluminium within ~40 s**; Edson stopped it. Replaced by a light fill for the comparison: 1000 mm/s, 50 %, 40 kHz, 200 ns, interval 0.05, bidir, 2 passes, +45°/pass (`tests/sxs/fill-light-*`); this also tests angle-per-pass.

**22:40 · Wobble parity confirmed.** Raio's line with size = radius, same place, beside LightBurn's (Photo Booth 22:40, two shots): **the same width**, the same grey band, raio's a touch more even. With the circle's plan time now 7.5 s against LightBurn's ≈ 7 s, wobble geometry, energy and timing all match. **Side-by-side 1 (wobble) passed.** Every raio wobble cut before 22:29 was half as wide as the recipe intended (none were production jobs).

**22:29 · Correction: LightBurn's wobble size is a RADIUS.** At higher microscope magnification (Photo Booth, 3 shots 22:27–22:28) LightBurn's 0.15 line is about **twice as wide** as raio's two. Raio now uses `r = size` (`job/geom.py`, `WOBBLE_SIZE_IS_RADIUS = True`). Independent check from time: the centred circle now plans at **7.5 s** against LightBurn's ≈ 7 s by stopwatch (was 5.0 s with size = diameter). Confirmation pending: the same line again from raio, same place, under the microscope.

**22:26 · Side-by-side 4 settled under the digital microscope** (Photo Booth on "GENERAL - UVC"). The two wobble lines (raio's marked with a blue dot, LightBurn's beside it), same place, same recipe at 30 %: **the same width** (Edson: "very similar"). So LightBurn's wobble size is a **diameter**, as raio implements it. Wobble geometry and energy match; raio's earlier "hole 10.00" vs LightBurn's "10.00 from an uncalibrated path" was scale, not kerf. **Open: timing.** LightBurn spends ≈ 7 s on the circle against raio's 5 s with the same geometry: per-vertex delays (polygon/corner) LightBurn adds that raio doesn't. Cuts come out the same, so this is speed, not correctness.

**22:08 · Correction to the 21:53 failure.** The "point" Edson saw was the **autofocus sensor's own red dot** (always on, off-centre), not a frozen galvo. So at 21:53–22:00 **the source emitted nothing: no red pilot, no laser**, while the board answered normally (fiber word still 0x0041). A key power cycle restored both (22:06). Cause still unproven: hub disturbance at ~21:50 vs a source state the board does not report. Lesson for raio: the board's status cannot prove emission; the camera (or the operator) must see the red before a job. The sensor dot must not be mistaken for the pilot.

**21:53–21:58 · FAILURE: job reported done, nothing emitted.** The wobble-line rerun (21:53, `logs/raio-mark-2026-10-21_21-53-26.json`) and the 100 % check preview (21:57): the board accepted the lists and reported idle, but **Edson saw no red pilot and no laser**. Board "done" only means the list was consumed; it never proves emission. Coincides with the microscope going into the USB hub (the bed camera dropped off the tree at the same time). Edson (21:59): **the red shows only as a point, not the line**: the pilot is on but the galvos are not moving. Probe 21:59: all words identical to the known-good ones (version 8421/0220, port 0xC012, fiber 0x0041, galvo 8000/8000). 22:00 `frame_test.py rect` (the afternoon's proven 50×20): **still a point**. So the galvos stopped following, with the board unaware: machine side (galvo power / XY2-100 link) suspected, starting around the USB-hub disturbance. **22:06 after a key power cycle + 12 s: `frame_test.py rect` draws the rectangle again** (seen on RaioEye, `~/Library/Caches/raio/snaps-raio/diag-rect2.jpg`). The stuck state lived in the machine and a power cycle cleared it. Cause not proven. Suspects: (a) the USB hub disturbance at ~21:50 (microscope in, camera out) glitching the board's galvo output while USB stayed up; (b) the stop-flag abort at 21:51, though the identical stop at 21:35 was followed by a good mark at 21:37, which argues against it. Rule until known: after any stop, abort or USB disturbance, raio checks with a short red rectangle before a job, and the operator confirms it moves.

**21:34–21:39 · Side-by-side 4: wobble LINE as a mark (`tests/sxs/wobble-line-*`).** 20 mm line, 30 %, 800 mm/s, 65 kHz, 350 ns, wobble 0.15/0.025, 1 pass, same position (+6 mm toward the column), sheet shifted between programs (Edson's rule). Fixing trilha's `lbrn.py` on the way: open paths need `L0 1…` prim lists (a bare `L` showed only the first point in LightBurn). Raio: 0.66 s, planned extent 20.35 mm (calibrated 20.21 + wobble 0.15). **Lengths by caliper: LightBurn 20.1, raio 19.9.** Not decisive: at 30 % one pass the wobble's outer loops at the ends are faint, so the visible length underestimates the path (raio's should be the longer one). The decisive number is the **line width** under the loupe: ___ (LightBurn) vs ___ (raio).

**21:13 · Side-by-side 3: the centred wobble circle again, raio with the calibration applied in the planner.** Board time 5.00 s; **Edson's stopwatch 5 s** (LightBurn's same job: ≈ 7 s by the same stopwatch, twice). So the 2 s are real: LightBurn spends more time on this circle than raio at the same nominal settings (corner/polygon delays per vertex, a denser wobble, or slower jumps). **Hole diameter: 10.00 exactly** (Edson, 21:15). So raio's calibrated 10.00 path gives a 10.00 hole, while LightBurn's 9.89 path gave a 10.00 hole: LightBurn's kerf is ≈ 0.11 wider across the diameter, and LightBurn's extra 2 s (7 vs 5) matches a wobble loop twice as long. **Hypothesis: LightBurn's wobble size is the RADIUS; raio used it as the diameter.** Slugs found (mixed up): **10.00 and 9.84** (21:21). Inconclusive: a 10.00 slug against a 10.00 hole is a zero kerf, so the caliper on thin-sheet cut-outs is within melt/recast noise at this level. The solid fact stays the time (7 vs 5 s). Next: wobble width measured on a MARK, not a cut: 20 mm lines at 30 %, one pass, same wobble, both programs, loupe on the line width (≈ 0.2 if size = diameter, ≈ 0.35 if radius).

**21:04 · Side-by-side 2: wobble circle at the FIELD CENTRE, different sheets (`tests/sxs/wobble-centre-*`).** Edson's protocol: same place for both programs (edge-of-field cuts differ), sheet A for LightBurn, sheet B for raio. Same recipe as 20:55. LightBurn on sheet A: done (time ___). Raio on sheet B: **4.97 s**, GO from the board page, end photo `logs/raio-mark-2026-10-21_21-04-09-end.jpg`. End photo: the same plate shifted between runs; **both centre circles are dark discs (through-cuts), LightBurn's and raio's alike**, next to run 1's pair (one faint ring, one dark disc). Reading: at the same place the two programs give the same result; run 1's faint ring was the position (12 mm toward the operator: plate height/tilt), not the program. Edson (21:08): LightBurn ≈ 7 s again by stopwatch (raio 4.97 s by the board's clock; to be stopwatched the same way). **Diameters: LightBurn 10.00, raio 9.89.** 9.89 = 10 × 0.989: **raio's planner (`job/plan.py` Galvo) did not apply the per-axis calibration** (added to the driver after the planner was written); fixed 21:10: the planner reads `lmc/calibration.json` like the driver and `_check_driver` compares the scales too. Both readings are **holes** (Edson, 21:12). Expected after the calibration fix: raio's hole ≈ 10.11 if the kerfs are equal; short of that = raio's wobble narrower than LightBurn's (size semantics). Rerun pending (machine off for the noise).

**20:55 · Phase 1, side-by-side 1: wobble circle (`tests/sxs/wobble-circle-*`).** Ø10 circle, aluminium cut recipe (800 mm/s, 100 %, 65 kHz, 350 ns, wobble 0.15 size / 0.025 step, 5 passes). **LightBurn** (circle 12 mm toward the column): Edson's stopwatch ≈ 7 s. **Raio** (circle 12 mm toward the operator; its own importer + planner, 221 packets, wobble as a circle of diameter 0.15 advancing 0.025 per turn, speed along the loop): **4.96 s**, fired by the **GO button on the board page**, first use (go at 20:54:57), end photo saved. So LightBurn's speed also runs along the loop (advance semantics would have been ≈ 0.2 s); the remaining 7 vs 5 s gap is either corner delays per vertex or a denser wobble in LightBurn. End photo (`logs/raio-mark-2026-10-21_20-55-03-end.jpg`, RaioEye now overhead): **the two circles differ hugely: one is a faint thin ring, the other a solid dark disc (a through-cut hole, or a fully covered disc)**. Which is which and the caliper readings: ___ (Edson).

**20:02 · Phase 0.10 calibration square on aluminium (`mark_test.py square --len 80`, 100 %, 20 kHz, 200 ns, 100 mm/s, 3 passes, 12.3 s).** Centred on the field, LightBurn frame, `jcz15.cor`. Field setting 157.5 mm (416.095 units/mm). Expected: 80.00 if the field is right, 76.19 if the true field is 150; true field = 157.5 × measured / 80. **Caliper: 79 (Edson, 20:04)** → field ≈ 155.5 mm, parts 1.2 % small today (also under LightBurn, same field setting). **20:08 repeat on a new sheet, one pass, 100 %, 50 mm/s, 8.2 s** (so the plate does not warp): **readings: x (left-right) 79.15, y (front-back, "parallel with the head") 78.90.** → scale_x 1.010739, scale_y 1.013942 written to `lmc/calibration.json` and applied in `LMC.mm()` (20:12). **20:14 verification square** with the calibration, same recipe, 20 mm toward the column: **readings: 80 × 80 (Edson, 20:16). Calibration confirmed; raio cuts true size. Phase 0 complete.** True galvo reach: 157.5/1.0107 = 155.8 mm (x) × 157.5/1.0139 = 155.3 mm (y); working field stays 150 × 150.

**19:55 · Start-up value parity (reading, no machine action).** This machine's EZCAD config (`markcfg7`): LASERTYPE=3 (fiber), fiber sub-type `m_nIPGSerialNo=7`, open-MO delay 8 ms, ENPWMOUT=1 with 1 kHz–4 MHz, **tickle ENPWMTICK=1, PWMTICKPERIOD=5000, PWMTICKPULSEWIDTH=1**, **FPK=40** (ENFPK=1), power map identity (10…100 → 10…100), analog power off, IPG tickle off. LightBurn's device settings agree: tickle 5 kHz / 1 µs, open-MO 8000 µs, PWM enabled, Q-pulse enabled, on/off/poly/end 300/100/100/300, jump 4000 mm/s, jump delay 500 µs. **Raio's init today** (meerk40t/Balor defaults from a Raycus capture): SetStandby(2000, 20), FPK 200, PWM 125/125. Those two differences (tickle words, FPK) are the only start-up suspects if LightBurn marks the card at 70 % and raio does not. `RAIO_INIT=ezcad` now selects (5000, 1) / 40 for an A/B. Power scaling (12-bit, 0xFFF) and frequency/pulse encodings are the same in both drivers.

**19:47 · Phase 0.10 calibration square (`mark_test.py square`, mark-…19-47-09).** 100 mm square centred on the field, on cardboard (autofocused), 15 %, 500 mm/s, 20 kHz, 200 ns, one pass, 1.1 s. Marked with the LightBurn frame and `jcz15.cor`. Result: **nothing on the card** at 15 %/500 mm/s (19:47), **nothing** at 40 %/300 (19:48), **laser seen but no mark** at 70 %/200 (19:50), refocused and repeated at 70 % (19:51, mark-…). **19:58: LightBurn, same square, same card, same settings (`tests/square100-p70-s200-lightburn.lbrn2`): "the exact same thing", nothing.** The card does not take 1064 nm at that dose from either program; raio's output is not weaker than LightBurn's. The calibration square moves to the aluminium plate at 100 % (80 mm, the plate's size). Field setting under test: 157.5 mm (416.095 units/mm). If the square measures 100.0 the field is right; if it measures ~95.2 the true field is 150; anything else gives the scale directly (true = 157.5 × measured/100).

**19:42 · E-stop test at idle.** USB watcher at 5 Hz (`~/Library/Caches/raio/usbwatch.log`): the LMC board left the USB tree the instant the E-stop was pressed (camera stayed). Edson: "everything goes down: the LED on the head, the screen on the back of the head and the fans." **The E-stop cuts the machine's main power**: board, source, lift, fans. It is a complete stop independent of the Mac; whatever list the board held dies with it. Recovery: release, key off/on; the board re-enumerates (confirmed below).

**19:12 · Phase 0.8 settled: pulse width is in NANOSECONDS, vendor layout `[0x8026, 0, ns]` (mark-…19-11-58; IMG_8043).** Three raio squares under LightBurn's 200 ns square, values 4 / 12 / 200 at 100 %, 20 kHz, 100 mm/s, 20 passes: only the **rightmost (200)** marked, and it matches LightBurn's squares. 4 ns and 12 ns are weak at 20 kHz (as LightBurn's own 4 ns square was). The earlier "4 marks, 200 doesn't" and the index/tick hypotheses were artefacts of the rotated frame (raio's rows ran front-to-back, so left/right were misattributed) plus aluminium's non-monotonic response. Everything since 17:53 is consistent with ns. **Confirmed by Edson 19:16 with the red on it: the marked square is the value-200 one.** Phase 0.8 closed.

**19:04–19:10 · Side-by-side rows, two attempts.** 19:04 (first single-process preview→go run): the list ran ~20 s but **nothing marked and Edson saw no laser**; suspect: no re-initialisation between a minute of red-light lists and the mark (every marking run so far had a fresh `init()` right before firing). Fix: `init()` again on the go. 19:10 rerun (values 1,2,4,7,10, 20 passes, y 13.25): **Edson saw the laser, "extremely dim, weak"**; LightBurn's row above (50…500 ns) had marked strongly. All five dim alike → consistent with value = **index** into the source's pulse table (1,2,4,7,10 → 4, 6, 12, 45, 80 ns, all weak at 20 kHz), not with 50 ns ticks. Next: three squares under LightBurn's 200 ns square with values 4 / 12 / 200.

**19:04 · Phase 0.8 side by side, rows (`pwrow` 1,2,4,7,10 vs LightBurn 50/100/200/350/500 ns; mark-…19-04-22; LightBurn file `tests/pw-row-lightburn.lbrn2`).** LightBurn's five squares all marked as outlines (IMG_8042). Raio's first red preview came out **perpendicular** to LightBurn's row: raio's identity mapping is rotated 90° from LightBurn's picture of the bed. With `--swap` the red row was parallel and sat 8 mm below LightBurn's as intended → **raio's frame is now LightBurn's frame by default** (`lmc.py`: swap=True, no flips; mm relative to the field centre; LightBurn's own files use a bottom-left origin on the 157.5 workspace, +78.75 on both axes, `tests/lbrn_pwrow.py`). The 17:24 "identity" reading of the L was therefore wrong by a quarter turn; the L's long arm must have run front-back. Fired on Edson's go (go.flag flow, first use). Comparison photo pending.

**18:34 · Phase 0.8 side by side with LightBurn (IMG_8041).** LightBurn 2.1.00 opened from the terminal (`open -a LightBurn`; Edson had reported it not opening since the week before; an update prompt to 2.2.00 was declined: released after the licence's expiry). Edson marked two 5 mm squares in LightBurn on the same aluminium: 100 %, 100 mm/s, 20 kHz, 20 passes, Q-pulse 4 ns and 200 ns. **LightBurn's 200 ns square is a clear dark outline; its 4 ns square is invisible.** Raio's earlier pair: value 4 clear, value 200 invisible. So raio's value ≠ ns. **Hypothesis: the 0x8026 value is in 50 ns ticks** (the board's clock; QSwitchPeriod uses the same unit): 4 = 200 ns. Row 1 then reads 1 = 50 ns faint, 2 = 100 outline, 4 = 200, 8 = 400, 12 = 600 → clamped 500 solid, 16 = 800 off the table. The 40-pass row at y −28 was likely near the plate's curled edge (out of focus). Confirmation: LightBurn row 50/100/200/350/500 ns vs raio 1/2/4/7/10, in focus, same plate.

**18:19 · Phase 0.8 row at 40 passes (`pwrow` 0…15 + markers, y −28, scale 0.8; mark-…18-19-13; photo IMG_8040).** Read from the circle (index 0 end): circle faint outline (marker sent at value 12), square 0 **solid dark**, squares 1 and 2 faint outlines, 3–15 nothing visible, triangle (value 12) not visible. Earlier rows: 1,2,4,8,12,16,50… at 20 passes → first four outlined and growing, "12" solid, "16" faint, rest nothing (IMG_8037); the two-square test → "4" dark, "200" invisible (IMG_8036); the 10-pass 0…15 rows → one square visible. **No consistent monotonic reading on aluminium.** Working hypothesis: aluminium's response is not monotonic in energy (short pulses oxidise dark, long pulses melt bright, heavy passes burn dark back to bright), so this material cannot read the pulse-width encoding. Still open: value = ns (vendor DLL reading) vs index (physical reading of IMG_8037). Decision: redo the row on brass/copper/steel, and/or side by side with LightBurn at known settings.

**18:00–18:12 · Phase 0.8 index rows (`mark_test.py pwrow`).** 18:00: 16 squares, values 0…15, 10 passes (log mark-…18-00-44). 18:04: same with a circle before index 0 and a triangle after 15 (index 12 for the markers), at y = −14 (mark-…18-04-38). 18:05 **Edson's rule: red preview first, the laser only after his go for that job** (scripts now preview-only without `--go`). 18:09–18:11: preview of the row at y = +14, Edson asked for 20 % smaller (`--scale 0.8`), preview again, his "fire" → marked (mark-…18-11-47). Photos pending. Driver fixes today: USB lock, read-timeout resync + drain on connect (a stale reply had shifted the state read by one at 18:04), the camera session's `armed.flag` written with the laser-enable bit.

**17:57 · Phase 0.8 pulse-width row (`mark_test.py pwrow`, `logs/mark-2026-10-21_17-57-27.json`).** Eleven 5 mm squares, values 1, 2, 4, 8, 12, 16, 50, 100, 200, 350, 500 left→right, 100 %, 20 kHz, 100 mm/s, 20 passes each, vendor layout `[0x8026, 0, value]`. Photo IMG_8037 (row vertical in the shot): four outlined squares of growing strength, a **fifth dark and solid**, a sixth faint, **nothing after**. Reading: the value is an **index into the source's pulse table**, not nanoseconds. With the usual JPT M7 table (2, 4, 6, 8, 12, 20, 30, 45, 60, 80, 100, 150, 200, 250, 350, 500 ns), index 12 = 200 ns (the solid one), 16 = off the end, ≥ 50 = nothing. Orientation confirmation from Edson pending; the exact table (and whether the index is 0- or 1-based) to be pinned by a 0…15 row and by comparing with a LightBurn-marked reference.

**17:53–17:55 · Phase 0.8 pulse-width squares (`mark_test.py squares`, logs mark-…17-53-16 and 17-54-19).** Aluminium scrap, vendor layout `[0x8026, 0, value]`. Run 1 at 60 %, 20 kHz, 100 mm/s, 5 passes: nothing clear. Run 2 at 100 %, 20 kHz, 100 mm/s, 20 passes: **the left square (value 4) marked clearly; the right square (value 200) is invisible** (IMG_8036). So the command is honoured in the vendor layout (the squares differ), but 4 marks and 200 does not: backwards for nanoseconds. Hypothesis: this board revision reads the value as an **index into the source's pulse table** (EZCAD sub-type 6, "IsBoardSupportFun(0x12)" boards), so 200 is off the table. Next: a row of 11 values (`pwrow`).

**17:46 · Phase 0.9 USB-pull test, run 1 (`lmc/usbpull_test.py`).** Square × 150 loops at 30 %, six list packets streamed (first multi-packet job: streaming worked). Edson pulled the USB at the Mac end **33.5 s** into the job; raio saw `[Errno 5] Input/Output Error` at once. The script's reconnect failed on a stale libusb handle (fixed: retry opening until it succeeds), so the board's state after the pull was not read in this run. **At the pull the laser kept marking** (Edson, 17:46: "the laser is still going on"): the board executes its buffered list without the host, until the list ends or the E-stop. **Decision (Edson, 17:50): raio sends the whole job like LightBurn; the E-stop is the backstop; raio is not made far safer than the standard software.**

**17:42 · Phase 0.7 abort test (`mark_test.py abort`, `logs/mark-2026-10-21_17-41-58.json`).** 30 mm square × 40 loops at 30 %, 200 mm/s, 30 kHz, 200 ns on the aluminium scrap (≈ 24 s of work). `abort()` (StopExecute → MO off → ResetList → dummy list → SetEndOfList → ExecuteList → safe_idle → wait !BUSY → GotoXY centre) sent from a second thread at 20.0 s: **board idle 0.007 s later**; after: status 0x0220, fiber 0x0041, output port 0. Edson's visual confirmation that marking stopped mid-pattern: pending. Driver note: the abort ran on the same USB pipe as the status polling without a lock; it worked, but the phase-1 driver serialises every command with a lock (added to `lmc.py` now).

**17:38 · Phase 0.7 first mark (`lmc/mark_test.py line`, `logs/mark-2026-10-21_17-38-12.json`).** Edson at the E-stop, goggles, scrap steel autofocused, air + extraction on. Red frame 5 s, pause 3 s, then one 1 mm line at the centre: 10 %, 500 mm/s, 30 kHz, 200 ns (vendor pulse-width layout), MO opened inside the list with the 8 ms wait, LightBurn's timings (on −300, off 100, poly 100 µs). List ran in 0.017 s; after: status 0x0220 (READY, not BUSY), fiber word 0x0041, input word 0xC012, output port 0. **No visible mark (the scrap was aluminium, not steel).** 17:39 second run: 10 mm, 30 %, 200 mm/s, list 0.093 s: **Edson saw the red preview and then a very quick laser pass at the same place as the red line; no mark on the aluminium** (30 % single pass on Al is below its threshold; the locked Al recipes run 100 %). **The laser fires from raio, and where the frame says.** 17:40 third run with meerk40t's sequence (enable bit immediate → MO open immediate 0x33 → in-list DelayTime 800 + WritePort(bits) → settings → path with 0x8021 kept): identical behaviour; kept as the standard sequence (`mark_test.py fire()`).

**17:09–17:24 · Phase 0.4 red-light framing (`lmc/frame_test.py`).** `init()` with `jcz15.cor` (0.4 s, 4225 correction lines), then red lists at 3000 mm/s. Rectangle 50 × 20: Edson sees a rectangle (not the forum's single line). L: measured **40 × 20 mm** on the plate (scale right: 416.095 units/mm with the correction table). Video IMG_8034.MOV: corner at the field centre, **long arm to the operator's right, short arm away from the operator toward the column**. Mapping = identity (no swap, no flips): drawing +x = machine right, +y = machine back. Confirmation of the short arm pending from Edson. **17:29 · Phase 0.5:** square at ±70 mm (140 mm) traced three times; Edson: straight, about 140, fits the bed clear of the vise (video IMG_8035.MOV). Edson adds that large cuts in LightBurn showed slightly warped borders; note that LightBurn's correction-file path on this Mac is broken (`02-protocol.md` §4.5), so raio with `jcz15.cor` may already be straighter. The 100 mm cut square (0.10) measures it; a measured-grid calibration on top of the .cor is the upgrade (backlog).

**17:10–17:17 · Lift froze, then cleared.** After the first red frame (17:09) the column would not move from the panel. Reseat of the Type-C + key power cycle brought it back. Isolation with `lmc/lift_probe.py`, panel tested after each: read-only queries → moves; WritePort(0) → moves; 0x3A (vendor DisableZ) → moves; 0x39 (EnableZ) → moves; the full `init()` + a 3 s red list → moves. Nothing the board sends freezes the lift. Conclusion: the lift's controller latched when its Type-C was unplugged and replugged for the 16:31 photos (hot-plug brown-out), and only a power cycle clears that. Rule: never hot-plug the column cable; power-cycle after any reconnection.

**16:36–16:38 · Phase 0.6 axis test (`lmc/axis_test.py`, `logs/axis-2026-10-21_16-36-42/50/37-54/38-03.json`).** Laser on, MO closed, laser bit low, Rotary port empty, Edson at the E-stop. Four runs: axis 0 and axis 1, first 50 pulses at 200 pps (0.32 s each way), then 200 pulses at 100 pps (2.05 s each way). The board accepted every move, counted to the target and back, and cleared the AXIS bit on time: the axis channel works at the protocol level. **Column: no movement on any run (Edson, 16:40).** Conclusion: the lift (stepper + sensor + touch panel) is its own controller, powered through the Type-C from the base; the board's two axis channels do not reach it. Z path A is closed. Next: map the Type-C pins (24 V? base Up/Down button lines?), ask ComMarker for the lift protocol, and the Rotary-port table as the fallback that depends on no one. Rotary port not instrumented (no LED/meter), so whether it pulsed is unknown.

**16:33 · Phase 0.2 pedal poll (`probe.py --poll 30`, `logs/probe-2026-10-21_16-33-40.json`).** Input word stayed 0xC012 for 30 s. No pedal is connected: the back-panel Pedal socket is empty (IMG_8020). The pedal bit stays unmapped until a pedal is plugged in; under raio a pedal does nothing anyway (raio does not implement pedal start).

**16:32 · Phase 0.1 probe, read-only (`lmc/probe.py`, `logs/probe-2026-10-21_16-32-24.json`).** Laser on, LightBurn and ComMarker Studio closed. Board "USBLMCV4" BJJCZ, serial string 20200507.

| Query | Reply (8 bytes) | Reading |
|---|---|---|
| GetSerialNo 0x09 | `0000 0700 0600 2002` | words 0007 / 0006 |
| GetVersion 0x07 | `0000 2184 0900 2002` | **signature 0000218409002002**. The forum's unrecognised B6 is `…2384…`; Balor's LMCV4-FIBER-M is `…024c…`. Ours is a sibling revision of the forum board (w1 0x8421 vs 0x8423). LightBurn 2.1.00 drives it today, so the opcodes hold; framing must still be checked in 0.4 |
| GetListStatus 0x0A | `0100 2184 0900 2002` | w0 = 1 |
| ReadPort 0x25 | `0000 12c0 0000 2002` | idle input word **0xC012** |
| GetPositionXY 0x0C | `0000 0080 0080 2002` | galvo parked at centre (0x8000, 0x8000) |
| GetAxisPos 0 / 1 | `0000 0000 0000 2002` | both axes at 0 pulses |
| Fiber_GetStMO_AP 0x34 | `0000 4100 0000 2002` | source status word 0x0041 |
| GetMarkCount 0x2D | `0000 0000 0000 2002` | 0 |

Status word w3 = 0x0220 throughout: READY set, BUSY clear, AXIS clear. Three-second watch: stable.

**16:31 · Phase 0.3 photos (Edson, `~/Downloads/IMG_8020–8026`).** Back panel of the base, left to right: **Power** (DC barrel), two fans, **Rotary** (4-pin aviation, empty), **Pedal** (2-pin aviation, empty), the corrugated conduit to the head (fiber + galvo cables), **Enclosure** (2-pin aviation, empty), **Type-C** (occupied), **Data** (USB-B, to the Mac). The column has a single **Type-C socket at its foot** and two round fasteners below it; one Type-C cable runs from there to the base's Type-C port. So the column's power and control come from inside the base, where the USB board and the source live. That keeps Z path A (column on the board's axis channel) open: phase 0.6 decides. The Rotary port being a 4-pin aviation socket matches the R5 note (pulse, dir, +24 V, ground, pinout still unmapped). Laser source label not visible from outside; not read.

**16:24 · ComMarker Studio for Mac tested.** Opens after clearing quarantine (unsigned). Device settings password `123456`. Laser dialog preset 20–200 kHz / 1–99 ns (Omni X source). "Test laser" → "Device is invalid [Error 0x10000021]": the app only opens USB 04B4:1004 and 7580:0101. Dead end for the B6, confirmed by ComMarker's own compatibility note (Studio = Gen-X machines only).

**16:19 · Phase 0.0 descriptors.** USB 9588:9899, bcdDevice 0x0005, high speed, interface 0 class 0xFF, bulk EP 0x01 out / 0x81 in / 0x02 out / 0x88 in, 512 B, no kernel driver, through the Satechi hub. pyusb in `~/.venvs/raio` sees it.
