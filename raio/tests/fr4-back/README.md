# fr4-back · legend on the bare FR4 face (2026-11-04)

Edson wanted part names and polarity marks engraved on the green (non-copper) face of the Qimoo FR4. No published MOPA
recipe; IPC notes 1064 nm bleaches bare FR4 near-white, CO2 chars it dark.

| coupon | what | result |
|---|---|---|
| A | power 8-40 % × speed 250-2000, 200 ns, 1 pass | dark brown, broken into dots by the glass weave; 1.2 mm text reads, 0.8 barely |
| B | 40 %/750/75 kHz, pulse 50-350 ns × passes 1-4 | darker with 350 ns × 4; still dotted; floor unchanged |
| C | painted face: power 10-55 % × speed 500-3000, 100 ns | built, **never run** (the paint route is open) |

Floor today: 1.2 mm cap, ~2 mm symbols, 0.3 mm between lines (`recipes/fr4-1.6-cu35-1s.json` → `legend_bare_face`).
`make_coupon.py [A|B|C]` (Hershey single-stroke font via `HERSHEY=<dir>`).
