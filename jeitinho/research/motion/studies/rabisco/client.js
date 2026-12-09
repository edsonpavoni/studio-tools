// client.js · STUDY MOCK. The real client.js (studio/rascunho/client.js) talks to server.py; this one answers everything here,
// in memory, with the same API, so the study's app.js runs on it (its few `study:` edits are motion, plus one ready event for the strip). No request leaves this folder: tiles and thumbnails are
// data: URLs, kept in sessionStorage so a reload brings the drawing back. window.rabiscoMock lets the strip play the session's side
// (seen, a reply). Latencies are the real ones, roughly: a send is delivered in ~700 ms over the studio Wi-Fi, seen a few seconds later.

const SESSIONS = ['book', 'today', 'oracle', 'sunrise'];
const LATENCY = { quick: 90, send: 700, seen: 2600 };
const stamp = () => { const d = new Date(), p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`; };   // local time, as server.py writes it
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const KEY = 'rabisco-study.';
const load = (k, d) => { try { const v = sessionStorage.getItem(KEY + k); return v === null ? d : JSON.parse(v); } catch { return d; } };
const save = (k, v) => { try { sessionStorage.setItem(KEY + k, JSON.stringify(v)); } catch { /* quota: the study keeps it in memory only */ } };
const toDataUrl = (blob) => new Promise((res, rej) => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.onerror = rej; fr.readAsDataURL(blob); });

// sheets: {id → {name, updated, tiles: {"tx,ty,layer": dataUrl}, thumb}} · the past ones are empty sheets with dates (ui.js draws its doodle)
const sheets = load('sheets', null) || (() => {
  const out = {}, d = new Date('2026-10-22T18:00:00');
  [0, 1, 1, 2, 3, 1, 4, 2, 6, 1, 5].forEach((g, i) => { d.setDate(d.getDate() - g); out[`2026-past-${String(i).padStart(2, '0')}`] = { updated: d.getTime() / 1000, tiles: {}, thumb: null }; });
  return out;
})();
const keep = () => save('sheets', sheets);
const sheetOf = (id) => (sheets[id] ||= { updated: Date.now() / 1000, tiles: {}, thumb: null });
const replies = load('replies', []);

// events: a queue the long-poll awaits (no spinning)
let seq = 0; const queue = []; let wake = null;
function emit(e) { queue.push({ seq: ++seq, time: stamp(), ...e }); if (wake) { const w = wake; wake = null; w(); } }

let sendN = 0;
export const api = {
  sessions: async () => { await wait(LATENCY.quick); return SESSIONS.map((name, i) => ({ name, pid: 1000 + i, status: 'idle', nameSource: 'user' })); },
  send: async (blob, session, { sheet } = {}) => {
    await wait(LATENCY.send);                                            // the Wi-Fi, the server writing the PNG, the socket line
    if (!SESSIONS.includes(session)) return { ok: true, delivered: false, detail: `no session named ${session}` };
    const id = `study-${++sendN}`;
    setTimeout(() => emit({ type: 'seen', id, session }), LATENCY.seen); // the session Reads the PNG
    return { ok: true, id, session, sheet, delivered: true };
  },
  sendStatus: async (id) => ({ id, delivered: true, seen: false }),
  sends: async () => [],
  replies: async (limit = 20) => replies.slice(0, limit),
  sheets: async () => {
    await wait(LATENCY.quick);
    // study: the gallery's thumbnail is handed over as a data: URL in the `underlay` field, which app.js uses as the src when `thumb` is false
    // (the real app appends ?t= to /sheets/<id>/thumb.png, which a data: URL cannot carry). A mock-only shortcut; app.js's gallery code is unchanged.
    return Object.entries(sheets).map(([id, s]) => ({ id, name: id, tiles: Object.keys(s.tiles).length, updated: s.updated, thumb: false, underlay: s.thumb }))
      .sort((a, b) => b.updated - a.updated);
  },
  sheet: async (id) => { await wait(LATENCY.quick); const s = sheetOf(id); return { id, name: id, tiles: Object.keys(s.tiles).map((k) => { const [tx, ty, layer] = k.split(','); return [+tx, +ty, layer]; }), updated: s.updated, underlay: null }; },
  tileUrl: (id, tx, ty, layer) => sheetOf(id).tiles[`${tx},${ty},${layer}`] || 'data:,',
  putTile: async (id, tx, ty, blob, layer) => { const s = sheetOf(id); s.tiles[`${tx},${ty},${layer}`] = await toDataUrl(blob); s.updated = Date.now() / 1000; keep(); return { ok: true }; },
  deleteTile: async (id, tx, ty, layer) => { delete sheetOf(id).tiles[`${tx},${ty},${layer}`]; keep(); return { ok: true }; },
  putThumb: async (id, blob) => { const s = sheetOf(id); s.thumb = await toDataUrl(blob); s.updated = Date.now() / 1000; keep(); return { ok: true }; },
  thumbUrl: (id) => sheetOf(id).thumb || '',
  renameSheet: async () => ({ ok: true }),
  deleteSheet: async (id) => { delete sheets[id]; keep(); return { ok: true }; },
};

export function subscribe(handler) {
  let stopped = false, read = queue.length;
  (async () => {
    while (!stopped) {
      if (read >= queue.length) await new Promise((r) => { wake = r; });
      while (read < queue.length && !stopped) { try { handler(queue[read++]); } catch (err) { console.error('event handler', err); } }
    }
  })();
  return () => { stopped = true; };
}

// the session's side, for the strip: a reply arriving (the inbox), or a picture placed is out of this study
window.rabiscoMock = {
  emit,
  reply(text, from = 'book') {
    const r = { id: `r-${Date.now()}`, time: stamp(), from, sheet: null, text, image: null };
    replies.unshift(r); save('replies', replies.slice(0, 5)); emit({ type: 'reply', ...r });
  },
  reset() { try { for (const k of Object.keys(sessionStorage)) if (k.startsWith(KEY)) sessionStorage.removeItem(k); } catch { /* */ } },
};
