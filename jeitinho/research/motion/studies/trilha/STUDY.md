# trilha · motion study

**Approved: edge, with the dash in busy blue and red only for a failure (Edson, 2026-10-23). Implemented on the real page.**

*Revised 2026-10-23 after Edson's review: the one element is the line (raio's hairline on the board's edge), and the line takes the hue code: "the line should not be red if it's not heating, or firing the laser, or an error: let's use the colour code better here for the lines."*

**A board under a lamp.** This is a copy of trilha's board page with jeitinho's motion applied. The real page, `studio/trilha/ui.html`, now carries the same motion (edge only, no strip, no scenes, no mock).

http://edsons-macbook-pro.local:8875/jeitinho/research/motion/studies/trilha/

Nothing here reaches a server. The board comes from `board.json`, `traces.json` and `checks.json`, which are what the live trilha server answered for the rev2 `circuit.json` (copied beside them) on 2026-10-23. Every save, ghost, place, auto-route and send to raio is answered inside the page. The mock takes its time so each moment can be seen: the ghost 3.6 s, the checks 0.9 s, a burn build 3 s, a send 0.8 s. The "ready" burn preview is made up: the real one is refused, because nothing is drawn yet. Drawing with the Pencil, the mouse or a finger works as in the original. 3D is not in the study.

The strip at the top has the one element (edge · none, kept for comparison) and seven scenes: open · trace · check · ghost · save · raio · reload. Both also work as links: `?one=none`, `?scene=ghost`.

## What moves, and what does not

- **Never moves:** the board, the copper, the traces while drawing, and a trace when it is let go. It commits at once.
- **Construction:** when a board opens, the inspector's sections and the bottom row arrive in reading order, once.
- **The lift:** every button and every list row (nets, alerts, parts) is pressed at .6 for 120 ms. Before it was .45 for 80 ms.
- **The fade:** every hue (✓ ok, short bad, gap warn, busy blue) and every word that changes in place:
  - a net's ✓
  - the ghost's count
  - the burn notice (building → ready)
  - the send note ("loading on raio…" → ok)
  - the toast
- **Arrival and leaving:**
  - an alert that is new arrives, and one that clears leaves. One that stays never moves, so nothing re-enters on a save or a check.
  - the busy line under the inspector's title
  - the burn screen, and its sections when the build lands
- **The ghost's new proposal** arrives as a 240 ms fade of light.
- **Switching views is not animated.** The tools of the new view fade in over 120 ms and are usable at once.
- **Counts snap** (0/14 → 1/14). Only their hue fades.

## The one element: the edge

Raio's hairline, copied onto a line trilha already has: the board's edge, the same outline raio's red will trace on the bench. A 70/1000 dash, one lap in 3 s, at constant speed. It follows the real outline in board millimetres, pans and zooms with the board, and is painted above the FR4 and under the traces. On the burn screen it lies on the preview's own outline.

The line takes the hue code. It never has a colour of its own:

| state | when | hue |
|---|---|---|
| lap | the machine works on the board: the ghost routing, the checks after a save, the burn file building, the send | **busy blue**, running (hands off, working) |
| stop | the work lands | the dash stops where it is, then fades or fills from there |
| bad | a failure: a short in the checks, a refused file | **red**, a still rule, until the hand moves (a touch, a stroke, undo) |
| ok | the board was sent to raio | **green**, a still rule, held 60 s (raio's own hold), then it fades |
| rest | the rest of the time | the plain 1px rule the board always had |

While the edge carries a wait, the blue hairline at the top of the stage is off and the busy line's dots hold still, so only one thing loops at a time. Under reduced motion the lap becomes a still blue rule.

The green holds 60 s, as raio's does, so the two pages agree on what "sent" looks like. In practice the next job on the board (the checks after the next pen lift) takes it back earlier.

## What was checked

The study was served live on jeitinho and driven with Playwright in Chromium and WebKit, every scene under edge and none, plus reduced motion:

- **lap is blue:** while the ghost, the checks, the build and the send run, the edge's computed stroke is `--busy`, the dash 70/930 and running, and the canvas samples along the outline are blue and move between two reads.
- **red only on a failure:** the check scene's short rests the edge in `--bad` until undo, then the checks lap blue again and land clean; a refused file rests red until a tap. No other state is red.
- **green when sent:** the raio scene builds (blue), lands (stops), sends (blue), then rests `--ok` on the burn screen and on the board, and fades after the 60 s hold.
- **none:** the edge never lights; the register's wait runs instead.
- **reduced motion:** a still blue rule while busy, no animation, no frame loop.
- No console errors and no request outside the folder, in both browsers.

## Questions

1. The green holds 60 s like raio's, but the checks after the next pen lift take it back sooner. Should drawing again clear it at once (as it does now), or should it hold until the 60 s are up?
