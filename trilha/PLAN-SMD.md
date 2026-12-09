# trilha goes SMD — the plan

*2026-10-22. Written from four research passes (AI-PCB-Generator, OpenPCB, tscircuit's
3D chain, SMD on this laser process). The hot plate is coming; production moves to
SMD; a few through-hole parts will stay. Nothing below is built yet. The working
prototype it stands on is in `research/smd-3d/`.*

## The one idea underneath

**Every part gets a face.** Today the tool has no notion of which side a part sits
on, which is why the 3D view is wrong (BACKLOG 2) and why the XIAO ended up mounted
upside down (PROBLEMS A2, A3). With SMD the answer becomes a rule:

- **SMD parts sit on the copper face** and go through the hot plate.
- **Through-hole parts go in from the bare face**, and are hand-soldered on the copper
  face **after** reflow.

Everything else (the 3D view, the assembly sheets, the checks, the stencil) reads
that one property. So it comes first, before any 3D work.

## The through-hole question

On the hot plate the bare face lies flat on the metal, so nothing can stick out of it
during reflow. That decides it:

| part class | how it goes on |
|---|---|
| passives, ICs, LEDs, MOSFETs (DPAK/D2PAK), caps (SMD cans) | SMD, reflowed |
| **XIAO** | **SMD, soldered flat** on its castellated edge. Seeed supports it. Clear all copper under the module and its antenna. This also ends the upside-down workaround. |
| anything a hand pulls (cable connectors, headers, power jacks) | through-hole, hand-soldered after reflow. Laser copper has no plating and already lifts under rework (B1), so an SMD connector under cable pull will tear its pads. |
| big electrolytics with no SMD version | through-hole after reflow |
| odd parts | leads bent flat onto copper-face pads, no hole; ugly but works |
| **same-side through-hole** (body on the copper face, tails trimmed to ~3 mm so they rest on the plate) | **maybe, in the same reflow**, only with a heat-rated housing (LCP/PA9T) **and** an anchor: cable-tie slot, rivets on the end pins, or epoxy. Pulling a part mounted this way peels its pad off. Decided by a pull-test coupon. See . |
| classic pin-in-paste | never: it needs plated holes and mask |

The checker grows one rule from this: **iron room** — no SMD part within ~2 mm of a
through-hole pad, so the iron can reach after reflow.

## The 3D view

**Its own viewer, inside trilha, on jeitinho** (Edson, 2026-10-22: not cravado's).
three.js vendored into `studio/trilha/vendor/` (no CDN), with `GLTFLoader`, so the
models arrive with their colours and nothing is split into STLs.

How a board becomes 3D:

```
circuit.json ──node──▶ circuit-json-to-gltf ──▶ parts.glb   (package bodies, placed)
board.handroute ─────▶ outline @1.6 mm + copper from the strokes   (trilha's own)
                       └──▶ one scene: board, copper, SMD on copper face, THT through the bare face
```

- **The bodies come from tscircuit**, `circuit-json-to-gltf@0.0.155` +
  `jscad-electronics`, both MIT. Tested on 2026-10-22: 0402, 0603, 0805, LED, SOIC-8,
  SOT-23, QFN-16, TSSOP-14, SOT-223 rotated 90°, a header: every one a real body, in
  ~330 ms, **with the network off**. Coverage runs from 01005 to DPAK, TO-220, JST,
  USB-C, crystals, electrolytic and tantalum caps.
- **The board is ours.** tscircuit's board is dropped: it is 1.4 mm (Qimoo is 1.6)
  and its texture shows the autoroute, not the hand-drawn copper. trilha extrudes
  its own outline and lays the `.handroute` strokes as copper, then sets every part
  on that face.
- **Which model a part gets**, in order:
  1. a measured override (today's `BODY` table, PARTS.md);
  2. the part's own model (LCSC / KiCad STEP), cached once per board;
  3. the parametric body from the footprint;
  4. an honest box.

  The order matters. A footprint names the pads, not the part: run through the
  converter, every part on The Source came out as a pin header. **The real fix is at
  design time**: write new boards with LCSC part numbers (`easyeda convert -i C2040`
  tested), so each part carries its own model.
- **The flip stays.** Copper face is the default (SMD is assembled from there); one
  control turns the board to the bare face, where the through-hole parts go in.
  Orientation becomes something you see: pin 1, the tab, the USB port.

**This is not the "real 3D models" idea killed on Aug 25.** That one was killed
because building models "lives upstream in tscircuit". This plan builds no models; it
consumes tscircuit's.

**One cost to name:** the converter needs node, and trilha is stdlib Python + plain
JS. Node is already in the pipeline (`tsci build`), so the cost is a pinned
`package.json` in trilha, run by `server.py` on each board load — not a new kind of
dependency.

## The two repos you sent

Neither is the answer. The reuse is tscircuit's own converter.

| | what it is | take | leave |
|---|---|---|---|
| **AI-PCB-Generator** (MIT) | demo-grade Qt app: an LLM writes a netlist, every pad comes out through-hole 1.6 mm on a 5 mm pitch whatever the footprint | the idea of a footprint-name → KiCad-model lookup; its IPC-2221 current-vs-width formula | the generator, router, DRC, Gerbers, viewers |
| **OpenPCB** (AGPL, unreleased beta) | serious Electron/React EDA for fab-made 2- and 4-layer boards | to learn only: its placement convention for 3D models (KiCad STEPs are already Z-up, mm, footprint-centred: identity transform), the `.model.json` file kept beside each model, the IPC-7351B pad maths | all code (AGPL can't go into an MIT tool); no laser or single-sided CAM at all |

KiCad's 3D library itself is fine to use (CC-BY-SA with an exception for boards made
with it); fetch it, don't vendor it.

## The new outputs

Beside the LightBurn job, in the burn session:

- **paste stencil**: pads shrunk ~0.05 mm, plus the mount holes for pinning, as a
  `.lbrn2` and an SVG; each aperture checked for area ratio ≥ 0.66.
- **assembly sheet, copper face**: the SMD parts, unmirrored, with the part card
  (pin 1, polarity, value).
- **after-reflow list, bare face**: the through-hole parts, positions mirrored, text
  upright (the schematic flip rule).
- **mask openings**: only if the solder mask path is adopted (decision 3).

## First experiment: a header with no holes (Edson, 2026-10-22)

Edson will try it once, before anything else. Header soldered flat on the copper
face, SMD style, no drilled holes (Dangerous Prototypes / rampadc's Instructable).
The comments under that post are the warning: a header under load **delaminated 12
traces**, so a glue blob is part of the method, not an extra.

- Right-angle 2.54 header lying flat, plastic spacer at the board edge, pins on pads.
  Pads ~1.5 × 3 mm drawn as copper strokes, so it can be cut today.
- Paste + hot plate, or iron if the plate isn't here yet.
- Glue (epoxy or hot melt) under the plastic, as the anchor.
- Then pull it: luggage scale, with and without the glue. Score into
  `MATERIAL-QIMOO-FR4.md`.
- Commercial SMD headers alternate the pin bends to resist the lever. If this works,
  that's the next variant.

## The checks that change, after the coupons

The pitch rules can't be trusted from documents: the 0.171 mm floor is checked on the
*drawn* gap, and the copper grows ~0.05 mm a side when it's cut. SOIC (1.27) is safe
(~0.67 mm gap). TSSOP (0.65) may finish near 0.10 mm, under anything proven. QFN 0.5
is out for now.

Waiting for coupons: a pitch class per footprint (refuse anything finer than proven),
SMD pad pullback, necks where traces enter pads, thermal spokes in minimal-clear mode,
the iron-room rule, a warning on pull-loaded SMD connectors.

## The order

1. **Face per part.** In the board data and the UI. Asymmetric through-hole footprints
   warn. Can start now.
2. **The 3D viewer.** Own page on jeitinho, vendored three.js + GLTFLoader, the node
   converter called from `server.py`, our board + copper + bodies, the flip. Can start
   now; first proof is The Source and the SMD test board side by side.
3. **Hot-plate bench day** (folds in BACKLOG 1, the drawn-outline cut). Coupons, in
   this order:
   1. finished SMD gap at SOIC and TSSOP pitch, pullback 0.05 vs 0
   2. pad peel, and connectors with hold-down tabs
   3. paste wetting on laser-cleared pads, cleaned vs not
   4. brass stencil cut on the B6 (no published 60 W settings)
   5. plate setting vs a thermocouple on a copper pad; warp and char on a 60×40 board
   6. a real XIAO soldered flat
   7. pull test with a luggage scale: conventional THT vs same-side (bare, glued, riveted) vs SMD with and without a cable-tie slot
   8. UV mask ink opened by the laser (only if decision 3 is yes)
4. **The checks**, written from what the coupons measured.
5. **The new outputs**: stencil, both assembly sheets.
6. **The design-time habit**: new boards written with LCSC parts so 3D shows the
   real part.

Reflow profile to start from (Sn63): ramp ≤ 2 °C/s, soak 150–180 °C for 60–90 s, peak
205–215 °C, 60 ± 15 s above 183 °C. Set it from a thermocouple on a copper pad, not
the plate dial: FR4 conducts poorly, the copper face lags.

## Still untested

- The real look inside the new viewer (geometry and winding checked, not rendered).
- TSSOP-14 came out 4.45 × 4.15 mm; not checked against a datasheet.
- EasyEDA/LCSC terms on reusing their models (a per-board cache looks fine).

## Decisions that are yours

1. **Solder alloy.** Sn63Pb37 paste and wire (default: easy, forgiving), or SnBi low
   temperature (138 °C, kinder to the FR4, but then every hand joint must be lead-free
   too; bismuth + lead goes brittle).
2. **Paste: brass stencil or syringe first.** Syringe works for 0603 and SOIC
   tomorrow; the stencil needs a coupon but is the only way below 0.65 pitch.
3. **Solder mask: try it or not.** UV ink + laser opening would make fine pitch and
   maskless shorts (B3) go away, at the cost of a new process.
4. **XIAO flat**, on every new board.

## What changes in BACKLOG.md, if you agree

- **2** becomes *both faces*: SMD on copper, THT through the bare face, own viewer.
- **3, 4, 5** (bare-face recipe, tags, art) lose their reason: the bare face is no
  longer where you assemble. Tags move to the copper face (or a mask print). Keep
  bare-face art as art only.
- **S2, S3** are folded into this plan. **6** (`--pad-grow`) waits for the peel
  coupon.
