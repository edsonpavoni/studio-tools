# studio-tools: notes for the AI that installs these

These are the tools of Edson Pavoni's studio in Brooklyn, published as they are used, not as a product. Each folder is
one tool. They were written by Claude Code sessions for one Mac (Apple Silicon, macOS 26) and one iPad on the same
Wi-Fi. Expect to adapt them. Nothing here is plug and play, and nothing is supported.

## What you will need to change

- **Paths.** Many files hardcode `/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/…`, which is the root of
  Edson's working folder (this repo is its `studio/` folder). Search for `/Users/edsonpavoni` and `0000 AI`. Point them
  at your own root.
- **Hostname.** Links use `http://edsons-macbook-pro.local:<port>` so the iPad can reach the Mac by name. Use your own
  Mac's `.local` name (System Settings › General › Sharing).
- **Certificates.** Tools answer http and https on the same port (iPhone camera and mic need https). The certificate
  is not in the repo. Make your own with `mkcert`, for your hostname and LAN IP, and put `cert.pem` + `key.pem` in
  `oraculo/certs/` (see `oraculo/both.py`, the TLS mixin every server uses).
- **Secrets** live outside the repo, in `system/secrets/` beside `studio/`: `bambu-p2s.env` for the printer
  (`BAMBU_IP`, `BAMBU_SERIAL`, `BAMBU_ACCESS_CODE`) and an optional `firecrawl.txt` for borogodo.
- **Fonts are not included.** They are licensed. Pages fall back to system fonts; use free ones if you want a face.
- **Data folders are deliberately absent**: drawings, photos, takes, runs, projects, logs, the book, the idea catalog.
  A tool that expects one creates it, or wants an empty folder.

## The pieces that everything else stands on

- **oraculo/** is the caretaker. `Oraculo.swift` builds a menu-bar app; `install.sh` makes the LaunchAgent; the
  runner `supervisor.py` reads `tools.json` (the registry: id, port, folder, command) and keeps every tool alive. The
  wall/home page is on :8888. On macOS a bare launchd script cannot read files inside Dropbox, which is why the
  runner lives inside an app bundle. You can skip Oraculo and start each tool's `serve.sh` / `server.py` by hand.
- **jeitinho/** is the shared design system: `studio.css` + `motion.js`. Each tool keeps a generated copy beside its
  page (`python3 jeitinho/transmute.py sync <tool folder>`). `render.py` turns markdown into reading pages (needs
  `pandoc`). `VOWS.md` is the one-screen rule set.
- Most servers are Python 3 standard library. Exceptions are listed below.

## The tools

| folder | port | what it is | needs beyond Python stdlib |
|---|---|---|---|
| `rascunho/` (rabisco) | 8880 | iPad pencil-on-graphite sheet; a drawing goes to a Claude Code session by name, and a session can put a picture under the pencil | iPad Safari |
| `trilha/` | 8481 | PCB tool: tscircuit source → hand/auto routing on the iPad → jobs for the laser (raio) | node (`npm install`), tscircuit; `fastroute` binary not included (GPL, get it from its source) |
| `cravado/` | 8874 | the CAD gate: measured studio parts, assemblies, proof of fit before fabrication | three.js (vendored) |
| `capitu/` | 8885 | simulation bench: an artwork's motion computed and tuned by hand, sims beside the project | |
| `raio/` | 8877 | laser software for a ComMarker B6 MOPA (LMC/JCZ board), replacing LightBurn; `cam/` is the camera view (:8878) | `requirements.txt` (pyusb …); the lens `.cor` file is machine-specific and not included |
| `equipment/tools/p2s/` (forno) | 8871 | Bambu Lab P2S from Claude Code: slice, plate photo, wait for a go, start, watch | `requirements.txt` (paho-mqtt …), Bambu Studio / Orca CLI |
| `equipment/tools/p2s/dfm/ninhada/` | 8876 | page for generative-design litters (the engines stayed private) | |
| `biscoito/` | 8801 | rate and pick photos of the works into named selections; never writes a source photo | macOS `sips` |
| `borogodo/` | 8802 | weekly grant-call crawler + digest; Claude does the judging. Write your own `PROFILE.md` and `watch.yaml` | Crawl4AI (headless Chromium) |
| `dtmf/` | 8881 | iPhone shutter for an agent: tap = photo, hold = clip, sent to a Claude session; a searchable library | https cert, ffmpeg |
| `deixa/` | 8884 | iPhone teleprompter-recorder: the script rolls under the lens, takes stream to the Mac and get transcribed | https cert, ffmpeg, whisper.cpp |
| `estalo/` | 8895 | a drawer of artwork ideas, one line each, a tap opens the card (catalog not included) | |
| `voice/` | | the agents' voice: `oracle_say.py` speaks a line through a local TTS; `OracleEars.swift` + `ears_transcribe.py` listen | Voicebox app (:17493), whisper.cpp |
| `voice-fast/` | 17495 | streamed version of the same voice (~0.3 s to first sound), Qwen3-TTS on mlx-audio | the Voicebox venv, Apple GPU; bring your own reference voice |
| `PT-Transcriber/` | | Portuguese transcription of WhatsApp exports and loose recordings, speaker names from the chat log | MLX whisper (venv in its README) |
| `heic2jpg/` | | iPhone HEIC → JPG with `sips` | |

Each folder's `README.md` is the real documentation; start there. Many READMEs talk about Edson, his sessions
("MsCurator", "the oracle session") and his artworks: read those as examples of use, not requirements.

## Claude Code wiring

Several tools assume Claude Code sessions on the same Mac: slash commands (`/rascunho`, `/print`, `/borogodo`, …)
live in Edson's `.claude/commands/`, which is not in this repo; each tool's README says what its command does, so
your AI can write its own. Pages hand work to sessions by name through small local endpoints (see `rascunho/server.py`
and `dtmf/server.py`).

## Licence and credits

MIT for the whole repo (`LICENSE`), Edson Pavoni, 2026. Vendored libraries keep their own licences (three.js and its
loaders, uvc-util, the GPL `fastroute`, which is not included).

The interface glyphs in `oraculo/icons/` and every tool's `icon-180.png` / `sigil.png` drawn from them are from the
*Alchemy* collection by **chinnan** on The Noun Project (https://thenounproject.com/browse/collection-icon/alchemy-18255/),
used under CC BY 3.0. Keep this credit if you keep the icons: "Icons by chinnan from Noun Project (CC BY 3.0)".
