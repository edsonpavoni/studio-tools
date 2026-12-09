# capitu · the studio's simulation bench (plan, 2026-10-27)

*Approved by Edson 2026-10-27 02:27; slice one built the same night (see §7 and README.md). Written as research, for Edson to approve. Written from `studio/cravado/research/6-sim-tool-prompt.md`, the sunrise/sunset files, two interviews (the sunrise/sunset and s/s tech sessions, 01:08), and a survey of how other simulation front ends tie a run to its inputs.*

## 1. What it is

**capitu is the bench where an artwork's motion is computed, watched and tuned by hand, with every run tied to its engine, its sizes and its checks, so that any session can open it cold and act right.**

The name is Edson's (01:24; it was *dissimulada* for twenty minutes). *Capitu*, from Machado de Assis's *Dom Casmurro*: "tinha os olhos de cigana oblíqua e dissimulada". She holds a model of the thing in her and shows it moving before it exists, and you never quite know how much of what she shows is the thing. Her sigil is *empathy* from the Alchemy set (chinnan, Noun Project #556623): a loop almost closed, one corner square, with a seed held inside. The model holds the thing inside it, not quite the thing.

cravado is the parts, measured against the real objects. capitu is the parts in motion, measured against the limits. One reads the other; neither writes into the other.

### 1.1 The rule from cravado 1 (Edson, 01:30)

"Let's not commit the errors of cravado 1, that was so obsessed with getting all the measures right that it made the tool impossible to use. The simulations are great to validate stuff; in the idea phase we don't have to go so deep, because we are brainstorming. As we get closer to the real thing, stress and other things can be bigger flags. Everything can be there, but we don't have to be too crazy about it. Simu gives info and confidence, but also makes me more creative, since I can play with the dynamics of our materials. If we did not choose a material yet, we extrapolate, and as the project is getting more serious we can define those materials."

So capitu is a toy first and a gate never. Everything in §3 exists, but how loud it is follows the **phase** of the simulation, one word Edson sets and changes when he wants:

| phase | what capitu is | sizes and materials | checks and limits | stale |
|---|---|---|---|---|
| **idea** | a toy: sliders, play, draw over it | anything goes: a guess is a plain number, a material is a family (bronze, steel, PET, aluminium) with typical values, extrapolated | shown as information, plain ink; limits are hairlines on the plot, never red; a readout past a limit says so in words | not shown |
| **study** | a bench: comparing candidates | guesses marked as guesses (one small mark, no red); a material may be pinned to a real roll | warn appears near and past a limit; the checks list exists, nothing blocks | warn, named, when a run is older than its inputs |
| **build** | the proof before the real thing: what cravado will consult | sizes from the ledger, materials pinned to the bought part | the full hue code; a failed check is red, a waived one says why | the four stamps, as in §3.3 |

The phase never refuses anything. In *idea*, a slider that goes past a limit still moves. Provenance is always recorded (it costs nothing and is what a later session needs), but it is tucked behind a tap until *build*. A sim starts in *idea*; promoting it is one word in the bar, and nothing has to be re-entered.

## 2. What the evidence says

### 2.1 How sunrise/sunset was simulated (Aug to Oct 2026)

The full trace is in §8. What matters for the tool:

- **The physics never disagreed with the picture, because there was one engine.** `tools/ribbon-2d-v3/arch.js` (the planar elastica with its own weight, wrapping on the drums) is solved by the live tool, by the Node batch (`band-bench/viz/shapes_v3.js`) and, through the batch's points, by Blender. s/s tech: "arch.js is the reference now"; the Python ancestor `arch_force.py` has no wrapping and is retired in all but name.
- **But one engine ran in three runtimes, and that is where it hurt.** Node gets arch.js by `eval` of string slices split on comment markers, so an edit near a marker breaks the batch silently. Two angle conventions (absolute vs v3's slider sense) meant a file read in the wrong sense played wrong. Each runtime warm-started differently, so they disagreed on the shape of the same frame. v3's banner checked orbit 1's file while orbit 2 played.
- **The solver follows a branch.** Several equilibria exist (upright, sagged, snapped). A cold solve searches 7 guesses weightless and adds weight in 10 steps; every later pose is solved from the one before. A jump converges on the wrong branch quietly: v3's "sunrise collision" of Oct 25 was exactly this, and the fit test of Oct 27 got 214 mm of overlap by jumping to 30 s. So a sim is a path, not a lookup: **a frame is only valid with its history**, and a cache must be keyed on (set, start, path), never on angles alone.
- **A check runs only because someone remembered to write it.** arch.js computed stress and torque all along; the report listed crowns, night hidden, drums, crossings, overlap. Nobody wrote the stress line until the fit test found 274 MPa at night (the rule is 200). sunrise/sunset's own conclusion: "the engine should report every quantity it computes, by default." Tonight's re-run (00:55) now prints it: `peak bending stress 274 MPa (fatigue rule 200) ✗ · per strip 181 / 195 / 214 / 240 / 274`.
- **A red that is always red gets ignored.** The ≥ 140 mm crown check fails on orbit 2 by design (10 mm). It stays ✗ in every report, and Edson said "sim is validated" at 15:36 with it red. A check that Edson has accepted must be marked *waived, by whom, why*, or red stops meaning stop.
- **A green can be empty.** `shapes_v3.js` skips the crossing test for contact and stacked sets, so "no crossings ✓" on contact-orbit2 guards nothing; only the ≤ 3 mm overlap line does. And the batch's frame cache is keyed on the angles alone, so a pose that returns reuses its first shape and a snap-through on a later visit cannot show, the very thing that killed `stacked4`. A check must say what it tested and on how many frames, and *not tested* is a state of its own, never a ✓.
- **The same limit lives twice with two values.** The night margin is 10 mm in v3 and 0.5 mm in the batch; the crown target is typed in three files, the gap in six. A limit, like a size, has one home and a source.
- **Hand tuning happened everywhere except in a file.** Edson tuned in chat, by voice and by drawing: "1 row, 5 strips it is!", "let them touch", the day poses (turned into orbit 2's absolute angles by s/s tech), "the strip is 2cm by 55.3cm", g = 193 measured, the disc look from stills. s/s tech tuned on v3's sliders. The values reached the spec by hand, typed by sunrise/sunset with the quote and time in a comment or the log. "No automatic path from a slider to the spec. Provenance lived in the project log, not beside the number."
- **What a session had to re-read every time** (sunrise/sunset, from memory): which spec is current (contact, rows3x4, rows4x5, contact-orbit2…); which choreography (1 or 2) and whether its angles are absolute; which truth parameters are provisional (L 520, cA/cB never measured, g 193 measured vs 190 designed); the drum geometry; which renders are final; what had passed. "arch.js has no version number; I trusted the file on disk." "My summary after compaction carried all of this as prose."
- **Sizes changed under the sim without telling it.** Strip length 1106 → 553 (withdrawn); truth L 655 → 520; gap 190 → 193; the slot widened to 1.27. s/s tech: "Nothing pushes a change; I learn when someone tells me." The ledger has the fact (F-016: g 193, Edson's words, 14:13, relay chain) and the spec has `"gap": 190`, and nothing between them says *stale*.
- **What travelled to Edson and what he read:** the mp4 links on :8822 and one gallery page (watched, reacted); side-by-side stills for Ashley; one-line chat messages through oracle. The ✓/✗ report he mostly did not read; it reached him as one-line summaries. Decisions came back as short typed or voice lines.
- **Where the time went:** solving is seconds (the whole orbit in ~3 s in the fit test, with a per-pose cache; ~1.5 min cold in Node at 25 ms a pose). Rendering was hours (2.5 to 4.5 h per camera), frames filled the disk to 99 %, a quoting bug cost a 4.5 h re-render. The tool should never wait on a render; a render is a downstream consumer of a recorded run.

### 2.2 How others tie a run to its inputs

*(survey by an Opus agent, 01:10; URLs in §9)*

Nobody has the whole thing; each has one piece worth taking.

- **Onshape and Fusion keep the study inside the model it tests.** Onshape: "each simulation becomes part of your Assembly", results "always reflect the current state of your model" (it recomputes, so nothing is ever stale). Fusion keeps the study beside the design and shows a banner, *results not up to date*, when the design changed after the solve; the fix is to re-solve, never silent. Neither has pass/fail: Onshape paints a safety-factor legend from 3.5 to 1.0 and leaves the judgement to the eye. *Take:* the sim lives in the project; stale is a visible state with a reason.
- **COMSOL's Application Builder** generates the app's inputs from the model: each field carries its label and unit from the parameter itself, and *compute* and *plot* are two different buttons. *Take:* the UI is generated from the typed parameter list, not drawn by hand.
- **Houdini** types every parameter (float, int, menu, toggle, string-or-file, ramp, folder, with conditionals), writes caches as `name/v3/name_v3.0001.bgeo` one file a frame, and in its task graph gives each work item a named cache state: clean · missing · stale · new. Its known weakness: the file cache tests only "the file exists", never the content. *Take:* the typed parameter set, versioned cache folders, and named stale states instead of one dirty flag.
- **Grasshopper and Kangaroo** expire only what is downstream of a change; Kangaroo's live solver keeps state across input changes and needs an explicit *reset* before *on*. *Take:* a stateful solver (ours follows a branch) needs an explicit reset-and-walk, never a silent jump.
- **Papermill** inserts the run's parameters as a cell into the executed notebook, so the report is the record of its own run. *Take:* `report.json` carries the parameters the run saw.
- **Blender, Unity, After Effects:** a baked cache is locked until it is deleted; the timeline shows which frames are cached, coloured, filling left to right; Blender resimulates when any transform that touches the cache changes, and a cache that stored positions but not velocities gave wrong motion on scrub (T50230), which is the branch problem in another costume. *Take:* the cache bar on the timeline; baked means locked; a frame's state includes what it needs to continue.
- **DVC, Nextflow, Snakemake, Sacred, MLflow:** every one of them hashes what went in (code, inputs, parameters, environment) and reuses the result only when the hash matches; DVC's lock file records per stage the command, each dependency with its md5, the parameter values used, and each output with its md5; Sacred's `run.json` adds status, start, stop, host, and the sources with their hashes. *Take:* the stamp in §3.2 is DVC's lock in one block.
- **FMI, SSP, OpenFOAM, ASME V&V 40:** the simulation-description standards agree on the fields that recur: engine name and version (FMI binds the description to the binary with a token), parameters with causality (parameter · input · output), start value, min/max, units, a time window and step, and a statement of purpose and credibility (V&V 40: question of interest, context of use, risk, credibility goals). *Take:* `what` and `limits.sure` are the small studio version of a credibility statement.

Across all of them the same six things recur, and none of the studio's October files had them together: input hashing, stale marking with names, typed parameters, a timeline with a cache bar, checks against limits (the one thing almost nobody makes first-class), and a run record. The contract in §3 is those six.

### 2.3 The fit test (cravado's sim pane, Oct 27)

`studio/cravado/research/5-sim-fit.md` listed what had no home when contact-orbit2 was pushed into a pane made for sliders and a clock. It is the checklist this plan answers:

| had no home | in capitu |
|---|---|
| a timeline with scrub, 1× and slower, frame steps | the timeline, §4 |
| a sim that is still computing | the *solving* state, the line in busy blue with the % |
| readouts against a limit, in hue | every readout carries its limit and its source; plain · warn · bad |
| a plot along time with the playhead | the plot, one row, playhead shared with the stage |
| parameters that are lists, choices, files, yes/no | typed parameters, §3 |
| sizes from the ledger, never typed twice | `from: fact:F-016`, `from: studio:gim4305-10`, read live from cravado |
| pass/fail checks as a readout type of their own | `report.json › checks`, with where, margin, source, waived |
| a home per project | `<project>/sims/<name>/` |

## 3. The contract

Three files per simulation, in the artwork's own project, next to its parts: `<project>/sims/<name>/`. They are the thing a session reads, the thing the page reads, and the thing cravado will consult. Nothing is typed twice: a size that is a fact in cravado's ledger is a reference here, and a quantity the engine computes is reported here whether or not anyone asked.

**In the idea phase the contract is ten lines.** The page writes it as he plays; nobody fills a form:

```json
{ "sim": "flares", "phase": "idea", "project": "artworks/sunrise-sunset/band-bench", "engine": "ribbon-arch",
  "params": { "gap": 190, "dia": 72, "t": 0.254, "lengths": [850, 790, 730, 670, 610], "contact": true },
  "material": "bronze", "note": "five strips, let them touch (Edson 15:29)" }
```

A bare number is a guess; a material is a family from the studio shelf (§3.4), extrapolated. `report.json` does not exist yet; the readouts are live. The long form below is what the same file grows into by *build*, and the page shows the difference as one word in the bar, not as red.

```
artworks/sunrise-sunset/band-bench/sims/contact-orbit2/
  sim.json        what is simulated: engine, project version, inputs, every parameter with its source
  report.json     the last run: checks, peaks, series, stamps, outputs
  frames.bin      the solved frames (the cache; the page scrubs this, Blender reads this)
  NOTES.md        Edson's words and the session's log, dated (the project log, but here)
  runs/           earlier report.json files, one per run, by time (the history of what passed)
```

### 3.1 `sim.json`, contact-orbit2 as the worked example

```json
{
  "sim": "contact-orbit2",
  "name": "contact orbit 2", "name_pt": "órbita 2 com contato",
  "what": "five bronze strips in one row on two drums, through orbit 2, strips allowed to rest on each other",
  "project": "artworks/sunrise-sunset/band-bench",
  "cravado": { "ledger": "parts/cravado.json", "assembly": "parts/proto3b/assembly.json", "version": "v3.20" },
  "engine": {
    "id": "ribbon-arch", "version": "2026-10-26",
    "module": "artworks/sunrise-sunset/tools/ribbon-2d-v3/arch.js",
    "hash": "sha256:…",
    "model": "planar quasi-static elastica, own weight, wraps on the drums; contact marked, not resolved",
    "doc": "band-bench/research/ARCH-FORCE-2026-10-25.md"
  },
  "inputs": [
    { "id": "choreography", "kind": "file", "path": "../../research/CHOREOGRAPHY-2-2026-10-25.json", "hash": "sha256:…",
      "what": "absolute drum angles A, B at 60 Hz, 3628 rows, 60.46 s, written by research/calc/orbit2.js build" }
  ],
  "params": [
    { "id": "gap", "what": "drums, axis to axis", "unit": "mm", "kind": "number", "value": 190,
      "from": "design", "measured": "fact:F-016", "note": "designed 190; prototype 1 measured 193 (Edson 14:13 Oct 25)" },
    { "id": "dia", "what": "drum Ø", "unit": "mm", "kind": "number", "value": 72, "from": "part:drum-v4:dia" },
    { "id": "t", "what": "strip thickness", "unit": "mm", "kind": "number", "value": 0.254, "from": "studio:bronze-strip-0254:t", "source": "McMaster 9020K13, nominal" },
    { "id": "width", "what": "strip width", "unit": "mm", "kind": "number", "value": 20, "from": "fact:F-015" },
    { "id": "lengths", "what": "free length, mouth to mouth, outer first", "unit": "mm", "kind": "list", "value": [850, 790, 730, 670, 610],
      "from": "intent", "words": "1 row, 5 strips it is!", "who": "Edson", "at": "2026-10-25 12:04" },
    { "id": "slots", "what": "slot of each strip", "kind": "list", "value": [0, 0, 0, 0, 0], "from": "intent" },
    { "id": "contact", "what": "strips may rest on each other", "kind": "bool", "value": true, "from": "intent", "words": "let them touch", "at": "2026-10-25" },
    { "id": "motor", "what": "the drum motor", "kind": "choice", "value": "gim4305-10", "options": ["gim4305-10", "roller485-lite"], "from": "studio:gim4305-10" },
    { "id": "day_deg", "what": "day pose", "unit": "°", "kind": "number", "value": -40, "from": "choreography" },
    { "id": "night_deg", "what": "night pose", "unit": "°", "kind": "number", "value": 110, "from": "intent" },
    { "id": "disc", "what": "disc Ø and height over the axes", "unit": "mm", "kind": "list", "value": [420, 25], "from": "intent", "words": "disc 42 cm" }
  ],
  "limits": [
    { "id": "fatigue", "what": "bending stress, every frame", "unit": "MPa", "value": 200, "from": "rule", "source": "the repo's rule (MAT.fatigue); MakeItFrom lists C51000 spring temper at 150, cycle basis not stated", "sure": "medium" },
    { "id": "torque", "what": "peak torque per drum", "unit": "N·m", "value": 0.5, "from": "part:gim4305-10:limit_nm × ½", "source": "GIM 1 N·m with ×2 margin, s/s tech's rule with Edson" },
    { "id": "overlap", "what": "solver's deepest overlap", "unit": "mm", "value": 3, "from": "rule" },
    { "id": "crown", "what": "outer crown above the disc edge by day", "unit": "mm", "value": 140, "from": "intent", "waived": { "who": "Edson", "at": "2026-10-25", "why": "orbit 2 wanders below it on purpose" } }
  ],
  "readouts": ["frame", "phase", "drums", "crown", "stress", "torque", "overlap"],
  "series": ["crown", "stress", "torqueA", "torqueB", "overlap"]
}
```

**The `from` vocabulary** is the whole point. One word says where a number came from, and the page paints it in cravado's own colours, so a size is never typed twice and a guess never looks like a measurement:

| `from` | means | colour on the page |
|---|---|---|
| `fact:F-016` | a measured fact in cravado's ledger (his words, time, relay) | blue, measured |
| `part:<part>:<dim>` | a dimension of a project part, from its `part.json` | the dimension's own colour |
| `studio:<id>:<dim>` | a dimension of a studio part on the shelf | the dimension's own colour |
| `design` | the designed size in cravado (may differ from the measured one; both shown) | plain |
| `datasheet` | printed by the maker, with the document | green |
| `intent` | Edson's choice, with his words and the time | plain, aurum dot |
| `choreography` / `<input id>` | read from an input file | plain |
| `rule` | a studio rule with a source and how sure it is | plain |
| `assumed` | the session's guess | red, until replaced |
| `what-if` | a hand-tuned value on the bench, not yet kept | warn |

A `fact:` or `part:` reference is **resolved live from cravado** (`:8874`, read-only) and never copied into `value`; `value` is kept only as the number the run used, so the stamp can say whether it still matches.

### 3.2 `report.json`, the run of 2026-10-27 00:55

```json
{
  "sim": "contact-orbit2",
  "run": {
    "at": "2026-10-27 00:55", "by": "sunrise/sunset", "cmd": "node band-bench/viz/shapes_v3.js spec-contact-orbit2.json",
    "wall_s": 91, "frames": 3628, "hz": 60, "solved": 3628, "failed": 0
  },
  "stamp": {
    "engine": "sha256:…", "inputs": "sha256:…", "params": "sha256:…", "ledger": "sha256:…",
    "note": "what the run saw. The page compares each with the live value: any difference = stale, named"
  },
  "checks": [
    { "id": "night-hidden", "what": "every ribbon 10 mm inside the Ø420 disc, all night frames", "pass": true, "value": 0, "limit": 0, "unit": "mm", "frames": 407 },
    { "id": "drums-hidden", "what": "drums inside the disc edge", "pass": true, "value": 76, "limit": 0, "unit": "mm" },
    { "id": "crossings", "what": "no two strips cross", "pass": null, "tested": false, "why": "shapes_v3.js skips it for contact sets; the overlap line guards this" },
    { "id": "overlap", "what": "deepest overlap of resting strips", "pass": true, "value": 0.8, "limit": 3, "unit": "mm", "where": { "t": 30.0, "frame": 1800, "strip": 4 } },
    { "id": "solved", "what": "every pose solved", "pass": true, "value": 3628, "limit": 3628 },
    { "id": "stress-fatigue", "what": "peak bending stress vs the fatigue rule", "pass": false, "value": 274, "limit": 200, "unit": "MPa",
      "where": { "t": 0.0, "frame": 0, "strip": 5, "along": 0.06, "mm_from_mouth": 35, "phase": "night" },
      "per_strip": [181, 195, 214, 240, 274], "day": 161, "night": 274,
      "limit_from": "rule (medium: 200 is the repo's rule, MakeItFrom says 150)" },
    { "id": "crown", "what": "outer crown above the disc edge by day", "pass": false, "value": 10, "limit": 140, "unit": "mm",
      "per_strip": [120, 94, 67, 39, 10], "waived": { "who": "Edson", "at": "2026-10-25", "why": "orbit 2 wanders below it on purpose" } },
    { "id": "torque", "what": "peak torque per drum", "pass": true, "value": 0.31, "limit": 0.5, "unit": "N·m", "where": { "t": 41.2, "drum": "B" } }
  ],
  "verdict": { "pass": 6, "fail": 1, "waived": 1, "line": "contact-orbit2 · 6 ✓ · 1 ✗ stress at night · 1 waived" },
  "series": { "file": "frames.bin", "columns": ["crown", "stress", "torqueA", "torqueB", "overlap"], "every": 1 },
  "outputs": [
    { "kind": "frames", "path": "frames.bin", "note": "3628 × 5 × 200 points, what Blender reads" },
    { "kind": "clip", "path": "../../viz/renders/contact-orbit2/contact-orbit2_clip_front12.mp4", "at": "2026-10-26" }
  ]
}
```

A check has four results, never three: ✓ passed, ✗ failed, *not tested* (plain, with why), and *waived* (plain, with who and why). The verdict line counts them apart.

What the two sessions asked for beyond the prompt's list is in: the choreography as an input with its own hash; per check the *where* (frame, strip, point along it) and the margin; every limit with its source and how sure it is; which values are provisional; what the run fed downstream; the command and wall time. What they called noise stays out: per-point geometry (in `frames.bin`), the solver's iterations.

### 3.3 Stale, and what clears it

The stamp is the print gate's idea applied to a run. The page (and any session, with one command) compares the four hashes with the live ones:

- **engine** differs: *stale: engine* (arch.js changed since the run). Clears by re-running.
- **inputs** differs: *stale: choreography* (orbit 2 was rebuilt). Re-run.
- **params** differs: *stale: parameters* (someone edited sim.json). Re-run.
- **ledger** differs: *stale: ledger* (a size this sim cites was measured or changed in cravado). The page names the fact: "gap: the run used 190, cravado now has 193 measured". This is the one that nobody had.

Nothing is stale silently, and nothing re-runs by itself: a stale run is shown in warn with the reason, and the last good verdict stays readable with its date.

### 3.4 Materials: a family first, a roll later

A parameter of kind `material`. The studio keeps a small shelf of families (`studio/capitu/materials.json`: bronze C51000, spring steel, stainless, aluminium, PET, PETG, brass…), each with typical E, ρ, yield and a fatigue figure, and each figure with how sure it is. In *idea* Edson picks a family and plays with its dynamics; thickness and width slide across what that family comes in. In *study* or *build* the material is pinned to a bought part on cravado's shelf (`studio:bronze-strip-0254`), and its values come from there. The engine never knows the difference; the page shows *extrapolated* or *pinned* as a word.

### 3.5 Versions

A simulation is versioned like a cravado assembly: `sim.json` carries `version` and a `versions` list; a kept what-if becomes the next version with Edson's words. The project's spec files of October (`spec-contact.json`, `spec-rows3x4.json`, …) were versions without a name for it: in the tool each would have been a sim folder or a version of one, and "which spec is current" is answered by the version selector, the same ▾ in the bar as cravado's (research/4-versions).

## 4. The interface

**What is this thing?** A bench with the model running on it, under cravado's same lamp: the work on top, rabisco's paper below, so Edson draws over a pose and sends it.

iPad portrait, the shell of `studio/cravado/v2/portrait.html` shared as is: header (sigil · name · crumb `capitu › band-bench › contact-orbit2 › 00:55 ▾` · views · PT/EN · fold), `#work` on top, `#paper` below (rabisco in an iframe, capture, notes, send, version selector). No terminal on the face. Kind *instrument*, nigredo; elements only, no vessels, except the checks list, which is a list of lines, not a card.

The top half, four views in the bar, one at a time (the 2d/3d switch of cravado), the timeline always present under the stage:

```
┌ ◎ capitu  band-bench › contact-orbit2 › 00:55 ▾   stage plot params checks  PT ▭ ┐
│                                                                                      │
│                         the stage: drums, disc, five strips                          │
│                         (canvas; 3d later through cravado's viewer)                  │
│                                                                                      │
│ ─────────────────────────────────── the line ──────────────────────────────────────  │
│ ▶  ◀ ▶   1×  ¼×   frame 1815 / 3628 · 30.25 s · day            night ─ sunrise ─ day │
│ ════════════════════════╪═══════════════════════════════════════════════════════════ │
│ crown  120 mm above      stress  161 of 200 MPa      torque  310 / 290 of 500 mN·m   │
│ drums  A −40.0° · B 40.0°            overlap  0.8 of 3 mm                            │
├──────────────────────────────────────────────────────────────────────────────────────┤
│                              rabisco (the paper)                                     │
│                                                                              ⌖ send  │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

- **stage**: the model drawn by its engine's `draw`, metres to px, the disc in front dimming what it hides. Later: the 3D of the parts through cravado's one viewer (VIZ.md), never its own three.js.
- **timeline**: scrub bar over the frames, the phases named along it (night · sunrise · day · sunset · night), play, step a frame, 1× and slower (a 60 s clip wants real time and slower, not ×300). The playhead is one value shared by the stage, the plot and the readouts.
- **plot**: the series along time (crown, stress, torque A/B, overlap), each with its limit as a hairline and the playhead on it. One row, the foot of the stage, or the full view.
- **params**: the typed parameters, each with its `from` and colour. Numbers on a slider, lists as a row of fields, a choice as a pop-up, a bool as a switch, a file as its name and date. A ledger size is read, not edited: tapping it shows the fact (his words, the time). Moving a slider makes a **what-if** (warn), solved live; *keep* turns it into the next version with a line for Edson's words; *drop* returns to the run.
- **checks**: the report's lines, ✓ in ok, ✗ in bad, waived in plain with the reason, each with its where (tapping jumps the playhead there) and its margin.
- **readouts**: four to seven values under the timeline, each against its limit in the hue code: plain, warn within 10 % of the limit, bad past it.

**The phase sets the face.** In *idea* the bar reads `capitu › band-bench › flares · idea ▾`, the params view opens on the sliders with no provenance column, the checks view is a short list of plain sentences ("the inner strip shows 40 mm at night", "stress 274 of 200 at night"), and the plot carries the limits as hairlines. Nothing is red. In *study* the warn hue appears. In *build* the page below is the whole of it.

**States** (the hue code, one meaning each; red and warn only from the phase that allows them):

| state | what shows |
|---|---|
| empty | the project's sims as a list; none chosen |
| loading | the engine and the inputs arriving; the line's dash in busy |
| recorded | a run read from `report.json` + `frames.bin`; scrub freely; header shows the run's time |
| solving | the live solve in a worker, in order, slices between frames; the line fills with the %; the stage shows the last solved frame; scrub only up to it |
| live | solved on the bench, not recorded (a what-if); header says *what-if*, warn |
| stale | the stamp disagrees with the live engine / inputs / params / ledger; the reason named in the header, warn; the old verdict still readable |
| failed | a pose with no solution, the solver on the wrong branch; bad, with the frame |
| comparing | two runs or two versions side by side (later) |

**The one element** (MOTION.md): *the line* on the stage's lower hairline, busy dash while the engine solves what cannot yet be seen, filling with the progress, resting green when every pose solved, red on a failed pose. The line is the studio's recurring element and the fit test named it for exactly this. A motion study precedes the real page, as the chapter requires.

**Hand tuning, and how it gets back to a file.** A slider becomes a what-if; a kept what-if becomes a version in `sim.json` with `from: intent`, his words and the time. A drawing on the paper goes to the session as `[capitu chat · …]`, as cravado's does; the session changes the file, re-runs, and answers on the page. His measurements never enter here: they go to cravado (memory: measurements only in cravado), and capitu sees them as *stale: ledger*.

## 5. The engine

**One studio runtime, many physics. JavaScript, one module, in the browser and in Node.**

- Each artwork keeps its own physics as a plug-in: a small ES module that gives `prep(params) → model`, `solve(model, pose, prev) → state`, `measure(state) → readouts`, `draw(g, state, view)`, `checks(states, limits) → lines`. arch.js already has every one of these as functions; what it lacks is `export` and a version. s/s tech's own answer to the three-runtimes question: "collapse to one physics: arch.js as a real ES module, imported by both the browser and node. The choreography and the solved frames go out as data. Blender only consumes the points and never solves. Python physics retired."
- **Live** (the page, a Web Worker): the same module solves in order while Edson tunes; the page never freezes, the line shows the progress. A per-pose cache keyed on (set, start, path).
- **Batch** (Node, run by the session): the same module writes `report.json` and `frames.bin`. The batch is the record; the page reads the record when the stamps match and solves live only for what-ifs.
- **Render** (Blender, `scene.py`): consumes `frames.bin`. Never solves. Not part of the tool; the report lists the clips it fed.
- The tool itself is the shell, the contract, the timeline, the plot, the typed parameters, the checks and the stamps. It knows nothing of ribbons.
- **The switch to a module is s/s tech's step, not ours** (their heads-up, 01:17): six scripts load arch.js by eval of string slices and break the moment it exports: `band-bench/research/calc/search.js`, `orbit2.js`, `orbit2-roots.js`, `orbit2-rootload.js`, `night-stress.js`, and `viz/shapes_v3.js`. They move in the same step, by that session, and the regression gate `node calc/orbit2-roots.js` must still print `regression gate: PASS` before anything in capitu imports the module. A dual form (the module plus a one-line classic wrapper) is the fallback if one script cannot move in time.

Why not Python: the physics that works is in JS and is the reference; the page is a browser; one language ends the `eval`-by-comment-marker hack and the two warm-start behaviours. Why not one engine per artwork with its own page: that is what October was, and the fit test showed the pane, the timeline and the checks are the same for the tide, the two drums and the strips. Why not a general physics library: the elastica with wrapping is Edson's own; a general engine would have to be bent to it, and the value of the tool is the contract, not the solver.

## 6. How cravado consults it, later

Nothing wired now (Edson: nothing connects yet). When it does:

- cravado's project view gets one line per simulation, read from `<project>/sims/*/report.json` through its own `/file/` door: `contact-orbit2 · 6 ✓ · 1 ✗ stress at night · 00:55` (warn if stale), and tapping it opens capitu at that sim.
- capitu resolves `fact:` and `part:` references through cravado's API on :8874, read-only, and asks it for the ledger hash of the facts a sim cites (an endpoint the cravado session would add; to be asked, not assumed).
- A size never flows from the bench to the ledger. A measurement spoken at the bench is relayed to cravado, as today.

## 7. The first slice

**Play with contact-orbit2.** The toy first, in the idea phase; the proof later.

1. The folder `studio/capitu/` with README, PLAN (this), `CONTRACT.md` (§3, the short form first), `materials.json` (the families), `serve.sh` on :8885, the sigil (`empathy.png`, a row in `studio/oraculo/icons/README.md`), a row in `studio/README.md` and the `/tools` list, `tools.json` under Oraculo.
2. The page in cravado's portrait shell, phase *idea*: stage (the engine's draw), timeline with scrub and the phases of the orbit, sliders for gap, Ø, thickness, lengths and the material family, a plain readout line, the plot with the limits as hairlines. The engine solves live in a worker; the line shows it solving. It opens contact-orbit2 from a ten-line `sim.json` and the choreography, and he plays. The line as its one element, after its motion study.
3. The arch.js module, by the s/s tech session, with the regression gate (§5). Until then the page loads it the way the fit test did.
4. `python3 studio/capitu/status.py <sim>`: one screen for a session (phase, engine, params, what the last play looked like). The page's header and this command read the same file: that is the answer to "UI so AI always has the right context".

**Added the same night (03:34):** the views under the timeline are modules with a written contract (`MODULES.md`), three parts each with its own picker, versions as cravado's with keep · fork · drop, the paper as cravado's on a button.

Slice two, *study*: kept what-ifs as versions, two candidates side by side, the checks list in words, `report.json` written by a run. Slice three, *build*: the stamps, the ledger's sizes read live, the hue code in full, the cravado line.

## 8. The trace, August to October

*(read by an Opus agent, 01:15, from the files only; paths under `artworks/sunrise-sunset/`)*

Five stages, each its own file set. Through all of them, results reached Edson in a sprint log, a gallery, clips on his phone and pages in his browser pane; decisions came back in chat or by voice, with clock times.

**August: Blender and explainer pages.** `draft-3d/DRAFT-3D.md` (Aug 13): a parametric .blend, a `PARAMS` dict in a text block, occlusion by ray-casting the Sun's rim against the Earth disc, answers as tables (Ø600 → ±5.1°, Ø620 → ±59°) and numbered PNGs. Its own pains: "at 300 and 900 samples the answer is several degrees off"; the room had to be excluded or "every wide angle falsely reports clean". `LIVE-611.md` (Aug 17) drove the .blend from the wall clock and stamped `_t`, `_z_mm`, `_flange_deg`, `_gap_mm`, `_night` on every frame "so any frame can be measured rather than eyeballed"; it caught a wrong sentence already sent to Ashley (the file was at ×15, the sentence described it as real time). The pages: *Ways of Setting* (Aug 18, six motion studies, play, rates real · ×60 · ×300 · ×1200, a year scrub; constants RE 210, RS 180, GAP 30, orbit 95 min) and *One Cable, Three Speeds* (Aug 19, real time only, readouts of mm/min and time to the next sunrise). Canvas animations with fixed constants and no sliders: the rates of cravado's sim pane come from here.

**Oct 20: ribbon-2d v1.** One `index.html`, an XPBD rod, heavily damped; ribbons pass through each other. Hard-coded geometry (disc R 210, hubs 200 apart, drum Ø84 with 18 entries). Sliders: time speed, a preset (drift · same · counter · swing · manual), per-motor speed and swing, a material choice (pb254 · pb150 · cu050), N, L0, dL, arm, spread; a trails switch; reset and save-image buttons. Stress coloured red above 200 MPa and a stats line.

**Oct 20 to 24: v2.** Ribbons can no longer cross: nested gaps, a hash-grid contact, a "safety net" that rolls back a step that would cross, a motor that stalls if it still tangles. New: `gap` (1 to 8 mm), PET materials ("since the bronze went missing", Oct 23), a warm-up that grows the ribbons from nested arches. States: playing, warm-up, stalled L/R, jammed. Its `sim.js` was split out on Oct 24 and reused by `tools/control/`, the wall remote (:8823, UDP to the drums), whose `duo.log` exists because the server once kept lines in memory and the 02:40 window was lost (REBOOT-2026-10-24.md).

**Oct 25, 05:41: v3, the drafting table.** Edson at 05:34: "a proper 2D simulation: real drums…, calibrated to the wall". The model switched from dynamic XPBD to the quasi-static elastica of `arch.js`; contact is "marked, not pushed". After his 05:54 drawing ("crown ~14 cm above the disc… sim must alert when ribbons cross"): a spacing slider, the crossing alert, a crown readout, and constraints A (crown ≥ 140 by day) and B (hidden all night, 10 mm margin). Its parameters: two presets (0.254 "measured, calibrated to the wall", 0.127 "prediction, arrives Tue"), drums 150 to 400, slots as a choice (45 · 20 · 15 · 12 · 10 · stacked), Ø 53 to 90, day and night pose, night lean, drift, motor (GIM4305-10 · Roller485), a calibration ratio, the number of ribbons, a per-ribbon table (L, w, t as a choice of three, slot), a move mode, *live from the wall* (polls :8823 and forces spacing to 193), mirror, drum A and B, *play the orbit* and *play the orbit 2*, and a URL hash as permalink (the shortlist page links into it). States: playing, live, scanning, limits, alert. Readouts: per-drum mN·m and % of limit, reach, stress vs 200 and 600, droop, touching pairs, a 30 s trace of torque. The fix of 15:28: *play 2* had jumped the strips cold to the night pose and produced a false collision; it now walks them in 60 steps.

**Oct 25, 05:37 to 06:40, the same night: the batch.** `viz/` was built "for the 16:00 video to Ashley": `shapes_v3.js` evals arch.js, warms up 0 → day in 5° steps, solves every frame in order, settles contact, resamples to 200 points, writes `.bin` + `.json` and the eleven-line report; `build.sh` chains node → report → parts generator → Blender → ffmpeg; `orbit2.sh` renders the 6 s day-drift loops per camera. Specs: `spec-contact.json` (06:27) and `spec-contact-orbit2.json` (14:47) differ only in name, note and the added `choreo` line; all geometry identical. Orbit 1 is `choreography.py` (argparse, smoothstep phases); orbit 2 is `research/calc/orbit2.js build`, absolute angles, with `poses` (six of Edson's, each with his words, the angles used, crowns, torque, margin), `breathing`, `real_map`, `safe_region` and its own `check` block, which already says `min_longest_crown_day_mm: 10`.

**The day's decisions, in order:** 05:54 the drawing; 12:04 "1 row, 5 strips it is!"; 14:39 "the ribbons are the sun's flares"; 15:08 "almost perfect; a moment where collisions happen; make the day 3× longer"; 15:29 "let them touch"; **15:36 "sim is validated"**; 17:01 "black · engraving 2 · medium". The orbit-2 report at that moment had a failing crown line, and the stress line did not exist yet.

**Sizes that moved under the sim:** drum Ø84/18 entries → Ø72/8 slots → Ø90 (set1) → 12° and fan studies; spacing 200 → 190 → 193 measured → 320 (his drawing) → 260/220 (stacked); width 30 → 20; thickness 0.254 → 0.127/0.203 (the 0.203 roll never ordered); the strip's length 480 assumed → 655 photo fit → 553 by tape → ~520 provisional (1106, 666 and "2x33.3" withdrawn); the orbit 95 min → 193 → 96.5, the night 37 % → 35.9 % → orbit 2's day stretched ×3, so the clip's day:night is no longer the orbit's. The hidden margin is 10 mm in v3 and 0.5 mm in the batch. `drawing-0554` has two sets of numbers (log: crown +143, 524 mm showing; README: +132, 359). The 253 MPa of DRUMS-3A-3B (Oct 26: "nobody had checked it before tonight") and the 274 of shapes_v3 (Oct 27) are the same strip at the same night pose: 253 at the root (the mouth moment), 274 the peak along the strip, about 35 mm out (s/s tech, 01:48).

**The parameter inventory**, 30 names across `spec-contact-orbit2.json`, v3 and `shapes_v3.js`: gap is typed in 6 files (plus `WALL_SP` 193 in v3 and `params.truth.gap`), drum Ø in 6, disc Ø in 7, thickness in 6, the lengths in 4, width in 5, the crown target in 3, the night margin in 2 (and they differ). Sources: measured (gap 193, the strip, the crown 206), cravado parts (Ø72, pocket, slots, disc off wall), datasheet (E, ρ, motor kt and limits), rule (200 MPa, 3 mm overlap, 140 crown), Edson's choice (lengths, poses, breathing, contact, day ×3), the choreography (angles, hz, phases), and the session's own (NSEG 160, NP 200, quality, cameras). Not one of them says in the file which of these it is.

Not read by the agent: `band-bench/chat.jsonl`, the 6-13 to 6-16 pages, `draft-3d/renders/README.md`; `reports/` holds no simulation report.

## 9. Sources

- `studio/cravado/research/6-sim-tool-prompt.md`, `5-sim-fit.md`, `v2/sims/orbit2.js`, `v2/sim.js`, `v2/portrait.html`, `PROTOCOL.md` (rules 8, 11, 18, 22), `research/4-versions/RECOMMENDATION.md`
- `artworks/sunrise-sunset/tools/ribbon-2d-v3/arch.js`, `band-bench/viz/README.md`, `shapes_v3.js`, `spec-contact-orbit2.json`, `shapes_contact-orbit2.json`, `renders/contact-orbit2/contact-orbit2_report.txt` (00:55 run), `band-bench/research/CHOREOGRAPHY-2-2026-10-25.json`, `band-bench/parts/cravado.json` (F-015, F-016)
- Interviews by message, 2026-10-27 01:08: the sunrise/sunset session (process, what was lost, what travelled) and the s/s tech session (engine, branches, checks, sizes, runtimes)
- `studio/jeitinho/VOWS.md`, `MOTION.md`; `studio/oraculo/icons/README.md`; the sigil: https://thenounproject.com/icon/empathy-556623/
- The survey of other tools (read by an Opus agent, 01:10; five pages could not be fetched and their claims were dropped): [Onshape simulation](https://cad.onshape.com/help/Content/simulation.htm) · [Fusion load cases](https://help.autodesk.com/cloudhelp/ENU/Fusion-Simulate/files/SIM-LOAD-CASES-CONCEPT.htm) · [COMSOL Application Builder](https://doc.comsol.com/6.4/doc/com.comsol.help.comsol/application_builder_introduction.08.011.html) · [Houdini ParmTemplate](https://www.sidefx.com/docs/houdini/hom/hou/ParmTemplate.html), [File Cache](https://www.sidefx.com/docs/houdini/nodes/sop/filecache.html), [PDG cache states](https://www.sidefx.com/docs/houdini/tops/pdg/workItemCacheState.html) · [Grasshopper ExpireSolution](https://developer.rhino3d.com/api/grasshopper/html/M_Grasshopper_Kernel_GH_DocumentObject_ExpireSolution.htm) · [Observable reactivity](https://github.com/observablehq/framework/blob/main/docs/reactivity.md) · [Papermill parameters](https://papermill.readthedocs.io/en/stable/usage-parameterize.html) · [Unity Timeline](https://docs.unity3d.com/2019.2/Documentation/Manual/TimelinePlaybackControls.html) · [Blender baking](https://docs.blender.org/manual/en/latest/physics/baking.html), [T50230](https://developer.blender.org/T50230) · [DVC lock files](https://doc.dvc.org/user-guide/project-structure/dvcyaml-files) · [Nextflow cache](https://docs.seqera.io/nextflow/cache-and-resume) · [Sacred run.json](https://sacred.readthedocs.io/en/stable/observers.html) · [MLflow tracking](https://mlflow.org/docs/latest/ml/tracking/) · [OpenFOAM case](https://doc.cfd.direct/openfoam/user-guide-v12/case-file-structure) · [FMI 3.0](https://fmi-standard.org/docs/3.0.1/) · [SSP traceability](https://ssp-standard.org/news/2025-08-29-ssp-ls-traceability-v1.0.0) · [ASME V&V 40](https://www.imagwiki.nibib.nih.gov/sites/default/files/asme_vv_40_model_simulation_standard.pdf)
