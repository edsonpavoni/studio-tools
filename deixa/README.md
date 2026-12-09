# deixa · the cue card under the lens

*deixa, in theatre, is the cue line. Built 2026-10-24 from `BRIEF.md` (the script session's brief) for the night of the 2nd round; organized for the long run the same night. Open work in `BACKLOG.md`.*

**Use when:** Edson films himself on the **iPhone front camera, with only the iPhone**. The script rolls just under the lens, the take travels to the Mac in 2-second slices while it is still being recorded, and when it ends the Mac transcribes it and stabilizes it, so a session can read what was really said and rewrite the script.

- Page: **https://edsons-macbook-pro.local:8884/** (HTTPS: the live camera needs a secure origin; the studio's one certificate, `studio/oraculo/certs`, already trusted on the phone through DtMF's door). Add it to the Home Screen.
- Always on under Oraculo (`studio/oraculo/tools.json`, id `deixa`, `scheme: https`, port 8884). Restart after a server change: `curl -X POST http://127.0.0.1:8888/restart?id=deixa`. By hand, for a test: `python3 server.py --port 8884`.
- Kind: instrument, nigredo, sigil *occult*. The one element: **the line**, the card's lower hairline (raio's, copied).

## The page

Camera full screen. The script in white Atkinson Hyperlegible Next, bold, straight on the picture over the top 45 %, close to the lens, in a 74 % column (a translucent band is a setting, off). Top-left circle ‹ = the script list and the takes on the Mac; top-right = settings. Right edge: the **voice** toggle, a thin rail that is both the threshold and the live mic level, a mic glyph under it. Above the floating panel one mono word says what the machine is doing (*paused*, *waiting for voice…*, *rolling*, *recording*, *sending 3/41*, *take 03 · 1:42 · on the Mac*). The panel: scroll ▷/❚❚, −, the speed (px/s), +, × to fold it. The bottom pill: the timer, the record disc (a red disc, a red square while recording: the only red), flip camera.

- **Voice scroll**: an AnalyserNode on the same stream the recorder uses; the text rolls at *speed* only while the level is above the threshold, with ~400 ms hangover. The threshold is **automatic**: the room's noise floor + 0.12 (≈7 dB). A drag on the rail makes it the hand's; a tap on the rail gives it back (*threshold: auto*). If the mic hears nothing 3 s into a take, the words roll anyway and the word says *mic silent · rolling* (warn). No speech recognition (it fights MediaRecorder for the mic).
- **Tap the text** to pause or resume; **drag** it to reposition.
- **The slate** (a setting, on): the tap starts the recorder at once, the screen shows *gravando*, one second later *go*, and only then the words roll. Silent: a spoken slate froze the mic analyser on iOS.
- **Takes**: `MediaRecorder.start(2000)`, mp4/avc1 on iOS at 8 Mb/s (~1 MB/s); each slice is POSTed in order with retry, so a take survives a dead tab. The blob is kept too: **keep** after a take opens the share sheet (→ Photos). If the Mac is unreachable the take is still recorded on the phone. **Wake lock** while open; flip is disabled while recording; leaving the page stops the take.
- **Settings**: text size, column width, band darkness, mirror text (beam splitter), the slate, camera fill/fit, the lens ask (diagnostic, below), and an **edit** box that saves the script (`POST /script`). Remembered on the phone (`localStorage deixa.set`, migrated by `S.v`).
- **The script comes back fresh**: when the page returns to the front it re-reads the script and says *script updated* if the file changed (the script session rewrites it live).

## Files

| | |
|---|---|
| `index.html` | the markup and the face (the page's own CSS; the reasons for each broken vow are comments beside it) |
| `deixa.js` | the instrument's logic, by section: state · settings · the script · the roll · the voice · the camera · the take · keep · the screen · first load |
| `server.py` | HTTPS on :8884; the API, the files and the orphan rule are in its docstring. CLI: `--stab <take.mp4>`, `--transcribe <take.mp4>`, `--adopt` |
| `studio.css`, `motion.js` | jeitinho's copies (`python3 studio/jeitinho/transmute.py sync studio/deixa`; never edited here) |
| `fonts/` | Atkinson Hyperlegible Next, OFL, variable 200–800 (`fonts/README.md`) |
| `manifest.webmanifest`, `icon-180.png` | the Home Screen app; the icon is made by `studio/oraculo/make_icons.py` (`occult.png → ../deixa/icon-180.png`) |
| `scripts/<id>.md` | the scripts, markdown: one spoken line per line, `# Title`, `#### 3` a block mark, `*subtitle*` alone on a line is meta (off the card), `**words**` weigh (aurum), a `---` line ends what the card shows. `nos-nao-vamos-esquecer.md` is the **script session's**; `.html` beside each is its reading page (jeitinho `render.py`) |
| `takes/<script>/take-<stamp>.mp4` | the takes, in Dropbox (~1 MB per second). Beside each: `.json` (ffprobe, chunks, secs, `stab`, `adopted`), `.txt` the transcription (mlx-whisper large-v3-turbo, `~/.venvs/pt-transcriber`), `-stab.mp4` the stabilized copy (ffmpeg vidstab, ~3× real time) |
| `takes/log.txt` | what the phone reported: `open`, `camera ok · ask= track= video= mime=`, `audio ctx= mic= peak=`, `take start`, `take end … voice= floor= thr= max= open=%`, errors |
| `reviews/` | the **script session's**: its reviews of the takes and the subtitles |
| `research/` | v0 (`v0-page-8894.html`) and the screenshot of its zoom bug |
| `BRIEF.md` | the brief this was built from (historic) · `BACKLOG.md` what is open |

## What was learned (2026-10-24)

- **The zoom bug.** v0 asked `1080×1920`. iOS hands the front camera's **landscape** sensor frame; asked for a portrait size it centre-crops that frame and scales it up, ~3× and soft. deixa asks **1920×1080** and lets CSS crop (`object-fit: cover`). The recording comes out 1920×1080 with rotation −90 (portrait on playback), uncropped. The settings sheet keeps the three asks and shows what the track delivered; every open lands in `takes/log.txt`.
- **The mic reads silence** if the AudioContext is made before `getUserMedia`: it takes 44.1 kHz and a 48 kHz mic feeds it nothing. Make it after, at the mic's sample rate (`listen()`).
- **A fixed threshold fails**: 0.35 worked with AirPods and never opened for the phone's mic at arm's length. Hence the automatic floor + step, and iOS's own gain control left on (`audio: true`).
- **speechSynthesis mid-take kills the analyser** on iOS (it changes the audio session). The slate is silent.
- **No stabilization from a web page.** Safari gives no handle on the camera's stabilization; the Mac stabilizes after the take. ffmpeg 8's libvidstab writes an unparseable `.trf` when `shakiness`/`accuracy` are set: the detect pass keeps its defaults.
- **A take whose tab dies** stays a `.part`. The server adopts it (every 5 min, or `--adopt`); MediaRecorder's fragmented mp4 plays without its last slice.
