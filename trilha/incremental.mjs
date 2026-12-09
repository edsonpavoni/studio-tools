// incremental.mjs · the incremental evaluator (trilha-fast, 2026-11-04). This is the base for Edson's next step:
// an adaptive loop that tries something, reads the result, and picks the next try, over placement (with
// anchors), pin swaps and bridge hubs. Neither the loop nor its UI is built here. This module answers one
// question fast, in a process that stays alive: "if this part moved by (dx, dy), or these two pads traded
// nets, how many pairs would still need a jumper?"
//
// It is the research prototype (scratchpad route/inc2.mjs, measured at 20–56 ms median per move and 27 ms
// per pin swap on rev3) turned into a module:
//   const ev = await Incremental.create({ cjPath | cj, keepouts, width, clearance, win, fullFallback })
//   ev.fullPass()                  -> {routed, pairs, jumpers, ms}   every pair, windowed, shortest first
//   ev.evalMove(compId, dx, dy)    -> {touched, failed, jumpers, ms} then UNDONE (commit: true keeps it)
//   ev.evalSwap(portA, portB)      -> the same, for two pads of one part trading nets
//   ev.state()                     -> {routed, pairs, jumpers}
//   ev.components()                -> pcb_component ids that have netted pads
//
// How an evaluation works:
//   1. Move the part's pad obstacles and its pair end points.
//   2. Rip up the part's own pairs, plus every other routed pair whose trace now clashes with a moved pad
//      (grown by clearance + half a trace).
//   3. Reroute the ripped-up pairs, shortest first, in a 5 mm window (win: [5, 20] widens to 20 mm; the full
//      board only with fullFallback: true). Nothing else is rerouted.
//
// Limits, all on purpose:
//   - There are no rotations. Pad rectangles keep their size.
//   - A net's MST is not recomputed after a move. The pairs keep their end points' partners.
//   - The result drifts from a full ghost, because routing order matters. A loop should run a full ghost
//     (ghostlib.makeGhost) every N accepted steps.
//
// GND is routed like every net.

import fs from 'node:fs'
import { mstPairs, keepoutBox } from './geom.mjs'
import { loadCore, coreModules } from './ghostlib.mjs'

export class Incremental {
  static async create(o) {
    await loadCore()
    const ev = new Incremental()
    ev._init(o)
    return ev
  }

  _init(o) {
    const { GR, SRJ } = coreModules()
    this.gr = GR
    const W = this.W = +(o.width ?? 0.3), CL = this.CL = +(o.clearance ?? 0.3), GRID = this.GRID = +(o.grid ?? 0.1)
    // windows: 5 mm (win: [5, 20] widens to 20 mm too; measured 3x slower per evaluation on rev3). The full board is NOT tried here unless fullFallback (a failure there costs ≈0.1–0.3 s,
    // which is what a fast evaluator must not pay); the full ghost (ghostlib) always tries it.
    this.WIN = (o.win ?? [5]).map(Number).concat(o.fullFallback ? [Infinity] : [])
    const cj = this.cj = o.cj ?? JSON.parse(fs.readFileSync(o.cjPath, 'utf8'))
    const srj = this.srj = SRJ({ circuitJson: cj, minTraceWidth: W, nominalTraceWidth: W, minTraceToPadEdgeClearance: CL }).simpleRouteJson
    for (const k of o.keepouts ?? []) {
      const [x0, y0, x1, y1] = keepoutBox(k)
      srj.obstacles.push({ type: 'rect', layers: ['top'], center: { x: (x0 + x1) / 2, y: (y0 + y1) / 2 }, width: x1 - x0, height: y1 - y0, connectedTo: [] })
    }
    const netName = Object.fromEntries(cj.filter((e) => e.type === 'source_net').map((n) => [n.source_net_id, n.name || '']))
    this.isGnd = (name) => /^(GND|GROUND|VSS)$/i.test(netName[name] || '') || /^(GND|GROUND|VSS)$/i.test(name)
    this.pairs = []
    for (const c of srj.connections) {
      const P = c.pointsToConnect
      if (P.length === 2) { this.pairs.push({ ...c, width: W, nominalTraceWidth: W, net: c.name }); continue }
      mstPairs(P).forEach(([a, b], k) => this.pairs.push({ name: `${c.name}_mst${k}`, net: c.name, width: W, nominalTraceWidth: W, pointsToConnect: [P[a], P[b]] }))
    }
    this.portIds = new Map()
    for (const ob of srj.obstacles) for (const id of ob.connectedTo ?? []) this.portIds.set(id, ob.connectedTo)
    this.comp = Object.fromEntries(cj.filter((e) => e.type === 'pcb_port').map((p) => [p.pcb_port_id, p.pcb_component_id]))
    this.padsOf = {}
    for (const e of cj) if ((e.type === 'pcb_smtpad' || e.type === 'pcb_plated_hole') && e.pcb_component_id) (this.padsOf[e.pcb_component_id] ??= []).push([e.x, e.y])
    this.obsOf = new Map()       // pair index -> its trace obstacles (routed pairs only)
    this.ROPT = { gridStep: GRID, clearance: CL, maxIterations: 300000, viaCost: 1e9, hWeight: 1.25, turnCost: 1000, trackMargin: 0, directionPreferenceCost: 0, busAttractionRadius: 1, busAttractionBonus: 5000 }
  }

  len(i) { const p = this.pairs[i].pointsToConnect; return Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) }

  segObstacles(trace, ids) {
    const obs = [], W = this.W
    const r = trace.route.filter((p) => p.route_type === 'wire')
    for (let i = 0; i + 1 < r.length; i++) {
      const a = r[i], b = r[i + 1], L = Math.hypot(b.x - a.x, b.y - a.y), w = (a.width ?? W)
      if (a.x === b.x || a.y === b.y) obs.push({ type: 'rect', layers: ['top'], center: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, width: Math.abs(b.x - a.x) + w, height: Math.abs(b.y - a.y) + w, connectedTo: ids })
      else { const n = Math.max(1, Math.ceil(L / (w / 3))); for (let k = 0; k <= n; k++) { const t = k / n; obs.push({ type: 'rect', layers: ['top'], center: { x: a.x + t * (b.x - a.x), y: a.y + t * (b.y - a.y) }, width: w, height: w, connectedTo: ids }) } }
    }
    return obs
  }

  route1(i) {         // one pair against the pads and every other routed pair: true when it routed
    const c = this.pairs[i], p = c.pointsToConnect, B = this.srj.bounds, G = this.GRID
    const all = this.srj.obstacles.slice()
    for (const [j, o] of this.obsOf) if (j !== i) for (const q of o) all.push(q)
    const base = { ...this.srj, layerCount: 1, minTraceWidth: this.W, nominalTraceWidth: this.W, minTraceToPadEdgeClearance: this.CL, connections: [c] }
    for (const m of this.WIN) {
      let one
      if (m === Infinity) one = { ...base, obstacles: all }
      else {
        const sn = (v, lo) => lo + Math.floor((v - lo) / G + 1e-9) * G, su = (v, lo) => lo + Math.ceil((v - lo) / G - 1e-9) * G
        const wb = { minX: Math.max(B.minX, sn(Math.min(p[0].x, p[1].x) - m, B.minX)), maxX: Math.min(B.maxX, su(Math.max(p[0].x, p[1].x) + m, B.minX)),
                     minY: Math.max(B.minY, sn(Math.min(p[0].y, p[1].y) - m, B.minY)), maxY: Math.min(B.maxY, su(Math.max(p[0].y, p[1].y) + m, B.minY)) }
        one = { ...base, bounds: wb, obstacles: all.filter((q) => q.center.x + q.width / 2 > wb.minX - 1 && q.center.x - q.width / 2 < wb.maxX + 1 && q.center.y + q.height / 2 > wb.minY - 1 && q.center.y - q.height / 2 < wb.maxY + 1) }
      }
      try {
        const out = this.gr.routeSimpleRouteJson(one, this.ROPT)
        const ts = Array.isArray(out) ? out : (out.traces ?? [])
        if (!ts.length || ts.some((t) => t.route.some((q) => q.route_type === 'via' || (q.layer && q.layer !== 'top')))) continue
        const ids = this.portIds.get(p[0].pcb_port_id) ?? [c.name]
        this.obsOf.set(i, ts.flatMap((t) => this.segObstacles(t, ids)))
        return true
      } catch { /* widen */ }
    }
    return false
  }

  fullPass() {
    const t = performance.now()
    this.obsOf.clear()
    const order = this.pairs.map((_, i) => i).sort((a, b) => (this.isGnd(this.pairs[a].net) - this.isGnd(this.pairs[b].net)) || (this.len(a) - this.len(b)))
    for (const i of order) this.route1(i)
    return { ...this.state(), ms: +(performance.now() - t).toFixed(1) }
  }

  state() { return { routed: this.obsOf.size, pairs: this.pairs.length, jumpers: this.pairs.length - this.obsOf.size } }

  components() { return Object.keys(this.padsOf).filter((c) => this.pairs.some((p) => p.pointsToConnect.some((q) => this.comp[q.pcb_port_id] === c))) }

  // the core of every evaluation: obstacles to replace, end points to move, then rip up + reroute
  _delta(moveObs, movePt, commit) {
    const snap = { obs: this.srj.obstacles, pts: this.pairs.map((p) => p.pointsToConnect), map: new Map(this.obsOf) }
    const t0 = performance.now()
    const moved = []
    this.srj.obstacles = this.srj.obstacles.map((o) => { const n = moveObs.get(o); if (n) { moved.push(n); return n } return o })
    const touched = new Set()
    this.pairs.forEach((p, i) => { const np = p.pointsToConnect.map((q) => movePt(q) ?? q); if (np.some((q, k) => q !== p.pointsToConnect[k])) { touched.add(i); p.pointsToConnect = np } })
    const g = this.CL + this.W / 2
    const ov = (a, b) => Math.abs(a.center.x - b.center.x) < (a.width + b.width) / 2 + g && Math.abs(a.center.y - b.center.y) < (a.height + b.height) / 2 + g
    for (const [j, o] of this.obsOf) if (!touched.has(j) && o.some((r) => moved.some((m) => ov(r, m)))) touched.add(j)
    for (const i of touched) this.obsOf.delete(i)
    let ok = 0
    for (const i of [...touched].sort((a, b) => this.len(a) - this.len(b))) ok += this.route1(i)
    const res = { touched: touched.size, failed: touched.size - ok, ...this.state(), ms: +(performance.now() - t0).toFixed(1) }
    if (!commit) {
      this.srj.obstacles = snap.obs
      this.pairs.forEach((p, i) => { p.pointsToConnect = snap.pts[i] })
      this.obsOf = snap.map
    }
    return res
  }

  /** move a part (pcb_component_id) by (dx, dy) mm: -> {touched, failed, routed, pairs, jumpers, ms}; undone unless commit */
  evalMove(cid, dx, dy, { commit = false } = {}) {
    const P = this.padsOf[cid] || []
    const near = (o) => P.some(([x, y]) => Math.abs(o.center.x - x) < 0.01 && Math.abs(o.center.y - y) < 0.01)
    const mo = new Map()
    for (const o of this.srj.obstacles) if (near(o)) mo.set(o, { ...o, center: { x: o.center.x + dx, y: o.center.y + dy } })
    const r = this._delta(mo, (q) => this.comp[q.pcb_port_id] === cid ? { ...q, x: q.x + dx, y: q.y + dy } : null, commit)
    if (commit) this.padsOf[cid] = P.map(([x, y]) => [x + dx, y + dy])
    return r
  }

  /** two pads (pcb_port_ids, one part) trade nets, i.e. trade places in the netlist: -> as evalMove */
  evalSwap(a, b, { commit = false } = {}) {
    const all = this.pairs.flatMap((p) => p.pointsToConnect)
    const pa = all.find((q) => q.pcb_port_id === a), pb = all.find((q) => q.pcb_port_id === b)
    if (!pa || !pb) throw new Error('swap: both pads must be netted')
    const near = (o, x, y) => Math.abs(o.center.x - x) < 0.01 && Math.abs(o.center.y - y) < 0.01
    const mo = new Map()
    for (const o of this.srj.obstacles) {
      if (near(o, pa.x, pa.y)) mo.set(o, { ...o, center: { x: pb.x, y: pb.y } })
      else if (near(o, pb.x, pb.y)) mo.set(o, { ...o, center: { x: pa.x, y: pa.y } })
    }
    return this._delta(mo, (q) => q.pcb_port_id === a ? { ...q, x: pb.x, y: pb.y } : q.pcb_port_id === b ? { ...q, x: pa.x, y: pa.y } : null, commit)
  }
}
