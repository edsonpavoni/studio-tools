# capitu · LIVE (2026-10-28 → 29)

*What it is, the rules it keeps, where it lives, how it is tested. Built the night of 28–29 October with Edson, reviewed round after round with trilha (the core's owner) until two rounds in a row found nothing. LOG.md has the dated story.*

## What it is
The top bar carries **SIM · LIVE**. **SIM** is the bench of the simulation (everything in README.md). **LIVE** connects the same page to the built sculpture: the views read the real drums and move them, and the stage keeps drawing the simulation for the pose you are setting.

**live hardware** (the desk) from top to bottom: the device (GIM bench, how it is connected, who holds the motors) with its **Link** and **ARM** buttons · settle · release · hand back · three go-to sliders **A, B and A + B** (each with a number, nudges, ticks for where the drum is and where it was sent, a *go to* button; the send mode *on go · on release · follow* and the shared range above them) · the **current cap** · the tabs **jog** (speed) · **motion** (bounce) · **path** · **setup** (modes, the angle window) · the board's log.

In LIVE the parts hold four views (the menu of each part lists them first; SIM's menu does not list them): **live keyframes** (timelines for the two drums: REC, keys, ease linear · in · out · in/out, play) · **live plot** (what the board reported, over the past X time or one run) · **live hardware** (the desk: link, take, jog, bounce, paths, caps, settle, release, hand back) · **live readouts** (the values as the firmware reports them). The row above the stage holds the **timelines** (SIM: the presets). The shell's own timeline holds the keys as red lines, and the stage solves the simulation from them.

## Starting a LIVE session (until Oraculo runs the bridge)
1. Power: 15 V first, then the XIAO (USB or Wi-Fi). 2. The bridge (it serves ws :8886 and wss :8887), from the `0000 AI` folder: `~/.venvs/gimlink/bin/python artworks/sunrise-sunset/band-bench/core-gim/bench/gimlink_bridge.py` (it picks USB when the cable is in, else Wi-Fi). 3. capitu → **LIVE** (the word goes green) → link **GimLink** → **take & arm** → **settle** if it says zero lost → play. The piece stays paused after a session until a wall command. The page says all of this where it says "no GimLink at :8886".

## The rules (Edson's, in the order they were given)
- **Nothing moves unless the motors are armed** (*take & arm*); the page is locked at every load, every switch of mode or link. Tests with the real board only with Edson's word.
- **STOP is stop**: top bar, right of SIM / LIVE, shown while a connection is active, never locked, **Esc** is the same. It stops the motion and **holds** the drums (the wall bridge's `pause`, GimLink's `hold all`). Letting go is a separate **release** button. The core's own `stop` (release, for anyone) is the core's emergency, never what STOP sends.
- **Leaving LIVE stops** (runs and timelines halt, the drums hold) before the page lets go. **Unlink** (a button in live hardware) holds, drops the link, reads and commands nothing until *link*.
- **Lock is a local gate**, not a `give`: the core keeps the owner and holds. **Hand back** (`give`) is its own button, labelled as the one that may move the drums (the piece takes over).
- **The LIVE word says the link by colour** (the hue code): plain unlinked · busy connecting · warn no connection or *orphaned* (the owner was lost: take again) · ok connected · bad zero lost or a drum flagged. Its tooltip says why. There is no live strip any more.
- **Every angle the page sends is held to the angle window** (`live-window.js`): both drums **[−70, +35] payout degrees** (trilha's provisional box: core A −70…35, core B −35…70, with core B = −payout B; −70 is a real wall for the strips), intersected with the core's own envelope from GimLink's welcome. Jog, bounce, paths, sweep, swing, keys, the head, the keyframe player.
- **No motion while the core settles** (a move during a settle re-engaged the motor and the zero landed where it was held): `settling()` refuses goto / home / play / path streaming.
- **A guard trip, a lost zero, a released drum, silence from the core (2.5 s), a closed socket, a lost clock sync, a lost arm** all stop runs and timelines by themselves.

## Units: payout degrees in the page, core degrees on the wire
The page speaks the wall bridge's **payout degrees** everywhere. GimLink's core degrees are `payout × (A +1, B −1)`: **B changes sign in `live.js` (glSend, glPath, the state frame) and nowhere else.** Direction is confirmed (ss + Edson, Oct 28 23:16): core "+" is CW seen from the front for both motors. The map from payout to the sim's absolute degrees is `sim = sign × payout + offset` per drum (default A −1 / 44.3, B +1 / −44.3, v3's sliders; in core terms both signs are −, offset = the rest pose). **Re-measure the rest with the band on.**

## The link (the wall bridge is retired from the UI, 2026-10-29)
GimLink is the only link in the UI. The wall bridge code stays (reachable by opening the page with `?tr=bridge`, which the test `live-wall.cjs` does) and its piece-only controls (sweep, swing, film, loop, real, nights, soft, zero, hold cap) are no longer on the desk. The table is kept for what the two do:

| | GimLink (default) | wall bridge |
|---|---|---|
| address | `ws://<host>:8886/gimlink` from an http page, `wss://<host>:8887/gimlink` from an https page (trilha's `gimlink_bridge.py`, USB or Wi-Fi to the board, transparent; wss uses the studio certificate) | `http://<host>:8824` (ss's `server.py gim`) |
| moves | `goto` and the **`path`** stream: the keyframe curve, 0.1–0.9 s ahead in core time (clock from `ping`/`pong`), 40 ms apart, refilled every 100 ms from a worker's timer, fractional degrees, signed feed-forward speed | `goto N` whole degrees, 5 Hz for a timeline |
| ownership | `take` (arm) · `give` (hand back) · the owner is judged silent after 2 s (a 1 s ping on a worker's timer is the keepalive) · an owner lost = **orphaned**: the drums hold and the piece stays paused until a take | none |
| piece programs (film, loop, real, nights, sweep, swing, soft, zero) | not on GimLink | available (legacy) |
| a wall `pause` / `release` or the board's BOOT button | always wins: the owner is dropped with a reason (`taken back by the wall`), shown | — |

## Files
```
live.js            the links, the commands, the runs, the keyframe player, arm / hand back / settle, LIVE's status, the GimLink client
live-window.js     the angle window (WIN, ENV, winOf, clampDeg)
live-keys.js       the keyframe timelines (KEYS), sample(), the payout → sim map
modules/           hardware.js (live hardware) · livekeys.js · liveplot.js · livereads.js
app.js             the shell's LIVE parts: SIM / LIVE and its parts, the STOP button, the LIVE word's colour, the timelines row, the keys on the shell's timeline, the sim solved from the keys, window.__live (read-only, for tests)
tests/             live-fake.cjs · live-wall.cjs (no motor, headless) · live-board.cjs (the real board, guarded) · live-harness.cjs · live.sh
```
`ctx.hw` (what the modules may touch) is documented at the end of MODULES.md.

## Tests
`tests/live.sh` runs the no-motor tests (a fake GimLink core, a fake wall bridge, headless Chromium from `~/grants/scrapers`). `CAPITU_BOARD_OK=1 node studio/capitu/tests/live-board.cjs` **moves the real motors** a few degrees (Edson at the mechanism, the board free, ss and trilha told): 16 checks, 16/16 on 2026-10-29 (jog steady-state error 0.07–0.40°, a 6 s timeline tracked within 1.9°, STOP held, unlink / link). trilha's reference client is `core-gim/bench/gimlink_mock.py`.

## Not done
- **Timelines and movements live in the browser** (localStorage); where they should live (a file per sim, so SIM can check them) is open. So is the per-sim **`live` block** in sim.json (bridge, motors, the angle map), which would let the next sculpture plug in the same way.
- The speed of a hidden tab's stream is not measured; the keepalive and the path timer run on a worker's timer, which should hold.
- The paper's two loose hex colours in `index.html` (`#4a4845`, `#f5f2eb`) are rabisco's paper by day; jeitinho's audit lists them.
- `owner_idle_s` (how long the piece waits before taking over after capitu is gone) is 0 = never; revisit before ship (trilha / Edson).
