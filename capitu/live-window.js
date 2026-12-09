// live-window.js · the angle window every control in LIVE is held to, in the payout degrees the wall bridge speaks (live.js turns them into core degrees for GimLink).
// Two limits meet here: the page's own window (WIN, editable in live hardware › setup, remembered) and the core's envelope from GimLink's welcome (ENV, read-only). No imports.
// the angle window, in the payout degrees the bridge speaks. trilha's provisional box (GIMLINK.md v0.3, from ss and the sim) is core A [−70, +35], core B [−35, +70] with core B = −payout B,
// so both drums are [−70, +35] in payout; −70 is a real wall (strip stress near 200 MPa). A backstop for every control here until the core's own envelope is on the link; the numbers are Edson's to widen.
const WKEY = 'capitu.win', wload = () => { try { return JSON.parse(localStorage.getItem(WKEY)) || {}; } catch { return {}; } };
// Oct 30 19:13: Edson set the real limits, −90…+110 payout for both drums (the strips must not fall into the motor), stored on the board by ss. Until the range is edited by hand (auto) it follows the board's window from every welcome;
// a box saved before this (no v) is dropped: it was trilha's provisional −70…+35.
export const WIN = Object.assign({ a: [-90, 110], b: [-90, 110], auto: true }, (() => { const w = wload(); return w.v === 2 ? w : {}; })());
export const winSave = () => { try { localStorage.setItem(WKEY, JSON.stringify({ ...WIN, v: 2 })); } catch {} };
export const ENV = { a: null, b: null, speed: 60 };   // from GimLink's welcome, in payout degrees: the page never goes wider than its own window AND the core's
export const winOf = (k) => { const w = WIN[k], e = ENV[k]; return e ? [Math.max(w[0], e[0]), Math.min(w[1], e[1])] : w; };
export const clampDeg = (k, v) => { const w = winOf(k); return Math.min(w[1], Math.max(w[0], v)); };
