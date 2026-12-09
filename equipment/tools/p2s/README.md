# p2s — print on the studio's Bambu Lab P2S from Claude Code

**Use when:** Edson says "print X" in any session. Type **`/print <model>`**: Claude slices it for the P2S, shows time, grams, AMS slot and a camera photo of the plate, **waits for Edson's go**, then uploads, starts and watches it.

Machine card, network and the full history of how this was figured out: [`studio/equipment/bambu-p2s.md`](../../bambu-p2s.md) → Network, Log.

## Commands
Run with the venv: `~/.venvs/bambu/bin/python studio/equipment/tools/p2s/p2s.py <command>`

| Command | What it does |
|---|---|
| `status` | State and stage, job progress, temperatures, errors in plain words, AMS slots A1–A4 |
| `snap [out.jpg]` | One camera frame (default `snaps/<time>.jpg`) |
| `slice MODEL [--material PLA\|PETG\|ASA] [--slot A1]` | Slices into `slices/<time>_<name>/`, gate-checks it, prints time and grams. Tested with `.stl`; `.3mf` / `.step` should work (untested). |
| `send FILE.gcode.3mf --slot A1 --go` | Uploads and starts. `--dry-run` runs every check without touching the printer. |
| `watch [--until-layer N] [--snap out.jpg]` | Follows the print until it finishes (or layer N) |
| `watch --quiet --snap-every 5` | Long watch: a camera frame every 5 min into `snaps/watch_<time>/`, and an `ALERT` line on any error, HMS warning, pause or failure. `/print` runs it under a Monitor: Claude looks at each frame and messages Edson if something could ruin the print. |
| `pause` · `resume` · `stop` | Control the running job. When Edson says "stop", use `pause`; `stop` only when he picks something else to print |

## Print board: http://localhost:8871/
`board/board.py` (run with `~/.venvs/bambu/bin/python`, under nohup; bound to 127.0.0.1) shows **Now** (progress, ETA, latest camera frame, plate, parts, checks) and **Next** (plate render, bed photo, time, grams, checks, "waiting for your go"), refreshing every 15 s.
- `dfm/plate.py` writes `board/next.json`.
- `send` moves Next to Now (`current.json`).
- `watch` writes `live.json` and the end photo.
- With no watch running, the board asks the printer for its status at most once a minute.
- Only saved frames and renders from `slices/` and `snaps/` are served, never the camera stream.

## Checks before printing
`dfm/plate.py` slices a whole set as one plate and checks it (see `dfm/README.md`). Every part another session designs goes through it.

## Safety built into `send`
It refuses unless **all** of these hold:
1. The G-code's executable part has the **P2S start G-code**, the **Textured PEI Z-trim** and an **AMS load** (missing any = the cube #2 failure: nothing sticks).
2. The printer is **idle** (IDLE / FINISH / FAILED). It never deletes or replaces files under a running job.
3. The file's material matches what the chosen **AMS slot** holds (no PETG profile on a PLA spool).
4. `--go` is given. That flag means **Edson said go after seeing a camera photo of a clear plate**. The CLI can't see the plate; the `/print` command makes Claude look first.
5. After upload, the size on the printer matches the local file.

## How it works (the proven recipe, Oct 17, 2026)
- **Slice:** Bambu Studio CLI (`/Applications/BambuStudio.app`). The P2S profiles are flattened first: `inherits` **and `include`** resolved (the P2S start/end G-code lives in `include`d template files). Process forces `curr_bed_type = Textured PEI Plate`. Profiles: `Bambu Lab P2S 0.4 nozzle` · `0.20mm Standard @BBL P2S` · filament per material (table in `p2s.py`). OrcaSlicer's CLI segfaults on P2S profiles: it stays for the Kobra.
- **Slots:** the G-code always loads filament 0 (`M620 S0A`). The physical slot is only `ams_mapping` in the start command. Screen and this tool say A1–A4; MQTT says 0–3.
- **Upload:** implicit FTPS :990, user `bblp`. **Start:** MQTT TLS :8883, `project_file`, `url = ftp:///<file>`. Needs **Developer Mode** on the printer.
- **Camera:** RTSPS :322 via ffmpeg (needs LAN Liveview on).
- **Errors:** `hms_en.json` (from ha-bambulab) turns `print_error` codes into text.
- Credentials: `system/secrets/bambu-p2s.env` only. The access code is never printed.

## Files
`p2s.py` (the tool) · `hms_en.json` (error texts) · `requirements.txt` (paho-mqtt, in `~/.venvs/bambu`) · `slices/`, `snaps/` (output, git-ignored) · `proto/` (the first working scripts, kept until the first `/print` job succeeds) · `HANDOFF.md` (how this was handed over).

## Known gaps (low priority)
- The CLI writes 3 extruder-variant entries and an empty `printer_model_id` into the 3mf. Harmless so far.
- If adhesion ever fails with a correct start G-code: slice `proto/cube20.stl` once in the Bambu Studio GUI (P2S, Textured PEI, PLA Basic) and diff its `Metadata/project_settings.config` against ours.
- Next materials: PETG, then ASA (needs the exhaust; placement still open in `bambu-p2s.md`).

## Motion (jeitinho, 2026-10-23)

The page carries the register of gestures from `studio/jeitinho/MOTION.md` through its `studio.css` and `motion.js` copies (refreshed by `python3 studio/jeitinho/transmute.py sync <this folder>`; never edited). **forno's one element: the line.** The frame of the Now card carries a red running dash while the printer heats, fills smoothly with the percent while it prints (the bar is hidden; the frame is the progress), stops on pause, rests green when finished until the next go (on the bed photo under GO), red when failed. The pills follow the hue code (printing = busy blue). `board.py` serves `/motion.js` beside `studio.css`. Its study, with every state playable without the machine: `studio/jeitinho/research/motion/studies/forno/`.
