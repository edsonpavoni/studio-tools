// placelib.mjs · the placer as a function (trilha-fast, 2026-11-04): runPlace(bd, opts) -> the object place.mjs
// prints. place.mjs (the CLI) and worker.mjs (the persistent worker) call it. Every call builds its own model
// from bd, so one process can run it again and again (tests/js/worker.test.mjs runs rev3's golden twice).
// What it does: place.mjs's header. In the fork: geom.mjs's O(n^2) mstPairs + a lean crossingsOf, same result.

import { rot, turnWH, keepoutBox, mstPairs, segCross, rotBox, overlap, rng, rotA, hullWorld, polyBox, satDepth, distToConvex, outsideField, outsideBy } from './geom.mjs'

export function runPlace(bd, opts = {}) {
  const ITERS = +(opts.iters ?? 150000), RESTARTS = +(opts.restarts ?? 3), SEED0 = +(opts.seed ?? 1), SWAPS = !!opts.swaps
  const log = opts.log ?? ((s) => process.stderr.write(s))
  const t0 = Date.now()

  // ---- the model
  const comps = (bd.comps || []).map((c, i) => ({ i, name: c.name, cx: c.x, cy: c.y, w: Math.max(c.w, 0.6), h: Math.max(c.h, 0.6), tx: 0, ty: 0, r: 0, pads: [] }))
  const byName = Object.fromEntries(comps.map((c) => [c.name, c]))
  const pads = bd.pads.map((p, i) => ({ i, name: p.name, comp: byName[p.comp], ox: 0, oy: 0, net: p.net, w: p.pad_w || p.d, h: p.pad_h || p.d, x: p.x, y: p.y }))
  for (const p of pads) if (p.comp) { p.ox = p.x - p.comp.cx; p.oy = p.y - p.comp.cy; p.comp.pads.push(p) }
  // a part is as big as its pads reach (hold-down tabs sit outside tscircuit's body size)
  for (const c of comps) if (c.pads.length) {
    const rx = Math.max(...c.pads.map((p) => Math.abs(p.ox) + p.w / 2)), ry = Math.max(...c.pads.map((p) => Math.abs(p.oy) + p.h / 2))
    c.w = Math.max(c.w, 2 * rx); c.h = Math.max(c.h, 2 * ry)
  }
  const PLANE = bd.plane || null
  const nets = {}
  for (const [n, idx] of Object.entries(bd.nets)) if (n !== PLANE) nets[n] = idx.map((i) => pads[i]).filter((p) => p.comp)
  const EDGE = new Set(bd.edge || []), FIXED = new Set(bd.fixed || [])
  const ol = bd.outline || [[-50, -50], [50, -50], [50, 50], [-50, 50]]
  const bx0 = Math.min(...ol.map((q) => q[0])), bx1 = Math.max(...ol.map((q) => q[0])), by0 = Math.min(...ol.map((q) => q[1])), by1 = Math.max(...ol.map((q) => q[1]))
  const MARGIN = 1.5, GAP = 1.2     // mm: from the rim, between parts
  const HOLES = (bd.holes || []).map((h) => ({ x: h.x, y: h.y, r: (h.d || 3) / 2 + 1.0 }))   // a mount hole and the web around it: no pad there
  // keep-outs: rect {x,y,w,h}, circle or poly -> bbox; the owner is the one netmap named (k.owner), else the
  // part whose design bbox holds the centre
  const keep = (bd.keepouts || []).map((k) => {
    const [x0, y0, x1, y1] = keepoutBox(k)
    const mx = (x0 + x1) / 2, my = (y0 + y1) / 2
    const owner = (k.owner && byName[k.owner]) || comps.find((c) => Math.abs(mx - c.cx) <= c.w / 2 && Math.abs(my - c.cy) <= c.h / 2)
    return { x0, y0, x1, y1, owner }
  })
  // a keep-out moves with its owner: store it relative to the owner's design centre
  for (const k of keep) if (k.owner) { k.ox0 = k.x0 - k.owner.cx; k.oy0 = k.y0 - k.owner.cy; k.ox1 = k.x1 - k.owner.cx; k.oy1 = k.y1 - k.owner.cy }

  // pin swap groups: pads of one part that may trade nets. NOT USED IN PRODUCTION: server.py's /place
  // passes --swaps only on ?swaps=1 and nothing in the page asks for it; kept for hand runs.
  const groups = []
  if (SWAPS) for (const g of bd.swaps || []) {
    const c = byName[g.part]; if (!c) continue
    const ps = g.pins.map((pn) => c.pads.find((p) => p.name === `${g.part}.${pn}`)).filter(Boolean)
    if (ps.length > 1) groups.push(ps)
  }
  const originalNet = new Map(pads.map((p) => [p, p.net]))

  // ---- bodies (trilha-stage2, 2026-11-04): bd.env = envelope.py's envelopes.json (server.py adds it). Edson's
  // rule: a move acts on the whole component, pins + 3D body; bodies never overlap and keep env.gap (0.5 mm).
  // Each part carries its silhouette's convex hull (local, about the pivot, design rot taken out), its face and z.
  // Once the moved parts are clean, a move that gives them a clash is REJECTED (not just penalised); while they
  // are not (an invalid start), the clash is a steep cost that pulls them apart. envelope.py is the final gate.
  const ENV = bd.env || null
  const BGAP = ENV ? +(ENV.gap ?? 0.5) : 0
  const OUTL = ENV && ENV.outline && ENV.outline.length >= 3 ? outsideField(ENV.outline) : null
  if (ENV) {
    const E = Object.fromEntries((ENV.components || []).map((e) => [e.name, e]))
    for (const c of comps) {
      const e = E[c.name]
      if (!e || !e.hull || !e.hull.length || e.hull[0].length < 3) continue
      const dr = +(e.design?.[2] || 0)
      c.body = { face: e.face, z0: +e.z[0], z1: +e.z[1], ok: +(e.outside_ok || 0), hull0: e.hull[0].map(([x, y]) => rotA(x, y, dr)),
                 b0: rotA(e.body[0], e.body[1], dr), dr }
    }
  }
  // keep-outs on the bodies (envelope.json's: circle, ring, rect, poly; face, z band, owner, except)
  const BKEEP = ENV ? (ENV.keepouts || []).map((k) => {
    const shape = k.shape || (k.poly ? 'poly' : k.r1 !== undefined ? 'ring' : k.r !== undefined ? 'circle' : 'rect')
    const face = ({ top: 'copper', bottom: 'bare' })[k.face] || k.face || 'both'
    const z = k.z || [0, null]
    const owner = k.owner ? byName[k.owner] : null
    const dr = owner && owner.body ? owner.body.dr : 0
    const P = (x, y) => owner ? rotA(x, y, dr) : [x, y]          // an owned zone: owner's local frame -> its design-world turn
    let poly = null, ctr = null
    if (shape === 'rect') poly = 'x0' in k ? [[k.x0, k.y0], [k.x1, k.y0], [k.x1, k.y1], [k.x0, k.y1]] : [[k.x - k.w / 2, k.y - k.h / 2], [k.x + k.w / 2, k.y - k.h / 2], [k.x + k.w / 2, k.y + k.h / 2], [k.x - k.w / 2, k.y + k.h / 2]]
    else if (shape === 'poly') poly = k.poly
    else ctr = [k.x, k.y]
    return { id: k.id, shape, face, z0: +(z[0] || 0), z1: z[1] === null || z[1] === undefined ? Infinity : +z[1], owner, exc: new Set(k.except || []),
             gap: k.gap ?? null, r: k.r, r0: k.r0, r1: k.r1, poly0: poly && poly.map(([x, y]) => P(x, y)), ctr0: ctr && P(ctr[0], ctr[1]) }
  }) : []

  // ---- geometry
  function place(c) {       // world positions of a part's pads and its bbox
    for (const p of c.pads) { const [x, y] = rot(p.ox, p.oy, c.r); p.x = c.cx + x + c.tx; p.y = c.cy + y + c.ty }
    ;[c.W, c.H] = turnWH(c.w, c.h, c.r); c.x = c.cx + c.tx; c.y = c.cy + c.ty
    if (c.body) {
      c.hw = hullWorld(c.body.hull0, c.x, c.y, c.r); c.hb = polyBox(c.hw)
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity          // the copper: pads' extent
      for (const p of c.pads) { const [pw_, ph_] = turnWH(p.w, p.h, c.r), hw = pw_ / 2, hh = ph_ / 2
        x0 = Math.min(x0, p.x - hw); x1 = Math.max(x1, p.x + hw); y0 = Math.min(y0, p.y - hh); y1 = Math.max(y1, p.y + hh) }
      c.pb = c.pads.length ? [x0, y0, x1, y1] : null
    }
  }
  for (const c of comps) place(c)
  function bboxOf(c) { return [c.x - c.W / 2, c.y - c.H / 2, c.x + c.W / 2, c.y + c.H / 2] }
  // ---- body cost: what the 3D envelope says about one part (0 = clean)
  const zMeet = (a, b) => a.z1 > b.z0 + 1e-9 && a.z0 < b.z1 - 1e-9
  function bodyPair(c, o) {      // > 0: the two hulls (grown by gap/2 each) meet; the depth gives the gradient
    const a = c.body, b = o.body
    if (a.face !== b.face || !zMeet(a, b)) return 0
    const A = c.hb, B = o.hb
    if (A[0] > B[2] + BGAP || B[0] > A[2] + BGAP || A[1] > B[3] + BGAP || B[1] > A[3] + BGAP) return 0
    const d = satDepth(c.hw, o.hw), v = d + BGAP
    return v > 1e-6 ? v * v + (d > 1e-6 ? 50 : 1) : 0
  }
  // copper between two parts' pads (bodies say nothing about lands that reach past a body, or about parts on
  // opposite faces whose through-hole pins meet the other's lands): pad boxes PGAP apart
  const PGAP = 0.3
  function padPair(c, o) {
    if (!c.pb || !o.pb || !overlap(c.pb, o.pb, PGAP)) return 0
    let k = 0
    for (const p of c.pads) { const [pw2, ph2] = turnWH(p.w, p.h, c.r), pw = pw2 / 2, ph = ph2 / 2, A = [p.x - pw, p.y - ph, p.x + pw, p.y + ph]
      for (const q of o.pads) { const [qw2, qh2] = turnWH(q.w, q.h, o.r), qw = qw2 / 2, qh = qh2 / 2
        const v = overlap(A, [q.x - qw, q.y - qh, q.x + qw, q.y + qh], PGAP); if (v > 1e-9) k += v + 1 } }
    return k
  }
  function zoneAt(k) {          // a keep-out as it sits now (an owned one under its owner's move)
    const o = k.owner
    const T = (p) => { if (!o) return p; const [a, b] = rot(p[0], p[1], o.r); return [o.x + a, o.y + b] }
    return { poly: k.poly0 && k.poly0.map(T), ctr: k.ctr0 && T(k.ctr0) }
  }
  function bodyZone(c, k) {
    const a = c.body
    if (k.owner === c || k.exc.has(c.name)) return 0
    if (k.face !== 'both' && k.face !== a.face) return 0
    if (!(a.z1 > k.z0 + 1e-9 && a.z0 < k.z1 - 1e-9)) return 0
    const g = k.gap === null ? BGAP : +k.gap, z = zoneAt(k)
    let v = 0
    if (k.shape === 'circle') v = k.r + g - distToConvex(z.ctr[0], z.ctr[1], c.hw)
    else if (k.shape === 'ring') {
      const dmin = distToConvex(z.ctr[0], z.ctr[1], c.hw), dmax = Math.max(...c.hw.map((q) => Math.hypot(q[0] - z.ctr[0], q[1] - z.ctr[1])))
      v = Math.min(dmax - (k.r0 - g), k.r1 + g - dmin)
    } else v = satDepth(c.hw, z.poly) + g
    return v > 1e-6 ? v * v + 25 : 0
  }
  function bodyCost(c, only) {   // clashes with the other bodies (or only those in `only`), the outline, the keep-outs
    if (!c.body) return 0
    let k = 0
    for (const o of comps) if (o !== c && o.body && (!only || only.has(o))) k += bodyPair(c, o) + padPair(c, o)
    if (OUTL) { const v = outsideBy(OUTL, c.hw, c.body.ok); if (v > 1e-6) k += 4 * v * v + 25 }
    for (const z of BKEEP) k += bodyZone(c, z)
    return k
  }
  function kr(k) {        // the keep-out as it sits under its (moved, turned) owner
    const o = k.owner, b = rotBox([k.ox0, k.oy0, k.ox1, k.oy1], o.r)
    return [o.x + b[0], o.y + b[1], o.x + b[2], o.y + b[3]]
  }

  // ---- edges: an MST per net, recomputed when the net moves
  const edges = {}       // net -> [[pa, pb], ...]
  function mst(net) { const P = nets[net]; return mstPairs(P).map(([i, j]) => [P[i], P[j]]) }
  for (const n in nets) edges[n] = mst(n)
  const cross = segCross   // proper crossing of segments ab and cd (shared endpoints do not count)
  const seg = (e) => [[e[0].x, e[0].y], [e[1].x, e[1].y]]
  function crossingsOf(netsA) {   // trilha-fast: the same count, no allocation, a bounding-box reject first
    let n = 0
    const A = new Set(netsA)
    const o = (px, py, qx, qy, rx, ry) => (qx - px) * (ry - py) - (qy - py) * (rx - px)
    for (const na of netsA) for (const ea of edges[na]) {
      const ax = ea[0].x, ay = ea[0].y, bx = ea[1].x, by = ea[1].y
      const x0 = Math.min(ax, bx), x1 = Math.max(ax, bx), y0 = Math.min(ay, by), y1 = Math.max(ay, by)
      for (const nb in edges) {
        if (nb === na || (A.has(nb) && nb < na)) continue
        for (const eb of edges[nb]) {
          const cx = eb[0].x, cy = eb[0].y, dx = eb[1].x, dy = eb[1].y
          if ((cx < x0 && dx < x0) || (cx > x1 && dx > x1) || (cy < y0 && dy < y0) || (cy > y1 && dy > y1)) continue
          const d1 = o(cx, cy, dx, dy, ax, ay), d2 = o(cx, cy, dx, dy, bx, by), d3 = o(ax, ay, bx, by, cx, cy), d4 = o(ax, ay, bx, by, dx, dy)
          if (((d1 > 0) !== (d2 > 0)) && ((d3 > 0) !== (d4 > 0))) n++
        }
      }
    }
    return n
  }
  function lengthOf(netsA) { let L = 0; for (const n of netsA) for (const e of edges[n]) L += Math.hypot(e[0].x - e[1].x, e[0].y - e[1].y); return L }
  function partCost(c) {          // overlap, rim, edge-connector, keep-out: everything that is about one part
      let k = 0
      const bb = bboxOf(c)
      for (const o of comps) if (o !== c && !(c.body && o.body)) k += 400 * overlap(bb, bboxOf(o), GAP)
      const out = Math.max(0, bx0 + MARGIN - bb[0]) + Math.max(0, bb[2] - (bx1 - MARGIN)) + Math.max(0, by0 + MARGIN - bb[1]) + Math.max(0, bb[3] - (by1 - MARGIN))
      k += 400 * out * out
      if (EDGE.has(c.name)) {
        const ds = [bb[0] - bx0, bx1 - bb[2], bb[1] - by0, by1 - bb[3]]
        const d = Math.min(...ds); k += 60 * Math.max(0, d - MARGIN)
        // a connector lies along its edge: its long side parallel to the rim it sits on, so the cable leaves outward
        const side = ds.indexOf(d), alongX = side >= 2       // 0,1: left/right rim (long side vertical); 2,3: bottom/top rim (long side horizontal)
        if ((c.W >= c.H) !== alongX) k += 120
      }
      for (const h of HOLES) for (const q of c.pads) { const dd = Math.hypot(q.x - h.x, q.y - h.y) - Math.max(q.w, q.h) / 2; if (dd < h.r) k += 300 * (h.r - dd) }
      for (const kk of keep) { if (kk.owner === c) continue; const r = kk.owner ? kr(kk) : [kk.x0, kk.y0, kk.x1, kk.y1]; for (const p of c.pads) if (p.x > r[0] && p.x < r[2] && p.y > r[1] && p.y < r[3]) k += 600 }
      return k
  }
  const W_X = 1000, W_L = 1.0
  function total() {
    let cx_ = 0, L = 0, k = 0
    const ns = Object.keys(edges)
    for (let i = 0; i < ns.length; i++) for (const ea of edges[ns[i]]) { const sa = seg(ea); for (let j = i + 1; j < ns.length; j++) for (const eb of edges[ns[j]]) { const sb = seg(eb); if (cross(sa[0], sa[1], sb[0], sb[1])) cx_++ } }
    for (const n of ns) L += lengthOf([n])
    for (const c of comps) k += partCost(c) / 2        // overlaps are counted from both sides
    if (ENV) for (const c of comps) k += 400 * bodyCost(c) / 2
    return { x: cx_, L, k, cost: W_X * cx_ + W_L * L + k }
  }

  // ---- annealing
  const netsOf = (cs) => [...new Set(cs.flatMap((c) => c.pads.map((p) => p.net)).filter((n) => n && nets[n]))]
  function anneal(seed, iters) {
    const R = rng(seed)
    let cur = total(), best = { cost: cur.cost, state: snapshot() }
    const movable = comps.filter((c) => !FIXED.has(c.name))
    const T0 = 400, T1 = 0.3
    let rejected = 0
    for (let it = 0; it < iters; it++) {
      const T = T0 * Math.pow(T1 / T0, it / iters)
      const kind = R()
      let cs, undo
      if (SWAPS && groups.length && kind < 0.08) {               // trade the nets of two swappable pins
        const g = groups[Math.floor(R() * groups.length)]
        const a = g[Math.floor(R() * g.length)], b = g[Math.floor(R() * g.length)]
        if (a === b || a.net === b.net) continue
        const ns = [a.net, b.net].filter((n) => nets[n])
        const before = crossingsOf(ns) * W_X + lengthOf(ns) * W_L
        const na = a.net, nb = b.net
        // p takes q's place in q's net; called twice with the same (p, q) it undoes itself
        // (the old undo looked a up in na after the trade, found nothing, and kept every trade)
        const trade = (p, q) => { const np = p.net, nq = q.net, ip = nets[np] ? nets[np].indexOf(p) : -1, iq = nets[nq] ? nets[nq].indexOf(q) : -1
          if (ip >= 0) nets[np][ip] = q; if (iq >= 0) nets[nq][iq] = p; p.net = nq; q.net = np; for (const n of ns) edges[n] = mst(n) }
        trade(a, b)
        const after = crossingsOf(ns) * W_X + lengthOf(ns) * W_L
        const d = after - before
        if (d <= 0 || R() < Math.exp(-d / T)) {
          cur.cost += d
          if (cur.cost < best.cost - 1e-9) best = { cost: cur.cost, state: snapshot() }
        } else trade(a, b)
        continue
      }
      if (!movable.length) continue                                 // every part fixed: only pin trades are left
      if (kind < 0.55) {                                            // shift one part
        const c = movable[Math.floor(R() * movable.length)]
        const s = 0.4 + 18 * T / T0
        cs = [c]; undo = [[c, c.tx, c.ty, c.r]]
        c.tx = +(c.tx + (R() - 0.5) * 2 * s).toFixed(1); c.ty = +(c.ty + (R() - 0.5) * 2 * s).toFixed(1)
      } else if (kind < 0.75) {                                     // turn one part
        const c = movable[Math.floor(R() * movable.length)]
        cs = [c]; undo = [[c, c.tx, c.ty, c.r]]
        c.r = (c.r + (R() < 0.5 ? 90 : 270)) % 360
      } else {                                                      // two parts trade places
        const a = movable[Math.floor(R() * movable.length)], b = movable[Math.floor(R() * movable.length)]
        if (a === b) continue
        cs = [a, b]; undo = [[a, a.tx, a.ty, a.r], [b, b.tx, b.ty, b.r]]
        if (a.body && b.body) {        // the bodies trade places, not the pivots (the PD's body sits 10 mm off its pads)
          const ba = rot(a.body.b0[0], a.body.b0[1], a.r), bb = rot(b.body.b0[0], b.body.b0[1], b.r)
          const wa = [a.x + ba[0], a.y + ba[1]], wb = [b.x + bb[0], b.y + bb[1]]
          a.tx = +(wb[0] - ba[0] - a.cx).toFixed(1); a.ty = +(wb[1] - ba[1] - a.cy).toFixed(1)
          b.tx = +(wa[0] - bb[0] - b.cx).toFixed(1); b.ty = +(wa[1] - bb[1] - b.cy).toFixed(1)
        } else {
          const ax = a.x, ay = a.y
          a.tx = +(b.x - a.cx).toFixed(1); a.ty = +(b.y - a.cy).toFixed(1); b.tx = +(ax - b.cx).toFixed(1); b.ty = +(ay - b.cy).toFixed(1)
        }
      }
      const ns = netsOf(cs)
      const bodyBefore = ENV ? cs.reduce((s, c) => s + bodyCost(c), 0) : 0
      const before = crossingsOf(ns) * W_X + lengthOf(ns) * W_L + cs.reduce((s, c) => s + partCost(c), 0) + 400 * bodyBefore
      for (const c of cs) place(c)
      const bodyAfter = ENV ? cs.reduce((s, c) => s + bodyCost(c), 0) : 0
      if (ENV && bodyBefore <= 0 && bodyAfter > 0) {   // Edson's rule: a clean part stays clean
        for (const [c, tx, ty, r] of undo) { c.tx = tx; c.ty = ty; c.r = r; place(c) }
        rejected++
        continue
      }
      for (const n of ns) edges[n] = mst(n)
      const after = crossingsOf(ns) * W_X + lengthOf(ns) * W_L + cs.reduce((s, c) => s + partCost(c), 0) + 400 * bodyAfter
      const d = after - before
      if (d <= 0 || R() < Math.exp(-d / T)) {
        cur.cost += d
        if (cur.cost < best.cost - 1e-9) best = { cost: cur.cost, state: snapshot() }
      } else {
        for (const [c, tx, ty, r] of undo) { c.tx = tx; c.ty = ty; c.r = r; place(c) }
        for (const n of ns) edges[n] = mst(n)
      }
    }
    restore(best.state)
    rejectedAll += rejected
    return total()
  }
  function snapshot() { return { parts: comps.map((c) => [c.tx, c.ty, c.r]), nets: pads.map((p) => p.net) } }
  function restore(s) {
    comps.forEach((c, i) => { [c.tx, c.ty, c.r] = s.parts[i]; place(c) })
    pads.forEach((p, i) => { p.net = s.nets[i] })
    for (const n in nets) nets[n] = []
    for (const p of pads) if (p.net && nets[p.net] && p.comp) nets[p.net].push(p)
    for (const n in nets) edges[n] = mst(n)
  }

  let rejectedAll = 0
  const before = total()
  let bestRun = null, bestState = null
  for (let k = 0; k < RESTARTS; k++) {
    const start = snapshot()
    const r = anneal(SEED0 + k, ITERS)
    log(`restart ${k + 1}/${RESTARTS}: ${r.x} crossings, ${r.L.toFixed(0)} mm, other ${r.k.toFixed(0)}\n`)
    if (!bestRun || r.cost < bestRun.cost) { bestRun = r; bestState = snapshot() }
    restore(start)
  }
  restore(bestState)
  // snap to the half millimetre, one part at a time, keeping a part's snap only when it costs no crossing
  // (the comment promised this check; without it rev2 went 0 -> 2 crossings in the snap alone)
  for (const n in nets) edges[n] = mst(n)
  let xNow = total().x
  for (const c of comps) {
    const tx = c.tx, ty = c.ty
    c.tx = Math.round(tx * 2) / 2; c.ty = Math.round(ty * 2) / 2
    if (c.tx === tx && c.ty === ty) continue
    const b0 = ENV ? bodyCost(c) : 0
    place(c); const ns = netsOf([c]); for (const n of ns) edges[n] = mst(n)
    const x = total().x
    if (x > xNow || (ENV && bodyCost(c) > b0 + 1e-9)) { c.tx = tx; c.ty = ty; place(c); for (const n of ns) edges[n] = mst(n) } else xNow = x
  }
  const after = total()

  const moves = {}
  for (const c of comps) if (c.tx || c.ty || c.r) moves[c.name] = [c.tx, c.ty, c.r]
  const swaps = []
  for (const p of pads) if (p.net !== originalNet.get(p)) swaps.push({ pad: p.name, was: originalNet.get(p), now: p.net })
  const out = { moves, before: { crossings: before.x, length: +before.L.toFixed(0) }, after: { crossings: after.x, length: +after.L.toFixed(0), other: +after.k.toFixed(0) }, swaps, plane: PLANE, secs: +((Date.now() - t0) / 1000).toFixed(1) }
  { // what is left besides crossings and length, so a bad number has a name
    let ov = 0, rim = 0, edge = 0, ko = 0
    for (const c of comps) { const bb = bboxOf(c)
      for (const o of comps) if (o !== c) ov += overlap(bb, bboxOf(o), GAP) / 2
      rim += Math.max(0, bx0 + MARGIN - bb[0]) + Math.max(0, bb[2] - (bx1 - MARGIN)) + Math.max(0, by0 + MARGIN - bb[1]) + Math.max(0, bb[3] - (by1 - MARGIN))
      if (EDGE.has(c.name)) edge += Math.max(0, Math.min(bb[0] - bx0, bx1 - bb[2], bb[1] - by0, by1 - bb[3]) - MARGIN)
      for (const kk of keep) { if (kk.owner === c) continue; const r = kk.owner ? kr(kk) : [kk.x0, kk.y0, kk.x1, kk.y1]; for (const q of c.pads) if (q.x > r[0] && q.x < r[2] && q.y > r[1] && q.y < r[3]) ko++ } }
    out.left = { overlap_mm2: +ov.toFixed(1), outside_mm: +rim.toFixed(1), connectors_off_edge_mm: +edge.toFixed(1), pads_in_keepout: ko }
    if (ENV) {    // the bodies, by the hulls (envelope.py's exact polygons decide)
      let pairs = 0, depth = 0, gapv = 0, outside = 0, zones = 0, padv = 0
      for (let i = 0; i < comps.length; i++) { const c = comps[i]; if (!c.body) continue
        for (let j = i + 1; j < comps.length; j++) { const o = comps[j]; if (!o.body || !bodyPair(c, o)) continue
          const d = satDepth(c.hw, o.hw); if (d > 1e-6) { pairs++; depth += d } else gapv++ }
        for (let j = i + 1; j < comps.length; j++) if (comps[j].body && padPair(c, comps[j])) padv++
        if (OUTL && outsideBy(OUTL, c.hw, c.body.ok) > 1e-6) outside++
        for (const z of BKEEP) if (bodyZone(c, z)) zones++ }
      out.left.body_overlaps = pairs; out.left.body_overlap_depth_mm = +depth.toFixed(2); out.left.body_gap_violations = gapv
      out.left.pads_closer_than_0_3 = padv; out.left.body_outside = outside; out.left.body_in_keepout = zones; out.left.moves_rejected = rejectedAll
    }
    log(`left: ${JSON.stringify(out.left)}\n`)
  }
  log(`placed: ${before.x} -> ${after.x} crossings, ${before.L.toFixed(0)} -> ${after.L.toFixed(0)} mm, ${Object.keys(moves).length} parts moved, ${swaps.length} pin trades, ${out.secs} s\n`)
  return out
}
