# cravado · motion study

Approved: chalk (Edson, 2026-10-23). Implemented on the real page (`studio/cravado/v2/`).

**A blackboard at the bench.** Edson draws the idea in chalk on the left half. The model it becomes turns at the top right. Under it are the conversation with the session and whatever the decision needs: a measure, a list, a drawing. Everything starts on a drawing.

http://edsons-macbook-pro.local:8875/jeitinho/research/motion/studies/cravado/

This is a copy of cravado 0.2 with jeitinho's motion applied. Nothing in it reaches the Mac: a mock inside the page answers every call. The data is the real "B6 · shield foot" project: assembly v1.6, the shield from the shelf, and your 06:17 drawing. Two things are made up for the study. The size drawings are a schematic, because the real server has none for this part. A new project's first model reuses the real corner-test STL.

The strip at the top shows the one element (chalk) and plays seven scenes: open · draw · part · ask · measure · undo · reload. The scenes also work as links, for example `?scene=part`. The scenes play a hand on the copy: the strokes are real pointer events, the taps are real clicks. The Pencil, a finger and the mouse all draw as in the original.

## What moves, and what does not

- **Never moves:** the board, the chalk, a stroke while it is drawn, and the drawing tools under the hand.
- **Construction:** once per visit, the 3D, the chat and the inspector arrive in reading order. The board is not part of it: it is live and still from the first frame.
- **Screen change:** a cut. The right-hand quarters fade in over 120 ms and can be used at once.
- **The lift:** rows, links, the two seams and the drawing tools, at .6 for 120 ms. Before, it was .45 or .4 for 160 ms.
- **The fade:** every hue or word that changes in place:
  - the chosen tool (its underline no longer grows)
  - send and + waking after a stroke
  - the hint leaving
  - "cravado is reading the drawing…"
  - the chat's note
  - a size's number and its square
- **Arrival:** a message from the session, a part landing in the list, and a measured number with undo under it. Your own message is a cut: it is your hand.
- **The swap:** tap ok and the keypad leaves at once; the number then lands and undo arrives. Undo is the reverse: the number fades back and the keypad arrives.
- **The wait:** the thinking dots are now busy blue (they were grey). They run only until the answer lands, and hold still while the model's wait runs, so only one thing loops at a time.
- **Removed:**
  - The white flash on freeze is now the seam's lift (vow 9: never a flash).
  - The mic no longer breathes while it listens. It is a still red ring.
- **Left as it is:** the 3D, which is the machine's own, and the gestures sheet, which draws itself once when you open it.

## The one element: chalk

When the part lands (the session has turned the drawing into a part), the strokes that became it fix once, from chalk to the model's ink (aurum). They settle over 1.2 s, like fixative on chalk, and stay ink. Undo, clear, the eraser, a pan or zoom, or a resize takes the ink away. On the real page the ink covers only the drawing that was sent: the stroke count and the board are recorded at sending, and a stroke, undo, pan, zoom or new board since then means no ink (the cravado session closed this gap, 2026-10-23). While the session works, the register's wait runs instead: the sliding busy-blue hairline on the 3D's top rule. It stops the frame the part lands.

*Why: the hand's line, taken up by the machine at the moment it is taken. It breaks "the chalk never animates" once, after the hand has left.*

Reduced motion: the strokes become ink at once.

**Dropped:**
- The line (raio's hairline on the model's frame). Edson chose chalk, 2026-10-23.
- The model building itself (edges first, then faces). After a long wait it would hold the model back from your eye, and it needs a change to the shared viewer.

## Questions

1. The ink stays until the view moves. On a board you draw on all day, is that right, or should it go with your next stroke?
2. Should the listening mic stay a still red ring, or did the breathing say something you want to keep?

## What was verified

**2026-10-23, chalk.** The study was served on jeitinho and driven with Playwright in Chromium and WebKit, at iPad size (1180 × 820, touch). All checks passed:

- Chalk is the default. The strip has no line, and `?one=line` is ignored.
- **Open:** afterwards nothing runs.
- **Draw:** three strokes are laid with real pointer events.
- **Part:** the sliding wait runs while the session works. On landing the strokes fix to ink and the wait stops.
- **Ask:** the answer arrives and the wait goes.
- **Measure and undo:** the number and undo land, and the keypad comes back on undo.
- **Both browsers:** no console errors, and no request leaves the study folder.

The real page passed the same checks against its original, with `/api` mocked by the study's data. It also sent the same requests: identical POSTs, and the same set of GET endpoints.

**Earlier, both candidates (94 checks).** The right half constructs once and the board carries no animation. The keypad swap and undo, `?scene=` links, reduced motion, and 44 px strip targets were all checked.

Augury (re-run 2026-10-23):

- studio.css linked and fresh, every target ≥ 44 px, one element.
- 5 loose hex values, all in the mock script (the study's model colours), none in the CSS.
- Two loops outside `.one`: the chat's dots and the sliding hairline. Both are the register's wait and run only while the session works.

The real page's augury reads the same: one element, and the same two loops.
