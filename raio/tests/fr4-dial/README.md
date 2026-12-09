# fr4-dial · how FR4 recipe v2 was found (2026-11-05)

One sacrificed Qimoo FR4 1.6 blank (150 × 100, copper up, centred in the field; Edson turns every job 90° clockwise on
the page before framing, so photos read the drawing turned clockwise). The plan and its reasoning: `PLAN.md`. Every run
and reading: `../../LOG.md` (2026-11-05). The result: `../../recipes/fr4-1.6-cu35-1s.json`.

| file | what | result |
|---|---|---|
| `fr4-dial-1-clear` | copper clear: passes 1-4 × power 45-75 % | 45 % never, 1 pass never; best 4 × 55, **3 × 75** |
| `fr4-dial-1b-clear` | 1 pass at 85-100 %, 2 passes faster | 1 × 100 % clears but overburns; faster never |
| `fr4-dial-2-holes` | Ø0.8/0.9/1.0 at 3-8 passes | **4 passes** through; header pin: no / snug / loose |
| `fr4-dial-3-cut` | cutout pass by pass | void (the blank moved; rows too close) |
| `fr4-dial-3b-cut` | cutout pass by pass, wobble 0.30 vs 0.15 × power | 0.30: 3-4 passes, 0.15: 5-6; **0.15 × 5** sharper; groove 0.21 / 0.48 |
| `fr4-dial-4-strip` | the strip with v2 | fell before its last pass, burned on the floor → tabs |
| `fr4-dial-4b-strip`, `4c` | the strip with v2 + part-depth tabs | whole, meter OK, 22.45 × 7.15 |
| `fr4-dial-6-direction` | 14×5, 5×14, 10×10 marked pieces | ±0.1, no axis bias |
| `fr4-dial-5a-field` | holes + clear at 18 places to x ±66 | all through, all clear; edge legs lean → slant stretch |
| `fr4-dial-5b/5c/5bc-field` | cutout at the field edges | all 18 released at 5 = the centre |

`make_dial.py <1|1b|2|3|3b|5|6>` rebuilds a coupon; `field-map.html` numbers the field cells as Edson sees them.
The `.board.json` / `.reply.json` / `.preview.svg` files are the strips sent through `raio board`.
