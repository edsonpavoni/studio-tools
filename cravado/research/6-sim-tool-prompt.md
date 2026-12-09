# Prompt for a new session: the studio's simulation tool (research, then a plan)

You are starting the research for a new studio tool: the place where Edson's artworks are **simulated**. It visualizes, computes and lets him tune by hand. Simulation is a big part of how he makes his kinetic works. **Do not build anything yet.** Research deeply, then come back with a plan for Edson to approve.

## Why this tool exists (Edson, 2026-10-27 01:02)
- cravado (studio/cravado, :8874) is the studio's CAD tool: the 3d and 2d of a project's parts, measured against the real objects. For a few days it also had a "sim" tab. A simulation doesn't follow the same logic as parts, so Edson took it out: "maybe it should be another tool, that cravado can consult".
- His aim, in his words: "an engine that is capable of making the visualization, calc, and gives me hand tuning". And above all: **"how we can do UI so AI can always have the right context."** Any session, today or in a month, must be able to open a simulation and know which engine, which parts, which version of the artwork, and what passed.

## The evidence to study first: how sunrise/sunset was simulated
Everything is under `artworks/sunrise-sunset/`. Read it as a history of a process, Aug to Oct 2026, not as code to reuse.
- **The interactive tools:** `tools/ribbon-2d/` (v1), `tools/ribbon-2d-v2/` (dynamic, with contact), `tools/ribbon-2d-v3/` (the drafting table: presets, sliders, a per-ribbon table, play the orbit, "live from the wall", a crossing alert, a trace canvas). The physics is `tools/ribbon-2d-v3/arch.js`, a port of `band-bench/research/calc/arch_force.py`, an elastica with its own weight, wrapping on the drums.
- **The batch path:** `band-bench/viz/shapes_v3.js` (Node driver: spec + choreography, every frame solved in order, a text report with ✓/✗ checks), `band-bench/viz/spec-*.json`, `band-bench/research/CHOREOGRAPHY-2-2026-10-25.json`, `band-bench/viz/scene.py` (Blender render), `band-bench/viz/orbit2.sh`. Results in `band-bench/viz/renders/contact-orbit2/`.
- **Earlier studies:** `artworks/sunrise-sunset/draft-3d` (August: "Ways of Setting", "One Cable Three Speeds"), `tools/control/`.
- **The two sessions that did it.** Ask them, by SendMessage; don't guess. "sunrise/sunset" made the last simulation. "s/s tech" owns the physics and the choreography. Ask what worked, what hurt, what they redid, what Edson tuned by hand and how, and what context they lost between sessions.
- **The fit test of 2026-10-27:** `studio/cravado/research/5-sim-fit.md` and `studio/cravado/v2/sims/orbit2.js`. contact-orbit2 was run inside cravado's old sim pane. The list of what had no home is your starting checklist: a timeline with scrub, a "still computing" state, readouts against limits in colour, a plot along time, parameters that are lists, choices or files, sizes from the ledger, pass/fail checks, a home per project. The same test found the night pose stresses the strips to 274 MPa, past the 200 MPa fatigue rule, something no report had shown. That is the kind of thing the tool must surface.

## A suggestion to test, not to obey (from the cravado UI session)
- **A sibling of cravado with the same portrait shell:** the work on top, rabisco (studio/rascunho) below as the drawing paper, with capture, notes, send and the version selector. Its top half: stage, timeline, plot, parameters.
- **Each simulation lives in its project** (e.g. `band-bench/sims/orbit2/`), with a written contract any session reads:
  - `sim.json`: the engine and its version, the cravado project and version it simulates, the inputs (spec, choreography), every parameter with its source. Sizes come from cravado's ledger (`part:dim`, `studio:<id>`), never typed twice.
  - `report.json`: the last run's checks (✓/✗), peaks and time, stamped with the ledger's hash so a changed measurement marks it stale, as cravado's print gate does.
- **cravado only consults the result.** A line per version like "orbit2 · 5 ✓ · 1 ✗ stress at night", which opens the sim tool. Not wired today: Edson asked that nothing connect yet.

## What to research
1. **The sunrise/sunset process, deeply:** each tool and version, what changed between them and why, where hand tuning happened, how results travelled between sessions and Edson (reports, renders, chat), what was lost or redone.
2. **How others do this:** engineering simulation front ends (Onshape and Fusion simulation, COMSOL apps, Houdini's parameter and cache model, Grasshopper and Rhino, Observable and notebook patterns, game-engine timelines). Look at how they tie a run to its inputs and keep results reproducible.
3. **The engine question:** one engine per artwork, or one studio engine with plug-in physics. Browser (JS) vs Python vs both, as sunrise/sunset has today (JS live, Node batch, Blender render). Offline batch vs live.
4. **The AI-context question:** what files, names and stamps let any Claude session pick up a simulation cold and act right.

## Rules
- **Read-only on other sessions' files.** sunrise/sunset and s/s tech own their folders, and cravado's own session owns studio/cravado. Ask before touching anything.
- **Model.** Spawned agents use Opus.
- **Studio pages:**
  - Every page for Edson is served locally, linked as http://edsons-macbook-pro.local:<port>, never localhost.
  - Load the `jeitinho` skill before any page.
  - Reading pages are rendered with `studio/jeitinho/render.py`.
- **Interviewing Edson:** one question per turn, the next built from his answer.
- **Naming.** A new tool's name is one clever Brazilian Portuguese word. Propose three.

## What to come back with
A plan, written in the tool's own folder as a rendered reading page:
- what the tool is (one sentence)
- the research findings, with sources
- the contract (`sim.json` / `report.json`) with contact-orbit2 as the worked example
- the interface (states, at iPad portrait, sharing cravado's shell)
- the engine choice and its reasons
- how cravado will consult it later
- the first slice to build

Then stop and ask Edson to approve.
