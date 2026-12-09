# Through-hole parts on the copper face — can THT go on the same side as the SMDs?

*2026-10-22. Web research only, nothing tested. Process assumed: Qimoo 1.6 mm FR4, 35 µm copper on one
face, B6 MOPA 60 W isolation + holes + outline, no plating, no mask, Sn63 paste on a hot plate (bare FR4
face on the metal), pads that lift on rework (PROBLEMS B1), small heat budget (B2).*

Evidence tags on every claim:
**[D]** documented (datasheet, standard, manufacturer note, published tutorial) ·
**[A]** anecdotal (forum post, blog, one person's build) ·
**[I]** my inference (reasoned from the sources, nobody reported doing exactly this).

---

## 0. The one thing that decides everything: which way a pull loads the copper

In ordinary single-sided THT the body sits on the bare face and the joint on the copper face. A cable
pull on the body tugs the lead toward the bare face, so the solder fillet **presses the pad into the
FR4**. The weak bond (copper-to-laminate, about 1.0–1.4 N/mm peel at room temperature for 1 oz on FR4,
and far less hot [D, vendor figures, jlcpcb.com/blog/pcb-copper-peel-strength]) is in compression.

Put the body on the copper face and the same pull **peels the pad off the laminate**. That is B1,
the failure you already have. IHI Connectors' note on SMT wire connectors gives the size of the
difference: a joint loaded in shear holds roughly **2× or more** what the same joint holds in edge
peel, and peel failures are "much less predictable… crack propagation" [D, IHI, lugsdirect.com/PDF
Documents/SMT-Power-Connector-Insights.pdf]. Their THT connectors resist torque "using mainly
favorable compressive stresses" [D, same].

So **every same-side method is only as good as how it moves the load off the copper bond.** Getting
solder onto the joint from above is the easy half. The ranking below is on the hard half.

Second point: PLAN-SMD.md says "pin-in-paste: never — it needs plated holes and mask, and the leads
would stop the board lying flat." Read against this research:
- *"Leads stop the board lying flat"*: solved when the lead tail ends flush with the bare face (§1.3).
  The plate then heats the lead directly, which helps.
- *"Needs plating"*: half-true. Without a barrel there is no capillary hole fill [D, all PiP sources
  assume plated barrels: Würth ANP078, JLCPCB PiP guide, PCBSync]. What you get is an SMD-style fillet
  around a lead on the top pad. Electrically fine; mechanically it is an SMD joint and peels like one.
  With a rivet in the hole (§1.4) it becomes a real barrel again.

---

## 1. Part class × method (the short answer)

| part | best same-side route | same reflow? | load path off the copper | fallback |
|---|---|---|---|---|
| **pin headers, female sockets** (hand-plugged) | reverse-mounted THT, "plate as tile" (§2.3), LCP/PA9T housing, + rivets on end pins or glue | yes, if housing is reflow-rated | rivet flange / epoxy / staggered SMD legs | SMD headers with staggered legs (§2.2) |
| **JST / cable connectors** | SMD side-entry version with solder tabs (JST PH/XH `-SM4-TB`) + laser tie-down slot | yes | zip-tie holds the cable, not the joint | THT JST reverse-mounted, iron after reflow (PA66 housing, not reflow-rated) |
| **big radial electrolytics** | SMD V-chip if the value exists in that size; else lay radial flat, glue body, lap-solder bent leads with the iron after reflow | V-chip yes, radial **no** | glue / tie | conventional bare-face THT |
| **TO-220** | already settled in PLAN: D2PAK, or lay TO-220 flat with tab on a copper pad + legs bent (DIY D2PAK) | yes (tab needs a lot of heat) | the soldered tab is a large shear joint | — |
| **power jack** | panel-mount jack off-board + flying leads to pads + tie-down; or SMD barrel jack with pegs in unplated holes + glue | yes (SMD jack) | panel/enclosure takes the plug force | conventional THT |
| **screw terminals** | Würth WR-TBL SMT with **vertical** screw (torque goes into shear) | yes | the screw torque is in rotary shear (IHI) | off-board terminal / wires |
| **XIAO** | already settled: SMD castellated, flat | yes | — | SMD female headers if it must be removable |

---

## 2. Ranked solutions (best first)

### 2.1 Laser-cut tie-down slots: take the pull off the joint completely
**How:** two slots (≈ 1.2 × 3 mm) on each side of every cable connector, cut by the B6 in the same
outline job. A cable tie clamps the cable bundle (or the connector's crimp housing) to the board, so a
pull on the cable lands on the FR4 between the slots and never on the solder. Variant: a 3D-printed or
laser-cut clamp bracket screwed through two mounting holes.
**Who:** strain relief is standard practice everywhere; the vendor guides say SMD contacts "rely
solely on surface solder… vulnerable to cable pulls" and that through-hole anchor posts or tabs "transfer
stress to the PCB itself" [D/vendor, tonful.com SMD pin headers guide; soulinconn.com]. I found no
source pairing tie-down slots specifically with maskless laser boards [I].
**Fit:** perfect. Costs nothing, no heat, no plating, independent of how the part is soldered. It is
what makes every other option below viable for things a hand pulls.
**Strength:** limited by the tie and the FR4 web between slots; keep ≥ 2 mm of FR4 between slot and
board edge [I].
**Coupon:** the pull test in §6 with and without the tie.
**trilha:** a `tiedown` feature (two slots, sized for a 2.5 mm or 3.6 mm tie) that can be attached to
any connector footprint; exported in the outline layer; the checker warns when a pull-loaded part has
no anchor (see §7).

### 2.2 Use the SMD version of the part (SMD-native)
**How:** most "unavoidable" THT parts have a reflowable SMD twin:
- **SMD pin headers / female sockets** with legs bent alternately left and right, so a pull loads one
  row in shear rather than peeling one edge [D, SparkFun SMD female headers "staggered surface-mount leg
  ends for stress relief", sparkfun.com/vertical-female-header-1x10-smd.html; A, the "lever effect is
  huge… SMD headers have sideways-bent pins, often alternating" comment on dangerousprototypes.com 2014].
  Fischer Elektronik makes SMD female headers whose closed contact shell blocks solder wicking [D,
  fischerelektronik.de].
- **JST side-entry SMD** `S*B-PH-SM4-TB`, `S*B-XH-SM4-TB`: SMD contacts plus two big solder tabs for
  retention [D, JST ePH.pdf, cdn.sparkfun.com/assets/0/e/f/7/2/ePH.pdf; JLCPCB C295747].
- **Würth WR-TBL SMT terminal blocks** (e.g. series 7097, 5.0 mm, rising cage clamp, M3) [D, Mouser /
  Digi-Key WR-TBL pages]. Choose vertical-screw orientations: IHI shows vertical screw torque is resisted
  in rotary shear, horizontal in peel, ≥ 2× difference [D, IHI].
- **SMD barrel jack** (SparkFun PRT-12748 and similar) [D]; better with pegs/legs through holes [D,
  vistarelectronics barrel jack guide: "add mounting tabs or shell stakes"].
- **SMD electrolytics**: Panasonic FK up to at least 12.5 × 13.5 mm (1500 µF 16 V) [D, Farnell
  EEEFK1C152AQ]; larger SMD cans exist in other series but I did not verify sizes [I]. Nichicon allows
  one reflow, ≤ 230 °C at the can top [D, nichicon tec2 guidelines].
- **Mill-Max Sure-Hold SMT pins** (1440/1460/1480: nail-head base with four grooves that wick solder):
  a single post reflowed onto a pad, to which a wire or a Mill-Max receptacle connects [D,
  mill-max.com sure-hold].
- **Würth WA-SMSI SMT steel spacers** (reflowed M2.5/M3 threaded standoffs): a screw anchor made in the
  same reflow, for a clamp bracket or a module [D, WA-SMSI datasheet + performance flyer on Digi-Key].
**Fit:** same reflow, board stays flat, nothing enters from the bare face. The risk is B1: every one of
these is an SMD joint on laser copper and will peel under pull unless §2.1 or §2.6 carries the load.
**Strength:** forum users report SMD headers "surprisingly strong" in board-to-board use but weak to
side load [A, modwiggler.com t=161840; groups.google sci.electronics.design]. No measured numbers found.
**Coupon:** JST PH-SM4-TB and a staggered SMD header on laser copper: pull straight up, pull sideways,
with and without tie-down and glue.
**trilha:** nothing new beyond "these are SMD" — the footprints exist in tscircuit/KiCad. Add pad
pullback rules as for any SMD; make the solder tabs larger than the datasheet land (more peel area) [I].

### 2.3 "The plate is the tile": reverse-mounted THT, reflowed in the same pass (reverse pin-in-paste)
**How:** this is the most direct answer to the question.
1. Insert the THT part **from the copper face**. Body on the copper face, leads go down through the
   board.
2. Lay the board on the plate. A standard 2.54 mm header has a ≈ 3 mm tail below the plastic; with
   1.6 mm board the tails **bottom out on the plate** and the plastic rides ≈ 1.4 mm above the copper.
   The board still lies flat. (For longer tails: flush-cut to 1.6 mm before assembly, or pre-cut leads
   to length with a jig.)
3. Before inserting: paste (overprinted, or a solder ring, §2.8) on the pad around each hole.
4. Reflow. The paste wets lead and pad in the 1.4 mm gap under the plastic. The lead tip touches the
   plate, so the lead is the hottest metal in the joint — good wetting [I].
The trick for steps 1–2 is documented by hand: "Lay the board down copper side up on a flat piece of
glass or ceramic (a piece of tile works well), then place the header with the pins bottoming out on the
flat surface. This should create enough of a gap to solder in with a small tip," plus epoxy for strength
[A, allaboutcircuits.com "Soldering header socket on copper side of single sided board" thread, via
search summary; the page itself returns 403]. Replacing the tile with the hot plate is my step [I].
Related: "For SS boards you may be able to push the pins flush into the plastic strip" [A,
electro-tech-online.com "DIY PCB's: headers on topside"].
**The gate — housing temperature:** standard PBT headers are "not recommended for reflow" (Sullins
PCN) and PBT's soldering limit is ≈ 200 °C [D, CJT/LCSC plastics guide, lcsc.com/blog/?p=613]. Your Sn63
peak is 205–215 °C: PBT is at or over its limit. **Same-reflow needs LCP, PA9T, PA6T or a THR-rated
part** (LCP/6T/9T rated 260 °C) [D, same + Molex Mini-Fit RTC LCP 260 °C]. JST XH housings are PA66 and
JST says most of its THT headers cannot take reflow [D, JST eXH datasheet; Wikipedia JST connector].
**And the housing sees more than the paste peak:** in this method the tails touch the plate, so the
pins carry plate-surface heat straight into the plastic, and PLAN already notes the copper face lags the
plate. The number to compare a housing against is nearer the **plate setpoint** than the 205–215 °C pad
peak [I]. That makes PBT a clear no and keeps the LCP/PA9T-only rule; measure it (thermocouple on the
housing, coupon P2).
Radial electrolytics: never reflow [D, Chemi-Con: "only use chip type capacitors for reflow"].
**Fit:** no plating needed for the electrical joint; no bare-face entry; no protruding leads; same
reflow. The joint hides under the body, so pads must extend 1–1.5 mm **outside** the body outline
("dog-bone" pad) for paste, inspection and iron access [I].
**Strength:** this is an SMD fillet on a lead. Pull on the body peels the pad (§0). It **must** be
paired with §2.1, §2.4 or §2.6. Without them it is worse than conventional THT.
**Second risk — solder running down the pin:** the pin wets, the unplated FR4 wall does not, and the
hottest point is the tip on the plate. Molten solder may wick *down* the pin through the clearance and
leave a starved top fillet plus a blob on the plate [I]. Keep the hole tight (pin + 0.10–0.15 mm) to
limit it.
**Coupon:** 1×4 header, LCP vs PBT housing, plate profile as planned, thermocouple on the pad **and** on
the housing: does the housing survive, does the fillet form in the 1.4 mm gap, did solder migrate to the
tip/plate, does the board sit flat. Then the pull test.
**trilha:** new face value `tht-copper` (body on copper face, joint on copper face); a lead-trim length
on the assembly sheet ("tail ≤ 1.6 mm"); dog-bone pad generation; a housing-temperature field per part
checked against the profile peak; stencil apertures overprinted for these pads (the PiP rule of thumb
is ~2× final solder volume in wet paste [D, JLCPCB PiP guide]).

### 2.4 Copper rivets as anchors (pseudo-plating), flange on the bare face
**How:** a hollow copper rivet goes through the pad hole, **flange on the bare face**, flared end on the
copper pad. The lead of a reverse-mounted part goes inside the rivet. Paste or the iron fills the barrel;
the flared end is soldered to the pad. A pull on the body now puts the **bare-face flange in compression
against the FR4**, the copper pad is clamped by the flare, and solder in the barrel gives a real hole
fill. This turns §2.3 from a peel joint into something close to a plated joint.
**Who:**
- Bungard copper rivets DIN 7340 A, ID/OD 0.4/0.6 to 1.5 mm; drill = OD + 0.1 mm [D, bungard.de;
  pcbprototyping.com].
- LPKF EasyContac: "the hole can still be populated with a component lead if required before
  soldering" [D, LPKF store via search]. Illinois shop table: rivet OD 0.8/1.0/1.4/1.6 mm → hole
  0.9/1.1/1.5/1.7 mm, min pad 1.4/1.7/2.5/2.7 mm [D, ece.illinois.edu prototyping guidelines].
- MIT fab: 1.0 mm rivets take a header pin; best hole 1.50–1.55 mm (1.53 optimum); "you must still
  solder to these rivets" [D, fab.cba.mit.edu/classes/863.16/doc/tutorials/PCB_Rivets].
- M0.9 × 2.5 mm hollow rivets, 1.94 mm flange, sized to flare over 1.6 mm FR4 [D, probots.co.in].
  Note the 0.3 mm wall: ID ≈ 0.3 mm, so a lead will **not** fit. That one is a via rivet, not a lead
  rivet — don't buy it for headers [I, from the listed dimensions].
- Fortex PTH400 hand press, max board 1.6 mm [D, RS].
- Japanese 打込スルーホール (brass eyelets, 1.6–1.8 mm boards) [D, originalmind.co.jp/goods/07913];
  Sunhayato スルピンキット (0.8 mm through-pins) [A, two Japanese blogs].
- German users: rivets must still be soldered; crimp alone is not gas-tight and oxidises over years
  [A, mikrocontroller.net "LowCost-Durchkontaktierung mit Bungard-Nieten", topic 178465].
- IPC-7721 has eyelet procedures for hole repair (funnel/flat flange; flange length 0.020–0.035″ more
  than board thickness) [D, intertronics.co.uk eyelets page, IPC 7711/7721 preview].
Using the rivet as a **mechanical anchor for a reverse-mounted part** on a single-sided board: I found
nobody describing exactly this [I].
**Fit problems and fixes:**
- *The flange stands 0.1–0.2 mm proud of the bare face, so the board rocks on the plate.* Laser-engrave a
  **counterbore** in the bare FR4 (≈ flange Ø + 0.2, depth = flange thickness) before setting the rivet,
  so the flange sits flush [I — the B6 already engraves FR4; must not char the laminate around the hole].
  Or put a graphite/ silicone thermal sheet between board and plate.
- *Pitch — the copper face decides:* a 1.4–1.5 mm OD rivet needs a ≈ 2.5 mm pad [D, Illinois table].
  At 2.54 mm pitch two such pads leave ≈ 0.04 mm, far under the proven 0.171 mm floor (and copper grows
  when cut). **Adjacent riveted pins are impossible on this process**, not just risky [I, arithmetic].
  On the bare face the ~1.9–2.0 mm flanges would also sit ≈ 0.5 mm apart and solder could bridge them.
  So rivet only the **end pins** of a header (with the neighbour's pad necked down), or add two dedicated
  anchor holes beside the connector. At 2.0 mm (JST PH) pitch, don't rivet signal pins at all.
- *Hole size:* header pin 0.64 mm square (0.9 mm diagonal) needs ID ≥ 1.0 mm → OD ≈ 1.4–1.5 mm → hole
  1.5–1.55 mm, pad ≥ 2.5 mm [D, MIT + Illinois].
**Bonus — B1 fix:** a rivet through a pad clamps it to the laminate. The same trick protects any pad
that will be reworked [I].
**Coupon:** rivets set in laser-cut holes (does the laser hole hold a rivet the way a drilled one does?
— MIT found ±0.03 mm matters), counterbore depth, then the pull test with a reverse-mounted header
riveted on its end pins.
**trilha:** a `rivet` attribute per pad (rivet size → hole = OD + 0.1, min pad from the Illinois table);
a counterbore layer on the bare face (its own LightBurn layer, engraved from the bare side → needs the
flip registration the outline already uses); the gap check run with the **enlarged rivet pad** on the
copper face (that is what fails first), plus flange-to-flange spacing on the bare face.

### 2.5 Bend the leads: turn the THT part into an SMD part (gull-wing, lap joint)
**How:** trim and bend leads so they lie on copper-face pads; no hole. Headers laid flat with pins
over the board edge and the plastic flush with the edge [A, dangerousprototypes.com 2014, comment by
Robert Ogburn]; DIP legs bent out, trimmed and folded flat [A, same, comment by Steve]; Fab Academy
labs routinely convert THT headers to SMD when the SMD part is missing ("modify an 8 pin THT header")
[A, fabacademy.org 2024 Skylab Quentorres page]. IPC-A-610 has acceptance criteria for "round or flattened
(coined) gull-wing" leads (side joint length etc.) [D, IPC-A-610E table of contents; numbers not
retrieved]. TO-220 laid flat with the tab soldered = what D2PAK is [D, KiCad forum; Wikipedia
TO-220]; bend radius per onsemi SOLDERRM [D].
**Fit:** same reflow, flat board. Already in PLAN as "odd parts".
**Strength:** worst of all for pull on headers ("load on the header can delaminate traces"; "headers can
bend over and strip copper" [A, dangerousprototypes comments]); fine for TO-220 tabs and parts that
nothing pulls.
**Coupon:** TO-220 tab on a large copper pad on the plate: does the tab reach liquidus before the small
parts overheat?
**trilha:** "formed lead" footprints (lap pad, length ≥ 3× lead Ø [I], pending IPC numbers).

### 2.6 Glue / staking under the body
**How:** a dot of epoxy or SMT adhesive under the connector body (before reflow if it is a heat-cure
SMT glue; after reflow if a 2-part epoxy), or an epoxy fillet along the body edge after reflow. Edge and
corner bonding "reduce stresses in sensitive connections" [D/vendor, hoenle.com]; corner bonding is
said to move peel stress into the polymer, 3–10× drop/vibration life [A, rfessentials glossary]. Hand
builds of top-side headers say glue was needed after a trace lifted [A, dangerousprototypes "KH"];
5-minute epoxy on Manhattan pads "very robust… 20 years" while CA-glued pads came loose on resoldering
[A, ampgarage.com Manhattan thread].
**Fit:** easy, no heat. On bare burnt FR4 the glue grips the laminate directly (no mask in between)
— better than on masked boards [I]. Flux residue under the glue must be cleaned first [I].
**Strength:** the glue carries the peel; probably the cheapest way to make §2.3 usable [I].
**Coupon:** in the pull test.
**trilha:** an assembly-sheet note "stake" per part; a keep-out of 1 mm around the body edge so glue
doesn't flow onto fine-pitch pads [I].

### 2.7 Two passes, same side: plate for SMD, then THT from above
**How:** reflow SMDs; then insert reverse-mounted THT (non-reflowable housings, electrolytics, JST XH)
from the copper face and solder by iron or hot air from above, with the board on a spacer frame so the
lead tails can poke out. This is PLAN's "after reflow" with the bodies moved to the copper face — not
the same reflow, but nothing is entered from the bare face. Gap for the iron: same 1.4 mm "tile" trick.
**SnBi second plate pass?** A Sn42Bi58 paste melts at 138 °C, so a second plate pass peaking ≈ 165–175 °C
does not remelt the Sn63 (183 °C) joints [D, JLCPCB low-temp paste guide; Microchip low-temperature
soldering note]. Caveats: SnBi is brittle (bad under pull) [D, JLCPCB]; **never let Sn63 and SnBi meet on
one pad** — "Sn63Pb37 should never be mixed with Sn-Bi" [D, JLCPCB] (the Sn-Pb-Bi phase melts near
96 °C [I, from memory, consistent with that warning]); and it spends another heat cycle (B2).
**Fit:** robust and boring; it is the fallback for anything not reflow-rated.
**trilha:** a `pass` field per part (1 = plate, 2 = iron/hot air, 2b = SnBi plate) driving the two
assembly sheets.

### 2.8 Solder rings / preforms instead of paste for the THT pins
**How:** a solder washer dropped over each lead adds pure metal (paste is ~50 % flux by volume).
Industrial: Alpha Exactalloy flux-cored washers for hole fill [D, macdermidalpha.com]; Indium washers
down to 0.38 mm ID / 0.63 mm OD [D, EDN via search]; PCBWay describes paste around the hole plus a
preform just outside the annular ring [D, pcbway.com PiP with preforms]. Hobby version: wind solder wire
round a 1 mm drill bit and cut into rings [I].
**Fit:** solves the "not enough paste for a lead joint" problem of §2.3 without a step stencil.
**Coupon:** paste-only vs paste + wound ring on the reverse-mounted header.

### 2.9 Carrier plate with reliefs: let leads stick out during the plate reflow
**How:** a 3–5 mm aluminium plate on the hot plate, drilled with clearance holes/pockets where lead
tails or THR pins come through. Heat still flows into the board everywhere else. Wave/reflow pallets do
the same with machined pockets [D, IPC paper on pallet pocket shielding, electronics.org E10&S29_01; a
USPTO pallet patent describes heating the pallet from the back so a connector isn't heated directly]. A
3 mm aluminium plate on a hot plate for even heat is common [D, Hackaday "Tools of the trade: reflow";
repo.hu pcb-rnd pool].
**Fit:** lets you use normal-length leads and real THR parts in the same reflow. Must be drilled, not
lasered: a 60 W MOPA is "generally limited to very thin materials, <0.5 mm" for cutting [A, LightBurn
forum].
**Cost:** one plate per board layout (or a universal grid plate with holes on 2.54 mm and spring pins)
[I]. Plate mass slows the ramp; measure with the thermocouple on a copper pad as PLAN says.

---

## 3. Crazy but maybe

- **The board edge is the connector (card-edge fingers).** Laser-cut a tongue on the board outline, copper
  fingers on it, and plug a card-edge socket on the cable side. No part, no solder joint, no pull on any
  pad. Bare copper fingers survive "10–20 engagements" on ENIG in hobby use; hard gold is the real spec
  [A, KiCad forum "PCB card edge manufacturing"; EEVblog "PCB tracks into connector"]. Bare laser copper
  will oxidise — tin it (hot-air level with the iron) or accept few insertions [I]. Single-sided
  card-edge sockets exist in 3.96 / 2.54 mm [I]. Strong candidate for art pieces that are plugged once.
- **Wire ferrules as rivets.** Bootlace ferrules (Aderendhülsen) stripped of plastic, pushed through, flared
  with a centre punch, trimmed, tinned: "under a minute per rivet once practised"; some ferrules are not
  solderable, file-test first [A, datagor.ru "Металлизация… кабельными наконечниками"]. Cheap source of
  1.1–2 mm copper tubes for §2.4.
- **Copper tape wrapped through a slot.** The Russian foil-tube idea [A, datagor comments] in laser form:
  cut a 2 mm copper-tape tab, push it through a laser slot, fold it flat on the bare face, solder it to
  the copper pad on top. Gives a solderable patch on the bare face and a mechanical "staple" holding the
  pad [I]. Adhesive must take the plate temperature (Kapton-backed tape, not the usual acrylic) [I].
- **Wire staples as pad tie-downs (anti-B1).** A U of 0.5 mm tinned copper wire through two small holes
  either side of a pad, legs clinched flat on the bare face (in a laser-engraved groove so the board
  stays flat), the bight soldered over the pad. NASA workmanship: clinched length ≥ ½ the largest pad
  dimension [D, workmanship.nasa.gov]. Using it as a pad anchor is [I].
- **Turret / swage terminals (tube-amp world).** Keystone swage turrets are staked into a hole with a TL-1
  tool [D, Keystone 1562/1593 listings]; the flare on the far face takes the pull, wires and leads
  solder to the post on top. Eyelet-board amps solder leads into eyelets from the component side
  [A, forum.pedalpcb.com eyelet thread]. A turret per cable wire is a heavy-duty same-side terminal [I].
- **Magnetic pogo / spring contacts (SMD).** A magnetic connector releases long before the pads would
  peel; spring contacts take compression only [I]. Good for removable art modules.
- **FFC/ZIF SMD connectors.** The latch holds the cable; the solder sees almost no pull [I].
- **Conductive epoxy in the hole** as a pseudo-barrel. Reported as a via option at home, below wire and
  rivets in reliability [A, EDN China "在家制作高质量双面PCB"]. Not structural.
- **Blind-ablated vias with solder-filled holes** (KiCad forum fiber-laser user, untested by him) [A,
  forum.kicad.info "Making double sided PCB vias with fibre laser"]. Interesting if you ever go two-sided.

---

## 4. Rejected, and why

- **Classic pin-in-paste counting on barrel fill.** No barrel, no capillary fill; every PiP source
  assumes ≥ 25 µm plated walls [D, bestpcbs PiP rules; Würth ANP078]. Only the top-fillet variant (§2.3)
  or the riveted one (§2.4) survives.
- **Reflowing upside-down (copper face to the plate).** It would crush the SMD parts. The 30 g/in²
  surface-tension rule [D, Flextronics paper on mikrocontroller.net; LCSC blog] applies to ovens, not
  contact plates.
- **Reflowing radial electrolytics or PBT/PA66 housings.** Manufacturers forbid it [D, Chemi-Con,
  Nichicon, Sullins PCN, JST].
- **Press-fit / compliant pins.** Need plated holes with tight tolerance; in bare FR4 they only crack the
  laminate and make no contact [I].
- **Laser-cutting the aluminium carrier plate.** 60 W MOPA cuts < 0.5 mm practically [A, LightBurn
  forum]. Drill it instead.
- **Crimped rivets without solder.** Not gas-tight, oxidise over years [A, mikrocontroller.net].
- **In-studio electroplating of holes (LPKF Contac S4 / ProConduct).** Real through-plating, but chemistry,
  cost, and it plates a hole on a board that has copper on only one face [D, lpkf.com]. Out of scope.
- **Same-side THT with nothing carrying the pull.** Documented to lift traces [A, dangerousprototypes];
  physically worse than conventional THT on laser copper (§0).

---

## 5. Recommended path

1. Default every cable connector to **SMD-native + tie-down slot** (§2.1 + §2.2).
2. For headers/sockets that must be THT: **reverse-mounted, plate-as-tile** (§2.3), LCP/PA9T housings
   only, with **rivets on the two end pins** and/or **epoxy stake** (§2.4, §2.6).
3. Anything not reflow-rated: **second pass by iron**, bodies still on the copper face (§2.7).
4. Keep conventional bare-face THT as the strength reference until the pull test says otherwise.

## 6. Coupon day (B6 + plate), centred on a pull test

No source gave numbers for anything on unplated laser copper, so measure. A luggage scale or a cheap
spring scale and a loop of wire through a mated connector is enough.

| # | coupon | measure |
|---|---|---|
| P1 | conventional THT 1×4 header, bare-face body, iron joint | pull-off force, straight up and 45° sideways (the reference) |
| P2 | reverse-mounted header, plate-as-tile, no anchor | same + does LCP survive, does PBT deform (thermocouple on the housing) |
| P3 | P2 + epoxy stake | same |
| P4 | P2 + rivets on the end pins, counterbored flange | same + board flatness on the plate |
| P5 | JST PH-SM4-TB on laser copper, no tie | same |
| P6 | P5 + tie-down slots | same (should be limited by the tie) |
| P7 | staggered SMD header | same |
| R1 | rivets in laser-cut holes: 1.45 / 1.50 / 1.55 / 1.60 mm | does the rivet hold; does the barrel wet |
| R2 | counterbore depth 0.10 / 0.15 / 0.20 mm | flush flange, FR4 char |
| H1 | solder fill in the 1.4 mm gap: paste only vs paste + wound ring; hole = pin + 0.10 / 0.15 / 0.25 mm | fillet shape, voids, solder migrated down to the tip / plate |
| H2 | TO-220 tab on 15 × 15 mm pad on the plate | time to wet vs small parts |

Record failure mode each time: pad peeled, trace tore, solder cracked, lead pulled out of solder, laminate
broke. That mode is what the checks will be written from.

## 7. What trilha would need

- **Face per part** (already step 1 of PLAN) grows a third value: `smd-copper`, `tht-bare` (classic),
  `tht-copper` (body on copper face, joint on copper face).
- **Pass per part:** 1 plate · 2 iron · 2b SnBi plate. Drives the two assembly sheets.
- **Lead-trim length** printed on the sheet for `tht-copper` (≤ 1.6 mm, or "bottoms on plate").
- **Dog-bone pads** for `tht-copper`: pad extends outside the body outline for paste and iron.
- **Housing temperature** per part, checked against the **plate setpoint** (not the pad peak) for
  `tht-copper` parts whose tails touch the plate; refuse `tht-copper` + pass 1 when the housing is
  PBT/PA66 or unknown.
- **Rivet attribute per pad:** rivet size → drill = OD + 0.1 mm, min pad from the Illinois table; a
  **bare-face counterbore layer** (separate LightBurn layer, needs flip registration); the copper gap
  check run on the enlarged rivet pads, plus flange spacing on the bare face.
- **Tie-down feature** attachable to a connector, cut with the outline.
- **Stencil:** overprint apertures for `tht-copper` pads (≈ 2× solder volume), area-ratio check as planned.
- **Checker warning:** any pull-loaded part (connector, jack, terminal, header) on the copper face with no
  anchor (tie-down, rivet, stake, peg) → warn. This replaces PLAN's blanket "never pin-in-paste" row with a
  conditional one.
- **3D:** `tht-copper` bodies sit on the copper face raised by the gap (1.4 mm for headers), tails flush
  with the bare face; rivet flanges drawn on both faces.

---

## 8. Search terms tried and what each gave

| language / venue | terms | yield |
|---|---|---|
| EN general | "single sided PCB through-hole components mounted on copper side soldered same side" | only textbook "THT on non-copper side"; confirms nothing documents same-side THT as a standard |
| EN | "pin in paste unplated holes single sided intrusive reflow"; "non-plated through hole reflow fillet" | everything assumes plated barrels; no NPTH data at all |
| EN | "solder preform rings through-hole reflow THT washers"; "Indium solder washers" | Alpha Exactalloy, PCBWay, Indium sizes — good |
| EN | "Bungard copper rivets…", "LPKF EasyContac", "copper hollow rivets M0.9", "fiber laser PCB vias rivets" | rich: Bungard, MIT fab, Illinois, Probots, Fortex, KiCad fibre-laser thread, Hackaday |
| EN | "solder pin headers on component side… slide plastic spacer"; "headers on topside" | dangerousprototypes (best anecdotal source), electro-tech (403), allaboutcircuits tile trick (403, summary only) |
| EN | "surface mount pin header pull strength" | vendor guides + modwiggler/usenet anecdotes; no numbers |
| EN | "Würth THR connector… non-plated", "IPC-A-610 lap joint / coined leads", "J-STD-001 unsupported holes" | Würth ANP078 (plated only); IPC sections located but numbers paywalled; NASA clinch rule |
| EN | "hot plate reflow through hole spacer jig", "reflow pallet pockets" | pallets/pockets documented for wave/reflow; nobody does it on a hobby plate |
| EN | "radial electrolytic reflow", "PBT PA9T LCP reflow", "JST XH reflow" | clear manufacturer no's; housing temperature table |
| EN | "TO-220 bent leads surface mount tab" | D2PAK equivalence, onsemi bend rules |
| EN | "SMD screw terminal / barrel jack", "Phoenix PTSM", "WR-TBL" | WR-TBL SMT exists; no pull data |
| EN | "SnBi second pass after Sn63" | JLCPCB step-soldering + "never mix with Sn63"; Microchip note |
| EN | "fab academy … through hole … single sided", "Quentorres" | Fab Academy converts THT headers to SMD; rivets for vias; nobody reverse-mounts |
| EN | "eyelet board", "Keystone swage turret", "Manhattan style" | tube-amp and QRP practice: same-side leaded joints, glue/epoxy for strength |
| EN | "IPC-7721 eyelet", "edge bonding / corner staking", "card edge DIY" | eyelet repair dims; staking claims; card-edge plating debate |
| EN | "Mill-Max SMT pins", "Würth WA-SMSI", "upside down reflow 30 g/in²", "copper peel strength hot" | Sure-Hold pins, SMT standoffs, second-side rule, peel baselines (no hot data) |
| EN | "60 W MOPA cut 1 mm aluminium" | LightBurn forum: impractical > 0.5 mm |
| DE | "einseitige Platine bedrahtete Bauteile auf der Lötseite bestücken"; "Durchkontaktierungsnieten… Hohlnieten" | mikrocontroller.net: one-sided = THT other side, few exceptions, low part height on Lötseite; rivets must be soldered (thread pages 403) |
| ZH | "单面板 直插元件 贴片面 焊接 插件 反贴"; "通孔回流焊 单面板 非金属化孔"; "自制PCB 铆钉 过孔 激光" | process flows (SMT then wave), THR needs ~30× SMT solder, rivets in China ≥ 1 mm OD, conductive epoxy option; nothing on reverse mounting |
| JA | "片面基板 部品面 はんだ付け…"; "基板 ハトメ スルーホール 自作" | brass 打込スルーホール eyelets, Sunhayato スルピン; nothing on reverse mounting |
| RU | "radiokot выводные детали со стороны дорожек"; "пустотелые заклёпки переходные отверстия" | ferrule-rivet method (datagor), wire rivets, foil tube; one radiokot remark "SOT-23 can be soldered on the track side" |

Not reached: r/PrintedCircuitBoard, r/fiberlasers, B站 video descriptions, elecfans, 嘉立创 forum
directly (search engine returned none of them for these terms). Several forum pages (electro-tech-online,
allaboutcircuits, mikrocontroller.net) returned 403 to the fetcher; their content above comes from
search-engine summaries and is marked [A].

## 9. Sources

1. IHI Connectors, *SMT Power Wire Connector Insights* — lugsdirect.com/PDF Documents/SMT-Power-Connector-Insights.pdf
2. JLCPCB, copper peel strength — jlcpcb.com/blog/pcb-copper-peel-strength
3. JLCPCB, pin-in-paste guide — jlcpcb.com/blog/pin-in-paste-through-hole-reflow-stencil-guide
4. JLCPCB, low-temperature Sn-Bi paste — jlcpcb.com/blog/low-temperature-solder-paste-sn-bi-guide
5. Microchip, low-temperature soldering — onlinedocs.microchip.com (GUID-D882D5ED…)
6. Würth ANP078, WE-RJ45 THR — we-online.com/catalog/media/o180061v410 ANP078_EN_a.pdf
7. PCBWay, PiP with preforms — pcbway.com/blog/Engineering_Technical/Pin_in_Paste_using_Solder_Preforms_PCBs.html
8. MacDermid Alpha Exactalloy washers — macdermidalpha.com/assembly-solutions/products/solder-preforms/alpha-exactalloy-washers-hole-fill
9. bestpcbs PiP design rules — bestpcbs.com/blog/2026/07/pin-in-paste/
10. Dangerous Prototypes, soldering headers without drilling holes — dangerousprototypes.com/blog/2014/10/10/soldering-headers-without-drilling-holes/
11. allaboutcircuits, header socket on copper side of single sided board — forum.allaboutcircuits.com/threads/soldering-header-socket-on-copper-side-of-single-sided-board.45991/
12. electro-tech-online, DIY PCBs headers on topside — electro-tech-online.com/threads/diy-pcbs-headers-on-topside.41550/
13. MIT fab, PCB rivets — fab.cba.mit.edu/classes/863.16/doc/tutorials/PCB_Rivets
14. Illinois ECE shop prototyping guidelines — ece.illinois.edu/about/eshop/prototyping-guidelines
15. Bungard rivets — bungard.de/de/produkte-verbrauch/verbrauchsmaterial/durchkontaktier-nieten ; pcbprototyping.com/bungard-elektronik/products/consumables/rivets/
16. Probots M0.9 × 2.5 rivets — probots.co.in/m0-9-x-2-5mm-copper-hollow-pcb-rivet-20pcs-pack.html
17. Fortex PTH400 tools — rs-online.com (2157018, 2157021)
18. Hackaday, DIY through-hole plating like a boss — hackaday.com/2015/02/25/diy-through-hole-plating-like-a-boss/
19. Hackaday, perfecting 20 minute PCBs with laser — hackaday.com/2025/01/05/perfecting-20-minute-pcbs-with-laser/
20. KiCad forum, double-sided vias with fibre laser — forum.kicad.info/t/making-double-sided-pcb-vias-with-fibre-laser/60566
21. mikrocontroller.net topics 249960, 184983, 178465, 73053
22. datagor.ru, hole metallisation with cable ferrules — datagor.ru/practice/diy-tech/2474-metallizaciya-otverstiy-pechatnoy-platy.html
23. Original Mind 打込スルーホール — originalmind.co.jp/goods/07913 ; Sunhayato スルピン blogs (jp1khy.air-nifty.com 2020/07)
24. EDN China, home double-sided PCB — ednchina.com/article/8890.html
25. SparkFun SMD female headers — sparkfun.com/vertical-female-header-1x10-smd.html ; SMD barrel jack PRT-12748
26. Fischer Elektronik SMD female headers — fischerelektronik.de (press release)
27. JST PH datasheet (SM4-TB) — cdn.sparkfun.com/assets/0/e/f/7/2/ePH.pdf ; JST eXH datasheet
28. Würth WR-TBL — digikey.com/en/product-highlight/w/wurth-electronics/wr-tbl-terminal-blocks
29. Würth WA-SMSI SMT spacers + performance flyer — mm.digikey.com/…/WA-SMSx_Performance_Flyer.pdf
30. Mill-Max Sure-Hold SMT pins — mill-max.com/products/new/sure-hold-surface-mount-pcb-pins
31. LCSC/CJT connector plastics guide — lcsc.com/blog/?p=613 ; Sullins PBT PCN (futureelectronics)
32. Chemi-Con precautions — chemi-con.com/wp-content/uploads/2021/04/Precautions-and-Guidelines-for-Aluminum-Electrolytic-Capacitors.pdf ; Nichicon tec2
33. Panasonic FK 1500 µF 12.5 × 13.5 — farnell EEEFK1C152AQ
34. onsemi SOLDERRM; Nexperia AN11172; KiCad forum TO-220 as heatsink
35. Second-side reflow 30 g/in² — mikrocontroller.net/attachment/345860/Component_Candidacy_of_Second_Side_Reflow_with_Lead-Free_Solder.pdf
36. IPC pallet pocket paper — electronics.org/system/files/technical_resource/E10&S29_01.pdf
37. Hackaday tools of the trade: reflow; repo.hu pcb-rnd smd_reflow; RepRap HotplateReflowTechnique
38. Hoenle edge/corner bonding — hoenle.com/products-solutions/applications/bonding-potting/pcb/edge-bonding-and-corner-bonding/
39. NASA workmanship, through-hole soldering (clinch) — workmanship.nasa.gov
40. Intertronics eyelets for PTH repair — intertronics.co.uk/product/eyelets-pcb-plated-through-hole-repair/
41. Fab Academy: Quentorres (Skylab 2024), Charlotte/Bucknell rivet notes
42. Manhattan / ugly construction — hackaday.com/2016/05/04/getting-ugly-dead-bugs-and-going-to-manhattan/ ; ampgarage.com Manhattan thread
43. pedalpcb eyelet-board thread; Keystone swage turret listings
44. KiCad forum card-edge; EEVblog "PCB tracks into connector"
45. LightBurn forum, 60 W MOPA cutting metal
46. modwiggler SMD pin headers; sci.electronics.design SMT vs THT strength
