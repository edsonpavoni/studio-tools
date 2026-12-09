# capitu · kin on GitHub (2026-10-27)

*What exists on GitHub that resembles capitu, in three families: the physics of strips and rods, the mechanism and kinetic-sculpture simulators, and the shells (parameter panels, timelines, run records). Read by three Opus agents on 2026-10-27 02:05; every link was checked to answer. Stars and dates as GitHub showed them that day. Nothing here is a recommendation to use; each line says the one thing worth looking at.*

**What was not found:** no browser rod solver (DER, Cosserat or elastica in JavaScript or WebAssembly) exists; nothing models a strip wrapping on a drum; no open browser simulator for cables, winches, cams or orreries; no browser torque calculator worth citing. None of the mechanism tools does the whole of capitu (an editable mechanism with motors, a scrubbable timeline, readouts against motor limits and pass/fail checks); the pieces are spread across them.

## 1. The physics of strips and rods

1. **[PyElastica](https://github.com/GazzolaLab/PyElastica)** · Cosserat rod simulator in Python (the Elastica method) · 363 ★, pushed Oct 25 2026, MIT · gallery [cosseratrods.org](https://www.cosseratrods.org)
   The closest toolkit for assemblies of thin elastic bodies. Its examples hold a cantilever under distributed load, a catenary under its own weight, rod-on-rod contact, friction and boundary-condition cases. One bronze strip clamped to a turning cylinder with gravity could be run here as an offline reference for capitu's own solver.
2. **[DisMech (dismech-rods)](https://github.com/StructuresComp/dismech-rods)** · discrete elastic rods for rods and soft robots, C++ with Python bindings · 50 ★, pushed Oct 19 2026, GPL-3.0 · [dismech.github.io](https://dismech.github.io)
   Rod-on-rod contact with an implicit contact model, optional self-contact, per-limb friction; backward Euler and implicit midpoint with line search, the pattern for a robust quasi-static step. Its gravity-loaded helix is close to a strip hanging under its own weight. GPL: study, don't paste.
3. **[imc-der](https://github.com/QuantuMope/imc-der)** and **[rod-contact-sim](https://github.com/StructuresComp/rod-contact-sim)** · the implicit contact model for DER · 23 ★ MIT, 15 ★ GPL-3.0
   The cleanest written-down recipe for strip-on-strip contact inside a Newton solver: a contact potential differentiable twice, so it gives force and Jacobian, with a handful of parameters (contact distance, stiffness, friction, slip tolerance). This is what arch.js lacks: contact resolved, not only marked.
4. **[ElasticRods](https://github.com/jpanetta/ElasticRods)** · elastic rods and X-Shells (SIGGRAPH 2019), C++ with notebooks · 51 ★, 2024, MIT
   Static equilibrium of bending-active rods by energy minimisation, with a Newton optimiser and an eigensolver for stability. The stability check is the "when does the strip snap" question, the branch problem of §2.1 in the plan.
5. **[PositionBasedDynamics](https://github.com/InteractiveComputerGraphics/PositionBasedDynamics)** · Jan Bender's PBD library, C++ with Python bindings · 2,295 ★, pushed Sep 2026, MIT
   Contains the rod constraints of ribbon-2d v1 and v2's XPBD branch, plus Deul's direct solver for stiff rods, which fixes plain XPBD's weakness: thin stiff rods that sag because the solver does not converge. If XPBD ever comes back, this is why it sagged.
6. **[Ten Minute Physics](https://github.com/matthias-research/pages)** · Matthias Müller's browser demos, plain JavaScript · 925 ★, pushed Oct 2026, no licence · [live](https://matthias-research.github.io/pages/tenMinutePhysics/index.html)
   No rod tutorial, but the cloth demo (14) is the cleanest single-file XPBD loop: compliance scaled by dt², 15 substeps a frame, pre-solve / solve / post-solve, a live bending slider and a ms-per-frame readout. The right size of code for an iPad tool.
7. **[Origami Simulator](https://github.com/amandaghassaei/OrigamiSimulator)** · real-time origami solver on WebGL · 1,403 ★, pushed Oct 2026, MIT · [origamisimulator.org](https://origamisimulator.org/)
   The best artist-facing physics UI in a browser: one fold-percent slider from −100 to 100 (capitu's drum-angle scrub) and a strain colour map on the sheet, the template for painting bending stress on a strip against its limit.
8. **[MuJoCo elasticity plugin](https://github.com/google-deepmind/mujoco/tree/main/plugin/elasticity)** · the cable model: an inextensible rod with bend and twist stiffness · 15,915 ★, Apache-2.0
   `flat` chooses a straight rest shape or a pre-curved one (a strip with coil set), `vmax` colours the cable by stress, cables attach to bodies (the drums) and get MuJoCo's contact. The one engine that has every piece, in XML.
9. **[mujoco_wasm](https://github.com/zalo/mujoco_wasm)** · MuJoCo in the browser with a three.js viewer · 497 ★, pushed Aug 2026, MIT · [live](https://zalo.github.io/mujoco_wasm/)
   The only way found to run a real rod-plus-contact engine on an iPad. Its sliders are built from the loaded model's actuators (a schema-from-model pattern). Whether this build includes the elasticity plugin is unconfirmed.
10. **[Project Chrono](https://github.com/projectchrono/chrono)** · multiphysics and multibody engine, C++ with PyChrono · 3,117 ★, pushed Oct 25 2026, BSD-3
    Its finite-element module has cable, Euler and geometrically exact Cosserat beams on rotating rigid bodies with contact. The heavy option for an offline reference run that gives torque and stress for a design.
11. **[DRMSimulationModel](https://github.com/IasonManolas/DRMSimulationModel)** · dynamic relaxation for bending-active structures (STAG 2022), C++20 · 1 ★, no licence
    The closest open stand-in for Kiwi!3D or Kangaroo form-finding: kinetic damping then settle, which suits "scrub the timeline, re-settle from the last frame". Thin README, no licence: read the paper, not the code.
12. **[SOFA Cosserat](https://github.com/SofaDefrost/Cosserat)** · Cosserat beams with piecewise-constant strain · 62 ★, pushed Oct 25 2026, LGPL-3.0
    A strip described by a handful of curvature segments instead of hundreds of nodes: cheap, smooth, slider-friendly, and it gives bending moment and stress directly. No contact.
13. **[DER_Book_Codes](https://github.com/StructuresComp/DER_Book_Codes)** · the code of *A Primer on the Kinematics of Discrete Elastic Rods* · 31 ★, no licence, unmaintained
    The smallest readable DER to port by hand into JavaScript, with a cantilever and a rod under end moment as analytic checks for arch.js.

## 2. Mechanisms and kinetic sculptures

1. **[mec2](https://github.com/goessner/mec2)** · a small JavaScript physics engine for planar mechanisms on a canvas · 7 ★, MIT · [demo](https://goessner.github.io/mec2)
   The whole mechanism is one JSON: `nodes` (pivots, `base:true` for fixed), `constraints` (bars; motors are constraints of type `drive`) and `views`, which declare what to show for a part: its trace, its vectors, or a chart of a value along time. That is capitu's plot, declared in the sim file.
2. **[mecEdit](https://github.com/jauhl/mecEdit)** · an editor for planar linkages on mec2, installs as a web app · 15 ★, updated Apr 2026, MIT · [demo](https://jauhl.github.io/mecEdit/)
   A range slider appears for each motor automatically; a built-in JSON editor; drop a JSON on the canvas to load it; export a model as one HTML page anyone can open. The pattern for sharing a capitu preset.
3. **[PMKS+](https://github.com/PMKS-Web/PMKSWeb)** · WPI's browser tool for analysing 2D linkages · 28 ★, Angular, MIT · [app](https://app.pmksplus.com)
   An animation bar with a scrubber next to a panel of motion and force graphs: the closest layout to capitu's timeline-plus-plot. Shareable link for the current project.
4. **[Theatre.js](https://github.com/theatre-js/theatre)** · a motion-design editor and animation library for the web · 12.8k ★, Apache-2.0 core, AGPL-3.0 editor · [theatrejs.com](https://www.theatrejs.com)
   The reference for a timeline, playhead and property panel working together, with typed properties on objects; the project state is one JSON. The choreography side of capitu. Active work moved to a private repo; the editor's AGPL matters if code is copied rather than ideas.
5. **[micds-kinetic-sculpture](https://github.com/michaelgira23/micds-kinetic-sculpture)** · formations for a grid of hanging balls, with a browser visualiser · 3 ★, 2018, TypeScript, MIT
   A formation is one function of (grid position, time) that returns a target height or a move with easing and waits, not a keyframe list; a seeded random so a piece plays the same every time. Motion as a function of time, the alternative to orbit 2's 3,628 rows.
6. **[kinetic-monitor-previs](https://github.com/Lollodev123/kinetic-monitor-previs)** · pre-visualisation of a 5×3 wall of moving monitors, Python generates, a page previews · 0 ★, Jul 2026
   Eight motion patterns as pure functions, choreographies stored as data with crossfades, and a `collision_safe()` that samples 60 moments of the loop. Its README warns that sampling does not prove no collision in between, which is exactly the caveat of capitu's crossing check.
7. **[fivebar](https://github.com/unswei/fivebar)** · a five-bar linkage simulator · 0 ★, Python and JavaScript, MIT · [demo](https://unswei.github.io/fivebar/)
   Live numbers as you move it: a condition number, the margin to the dead point where the mechanism locks, and the holding torque for a load you set, with honest notes on what is left out. The same register as capitu's readouts, including the margin to a snap.
8. **[Linkages3](https://github.com/robz/Linkages3)** · a browser editor for linkages with any number of bars and motors, Strandbeest included · 23 ★, MIT · [demo](http://tinyurl.com/gwcuhhr)
   Pause and edit directly: drag pivots, hover a bar and press keys to change its length, a selected point shows its traced path, and *press O to make the linkage follow a path you drew*, the closest thing to drawing over the picture on rabisco. Motors reverse by themselves before an impossible position.
9. **[pylinkage](https://github.com/HugoFara/pylinkage)** · design, optimise and view 2D mechanisms in Python · 33 ★, Oct 2026, MIT
   A source of check formulas: transmission angle, degrees of freedom, speed and acceleration, and a tolerance test with random variations (a sensitivity sweep, which s/s tech asked for). Exports SVG, DXF and STEP.
10. **[Pyslvs-UI](https://github.com/KmolYuan/Pyslvs-UI)** · a desktop program for simulating and synthesising linkages · 232 ★, AGPL-3.0; its browser sibling **[four-bar-rs](https://github.com/KmolYuan/four-bar-rs)** · 11 ★, AGPL-3.0 · [demo](https://kmolyuan.github.io/four-bar-rs/)
    A mechanism as one text expression, compact enough to be a preset string; the browser one imports target curves from CSV, so a curve Edson drew could become a target.
11. **[harmonograph](https://github.com/ttencate/harmonograph)** · a pendulum drawing machine on canvas · 21 ★, MIT · [demo](https://ttencate.github.io/harmonograph/)
    Every parameter lives in the URL, so a bookmark is a preset; exports PNG and SVG. A few sliders, one beautiful trace: the register of a capitu study in the idea phase.
12. **[driftwood](https://github.com/adamsimms/driftwood)** · an artist's kinetic sculpture moved by live tide data, stepper motors on a Raspberry Pi · 1 ★, Oct 2026, MIT · [video](https://vimeo.com/269360970)
    Data turned into motor steps through a few calibration values; it follows gallery hours (capitu's "hidden at night" has a cousin); a motor busy for more than 45 s triggers a recovery. The firmware side of a piece like sunrise/sunset.
13. **[VirtualPlotter](https://github.com/KilledByAPixel/VirtualPlotter)** · a 3D browser simulator of a pen plotter · 18 ★, GPL-3.0 · [demo](https://killedbyapixel.github.io/VirtualPlotter/)
    Estimates how long the real machine would take; drawings are held to each axis's travel so the pen drags along the edge as a real one would; stepper sounds only at real speed. A simulation that respects the machine's limits and tells the time.
14. **[clockclock-24](https://github.com/NadirAliOfficial/clockclock-24)** · a single-file browser version of 24 kinetic clocks (after Humans since 1982) · 0 ★, Oct 2026, MIT
    Named choreographies ("Cosmic Wave", "Vortex", "Chaos to Order"), hands take the shortest path to the next angle, a click sends a ripple from a dial. Choreographies with names, like orbit 2 should have.

Also seen: [JSXGraph](https://jsxgraph.org) (1.5k ★, the GeoGebra-like geometry library if capitu ever needs constrained geometry) and [cdpr](https://github.com/oKermorgant/cdpr) (cable-driven parallel robots, ROS, the only cable simulator found).

## 3. Shells: parameters, timelines, run records

1. **[tweakpane](https://github.com/cocopon/tweakpane)** · a compact panel for tuning parameters and watching values · 4.6k ★, MIT · [docs](https://tweakpane.github.io/docs/)
   Editable bindings (number, string, bool, colour, points) and read-only *monitor* bindings, which are readouts; folders, tabs, buttons, plugins, works on touch; state imports and exports as JSON, which could be the params block of `sim.json`. The closest thing to capitu's params view.
2. **[JSCAD](https://github.com/jscad/OpenJSCAD.org)** · parametric 2D and 3D design in JavaScript, browser and command line · 3.3k ★, MIT · [openjscad.xyz](https://openjscad.xyz/)
   A design exports `getParameterDefinitions()`: a list of `{name, type, initial, min, max, step, caption}` with int, float, slider, choice, radio, checkbox, text, colour and group. The UI is generated from it, and the same file runs in the browser and from the command line, capitu's iPad-plus-Node split exactly.
3. **[marimo](https://github.com/marimo-team/marimo)** · a reactive Python notebook saved as a plain `.py` · 23.3k ★, Apache-2.0 · [gallery](https://marimo.io/gallery)
   The best stale model: in lazy mode, changing an input marks the dependent cells *stale* instead of re-running the expensive ones. That is "inputs changed, result is old", shown and not re-run.
4. **[Sacred](https://github.com/IDSIA/sacred)** · configure, log and reproduce experiments · 4.4k ★, MIT
   The template for a run record: `run.json` holds status, start, heartbeat and stop, the result, dependency versions, the git commit and whether the tree was dirty, the source files with their hash in the stored name, host, resources and artifacts. Almost capitu's `report.json › run`, spread over files.
5. **[leva](https://github.com/pmndrs/leva)** · a React control panel · 6.3k ★, MIT · [demo](https://leva.pmnd.rs/)
   `useControls({...})` builds the panel from a plain object and guesses each input's type (twelve kinds), the shortest path from a JSON to a panel; plugins for custom inputs (a material picker). React-bound.
6. **[OpenSCAD Playground](https://github.com/openscad/openscad-playground)** · OpenSCAD compiled to WebAssembly · 490 ★ · [demo](https://ochafik.com/openscad2)
   A real customiser with parameters generated from annotated variables, and two speeds of solve: a quick preview on every edit and a full render on demand. A natural home for a "solving…" state. Edits live in the URL hash.
7. **[animation-timeline-control](https://github.com/ievgennaida/animation-timeline-control)** · a dependency-free canvas timeline with keyframes · 470 ★, TypeScript, MIT · [demo](https://ievgennaida.github.io/animation-timeline-control/)
   A playhead with no framework: `setTime`, `getTime`, and a `timeChanged` event that says whether the user caused the change, which is exactly what a playhead shared between the stage and the plot needs.
8. **[Observable Inputs](https://github.com/observablehq/inputs)** · lightweight inputs (range, select, toggle, file, table…) · 173 ★, ISC
   Each input is a plain DOM element with a `.value` and an `input` event, no framework; `Inputs.form` combines several into one value (three sliders into one list), good for capitu's list parameters; a file input.
9. **[Pluto.jl](https://github.com/fonsp/Pluto.jl)** · reactive Julia notebooks · 5.4k ★, MIT · [try](https://binder.plutojl.org/)
   `@bind` links a widget to a variable; queued and running cells show a visible progress state, worth a look for the solving state.
10. **[lil-gui](https://github.com/georgealways/lil-gui)** · the smallest control panel, dat.gui's successor · 1.7k ★, MIT · [demo](https://lil-gui.georgealways.com/)
    `onFinishChange` runs the solver only when a drag ends; `save()` and `load()` for state. If capitu's panel is drawn by hand, this is how small the code can be.
11. **[DVC](https://github.com/iterative/dvc)** · data versioning and experiments · 15.9k ★, Apache-2.0
    A stage declares dependencies, outputs and metrics, so only the affected stages re-run; the lock file stores a hash for every input and `dvc status` names which stages are stale; `dvc exp show` compares experiments side by side. Take the idea (the stamp in the plan), leave the tool.
12. **[react-timeline-editor](https://github.com/xzdarcy/react-timeline-editor)** · a React timeline editor · 800 ★, MIT · [demo](https://zdarcy.com/)
    A simple data model, rows of actions with start and end, that could carry events on capitu's timeline (motor on, hold, release) next to the playhead.
13. **[Observable Framework](https://github.com/observablehq/framework)** · static data apps · 3.7k ★, ISC
    *Data loaders* compute data snapshots at build time, and the page only reads them: the model for capitu's Node batch writing `report.json` and `frames.bin` that the iPad page reads.

## What carries into capitu

- **Contact, resolved:** the implicit contact model (imc-der, DisMech) is the recipe if arch.js ever needs strips that push each other.
- **The snap:** ElasticRods' eigensolver and fivebar's margin to the dead point are the two faces of "how far from a snap", which s/s tech asked for.
- **Stress on the picture:** Origami Simulator's strain map and MuJoCo's `vmax` paint the limit on the strip itself.
- **The sim file:** mec2's `views` (a chart declared in the mechanism's JSON) and JSCAD's parameter definitions are the two halves of `sim.json`.
- **Stale:** marimo marks, never re-runs; DVC names the stale stage.
- **The playhead:** animation-timeline-control's `timeChanged` with its "was it the user" flag.
- **Drawing over it:** Linkages3's *follow the path you drew* is the closest cousin of rabisco under the stage.
- **A reference run:** PyElastica or Chrono, offline, to check arch.js against a second physics once, before the build phase.
