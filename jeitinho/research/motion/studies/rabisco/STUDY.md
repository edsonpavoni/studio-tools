# rabisco · motion study

**Approved: handed, the drawing goes up (Edson, 2026-10-23). Implemented on the real page (`studio/rascunho/`).**

**Open it:** http://edsons-macbook-pro.local:8875/jeitinho/research/motion/studies/rabisco/

*A copy of rabisco (`studio/rascunho/`) with the motion of `MOTION.md`. The graphite engine is a real copy, so the Pencil (or the mouse) draws as on the iPad. The server is a mock in the folder (`client.js`): sessions, send, seen, replies and sheets live in memory, so no request leaves the folder. The strip at the top plays the scenes. Links: `?scene=open|draw|new|send|grid|reply` (reload is a strip button only).*

## The sentence

A sheet of paper. Albedo, its own face: `style.css` is kept as it is. The jeitinho stylesheet is not linked, because it would restyle the page (the long-press labels would become uppercase 11 px, among other things). Only its motion tokens and classes are copied into the study's own style. One consequence: rabisco's own `--t` (.32 s) gives way to the register's 240 ms.

## Gestures applied

The paper, the graphite and a stroke being drawn never move. The Pencil landing on the sheet ends any motion there that same frame.

- **Construction**, once per visit: the row's three groups arrive 40 ms apart; the paper is there at once.
- **The lift** on every tap: opacity .6 in 120 ms (was .45 in 80 ms); a sheet in the grid gets a breath of scale.
- **The fade** at 120 ms: tool word and hairline, colour ring, grid and view glyphs, the paper-grid aid (was .4 s).
- **Undo and redo** no longer turn their arrows: the lift only, since the paper already shows the undo.
- **Lists** (palette, parameters, sessions) arrive 6 px up in 240 ms, leave in 160 ms; the session names as a stagger.
- **The menu tucked away** leaves downward the way the finger threw it (160 ms) and comes back in 240 ms (was .35 s both ways).
- **Send**: the arrow dims while sending, then the swap arrow → hamsa; *sent to book* fades in, later *book saw your drawing*.
- **A reply** arrives top right (6 px up, 240 ms) and leaves on a tap (160 ms).
- **Grid**: the row leaves, the sheets arrive 40 ms apart with the back arrow; a thumbnail refresh never re-enters.
- **The wash of a new sheet**, fitted: on in 160 ms, the sheet changes under it, off in 240 ms (was 180 ms, a fixed 220 ms, 500 ms).
- **Found in the real page and fixed in the copy**: the wash lifted before the old sheet was gone (the old drawing could flash back), and the grid had no ground (the drawing and a dead row showed through it).

## The one element: handed, going up

- **handed.** The send happens when the session has the drawing. At that moment a copy of what was sent lifts off the paper and rises toward the top of the screen. It shrinks and fades in about 520 ms, like a page lifted off the desk. Your own drawing never moves or dims, because the copy's paper blends into the paper and only its graphite travels. If the send fails, nothing flies and the caption gives the reason. *Why: the only thing with mass on this page is the sheet the hand sends, and your sheet stays under your hand.*
- **Up, not down** (Edson, 2026-10-23). The first cut shrank toward the ↗ at the bottom right, and the shrink carried the drawing down. Now the shrink is anchored at the sheet's top edge and the copy rises 56 px, so every point of the drawing goes up. It no longer travels toward the arrow: the arrow is below.
- **laid** (the wash and the grain settling on a new sheet) was the other candidate. It is dropped; the wash keeps its register timing.
- **The line is not a candidate.** In draw mode the sheet has no edge, no frame and no rule to light.

## Questions

1. **At the tap or at the confirmation?** Built, and on the real page: at the confirmation (delivered, about 700 ms after the tap), so only what really reached the session rises. Earlier, at *seen*, would be seconds late, while you are already drawing again.
2. **How far up?** 56 px and 92 %. More rise reads as a throw; less reads as the old lift.

## What was verified

Playwright on the iPad viewport (1180 × 820, touch), in Chromium and WebKit.

- **The study, after the change (2026-10-23): 22 checks, all passed.** Mid-flight the copy's translateY is about −37 px, and its top and bottom edges are both above where they started. The copy is gone after its flight. The strip shows *handed* only, and `?one=laid` falls back to it. Every scene runs from the strip and from `?scene=` with no errors and no request out. Under reduced motion nothing flies.
- **The real page (`studio/rascunho/`, served from a scratch copy with the server mocked): 66 checks, all passed.** Mouse and pen strokes leave graphite, and nothing animates during a stroke. The row is constructed once. A send runs the dimmed arrow, the hamsa swap, *sent to book*, the copy rising (−49 px mid-flight), then *book saw your drawing*. The Pencil removes the copy mid-flight. The wash waits for the new sheet. The grid arrives 40 ms apart on its own paper, and a refresh never replays it. A reply arrives and leaves. Under reduced motion nothing flies. The save and send requests are the same as the original page's, bodies included; the poll is untouched (`client.js` is byte-identical). There are no console errors.
- **The first round (before the change): 102 checks**, including the drawing, the strip's 44 px buttons in WebKit and the reload.
