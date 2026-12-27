# cravado · protocol

One page. Every Claude session that designs a physical part for Edson follows it, from the first number to the STL. Written 2026-10-20 from `research/3-measure-ux.md` and the failures of Oct 19–20. In force now, before the tool's code exists.

## The entry (Edson, 2026-10-21)
0. A part starts from pictures: photos of the object, a listing screenshot, a drawing, a datasheet page. The tool solves what it can and writes a confidence on every dimension (high: printed on a drawing or datasheet, or measured · medium: a listing or a scaled reference · low: estimated from a photo or assumed). Only low-confidence dimensions that touch something become asks. Edson sees the whole part at once: every dimension with its source and confidence, the views, and the 3D model rebuilt from the current numbers (`part.html?id=`).

## The idea first (Edson, 2026-10-21 23:44)
0a. An assembly starts with Edson's idea, as a drawing. No part is solved and no measure is asked before the drawing exists and has been read back to him. Then only the parts and contacts the drawing touches. (Remodel of the tool pending: PLAN.md, last section.)

## Facts
1. Never emit a number for a bought part without a provenance tag: `measured · who · date`, `datasheet (source)`, `datasheet ✓anchored`, `estimated (photo)`, `assumed`, `intent · Edson`.
2. Never treat a maker's drawing as a fact. Name the exact product variant and SKU. Anchor the drawing with two measurements (one overall, one functional) before using it. If either misses by more than 0.3 mm, every dimension from it that touches something becomes an ask.
3. Never guess a size from a photo, a sketch's proportions or a render. "About" is `assumed`, and an assumed press, slip or moving-gap fit is red.
4. Keep intent (Edson's chosen numbers, and positions read from his drawings: `source: intent`, which closes a row like a measurement: "disc 42 cm", "19 cm apart") and measurements (what objects are) under separate tags. They never fill each other's places.
5. One canonical file per bought part, in `studio/cravado/parts/`. No copies of a motor model in project folders. If a copy exists, mark it STALE the moment the canonical one changes.

## Asking (rebuilt 2026-10-21 21:46, Edson: "one measure per ask, the least amount of measures, straightforward")
6. The goal is to model the part. Solve every number you can first: **search the internet for the object every time** (manual PDF, product page, support articles, drawings, STEP, forums), download what you find into the part's `drawings/`, read the text and the diagram pages; then the listings and photos. Each number with a source (document and page) and a confidence. Then ask only for what you cannot trust and what touches something.
7. **One ask = one dimension = one drawing = one number** (or one choice, when the answer is not a number: "which holes go through?"). The drawing shows the part with that one dimension lit. The question is plain: "Mounting holes, centre to centre?" Edson knows how to measure; never prescribe the method (no bits over holes, no subtractions for him to do).
8. **Asks live on the dimension**, in the part's `part.json`: `ask`, `ask_pt`, `view` (+ `marks`, `photo`), `tol`, `why`, and `options` for a choice. The project ledger lists the parts it uses and `ask_order` (what decides the design first); `rows` name the dimensions they need as `part:dim`.
9. **Fewest asks.** An ask that only feeds the model and touches nothing is not asked. An ask that depends on an earlier answer carries `when` (`{"hold": "yes, threaded holes"}`): it appears once that answer is given and disappears if the answer rules it out.
10. **Never ask what can be derived.** A dimension that follows from others carries `derive` (`["(board_w - hole_cc) / 2"]`). When Edson's reading makes it computable from trusted values, it fills itself: source *extrapolated*, green, for good.
10a. **Never ask the same thing twice** (Edson, 2026-10-22 00:24: "I have to measure the same thing twice. This is the kind of thing that can't happen"). Before adding an ask, check every measured dimension and every fact in the ledger for the same physical feature, under any name. When the design moves (a new bracket, a new seat), re-map the readings already taken to the new dimensions first; ask only what no reading covers.
11. **Once typed, never forgotten.** A reading is a fact with his name and the time; the dimension turns *measured by me* (blue) and stays. Colours everywhere: blue = measured by Edson · green = high confidence (printed on a drawing or datasheet, or extrapolated) · amber = medium · red = low (estimated or assumed: asked). Out-of-range readings are flagged "read again?", never corrected silently, but only against a number worth trusting (a drawing or datasheet, medium or high): a range around a guess catches nothing.
12. "I can't measure that": derive it from easier readings, print a gauge, or keep the datasheet value with the flag. The design absorbs any doubt left (slots, extra clearance), and the ledger says how much.

## Proving
13. Keep a fit-ledger row for every contact, including "must not touch" against anything that moves. State the convention every time: diametral or per side. *Sizes (Edson, 2026-10-21 15:44):* **cravado holds the truth about the part; forno does its magic for the studio printer; the two sets of numbers stay separate.** CAD draws the measured size of the bought part plus the design gap of the fit class, in true geometry, from cravado's own `fits.py` (`CLASSES`: PLA press 0.05 · snug 0.15 · slide 0.30, PETG/ASA 0.10 · 0.25 · 0.40, diametral). Example: a snug PLA pin for a 6701ZZ bore is Ø12.00 − 0.15 = Ø11.85, never a hand-fudged Ø11.75. No spool, no preset, no printer correction ever enters a CAD size or this ledger; forno applies its per-spool corrections at slice time and reads `CLASSES` only to judge its feel test. A change to a class is a design decision and moves every seat; a retest of a spool moves forno's offset, never a CAD size.
14. No "it fits" sentence goes to Edson unless it cites the ledger row and the computed clearance.
15. No STL leaves with an open red row. No exception, not in prototype mode, not "just to try".
16. Measure every interface feature back out of the finished solid before trusting the code that made it.
17. Print a ≤ 3-minute flat coupon before any part over 15 minutes that has an unproven press, slip or moving-gap row. Lay the coupon on the real object. Its result goes back as a fact, and the size that worked updates the printer table.
18. Stamp every exported STL with the ledger hash. The 3dprinter session refuses an unstamped STL and says why. *Mechanism (2026-10-21):* the hash is `ledger_hash` on each part in `GET /api/assembly?a=`, computed from the measured or extrapolated values of the dimensions the part's rows need (empty while any is open); after regenerating a part from the facts, the designing session runs `python3 studio/cravado/assembly.py stamp <assembly folder>`, which writes `<file>.stl.stamp` beside each green part; the printer compares the sidecar with the live hash (`stamped`).

## Portuguese
23. Every `_pt` twin (an ask, a row, a dim, an assembly note, a page word) is written from the glossary, never from a machine translation: `python3 studio/cravado/glossary.py term <english>` before writing a technical word, `glossary.py check` before saying the Portuguese is done. Known traps: *torre* is the slicer's prime tower (say *ressalto* for a boss, *espaçador* for a standoff); *diâmetro primitivo* is a gear's pitch diameter, not a bolt circle; *distância entre centros*, not *centro a centro*; *ajuste intermediário*, not *localizado*; *ficha técnica* for datasheet.

## Showing
21. Any 3D shown to Edson goes through cravado's viewer (`VIZ.md`: the two-line iframe or the module). A session never writes its own viewer, never loads three.js from a CDN, never embeds with `localhost`. Features are pointed at with marks or a second STL in aurum.

## Assemblies
22. **Studio parts** are the bought ones, on the shelf in `studio/cravado/parts/<id>/`, measured once for every project. **Parts** are a project's own, fabricated (`make: print | cut | engrave`) or drawn, and live in the project. One file per assembly, `<project>/parts/<folder>/assembly.json`, in cravado's format (`assembly.py --help`): studio parts enter by `studio: "<id>"` and a placement, never as a copied STL; every part names the ledger `rows` it depends on, and its colour on the assembly page is the gate (red: a row it needs is red; nothing fabricates it); versions are kept by `python3 studio/cravado/assembly.py snapshot <folder> vN "note"`, the current files staying where the generator writes them. The gate is for fabrication, not only printing: a cut part waits for its rows like a printed one.

## Changing
19. When a fact changes, re-open only the rows and parts that depend on it, and list what stays locked. Never silently regenerate a part that was already approved.
20. When a printed part fails, the first question is "which row was wrong, and what was its source?" The answer goes into the ledger, not into a README footnote.

## Until the tool exists (Phase 0)
- The ledger is `<project>/parts/cravado.json` (facts + rows), written by the cravado page; a session may also keep a Markdown view beside it with the same columns: contact · real (source) · designed · printed-expected · clearance · fit · status.
- Cards are a short numbered list in chat or on paper, one line each: code · object · dimension · jaws · expected · why.
- The 3dprinter session's rule: no slice of a part whose mating dimensions are not `measured` or `datasheet ✓anchored` in that table.

## 24. cravado 0.2: the page talks to this session (2026-10-22)
The tool is `http://localhost:8874/` (→ `/v2/`): four screens, home · project · part · new studio part. Three kinds of message reach the cravado session's inbox, and each is answered in the page, never only in the terminal:
- **`[cravado new project]`** — Edson drew on home's board and pressed +. Read the drawing, name the project from what he drew or wrote (projects.json + the ledger's `project`/`project_pt`), and make a first rough model at once: parts, and `parts/<folder>/assembly.json` with a `make_*.py` beside it. Guessed sizes are said to be guesses. The 3D must never stay empty.
- **`[cravado new part]`** — a product part drawn on a project's new part page. Name it (from the drawing, else automatic), model it roughly, add it to the project's assembly (bump its version).
- **`[cravado chat · …]`** — his text, voice or a drawing sent from the board. If it asks for a change (add, split, rename a part, a size), make it in the files first, then answer with `python3 tools/say.py --project <ledger> "words"` (or `--space <key>`; `--image <png>` for a picture). One short answer, what was read and what was done.
Measure answers from the part screen are real (`/api/measure`, undo `/api/undo`). No names are asked anywhere: everything gets an automatic name that he changes by writing it.

## 25. A feature is real only in the file (2026-10-22)
A fillet, a chamfer, a slot: after building, check it in the exported STL (a section through it, the volume change), never only in the script's own report. B6 shield foot v0.6: build123d's `fillet()` returned without error and changed nothing; Edson saw it before cravado did. Fillet the body before boolean cuts, or build from side profiles; a fillet that does not change the volume is a failure.

## 26. His drawings are instructions, never geometry (Edson 2026-10-22 06:58)
A line he draws on the frozen 3D says what to change; it is never traced into the model. B6 shield foot: two white lines over the foot meant "the foot is 9 wide", and were built as a slot through its length. Read the intent, say it back in one line when unsure, then model it. Also: the page sends a board once per change (send re-arms on a stroke, pan or zoom), and while he waits the chat shows "thinking" — post what you are doing with `tools/say.py --status "…"`.

## 27. The gestures are the board's language (Edson 2026-10-22 07:21: "I love the signs"; named gestures 07:29)
Thirteen gestures, in v2/gestures.js (shown on the board's `gestures` button and at /v2/gestures.html): X remove · ring this one · arrow move · size (line, two ticks, number) · equal same as · wave fillet · cut corner chamfer · dash section/cut here · check keep · ? ask me · box a name · hatch solid · cut away (a cut line, dashed where it leaves the part, + an X on one side: cut along it through the part, remove the X side; 07:35). Colour is the intent: yellow change, blue add, green keep, white the shape. Read his drawings by these first; ask only for what they leave open (07:28: a dash = show the section there).

## 28. A fit proven on a coupon anchors the row (2026-10-23 22:19, the 6701 coupon)
A press or slip fit between a printed part and a bought one can be anchored without a caliper: print a coupon of stepped sizes with the part's real walls, on the same printer, filament and profile, and Edson pushes the real part in. The size he picks goes into the row as `anchored` (value, his words verbatim, how, who, when, scope) and the row's `design` takes that value; the row turns green while the two agree. It holds for that printer + filament + profile only. A working part is not an anchor (`tried`, rule 25): only a stepped coupon is.

## 29. Relayed measures land in cravado (Edson 2026-10-24, relayed by sunrise/sunset 03:12)
Edson's words: "You or any session can ask me or I can give by voice for Oracle. But if the work has a project in cravado, the data should be organized there." A measure may reach a session through his chat, his voice (oracle) or another session. If the work has a cravado project, the value goes into that project's ledger row. Record his words verbatim, the time he said them, and the relay chain (for example `relayed: "oracle (voice)"`), next to `how` and `who`. A relayed measure counts as `measured` only if it quotes his own words. A session's paraphrase stays an ask, and the session confirms it with him.

## 30. The scale person is always one of Edson's figures, with parameters (Edson 2026-12-21 17:25)
"yes, can you always use this on cravado as a human scale, also everytime you add it, create parameters for it so I can change the place they are in the 3d, and the figure itself, the man, the woman, the kid, etc"
Every person in a cravado assembly comes from `escala/` (his 94 escalas humanas silhouettes, one scale for the sheet, numbered on `escala/figures.png`). Never draw a cylinder or a box person. A generator adds one with `escala.place(folder, n, "man" | "woman" | "kid" | <index>, x, y, rot)` after it clears its STLs: that writes `escala_<n>.py` into the assembly folder once (sliders FIG, X, Y, ROT, SCALE, FLIP in the parameters tab) and returns the item `escala humana <n>`. Edson's settings stay in `escala_<n>.params.json` through every rerun. See `escala/README.md`.

## 31. Every item says what it is: the piece fields (cravado 2.5, 2026-12-24; Edson 00:50: "looks good on the ipad. we can implement for sure")
A session that writes an assembly.json gives each item the fields the parts panel and the pieces page read (v2/pieces.js, its top comment is the full list). With neither `group` nor `mark` on any item the model opens with the plain list only.
- `group`: the panel's group (steel, peroba, plywood, hardware, context…). This or `mark` turns the panel on.
- `size_mm`: the size to make, in millimetres, section first and length last: "30 × 90 × 1200", "Ø8 × 120". Write all three numbers of a board ("15 × 690 × 1415"). Only `a × b × c` is read, with an optional Ø and "mm"; "1.200", a range, cm or a count beside the size is refused and said on the page. The page lists it against the drawn size and flags a mismatch, so the name, `size_mm` and the STL must agree (the kitchen's foot blocks, named 120 and drawn 118, were caught this way on 2026-12-24 and fixed).
- `material`: the stock it is cut from.
- `make`: `cut | print | engrave` = a piece to make; `buy` = bought, a fixing, not counted as a piece to make. The gate (rule 22) still reads `make` as before.
- `mark`: the piece's own letter or code (the jirau's VG2). `count`: how many one item stands for; a number, never a text. Without it, "×9" at the end of the name of a marked item is read as nine, but not after a size ("viga 1200 mm ×6"): there the page says it cannot read the count, so write `count`. `places`: a list of places when one file stands in several. `visible: false`: starts hidden, still counted.
- Optional, beside the assembly folders: `kinds.json` = letters, titles and `cuts_in`, by rules on the names (example: the kitchen's `cozinha/parts/kinds.json`).
- **Not to be cut yet** (2026-12-26): put `"hold": "why"` on the version. It stands above every tab of the page until it is taken out. A note that says it in words ("NOT FOR CUTTING until…", "não cortar", "nothing here is for fabrication") is read too, and a version that shows another version's drawings (`../jirau-pecas-17/…stl`) carries that one's warning with it. The field is the sure way.
- A length that changes in the drawing changes in the note in the same save: on 2026-12-26 the jirau's notes still had the old lengths of five marks.
These fields describe; they never carry a measurement. A real size still goes to the ledger with its provenance (rules 1, 29), and an item's `status` set by cravado (bought, delivered) is carried over by the generator, never dropped on a regenerate.
