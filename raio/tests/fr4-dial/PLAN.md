# FR4 dial-down plan — the least energy that still makes a perfect board

2026-11-05, Edson: the strip coupon (recipe v1, LightBurn numbers run from raio, `tests/fr4-parity/fr4-strip-1`)
worked but looks like overkill next to the older Source board. One new Qimoo FR4 1.6 board is sacrificed
to find the least energy per feature, and how the laser changes from the field centre to the edges
(the gambiarra board is 139.5 × 36: it spans almost the whole 150 mm field).

## Rules for every coupon

- One variable per row, everything else held. Walk energy DOWN from v1 until it fails; the recipe = the first
  cell that passes + one step of margin.
- Same setup every time, written in the log: copper up, board lifted off the bed, air assist on, Z height
  unchanged (focus on the copper face, measured once at the start).
- Every cell is judged by a test, not by eye: meter (beep / no beep), light through the hole, a pin
  gauge or header pin, the pass on which a square falls (watched or on the camera).
- Coupons 1–4 run in the field CENTRE (±15 mm), so position is not a variable until coupon 5.
- Photo of every coupon after it runs (DtMF), result into this file and LOG.md.

## Coupon 1 · copper clear (the biggest heat on a board)

Cells 5 × 5 mm, each a cleared square with a 1.5 mm copper island in the middle and a 0.30 mm trace
running out of it. Pass = meter: island ↔ surrounding copper does NOT beep, trace end to end beeps;
no brown halo on the glass.
- Rows: passes 1 / 2 / 3 / 4.
- Columns: power 45 / 55 / 65 / 75 % (1500 mm/s, 40 kHz, interval 0.05, +13°/pass held).
- If 1–2 passes clear: a second, smaller grid on interval 0.05 vs 0.07 and speed 1500 vs 2500.
Lever to try last: the same passes with a rest between them (raio's cool_s) — less char for the same energy.

## Coupon 2 · holes

Holes Ø0.8 and Ø1.0 (finished), each in a 1.8 pad, one row per setting.
- Rows: passes 3 / 4 / 5 / 6 / 8 at 70 %; then the best pass count at 50 / 60 %.
- Wobble 0.10 held; one row at 0.06 if the halo is wide.
Pass = light through, header pin seats in Ø1.0, ring intact all round, halo width under the pad edge.
Measure the finished Ø (pin gauge): this sets the new kerf compensation (v1 says 0.24).

## Coupon 3 · cutout

Squares 6 × 6 mm with a small pad inside each (so a burned edge shows).
- Rows: passes 3 / 4 / 5 / 6 at 100 %; then 85 % at the pass count that released.
- Watch each square: the pass it falls on, and the char on its edge (Edson's "border burn").
The board recipe gets passes = release pass, never more (passes after release gouge).

## Coupon 4 · the combined cell (check)

One small board with the new numbers: holes → clear → cutout, the strip coupon again (`fr4-strip-1` shape).
Compared side by side with the v1 strip: less brown, same meter and pin results.

## Coupon 5 · the field map (centre vs edges) — Edson 06:03: "see if the recipe ... is capable of cutting on the margins"

The blank is 150 × 100 and centred, so it covers the whole field; the gambiarra board (139.5 × 36) reaches x ±70.
Cells at x = −68, −50, −35, +35, +50, +68 and y = −40, −18, +18, +40, plus (±68, ±50, 0) on the centre line, clear of
coupons 1–3 (x ±32, y ±14). Each cell: a 4 × 4 clear patch with a 1.8 pad and a Ø1.0 hole, and a 5 × 5 square to cut.

Two jobs, so the release pass is read square by square instead of guessed:
- **5a** holes + clear, once, with the dialed numbers.
- **5b** the cutout of every square, **one pass per run**. Edson fires 5b again and again without moving the board;
  after each run the camera still (or his eye) says which squares fell. The pass a square falls on is its release
  pass at that place. A map of release passes over the field = how much more the edges need.

Then the cut rule for big boards is written from the map, e.g. "+1 pass beyond r = 55 mm", or a power step by
radius. raio does it inside `raio board` by splitting the outline into zones (each zone its own layer with its
own passes), so trilha's board job does not change. A second blank, if needed, checks the zoned cut on a
140 × 36 outline.

## What comes out

- Recipe v2 in `recipes/fr4-1.6-cu35-1s.json`: the dialed numbers, `proven_in_raio: true`, the evidence.
- If the edges differ: field zones in the recipe (e.g. cutout +1 pass beyond r = 50 mm), and `raio board`
  splits each feature by zone so a 140 mm board gets the right energy everywhere. (To build after coupon 5.)
- The hole floor (Ø0.8 or Ø1.0) decided, so trilha knows whether the gambiarra's 13 small holes stay.

## Board use

Coupons 1–4 fit inside x ±30, y ±15 mm of the centre. Coupon 5 needs the board laid across the whole field
(about 140 × 70 mm). Order of cutting on one blank: coupon 5 last, around the holes left by 1–4 — so 1–4 sit
near the middle of the blank, which is at the centre of the field.
