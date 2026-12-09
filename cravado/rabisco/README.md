> **cravado-fast copy (2026-11-04).** This folder is the fork's own rabisco on **:8490** (`./serve.sh`). A send goes to the fork's cravado (`127.0.0.1:8489/api/chat`), never into a Claude session; see `../FORK.md`. The text below is the original's (`studio/rascunho`, :8880).

# rabisco ✏️

*Named rabisco on 2026-10-22 (was rascunho). Only the name changed: the folder `studio/rascunho/`, the address :8880, the `/rascunho` command and the file names stay as they were.*

**Use when:** you want to draw on the iPad with the Pencil, with the feel of graphite on paper, and hand the drawing to a Claude Code session on the Mac by the session's name. Or the other way round: a session puts a picture under a sheet and you draw over it.

One web page, served from the Mac over the studio Wi-Fi. No app store, no account, no cloud: the drawings are PNG files in this folder, and the "send" goes through the inbox socket every running Claude Code session already has.

**Status 2026-10-20, 18:30: v1 complete.** Server, graphite engine and interface merged into one app, reviewed and fixed (autosave races, smudge lift, three-finger pinch, load-while-drawing), pictures to draw over added. Start here; `HANDOFF.md` is the record of the three pieces before the merge; `PLAN.md` the research-to-build history; `research/` the eight reports behind it; `design/UI-SPEC.md` the interface spec; `graphite/README.md` the engine.

## Run

```bash
cd "/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/rascunho"
./serve.sh        # renders the docs, starts server.py on 8880 (once; rerunning is harmless)
```

Mac: http://localhost:8880 · iPad: **https://edsons-macbook-pro.local:8880** (http and https on the same port since 2026-10-27; https for the mic in a home-screen app) (fallback: the Mac's LAN IP, printed on start).

**Home-screen icon.** On the iPad open that address in Safari, tap Share › *Add to Home Screen* › Add. The icon opens Rabisco full screen with no browser bars (the page ships a manifest and `icon-180.png`). For 120 Hz drawing turn off Settings › Safari › Advanced › Feature Flags › *Prefer Page Rendering Updates Near 60fps*. The icon works whenever the Mac is awake on the same network: the server is always on, see *Always on*.

## Drawing

Pencil draws with the active tool (pressure = darkness and a little width, tilt = the side of the lead). One finger smudges (after 5 px of travel, so two-finger gestures start clean). Two fingers pan and pinch-zoom (a third finger joining or leaving re-anchors, no jump). No tap gestures: undo and redo are the ↶ ↷ buttons only (two-finger undo and three-finger redo removed 2026-10-22, too easy to hit by accident). **Hide the menu:** swipe a finger down on the row (anywhere but the tool words, where sliding sets the size); only *send to <agent> ↗* stays, and a small circle on the left where undo was: tap it or swipe it up to bring the menu back. A finger that starts on the row never smudges. The Pencil wins over a finger already resting on the glass.

The row along the bottom: ↶ undo, ↷ redo, the paper grid (off · dots · lines), the view button (tap: centre and fit the drawing; tap again: 100%), then tool words **2H · HB · 4B · eraser** (tap selects, slide up or down sets the size S M L XL, double-tap resets), colour dots (tap; the dotted ring opens the full palette; each colour is its own layer, graphite multiplies over the others), `+` new sheet, `::` all sheets, and the sentence **send to *name* ↗**: tap the name to pick a session, the arrow to send. The hamsa shows for 2 s when the session has it, a caption says when the session *saw* it, and a reply from the session appears as a quiet card top-right (tap to dismiss).

Desktop: mouse draws, shift+mouse is a finger, arrows pan, +/- zoom, z/y undo/redo. `?debug=1` shows ms per pointer event.

**Drawing over a picture.** Any session (or you, in Terminal) can put a PNG/JPEG under a sheet:

```bash
python3 tools/place.py picture.png --note "the chapel, north wall"          # a new sheet; the iPad opens it
python3 tools/place.py picture.png --sheet 2026-10-20_17-50-10              # under an existing sheet
```

The picture sits at the sheet's origin, fitted to the same size on every device, and the graphite multiplies over it like pencil on a print. Sending the sheet back sends the picture with your lines on it. If a hand is on the glass when a picture arrives, the iPad does not switch sheets: a caption says it is waiting in `::`. In a session: `/rascunho place <image> [note]`.

## Sending, seen, replies

**A send is the current view.** What is on screen goes, at the screen's resolution, however far you zoomed in or out: zoom to the part you mean and send. (The grid aid stays out.)

Sessions appear by the name you gave them (`/rename name` or `claude --name name`). A send saves `inbox/<name>/rascunho-<stamp>.png` and posts one line into the session's socket: the session reads the PNG without a prompt and answers in its own conversation; it can also reply to the iPad (`tools/reply.py`, or `/rascunho reply <text>`), with a picture if it wants. The server watches the session's transcript and marks the send **seen** when the Read happens.

**Prerequisite, verified 2026-10-20.** Sessions in bypass-permissions mode need `"crossSessionInbound": "accept"` in `~/.claude/settings.json` (set that day, backup `settings.json.bak-2026-10-20-sketch`); without it the message waits behind a 5-minute approval dialog. In default permission mode the Read of a file outside the session's folder asks once.

The `/rascunho` command (`0000 AI/.claude/commands/rascunho.md`) gives every session `latest`, `list`, `reply <text>` and `place <image> [note]`. `tools/test_send.py <session-name> [text]` posts one test line to check a session before drawing.

## Night, notes, and rabisco inside cravado (2026-10-26/27)

- **Night** (the yin yang after fit): cravado's black and inks. The canvas is painted in the complement and shown inverted, so the sheet on disk is one sheet whichever face drew it; each colour has a night twin (graphite → white, azure → blue, teal → green, red → red, the rest their lightness turned over). Pencils are cravado's chalk widths at night (2H ×1.6, HB ×1.8, 4B ×2). A send at night is what he sees. `?night=1` asks for it without changing his own choice.
- **Notes** (the comments glyph, top right): tap it and tap the paper, or drag it there; a card with a mic (dictation) and done. A note is kept with its sheet in `sheets/<id>/meta.json` and leaves only with a send: the picture carries the numbered rings, the message gets `Notes (the numbers on the drawing):` with each one, `(sent before)` on old ones. No hue: the paper's ink.
- **Inside cravado** (`?night=1&send=top`): send moves to the top edge, between cravado's capture (left) and notes (right); the session list opens downward, takes a touch only while open. `postMessage` both ways: rabisco → page `{rabisco:'night', on}`, `{rabisco:'mode', mode}`; page → rabisco `{rabisco:'underlay', png}`: a capture opens a new sheet (the one in hand is saved, an empty one is reused) and lies under the pencil.
- **Glyphs** come from jeitinho's case (`studio/jeitinho/glyphs.html`): stroke 1.5 at 20 px. The eraser is cravado's rubber.
- The gallery shows each sheet in its day face (true colours); the reply card sits below the notes glyph and leaves the gallery and the session list alone.

## Server

`server.py` is the Mac side: one Python 3 stdlib file, no dependencies. `./serve.sh` renders the docs then starts it; or `python3 server.py [--port 8880]`. It binds `0.0.0.0`, prints the LAN URLs and logs one line per request to stderr (`serve.sh` sends that to `server.log`).

| Route | What |
|---|---|
| `GET /` and any file | Static files from this folder. JS/CSS/HTML are sent `Cache-Control: no-cache` so a reload on the iPad always gets the current code. |
| `GET /sessions` | Running Claude Code sessions with a user-given name: `[{name, pid, sessionId, cwd, status, nameSource}]`, sorted by name. `?all=1` adds the auto-named ones. Read from `~/.claude/sessions/*.json`, kept only if the pid is alive and the socket exists. |
| `POST /send` | Body = PNG bytes. Headers `X-Session: <name>` (required), `X-Note`, `X-Sheet` (optional). Saves `inbox/<name>/rascunho-YYYY-MM-DD_HH-MM-SS.png`, logs it in `inbox/log.jsonl`, writes one JSON line into the session's socket (`/tmp/cc-socks/<pid>.sock`). Reply `{ok, id, path, session, delivered, detail}`. No such session: saved, `delivered: false`. Two sessions with the same name: `409`, `detail: "ambiguous"` plus the list. After a delivery the server watches that session's transcript for up to 15 min; when the session `Read`s the PNG the send is marked **seen** and a `seen` event goes out. |
| `GET /send-status?id=` · `GET /sends?limit=` | One send (`{id, time, session, path, sheet, note, delivered, seen}`) · the recent ones, newest first. |
| `POST /reply` | JSON `{"from", "sheet", "text", "image"}` from a session (`tools/reply.py` wraps it). `image` is an absolute path to a PNG/JPEG under your home folder or `/tmp`; it is copied under `replies/` and served at `/replies/<id>.png`. Stored as `replies/<id>.json`, pushed as a `reply` event. |
| `GET /replies?limit=` | Recent replies, newest first: `[{id, time, from, sheet, text, image}]`. |
| `POST /underlay[?sheet=]` | Body = PNG or JPEG bytes, headers `X-From`, `X-Note`. A picture to draw over: `sheets/<sheet>/underlay.png|jpg` (one per sheet; a new sheet named after the note unless `sheet=` is given), pushed as an `underlay {sheet, from, note, url}` event so the iPad opens it. `tools/place.py` wraps it. |
| `GET /events?since=<seq>&timeout=<s>` | Long-poll (≤ 25 s). `{seq, events: [{seq, time, type, …}]}` with every event after `since`: `sent`, `seen`, `reply`, `underlay`. The server keeps the last 200; `since=0&timeout=0` returns the current `seq`; a `since` from before a server restart returns at once so the page resyncs. |
| `POST /tile?sheet=&tx=&ty=&layer=` | PNG body → `sheets/<sheet>/<tx>_<ty>_<colour hex>.png` (atomic write): one density layer per colour. `DELETE` removes one, `GET` returns it (404 if missing). |
| `GET /sheet?sheet=` | `{id, name, tiles: [[tx, ty, layer], …], updated, thumb, underlay}` (`underlay` is a URL or null). |
| `GET /sheets` | `[{id, name, tiles (count), updated, thumb, underlay}]`, newest first. Folders starting with `_` (trash, the v1 sheets) are skipped. |
| `POST /thumb?sheet=` | PNG body → `sheets/<sheet>/thumb.png`, served at `/sheets/<sheet>/thumb.png`. The page saves one on every send, before switching sheets, and when it goes to the background. |
| `POST /sheet-meta?sheet=` | JSON `{"name": "…"}` → `sheets/<sheet>/meta.json`. |
| `DELETE /sheet?sheet=` | Moves the sheet folder to `sheets/_trash/<id>-<stamp>/`. |

Names (sessions, sheets) are reduced to `[A-Za-z0-9._-]`. Max body 64 MB. No CORS (same origin). **Trust model: the studio Wi-Fi.** There is no authentication; anything on the network can send a drawing and a note into a session, or place a picture. Keep it on a network you trust (the travel router counts).

**What the session receives.** `{"type":"user","message":{"content":"New rascunho from the iPad: <abs path>\n<note>\nRead the PNG to see it.\nTo answer on the iPad: python3 .../tools/reply.py …"},"from":"rascunho","msg_id":"<uuid>","priority":"next"}` and a newline. The session shows it as a message from another session, starts a turn if idle and `Read`s the PNG. The socket sends nothing back, so "delivered" means the line was written (a few ms).

## Always on

Since 2026-10-20 22:00 the server is kept running from login (today by **Oraculo**, `studio/oraculo`: the LaunchAgent `art.edsonpavoni.oraculo` starts `~/Applications/Oraculo.app`, whose runner runs `python3 server.py --port 8880` in this folder, log `~/Library/Logs/oraculo/rascunho.log`, and restarts it if it dies). Nothing to do here after a reboot. `serve.sh` still works for a Mac without the agent; while the agent runs it just reports the busy port.

Why not a plain LaunchAgent: macOS gates Dropbox with a per-app permission that `/bin/zsh` or `python3` can never hold (the Full Disk Access attempt of 2026-10-20 never registered; a launchd zsh could `cd` here but not `ls` or append to `server.log`). An app bundle gets it and passes it to what it starts. Details, checks and undo: `studio/oraculo/README.md`. The wall with every tool: http://edsons-macbook-pro.local:8888.

Check: `curl -s localhost:8888/status` (state of every tool) · `curl -s localhost:8880/sessions`. Restart just this server: the *restart* button on the hub, or `curl -X POST "localhost:8888/restart?id=rascunho"`.

## The page

No build step, no libraries, three layers of code:

| File | What |
|---|---|
| `index.html` | The interface markup (one row along the bottom) with the sheet's canvas inside `#sheet`; manifest and icon for the home screen. |
| `ui.js`, `style.css`, `palette.json` | The interface (spec: `design/UI-SPEC.md`; prototype: `design/`). Exposes `window.rascunhoUI` (hooks `onTool/onSize/onColour/onUndo/onNew/onOpenSheet/onGrid/onSession/onSend`, setters `setSessions/setSheets/setSent/toast/…`). |
| `app.js` | The app: canvas and view (pan, zoom), gestures, tool/colour/size binding, the underlay, autosave and load, gallery, send → seen → reply. `window.rascunho = {sheet, state, api, redrawAll, undo, redo, send, underlay}` for tests. |
| `sheet.js` | The sheet: `graphite/engine/` kernels wrapped into an unbounded sheet of 1024 px tiles (256 device px: the engine draws at **4 sheet px per device px**, the supersampling that makes the line thin and tonal), **one 8-bit density layer per colour**, composited with multiply through the engine's gamma LUT; undo per 128 px block (40 strokes or 160 MB); per-tile canvases drawn through the view transform; PNG round-trips for autosave; export of the drawn region (with the underlay). |
| `client.js` | The page's only contact with the server: `api.sessions/send/sendStatus/sends/replies/sheets/sheet/tileUrl/putTile/deleteTile/putThumb/thumbUrl/renameSheet/deleteSheet` (promises; failures throw the server's `detail`) and `subscribe(handler)`, a long-poll on `/events` that backs off while the server is down. |
| `graphite/` | The engine and its study (own README, MIT). `engine/`: `stroke.js` (samples → dabs), `dab.js` (pencil, kneaded, eraser, smudge kernels), `paper.js` (procedural tooth), `tools.js` (every tool as numbers). Test page: http://localhost:8880/graphite/test/. |
| `legacy-v1/` | The first engine page (own rasteriser), kept for reference, not served as the app. |
| `tools/` | `reply.py`, `place.py`, `test_send.py`, `stitch_sheet.py` (tiles → one PNG without a browser), `render_test.mjs`; `shots/` test screenshots, `reference/` feel comparisons (not in git). |

**Storage.** `sheets/<id>/<tx>_<ty>_<colour>.png`: one density PNG per tile per colour (the R channel is the density, 0 = paper), autosaved 3 s after the last stroke, before switching sheets and when the page goes to the background; a layer touched again while its PNG is uploading stays unsaved; strokes drawn before a tile has loaded are merged into it. `thumb.png` and `underlay.png|jpg` beside them, `meta.json` for the name. Sheets from the first engine are parked in `sheets/_v1/` (different format). Inbox, sheets, replies and the log are data, not in git.

**Tuning.** Everything about the feel is numbers in `graphite/engine/tools.js` (sizes in reference document px, hardness, floors, tooth) and `graphite/engine/paper.js`; `sheet.js` only maps them. `SS` (4) and `TILE` (1024) at the top of `sheet.js`; `UNDERLAY_FIT` (2180 × 1640 device px) in `app.js`.

**Not verified on the device yet (2026-10-20):** tool-word slide and long-press timings with the Pencil, the smudge-versus-pan threshold, memory with many tiles (each tile holds 1 MB per colour used).

**Also sends through here (2026-10-23):** DtMF, the iPhone shutter (`studio/dtmf/server.py`) imports `list_sessions`, `resolve_session`, `post_line` and the transcript helpers from this `server.py`. A change to the send path here reaches both tools; keep those names.

## Motion (jeitinho, 2026-10-23)

The register through `motion.js` (placed by `studio/jeitinho/transmute.py sync`): the motion tokens and classes are copied into `index.html`'s own `<style>`, and `studio.css` is not linked, because the face stays rabisco's own (`style.css`, albedo). The paper, the graphite and a stroke being drawn never move, and the Pencil ends any motion on the sheet the frame it lands.
The one element is **handed**. When the session has the drawing, a copy of what was sent lifts off the paper and rises toward the top of the screen, shrinking and fading in about 520 ms. It goes up, not down (Edson). The study is `studio/jeitinho/research/motion/studies/rabisco/`.
