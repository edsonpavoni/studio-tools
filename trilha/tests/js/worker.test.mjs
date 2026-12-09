// trilha-fast (2026-11-04): worker.mjs, the persistent node worker server.py pools. The placer must give the
// golden result again and again in ONE process (placelib.mjs builds its model per call, no state left over).
import test from 'node:test'
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'
import readline from 'node:readline'
import { TRILHA } from './ui-harness.mjs'

const HAVE = fs.existsSync(path.join(TRILHA, 'node_modules', '@tscircuit', 'krt-wasm'))

test('the worker answers only on @@TRILHA lines, and the placer is the golden one twice in one process', { skip: !HAVE && 'no node_modules', timeout: 120000 }, async () => {
  const board = JSON.parse(fs.readFileSync(path.join(TRILHA, 'tests', 'js', 'fixtures', 'rev3.board.json'), 'utf8'))
  const gold = JSON.parse(fs.readFileSync(path.join(TRILHA, 'tests', 'js', 'fixtures', 'rev3.place-golden.json'), 'utf8'))
  const w = spawn(process.execPath, [path.join(TRILHA, 'worker.mjs')], { stdio: ['pipe', 'pipe', 'ignore'] })
  const msgs = []
  let wake = null
  readline.createInterface({ input: w.stdout }).on('line', (l) => { if (l.startsWith('@@TRILHA ')) { msgs.push(JSON.parse(l.slice(9))); wake?.() } })
  const next = () => new Promise((res) => { if (msgs.length) return res(msgs.shift()); wake = () => { wake = null; res(msgs.shift()) } })
  assert.equal((await next()).result, 'ready')
  for (const id of [1, 2]) {
    w.stdin.write(JSON.stringify({ id, cmd: 'place', opts: { board, iters: 6000, restarts: 2, seed: 3 } }) + '\n')
    const m = await next()
    assert.equal(m.id, id); assert.ok(m.ok, m.error)
    assert.deepEqual(m.result.moves, gold.moves)
    assert.deepEqual(m.result.after, gold.after)
  }
  w.stdin.write(JSON.stringify({ id: 3, cmd: 'nope' }) + '\n')
  const bad = await next()
  assert.equal(bad.ok, false)
  w.stdin.end()
})
