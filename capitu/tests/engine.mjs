#!/usr/bin/env node
// tests/engine.mjs · the engine path without a browser: loads arch.js + the adapter the way the worker does (one global scope),
// solves the whole of contact-orbit2 in order, and checks the numbers against the batch report of 2026-10-27 00:55
// (band-bench/viz/renders/contact-orbit2/contact-orbit2_report.txt): stress 274 MPa at night on strip 5, night hidden, drums 76 mm
// inside, overlap 0.8 mm, every pose solved. Run: node studio/capitu/tests/engine.mjs [sim id]
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.resolve(HERE, '..', '..', '..');
const id = process.argv[2] || 'contact-orbit2';
const reg = JSON.parse(fs.readFileSync(path.join(HERE, '..', 'sims.json'), 'utf8'));
const row = reg.sims.find((s) => s.id === id); if (!row) { console.error('unknown sim', id); process.exit(2); }
const sim = JSON.parse(fs.readFileSync(path.join(ROOT, row.path, 'sim.json'), 'utf8'));
const C = JSON.parse(fs.readFileSync(path.join(ROOT, sim.inputs.find((i) => i.id === 'choreography').path), 'utf8'));
const mats = JSON.parse(fs.readFileSync(path.join(HERE, '..', 'materials.json'), 'utf8'));

const sandbox = { console, Math, Float32Array, Map, Array, Object, Number, Infinity, NaN, performance: { now: () => Date.now() } };
sandbox.self = sandbox; sandbox.globalThis = sandbox;
const ctx = vm.createContext(sandbox);
vm.runInContext(fs.readFileSync(path.join(ROOT, sim.engine.module), 'utf8'), ctx, { filename: 'arch.js' });
vm.runInContext(fs.readFileSync(path.join(HERE, '..', sim.engine.adapter), 'utf8'), ctx, { filename: 'ribbon-arch.js' });
const E = sandbox.RibbonArch;
if (!E || !E.prep) { console.error('FAIL the adapter did not define self.RibbonArch'); process.exit(1); }

const P = Object.fromEntries(sim.params.map((p) => [p.id, p.value])); P.material = sim.material.family; P._mat = mats[P.material];
const t0 = Date.now();
const info = E.prep(P, C);
const frames = [];
for (let f = 0; f < info.n; f++) frames.push(E.solve(f));
const ms = Date.now() - t0;
const phaseAt = (t) => (C.phases.find((m) => m.t0 <= t && t <= m.t1) || {}).phase;
const night = frames.filter((F, i) => phaseAt(C.rows[i][0]) === 'night'), day = frames.filter((F, i) => phaseAt(C.rows[i][0]) === 'day');
const max = (a, k) => a.reduce((m, F) => Math.max(m, F[k] || 0), -Infinity);
const lim = Object.fromEntries(sim.limits.map((l) => [l.id, l.value]));
const peak = frames.reduce((b, F, i) => (F.smax > b.v ? { v: F.smax, i, strip: F.sPer.indexOf(Math.max(...F.sPer)) + 1 } : b), { v: -1 });
const drums = Math.hypot(P.gap / 2, P.disc[1]) + P.dia / 2 - P.disc[0] / 2;

const checks = [
  ['every pose solved', frames.every((F) => F.ok), `${frames.filter((F) => F.ok).length} of ${info.n}`],
  ['frames = choreography rows', info.n === C.rows.length, `${info.n}`],
  ['night hidden (≥ 10 mm inside)', max(night, 'shown') * 1000 <= -lim.night, `${(-max(night, 'shown') * 1000).toFixed(0)} mm inside`],
  ['drums inside the disc (report: 76 mm)', Math.abs(-drums - 76) < 2, `${(-drums).toFixed(0)} mm`],
  ['deepest overlap ≤ 3 mm (report: 0.8)', max(frames, 'deep') * 1000 <= 3 && Math.abs(max(frames, 'deep') * 1000 - 0.8) < 0.3, `${(max(frames, 'deep') * 1000).toFixed(1)} mm`],
  ['peak stress ≈ 274 MPa on strip 5 at night (report)', Math.abs(peak.v / 1e6 - 274) < 3 && peak.strip === 5 && phaseAt(C.rows[peak.i][0]) === 'night', `${(peak.v / 1e6).toFixed(0)} MPa, strip ${peak.strip}, ${phaseAt(C.rows[peak.i][0])}`],
  ['lowest day crown ≈ 10 mm (report: 10, the ≥ 140 check waived)', Math.abs(day.reduce((m, F) => Math.min(m, F.crown), Infinity) * 1000 - 10) < 4, `${(day.reduce((m, F) => Math.min(m, F.crown), Infinity) * 1000).toFixed(0)} mm (highest ${(max(day, 'crown') * 1000).toFixed(0)})`],
  ['torque under 0.5 N·m (report: 171 mN·m peak)', max(frames.map((F) => ({ t: Math.max(Math.abs(F.tA), Math.abs(F.tB)) })), 't') <= lim.torque, `${(max(frames.map((F) => ({ t: Math.max(Math.abs(F.tA), Math.abs(F.tB)) })), 't') * 1000).toFixed(0)} mN·m`],
  ['points per frame = strips × 200 × 2', frames[0].pts.length === info.strips * E.NP * 2, `${frames[0].pts.length}`],
  ['a repeated pose comes from the cache (same object)', E.solve(0) === E.solve(0), ''],
  ['the whole orbit under 60 s cold in node', ms < 60000, `${(ms / 1000).toFixed(1)} s`],
];
let fail = 0;
for (const [what, ok, v] of checks) { console.log(`${ok ? '✓' : '✗'} ${what}${v ? ' · ' + v : ''}`); if (!ok) fail++; }
console.log(fail ? `\n${fail} failed` : '\nall passed');
process.exit(fail ? 1 : 0);
