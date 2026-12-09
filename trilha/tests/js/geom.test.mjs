// the shared geometry of place.mjs and ghost.mjs (geom.mjs)
import test from 'node:test'
import assert from 'node:assert/strict'
import { rot, keepoutBox, mstPairs, segCross, rotBox, overlap, rng } from '../../geom.mjs'

test('rot turns counter-clockwise in 90° steps, like netmap._rot', () => {
  assert.deepEqual(rot(1, 0, 0), [1, 0])
  assert.deepEqual(rot(1, 0, 90), [-0, 1])
  assert.deepEqual(rot(1, 2, 180), [-1, -2])
  assert.deepEqual(rot(1, 0, 270), [0, -1])
  for (const r of [90, 180, 270]) {          // four quarter turns are home
    let p = [3, -7]; for (let k = 0; k < 4; k++) p = rot(p[0], p[1], r)
    assert.deepEqual(p.map((v) => v + 0), [3, -7])
  }
})

test('keepoutBox: rect, circle and polygon', () => {
  assert.deepEqual(keepoutBox({ x: 1, y: 2, w: 4, h: 6 }), [-1, -1, 3, 5])
  assert.deepEqual(keepoutBox({ x: 0, y: 0, r: 2 }), [-2, -2, 2, 2])
  assert.deepEqual(keepoutBox({ poly: [[0, 0], [5, 1], [2, 4]] }), [0, 0, 5, 4])
})

test('rotBox turns a box about its coordinates origin', () => {
  assert.deepEqual(rotBox([1, 2, 3, 4], 0), [1, 2, 3, 4])
  assert.deepEqual(rotBox([1, 2, 3, 4], 90), [-4, 1, -2, 3])
  assert.deepEqual(rotBox([1, 2, 3, 4], 180), [-3, -4, -1, -2])
})

test('mstPairs: n-1 edges, the short ones, deterministic', () => {
  assert.deepEqual(mstPairs([]), [])
  assert.deepEqual(mstPairs([{ x: 0, y: 0 }]), [])
  const P = [[0, 0], [10, 0], [1, 0], [11, 0]]
  const e = mstPairs(P)
  assert.equal(e.length, 3)
  const len = e.reduce((s, [a, b]) => s + Math.hypot(P[a][0] - P[b][0], P[a][1] - P[b][1]), 0)
  assert.equal(len, 11)                      // 1 + 9 + 1: the chain, never the 10 or 11 jumps
  assert.deepEqual(e, [[0, 2], [2, 1], [1, 3]])
  assert.deepEqual(mstPairs(P.map(([x, y]) => ({ x, y }))), e)   // objects and arrays alike
  // every point reached exactly once
  const seen = new Set([0]); for (const [a, b] of e) { assert.ok(seen.has(a)); assert.ok(!seen.has(b)); seen.add(b) }
})

test('segCross: proper crossings only', () => {
  assert.equal(segCross([-1, 0], [1, 0], [0, -1], [0, 1]), true)
  assert.equal(segCross([-1, 0], [1, 0], [2, -1], [2, 1]), false)    // apart
  assert.equal(segCross([0, 0], [1, 0], [0, 0], [0, 1]), false)      // a shared end is not a crossing
  assert.equal(segCross([0, 0], [2, 0], [1, 0], [1, 1]), true)       // an end ON the other segment does count (a T)
  assert.equal(segCross([0, 0], [2, 0], [1, 0], [3, 0]), false)      // collinear overlap: not counted
  assert.equal(segCross([0, 0], [2, 2], [0, 2], [2, 0]), true)
})

test('overlap counts the gap', () => {
  assert.equal(overlap([0, 0, 1, 1], [2, 0, 3, 1], 0), 0)
  assert.equal(overlap([0, 0, 1, 1], [2, 0, 3, 1], 1.5), 0.5 * 2.5)
  assert.equal(overlap([0, 0, 2, 2], [1, 1, 3, 3], 0), 1)
})

test('rng: same seed, same stream; in [0, 1)', () => {
  const a = rng(7), b = rng(7), c = rng(8)
  const A = Array.from({ length: 50 }, a), Bs = Array.from({ length: 50 }, b)
  assert.deepEqual(A, Bs)
  assert.notDeepEqual(A, Array.from({ length: 50 }, c))
  assert.ok(A.every((v) => v >= 0 && v < 1))
})

// trilha-fast (2026-11-04): mstPairs went from O(n^3) to O(n^2). The old one, kept here as the reference:
// the new one must give the very same pairs in the very same order, ties included (grid points tie a lot).
function mstPairsCubic(P) {
  const X = (p) => (Array.isArray(p) ? p[0] : p.x), Y = (p) => (Array.isArray(p) ? p[1] : p.y)
  const out = []
  if (P.length < 2) return out
  const inT = [0], rest = P.map((_, i) => i).slice(1)
  while (rest.length) {
    let best = null
    for (const a of inT) for (const b of rest) {
      const d = Math.hypot(X(P[a]) - X(P[b]), Y(P[a]) - Y(P[b]))
      if (!best || d < best.d) best = { a, b, d }
    }
    out.push([best.a, best.b]); inT.push(best.b); rest.splice(rest.indexOf(best.b), 1)
  }
  return out
}

test('mstPairs (O(n^2)) gives the same pairs, same order, as the old O(n^3) one, ties included', () => {
  const R = rng(42)
  for (let t = 0; t < 2000; t++) {
    const n = 2 + Math.floor(R() * 60), grid = t % 2 === 0
    const P = Array.from({ length: n }, () => grid ? { x: Math.round(R() * 20) / 2, y: Math.round(R() * 20) / 2 } : [R() * 50 - 25, R() * 50 - 25])
    assert.deepEqual(mstPairs(P), mstPairsCubic(P), `case ${t}`)
  }
})

import { turnWH } from '../../geom.mjs'

test('rot takes any angle (free rotation): quarter turns stay exact, 45 is the real diagonal', () => {
  const [x, y] = rot(1, 0, 45)
  assert.ok(Math.abs(x - Math.SQRT1_2) < 1e-12 && Math.abs(y - Math.SQRT1_2) < 1e-12)
  assert.deepEqual(rot(1, 0, 450), [-0, 1])             // 450 = 90, exact
  assert.deepEqual(rot(1, 2, -90), [2, -1])
  const [a, b] = rot(2, 0, 37)
  assert.ok(Math.abs(a - 2 * Math.cos(37 * Math.PI / 180)) < 1e-12 && Math.abs(b - 2 * Math.sin(37 * Math.PI / 180)) < 1e-12)
})

test('turnWH: quarter swap exact, tilted box otherwise', () => {
  assert.deepEqual(turnWH(2, 1, 0), [2, 1])
  assert.deepEqual(turnWH(2, 1, 90), [1, 2])
  assert.deepEqual(turnWH(2, 1, 180), [2, 1])
  const [w, h] = turnWH(2, 1, 37)
  const c = Math.cos(37 * Math.PI / 180), s = Math.sin(37 * Math.PI / 180)
  assert.ok(Math.abs(w - (2 * c + s)) < 1e-12 && Math.abs(h - (2 * s + c)) < 1e-12)
  assert.ok(w >= 2 && h >= 1)
})
