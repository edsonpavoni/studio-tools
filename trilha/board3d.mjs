// board3d.mjs: the board slab (outline, holes, thickness) as triangles, for /assembly3d (shapes3d.py).
//   node board3d.mjs <job.json>   job = {outline: [[x,y],…], holes: [{x,y,d}], thick}
// Prints {tris: [[x,y,z]x3 …]} in mm, z 0 = bottom face, z thick = top face. three.js (MIT) triangulates.
import fs from "node:fs"
import { ShapeUtils, Vector2 } from "three"
const job = JSON.parse(fs.readFileSync(process.argv[2], "utf8"))
const t = job.thick || 1.6
let out = job.outline.map(([x, y]) => new Vector2(x, y))
if (ShapeUtils.isClockWise(out)) out = out.reverse()                 // contour counter-clockwise
const holes = (job.holes || []).map(h => {
  const n = h.d > 4 ? 32 : 16, r = h.d / 2
  return Array.from({ length: n }, (_, i) => new Vector2(h.x + r * Math.cos(-i * 2 * Math.PI / n), h.y + r * Math.sin(-i * 2 * Math.PI / n)))
})
const all = out.concat(...holes)
const faces = ShapeUtils.triangulateShape(out, holes)
const tris = []
const P = (v, z) => [v.x, v.y, z]
for (const [a, b, c] of faces) {
  tris.push([P(all[a], t), P(all[b], t), P(all[c], t)])             // top, facing +z
  tris.push([P(all[a], 0), P(all[c], 0), P(all[b], 0)])             // bottom, facing -z
}
for (const loop of [out, ...holes]) for (let i = 0; i < loop.length; i++) {
  const a = loop[i], b = loop[(i + 1) % loop.length]
  tris.push([P(a, 0), P(b, 0), P(b, t)], [P(a, 0), P(b, t), P(a, t)])   // walls (outward for the CCW contour, inward for the CW holes)
}
console.log(JSON.stringify({ tris }))
