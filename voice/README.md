# voice: MsCurator speaks in the Oracle voice

**Use when:** something should be heard in Edson's earphones. Only the MsCurator session speaks. Every other session sends its news to her (SendMessage), and she decides what is worth saying now, later or never.

**2026-10-25 02:50, nine silent hours.** The runner restarted Voicebox at 17:25 the day before while `oracle_say.py` was mid-sentence; its generator thread died on the refused connection, the player waited forever on its queue holding the lock, and every line after was dropped as stale after 90 s (Edson at 02:47: "I'm not hearing you"). Fixed in `oracle_say.py`: the generator always ends the queue (the error is logged, the rest of the line is said), a failed sentence is skipped, and a say process older than 15 minutes is ended by the next one before it waits. The stuck process was killed by hand at 02:48. Signs of this: `pgrep -fl oracle_say` shows a process hours old; `~/.cache/oracle_say.log` fills with `stale after 90s`.

## How it works
- **Voicebox** (open source, local) makes the speech. Built from source at 0.6.0 in `~/src/voicebox`, installed in `/Applications/Voicebox.app`. Its server runs headless as the service `voicebox` under Oraculo (`studio/oraculo/tools.json`) on `127.0.0.1:17493` (log `~/Library/Logs/oraculo/voicebox.log`; was LaunchAgent `com.edsonpavoni.voicebox-server` until 2026-10-22). The app is only needed to create or edit voices.
- **Voice:** profile **Oracle** in Voicebox, cloned from `oracle/source/oracleVoice_cut.mp4`, engine **Qwen 0.6B** (Edson's pick for quality). The noise-isolated versions sounded worse, so don't "clean" the sample.
- **`speak_hook.py`** is the Claude Code Stop hook (in `~/.claude/settings.json`). For MsCurator's session only (`661b586a-…`), it speaks the lines of her reply that start with 🔊.
- **`oracle_say.py "text"`** speaks any text as Oracle. It plays sentence by sentence while the next one generates, and a lock queues overlapping calls. Errors go to `~/.cache/oracle_say.log`. Since 2026-10-24 it never talks on top of Edson: while `~/.cache/oracle_ears_recording` exists (his mic is open) every sentence waits; a press while she talks cuts her off and drops the rest of that line; a line that waits more than 90 s for the lock is dropped.
- **The ear** (since 2026-10-24 16:30): the button bottom right of her page, http://edsons-macbook-pro.local:8888, her sigil on it. Press, speak, press again; the ring counts the seconds and the sound stands around it as a wave, "heard" in green when the line reached her. On **https://edsons-macbook-pro.local:8889** the device in hand records with its own mic (the iPhone with its AirPods, the iPad); on the Mac, localhost works too. The AirPods presses are off (`studio/oraculo/ears.json` `airpods: false`). Details: `../oraculo/README.md` › The ear.
- **The ears** (inside Oraculo since 2026-10-22: `studio/oraculo/Oraculo.swift`; `OracleEars.swift` here is the retired original): how Edson talks to her. AirPods **single press** = start/stop recording (Mac's built-in mic, so AirPods sound stays full quality; Tink = recording, Purr every 30 s = still open, Pop = stopped, Glass = the line reached her, Basso = it did not, Funk = cancelled), **double** = play/pause music, **triple** = next track. Since 2026-10-24 only the stem press counts (macOS's ear-detection `pause`/`play` are ignored), a take with no voice in 25 s is cancelled, 45 s of silence after voice sends; the numbers live in `../oraculo/ears.json` (`../oraculo/PLAN-VOICE.md`). It holds macOS "Now Playing" with silent audio; that is the only way AirPods presses reach an app on this macOS (Hammerspoon never sees them). While music plays, the music app owns the presses. Log `~/.cache/oracle_ears.log`.
- **`ears_transcribe.py`** transcribes each recording (mlx-whisper large-v3, local). It appends one line to `~/.cache/oracle_inbox.txt`, which is the append-only log, and **posts the same `[voice HH:MM] ...` line straight into the running session named `oracle`** (falling back to her session id) through its inbox socket. No Monitor is needed (since Oct 20). If she isn't running, the line stays in the file and `~/.cache/oracle_ears.log` says so.

Speed: about 2 s before the first word, then real time. The first line after a restart takes about 25 s while the model loads.
Restart the server: `curl -X POST 'localhost:8888/restart?id=voicebox'` (or Oraculo › Restart the runner).

## Folders
| Folder | What |
|---|---|
| `oracle/source/` | Edson's recordings of the voice + `transcript.rtf` |
| `oracle/tests/` | Listening tests from 2026-10-19: 1 designed voices, 2 engines, 3 everyday lines, 4 clean samples. Each has an `index.html` player, served at http://localhost:8870/oracle/tests/ |

## When a press plays something else
Any app that plays sound becomes macOS "Now Playing" and grabs the AirPods presses until Oraculo's ears take them back (every 3 s). To find the app: `pmset -g assertions | grep -i "playing audio"`. On 2026-10-19 it was a web page in a Superset browser pane playing an ad.
- **`tools/chat/`**: the conversation page, http://localhost:8891 (`tools/chat/serve.sh`). Just Edson and the Oracle: voice lines, typed lines, every 🔊 line, her replies. No monitors, no session reports. Added Oct 20.
