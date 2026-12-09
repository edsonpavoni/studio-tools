# cravado · the sim pane, tested with a real simulation (2026-10-27)

**The test.** Edson (00:45): take sunrise/sunset's last simulation and fit it in cravado's sim pane, to see what the pane is missing. The last one is **contact-orbit2** (Oct 25): five bronze strips in one row on two drums, driven through orbit 2 of the choreography, 3,628 frames at 60 fps. Its physics is `artworks/sunrise-sunset/tools/ribbon-2d-v3/arch.js`. Its driver is `band-bench/viz/shapes_v3.js` (Node). Its spec is `band-bench/viz/spec-contact-orbit2.json`, and its choreography is `band-bench/research/CHOREOGRAPHY-2-2026-10-25.json`.

**What was built.** `studio/cravado/v2/sims/orbit2.js` is the sim in the pane's own shape. It shows first in band-bench's sim view of the portrait study.
- **Nothing is copied.** The engine loads from sunrise/sunset's server (:8822). The spec and choreography are read in place through cravado's `/file/` door. Only the driver's steps are re-written, because they live in a Node script: the warm-up ramp, the frame-to-angles lookup, the contact settle and the resampling.
- **It matches their report.** At 30 s the outer crown is 120 mm above the disc, and the deepest overlap is 0.8 mm. At night every strip is behind the disc.
- **Speed.** The whole orbit solves in about 3 s on the Mac. A frame then draws in under 1 ms.

## What had no home, ranked by how many sims will need it

1. **A timeline.** Today the pane's clock only runs forward, at rates made for hour-long sims: real, ×60, ×300, ×1200. A clip wants:
   - a scrub bar over the frames
   - 1× and slower, with frame steps
   - the playhead shared with the plot (item 4)

   Here a slider parameter stands in for it.
2. **A sim that is still computing.** The pane assumes a frame draws instantly. This solver follows a branch, so every pose must be reached from the one before. The orbit is solved in order once, before it can be scrubbed. Jumping straight to 30 s from the warm-up gave the wrong shape, with 214 mm of overlap. The pane needs a state for "solving, 37 %". jeitinho's *line* is made for it: a dash in busy blue while it works, then filling with the progress.
3. **Readouts against a limit.** A readout is text only. Torque wants its motor's limit, and stress wants the 200 MPa fatigue rule, each with the studio's hue: plain, then warn near the limit, then bad past it. Found by the fit: **at night the strips reach 274 MPa, past the 200 MPa rule.** At day they're at 134 MPa. Their report didn't include stress.
4. **A plot along time.** Torque and stress over the whole orbit, with the playhead on it. The pane has one canvas, so here it's a strip at the foot of the stage. It wants its own row, between the stage and the readouts.
5. **Parameters that aren't one number.** The spec holds:
   - a list: five lengths, 850 to 610 mm
   - a list of slots
   - a yes/no: contact
   - a choice: the motor, GIM4305-10 or Roller485
   - a file: the choreography

   Only single numbers fit a slider, so only gap, Ø and thickness move.
6. **The ledger and the shelf.** Gap 190, Ø 72 and t 0.254 are band-bench's measured sizes, and the motor is a studio part on the shelf. The pane's own rule says these come from the ledger and are never typed twice. Here they're tagged `spec`, read from the sim's own file. The pane needs a `from` that resolves `part:dim` and `studio:<id>`.
7. **Checks.** Their report is a list of pass and fail lines: night hidden ✓, drums inside the disc ✓, no crossings ✓, every pose solved ✓. That's a readout type of its own, a checks list, and it belongs beside the gate's colours.
8. **Where a sim lives.** This one sits in cravado and reads another project's engine through another server. The plan says `<project>/sims/<folder>/sim.json + sim.js`, with the engine named and versioned there, and the sim's provenance shown: "ribbon v3 · arch.js of Oct 26".
9. **Later:** ribbon v3's "live from the wall", where the hardware drives the drums, and comparing two specs side by side.

## Not touched
Every sunrise/sunset file is read-only from here. That session owns the engine, the spec, the choreography and the driver.
