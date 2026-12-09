# capitu · backlog

*Open work, newest decisions first. A session picks from here; what is done moves to LOG.md with its date.*

## Presets · after slice one (built 2026-10-27 15:20, LOG.md)
- A presets row for two presets side by side (the stage split) belongs to slice two's *two versions side by side*.
- Presets across sims (send a preset to another sim with the same parameters) when it is asked for.
- The ✦/+ glyph: the approved *new* glyph + the word stands in; a preset glyph would go through the glyph case (jeitinho) first.

## Slice two · study
- Two versions side by side (the stage split, or two readouts columns), the difference in numbers.
- A material pinned to a bought roll on cravado's shelf (`studio:bronze-strip-0254`), its numbers read from the part, `from: pinned`.
- `report.json` written by a run (the Node batch, `tests/engine.mjs` is the seed of it): checks, peaks, verdict line, the four stamps.
- A sensitivity sweep module: vary t, L, gap a little, say which moves the crown and the night stress most (s/s tech's ask; pylinkage's tolerance test).
- The snap margin: the lowest eigenvalue of the energy at each frame, "how far from flipping" (ElasticRods; s/s tech's ask).
- Named notes on a version (today a fork says "from v1, on the bench"; a word from Edson should be able to replace it from the bar).

## Later · the hardware (Edson, 2026-10-27 04:31: "this tool should be able to have a module to control the actual hardware, monitor and log its movements. Not now though.")
- A module that drives the real piece from the bench: the drums follow the playhead or a choreography, with the motors' limits as the shell's limits.
- A module that watches it: the wall's angles, current and temperature live beside the simulated frame (ribbon-2d v3's *live from the wall* and `tools/control/` on :8823 are the ancestors: UDP to the drums, `duo.log`, `vitals.py`).
- A log of every movement sent and every reading back, dated, in the sim's folder, so a run on the wall is a record like a run on the bench.
- The same contract: the hardware is an input and an output of a sim, with its own `from` (`measured on the wall`), never a second truth.

## Slice three · build
- *Stale*, named: compare the stamps (engine, inputs, params, ledger) with the live files; warn with the reason; never re-run silently.
- Sizes from cravado's ledger read live (`fact:` and `part:` resolved through :8874); a measurement that changed marks the run stale and names the fact.
- cravado's line per sim ("contact-orbit2 · 5 ✓ · 1 ✗ stress at night") that opens capitu. Nothing wired until Edson says.
- The stress painted along the strip (Origami Simulator's strain map) once the adapter carries curvature per point.
- Choreography as a function with named poses (micds, the monitor wall) instead of 3,628 rows, with the phases for free.

## The engine
- arch.js as an ES module for the browser and Node, by the s/s tech session, with its six dependants moved in the same step; the regression gate `node calc/orbit2-roots.js` must print PASS. Until then the worker imports it as a classic script through `/file/`.
- Contact resolved (imc-der's implicit contact), not only settled: torque is approximate while strips touch.
- Crossings are not tested for contact sets (the batch skips them too); the overlap line guards it. A real test needs a cheaper crossing than O(n²) per pair per frame.

## LIVE (2026-10-29; LIVE.md has the rules and what is done)
- The per-sim `live` block in sim.json (the link, the motors and their ids, the angle map) so the next sculpture plugs in the same way; today the map and the link are browser storage and constants in `live.js`.
- Where timelines and saved movements live: a file per sim, so SIM can check a timeline afterwards (the stress and crossings of the poses the keys ask for) and a preset can carry one.
- A recorder that survives a page reload (the bridge's disk log is one line a second; trilha's bridge could write the owner's 20–50 Hz stream).
- A "step from the sim" for paths and keys (the sim's pose through the map into payout degrees), once the rest is re-measured with the band on.
- The hidden-tab test with the real board (the keepalive and the path timer run on a worker's timer; not measured).
- `owner_idle_s` and the show's speed ceiling are Edson's and trilha's; the angle window is provisional until the band is on (settle × 3).
- jeitinho: a *rewind* glyph (the keyframes view wears the approved *back* arrow); the paper's two loose hex colours.

## The shell
- The motion study page for the line in `studio/jeitinho/research/motion/studies/capitu/` (the registry row is in MOTION.md; the jeitinho session was not reachable on Oct 27).
- The sigil as the 512 px download (today the 200 px preview from the icon page).
- The chat door from the page (`POST /api/chat`) has no control yet on the page itself; rabisco's send covers it. A text line from the bar may come later.
- The page's language: English only (as cravado decided until asked).
- Oraculo starts capitu from login (registered in tools.json); `serve.sh` is for a session that wants it now. Check the runner adopts a server already on :8885 rather than fighting it.

## Known limits (said, not hidden)
- The crown check judges the day's lowest crown, as the batch does; the plot shows the whole curve.
- The hidden margin is 10 mm here (v3's); the batch used 0.5. One home for a limit is the contract's rule; the batch's own number is its own.
- Safari cannot photograph HTML: the capture box takes the canvases (stage, timeline, plots), never the words.
