# trilha

*(named PCB-Maker until 2026-08-25 and hand-route until 2026-10-20; same tool, same recipe. A* trilha *is what a PCB trace is called in Brazilian Portuguese, and a trail.)*

Make circuit boards on the ComMarker B6 MOPA, in the studio, the same way twice.

> **LightBurn is retired (2026-11-05, version 0.4).** trilha no longer writes a laser file. It owns the BOARD (outline, holes at
> finished size, the copper to keep, a verified stamp) and sends that to raio as a **board job** (`boardjob.py`,
> `studio/raio/BOARD-PROTOCOL.md`); raio owns the laser: recipe, kerf, pullback, pad growth for slanted holes, tabs, order.
> `circuit2lbrn.py`, `lbrn.py`, `gerber2lbrn.py`, `negative.py`, the coupon generators and their tests are in
> `archive/2026-11-05-lightburn/`. The circuit.json readers they shared are now `circuitgeom.py`. Rollback copy of the
> tool before the retirement: `studio/trilha-pre-lightburn`. Everything below that talks about `.lbrn2`, `--clear`, `--moat`
> or the converter is history, kept because the recipe numbers it records still came off real coupons.

The point is not that it is cheaper than JLCPCB. The point is that a board can ship **inside a sculpture** on the studio's own schedule, and that the laser settings live in a file instead of in someone's memory. The Source lost its JLC order to a shipping date in August 2026; a board that can be made on a Tuesday does not have that failure mode.

**Status v0.2 (2026-10-22): SMD.** The board went surface-mount (`PLAN-SMD.md`): every
part has a face, keep-outs, the SMD rules, moves that turn, the ghost made here on one
layer with the jumper map, the placer with routing in the loop, GND as a plane, the
home with the blackboard and the shelf of parts, four views with an inspector each,
a 3D view with real package bodies, and the burn screen that hands the job to raio.
Built against the sunrise/sunset rev 2 board (22 parts, 0 jumpers); nothing SMD has
been cut yet, the hot plate coupons are next. `CHANGELOG.md` has the list.

**2026-11-04: two forks merged, and real part shapes.** The ghost now comes from
**fastroute** by default (`fastghost.py`, a separate GPL program in `tools/`); KRT stays
behind `?engine=krt`. KRT ghosts and `/place` run in a pool of node workers, the `/place`
candidates side by side. **GND is never a plane for the ghost or the placer** (see the
ghost section). The 3D view takes real part shapes (`shapes3d.py`, the trilha-3d fork,
merged 00:45). The page has pull-to-refresh (`fresh.js`). On the gambiarra board
fastroute routed 31/31 pairs with 0 jumpers in under a second. The merge record is
`docs/merges/MERGE-AB.md`; the list is in `CHANGELOG.md`.

**v0.1 (2026-08-24): proven end to end.** tscircuit source → iPad hand-routed
artwork → one laser file → a working board. V4 (The Source P1b, 60×40, 56 holes,
15 nets, 324 hand strokes) cut, continuity-verified, and populated. The recipe is
measured, not remembered: every number in `B6-PCB-RECIPE.md` came off a coupon, and
the converter's defaults produce it automatically.

The pipeline, in one line:

```
tsci build → trilha UI (iPad+Pencil over a ghost autoroute) → boardjob.py (the board job) → raio → B6
```

*(raio, `studio/raio`, the studio's own laser software, replaced LightBurn in this line on 2026-10-22; the board job replaced the converter on 2026-11-05.)*

The autorouter's spacing is not cuttable on this process, so traces are drawn by hand:
**`server.py`** serves the board to the iPad, checks connections live, and an
independent verifier refuses incomplete or shorted drawings. The drawing saves as a
**`.handroute`** file (strokes + component moves) next to the board's circuit.json.
The result is a board that is also a drawing — V4 carries "the cave" written into
the copper.

**Open work lives in `BACKLOG.md`. Build history lives in `PLAN.md`. Where a
board's files live, and what Claude does when asked to open or start one, is
`FILES.md`.**

---


**Chrome on jeitinho (2026-10-21).** The page is nigredo: black, bone for the active glyph, ash for the rest, aurum for the one thing being worked on (the focused net, the outline while shaping). No islands, no boxes: fields sit on hairlines, the toast is a caption, every target is 44px. The board keeps its own FR4 and copper. `ui.html` links `studio.css` (a synced copy; refresh with `python3 studio/jeitinho/transmute.py sync studio/trilha`, never edit it). The previous Figma-dark chrome is kept in `archive/ui-figma-dark-2026-10-21.html`. Load the `jeitinho` skill before touching the chrome.

## What is here

| File | What it is |
|---|---|
| `B6-PCB-RECIPE.md` | **The settings.** Five laser layers, run order, powers, speeds, pass counts, the dialed hole cell (70%/8 passes/kerf 0.24), and how each number was measured. |
| `MATERIAL-QIMOO-FR4.md` | **The material log.** What Qimoo 1.6 mm FR4 does on the B6: proven settings, capability floors, recorded failures, open questions. Append every new bench result here. |
| `boardjob.py` | **The one laser route.** The drawing + circuit.json in, a raio board job out (`cut/<name>.board.json`: outline, finished holes, copper to keep clipped to the board, stamp); refuses a drawing that fails the check or leaves two copper regions under raio's 0.271 mm. `circuitgeom.py` holds the circuit.json readers it uses. |
| `view3d.js` + `parts3d.mjs` + `vendor/` + `package.json` / `package-lock.json` | The 3D view: our board + drawn copper + tscircuit's part bodies. See **3D view** below. |
| `server.py` + `ui.html` | The iPad drawing app: ghost autoroute, live connection checklist, net focus, component moves. See **Drawing on the iPad** below. |
| `home.html` / `home.js` / `home-draw.js` / `projects.json` | **The home**: blackboard + note, the projects, the components. See **The home** below. |
| `place.mjs` | **The placer**: moves and turns the parts for one layer (crossings, length, rim, edges, keep-outs); writes moves with rotation. |
| `ghost.mjs` | **The ghost, made here**: one-layer route at the studio's floors with KRT, one pair at a time; the unroutable pairs are the jumper map. See **Drawing on the iPad**. |
| `library/cable-output/` + `library/cable-output-n<k>[-2rows]/` (2026-11-05) | **Cable outputs**: a printed cap over n directly soldered cables; a board declares one by its pin count and the cap size follows (`rule.json`, `cable_output.py`, 18 fallback-box cards). See `docs/cable-output.md`. |
| `fastghost.py` (2026-11-04) | **The default ghost**: the board as drawn → Specctra DSN → fastroute (or Freerouting) as a subprocess → SES → `ghost.json`. Pills routed as their bounding rect, clearance kept at 0.31 where the rule is 0.3 (`TRILHA_PILL_AS=pill`, `TRILHA_CLEAR_MARGIN=0` undo them). |
| `ghostlib.mjs` / `placelib.mjs` / `worker.mjs` (2026-11-04) | The KRT ghost and the placer as libraries (the CLIs `ghost.mjs` / `place.mjs` are unchanged), and the persistent node worker `server.py` keeps in its pool (`TRILHA_POOL`, default 8, about 300 MB each). |
| `incremental.mjs` (2026-11-04) | The incremental evaluator: "if this part moved, or these two pads traded nets, how many pairs still need a jumper?", fast, in a live process. The adaptive loop that will use it is not built. |
| `tools/` (2026-11-04) | Outside programs run as separate processes: `fastroute-0.1.14/` (GPL-3.0, with its LICENSE and NOTICE; never linked) and `krt-wasm-0.1.9-dedupe/dedupe.patch`. Versions, sha256 and the GPL note in `tools/README.md`. |
| `node_modules/@tscircuit/krt-wasm/pkg-node` | KRT 0.1.9 **patched** (dedupe: same traces, a failing pair costs about a quarter of the time); the npm original beside it in `pkg-node.orig/`. A fresh `npm i` drops the patch. |
| `shapes3d.py` / `shapes3d.mjs` / `board3d.mjs` / `module3d/` (2026-11-04) | **Real part shapes** for the 3D view (merged from the trilha-3d fork): a ladder per part (cravado shelf → maker STEP → KiCad → LCSC → tscircuit → box), `module3d/` builds a module with no maker model from photos + a few measures. Design log: `docs/PART-SHAPES.md`. Needs `~/.venvs/trilha-3d`. |
| `fresh.js` (2026-11-04) | Pull-to-refresh and a "new version" line, the studio's one copy (system/optimize O13); canvases are `data-fresh="off"` so no stroke starts a pull; `#freshStrip` is the 32 px pull handle over the canvas. |
| `sandbox/` / `bench/` / `research/fastroute/` (2026-11-04) | Scratch copies of gambiarra and rev3 for the tests (never the real boards), and the forks' bench and measure scripts. |
| `docs/merges/MERGE-AB.md` | The record of the A + B merge: file by file, tests, numbers, open problems, swap and rollback. |
| `netmap.py` / `verify.py` | Pads + netlist out of circuit.json, and the independent checker the board job runs. Shared by the UI and the board job: one source of truth. |
| `tests/` | The Python side under `unittest`: `~/.venvs/trilha/bin/python -m unittest discover -s tests -v` (~30 s). See `tests/README.md`. |
| `coupon/` | The coupons' score sheets and pictures — the measurement record. (The .lbrn2 files and their generators are in `archive/2026-11-05-lightburn/`.) |
| `archive/` | Superseded coupon generators, one line each in its README on what they answered. |
| `CHANGELOG.md` | What each version brought; 0.2 is the SMD day. |
| `BACKLOG.md` | **What to do next**, ordered by value. |
| `PROBLEMS.md` | **What went wrong in the field**, symptoms only, no solutions — the raw material the backlog gets polished from. Started on The Source P2 build, 2026-08-27. |
| `PLAN.md` | The build phases and everything they taught. |
| `reference/ToR_008-*` | The last working LightBurn and drill files from the TRIBE board, May 2025. **Frozen. Do not edit.** |

---

## Running it

```bash
# a real board, from tscircuit source
cd your-board-project
tsci build                                    # writes dist/<name>/circuit.json
# draw it on the iPad (the trilha page), then, on the page: Burn → write job → drop in raio's inbox
# or from the command line, the same thing the button does:
curl -X POST http://edsons-macbook-pro.local:8481/boardjob            # writes cut/<name>.board.json, drops nothing
curl -X POST "http://edsons-macbook-pro.local:8481/boardjob?drop=1"    # also copies it into studio/raio/job/inbox (only on Edson's go)
```

Before cutting: dimensions have sources (the project's PARTS.md pattern) → a cardboard fit test of any new layout
(retired with LightBurn; a cardboard job through raio needs a small board-job variant, not built yet) → raio loads
the job, its red frame, then Edson's go → board off the bed, air ON → **stand at the machine for the cutout**.

---

## Versions of a board (2026-11-05)

When Edson floats an idea for a board ("what if we move this and drop that"), a session makes a **version** of the idea and
shows it to him fast. A version is ONE file, `vN.NN.trilha` (a zip: circuit.json, board.handroute, envelope.json, ghost.json,
meta.json), stored in `<project>/versions/` (the folder above `dist/`) with an `index.json`. The draw page shows `v2.10 ▾`
top-left: tap it for the list; a row opens that version read-only (the pen does not draw, saves answer 409); `make current`
switches; `+ minor` / `+ major` fork from what is viewed. Numbering follows cravado (v3.20, minors in steps of 10). First use
on a board makes v1.00 from the board as it is. The tsx source is NOT versioned (a `tsci build` rewrites circuit.json; the next
switch snapshots it). Code: `versions.py`, `tools/version.py`, tests `tests/test_versions.py`; merge notes `docs/merges/MERGE-VERSIONS.md`.

**Session protocol** (every session designing a PCB in trilha follows it):
1. `python3 studio/trilha/tools/version.py new "the idea in one line"` (a new approach: `--major`). It forks from what he is viewing and becomes current.
2. Make the change on the working board: the drawing through `POST /save`, or the netlist by editing the source and `tsci build`.
3. His page follows by itself within 3 s. Tell him the version number and what changed, one line, with the link `http://edsons-macbook-pro.local:8481/draw`.
4. Never edit a `versions/` folder by hand. `view` / `current` to move between ideas; never delete a version. `path|export|import` hand a `.trilha` around.
5. Not on a board unless he is designing it with you; a version per idea, not per tweak.

## The home (2026-10-22)

`http://edsons-macbook-pro.local:8481/` is the bench before the lamp is switched on,
after cravado's home: on the left a blackboard (rascunho's graphite engine, served
read-only from `studio/rascunho`, never copied), with a line to **write** and a mic to
**say** it; a note (the drawing and/or the words) lands in `notes/<stamp>.md` (+ .png)
for the trilha session to read. On the right the **projects** (`projects.json`: name,
a line about it, the circuit.json; the row shows parts, nets drawn, when it was last
saved) and the **components** the studio has footprints and models for (every
`parts/C*.tsx` beside a registered board, made by `easyeda convert`; one row per LCSC
number, naming the boards that use it). Tap a project: the lamp comes on, `/draw`,
the board page below. The sigil at the top left of that page is the way back.

## Drawing on the iPad

The autorouter connects things; it does not compose them. This replaces it with your
hand: the board's pads and netlist load into a canvas, you draw each connection with
the Apple Pencil, and a live checklist ticks nets off as they complete. The routing
becomes part of the object, the way the 2025 TRIBE board's big sweeping curve was.

The server is always on (Oraculo (`studio/oraculo`) runs it on **port 8481** from login; the
iPad icon **Trilha** → http://edsons-macbook-pro.local:8481). It serves the
board named in `current-board` beside this script. To switch boards, from any
session or terminal:

```bash
python3 "/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/trilha/server.py" /path/to/board/dist/index/circuit.json
```

That writes the pointer, adds the board to `recent-boards.json`, and the running
server shows it on the iPad's next load (no restart; a `tsci build` is picked up the
same way). With no board set, the page lists the recent boards to tap. Without a
running server the same command serves the board itself (`--port` to choose). Then:

The shape stays Figma's: one collapsible inspector at the right, the tools of the moment
at the bottom. Since the UI review of 2026-10-22 (`docs/reviews/UI-REVIEW-2026-10-22.md`) the bottom
row is **contextual**: one centred row, four groups split by a hairline, and `setView()`
is the one place that decides what shows (each element names its views in `data-in`).
A tool is a 44 px glyph, quiet; the active one is ink with a hairline under it. An act is
a lowercase word.

| group | board | connections | components | 3D |
|---|---|---|---|---|
| 1 | undo | undo | undo | undo |
| 2 · the tools | outline pen · rectangle · circle · hole · keep-out · snap 0.5 | pen · size (a dot as wide as the line; opens the size popover) · smoothness (vertical slider) · eraser | move (always on: drag a part, tap to select) · turn left · turn right · flip face · design position (ash until a part is tapped) | none (orbit) |
| 3 · the views | board · connections · components · 3D | same | same | same |
| 4 · how you look | fit · grid · info | fit · grid · copper · ghost · info | fit · grid · ghost · info | info; the flip (*copper face / bare face*) bottom left |

Info (names, pin 1, polarity, values) is one switch for the 2D views and the 3D labels.
The inspector's head holds its title and the hide switch; hidden, the same switch waits
at the same spot on the stage. **Burn** is trilha's own sigil at the bottom row's right
end, apart from the centred groups, always there and bigger than the tools (60 px); it
opens the burn screen (below).

**One inspector vocabulary (2026-10-22, Edson: "Figma's organization, our style").** Every
panel and the burn screen are built from the same few pieces, defined once in the page's CSS:
`.sect` (20 px between sections, 8 px inside) with a `.lab` title (uppercase, faint) and an
optional mono `.meta` at its right; type on jeitinho's four sizes (label 11 · meta 13 · body
15 · name 26), mono for values, serif for the names of things, sans for words. Six controls
and no others: **tool** (the 44 px glyph in the bottom row) · **act** (a lowercase word, a
hairline under it while it works or is armed) · **primary act** (one per screen: serif, aurum
hairlines above and below: *place for one layer*, *send to raio*) · **row** (44 px: name ·
meta right · faint sub line; selected = aurum name; a fact row reads word · mono value) ·
**switch** (a row with a dot, filled when on: the 3D face, the burn mode) · **field** (a faint
letter, a mono value on a hairline). **One scroll per inspector**: the panel scrolls as a
whole; nets, alerts, holes and the 3D parts list are rows in its flow, never boxes with their
own scroll. Alerts are rows (fail in the bad hue, warn and jumpers in the warn hue, a tap
flies there); the ghost's status lives only in the Ghost section, *place for one layer* only
in Components. The loading sign (a hairline sliding
along the top of the stage, a dotted line under the inspector's title) is in the busy blue.

**Four views, an inspector each (2026-10-22, Edson: "like Figma, the inspector changes
with the tool").** Board · connections · components · 3D in the island (the schematic
legend stays as a fifth). Board shapes the object; **connections** draws the tracks,
and its Ghost section remakes the ghost or **auto-routes as a test** (the ghost's lines
become strokes marked `auto`, dashed, erasable in one tap, so the board can be checked
and exported before it is drawn by hand; `POST /autoroute`, `?clear=1`); **components**
places and turns the parts (tap to select; X, Y, R and the part card in the inspector,
⟲ ⟳ in 90° steps, flip face and design position in the bottom row, the placer); 3D has its legend, the
flip and a parts list. A move is `[dx, dy, rot]` everywhere.

**The right panel belongs to the view.** Draw view shows the connections —
status lines, net checklist, alerts. Board view shows the board's own
properties. Schematic keeps the connections panel, since that is what it is
reading out. 3D is described in **3D view** below. The icon at the
panel's top right hides it; the same icon at the same spot brings it back. Fit and
grid sit in the bottom row's last group. A millimetre grid
sits under everything (1 mm and 10 mm, each fading in when it becomes legible).

**Components view and the info layer (2026-10-22).** The chip icon opens the
Components view: the pencil drags parts, a tap selects one, ⟲ ⟳ turn it 90°, the
flip moves it to the other face, ⌂ sends it home. The selected part gets the one
aurum line and a **part card** (BACKLOG S1): value, type, pad count, face,
rotation, LCSC number, and a pin table (□ pin 1 first; function from
signals.json `pins`, polarity, net). Write the bench fact once in signals.json
`"orient": {"QA": "reversed: footprint S-D-G, IRLZ44N is G-D-S"}` and the card
shows a "Seat" row (warn hue when it says reversed). The **info layer** (Layers →
Info, shown in every 2D view while on) whispers over the board in bone: the
designator in serif above each part (↓ = bare face), its value in mono below,
a hairline square around pin 1, and the polarity (+ −, K A) or a short pin
function (G D S) just outside its pad. All of it is board data, never typed in
the page: value, LCSC and pin 1 come from netmap (`comps[].value / lcsc / pin1`,
read from tscircuit's `source_component` and the port numbered 1). Strokes made
by **auto-route (test)** draw dashed and lighter so they never pass for hand
copper; **clear auto** in the Ghost section removes them and keeps hand strokes.

### Schematic view: the printable legend (dormant since 2026-10-22)

*Retired from the island on 2026-10-22: what it carried, names, pin functions,
polarity, is the Info layer now, on every view. The code stays in `ui.html` behind
`viewSchem` for the day a printed legend is wanted again; `probe()` still works.*

The artwork for the face of the board that carries **no copper**. A drawing
sheet with the blank on it: footprints, port numbers, net names, a square
shoulder on pin 1, ⌀ on every mount hole, and + / − on the electrolytic taken
from the netlist rather than typed. It reads `/board` and edits nothing — the
pen pans instead of drawing.

**Bottom left, only in this view, is the flip.** It mirrors *positions* about
the board's centre line and nothing else: every glyph stays upright, because a
silkscreen whose numbers come out backwards is one you cannot print. The tag
beside the button says which face you are reading — `COPPER SIDE · as routed`
or `COMPONENT SIDE · mirrored`. Leaving the view resets it to copper side.

**`signals.json` — what each net actually carries.** `NET_3` tells you nothing
standing at a bench; `SDA` tells you everything. Drop a `signals.json` beside the
board's `circuit.json`, or in the project directory above it, and the view prints
the real names:

```json
{ "nets": { "NET_3": "SDA", "GND": "GND", "NET_1": "D+" },
  "pins": { "QA.pin1": "S", "QA.pin2": "D", "QA.pin3": "G" } }
```

`nets` maps a net id to what it carries; `pins` gives a part-level pin *function*
where the net name does not carry it — G/D/S on a MOSFET being the case that
matters, since a TO-220's physical lead order and a footprint's pin numbering
need not agree. Both are optional; anything missing falls back to the raw net id,
which is at least always true. **It is deliberately data and not names typed into
the renderer: a silkscreen label that has drifted from the netlist is worse than
no label.** The server re-reads it on every `/board`, so edit the file and refresh
the page — no restart. Cross-check with `python3 netmap.py <circuit.json>`.

Net names on a 2.54 row stand up and read along the pin: at that pitch there is
no width for them to lie down in. The sheet has a margin, and a deeper foot for
the title block, because the outermost parts sit 5 mm from the board edge and
their names need somewhere to land.

### The burn session

**A screen, not a panel (2026-10-22, Edson: "think of the preview of forno before going to
print"); rebuilt 2026-11-05 when LightBurn was retired.** Trilha's sigil at the bottom row's right end opens it full screen
over the page; ✕ (or Escape) goes back to the view you were in. Left: the board as trilha sends it to raio (the outline,
the copper exactly clipped to the board by the server's one clip, `POST /clip`, the pads and the holes). Right, one column in
the inspector's vocabulary:

- **Board job for raio**: *write job* checks the drawing as saved (the same check as the Check button, plus raio's 0.271 mm
  isolation between copper regions) and writes `cut/<name>.board.json`; *drop in raio's inbox* (asks first) copies it to
  `studio/raio/job/inbox`; raio's answer (its reply: accepted / refused, steps, compensation) appears below and refreshes
  while raio works. Nothing fires from trilha: raio loads the job, the laser fires only from raio's page, red frame first,
  then Edson's go.
- **Files**: *.handroute* (the drawing itself).

Any unsaved change is flushed before the preview, the load or a file is built, so what goes
to the laser is what is on screen. The busy sign runs along the screen's head while it builds.

There is no save button: every change autosaves 2 s after the pen lifts (with a
15 s retry heartbeat and a flush when the page hides); only a failure announces
itself.

| gesture | does |
|---|---|
| Pencil (pen tool) | draw a trace |
| one finger drag | pan |
| pinch | zoom |
| Pencil (eraser tool) | delete traces (slide to erase many) |
| Pencil drag (move tool) | reposition a component, pads and all |
| Pencil (board view) | draw the board's outline, place holes, drag a hole |
| tap a net in the checklist | focus it — everything else greys; tap again to release |
| ⌘Z / Ctrl+Z | undo, in any view — traces, component moves, outlines, holes |

### Board view: the object

Switch to **board view** and the canvas shows the object — outline, its holes,
and the component holes as bare drills. Copper recedes to a whisper: it is not
what you are working on. The side panel becomes the board's inspector:

- **Shape** — freehand, rectangle, circle, and a 0.5 mm snap toggle.
- **Size / Position** — the real numbers, typed. Width and height scale the
  shape about its centre; X and Y move it under the parts. Committed on Enter
  or blur, never mid-keystroke.
- **Holes** — the M2/M2.5/M3 standards (clearance and bite) in a picker, a list
  of every hole, and an inspector for the selected one with exact X, Y and Ø.
- Board problems are listed underneath; tap one to fly to it.

**Touching a hole always picks it up**, whatever shape tool is selected —
nudging holes is the commonest thing you do here, and the numbers count up in
the inspector as your hand moves. Selecting a hole and choosing a size from the
picker resizes it.

A freehand outline closes itself: the tool welds the ends and keeps a consistent
winding, so the cutout polygon never depends on which way your hand travelled.
Live width × height shows while you draw.

**This is the split that matters: tscircuit is the source of the circuit —
components, nets, pads. trilha is the source of the board — outline, free
holes, and all drawn copper.** An authored board lives in the `board` section of
`board.handroute` and overrides circuit.json's outline and free holes;
component holes are never touched, because those belong to footprints.

The board is checked as an object, live in the panel and again in `verify.py`
before any laser file is written: the outline may not cross itself, every pad
and trace must sit inside it with 0.5 mm to spare, and a hole must leave a
1.0 mm web to the rim (⚠️ that web is an **assumption** until the PLAN-BOARD
Phase 5 coupon measures where it actually tears — `--edge-web` overrides it).
Moving a shape never moves what is on it: the warnings tell you what is now
wrong, and fixing it by hand is the honest fix.

Stroke ends **snap to pads** within ~1 mm, and to existing traces for junctions.
Strokes are simplified and smoothed (RDP + Chaikin) so the line stays organic without
the jitter. Width buttons set the trace width for the next stroke.

**Focus** exists for the moment that matters: pick the net you are routing and see
only its pads, its ghost, and its copper in colour. Shorts stay red even in focus —
a short is never allowed to hide.

**Move** drags a whole component (its outline shows as a handle; orange = moved,
with the offset in mm). No auto rerouting, on purpose: strokes never move with the
part, the checklist unticks by itself when a pad leaves its drawn copper, and
redrawing the connection is the honest fix. Drag a part back over its design
position to zero the move.

**The checklist** shows every net. A net ticks green when all its pads are connected
through drawn copper. A stroke that bridges two different nets turns red and raises
a SHORT alert. A stroke that passes closer than **0.171 mm** to foreign copper gets
an orange halo and a gap warning.

The faint dashed lines are the ghost, a reference of what connects to what;
the Ghost button hides them, and a completed net's ghost disappears on its own.

**The ghost is made here now (2026-10-22, `ghost.mjs`).** tscircuit's own routers are
all-or-nothing and skip a board over 50 connections, so the sunrise board arrived
with no ghost at all. `ghost.mjs` routes one pad pair at a time with KRT (KiCad's
routing tools compiled to wasm, local, no network: `@tscircuit/krt-wasm`), on one
layer at the studio's floors (0.3 mm trace, 0.3 mm gap), feeding every routed trace
back as an obstacle; GND goes last. ~5 s an ordering, a few orderings per run. It
writes `ghost.json` beside the circuit.json, which `netmap.py` prefers over
tscircuit's autoroute while it is fresh (made from that circuit.json). **The pairs it
cannot route are the jumper map**: dotted straight lines in the warn hue on the
canvas, and `⤼ JUMPER` rows in the alerts, tap to fly there. The alerts' ghost line
("108/139 pairs on one layer") remakes it with more orderings on a tap; a board with
nets and no ghost gets one made when it opens. It only draws the dashed guide: the
Pencil still makes every trace, and autoroute assist stays killed (Edson, 2026-08-25).
Install: `npm i --ignore-scripts` in this folder (the versions are pinned; core must
match math-utils or it will not import). Research and the trial on rev1:
`research/ghost-krt/`.

**fastroute is the default ghost (2026-11-04).** `fastghost.py` writes the board as
drawn to a Specctra DSN, runs `tools/fastroute-0.1.14/fastroute` as a separate program
(GPL-3.0, never linked) and reads the SES back into `ghost.json` (which now carries
`engine` and `layers`; the ghost line ends with the engine's name). Fewer jumpers than
KRT on every board measured: gambiarra 31/31 with 0 jumpers (under a second), rev3
121/134 with 13 (10 s), against KRT's 28/31 and 103/134. `?engine=krt` on `/ghost` or on the page's
address keeps KRT (now patched and in the worker pool); `fastroute-j`, `freerouting` and
`freerouting-j` are wired too, but the Freerouting jar is not in the folder and those
two refuse with a clear message. `TRILHA_GHOST_ENGINE` changes the default. "N
orderings" means nothing to fastroute: its effort is fixed (multi-start 4, 10 s).

**GND is never a plane (rule, 2026-11-04).** `make_ghost`, `/place` and `fastghost.py`
ignore any `"plane"` in a drawing or a placement file and route GND like every other net
(Edson caught it on gambiarra: the plane left no ground trails in the drawing). The key
is left in the file as it is. verify's pour still reads it.

**The placer (`place.mjs`, 2026-10-22).** 31 jumpers on the sunrise board was a lot, so:
the circuit was checked as a graph (`networkx`, in `~/.venvs/trilha`): with GND left
as a plane it is planar, so the crossings were placement, not circuit. The alerts'
line "place the parts for one layer" (tap twice) moves and turns every part: cost =
ratsnest crossings (an MST per net, the plane left out) + trace length + parts kept
1.2 mm apart + inside the rim + connectors on an edge + nothing but its owner over a
keep-out; simulated annealing, a few seconds. **Moves can carry a rotation now**:
`[dx, dy, rot]`, about the part's design centre in 90° steps, in `netmap.apply_moves`,
the page and the 3D alike (a rect pad turned 90° swaps width and height). The old
moves go to `handroute-history/` first; strokes stay; the ghost is remade. What the
placer may do is `placement.json` beside the circuit.json: `plane`, `edge` (parts
held at the rim), `fixed`, `swaps` (pins of one part that may trade nets, e.g. the
XIAO's D0–D10; reported, applied by hand to the tsx and the firmware, `--swaps`).
**The plane** is a board choice saved in the drawing (`"plane": "GND"`): the page
treats it as the pour (no ghost, no checklist row) and the burn session's minimal
isolation mode follows it. On rev1: 43 → 0 crossings, and the ghost went from 31
jumpers to 11 (ratsnest crossings are not routability: pad order around a chip and
clearances still cost some). So the page's "place" runs **routing in the loop**: several
placements from different seeds (`/place?candidates=N`, 4 by default), each ghosted on
a scratch copy, and the one the router likes best wins (fewest jumpers, then crossings,
then length). A keep-out travels with its part (the XIAO's underside), in the
converter, the page and the router; a part is as big as its pads reach (hold-down
tabs); mount holes keep pads 1 mm off; a connector lies along its rim. The sunrise
rev 2 board (22 parts, 6 connectors) placed to **38/38 pairs routed, 0 jumpers**,
GND as the plane, in 30 s.

*2026-11-04:* the plane is no longer left out here (the rule above). `/place` runs its
candidates side by side in the node pool, each judged by KRT with 3 tries (rev3, 4
candidates: 41.5 s with the fastroute ghost, 31.6 s with krt; the old tool took 552 s); `?placement=placement*.json` picks the placement file. The final ghost
comes from the chosen engine: fastroute remakes it on the winner's moves, `engine=krt`
reuses the winner's KRT ghost. Open: on rev3 the KRT-chosen candidate routes worse with
fastroute (118/134) than the drawing as it is (121/134), so the candidates should be
judged with fastroute (BACKLOG). The placer still sees pads, not bodies:
`studio/trilha-envelope` (whole components, 3D bodies kept apart) is built beside the
tool and not merged yet.
Everything saves to **`board.handroute`** next to the circuit.json — strokes and
component moves in one JSON file — with a timestamped snapshot in
`handroute-history/` at most once a minute. (Boards drawn before 2026-08-25 had a
`traces.json`; it is read as a fallback and migrates to `.handroute` on the first
save.)

**The UI is not trusted.** The converter re-verifies the saved file independently
(`verify.py`): every net complete, no two nets bridged, no gap under `--floor`
(default 0.171 mm, the proven value), with any component moves applied identically
on both sides. It refuses to write a laser file otherwise. Two constants were tuned
the hard way and matter:

- contact tolerance is **0.08 mm** — it must be *below* the minimum clearance, or a
  trace passing legally close to a foreign pad reads as touching it
- hand-drawn widths are **never widened** by `--min-trace`; the verifier validated
  the drawn geometry and widening afterwards would invalidate it

### Faces, keep-outs and the SMD rules (2026-10-22)

The board went SMD (`PLAN-SMD.md`). Three things came with it:

- **Every part has a face.** `/board` gives each part a `kind` (smd · tht · mixed,
  read from its pads) and a `face`: an SMD part sits on the **copper** face and goes
  through the hot plate; a part with holes is pushed in from the **bare** face and
  soldered on the copper face after reflow. In Move mode the face is written under
  the part's name; **double-tap a part to flip it** (for the same-side through-hole
  experiments). An override lives in `board.handroute` as `faces: {"J1": "copper"}`.
- **Keep-outs**: no copper may be drawn here (an antenna, a module's underside).
  Board view has a keep-out tool: drag a rectangle, name what it protects. They come
  from the circuit too (tscircuit `pcb_keepout`). A trace through one refuses the
  laser file; in `--moat` mode the keep-out is cleared over the plane.
- **The SMD rules** live in `verify.check_smd()`, one source for the page (`/checks`,
  refreshed after every save, listed with the alerts) and the converter:
  `pitch` (pads of different nets closer than the floor: FAIL; finer than any SMD
  coupon has cut, 0.30 mm: WARN), `neck` (a trace wider than 0.6× its pad's narrow
  side wicks the solder off the joint), `iron` (an SMD pad within 2 mm of a
  through-hole joint leaves no room for the iron), `pull` (a surface-mounted
  connector holds its cable by copper alone: give it a cable-tie slot or glue),
  `keepout`. The numbers are constants at the top of that block and are
  **provisional until the hot-plate coupons** (PLAN-SMD, "The order", step 3).

The board job and the envelope need numpy and shapely; `server.py` runs its subprocesses with `~/.venvs/trilha`
when that exists. `TRILHA_BOARD=<circuit.json> python3 server.py --port 8499` serves
one board for testing without touching the iPad's pointer.

### 3D view (2026-10-22)

The board as it will be in your hand. Its own viewer (`view3d.js`, three.js 0.160
vendored in `vendor/`, no CDN), loaded the first time the cube is tapped.

- **The board is ours**: the outline (drawn or tscircuit's), 1.6 mm FR4, every hole;
  copper = the drawn strokes + the pads, 35 µm on the copper face. Nothing else:
  the laser clears the rest.
- **The bodies are tscircuit's**: `server.py` runs `node parts3d.mjs`
  (circuit-json-to-gltf 0.0.155, MIT) and caches `parts.glb` beside circuit.json,
  rebuilt when circuit.json is newer. Its board is dropped. A part's own model
  (LCSC/KiCad URL) is fetched once into `<project>/models3d/` and then works
  offline; out of reach, that part falls back to its footprint body and the caption
  says so. Order: measured body (the table in `view3d.js`, per board: The Source's
  pin-header footprints carry a bent resistor, a can, a TO-220) → tscircuit body →
  an honest box. No node or no install: boxes for every part, and the caption says so.
- **Faces**: `face: copper` parts sit on the copper face; `face: bare` parts are
  mirrored through the board, body under the bare face, leads through the holes.
  The mirror keeps every lead in its hole, so an asymmetric through-hole body that
  looks mirrored is the footprint telling you it needs mirroring at design time.
- **Flip** (bottom left): turns the board over about its vertical axis, copper face
  ↔ bare face; copper face first. Designators float above every part, faint when the
  part is on the far face; a dot marks pin 1 on the near face. Component moves apply.
- One finger or the Pencil orbits, two fingers pinch and pan; mouse drag, wheel,
  right-drag. It renders only when something changes.
- **Info layer + panel** (2026-10-22, all in `view3d.js`, fills ui.html's `#p3dBody`):
  the Info toggle (`#info3dB`) shows names + the value (`c.value`, cut at 14 chars),
  "bare" for bare-face parts, pin 1 as a square + "1", and polarity marks just
  outside the pads: `signals.polarity` (+ −), diode pad names (A K), MOSFET
  `signals.pins` (G D S, one mark per group). DOM overlay, so never occluded; faint
  on the far face. The panel: Bodies (n tscircuit · n measured · n boxes, and one
  "why" per fallback reason), Face (same as the bottom-left flip), Parts (44 px rows,
  body source + move rotation): tap lights the part in aurum, camera still; tap again
  releases. Rebuilt on every `render3d()`, so moves and turns follow. A move's
  rotation turns the body about the design centre exactly as `applyMoves` turns the
  pads (checked on rev2: every body centred on its pads, JP1/U1 turned +90° and back);
  boxes used to count the turn twice (fixed: they take the design `brot`).

Install once (the flag is required: jscad-electronics ships a broken install script):

```bash
cd studio/trilha && mkdir -p node_modules && xattr -w 'com.apple.fileprovider.ignore#P' 1 node_modules
npm i --ignore-scripts      # pinned by package.json + package-lock.json
```

`server.py` finds node on PATH or in `~/.nvm` (the iPad runner has no nvm on PATH).
The prototype and its notes: `research/smd-3d/`; screenshots in `research/smd-3d/shots/`.

### Why tscircuit rather than Gerber

`circuit.json` carries the board outline, every hole with its real diameter, every pad
and every routed trace in **one millimetre coordinate system centred on the board**. So
holes are exact rather than re-derived, the outline is a real polygon rather than
stitched from Gerber segments, and **there is no registration step at all**, because
nothing was ever in separate files.

### The negative

The one thing `circuit.json` does not hand you is where copper has to be *removed*.
`--clear` computes it: paint every pad and trace into a boolean raster, grow by the kerf
pullback, subtract from the board, then march the boundary back out to polygons and
simplify. Copper islands come out as their own loops, so LightBurn's even-odd fill
leaves them standing.

### Trace width

`--min-trace` (default **0.8 mm**) is a floor: any trace the router drew narrower gets
widened to it. A laser board has no plating and the kerf eats the edges, so fab-house
widths are too thin. For reference, the 2025 TRIBE board's Gerber has exactly one
stroked aperture, **0.508 mm (20 mil)**, and everything else is region fill.

`--trace-width` forces every trace to one width, ignoring the router. `--min-trace 0`
keeps the router's widths untouched.

⚠️ **tscircuit's autorouter drew 0.15 mm on the test board.** Whatever the router picks,
check it. The tool prints the router's widths and says how many it widened.

### The short check

Widening traces and pulling the clear region back both make copper grow, and growing
copper is how two nets become one. So the tool counts **connected copper regions** in
the design and requires that number to survive both operations.

It counts components, not boundary loops. Those are not the same thing and using loops
was wrong: one region with a hole in it has two loops, and two nested regions have two
loops as well. The failure message names which operation did the damage:

```
FAIL copper that is separate in the design gets fused: widening to 0.80 mm
     (6 regions -> 4) and the 0.05 mm pullback (4 -> 3). The finished board
     would be shorted.
```

**A 0.8 mm floor needs room.** On a tightly packed board it will short things and the
tool will refuse. The fix is to spread the placement, not to lower the floor.

⚠️ **`--pullback` is kerf compensation, not design clearance.** Copper survives that much
wider than drawn, so a large value fuses nearby traces into a short that looks
deliberate on the finished board. Default is 0.05 mm. The tool counts copper boundary
loops before and after the pullback and **fails the run if the count drops**, which is
what catches a fused pair before it reaches the laser.

### What it checks before you cut

Every hole inside the board outline · no duplicate holes · holes too small for a laser
the coupon has not yet qualified · multi-layer boards, which this single-sided process
cannot make · circuits with no routed traces · the fraction of board actually cleared ·
and the pullback merge check above.

**Registration is solved, not guessed.** The drill file and the SVG do not share an
origin, so the tool finds the offset by minimising the distance from every drill hole
to the nearest piece of copper. A pad is a ring around its hole, so at the right offset
that distance collapses to about the pad radius. On the 2025 board it lands at
**0.270 mm** and the naive bounding-box fit lands at 0.853 mm, which is how you can
tell the minimum is real. Above 0.45 mm the tool warns; above 0.9 mm it fails and tells
you to pass `--iso-offset` yourself.

---

## The Gerber route (retired 2026-11-05)

`gerber2lbrn.py` (Gerber set from Flux or KiCad + pcb2gcode) made the 2025 TRIBE board. It wrote LightBurn files, so it is
in `archive/2026-11-05-lightburn/` with the rest. A board from another tool would need a board-job importer; none exists.

## What this does not do

- No double-sided boards: vias would need through-plating this shop does not have.
  GND as a plane (`--moat`) is how a single layer breathes. *(2026-11-04: the ghost and
  the placer route GND as a net; a second layer is done by hand as wire bridges, e.g.
  gambiarra's 8 hub-to-hub wires.)*
- No solder mask, no silkscreen ink. Text is laser-marked into the copper; the bare
  side can be marked too (BACKLOG).
- No pitch finer than the coupons have proven: 0.30 mm drawn gap for SMD until
  coupon 1 of `PLAN-SMD.md` says otherwise; the checks refuse under 0.171 mm.
- The ghost and the placer draw guides; the Pencil makes every trace.

---

## Machine

ComMarker B6 MOPA 60 W, driven by raio (`studio/raio`, :8877) since 2026-10-22; LightBurn
1.7.08 (device `B6 Mopa`) cut every board before that. General material settings for engraving and cutting metal live in `tools/B6-Mopa/MATERIAL-SETTINGS.md`. **Those are for solid copper, brass and aluminium sheet.** PCB foil is 35 µm on FR4 and wants a different recipe, which is why it has its own file here.

## Motion (jeitinho, 2026-10-23)

The page carries the register of gestures from `studio/jeitinho/MOTION.md` through its `studio.css` and `motion.js` copies (refreshed by `python3 studio/jeitinho/transmute.py sync <this folder>`; never edited). **The one element: edge.** The board's real outline carries a busy-blue running dash while the machine works on the board (the ghost routing, the checks after a save, the burn file building, the send), rests red on a failed check or a refused file until the hand moves, rests green when the file is sent to raio, then fades to the 1px rule. The board, the copper and a trace being drawn never animate. `server.py` serves `/motion.js` beside `studio.css`. Its study, with every state playable without the machine: `studio/jeitinho/research/motion/studies/trilha/`.
