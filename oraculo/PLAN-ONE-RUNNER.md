# One runner for the studio — consolidation plan

*Drafted 2026-10-22 09:35 from a survey of launchd, the menu bar, the ports and the sources. Nothing changed yet.*

## 0. Decided (Edson, 2026-10-22 17:12)

- **The name is Oraculo.** She is the orchestrator of everything. *Oracle* and *Oraculo* are the same name; every agent recognises both. The session, the inbox, the voice: all hers, renamed in step 4.
- **The menu bar shows every tool**; a click opens it. One icon: *user experience* #556653 from the Alchemy set (not the hamsa any more).
- **Any tool that needs something from the OS** (a permission, a device, a hotkey) adds itself to Oraculo instead of becoming its own app. She holds the keys.
- **OracleEars becomes a feature of Oraculo.** **RaioEye becomes a feature of Raio**: the camera page and `cam.py serve` belong to raio's entry; Oraculo only holds the camera grant for it.
- **ClaudeShot is retired** (2026-10-22 17:15: agent unloaded, plist in `~/Library/LaunchAgents/retired/`, source and app kept). Buggy; to be built better later, inside Oraculo.
- **Commercial work is out**: the Felix flasher keeps its own agent and is never mentioned by Oraculo.
- **UI first.** The menu bar is being built as a prototype that reads the live states and opens pages (`studio/oraculo/`, `./build.sh`). The runner merge, the ears and the installer come once the UI is right.

## 1. What runs in the background today

### Edson's LaunchAgents (7)

| Label | What it is | Source | Shows up as | Permissions it holds |
|---|---|---|---|---|
| `art.edsonpavoni.ipad` | **the runner**: iPadTools.app → supervisor.py → the 10 tool servers + hub :8888 | `studio/ipad/` | nothing (no icon) | Dropbox files |
| `com.edsonpavoni.oracle-ears` | OracleEars.app: AirPods press → record → mlx-whisper → the oracle session's socket | `studio/voice/` | ✋ hamsa in the menu bar | microphone, Dropbox |
| `com.edsonpavoni.raio-eye` | RaioEye.app: owns the camera, runs `cam.py serve` :8878 | `studio/raio/cam/` | 👁 eye in the menu bar (not visible in this morning's shot) | camera |
| `com.edsonpavoni.voicebox-server` | Voicebox TTS, third-party binary, 127.0.0.1:17493 | `/Applications/Voicebox.app` | nothing | none |
| `art.edsonpavoni.claude-shot` | ClaudeShot.app: Ctrl+Opt+Cmd+4 → PNG into shots/, path pasted | `studio/claude-shot/` | nothing | screen recording, accessibility, Dropbox |
| `art.edsonpavoni.felix-flasher` | Felix Factory flasher, 127.0.0.1:8478, own python + teensy_loader_cli | `commercial/felix/factory/flasher/` | nothing | USB serial |
| `com.pavoni.borogodo` | Monday 07:00 crawl (calendar job, not resident) | `studio/borogodo/` | nothing | — |

### Under the runner (tools.json, all up as of 09:32)

hub 8888 · rabisco 8880 · trilha 8481 · cravado 8874 · biscoito 8801 · borogodo 8802 · forno 8871 · raio 8877 · ninhada 8876 · prumo 8810 · jeitinho 8875

### Strays: servers a session started by hand and left running

| Port | Serves | Age |
|---|---|---|
| 8860 | `studio/equipment/tools/p2s` (plain http.server) | 18 h |
| 8873 | shape-opt viewer, `p2s/dfm/shape-opt` (parked research) | 1.5 days |
| 8822 | `artworks/sunrise-sunset` tools | 1.5 days |

Not running, by decision: the oracle chat page (8891), the oracle listening tests (8870).

### Third-party login items (not ours, not in scope)

ClaudeBar (menu bar), MiddleClick, FigmaAgent, Dropbox, Amphetamine.

### Claude Code hooks that act in the background

`heic2jpg.py` on every prompt; `speak_hook.py` on Stop (speaks 🔊 lines of the MsCurator session).

## 2. What is wrong with the picture

- **Four app bundles, four installers, four stubs** doing the same trick (an app that owns a permission and keeps a python process alive): iPadTools, OracleEars, RaioEye, ClaudeShot. Each has its own `install.sh`, its own rebuild-resets-the-grant warning, its own log path.
- **Three naming schemes** for the labels: `art.edsonpavoni.*`, `com.edsonpavoni.*`, `com.pavoni.*`.
- **Two menu bar icons that each know one thing.** The hamsa knows if the ears record; the eye knows if the laser is armed. Nothing in the menu bar knows whether the hub or a tool is down. The eye is already pushed out of view when the bar is crowded.
- **Two servers live outside the registry** because of permissions: the camera (8878) and Voicebox (17493). The hub cannot show or restart them.
- **Logs in three places:** `~/Library/Logs/*.log`, `~/.cache/*.log`, `~/.cache/borogodo/`.
- **Strays** are invisible: three sessions left http.servers running that no page lists.

## 3. The plan: one app, one icon, one registry

**One app bundle** (**Oraculo**) replaces iPadTools, OracleEars, RaioEye and ClaudeShot.

```
launchd  art.edsonpavoni.<name>   (RunAtLoad, KeepAlive)
  └─ ~/Applications/<Name>.app            one Swift app, LSUIElement, one menu bar icon
       ├─ asks once for: Dropbox files, microphone, camera, screen recording, accessibility
       ├─ ears     (OracleEars.swift as is: Now Playing, AirPods press, record, transcribe)
       ├─ shot     (ClaudeShot.swift as is: the hotkey, screencapture, paste)
       ├─ menu     one icon, tinted by state; the menu lists every tool with ● state,
       │           open / restart per tool, the hub, logs
       └─ supervisor.py   unchanged in role; tools.json grows a "kind"
            ├─ kind "page"    the 10 tools, tiles on the hub        (as today)
            └─ kind "service" cam 8878 (cam.py serve), voicebox 17493   no tile, a row of dots on the hub
```

Why this shape and not one big binary: the Swift part stays a thin, rarely recompiled shell (every recompile resets the five grants at once), and everything that changes weekly stays in python and tools.json, picked up without a rebuild. The three Swift sources merge almost line for line (233 + 115 + 65 + 25 lines); the only new code is the one menu.

**Menu bar icon:** one sigil from the Alchemy set, bone white. Tint: orange = recording, red = laser armed (camera blind), yellow = something in the registry is down, plain = all up. The menu: the state line, "Last heard: …", then one line per tool (● name :port, open, restart), then hub / logs / restart all / quit.

**Hub (8888):** gains the services row and a "strays" row: any listening port whose process runs from inside `0000 AI` and is not in tools.json, with its folder, so a session that leaves a server behind is seen. Nothing kills a stray; it is only shown.

**Stays separate, on purpose:**
- `felix-flasher`: client work (commercial/felix), ships to the factory, its own python. Only renamed to the one label scheme if we touch it at all.
- `borogodo` Monday crawl: a calendar job, not a resident. Keeps its plist; later it can become a `"schedule"` kind in tools.json if the supervisor grows a clock, not before.
- Voicebox app itself: third party; only its server moves under the runner.

**Housekeeping that comes with it:**
- One label scheme: `art.edsonpavoni.<name>`; the old six plists booted out by the installer.
- One log folder: `~/Library/Logs/<name>/<id>.log` (runner, ears, shot, cam, each tool). The oracle inbox and the ears log keep their `~/.cache` paths for now: the oracle session and `ears_transcribe.py` read them.
- `studio/ipad/` is misnamed since it runs everything: it becomes `studio/<name>/`; README, `/tools`, the memory notes and the hub's text updated in the same turn.
- The three strays: 8860 and 8822 get asked about (their sessions), 8873 is parked research and gets stopped.

## 4. Steps, in order

| # | Step | Risk | Done when |
|---|---|---|---|
| 0 | Edson picks the name. | — | name in this file |
| 1 | `supervisor.py`: `kind` field, services row, strays row, `/status` carries all three. Test by hand with `serve.sh`, runner untouched. | none | hub shows cam 8878 and voicebox as dots |
| 2 | Merge the Swift: one `<Name>.swift` = stub + ears + shot + eye-state + the one menu. Build to a scratch bundle, run by hand beside the old agents on a different label, check: hotkey, press, tint, menu. | medium: five permissions prompt at once, each needs Allow | all five grants show in Privacy & Security for the new bundle |
| 3 | One `install.sh`: builds, writes the one plist, boots out the four old agents, deletes their bundles, loads the new one. Keep `--uninstall` and a `--rollback` that reinstalls the four old agents from their `install.sh` files. | medium: a bad morning if the merged app crashes; KeepAlive restarts it in 5 s, servers reattach as "external" until the next free port | `launchctl list` shows one `art.edsonpavoni.*` resident, ears and shot work, hub answers |
| 4 | Move logs, rename the folder, update READMEs, `/tools`, memory. | low | no doc points to iPadTools / OracleEars / RaioEye / ClaudeShot |
| 5 | Relabel felix-flasher and borogodo to the one scheme (plists only). | none | — |

Rollback at any step before 4: the four old `install.sh` scripts still exist and rebuild everything in a minute (grants re-asked).
