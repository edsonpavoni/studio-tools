// shapes3d.mjs: one real part model -> one normalized STL that circuit-json-to-gltf places without guessing.
// Run by shapes3d.py (server.py's 3D ladder):   node shapes3d.mjs <spec.json>
//
// spec = { src, fmt: "step"|"stl"|"obj", out,             // source file on disk, the STL to write
//          normal: "z+"|"y+"|"y-"|"x+"|"x-"|"z-",         // the source axis that points up out of the board
//          rotation: {x,y,z},                              // degrees, about the board axes, after `normal`
//          drop: [mesh index or name],                     // STEP meshes left out (a variant: terminal removed…)
//          origin: [x,y,z] | null,                         // SOURCE coords of the point that becomes (0,0,0);
//                                                          //   null = bbox centre in x,y and the lowest point at z 0
//          origin_meshes: [index or name],                 // when origin is null: the bbox of these meshes only
//          pins: {"pin1": [x,y,z], …} }                    // SOURCE coords of the leads, for the pad check
// The out STL is binary, in the converter's scene frame (x = board x, y = up, z = board y), winding flipped
// so it stays outward there; the caller sets model_board_normal_direction "y+" (identity loader transform)
// and model_origin_position {0,0,0}, so the converter adds nothing. Prints one JSON line:
// {ok, tris, bbox:[[minx,miny,minz],[max…]] (board frame, mm), pins:{pin:[x,y]}, top:[x,y], ms}.
// MIT, like trilha. occt-import-js (LGPL-2.1) is used as a library only.
import fs from "node:fs"; import { createRequire } from "node:module"
const require = createRequire(import.meta.url)
const t0 = Date.now()
const spec = JSON.parse(fs.readFileSync(process.argv[2], "utf8"))

// ---- read: a list of meshes, each {name, pos: Float32Array|Array, idx: Array|null}
async function readStep(buf) {
  const occt = await require("occt-import-js")()
  const r = occt.ReadStepFile(new Uint8Array(buf), null)
  if (!r.success) throw new Error("occt could not read the STEP")
  return r.meshes.map(m => ({ name: m.name || "", pos: m.attributes.position.array, idx: m.index ? m.index.array : null }))
}
function readStl(buf) {
  const head = buf.slice(0, 5).toString("latin1").toLowerCase()
  const n = buf.readUInt32LE(80)
  if (head !== "solid" || buf.length === 84 + 50 * n) {
    const pos = new Float32Array(n * 9)
    for (let i = 0; i < n; i++) for (let k = 0; k < 9; k++) pos[i * 9 + k] = buf.readFloatLE(84 + 50 * i + 12 + 4 * k)
    return [{ name: "stl", pos, idx: null }]
  }
  const v = [...buf.toString("latin1").matchAll(/vertex\s+(\S+)\s+(\S+)\s+(\S+)/g)].flatMap(m => [+m[1], +m[2], +m[3]])
  return [{ name: "stl", pos: v, idx: null }]
}
function readObj(buf) {
  const v = [], pos = []
  for (const line of buf.toString("utf8").split("\n")) {
    const p = line.trim().split(/\s+/)
    if (p[0] === "v") v.push([+p[1], +p[2], +p[3]])
    else if (p[0] === "f") {
      const ix = p.slice(1).map(s => { const i = parseInt(s.split("/")[0]); return i < 0 ? v.length + i : i - 1 })
      for (let k = 1; k + 1 < ix.length; k++) for (const j of [ix[0], ix[k], ix[k + 1]]) pos.push(...v[j])
    }
  }
  return [{ name: "obj", pos, idx: null }]
}

// ---- the source frame -> the board frame (z up): proper rotations only, never a mirror
const NORMAL = {
  "z+": ([x, y, z]) => [x, y, z], "z-": ([x, y, z]) => [x, -y, -z],
  "y+": ([x, y, z]) => [x, -z, y], "y-": ([x, y, z]) => [x, z, -y],
  "x+": ([x, y, z]) => [-z, y, x], "x-": ([x, y, z]) => [z, y, -x],
}
function rotor(r) {
  const R = []
  for (const [ax, deg] of [["x", r?.x], ["y", r?.y], ["z", r?.z]]) {
    if (!deg) continue
    const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a)
    R.push(ax === "x" ? ([x, y, z]) => [x, y * c - z * s, y * s + z * c]
      : ax === "y" ? ([x, y, z]) => [x * c + z * s, y, -x * s + z * c]
        : ([x, y, z]) => [x * c - y * s, x * s + y * c, z])
  }
  return p => R.reduce((q, f) => f(q), p)
}
const N = NORMAL[spec.normal || "z+"]
if (!N) throw new Error("normal must be one of " + Object.keys(NORMAL).join(" "))
const ROT = rotor(spec.rotation)
const toBoard = p => ROT(N(p))

const buf = fs.readFileSync(spec.src)
const fmt = (spec.fmt || spec.src.split(".").pop()).toLowerCase()
let meshes = fmt === "step" || fmt === "stp" ? await readStep(buf) : fmt === "obj" ? readObj(buf) : readStl(buf)
const pick = (list, m, i) => (list || []).some(d => d === i || d === m.name)
const all = meshes.map((m, i) => ({ ...m, i }))
meshes = all.filter(m => !pick(spec.drop, m, m.i))

// triangles in the board frame
function tris(m) {
  const P = m.pos, out = []
  const at = j => toBoard([P[3 * j], P[3 * j + 1], P[3 * j + 2]])
  if (m.idx) for (let k = 0; k + 2 < m.idx.length; k += 3) out.push([at(m.idx[k]), at(m.idx[k + 1]), at(m.idx[k + 2])])
  else for (let k = 0; k + 8 < P.length + 0; k += 9) out.push([at(k / 3), at(k / 3 + 1), at(k / 3 + 2)])
  return out
}
const T = meshes.flatMap(tris)
if (!T.length) throw new Error("no triangles")
const bboxOf = ts => { const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]
  for (const t of ts) for (const p of t) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], p[k]); hi[k] = Math.max(hi[k], p[k]) }
  return [lo, hi] }

let O
if (Array.isArray(spec.origin)) O = toBoard(spec.origin)
else {
  const sub = spec.origin_meshes ? all.filter(m => pick(spec.origin_meshes, m, m.i)).flatMap(tris) : T
  const [lo, hi] = bboxOf(sub.length ? sub : T)
  O = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
}
const L = T.map(t => t.map(p => [p[0] - O[0], p[1] - O[1], p[2] - O[2]]))
const [lo, hi] = bboxOf(L)

// the top band (the highest 0.5 mm): its centre is the fiducial the GLB check looks for
let sx = 0, sy = 0, n = 0
for (const t of L) for (const p of t) if (p[2] > hi[2] - 0.5) { sx += p[0]; sy += p[1]; n++ }

// write: board (x,y,z) -> scene (x, z, y); the axis swap is a mirror, so the winding flips
const out = Buffer.alloc(84 + 50 * L.length)
out.write("trilha-3d shapes3d.mjs normalized (scene frame)", 0, "latin1")
out.writeUInt32LE(L.length, 80)
L.forEach((t, i) => {
  const [a, b, c] = t.map(p => [p[0], p[2], p[1]])
  const tri = [a, c, b]
  const u = [tri[1][0] - tri[0][0], tri[1][1] - tri[0][1], tri[1][2] - tri[0][2]]
  const v = [tri[2][0] - tri[0][0], tri[2][1] - tri[0][1], tri[2][2] - tri[0][2]]
  let nr = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
  const len = Math.hypot(...nr) || 1; nr = nr.map(x => x / len)
  const o = 84 + 50 * i
  nr.forEach((x, k) => out.writeFloatLE(x, o + 4 * k))
  tri.forEach((p, j) => p.forEach((x, k) => out.writeFloatLE(x, o + 12 + 12 * j + 4 * k)))
})
fs.writeFileSync(spec.out + ".tmp", out); fs.renameSync(spec.out + ".tmp", spec.out)
const pins = {}
for (const [k, p] of Object.entries(spec.pins || {})) { const q = toBoard(p); pins[k] = [+(q[0] - O[0]).toFixed(3), +(q[1] - O[1]).toFixed(3)] }
const r3 = a => a.map(x => +x.toFixed(3))
console.log(JSON.stringify({ ok: true, tris: L.length, meshes: meshes.length, dropped: all.length - meshes.length,
  bbox: [r3(lo), r3(hi)], pins, top: n ? [+(sx / n).toFixed(3), +(sy / n).toFixed(3)] : null, ms: Date.now() - t0 }))
