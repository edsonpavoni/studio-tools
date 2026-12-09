# Small clicks that come off again

*Research for Edson, 2026-10-29. The question: a 3D-printed hood (9 × 6.5 × 3 mm) that clicks onto a board over two soldered pads with two split, barbed pegs through Ø1.7 mm unplated laser-cut holes in 1.6 mm FR4, 6.6 mm apart, and comes off again without breaking. Printer: Bambu P2S, 0.4 nozzle, PLA (PETG possible). Nothing here was printed or tested. Numbers marked **derived** are my own arithmetic from a cited formula, not a measured result. "Not given" means the source has no number.*

## What I would try

### First, why today's pegs fail (derived)

**1. The barb cannot pass the hole.**

| barb Ø | total closure to pass Ø1.7 | slit 0.5 mm leaves |
|---|---|---|
| 2.3 | 0.6 mm | **−0.1 mm. It physically cannot enter.** |
| 2.2 | 0.5 mm | 0 mm: the legs must touch. A printed 0.5 slit comes out narrower (holes and gaps print small, item 8), so in practice it cannot pass either. |
| 2.0 | 0.3 mm | 0.2 mm spare |
| 1.9 | 0.2 mm | 0.3 mm spare |

**2. The legs are too short to bend that far.**
- Bayer's cantilever formula (item 2, p. 9): y = 0.67 · ε · l² / h, which gives strain **ε ≈ 1.5 · y · h / l²**. A leg that thins to half its thickness at the tip gets 1.09 in place of 0.67, which is about 40 % less strain.
- Our leg: shaft Ø1.6 minus the 0.5 slit gives a half about **h ≈ 0.55 mm** thick. Today the leg only flexes over the stub below the cap, **l ≈ 2 mm** (1.6 board plus the barb).

| barb | leg length l | strain at the root (derived) |
|---|---|---|
| Ø2.2 (y = 0.25 per leg) | 2.0 mm (today) | **≈ 5 %** |
| Ø2.0 (y = 0.15) | 2.0 mm | ≈ 3 % |
| Ø2.2 | 4.5 mm (slit carried 2.5 mm up into the cap) | ≈ 1.0 % |
| Ø2.0 | 4.5 mm | **≈ 0.6 %** |
| Ø1.9 (y = 0.10) | 4.5 mm | ≈ 0.4 % |

**3. What PLA can take.**
- Bambu PLA Basic TDS: E = 2680 MPa and strength 39 MPa in X-Y; 2160 MPa and 35 MPa in Z [S4].
- σ/E puts the elastic limit near **1.5–1.6 %** (derived).
- Bayer: for parts that are separated and rejoined often, use about 60 % of the one-time strain [S2]. That gives **≈ 0.9 %** (derived).
- So today's peg is asked for 3–5× what PLA can repeat. It either won't enter or it cracks.
- Do not use the 12.2 % / 7.5 % "breaking elongation" from the TDS as a design value. That is where the bar breaks, not where it springs back.

**4. The test holes are lying to us.**
- Printed holes come out small. Bambu's own wiki example: an M6 hole printed at 5.66 mm, **0.24 mm under** [S9]. nophead's polyhole post explains why small holes shrink most [S10].
- So a printed "1.7" is probably about 1.4–1.5.
- Test against **laser-cut FR4 coupons** (or drill shanks of 1.5–1.8 mm used as plug gauges), never against printed holes.

### The three designs

**A. Long legs: root the slit inside the cap.**
- *Change:* sink a clearance well (Ø about 2.2) into the cap so the pegs hang from the cap's roof, carry the 0.5 slit about 2.5 mm up into it (l ≈ 4.5 mm), taper each leg toward the barb, and drop the barb to Ø1.9–2.0.
- *Benefit:* root strain drops from about 5 % to about 0.4–0.6 % (derived, table above). That is under the ≈ 0.9 % repeat limit, so it should click and come off many times. This is how Würth's 2.5 mm snap-in gets its spring (item 1: the arrow is a hollow loop 3.8 mm long).
- *Risk:* the well eats the cap's 3 mm height and its room for the wires. A Ø1.9–2.0 barb only grips about 0.1–0.15 mm per side, so the hold is light.

**B. Print the cap on its side, with flat-sided pegs.**
- *Change:* make the pegs a flat-sided section (for example 1.6 wide in the bend direction × 1.2 thick) flush with one side face of the cap. Print the cap lying on that face so each leg is laid down along its length and the slit stands upright.
- *Benefit:* the leg bends along its extrusion lines, not across layer bonds. CNC Kitchen measured PLA at 63 MPa flat against 31 MPa upright [S3]. The printed pegboard pin and the pegboard rivet both say the same: flat is strong, upright is brittle (items 4 and 5).
- *Risk:* the cap has to be redrawn around one flat face. The barb's underside becomes an overhang, so keep it at 45° or less. The first layer flares into a foot, so apply elephant-foot compensation (item 8).

**C. A separable barb, a pry slot, and one fit coupon.**
- *Change:*
  - Lead-in 30°, retention face 30–45°: Bayer shows 30°/45° on the separable bead and 90° on the inseparable one (item 2, Fig. 22).
  - A 0.2 mm × 0.4 mm relief groove where the peg meets the cap, to swallow the first-layer blob (item 7).
  - A 1 mm screwdriver notch on one short side of the cap.
  - Print one coupon of pegs at shaft 1.45 / 1.50 / 1.55 and barb 1.9 / 2.0 / 2.1, tried in a laser-cut FR4 strip.
- *Benefit:* removal becomes a lever, not a pull. The coupon replaces guesses with one 20-minute print. It combines with A or B.
- *Risk:* a shallow return angle lets the cap walk off under wire tension. If so, put a second, steeper step only on the side away from the notch (a two-stage barb). That is untested here.

**Fallbacks if no peg survives:** a printed clip around the board edge (item 11), or magnets with a steel target (item 13). Both are thin on numbers.

---

## The precedents

### 1. Würth WA-SNSN miniature snap-in spacer (the closest commercial cousin)

![](images/clicks/wurth-snsn/01.jpg)
*Maker's product photo on white (not in use).*

![](images/clicks/wurth-snsn/02.jpg)
*Maker's drawing, datasheet 709670180.*

- **What:** a nylon spacer with a snap-lock arrow at each end, for 1.6 mm boards [S1].
- **Numbers:**
  - Panel hole **Ø2.5**, panel thickness **1.6 mm**, material **nylon 66**.
  - Each arrow is **3.8 ± 0.2 mm** long. The body is Ø4.6 ± 0.2 [S1].
  - The arrow's tip diameter and slit width are not given.
  - Distributor listings show a Würth part for a **2 mm** hole (709651000), but I could not open its sheet. Not verified.
- **Compare:** a Richco locking support for a 1.57 mm panel wants a **4.00 ± 0.08 mm** hole [S5]. Our Ø1.7 is far below anything moulded and catalogued that I found.
- **Why it applies:**
  - The arrow is not a solid split pin but a **hollow loop**: two thin arms joined at the tip. That gives a long bending length in a short peg. This is design A's idea.
  - Scaled to our 1.7 hole (×0.68), it would be about a 2.6 mm long loop.

### 2. Bayer (Covestro) "Snap-Fit Joints for Plastics – A Design Guide"

![](images/clicks/bayer-snapfit/01.jpg)
*Scan of p. 20: annular snaps. Fig. 22 shows separable (30°/45°) against inseparable (90°).*

![](images/clicks/bayer-snapfit/02.jpg)
*Scan of p. 9: cantilever formulas.*

- **What:** the classic engineering manual for moulded snaps [S2].
- **Numbers:**
  - Cantilever: **y = 0.67 · ε · l² / h** for a constant section; **1.09** in place of 0.67 for an arm that thins to half its thickness. The guide says the tapered arm gives "more than 60 %" more deflection.
  - Allowable one-time strain: PC 4 %, PC/ABS 2.5 %. **"For frequent separation and rejoining, use about 60 % of these values."**
  - Friction against steel: PA 0.30–0.40, ABS 0.50–0.65. PLA and PETG are not given.
  - Annular snap: permissible undercut y = ε · d. If both parts flex equally, the undercut can be twice as large.
  - A secondary summary says return angles of 60–90° are effectively inseparable [S12]. I did not find that sentence in the guide's text. The guide's own Fig. 22 shows 30°/45° for separable.
- **Why it applies:** it is the formula behind every number in "what I would try". It also covers PLA if you put in PLA's modulus and strength.

### 3. CNC Kitchen: print orientation and strength

![](images/clicks/cnc-kitchen-orientation/04.jpg)
*Photo: a PLA bar broken along a layer line.*

![](images/clicks/cnc-kitchen-orientation/01.jpg)
*Photo: tensile coupons printed flat and upright.*

![](images/clicks/cnc-kitchen-orientation/02.jpg)
*Photo: a Multiboard clip printed as two flat halves, folded, and pushed into the board.*

![](images/clicks/cnc-kitchen-orientation/03.jpg)
*Slicer screenshot: that clip split and laid flat.*

- **What:** Stefan Hermann's tests on how print angle changes strength [S3].
- **Numbers:**
  - PLA, 0.2 mm layers: **63 MPa flat, 31 MPa upright**. 30° gives 44 MPa, 45° gives 40 MPa, 60° gives 36 MPa.
  - "Layer adhesion is typically around 50 % of the in-plane strength."
- **Compare:** Bambu's own TDS shows a much smaller X-Y/Z gap for PLA Basic: 39 against 35 MPa [S4]. Different test, different filament. I have not picked between them; either way, upright is the weaker side.
- **Why it applies:** our vertical pegs bend across their layers, which is the 31 MPa case. The Multiboard clip shows a flexing pin redesigned to print flat in two halves.

### 4. Pegboard snap-fit pin, printed on its side (Printables 305336)

![](images/clicks/pegboard-pin-side/01.jpg)
*Photo: four printed pins with a split, barbed head and flat sides.*

![](images/clicks/pegboard-pin-side/02.jpg)
*Photo: the pins in use in a pegboard.*

- **What:** a printed split-barb pin for a pegboard [S6].
- **Numbers:**
  - Pin **Ø4.3**, 2 mm high, 10 mm head. Board 1/8″ (3.2 mm) with 11/64″ (4.37 mm) holes.
  - 0.2 mm layers, 100 % infill, no supports.
  - Slit width and barb Ø are not given.
- **Why it applies:**
  - "Printing the pin on its side should increase strength and ease of printing." The photo shows the result: the barbed legs have flat faces where they lay on the bed.
  - Design B at 2.5× our scale.

### 5. Pegboard rivet, printed horizontally (Printables 52585)

![](images/clicks/pegboard-rivet-flat/01.jpg)
*Render (not a photo): the rivet in print orientation, with a breakaway tab.*

- **What:** a printed push rivet redesigned to lie flat [S7].
- **Numbers:**
  - Sizes for 0.16″, 0.12″ and 0.08″ pegboard. Other dimensions are not given.
  - Works in PETG and PLA; the maker prefers PETG.
- **Why it applies:**
  - The maker's own test: rivets printed upright put "the greatest stress along the weakest axis of the part … too brittle to be used reliably." Printed flat, they were "strong, flexible."
  - The breakaway tabs that hold a small part to the bed are a trick for our tiny pegs too.

### 6. Cherry MX PCB-mount switch pegs (the same 1.7 hole)

![](images/clicks/cherry-mx-pegs/01.jpg)
*Photo with labels (switchandclick.com): the two plastic pins beside the centre knob.*

![](images/clicks/cherry-mx-pegs/02.jpg)
*Maker's product photo (Akko): a 5-pin switch.*

- **What:** "5-pin" keyboard switches have two plastic pegs that go into the PCB [S8].
- **Numbers:**
  - The KiCad library footprint drills those peg holes **Ø1.7**, the centre post Ø4.0 and the metal pins Ø1.5 [S8]. That is from the KiCad library, not a Cherry drawing.
  - Peg diameter is not given.
- **Why it applies:**
  - Millions of moulded plastic pegs live in exactly our hole size. They only **locate**: solder on the metal pins does the holding.
  - So a plain peg in a 1.7 hole will align the cap well, and the barb only has to stop it lifting.
  - Sellers say the pegs can be clipped off with nail clippers when not wanted.

### 7. Printed keyboard standoff with a relief groove (kbd.news / gist)

![](images/clicks/printed-standoff-recess/01.jpg)
*Photo: printed teal spacers snapped into a keyboard PCB.*

- **What:** a printed spacer whose stub passes through a PCB hole and snaps in "without any post processing" [S11].
- **Numbers (from the OpenSCAD source):**
  - Stub **Ø4.0** (r 2.0), 3.0 mm long.
  - At the root, a **recess 0.4 mm tall at Ø3.6** (r 1.8), "to leave space for blobs and other inaccuracies."
  - Body Ø5.4, 3.1 mm. Material and hole size are not given.
- **Why it applies:**
  - The groove where the peg meets the body swallows the first-layer flare and seam blob, which are exactly what stop a peg from sitting flush in the hole.
  - Cheap to add to ours (design C).

### 8. Holes and pegs print the wrong size: Bambu X-Y compensation, and polyholes

![](images/clicks/bambu-xy-compensation/01.jpg)
*Bambu wiki: photo of a caliper on a test part, beside a screenshot of the Precision settings.*

![](images/clicks/polyholes/01.jpg)
*nophead's photo: drill shanks standing in printed polyholes.*

- **What:**
  - Bambu Studio has **X-Y hole compensation** (holes only), **X-Y contour compensation** (outer size only) and **elephant-foot compensation** [S9].
  - nophead's 2011 "polyholes" explains small holes [S10].
- **Numbers:**
  - Bambu wiki example: M6 hole designed 6.0, printed **5.66 (0.24 under)**. Holes grow by twice the value entered. The screenshot shows elephant-foot compensation 0.15.
  - The wiki warns that holes below 1 mm are hard to tune, and lists missing chamfers and lead-ins and the seam as causes.
  - Polyholes: sides **n = max(round(2·d), 3)**, radius **(d/2)/cos(180°/n)**. The four causes are faceting, pausing at segments, arc shrinkage, and "corner cutting" (the main one).
  - A 2026 Reddit test on a Bambu, which I saw only through a search summary, reports true circles 0.3–0.4 mm under and polyholes within 0.1.
- **Why it applies:**
  - Explains why printed 1.6–1.8 test holes rejected the pegs.
  - Contour compensation (negative) and elephant-foot compensation are the printer-side fixes for a peg that is too fat. Per the studio rule, that tuning lives in forno.

### 9. Raspberry Pi Zero minimal flat case: the board clicks onto pegs (Printables 43304)

![](images/clicks/pi-zero-click-case/01.jpg)
*Photo: the Pi Zero sitting on its four pegs.*

![](images/clicks/pi-zero-click-case/02.jpg)
*Photo: the case opened.*

- **What:** "The Raspberry Pi clicks onto the bottom part via the 4 screw holes" (2.75 mm holes on a Pi Zero). No screws or glue [S13].
- **Numbers:**
  - 0.15 mm layers, 0.45 mm extrusion width, 4 perimeters. Printed in Prusament PETG: "it should work with PLA but the snap fit feature might not work as well."
  - Peg Ø and barb are not given.
- **Why it applies:**
  - The closest maker precedent: printed pegs clicking into a real board's holes, in a hole about 1.6× ours.
  - Note the PETG choice.

### 10. Hubs (Protolabs): how to design snap-fit joints for 3D printing

![](images/clicks/hubs-snapfit/01.jpg)
*Photo: a printed box with a cantilever snap lid.*

- **What:** a printing-specific snap-fit guide [S14].
- **Numbers:**
  - Clearance **0.5 mm for FDM**, 0.3 for SLA/SLS/MJF. That is a general mating figure for enclosures and huge at our scale; do not apply it to a 1.7 hole.
  - Root fillet at least 0.5× the base thickness. Cantilever width at least 5 mm.
  - No strain values for PLA or PETG.
- **Why it applies:**
  - "Avoid snap-fit cantilevers built vertically in Z."
  - Taper the arm toward the tip.
  - PETG is "tough, ductile … preferred", PLA "brittle".
  - Flex the arm only while assembling, never while engaged.

### 11. Adafruit snap-fit mount for Circuit Playground Express (edge tabs, no holes)

![](images/clicks/adafruit-cpx-snap/02.jpg)
*Photo: the printed ring with tabs, beside the board.*

![](images/clicks/adafruit-cpx-snap/01.jpg)
*Photo: the mounted board in a hand.*

- **What:** the board is tipped under one tab, then pressed down until it snaps under the others [S15].
- **Numbers:**
  - PLA, 0.2 mm layers, 220 °C, 10 % gyroid, printed as-is with no supports.
  - Tab sizes are not given.
- **Why it applies:**
  - The no-hole fallback: grip the board's edge instead of drilling it.
  - The tabs are printed in plane, so they flex along their layers.
  - Only works if the cap is near a board edge.

### 12. Taking it off: a hook made to release, and the pliers for push rivets

![](images/clicks/removal/01.jpg)
*Photo: the Multiboard "Improved Snap" in use (Printables 1004682).*

![](images/clicks/removal/02.jpg)
*Photo (Wikimedia, Andy Dingley, CC BY-SA 4.0): pliers for pulling plastic bodywork rivets.*

- **What:**
  - The Multiboard remix adds a small hook so the snap "holds a firm grip on, and is easy to remove when you want to" [S16].
  - Car-trim push rivets come out with a forked tool that lifts under the head [S17].
- **Numbers:** not given for either.
- **Why it applies:**
  - Industry's answer to "off without breaking" is a lever under the head, not a pull on the part.
  - For our cap: a notch on its edge for a 1 mm screwdriver or a nail (design C), so the force lifts both pegs straight up rather than tearing one out at an angle.

### 13. Magnets as the fallback: Adafruit DIY magnetic connector

![](images/clicks/magnetic-pogo/01.jpg)
*Photo (Adafruit): one half soldered to a small board, the other in the hand.*

- **What:** a pogo-pin connector held mated by two embedded magnets; reversed halves push apart (catalogued in our connectors study).
- **Numbers:** 2.5 mm pitch, 3/4/5 contacts. Magnet size and pull force are not given.
- **Why it applies:**
  - The tool-free, unbreakable way to put a part on and take it off.
  - For the cap it would need a steel target, since FR4 is not magnetic: a steel washer glued to the board, or a magnet below it.
  - Magnets can be dropped into the print at a pause. Prusa forum users warn the magnet can jump to the toolhead unless it is press-fit or glued [S18].
  - Not designed or tested here.

---

## What was thin

- **TPU or nylon barbs, heat-set or embedded metal pins, quarter-turn or bayonet pegs:** no source with numbers at the 1–3 mm scale. MakerWorld (where the parametric push rivets and "Byte Rivet Lock" live) refused every fetch, so those models are unread.
- **PETG numbers:** the Bambu PETG HF sheet did not download, so there is no modulus or strength to set PETG's strain limit. The guides only say "more ductile".
- **No printed peg at or below Ø2 in a board hole, with measured fits, turned up anywhere.** The smallest catalogued snap-in is Würth's 2.5 mm (2 mm unverified). Our pegs are below the precedents, which is why the coupon in design C matters.
- **The FR4 holes themselves:** their laser kerf and taper are unknown. Measure one with drill shanks before blaming the pegs.

## Sources

- [S1] Würth Elektronik WA-SNSN 709670180 datasheet (via Lion Circuits): https://prod-parts-data.s3.amazonaws.com/709670180/datasheet/1_709670180.pdf · part page https://www.lioncircuits.com/parts/709670180
- [S2] Bayer Polymers, *Snap-Fit Joints for Plastics – A Design Guide* (copy hosted by SparkFun): https://cdn.sparkfun.com/assets/home_page_posts/1/4/1/0/Plastic_Snap_fit_design.pdf (Table 1 p. 9, Table 2 p. 12, annular p. 20)
- [S3] CNC Kitchen, "Stop Printing Flat: The 45° Secret for Stronger Parts": https://cnckitchen.com/blog/stop-printing-flat-the-45-secret-for-stronger-parts
- [S4] Bambu PLA Basic Technical Data Sheet: https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf
- [S5] Richco / Essentra locking circuit board support drawings (4.00 ± 0.08 hole, 1.57 panel), as summarized from: https://www.mouser.com/datasheet/2/990/BHDL_TD-1817188.pdf and https://www.farnell.com/cad/1479952.pdf
- [S6] Printables 305336, Pegboard snap-fit pin: https://www.printables.com/model/305336
- [S7] Printables 52585, Pegboard rivet: https://www.printables.com/model/52585-pegboard-rivet
- [S8] KiCad footprint SW_Cherry_MX_1.00u_PCB: https://gitlab.com/kicad/libraries/kicad-footprints/-/raw/master/Button_Switch_Keyboard.pretty/SW_Cherry_MX_1.00u_PCB.kicad_mod · photos: https://switchandclick.com/plate-mounted-vs-pcb-mounted-keyboard/ and https://akkogear.eu/blogs/news/3-pin-vs-5-pin-switch
- [S9] Bambu Lab wiki, X-Y hole and contour compensation: https://wiki.bambulab.com/en/software/bambu-studio/xy-hole-contour-compensation
- [S10] nophead (HydraRaptor), "Polyholes", 2011: https://hydraraptor.blogspot.com/2011/02/polyholes.html · NopSCADlib: https://github.com/nophead/NopSCADlib
- [S11] kbd.news, "3D printable standoff": https://kbd.news/3D-printable-standoff-1289.html · source: https://gist.github.com/winder/bacf94d3c11acf84624c4ad19767deb2
- [S12] The "60–90° inseparable" rule appeared only in a web-search summary that attributes it to the Bayer guide, p. 20. I did not open the page it came from, and the sentence is not in the guide's text. Treat it as unverified.
- [S13] Printables 43304, Raspberry Pi Zero minimal flat case: https://www.printables.com/model/43304-raspberry-pi-zero-minimal-flat-case
- [S14] Hubs, "How to design snap-fit joints for 3D printing": https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/
- [S15] Adafruit Learn, Snap-fit mount for Circuit Playground Express: https://learn.adafruit.com/snap-fit-mount-for-circuit-playground-express/3d-printing
- [S16] Printables 1004682, Multiboard Multiconnect – Improved Snap: https://www.printables.com/model/1004682-multiboard-multiconnect-improved-snap
- [S17] Wikimedia Commons, "Plastic bodywork rivet pulling pliers" (Andy Dingley, CC BY-SA 4.0): https://commons.wikimedia.org/wiki/File:Plastic_bodywork_rivet_pulling_pliers.jpg
- [S18] Prusa forum, "how to safely insert magnets into a print" and "mk3s magnetic parts": https://forum.prusa3d.com/forum/how-do-i-print-this-printing-help/how-to-safely-insert-magnets-into-a-print
