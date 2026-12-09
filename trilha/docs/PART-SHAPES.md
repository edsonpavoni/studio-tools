> **Merged into trilha on the date in archive/pre-part-shapes-*/.** This is the design log of the trilha-3d fork (2026-11-03/04). Its *Isolation* section (port 8485, sandbox/, raio off) described the fork only and no longer applies. Live dependency: `~/.venvs/trilha-3d` (build123d) for module3d; don't delete it with the fork.

# trilha 3D · fork (2026-11-03)

A fork of `studio/trilha` (copied from its working tree on 2026-11-03 22:13) to build **real part shapes** (backlog O10/O11, `system/optimize/BACKLOG.md`) without touching the trilha Edson is using. Research behind it: `system/optimize/research/2026-11-03-part-shape-libraries.md` (read §1, §3, §4, §5).

Edson's decisions (2026-11-03): **yes** PCB-only parts go on the cravado shelf (one shelf for every measured part); **yes** to the EasyEDA/LCSC terms risk (fetch per part, cache locally, never republish, never bulk-crawl).

## Isolation: never break these

- Port **8485** (`server.py` DEFAULT_PORT). The live trilha is **8481**: never call it, never run `server.py <circuit.json>` without `--port 8485`.
- Boards are **copies** in `sandbox/` (`ss-gambiarra`, `ss-rev3`, `ss-rev2`, `ss-rev1`, `the-source-pcb-v3`). `projects.json`, `current-board`, `recent-boards.json` point only there. Nothing written here goes back to the real boards.
- Never write in `studio/trilha`, `studio/cravado`, `studio/raio`, `artworks/`. No git commands in `studio/` (it is a repo with the Trilha session's uncommitted work).
- `raio_load` is off in this fork (it would change what the live raio holds).
- `node_modules` is a symlink to `~/.local/share/trilha-3d/node_modules` (a private clone). `npm i --ignore-scripts` is allowed there only.
- cravado (`http://127.0.0.1:8874`) is **read with GET only** while building. The fork POSTs to cravado's API only when Edson presses a send button in the page.

## The ladder (per component, first hit wins)

| rank | source | how |
|---|---|---|
| `studio` | cravado shelf part | card `cravado: "<id>"` → `http://127.0.0.1:8874/parts/<id>/model.stl` (GET 200 = on the shelf) |
| `maker` | maker's STEP/STL | card `model.url` (+ `model.file` inside a zip), fetched once into `<board>/models3d/` |
| `kicad` | KiCad packages3D | card `model.kicad` = `<Lib>.3dshapes/<name>.step`, raw GitLab URL, fetched once |
| `lcsc` | EasyEDA/LCSC by C-number | the `model_obj_url`/`model_step_url` already in circuit.json, or `npx easyeda convert` for the card's `identity.lcsc` |
| `tscircuit` | parametric body from the footprint | what trilha does today |
| `box` | honest box | card `box` dims (cravado words: measured / datasheet / assumed / extrapolated), else the footprint box, status `assumed` |

Rules: 3D fields are **injected into a copy of circuit.json when the 3D view is built** (`model_*_url` + `cad` fields on the `cad_component`), never written into `.tsx` or the board's `circuit.json`. **Footprints are not swapped** on boards that have a drawing: the real body is aligned to the existing pads (per-board offsets in `dist/index/parts3d.map.json`). Leave `size` unset (no rescaling). Each model carries one checked orientation in its card. Every downloaded model is compared with Edson's photos in `library/<id>/` before it is called checked; say what is simplified.

## Card → component

`library/<id>/card.json` keeps every existing field and adds (all optional):

```jsonc
"identity": { "maker": "Seeed", "mpn": "113991114", "lcsc": null, "variant": "plain",
              "match": { "mpn": ["113991114"], "lcsc": ["C20467913"], "text": ["SN65HVD230 CAN Board"] } },
"cravado": "xiao-esp32s3",                 // studio part id, or null until it exists
"model": { "rank": "maker", "url": "…zip", "file": "XIAO-ESP32S3 v2.step", "kicad": null,
           "sha1": "…", "fetched": "2026-11-03", "licence": "not stated", "redistribute": false,
           "cad": { "model_board_normal_direction": "y+", "rotation": {"x":0,"y":0,"z":0},
                    "model_origin_position": null, "model_origin_alignment": null },
           "bbox_mm": [22.48, 17.78, 4.46],
           "checked_against": { "photo": "edson-front.jpg", "by": null, "at": null, "verdict": null, "simplified": null } },
"box": { "w": {"v": 27, "src": "measured", "who": "Edson", "at": "2026-10-30"},
         "h": {"v": 10.6, "src": "measured"}, "z": {"v": 9, "src": "assumed"} }
```

A component finds its card by: `dist/index/parts3d.map.json` (`{"U_CAN": {"card": "waveshare-sn65hvd230", "offset": [x,y,z], "rotZ": 0}}`) first, then `identity.match` against the source_component's `manufacturer_part_number` / `supplier_part_numbers.jlcpcb`.

## `/parts3d` answer (server → view)

```jsonc
{ "ok": true, "glb": "/parts.glb?…", "note": "…", "drills": [ … ],          // as today
  "parts": { "U1": { "rank": "maker", "card": "xiao-esp32s3", "cravado": null,
                     "source": "Seeed wiki", "url": "…", "licence": "not stated",
                     "checked": false, "why": "maker STEP, aligned to the existing pads",
                     "box": null, "asks": [] } } }
```

## Measure → cravado

- `POST /measure-ask {part, card, dim, value, unit:"mm"}` → appended to `asks.json` in the fork with who + when; the box updates at once (`src: measured`).
- `POST /send-to-cravado {ask ids}` (only from a button Edson presses) → cravado's own API: `/api/measure` when the card has a `cravado` id, else `/api/newpart` + `/api/solve` (cravado's session then makes the studio part).

## trilha → cravado

`GET /assembly3d?fmt=stl|glb` → the board (outline, thickness, holes) + every body as placed, plus `GET /assembly3d.json` (board size, part ids, cards, cravado ids, ranks, positions), so cravado can take the board in as a reference for an enclosure. Format follows cravado's README (assemblies / reference parts).

## UI CHANGES (Agent B, 2026-11-03, `view3d.js` only; `ui.html` untouched)

- **Ranks**: each part gets a rank from `/parts3d` `parts[name].rank`. If a claimed model (studio/maker/kicad/lcsc/tscircuit) is not in parts.glb, the part shows as `box`, and its why says so. With no `parts` map, the old behaviour stays: pcb-v3 MEASURED = `box` with dims `measured` (who: "pcb-v3 table"), a GLB body = `tscircuit`, anything else = a footprint `box` with every dim `assumed`. The caption and the Bodies section count all six ranks, show "N real of M" (studio+maker+kicad+lcsc) and the number unchecked. `checked:false` puts a quiet "unchecked" on the row and in the inspector (it does not apply to boxes).
- **Selected part** (tap a row): the inspector shows rank, card, source (linked when `url` is http(s)), licence, cravado, model state and why. Below that is the card's first local photo (`/library/<card>/<src>`; falls back to the first photo; `parts[x].photo` overrides), with `looks right` / `looks wrong`. The verdict is stored in `localStorage["trilha3d.verdicts"]` per card. **TODO (A)**: once `POST /check-model {card, verdict, note}` exists, set `CHECK_ENDPOINT = true` at the top of view3d.js.
- **Size**: shown for box parts, or for any part with `parts[x].box`. Rows w/h/z use cravado's trust square (cravado v2 `trust()`): measured = quiet, datasheet/extrapolated/high = ok, medium = warn, assumed/low = bad, with cravado's word beside the value. One number typed into a field → `POST /measure-ask {part, card, dim, value, unit:"mm"}`, and the box rebuilds at once. The view reads the ask id from `j.ask.id || j.id`. If the server answers 404, the box still updates and the ask is listed as "not saved".
- **Cravado section**: lists the pending asks (`parts[*].asks` plus this session's, minus `sent`/`state:"sent"`). `send to cravado`: the first tap is `POST /send-to-cravado?dry=1 {ids:[…]}` and shows the answer (`note|message|error|sent[]`). A second tap within 12 s sends for real. A page opened with `?dry=1` only ever dry-runs. **For A**: the body is `{ids}`. `board stl` downloads `/assembly3d?fmt=stl`, and `assembly json` opens `/assembly3d.json` in a new tab.
- Verified at 8485 /draw on ss-gambiarra with no console errors. The real `/parts3d` (no `parts` yet) gave the fallback: 14 boxes. A `parts` map mocked in the browser covered ranks, the photo, measure (stubbed, so nothing went into asks.json) and the dry send (404 today). The pcb-v3 MEASURED path was not checked live.
- pcb-v3: when a part is in MEASURED, the measured table wins over a `tscircuit` or `box` rank and over an assumed server box. It loses only to a real model that parts.glb actually carries (studio/maker/kicad/lcsc), or to a server box with a dim marked `measured`. Checked by reading the code (four cases), not live.
- **For A**: on ss-gambiarra, `/parts3d` gives `ok:true, glb:/parts.glb?v=…, note:"cached"`, yet the GLB carries no node with `userData.tscircuit`. The view therefore draws 14 boxes and says "no part bodies". Because of this, no real rank other than `box`, and no "unchecked" mark, has been drawn live yet.
- Known rough edge: on iPad, a typed number commits on blur. Tapping straight into the next dim rebuilds the panel and drops that field: type one, then tap the next.

## CHANGES (Agent A, 2026-11-03, back end)

**Built.** `shapes3d.py` (the ladder, alignment, asks, cravado, assembly; stdlib only), `shapes3d.mjs` (normalizes one model once: STEP via occt / STL / OBJ → board frame, origin from the card, leads read → `models3d/norm-<card>-<hash>.stl` + `.json`), `board3d.mjs` (board slab triangles, three.js ShapeUtils), `parts3d.mjs` (fetch shim reads `file://` from disk; a missed URL is dropped alone, not every model; prints a per-component `report` of what really got a mesh). `server.py`: `parts_glb` resolves every component, writes the injected TEMP copy, rebuilds `parts.glb` when `parts.glb.key` (plan + circuit + map + used cards + scripts) changes; `parts.glb.json` keeps the report so ranks are the ones *achieved* on a cache hit too. The board's `circuit.json` / `.tsx` are never written. Rebuild with every model normalized: ~80 ms (gambiarra), ~230 ms (rev3); first STEP normalization ~1–3 s, once. `OFFLINE=1` rebuilds from `models3d/` (tested after deleting every normalized file); an uncached model falls to `box` for that part only.

**How a model is placed.** Card `model.cad`: `model_board_normal_direction` = the source axis that points out of the board, `rotation` = turn into the footprint's own frame, `origin`/`origin_meshes` = what sits at (0,0,0) (default: bbox centre, lowest point at the board), `drop` = meshes left out (a variant), `pins` = the model's leads in source coords. The normalized STL is injected as `model_stl_url` (absolute path) + `model_board_normal_direction "y+"` + `model_origin_position {0,0,0}` (the converter adds nothing), `position` = the least-squares fit of the leads onto the pads with the same port hints (else the pad centroid) + the map's `offset` (footprint frame, z = standoff), `rotation.z` = the board's rotation + map `rotZ`. `size` is never set. `python3 shapes3d.py check <circuit.json>` reads the built GLB back and prints, per part, pads bbox vs body bbox, centre error, fiducial error (centre of the top 0.5 mm band vs where it should be: catches a wrong turn or a mirror) and lead residuals.

**Endpoints.** `GET /parts3d` (+ `parts`, FORK shape; extra fields only added: `matched`, `fit` {how, pins, rms_mm, max_mm, per_pin}, `bbox_mm`, `verdict`, `simplified`, and for boxes `box_at` [x,y] + `box_rot` = where the box really sits). `POST /measure-ask {part, card, dim, value, unit}` → `asks.json` (`{ok, id, ask}`); the box takes it at once (`src: measured`). `POST /send-to-cravado {ids}`: `?dry=1` returns `would_send` (exact bodies: `/api/measure` when the card has a `cravado` id, `cravado_dims` maps w/h/z to cravado's dim ids; else `/api/newpart` + `/api/solve` with every number in the notes) — **only the dry run was ever called**. `POST /check-model {card, verdict: right|wrong, note}` → the card's `model.checked_against.edson` (+ `history`); Edson's word decides `checked`. `CHECK_ENDPOINT = true` set in view3d.js (the one line). `GET /assembly3d?fmt=stl|glb` and `/assembly3d.json`: board (outline, 1.6, every hole) + every body as drawn (moves, face), mm, Z up, board bottom z 0, copper face up; the manifest lists parts (rank, card, cravado, face, at, rot, bbox) and cravado-ready items (one `drawn` STL; shelf parts as `{"kind":"studio","studio":id,"places":[…]}`).

**Ranks and alignment (built GLB, `shapes3d.py check`).**

| board · part | rank | card | leads fit (rms / max mm) | centre · fiducial err | checked | simplified / verdict |
|---|---|---|---|---|---|---|
| gambiarra U1 | maker | xiao-esp32s3 | 14 · 0.00 / 0.00 | 0.00 · 0.00 | no (no Edson photo) | outline = xiao.tsx outline exactly; USB at the pin-1 end; +2.5 standoff (pin strips, assumed); no strips/castellations |
| gambiarra U_CAN | maker | waveshare-sn65hvd230 | 6 · 0.56 / 0.85 | 0.00 · 0.00 | yes (agent A, photo + calipers) | close: slab 27.18 x 10.08 vs measured 27 x 10.6; terminal leads 4.73 vs 5.1; header row 1.25 from its edge (footprint guessed 2.6); terminal + right-angle header dropped |
| gambiarra SW_L / SW_R | studio | microswitch-sub-lever | 3 · 0.00 / 0.00 | 0.00 · 0.00 | yes (cravado, measured) | C at the hinge end, lever tip toward −y local |
| gambiarra D_5V_L / R | kicad | diode-do41 | 2 · 0.00 / 0.00 | 0.00 · 0.00 | no | KiCad generic DO-41; map rotZ 180 (KiCad pin 1 = K) |
| gambiarra U_PD | box | pd-trigger | — | box_at = footprint outline centre (map offset −10.7) | — | 11 x 28 x 9.6 measured |
| gambiarra V5/PWR/CAN cones, C_BULK | box | — | — | — | — | footprint box, assumed |
| rev3 U1 | maker | xiao-esp32s3 | 14 · 0.46 / 0.46 | 0.00 · 0.00 | no | SMD pads are 0.46 outboard of the castellations (expected) |
| rev3 19 parts | lcsc | — | — | tscircuit's own placement | no | EasyEDA OBJ by C-number, cached in models3d/ |
| rev3 34 parts | tscircuit | — | — | — | — | footprinter bodies |
| rev3 SW_L / SW_R | box | — | — | — | — | wire-cone caps, not switches: no card on purpose |

Studio `url` = cravado's part page on `edsons-macbook-pro.local:8874` (the server itself GETs 127.0.0.1). Motor cards match by exact MPN only. Cards: gim4305-10 (studio, not on any sandbox board), gim4310-10 / wcmcu-1051 / zk-u485 (box with cravado words, `cravado: null`), driver-leads (kicad GH 3-pin URL checked 200, **no consumer** on any board), new `microswitch-sub-lever`, new `diode-do41`.

**Known gaps / flags.**
- **For Agent B / view3d:** (1) boxes are drawn at the component centre (= the pads for a module) and turned by the pads' w/h: U_PD's pads span 7.6 x 2.4, so its 11 x 28 box comes out 10.7 mm off AND turned 90°. Use `parts[x].box_at` + `box_rot` (box w along the footprint's x turned by box_rot) when present. (2) Bare-face parts are mirrored with `scale(1,1,-1)`: fine for boxes, but a real model comes out mirror-handed (XIAO, CAN board). `/assembly3d` copies the view (same mirror) so both agree; a proper flip is a rotation. (3) `MEASURED` is keyed `"pcb-v3"` and the view reads `MEASURED[proj]`, but the sandbox board's project is `the-source-pcb-v3`, so the measured table does not draw in the fork (pre-existing, from the sandbox folder name; live trilha unaffected; found by reading the code, not live). One-line fix in the view. `/parts3d` there: ok, 15 tscircuit, no card matches.
- **For the Trilha session (handedness, not fixed here):** gambiarra's XIAO DIP, CAN and PD footprints are drawn as each module's own top view while they sit on the bare face. If trilha's drawing is the copper-face view, these come out mirrored (xiao.tsx's own note says the rule bites exactly through-hole parts from the bare face). The lead check matches by port name, so it fits as drawn.
- U_CAN depth: the 2-pin CAN jumper header is populated (edson-back.jpg) and kept, so the body stands 10.15 mm off the board face (4.04 without it); gambiarra's hang room is ~8.8 mm. Its real height is one caliper ask.
- The Waveshare footprint guesses (header 2.6 from the edge, terminal 3.5, 5.1 apart) disagree with the STEP (1.25, 3.92, 4.73) by up to 0.85 mm; Edson's calipers decide.
- XIAO card unchecked until an Edson photo is in `library/xiao-esp32s3/`. Colours: one per part (`model.color`), STEP colours are lost by the normalization.
- No shelf parts are added here: cravado adds them on Edson's word; until then only gim4305-10 and microswitch-sub-lever are `studio`.
- **Round 2 (after A's CHANGES):**
  - **Box placement:** box parts now use `box_at` and `box_rot` (w along the footprint's x, turned by box_rot). U_PD now spans x −5.5..5.5, y −17.2..10.8 (11 × 28, centred at [0, −3.2]), over its pads, no longer off and turned.
  - **Bare face:** real bodies there are turned over with a 180° rotation about an axis in the board plane through the pads' centroid. The axis is the one that moves pin 1 least; on a tie, or with no `.pin1`/`.1` pad, it is the body's long axis. Holder determinant: +1 for every real body (none mirror-handed), −1 for boxes, which still use the z mirror.
  - **XIAO check:** USB-C overhangs at the −y end, the D0 (pin 1) / VBUS end. U1's pins are named D0…, so `.pin1` does not find them and the long-axis rule decided.
  - **Handedness (for the Trilha session, as A flagged):** turning a body that was drawn as the module's own top view puts D0's lead over the VBUS pad, the row across. The view now shows the drawing's mirror instead of hiding it.
  - **pcb-v3 table:** `MEASURED`/`LEGEND` are now looked up via `measKey()`, so `the-source-pcb-v3` falls back to `pcb-v3`. Not seen live.
  - **Verified** on gambiarra at 8485: 2 studio · 2 maker · 2 kicad · 8 box · 3 unchecked. The U1 inspector shows maker, Seeed source, licence, unchecked and the Seeed photo. No console errors.

## MODULE3D (2026-11-03, photos + a few measures → a module's 3D)

Research: `system/optimize/research/2026-11-03-photos-to-module-3d.md`. How-to + photo intake: `module3d/README.md`.

- **New rank `composed`** (ladder: studio · maker · **composed** · kicad · lcsc · tscircuit · box): a card with `model.spec` (`library/<card>/module.json`) is built by `module3d/compose.py` (build123d 0.13 in `~/.venvs/trilha-3d`, a subprocess; server.py stays stdlib) into `library/<card>/composed/<card>-<tag>.stl/.step/.glb/.json`, then normalized like any model; the holes' `pin1/pin2` come from the build, so the lead fit puts them on the pads. Board slab + holes from measured dims; components = KiCad packages3D STEPs (cached in `module3d/cache/`) or parametric bodies, at photo-scaled positions; every dim in cravado's words with sigma, tol, touches.
- **Ask rule**: asked = touches something (host · keepout · enclosure) AND sigma > tol; ranked sigma/tol × weight (3/2/1). `/parts3d` `parts[x].dims` = the asked dims (ranked, `ask`, `q`, `figure`, `why`) then the measured ones that touch something; `parts[x].module` = spec, step, glb, tag, bbox, placed, asks.
- **Measure → rebuild**: `/measure-ask` with `dim` = a spec dim id overrides it (`measured`); the composed cache key = spec + compose.py + that card's asks. `add_ask` now takes 0/negative values for non-box dims (a flush USB-C is 0).
- **PD trigger** (`library/pd-trigger`): Edson's 3 DtMF photos of Nov 2 (`studio/dtmf/inbox/Trilha/dtmf-2026-11-02_16-18-*`) copied as `edson-front/side/back.jpg` (the "no photos yet" premise was wrong). Read at 34 px/mm (11 and 28 agree to 0.1 %): USB-C 16P top-mount (GCT USB4105 stand-in, HRO has no KiCad model), parametric 3-way DIP (KiCad 9.78 × 9.8 body), ESSOP-10 CH224K-like chip (KiCad SSOP-10-1EP) + 4 passives + 4×0603 array on the back, GND/VBUS holes. Silkscreen last digit unclear: HW-443 (goughlui review) or HW-448 (card). Map `U_PD.model_offset = [0,0,0]` (the box keeps `offset` −10.7).
- **Checks**: `shapes3d.py check`: U_PD composed, leads 2 · 0.00 (by construction: proves nothing about the real holes), body 11 × 28 × 9.6 = the measured box. Live at 8485 /draw (new tab, closed): caption 2 studio · 2 maker · 1 composed · 2 kicad · 7 box; U_PD inspector shows composed, the photo, Measures with the 5 asks; typing 3.3 for hole_from_far_end rebuilt the model (body moved 0.5 mm) and the ask list re-ranked; that test ask was removed from asks.json afterwards. No console errors.
- **View edits (view3d.js only)**: RANKS/REAL + `composed`; the Bodies hint; `selSect` renders `P.dims` as Measures rows (asked first, question + caliper figure under each); `wireSel` reads the row's `data-v` (0 allowed); `measure()` resets `glbState` for a non-box part so the rebuilt body loads. `server.py`: `/library/` also serves `.step/.stl/.glb`. `ui.html` untouched.
- **Open**: (1) U_PD is 9.6 tall and hangs on the bare face where gambiarra's hang room is ~8.8 (cravado 11-03): not fixed, flagged. (2) The footprint's 3.3 mm hole guess vs the photo's 3.8: the body now sits 0.5 mm toward the USB-C end of the drawn outline until ask 1 is measured. (3) **POLARITY, for the Trilha session (not fixed here):** the lead fit (shapes3d, board top-view frame) puts the model's VBUS hole on VOUT_P (+x) as modules.tsx draws it. But U_PD is THT, so it sits on the bare face, and its pads are named `U_PD.VOUT_P` / `U_PD.VOUT_N` (no `.pin1`), so the view's turnOver falls to the long-axis rule: flip about y, x mirrored about the pads' centre. **In the 3D view the VBUS hole lands on the VOUT_N (GND) pad.** That is the handedness flag above at its most dangerous: if trilha's drawing is the copper-face view (top view), the module put on the bare face as drawn feeds 15 V into GND. Found from the code path and the pad names; the screenshot agrees (the body stays inside the board, not swung 14 mm off). The cardboard fit test that modules.tsx asks for decides. (3b) The holes sit 0.3 mm toward VBUS (photo), so the body is 0.3 mm off the drawn outline in x (−5.8..5.2) as well as 0.5 mm in y; asks 1 and 3 settle both. (4) STEP colours per component are in the .glb/.step only; the board view uses one colour (`model.color`).

## MEASURE SHEET (2026-11-03, cravado's measure screen beside the 3D panel)

Edson's ask: tapping a measure opens a sidebar with the actual drawing of what to measure, the way cravado does it and with the same engine, and the number is typed there.

- **What he sees**: in the 3D view's Selected part, Measures (module3d) and Size (box) are rows (trust square · name · value · cravado word), with no inline field. A tap opens `#v3sheet` over the stage's right edge, beside the inspector. It holds: one numbered square per measure (as in cravado's dots, asked ones carry their rank) · the drawing (one dim lit in aurum, the rest ash; view tabs `holes · back · side · 3d`; tap the drawing for the next view) · the dim id + card + ask rank · the question · now (trust square + cravado's word + who/ref) · face · caliper (where it goes) · why · the number on cravado's keypad (+ a `±` key on module dims, since a set-back USB-C is negative; hardware digits, `.`, `-`, Backspace, Enter = save, Esc = close, `.` and `±` checked with synthetic keydown/taps) · note · `next →` · `close` · `save →`. Save = `POST /measure-ask {…, note}`. The model rebuilds as before (`measure()` → `show()`), then the next open ask comes up from the **rebuilt** list, because ranks move. The `3d` tab is cravado's own viewer (`//<hostname>:8874/view.html?file=<composed stl>&marks=…`, VIZ.md). It loads only when tapped, and the asked distance shows as an aurum mark.
- **Engine**: `module3d/figures.py` imports `studio/cravado/figures.py` (Sheet, hdim/vdim/leader, lab, fmt) and `figures_shape.py` (shape_top/shape_side) **read-only**, by file path via importlib (they register as `figures`, so this file's own name never shadows them). It always runs as a subprocess with `python3 -B -I`, so no `__pycache__` is written in studio/cravado (checked: its pyc dates unchanged). `back` / `holes` = `figures_shape.shape_top` on the module turned to the back, USB-C up (x' = x, y' = −y), so cravado's `hole_dims.edge` (from −y) is the far end. A one-hook subclass of cravado's `Sheet` adds the GND-to-edge dimension and a window (the `holes` detail, or a tighter fit). `side` = our own view drawn with cravado's `Sheet` + grammar, because `shape_side` cannot put pin tails under the slab and cuts a 28 × 1.6 slab to one end. Box parts: `shape_top` / `shape_side` of `{w: w, d: h, h: z}` (trilha h = cravado d). The SVGs carry cravado's classes only. view3d.js copies measure.html's `.dwg` rules as they are written, so the drawings look like cravado's.
- **Files**: `library/<card>/figures/<dim>-<view>.svg` + `index.json` (views, face, caliper, q, why, marks, stl) + `.key`. `shapes3d.module_figures()` redraws them after every compose build and on a cached build when the key changes (composed tag + the adapter's and cravado's two files' sha1). `module_dims` rows add `figs [{view,url?v=tag}]`, `face`, `caliper`, `mark`, `stl`, and keep `q` / `why` after a dim is measured (compose replaces the spec's `ask` with the ask id). `module.json` dims gain `"sheet": {face, views[, caliper]}` (for the PD: holes/back/side, side for standoff/usb/board_t). That changed the spec, so the PD rebuilt once: tag **e3688b0d48** is now the baseline. Box parts with no card: `GET /figure3d?q={"name","dims":{w,h,z},"dim","view"}` → svg on demand (nothing written). `add_ask` keeps `note`. `/library/…svg` was already served.
- **Verified** at 8485 /draw in new tabs, both closed. U_PD → measure 1 → sheet with the `holes` drawing (`?` lit on the far-end distance) and the full ask text. Typed 3.4 (keypad) + a note → save → `A1` in asks.json with the note → compose rebuilt (abdef18829) → the list re-ranked, standoff opened next with its side drawing. Measured `hole_from_far_end` reopened as 3.4 measured, and the `3d` tab showed cravado's viewer with the composed PD and the `3.4` mark. C_BULK (box) z → `/figure3d` side drawing. No console errors. U_PD was picked from the Parts list (it sits on the bare face, under the board in the default view), not by tapping it in 3D. **Restored**: asks.json `[]`, `composed/` + `figures/` copied back from the pre-test snapshot (`~/.local/share/trilha-3d/snap-measure-sheet/baseline`); `/parts3d` answers tag e3688b0d48 again; the test build's `models3d/norm-pd-trigger-composed-92ecd3da38fc.*` was deleted (parts.glb* rebuilt from the restored inputs). Server 8485 restarted for the shapes3d/server changes: `nohup python3 -u server.py --port 8485` from studio/trilha-3d (PPID 1, own process group), log `~/.local/share/trilha-3d/server-8485.log`. The test found one bug, now fixed: a measured dim's `ask` became a string and crashed the figure build.
- **Limits**: drawings are square (cravado's Sheet), so the long side view uses about half the height. The `holes` detail crops the 28 mm dimension at its top. The `Ø 1 ×2` leader sits close to the far-end dimension. The part's parts (USB-C 8.94 × 7.35, DIP, chip) are drawn dashed from the spec/stand-in sizes, not measured. The sheet covers the right end of the bottom tool row while it is open. Only the PD has a module spec; other module3d cards get the default `back + side` until their `module.json` names views (`sheet`). Not tried on the iPad itself.

## REVIEW 2026-11-04 (code review + tests + timings, before the merge into studio/trilha)

Scope: fork vs live `server.py`, `view3d.js`, `parts3d.mjs`, `shapes3d.py/.mjs`, `board3d.mjs`, `module3d/`. Fork-only edits (port 8485, the `raio_load` stub, titles, pointers, sandbox) left alone. Only files in `studio/trilha/` were written; `asks.json` (Edson's A1 to A5), `sandbox/` and `library/` were snapshotted and restored, then checked byte for byte.

**Bugs found and fixed (fork only)**
1. **One bad part took the whole ladder down.** A `TimeoutExpired`, or garbage stdout from `shapes3d.mjs` or `compose.py`, or cravado's folder missing (`_sha1_file` of `figures.py`), raised out of `resolve()`. `parts_glb` then fell back to "ladder failed" and every real model on the board was lost. Now each rung (studio · maker · composed · kicad) is tried alone, and a failure is a note on that part. A placement that raises restores that part's cad. `module_figures` is cosmetic and never raises.
2. **Concurrency on the threading server.** `add_ask`, `check_model` and `cravado_send` read, changed and wrote with no lock: two quick saves gave duplicate ids or lost an ask (test: 24 threads). `_atomic_write` used one fixed `path.tmp` for every writer. `resolve` (normalize + compose writing shared files) ran outside `_parts_lock`. Fix: `mkstemp` beside the file + one rename, one lock for asks and cards, and `resolve` holds `_LADDER`. `parts.glb.json` and `.key` are now written atomically.
3. **Footprint boxes turned twice.** `pcb_component.width/height` are in the board frame (D_5V: w 2, h 12.16 at rot 90), but `box_rot` turns the box from the footprint frame. So every rotated footprint box (gambiarra PWR_L/R, CAN_L/R…) drew 90° off, unlike live. `box_for` now swaps w/h for 90/270.
4. **Absolute paths broke the merge.** `composed/last.json`, the composed meta (`stl/step/glb`) and `figures/index.json` (`stl`) held `…/studio/trilha/…`. After the merge, live trilha would have read the fork's files. They are now read by name inside the card's folder. `last.json` stores a basename, and the figures key includes the folder.
5. **SVG injection.** `/figure3d` reflected `q.name`, `what` and `src` as raw text into an `image/svg+xml` answer, and the view inserts the SVG with `insertAdjacentHTML`. The adapter now escapes every string, makes every value a number, and accepts only cravado's own words as the source. Drawings for the PD are byte-identical.
6. **No memory of failures.** A missed fetch or a failed compose was tried again on every `/parts3d`. On a hanging network that cost up to 60 s per model per request. Failures are now remembered for 300 s (`FAIL_TTL`).
7. `apply_report` checked only `mesh`. An lcsc or maker model that parts3d.mjs stripped is drawn as the footprint body, so it is now ranked `tscircuit`, not the model's rank.
8. `match_card`: an empty `mpn`/`lcsc`/`text` in a card matched every part without an MPN. Box asks matched by part **name** leaked to other boards. They now need the same board, unless they carry a card.
9. cravado answering 200 with HTML (> 84 bytes) counted as a shelf model. `_is_stl` now checks the bytes.
10. `compose.py` wrote its meta (the cache's "build done" mark) non-atomically, so a killed build left a broken cache forever. It now writes a temp file and renames it, and a corrupt meta is rebuilt. `figures.py` writes `index.json` the same way.
11. `/measure-ask`, `/check-model` and `/send-to-cravado`: a bad `Content-Length` or a non-object body gave a 500 or a dropped connection. Both are now 400. `/library/…%00…` killed the request thread and is now 404. `/assembly3d?fmt=stl` with no node gave a `TypeError` and now gives a plain message.
12. **No-card boards drew differently from live.** (a) Every board opened in 3D got a `models3d/` folder, Edson's real boards included. It is now made only when a part has a card. (b) Box parts with no card and no map entry got `box_at` = their pad centroid. On wire cones that is 1.4 mm off the footprint's centre (ss-rev3 SW_L/R, gambiarra V5/PWR/CAN ×6), so the view moved them. Now such parts get no `box_at`/`box_rot`, and the view and `/assembly3d` use live's centre and turn rule. Checked on the real library: pcb-v3, ss-rev1/2/3 and smd-test. pcb-v3 and smd-test match no card (the temp circuit is the circuit). ss-rev1/2/3 match only U1 = XIAO (by MPN, by design).
14. `composed_file` ran compose.py with the inherited environment, so a KiCad miss in a test went to gitlab. It now passes `TRILHA3D_KICAD_RAW`.
13. view3d.js: a measure on a real body loaded a new GLB and never freed the old one (geometry, materials, textures). It is now freed after the new scene is up. A broken CSS selector (`.tap .tap:active`) and a stale comment are fixed.
- **Cleanups:** `glb_parts` is now `glb_meshes`' points (one GLB reader). The `__main__` block moved to the end. Unused build123d imports and the `+ 0` are gone. `check_model` accepts only `[A-Za-z0-9][\w.-]*` ids.

**Tests** (`tests/`, stdlib unittest, offline, temp dirs, server on 8496, never 8481/8485, never a cravado write)

```bash
cd studio/trilha-3d && ~/.venvs/trilha/bin/python -m unittest discover -s tests -v     # 104 tests, ~45 s, all green
```

- New: `common3d.py`, `test_shapes3d.py` (23), `test_server3d.py` (8), `test_module3d.py` (7). 104 in all. See `tests/README.md` for what each covers.
- The 66 live tests still pass on the fork (the fork's server is the one under `test_server.py`). Under Homebrew python, 3 numpy tests skip as before.
- Every new test hashes the real `asks.json`, cards, figures, pointer files and sandbox inputs before and after.
- The concurrency test fails on the old `_atomic_write` and lock (checked by patching them back).
- Seams: `TRILHA3D_LIB`, `TRILHA3D_ASKS`, `TRILHA3D_CRAVADO` and `TRILHA3D_KICAD_RAW` (env, unset = today's values). `figures.py` and `compose.py` read them too.

**Timings** (in-process `parts_glb` on scratch copies, cravado up, M-series Mac; before → after)

| | ss-gambiarra (14 parts) | ss-rev3 (56 parts) |
|---|---|---|
| warm `/parts3d` (cached) | 2–4 → 2–3 ms | 7–8 → 6–7 ms |
| cold, models normalized (converter) | 403 → 281 ms | 487 → 436 ms |
| first normalization of every model (occt) | ~4.0 → 3.9 s, once | ~1.2 s, once |
| compose rebuild (PD, build123d) | 3.0 s, once per measured number | — |
| figures (PD, 15 SVGs) | 30 ms | — |

The hot path needed no work: `resolve` costs 2–8 ms warm. The cold gains are noise or the warm node cache. view3d: `show()` frees boxes, board and copper, and now old GLBs too. Pointer listeners are registered once (`mount()` runs once per page: `ui.html` `render3d`).

**Risks for the merge**
- `asks.json` does not merge. Live trilha would recompose the PD without Edson's five measured dims (A1 to A5, `sent: false`). Carry them over deliberately.
- Each sandbox `parts3d.map.json` must be copied beside its real board's circuit.json. Gambiarra's parts all match by `identity.match` too, but the map carries the offsets (U1 +2.5 standoff, U_PD −10.7 box / model_offset 0) and the diodes' rotZ 180. Without it the bodies sit wrong.
- First open of a real board fetches the maker and KiCad models and normalizes them with occt (seconds, once per board in `<board>/models3d/`, ~16 MB on gambiarra). Offline with an empty cache, those parts are boxes (and now say why).
- Merging needs `~/.venvs/trilha-3d` (build123d 0.13) for `composed`. Without it the PD is a box with a note.
- `compose.py`'s sha is in the build key and the tag, so editing it (this review did) rebuilds the PD once (~3 s) on the next `/parts3d`. The geometry is the same.
- `models3d/` keeps every old `norm-<card>-<key>.stl` (gambiarra: 6 PD builds). Not pruned on purpose (two parts of one card may need two keys). Clear by hand if it grows.
- Live's `/rascunho/` and `/modules/` have the same NUL-byte request crash. They are pre-existing, harmless (only that request fails) and not fixed here.
- Not seen live in a browser this round: the view3d edits (GLB freeing, CSS) were checked with `node --check` and by reading the code. The box turn fix was checked through the `/parts3d` numbers at 8485 (PWR_L 10.3 × 4.85 @ 270 = live's 4.85 × 10.3).
- Server 8485 is restarted on the final code (`/parts3d` same ranks: 2 studio · 2 maker · 1 composed · 2 kicad · 7 box). Afterwards sandbox/, library/ and asks.json were restored to the snapshot and checked byte for byte (sha1 of every file), so the next open rebuilds parts.glb and the PD once.
