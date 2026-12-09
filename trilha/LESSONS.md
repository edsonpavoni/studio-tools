# trilha · lessons (errors → system that prevents them)
Started 2026-11-06 on Edson's word ("log these errors so we can create systems to correct them"). One entry per error: what happened, cause, whose, the system. Status: **proposed** until built and tested.

## 1. Diode polarity read as a position (trilha's error, 2026-11-06)
- **What:** D_5V_R was soldered backwards (band on the end nearer the XIAO); the right motor's 5 V never reached the XIAO, C3 offline (photo dtmf-2026-11-06_11-44-13-8064).
- **Cause:** PINS-AGAINST-THE-PAPER said "band on the XIAO's side", an electrical side (K feeds the XIAO 5V) that was read as a physical one. On the final pads K (x 44.83) is the end FARTHER from the XIAO. Same class as the 2026-11-05 capacitor (see memory polarity-from-final-pads).
- **System (proposed):** assembly.py states every polarised part as "the band/stripe sits on the hole at (x, y), the end nearer <visible landmark>", computed from the final pads, with a photo of the real board beside it, and a tick-box checked before soldering. Words like "side of" a net are banned in sheets.

## 2. The meter's Ω-200 range reads 0 with open leads (Edson's tool, 2026-11-06)
- **What:** a, b, d, e read 0 and c 53; we chased a short for ~25 min that was not there.
- **Cause:** the meter's range, not the board.
- **System (proposed):** every sheet with a Ω/beep check starts with a sanity step: leads touching ≈ 0, leads open = OL; a meter that fails it is not used.

## 3. Motors swapped: the left one answers as id 2 (2026-11-06)
- **What:** left/right motor ids are the other way round.
- **System (proposed):** the CAN id goes on a label on each motor; the first boot reports which id answers on which side before any move.

## 4. Power-order wording vs the XIAO's real power (2026-11-06)
- **What:** "15 V first, then XIAO" while USB is the XIAO's only power in several states; C3 offline twice.
- **System (proposed):** the sheet states what powers the XIAO in each state (USB only / 15 V only / both / right 5 V via diode).

## 5. Firmware: a both-drum command is dropped whole when one drum is offline (ss)
- ss owns it; cross-reference only. Not a board error.

## 6. OPEN · C3 cold start unreliable when fed only from the driver's 5 V (found 2026-11-06, source: ss + foreman)
- **What:** with the diode right, the C3 runs from the right driver's S-plug 5 V (4.84 V at the plug, 4.46 V at the XIAO 5V pin). Cold start on 15 V only: 1 of 3 came up; 2 stuck (charge LED on, no USB enumeration, no Wi-Fi); R brought it up in 4 s. A running board keeps running. USB pulled while running: C3 survives, both drivers go silent on CAN 3 s later.
- **Cause:** NOT proven. Candidates: slow/uneven 5 V rise or a dip from the driver's rail at the power-on instant; a strapping pin (GPIO2 left switch is held LOW by design, GPIO8 = CAN RX, GPIO9 = BOOT) read wrong; contact after the board went on its standoffs. ss's file band-bench/firmware-final/tests/c3-2026-11-05/OPEN-power-up-2026-11-06.md holds the checks.
- **Options for Monday (proposed, nothing built; first measure the failing state: 5V and 3V3 rise at the XIAO pins and GPIO2/8/9 at power-on, strap table read from Espressif's datasheet):**
  1. Capacitor across the XIAO 5V pad and its GND pad (K side of the diode), 100–470 µF, polarity from the final pads. Cheapest: dead-bug on the bare face, no new cut; rides out a dip, may slow the rise. Needs: a cap and 2 wire ends; later a real C_5V footprint near the diode.
  2. RC delay on the C3's reset line: needs the XIAO's reset pad reachable (UNVERIFIED on the C3, check Seeed's page; likely a wire to the R button pad), a resistor + 1 µF; only worth it if strapping/EN timing is shown. Not a board-layout change if wired, but fragile.
  3. Own 5 V from VMOT: a small buck module (15 V → 5 V, ≥ 500 mA; not an LDO, 10 V drop × 0.1 A = 1 W) feeding the diode's A side or replacing the S-plug feed; frees CAP_R pin 4. Needs: a new part with 3 holes (VIN, GND, VOUT) and a layout version through version.py, a new cut, and a check against the v5.3 keep-out (nothing hangs over 7.0 below the board in the dog ring). Fixes the dependence on the driver's rail; moves the power-on instant to the PD/VMOT ramp.
- **System (proposed):** the sheet lists what powers the XIAO in each state and the first-boot test is "5 of 5 cold starts per state" before drums go on.

### §6 update · 2026-11-06 14:11 · bench fix, NOT yet a layout change (facts from ss via oracle; trilha did not see or measure it)
- **Change (about 13:49, Edson):** a 470 µF 25 V electrolytic soldered across the XIAO's R (reset) button, + on the reset side. With the XIAO's own 10 kΩ pull-up the RC (about 4.7 s) holds reset about 5 s.
- **Result:** cold starts on 15 V only, no USB, diode in: 6 of 6 up (13:52, 13:53, 13:54, 13:59, 14:00, 14:00); before it, 1 up in 9. VERIFIED by ss's log, UNVERIFIED by trilha.
- **Not done:** no scope, no 5V/3V3 readings, cause still not proven (the fit says a supply that is not yet stable when the chip leaves reset, but only a rail reading proves it). 470 µF is what was on the bench; research says 1–10 µF or a reset supervisor of about 3.0 V.
- **Polarity check (trilha):** the reset line idles at 3.3 V against GND, so + on the reset side is right.
- **Open risks to check Monday:** pressing R now discharges 470 µF through the button; a 5 s hold means a manual R takes 5 s to bite; a slow RC ramp through the reset threshold is a known weak spot (a supervisor is cleaner); USB flashing/auto-reset with the cap on.
- **Monday bar:** at least 20 cold starts (no USB, then with USB), then record 5V/3V3 at the XIAO pins. Then trilha puts a real part in the layout (a reset-line RC or supervisor near the XIAO's R pad: new version via version.py, a cut, the 7.0 mm hang check) and §6 closes.

### §6 outcome · 2026-11-06 14:14 · KEPT (decision: Edson; facts: foreman/ss, not measured by trilha)
- The 470 µF 25 V electrolytic across the XIAO's R button stays: 6/6 clean cold starts on 15 V alone vs 1/9 without; bridging the diode did not help. Edson, 14:14: "This one, it's soldered, it's beautiful, it's working, it's good. We don't have to exchange. If it's overkill, it's fine." No reset chip, no smaller capacitor to buy.
- Polarity: + on the reset-pin side (the 3.3 V side to GND), - on the ground side. In ASSEMBLY.html as C_RST (bench add-on, not in circuit.json).
- Still open: the cause is unmeasured (no 5V/3V3 readings); S plug's own ground wire beside the 5 V not fitted. Monday: ≥ 20 cold starts; add C_RST to the layout as a real part only if a board is cut again.
- Also confirmed today (foreman): homed twice on the switches; left = id 2 = GPIO2, right = id 1 = GPIO5. Details: band-bench/firmware-final/tests/c3-2026-11-05/TESTS-2026-11-06.md.
