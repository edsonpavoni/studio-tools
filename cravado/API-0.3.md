# cravado-fast · the fork's API (for the front end and the tester)

Server: `http://edsons-macbook-pro.local:8489` (http and https on the same port, studio cert). Every route under
`/api/` is CORS open. Everything the original cravado serves is still there (`/api/job`, `/api/assembly`, `/api/chat`, …);
this file lists only what the fork adds or changes. JSON in, JSON out, `Cache-Control: no-store`.

Project in hand: the sandbox band bench, `F/sandbox/band-bench/parts/cravado.json`, assembly folder **`proto52`**.
`F` = `/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/cravado-fast`.

`a` everywhere = an assembly **folder name** (`proto52`), looked up like `/api/assembly?a=` (also `parts/process/<a>`).
Add `&project=<ledger path>` to pin the project; without it the server searches every known project.

## Changed: chat (`POST /api/chat`, `POST /api/drawnpart`, `POST /api/newproject`)

When a message from Edson arrives (`who: "me"`), the server **first** appends a status line to the thread, then hands
the message to the session runner (never to a live session):

```json
{"who": "it", "kind": "status", "auto": true, "text": "reading your drawing…", "text_pt": "lendo o desenho…",
 "at": "12:34", "ts": "2026-11-04 12:34:56", "t": 1793810096.12}
```
- `kind: "image"` (a drawing), `/api/drawnpart`, `/api/newproject` → "reading your drawing…" / "lendo o desenho…"
- text or voice → "reading your message…" / "lendo a mensagem…"
- `text` is English, `text_pt` Portuguese; the page picks by its language. `auto: true` marks a server line (not the model's).
- The POST reply gains `"status": <that line>` and `"told": true|false` (true = queued to the runner).
- Every chat message now also carries `t` (epoch float).

## New: `GET /api/changes?a=<folder>&since=<epoch float>[&project=]`

Cheap (stat only + the chat file's tail). Poll it every 1–2 s while waiting.
```json
{"now": 1793810100.5, "files": ["drum-left-limit-v522.stl", "drum-left-limit-v522-print.stl"],
 "status": "reading your drawing…", "status_pt": "lendo o desenho…", "status_t": 1793810096.12, "status_kind": "status",
 "chat_n": 42, "busy": true}
```
- `files`: model files (`.stl .glb .3mf .obj`) **directly in** the assembly folder, and `assembly.json` itself when it
  changed, with mtime > `since`, as paths relative to the folder. Pass the previous reply's `now` as the next `since`.
- `status`: the latest `who: "it"` line of the project's thread (status or answer), `""` if none. `status_pt` when the line has one.
- `chat_n`: number of messages in the thread (compare with `/api/chat?after=`).
- `busy`: the runner is working on a turn for this project.
- 404 `{"error": "no such assembly"}` when `a` is unknown.

## New: parameters

A part script declares its knobs in a top-level `PARAMS = {...}` dict (read by `ast`, never executed by the server):
```python
PARAMS = {"HOLE_D": {"value": 4.0, "min": 3.5, "max": 5.0, "step": 0.05, "unit": "mm", "label": "insert hole Ø", "note": "..."}, ...}
BUILDS = ["drum-left-limit-v522", ...]      # optional: the model files (stems) it writes
```
Overrides Edson changed: **`<script stem>.params.json`** beside the script (e.g. `make_drum_v522.params.json`),
`{"HOLE_D": 4.2}`. Only overridden names are stored.

### `GET /api/params?a=<folder>[&project=]`
```json
{"a": "proto52", "folder": "<abs>", "scripts": [
  {"script": "make_drum_v522.py", "part": ["drum left", "drum right", "clamp plate left", "clamp plate right", "insert coupon v5.22"],
   "builds": ["drum-left-limit-v522", "..."], "venv": "shapeopt", "overrides": "make_drum_v522.params.json" | null,
   "preview_pending": false,
   "params": [{"name": "HOLE_D", "value": 4.2, "default": 4.0, "min": 3.5, "max": 5.0, "step": 0.05, "unit": "mm",
               "label": "insert hole Ø (turned seat)", "note": "...", "changed": true}, ...]}]}
```
- `script` is relative to the assembly folder. Only scripts with a `PARAMS` header are listed.
- `part`: names of the assembly items whose `file` or `print_file` is one of `builds` (empty if no `BUILDS`).
- `value` = the override if any, else `default`.

### `POST /api/params {a, script, values: {NAME: number}, preview?: bool, check?: bool, project?}`
Merges `values` into the override file (each value clamped to min..max, unknown names → 400), rebuilds through the warm
worker, returns:
```json
{"ok": true, "ms": 131.0, "total_ms": 134.0, "worker": "warm" | "cold" | "subprocess",
 "files": ["drum-left-limit-v522.stl", "..."], "error": "", "values": {"HOLE_D": 4.2, ...}, "preview": false,
 "checks": {"drum-left-limit-v522": {"before": {"watertight": true, "volume_mm3": 20755.0, ...}, "after": {...}}}}
```
- `files`: model files the build rewrote, relative to the assembly folder. Reload exactly these in the 3D.
- `ms`: the script's own run time in the worker; `total_ms`: the whole request.
- `values: {}` = rebuild with the current values. A script **without** a PARAMS header can still be rebuilt this way
  (`values` empty), not set.
- `checks` is filled only with `check: true` (watertight/volume before+after of the non-print `BUILDS`; ~60 ms extra).
  The page should leave it off: measured `total_ms` ≈ 132–148 ms without, 187–199 with.
- `preview: true` skips the print-pose (`*-print.stl`) and coupon exports for speed; the script then reports
  `preview_pending: true` until `POST /api/params/accept`. Default `false` (full export; it is cheap for the drum).
- One build at a time per venv; a second request waits.
- On a script error: `ok: false`, `error` = the traceback tail; the override file keeps the new values (reset to undo).

### `POST /api/params/reset {a, script, names?: [..], project?}`
Removes the override file (or only `names` from it) and rebuilds. Same reply as `POST /api/params`.

### `POST /api/params/accept {a, script, project?}`
Full rebuild (print files included) and clears `preview_pending`. Same reply.

## Disabled in the fork
`POST /api/photo`, `/api/drawing`, `/api/newpart`, `/api/solve` → 410 `{"ok": false, "error": "not in cravado-fast …"}`.

## New: `GET /api/runner[?project=<ledger>|space=<key>]`
`{"model": "claude-opus-5-5", "busy": [keys], "queued": {key: n}, "sessions": {key: session_id}, "last": {key: {...}}}` —
for the tester; the page does not need it.

## Tools (for the session)
- `python3 tools/say.py --project <ledger> "words" [--status] [--image png]` → POSTs to **:8489** only.
- `python3 tools/build.py <script> [--set NAME=VALUE ...] [--say "words"] [--preview] [--reset]` → POST /api/params,
  prints `{ok, ms, files, checks: {stem: {watertight, volume_mm3, delta_mm3}}}`, and posts `--say` to the thread.
