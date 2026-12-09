// Incremental single-layer ghost: route one 2-point connection at a time with KRT (KiCad Routing
// Tools, wasm, local), feeding every routed trace back as obstacles. Failures = jumper candidates.
// usage: node route.mjs srj.json base.circuit.json out.circuit.json [--clearance 0.3] [--width 0.3]
//        [--drop-gnd] [--order short|long|given] [--grid 0.1] [--tries N]
import fs from 'node:fs'
import { createRequire } from 'node:module'
const require = createRequire('/private/tmp/claude-501/route-trial/rev1/node_modules/@tscircuit/krt-wasm/pkg-node/')
const gr = require('/private/tmp/claude-501/route-trial/rev1/node_modules/@tscircuit/krt-wasm/pkg-node/grid_router.js')

const [srjPath, cjPath, outPath] = process.argv.slice(2, 5)
const arg = (k, d) => { const i = process.argv.indexOf(k); return i < 0 ? d : process.argv[i + 1] }
const has = (k) => process.argv.includes(k)
const CL = +arg('--clearance', 0.3), W = +arg('--width', 0.3), GRID = +arg('--grid', 0.1)
const ORDER = arg('--order', 'short'), TRIES = +arg('--tries', 1), SEED = +arg('--seed', 1)
const srj = JSON.parse(fs.readFileSync(srjPath, 'utf8'))
const gndNet = 'source_net_1'

// split multi-point nets into MST pairs (Prim over euclidean distance)
const pairs = []
for (const c of srj.connections) {
  if (has('--drop-gnd') && c.name === gndNet) continue
  const P = c.pointsToConnect
  if (P.length === 2) { pairs.push({ ...c, width: W, nominalTraceWidth: W, net: c.name }); continue }
  const inT = [0], out = P.map((_, i) => i).slice(1)
  let k = 0
  while (out.length) {
    let best = null
    for (const a of inT) for (const b of out) {
      const d = Math.hypot(P[a].x - P[b].x, P[a].y - P[b].y)
      if (!best || d < best.d) best = { a, b, d }
    }
    inT.push(best.b); out.splice(out.indexOf(best.b), 1)
    pairs.push({ name: `${c.name}_mst${k++}`, net: c.name, width: W, nominalTraceWidth: W,
      pointsToConnect: [P[best.a], P[best.b]] })
  }
}
const len = (c) => Math.hypot(c.pointsToConnect[0].x - c.pointsToConnect[1].x, c.pointsToConnect[0].y - c.pointsToConnect[1].y)

// map every port id to its net's obstacle "connectedTo" ids, so a trace obstacle is same-net to its own pads
const portIds = new Map()
for (const o of srj.obstacles) for (const id of o.connectedTo ?? []) portIds.set(id, o.connectedTo)

function segObstacles(trace, ids) {
  const obs = []
  const r = trace.route.filter((p) => p.route_type === 'wire')
  for (let i = 0; i + 1 < r.length; i++) {
    const a = r[i], b = r[i + 1]
    const L = Math.hypot(b.x - a.x, b.y - a.y)
    const w = (a.width ?? W)
    if (a.x === b.x || a.y === b.y) {
      obs.push({ type: 'rect', layers: ['top'], center: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 },
        width: Math.abs(b.x - a.x) + w, height: Math.abs(b.y - a.y) + w, connectedTo: ids })
    } else {
      const n = Math.max(1, Math.ceil(L / (w / 3)))
      for (let k = 0; k <= n; k++) {
        const t = k / n
        obs.push({ type: 'rect', layers: ['top'], center: { x: a.x + t * (b.x - a.x), y: a.y + t * (b.y - a.y) },
          width: w, height: w, connectedTo: ids })
      }
    }
  }
  return obs
}

function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32) }

function runOnce(order) {
  const extra = [], traces = [], failed = []
  for (const c of order) {
    const one = { ...srj, layerCount: 1, minTraceWidth: W, nominalTraceWidth: W, minTraceToPadEdgeClearance: CL,
      connections: [c], obstacles: srj.obstacles.concat(extra) }
    try {
      const out = gr.routeSimpleRouteJson(one, { gridStep: GRID, clearance: CL, maxIterations: 300000, viaCost: 1e9,
        hWeight: 1.25, turnCost: 1000, trackMargin: 0, directionPreferenceCost: 0, busAttractionRadius: 1, busAttractionBonus: 5000 })
      const ts = Array.isArray(out) ? out : (out.traces ?? [])
      if (!ts.length) throw new Error('no trace')
      const ids = portIds.get(c.pointsToConnect[0].pcb_port_id) ?? [c.name]
      for (const t of ts) {
        t.connection_name = c.name; t.pcb_trace_id = `ghost_${c.name}`
        const w0 = t.route.find((p) => p.route_type === 'wire'), w1 = [...t.route].reverse().find((p) => p.route_type === 'wire')
        if (w0) w0.start_pcb_port_id = c.pointsToConnect[0].pcb_port_id
        if (w1) w1.end_pcb_port_id = c.pointsToConnect[1].pcb_port_id
        if (t.route.some((p) => p.route_type === 'via' || (p.layer && p.layer !== 'top'))) throw new Error('used bottom/via')
        traces.push(t); extra.push(...segObstacles(t, ids))
      }
    } catch (e) { failed.push({ name: c.name, net: c.net, from: c.pointsToConnect[0].port_selector, to: c.pointsToConnect[1].port_selector, len: +len(c).toFixed(1), why: String(e.message ?? e).slice(0, 80) }) }
  }
  return { traces, failed }
}

const t0 = Date.now()
let best = null
const R = rng(SEED)
for (let t = 0; t < TRIES; t++) {
  let order = pairs.slice()
  if (ORDER === 'short') order.sort((a, b) => len(a) - len(b))
  if (ORDER === 'long') order.sort((a, b) => len(b) - len(a))
  if (t > 0) { // perturb: put previous failures first, then shuffle lightly
    const fset = new Set(best.failed.map((f) => f.name))
    order.sort((a, b) => (fset.has(b.name) - fset.has(a.name)) || (R() - 0.5) * 2 + (len(a) - len(b)) * 0.05)
  }
  const r = runOnce(order)
  if (!best || r.failed.length < best.failed.length) best = r
  process.stderr.write(`try ${t}: routed ${r.traces.length} failed ${r.failed.length}\n`)
}
const cj = JSON.parse(fs.readFileSync(cjPath, 'utf8')).filter((e) => e.type !== 'pcb_trace' && !e.type.endsWith('_error'))
for (const t of best.traces) cj.push({ type: 'pcb_trace', ...t })
fs.writeFileSync(outPath, JSON.stringify(cj))
fs.writeFileSync(outPath.replace(/\.json$/, '.failed.json'), JSON.stringify(best.failed, null, 1))
console.log(`pairs ${pairs.length} routed ${best.traces.length} failed ${best.failed.length} secs ${((Date.now() - t0) / 1000).toFixed(1)}`)
for (const f of best.failed) console.log('  FAIL', f.net, f.from, '->', f.to, f.len + 'mm', f.why)
