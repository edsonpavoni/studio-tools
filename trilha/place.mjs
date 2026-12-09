// place.mjs · the placer (2026-10-22). Moves and turns the parts so that a one-layer board needs as
// few jumpers as possible: the cost is ratsnest crossings (a net's pads joined by a minimum spanning
// tree; two trees of different nets crossing is a jumper waiting to happen), plus trace length, parts
// kept apart, inside the board, connectors on an edge, nothing but its owner over a keep-out. The
// plane net (GND left as copper) is left out of the count, as the converter's --moat leaves it standing.
// Simulated annealing, incremental: only the nets a move touches are recounted. Pads keep their
// nets; with --swaps the pins listed as interchangeable (the XIAO's D0..D10) may trade nets, and the
// trades are reported for the source, since a move cannot carry them.
//
//   node place.mjs <board.json> [--iters 150000] [--restarts 3] [--seed 1] [--swaps] > moves.json
//
// board.json is netmap.extract() output (design positions, no moves) plus: plane, edge[], fixed[],
// swaps[{part, pins[]}]. Output: {moves: {name: [dx, dy, rot]}, before, after, swaps[], secs}.

// trilha-fast (2026-11-04): the placer itself is placelib.mjs (also run by worker.mjs); this is its CLI.

import fs from 'node:fs'
import { runPlace } from './placelib.mjs'

const arg = (k, d) => { const i = process.argv.indexOf(k); return i < 0 ? d : process.argv[i + 1] }
const bd = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))
const out = runPlace(bd, { iters: arg('--iters', 150000), restarts: arg('--restarts', 3), seed: arg('--seed', 1), swaps: process.argv.includes('--swaps') })
process.stdout.write(JSON.stringify(out))
