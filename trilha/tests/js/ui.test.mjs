// ui.html's pure functions, extracted from the page as it is served (ui-harness.mjs)
import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { loadUi, pageScript, TRILHA } from './ui-harness.mjs'

const near = (a, b, eps = 1e-6) => Math.abs(a - b) < eps
const J = (x) => JSON.parse(JSON.stringify(x))      // out of the vm's realm, so deepEqual compares values

test('the page script parses', () => { new Function(pageScript()) })

test('rdp keeps the ends and the corners, drops the jitter', () => {
  const { rdp } = loadUi(['distPtSeg', 'rdp'])
  assert.deepEqual(J(rdp([[0, 0], [1, 1]], 0.1)), [[0, 0], [1, 1]])
  const line = Array.from({ length: 11 }, (_, i) => [i, i % 2 ? 0.01 : -0.01])
  assert.deepEqual(J(rdp(line, 0.05)), [line[0], line[10]])
  const L = [[0, 0], [1, 0.001], [2, 0], [2, 1], [2, 2]]
  assert.deepEqual(J(rdp(L, 0.05)), [[0, 0], [2, 0], [2, 2]])
})

test('smooth: one Chaikin pass, ends kept, 2n points', () => {
  const { smooth } = loadUi(['smooth'])
  assert.deepEqual(J(smooth([[0, 0], [4, 0]])), [[0, 0], [4, 0]])
  const s = J(smooth([[0, 0], [4, 0], [4, 4]]))
  assert.deepEqual(s[0], [0, 0]); assert.deepEqual(s[s.length - 1], [4, 4])
  assert.equal(s.length, 2 + 2 * 2)
  assert.deepEqual(s.slice(1, 5), [[1, 0], [3, 0], [4, 1], [4, 3]])
})

test('polySize, polyArea and primOutline (rect, keep-out, ellipse)', () => {
  const ui = loadUi(['polySize', 'polyArea', 'primOutline'], { boardTool: 'rect' })
  assert.deepEqual(J(ui.polySize([[1, 2], [5, 3], [2, 9]])), [4, 7])
  assert.equal(ui.polyArea([[0, 0], [2, 0], [2, 3], [0, 3]]), 6)          // CCW positive
  assert.equal(ui.polyArea([[0, 3], [2, 3], [2, 0], [0, 0]]), -6)
  const p = { x0: 4, y0: 5, x1: 0, y1: 1 }                                // dragged backwards
  assert.deepEqual(J(ui.primOutline(p)), [[0, 1], [4, 1], [4, 5], [0, 5]])
  ui.ctx.boardTool = 'keepout'
  assert.deepEqual(J(ui.primOutline(p)), [[0, 1], [4, 1], [4, 5], [0, 5]])
  ui.ctx.boardTool = 'circle'
  const c = ui.primOutline(p)
  assert.equal(c.length, 64)
  for (const [x, y] of c) assert.ok(near(((x - 2) / 2) ** 2 + ((y - 3) / 2) ** 2, 1, 2e-3))   // points kept to 0.001 mm
  const [w, h] = ui.polySize(c); assert.ok(near(w, 4, 1e-3) && near(h, 4, 1e-3))
})

test('segSeg: a crossing is distance 0, parallels their gap', () => {
  const { segSeg } = loadUi(['distPtSeg', 'ccw', 'segSeg'])
  assert.equal(segSeg(-1, 0, 1, 0, 0, -1, 0, 1), 0)
  assert.ok(near(segSeg(0, 0, 4, 0, 0, 1, 4, 1), 1))
  assert.ok(near(segSeg(0, 0, 1, 0, 2, 0, 3, 0), 1))
})

/* ---- moves: the page and netmap.apply_moves must give ONE geometry ---- */
const SMD = path.join(TRILHA, 'research', 'smd-3d', 'smd-test', 'dist', 'index', 'circuit.json')
// U5 is a SOT-223 designed at 90°; the keep-out under it must follow its turn
const MOVES = { U5: [1.5, -2, 90], U1: [0, 0, 270], R1: [-1, 0.5, 180], C1: [2, 3], U3: [0, 0, -90] }
function netmap(cj, moves) {
  const py = `import sys, json; sys.path.insert(0, ${JSON.stringify(TRILHA)}); import netmap
print(json.dumps(netmap.extract(sys.argv[1], moves=json.loads(sys.argv[2]))))`
  return JSON.parse(execFileSync('python3', ['-c', py, cj, JSON.stringify(moves)], { encoding: 'utf8' }))
}
function withKeepout() {           // smd-test plus a keep-out under U5 (tscircuit's pcb_keepout, board level)
  const cj = JSON.parse(fs.readFileSync(SMD, 'utf8'))
  cj.push({ type: 'pcb_keepout', pcb_keepout_id: 'ko_test', shape: 'rect', center: { x: -3, y: -7.5 }, width: 4, height: 1.5, layers: ['top'], description: 'test' })
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'trilha-ui-')), 'circuit.json')
  fs.writeFileSync(f, JSON.stringify(cj)); return f
}
function pageWith(B, moves) {     // the page's boot: remember design positions, then applyMoves
  for (const p of B.pads) { p.bx = p.x; p.by = p.y; p.bw = p.pad_w; p.bh = p.pad_h }
  for (const c of B.comps) { c.bx = c.x; c.by = c.y; c.brot = c.rot || 0 }
  const ui = loadUi(['padComp', 'compByName', 'applyMoves', 'compTurn', 'compCorners', 'compAt'], { B, moves })
  ui.applyMoves()
  return ui
}

test('applyMoves = netmap.apply_moves: pads, pad sizes, keep-outs', () => {
  const cj = withKeepout()
  const B = netmap(cj, {}), want = netmap(cj, MOVES)
  pageWith(B, MOVES)
  const byName = Object.fromEntries(want.pads.map((p) => [p.name, p]))
  let turned = 0
  // 0.01 mm: netmap hands the page part centres rounded to 0.01 (U5 -5.425 -> -5.43) and turns about
  // the exact one itself, so a turned part's pads differ by up to ~7 um. Far under every clearance.
  for (const p of B.pads) {
    const q = byName[p.name]
    assert.ok(near(p.x, q.x, 0.01) && near(p.y, q.y, 0.01), `${p.name}: page ${p.x},${p.y} netmap ${q.x},${q.y}`)
    if (q.pad_w != null) { assert.ok(near(p.pad_w, q.pad_w, 1e-3) && near(p.pad_h, q.pad_h, 1e-3), `${p.name} size`); if (p.pad_w !== p.bw) turned++ }
  }
  assert.ok(turned > 0, 'some rect pad swapped w/h')
  const k = B.keepouts.find((x) => x.owner === 'U5'), kw = want.keepouts.find((x) => x.owner === 'U5')
  assert.ok(k && kw, 'the keep-out is owned by U5')
  assert.ok(near(k.x, kw.x, 0.01) && near(k.y, kw.y, 0.01), `keep-out centre page ${k.x},${k.y} netmap ${kw.x},${kw.y}`)
  assert.ok(near(k.w, kw.w) && near(k.h, kw.h), 'keep-out turned with its owner')
  for (const c of B.comps) {
    const m = MOVES[c.name]
    assert.ok(near(c.x, c.bx + (m ? m[0] : 0)) && near(c.y, c.by + (m ? m[1] : 0)))
  }
})

test('compCorners/compAt: a part designed at 90° keeps its handle over its pads (no double turn)', () => {
  const B = netmap(SMD, {})
  const ui = pageWith(B, {})
  const u5 = B.comps.find((c) => c.name === 'U5')
  assert.equal(u5.rot, 90)
  const box = (cs) => [Math.min(...cs.map((q) => q[0])), Math.min(...cs.map((q) => q[1])), Math.max(...cs.map((q) => q[0])), Math.max(...cs.map((q) => q[1]))]
  const b = box(ui.compCorners(u5))
  assert.ok(near(b[2] - b[0], u5.w) && near(b[3] - b[1], u5.h), 'the design box, on the board axes')
  const pads = B.pads.filter((p) => p.comp === 'U5')
  for (const p of pads) assert.equal(ui.compAt(p.x, p.y), u5, `${p.name} hits U5`)
  // turned 90 by a move: the box turns with it, about the design centre
  ui.ctx.moves = { U5: [0, 0, 90] }; ui.applyMoves()
  const b2 = box(ui.compCorners(u5))
  assert.ok(near(b2[2] - b2[0], u5.h) && near(b2[3] - b2[1], u5.w))
  for (const p of pads) assert.ok(p.x > b2[0] && p.x < b2[2] && p.y > b2[1] && p.y < b2[3], `${p.name} inside the turned box`)
})

/* ---- a part's own holes (cap pegs) travel with it; free holes stay (2026-11-05) ---- */
const GAMB = path.join(TRILHA, '..', '..', 'artworks', 'sunrise-sunset', 'pcb', 'gambiarra', 'dist', 'index', 'circuit.json')
test('applyMoves: a cap\'s peg holes follow it at 0, 90 and 37 degrees; mounting holes do not move', { skip: !fs.existsSync(GAMB) }, () => {
  for (const rot of [0, 90, 37]) {
    const moves = { CAP_L: [3, -2, rot] }
    const B = netmap(GAMB, {}), want = netmap(GAMB, moves)
    for (const p of B.pads) { p.bx = p.x; p.by = p.y; p.bw = p.pad_w; p.bh = p.pad_h }
    for (const c of B.comps) { c.bx = c.x; c.by = c.y; c.brot = c.rot || 0 }
    for (const h of B.holes) { h.bx = h.x; h.by = h.y }          // the page's boot
    const ui = loadUi(['padComp', 'compByName', 'applyMoves', 'compTurn', 'compCorners', 'compAt'], { B, moves })
    ui.applyMoves()
    const owned = B.holes.filter((h) => h.owner === 'CAP_L'), free = B.holes.filter((h) => !h.owner)
    assert.equal(owned.length, 2, 'two peg holes owned by CAP_L')
    assert.ok(free.length >= 4, 'the mounting holes are free')
    const wown = want.holes.filter((h) => h.owner === 'CAP_L')
    for (const h of owned) assert.ok(wown.some((w) => near(h.x, w.x, 0.02) && near(h.y, w.y, 0.02)), `rot ${rot}: peg ${h.x},${h.y} not where netmap puts it`)
    for (const h of free) assert.ok(near(h.x, h.bx) && near(h.y, h.by), 'a free hole stayed')
  }
})

// ---- 2026-11-05: the check (islands, art exemption, debounce) ----
const geomFns = ['distPtSeg', 'ccw', 'segSeg', 'strokeBB', 'distStrokes', 'distPtStroke', 'segRect', 'strokePadSurf', 'ptInPoly', 'distToPoly', 'd2']
const padAt = (name, net, x, y) => ({ name, net, x, y, d: 1.6, pad_w: 1.6, pad_h: 1.6, shape: 'circle' })

test('analyze names the islands of an open net and keeps an unstarted net quiet', () => {
  const pads = [padAt('A.1', 'GND', 0, 0), padAt('A.2', 'GND', 10, 0), padAt('B.1', 'SIG', 0, 5), padAt('B.2', 'SIG', 10, 5)]
  const B = { pads, nets: { GND: [0, 1], SIG: [2, 3] }, pour_net: null, min_gap: 0.171, holes: [], comps: [] }
  const strokes = [{ pts: [[0, 0], [4, 0]], w: 0.4 }]               // GND begun, not closed; SIG untouched
  const ui = loadUi(['analyze', 'boardCheck', ...geomFns], {
    B, strokes, conn: null, renderSide() {}, renderBoardPanel() {}, renderBurn() {},
    outlineNow: () => [[-5, -5], [15, -5], [15, 10], [-5, 10]], BOARD_MARGIN: 0.5, EDGE_WEB: 1.0,
    holesOwnedHere: () => false, boardHoles: [],
  })
  ui.analyze()
  const c = ui.ctx.conn
  assert.equal(c.netDone.GND, false)
  assert.equal(c.islands.GND.list.length, 2)
  assert.equal(c.islands.GND.started, true)
  assert.equal(c.islands.SIG.started, false)
  assert.deepEqual(J(c.islands.GND.list.map((i) => i.pads).sort()), [['A.1'], ['A.2']])
})

test('boardCheck: an art stroke at the edge passes, a pad-connected one fails', () => {
  const pads = [padAt('A.1', 'N', 5, 1)]
  const B = { pads, nets: { N: [0] }, pour_net: null, min_gap: 0.171, holes: [], comps: [] }
  const art = { pts: [[10, 9.8], [11, 9.8]], w: 0.4 }                 // 0.2 mm from the top edge, touches no pad
  const run = { pts: [[5, 1], [5, 9.8]], w: 0.4 }                     // from the pad up to the edge
  const mk = (strokes) => {
    const ui = loadUi(['analyze', 'boardCheck', ...geomFns], {
      B, strokes, conn: null, renderSide() {}, renderBoardPanel() {}, renderBurn() {},
      outlineNow: () => [[-5, -5], [15, -5], [15, 10], [-5, 10]], BOARD_MARGIN: 0.5, EDGE_WEB: 1.0,
      holesOwnedHere: () => false, boardHoles: [],
    })
    ui.analyze(); return ui.ctx.conn
  }
  assert.deepEqual(J(mk([art]).board.filter((b) => /trace/.test(b.msg))), [])
  assert.ok(mk([run]).board.some((b) => /trace runs off the edge/.test(b.msg)))
  assert.deepEqual(J(mk([art, run]).strokeConn), [false, true])
})

test('the live check is debounced: many changes, one run 400 ms after the last', () => {
  const timers = []; let runs = 0, id = 0
  const ui = loadUi(['scheduleVerify'], {
    liveCheck: true, verifyRes: { fresh: true }, verifyT: null,
    runVerify: () => { runs++ },
    setTimeout: (f, ms) => { timers.push({ f, ms, id: ++id }); return id },
    clearTimeout: (h) => { const i = timers.findIndex((t) => t.id === h); if (i >= 0) timers.splice(i, 1) },
  })
  ui.scheduleVerify(); ui.scheduleVerify(); ui.scheduleVerify()
  assert.equal(timers.length, 1)
  assert.equal(timers[0].ms, 400)
  assert.equal(ui.ctx.verifyRes.fresh, false)
  timers[0].f()
  assert.equal(runs, 1)
  ui.ctx.liveCheck = false; ui.scheduleVerify()
  assert.equal(timers.length, 1)                                      // off: nothing new scheduled (the fired one is still listed)
})
