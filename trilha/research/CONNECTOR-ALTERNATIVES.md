# Beyond the black pin header: connector alternatives for the laser board

*2026-10-22. Web research only, nothing bought or tested. Asked by Edson: "alternatives to the standard
male and female pins… more elegant, maybe shorter, or different."*

**The process these parts are judged against** (PLAN-SMD.md, THT-SAME-SIDE.md): single-sided Qimoo FR4,
copper isolated by the B6 fiber laser, no plating, no mask, hot-plate reflow with the bare face on the
metal, and through-hole soldered by iron after reflow. The **0.171 mm floor** applies to the drawn gap.
Copper grows about 0.05 mm per side when cut, so the finished gap ≈ drawn − 0.1 mm. **Pads lift when pulled.**

**Today's baseline:** 2.54 mm square-pin header in a female strip, about 8.5 mm stacked, black PA, easy to seat one pin off.

**How to read the "fits?" column**
- **gap** is my arithmetic from typical pad widths **[I]**, to be checked on the datasheet land pattern.
- **push** means the mating force *presses* the pad into the FR4. That is the safe direction on this board.
- **peel** means a cable pull or unmating force *lifts* the pad. It needs the laser tie-down slot or an anchor (THT-SAME-SIDE §2.1).
- **OUT** means below the floor or needs plated holes.

**Tags:** **[D]** = from a datasheet or distributor · **[A]** = anecdote · **[I]** = my inference · **[U]** = unverified. Image links
marked ✓ returned HTTP 200 as an image on 2026-10-22. "photo on page" means the product page carries the picture.

---

## 1. The XIAO on the board (castellated module)

| name | maker / family | pitch | stacked height | SMD/THT | removable / pull | looks | fits our process? | price | LCSC / DK | link | image |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Soldered flat** (castellations to pads) | Seeed XIAO itself | 2.54 | **≈ module only (+0.1)** | SMD | not removable without hot air (380 °C, 20–30 s) [A, element14] | invisible: the module *is* the board | yes. Seeed calls the XIAO "SMD with standardized stamp holes" [D]. Already the PLAN | free | — | [Aisler forum](https://community.aisler.net/t/xiao-on-assembled-board/5368) | [XIAO underside, castellations ✓](https://media-cdn.seeedstudio.com/media/catalog/product/cache/48035b5512857d0ab907b31a092da78f/3/-/3-113991054-seeed-studio-xiao-esp32c3-back_1.jpg) |
| **Low-profile machined socket strip** + thin round pins on the XIAO | Mill-Max 315-43-1xx-41-003000 (+ 335 header or 3320 pins) | 2.54 | **2.11–2.41** above board [D: press release 2.11 vs datasheet 2.41 body]; **3.94** board-to-board with the 335 header [D, eeNews] | THT (Ø0.97 hole) | yes, gold multi-finger clips | **gold turret dots in a black bar: jewel-like** | gap fine (~0.6) [I]. Pull is on the socket's THT joint (push side when the body is on the bare face). **The 315 takes only round leads of 0.38–0.56 mm**, so it won't take square header pins [D, Mill-Max/splitkb]. Solder 3320 pins or a 335 header to the castellations | low–mid (€3.71 / 2×12 at splitkb) | DK, Mouser; LCSC not seen | [Mill-Max 315](https://www.mill-max.com/products/interconnect/machined-pin-socket/315/41-003000/315-43-112-41-003000) · [splitkb kit](https://splitkb.com/products/mill-max-low-profile-sockets) | [socket ✓](https://www.mill-max.com/sites/default/files/external/products/fullsize/soc/46D.gif) · [in use ✓](https://splitkb.com/cdn/shop/products/Glamour_Shot-00291_1050x700.jpg?v=1603917923) |
| **XIAO pressed onto SMD pogo pins** (printed clamp holds it) | Mill-Max 0965-0-15-20-80-14-11-0 | any ≥ 1.27 | **2.24** working height (1.93–2.54) [D, Mill-Max PR625] | SMD, reflows on the plate | yes. 1 M cycles, 2 A, 60–70 g/pin [D] | tiny gold domes | **push**, the ideal direction. 1.83 mm round pad → ~0.6 gap at 2.54 [I]. Needs a clamp, lid or magnets to hold the module down | mid (~$1–2/pin [U]) | DK yes | [Mill-Max ultra-low spring pins](https://www.mill-max.com/new_products/detail/96) | [✓](https://www.mill-max.com/sites/default/files/external/new-products/fullsize/2020-04/pr625new.jpg) |
| Printed solderless XIAO socket + pogos | Seeed forum design | XIAO | ~[U] | printed + pogo | friction | printed cradle | push. Printable on the P2S | ~free | — | [Seeed forum](https://forum.seeedstudio.com/t/xiao-socket-adapter-revision-ii/266872) | photo on page [U] |
| Zero-profile press-fit receptacle | Mill-Max PR690 family (e.g. 5650-…) | any | **0: flush**. Module pins go into the board itself | press-fit | yes | invisible | **OUT for now**. Needs a plated 1.70 mm hole for the gas-tight fit. Unplated would need solder or glue: coupon [I] | mid | DK | [Mouser](https://www.mouser.in/new/mill-max/mill-max-zero-profile-receptacles/) | photo on page [U] |
| SMD female header (generic) | LCSC BOOMELE C84005 | 2.54 | 7.1–8.5 [D] | SMD | yes | today's black bar | **peel** on unplug. No gain in height | very low | LCSC | [JLC C84005](https://jlcpcb.com/partdetail/85173-2_54_2_7P/C84005) | photo on page |

## 2. A 4–6-pin cable to a sensor or motor (today: Grove / JST / Dupont)

The JST connectors are all SMD. Every SMD cable connector is **peel**: give it the tie-down slot and make its anchor tabs the biggest copper on the part.

| name | maker / family | pitch | height above board | SMD/THT | latch / pull | looks | fits our process? | price | LCSC / DK | link | image |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **JST SUR side-entry** | JST SM0xB-SURS-TF | 0.8 | **1.75** [D, RS] | SMD | friction | smallest white sliver | gap ≈0.25 [I]: **marginal, coupon first**. Peel | ~$0.30 | Farnell 9491961; LCSC [U] | [RS](https://uk.rs-online.com/web/p/pcb-headers/1774457) | photo on page |
| **FFC/FPC 1.0 mm flip-lock** | Hirose FH12 (1 mm) | 1.0 | **2.0** (+0.4 with the strong lever) [D] | SMD | flip-lock | flat ribbon; can be beautiful (gold-on-amber) | gap ≈0.3 [I], fits. Peel is low because the flat cable flexes before it pulls. Tie the cable | ~$0.5–1 | DK | [DK highlight](https://www.digikey.com/en/product-highlight/h/hirose/fh12-series) | photo on page |
| FFC 0.5 mm | Hirose FH12A-…-0.5SH | 0.5 | 2.0 | SMD | flip-lock | — | **OUT**: gap ≈0.1 finished | ~$0.5 | DK | [Future](https://futureelectronics.com/fr/p/interconnect--ffc-fpc--ffc-fpc-connectors/fh12a-50s-0-5sh-55-hirose-electric-2191235) | — |
| **JST SH side-entry** (= Qwiic / STEMMA QT for 4-pin) | JST SM0xB-SRSS-TB | 1.0 | **2.9** [D] | SMD | friction ramp, 2 anchor tabs | small, clean, off-white | gap ≈0.3 [I], fits. Peel | ~$0.15–0.40 | **LCSC C160404**, DK | [LCSC](https://www.lcsc.com/product-detail/Wire-To-Board-Wire-To-Wire-Connector_JST-SM04B-SRSS-TB-LF-SN_C160404.html) · [Qwiic](https://www.sparkfun.com/products/15109) | [✓](https://assets.lcsc.com/images/lcsc/900x900/20180914_JST-SM04B-SRSS-TB-LF-SN_C160404_front.jpg) |
| JST SH top-entry | JST BM0xB-SRSS-TB | 1.0 | 4.25 [D, JLC; mapping U] | SMD | same | same | same | ~$0.20 | LCSC C160390 | [JLC](https://jlcpcb.com/partdetail/C160390) | photo on page |
| Molex PicoBlade right-angle | Molex 53261 | 1.25 | **3.40** mated [D] | SMD | friction lock. Tabs "relieve strain on the solder tails" [D, RS] | beige, ordinary | gap ≈0.35 [I], fits. Peel | ~$0.30 | DK, LCSC | [Molex](https://www.molex.com/en-us/products/part-detail/532610471) | photo on page |
| JST GH (latching) | JST SM0xB-GHS-TB | 1.25 | 4.25 [D] | SMD | **positive latch** | small, white | gap ≈0.55 [I], fits. Peel | ~$0.38 | LCSC C189895 (one blog says obsolete [A]) | [JLC](https://jlcpcb.com/partdetail/C189895) | photo on page |
| Hirose DF13 | DF13-xP-1.25H | 1.25 | 5.8 SMT straight / 5.3 THT [D]; right-angle [U] | SMD/THT | positive lock | ordinary | fits | ~$0.40 | RS, DK | [RS](https://uk.rs-online.com/web/p/pcb-headers/7793591) | photo on page |
| JST ZH | SM0xB-ZESS-TB | 1.5 | 5.8 [D] | SMD | friction + tabs | ordinary | fits. Peel | ~$0.30 | DK 1887003 | [DK](https://www.digikey.com/en/products/detail/jst-sales-america-inc/SM04B-ZESS-TB/1887003) | photo on page |
| JST PH side-entry SMD | S0xB-PH-SM4-TB | 2.0 | ≈5.5 [D, U vs drawing] | SMD | friction + big tabs | ordinary | gap 1.0, easy. Peel | ~$0.15 | LCSC C295747 | [JLC](https://jlcpcb.com/partdetail/C295747) | photo on page |
| Harwin Gecko G125 | Harwin | 1.25 dual | mated [U] | SMD/THT | latches or **stainless jackscrews**, hold-down tabs | **machined, aerospace**, the most "made" | fits. Hold-downs help with pull | high | DK, Mouser, RS | [Harwin](https://www.harwin.com/videos/gecko-with-latches/) | photo on page |
| **Solder-cup header** (wires straight into gold cups, no crimp) | Mill-Max 380 (1 row) / 480 (2 rows) | 2.54 | **4.7**; 7.11 mated into the 315/415 socket [D, Mill-Max PR683] | THT | yes, via the 315 socket | **gold cups, very handmade-electronics** | gap fine. Through-hole on the bare face (push). Tie the cable | mid | Mouser | [Mouser](https://www.mouser.com/new/mill-max/mill-max-380-480-headers/) | [PR683 PDF](https://www.mill-max.com/sites/default/files/external/assets/2017-12/PR683%20-%20Low%20Profile%20Solder%20Cup%20Headers_MS.pdf) |
| **Magnetic pogo connector** | Adafruit DIY Magnetic Connector 5358 (4-pin RA), 5359 (5), 5360 (3) | 2.54 RA / 2.2 straight | [U] | THT tails | **snaps by magnet**, self-aligns, reversed halves repel [D]. Low retention | black + gold, MagSafe | push on the contacts. The magnet pull is small, so add a glue fillet | $6.50 (5358) | Adafruit | [Adafruit 5358](https://www.adafruit.com/product/5358) | [✓](https://cdn-shop.adafruit.com/970x728/5358-05.jpg) |
| Wire straight to pad + laser tie-down slot | — | any | wire Ø | — | permanent; the tie takes the pull | honest, invisible | yes: THT-SAME-SIDE §2.1 | free | — | THT-SAME-SIDE.md §2.1 | — |

## 3. 2-pin power

| name | maker / family | pitch | height | SMD/THT | removable / pull | looks | fits our process? | price | LCSC / DK | link | image |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **WAGO 2060 SMD push-in** | WAGO 2060-45x/998-404 (white), -47x (black) | 4.0 | **4.5** [D] | SMD, reflowable | push the wire in, button to release; 24–18 AWG | low white/black block, very tidy | big pads, fits. The spring force sits on the joint, so tie the wire [I] | ~$0.5–1 | Farnell, DK (some colours NLM) | [Bürklin](https://www.buerklin.com/en/p/09H3134) | [✓](https://www.cutter.com.au/wp-content/uploads/2020/05/2060.jpg) |
| **SMT threaded spacer as terminal** (ring lug under a screw) | Würth WA-SMSI (M2.5/M3), Keystone SMT standoffs | Ø ~5 | 1.6–10 | SMD, reflow (150 µm paste) [D] | screw. Torque loads the joint in **shear**, not peel | machined, industrial (tin-plated steel, **not brass**) | yes: big pad, hot plate. 0.5 Nm max [D] | $ | Farnell, DK, Mouser | [WA-SMSI drawing](https://cdn.sparkfun.com/assets/5/f/d/7/8/WA-SMSI_SMT_Steel_Spacer_with_internal_Thread_M2.5.pdf) | drawing |
| **Brass turret terminal** | Keystone 1502-x | Ø2.36 head / 3.18 flange, 2.39 hole | 5.56 (1502-3) [D] | THT, swaged | permanent post; wire wrapped and soldered; very strong | **vintage radio, bright brass** | yes. The swaged flange clamps the pad (the rivet trick). Pad ≥ 4 mm, wide spacing only | $ | DK 1502-3 | [DK](https://www.digikey.com/en/products/detail/keystone-electronics/1502-3/318224) | photo on page |
| Keystone brass screw terminal | Keystone 8191 / 7693 | 5.0 | 11.2 [D] | THT press-in + solder | screw, 15 A | **exposed brass + screw, real** | yes. Tall. 8191 being discontinued [D, RS] | ~$0.50 | LCSC C238175, DK 151565 | [DK](https://www.digikey.com/en/products/detail/keystone-electronics/8191/151565) | photo on page |
| Würth WR-TBL SMT screw (horizontal) | Würth 6917097x | 5.0 | [U] | SMD | screw | green/grey block | fits; a vertical screw puts torque into shear | $ | RS 1622155 | [RS](https://uk.rs-online.com/web/p/pcb-terminal-blocks/1622155p) | photo on page |
| XT30 right-angle | Amass XT30PW-M/F | 2-pin | low, parallel to board [U height] | THT | friction, 15 A | yellow, RC hobby | fits. Push side if the body is on the bare face | ~$0.50 | LCSC C2913282 | [Core](https://core-electronics.com.au/right-angle-pcb-mount-xt30-connector-mh-fc-2-pack.html) | photo on page |
| JST PH 2-pin SMD | S2B-PH-SM4-TB | 2.0 | ≈5.5 | SMD | friction | ordinary | peel: tie it | ~$0.15 | LCSC C295747 | (row 2) | — |
| 2 mm banana socket | Hirschmann MBU 2 | Ø2 | [U] | THT | straight pull, 6 A | **brass + coloured sleeve, lab instrument** | one big pad. Plug force lands on the joint unless panel-held | $ | RS 190-2728 | [RS](https://uk.rs-online.com/web/p/banana-connectors/1902728) | photo on page |
| Binding post | Keystone 1286 / Pomona | Ø4 | ~20 | THT | screw clamp | **knurled brass, hi-fi** | panel-mount it and wire to pads; don't load the PCB | $$ | DK, RS | [IBS](https://ibselectronics.in/part/keystone/1286) | photo on page |
| Sewable brass snaps | Adafruit 1126 (tin-plated brass, 5 mm) | Ø5 | ~2–3 [U] | solder one half to a pad | snaps on and off | **brass button, garment-made** | **peel** on unsnap: rivet the pad (THT-SAME-SIDE rivet) | $3.95 / 24 | Adafruit | [Adafruit 1126](https://www.adafruit.com/product/1126) | [✓](https://cdn-shop.adafruit.com/970x728/1126-02.jpg) |

## 4. Board-to-board: stacking or edge joining

| name | maker / family | pitch | stacked height | SMD/THT | removable / pull | looks | fits our process? | price | LCSC / DK | link | image |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Mill-Max 315 socket + 335 header** | Mill-Max | 2.54 | **3.94** [D] (vs ~8.5 today) | THT | yes | gold turret dots | gap fine; THT (push). The header has round pins | low–mid | DK, Mouser | [eeNews](https://www.eenewseurope.com/en/low-profile-sockets-are-only-2-11-mm-above-the-board/) | [✓](https://www.mill-max.com/sites/default/files/external/products/thumbnail/soc/335_00_160000.gif) |
| **Pogo pins onto pads** (one board presses on the other's copper) | Mill-Max 0965 (SMD) / 0921, 0926 (THT) | any | **2.24** (0965); family "as low as 1.75" [D] | SMD/THT | 1 M cycles; the screws or standoffs hold the stack | gold domes | **push**: the best match for lifting pads. The other board needs only bare pads. THT 0921 needs a ≥1.78 hole, so ≥ 3 mm pitch or staggered [I] | mid | DK | [Mill-Max](https://www.mill-max.com/new_products/detail/96) | [✓](https://www.mill-max.com/sites/default/files/external/new-products/fullsize/2020-04/pr625new.jpg) |
| **Card edge: the board's own copper fingers are the plug** | socket: Sullins EBC/ECC (2.54 / 3.96, 1.57 mm card) | 2.54 / 3.96 | plug 0 parts; socket ~8–10 [U] | socket THT | yes, but bare copper wears; FR4 abrades the socket [D, DK blog] | **the board itself, honest** | plug: fingers ≥ 1 mm wide, gaps ≫ 0.171; tin them and chamfer the edge. The socket pushes on the pads | socket $$ | DK (e.g. EBC50MMRN) | [DK](https://www.digikey.com/en/products/detail/sullins-connector-solutions/EBC50MMRN/1922829) · [DK blog](https://www.digikey.com/en/blog/have-you-thought-about-connector-mating-cycles-lately) | photo on page |
| **Bottom-entry SMD socket** (pins come up through a laser hole) | Würth WR-PHD 1.27 bottom entry; Harwin M20 SMT (top or bottom) | 1.27 / 2.54 | **2.2** body (Würth) [D] | SMD | yes | nearly hidden | gap ≈0.4 [I]. A hole works unplated [I]. Unmating pulls the pins away from the socket's copper face (peel), so anchor it | mid | DK, RS | [RS 2339753P](https://uk.rs-online.com/web/p/pcb-sockets/2339753P) · [M20](https://kr.rs-online.com/p/pcb-sockets/6816876) | photo on page |
| Samtec CLP socket + FTSH header | Samtec | 1.27 | socket 2.21 [D]; mated ~3.5 [U] | SMD | yes | small black | gap ≈0.4 [I]. Peel | mid | DK | [RS](https://sg.rs-online.com/web/p/pcb-sockets/7668751) | photo on page |
| Harwin Archer M50 | Harwin | 1.27 | socket 2.2–8.5 [D] | SMD/THT | yes | small black | gap ≈0.4 [I] | mid | **LCSC C6293294**, DK | [Mouser](https://www.mouser.ph/new/harwin/harwin-archer-m50-connectors) | photo on page |
| Samtec TFM/SFM | Samtec | 1.27 | shrouded; 6.35 is a test case, not the minimum [D] | SMD/THT | yes, blind-mating | engineered | fits | mid–high | DK | [datasheet](https://www.farnell.com/datasheets/1696549.pdf) | — |
| Würth WR-PHD 1.27 / 2.00 SMD female | Würth 62300821021 etc. | 1.27 / 2.0 | 4.3 (1.27) [D] | SMD | yes | black | fits. Peel | low–mid | DK | [Ozdisan](https://www.ozdisan.com/en/p/female-headers-294/wurth-62300821021-641711) | — |
| Preci-Dip 853 machined | Preci-Dip | 1.27 | [U] | SMD/THT | yes | gold | fits | mid | RS (often out) | [RS](https://uk.rs-online.com/web/p/pcb-sockets/7023117p/) | — |
| Hirose DF40 / DF12, Samtec LTH | Hirose, Samtec | 0.4 / 0.5 / 0.55 | DF40 1.5–4.0; LTH 2.31 [D] | SMD | yes | tiny | **OUT**: finished gap ≈0.07–0.1, below the floor. Only with solder mask or a fab board | mid | DK | [DF40 PDF](https://cdn-shop.adafruit.com/product-files/2227/ed_DF40_20140305-337786.pdf) | — |

## 5. Programming / debug (used once)

| name | maker / family | pitch | height on our board | SMD/THT | removable | looks | fits our process? | price | LCSC / DK | link | image |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Tag-Connect TC2030-NL** (6 pads + 3 holes) | Tag-Connect | 1.27 grid, Ø0.79 pads [U, flux.ai] | **0: just six copper dots** | pads + 3 NPTH holes | the cable is held there by hand or clip; 100 k cycles | **invisible** | **perfect**: exactly what the laser makes (pads + unplated holes), push | cable ~$34 once | DK, Mouser | [Tag-Connect](https://www.tag-connect.com/product/tc2030-idc-nl) | [✓](https://tag-connect.com/wp-content/uploads/2018/03/TC2030-idc-nl-debug-cable.jpg) · [✓ in use](https://hackaday.com/wp-content/uploads/2021/08/pogo-tag-connect.jpg) |
| TC2050 (10-pin) | Tag-Connect | — | 0 | pads + holes | same | invisible | perfect | cable $$ | DK | [Tag-Connect](https://www.tag-connect.com/product/tc2050-idc-tag-connect-2050-idc) | photo on page |
| Pogo clamp ("clothespin") | generic | 2.54 / 2.0 / 1.27 | 0 | nothing on the board | temporary | a tool, not seen | perfect on bare pads at the board edge | < $10 | AliExpress | [Hackaday "Who needs pin headers?"](https://hackaday.com/2021/08/12/who-needs-pin-headers/) | photo on page |
| Offset-hole friction header (no solder) | SparkFun "Uncle Pete" trick | 2.54 | 0 when unplugged | staggered holes | header pushed in for the session | — | yes: holes cut by the laser. Contact is pressure only [D] | free | — | [hackaday.io 165032](https://hackaday.io/project/165032) | photo on page |
| SMT test-point loop | Keystone 5015 / 5017 | 2.67 × 1.02 | 1.52 [D] | SMD | clip a probe on | tiny silver staple | fine for probing. A soldered wire that gets pulled peels it | ¢ | DK | [Octopart](https://octopart.com/part/keystone/5015) | — |
| Press-fit header | Adafruit 5938 / SparkFun 10527 | 2.54 | std | press-in | permanent | ordinary | **OUT**: needs plated, tightly sized holes | $ | Adafruit | [Adafruit 5938](https://www.adafruit.com/product/5938) | [✓](https://cdn-shop.adafruit.com/970x728/5938-00.jpg) |

**Also seen, not tabled:** Harwin EZ-BoardWare SMT spring fingers (free height 1.7–7.25 mm,
reflowable, push) work as battery-style contacts [D, harwin.com]. Vector T49 press-in terminals go into
**unplated** holes with no solder [D, Vector T68 PDF]. Hackaday's round-up warns that none of the
headerless tricks makes a removable "hat" [D, hackaday.com/tag/pin-headers]. Wire-wrap posts (Vector T49 takes 0.025" square posts) and conductive thread were searched only in passing: treat both as [U]. Rows marked "photo on page" gave no verifiable direct image link (Digi-Key returns a blank placeholder to scripted requests), so open the product link to see the part.

---

## Edson's shortlist

1. **XIAO soldered flat.** Zero height and zero parts. It is already the PLAN. For the boards where it must come out, use #2.
2. **Mill-Max 315 low-profile socket + thin round pins** (XIAO and board stacks). 2.11–2.41 mm above the board and 3.94 mm stacked, against 8.5 today. The gold turret dots read as jewellery. *Catch: square header pins don't fit, so solder 3320 pins or a 335 header to the module.*
3. **Mill-Max 0965 SMD pogo pins pressing onto bare pads** (board-to-board, removable XIAO, sensor pods). 2.24 mm, reflowed on the plate. Every mating force *pushes* the pad down, the one direction a laser pad survives. The other board needs nothing but copper.
4. **Tag-Connect TC2030-NL** for programming. Six copper dots and three laser holes, nothing on the board, ever. The cleanest possible "header used once".
5. **JST SH 1.0 side-entry (Qwiic-compatible)** for 4–6-pin cables. 2.9 mm tall, friction-lock (JST GH if a real latch is needed), LCSC C160404, and plugs straight into the Qwiic/STEMMA sensor world. With a laser tie-down slot it stops being a peel risk. JST SUR at 1.75 mm is lower still, after a gap coupon.
6. **FFC 1.0 mm (Hirose FH12)** where a cable can be flat. 2.0 mm tall, and the ribbon itself can be a visible, graphic element. 0.5 mm FFC is out.
7. **Card-edge fingers cut by the laser** for board-to-board joins that are rarely unplugged. The board is its own plug at zero cost. Tin the fingers. The socket pushes on the pads.
8. **WAGO 2060 SMD push-in** for 2-pin power (4.5 mm, reflowable, no screw). The brass-look alternative is a **Keystone 1502 brass turret**, whose swaged flange also clamps the pad.

## Three crazy but beautiful ideas

1. **The radio chassis.** The power rail comes in on brass turrets or SMT threaded spacers, with ring lugs under knurled brass nuts. The mounting hardware *is* the connector, like a 1930s receiver. Sources: [Keystone 1502-3](https://www.digikey.com/en/products/detail/keystone-electronics/1502-3/318224), [Würth WA-SMSI](https://cdn.sparkfun.com/assets/5/f/d/7/8/WA-SMSI_SMT_Steel_Spacer_with_internal_Thread_M2.5.pdf).
2. **The snap-on board.** Brass garment snaps on riveted pads. Modules snap onto the sculpture like buttons onto cloth, and each snap is also a switch. Source: [Adafruit 1126](https://www.adafruit.com/product/1126) ([image ✓](https://cdn-shop.adafruit.com/970x728/1126-02.jpg)).
3. **The magnetic heart.** A board drops into its niche onto 0965 pogo pads, pulled down by hidden magnets set into the sculpture: a hand-made MagSafe with no visible connector at all. Sources: [Adafruit 5358](https://www.adafruit.com/product/5358) ([image ✓](https://cdn-shop.adafruit.com/970x728/5358-05.jpg)), [Mill-Max 0965](https://www.mill-max.com/new_products/detail/96).

## What to test before trusting any of this
- **Gap coupon** at 0.8, 1.0 and 1.27 mm pitch with the real land patterns (SUR, SH, FH12). Every gap figure above is [I].
- **Pull test** (the luggage scale from PLAN-SMD): SH side-entry, bare and with a tie slot. Also a 0965 pad under repeated press.
- **A 315 socket in a laser hole**: does the press-fit body seat in an unplated, laser-cut hole, or does it need solder only?
