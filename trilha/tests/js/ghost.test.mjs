// ghost.mjs as the server runs it: a CLI on a circuit.json, ghost.json written to --out
import test from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { TRILHA } from './ui-harness.mjs'

const HAVE = fs.existsSync(path.join(TRILHA, 'node_modules', '@tscircuit', 'krt-wasm'))
const SMD = path.join(TRILHA, 'research', 'smd-3d', 'smd-test', 'dist', 'index', 'circuit.json')
// a board with real nets: the sunrise rev 2, when this Mac has it (read only; output goes to a temp dir)
const REV2 = path.resolve(TRILHA, '..', '..', 'artworks', 'sunrise-sunset', 'pcb', 'rev2', 'dist', 'index', 'circuit.json')

function ghost(cj, ...args) {
  // its own prefix, and removed after: with `trilha-ghost-` (the server's) 329 folders piled up in the temp dir and made
  // test_server's "no scratch folder left behind" checks fail whenever the two suites ran together (2026-11-05)
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'trilha-jstest-ghost-'))
  const out = path.join(dir, 'ghost.json')
  try {
    execFileSync(process.execPath, [path.join(TRILHA, 'ghost.mjs'), cj, '--tries', '1', '--out', out, ...args], { stdio: 'ignore', timeout: 120000 })
    return JSON.parse(fs.readFileSync(out, 'utf8'))
  } finally { fs.rmSync(dir, { recursive: true, force: true }) }
}
function shape(g) {
  for (const k of ['made', 'source_mtime', 'width', 'clearance', 'pairs', 'routed', 'traces', 'jumpers']) assert.ok(k in g, k)
  assert.equal(g.routed + g.jumpers.length, g.pairs, 'every pair is routed or a jumper, once')
  assert.ok(g.traces.length >= g.routed)
  for (const t of g.traces) { assert.equal(typeof t.source_trace_id, 'string'); assert.ok(t.pts.length >= 2) }
  for (const j of g.jumpers) for (const k of ['source_trace_id', 'from', 'to', 'a', 'b', 'len']) assert.ok(k in j, k)
}

test('smd-test (no nets): an empty ghost, well formed', { skip: !HAVE && 'npm i --ignore-scripts first' }, () => {
  const g = ghost(SMD)
  shape(g)
  assert.equal(g.pairs, 0)
})

test('rev2 with GND as the plane: routed + jumpers === pairs, deterministic', { skip: (!HAVE && 'no node_modules') || (!fs.existsSync(REV2) && 'no rev2 board here') }, () => {
  const a = ghost(REV2, '--plane', 'GND', '--seed', '1'), b = ghost(REV2, '--plane', 'GND', '--seed', '1')
  shape(a)
  assert.ok(a.pairs > 10)
  assert.ok(a.routed > a.pairs / 2)
  assert.deepEqual(a.traces, b.traces)
  assert.deepEqual(a.jumpers, b.jumpers)
  assert.equal(a.plane, 'GND')
})

test('a keep-out is an obstacle no trace crosses', { skip: (!HAVE && 'no node_modules') || (!fs.existsSync(REV2) && 'no rev2 board here') }, () => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), 'trilha-ko-'))
  const ko = { x: 0, y: 0, w: 20, h: 8 }                       // a band across the middle of the board
  fs.writeFileSync(path.join(d, 'ko.json'), JSON.stringify([ko]))
  const g = ghost(REV2, '--plane', 'GND', '--keepouts', path.join(d, 'ko.json'))
  shape(g)
  const inside = (p) => Math.abs(p[0] - ko.x) < ko.w / 2 - 0.2 && Math.abs(p[1] - ko.y) < ko.h / 2 - 0.2
  // every 0.05 mm along every segment, not just the vertices
  for (const t of g.traces) for (let i = 0; i + 1 < t.pts.length; i++) {
    const [p, q] = [t.pts[i], t.pts[i + 1]], n = Math.max(1, Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 0.05))
    for (let k = 0; k <= n; k++) assert.ok(!inside([p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n]), 'a trace runs through the keep-out')
  }
  assert.ok(g.routed > 0)
})
