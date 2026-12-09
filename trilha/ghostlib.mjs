// ghostlib.mjs · the ghost as a function (trilha-fast, 2026-11-04). ghost.mjs (the CLI) and worker.mjs (the
// persistent worker server.py keeps) both call makeGhost(); @tscircuit/core and the krt wasm load once per
// process (loadCore), not once per ghost. What it does is ghost.mjs's header; what changed in the fork:
//
//  - windowed routing (opts.win, default [5, 20], only on boards of >= opts.winMinPairs pairs, default 60): each pair is first routed inside its own bounding box
//    grown by 5 mm, with only the obstacles that reach that window; if that fails, 20 mm; then ALWAYS the
//    full board, as before. A routed pair is still a legal route on the whole board (every obstacle that
//    can reach the window is passed in). Cost: a pair's route may differ from the full-board one, so later
//    pairs see other obstacles; the counts are in FORK.md. win: [] = the old full-board-only routing.
//  - early stop (opts.patience, default 0 = off): tries after the first stop as soon as one fails to improve on
//    the best, or when nothing needs a jumper. patience 0 = run every try, as before.
//  - try_log in ghost.json: routed per try, so a lost pair has a name.
//
// GND is routed like every net. opts.plane still exists for the old callers; trilha-fast never passes it.

import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { keepoutBox, mstPairs, rng } from './geom.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url))
let GR = null, SRJ = null
export async function loadCore() {
  if (GR) return
  const require = createRequire(path.join(HERE, 'node_modules', '@tscircuit', 'krt-wasm', 'pkg-node', '/'))
  GR = require(path.join(HERE, 'node_modules', '@tscircuit', 'krt-wasm', 'pkg-node', 'grid_router.js'))
  SRJ = (await import(path.join(HERE, 'node_modules', '@tscircuit', 'core', 'dist', 'index.js'))).getSimpleRouteJsonFromCircuitJson
}

/** the loaded krt wasm and core's srj builder, for incremental.mjs (call loadCore first) */
export const coreModules = () => ({ GR, SRJ })

export async function makeGhost(o) {
  await loadCore()
  const gr = GR
  const W = +(o.width ?? 0.3), CL = +(o.clearance ?? 0.3), GRID = +(o.grid ?? 0.1)
  const TRIES = +(o.tries ?? 3), SEED = +(o.seed ?? 1), PLANE = o.plane || ''
  const PATIENCE = +(o.patience ?? 0)
  // failedFirst: ["from>to", ...] = one try of the parallel ghost (server.py): every try puts THESE pairs
  // first (try 1's failures) instead of the running best's, so tries 2..N can run at once in other workers
  const FIRST = o.failedFirst ? new Set(o.failedFirst) : null
  const log = o.log ?? ((s) => process.stderr.write(s))
  const t0 = Date.now()
  const cjPath = o.cjPath
  const cj = o.cj ?? JSON.parse(fs.readFileSync(cjPath, 'utf8'))
  const srj = SRJ({ circuitJson: cj, minTraceWidth: W, nominalTraceWidth: W, minTraceToPadEdgeClearance: CL }).simpleRouteJson
  const keep = o.keepouts ?? (o.keepoutsPath ? JSON.parse(fs.readFileSync(o.keepoutsPath, 'utf8')) : [])
  for (const k of keep) {   // keep-outs as obstacles of no net: rect, circle (as its box) or a polygon's box
    const [x0, y0, x1, y1] = keepoutBox(k)
    srj.obstacles.push({ type: 'rect', layers: ['top'], center: { x: (x0 + x1) / 2, y: (y0 + y1) / 2 }, width: x1 - x0, height: y1 - y0, connectedTo: [] })
  }

  const netName = Object.fromEntries(cj.filter((e) => e.type === 'source_net').map((n) => [n.source_net_id, n.name || '']))
  const isGnd = (name) => /^(GND|GROUND|VSS)$/i.test(netName[name] || '') || /^(GND|GROUND|VSS)$/i.test(name)

  const pairs = []
  const isPlane = (name) => PLANE && (netName[name] === PLANE || name === PLANE)
  for (const c of srj.connections) {
    if (isPlane(c.name)) continue
    const P = c.pointsToConnect
    if (P.length === 2) { pairs.push({ ...c, width: W, nominalTraceWidth: W, net: c.name }); continue }
    mstPairs(P).forEach(([a, b], k) =>
      pairs.push({ name: `${c.name}_mst${k}`, net: c.name, width: W, nominalTraceWidth: W, pointsToConnect: [P[a], P[b]] }))
  }
  const len = (c) => Math.hypot(c.pointsToConnect[0].x - c.pointsToConnect[1].x, c.pointsToConnect[0].y - c.pointsToConnect[1].y)
  // windows only on a big board (winMinPairs, default 60 pairs). Measured 2026-11-04 with the patched wasm, 3 tries:
  // rev3 (134 pairs) 13.9 -> 11.1 s with the very same traces; gambiarra (31 pairs) 1.7 -> 2.5 s and one pair
  // lost (28 -> 27). On a small board the obstacle list is short, so a window saves nothing and costs a pair.
  const WIN = (pairs.length >= +(o.winMinPairs ?? 60) ? (o.win ?? [5, 20]) : []).map(Number).filter((m) => m > 0 && Number.isFinite(m)).concat([Infinity])

  const portIds = new Map()
  for (const o2 of srj.obstacles) for (const id of o2.connectedTo ?? []) portIds.set(id, o2.connectedTo)

  function segObstacles(trace, ids) {
    const obs = []
    const r = trace.route.filter((p) => p.route_type === 'wire')
    for (let i = 0; i + 1 < r.length; i++) {
      const a = r[i], b = r[i + 1], L = Math.hypot(b.x - a.x, b.y - a.y), w = (a.width ?? W)
      if (a.x === b.x || a.y === b.y) {
        obs.push({ type: 'rect', layers: ['top'], center: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, width: Math.abs(b.x - a.x) + w, height: Math.abs(b.y - a.y) + w, connectedTo: ids })
      } else {
        const n = Math.max(1, Math.ceil(L / (w / 3)))
        for (let k = 0; k <= n; k++) { const t = k / n; obs.push({ type: 'rect', layers: ['top'], center: { x: a.x + t * (b.x - a.x), y: a.y + t * (b.y - a.y) }, width: w, height: w, connectedTo: ids }) }
      }
    }
    return obs
  }

  const ROPT = { gridStep: GRID, clearance: CL, maxIterations: 300000, viaCost: 1e9, hWeight: 1.25, turnCost: 1000, trackMargin: 0, directionPreferenceCost: 0, busAttractionRadius: 1, busAttractionBonus: 5000 }
  const B = srj.bounds
  // an obstacle reaches a window when its box, grown by REACH, overlaps it. REACH (1 mm) > half a trace +
  // clearance (0.45 mm), the most the router grows an obstacle by, so nothing outside can matter inside.
  const REACH = 1
  const bad = (ts) => !ts.length || ts.some((t) => t.route.some((p) => p.route_type === 'via' || (p.layer && p.layer !== 'top')))

  function routePair(c, obstacles) {
    const p = c.pointsToConnect
    const base = { ...srj, layerCount: 1, minTraceWidth: W, nominalTraceWidth: W, minTraceToPadEdgeClearance: CL, connections: [c] }
    let lastErr = null
    for (const m of WIN) {
      let one
      if (m === Infinity) one = { ...base, obstacles }
      else {
        // the window's edges sit on the full board's grid lines, so its cells are the board's cells
        const snap = (v, lo) => lo + Math.floor((v - lo) / GRID + 1e-9) * GRID, snapUp = (v, lo) => lo + Math.ceil((v - lo) / GRID - 1e-9) * GRID
        const wb = { minX: Math.max(B.minX, snap(Math.min(p[0].x, p[1].x) - m, B.minX)), maxX: Math.min(B.maxX, snapUp(Math.max(p[0].x, p[1].x) + m, B.minX)),
                     minY: Math.max(B.minY, snap(Math.min(p[0].y, p[1].y) - m, B.minY)), maxY: Math.min(B.maxY, snapUp(Math.max(p[0].y, p[1].y) + m, B.minY)) }
        if (wb.minX <= B.minX && wb.maxX >= B.maxX && wb.minY <= B.minY && wb.maxY >= B.maxY) continue   // the window is the board: the full try does it
        const x0 = wb.minX - REACH, x1 = wb.maxX + REACH, y0 = wb.minY - REACH, y1 = wb.maxY + REACH
        one = { ...base, bounds: wb, obstacles: obstacles.filter((q) => q.center.x + q.width / 2 > x0 && q.center.x - q.width / 2 < x1 && q.center.y + q.height / 2 > y0 && q.center.y - q.height / 2 < y1) }
      }
      try {
        const out = gr.routeSimpleRouteJson(one, ROPT)
        const ts = Array.isArray(out) ? out : (out.traces ?? [])
        if (!ts.length) { lastErr = new Error('no trace'); continue }
        if (bad(ts)) { lastErr = new Error('used bottom/via'); continue }
        return { ts, win: m }
      } catch (e) { lastErr = e }
    }
    throw lastErr ?? new Error('no trace')
  }

  function runOnce(order) {
    const winCount = {}
    let obstacles = srj.obstacles.slice()
    const traces = [], failed = []
    let routed = 0
    for (const c of order) {
      try {
        const { ts, win } = routePair(c, obstacles)
        const ids = portIds.get(c.pointsToConnect[0].pcb_port_id) ?? [c.name]
        for (const t of ts) {
          traces.push({ net: c.net, pts: t.route.filter((p) => p.route_type === 'wire').map((p) => [+p.x.toFixed(3), +p.y.toFixed(3)]) })
          for (const ob of segObstacles(t, ids)) obstacles.push(ob)
        }
        winCount[win] = (winCount[win] || 0) + 1
        routed++
      } catch (e) {
        failed.push({ net: c.net, from: c.pointsToConnect[0].port_selector, to: c.pointsToConnect[1].port_selector,
          a: [c.pointsToConnect[0].x, c.pointsToConnect[0].y], b: [c.pointsToConnect[1].x, c.pointsToConnect[1].y],
          len: +len(c).toFixed(1), why: String(e.message ?? e).slice(0, 80) })
      }
    }
    return { traces, failed, routed, winCount }
  }

  let best = null, bestTry = 0
  const tryLog = []
  const R = rng(SEED)
  for (let t = 0; t < TRIES; t++) {
    let order = pairs.slice().sort((a, b) => (isGnd(a.net) - isGnd(b.net)) || (len(a) - len(b)))
    if (t > 0 || FIRST) {   // the pairs that failed go first this time, then a light shuffle
      const fset = FIRST ?? new Set(best.failed.map((f) => f.from + '>' + f.to))
      const cmp = (a, b) => (isGnd(a.net) - isGnd(b.net)) || ((fset.has(b.pointsToConnect[0].port_selector + '>' + b.pointsToConnect[1].port_selector) ? 1 : 0) - (fset.has(a.pointsToConnect[0].port_selector + '>' + a.pointsToConnect[1].port_selector) ? 1 : 0)) || ((R() - 0.5) * 2 + (len(a) - len(b)) * 0.05)
      // skipShuffles (parallel try t of the server's ghost = t - 2): play the shuffles the sequential tries 2..t-1
      // would have drawn from the same seed, so this try is the sequential try t whenever try 1 was still the best
      if (t === 0) for (let k = 0; k < +(o.skipShuffles ?? 0); k++) pairs.slice().sort((a, b) => (isGnd(a.net) - isGnd(b.net)) || (len(a) - len(b))).sort(cmp)
      order.sort(cmp)
    }
    const r = runOnce(order)
    if (!best || r.failed.length < best.failed.length) { best = r; bestTry = t }
    tryLog.push(r.routed)
    log(`try ${t + 1}/${TRIES}: routed ${r.routed}, ${r.failed.length} need a jumper\n`)
    if (best.failed.length === 0) break                                  // nothing left to win
    if (PATIENCE > 0 && t - bestTry >= PATIENCE) break
  }

  const sp = Object.fromEntries(cj.filter((p) => p.type === 'pcb_port').map((p) => [p.pcb_port_id, p.source_port_id]))
  const portSt = {}
  for (const st of cj) if (st.type === 'source_trace') for (const s of st.connected_source_port_ids ?? []) portSt[s] ??= st.source_trace_id
  const ghost = {
    made: Date.now() / 1000, source_mtime: o.sourceMtime != null ? +o.sourceMtime : fs.statSync(cjPath).mtimeMs / 1000, moves_hash: o.movesHash || undefined, plane: PLANE || undefined, width: W, clearance: CL, tries: TRIES,
    pairs: pairs.length, routed: best.routed, secs: +((Date.now() - t0) / 1000).toFixed(1),
    try_log: tryLog, win: WIN.filter(Number.isFinite), routed_in_window: best.winCount,
    traces: best.traces.map((t) => ({ source_trace_id: t.net.replace(/_mst\d+$/, ''), pts: t.pts })),
    jumpers: best.failed.map((f) => ({ source_trace_id: f.net.replace(/_mst\d+$/, ''), from: f.from, to: f.to, a: f.a, b: f.b, len: f.len })),
  }
  if (o.out !== false) {
    const out = o.out || path.join(path.dirname(cjPath), 'ghost.json')
    fs.writeFileSync(out, JSON.stringify(ghost))
    ghost._out = out
  }
  return ghost
}

/** the CLI's first line, as ghost.mjs always printed it (server.py shows it as the note) */
export function ghostLine(g) {
  return `ghost: ${g.routed}/${g.pairs} pairs routed at ${g.width}/${g.clearance} mm, ${g.jumpers.length} need a jumper, ${g.secs} s -> ${g._out}`
}
