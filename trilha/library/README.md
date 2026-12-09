# trilha · library

One folder per kind of part: `library/<id>/card.json` + its pictures and PDFs. The **look** module (`modules/look.js`) shows the card of whatever is selected, in the order Edson works (Oct 27 14:34): his own photo first, the pinout and drawings large (each opens full size in a new tab), how it is wired on this bench, the facts, the links, and an image search for what the card does not have yet.

```json
{ "id": "xiao-esp32s3", "name": "Seeed XIAO ESP32-S3", "search": "XIAO ESP32S3 pinout",
  "photos": [{"src": "edson-front.jpg", "cap": "Edson, Oct 27"}],          // local file in this folder, or an https URL
  "pinout": [{"src": "https://…/front_pinout.png", "cap": "front (Seeed)"}],
  "links":  [{"t": "Seeed wiki", "url": "https://…"}],
  "facts":  [["D4 · D3", "GPIO5 · GPIO4: CAN TX · RX"]] }
```

A bench part names its card with `"lib": "<id>"` in bench.json. Photos from the iPhone (DtMF › trilha) are copied in at 1400 px with a caption saying whose and when. Served read-only at `/library/<id>/<file>`.

## 3D (trilha-3d fork, 2026-11-03)
Cards may also carry `identity` (+ `match`: mpn / lcsc / text), `cravado` (shelf id), `model` (rank, url/file/kicad, sha1, fetched, licence, color, `cad`, `checked_against`), `box` (w/h/z in cravado's words) and `cravado_dims` (w/h/z → cravado dim ids). `model.cad` is read by `shapes3d.mjs`: `model_board_normal_direction` (source axis out of the board), `rotation` (into the footprint's frame), `origin` / `origin_meshes`, `drop`, `pins` (source coords of the leads, for the pad fit). See FORK.md › CHANGES.
