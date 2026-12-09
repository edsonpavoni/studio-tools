# Prompt · capitu SIM / LIVE

*Written by the capitu session, 2026-10-28, for a new session that works with Edson on this update. Paste everything below the line.*

---

You are working with Edson on **capitu**, his simulation bench for kinetic sculptures: `studio/capitu/` in the Dropbox checkout `/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/` (Superset worktrees are empty, edit there by absolute path). Page: http://edsons-macbook-pro.local:8885. Start by reading `studio/capitu/README.md`, `CONTRACT.md`, `PLAN.md`, `LOG.md` (last entries) and the memory file `capitu-tool.md`.

## The goal (Edson, 2026-10-28, verbatim)
"this tool need to be able to 1 simulate a kinetic sculpture, and 2 run a kinetic sculpture when it's build so I can polish the moviment, test possible moviments, etc. … It will start by putting at the top bar 2 buttons (SIM / LIVE) when Live, it will connect with the real sculpture mechanism so I can actually move the motors in that mechanism."

So capitu becomes both:
1. **SIM**, which is what exists today: a sim's parameters, a choreography (rows `[t, A, B]` in absolute drum degrees, with phases), and an engine that solves every frame, plus readouts and checks.
2. **LIVE**, which is new: the same sim page, connected to the built sculpture. Edson moves the real motors, plays a choreography on the mechanism, polishes the movement and tries new ones, and keeps the ones he likes.

## First step
Put **SIM / LIVE** buttons in the top bar (`index.html` + `app.js`). In LIVE, the page connects to the real mechanism, shows the motors' real angles, and lets Edson move them. Build the first slice small, show it to him, then grow it from his reactions. Tools are toys first, never gates (memory: tools-play-first-not-cravado-1).

## The real mechanism today (Sunrise/Sunset v5, `artworks/sunrise-sunset/band-bench/`)
- **Hardware:** two Steadywin GIM4305-10 motors on CAN, driven by an XIAO ESP32-S3 (`gim.local`). Bench sheet: `BENCH-WED-2026-10-28.md`. It may not be fully running yet, so ask Edson what state it is in.
- **Firmware:**
  - `piece-gim/` is the piece's behaviour, **owned by the ss session (s/s tech)**.
  - It sits on `core-gim/lib/GimCore`, **owned by trilha**.
  - **Never edit either.** Ask the owners for firmware changes through SendMessage; ListAgents shows who is live.
  - Commands, all in payout degrees, with `a ` / `b ` in front for one drum: `pause, resume, home, zero, goto N, swing N, speed N, cap N, holdcap N, soft, hold, release, sweep N, film, loop, real, normal, nights, hello`.
  - Motion streams through `GimMotor::follow(deg, rate)`.
- **Transport today:** the wall server `artworks/sunrise-sunset/tools/control/server.py gim` on :8824:
  - `GET /cmd?c=…` sends UDP 5517 to the board;
  - `GET /status` returns JSON with the angles, mA and state word, CORS open;
  - the board's log arrives on UDP 5516.
  - That's the obvious first bridge: capitu's LIVE can talk to :8824 rather than to the board directly. Read `server.py` first.
- **The sim that matches this build:** `artworks/sunrise-sunset/band-bench/sims/v5-disc480/`:
  - 940/920/900/880/860 strips on CHOREOGRAPHY-3-940, cross-checked with ss;
  - its choreography uses the same absolute angles the firmware plays.
- **Angle conventions** differ between the sim and the firmware:
  - the sim uses absolute degrees, counter-clockwise positive, 0 = mouths level and pointing outward;
  - the firmware uses payout degrees, and DIR_A / DIR_B are not yet confirmed on the GIMs.
  - Settle the mapping with ss before anything moves. A wrong sign winds a strip the wrong way.

## Questions to settle with Edson, one at a time (memory: interview-one-question-at-a-time)
- **What LIVE does:**
  - **jog:** drag a drum to an angle;
  - **play:** a choreography from capitu on the mechanism;
  - **record:** a movement he makes by hand or by dragging, as a new choreography;
  - **ghost:** the sim's predicted strips drawn over the live angles.
- **What protects the strips:**
  - the sim knows the stress, crossings and night hiding of every pose;
  - should LIVE preview a move in SIM before sending it, warn, or just go?
  - Edson's style is play, not gate, so ask him rather than assuming.
- **Is it generic?** capitu is meant for any kinetic sculpture. Should the mechanism connection be a per-sim file (like `engine`, e.g. a `live` block in sim.json naming the bridge, the motors and the angle mapping), so the next sculpture plugs in the same way?
- **Where polished movements live:** as new choreography files and presets in the sim, so SIM can check them afterwards.

## House rules
- **Links:** give bare `http://edsons-macbook-pro.local:<port>` links, never localhost. **Never open panes or tabs for Edson**; he opens the links himself.
- **Pages:** HTML is served locally, never as Claude artifacts. Load the `jeitinho` skill before restyling any part of the page. capitu's motion element is in `studio/jeitinho/MOTION.md`.
- **Commands:** give Edson bare commands, with no leading "!".
- **Agents:** Agent calls use model opus.
- **Tests:** keep `zsh studio/capitu/tests/run.sh` green. Don't run `tests/presets.cjs` on a sim Edson is using, because it rewrites presets.
- **Logs:** write LOG.md entries and the sim's NOTES.md as you go, and render them with `studio/jeitinho/render.py`.
- **The capitu session** (the one that wrote this prompt) owns the engines: `engines/ribbon-stack.js`, and `engines/plate-frame.py`, which isn't on the page yet. Coordinate with it on anything that touches the solve or the frame contract.
- **Motors:** they move only when Edson is at the mechanism and says so.
