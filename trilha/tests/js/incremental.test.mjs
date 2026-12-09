// trilha-fast (2026-11-04): incremental.mjs, the evaluator an adaptive loop will call. On the sandbox gambiarra
// (read only), GND routed: a move or a pin swap is evaluated and undone, and the board is as it was.
import test from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { TRILHA } from './ui-harness.mjs'

const CJ = path.join(TRILHA, 'sandbox', 'ss-gambiarra', 'dist', 'index', 'circuit.json')
const HAVE = fs.existsSync(path.join(TRILHA, 'node_modules', '@tscircuit', 'krt-wasm')) && fs.existsSync(CJ)

test('evalMove / evalSwap answer and undo; commit keeps the move', { skip: !HAVE && 'no node_modules or no sandbox gambiarra', timeout: 120000 }, async () => {
  const { Incremental } = await import(path.join(TRILHA, 'incremental.mjs'))
  const ev = await Incremental.create({ cjPath: CJ })
  const full = ev.fullPass()
  assert.equal(full.routed + full.jumpers, full.pairs)
  assert.ok(full.pairs > 20 && full.routed > full.pairs / 2)
  const comps = ev.components()
  assert.ok(comps.length > 3)
  const r = ev.evalMove(comps[0], 0.8, -0.5)
  for (const k of ['touched', 'failed', 'routed', 'pairs', 'jumpers', 'ms']) assert.ok(k in r, k)
  assert.ok(r.touched >= 1)
  assert.deepEqual(ev.state(), { routed: full.routed, pairs: full.pairs, jumpers: full.jumpers })   // undone
  // a pin swap: two netted pads of one part on different nets
  const ports = ev.pairs.flatMap((p) => p.pointsToConnect)
  const netOf = (id) => ev.pairs.find((p) => p.pointsToConnect.some((q) => q.pcb_port_id === id)).net
  let done = false
  for (const c of comps) {
    const mine = [...new Set(ports.filter((q) => ev.comp[q.pcb_port_id] === c).map((q) => q.pcb_port_id))]
    const a = mine[0], b = mine.find((x) => netOf(x) !== netOf(a))
    if (!b) continue
    const s = ev.evalSwap(a, b)
    assert.ok(s.touched >= 2)
    assert.deepEqual(ev.state(), { routed: full.routed, pairs: full.pairs, jumpers: full.jumpers })
    done = true; break
  }
  assert.ok(done, 'found a pin swap to try')
  const c = ev.evalMove(comps[0], 0.8, -0.5, { commit: true })
  assert.deepEqual(ev.state(), { routed: c.routed, pairs: c.pairs, jumpers: c.jumpers })
})
