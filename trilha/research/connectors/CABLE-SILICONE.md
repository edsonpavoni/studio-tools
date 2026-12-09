# One soft cable for the studio's leads

*Research for Edson, 2026-10-29. Scope: hook-up wire for leads under 2 A (CAN, I2C, UART, sensors, and power-adjacent up to 2 A) inside kinetic sculptures. Motor power (15–24 V, up to 3 A) is out of scope. Nothing here has been bought. Amazon prices are a snapshot taken 2026-10-29. Items marked **[unverified]** were not confirmed on a maker or seller page.*

## Recommendation

**One family: fine-strand silicone wire, 0.08 mm strands, in two gauges.**

| class | cable | why |
|---|---|---|
| **signal** (CAN, I2C, UART, sensors, logic 3.3–5 V) | **28 AWG silicone, 16 × 0.08 mm, OD 1.2 mm**: BNTECHGO 10-colour kit, Amazon **B01M5EY57C** | 0.08 mm strands, the finest sold at this gauge [S1]. Rated 600 V and −60 to 200 °C [S1]. 1.4 A chassis rating (PowerStream table) [S8]. Fits JST XH and PH by the JST sheets [S9][S10]. |
| **power-adjacent ≤ 2 A** (sensor or servo supply, 5–15 V) | **24 AWG silicone, 40 × 0.08 mm, OD 1.6 mm**: BNTECHGO 10-colour kit, Amazon **B01LY9OC10** | 3.5 A chassis rating [S8]. Fits **XH only**: it is 0.1 mm too thick for PH (table below). |
| **the 1.25 mm end** (GIM driver headers, PicoBlade) | **keep using the elechawk pre-crimped silicone leads you own** (Amazon B08RMQP6YP), spliced or soldered to the 28 AWG | No silicone 28 AWG on sale meets PicoBlade's 1.04 mm insulation limit. See uncertainty 1. |

**Three findings change the plan:**

1. **PicoBlade will not take ordinary silicone 28 AWG.**
   - The Molex sheet for the PicoBlade terminal (26–28 AWG) gives **1.04 mm maximum insulation diameter and 1.0 A per contact** [S11].
   - Every silicone 28 AWG found is **1.2 ± 0.1 mm** [S1][S3].
   - 30 AWG silicone is 0.8 mm OD [S2][S6], which fits the barrel, but its conductor is below the terminal's 26–28 AWG range.
   - The elechawk kit evidently uses a thinner-walled wire. Its gauge is "28 AWG" only by a buyer's review [S12], and its OD is not published.
   - **Action for Edson:** put calipers on one elechawk lead (OD) and count the strands under the USB microscope. That lead is both the feel you want and the only proven PicoBlade fit.
2. **24 AWG silicone does not fit PH.**
   - SPH-002T-P0.5S takes 0.8–1.5 mm insulation [S10]; silicone 24 AWG is 1.6 mm [S4][S5].
   - On PH, use 26 AWG silicone (30 × 0.08, OD 1.5 mm [S3][S7]). That is at the very top of the PH window and has a 2.2 A chassis rating [S8].
   - Alternatively, use the elechawk PH kit, pre-crimped with 24 AWG silicone (B08S32GJRF) [S13]. The seller crimped it, so its fit is the seller's word, not JST's **[unverified]**.
   - PH itself is rated 2 A at AWG 24 [S10], so 2 A on PH is at the limit either way. Put anything that really draws 2 A on XH (3 A at AWG 22 [S9]).
3. **Silicone is soft and limp, and also weak against cuts and abrasion.**
   - A maker of silicone high-voltage wire says its "softer nature" makes it "more susceptible to … abrasion" [S15]. McMaster sells braid-covered silicone for that reason [S16].
   - In a moving sculpture, route it away from sharp printed edges and moving parts, or sleeve it where it rubs. This is practice, not a maker rule.

**Colour key (a suggestion; Edson's call).** Every colour below is in both 10-colour kits.

| conductor | colour | source |
|---|---|---|
| supply (+3.3 / +5 / +V) | **red** | Qwiic [S17], DeviceNet [S18], FTDI [S19] all use red |
| GND | **black** | same three |
| CAN-H | **white** | DeviceNet [S18] |
| CAN-L | **green** (DeviceNet uses **blue** [S18]) | changed by suggestion: blue is SDA in Qwiic [S17]. Keeping both would put blue on two meanings, the PROBLEMS G3 trap (colours without a key). |
| I2C SDA / SCL | **blue / yellow** | Qwiic [S17] (SparkFun's own cables, also 28 AWG) |
| UART TX / RX (from the adapter's side) | **orange / yellow** | FTDI TTL-232R [S19]. Yellow then means RX on a UART lead and SCL on an I2C lead; the connector's colour key on the part says which. |
| sensor signal (NTC, hall, beam) | **purple** | studio pick, no standard |

**CAN pair:** no factory-twisted silicone pair was found in US stock (the one twisted-pair hit, Daburn 2610, does not confirm a silicone jacket [S14]). Twist the white and green 28 AWG wires by hand with a drill. This is common practice, not a sourced rule. At 150 mm lead lengths, twisting is tidiness more than necessity **[unverified]**.

**Crimping silicone:** no maker says whether a soft silicone jacket holds in an insulation barrel. JST says wires outside its listed types may be used "if they are checked for compatibility" [S20]. Do a **pull test per batch**: crimp three, tug them, and look at the insulation barrel under the microscope. Soldering is easy because silicone does not melt back. Tin the fine strands first [S21].

## Shopping list (two boards' worth)

Estimated need: about 12 leads per board × 150 mm × up to 4 conductors ≈ 7 m per board, about 15 m for two with waste **[estimate]**. Each kit below holds 3 m per colour, so one kit per gauge covers two boards.

| # | item | part | qty | US price | where | delivery |
|---|---|---|---|---|---|---|
| 1 | 28 AWG silicone, 10 colours × 10 ft | BNTECHGO **B01M5EY57C** | 1 | **$9.98** ($0.33/m) | Amazon | 1–2 days with Prime **[unverified on the page]** |
| 2 | 24 AWG silicone, 10 colours × 10 ft | BNTECHGO **B01LY9OC10** | 1 | **$12.48** ($0.41/m) | Amazon | same |
| 3 | *(optional, for PH leads)* 26 AWG silicone, 10 colours × 10 ft | BNTECHGO **B01M9800TG** | 1 | $12.48 | Amazon | same |
| 4 | *(optional, a tidy 4-wire run)* silicone ribbon 4 × 28 AWG, 1 m, black | Adafruit **3891** | 2 | $1.95 each | adafruit.com (in stock, "ships today") [S6] | Adafruit is in Manhattan; 1–2 days **[unverified]** |
| 5 | *(optional)* PH 2.0 pre-crimped silicone leads, 24 AWG, 16 cm | elechawk **B08S32GJRF** | 1 | $15.99 | Amazon | 1–2 days **[unverified]** |

**Core total: $22.46** (items 1 and 2). **Cheaper source:** no LCSC or AliExpress listing was confirmed as silicone. The LCSC hits do not state their jacket material. At $0.33/m the BNTECHGO kit is already within cents of AliExpress, so the cheaper channel is **not worth chasing [not found]**.

## Comparison (8 candidates)

Current is the PowerStream "chassis wiring" figure [S8]: open air, a rule of thumb, the same table for every gauge. The seller's own claim is shown where there is one.

| # | candidate | AWG | strands | OD mm | V / °C | current | colours | $/m | source |
|---|---|---|---|---|---|---|---|---|---|
| A | **BNTECHGO 28 AWG kit** B01M5EY57C | 28 | 16 × 0.08 | 1.2 | 600 / −60…200 | 1.4 A [S8] | 10 | 0.33 | [S1] |
| B | Fermerry 28 AWG kit B089CQ1C8L | 28 | 16 × 0.08 | 1.2 | 600 / 200 | 1.25 A (seller) | 6 | 0.58 | [S3] |
| C | Adafruit 26 AWG silicone 2513–2520 (25 ft) | 26 | not given | 1.5 (page says 1.4 and 1.5) | 600 / −60…200 | ~3.5 A (Adafruit); 2.2 A [S8] | 8 | 0.65 | [S7] |
| D | BNTECHGO 26 AWG kit B01M9800TG / Fermerry B089D3T1JD | 26 | 30 × 0.08 | 1.5 | 600 / −60…200 | 2.2 A [S8]; 3 A (Fermerry) | 10 / 6 | 0.41 / 0.36 | [S3][S1] |
| E | **BNTECHGO 24 AWG kit** B01LY9OC10 / Fermerry B089D13Y1N | 24 | 40 × 0.08 | 1.6 | 600 / −60…200 | 3.5 A [S8]; 4 A (Fermerry) | 10 / 6 | 0.41 / 0.40 | [S4][S5] |
| F | Adafruit 30 AWG silicone 3164–3169 (50 ft) / BNTECHGO 30 AWG B01M70EDCW | 30 | 11 × 0.08 (BNTECHGO) | 0.8 | 600 / −60…200 | ~0.8 A (Adafruit); 0.86 A [S8] | 6 / 10 | 0.32 / 0.34 | [S2][S1] |
| G | Adafruit silicone ribbon 3891 (4 × 28), 3889 (4 × 30), 3892 (4 × 26) | 28 / 30 / 26 | not given | 1.2 per wire (3891) | 600 / −60…200 | — | black only | 1.95 per 1 m of 4 | [S6] |
| H | *Baseline to avoid:* Pololu stranded (UL1007 PVC) 28 AWG | 28 | **7 × 0.127** | 1.2 | 300 / 80 (UL1007, per reseller) | — | several | — | [S22] |

Pre-crimped silicone kits (not counted in the eight): elechawk 1.25 mm (B08RMQP6YP, $17.99, 180 leads, "ultra soft silicone" [S12]); elechawk PH 2.0 (B08S32GJRF, $15.99, 90 leads, 24 AWG silicone [S13]); elechawk XH 2.54 (22 AWG silicone per resellers [S23] **[unverified]**).

### Fit against the terminals (from the JST and Molex sheets)

| wire (OD) | XH SXH-001T-P0.6: AWG 28–22, OD 0.9–1.9 [S9] | PH SPH-002T-P0.5S: AWG 30–24, OD 0.8–1.5 [S10] | PicoBlade 50079: AWG 26–28, OD ≤ 1.04 [S11] |
|---|---|---|---|
| 30 AWG silicone (0.8) | ✗ gauge below 28; use SXH-002T-P0.6 (AWG 30–26, OD 0.9–1.3): ✗ OD 0.8 < 0.9 | ✓ | ✗ gauge below 26–28 |
| **28 AWG silicone (1.2)** | ✓ | ✓ | **✗ OD 1.2 > 1.04** |
| 26 AWG silicone (1.5) | ✓ (also SXH-001T-P0.6N 26–22, 1.3–1.9) | ✓ at the very edge | ✗ OD |
| **24 AWG silicone (1.6)** | ✓ | **✗ OD 1.6 > 1.5** | ✗ |

Ratings: XH 3 A at AWG 22, 250 V, −25…85 °C [S9]. PH 2 A at AWG 24, 100 V, −40…105 °C [S10]. PicoBlade 1.0 A per contact [S11]. The connector, not the silicone (200 °C), sets the temperature ceiling.

### Stiffness and memory (what reviewers say)

- **Limp:** a reviewer of 24 AWG silicone found it "exceedingly limp and flexy, due to many teensy conductors; not at all like PVC hookup wire" [S21]. On the Fermerry 24 AWG listing, Amazon's review summary quotes a buyer on "very pliable silicone sheathing with no memory" [S5]. On the BNTECHGO 24 AWG listing it quotes "limp, controllable wiring" [S4].
- **Not automatic:** on EEVblog, posters say that both silicone and PVC "can be equally soft, or stiff". Conductor stranding ("huge number of ultra fine strands") matters as much as the jacket. One thin silicone lead had "so much memory as to be useless" [S24]. On PedalPCB, a poster blames rebound on non-bonded stranding more than on the jacket [S25].
  - So the strand spec is the guard: **0.08 mm strands**, against 0.127 mm in the PVC baseline H [S22].
- **Flex life:** none of these hobby wires publishes a flex-cycle figure **[unverified]**. Finer strands for longer flex life is the general engineering claim [S24], not a tested number for these products.

## Main uncertainties

1. **The PicoBlade end.** No catalogue silicone 28 AWG meets the 1.04 mm limit. Measure the elechawk lead (OD and strands) before deciding to crimp 1.25 mm yourself. Until then, use the pre-crimped leads.
2. **Crimp grip on soft silicone** is untested. Pull-test per batch [S20].
3. **The feel match** rests on sellers' text and reviews. Order kit A and hold it against the elechawk lead before standardising.

## Sources

- [S1] BNTECHGO 28 AWG 10-colour kit, Amazon B01M5EY57C, $9.98, 16 × 0.08, OD 1.2, 600 V, −60…200 °C: https://www.amazon.com/dp/B01M5EY57C. Same maker's 26 AWG B01M9800TG (30 × 0.08, OD 1.5, $12.48): https://www.amazon.com/dp/B01M9800TG and 30 AWG B01M70EDCW (11 × 0.08, OD 0.8, $10.48): https://www.amazon.com/dp/B01M70EDCW. 2-colour 28 AWG B01M8LXFP6 ($6.48): https://www.amazon.com/dp/B01M8LXFP6
- [S2] Adafruit 3164, silicone 30 AWG 50 ft, $4.95, OD 0.8, 331 Ω/km, ~0.8 A: https://www.adafruit.com/product/3164
- [S3] Fermerry 28 AWG 6 × 10 ft, B089CQ1C8L, $10.69, 16 × 0.08, OD 1.2, 1.25 A: https://www.amazon.com/dp/B089CQ1C8L. Fermerry 26 AWG 6 × 25 ft, B089D3T1JD, $16.49, 30 × 0.08, OD 1.5, 3 A: https://www.amazon.com/dp/B089D3T1JD
- [S4] BNTECHGO 24 AWG 10-colour kit, B01LY9OC10, $12.48, 40 × 0.08, OD 1.6, 600 V, −60…200 °C; review summary "limp, controllable wiring": https://www.amazon.com/dp/B01LY9OC10
- [S5] Fermerry 24 AWG 6 × 25 ft, B089D13Y1N, $18.49, 40 × 0.08, OD 1.6, 4 A; review summary "very pliable silicone sheathing with no memory": https://www.amazon.com/dp/B089D13Y1N
- [S6] Adafruit 3891, silicone ribbon 4 × 28 AWG, 1 m, black, $1.95, OD 1.2, 220 Ω/km, "extremely supple": https://www.adafruit.com/product/3891. 3892 (4 × 26): https://www.adafruit.com/product/3892. 3890 (10 × 28, $3.95): https://www.adafruit.com/product/3890
- [S7] Adafruit 2517, silicone 26 AWG 25 ft, $4.95, OD 1.5, 123 Ω/km, ~3.5 A: https://www.adafruit.com/product/2517. 2 m version 1877, $0.95: https://www.adafruit.com/product/1877
- [S8] PowerStream wire gauge table (from the *Handbook of Electronic Tables and Formulas*; "chassis wiring" column, a rule of thumb): 30 AWG 0.86 A, 28 AWG 1.4 A, 26 AWG 2.2 A, 24 AWG 3.5 A: https://www.powerstream.com/Wire_Size.htm
- [S9] JST XH catalogue (eXH.pdf): SXH-001T-P0.6 AWG 28–22, OD 0.9–1.9; SXH-002T-P0.6 AWG 30–26, OD 0.9–1.3; SXH-001T-P0.6N AWG 26–22, OD 1.3–1.9; 3 A (AWG 22), 250 V, −25…85 °C: https://www.jst-mfg.com/product/pdf/eng/eXH.pdf
- [S10] JST PH catalogue (ePH.pdf): SPH-002T-P0.5S AWG 30–24, OD 0.8–1.5; 2 A (AWG 24), 100 V, −40…105 °C: https://www.jst-mfg.com/product/pdf/eng/ePH.pdf
- [S11] Molex PicoBlade crimp terminal TDS (50079-8100, same 50079 series as 50079-8000): AWG 26, 28; insulation 1.04 mm max; 1.0 A per contact: https://media.distrelec.com/Web/Downloads/_t/ds/50079-8100_eng_tds.pdf. 50079-8000 range 26–28 AWG: https://uk.rs-online.com/web/p/crimp-contacts/6706423
- [S12] elechawk-type 1.25 mm pre-crimped kit, B08RMQP6YP, $17.99, 180 leads, "ultra soft silicone wire"; gauge 28 AWG only per a buyer's review: https://www.amazon.com/dp/B08RMQP6YP and https://www.desertcart.com.cy/products/382820348-1-25mm-male-and-female-connectors-socket-and-plug-pre.md
- [S13] elechawk PH 2.0 pre-crimped kit, B08S32GJRF, $15.99, "24AWG soft silicone wire", 16 cm: https://www.amazon.com/dp/B08S32GJRF
- [S14] Daburn 2610 twisted pair (jacket material not confirmed as silicone): https://americancableassemblies.com/daburn-2610-ultra-flexible-daflex-silicone-shielded-signal-cable
- [S15] Teledyne Reynolds, silicone rubber HV wire (softer insulation, more susceptible to abrasion): https://www.teledynedefenseelectronics.com/reynolds/prod/High%20Voltage%20Wire/Pages/Silicone%20Rubber%20High%20Voltage%20Wire.aspx
- [S16] McMaster-Carr, braided silicone wire (outer layer protects if cut or struck): https://www.mcmaster.com/products/srml-wire
- [S17] SparkFun Flexible Qwiic cable (black GND, red 3.3 V, blue SDA, yellow SCL; 28 AWG): https://www.sparkfun.com/products/17912
- [S18] DeviceNet thin cable (red +24 V, black 0 V, white CAN_H, blue CAN_L): https://www.mouser.com/datasheet/2/46/DN0935253301-1314787.pdf
- [S19] FTDI TTL-232R datasheet (black GND, brown CTS, red VCC, orange TXD, yellow RXD, green RTS): https://www.digikey.be/en/resources/datasheets/ftdi/ttl-232r
- [S20] JST handling and crimp notes (insulation barrel neither too tight nor too loose; other wires "if they are checked for compatibility"): https://www.jst.co.uk/downloads/series/J-SP%20SS1_2.pdf
- [S21] softsolder.com, "Silicone insulated wire" (24 AWG "exceedingly limp"): https://softsolder.com/2018/05/22/silicone-insulated-wire/
- [S22] Pololu wire table (28 AWG 7 × 0.127 mm, OD 1.2): https://www.pololu.com/category/139/wires. UL1007, 80 °C, 300 V per Core Electronics' listing: https://core-electronics.com.au/catalog/product/view/sku/POLOLU-2610
- [S23] elechawk XH 2.54 kit listings (22 AWG silicone): https://www.desertcart.lk/products/467714385-2-54mm-xh-connector-socket-kit-with-pre-crimped-cable
- [S24] EEVblog, "Best flexible hook-up wire options": https://eevblog.com/forum/projects/best-flexible-hook-up-wire-options and "Silicone vs PVC measuring leads": https://www.eevblog.com/forum/chat/silicone-vs-pvc-measuring-leads/msg5487448/
- [S25] PedalPCB forum, "Silicone vs. PVC stranded wire": https://forum.pedalpcb.com/threads/silicone-vs-pvc-stranded-wire.22015/post-278522
