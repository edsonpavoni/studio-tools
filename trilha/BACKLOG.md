# trilha — backlog

One list, ordered by value. Grab the top item that fits the day. History lives in
`PLAN.md`; settings live in `B6-PCB-RECIPE.md`; nothing here is urgent — the tool
already makes working boards (V4, The Source P1b, 2026-08-24).

## Ghost and placer after the merge (2026-11-04)

- **In progress · envelope integration.** `studio/trilha-envelope` (built beside the tool, not merged): every placer, search and hand move acts on whole components, pins plus the 3D body, no two bodies overlap, `gap` 0.5 mm (Edson's rule). `envelope.py` + `envelope.schema.json` + gambiarra's fixture; `place_hook.md` says file by file what changes in trilha. A move is accepted only if `layout_problems()` is empty; `fixed` means "not moved by the placer", not "trusted". To do: agree the hook with the Trilha session, copy the fixture to the board's `dist/index/envelope.json`, wire it into `place.mjs` and the page.
- **Next · the adaptive loop, and a live view of the search.** Try something, read the result, pick the next try, over placement (with anchors), pin swaps and bridge hubs, on `incremental.mjs` (built, unused). The page shows the search as it runs: the board moving, the pair count. (Today's gambiarra search ran in a scratch script, sweep3/gen3 and fasteval, with no view.)
- **Next · the placer judges with fastroute.** `/place` picks the candidate KRT likes best, and fastroute then routes it worse (rev3: 118/134 against 121/134 on the drawing as it is). fastroute takes about 10 s a candidate on rev3, so 4 fit in the pool. (MERGE-AB, open problem 1.)
- **KRT's pill and keep-out gaps.** KRT leaves 0.218 mm to J1's pill on rev3 (it sees the round-ended pill; the laser cuts its bounding rect) and enters the U1 keep-out by 0.055 mm in 2 places. In live before the merge too. Fix: give KRT pills as rects, in ghostlib's obstacle list. (MERGE-AB, open problem 2.)
- **README note: `tools/README.md` points at deleted folders.** Cleanup round 2 (11-04 07:25) removed `~/.local/share/trilha-fast` and `trilha-fastroute`, where that page says the fastroute source tarball (the GPL wants it to travel with the binary if the folder is ever shared), the Freerouting jar and the patched-krt backup live. Say where they are now, or that they are gone and how to fetch them again.
- Smaller, from MERGE-AB: the page still says "N orderings" when fastroute routes; a fresh `npm i` drops the krt patch; fastroute is an arm64 build of this Mac.

## Autoroute review (Edson, 2026-11-03 23:13) — ◐ partly done 2026-11-04

- **Done 2026-11-04:** the review ran as two forks, both merged. **fastroute** (a Specctra router derived from Freerouting, run as a separate program) is now the default ghost: gambiarra 31/31 pairs with 0 jumpers on the "two halves + 8 bridges" board (0.8 s; KRT 25–28/31), rev3 121/134 with 13 jumpers (KRT 98–103). KRT got a dedupe patch and a worker pool. The short pairs the hand could draw now route.
- **Still open:** wire links as a first-class thing (each gambiarra bridge is still two nets joined outside the netlist: VMOT / VMOT_R, GND_L / GND_R, …); the bodies on the other face are the envelope item above.

- **Look at how the ghost autoroute really works and whether a better one is worth building.** Evidence from the gambiarra board (Nov 3): the one-layer ghost leaves 4–5 of 18 pairs unrouted on a crowded 139 × 36 board, including SHORT ones (10–15 mm between a switch and a link cap) that a hand can clearly draw; it routes pair by pair in a few orderings at 0.3/0.3 mm, with no rip-up-and-retry, no sense of the parts' bodies hanging on the other face, and no wire-link ("second layer by hand") awareness: a link is two separate nets joined outside the netlist.
- Questions to answer: how it picks orderings; whether rip-up and reroute, a maze router with cost on the plane, or a push-and-shove step would clear the short ones; whether declared wire links (`links` in the circuit, joined in verify and the ghost) should be a first-class thing; what the best open-source single-layer routers do (Freerouting, TopoR ideas) and whether one can run on a crowded board at the studio's floors.
- Wire links as a feature: pad pairs the drawing treats as connected through a wire (cap pairs below the board, soldered by hand); shown on the page as a dotted line between the pads; checked by the verifier as one net.

## 0.3 · sonho → gambiarra → profissa (Edson, 2026-10-23 01:20)

- ★ **Every pin carries its source; a guessed pin cannot be wired.** (Edson, 2026-10-28 18:50, after PROBLEMS.md G1: CAN_H · GND · CAN_L was drawn as H · L · GND while the manual sat in the library.) Each pin on a `bench.json` module gets `src`: `manual p.N` · `silkscreen (photo)` · `measured` · `guess`. A `guess` pin draws dashed and amber on the sheet, and any step whose wires touch it stays locked until the source is a document or a measurement. When a part's library card has a PDF, the session reads the pin page before drawing the module, and the card shows that page first in *look*. Before power, a step called **"pins against the paper"** lists each connector with its documented order beside the colours actually used.
- **The meter is part of each measuring step**: dial position, which jacks (COM + VΩmA, never 10 A), and what a good reading looks like on that range (PROBLEMS G5).
- **Colours live on the part, not only in the key**: when a connector is replaced by bare wires, the step asks for a tag (tape + letter) on each wire (G3).
- ★ **gambiarra delivers a core firmware.** (Edson, 2026-10-28 21:33.) trilha's job on a bench is not to make the piece move. It is to hand over a **core firmware**: every part brought up and proven, every important variable and setting exposed, a clean API (commands + a C++ interface), and a log. Other sessions build motion and behaviour on top of it without touching the core. That means:
  - The core is trilha's: written, flashed and tested by trilha on the bench.
  - The behaviour layer belongs to the piece's session (for Sunrise/Sunset, ss), which builds on the core's API and never edits the core.
  - The core ships with its own README: the API, the limits, what each part's `.trilhaPart` says, and the bench tests that prove each function.
  - A gambiarra stage is "done" when the core passes its test ladder, not when the sculpture moves.
- ★ **Every part has a `.trilhaPart` file, written for LLMs, not for people.** (Edson, 2026-10-28 21:26, after a night of GIM4305 trial and error.) One file per part in `library/<part>/`, plain Markdown + YAML front matter, dense, every claim tagged with its source (`[S#]` doc · `[measured <date>]` · `[inferred]`). It opens with a **"read this first"** block: the facts that break code or wiring if missed. **Depth follows the part.**
  - **Simple parts** (a CAN board, a PD trigger, a resistor): the pinout with its source, a photo, the model number, ratings, and how to check it with a meter.
  - **Complex parts** (motors with drivers, MCUs, anything with firmware or a protocol): the full config tree with each parameter's *real* unit, the protocol byte by byte, the internal code lineage and what it does with each command, known problems from the community, minimal correct code, ranked open questions.
  - The first one is `library/gim4305-10/gim4305-10.trilhaPartDoc` (research agent, Oct 28). Its shape becomes the template.
  - A session that writes code or draws wiring for a part reads its `.trilhaPart` first; the bench's open questions link back to it.
  - **Lessons that belong in these files (Oct 28):**
    - the GIM's CAN timeout is labelled "cycles" on the device, while the manual says ms;
    - the driver only replies to a frame;
    - boot order matters: 15 V (PD) first, then the XIAO;
    - an RS485 connector is fragile, so plan menu work as one batch.
- **Measurement points on the drawing, for gambiarra wiring too.** When Edson has to measure, the UI shows *where*: probe points marked on the sheet (red probe here, black probe there), the expected value and range beside them, and a place to give the reading back: a number, a yes/no, or a typed note, whichever the step needs. Boards already do this on the board view; a bench of loose modules and wires needs the same, drawn on the wiring sheet. (Edson, 2026-10-28)
- **Show the multimeter setting, not a picture of the meter.** Each measuring step shows the dial symbol to set (Ω 200, Ω 20k, V⎓ 20, beep) and the jacks (COM + VΩmA, never 10 A), plus what the screen shows for good, bad and over range ("1"/OL, which read as "0" more than once tonight). (Edson, 2026-10-28; with PROBLEMS G5)
- **Batch the tests behind a fragile connector.** When a check needs a connector that wears out (the GIM's RS485 header), trilha plans every test that uses it as one session with its expected results written first, instead of plugging it in and out per question. (Edson, 2026-10-28 21:16: "We are trying too much without understanding.")

**Not to be built before the Ashley video is sent.** Research done the same night:
`research/0.3/README.md` (index), `PROBLEMS-REPORT.md` (160 problems, the 22 costliest,
the table of which information belongs where), `PROPOSAL-0.3.md` (the three views, the
`.trilha` folder + ledger, the build order 0.3a–g, decisions for Edson), and eleven
evidence reports. Rendered at http://localhost:8875/trilha/research/0.3/README.html

- **Trilha works with the stages of a project.** Three views that live together and
  feed each other, not a wizard: **sonho** (the dream: goal, parameters, a fun
  schematic Pavoni-style / Bret Victor-inspired, the components for the gambiarra and
  a mirrored list for the profissa, estimated prices so a price point can be moved),
  **gambiarra** (EVT: the Frankenstein of boards glued together; trilha helps wire the
  bench board, test, iterate — the bench page of 2026-10-23 "Two Rollers, one XIAO,
  one 15 V PD board" is the first example), **profissa** (DVT → PVT: the real board,
  shaped to the enclosure, environment/EMI/drop, then made exactly as sold; cut on the
  B6 with raio, or ordered from JLCPCB and the like). The flow is fluid: dream → small
  gambiarra → update the dream → profissa → a problem → a little gambiarra → update
  the dream → a new board.
- **Pente fino**: assisted probing of a board to find and solve problems; the Felix
  systematic test (before and after a board is closed and goes to a collector) is the
  prior art in the studio.
- **Simulation of the whole system**, Bret Victor style: see a system to understand it
  (would have helped the OW calibration).
- **The file is `.trilha`.** Extremely connected to the Claude agents (cravado, forno,
  raio). Best open source first; reverse-engineer what we must. Open to the community,
  built for the studio.
- **Why**: the tools exist so Edson spends time in creativity, not in technical details
  already known, and not in the errors that cost days to find. Research step one:
  every hardware project we made together, every bug that took long, what information
  in the right place would have prevented it; then a workflow that puts that
  information in the right moment of the tool.
- UI mock (2026-10-23 20:10, Edson's ask: polish 0.3 on the Sunrise/Sunset board): `research/0.3/ui/index.html` → http://edsons-macbook-pro.local:8875/trilha/research/0.3/ui/ · notes `research/0.3/UI-0.3.md`. Still no building.

## SMD (2026-10-22, PLAN-SMD.md — the sunrise/sunset board is the background)

Edson picked A–D for now; E, F, G "soon".

- **A ✅ foundations** — face per part, SMD pads through the whole chain (The
  Source's job byte-identical before and after), keep-outs. In.
- **B ⏳ 3D view** — own viewer on jeitinho, tscircuit bodies, our board + copper,
  the flip. Being built.
- **C ⏳ design time** — the sunrise rev-1 board in tscircuit with LCSC parts;
  the part card before tracing (S1) still open.
- **D ✅ checks** — pitch / neck / iron / pull / keep-out in `verify.check_smd()`.
  Numbers provisional until the coupons.
- **E soon: outputs** — paste stencil (.lbrn2 + SVG, aperture check), assembly sheet
  copper face, after-reflow list bare face, cable-tie slots + card-edge tongue.
- **F soon: bench** — coupon generators (SMD gap ladder, pull test, the flat-header
  test board), hot-plate card in the burn session.
- **G soon** — two clients overwrite each other (FILES.md), probe() in draw view +
  bring-up checklist (S5, S7), split-screen layout (S11).
- **Four views + inspectors ✅ (2026-10-22)** — board · connections (new ghost,
  auto-route test) · components (select, turn, flip, part card, info layer) · 3D
  (info layer, legend, parts list). Open: J1's 3D body sits 1.6 mm off its pads in y
  (unexplained); the XIAO has no 3D model (a box); a "goes in reversed" flag per part
  lives in signals.json `orient` and no board sets it yet (S1).
- **Placer ✅ (2026-10-22)** — `place.mjs`: with GND as the plane the sunrise circuit
  is planar; the placer took it 43 → 0 crossings and the ghost 31 → 11 jumpers.
  Moves carry rotation now. Routing in the loop since the same day (best of N
  placements by the router's jumper count): sunrise rev 2 → 0 jumpers. Open: pin
  swaps applied to the tsx + firmware (the placer reports them with `--swaps`); the
  plane-island check and thermal spokes in the converter (PLAN-SMD, "grounding as a
  plane").
- **Ghost ✅ (2026-10-22)** — `ghost.mjs`: the one-layer ghost made here with KRT,
  jumper map on the canvas and in the alerts. Open: a "GND left to the plane" mode
  (17 of rev1's 31 jumpers are GND pairs), and Freerouting as a second opinion once
  its DSN carries every pad (research/ghost-krt/).

Item 2 below is superseded by B. Items 3–5 (the bare face) lose their reason: the
bare face is no longer where Edson assembles. Kept for the record.

## Next

1. **🔴 BENCH DAY: prove a drawn board in copper** — the Board tool is BUILT
   (P1–P4, `PLAN-BOARD.md`) but nothing hand-shaped has been cut yet. One
   session, three questions: (a) does an organic perimeter ≥150 mm release
   clean on the proven cutout recipe, (b) where does the FR4 web between a hole
   and the rim actually tear — ladder 0.6/0.8/1.0/1.5 mm, which confirms or
   raises the assumed `--edge-web 1.0`, (c) **border burn on the cutout edge**,
   Edson's one critique of V4 — run the S85 square from `make_mount_coupon.py`
   (85%/8; the hole ladder proved less power = less char), compare edges.
   Then cut one real Pencil-drawn board. Score everything into
   `MATERIAL-QIMOO-FR4.md`.
2. **3D shows the board from the wrong side:** every part is drawn rising from
   the same face the copper is on (`ui.html`, `render3d`: pads at z +0.02, bodies
   from `box(..., 0, bd.z, ...)`), which is a board that cannot exist. This is
   single sided: copper underneath, every component pushed in from the bare FR4.
   Put the copper on the underside, bodies on top, and open 3D on the component
   side, because that is the side Edson assembles from. The mirroring is the
   point rather than decoration: read from the component side the whole layout
   flips, and that is exactly where a part goes in backwards. A flip control
   (copper side / part side) covers both, and it is the same control the back
   side art will need. The 2D draw view is the copper view, correct as it is,
   and stays put.
3. **A recipe for engraving the bare side:** `B6-PCB-RECIPE.md` covers copper
    clear, holes and cutout. Marking bare FR4 is a different material problem,
    epoxy and glass with no copper to absorb, and it has no numbers at all yet.
    Coupon ladder with the same discipline as the hole ladder: power x speed x
    frequency x passes, scored for contrast, for legibility at small text, and
    for how little it eats of the 1.6 mm. Two unknowns decide the whole thing
    and should be answered before any ladder is cut:
    - **Registration.** The back has to line up with holes cut from the front.
      Flipping the board is easy, landing it back in the same coordinate frame
      is not. Likely answer is a jig that pins the mount holes, which would make
      the Ø2.0 mount standard load bearing for a second reason. Half a mechanism
      exists already: `COPPER_REF` (`circuit2lbrn.py:393`) is a zero power, output
      off layer that exists only to be looked at in LightBurn. Mirrored onto the
      back job it gives you something to eyeball against, though it aligns the
      art to the file and not the file to the physical board.
    - **Order and heat.** Engrave before or after the copper side is cut, and
      does marking one face lift or discolour the copper on the other. Cheapest
      test is a coupon carrying copper on its reverse.
    Score into `B6-PCB-RECIPE.md` as its own cell, material behaviour into
    `MATERIAL-QIMOO-FR4.md`.
4. **Component tags on the bare side:** the reason to want any of this. V4 in
    hand is blank green on the side you populate, so every part is placed by
    counting holes against a screen. Generate from `circuit.json`: the
    designator next to each footprint, plus the marks that stop a part going in
    wrong. Get the mirror right, it has two halves that go opposite ways. The
    board is turned over to be engraved, so footprint POSITIONS mirror relative
    to the copper job, while the GLYPHS must still read normally on that face.
    Mirror the text and you have engraved it backwards.
    - `C1` polarity, + at the square pad, and the can outline
    - `QA`/`QB`, which way the TO-220 tab faces
    - `JP`/`JS` pin 1, and which end the XIAO's USB port sits at
    - `JU`, `PA`/`PB`, `LA`/`LB` pin 1, and net names on the pod and laser
      headers so a cable cannot go in backwards
    - **values on the axials**, `120R` and `10k`. RGA/RGB and RPA/RPB sit next
      to each other, look identical at arm's length, and swapping them is the
      easy mistake this item exists to prevent.
    Layout has to dodge holes and component bodies, and the minimum legible text
    size is an output of 3 (the bare-side recipe), not a guess.
5. **The bare side as artwork:** the copper side carries the cave, the other
    face is blank green. Same principle as the copper, drawn by hand here rather
    than generated. The structural implication is worth settling before anything
    is drawn: strokes carry only `{pts, w}` and have no side, so `.handroute`
    grows a per face stroke layer. Note that "layer" already means two other
    things nearby and neither is this one: `circuit.json` pads and segments
    carry a tscircuit `layer` that the converter filters to `top`
    (`circuit2lbrn.py:86,112,135`, with the num_layers warning at :534), and a
    LightBurn `Layer` is a cut pass (HOLES_A, CUTOUT, CLEAR_1) rather than a
    face. This is a third thing, and the converter grows a second output, mirrored and cut with
    3's numbers instead of the copper recipe. The tags from 11 and the drawing
    share one surface, so they want composing together rather than one being
    dropped on top of the other.

    *(2 stands alone. 3, 4 and 5 are one chain in that order: nothing gets
    tagged or drawn on the back until the recipe exists. All four asked for by
    Edson 2026-08-26, off the V4 board in hand. None of it is needed for a
    working sculpture, so it lands after the burn.)*

6. **`--pad-grow`** — fatten footprint pads in the negative when a footprint's
   annulus is too thin around the finished hole. V4's rings were saved by the hole
   dial-in; the next dense board may need the pad-side lever too.

## Later

7. **Cooling pauses between hot stages** — the hole interleave already cools per-hole;
   this would add dwell between layers (holes → clear → cutout). LightBurn has no
   native inter-layer pause, so it means a zero-power travel layer. Decide only if a
   board shows heat damage the interleave doesn't cover — V4 didn't.
8. **`--tabs`** — cutout tabs so a board can run unattended. Today's rule (6 passes +
   stand there) works; tabs only matter if unattended cutting ever becomes real.
9. **Width coupon** — `make_width_coupon.py` / `coupon/B6-WIDTH-COUPON.lbrn2`, unrun.
   Would prove 0.2 mm traces (0.3 is proven and is the current floor).
10. **Long perimeters** — cutout proven on 10–30 mm squares and one 60×40 board; a
   100 mm edge is still untested (recipe doc, known unknowns).

## Deferred by Edson (2026-08-25)

- **File management in the app** — opening, starting and naming boards. Parked
  until after the burn. Until then Edson asks Claude to open or start a board and
  Claude keeps the folders in order; the convention and the parked ideas are both
  in **`FILES.md`**. One idea in there is not really a feature and should jump the
  queue whenever this restarts: **two clients on one drawing overwrite each other
  silently**, which is the only way to lose an afternoon here.

## Considered and killed (2026-08-25, Edson's call — don't re-add without him)

- **Autoroute assist** (click a net, software finds a route around drawn copper) —
  killed. Against the point of the tool: the Pencil is the only thing that makes
  copper, and an obstacle-aware router is a lot of software for a tool that is lean.
- **Full bundle file format** (one file carrying circuit + traces + everything) —
  killed for now. The `.handroute` extension survives as the save file (strokes +
  moves), but circuit.json stays the design source.
- **Real 3D component models** (instead of the honest boxes) — not ours to build;
  it lives upstream in tscircuit's viewer and doesn't make a better board.
  *(2026-11-04: overtaken with Edson's yes of 11-03. Real part shapes came in with the
  trilha-3d fork, `shapes3d.py`, because hanging modules needed true bodies; see
  `docs/PART-SHAPES.md`.)*
- **Name** — resolved: the project is **trilha** (was PCB-Maker), the save file
  is **`.handroute`**. "pcb-art-tool" rejected as generic.

## Done (highlights — details in PLAN.md)

- 2026-08-25: **the Board tool, P1–P4** — the board outline is drawn here now,
  freehand or as exact primitives, with mount holes, typed sizes, 0.5 mm snap,
  and copper fading while shaping. Verified as an object in the UI and again in
  `verify.py`. 3D extrudes the real shape. **Not yet cut in copper: P5.**
- 2026-08-25: UI restyled Figma-like per Edson's direction — deep green accent,
  three floating icon islands (drawing / views / undo+save), pencil-size and
  vertical-smoothness popovers, sidebar reduced to connections with a hide toggle.
- 2026-08-25: renamed PCB-Maker → hand-route, UI files flattened to the project
  root, save file is now `board.handroute` (legacy traces.json still read).
  Three UI features shipped: net **focus** (tap a net in the checklist, the rest
  greys), component **Move** (drag a part with its pads; strokes stay put and the
  checklist unticks — no auto rerouting, by design; moves applied identically in
  converter and verifier, unknown-component moves refuse), and a quieter hairline
  ghost dash.
- 2026-08-24: hole recipe dialed (70%/8/kerf 0.24), mount standards, V4 cut + working
- 2026-08-23: first real board V3; two board-killing converter bugs found and fixed
- 2026-08-18–22: recipe measured on six coupon runs; iPad hand-routing UI built
- 2026-08-17: 2025 settings recovered from ToR_008; converter + verifier built

---

## From the 2026-08-27 bench session (Edson's words, lightly ordered)

Context: the P2 laser board took an evening and a morning to bring up. USB, sensor and
motor all came good. **The two things that ate the hours were component ORIENTATION and,
once a part had to come out, LOSING TRACES to the rework.** A MOSFET went in the wrong
way round; taking it out to fix it damaged the copper; the repair needed a hand jumper
across the board. That is the loop this backlog exists to break.

### 1. Orientation is the #1 error source — design against it, BEFORE tracing

> *"Component orientation is a big thing for me. I'm not naturally good at it. So I need
> to create a way to not error. Visual clues, maybe a component tab with all the data
> that will help me orient the board. And this should happen before tracing."*

- A **component tab**: per part, everything needed to seat it right — pin functions, the
  physical lead order of the real package, which pad is pin 1, polarity, a photo or
  drawing of the part as it will sit.
- It has to come **before tracing**, not after. Today the orientation truth only exists
  once the netlist is routed; by then the board is committed.
- The schematic view's `pins` / `polarity` / `pins_legend` data (added 2026-08-27) is the
  seed of this. It is board-authored data, not typed labels — keep that property.
- ⚠️ Hard-won: for QA/QB the design's footprint is pin1=Source/pin3=Gate while the
  IRLZ44N is physically G-D-S, so **the part goes in reversed**. That fact belongs on
  screen next to the part, not in a log entry.

### 2. Study 3D model integration from tscircuit

> *"The integration with a possible 3D model coming from tscircuit should be studied."*

A real package model would make orientation self-evident rather than inferred — you would
see the tab, the printed face and the lead order in place. Relates directly to item 1 and
to the existing `render3d` view.

### 3. The interface is a TWO-PANE tool: hand-route + Claude Code side by side

> *"This interface should be designed to have my Claude Code open on the side when using
> on the computer, full screen when on the iPad."*

- **Desktop: assume roughly half the screen.** Chrome at ~1130 px wide with the sidebar
  is the real case, and the current layout is cramped there.
- **iPad: full screen**, unchanged.

### 4. Claude Code should be able to POINT AT THINGS on the canvas ✅ first cut done

> *"The main idea is that Claude Code could show me stuff on the screen. Like measure
> these 2 pins, and highlight them on the screen."*

Implemented 2026-08-27 as `probe()` in the schematic view:
`probe(["QB.pin3","QB.pin1"], "STEP 1 of 4 — POWER OFF, expect ~10k")` rings the pads,
tags them **A**, **B**, **C**…, frames them, and puts the instruction in a fixed banner.
`probeClear()` removes it. Born from spending an afternoon saying "measure between QB
pin 3 and pin 1" in chat while pads got counted by eye.

**Where to take it next:**
- probe by **net** and by **component**, not just pad
- an **expected value** field, and somewhere to record what was actually read, so a
  measurement session accumulates into the log instead of scrolling away in chat
- probe should work in the **draw** view too, so it can point at a trace, not just a pad
- a **"show me the path"** mode: highlight the copper between two pads, which is what you
  actually want when hunting a lost trace

### 5. Rework damages traces — the process problem underneath all of the above

> *"The problem happens because taking a component out of this board damages its traces.
> So I have to make that crazy jumper."*

Laser-cut copper on FR4 has no plated through-holes and no mask; a pad lifts easily and
there is nothing holding it. Worth considering: sockets for the parts most likely to be
wrong (the MOSFETs), bigger pads / more anchor area on any part that might be reworked,
and a documented repair convention for jumpers so a hand-wire is not a surprise later.

---

## Suggestions distilled from PROBLEMS.md (2026-08-27, untriaged — for after the project)

Each keyed to the problem entries it answers. These are candidates, not commitments.

**S1 · Component identity card, shown BEFORE tracing** *(A6, A7, C2 — the big one)*
Per part: the physical package drawing with its real lead order, which footprint pad is
pin 1, function letters, polarity, and an explicit "goes in reversed / normal" flag.
Authored as board data (like signals.json), rendered as a tab AND printed on the
schematic sheet. The orientation fact gets written down ONCE, at design time, and the
bench never re-derives it.

**S2 · Declare the copper face; make handedness a first-class board property** *(A2, A3)*
One line in the board source: which face is copper, which face parts insert from. The
schematic view already flips; the converter and 3D should consume the same declaration,
and asymmetric footprints authored un-mirrored should be a *warning*.

**S3 · tscircuit 3D package models in the 3D view** *(C2, A6 — Edson's own ask)*
A real TO-220 with its tab, a real XIAO with its USB port visible, in place, flippable.
Orientation becomes something you SEE. Study what tscircuit can export; even crude
extrusions with a marked pin 1 would beat abstract boxes.

**S4 · Fitted-vs-source divergence table** *(A8, A9, A1)*
PARTS.md holds this today as prose. Structured: spec value, fitted value, source of
truth, checked-when. Render it in the component tab so "the cap says 16V" is knowledge,
not archaeology. A "TYPED, unverified" flag on any dimension no one measured (A1).

**S5 · probe() grows into a measurement session** *(C1, C7 — first cut shipped)*
- expected value + a field to record the actual reading; the pair lands in a session log
- probe by net and by component, not just pad
- works in draw view too: highlight the copper path between two points ("show me the
  path" — what trace-hunting actually needs)
- readings that disagree with expectation get flagged loudly at entry time, killing the
  10Ω/10k class of relay error at the source

**S6 · WebSerial: the tool talks to the board directly** *(C4, C5, C6)*
Chrome has WebSerial; the board is right there on USB. Gate toggles, i2c scans, live
telemetry — driven from buttons in the UI instead of a Python script over chat. The
port-name dance (C4) gets automated in one place; the current drive state is *displayed*
so a reboot into a different mode (C5) is visible instead of mysterious.

**S7 · Bring-up checklist, generated from the netlist** *(B5, B6, C7)*
Before first power: the ordered continuity list (supply pairs first, then buses, then
actuators), each row probe-highlighted, each result recorded. The cold D− joint and the
crossed pod pair would both have fallen out of row one or two instead of hour three.

**S8 · Design-for-rework on the board itself** *(B1, B2)*
Teardrops / bigger annular area on parts flagged "likely to be reworked" (anything with
an orientation), and a socket option for TO-220s. The converter already grows pads once
(--pad-grow exists in backlog); this is the same idea aimed at rework survival.

**S9 · Repair layer: jumpers as first-class objects** *(B1, B3)*
When a trace dies and a hand jumper goes in, record it in the drawing (endpoints + "this
is now the net path"). The as-built board and the drawing stop diverging, and the next
person probing GND finds the jumper in the tool, not by surprise.

**S10 · Coating/masking map** *(B3, B4 — immediate, this board)*
A print view marking what must be masked before conformal spray: every header cavity,
the USB opening, mount holes. Derivable from the netlist (connectors) automatically.

**S11 · Split-screen layout as the designed-for case** *(C3)*
Breakpoint at ~1100 px: side panel collapsible to icons, islands compress, sheet fits.
iPad full-screen unchanged. This is the desk reality: Claude Code owns the other half.

**S12 · Firmware bench facts surfaced where the operator is** *(C6)*
Not a hand-route feature so much as a convention: boots-armed?, which keys bypass
safety, current duty cap — a `bench.json` next to the firmware that the tool (or the
assistant) shows before the first drive command. The ARMED surprise should cost a
glance, not a source dive.
