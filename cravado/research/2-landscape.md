# cravado: landscape research (as of 2026-10-20)

Method: versions come from the PyPI JSON API, the npm registry, the GitHub API (stars and last push), and Homebrew, all queried on 2026-10-20. Kernel claims about build123d, manifold3d, trimesh+FCL and bd_warehouse were **run on this Mac** (arm64, uv venv, Python 3.12). Everything else comes from vendor docs or search results. Anything I could not confirm is marked **UNVERIFIED**. Firecrawl ran out of credits, so the built-in web search was used instead.

## Hands-on results from this Mac (the most important evidence here)

- `uv pip install build123d manifold3d trimesh bd_warehouse ocp-vscode` installed in about 5 s on arm64 (the [uv](https://github.com/astral-sh/uv) cache may have been warm). No conda was needed. It pulled `cadquery-ocp-novtk 8.0.1.1.0` (native `macosx_11_0_arm64` wheel), [`ocpsvg 0.7.0`](https://pypi.org/project/ocpsvg/) and [`ocp-tessellate 3.6.3`](https://pypi.org/project/ocp-tessellate/). build123d 0.13.0 is pure Python on top of OCP.
- **The same failure that motivated cravado showed up in my own test.** I modelled a housing with an 18.1 mm pocket for a 6701ZZ (12×18×4 mm) and checked it against a ring of 18 mm OD. The B-rep intersection gave **141.37 mm³ of interference**, which is exactly π·(9²−6²)·1 mm. The cause: `Hole(depth=4)` cut from the sketch workplane, not from the top face, and left a 1 mm slab. A probe at z = 4.5 found solid where the pocket should be. After the fix (`with Locations(top_face): Hole(...)`) the interference volume was **0.0**. The face-to-face distance from the bore to the ring's outer cylinder was **0.05 mm radial**. Lesson for cravado: measure every feature back out of the solid. Never trust the code's intent.
- The minimum solid-to-solid `distance_to` came out **0.0** once the ring sat on the pocket floor, because the parts touch there. Radial clearance has to be measured **face to face** (bore face against OD face). A whole-solid minimum distance can't see it.
- Tower-in-bore check (12.2 mm tower in a 12.0 mm bore):

  | Method | Result |
  |---|---|
  | B-rep (OCCT) | 38.013 mm³ interference |
  | manifold3d mesh boolean | 37.998 mm³ |
  | trimesh `CollisionManager` ([python-fcl](https://pypi.org/project/python-fcl/)) | collision = True, max depth 0.0999 mm |
  | Same, with a 12.6 mm bore | min distance 0.1999 mm |

  The three methods agree.
- Drafting: build123d 0.13.0 exposes `TechnicalDrawing`, `Draft`, `ExtensionLine`, `DimensionLine`, `ExportSVG`, `ExportDXF`, and `Shape.project_to_viewport(origin, viewport_up=...)`. A dimensioned SVG was produced whose labels were computed from the projected circle edge (Ø18.10) and the bounding box (30.00).
  - Gotcha: without `viewport_up` the view came out rotated and the dimension lines did not line up with it. Dimensions live in 2D view coordinates. **Nothing auto-dimensions.**
- bd_warehouse 0.4.0: `IsoThread` works. The `SingleRowDeepGrooveBallBearing` "SKT" catalog stops at a 10 mm bore (largest is M10-35-11), so **there is no 6701 (12×18×4)**. Model it yourself from the datasheet.

---

## 1. Code-CAD kernels

| Kernel | Version (date) | Rep | Exact fillet/chamfer | Threads | STEP out | Measure / clearance in code | 2D dimensioned drawing | Viewer | Apple Silicon install |
|---|---|---|---|---|---|---|---|---|---|
| [build123d](https://github.com/gumyr/build123d) | 0.13.0 (2026-09-21), 3.5k★ | B-rep (OCCT 8 via OCP) | Yes | [bd_warehouse](https://github.com/gumyr/bd_warehouse) IsoThread, fasteners | Yes | `distance_to` (BRepExtrema_DistShapeShape), `&` intersection volume, `bounding_box`, `split` for sections (tested) | `ExportSVG`/`ExportDXF` + `ExtensionLine`/`DimensionLine` (tested) | ocp-vscode, yacv | pip/uv wheels, tested OK |
| [CadQuery](https://github.com/CadQuery/cadquery) | 2.8.0 (2026-06-21), 6.0k★ | B-rep (same OCP) | Yes | [cq_warehouse](https://github.com/gumyr/cq_warehouse) (GitHub active; not found on PyPI under `cq-warehouse` / `cq_warehouse`, UNVERIFIED install path) | Yes | Same OCCT underneath, via `.val()` | SVG/DXF export; no native dimension objects (UNVERIFIED) | [CQ-editor 0.7.0](https://github.com/CadQuery/CQ-editor), ocp-vscode | Same `cadquery-ocp` arm64 wheels |
| [OpenSCAD](https://github.com/openscad/openscad) | Stable still 2021.01. `openscad@snapshot` 2026.10.11 on brew; `openscad-2026.10-TEST4` tag exists | Mesh (CSG). [Manifold](https://github.com/elalish/manifold) is the default backend in dev snapshots since Aug 2025 ([list](https://lists.openscad.org/empathy/thread/TMJEJCZINIJNYJX2YF7IDNBAPQY66KIF)) | Approximated ([BOSL2](https://github.com/BelfrySCAD/BOSL2) rounding) | BOSL2 threading | **No** | None built in (echo bbox only) | No | Its own GUI | brew cask OK |
| [Replicad](https://replicad.xyz) / [opencascade.js](https://github.com/donalffons/opencascade.js) | replicad 1.1.0 (2026-09-04); opencascade.js latest 1.1.1 (2020), beta 2.0.0-beta (2023) | B-rep (OCCT in WASM) | Yes | Manual | Yes | OCCT available, little wrapped | No | studio.replicad.xyz | Browser/Node, no native deps |
| [Manifold](https://github.com/elalish/manifold) (`manifold3d`) | 3.5.4 (2026-09-25) | Mesh, guaranteed manifold | No | No | No | Boolean intersection volume (tested) | No | none | arm64 wheel, tested |
| [JSCAD](https://github.com/jscad/OpenJSCAD.org) | @jscad/modeling 2.13.0 (2026-02) | Mesh | No (approx.) | No | No | None | No | Web | npm |
| [Zoo KCL](https://github.com/KittyCAD/modeling-app) | Design Studio v1.5.1 (2026-10-14); `zoo-kcl` 0.3.192 (arm64 wheel); `kittycad` 1.8.0 | B-rep, proprietary cloud engine | Yes | UNVERIFIED | Yes | Via engine API (UNVERIFIED depth) | UNVERIFIED | Design Studio | Needs Zoo cloud account and API |
| [Fornjot](https://github.com/hannobraun/fornjot) | **Shut down.** Repo archived; README: "Its goals were never reached" | B-rep (Rust) | - | - | - | - | - | - | Don't use |
| [FreeCAD](https://github.com/FreeCAD/FreeCAD) scripting | 1.1.4 (2026-09-28), `macOS-arm64-py311.dmg` | B-rep (OCCT) | Yes | Fasteners WB | Yes | Part API, `distToShape` | **TechDraw** (real dimension objects) | Its GUI; [freecad-mcp](https://github.com/neka-nat/freecad-mcp) 3.0k★ | dmg/brew; Python is FreeCAD's bundled 3.11 (awkward from an outside venv) |
| Blender bpy ([MCP for Blender](https://github.com/ahujasid/mcp-for-blender), 31.8k★) | Edson already runs it | Mesh | Bevel modifier (mesh) | No | No (STL/OBJ/GLB) | BVH overlap, bmesh volume | No (MeasureIt-type (URL not verified; legacy Blender add-on) overlays only) | Blender viewport / `look` | Fine, but not CAD |
| [trimesh](https://github.com/mikedh/trimesh) + manifold3d (status quo) | 5.1.1 (2026-10-02) | Mesh | No | No | No | `CollisionManager` (python-fcl 0.7.0.11) depth and min distance (tested) | No | trimesh viewer / three.js | pip OK |

**Performance:** the full build123d test (fillet, booleans, STEP export, SVG) ran in 0.3 s. OCCT booleans slow down on heavily filleted or threaded parts (thread solids especially), but typical bracket-sized parts take seconds. I did not benchmark big assemblies (UNVERIFIED).

**Recommendation: build123d is the primary kernel.**
- It is exact B-rep, so a 18.10 mm bore is a true cylinder of radius 9.05. A tessellation can't promise that.
- It gives the analytic measurements cravado needs to report back (face radius, face-to-face distance, interference volume).
- It exports STEP for vendor parts and STL/3MF for Bambu.
- Its built-in drafting objects cover dimensioned drawings.
- It installs as plain pip wheels on arm64.
- Its agent tooling is the most active: [build123d-mcp](https://github.com/pzfreo/build123d-mcp) (0.3.91, 124★) and [agentcad](https://github.com/jdilla1277/agentcad) (0.7.0, 168★) both default to it.

**Runner-up: CadQuery.** It uses the same OCP kernel and bigger LLM training corpora: [CAD-Coder](https://arxiv.org/abs/2505.19713) and [BenchCAD](https://www.emergentmind.com/papers/2605.10865) are both CadQuery-based. The trade-off is a weaker drafting/dimension story and a fluent-chain API that hides intermediate state. Keep manifold3d only as a fast mesh cross-check and for slicing-side work.

## 2. LLM + CAD tools and research

| Tool | What it is | Does well | Fails / limits | Dimension / confirmation UX |
|---|---|---|---|---|
| [Zoo Text-to-CAD + Zookeeper](https://zoo.dev/zookeeper) ([docs](https://docs.zoo.dev/research/zookeeper)) | Conversational agent writing KCL inside Design Studio; also exposed via Zoo-MCP and the [ML-ephant API](https://zoo.dev/docs/developer-tools/api) | Editable parametric B-rep; Zoo says the agent "inspect[s], snapshot[s], and debug[s] geometry"; proposes constraints and parameters first | Single parts, no assemblies; no manufacturability check (per a [competitor review](https://www.getleo.ai/blog/zoo-text-to-cad-review), treat with caution) | Shows parameters and code; per-dimension confirmation UNVERIFIED |
| [Adam](https://www.ycombinator.com/companies/adam) / [CADAM](https://github.com/Adam-CAD/CADAM) (5.3k★, GPL-3) | Claude writes OpenSCAD, rendered in-browser via WASM | **Parameter sliders**: changing a value skips the LLM and re-renders deterministically | Mesh only; STEP export announced but not shipped ([drweb](https://www.drweb.de/adam-macht-text-zu-cad-quelloffen-und-fordert-die-branche-heraus/)); no fit/interface checks | Sliders are the best "confirm a size" pattern found |
| [build123d-mcp](https://github.com/pzfreo/build123d-mcp) | MCP server: build, render PNG/SVG/DXF, measure, `validate()`, compare, export gate | Workflow is "render or measure after important steps; validate before export"; fit/alignment comparisons | Agent-facing; no human confirmation step | Measurements reported to the agent |
| [agentcad](https://github.com/jdilla1277/agentcad) | CLI + MCP; build123d default | `spec.json` holds measurable requirements; `agentcad measure` reports dims and cylinder features; four-view previews; reports 2.5× more valid outputs in a GPT-5 Nano test | Self-reported benchmarks | **`agentcad review comment` / `review reply`** on parts and versions, plus a browser viewer URL for the human. Closest existing human-in-the-loop pattern |
| [vibe-cading](https://github.com/fa-mc/vibe-cading) (0.1.2, AGPL) | CadQuery generators (screws, nuts, bearings, gears) + MCP | **Per-printer tolerance profiles** | Young project | Generator parameters |
| [FreeCAD MCP](https://github.com/neka-nat/freecad-mcp) (3.0k★), [freecad-ai](https://github.com/ghbalf/freecad-ai), [robust MCP](https://github.com/spkane/freecad-addon-robust-mcp-server) | Drive FreeCAD GUI | Real CAD + TechDraw | GUI state, bundled-Python friction | FreeCAD's own dims |
| Fusion MCPs ([faust-machines](https://github.com/faust-machines/fusion360-mcp-server), [AuraFriday](https://github.com/AuraFriday/Fusion-360-MCP-Server)); Autodesk Assistant "Text-to-Command" ([roadmap](https://www.autodesk.com/products/fusion-360/blog/?p=83382)) | Drive Fusion | Mature kernel and drawings | Paid, closed; Autodesk text-to-geometry date not announced | Fusion's UI |
| Onshape: [AI Advisor](https://www.onshape.com/en/blog/ai-advisor-artificial-intelligence-cad-engineering-software), FeatureScript MCP (GA Aug 2026 per third party, UNVERIFIED), [jarvis-onshape-mcp](https://github.com/ReshefElisha/jarvis-onshape-mcp), [hedless/onshape-mcp](https://github.com/hedless/onshape-mcp) | Cloud CAD with agent access | Mates, measure, drawings | Cloud and paid tiers | Onshape UI |
| OpenSCAD MCPs ([jhacksman](https://github.com/jhacksman/OpenSCAD-MCP-Server), [RobertCoop](https://github.com/RobertCoop/openscad-mcp)), [Kiln](https://github.com/codeofaxel/Kiln) (MCP for 3D printing) | Generate and render SCAD | Simple parts | Mesh only, no measuring | Render images |
| [BlenderGPT](https://github.com/gd3kr/BlenderGPT) | 2023 addon (last push 2024-06) | - | Effectively unmaintained | - |

**Research:**
- [Text2CAD](https://github.com/SadilKhan/Text2CAD) (NeurIPS'24 Spotlight)
- [CAD-Recode](https://github.com/filaPro/cad-recode) (ICCV 2025, point cloud to CadQuery)
- [CAD-MLLM](https://huggingface.co/papers/2411.04954)
- [CAD-Coder](https://arxiv.org/abs/2505.19713) (NeurIPS 2025, CadQuery + GRPO with a Chamfer-distance reward)
- [CADCodeVerify / CADPrompt](https://arxiv.org/abs/2410.05340) (ICLR 2025): a VLM asks itself validation questions about renders, giving about 5% better success
- [BenchCAD](https://www.emergentmind.com/papers/2605.10865) (2026-05): 17.9k CadQuery programs, 106 part families
- [CADGenBench](https://github.com/huggingface/cadgenbench) (from drawing and STEP edit, STEP-scored)
- [From Idea to CAD](https://arxiv.org/abs/2503.04417) (user-in-the-loop multi-agent)
- [CADDesigner](https://arxiv.org/abs/2508.01031)

**Same failures as ours?** Yes. BenchCAD finds models "recover coarse outer geometry but fail to produce faithful parametric programs." A practitioner test found both CadQuery and OpenSCAD "report success on broken geometry" ([zeli.app](https://zeli.app/story/49676577)), and my Hole test above reproduces this. Nearly all of these tools validate geometry **against the prompt, using renders**. **None I found validates against measured physical parts or mating interfaces.** From Idea to CAD explicitly lists "fine-grained step-by-step visual confirmation" as future work. That is cravado's gap.

## 3. Fit and tolerance practice for FDM (Bambu P2S)

**State the convention every time.** Diametral = added to the hole diameter. Radial = per side.

| Fit | Starting clearance | Convention | Source |
|---|---|---|---|
| Press / permanent | 0.00 offset | diametral | [MakerWorld Tolerance & Fit Test](https://makerworld.com/en/models/2820462) |
| Press | 0.05–0.15 | **radial** (per side) | [Sovol guide](https://www.sovol3d.com/blogs/news/fdm-3d-printing-tolerances-clearances-how-to-design-parts-that-fit) |
| Snug, removable | +0.10–0.20 | diametral | MakerWorld 2820462 |
| Slip / rotate | ≥ +0.20 (20 mm shaft → 20.20 mm hole) | diametral | MakerWorld 2820462 |
| Slip | 0.2–0.3 | radial | Sovol |
| Snap | ≥ 0.3 + flex feature | radial | Sovol |
| BOSL2 `$slop` | default 0; add one `$slop` per mating surface (r += slop, d += 2·slop); "0.2 is a reasonable start" (maintainer) | radial | [BOSL2 constants.scad](https://github.com/BelfrySCAD/BOSL2/wiki/constants.scad) |

**Bambu primary-source facts** ([XY hole/contour compensation wiki](https://wiki.bambulab.com/en/software/bambu-studio/xy-hole-contour-compensation), [shrinkage wiki](https://wiki.bambulab.com/en/knowledge-sharing/3d-prints-shrinkage), both read 2026-10-20):
- XY Hole Compensation only changes holes; XY Contour Compensation only changes outer contours (Process → Quality → Precision in [Bambu Studio](https://github.com/bambulab/BambuStudio); same in [OrcaSlicer](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision)). The hole diameter **grows by 2× the value**, so it is radial.
- Worked example: an M6 hole at 0 compensation measured **5.66 mm (0.24 undersized)**. Entering half (+0.12) left it 0.04 oversized. "It is impossible to reach a perfect precision."
- Calibration is per filament and process. Repeat it when the material changes. Holes under 1 mm and holes near nozzle size are hard to tune; seams and missing chamfers also hurt.
- "Auto circle contour-hole compensation" exists for circular holes and shafts **≤ 50 mm** on horizontal planes, aimed at fits such as bearings.
- Filament "Shrinkage" % = measured / designed × 100, set per filament.
- The per-material starting values (0.05 PLA / 0.1 PETG / 0.15 Nylon) quoted by a search summary were **not found on the page: UNVERIFIED**.

**Coupons:** [MakerWorld hex tolerance test](https://makerworld.com/en/models/2236614-tolerance-test) (0.00–0.40 mm, P2S listed), [X-Y compensation tool](https://makerworld.com/models/129893), [Precision clearance gauge](https://makerworld.com/en/models/2330729-precision-clearance-test-gauge), and the BOSL2 slop calibration part.

**ISO fits:** [ISO 286](https://www.iso.org/standard/45975.html) hole/shaft classes (H7/g6 etc.) are tighter than FDM can hold, so use them only for the **bought** side (e.g. bearing bore/OD tolerance: one retailer lists 6701 at +0/−0.0075 mm, [minibearings](https://minibearings.com.au/products/12x18x4-bearings-6701zzs)). Python lookup: [isofits](https://pypi.org/project/isofits/) 1.0 (maturity UNVERIFIED).

**What cravado should compute automatically from one caliper reading:**
1. The nominal mating size from the measured value. Keep min/max if Edson takes 3 readings.
2. Designed hole/shaft = measured ± fit clearance for the chosen fit class (press / snug / slip / free), using **one** stored convention (diametral recommended) and the **calibrated per-printer, per-filament table from a coupon**, not internet numbers.
3. Whether slicer compensation is active. Never double-compensate: either geometry includes clearance and compensation is 0, or the opposite.
4. Orientation warnings: holes printed vertically vs horizontally behave differently. Elephant-foot chamfer (~0.5 mm, [utils fit guide](https://tolerance-fit-guide.utils.com/)) on first-layer mating edges. Lead-in chamfers.
5. Minimum wall around a bore, e.g. ≥ 3–4 perimeters (≈1.2–1.6 mm at 0.4 mm nozzle), as a guideline (not from a specific source).
6. A predicted "as-printed" size, so Edson knows what the caliper should read on the printed part.

## 4. Bought-part geometry

**M5Stack Unit Roller485 Lite (U182-Lite)** ([docs](https://docs.m5stack.com/en/unit/Unit_Roller485-Lite), read 2026-10-20):
- Official specs: **40.0 × 40.0 × 40.0 mm, 71.0 g**, D3504 200KV BLDC, motor "diameter: 41 mm". **The datasheet contradicts itself:** a 41 mm motor in a 40 mm unit. The STL bodies (11.7 + 7.5 mm) also leave about 21 mm of height unmodelled. This is exactly how the original motor/tower failure happens, so the rotor/output must be caliper-verified before any interface is drawn.
- The page has four dimension **images** (JPG/PNG) with no dimension text and no shaft/output or mounting-hole values. It only says "LEGO-compatible mounting holes and M3 screw holes."
- "Structure Files" link to [M5_Hardware/…/U182-Lite_Unit_Roller485-Lite/Structures](https://github.com/m5stack/M5_Hardware/tree/master/Products/U182-Lite_Unit_Roller485-Lite/Structures). That folder holds **one STL only, no STEP** (likewise for Roller485, RollerCAN, RollerCAN-Lite).
- I downloaded and split that STL. It has **6 loose bodies, partly exploded** (two share a position; 203 × 40 × 15.2 mm overall): two 40 × 40 × 11.7 shells, two 40.02 × 40 × 7.5 bases and two 19.8 × 4.85 × 6.86 small parts. **It is enclosure parts, not the assembled unit and not the motor/rotor.**
- So the rotor/output interface must come from caliper measurement plus the dimension images. The repo holds 276 STL vs 14 STEP/STP files overall.
- (A search summary claimed 40 × 40 × 30 mm; the official page says 40 × 40 × 40. The RollerCAN-Lite page says 40 × 40 × 40, 72.2 g.)

**Bearing 6701ZZ:** 12 × 18 × 4 mm (multiple retailers, e.g. [FBJ via qualitybearingsonline](https://www.qualitybearingsonline.ca/6701-zz-fbj-deep-groove-bearing-12x18x4mm/)). Corner chamfer not published in what I found (UNVERIFIED; 0.2–0.3 is typical). Not in bd_warehouse (tested). Note that 61801 ≠ 6701 (61801 is 12 × 21 × 5).

**Sources ranked by trust:**
1. Manufacturer STEP + drawing ([SKF](https://www.skf.com/group/products/rolling-bearings) / [NSK](https://www.nsk.com) / [igus](https://www.igus.com) catalogs, [McMaster-Carr CAD](https://www.mcmaster.com/cad-models): STEP free; terms limit reuse to purchase decisions, check [terms](https://www.mcmaster.com/termsandconditions)).
2. [KiCad packages3D](https://gitlab.com/kicad/libraries/kicad-packages3D) (1:1 mm STEP aligned to footprints, good for connectors and PCBs).
3. Manufacturer STL / images (M5Stack).
4. [GrabCAD](https://grabcad.com) (user uploads, accuracy self-reported, personal-use licence by default).

**Datasheet + caliper → verified model** (recommended loop):
1. Record the source (URL, drawing revision) in a part card.
2. Model only the **interface features** (envelope, bore, shaft, flats, hole pattern, keep-out zones) in build123d, each parameter tagged `source: datasheet | caliper | assumed`.
3. Edson measures each tagged dimension 2–3× and the tool stores the readings.
4. Diff datasheet vs caliper; flag anything > 0.1 mm.
5. Render the model next to the measurement drawing.
6. Optional photo overlay: [fSpy](https://fspy.io) camera match into Blender (existing MCP) with a known-length reference, or paid add-ons [RefMatch](https://superhivemarket.com/products/reg-match-the-ultimate-3d-printing-tool/docs) / [Perspective Plotter](https://superhivemarket.com/products/perspective-plotter) / [Blenspy](https://superhivemarket.com/products/blenspy).
   - A simpler, reliable alternative: a **top-down photo on a 5 mm grid / next to the caliper**, scaled so a known dimension matches, overlaid on the orthographic projection.
   - No dedicated "photo vs CAD scale check" open-source tool found.
7. Print a **fit coupon** (just the interface ring/boss, a few mm tall) before the full part.

## 5. Assembly and interference checking

| Method | Exactness | What it gives | Notes |
|---|---|---|---|
| OCCT `BRepAlgoAPI_Common` (build123d `a & b`) | Exact B-rep | Interference volume | Tested: 38.013 mm³ |
| OCCT `BRepExtrema_DistShapeShape` (build123d `distance_to`) | Exact | Min distance + points; **face-to-face** for radial clearance | Tested: 0.05 mm bore↔OD. Whole-solid distance is 0 when parts touch anywhere |
| trimesh `CollisionManager` (python-fcl) | Mesh | Bool, penetration depth, min distance, names | Tested; fast for many parts |
| manifold3d `^` intersection | Mesh, robust | Volume | Tested: 37.998 mm³ |
| [build123d Joints](https://build123d.readthedocs.io/en/latest/joints.html) (Rigid/Revolute/Linear/Cylindrical/Ball) | - | Place parts by named interfaces, not by coordinates | Removes the "assumed position" class of bug |

**"Part A fits in part B" as a checkable constraint:** declare each interface as a pair of named faces with an intended fit, e.g. `Interface(shaft=motor.face("output_od"), hole=hub.face("bore"), fit="slip")`. The check then:
- (a) asserts both are cylinders and coaxial within 0.02 mm
- (b) computes the radial gap = r_hole − r_shaft from face geometry
- (c) compares it with the fit table band for the calibrated printer
- (d) asserts zero interference volume for every other part pair in the assembled pose (and across the joint range for moving parts)
- (e) checks the axial stack (depth ≥ length + gap)

**Human-readable fit table** (one row per interface):

| Interface | Bought/measured | Printed (design) | Gap | Fit target | Status |
|---|---|---|---|---|---|
| *EXAMPLE, not measured:* 6701 OD ↔ hub bore | 18.00 (datasheet) | Ø18.10 | +0.10 Ø | snug 0.10–0.20 | OK |

Add a pairwise interference matrix with volumes (all zero, or flagged).

## 6. Showing the design

- **Dimensioned 2D views:** build123d `project_to_viewport` + `ExtensionLine`/`DimensionLine` + `TechnicalDrawing` → SVG/DXF ([tutorial](https://build123d.readthedocs.io/en/latest/tech_drawing_tutorial.html)). Tested; take label values from model edges, set `viewport_up`.
  - Sections: `split(Plane, keep=...)`, then project (tested `split`; section hatching not built in, UNVERIFIED).
  - [FreeCAD TechDraw](https://wiki.freecad.org/Basic_TechDraw_Tutorial) is the heavier alternative with real dimension objects.
  - [ezdxf](https://pypi.org/project/ezdxf/) 1.4.5 for DXF post-processing.
- **Auto-dimensioning:** **no maintained open-source tool found.** Only SolidWorks-backed (`auto_dimension_view` in [SolidworksMCP-python](https://glama.ai/mcp/servers/andrewbartels1/SolidworksMCP-python/tools/auto_dimension_view)) and academic prototypes. cravado should dimension **interfaces it already knows** (every Interface + every caliper-sourced parameter), which is better than generic auto-dimensioning anyway.
- **Interactive web viewers (localhost, black page OK):**
  - [three-cad-viewer](https://github.com/bernhard-42/three-cad-viewer) 5.1.3 (2026-10-12): the engine inside [ocp-vscode](https://github.com/bernhard-42/vscode-ocp-cad-viewer) 4.2.0. Has clip planes, explode, and a **Measure mode** (Distance with min/center + X/Y/Z components + angle; Properties with radius/area/volume/bbox; CAD-exact via a Python backend) ([measure docs](https://bernhard-42.github.io/ocp_viewer_docs/measure/)).
  - The standalone [ocp_viewer](https://pypi.org/project/ocp-viewer/) 1.2.0 (`python -m ocp_viewer`, http://127.0.0.1:3939) has a `save_screenshot` API.
  - [yet-another-cad-viewer](https://github.com/yeicor-3d/yet-another-cad-viewer) (`yacv-server` 0.12.1): clip planes, explode, measure bbox and distances, served from Python.
  - [model-viewer](https://modelviewer.dev/examples/annotations/) 4.4.0: a "Show Dimensions" hotspot example; good for a simple glTF page, but mesh only.
- **Exploded views:** ocp viewer explode, or move parts along joint axes in code and render.

## 7. What the best teams do

**Caliper → CAD loop** (standard practice in machine shops and hardware startups; synthesized, not one citation):
1. Measure each critical feature 3× and record min/max with the instrument used.
2. Sketch with dimensions by hand.
3. Model the **interfaces first**, in their own "interface/skeleton" file shared by both mating parts.
4. Verify against the datasheet and photo.
5. Print a **fit coupon** (thin slice of the interface) on the same printer, filament and orientation.
6. Test-fit and measure the coupon; update the per-printer clearance table.
7. Only then print the full part.
8. Do first-article inspection of the full part against the drawing.

For checking, go/no-go thinking is used: each interface has a target and an allowed band.

**Published human-in-the-loop AI CAD:**
- [From Idea to CAD](https://arxiv.org/abs/2503.04417): requirements dialogue, then a visual verification loop, then a validation loop with the user.
- [CADDesigner](https://arxiv.org/abs/2508.01031): clarifying dialogue.
- CADCodeVerify: self-questioning on renders.
- agentcad: spec.json + review comments, a human viewer URL, and only exporting what passed.
- CADAM: deterministic sliders.

None does dimension-by-dimension confirmation with a physical measurement. cravado's step "show one interface → Edson measures → confirm or correct → lock the value" is not covered by any tool I found.

---

## Recommendation for cravado

**Kernel:** build123d 0.13 (pip/uv, `cadquery-ocp-novtk` arm64 wheel; tested here). Runner-up: CadQuery (same OCP). manifold3d/trimesh only for mesh cross-checks.

**Viewer:** standalone `ocp_viewer` / three-cad-viewer on localhost. It has clip, explode and exact measure, and `save_screenshot` so the session can see what Edson sees.

**Drawings and dimensions:** generate one SVG per **interface** (not per part). Use `project_to_viewport(..., viewport_up=...)`, take every label value from the model's own edges/faces, and put the source (datasheet / caliper / assumed) next to each number. Printable at 1:1 (`ExportSVG(scale=1)`, mm), so Edson can hold the caliper against them.

**Fit library:** cravado's own small table, keyed by printer + filament + process + orientation. Use **diametral clearance** as the single stored convention. Fill it from a BOSL2-style or MakerWorld coupon Edson prints once per filament. Record whether Bambu XY hole compensation is on, and never double-compensate. Use bd_warehouse for ISO threads and fasteners; model bearings like the 6701 yourself, because bd_warehouse lacks them.

**Checks before any STL:**
- every Interface passes its fit band (face-to-face radial gap, coaxiality, axial stack)
- the pairwise B-rep interference matrix is all zero
- every feature has been measured back out of the solid (the Hole-placement bug above is exactly what this catches)
- a fit coupon has printed and passed for every new interface

**Part-library strategy:** `parts/<vendor>-<sku>/` with:
- the source files (STEP if any; M5Stack gives STL plus dimension images only)
- a build123d interface model whose parameters are tagged by source
- a `measurements.json` of Edson's caliper readings with date
- a status of `assumed → datasheet → caliper-verified → coupon-verified`

Only `caliper-verified` or better may drive a print.

