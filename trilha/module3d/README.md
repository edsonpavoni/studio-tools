# module3d: a PCB module with no maker model, built from photos + a few measures

Research: `system/optimize/research/2026-11-03-photos-to-module-3d.md`. Fork contract: `../FORK.md` (MODULE3D).

```
library/<card>/module.json        the spec: dims (cravado words + sigma + tol + touches), holes, components
library/<card>/edson-*.jpg        Edson's photos (front, back, side), the source of every "estimated (photo)"
library/<card>/composed/          <card>-<tag>.stl/.step/.glb/.json (only the latest build) + last.json
module3d/compose.py               build / asks (build123d, ~/.venvs/trilha-3d)
module3d/cache/                   KiCad packages3D STEPs, fetched once (CC-BY-SA 4.0 + design exception; never republished)
```

```bash
P=~/.venvs/trilha-3d/bin/python        # venv: uv venv --python 3.12 ~/.venvs/trilha-3d && uv pip install build123d==0.13.0
$P -I module3d/compose.py asks  library/pd-trigger/module.json --asks asks.json     # the ranked ask list
$P -I module3d/compose.py build library/pd-trigger/module.json library/pd-trigger/composed --asks asks.json
python3 shapes3d.py check sandbox/ss-gambiarra/dist/index/circuit.json               # the body vs its pads, from parts.glb
```

The ladder runs it by itself: a card with `model.spec` is the `composed` rung (after maker, before kicad). `/parts3d` rebuilds
when the spec, compose.py or that card's asks change (~4 s with build123d, else cached). A number typed in the 3D panel's
**Measures** (`POST /measure-ask {part, card, dim: <spec dim id>, value}`) overrides that dim (`src: measured`) and the model
rebuilds. `w / h / z` asks map to the spec's `ask_alias` (board_w, board_l, total_h).

## The ask rule: ask only what touches something

A dim is asked when **it touches something** (`host` pads/holes · `keepout` copper under or room over/under the module ·
`enclosure` wall, opening) **and** its sigma is larger than the tol of that contact. Rank = sigma / tol × weight
(host 3, keepout 2, enclosure 1). Sigma by source: measured 0.05, datasheet 0.1, extrapolated 0.3, estimated (photo) 0.4,
assumed 1.0 (a dim may set its own). Dims that touch nothing (where the chip sits, passives, the DIP's body) stay
`estimated (photo)` and are never asked. Derived dims (`expr`) are `extrapolated` until all their inputs are measured.

## Photo intake (the next session)

1. Photos land as `library/<card>/edson-front.jpg`, `edson-back.jpg`, `edson-side.jpg` (+ `edson-*.jpg` extra), and in the
   card's `photos`. From DtMF they arrive in `studio/dtmf/inbox/<session>/`: copy them, never move them.
   Best shots: straight down on each face (phone parallel, 15–20 cm, flat on a white sheet, a ruler or the calipers beside
   it), one side view at board height, everything in focus.
2. **Vision pass** (Claude reads the photos): crop the board with `sips -c H W --cropOffset Y X`, then
   - scale = the measured length (and width) in px; the two must agree within ~2 %, else the photo is tilted: re-shoot;
   - name every part: connectors, chips (pitch, pin count, package), passives (size codes), switches, holes/pads; read the silkscreen;
   - read each position in the photo view (u from the left edge, v from a named end), turn it into the module frame
     (written in `module.json` `frame` + `photos.scale`), and mark it `estimated (photo)` with its px reading in `ref`;
   - the back photo is mirrored: write which way it was turned.
3. Pick models: KiCad packages3D STEP by package name (check that the URL answers 200 first; e.g. the HRO USB-C has no model,
   the GCT USB4105 stands in), else a parametric body in `compose.py` (`param_body`). Never a model whose number would hide a
   measured dim (the PD's DIP is parametric so its height hangs on the measured 9.6).
4. `compose.py asks` → the 3–5 asks; put them to Edson one at a time (figure = where the caliper goes). Each answer goes
   through the 3D panel or `POST /measure-ask`.
5. Check: `shapes3d.py check` (body bbox vs the measured box), the 3D view at :8485 (tap the part, the photo beside it),
   then Edson's *looks right* sets `checked`. The lead fit residual is 0 by construction (the pins come from the same spec):
   it proves nothing about the hole position; only the caliper does.

## Licences
build123d Apache-2.0 · OCP/OCCT (LGPL-2.1 OCCT) · KiCad packages3D CC-BY-SA 4.0 with the design exception (a model used in a
design is not a derivative; kept local, never republished as a library). compose.py and the specs: ours (MIT, like trilha).
