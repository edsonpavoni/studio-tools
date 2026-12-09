// live-keys.js · the keyframe timelines (what the keyframes view edits, the shell's timeline holds, the sim is solved from, and live.js plays on the drums), their interpolation, and
// the map from payout degrees to the sim's absolute degrees. Kept in browser storage for now. Imports only the angle window (for a new timeline's lanes).
import { WIN } from './live-window.js';
const EASE = { linear: (x) => x, in: (x) => x * x, out: (x) => 1 - (1 - x) * (1 - x), inout: (x) => 0.5 - 0.5 * Math.cos(Math.PI * x) };
export function sample(keys, t) {
  if (!keys.length) return null;
  if (t <= keys[0].t) return keys[0].v; const L = keys[keys.length - 1]; if (t >= L.t) return L.v;
  let i = 1; while (keys[i].t < t) i++;
  const k0 = keys[i - 1], k1 = keys[i], x = (t - k0.t) / Math.max(1e-6, k1.t - k0.t);
  return k0.v + (k1.v - k0.v) * (EASE[k1.ease] || EASE.linear)(x);
}
// the keyframe timelines, shared by the keyframes view and the shell's timeline (which holds the keys and drives the sim from them). Kept in browser storage for now.
// map: payout degrees (the firmware's) → the sim's absolute degrees, sim = sign × payout + off. Default = v3's sliders (a = rest_A − A, b = B − rest_B, rest 44.3 / −44.3);
// DIR is confirmed (ss + Edson, Oct 28 23:16): core "+" is CW from the front for both motors, core A = +payout, core B = −payout, so in core degrees the sim map is sign −1, offset = the rest abs for both
// (core_X = rest_X − X_abs); B's payout is minus its core angle, which is why B reads +1 here. Re-measure the rest (44.3, −44.3) with the band on.
const KKEY = 'capitu.keys', kload = () => { try { return JSON.parse(localStorage.getItem(KKEY)) || {}; } catch { return {}; } };
export const KEYS = Object.assign({ list: {}, cur: '', ceiling: 60, scrub: false, ease: 'inout', sync: true, map: { a: { sign: -1, off: 44.3 }, b: { sign: 1, off: -44.3 } } }, kload(), { head: 0, sel: null, rec: false, rev: 0 });
export function keysSave() { KEYS.rev++; try { localStorage.setItem(KKEY, JSON.stringify({ list: KEYS.list, cur: KEYS.cur, ceiling: KEYS.ceiling, scrub: KEYS.scrub, ease: KEYS.ease, sync: KEYS.sync, map: KEYS.map })); } catch {} }
export function newTimeline() { let i = 1; while (KEYS.list['timeline ' + i]) i++; const n = 'timeline ' + i; KEYS.list[n] = { name: n, dur: 10, lo: Math.min(WIN.a[0], WIN.b[0]) - 10, hi: Math.max(WIN.a[1], WIN.b[1]) + 10, loop: false, keys: { a: [], b: [] } }; KEYS.cur = n; keysSave(); }
export function renameTimeline(old, nw) {   // keeps the order of the list (the row and the picker number the timelines by it)
  if (!nw || KEYS.list[nw] || !KEYS.list[old]) return false; const out = {};
  for (const [k, t] of Object.entries(KEYS.list)) { if (k === old) { t.name = nw; out[nw] = t; } else out[k] = t; }
  KEYS.list = out; if (KEYS.cur === old) KEYS.cur = nw; keysSave(); return true;
}
if (!KEYS.cur || !KEYS.list[KEYS.cur]) { const n = Object.keys(KEYS.list)[0]; if (n) KEYS.cur = n; else newTimeline(); }
