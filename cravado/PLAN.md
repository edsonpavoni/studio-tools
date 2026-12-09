# cravado · the plan

> **2026-10-21, 14:00:** Phase 0 reorganized: home, the shelf of studio parts (flag = a low dimension that touches something and is not measured), assemblies in cravado's format with versions by snapshot, and the one viewer (`VIZ.md`) every session embeds. Names (Edson): *studio parts* (bought, on the shelf) and *parts* (a project's own, in its assembly). The gate is for fabrication: print, cut, engrave.

*cravado* (pt): nailed, fitted exactly. The studio tool for designing parts and assemblies with a Claude session, step by step, visually, with Edson's caliper as the source of truth. Written 2026-10-20, 23:30, from three research reports in `research/`.

**Goal:** perfect parts. No part leaves for the printer until every place where it touches something else has been measured on the real object, shown to Edson with its size, and checked for fit.

---

## 1. What the last two days taught

The audit (`research/1-failures-oct-19-20.md`) read every CAD session, the print session, the scripts and the slice folders of Oct 18–20. Ten failures reached Edson or the printer. The two that cost most share one root.

- **The motor was never checked against the real motor.** The session fetched the drawing of the wrong product (Roller485, not Roller485 Lite), modelled it 40 mm tall when it is 30, and read the four Ø2.6 points on a 24 mm square as "M3 mounting holes". They are the housing's own screws. The motor mounts through the Ø4.85 corner holes on 32 mm. Two parts printed on the wrong pattern. Edson, 22:08: *"the base is also wrong. Since that 4 holes you put to fix the motor, are not really threated. The outside holes are the ones we use."*
- **"It fits" was said three times with no check.** 16:01, 20:44, 21:24. None was computed or measured. The last one came minutes after Edson had said the motor was wrong.
- **Sizes reached Edson only as prose in chat.** The viewer has no dimensions, no section, no measuring. He caught the 8 mm tower by eye after the fact. The session: *"I picked 8 mm by guess."*
- **No number carries its source.** Constants like `M_BASE_SQ = 24` flowed across three part families by import. Two folders still hold the old, wrong motor model.
- **Edson took no caliper reading in two days.** The review agent asked for one at 06:22. Nobody asked Edson. A caliper is still a "?" on the buy checklist.
- **The CAD environment lived in a session's temp folder and is gone.** Every script's "Run:" line points to a venv that no longer exists.

What worked: the review agent, the print session and the new DFM gate caught almost everything *inside* the geometry or the slicer. Nothing caught how a printed part meets a bought part. Only Edson did, with the motor in his hand.

About 7 hours of printer time went to parts that were obsolete or wrong. One 3-minute flat coupon laid on the motor at 06:30 would have exposed the whole hole error.

| Root cause (primary) | Count |
|---|---|
| Wrong product variant, or a drawing feature misread | 2 (the costly ones) |
| Print time, orientation, DFM | 3 |
| Fit claimed without a check | 1 |
| Clearance arithmetic wrong (0.15 "all round" was 0.075 per side) | 1 |
| Edson's intent misread (1 mm tower became 8, then 2) | 1 |
| Printed before the concept settled (the 4 h 42 reel plate) | 1 |
| Specs drifting between files and copies | 1 |

---

## 2. Decisions

| What | Decision | Why |
|---|---|---|
| Kernel | **build123d 0.13** on OCCT (exact B-rep). CadQuery is the runner-up. trimesh/manifold stay only as a mesh cross-check | Tested on this Mac: pip/uv wheels on arm64, 0.3 s per part, exact fillets, STEP out, and above all **it can measure its own solids**: face radius, face-to-face distance, interference volume. A mesh can't promise an Ø18.10 bore is a cylinder of r 9.05 |
| Python | `~/.venvs/cravado`, Python 3.12 via uv, never a scratchpad | The old venv is gone. 3.14 has no OCP wheels yet |
| Viewer | three-cad-viewer / `ocp_viewer` on localhost, inside cravado's black page | Clip planes, exploded view, exact measuring, and `save_screenshot` so the session sees what Edson sees |
| Drawings | one dimensioned SVG **per interface**, not per part, labels taken from the model's own edges, source tag beside every number, printable 1:1 | No open tool auto-dimensions. We already know which dimensions matter: the ones where things touch |
| Fits | one small table, `printer/p2s-pla.json`, keyed by printer + filament + feature type + orientation, one convention (diametral), filled from coupons Edson prints once per filament | Internet numbers mix per-side and diameter. Bambu's own example: an M6 hole prints 5.66 |
| Bought parts | `parts/<vendor>-<sku>/` with the source files, an interface model in build123d, `measurements.json`, and a status `assumed → datasheet → caliper-verified → coupon-verified`. Only caliper-verified or better may drive a print | M5Stack publishes one STL (enclosure shells only, no rotor, no STEP) and a datasheet that contradicts itself (41 mm motor inside a 40 mm unit) |
| The gate | every STL is stamped with its ledger hash; the 3dprinter session refuses an unstamped STL | A session wrote STLs straight from scripts for two days. The gate makes skipping the tool impossible |
| Where it lives | `studio/cravado/` (this folder). Project ledgers live in the project (`<project>/parts/cravado.json`). The page: http://localhost:8874 | Tool here, facts with the artwork |
| Icon | one glyph from the Alchemy set, bone white on black, like the other studio tools | Studio rule of 2026-10-20 |

---

## 3. The shape of the tool

Four pieces. The session stays the brain. cravado is the bench.

**a. The parts library** (`parts/`). One folder per bought part: `roller485-lite/`, `bearing-6701zz/`, `m3-din912/`… Each has a `part.json` where every dimension carries a tag: `measured · Edson · date`, `datasheet (source)`, `datasheet ✓anchored`, `estimated (photo)`, `assumed`. Every feature is typed: *mounting through-hole*, *housing screw (do not use)*, *rotating surface*, *keep-out*. The build123d interface model reads this file. There are no copies. The maker's STL, when it exists, is overlaid on the model and the deltas reported before the model can be used.

**b. The ledger** (`<project>/parts/cravado.json`). Three things in one file: the **facts** (every measured or sourced number, with provenance and what depends on it), the **contact graph** (every place two objects touch or must not touch), and the **fit ledger** (one row per contact: real value, designed value, printed-expected value, clearance, fit type, status). A row is red when it is outside its window, or when it is a press/slip/moving-gap fit that was only assumed. A red row blocks export.

**c. The page** (http://localhost:8874, black, iPad width). Four views: the **parts list** with a picture each; the **contact view** with every needed dimension drawn on the object before it is asked for; the **measurement cards**, one card = one number on one object, with the jaws named, an expected range, why it matters, and a keypad; the **fit ledger**. Plus the 3D viewer with section and measure, and the dimensioned drawings. Voice and the iPad (rascunho) carry answers to the cards; the page shows the read-back.

**d. The library and CLI** (`cravado/` Python package). `measure_back()` reads every interface feature out of the finished solid and compares it with the intent (the Hole-placement bug found in research 2 is exactly what this catches). `check()` runs the fit rows, coaxiality, axial stacks and the pairwise interference matrix. `draw()` makes the per-interface SVGs. `coupon()` cuts the interface out of a part as a ≤ 3-minute flat test piece. `export()` writes the STL only if the ledger is green and stamps it. `cravado status <project>` prints the ledger in the terminal for the session.

---

## 4. The flow, every time

```
S1 INTENT → S2 PARTS → S3 CONTACTS → S4 CARDS → S5 LEDGER → S6 COUPON → S7 PART → S8 PRINT
  "yes"       "yes"       "yes"       answers      "yes"       result      "yes"     the go
```

1. **Intent.** The session restates the ask in one sentence with Edson's sketch and his numbers, tagged *intent*. Never mixed with measurements.
2. **Parts.** Bought and to-print, a picture each, quantity, the exact unit ("motor A = the one with the white tape").
3. **Contacts.** An exploded view. Every contact numbered, every needed dimension drawn on the object with its current source tag. Edson sees every number before he is asked for one.
4. **Cards.** At most five per round. Order: one reference reading to check the caliper (6701 outer ring = 18.00), then identity before size ("which holes hold the motor down?"), bought parts before printed, biggest consequence first. Standard parts get one anchor measurement; a maker's drawing gets two (one overall, one functional), and if either misses by more than 0.3 mm the drawing is distrusted. "I can't measure that" → derive from two easier readings, transfer with a bit or a tracing, print a gauge, or datasheet with a flag that the design must absorb.
5. **Ledger.** Every row with clearance and status. Edson cannot say yes while a row is red.
6. **Coupon.** For any unproven press, slip or moving-gap row on a part over 15 minutes: a flat ≤ 3-minute piece, same orientation, only the interface, laid on the real object. Its result is a fact, and the size that worked updates the printer table for all future projects.
7. **Part.** Render, a section through each interface with the clearance written on it, print time, orientation, what Edson will do with his hands. Yes locks the STL with the ledger hash.
8. **Print.** Handed to the 3dprinter session with the stamp. It runs its own DFM check and the usual plate photo → Edson's go.

A later change re-opens only what depends on it and lists what stays locked. A fact about a printed part dies when that part is reprinted.

The full card design, the measurement taxonomy in Portuguese and English, the ledger mockups and the 14 failure modes of the UX itself are in `research/3-measure-ux.md`. The rules every session follows are in `PROTOCOL.md`.

---

## 5. Build order

Each phase is proved on the real job: the two-drum bench. The base gets reprinted right, through cravado, before the tool grows.

### Phase 0 · tomorrow morning, before any print (half a day)
- `PROTOCOL.md` is live: every session that designs a physical part reads it first. The 3dprinter session gets the one rule it needs now: **no slice of a part whose mating dimensions are not measured.**
- `~/.venvs/cravado` with build123d, bd_warehouse, manifold3d, trimesh, ocp_viewer. Smoke test: the tower-in-bore check from research 2 runs and reports 38.01 mm³.
- `parts/roller485-lite/part.json` and `parts/bearing-6701zz/part.json`, written from the current knowledge, every number tagged. Everything about the motor is `datasheet` or `estimated`; nothing is `measured` yet. Both STL copies of the old motor model in `band-bench/parts/ribbon/` and `parts/motor-columns/` get a `STALE.md`.
- The first **eight cards for two-drum** on paper (a one-page PDF Edson can hold next to the caliper), in this order: 6701 outer ring · which holes hold the motor · corner-hole centre distance over drill bits · corner hole Ø by the biggest bit that enters · total motor height · rotor M3 bolt circle over two screws · M3 depth in the rotor by screw-and-subtract · screw head in a corner, turn the can, does it touch.
- Edson measures. The answers become facts in `band-bench/parts/cravado.json`.
- **Done when:** the two-drum ledger has no red row that is only *assumed*, and the base v4 numbers are derived from measured facts.

### Phase 1 · the base, done right (1–2 days)
- build123d models: the motor interface (from `part.json`), the base v4, the footprint coupon.
- `check()`: fit rows, coaxiality, axial stack, interference matrix. `measure_back()` on every interface feature.
- The dimensioned SVG per interface: hole pattern, tower Ø and height, head-to-can gap.
- Print the **footprint coupon** (1.2 mm, 4 towers, M3 holes, can outline, ≈ 3 min). Lay it on motor A. Then the base.
- **Done when:** the base v4 is printed once, both motors screw on, and the can turns free with screws in.

### Phase 2 · the page and the gate (2–3 days)
- `server.py` on 8874: parts list, contacts, cards with keypad and read-back, ledger, drawings, the 3D viewer with section and measure. Black, iPad width, a tile on the iPad hub.
- `export()` with the stamp. The 3dprinter session checks the stamp and refuses without it.
- The bearing **fit comb** (5 bores, 5 pins, 0.05 steps) → the first rows of `printer/p2s-pla.json`.
- **Done when:** the drum, lid and keys go through S1–S8 on the page and print stamped.

### Phase 3 · hands-free (1–2 days)
- Voice: card codes ("C3, trinta e seis oitenta e dois"), read-back on the page within a second, "não" undoes. Through the existing voice channel.
- iPad: `place` the object photo with empty labelled boxes on rascunho; batch confirm screen for handwritten values.
- "Bench-ugly" mode for prototype nights: amber rows allowed, windows widen, red still never ships.
- Change propagation: a changed fact re-opens only its rows and parts, and says so.

### Phase 4 · retire the old way (ongoing)
- Port the band-bench part families to build123d as they are touched. The trimesh helpers stay until the last one goes.
- Each new bought part enters `parts/` on first use, with its cards. The library grows one object per job.
- The printer table grows one coupon per new feature type and filament.

---

## 6. For Edson to decide

1. **Do you have the digital caliper in the studio?** It is item 14, "?", on the buy checklist. Phase 0 starts the moment it is in your hands. If not, which one to order today.
2. **Which Alchemy glyph** for cravado. I'd propose *precision* if the set has it, otherwise anything with a point or a nail; I'll show three options on the page.
3. **Phase 0 tomorrow morning:** eight measurements, about ten minutes. The two-drum base is reprinted from them, not before.

---

## 7. Files

```
studio/cravado/
  PLAN.md          this plan
  PROTOCOL.md      the rules every session follows when designing a physical part
  README.md        what it is, where it stands, how to run it
  index.html       the plan rendered, http://localhost:8874
  serve.sh         starts the page
  research/        the three reports of 2026-10-20 (failures, landscape, measurement UX)
  parts/           the bought-parts library (Phase 0)
  printer/         the fit table per printer and filament (Phase 2)
  cravado/         the Python package (Phase 1)
```


## Remodel · what the first project taught (Edson, 2026-10-21 23:44)

> "An assembly should always start with an idea. And this should come from me. In a drawing. Then you would get all the relevant info to get the measures of the parts and make a CAD or an assembly."

What went wrong on the camera mount: cravado started from the parts (solve the camera, solve the head, ask about holes and lenses) and designed the bracket itself (v1: between the laser lens and the column, straight down). Edson's idea arrived afterwards as a rascunho sketch (behind the column, the camera on an angled tab looking forward): half the questions asked were about places the idea never touches (the lens diameter, the lens-to-screw gap), and v1 is in the wrong place.

The order to build into the tool:
1. **The idea first, from Edson, as a drawing** (rascunho, a photo of paper, a sketch over a photo). An assembly does not exist before it.
2. **Read the drawing**: what touches what, where. Say it back in one paragraph and confirm.
3. **Only then the parts**: search the web for each object the drawing touches, solve, and ask only the measures the drawing's contacts need.
4. **CAD from the drawing + the measures**, shown in the assembly page, compared side by side with the sketch.
Until the remodel: a session that starts an assembly asks for the drawing before anything else.

**Edson's sketch of the future UI (2026-10-22 00:52, `research/remodel/2026-10-22_edson-ui-ideas-cravado-future.png`, circled "UI ideas for cravado · cravado future"):** one screen split in two. **Left: the drawing surface** (rascunho's graphite): draw, then send the drawing. **Right: the 3D** on a grid, on top, and **the inspection** (dimensions, sources, contacts) under it. An arrow: **"draw on top of this"**: the pencil works over the 3D view too, so the sketch and the model share one surface and a correction is drawn where it applies. This is the remodel's shape: the idea (left) → the read-back and the parts → the CAD (right), side by side, the drawing never leaving the screen.
