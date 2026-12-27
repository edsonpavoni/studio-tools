# The viewer

**One 3D viewer for the whole studio.** Every time a session shows Edson a model, it embeds this one. No session writes its own three.js page, loads a CDN, or invents another set of keys. The viewer lives in cravado (`studio/cravado/viz.js`), served by its server on **:8874**, which the iPad runner keeps alive from login.

What Edson gets everywhere: a model on black, bone edges, an ash grid at the lowest Z, the bounding box in millimetres in the corner, the same ten keys and the same tap row under the model (36 px since 2026-10-26, layers 28 px) (Edson, 13:42: "beautiful, and useful"). Z stays up, as in CAD.

## The keys
`1` front · `2` back · `3` left · `4` right · `5` top · `6` bottom · `7` iso (home) · `8` ortho / perspective · `9` edges only · `0` fit. Also `f` fit · `o` ortho · `e` edges on/off. Bare digits, no modifiers (the iPad has none; Cmd+digit switches tabs). The same ten as a 44 px row under the model, on every device. Drag orbits, two fingers or wheel zoom, right-drag or two-finger drag pans.

## Embed it: the iframe (the default)
Two lines on any page, on any port. The address is built from the page's own hostname, never `localhost`: on the iPad the Mac is `edsons-macbook-pro.local`.
```html
<iframe id="viz" style="width:100%;aspect-ratio:1;border:0"></iframe>
<script>viz.src=`//${location.hostname}:8874/view.html?file=${encodeURIComponent('artworks/x/out/part.stl')}`</script>
```
`view.html` parameters, each model one repeatable:
- `part=<studio part id>` · the canonical model of a studio part from the shelf, rebuilt by the server when its numbers changed.
- `file=<path under 0000 AI>` · an STL on disk, relative to the `0000 AI` folder or absolute. Served by cravado (`/file/…`, model files only), so there is no CORS to set up on your own server.
- `src=<url>` · any URL whose server sends CORS headers.
- `assembly=<path to an assembly folder or assembly.json>` · a whole assembly in cravado's format: every item a layer, studio parts placed from the shelf, colours and opacity from the manifest.
- `view=7` initial key · `grid=0` · `edges=0` · `layers=0|1` · `row=0` (no tap row) · `row=touch` (tap row only where there is no keyboard) · `units=m|cm|in` (STL has none; mm is assumed) · `lang=pt` · `marks=<json>` (on the first model, below).

Drive it from the host with `postMessage` (no reply needed to work):
```js
viz.contentWindow.postMessage({ cravado: 'view', n: 5 }, '*');          // also: fit · ortho {on} · edges {on, only} · show {name, on}
viz.contentWindow.postMessage({ cravado: 'load', models: [{ file: '…' }] }, '*');   // or 'add'; a model may carry stl: ArrayBuffer
addEventListener('message', e => { if (e.data.cravado === 'ready') console.log(e.data.bbox, e.data.failed); });
```
Keys reach the iframe once the pointer has entered it (the viewer takes focus itself).

## Embed it: the module (when the page needs the controller)
```html
<div id="v" style="aspect-ratio:1"></div>
<script type="module">
const { mount } = await import(`//${location.hostname}:8874/viz.js`);
const v = mount(document.getElementById('v'), { models: [{ file: 'artworks/x/out/part.stl', name: 'part' }] });
</script>
```
No importmap is needed and a host page's own importmap cannot collide: the module imports its vendored three.js (0.160, in `vendor/`) by relative path. The server sends CORS headers on `viz.js`, `vendor/`, `/file/` and `/api/`.

`mount(el, opts)` → `v`:
- `opts.models[]`: `{ part }` · `{ file }` · `{ src }` · `{ stl: ArrayBuffer }` · `{ assembly }`, each with optional `name`, `color` (`bone` default · `ash` · `accent` · `ink` · a hex), `opacity`, `at [x,y,z]`, `rot [rx,ry,rz]` in degrees, or `places [{at, rot}, …]` for several copies, `marks`, `visible`.
- `opts`: `view` (initial key), `grid`, `edges`, `layers` (the tap list of layers; on by itself with more than one model), `row` (true default · 'touch' · false), `units`, `lang`.
- `opts.look: 'today'` keeps the drawing from before 2.5 (lights fixed in the room, pale lines) · `opts.human: false` leaves the person out of the row.
- `v.human(on?)` · `v.hasHuman()`: the person of the row (below).
- `v.view(n)` · `v.fit()` · `v.ortho(on?)` · `v.edges(on?, only?)` · `v.show(name, on)` · `v.load(models)` · `v.add(models)` · `v.items()` · `v.bbox()` · `v.ready` (a promise) · `v.dispose()`.
- The element fires `cravado:ready` with `{bbox, failed}` after every load.

## Marks: pointing at a feature
Given only an STL, a feature is named with a mark in CAD millimetres, drawn in aurum over the solid (depth test off, so a hole axis shows through the wall), its label in 11 px mono:
```json
[{"axis": [16, 16, 7.6], "dir": [0, 0, 1], "len": 30, "label": "Ø4.85"},
 {"pt": [0, 0, 30], "label": "rotor face"},
 {"box": [[-20, -20, 0], [20, 20, 15.2]]},
 {"line": [[0, 0, 0], [0, 0, 30]], "label": "30"}]
```
Or export the feature as its own STL and load it as a second model with `color: 'accent'`.

## What the viewer does on its own
Creased normals at 30° (curved faces look smooth, edges stay sharp) · edge lines skipped above 300k triangles (an organic mesh would turn every face into an edge) · renders only while the camera moves (the iPad's battery) · two cameras, the target kept on the ortho/perspective switch · `fit` from the union of the visible layers · `units?` in the caption when the model is smaller than 1 mm.

## Many pieces at once (2.5)
Items have an `id` (their place in the assembly's list) because names repeat. `show`, `select` and `fitTo` take a name, an id or a list. `v.visible(id => true|false)` sets all of them in one go · `v.kin(id => ({ with: [ids], near: [ids] }))` says who is lit with a piece · `v.raise(id => mm)` pulls apart, `v.raise(null)` puts back · `v.turn(deg)` is the model's own front (keys 1 to 4 and 7 follow it) · `v.parts()` gives the meshes, read only.

## The drawing (2.5, 2026-12-24)
The light comes from the eye, a line is a darker tone of its own piece, a near-black piece is raised to a dark grey with a pale line. A selected piece is gold. Edson's scale figures (`escala humana N`, `escala-N.stl`) are never raised: they stay black. Key 9 (edges only) keeps the pale lines, because dark ones would vanish on black. Do not add lights or recolour lines from outside.

## The person (key `h`, the last button of the row)
One tap puts one of Edson's figures beside the model, 1.75 m, on its floor; one more takes it out and the view goes back. Drag the figure to walk it on the floor; a tap on it changes who it is (man, woman, kid, seated, wheelchair, cyclist). It lives in the view only: nothing is written, it is not in `items()`, the caption still measures the model. When the assembly has its own figures (`escala.place`, PROTOCOL §30), the button hides and shows those. From a host: `postMessage({ cravado: 'human', on: true }, '*')`.

## Saves and long lines (2026-12-26)
`v.reload(files)` swaps only what changed: camera, light, what is hidden and what is pulled apart stay, also when the files were renumbered. A model that fails to load is named under the drawing and tried again; the last good shape stays. At rest nothing is drawn. `fastgeo.js` (welding and edges) is imported by viz.js and must sit beside it.

## What not to do
No own three.js page. No CDN. No `localhost` in an embed. No second set of keys. If the viewer lacks something, ask the cravado session; the change lands here for everyone.

## fitbox (2026-10-22)
Frame a fixed box instead of the parts, the caption still measures the parts: `view.html?…&fitbox=[[x0,y0,z0],[x1,y1,z1]]` (mm), `mount(el, {fitbox})`, `viewer.fitbox(box|null)`, or the bridge message `{cravado:"fitbox", box}`. Made for forno (a whole print bed at a set zoom). The floor grid stays sized to the parts.
