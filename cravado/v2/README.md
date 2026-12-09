# cravado · v2, the one screen

**Since 2026-10-27, `index.html` is the portrait page** (Edson: "1 and 2 yes!", after eight iPad tests and the battery in `../tools/test-portrait.mjs`).
The work on top, rabisco below as the paper; no terminal on the face.

| file | what it is |
|---|---|
| `index.html` | **the page.** Home (projects · studio parts); a project's 3d and 2d with the version in the bar (▾ opens the versions); the parts panel that folds away; a part's measures as a sheet over the list; a measure's panel over the stage (drawing, question, why, keypad or choices, ok · undo); a studio part on its own; capture (drag a box, it goes under the pencil on rabisco's sheet). PT/EN only inside the measure panel, English until asked |
| `pt.json` | Portuguese for what the parts have only in English: each dimension's name, why it matters, the answer choices, the source words. Glossary-checked (`../glossary.py`); a part.json `_pt` field always wins |
| `landscape.html` | the landscape page before 2026-10-27 (the board, the terminal, the sim tab). Kept to go back; uses `app.js`, `draw.js`, `chat.js`, `inspector.js`, `flat.js`, `sim.js`, `gestures.js` |
| `portrait.html` | forwards to `./`, keeping the place (old links) |
| `notes-study.html` | every state of notes and capture, and the icon options (a record; notes moved into rabisco) |
| `sims/orbit2.js` | evidence for the simulation tool: contact-orbit2 fitted into the old sim pane. Not loaded by any page; capitu reads it |
| `arrows.html`, `gestures.html` | earlier studies of the seam arrows and the gestures |
| `studio.css`, `motion.js` | jeitinho's copies, never edited here (`transmute.py sync`) |

The paper is rabisco (`studio/rascunho`, :8880), loaded as `//host:8880/?night=1&send=top`. The two talk by `postMessage`: rabisco → page `{rabisco:'night', on}` (capture takes the paper's ink) and `{rabisco:'mode', mode}` (capture hides over the gallery); page → rabisco `{rabisco:'underlay', png, from, note}` (a capture goes under a new sheet).

The 2d reads each cut or engraved part's drawing from its assembly folder (`flat` in assembly.json, else `flat.svg`, else `<model>.svg`) through the server's read-only `/file/` door (SVG allowed since 2026-10-27).
