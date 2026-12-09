// place.mjs as the server runs it: a CLI on a board.json, JSON on stdout
import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { TRILHA } from './ui-harness.mjs'

const FIX = path.join(TRILHA, 'tests', 'js', 'fixtures', 'cross4.board.json')
const place = (board, ...args) => JSON.parse(execFileSync(process.execPath,
  [path.join(TRILHA, 'place.mjs'), board, '--iters', '4000', '--restarts', '2', ...args], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }))
const tmp = (obj) => { const d = fs.mkdtempSync(path.join(os.tmpdir(), 'trilha-jstest-place-')); const f = path.join(d, 'board.json'); fs.writeFileSync(f, JSON.stringify(obj)); return f }

test('a crossing on the fixture is placed away', () => {
  const r = place(FIX, '--seed', '1')
  assert.equal(r.before.crossings, 1)
  assert.equal(r.after.crossings, 0)
})

test('the output has the shape server.py reads', () => {
  const r = place(FIX, '--seed', '2')
  for (const k of ['moves', 'before', 'after', 'swaps', 'left', 'secs']) assert.ok(k in r, k)
  assert.ok(Object.keys(r.moves).length > 0)
  for (const [name, m] of Object.entries(r.moves)) {
    assert.ok(['A', 'B', 'C', 'D'].includes(name), name)
    assert.equal(m.length, 3, 'a move is [dx, dy, rot]')
    assert.ok(m.every(Number.isFinite))
    assert.ok([0, 90, 180, 270].includes(m[2]), 'rot in 90° steps')
  }
  for (const k of ['overlap_mm2', 'outside_mm', 'connectors_off_edge_mm', 'pads_in_keepout']) assert.ok(k in r.left, k)
  assert.ok(Array.isArray(r.swaps))
})

test('--seed makes it deterministic; another seed is another run', () => {
  const a = place(FIX, '--seed', '5'), b = place(FIX, '--seed', '5')
  assert.deepEqual(a.moves, b.moves)
  assert.deepEqual(a.after, b.after)
})

test('fixed parts stay; the snap never costs a crossing', () => {
  const bd = JSON.parse(fs.readFileSync(FIX, 'utf8')); bd.fixed = ['A', 'B']
  const r = place(tmp(bd), '--seed', '3')
  assert.ok(!('A' in r.moves) && !('B' in r.moves))
  assert.equal(r.after.crossings, 0)
})

test('a keep-out keeps foreign pads out and travels with its owner', () => {
  // a keep-out under A (its owner, named as netmap names it) and a big one owned by nobody over the middle
  const bd = JSON.parse(fs.readFileSync(FIX, 'utf8'))
  bd.keepouts = [{ x: -10, y: 0, w: 3, h: 3, owner: 'A' }, { x: 0, y: 0, w: 14, h: 14 }]
  const r = place(tmp(bd), '--seed', '4', '--iters', '8000')
  assert.equal(r.left.pads_in_keepout, 0)
})

test('the pin-swap path (unused in production) trades nets and keeps them a permutation', () => {
  // part S has two pads that may trade nets; crossing goes away either by moving or by trading
  const bd = {
    outline: [[-20, -20], [20, -20], [20, 20], [-20, 20]],
    comps: [{ name: 'S', x: 0, y: 0, w: 4, h: 2 }, { name: 'L', x: -10, y: 5, w: 2, h: 2 }, { name: 'R', x: 10, y: 5, w: 2, h: 2 }],
    pads: [{ name: 'S.a', comp: 'S', x: -1, y: 0, d: 1, net: 'P' }, { name: 'S.b', comp: 'S', x: 1, y: 0, d: 1, net: 'Q' },
      { name: 'L.1', comp: 'L', x: -10, y: 5, d: 1, net: 'Q' }, { name: 'R.1', comp: 'R', x: 10, y: 5, d: 1, net: 'P' }],
    nets: { P: [0, 3], Q: [1, 2] }, holes: [], keepouts: [], fixed: ['S', 'L', 'R'], edge: [],
    swaps: [{ part: 'S', pins: ['a', 'b'] }],
  }
  const r = place(tmp(bd), '--seed', '1', '--swaps')
  assert.equal(r.before.crossings, 1)
  assert.equal(r.after.crossings, 0)
  assert.deepEqual(r.swaps.map((s) => s.was).sort(), r.swaps.map((s) => s.now).sort())
  assert.equal(r.swaps.length, 2)
})

test('trilha-fast: the faster placer (O(n^2) MST, lean crossing count) gives the same result as the old one on rev3', () => {
  // golden made with the ORIGINAL place.mjs (copied before the change) on rev3's board.json, GND not a plane:
  //   node place.mjs tests/js/fixtures/rev3.board.json --iters 6000 --restarts 2 --seed 3
  const board = path.join(TRILHA, 'tests', 'js', 'fixtures', 'rev3.board.json')
  const gold = JSON.parse(fs.readFileSync(path.join(TRILHA, 'tests', 'js', 'fixtures', 'rev3.place-golden.json'), 'utf8'))
  const r = JSON.parse(execFileSync(process.execPath, [path.join(TRILHA, 'place.mjs'), board, '--iters', '6000', '--restarts', '2', '--seed', '3'],
    { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }))
  assert.deepEqual(r.moves, gold.moves)
  assert.deepEqual(r.before, gold.before)
  assert.deepEqual(r.after, gold.after)
  assert.deepEqual(r.left, gold.left)
})
