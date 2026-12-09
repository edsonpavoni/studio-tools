// parts3d.mjs: circuit.json -> parts.glb (package bodies, placed), for trilha's 3D view.
// Run by server.py:  node parts3d.mjs <circuit.json> <out.glb> <model-cache-dir>
// tscircuit's circuit-json-to-gltf (MIT) draws the bodies; trilha drops its board
// and builds its own in the browser. Part-specific model URLs (LCSC/KiCad) go through
// the fetch shim below: fetched once into <model-cache-dir>, then served from there,
// so a board that has been opened once works offline. OFFLINE=1 refuses the network.
// trilha-3d fork (2026-11-03): the circuit.json given here is the server's TEMP COPY with the
// ladder's models injected (shapes3d.py). Absolute paths reach the shim as file:// URLs and are
// read from disk (the normalized models live in <board>/models3d/). A model that misses is
// dropped alone (its part falls back to its footprint body), not every model of the board.
// The last line printed is JSON, with `report`: {component: {url, mesh}} for what was really drawn.
import fs from "node:fs"; import path from "node:path"; import crypto from "node:crypto"
import { fileURLToPath } from "node:url"
const [inp, out, cache] = process.argv.slice(2)
if (!inp || !out) { console.error("usage: node parts3d.mjs <circuit.json> <out.glb> [model-cache-dir]"); process.exit(2) }
const realFetch = globalThis.fetch
let fetched = 0, cached = 0, missed = 0, local = 0
const missedUrls = new Set()
globalThis.fetch = async (u, o) => {
  const url = String(u && u.url ? u.url : u)
  if (url.startsWith("file://")) {
    const f = fileURLToPath(url)
    if (fs.existsSync(f)) { local++; return new Response(fs.readFileSync(f)) }
    missed++; missedUrls.add(url); return new Response("", { status: 404, statusText: "not on disk" })
  }
  if (!cache) throw new Error("no model cache: " + url)
  fs.mkdirSync(cache, { recursive: true })
  const base = new URL(url).pathname.split("/").pop().replace(/[^\w.-]/g, "_") || "model"
  const f = path.join(cache, crypto.createHash("sha1").update(url).digest("hex").slice(0, 10) + "-" + base)
  if (fs.existsSync(f)) { cached++; return new Response(fs.readFileSync(f)) }
  if (process.env.OFFLINE) { missed++; missedUrls.add(url); throw new Error("offline miss " + url) }
  try {
    const r = await realFetch(u, { ...(o || {}), signal: AbortSignal.timeout(15000) })
    if (!r.ok) { missed++; missedUrls.add(url); return r }
    const b = Buffer.from(await r.arrayBuffer()); fs.writeFileSync(f, b); fetched++
    return new Response(b)
  } catch (e) { missed++; missedUrls.add(url); throw e }
}
const { convertCircuitJsonTo3D, convertSceneToGLTF } = await import("circuit-json-to-gltf")
const cj = JSON.parse(fs.readFileSync(inp, "utf8"))
const t = Date.now()
const urlKeys = el => Object.keys(el).filter(k => /^model_.*_url$/.test(k))
const sameUrl = (a, b) => a === b || ("file://" + a) === b || a === decodeURI(b.replace(/^file:\/\//, ""))
// no board textures: trilha draws its own board (and the texture step needs a DOM)
let report = {}
async function convert(c){
  const scene = await convertCircuitJsonTo3D(c, { renderBoardTextures: false })
  report = {}
  for (const b of scene.boxes || []) {
    const n = b.componentMetadata && b.componentMetadata.componentName
    if (n) report[n] = { url: b.meshUrl || null, mesh: Boolean(b.mesh) }
  }
  return convertSceneToGLTF(scene, { binary: true, embedImages: true, forceIndices: true })
}
let glb, parametric = false, stripped = []
for (let pass = 0; pass < 5; pass++) {
  // a STEP/GLB that failed is caught inside the converter and its part becomes a plain box;
  // an STL/OBJ that failed throws. Either way: drop only the URLs that missed, and go again.
  let err = null
  try { glb = await convert(cj) } catch (e) { glb = null; err = e }
  const bad = [...missedUrls]
  let changed = false
  for (const el of cj) if (el.type === "cad_component")
    for (const k of urlKeys(el)) if (bad.some(u => sameUrl(el[k], u))) { stripped.push(el[k]); delete el[k]; changed = true }
  if (!changed) { if (glb) break; throw err || new Error("no glb") }
  parametric = true
}
if (!glb) throw new Error("no glb")
const tmp = out + ".tmp"
fs.writeFileSync(tmp, Buffer.from(glb)); fs.renameSync(tmp, out)
console.log(JSON.stringify({ ok: true, bytes: glb.byteLength, ms: Date.now() - t, fetched, cached, local, missed,
  parametric, stripped, report }))
