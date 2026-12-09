# Cable outputs: a printed cap over directly soldered cables (trilha, 2026-11-05)

Edson 2026-11-05: a cable that is soldered straight to the board has a cap, and the cap has the size of the cables it holds
(1, 2, 3, 4 ... 12 cables, in line or in two rows). A board declares a cable output **by its pin count only**; trilha does the rest.

## Declare one (tscircuit)
```tsx
import { CableOutput } from "./parts/cableoutput"          // copy parts/cableoutput.tsx from the gambiarra project
<CableOutput name="CAP_L" pins={["CANH_M", "GND_C", "CANL_M"]} pcbX={-30} pcbY={-14} />   // 3 pins, in line
<CableOutput name="CAP_MP" pins={["VL","GL","VR","GR"]} rows={2} pcbX={0} pcbY={13} />    // 4 pins, 2 x 2
```
`hole` (default 0.9) takes ≤ 20 AWG stranded; pass 1.1–1.2 for 18 AWG.

## The rule (one place)
`library/cable-output/rule.json` (read by `cable_output.py`; `parts/cableoutput.tsx` mirrors the numbers, `tests/test_cable_output.py` compares).
pitch 3.2, hole 0.9 / ring 2.0 (rings 1.2 apart), 2 pegs Ø1.7 2.7 beyond the end pads, body 1.7 beyond the pegs, across = max(5.2, (rows−1)·3.2 + 3.6) (one row 5.2: cravado, spring end blocks),
hangs 2.8. n=3 → 15.2 × 5.2; n=4 → 18.4 × 5.2; n=4 in two rows → 12.0 × 6.8. The sizes are trilha's proposal; cravado designs the real part.

## How trilha treats it
One component: the footprint's silkscreen outline is the cap body (envelope.py, z 0..2.8 under the board), or the card's fallback box
(`library/cable-output-n<k>[-2rows]/card.json`, named in `dist/index/parts3d.map.json`). Search moves/turns it as a whole (0.5 mm body clearance,
outline, and since 2026-11-05 pad rings keep 0.5 mm from the board edge as `verify.check_board` demands).

## Cards for the whole family
`python3 library/cable-output/cable_output.py --family` writes 18 fallback-box cards (n=1..12 in line, n=2,4..12 in two rows).
When cravado's real cap for a size exists it goes into that card's folder (`cap.stl`) with a `model` block like `library/hubcap-gambiarra`
(rank "maker"); the box stays as the fallback. The footprint and the rule do not change.
