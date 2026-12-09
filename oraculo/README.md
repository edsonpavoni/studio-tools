# oraculo

**What is this thing?** Oraculo is the caretaker of the studio: she holds the keys (every permission the OS asks for), keeps every tool running, and listens for Edson. The menu bar is her face. *Oracle* and *Oraculo* are the same name; every agent answers to both.

**Status 2026-10-22 19:20: installed and running.** LaunchAgent `art.edsonpavoni.oraculo` → `~/Applications/Oraculo.app` → the runner (`supervisor.py`) → the ten tool pages + two services, the wall on **8888**, the ears, the menu. She replaced four agents in one go: iPadTools (the runner), OracleEars (the ears), RaioEye (the camera) and the Voicebox server; their plists are in `~/Library/LaunchAgents/retired/`, their bundles still in `~/Applications` for `./install.sh --rollback`. ClaudeShot was retired the same afternoon (buggy; returns inside her later). The plan that led here: `PLAN-ONE-RUNNER.md` (http://localhost:8888/PLAN-ONE-RUNNER.html).


## The slip (next), 2026-10-23

Her home page on :8888 is now **next**, the slip she pins on the door: her last words, then the day (*today*, the `/today` answer folded), a *sprint*, a *mini sprint* (a goal by an hour, the screen Edson works in front of), and *tools*, the old wall whole (plaques, services, strays, the links handed, restart/stop/forget). The wall page itself is `wall.html`. She writes the slip with **`next.py`** in plain lines (`NEXT.md`, one screen); the 🧭 line reaches it through the Stop hook. Running tools show green on the plaques (Edson's word, 2026-10-23).

## The menu

```
⟡                                   her sigil (user experience, Alchemy set), in the most urgent hue of the house
──────────────────────────
⟡ Oraculo                        ›  her own line; › = Stop and send · Cancel, don't send (while recording)
                                    · Open the wall · Open inbox · Open log · Open the runner's log · Open the ears' log
                                    · Restart the runner · Restart Oraculo · Quit Oraculo
Honey, the one thing now is the     her last advice: the one thing Edson should be doing now, in her
email to Ashley. The rest can wait. voice, up to three lines, as short as it can be
──────────────────────────
⟡ Rabisco                 8880   ›  one line per tool, the wall's order: sigil in its hue, name in ink,
⟡ Trilha                  8481   ›  port in mono ash (or the word: "no camera", "starting", "hand 8871");
⟡ Cravado                 8874   ›  › = Open · the tool's own acts · its services' acts · Restart · Open log
   …
⟡ Raio               no camera   ›  (the eye folds in here: › also Open the eye · Restart eye · Open eye's log)
──────────────────────────
studio/equipment/tools/p2s  stray 8860  ›   the strays: servers a session left running; › = Open · Stop it
```

The wall (http://localhost:8888) is not in the menu: **the menu is the wall.** The page stays as Oraculo's view, under her ›. `kill -USR1 $(pgrep -x Oraculo)` pops the menu without a mouse.

**The advice** comes from `~/.cache/oraculo_advice.txt`: one thing, in her voice. The Stop hook (`../voice/speak_hook.py`) writes it from the last line of her reply that starts with 🧭; the session can also write the file. The menu only reads it, once a second, and never asks her to work for it.

## The hues

A sigil is plain ink when nothing needs Edson. A hue is a call: it says what kind, and every hue names what clears it. One meaning each (jeitinho, vow 3); the menu bar icon takes the most urgent hue in the house.

| Hue | Means | Examples | Clears when |
|---|---|---|---|
| **plain** | nothing to do; up and quiet. Also *hand*: started by a session, shown as text, not a hue. A stray server (one a session left running) is plain too, since 2026-10-22 | most sigils, most of the time · a stray server | — |
| **busy** (blue) | the tool is in the middle of what it was asked to do; hands off the machine, nothing to decide | forno printing · raio framing or cutting · Oraculo recording or transcribing · borogodo crawling · ninhada breeding a litter | the job ends (→ ok or plain) |
| **ok** (green) | done, come and get it: something finished and waits for Edson | a print on the plate · a cut done · the Monday digest ready · a litter judged · a rabisco sheet answered | Edson opens the tool |
| **warn** (yellow) | wants a look, not now: working but not whole; waiting on Edson for something small | starting · the eye with no camera · Voicebox down · a part with a measure missing · a KR off plumb | the condition goes away |
| **bad** (red) | stop and look: down, failed, or dangerous | a tool crashed · the runner not answering · raio armed, laser live · a print failed | the tool is back, the laser disarmed, the failure seen |

Precedence for the icon: bad › warn › ok › busy › plain. (ok above busy: a finished thing waiting beats a thing still running.)

**Who decides: the tool.** Any entry of `tools.json` may answer `GET /oraculo.json` on its own port:

```json
{"hue": "warn", "why": "no camera", "acts": [{"title": "Open the eye", "url": "http://localhost:8878/"}]}
```

`hue` is one of `plain busy ok warn bad`; `why` a word or two for the right column; `acts` up to six, each `{"title", "url"}` (opened in the browser) or `{"title", "post"}` (a POST, for "Pause", "Cancel", "Stop and send"). The runner polls it every 3 s and carries it in `/status`; the menu and the wall only read it. A tool that answers nothing gets the generic states: down = bad, starting = warn, hand = text. The eye answers today (`../raio/cam/cam.py`: armed = bad, no camera = warn); the others are each tool's own work, in this vocabulary:

| Tool | busy | ok | warn | bad |
|---|---|---|---|---|
| Oraculo | recording · transcribing | speaking | Voicebox down · no microphone | the runner down |
| Forno | printing | print done on the plate | fit check wanted · filament low | print failed · printer offline |
| Raio | framing · cutting | cut done | eye down · no camera · job waiting for go | armed (laser live) · board lost |
| Cravado | — | — | a part with a measure missing | — |
| Rabisco | — | a sheet answered | — | — |
| Trilha | routing | a board routed | — | — |
| Borogodo | Monday crawl running | digest ready to judge | — | the crawl failed |
| Biscoito | indexing new photos | — | — | — |
| Ninhada | a litter breeding | a litter judged | — | a litter failed |
| Prumo | — | — | a KR off plumb | — |
| jeitinho | — | — | — | — |

## How it runs

```
launchd  art.edsonpavoni.oraculo  (RunAtLoad, KeepAlive)
  └─ ~/Applications/Oraculo.app          Oraculo.swift: the menu, the ears, the runner's keeper
       │                                 asks once: microphone (ears), camera (eye); Dropbox asks itself on the first read
       ├─ ears      AirPods single press = start/stop recording (Mac mic; Tink = recording, Pop = stopped, Glass = she has it, Basso = she does not, Funk = cancelled),
       │            double = play/pause music, triple = next (holds macOS "Now Playing" with silent audio; that is the
       │            only way the presses reach an app). ears_transcribe.py (mlx-whisper, own venv) → the oracle session's socket
       │            + ~/.cache/oracle_inbox.txt. 15-minute safety stop. Log ~/.cache/oracle_ears.log.
       └─ python3 ~/Library/Application Support/Oraculo/supervisor.py   copy of ./supervisor.py
            ├─ reads  studio/oraculo/tools.json          (re-read when it changes)
            ├─ pages    rascunho 8880 · trilha 8481 · cravado 8874 · biscoito 8801 · borogodo 8802 · forno 8871 ·
            │           raio 8877 · ninhada 8876 · prumo 8810 · jeitinho 8875      (a tile on the wall, a line in the menu)
            ├─ services eye 8878 (cam.py serve, of raio) · voicebox 17493 (of oraculo)   (a row on the wall, folded into their tool)
            ├─ polls each one's /oraculo.json; scans for strays every 30 s
            └─ serves the wall on 8888 from this folder (index.html, /status, /log, /restart, /stop, /ears)
```

Logs, all in one place: `~/Library/Logs/oraculo/` → `oraculo.log` (the app), `runner.log`, `launchd.log`, one `<id>.log` per tool and service. The ears keep `~/.cache/oracle_ears.log`, the inbox `~/.cache/oracle_inbox.txt`, the voice lock `~/.cache/oracle_say.lock` (the oracle session and the voice scripts read them).

## The ear: the button on her page (2026-10-24 16:30)

**2026-10-27, the iPad's own mic.** On plain http (:8888) Safari gives a page no microphone, so the iPad recorded through the Mac and drew no wave. Now the http page asks once whether the device trusts the https door (an opaque no-cors fetch to :8889 resolves only when the certificate is trusted). Trusted: the word reads "tap · this device's mic" and a tap on the ear moves to https://edsons-macbook-pro.local:8889, which greets with "tap to talk"; from there the device records with its own mic and the lounge wave. Not trusted: the word reads "mac mic · tap here to trust this device" and opens the certificate door, http://edsons-macbook-pro.local:8882, while the Mac's mic still records. Inside a Home Screen icon made from the http page the ear never hops (leaving the icon's site makes iOS lay its back/share/reload bar over the page, seen 00:25); there the Mac's mic records and the word asks for the icon to be made again from https. The icon to have: the one made from https://edsons-macbook-pro.local:8889.

**2026-10-25, the study.** Edson's first take on the iPhone showed no wave: the phone was on the http page, so the Mac's mic recorded and the page had nothing to draw, and the hint ran over the slip's words. Fixed on the page: the word sits on its own black and wraps, reads `mac mic · tap for https` (a tap opens :8889), and the phone's list has room under the ear. The design and the motion are now decided on a study at the real size, with a pretended voice or the device's mic and every state on a strip: **https://edsons-macbook-pro.local:8889/ear-study.html** (`ear-study.html` here; notes in `studio/jeitinho/research/motion/studies/ear/STUDY.md`). Decided 01:19: **lounge** (after cssscript's minimal visualizer: thin bars rooted on the ring and straddling it, low notes first round the circle, no mirror; the button's own line goes while it listens and comes back as the bars shrink), the ring 64 px and 24 px from the edges, the seconds centred above it. On the page since 02:03: a black disc under the wave, the bars grow from the ring in 240 ms and collapse into it in 480 ms, the ring's hairline runs the dash while the clip travels, green for a breath when she has it.

**What is this thing?** A bell-push by the door with her sigil on it, bottom right of http://edsons-macbook-pro.local:8888 (and the home-screen app): press, speak, press again. Edson's word after the AirPods day ("It really does not work. Its frustrating."): the AirPods presses are off (`ears.json` `airpods: false`; the Now Playing loop with them), her sigil left the header for the button, and the button is the first thing in the body with its own style and script, so it paints and listens before the slips arrive.

- **The device's own mic (17:30).** On a secure page (https, or localhost on the Mac) the button records with the mic of the device in hand: the iPhone's (and its AirPods when they are on the phone), the iPad's, the Mac's. `getUserMedia` + `MediaRecorder` (`audio/mp4` on Safari, opus/webm on Chrome), the clip uploaded to the runner (`POST /ears/clip?ext=&secs=`), then the same transcriber as a Mac take. The page keeps the quiet stops itself (no voice 60 s → cancelled, 45 s of quiet after voice → sent, 15 min → sent), tells the runner `POST /ears?do=begin` (the flag file, so she stops talking) and `abort`, and says "still recording" on every poll; a page that goes quiet for 15 s is cleared by the runner. Leaving the page mid-take sends what there is. Blips on the device (WebAudio: two notes up = recording, one low = sent, one high = heard, one deep = cancelled); the Mac keeps its own sounds.
- **The wave.** While the mic is open the sound stands around the ring: 72 bars from the analyser's low bins, mirrored left and right, low notes at the top, in the busy hue, on a canvas behind the button. It moves only while recording (the one-element rule is broken here on Edson's word; the comment in the page says so).
- **The https door: https://edsons-macbook-pro.local:8889** (`hub_tls_port` in `tools.json`, default 8889): the same page and routes over TLS, the studio's one certificate (`certs/`, see below). A phone or iPad opens its mic only there: **add that address to the Home Screen**, not the http one. On plain http from another device the button falls back to the Mac's mic through the app and says so under the button.
- The page talks only to the runner: `POST /ears?do=start|stop|toggle|cancel` (the Mac road), `GET /ears` (state, since, note, app = Oraculo alive). The runner writes the word in `~/.cache/oracle_ears_cmd` and sends **SIGUSR2** to the app; the app records with the Mac's mic as before; the state goes to `~/.cache/oracle_ears_state.json` (the app: recording · transcribing · cancelled; `ears_transcribe.py`: delivered with the text, dropped with the reason).
- On the button: plain = press to talk · busy ring + the seconds = recording · "sending" = transcribing · green "heard" for 6 s = the line reached her session · yellow word for 8 s = dropped, with the reason ("nothing was heard", "say it again", "her session is not running") · red "oraculo is not running". A press shows its state at once and the truth follows on the next poll (every 0.5 s while live, 4 s at rest).
- The menu has the same acts (Record · Stop and send · Cancel, don't send). The sounds stay: Tink, Purr, Pop, Glass, Basso, Funk.
- App Nap is off for her (`beginActivity`): before, with nothing on screen, her timers slowed to minutes (a 25 s cancel fired after 5 min).
- To bring the AirPods back one day: `"airpods": true` in `ears.json` and a restart of Oraculo. The press arrives on this Mac as `play`/`pause`, never `toggle`, the same words ear detection sends, so `press` must list all three and the quiet stops are the only guard.

## The certificate (2026-10-24)

**One certificate for the studio, held by her:** `certs/cert.pem` + `key.pem` (mkcert; names `edsons-macbook-pro.local`, `localhost`, the Wi-Fi address 192.168.204.92; expires 2029-01-23) and `rootCA.pem`, the root a phone trusts once. Moved here from `../dtmf/certs/` (DtMF reads it from here now, its own folder only as a fallback; its door at :8882 still hands the root to a new phone). Any tool that needs https reads this folder; nothing else about the tools changed. When the Wi-Fi address changes: `cd studio/oraculo && mkcert -cert-file certs/cert.pem -key-file certs/key.pem edsons-macbook-pro.local <ip> localhost 127.0.0.1`, then restart the runner and DtMF from the wall; the root stays, the phones need nothing.

**A quick app that needs https** (camera, mic, motion, share on the iPhone/iPad; Safari refuses them on plain http): never make a new certificate, wrap the server in this one. Edson's devices already trust the root, so nothing to install. Python, ten lines:

```python
import http.server, ssl
CERTS = "/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/oraculo/certs"
srv = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(f"{CERTS}/cert.pem", f"{CERTS}/key.pem")
srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
srv.serve_forever()
```

Bind `0.0.0.0`, give him `https://edsons-macbook-pro.local:<port>/` (never localhost), read the certs in place (never copy `key.pem` elsewhere). A new phone that does not trust it yet: the root is handed out at DtMF's door, :8882. First used this way 2026-10-24 for a one-off iPhone teleprompter + recorder (:8894, MediaRecorder uploads takes to the Mac).

## https on the same port (2026-10-27)

Edson, 04:06: "lets make https a standard for the tools". Every tool answers **http and https on the same port**: the server peeks the first byte of each connection, 0x16 (a TLS ClientHello) is wrapped with `certs/cert.pem` + `key.pem`, anything else stays plain http, so old links and embeds keep working. No certificate on disk = http only. Why: an https page cannot embed or fetch an http one (mixed content), and the mic and camera of a Home Screen web app open only on a secure origin. The code is **`both.py`** here (lifted from cravado's `_BothMixin`): `BothServer` in place of `ThreadingHTTPServer`, `BothMixin` for a server class of its own, `serve_both(Handler, port)`, and for a static folder `python3 studio/oraculo/both.py --port N --dir <folder>` in place of `python3 -m http.server`. An iframe across ports needs `allow="microphone"` / `allow="camera"` for the embedded page to get them. The certificate covers edsons-macbook-pro.local, localhost, 127.0.0.1 and 192.168.204.92, until 2029-01-23. DtMF (:8881), deixa (:8884) and the ear door (:8889) stay https only by design; DtMF's door :8882 stays http (a new phone fetches the root there). The wall links a tool with the page's own protocol (`urlFor`), so the https wall links https. The wall's own :8888 is dual in `supervisor.py` (loads `both.py` from this folder) from the next runner restart, which `install.sh` copies; not restarted on 2026-10-27 because a runner restart restarts every tool, Voicebox and the eye included.

## The ears, second pass (2026-10-24 morning, `PLAN-VOICE.md`)

The logs showed that macOS sends `pause` when an AirPod leaves the ear and `play` when it returns (and the same pair when the AirPods switch to the iPhone), and the ears took all three commands as a press: 8 of the first 29 voice lines were 15-minute recordings nobody started, one was her own voice echoed from the Mac's speakers. Since 2026-10-24:

- **Only `toggle` is a press.** Every remote command is logged by name (`press (toggle)`, `pause command ignored (…)`); two inside 700 ms are one press.
- **`ears.json`** beside `tools.json` holds the ears' choices and numbers; the app re-reads it within 5 s, no rebuild: `press` (which commands count), `debounce_ms`, `no_voice_cancel_s` (25: a take with no voice yet is cancelled quietly, audio kept as `novoice_*`), `silence_stop_s` (45 s of quiet after voice = stop and send), `voice_db` (−42; the log prints each take's peak so the number can be read off real takes), `heartbeat_s` (a soft Purr every 30 s while the mic is open), `heartbeat_volume`, `limit_s` (900, the last backstop), `hush` (a press while she talks cuts her off), `claim` (false = stop the silent Now Playing loop; presses stop arriving; only for the battery test).
- **She never talks on top of him.** `~/.cache/oracle_ears_recording` exists while the mic is open; `oracle_say.py` holds every sentence on it, and a press kills the sentence playing (the rest of that line is dropped). A line that waits more than 90 s for its turn is dropped.
- **Sounds, in order:** Tink (recording) · Purr every 30 s (still recording) · Pop (stopped) · Glass (the line reached her session) · Basso (it did not, or nothing could be heard) · Funk (cancelled, nothing sent). The menu line counts the seconds.
- **Each take ends with one log line:** `stopped after N s, peak −28 dB, voice heard`.
- **`battery.log`** (in the logs folder): every 10 min, the AirPods' left/right/case % and whether the loop is on, for step 6 of the plan (is the all-day silent loop what drains them?).
- **Signed with `Oraculo Signing`** (self-signed, keychain `~/Library/Keychains/oraculo-sign.keychain-db`, password `oraculo-sign`), so the designated requirement is the same after every rebuild and TCC should keep the grants from the next rebuild on. `install.sh` uses it when `security find-identity` lists it, ad-hoc otherwise.

**Why an app bundle and not a plain LaunchAgent.** macOS gates `~/Library/CloudStorage` (Dropbox) with a per-app permission, *Files and Folders › Dropbox*, not with Full Disk Access. A launchd job that is just `/bin/zsh` or `python3` can never hold it. An app bundle with its own identifier gets it, and the grant covers every process it starts, the way Terminal's grant covers what you run in it. The same inheritance carries the camera grant to `cam.py` (grandchild) and the microphone to the ears (in-process). If macOS ever asks *"Oraculo would like to access…"*, answer Allow.

**Evicted files.** Dropbox turns synced files into online-only placeholders whenever it likes; launchd-started processes cannot fetch them back unless the dataless-materialisation policy is on. Oraculo switches it on at start (`setiopolicy_np`), and so does `supervisor.py`; children inherit it. The symptom when it is off: a tool dies two seconds after start on an empty `server.py`.

**No bundle identifier, on purpose (2026-10-22 20:00).** On this macOS 26.5 an app bundle *with* a `CFBundleIdentifier` gets its menu bar icon hidden (window frame y = −22) unless the identifier is in System Settings › Menu Bar › *Allow in the Menu Bar*, and new identifiers were not being added to that list (not after a Control Center restart, a LaunchServices registration, a login item, or a reboot). Tested: the same app without an identifier shows its icon; with any identifier, old or new, it is hidden. So `install.sh` writes her Info.plist without one; the grants (Dropbox, microphone, camera) are then keyed by the executable's path in TCC, which works the same. The LaunchAgent label is unaffected. Also: the sigil is drawn in its colour (plain = label colour) rather than as a template image; as a template the status bar drew it black on black.

**Grants and rebuilds.** The app is ad-hoc signed, so a recompile is a new identity and the three grants are asked again. `install.sh` recompiles only when `Oraculo.swift` changed; `supervisor.py`, `ears_transcribe.py` and the sigils are copies refreshed on every install without touching the binary. A self-signed signing certificate would make the identity stable across rebuilds: a next step, not done.

## Files

| File | What |
|---|---|
| `ears.json` | **The ears' settings** (above). Re-read within 5 s of a save. |
| `certs/` | The studio's one certificate (mkcert) for the https doors: the ear on :8889, DtMF on :8881. |
| `tools.json` | **The registry.** `hub_port` and one entry per tool: `id`, `name`, `kind` (`page` \| `service`), `of` (a service's tool), `emoji`, `what` (one sentence for the tile), `dir` (relative to this folder, or absolute, `~` allowed), `cmd`, `port`, `path`, `icon`, and `scheme` when the tool serves https (DtMF; the runner then asks its `/oraculo.json` over TLS without verifying, and the wall links it as https). Edit, save: the runner picks it up within 10 s, starts new entries, stops removed ones, restarts a changed one. Beside `tools`, a `schedules` list: the jobs on the clock (above). |
| `hand_hook.py` | The Stop hook (every session): local links in a reply → `POST /hand` → under the server's row on the wall. |
| `ledger.html` · `strays-ledger.json` | The ledger page and its file: every stray ever seen, newest first (since 2026-10-24). |
| `supervisor.py` | The runner and the wall server, and the bridges for the strays. Stdlib only. `python3 supervisor.py [tools.json] [--port=8889]` runs it by hand beside the installed one (it adopts the running tools as "hand", and opens the same bridges, so stop it before the installed one needs them). |
| `Oraculo.swift` | The app: menu, ears, runner's keeper. |
| `PLAN-VOICE.md` | The voice plan of 2026-10-24: what the logs said, the five steps, the earbuds question. |
| `install.sh` | Builds the app (only when the Swift changed), refreshes her copies, writes the LaunchAgent, retires the old four, stops hand-started servers on the tools' ports, loads her, prints the state. `--rollback` brings the old four back; `--uninstall` removes her (logs kept). |
| `index.html` · `manifest.webmanifest` · `icon-180.png` | Her page: the slip, the ear (the button, first in the body), the wall as the tools slip. Links are built from the address the iPad used (`.local` or IP), so they always point back at the same Mac. |
| `icons/` · `make_icons.py` | The sigils (Alchemy set, chinnan, The Noun Project; register and attribution in `icons/README.md`) and the script that makes a tool's `icon-180.png`. |
| `old/` | The retired runner's files (iPadTools.swift, its install.sh, supervisor.py, tools.json, README) for the record. The retired ears: `../voice/OracleEars.swift`; the retired eye app: `../raio/cam/RaioEye.swift`. |

## The clock: jobs on a schedule (2026-10-27)

A bare zsh LaunchAgent cannot open Dropbox (the per-app Files-and-Folders gate: "resource deadlock avoided"), so borogodo's Monday crawl had not run since Oct 13. She can, so the runner grew a clock. Jobs live in tools.json's top-level **`schedules`** list, apart from `tools`, so the pages and the menu never draw them as tiles:

```json
{"id": "borogodo-crawl", "kind": "schedule", "of": "borogodo", "dir": "../borogodo", "cmd": ["/bin/zsh", "run.sh"], "at": "mon 07:00"}
```

`at` is a weekday and a local time, weekly. Once a minute the runner looks: a job whose latest slot has passed and that has not started since that slot runs now, in its `dir`, with the runner's PATH. A Mac asleep at 07:00 runs it at the next wake (launchd's way); asleep for three Mondays, it runs once. One job at a time, never twice for a slot: the start is written to `~/Library/Logs/oraculo/schedules.json` before the job begins, so a crash or a runner restart mid-run never runs it again (a restart leaves the job running to its end). A job seen for the first time waits for its next slot. Output: `~/Library/Logs/oraculo/<id>.log` (also `GET /log?id=`); start and end lines in the runner's log. `/status` carries them as `schedules`. Only weekly for now; a daily `at` is a small step when something needs it.

## Handed: what a session wants Edson to open (2026-10-23)

When a session hands Edson a link in its reply ("here it is: http://…:8822/band-bench/wiring-duo.html"), that link appears on the wall under **Strays**, beneath the server it lives on (one group per port: the server's row with its **stop**, then every link handed from it, newest first, each with a **forget**). A link on a tool's port groups under the tool; one whose server is gone groups under its bare port. Nothing is asked of the session: `hand_hook.py` is a Claude Code **Stop hook** for every session (in `~/.claude/settings.json`, beside the voice hook). It reads the last reply, finds every local URL with a port (`localhost`, `127.0.0.1`, the Mac's `.local` name, a LAN address), rewrites the host to the Mac's name, takes the label from a Markdown link when there is one or from the last path segment otherwise, and `POST`s each to the runner's `/hand`. The runner keeps the latest 30 in `~/Library/Logs/oraculo/hands.json` (so they survive a restart), bridges the port at once when it only listens on `127.0.0.1` (no 30 s wait), and carries them in `/status` as `hands`. **forget** drops one (`POST /forget?url=`). The wall's own address is never handed. The menu does not list them yet (that needs a rebuild of the app, which asks the three grants again).

## The ledger: every stray ever seen (2026-10-23)

The discipline (Edson, 2026-10-23): a stray that keeps coming back is a tool waiting for a name. So the runner keeps **`strays-ledger.json`** beside `tools.json`, in Dropbox: one entry per `dir:port` with the full command that started it, first and last seen, the distinct **days** it was up, how many links were **handed** from it and which paths. Written only when something is new. `GET /ledger` serves it newest first by first seen; **http://edsons-macbook-pro.local:8888/ledger.html** is the page (linked from the Strays heading on the wall).

Order, since 2026-10-24 (Edson): the ledger is newest first, by `first_seen`, each entry with the time it first appeared ("17:02" today, "Oct 23" otherwise); the days and handed columns stay, and a stray with many days is the one to turn into a tool. When one keeps coming back for weeks: give it a name and a sigil, a `server.py` or a `cmd`, and an entry in `tools.json`; the stray row disappears on its own.

## The strays, from the iPad (2026-10-23)

A stray is a server a session left running inside `0000 AI` that is not in `tools.json` (a `serve.sh`, a `python -m http.server`). The wall lists them under the plaques, and since 2026-10-23 every one of them is a link. Most of them listen on `127.0.0.1` only, which the iPad cannot reach; for those the runner opens a **bridge**: it listens on the Mac's own Wi-Fi address at the *same* port and copies the bytes both ways to `127.0.0.1:<port>`. So `http://edsons-macbook-pro.local:8822/` on the iPad is `http://localhost:8822/` on the Mac, byte for byte: same paths, same assets, no rewriting, nothing for the session to change. A bridge opens within 30 s of the stray appearing and closes when it goes (or when the stray is stopped from the wall). `/status` says, per stray, `"bind": "all" | "local"` and `"reach": "direct" | "bridge" | "none"`; the same `bind` is on every tool entry, and the wall links a service only when it can be reached (Voicebox stays on `127.0.0.1` on purpose: "mac only"). A server from outside `0000 AI` (FelixFlasher, Superset, Dropbox) is not a stray and is never bridged.

Order, since 2026-10-24 (Edson): the strays are newest first, on the slip's tools and on `wall.html`. Each stray in `/status` carries `since`, its process start time (`ps -o lstart`; the ledger's `first_seen` when ps gives none), shown in mono beside it ("17:02" today, "Oct 23" otherwise); a group with no server takes the time of its newest handed link. The plaques keep `tools.json`'s order.

## On the iPad

Every page serves on `0.0.0.0`, so the iPad reaches it at `http://edsons-macbook-pro.local:<port>`; the wall at :8888 lists them all. Open one in Safari, Share › **Add to Home Screen**: every page ships the Apple meta tags, a manifest and its sigil as `icon-180.png`. The Mac must be awake, on the same Wi-Fi (on power with the lid open it never sleeps; lid closed: Amphetamine › untick *Allow closed-display sleep*).

## Checks

```bash
curl -s localhost:8888/status | python3 -m json.tool | head -40     # access ok? every entry up?
launchctl list | grep edsonpavoni                                     # oraculo, felix-flasher (commercial, separate); borogodo's Monday is her clock now
cat ~/Library/Logs/oraculo/schedules.json                             # when each job on the clock last started
tail -f ~/Library/Logs/oraculo/oraculo.log ~/Library/Logs/oraculo/runner.log
```

## Next

- Every tool answers `/oraculo.json` with its own hue (the table above). Forno and raio first: they are the ones with machines.
- ~~A self-signed signing identity so rebuilds keep the grants.~~ Done 2026-10-24 (`Oraculo Signing`); confirmed on the next rebuild if no prompt appears.
- Screenshots (ClaudeShot's hotkey) come back as a feature of hers.
- ~~DtMF~~ built 2026-10-23 (`../dtmf`, on the wall; plan: `PLAN-DTMF.md`). Next for it: Tailscale, so the same page works from anywhere with a public certificate and the door goes away.
- ~~`borogodo` Monday crawl becomes a `schedule` kind if the runner grows a clock.~~ Done 2026-10-27: the runner has a clock (below) and `borogodo-crawl` is on it; the LaunchAgent is retired (`../borogodo/launchd/old/`).

## Motion (jeitinho, 2026-10-23)

The page carries the register of gestures from `studio/jeitinho/MOTION.md` through its `studio.css` and `motion.js` copies (refreshed by `python3 studio/jeitinho/transmute.py sync <this folder>`; never edited). **The one element of the wall: lit.** On arrival the lamps start dark and are lit one by one, 90 ms apart, red first, then yellow, green, blue, plain; a lamp whose tool changes state before its turn lights at once. Rows in the services and strays lists are matched by name, so they arrive and leave instead of being rebuilt. Its study, with every state playable without the machine: `studio/jeitinho/research/motion/studies/hub/`.
