# studio/jeitinho · jeitinho 🧭

**The design system for the studio's tools.** Created 2026-10-20 with the first review; decisions taken and the core built 2026-10-21. Its consumer is a Claude Code session writing a tool page. Its job: no page is ever invented from scratch again, and no tool loses its soul to a template. **A grammar, not a library** (Edson): agents must know how to build, but not so much that the soul of each tool dies.

**Codex:** `studio/jeitinho/serve.sh` → http://localhost:8875/jeitinho/ (elements, vessels, sigils, vows, review; switch the face at the top right).

## Use it
A session loads the `jeitinho` skill before writing any tool page. It asks the naming (*what is this thing?*), picks the kind of page, runs `transmute.py sync <tool folder>` to put copies of `studio.css` and `motion.js` beside the page, links them, draws the page's own face in the elements, picks its gestures from the register and names its one element (`MOTION.md`), and reads the augury after.

## The parts

| Word | Is | File |
|---|---|---|
| vows | the ten rules, the naming, the ceiling, the lexicon | `VOWS.md` |
| elements | the vocabulary: 12 colours per face, 7 of type, 10 of space and motion (29, ceiling 30), W3C Design Tokens format | `elements.json` |
| transmute | `elements.json` → `studio.css`; `sync` refreshes every tool's copy of `studio.css` and `motion.js`; `sync <folder>` adds them to a folder | `transmute.py` |
| studio.css | the elements as CSS, the base, the six vessels, the register of gestures as classes, the reading-page type (still). Generated, never edited | `studio.css` |
| motion.js | the register as six verbs: show, hide, swap, become, say, construct. Copied beside studio.css, never edited | `motion.js` |
| codex | the living page | `index.html` · `serve.sh` |
| glyphs | the type case: every approved interface glyph on both papers with its code, the stroke rule (24 box, 20px, 1.5, round ends, no fill, the ink of its place; `.glyph` in `studio.css`), the exceptions with their reasons, who uses what. A tool copies a glyph, never draws its own; a new one gets a drawer here first | `glyphs.html` |
| render | markdown → a reading page on jeitinho: `render.py <file.md>` or a folder; pandoc with `reading.pandoc.html`, studio.css copied beside | `render.py` · `reading.pandoc.html` |
| augury | five questions about a page (loose hex, sizes off the scale, the link, 44px, motion: one element with a reason, no loop outside it, a reading page still). Read aloud, never blocking | `augury.py` |
| review · moon | the first review, then one short reading a month | `REVIEW-2026-10-20.md` · `MOON-<date>.md` |
| sigils | one glyph per tool from the *Alchemy* set; the register is with the hub | `../oraculo/icons/README.md` |
| motion | the motion chapter (decided 2026-10-23): ten principles, the line, the vocabulary, the register, how a page gets motion, and the registry of every tool's one element. A new tool gets a study in `research/motion/studies/` before its page is touched | `MOTION.md` |
| research | `research/motion/`: 437 playable examples of motion in identities, systems and libraries (`build.py` rebuilds the page from `sources/`), the questions with Edson's answers (`QUESTIONS.md`), and the eight studies (`studies/`) | `research/` |
| skill | what a session reads before writing a page | `.claude/skills/jeitinho/SKILL.md` |

## Scope
jeitinho is for the studio's own tools: `studio/`, `system/`, the tools of the artworks. **Commercial projects (`commercial/`) do not follow it** (Edson, 2026-10-21 00:50): a client's tool has the client's face. Felix was put on jeitinho by mistake that night and taken off again.

**Renames (Edson, 2026-10-21 02:00):** photo-picker → `studio/biscoito`, grantHunter → `studio/borogodo` (folders, venv `~/.venvs/borogodo`, cache `~/.cache/borogodo`, launchd `com.pavoni.borogodo`, command `/borogodo`, every reference). Only the print board keeps its folder (`p2s/board`, page name forno), the print session's to move.

**In the hub (2026-10-21 02:20):** the codex and every other studio tool are tiles on Oraculo's wall (`studio/oraculo/tools.json`), kept alive from login by her runner and listed in the menu bar. A new tool: serve on `0.0.0.0`, Apple meta + manifest + `icon-180.png`, one entry in `tools.json`.

## Where it stands

**2026-10-27, color (open).** Survey of how every tool uses colour, laid out by meaning: `research/color/index.html` (:8875/jeitinho/research/color/). Found: `--ext` dead in cravado + trilha (measured and blue chalk paint nothing), recording blue vs red, go in three colours, aurum with five meanings, five small colour languages borrowing the status hues, no shared data palette. Then `research/color/sky-and-graphite.html`: night face from space imagery (chromatic ordering, SHO, cosmic latte), day face from coloured graphite (Graphitint, Gansai graphite, XL 06); candidates "cosmos" + "graphite" tried on a forno board, a chromatic-ordered data palette. Next: one shared colour scheme, decided with Edson one question at a time.

**2026-10-27 21:45, approved (Edson).** Night = nigredo's black, ash and bone, hues at *deepest* with the two chalks of cravado's drawing: accent `#8a6420` (deep gold); busy, ok, warn and bad as four chalks, the night's hues as they were (`#8fb6e8` `#9fe3b4` `#e3c27a` `#e07a6a`), so words and dots read (Edson 21:47). Day = albedo's paper, graphite ink `#211f24`, quiet `#86827c`, accent `#433c52` (Graphitint XL 06), busy `#5577a8` (architect's blue lead, chalky), ok `#334733`, warn `#5e4a17`, bad `#a8232b` (vivid). In `elements.json` and every tool's `studio.css` copy on 2026-10-29 (trilha skipped on Edson's word); then each tool's own hard-coded colours, one by one. The accent now differs between faces (vow 3 to be reworded); the data palette is still open.

**2026-10-27, glyphs.** The interface glyphs of rabisco, cravado portrait and cravado v2 (19 + 4 exceptions) gathered on `glyphs.html`, asked by the cravado UI session after Edson approved the UI (01:37). One stroke rule settled where three had drifted (1.3 · 1.5 · 1.6): `.glyph` = 1.5 at 20px, round ends, in every tool's `studio.css`. Notes and capture carry no hue; red is never a tool's colour (Edson). rabisco and cravado adopt the page; nothing of theirs was edited.

**2026-10-23, motion.** The chapter decided and every tool of the round on its real page: raio hairline, DtMF iris, hub lit, borogodo tally, prumo year, forno and trilha the line, biscoito the register only; reading pages still. The instrument and sound stay on the backlog. Details: `MOTION.md`, the registry at its end.

**2026-10-21, 00:50.**
On jeitinho: the iPad hub · trilha (its old Figma-dark chrome in `studio/trilha/archive/`) · instrument settings (`studio/instrument/tools/settings`, console) · the four voice sample shelves (`studio/voice/oracle/tests`, console, css at `studio/voice/studio.css`) · the Orbital Witnesses tools hub (board, sol) · **forno**, the print board on :8871 (board, sol; its folder is still `p2s/board`, the print session may rename it) · the prumo, the OKR glance page (board, sol, keeps its shrink-to-fit type) · **borogodo**, the grant hunt (`studio/borogodo`, instrument for the desk, sol; its face is `design/theme.css`, now *linked* after `studio.css`, never pasted; go = ok, later = ext, no = bad, NEW and the row in hand = aurum; the grant's name in serif) · rabisco's reading pages (`studio/rascunho`: README, PLAN, HANDOFF, UI-SPEC, research) through `render.py` · the shape-opt viewer (`p2s/dfm/shape-opt`, board, sol) · borogodo's runs overview (board, sol) · **biscoito**, the photo picker (`studio/biscoito`, instrument for the desk, nigredo; the photographs are the only colour, aurum for the card in hand and the stars, bone for what is chosen; its old chrome saved in the session scratchpad only).
Not on it, on purpose: rabisco itself (`studio/rascunho`, albedo, its own face, already the discipline) · cravado (another session owns it and is already building on jeitinho)  · ow-day.html (the Witness day timer; another session owns the Witness work) · the Failing Spectacularly study pages (their own build.sh).
Sigils: cravado = integrity (00:48), forno = enemy (00:53), jeitinho = harmony (01:14), all Edson's picks. biscoito = problem, borogodo = drinking (01:35). Every tool now bears one.

2026-11-13 17:10 (Edson): jeitinho's sigil is now *research* #556644 (`studio/oraculo/icons/research.png`). *harmony* went to clarisse, the writing desk.
