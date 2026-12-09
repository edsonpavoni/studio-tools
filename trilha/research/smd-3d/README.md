# smd-3d — the prototype behind PLAN-SMD.md

2026-10-22. The proof that tscircuit can turn a `circuit.json` into real SMD
package bodies, offline, in a third of a second. Nothing here is wired into the
tool yet; this is the evidence the plan stands on.

## Run it

```bash
cd studio/trilha/research/smd-3d
npm i --ignore-scripts          # the flag is required: jscad-electronics 0.0.238 ships a broken install script
node togl.mjs <circuit.json> out.glb          # parametric bodies only, no network
MODEL_CACHE=./models node cached.mjs ...      # part-specific models (LCSC/KiCad), fetched once then served from ./models
OFFLINE=1 MODEL_CACHE=./models node cached.mjs ...   # refuses the network, proves the cache
```

Pins that matter: `circuit-json-to-gltf@0.0.155`, `circuit-json@0.0.532`
(0.0.426 crashes). The global `tsci` (0.0.1668) bundles converter 0.0.96, which
draws SOT-23 as a box and fails QFN: do not use `tsci export -f glb`.

## What is here

| file | what |
|---|---|
| `togl.mjs` | circuit.json → GLB, 8 lines |
| `cached.mjs` | fetch shim: model URLs served from `$MODEL_CACHE` |
| `nonet.mjs` | blocks fetch, proves the parametric path is offline |
| `smd-test.tsx` / `smd-test.glb` (now in `../../tests/fixtures/`) | 0402, 0603, 0805, LED, SOIC-8, SOT-23, QFN-16, TSSOP-14, SOT-223@90°, header: every one a real body |
| `smd-test-old-tsci.glb` (in `tests/fixtures/`) | the same board through the old global tsci, for contrast |
| `C2040.tsx` / `rp2040-easyeda.glb` (in `tests/fixtures/`) | `npx easyeda@0.0.380 convert -i C2040`: a part-specific model via modelcdn.tscircuit.com |
| `the-source-pcb-v3.glb` (in `tests/fixtures/`) | The Source: every part reads as a pin header, because the footprint string names pads, not parts |
| `glb2stl.py` / `glbinfo2.py` | stdlib GLB inspection and split (glTF frame = (−x, z, y) of PCB) |

Licences: circuit-json-to-gltf and jscad-electronics are MIT. Nothing here comes
from OpenPCB or easyeda2kicad (both AGPL).
