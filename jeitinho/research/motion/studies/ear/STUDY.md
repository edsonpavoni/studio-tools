# the ear · study

**The page:** the study lives in Oraculo's own folder, not here, because it needs her https door for the device's microphone: **https://edsons-macbook-pro.local:8889/ear-study.html** (on the Mac also http://edsons-macbook-pro.local:8888/ear-study.html, where the mic works too because localhost is a secure origin). Source: `studio/oraculo/ear-study.html`. Made 2026-10-25 after Edson's first try on the iPhone showed no wave and the hint text running over the slip's words.

**The sentence.** The ear is a bell-push by the door with her sigil on it: press, speak, press again. While it listens, his own voice stands around the ring; while the clip travels, the ring's hairline runs; when she has it, the ring is green for a breath.

**What was wrong on the phone, 2026-10-25 00:11.** The screenshot was the http page (:8888) on the iPhone. On plain http Safari has no `getUserMedia`, so the page took the Mac road: the Mac's mic recorded through the app and the page had no audio to draw. The hint said so, badly: one uppercase line, `white-space:nowrap`, running off the left edge over the list. Two fixes went to the real page the same night: the word sits on its own black, wraps, and reads `mac mic · tap for https` (a tap opens the :8889 page); the list on a phone gets 128 px of room under it so the last rows scroll past the ear. The Home Screen address for the phone and the iPad is the https one.

## The gestures (the register)

| Moment | Gesture |
|---|---|
| the tap | the lift: 2 px down, `--t-quick` |
| the mic opens | ring and sigil turn busy (`--t`), a black disc of 200 px arrives under the wave so the slip's words never show through the bars, the wave grows from the ring in 240 ms (ease-out) |
| listening | the wave, at the rate of his voice; the seconds above the ring, busy, tabular |
| the second tap | the wave collapses into the ring in 480 ms (ease-in) while the last spectrum decays; the word says *sending* |
| sending | **the line** on the ring: the hairline carries a running dash, busy blue, one lap in 3 s, linear (raio's mechanism) |
| heard | the dash closes into a full green ring, the sigil green, the word *heard*, six seconds, then plain |
| dropped | warn ring, the reason as the word, eight seconds |
| down | bad ring, *oraculo is not running* |

## The candidates for the wave (the strip switches them, `?wave=`)

- **bars** · 72 hairline bars, mirrored left and right, low notes at the top. The reference Edson sent (radial spectrum). Reads as sound at any size; the densest.
- **thick** · 36 bars of 4 px with round caps, a 3 px gap from the ring. The same reading, calmer, the one that looks most like the reference image.
- **ring** · one closed curve whose radius follows the spectrum, smoothed across neighbours. The quietest; a breathing outline rather than a meter. Less legible as "it hears you" at a glance.
- **ripple** · hairline rings born at the ring when the voice is loud, expanding and fading in 1.1 s, at most eight. Sonar-like; shows loudness, not timbre. Quiet when he pauses, which is honest.

The source: **pretend** (formants on a sawtooth, syllables at 3.8 Hz, phrases of 2.5 s with a breath, silent to the room) or **mic** (the device's own, only on https). Scenes: idle · recording · sending · heard · dropped · down.

## Decided (2026-10-25, 00:28 to 01:19)

Edson's word, in order: the seconds centred on the ring and higher; the ring smaller (96 → 80 → 64 px) with more room (24 px from the edges); the waves real, not symmetrical (no mirror; the ring candidate became the waveform itself bent into a circle); a fifth candidate after cssscript's *minimal audio visualizer*, lounge style, the gap closed and the button's line gone while it is on. **Lounge is the one** ("perfect. Please implement."). The real page has it since 02:03: the halo, the bars that are the ring, the collapse into the ring, the dash while sending, green for a breath. Verified in the pane: a take runs recording → sending → the transcriber's verdict ("nothing was heard" on a silent pane mic) with no console errors.

## Questions for Edson (before the decision)

1. Which wave: bars, thick, ring or ripple? (My pick: thick, it is the reference and reads at arm's length.)
2. Should the seconds stay above the ring, or is the moving wave enough and the word appears only when something needs reading (sending, heard, a drop)?
3. On a phone on http, should the ear hop to https by itself on the first tap instead of showing the hint? (It costs one page load once; after that the Home Screen icon points at :8889 and the question vanishes.)

## Verified

Chromium in the Superset pane, 783 px wide: all four candidates draw with the pretended voice; the take runs idle → recording → sending (dash) → heard (green, 6 s) → idle with no console errors; the halo hides the list under the wave; the word wraps on its own black. Not yet seen on the iPhone or the iPad; the page is there to be opened. Augury: 0 loose hex, one 22 px size (the mock advice, copied from her slip), ≥44 px under a finger; the dash loop is the line, it runs only while sending.
