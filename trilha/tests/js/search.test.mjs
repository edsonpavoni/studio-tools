// search.test.mjs · the live view's pure helpers in ui.html (trilha-stage3, 2026-11-04), loaded as the page has them
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { loadUi } from './ui-harness.mjs'

const NAMES = ['envRot', 'envPose', 'envPlace', 'srScoreLine', 'srSpark', 'srLayout', 'srMoveRows']

test('the score line', () => {
  const ui = loadUi(NAMES)
  assert.equal(ui.srScoreLine({ jumpers: 0, routed: 31, pairs: 31, mm: 708.9, bridges: 8 }), '0 jumpers · 31/31 · 709 mm · 8 bridges')
  assert.equal(ui.srScoreLine({ jumpers: 1, routed: 30, pairs: 31, mm: 600, bridges: 1 }), '1 jumper · 30/31 · 600 mm · 1 bridge')
  assert.equal(ui.srScoreLine(null), '–')
})

test('the best-so-far sparkline is a step line down to 0 at the bottom', () => {
  const ui = loadUi(NAMES)
  const d = ui.srSpark([[0, 4, 900], [10, 2, 800], [20, 0, 700]], 200, 40, 40)
  assert.equal(d, 'M0.0,2.0H50.0V20.0H100.0V38.0H200.0')
  assert.equal(ui.srSpark([], 200, 40), '')
})

test('the layout drawing: outline, bodies under the best moves (moved ones in aurum), traces, jumpers', () => {
  const ui = loadUi(NAMES)
  const env = {
    outline: [[0, 0], [100, 0], [100, 20], [0, 20]],
    components: [
      { name: 'A', face: 'bare', design: [10, 10, 0], poly: [[[-2, -2], [2, -2], [2, 2], [-2, 2]]] },
      { name: 'B', face: 'copper', design: [50, 10, 0], poly: [[[-2, -2], [2, -2], [2, 2], [-2, 2]]] },
    ],
  }
  const best = { state: { moves: { A: [10, 0, 90] } }, traces: [[[0, 0], [10, 10]]], jumper_lines: [[[1, 1], [2, 2]]] }
  const L = ui.srLayout(env, env.outline, best, 204)
  assert.equal(L.w, 204)
  assert.equal(L.h, 44)                                     // 20 mm at 2 px/mm + 2 x 2 px of margin
  assert.equal((L.svg.match(/<path /g) || []).length, 3)   // the outline + two bodies
  assert.match(L.svg, /stroke="var\(--accent\)" stroke-width="1" stroke-dasharray="3 2"/)   // A moved, hangs (bare)
  assert.match(L.svg, /M46\.0,26\.0L46\.0,18\.0L38\.0,18\.0L38\.0,26\.0Z/)   // A moved to x 20, turned 90: x 18..22 -> px 38..46
  assert.match(L.svg, /<polyline points="2\.0,42\.0 22\.0,22\.0"/)
  assert.match(L.svg, /stroke="var\(--bad\)"/)
  assert.equal(ui.srLayout(null, null, null, 100).svg, '')
})

test('the last tries, newest first', () => {
  const ui = loadUi(NAMES)
  const rows = ui.srMoveRows([{ text: 'a', ok: true, why: 'better', w: 1 }, { text: 'b', ok: false, why: 'worse', w: 2 }], 5)
  assert.equal(rows.length, 2)
  assert.equal(rows[0].text, 'b')
  assert.equal(rows[0].why, 'dropped · worse · w2')
  assert.equal(rows[1].why, 'kept · better · w1')
})
