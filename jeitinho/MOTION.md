# jeitinho · motion

*The motion chapter of the studio design system, decided by Edson on 2026-10-23. The rule is here; the tool is in every page's `studio.css` and `motion.js`. A session writing a tool page reads the skill (`.claude/skills/jeitinho`), which carries this chapter's four steps; it comes here for the why. Sources and the decision log are at the end.*

## What motion is for

The tools have one user, an advanced one, and he uses them all day beside the machines. Motion in a tool exists to do four things and nothing else: **show what changed, show where it went, confirm the hand was heard, show what is happening now.** Everything that does not do one of these is decoration, and decoration in a tool is a cost paid a hundred times a day.

Function is king and queen. Motion serves, or it is not there.

Then, on every page, there is **one element** that is allowed to be more than that. One.

## The principles

**1. Motion has a purpose, or it does not exist.**
Before anything moves, say in one sentence what the person learns from the movement. If the sentence is "it looks alive", nothing moves. Most of the page is still, and stillness is what makes the one movement readable.

**2. Frequency sets the volume.**
What is seen a hundred times a day is instant. What is seen a few times a day may take a breath. What is seen once may sing. A keyboard-initiated action never animates. A list hovered all day never animates. On the iPad a tap is not a keystroke: a tapped row gets the lift (Edson, 2026-10-23). The arrival of a result, a few times a day, may.

**3. Never make him wait.**
In a tool everything resolves under 300 ms, most things under 150. Motion never locks input and can always be interrupted mid-flight; the second tap wins. A delay exists only to prevent an accident (a hold before a clip), never on a follow-up. Speed is the brand of a good tool.

**4. Movement decelerates. Leaving is quicker than arriving.**
Things arrive by slowing down and leave by speeding up, in less time, usually by fading. Nothing moves at a constant speed except a progress that is really constant.

**5. Light does not bounce.**
Colour and opacity cross-fade and never overshoot. Only something with mass may overshoot, and in a tool the only thing with mass is what the hand throws; even then the overshoot is very small and subtle, unless the overshoot itself says a state (Edson, 2026-10-23: a plumb settling true may swing once). A hue changing (plain, busy, ok, warn, bad) is a fade, never a flash.

**6. Motion follows the hand.**
A tap is a cut with a small lift. A drag carries its own velocity and lands like a thing let go. The page answers the hand at once and lets the machine confirm later; it never animates ahead of the person and never moves something the person is holding.

**7. Nothing moves that the world did not move.**
A value changes when the machine changes it. A bar grows when the packets are sent. The face turns when the sun does. There is no idle loop, no pulse for company, no breathing for ambience, except where the one element is given that right.

**8. Construct, then rest.**
A page may build itself on arrival, in order, in under half a second, so the eye learns its order once. Then it holds still. A section that appears later arrives the same way, once. Nothing re-enters on a poll.

**9. Reduced motion is designed, not bolted on.**
When the system asks for less motion, travel becomes a fade and nothing else is lost: every confirmation, every state, every value stays. Motion is never the only way something is said.

**10. The one element.**
Every page is allowed, and encouraged, to break these rules for **one element**. It can be the hero, the thing the page is for, or the surprise, a thing nobody needed. It is elegant, evocative, spiritual: it moves at the rate of something real (breath, the sun, the machine, the beam, time) and it is legible at every frame. It never stands between him and the function, never delays an answer, and it yields the moment the hand or the machine needs the screen. Two such elements are zero.

## The line

One shape of the one element recurs across the tools, and Edson named it the win of this chapter (2026-10-23): **a hairline the page already has, lit at the right moment.** It began as raio's hairline and is copied, not reinvented:

- **While the machine works on something whose result cannot yet be seen** (the red framing the bed, the nozzle heating, the ghost computing a route, a burn file building), the line carries a running dash: `pathLength="1000"`, `stroke-dasharray 70 930`, one lap in 3 s, linear, a mechanism and not an easing. **The dash takes the hue code** (Edson, 2026-10-23): red only when the thing is hot or armed (the laser's red on the bed, the nozzle heating) or when something failed; **busy blue** when a machine is merely computing (a route, a file, a check); never a colour of its own.
- **When the work becomes measurable**, the same line fills with the progress (packets sent, layers laid), stepping when the machine reports and never ahead of it.
- **When the work is done**, the line rests green (ok: come and get it) for as long as the page needs him, then fades. If the work failed, it rests red (bad: stop and look).
- **The rest of the time it is a 1px rule**, the one the page had anyway: the drawing's frame, the board's edge, the rule under "now".

It is the page's one element, so nothing else loops. It runs only while the world is moving (principle 7). Reduced motion: the dash becomes a still red rule. Its CSS and SVG are in `studio/raio/board/index.html` (the hairline) and in the forno and trilha studies.

## The vocabulary

Six elements of the twenty-nine are motion (`elements.json`, transmuted into every `studio.css`). Two curves for travel, one for light; three durations:

| Element | Value | For |
|---|---|---|
| `--ease` | `cubic-bezier(0.25,0.1,0.25,1)` | light: colour, opacity, hover (the CSS `ease`) |
| `--ease-out` | `cubic-bezier(0.2,0,0,1)` | arrivals, things that come to rest |
| `--ease-in` | `cubic-bezier(0.3,0,1,1)` | leavings |
| `--t-quick` | `120ms` | the lift, a hue fading, a highlight moving |
| `--t` | `240ms` | a thing arriving or leaving |
| `--t-slow` | `480ms` | a page constructing, the face turning, a bar catching up |

The one element has no token; it has a reason, written in a comment beside it.

## The register of gestures

A tool does not pick curves; it picks gestures from this list. Each has one duration, one curve and a volume. A gesture not on the list is either added here (a decision) or it is the page's one element.

| Gesture | What | How | Volume |
|---|---|---|---|
| the lift | the hand pressed something | opacity .6 or scale .98 while pressed, `--t-quick`, `--ease` | silent, all day |
| the fade | a hue or a word changed | cross-fade, `--t-quick`, `--ease` | silent |
| the arrival | a section, a card, a result appears | opacity 0→1 and 6 px up, `--t`, `--ease-out` | low, a few times a day |
| the leaving | something is dismissed | opacity 1→0, 160 ms, `--ease-in`, no travel | low |
| the swap | one control becomes another in the same place (frame → pause) | leaving then arrival, never both at once | low |
| the catch-up | a bar or a count reaches a value the machine reported | width or number eases to it, `--t-slow`, `--ease-out`; numbers under 300 ms snap | medium, while something runs |
| the construction | the page on first load | arrivals in reading order, 40 ms apart, done within `--t-slow` | once per visit |
| the snap | a value the hand or a key set, or a value on first load | no motion: the bar, the count, the row jump; nothing in the world moved yet | silent |
| the re-flow | a filter or a sort: show where things went | only the things already on screen travel to their new place, `--t`, `--ease-out`; newcomers fade in without travel; more than ~160 moving = a cut | low |
| the stagger | the items of a list that opens | each item an arrival, 40 ms apart (the construction's rhythm) | low |
| the catch | the thing the hand threw lands | the landing mark overshoots to 1.2× and settles, 360 ms; the only mass on a page | low |
| the wait | the machine is working and has not answered | a sliding hairline or three dots in busy blue, running only while busy, stopping the frame it answers; the one loop allowed outside the one element, because the world is moving | while something runs |
| the turn | the face follows the sun | all colours, `--t-slow`, `--ease` | twice a day |
| the one | the page's own element | its own rate, its own reason | once, and it yields |

Under `prefers-reduced-motion`: every travel distance is 0, every duration becomes `--t-quick`, the one element stands still in its resting frame.

## Where motion does not go

- **Reading pages have no motion** (Edson, 2026-10-23). Not the lift, not the turn: `studio.css` cuts every transition and animation under `data-kind="reading"`. A reading page is paper.
- **The instrument** (the theremin, its own face) is not in this round. It belongs with the studio tools for many reasons; its motion is on the tools backlog.
- **Sound.** Several identities pair the one element with one sound. Backlog, without priority.

## How a page gets motion

A session writing a tool page does not invent motion; it picks from the register, which is already in the page's `studio.css` copy, and names its one element:

1. `python3 studio/jeitinho/transmute.py sync <the tool folder>` places `studio.css` and `motion.js` beside the page. `<script src="motion.js"></script>`.
2. The gestures are classes and six verbs: `.fade` on anything whose hue or word changes; `motion.show(el)` / `motion.hide(el)` for arrivals and leavings; `motion.swap(a, b)` when one control becomes another in the same place; `motion.become(el, fn)` when one thing changes kind in place; `motion.say(el, text)` for a word changing; `motion.construct(main)` once, on first load. `.bar` catches up by itself. Everything else on the page is still.
3. The one element carries the class `.one`, the page carries `data-one="<its name>"`, and the reason is a comment beside the code. One. If there is none, say so in the page's sentence.
4. `augury.py` asks the motion question with the other four: one `.one` with a reason, no idle loop outside it, nothing moving on a reading page.

The chapter is the rule; the register is the tool. Reading this page is not enough to write motion; the skill (`.claude/skills/jeitinho`) carries the same four steps so every session gets them.

## What this changes in the vows

Vow 9 reads, since 2026-10-23:

> **9. Feedback is a lift or a fade, never a flash.** Motion is spent on arrivals and on what the machine does; the everyday surface is still. Each page may break this for one element, and says why beside it.

One vow changed, none added. Four elements added, 29 of 30. The ceiling holds.

## The tools and their one element

Every tool reached its motion the same way: a study (a copy with a mock of its machine, the register applied, the candidates for its one element in a strip at the top), Edson's word, then the real page. The studies stay in `research/motion/studies/` as the place to see any motion in every state without waiting for a machine. The registry, one line per tool, is the thing to read before touching a page:

| Tool | Kind | The one element | Since |
|---|---|---|---|
| raio (the laser's board) | board | **hairline**: the drawing's frame carries the running red while the frame is on, fills with the progress while firing, rests green when done | 2026-10-23 |
| DtMF (the iPhone shutter) | instrument | **iris**: the shutter ring closes and reopens on the tap | 2026-10-23 |
| hub (Oraculo's wall, `wall.html` and the tools slip since 2026-10-23) | instrument | **lit**: the lamps are lit one by one on arrival, red first | 2026-10-23 |
| next (Oraculo's slip, her home page on :8888) | board | **the line** under the mini sprint's goal: grows on load with the hours already spent, ink up to now, warn where a step is past and not yet marked done by hand; rests green when every step is done | 2026-10-23 |
| the ear (the bell-push on Oraculo's slip, `index.html` first in the body) | instrument on the board | **wave** (Edson's word, 2026-10-24; decided 2026-10-25): his voice stands around the ring while the mic is open, lounge style (thin bars rooted on the ring, no mirror, the whole circle), grows from the ring in 240 ms, collapses into it in 480 ms; the ring's hairline runs the dash while the clip travels, green for a breath when she has it. The slip's second moving thing, on his word | 2026-10-25 |
| borogodo (the hunt's desk) | instrument | **tally**: a hairline of the week answered; sings green once at the last verdict | 2026-10-23 |
| prumo (the plumb line) | board | **year**: the bob at today advances with the real fraction of the year; the bars grow on load | 2026-10-23 |
| forno (the oven door) | board | **the line** on the Now card's frame: red dash while the printer heats, smooth fill while it prints, green when finished | 2026-10-23 |
| trilha (a board under a lamp) | instrument | **the line** on the board's edge: busy-blue dash while the machine works on the board, red on a failed check, green when the file is sent to raio | 2026-10-23 |
| biscoito (the light table) | instrument | **none**: the register only | 2026-10-23 |
| rabisco (a sheet of paper; folder `studio/rascunho`) | instrument | **handed**: once the session has the drawing, a faint copy of the sent sheet lifts and rises away, 520 ms; your sheet stays under your hand | 2026-10-23 |
| cravado 0.2 (a blackboard at the bench) | instrument | **chalk**: when the part lands, the strokes that became it fix from chalk to aurum once, 1.2 s, and stay ink | 2026-10-23 |
| deixa (the cue card under the lens) | instrument | **the line** on the card's lower hairline: red dash while the take is hot, fills busy-blue with the slices sent after the stop, rests green when the take is on the Mac, red if it never arrived | 2026-10-24 |
| capitu (the simulation bench) | instrument | **the line** on the stage's lower hairline: busy-blue dash while the engine solves what cannot yet be seen, fills with the progress, rests green a breath when every pose is solved, red on a failed pose (study pending in `research/motion/studies/capitu/`) | 2026-10-27 |
| clarisse (a sheet of paper with an editor's desk behind it) | instrument | **the line** under the editors' tabs: busy-blue dash while an editor reads, rests green a breath when her notes arrive, red if the reading failed | 2026-11-13 |
| estalo (the drawer of ideas not yet made) | instrument | **none**: the register only (the lift, the arrival of a card pulled by hand, the construction once; the arrows are a cut) | 2026-11-17 |
| the codex, every reading page | reading | none: reading pages have no motion | |
| the instrument | instrument | backlog | |
| a new tool | | its study first, then its line here | |

A tool server that serves only named files needs one route for `/motion.js` beside its `studio.css` route (forno, trilha and biscoito have it); a restart goes through Oraculo, `POST :8888/restart?id=<tool>`.

## Sources and the decision log

- `research/motion/` · 437 identities, systems and libraries, playable, with two readings (IX, XIII). Edson's pick: Emil Kowalski, *You Don't Need Animations*, which put frequency first.
- `research/motion/QUESTIONS.md` · the seventeen questions and Edson's answers in three rounds (2026-10-23), the log of every decision above.
- `research/motion/studies/` · the eight studies and their notes (`STUDY.md` each; the README lists them).
