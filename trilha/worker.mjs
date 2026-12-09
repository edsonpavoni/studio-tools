// worker.mjs · a persistent node worker for server.py (trilha-fast, 2026-11-04). It loads @tscircuit/core and
// the krt wasm ONCE (≈0.4 s that every `node ghost.mjs` paid) and then serves jobs, one at a time:
//
//   stdin : one JSON per line  {"id": 7, "cmd": "ghost" | "place" | "ping", "opts": {...}}
//   stdout: one line per job    @@TRILHA {"id": 7, "ok": true, "result": {...}, "log": "..."}
//
// Only lines that start with "@@TRILHA " are the protocol; anything else on stdout (a library's console.log)
// is ignored by server.py. ghost opts = ghostlib.makeGhost's; place opts = {board (the board.json object),
// iters, restarts, seed, swaps}. server.py runs several of these at once (its NodePool) and kills and
// replaces one that times out.

import readline from 'node:readline'
import { makeGhost, loadCore, ghostLine } from './ghostlib.mjs'
import { runPlace } from './placelib.mjs'

const say = (o) => process.stdout.write('@@TRILHA ' + JSON.stringify(o) + '\n')
await loadCore()
say({ id: 0, ok: true, result: 'ready' })

const rl = readline.createInterface({ input: process.stdin })
let chain = Promise.resolve()
rl.on('line', (line) => {
  chain = chain.then(async () => {
    let job
    try { job = JSON.parse(line) } catch { return }
    let logs = ''
    const log = (s) => { logs += s }
    try {
      let result
      if (job.cmd === 'ghost') {
        const g = await makeGhost({ ...job.opts, log })
        result = { line: ghostLine(g), routed: g.routed, pairs: g.pairs, jumpers: g.jumpers.length, secs: g.secs, try_log: g.try_log, out: g._out,
                   failed: g.jumpers.map((j) => j.from + '>' + j.to) }
      } else if (job.cmd === 'place') {
        result = runPlace(job.opts.board, { ...job.opts, log })
      } else if (job.cmd === 'ping') result = 'pong'
      else throw new Error('unknown cmd ' + job.cmd)
      say({ id: job.id, ok: true, result, log: logs })
    } catch (e) {
      say({ id: job.id, ok: false, error: String(e && e.stack || e).slice(0, 2000), log: logs })
    }
  })
})
rl.on('close', () => chain.then(() => process.exit(0)))
