# motion studies

Every tool on jeitinho gets a study before its real page is touched: a **copy, not the tool**, with a mock of its machine inside, the register of gestures applied, and a strip at the top that switches the one element and plays the scenes (`?one=` and `?scene=` link a state). Nothing here reaches a laser, a printer, a phone or a server. Edson approves the simulation; then the real page gets it. Each study's notes (the sentence, the gestures, the candidates, two or three questions) are its `STUDY.md`.

| Study | Kind | The one element | State |
|---|---|---|---|
| [raio](raio/) · the laser's board | board | **hairline** (approved) · pilot | approved, real page done 2026-10-23 |
| [DtMF](dtmf/) · the iPhone shutter | instrument | **iris** (approved) · ripple · breath · none | approved, real page done 2026-10-23 |
| [hub](hub/) · Oraculo's wall ([notes](hub/STUDY.html)) | instrument | **lit** (the lamps are lit one by one on arrival, red first; approved) · warm | approved, real page done 2026-10-23 |
| [forno](forno/) · the oven door ([notes](forno/STUDY.html)) | board · sol | **the line · smooth** (approved): red dash on the Now card's frame while heating, smooth fill while printing, green when finished | approved, real page done 2026-10-23 |
| [trilha](trilha/) · a board under a lamp ([notes](trilha/STUDY.html)) | instrument | **edge** (approved): the line on the board's outline, busy blue while the ghost, the checks or the burn file work, red on a failed check, green when sent to raio | approved, real page done 2026-10-23 |
| [borogodo](borogodo/) · the hunt's desk ([notes](borogodo/STUDY.html)) | instrument · sol | **tally** (a hairline of the week answered; sings once, green, when the last verdict lands; approved) · fuse | approved, real page done 2026-10-23 |
| [biscoito](biscoito/) · the light table ([notes](biscoito/STUDY.html)) | instrument | **none** (decided): the register only | decided, real page done 2026-10-23 |
| [prumo](prumo/) · the plumb line ([notes](prumo/STUDY.html)) | board · sol | **year** (approved): the bob at today advances with the real fraction of the year; the bars grow on load in 240 ms | approved, real page done 2026-10-23 |
| [rabisco](rabisco/) · a sheet of paper, folder `studio/rascunho` ([notes](rabisco/STUDY.html)) | instrument · albedo, its own face | **handed** (approved; once the session confirms, a faint copy of the sent drawing lifts and rises away, 520 ms; your sheet stays under your hand) · laid | approved, real page done 2026-10-23 |
| [cravado](cravado/) · a blackboard at the bench ([notes](cravado/STUDY.html)) | instrument | **chalk** (approved; the strokes that became the part fix from chalk to aurum once, 1.2 s) · line | approved, real page done 2026-10-23 (Edson authorized the edit of the cravado session's page; the session was told) |
| [the ear](https://edsons-macbook-pro.local:8889/ear-study.html) · the bell-push on Oraculo's slip ([notes](ear/STUDY.html)) | instrument · on the slip | **wave** (Edson's word, 2026-10-24): his voice around the ring while the mic is open · bars · thick · ring · ripple; the line on the ring while sending | approved, real page done 2026-10-25: **lounge** (after cssscript's minimal visualizer: thin bars rooted on the ring and straddling it, no mirror, the whole circle; the button's line gone while it listens); the page lives in `studio/oraculo/` for its https door |

Every study is decided (2026-10-23; the ear 2026-10-25). The strips still play, so a study remains the place to see a motion in every state without waiting for the machine.

Not studied: the codex and every reading page (no motion at all), the instrument (tools backlog).

The register and the elements live in `studio.css` and `motion.js` (placed beside any page by `python3 studio/jeitinho/transmute.py sync <folder>`). The chapter: `../../../MOTION.md`. The answers that set it: `../QUESTIONS.md`.

**To study a new tool:** copy its page here under its name, replace its fetches with a mock inside the file, add the strip (scenes and the candidates for the one element, `?scene=` and `?one=`), apply the register, write `STUDY.md` (the sentence, the gestures, the candidates with a reason each, up to three questions, what was verified), drive it with Playwright in `~/.venvs/motion-study` (Chromium and WebKit; headless screenshots freeze mid-animation, read computed styles), and run augury. The raio study is the pattern.
