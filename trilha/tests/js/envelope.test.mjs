// the bodies in the placer (trilha-stage2, 2026-11-04; studio/trilha-envelope/place_hook.md): geom.mjs's hull
// helpers, and placelib's rule: once clean, a move that makes two bodies meet (closer than env.gap) is rejected;
// from an invalid start the clash cost pulls them apart. envelope.py (shapely) is the final gate, in Python.
import test from 'node:test'
import assert from 'node:assert/strict'
import { rotA, hullWorld, satDepth, polyOutside, outsideField, outsideBy, distToConvex, inPoly } from '../../geom.mjs'
import { runPlace } from '../../placelib.mjs'

const sq = (cx, cy, w, h) => [[cx - w / 2, cy - h / 2], [cx + w / 2, cy - h / 2], [cx + w / 2, cy + h / 2], [cx - w / 2, cy + h / 2]]

test('rotA is CCW and exact on quarter turns, any angle mod 360', () => {
  assert.deepEqual(rotA(1, 0, 90), [-0, 1].map((v, i) => i ? v : -0))
  assert.deepEqual(rotA(1, 2, 360 + 180), [-1, -2])
  assert.deepEqual(rotA(1, 2, -90), [2, -1])
  const [x, y] = rotA(1, 0, 30); assert.ok(Math.abs(x - Math.cos(Math.PI / 6)) < 1e-12 && Math.abs(y - 0.5) < 1e-12)
})

test('satDepth: penetration > 0, separation <= 0, touching = 0', () => {
  assert.equal(satDepth(sq(0, 0, 2, 2), sq(1, 0, 2, 2)), 1)
  assert.ok(Math.abs(satDepth(sq(0, 0, 2, 2), sq(2.4, 0, 2, 2)) + 0.4) < 1e-9)
  assert.equal(satDepth(sq(0, 0, 2, 2), sq(2, 0, 2, 2)), 0)
  // a turned body: the hull turns about its pivot, the body offset with it
  const H = hullWorld(sq(0, 8, 4, 2), 0, 0, 90)          // body 8 mm above the pivot, turned 90 -> 8 mm to the left
  assert.ok(Math.abs(Math.min(...H.map((q) => q[0])) + 9) < 1e-9)
})

test('outline: the field answers like polyOutside; a notch biting a body is caught', () => {
  const notch = [[-20, -20], [20, -20], [20, 20], [1, 20], [0, 5], [-1, 20], [-20, 20]]   // a V cut down to (0, 5)
  const F = outsideField(notch)
  const inside = sq(-10, 0, 4, 4), past = sq(19, 0, 4, 4), bitten = sq(0, 8, 6, 4)
  assert.equal(outsideBy(F, inside), 0); assert.equal(polyOutside(inside, notch), 0)
  assert.ok(outsideBy(F, past) > 0.5 && polyOutside(past, notch) > 0.5)
  assert.ok(outsideBy(F, bitten) > 0, 'the notch tip (0, 5) is not inside it, but its sides are')
  assert.ok(outsideBy(F, sq(0, 6, 1, 1)) > 0)
  assert.equal(distToConvex(0, 0, sq(0, 0, 2, 2)), 0); assert.ok(inPoly(0, 0, notch) && !inPoly(0, 10, notch))
})

// two parts on one net pull together; their bodies are bigger than their pads, P's sits 6 mm off its pad
function board(qx) {
  return {
    outline: [[-40, -40], [40, -40], [40, 40], [-40, 40]],
    comps: [{ name: 'P', x: 0, y: 0, w: 2, h: 2 }, { name: 'Q', x: qx, y: 0, w: 2, h: 2 }],
    pads: [{ name: 'P.1', comp: 'P', x: 0, y: 0, d: 1, net: 'X' }, { name: 'Q.1', comp: 'Q', x: qx, y: 0, d: 1, net: 'X' }],
    nets: { X: [0, 1] }, holes: [], keepouts: [], plane: null, edge: [], fixed: [], swaps: [],
  }
}
const ENV = (qx) => ({
  gap: 0.5, outline: [[-40, -40], [40, -40], [40, 40], [-40, 40]], keepouts: [],
  components: [
    { name: 'P', face: 'bare', z: [0, 5], design: [0, 0, 0], body: [6, 0], hull: [sq(6, 0, 10, 10)], outside_ok: 0 },
    { name: 'Q', face: 'bare', z: [0, 5], design: [qx, 0, 0], body: [0, 0], hull: [sq(0, 0, 8, 8)], outside_ok: 0 },
  ],
})
function clearance(bd, out) {     // the two bodies' SAT depth + gap after the placer's moves (<= 0 = the rule holds)
  const H = (e) => { const m = out.moves[e.name] || [0, 0, 0]; return hullWorld(e.hull[0], e.design[0] + m[0], e.design[1] + m[1], m[2]) }
  const [p, q] = bd.env.components
  return satDepth(H(p), H(q)) + bd.env.gap
}
const quiet = { log: () => {} }

test('a clean start stays clean: no move that makes two bodies meet is accepted', () => {
  const bd = { ...board(25), env: ENV(25) }
  assert.ok(clearance(bd, { moves: {} }) <= 0, 'the start is clean')
  const out = runPlace(bd, { iters: 6000, restarts: 1, seed: 3, ...quiet })
  assert.ok(clearance(bd, out) <= 1e-9, `bodies ${clearance(bd, out)} mm into the gap`)
  assert.ok(out.left.moves_rejected > 0, 'the net pulled them together and the rule said no')
  assert.equal(out.left.body_overlaps, 0); assert.equal(out.left.body_gap_violations, 0)
  // the pad-only placer on the same seed puts the bodies on each other (that is what the hook fixes)
  const pads = runPlace(board(25), { iters: 6000, restarts: 1, seed: 3, ...quiet })
  assert.ok(clearance(bd, pads) > 0, 'the pad-only placer held the bodies apart by luck')
})

test('an invalid start is pulled apart', () => {
  const bd = { ...board(8), env: ENV(8) }
  assert.ok(clearance(bd, { moves: {} }) > 0, 'the start overlaps')
  const out = runPlace(bd, { iters: 6000, restarts: 1, seed: 1, ...quiet })
  assert.ok(clearance(bd, out) <= 1e-9, `bodies ${clearance(bd, out)} mm into the gap`)
})

test('a swap trades body centres, not pivots', () => {
  // three parts, P's body 6 mm off its pivot: after any accepted swap no body leaves the board
  const bd = { ...board(25), env: ENV(25) }
  bd.outline = bd.env.outline = [[-14, -14], [34, -14], [34, 14], [-14, 14]]
  const out = runPlace(bd, { iters: 6000, restarts: 1, seed: 7, ...quiet })
  assert.equal(out.left.body_outside, 0)
  assert.ok(clearance(bd, out) <= 1e-9)
})

test('the page guesses a drag with the same hulls (ui.html envLiveProblems)', async () => {
  const { loadUi } = await import('./ui-harness.mjs')
  const env = ENV(25)
  const ui = loadUi(['envRot', 'envPose', 'envPlace', 'envSat', 'envFace', 'envLiveProblems'], { ENV: env, moves: {}, faces: {} })
  assert.equal(ui.envLiveProblems('P').length, 0)      // (arrays from the vm realm: compare lengths)
  ui.ctx.moves.P = [8, 0, 0]                    // P's body (x 1..11 -> 9..19) onto Q's (21..29): 2 mm apart, clear
  assert.equal(ui.envLiveProblems('P').length, 0)
  ui.ctx.moves.P = [9.7, 0, 0]                  // 0.3 mm apart: a gap problem
  assert.equal(ui.envLiveProblems('P')[0].kind, 'gap')
  ui.ctx.moves.P = [12, 0, 0]                   // on it
  assert.equal(ui.envLiveProblems('P')[0].kind, 'overlap')
  ui.ctx.faces.P = 'copper'                     // flipped to the other face: no clash
  assert.equal(ui.envLiveProblems('P').length, 0)
})
