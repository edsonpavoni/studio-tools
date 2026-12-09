// trilha-fast: time the incremental evaluator (incremental.mjs) on a circuit.json as drawn.
//   node bench/incbench.mjs <circuit.json> [keepouts.json] [n=60] [win=5]
import fs from 'node:fs'
import { Incremental } from '../incremental.mjs'
import { rng } from '../geom.mjs'
const [cjPath, ko, nArg, winArg] = process.argv.slice(2)
const ev = await Incremental.create({ cjPath, keepouts: ko ? JSON.parse(fs.readFileSync(ko, 'utf8')) : [], win: (winArg || '5').split(',').map(Number) })
const full = ev.fullPass()
console.log('full windowed pass', JSON.stringify(full))
const R = rng(7), N = +(nArg || 60), comps = ev.components()
const stat = (name, rs) => { const ms = rs.map((r) => r.ms).sort((a, b) => a - b), m = (f) => (rs.reduce((a, r) => a + f(r), 0) / rs.length).toFixed(1)
  console.log(`${name}: n=${rs.length} touched mean ${m((r) => r.touched)}, failed mean ${m((r) => r.failed)}; ms mean ${m((r) => r.ms)} median ${ms[rs.length >> 1]} p90 ${ms[Math.floor(rs.length * 0.9)]}`) }
for (const step of [0.8, 5]) { const rs = []
  for (let e = 0; e < N; e++) { const c = comps[Math.floor(R() * comps.length)]; rs.push(ev.evalMove(c, (R() - 0.5) * 2 * step, (R() - 0.5) * 2 * step)) }
  stat(`move ±${step} mm`, rs) }
{ const rs = []; let k = 0
  const ports = ev.pairs.flatMap((p) => p.pointsToConnect)
  while (rs.length < N && k++ < 5000) { const c = comps[Math.floor(R() * comps.length)]
    const mine = [...new Set(ports.filter((q) => ev.comp[q.pcb_port_id] === c).map((q) => q.pcb_port_id))]
    if (mine.length < 2) continue
    const a = mine[Math.floor(R() * mine.length)], b = mine[Math.floor(R() * mine.length)]
    const na = ev.pairs.find((p) => p.pointsToConnect.some((q) => q.pcb_port_id === a)).net, nb = ev.pairs.find((p) => p.pointsToConnect.some((q) => q.pcb_port_id === b)).net
    if (a === b || na === nb) continue
    rs.push(ev.evalSwap(a, b)) }
  stat('pin swap', rs) }
const after = ev.state()
console.log('state after all (undone) evaluations equals the full pass:', after.routed === full.routed && after.jumpers === full.jumpers)
