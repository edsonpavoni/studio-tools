# PLAN-VOICE: the ears and the voice, second pass

**What is this thing?** The plan for the voice side of Oraculo, written 2026-10-24 04:00 after reading everything built for her (`Oraculo.swift`, `../voice/`), the ears' log (419 lines since 2026-10-19), her app log, the inbox, the rejected audio and the oracle session's transcript (1,302 messages, 29 voice lines, 118 spoken lines). Three complaints from Edson: *she records when I did not ask*, *she talks on top of me*, *she is slow*. **Built 2026-10-24 05:10** (Edson: "lets build, and not buy"): steps 0–4 and the step 6 logger went live. **Step 1 failed in the field**: on this Mac the stem press arrives as `play`/`pause`, never `toggle` (05:12–05:20), so the clean filter was impossible. **16:30, Edson's decision: the AirPods are out; step 5 is the button.** A floating button with her sigil, bottom right of her page, click = record, click = send (README › The ear). The quiet stops stay as guards; the numbers are in `ears.json`. **17:30:** the device's own mic (iPhone with its AirPods, iPad) over the https door on :8889, a live wave around the button, the studio's one certificate under `oraculo/certs/` (README › The ear, The certificate). Companion: `PLAN-ONE-RUNNER.md`, `../voice/BACKLOG.md`.

## What the logs say

**29 voice lines reached her. 10 of them were not Edson talking to her.**

| When | What she received | What it was |
|---|---|---|
| Oct 20 01:50, 06:33 · Oct 21 01:00 · Oct 22 07:45, 08:24, 19:18 · Oct 23 23:35 · Oct 24 03:36 | *(recording hit the 15-minute limit)* "Thank you for watching", "Takk for at du så med", a Lula debate in Portuguese, "Welcome to my channel" | A recording nobody started, at bedtime or while the room had a TV on. Whisper invents subtitles over silence. |
| Oct 21 22:01 · Oct 23 17:39 | Korean news sign-off; "Yayuozuke bills? Aren't we born together?" | The Mac's mic heard a room, not him. |
| Oct 24 02:33 | "It's honey. In seconds, the three loops sink back under the disc…" | **Her own sentence**, spoken 15 s earlier (🔊 02:33:09 "There it is, honey. In thirteen seconds the three loops sink back under the disc…"), recorded from the Mac's speakers and sent back to her. |

**The cause is one line of code, and it explains all three rows.** `startEars()` wires three remote commands to the same `toggle()`: `togglePlayPause`, `play` **and `pause`**. The stem press arrives as *toggle*. But macOS also sends **`pause` when an AirPod leaves the ear and `play` when it goes back** (automatic ear detection), and the same pair when the AirPods switch to the iPhone. So:

- Edson takes the AirPods out to sleep or to watch TV → `pause` → **a recording starts** → nobody presses again → 15 minutes of room → Whisper's "Thank you for watching" lands in her inbox. Every one of the eight limit recordings sits at a bedtime or a TV hour.
- He takes one AirPod out while she is talking → `pause` → recording starts → her voice reroutes to the Mac's speakers mid-sentence → the Mac's mic records the rest of her sentence → he puts the AirPod back → `play` → sent. The 02:33 echo starts exactly mid-sentence.
- Adjusting an AirPod, or the iPhone taking them for a second, gives `pause`+`play` within a second: the log has **24 "double" events** (two `recording` lines in the same second, then `Cannot Record` or a 0-second take). These are the taps he never felt he made.

Nothing in the log says which command fired; the three share one log word. That is the first thing to fix: log the command by name, then count only `toggle`.

**The second cause of "talks on top of me" is the voice script.** `oracle_say.py` knows nothing about the ears: it speaks whenever a 🔊 line lands, recording or not, and queues overlapping lines behind a lock, so a line can come out minutes late. Her instructions ask for a 🔊 answer to every voice line; on Oct 24 she produced three spoken replies in 36 s (02:32:33, 02:32:53, 02:33:09).

**Response time, measured.** From the second press to her first spoken word:

| Leg | Measured | Note |
|---|---|---|
| stop → transcript delivered | 3–10 s | Whisper large-v3 itself: 1.2 s on a short take (model load included), 0.7 s warm. The rest is Python start, ffmpeg's silence scan, the m4a. |
| delivered → her first text | 1–10 s normally; 25–81 s when she is mid-work | The session thinks and often runs tools before answering. |
| her text → first word in the ear | ~2 s, then sentence by sentence | Voicebox, Qwen 0.6B. Already streamed. |

Typical: 10–20 s. Worst seen: 81 s. The transcription is not the bottleneck; her habit of working before speaking is, and the missing signal that the line *arrived* makes every second feel longer.

**Confidence.** Today there are two sounds, Tink (recording) and Pop (stopped), close cousins, and no sound at all for "she has it". The menu's sigil turns blue while recording, but he is not looking at the menu bar while he makes. A 15-minute take announces itself with nothing.

**Left or right AirPod: no.** The stem press reaches the Mac as one media command (play/pause) with no side in it; no public API on macOS or iOS says which bud was pressed. Press-and-hold is per side, but the AirPods consume it themselves (Siri or noise control) and never forward it. The only per-bud signal an app can read is in-ear state, through undocumented Bluetooth UUIDs. So the activation has to be made unmistakable another way.

## The plan

Five steps, in order. Each one is small, testable from the log, and reversible. One rebuild of the app (step 1); after it, everything in the ears is tuned from a file.

**Step 0: a stable signing identity (prep, done).** Every rebuild re-asked the three grants (Dropbox, microphone, camera) because an ad-hoc signature is a new identity each time. A self-signed *Oraculo Signing* certificate now sits in its own keychain (`~/Library/Keychains/oraculo-sign.keychain-db`); signed with it, the app's designated requirement is the same after every rebuild, so TCC keeps the grants. `install.sh` would use it when present, ad-hoc otherwise. Verified by signing a test binary; the TCC side is verified on the second rebuild. Costs one last round of three prompts.

**Step 1: what is a press.** The ears log every remote command by name (`press (toggle)`, `pause command ignored (ear detection…)`). Only `toggle` counts; `play`/`pause` stay registered so macOS believes they were handled, but do nothing. Two commands inside 700 ms are one press. A new file **`ears.json`** beside `tools.json` holds these choices and the numbers below; the app re-reads it within 5 s, no rebuild. *Known:* works when the first morning of logs shows `press (toggle)` for each real press and `pause/play … ignored` when an AirPod comes out. *Risk:* if a press ever arrives as `play`/`pause` instead of `toggle`, the ears go deaf until `"press": ["toggle","play","pause"]` is put back in `ears.json`: a 5-second fix, and the log says so.

**Step 2: she never talks on top of him.** While the mic is open, Oraculo keeps a flag file (`~/.cache/oracle_ears_recording`). `oracle_say.py` holds every sentence while the flag exists and continues when he has sent; a press while she talks kills the current sentence and drops the rest of that line (he pressed to speak, not to listen). A line that waits more than 90 s for its turn, not counting his recording time, is dropped and logged, so nothing stale comes out minutes later. In her instructions (`~/.claude/agents/MsCurator.md`): one short 🔊 line per answer, never three in a minute; a voice line that reads like her own last sentence is an echo and gets no reply.

**Step 3: confidence in the ear.** Three sounds in a fixed order, plus one for failure: **Tink** = recording · **Pop** = stopped · **Glass** = the line reached her (played by the transcriber when the socket accepts it) · **Basso** = it did not. While recording, a soft **Purr** every 30 s at a quarter volume: an open mic is never a surprise, and a runaway take is heard within half a minute. The mic's level (already in the capture connection, no new audio path) gives two stops: **no voice in the first 25 s → cancelled quietly** (Funk, audio kept under `novoice_`); **45 s of silence after voice → stopped and sent** (Pop, then Glass). The 15-minute limit stays as the last backstop. Each take ends with one log line: seconds, peak level, voice heard or not, so the thresholds can be read off real takes before they are trusted. The menu line says "Recording, 37 s. Press again to send."

**Step 4: response time.** First the rule, then the machine. The rule, in her instructions: when a `[voice …]` line arrives, her very first output is one short 🔊 line, before any tool call; the full answer follows when the work is done. The machine, only if the log still shows it matters after steps 1–3: one timeline line per take (press → stop → delivered → first word) so the legs can be compared, then a resident transcriber or `whisper-large-v3-turbo` if the 3–10 s leg is what remains. The 1.2 s measurement says the model is not the problem today.

**Step 5: a second door (to decide).** The stem press, fixed, stays the main door. Three options for a second one, not exclusive:

- **iPhone, hold to talk.** DtMF already has a hold gesture on the sigil (a clip). A sibling page, or a second gesture on the same page: hold = the iPhone's mic records, release = sent to the oracle session through the same socket. The mic is at his mouth instead of across the room (the two "room" rows above disappear), the finger on the glass is the whole state (no doubt whether it is recording), the Mac speakers never get into the take. Cost: a phone in the hand.
- **"Hey Oracle" wake word.** Planned in `../voice/BACKLOG.md` (openWakeWord, Silero turn-end). Hands free, no press at all; a weekend of work and a few days of shadow mode.
- **The AirPods' own mic while recording.** The Mac would switch the AirPods to the headset profile for the length of the take (music quality drops only while he talks, which is the one moment it does not matter) and back after. His voice would be at his mouth wherever he stands. Cost: a one-second click at start and end, and the echo guard matters more.

## The earbuds question (Edson, 04:46): Soundcore P31i or P42i?

Both have **wearing detection** too (Soundcore's own spec FAQ for the P42i; the P31i has the same auto-pause), so on their own they would not stop the unwanted recordings: the cure is step 1, whatever the buds. What they add and what they cost:

| | AirPods Pro 2 (now) | Soundcore P31i | Soundcore P42i |
|---|---|---|---|
| Buds, ANC on / off | ~5.5 / 6 h | 8 / 10 h | 8.5 / 12 h (a reviewer measured 7–7.5 h) |
| With the case | 30 h | 40 / 50 h | 40 / 56 h |
| 10-min charge | ~1 h | 3.5 h | 3.5 h |
| Left ≠ right | no | **yes**: the app maps single tap per side (e.g. right = play/pause, left = volume or an in-bud mode) | same |
| Press | force sensor on the stem, hard to trigger by accident | capacitive touch, a reviewer flags accidental taps until remapped | capacitive touch |
| Mac ↔ iPhone | Apple automatic switching | multipoint, two devices at once | multipoint |
| Price | — | lower | $70–80 |

Two things to know before buying:

- **The press may not arrive as `toggle`.** Apple's buds speak Apple's protocol and the stem press lands as one clean `toggle`. Third-party buds use Bluetooth AVRCP, which has separate PLAY and PAUSE codes; since Oraculo always reports "playing", a Soundcore tap may arrive as `pause` every time, the same word as wearing detection. Then step 1 cannot tell a tap from an ear leaving, and the only guard is turning wearing detection off in the Soundcore app (the toggle is in the app for other Soundcore models; not confirmed for these two). Step 1's log by command name answers this in one minute of wearing them.
- **The battery drain may be partly ours.** To receive the stem press, Oraculo plays an inaudible loop all day, so the AirPods are *streaming* every minute they are in the ear, which costs about what music costs. Idle-but-connected buds last far longer. **Step 6, before any purchase: two hours with the loop on, two hours with it off, same ANC, battery read from `system_profiler` at the edges.** If the loop is the drain, the fix is a lighter claim (a burst when needed, not a stream), and it pays for any buds.

What the AirPods give that the Soundcores do not: the head-gesture idea in the backlog (nod = yes, needs AirPods Pro), Find My, the better call mics, and the one-command `toggle`. Nothing in steps 1–5 depends on which buds he wears.

## What Edson does to test (after step 1)

Press once, say a sentence, press again: the log should read `press (toggle)` · `recording` · `voice at 1 s` · `press (toggle)` · `stopped after N s, peak −28 dB, voice heard` · `post: sent` and the ear should hear Tink, Pop, Glass. Take one AirPod out and put it back: the log should read `pause command ignored` · `play command ignored` and the ear nothing. Let the iPhone take the AirPods for a call: same two lines. Press and say nothing: Tink, then Funk at 25 s, `novoice_` audio in the rejected folder. Press, talk, and forget the second press: Purr every 30 s, then Pop and Glass 45 s after the last word.

## Decisions for Edson

1. Step 5: which second door, if any, and when: iPhone hold-to-talk, wake word, AirPods mic.
2. The quiet stops: 25 s no-voice cancel and 45 s silence stop. Too short for the long thinking messages (the 4-minute takes of Oct 20 had pauses), or right? Both are numbers in `ears.json`.
3. The heartbeat: Purr every 30 s while recording, or only the sounds at the edges.
4. Her answer-first rule: one short line before the work, always, or only when he asks a question.
5. Step 0's certificate stays (and one more round of three prompts at the next install), or is removed and every rebuild keeps asking.

## Drafts

Written 2026-10-24 04:13, reverted from Dropbox at 04:15 on Edson's word ("do not implement anything yet"), kept in `drafts-voice/` beside this plan for the day we decide (nothing there runs): `Oraculo.swift` (compiles; steps 1–3 in the ears block, the menu line), `ears.json`, `install.sh` (step 0), `ears_transcribe.py` (Glass and Basso), `oracle_say.py` (step 2), `MsCurator.md` (steps 2 and 4 rules). Nothing in them has run against a microphone yet.
