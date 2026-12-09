# cravado · research 3: how the tool asks for measurements, takes them back, and proves the fit

Design note, Oct 20 2026 (late). Grounded in `artworks/sunrise-sunset/band-bench/` (two-drum v3, motor-columns, PARTS-READY). No code.

---

## 0. The headline failure, and what it teaches

**What happened (Oct 20, 22:08).** The printed base, and the motor plates before it, put the Roller485 Lite's mounting screws on a **24 mm square**. The real motor mounts only through its **4 corner holes, Ø4.85, on a 32 mm square**. The 4 points on the 24 mm square underneath are **the housing's own screws**, not tapped holes for us. Edson had to drill the base by hand. The hole Ø, the corner radius (R4) and the counterbore under each corner were also never measured: they were estimated from photos.

Three lessons. The tool is built around them:

1. **The error was about which holes, not about a number.** Nobody misread 32 as 24. A session looked at a drawing, saw two hole patterns and picked the wrong one. So a card has to ask **what a feature is for** ("are these the holes the motor is screwed down through?") before it asks **how big it is**.
2. **A datasheet or drawing is a claim, not a fact.** The same motor had already been modelled 40 mm tall when it is 30 (v2 → v3). One measurement of the total height on day one would have caught it. PARTS-READY even says: *"The 20 mm hole circle comes from the M5Stack motor drawing... not from measuring a spare Roller."* That line belongs in a red ledger row, not in a footnote.
3. **The cheapest proof is a 3-minute flat coupon.** A 1.2 mm plate with the 4 holes and the Ø41 can outline, laid on the motor, would have shown the 24/32 mismatch at once. The base took 40 minutes and then needed a drill.

The rest of this note is how to make lessons 1 to 3 automatic.

---

## 1. Measurement taxonomy

**General rules for every reading**
- Close the jaws and zero the caliper at the start of each session. Then measure a **known reference** first: the 6701ZZ outer ring must read 18.00 (±0.02). If it doesn't, the caliper is off and nothing else counts.
- Measure **bought metal parts** with light thumb pressure. Measure **printed plastic** with even lighter pressure, because the jaws squash PLA by 0.02–0.05 mm.
- For any diameter that will be a fit (bore, pin, can), take **two readings, turned 90°**. Two readings show if it's oval, and keep the average.

**Accuracy to expect (typical 150 mm digital caliper, 0.01 display)**

| Kind | Real accuracy | Main trap |
|---|---|---|
| Outside | ±0.02–0.03 | jaws not square to the part, measuring over a chamfer or burr |
| Inside, bore ≥ 10 mm | ±0.05 | jaws on a chord (not the diameter), so the reading is **too small** |
| Inside, bore < 6 mm | ±0.1, often worse | the knife tips are thick compared with the hole; an entry chamfer makes the mouth look bigger than the hole |
| Depth (rod) | ±0.05 | rod not vertical, body not flat on the reference face |
| Step (back faces) | ±0.05 | rocking on a rounded edge |
| Centre-to-centre (derived) | ±0.05–0.1 | derived from two edge readings; see below |
| Thread | pitch exact, Ø ±0.05 | measuring a tapped hole, which you can't do; use a screw |
| Bore by pin/drill shank | ±0.02–0.05 | the best method for small holes: the largest shank that enters freely |

**The kinds, with how the tool asks (EN / PT-BR)**

Vocabulary: caliper = *paquímetro*. Outside jaws (big, bottom) = *bicos externos*. Inside jaws (small, top) = *orelhas* (*bicos internos*). Depth rod (the tail) = *haste de profundidade*. Back faces of the head (step) = *encosto de ressalto*. Zero = *zerar*.

1. **Outside (OD, width, thickness).** *Example: the Roller can Ø41, the base square 40, the 6701 outer ring 18.*
   - EN: "Big bottom jaws. Close them on the can, at its widest, jaws flat against it. Read. Turn the can a quarter turn and read again."
   - PT: "Bicos de baixo, os grandes. Feche no corpo que gira, na parte mais larga, bicos encostados retos. Leia. Gire um quarto de volta e leia de novo."
   - Traps: **the can turns**, so it rotates as you close the jaws and you read across a seam or label. Hold the can with the other hand. Don't measure over the chamfer at the top edge: go 3 mm down from the face.

2. **Inside (bore, slot width).** *Example: the rotor centre bore Ø12.6, the base corner holes Ø4.85, a printed lid hub bore for the 6701.*
   - EN: "Small top jaws, the pointy ones. Put them into the hole, open them until they touch, and rock gently. Keep the **biggest** number you see. Do it twice, turned 90°."
   - PT: "Orelhas de cima, as pontudas. Coloque dentro do furo, abra até encostar e balance de leve. Fica o **maior** número que aparecer. Duas vezes, girando 90°."
   - Traps: the jaws sit on a chord, so the reading is too small. Fix: the maximum while rocking. The entry chamfer: push the jaws 1 mm in, past it. **Under 6 mm, don't trust the inside jaws**: use the shank method (below).

3. **Bore by shank (pin gauge, drill bit).** *Example: the Ø4.85 corner holes. Use the drill bits in the studio (4.5, 4.8, 5.0).*
   - EN: "Find the biggest drill bit that slides into the hole by its smooth end, without forcing. Tell me its size. Then measure that bit's shank with the big jaws."
   - PT: "Ache a maior broca que entra no furo pela parte lisa, sem forçar. Me diga o tamanho. Depois meça a parte lisa dela com os bicos grandes."
   - It turns an inside measurement (hard) into an outside one (easy). The tool should **prefer it for every hole under 8 mm**.

4. **Depth.** *Example: how deep the M3 holes in the rotor face go (2.5 by the drawing, and it decides the screw length); the recess under each corner hole (1 mm, estimated).*
   - EN: "Tail rod. Rest the end of the caliper flat on the face, slide the rod down into the hole until it touches bottom. Keep the caliper upright."
   - PT: "Haste do rabo. Apoie a ponta do paquímetro reta na face, desça a haste no furo até tocar o fundo. Paquímetro em pé."
   - Trap: a tapped M3 is too thin for the rod on most calipers. Ask instead: "Screw an M3 in by hand until it stops. Measure how much sticks out" (*"Rosqueie um M3 com a mão até parar. Meça quanto sobra para fora."*). Depth = screw length − sticking out.

5. **Step (shoulder height).** *Example: the can's height above the square base (14.8); the face of the rotor above the ports.*
   - EN: "Open the caliper a bit. Put the flat back of the head on the lower face and the end of the moving jaw on the upper face. Read."
   - PT: "Abra um pouco. Encoste a parte de trás da cabeça na face de baixo e a ponta do bico móvel na face de cima. Leia."
   - Fallback: two outside heights (total 30, base 15.2) and subtract. The tool does the subtraction, not Edson.

6. **Centre-to-centre via edge-to-edge (hole patterns).** This is the measurement that would have caught the 24/32 error.
   - Method: **outer span** (far edge to far edge, with the inside jaws or the tips of the outside jaws) and **inner span** (near edge to near edge, outside jaws). Centre-to-centre = (outer + inner) / 2. The hole Ø cancels, and as a bonus Ø = (outer − inner) / 2 comes out free.
   - Roller example: corner holes Ø4.85 on 32 → outer ≈ 36.85, inner ≈ 27.15 → c-c 32.00, Ø 4.85.
   - Why not grab the edges directly: on the motor's closed underside the big jaws can't reach the near edges between two holes. So the tool never asks for "inner span" on a real part. It asks for this:
   - EN: "Put the tips of the small jaws into two neighbouring holes and spread them apart until they stop (A). Then put a drill bit that fits into each hole and measure **over the two bits** with the big jaws (B). I'll do the math." Bits in holes make edges you can grab. (B) − bit Ø = centre-to-centre, and it's the most reliable.
   - PT: "Ponha a ponta das orelhas em dois furos vizinhos e abra até travar (A). Depois coloque uma broca que entra em cada furo e meça **por fora das duas brocas** com os bicos grandes (B). A conta é comigo."
   - **Pattern on a square base:** measure one side **and one diagonal**. For the 32 square, the diagonal must be 45.25. If side and diagonal don't agree, the pattern isn't square (or it's the wrong pair of holes).
   - **The identity question comes first** (lesson 1): "Here are 8 points under the motor (photo). Which ones go all the way through? Push a toothpick: through or blind?" (*"Quais atravessam? Enfie um palito: passa ou não passa?"*) Through + counterbored = mounting. Blind with a screw head inside = housing. A 20-second question that would have prevented the base reprint.

7. **Bolt circle (holes on a circle).**
   - 4 holes (rotor face, 4× M3 on Ø20): measure over two **diagonally opposite** holes, with screws or bits in them. BCD = span − pin Ø. Check: adjacent c-c must be BCD × 0.7071 (Ø20 → 14.14).
   - 3 holes: adjacent c-c = s, BCD = s × 1.1547.
   - 6 holes: adjacent c-c = BCD / 2.
   - Tapped holes: screw M3x5s in loosely and measure **over the screw heads**, minus the head Ø (measured separately). Or over the shanks before they're fully in.
   - EN: "Put an M3x5 in two opposite holes of the turning face, loose. Measure over the two screw heads with the big jaws. Then measure one head."
   - PT: "Coloque um M3x5 em dois furos opostos da face que gira, soltos. Meça por fora das duas cabeças com os bicos grandes. Depois meça uma cabeça."

8. **Thread.** *Example: the rotor face M3; the M3x20 + nut through the base.*
   - OD with the big jaws on the screw (an M3 reads 2.85–2.95, not 3.00: that's normal). Pitch with a thread gauge, or **measure 10 threads with the caliper**: M3 = 5.0 mm (pitch 0.5); M2.5 = 4.5; M4 = 7.0.
   - Tapped hole size: **never measure it**: find the screw that goes in.
   - EN: "Find a screw that goes into this hole by hand. Measure its thread outside, and the length of 10 threads."
   - PT: "Ache um parafuso que entra nesse furo com a mão. Meça a rosca por fora e o comprimento de 10 fios."

9. **Clearance against a moving part (swept envelope).** Not a caliper kind, but it's what killed the v2 skirt and what the base v3 warning is about (an M3 head Ø5.5 at r 22.6 reaches 0.6 mm under the edge of the can, r 20.5).
   - Ask as a **physical test**, not a number: "Put one screw in a corner hole. Turn the can by hand one full turn. Does it touch?" (*"Coloque um parafuso num canto. Gire o corpo uma volta inteira com a mão. Encosta?"*). The answer is yes/no + gap, and it's a fact in the ledger.

---

## 2. The MEASUREMENT CARD

**One card = one number (or one yes/no) about one physical object.** It's never "measure the motor."

**What it shows**
- **Object photo or drawing** (a photo from `photos/` or a render of the fit model), with **one** dimension highlighted in colour and the others greyed out.
- **The jaws icon**: which part of the caliper to use (outside / inside / depth / step / over-pins), as a small drawing of the caliper with that part lit.
- **How**, in one or two lines, EN or PT (whichever he's speaking that evening).
- **Expected range**: the claim from the datasheet or drawing ± a window. A reading outside the range is not refused: the card turns amber and asks "sure? read again." That is the guard against cm/mm, a misread digit, the wrong pair of holes.
- **Why it matters**: the printed feature that depends on it ("base: 4 towers Ø4.6 that go into these holes"), and the cost of a mistake ("base, 40 min print").
- **Source now**: `datasheet (M5Stack drawing)`, `estimated from photo IMG_8019`, `assumed`. Shown as a tag.

**How he answers** (in order of preference)
1. **Type on the page.** Big numeric keypad, the comma is fine (`4,85` = `4.85`), mm implied. Fastest and unambiguous. The default.
2. **Voice.** "C3, trinta e seis vírgula oito cinco." The session writes it in the card and **reads it back** ("C3 corner holes outer span: 36.85"). It isn't a fact until the card shows it and he hasn't objected.
3. **iPad.** The tool places the photo with empty boxes (C1, C2...) as an underlay through rascunho; he writes the numbers in the boxes and sends it. The session transcribes into the cards and shows them for one "yes" (see §7).
4. **Photo of the caliper on the part** (optional, the best proof). The session reads the LCD and **also checks the jaws are where the card asked**. Use it for the 1–2 readings that matter most (the hole pattern), not for all of them. LCD reading from a photo is a bonus, not a requirement: if a digit is unclear, it asks.

**After the answer**, the card folds into a **fact** with provenance:

```
F-017  roller485-lite#A · base corner holes · centre-to-centre (side)
       32.02 mm   ±0.05   measured · Edson · 2026-10-20 23:41 · over-pins (Ø4.80 bits)
       raw: over pins 36.82 · pin 4.80          supersedes: datasheet 32 (M5Stack drawing)
       used by: base.towers, base.screw-holes, motor-plate-v2
```

**Mockup, the card (iPad portrait / phone, black page)**

```
┌──────────────────────────────────────────────┐
│ cravado · band-bench / two-drum      3 of 5  │
│──────────────────────────────────────────────│
│                                              │
│  C3   MOTOR A · corner holes, centre-to-     │
│       centre (one side)                      │
│                                              │
│      ┌──────────────────────────┐            │
│      │ ●  ◦                ◦  ● │  ← photo   │
│      │    ◦  ┌────────┐  ◦     │    of the  │
│      │       │ ports  │        │    motor's │
│      │    ◦  └────────┘  ◦     │    under-  │
│      │ ●  ◦                ◦  ● │    side    │
│      └──────────────────────────┘            │
│        ●━━━━━━━━━━━━━━━━━━━━━━━●  ← THIS     │
│        (◦ greyed: housing screws, not ours)  │
│                                              │
│  JAWS   [ big jaws, over two drill bits ]    │
│         ╞═╗                                  │
│           ╚══ lit                            │
│  HOW    Drop a drill bit that fits into two  │
│         neighbouring corner holes. Measure   │
│         over both bits. Then the bit alone.  │
│                                              │
│  EXPECT over bits ≈ 36.8  (32 + bit)         │
│         datasheet: 32 on a square · M5Stack  │
│                                              │
│  WHY    base towers Ø4.6 go into these holes │
│         wrong = base reprint (40 min)        │
│                                              │
│  ┌──────────────────┐ ┌──────────────────┐   │
│  │ over bits  36.82 │ │ bit Ø     4.80   │   │
│  └──────────────────┘ └──────────────────┘   │
│   = centre-to-centre 32.02  ✓ in range       │
│                                              │
│  [ can't measure ]   [ photo ]   [ OK ▸ ]    │
└──────────────────────────────────────────────┘
```

**Mockup, the identity card (comes before C3)**

```
┌──────────────────────────────────────────────┐
│  C2   MOTOR A · which holes hold the motor?  │
│                                              │
│      ┌──────────────────────────┐            │
│      │ 1  5                6  2 │            │
│      │    ·                ·    │            │
│      │    7                8    │            │
│      │ 3                      4 │            │
│      └──────────────────────────┘            │
│                                              │
│  Push a toothpick into each one.             │
│  Tap the ones it goes ALL THE WAY through.   │
│                                              │
│   [1] [2] [3] [4]   [5] [6] [7] [8]          │
│                                              │
│  WHY    the base is screwed through these.   │
│         Oct 20: a base was printed on 5–8.   │
│                                              │
│  [ not sure → photo ]              [ OK ▸ ]  │
└──────────────────────────────────────────────┘
```

**Mockup, the out-of-range state**

```
┌──────────────────────────────────────────────┐
│  C5   BEARING 6701ZZ · outer ring       ⚠    │
│  you typed   1.80                            │
│  expected    17.95 – 18.02                   │
│  cm? → 18.0 mm      a digit lost? → 18.0?    │
│  [ read again ]          [ yes, 1.80 is ok ] │
└──────────────────────────────────────────────┘
```

---

## 3. The ORDER

**The rule: interfaces, bought before designed, biggest consequence first.**

1. **Build the contact graph first** (no numbers). Each node is an object (motor A, motor B, bearing ×4, drum L/R, lid ×2, base, disc, ribbon, M3 screws, the print bed). Each edge is a place where two things touch or must not touch. Only edges need measurements. A dimension that touches nothing (the drum's outer look) is a design choice, not a card.
2. **Identity before size** (lesson 1): for every bought part, the first card on each face is "what is this hole/face for".
3. **Bought parts before designed parts.** Printed parts are made from the bought parts' numbers; asking about a printed part first is backwards.
4. **Rank by consequence** = (print time of every part that depends on it) × (can it be fixed by hand?). The base hole pattern: 40 min, needs a drill → first. The ribbon slot 0.8: forgiving, the key takes up the play → last, or never.
5. **One reference measurement first** (6701 OD = 18.00) as the caliper check. It's also the bearing's anchor (see below), so it costs nothing.

**For two-drum, the order would have been:**

| # | Card | Object | Why here |
|---|---|---|---|
| C1 | 6701ZZ outer ring (caliper check + anchor) | bearing | calibrates the caliper; confirms the ISO datasheet |
| C2 | which holes hold the motor down (identity) | motor A underside | **the failure of Oct 20** |
| C3 | corner holes c-c, side, over bits | motor A | base towers + screws |
| C4 | corner hole Ø (biggest bit that enters) | motor A | tower Ø4.6, screw M3 |
| C5 | total height 30 (anchor of the M5Stack drawing) | motor A | the 40-vs-30 mistake |
| C6 | rotor face: 4× M3 over two opposite screws | motor A can | drum bolt circle Ø20 |
| C7 | M3 depth in rotor (screw-and-subtract) | motor A can | screw length M3x5 |
| C8 | swept test: screw head in a corner, turn the can | motor A | base v3 warning |
| (C9) | motor B, only C3 + C5 | motor B | same model: two anchors, not all again |

That's 8 cards for a two-motor assembly, about 10 minutes with a caliper. Everything else comes from datasheets with an anchor, or is a design value.

**How it avoids asking too much: the anchor rule**
- A **standard part** (ISO bearing 6701ZZ, DIN 912 M3 screw, M3 nut) gets **one anchor** measurement: its most critical dimension. If the anchor matches within 0.05, the rest of the datasheet becomes `datasheet ✓anchored`.
- A **maker's drawing** (M5Stack) gets **two anchors**: one overall size (height 30) and one functional (the hole pattern). If either is off by more than 0.3 mm, **the drawing is distrusted**: every dimension from it that touches something becomes a card.
- A **second unit of the same part** (motor B) gets **one anchor** (the pattern), to catch a different revision.
- A dimension that only touches a **forgiving feature** (slot + key, slotted holes like the crank's "slots allow 2 mm") can stay `assumed` if the ledger shows the slack is bigger than the uncertainty.

**"I can't measure that"** (the button on every card). In order:
1. **Derive it** from two easier readings (step = total − base; c-c = over pins − pin; BCD from adjacent c-c). The card turns into two simpler cards.
2. **Transfer it**: press the part into modelling clay or a piece of tape, or put a bit/screw in and measure over it. For the underside of the motor: lay it on paper, trace the holes with a pencil through them, measure the paper.
3. **Print a gauge** (§6): a 3-minute coupon whose fit *is* the measurement.
4. **Datasheet with a flag**: the row stays amber, and the design must **absorb the doubt** (slots instead of round holes, a bigger clearance), and the ledger says how much doubt it absorbs. Amber never becomes green by itself.

---

## 4. The FIT LEDGER

**Every edge of the contact graph is one row.** It's the single screen that says whether the part will fit.

Columns: `#` · A feature · B feature · real value (source) · designed value · printed-expected · clearance · fit type · status.

- **Real value** is what the bought part (or the other printed part) is, with its provenance tag.
- **Designed** is the number in the CAD.
- **Printed-expected** = designed + the printer correction for that feature type (P2S, PLA, 0.4 nozzle: holes typically come out 0.1–0.2 small, outside 0–0.1 large; replaced by the coupon results once there are some). Fits are judged on **printed-expected**, never on designed. This is where most "it should have fit" comes from.
- **Fit type** with target windows (FDM PLA, judged on printed-expected):

| Fit | Clearance | Feels like | Use |
|---|---|---|---|
| press | −0.05 … 0.00 | pushed in with a thumb or a clamp, stays | bearing OD into a printed hub |
| snug / slip | +0.05 … +0.15 | slides with a little friction, no play | pin into bearing ID, tower into a motor hole |
| clearance | +0.2 … +0.4 | free, small play | screw through a hole (M3 → 3.3–3.4) |
| loose | > +0.5 | free, visible play | ribbon in a slot, parts that must never bind |
| gap (moving) | ≥ 1.0 | never touches | anything near the turning can |

- **Status**: `ASSUMED` (red if the fit is press/slip/gap, amber otherwise) · `DATASHEET` (amber) · `DATASHEET ✓anchored` (green for clearance/loose, amber for press/slip) · `MEASURED` (green if the clearance is in the window) · `PROVEN` (a coupon or a printed part passed; dark green, locked).

**Rule: a row is red when it's outside the window, OR it's press/slip/gap and only assumed.** A red row **blocks export**: the tool won't write the STL, and the 3dprinter session won't slice a part whose header has no green ledger stamp (§9).

**Mockup, the ledger for two-drum, as it would have looked on Oct 20 at 21:10, before anything was measured**

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ cravado · two-drum · FIT LEDGER                         2 red · 5 amber · 3 green      │
│────────────────────────────────────────────────────────────────────────────────────────│
│ #  A (feature)              B (feature)             real        design  print~  fit      │
│────────────────────────────────────────────────────────────────────────────────────────│
│ ■1 motor corner holes c-c   base screw/tower c-c    24 ASSUMED  24      24      locate   │
│      ↳ "24 mm square" from the drawing; identity never asked           ✗ BLOCKS base │
│ ■2 motor corner hole Ø      base tower Ø            4.85 photo  4.60    4.65    +0.20  loc.│
│ ■3 can Ø41 (turns)          M3 head Ø5.5 @ r22.6    20.5 draw.  —       —       −0.6 gap │
│      ↳ the head reaches under the can edge          ✗ BLOCKS base │
│ ▲4 rotor M3 bolt circle     drum holes              Ø20 draw.   Ø20     Ø20     slots? │
│ ▲5 rotor M3 depth           screw M3x5 − plate 3    2.5 draw.   2.0     2.0     0.5 ok │
│ ▲6 rotor bore Ø12.6         drum relief             12.6 draw.  —       —       n/a    │
│ ▲7 motor height             drum plate z            30 photo    30      —       stack  │
│ ●8 6701 ID 12               pin Ø11.9               12 ISO ✓    11.90   11.95   +0.05 slip│
│ ●9 6701 OD 18               lid hub bore            18 ISO ✓    18.15   18.00   0.00 press│
│ ●10 ribbon 0.15             slot 0.80               0.15 Edson  0.80    0.70    loose  │
│ ●11 base 250 × 60           P2S bed 256 × 256       256 spec    250     250     +6     │
│────────────────────────────────────────────────────────────────────────────────────────│
│ ■ red: export blocked    ▲ amber: allowed for a coupon only    ● green                 │
│ [ open the cards for 1, 2, 3 (5 min) ]          [ print a coupon for 1–3 (3 min) ]      │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

(On a phone the table collapses: one row per line, `A ↔ B · clearance · status`, tap to expand.)

Row 1 is exactly the Oct 20 failure: the base would never have left the tool until card C2 (identity) and C3 (pattern) turned it green.

---

## 5. The step-by-step visual flow

**"I want a part"** (e.g. "a drum on the motor that holds 8 ribbons") and **"I want an assembly"** (the two-drum bench) use the same screens. The assembly just has more rows in each.

```
 S1 INTENT ─▶ S2 PARTS ─▶ S3 CONTACTS ─▶ S4 CARDS ─▶ S5 LEDGER ─▶ S6 COUPON ─▶ S7 PART ─▶ S8 PRINT
   "yes"        "yes"        "yes"        (answers)     "yes"       result       "yes"      the go
```

**S1 · Intent.** The session restates in one sentence + his sketch. *"Two drums, one on each Roller, 19 cm apart; each drum holds 8 ribbon ends; a still lid with 2× 6701 carries the 42 cm disc."* Edson's numbers are tagged `intent · Edson` (19 cm, 42 cm, 0.15 mm), never mixed with measurements.
**Yes locks:** the function and the intent numbers.

**S2 · Parts list, with a picture each.** Bought (photo from `photos/` or "take a photo now") and to-print (a rough render). Each with a quantity and the **exact unit** ("motor A = the Roller with the white tape", to stop measuring one motor and mounting the other).

```
┌──────────────────────────────────────────────┐
│ S2 · PARTS                     two-drum      │
│──────────────────────────────────────────────│
│ BOUGHT                                       │
│ [photo] Roller485 Lite ×2     A · B (tape)   │
│ [photo] bearing 6701ZZ ×4     12 × 18 × 4    │
│ [photo] M3x5 ×8 · M3x20 ×8 · M3 nut ×8       │
│ [photo] black disc Ø420                      │
│ [photo] ribbon PET 0.15 × 30                 │
│ TO PRINT                                     │
│ [render] base 250×60          1   ~40 min    │
│ [render] drum L / R           2   ~55 min    │
│ [render] lid                  2   ~20 min    │
│ [render] key                 16   ~10 min    │
│                                              │
│ missing a photo: motor underside → [ take ]  │
│                              [ yes, these ▸ ]│
└──────────────────────────────────────────────┘
```
**Yes locks:** the list of objects (nodes).

**S3 · Contacts and sizes, with dimension lines.** An exploded view of the assembly; each contact is a numbered line between two parts; each needed dimension is drawn on the object, with its current source tag. This is where Edson **sees every number before he's asked for it**.

```
┌──────────────────────────────────────────────┐
│ S3 · WHERE THINGS TOUCH                      │
│                                              │
│          ═══════ disc ═══════                │
│              ┌─lid─┐   ⑨ 6701 OD → hub       │
│              │ ▣ ▣ │   ⑧ pin → 6701 ID       │
│          ┌───┴─────┴───┐                     │
│          │   drum      │ ⑩ ribbon → slot     │
│          └──┬──────┬───┘ ④ ⑤ M3 on Ø20 ?     │
│           ( can  Ø41 ) ③ turns: keep clear   │
│          ┌──────────────┐                    │
│          │ motor base 40│ ① ② corner holes ? │
│          └──────────────┘                    │
│        ═══════ base ═══════  ⑪ P2S bed       │
│                                              │
│  ?  = I need you to measure (6 cards)        │
│  ✓  = datasheet + one check (2 cards)        │
│  ·  = my design choice                       │
│                          [ yes, that's it ▸ ]│
└──────────────────────────────────────────────┘
```
**Yes locks:** the contact graph (edges) and which ones become cards.

**S4 · Measurement cards** (§2), in the §3 order, **at most 5 per round**. Each answered card shows as a fact. No "yes" per card: the answer itself is the yes, and out-of-range readings ask again.

**S5 · Fit ledger** (§4). The session has now updated the CAD from the facts. Edson sees every row with clearance and status. Red rows have a button: "card" or "coupon".
**Yes locks:** the designed values for every green row. (He can't say yes while a row is red.)

**S6 · Coupon** (§6), only when the ledger has a slip/press/gap row that isn't PROVEN, or a red row he chose to settle by printing. Result: pass / tight / loose / doesn't go, by a single tap.
**The result locks:** that row as PROVEN, and the printer correction for that feature type.

**S7 · The full part.** Render, a section through each interface with the clearance written on it, print time, orientation on the bed, supports none/yes. Plus a **"what you'll do with your hands"** line (screws, order of assembly).
**Yes locks:** the STL (stamped with the ledger hash).

**S8 · Print.** Handed to the 3dprinter session with the stamp. That session does its own DFM check and then the usual plate photo → Edson's go.

**What a later change re-opens.** Every fact knows its dependents (fact → ledger rows → features → parts). A change re-opens **only what depends on it**, and shows it:

```
┌──────────────────────────────────────────────┐
│ CHANGED  F-017 corner c-c  32.00 → 32.30     │
│          (motor B, different batch)          │
│ RE-OPENED   ledger row 1 (base L/R towers)   │
│             part: base       → S5, S7        │
│ STILL LOCKED drum, lid, key  (don't touch it)│
│ already printed: base v3  → reprint? coupon? │
└──────────────────────────────────────────────┘
```

Rule: changing an intent number (axis gap 19 → 21 cm) re-opens S1 → S7 only for the parts that carry it (the base). Changing a measurement re-opens S5 → S7 for its rows. Nothing re-opens S2/S3 unless a **new object** or a **new contact** appears.

---

## 6. Test coupons

**When to print one.** Any of:
- a row is press, slip or gap (moving), and isn't PROVEN yet, and the part it lives on takes > 15 min;
- a row is red because it can't be measured (the underside of the motor, a tapped hole, a feature inside a turning part);
- it's the first time this printer/material makes this kind of feature (a press fit for a 6701 on the P2S in PLA).

Never when the whole part prints in under ~10 min: then the part *is* the coupon.

**Design rule: flat, ≤ 3 min, and only the interface.** Same orientation and the same feature as in the real part (a hole printed vertical behaves differently from one printed lying down). Labels embossed on the coupon.

**The coupons the two-drum bench needed**

1. **Motor footprint plate** (≈ 3 min). 1.2 mm thick, 44 × 44: the 4 corner towers Ø4.6 on the measured 32.02 square, M3 through-holes, and a thin ring Ø41 + 2 mm showing where the can sweeps. **Test:** lay it on motor A upside down. Do the towers drop into the holes? Put an M3 in one corner, turn the can: does the head touch? This one coupon proves ledger rows 1, 2 and 3: **the whole failure of Oct 20**.
2. **Rotor flange disc** (≈ 2 min). 3 mm disc with 4 holes on Ø20 and the M3x5 counterbores. **Test:** do all 4 screws start by hand? Is the screw tight after 2 mm of thread?
3. **Fit comb for the bearing** (≈ 4 min). One strip with 5 bores: 17.95 · 18.00 · 18.05 · 18.10 · 18.15, and 5 pins: 11.80 · 11.85 · 11.90 · 11.95 · 12.00. **Test:** "In which bore does the 6701 press in and stay? On which pin does it slide with no play?" (*"Em qual furo o rolamento entra apertado e fica? Em qual pino ele desliza sem folga?"*)

**How the result feeds back.** The coupon is a measurement with a different instrument:
- A pass marks the row `PROVEN · coupon CP-03 · 2026-10-20`.
- The fit comb is better than a pass/fail: the chosen bore says "**on this printer, a designed 18.05 is a press fit for 6701 OD**". That becomes a **printer fact** (P2S · PLA · 0.4 · vertical hole Ø18: −0.05 to −0.10), stored outside the project and reused for every future project: the `printed-expected` column of every ledger gets better over time.
- A fail with a direction ("tight", "won't go", "loose") moves the design value one comb step and makes the coupon again, or (if it was a footprint error) re-opens the identity card.

Coupon answer screen:

```
┌──────────────────────────────────────────────┐
│ COUPON CP-01 · motor footprint · on motor A  │
│                                              │
│ towers drop into the 4 holes?                │
│   [ yes, free ] [ yes, tight ] [ no ]        │
│ M3 head in a corner, turn the can:           │
│   [ never touches ] [ touches ]              │
│ photo of it sitting on the motor (optional)  │
│                                   [ done ▸ ] │
└──────────────────────────────────────────────┘
```

---

## 7. Voice + iPad

**Voice (he's holding a caliper: his hands are busy, so voice is the main channel).**
- Every card has a **short code** (C3) read aloud on the page. He says "C3, trinta e seis oito dois" or "C3: 36.82". No code → the session answers the open card at the top, and says which one.
- **Always read back**: "C3 over the bits: 36.82. Bit: ?" He doesn't need to answer if it's right; the page shows it. Saying "não" / "errado" undoes the last value.
- Number words: "vírgula", "ponto" and a pause are all decimal points. "Trinta e seis e oitenta e dois" is 36.82. If it's ambiguous ("dezoito quinze": 18.15 or 18.015?), the range check decides, and if both are in range, it asks.
- Voice comes in through MsCurator's lines into the session (the existing channel). The card page must show the value within a second or two, so he can glance at it.
- **Avoid:** taking a number from a spoken sentence that didn't name a card or isn't the open card ("the disc is like 42 or so" is intent, not a measurement). Avoid long spoken instructions back: the page has the instruction, voice only confirms.

**iPad (rascunho).**
- **Session → iPad:** the tool `place`s the photo of the object with the dimension lines drawn and **empty labelled boxes** (C3 ▢, C4 ▢). He writes in the boxes with the Pencil, sends back. The session transcribes, and the values appear on the cards page as **"read from sketch: 36.82 ?"**, all at once, with one "yes, all right" button. It's a batch channel: good for 4–8 numbers at the bench, after measuring.
- **iPad → session (his own sketch):** numbers he writes on a sketch are **intent** ("19 cm" between the axes, "42 cm" disc). They go into S1, tagged `intent · sketch 20:09`. They never fill a measurement card by themselves.
- **Never:** guess a size from the proportions of a sketch or photo ("the drum looks about 70 mm"). Never fill a card from a sketch number without the readback. Never take a number that's written next to a part but not inside a box: ask which card it is.
- A photo of the part on the iPad is also the best way to answer the **identity card** (circle the holes that go through).

---

## 8. Failure modes of the UX itself

| # | How it goes wrong | Guard |
|---|---|---|
| 1 | **Too many cards**: he wants it moving tonight and gets 25 questions | anchor rule (§3); max 5 cards per round, ranked by consequence; forgiving rows stay amber; "bench-ugly mode" (below) |
| 2 | **Right number, wrong feature** (the Oct 20 error) | identity card before size cards for every bought part's face; the highlighted photo shows *which* holes; the coupon is laid on the real part |
| 3 | **Right number, wrong unit** (cm vs mm: he thinks in cm for big things, 42 cm) | mm everywhere on cards; the range check catches ×10; intent numbers keep his unit and show the mm next to it |
| 4 | **Measured motor A, mounted motor B** (or a different revision, Lite vs non-Lite) | parts list names the unit; one anchor card for every extra unit of the same part |
| 5 | **The caliper is off** (not zeroed, low battery: the LCD drifts) | zero reminder at session start; C1 is a known reference (6701 OD 18.00) |
| 6 | **Measured right, printed wrong** (hole printed 0.15 small) | the ledger judges `printed-expected`, not designed; coupons build the printer table |
| 7 | **"Yes" without reading** (tired, 23:00) | yes screens are short; changed rows are highlighted and only they need a yes; the red rows can't be yessed at all |
| 8 | **A session skips the tool** and writes an STL straight from a script (what happened for two days) | STL header stamped with the ledger hash; the 3dprinter session refuses anything unstamped and says why; the protocol (§9) in every CAD session |
| 9 | **Stale fact**: a re-printed part, a different batch of bearings | facts carry the unit and date; a fact about a printed part is invalidated when that part is reprinted |
| 10 | **Voice mishears** (a digit, a card code) | readback on the page; range check; "não" undoes |
| 11 | **Handwriting misread** on the iPad sheet | batch confirm screen with every value "read from sketch"; out of range → ask |
| 12 | **The tool is slower than the prototype deserves** (Tonight's job: "ugly is fine") | **bench-ugly mode**: amber rows allowed, red rows still blocked, coupons replace cards where faster, the clearance windows widen by +0.2. Red never ships, in any mode |
| 13 | **A fit is right, a moving part still crashes** (v2 skirt into the plugs; screw head under the can) | the contact graph includes "must not touch" edges for every moving part; a swept test card (turn by hand) |
| 14 | **The photo or render lies** (the fit model had an extra top housing, 40 vs 30) | the drawing on a card is labelled with its source; total height is an anchor card on every bought part's first use |

---

## 9. The PROTOCOL (one page, for every Claude session designing a physical part)

**Facts**
1. Never emit a number for a bought part without a provenance tag: `measured · who · date`, `datasheet (source)`, `datasheet ✓anchored`, `estimated (photo)`, `assumed`, `intent · Edson`.
2. Never treat a maker's drawing as a fact. Anchor it with two measurements (one overall, one functional) before using it; if either misses by > 0.3 mm, every dimension from it that touches something becomes a card.
3. Never guess a size from a photo, a sketch's proportions or a render. "About" is `assumed`, and assumed press/slip/gap fits are red.
4. Keep intent (Edson's chosen numbers) and measurements (what objects are) in separate tags. They never fill each other's places.

**Asking**
5. Before asking for any measurement, show the object with every needed dimension drawn on it (S3). He sees the whole set before the first card.
6. Ask what a feature is for before asking how big it is. For every bought part: which holes hold it, which face is the reference, what turns.
7. One card, one number, one object, one highlighted dimension, the jaws named, an expected range, and why it matters. Never "measure the motor".
8. Ask interfaces only, bought parts first, biggest consequence first, at most 5 cards per round.
9. For holes under 8 mm, ask for the shank method. For hole patterns, ask over pins (or bits, or screws) and check the diagonal. For tapped holes, ask for the screw that fits, never the hole.
10. Read back every value given by voice or handwriting. Out-of-range readings are asked again, not corrected silently.
11. "I can't measure that": derive, transfer, coupon, or datasheet with a flag, in that order. The design absorbs any doubt you leave (slots, clearance), and the ledger says how much.

**Proving**
12. Keep a fit ledger row for every contact, including "must not touch" against anything that moves. Judge clearances on the printed-expected size, not the designed one.
13. No STL leaves the tool with an open red row. No exception, not in bench-ugly mode, not "just to try".
14. Print a ≤ 3-minute coupon before any part > 15 min that has an unproven press, slip or swept-gap row. Lay the coupon on the real part.
15. Every coupon result goes back as a fact: the row becomes PROVEN, and the size that worked updates the printer table for all projects.
16. Stamp every exported STL with the ledger hash. The 3dprinter session refuses an unstamped STL.

**Changing**
17. When a fact changes, re-open only the rows and parts that depend on it, and list what stays locked. Never silently regenerate a part that was already yessed.
18. When a printed part fails, the first question is "which row was wrong, and what was its source?" Write the answer into the ledger, not into a README footnote.
