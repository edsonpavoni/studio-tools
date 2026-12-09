// ghost.mjs · the ghost, made here (2026-10-22). tscircuit's own routers are all-or-nothing and skip
// a board over 50 connections, so the sunrise board came with no ghost at all. This routes ONE pad pair
// at a time with KRT (KiCad Routing Tools compiled to wasm, local, no network), on one layer at the
// studio's floors, feeding every routed trace back as an obstacle. What will not route is the jumper
// map: the pairs that need the other side of the board. The ghost is a dashed guide of what connects
// to what; the Pencil still makes every trace (autoroute assist stays killed, Edson 2026-08-25).
//
//   node ghost.mjs <circuit.json> [--width 0.3] [--clearance 0.3] [--tries 3] [--grid 0.1]
//                  [--win 5,20 | --win none] [--win-min-pairs 60] [--patience 0 | --patience 1]
//
// Writes ghost.json beside the circuit.json: {traces:[{source_trace_id, pts}], jumpers:[...], ...}.
// netmap.py reads it when it is fresh (made from this circuit.json).
// trilha-fast (2026-11-04): the work is in ghostlib.mjs (also used by worker.mjs, the persistent worker);
// --win is the windowed routing (5 mm, then 20 mm, then always the full board), --patience the early stop.
// Old figure, measured with GND dropped and so not a baseline: "75 of 85 pairs on rev1, ~5 s a pass".

import { makeGhost, ghostLine } from './ghostlib.mjs'

const cjPath = process.argv[2]
if (!cjPath) { console.error('usage: node ghost.mjs <circuit.json> [--width 0.3] [--clearance 0.3] [--tries 3] [--win 5,20] [--patience 1]'); process.exit(2) }
const arg = (k, d) => { const i = process.argv.indexOf(k); return i < 0 ? d : process.argv[i + 1] }
const win = arg('--win', '5,20')
const g = await makeGhost({
  cjPath, width: arg('--width', 0.3), clearance: arg('--clearance', 0.3), grid: arg('--grid', 0.1),
  tries: arg('--tries', 3), seed: arg('--seed', 1), out: arg('--out', null), plane: arg('--plane', ''),
  sourceMtime: arg('--source-mtime', null), movesHash: arg('--moves-hash', null), keepoutsPath: arg('--keepouts', null),
  win: win === 'none' ? [] : win.split(',').filter(Boolean).map(Number), patience: arg('--patience', 0), winMinPairs: arg('--win-min-pairs', 60),
})
console.log(ghostLine(g))
for (const j of g.jumpers) console.log(`  jumper  ${j.from} -> ${j.to}  ${j.len} mm`)
