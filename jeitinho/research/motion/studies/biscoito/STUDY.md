Decided: none (Edson, 2026-10-23). The register is on the real page; no one element.

# biscoito · motion study

**Open it:** http://edsons-macbook-pro.local:8875/jeitinho/research/motion/studies/biscoito/

*A copy of biscoito with the motion from `MOTION.md` added. The real page (`studio/biscoito/index.html`) is untouched. The photographs are sixteen grey placeholders and the state is a mock inside the page, so nothing reaches biscoito's server and no POST leaves the page. The strip at the top switches the one element and plays the scenes. Links: `?one=lamp|settle|none`, `?scene=reload|star|reject|envelope|open|close|drop|export`.*

## The sentence

A light table: every photograph of the works laid out in rows, stars and hearts pencilled on the sleeves, sorted into envelopes for the press kit, the grants and the sites.

## Gestures applied

The grid is looked at for hours, so it holds still. A poll, a typed search or a pressed key moves nothing.

- **The construction**, once per visit: header, sidebar, table, then the sleeves in reading order, 40 ms apart. Done in 480 ms; the class is dropped at 700 ms.
- **Show where it went** (a re-flow): a filter tapped, an envelope opened, a sort or group changed. Only the sleeves already on screen travel from their old place to the new one (`--t`, ease-out). A sleeve new to the screen fades in where there was nothing.
- **The leaving**: a sleeve rejected from the bulk bar, or taken out of an envelope with ×, fades in 160 ms. Then the rows close up.
- **The swap**: the large view arrives when the hand opens it and leaves when the hand closes it. By the keyboard (Esc), it goes at once.
- **The fade on marks**: a star, a heart or an envelope's key pencilled by the hand fades in (`--t-quick`). From the keyboard (1–5, F, X, M…) it is instant.
- **Words** fade with `motion.say` when the hand caused them (by a key they change at once): saved, "15 shown", the view's title, "n selected", Export → Exporting… (busy) → Export. When the file is written, the line turns **ok**.
- **The lift** on every tap: buttons, sidebar items, chips, group heads, an envelope row, and a breath of scale (.98) on a sleeve.
- **Arrival and leaving** for the bulk bar, the envelope's head, compare, cull, help, export and the toast. Cull's big ★ comes at once (it answers a key) and leaves in 160 ms.

## The one element: two candidates

- **lamp** *(recommended)*. When a photograph is opened large, the table's light dims around it over 420 ms, and it comes back the same way when the photo closes. The photo itself arrives on the swap's timing, so it is never late. When the light comes back, it falls on the sleeve you were on (the aurum outline). It gives way at once to a tap, a scroll or a key. At rest the large view is the original black. *Why: this is a light table. The lamp moves, not the photograph, at the rate of a dimmer.*
- **settle**. A sleeve the hand lays into an envelope settles on the glass: 4 px down, a breath of scale, one overshoot of half a pixel, 380 ms. That happens when it is dragged to its place inside the envelope, or added from the bulk bar. *Why: the hand threw it, so it may have mass. It is the only thing on the table with weight.*
- **none**. The register alone, for comparison.

I recommend the lamp. It happens a few times an hour, it is literally the light table's own light, and it touches no photograph. Settle is subtle, but it only shows inside an envelope view, where few drops happen.

## Questions

1. **Esc and the lamp.** By the key, the large view goes at once, but the light comes back at its own 420 ms (it gives way to any key, tap or scroll). Keep that, or should a key turn the light on at once too?
2. **A reject from the large view.** As today, it stays on the table, dimmed, until the next filter. Only a bulk-bar reject leaves at once. Should the large-view reject also leave when the photo closes?
3. **Export.** The line "Written to exports/…" is now **ok** green (done, come and get it). It used to be quiet ash. Keep the hue?

## What was verified

Playwright (headless Chromium), against the study served on :8875:

- **Every scene, all three variants:** no console errors, no 4xx, and no request reached `/api/` (the mock answers all of them).
- **Construction:** the classes are present at 150 ms and gone at 950 ms.
- **Marks:** fade by the hand, on the sleeve and in the large view (stars 1–3 of an unrated photo). By the key, no animation at all.
- **Reject:** the sleeve leaves (opacity falling), then the rows close up and the transforms clear.
- **Opening an envelope:** five sleeves re-flow and its head arrives.
- **Lamp:** opacity 0.13 → 0.88 → 1 while the photograph is already readable. On close it fades back. After Esc it comes back, and a scroll snaps it to 0.
- **none:** the large view is opaque black and the lamp is off.
- **settle:** the dropped sleeve runs `settle` and the others re-flow. Under lamp, the same drop only re-flows.
- **Export:** busy, then ok green.
- **Reduced motion:** the lamp is instant.
- **No motion where there should be none:** a plain render (as a poll does) and a typed search move nothing.
- **Strip and params:** strip buttons are 44 px; `?one=` and `?scene=` work, even from a remembered envelope or filter (the scene clears it first).
- **augury:** the same as the original, plus "one element". The three off-scale sizes (22, 24, 64) are biscoito's own glyphs.
