# Merge request · trilha-versions into studio/trilha (2026-11-05)

For the session that merges. Edson approved the look and the behaviour; he has seen it work on a scratch board.

**What it is.** Versions of a board. **A version is ONE FILE: `vN.NN.trilha`, a zip container** (Edson's decision, 2026-11-05:
"each version of each project has its own .trilha file"). It holds `circuit.json` (its own parts and nets), `board.handroute`
(its drawing), `envelope.json`, `ghost.json` and `meta.json` (id, title, parent, date, file times), so an idea like "drop this
capacitor, move that hub" is a version of its own, and pointing at the file points at everything that version needs.
The page shows `v2.10 ▾` top-left; tapping it drops the list (cravado's numbering: v3.20, minors in steps of 10). Tapping a
row views that version read-only; `make current` makes it the working one; `+ minor` / `+ major` fork from what is viewed.

**Why (Edson's intention, the part that matters).** When a session is working on a PCB in trilha and Edson says "what if we
move this and drop that", the session makes a **version** of the idea and shows it to him as fast as it can. Versions are
how we look at new possible ideas while designing a PCB. The session's door is `tools/version.py` (below); Edson's page
follows a version made or switched by a session within 3 seconds, no refresh.

## Where things are

- Fork: `studio/trilha-versions` (dev server :8491, scratch board `sandbox/ss-gambiarra`, `current-board` points at it).
  `FORK.md` lists the changes file by file. Live trilha (:8481) was never touched by the fork.
- Live trilha's `server.py` and `ui.html` were **not changed** since the fork (live mtimes Nov 4 09:25 / 08:39; the only
  differences from the fork are this feature's). `search.py`, `README.md`, `archive/` and `docs/cable-output.md` differ because
  of live's own later work (stage5, cable output): **do not copy those from the fork.**

## Merge (copy these, nothing else)

| from `trilha-versions` | to `trilha` | what |
|---|---|---|
| `versions.py` | same | new. The storage (docstring explains the rules) |
| `tools/version.py` | same | new. The session door, stdlib only |
| `tests/test_versions.py` | same | new. 20 tests, own scratch copy of `sandbox/ss-gambiarra`, own port |
| `server.py` | same | `import versions`; `_save_lock` is an RLock; `current_board()` reads a viewed version; `GET /versions`; `POST /versions/{view,current,new}`; 409 on `/save /autoroute /place /search/start /search/apply` while viewing; `/save` re-checks view and a stale page (`?v=`) under the lock and mirrors into the current version |
| `ui.html` | same | css `#verCss`, markup after `#toast`, script `#verJs`; `save()` and the pagehide beacon send `?v=<current>` |
| (add) | `README.md`, `CHANGELOG.md` | a short "versions" section and entry; the session protocol below |

First check `diff trilha/server.py trilha-versions/server.py` and the same for `ui.html`: if live has changed them since,
do a 3-way merge instead of copying (the hunks are the ones in the table).

## How it behaves (so the merge can be checked)

- Storage: `<project folder>/versions/index.json` and `versions/vN.NN.trilha` (one zip per version). A viewed version is unpacked
  into the disposable `versions/.open/vN.NN/` because the server reads files; the zip is the truth. File mtimes are kept in
  `meta.json` and restored on unpack (a ghost is fresh only while it matches its circuit.json's mtime).
- Hand a version around: `GET /versions/file?id=v2.10` downloads it; `POST /versions/import` (file in the body) makes it a new
  minor and the current version; `tools/version.py path|export|import`. Imports are validated (zip, circuit.json and board.handroute
  JSON, 64 MB cap, only the known member names are ever read).
- Folders from the first cut (`versions/vN.NN/`, or inside `dist/index/`) migrate to `.trilha` files by themselves.
  The project folder is the one **above** `dist/` (a rebuild may wipe `dist/`); `versions.py` finds it like `project_name()`
  does. A first-cut folder inside `dist/index/` is moved up automatically.
- First use on a board makes **v1.00** from the board as it is now. Nothing from `handroute-history` is backfilled.
- The files in the board folder stay the working copy of the current version. Every switch snapshots the current one first.
- View is global server state (the server reads that version's folder for every endpoint, and refuses writes with 409).
  The page reloads on every switch; while viewing, the pen does not draw and nothing saves; fingers still pan and zoom.
- **Not versioned: the tsx source.** A `tsci build` rewrites the working `circuit.json`; the next switch or `new` snapshots
  it into the current version. A version's netlist is the `circuit.json` it holds, not the tsx.
- Known, left alone: `/autoroute`, `/place`, `/search/apply` save outside the lock (the switch race could reach them);
  `parts.glb` is not versioned (the 3D bodies rebuild when the netlist differs).

## Verify after merging

1. `~/.venvs/trilha/bin/python -m unittest tests.test_versions` : 20 OK. Then the existing suites (`tests/test_server.py` etc.).
2. Restart live trilha through Oraculo (:8481), open a **copy** of a board first (not the board Edson is cutting): `GET /versions`
   makes v1.00, `tools/version.py new "test"` makes v1.10, `view v1.00` shows read-only (409 on `/save`), `current v1.10`.
3. Delete the copy's `versions/` folder afterwards. Do not leave versions on a real board unless Edson asks.
4. Edson's board right now (sunrise/sunset gambiarra): do not run `new` on it as a test. Tell him it is ready.

## The session protocol (put it in trilha's README and in the guidance sessions read)

> When Edson floats an idea for a board in trilha ("what if we…"):
> 1. `python3 studio/trilha/tools/version.py new "the idea in one line"` (a new approach: `--major`). It forks from what he is viewing and becomes current.
> 2. Make the change on the working board: the drawing through `POST /save`, or the netlist by editing the source and `tsci build`.
> 3. His page follows by itself. Tell him the version number and what changed, one line, with the link `http://edsons-macbook-pro.local:8481/draw`.
> 4. Never edit a `versions/` folder by hand. `view`/`current` to move between ideas; never delete a version.
> 5. Do not run it on a board unless he is designing it with you; a version per idea, not per tweak.

Also worth a memory line for sessions: *trilha: Edson's ideas on a PCB become versions (tools/version.py), shown fast.*

## Tests run before this request

20/20 in `tests/test_versions.py` (an Opus agent wrote them and fixed two bugs they found: ghost freshness on switch, a
save/switch race); then by hand: stale-page save refused with 409, an unreadable `index.json` rebuilt from the folders
(the bad one kept as `index.json.bad`), the page following `version.py view` within 3 s, the migration out of `dist/`.
