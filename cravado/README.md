# cravado

**The studio CAD tool.** Where measurement, modelling and proof of fit meet, and the gate between a design and its fabrication (3D print today, laser cut and engraving next). Parts and assemblies designed with a Claude session step by step, visually, with Edson's caliper as the source of truth. Nothing is made until every place where the part touches something has been measured on the real object, shown with its size, and checked for fit.

**Names (Edson, 2026-10-21):** *studio parts* are the bought ones (motors, bearings, boards), on the shelf here in `parts/`, measured once for every project. *Parts* are a project's own, fabricated or drawn; they stay in the project and show inside its *assembly*. One project, one assembly with many versions.

*cravado* (pt): nailed, fitted exactly.

**Created 2026-10-20** after two days of printed parts that did not fit the motor they were made for. The audit of those days, the survey of CAD tools, and the design of the measurement flow are in `research/`.

## Where it stands
**Reorganized 2026-10-21; asks rebuilt 21:46.** A home, the shelf of studio parts, assemblies, one viewer for every 3D (`VIZ.md`), and the asks: one dimension, one drawing, one number. Projects: *B6 · camera on the head* (`studio/B6-Mopa/camera/`, the first end to end; 7 asks open, 4 more after the first answer) and *band-bench / two-drum* (8 asks). **Next: Edson answers the camera asks** (home → measure).

## The pages (http://localhost:8874)
| page | what it is |
|---|---|
| `/` | **home**: the project in hand with its contacts counted (red · amber · green) and the next card; the assemblies on the bench; the studio parts that are flagged; *new part* (photos first); *viewer* and *docs* |
| `measure.html` | **the asks**: one dimension at a time, its drawing with that dimension lit, one question, one number (or one choice). Blue = measured by Edson, green = high or extrapolated. *part* opens the model beside it. `?ask=A3` or `?part=&dim=` opens one; `&embed=1` is the ask alone (inside the part page) |
| `studio.html` | the shelf: every studio part, its trust in three numbers (high · medium · low), what is left to measure, the last measurement |
| `part.html?id=` | one studio part: the model in the viewer, the generated views, every dimension with source and confidence. **Tap a dimension**: if it is asked, the ask opens there (drawing, question, keypad, ok / undo); if not, a plain field. One way to measure, two doors (Edson, 14:20). *drawings* files a datasheet or drawing for the session to read |
| `assembly.html?a=` | an assembly: the whole thing in the viewer (layers, keys), its versions, its studio parts (linked to the shelf), its parts with the gate's colour from their rows, the drawn things. `&v=v3` opens a snapshot |
| `view.html` | the viewer alone, for any page on any port to embed (`VIZ.md`) |
| `docs.html` | plan, protocol, viewer, research, readme |

## Run
```bash
"/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/cravado/serve.sh"
```
→ https://edsons-macbook-pro.local:8874 (home; the iPad's home-screen icon). The server answers http and https on the same port since 2026-10-27 (the studio certificate in studio/oraculo/certs), so old http links and scripts still work. `projects.json` lists the known ledgers (band-bench today); `server.py --project <path to a cravado.json>` overrides; the server starts with none too. Oraculo (`studio/oraculo/tools.json`) also starts it from login.

## Layout
```
PLAN.md        the plan, phases 0–4
PROTOCOL.md    the one-page protocol for sessions (rules 21 showing, 22 assemblies)
VIZ.md         the viewer: how any session embeds it, the keys, marks
server.py      the pages + the API (see its docstring), port 8874; projects.json = the known ledgers
viz.js         the one viewer (three.js 0.160 vendored in vendor/, no importmap, CORS open): mount(el, {models}) → keys 1–0, tap row, layers, marks
view.html      the viewer alone, for iframes: ?part= ?file= ?src= ?assembly= …
index.html     home · measure.html the cards · studio.html the shelf · part.html one studio part · assembly.html one assembly · docs.html the papers
v2/            0.2, the one screen, PORTRAIT since 2026-10-27 (index.html: the work on top, rabisco below; 3d · 2d; versions in the bar; a part's measures and the measure panel; capture; PT/EN only while measuring). landscape.html = the earlier landscape page; portrait.html forwards. Study and review: research/4-versions, research/5-sim-fit (sim left cravado for its own tool), v2/notes-study.html, v2/pt.json (glossary-checked Portuguese). Earlier: index.html · app.js (routes, screens) · draw.js (the board) · chat.js · inspector.js · gestures.js · flat.js (the 2d pane) · sim.js (the sim pane) · motion.js + studio.css (jeitinho's copies, never edited)
assembly.py    for a designing session: `check <assembly folder>` and `snapshot <folder> vN "note"`
figures.py     the technical drawings on the cards, generated from parts/<part>/part.json (side, underside, rotor face, section, bearing)
figures_shape.py  generic top/side views for any part with a "shape" (box or cylinder with holes and features)
model.py       the 3D model of a studio part from its shape + dims, build123d → model.stl + model.step (run by the server in ~/.venvs/cravado when part.json changes)
glossary.py    EN → PT-BR technical glossary (glossary/glossary.csv, 599 cited rows, by the band-bench session's agent 2026-10-21): term, core, check
glossary/      the glossary copy (csv, SOURCES.md, README.md); source archive in artworks/sunrise-sunset/band-bench/research/glossary-en-ptbr/
research/      1-failures-oct-19-20 · 2-landscape · 3-measure-ux
parts/         the shelf of studio parts: one folder per part, part.json (every number with its source) + measurements.json + drawings/ + model.stl
vendor/        three.js 0.160: three.module.min.js, OrbitControls.js, STLLoader.js, BufferGeometryUtils.js (imports patched to the local build)
fits.py        cravado's own fit classes (CLASSES: press/snug/slide gaps by material, diametral, true geometry): `python3 fits.py PLA snug` → 0.15; seat(measured, material, feel) = the CAD size of a printed seat. Never reads the printer's numbers (Edson, 15:44: the truth about the part stays here; forno corrects for the printer on its side)
printer/       (empty) the printer's corrections live with the printer (forno, studio/equipment/tools/p2s/dfm/fits.json), per spool + preset; they never enter cravado
research/      1-failures-oct-19-20 · 2-landscape · 3-measure-ux
parts/         the shelf of studio parts: one folder per part, part.json (every number with its source) + measurements.json + drawings/ + model.stl
vendor/        three.js 0.160: three.module.min.js, OrbitControls.js, STLLoader.js, BufferGeometryUtils.js (imports patched to the local build)
fits.py        reads the printer's fit gaps: `python3 fits.py PLA snug` → 0.15 mm diametral; `fits.py` alone lists what the file knows
```

## Assemblies
One file per assembly, `<project>/parts/<folder>/assembly.json`, cravado's own format (not the band-bench generators' list, which cravado does not read; Edson: that assembly will be redone):
```json
{"id": "two-drum", "name": "two drums", "name_pt": "dois tambores", "version": "v3", "created": "…", "note": "…",
 "parts": [
   {"name": "base", "kind": "part", "file": "base.stl", "make": "print", "orient": "flat", "at": [0, -25, 0], "rows": ["R1", "R2", "R9"]},
   {"name": "lid", "kind": "part", "file": "lid.stl", "make": "print", "places": [{"at": [-95, -25, 71.5], "rot": [180, 0, 0]}, {"at": [95, -25, 71.5], "rot": [180, 0, 0]}], "rows": ["R6", "R8"]},
   {"name": "Roller485 Lite", "kind": "studio", "studio": "roller485-lite", "places": [{"at": [-95, -25, 5]}, {"at": [95, -25, 5]}], "color": "#2b2b2e"},
   {"name": "Earth disc", "kind": "drawn", "file": "assembly/earth-disc.stl", "color": "#111111", "opacity": 0.35}
 ],
 "versions": [{"v": "v3", "at": "…", "note": "…"}]}
```
- **studio**: a part from the shelf by id and a placement; cravado places its canonical `model.stl` (no copies of a motor in project folders, protocol rule 5).
- **part**: the project's own file, `make` (print · cut · engrave), `orient`, the ledger `rows` it depends on → its status on the assembly page is the gate (red if any row is red). `shown: false` lists it without placing it.
- **drawn**: a file already in the project's coordinates.
- Versions: `python3 assembly.py snapshot <folder> v4 "note"` copies the manifest and its files to `assembly/versions/v4/`; the page opens any snapshot. `python3 assembly.py check <folder>` prints every item resolved; a session runs it before telling Edson anything.
- `GET /api/assemblies` and `GET /api/assembly?a=<folder>` (or `path=` under 0000 AI) give the resolved manifest; the 3dprinter session reads the part statuses there, and the stamp: `ledger_hash` (from the live facts behind the part's rows), `stamp` (the sidecar `<file>.stl.stamp` written by `assembly.py stamp` after a regeneration from the facts), `stamped` (equal). Unstamped or stale = not printed.

## The asks (rebuilt 2026-10-21 21:46)
Edson: "one measure per ask … the least amount of measures … if I give one that helps define another, the other gets green, extrapolated." So:
- An ask is a field on a dimension in `parts/<id>/part.json` (`ask`, `view`, `tol`, `options`, `when`, `derive`); no cards. The ledger lists `parts`, `ask_order`, and `rows` whose `needs` are `part:dim`.
- `POST /api/measure {part, dim, value}` makes the dim *measured* (blue) and runs `derive`: dims computable from trusted values become *extrapolated* (green, high). `POST /api/undo {part, dim}` puts both back.
- `when` hides an ask until the answer it depends on is given, and drops it (and its row need) when the answer rules it out.
- Every request may name its project (`?project=<ledger path>` or `project` in the body); pages keep their own in `localStorage`, so two devices never stomp each other. `/api/assemblies` and `/api/assembly` search every project: the print gate never depends on which project a page has in hand.
- The old cards are kept in each ledger under `cards_archived_2026-10-21`.

## The entry: photos first (Edson, 2026-10-21)
**From chat (Edson, 14:01): `/cravado new part from <name>` + anything pasted** (images, links, PDFs, text); the session files it and solves (`.claude/commands/cravado.md`). **new part** on the home takes the same: drop, pick or paste (⌘V) any files, links or text: a name and any pictures (object, listing, drawing, datasheet). Files go to `parts/<id>/drawings/`, then `/api/solve` pings the cravado session, which reads them and writes `part.json` with a `shape` and a confidence on every dim. Low-confidence dims that touch something become cards; the rest is solved. The part page shows all of it with the model.

## Channels into the tool
- **Answers:** keypad on the page, in pt or en (the stored value is one number, no language). The Portuguese of every page and ledger string comes from the glossary (`glossary.py`, protocol rule 23), never from machine translation (Edson, 14:08).
- **Photos:** the *foto* button on a card (iPad: camera; Mac: file picker or drop on the sheet) → `<project>/photos/cravado/<date>_<card>_<n>.jpg`, attached to the fact on ok.
- **Drawings of a studio part:** the *drawings* button on its page → `parts/<part>/drawings/<date>_<n>.<ext>`, then one line into the cravado session's inbox socket (the socket path in `~/.cache/cravado/session.sock`, written by that session; fallback: a live session named `cravado`). The session reads the drawing and fills `part.json` as `datasheet` claims; the cards' expected values (`tol` ± on the dim) follow the part file from then on. Nothing leaves the machine.

## Stack (decided 2026-10-20)
build123d on OCCT, `~/.venvs/cravado` (Python 3.12, uv). The one viewer, `viz.js` on three.js 0.160 (vendored). Dimensioned SVGs per interface. STL stamped with the ledger hash; the 3dprinter session refuses unstamped STLs.

## 0.2 · the one screen (UI phase, 2026-10-22)
`http://localhost:8874/v2/`: the drawing on the left half (rascunho's engine, served read-only at `/rascunho/`, on black, four colours), the 3D top right with **freeze** (the view goes under the drawing), the chat with cravado bottom right (text, mic, drawings sent from the board), the inspector beside it (projects, assemblies, parts, the ask with keypad). Projects > assemblies > parts by URL hash. A project starts on a drawing: the name field opens after the first stroke. Not wired yet: the chat and the mic stay in the browser, answers and new projects are kept locally (marked MOCK in `v2/app.js`). Files in `v2/`; plan and Edson's layout sketch in `research/remodel/`.
- **03:36** the seam marks: Edson picked understand's eye, bare, centred on the seam. Freeze (at the 3D) = a triangle with a filled square, the sheet, pointing left into the drawing; send (at the chat) = a triangle with the eye dot, pointing right into the chat. The seam breaks around them. Options page kept at v2/arrows.html.
- **04:50** 0.2's screens from Edson's map (04:20) and his answers (04:34–04:45). Home: blank board left (a new project = drawing + name + +), projects (bigger) and studio parts (+ → new part page) right. Project: board | 3D with the assemblies across its top (switch) over chat | inspector (parts: tap lights it in the 3D, measure → part screen, + → draw a new part). Part: 3D over its size drawings | the sizes, one open with figure, number, note, keypad, →. New part: dump | chat (creates the studio part through /api/newpart + /api/drawing + /api/solve). Measure answers stay on screen for now; the chat making parts (e.g. "this drawing is 2 parts") is the back-end step. Clear really clears (nothing saved); + = new drawing.
- **05:03** no names asked anywhere (Edson 04:59). Home's + (thick, the icons' weight) makes a project from the drawing: POST /api/newproject creates studio/cravado/projects/<key>/ (sketches/, parts/cravado.json), adds it to projects.json and tells this session to name it from the drawing and make a first rough model + assembly (the 3D says "reading the drawing…" and polls until it exists). A project's inspector + opens #/p/<key>/new: draw a product part (+ → POST /api/drawnpart, the session makes it) or dump a studio part (automatic name). The home drawing stays home. The measure button is a faint word.

- **2026-10-24 · three panes (Edson's sketch 01:03, `research/remodel/2026-10-24_edson-tabs-3d-2d-sim.png`; "3d, 2d and sim are tabs with their entire context, each one gets half of the screen, chat keeps in the same place").** The right half is a window with three words on its top rule, `3d · 2d · sim`; each pane brings its own inspector, the chat stays. `#/p/<key>[/a/<folder>]/v/2d` and `/v/sim[/<folder>]`; 3d is the bare route. **2d** (`v2/flat.js`): the assembly's parts laid flat on a 10 mm grid for the laser and the shear, outlines in bone, bend lines dashed, the gate's colour on the contour, the sizes in the inspector (tap one, it lights on the drawing). **sim** (`v2/sim.js`): a project has simulations as an assembly has parts, listed across the top like the assemblies; the stage (canvas, the machine's own, runs only while it plays), play · real · ×60 · ×300 · ×1200, T+, the readouts measured off the model under it, the parameters as sliders in the inspector (a ring on the thumb = a size from the ledger, named by its row; a what-if there never writes back); + = ask the chat for a new one. Made from the August studies (`artworks/sunrise-sunset/draft-3d/`: Ways of Setting, One Cable Three Speeds) and the ribbon tool (`artworks/sunrise-sunset/tools/ribbon-2d`). **UI only: both panes are MOCK** (a stubbed flat of the foot; two stubbed simulations, tide and two drums). Back end next: the flat = a z-section of each part's STEP (one closed path per face, holes in, mm); a simulation = `<project>/sims/<folder>/sim.json` + `sim.js` written by the session, its ledger sizes read from the rows, never typed twice. **Freeze is on every pane** (Edson 01:37): the 3D's view, the flat as drawn (its grid with it), or the sim's frame of that moment, each laid on the board at the same scale on screen, so a line drawn over it means the same millimetres it meant in the pane.
- **2026-10-24 03:05 · the chat on the board (Edson: "a crazy design").** The chat left the right column, which is now pane over inspector. It lies on the drawing, `v2/index.html` (`.chat` shares the board's grid area) and `v2/chat.js`: at rest the last lines at the bottom left, over the strokes, the older ones fading up, as a game prints its chat over the scene; the Pencil goes through them, only the prompt line and the label take a finger. A tap on the label (or the ` key) drops the whole thread over the board on the surface, scrollable, like a quake terminal; Esc or the label lifts it. **Text only in the chat from now on**: a drawing sent shows as its filename, the pictures stay on the board. Next: a way for the session to send Edson pictures, outside the chat.
- **2026-10-24 03:10 · the drawing on top of the terminal, the terminal's face.** The chat now sits before the board in the markup and the board's canvas is screened onto it (`mix-blend-mode:screen`: black is nothing, the strokes stay), so the drawing paints over the text in both states; only the label and the prompt line rise above the sheet for the finger. The dropped terminal is black at 82%, not the surface's grey. Fonts (`v2/fonts/`, served with the page since the iPad has none): JetBrains Mono, the font of Edson's Superset terminal (OFL, the variable TTF from his Mac), and Iosevka, condensed and very legible (OFL, latin 400 + 500 from the fontsource package); `--chat-font` picks, Iosevka 13 px is up to try.
- **2026-10-24 03:20–04:20 · the study of the chat on the board**, `research/remodel/chat-variants.html` (served at `/research/remodel/chat-variants.html`): A–G seven ways for the terminal to lie on the drawing; H–N seven ways to fold it (tap to open); O–S the sash crossed with fading, two of them draggable; T–W the drawing tools on a side rail, drawn on Edson's own iPad print (`ipad-2026-10-24_04-13.jpg`) one to one; X–Y (on `ipad-2026-10-24_04-29.jpg`, live) the terminal at the left as now, narrower, the tools in two lines at the bottom right (signs an icon, the mic with its icon), a tap on the text opens it to the screen, a stroke folds it; in Y the inks fold to the one in hand. Edson picks from it; the live tool is still A with the full drop.
- **2026-10-24 04:50 · option X is the tool** (`v2/index.html`, `app.js` buildTools, `chat.js`). The drawing tools are two lines at the bottom right of the board, aligned to the page's bottom and clear of the send mark: the inks alone above; undo redo (rabisco's arrows), 2H HB 4B, the eraser, the signs and the pages, all icons but the grades, below (05:05; the + is gone, a new board comes from the pages). The chat at rest is the terminal at the bottom left, 54 % wide, the text 8 px from the edge, the mic with its icon. Folded it shows nothing but the prompt line (05:07: no preview, the board stays clean), with a chevron at its right end that opens the thread to the board's whole height and folds it; an answer from the session opens it by itself (not the old answers a thread brings on its first fetch). The label or ` open it too, not the screen (it is placed after the panes and before the board in the markup; the drawing still paints over it); the Pencil's first stroke folds it, as does a mouse drag, Esc, the label or `. The Pencil goes through the resting thread to the board as before.
- **2026-10-24 05:17 · close of the night, where it stands (Edson: "log this work, we come back to it tomorrow").** Live at :8874/v2/, the project screen: board left; 3d · 2d · sim panes over the inspector right (2d and sim still MOCK); the chat is a terminal on the board, at rest only the prompt line at the bottom left (❯, block cursor, chevron, mic), Iosevka 13 from `v2/fonts/`; the chevron, the label or ` open it to a column 54 % wide and the board's full height on black 82 %, the drawing screened over it; an answer from the session opens it by itself; a Pencil stroke (or the mouse on the Mac) on the canvas or on the column folds it; Esc too. Text only in the chat, a drawing sent shows as `▣ board.png`. The tools are two lines at the bottom right: signs · the four inks above; undo · 2H HB 4B · eraser · pages below; signs toggles its overlay; no + and no redo. Freeze works on every pane. The study of 23 variants (A–Y) stays at `research/remodel/chat-variants.html`, with the two iPad prints beside it.
  **Tomorrow:** (1) a way for the session to send Edson pictures outside the chat (he asked for it at 03:05; the chat is text only now); (2) the send seam still points right, into the pane, though the chat is on the left; (3) on a narrow window the prompt line and the tools meet (fine on the iPad, 683 px board); (4) JetBrains Mono 12 is still served beside Iosevka, one line in `--chat-font` switches; (5) the back end of 2d and sim (sections from STEP, `<project>/sims/<folder>/`, the chat creating simulations); (6) the `.m.thinking` dots and `.waitbar` loops augury keeps flagging, as before.

**Running (2026-10-22):** cravado runs under Oraculo (studio/oraculo/tools.json, id cravado). Restart it with `curl -X POST "localhost:8888/restart?id=cravado"` (or Oraculo's menu › Cravado › Restart), never with serve.sh from a terminal: that leaves it marked "by hand".

## Motion (jeitinho, 2026-10-23)
The 0.2 page (`v2/`) takes jeitinho's register of gestures through `v2/motion.js`, a copy placed by `python3 studio/jeitinho/transmute.py sync studio/cravado/v2`; never edit the copy. Its one element is **chalk**: when the part lands, the strokes that became it fix once from chalk to aurum over 1.2 s and stay ink until undo, clear, the eraser, a pan, a zoom or a resize. While the session works, the register's wait runs: the sliding busy-blue hairline on the 3D's top rule.
The study is `studio/jeitinho/research/motion/studies/cravado/`. The cravado session was told.
