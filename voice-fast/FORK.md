# voice-fast · the Oracle voice, streamed (fork, 2026-11-10)

Built beside the live voice by the responsable session (backlog O26, report `system/optimize/research/2026-11-10-faster-oracle-voice.md`). **Nothing live is changed:** `studio/voice/oracle_say.py`, Oraculo's `tools.json`, Voicebox, its venv and its database are untouched (the venv is used read-only, the database opened read-only).

- `speaker_core.py`: same model (Qwen3-TTS 0.6B bf16, mlx-audio 0.4.1), same full 30 s reference + exact transcript; model + reference loaded once; `stream=True` every 0.32 s; speaker embedding cast to bf16; runaway cap 0.15 s/char + 2 s.
- `render_test.py`: the blind ear test (4 real lines, 2 takes each, current Voicebox path vs streamed). Run with `~/src/voicebox/backend/venv/bin/python render_test.py`. Page: http://edsons-macbook-pro.local:8893/research/oracle-listen/
- Measured in the test (live Voicebox sharing the GPU): first sound **~0.5 s** streamed vs **3.1–4.4 s** today (first take of each warmer: 7.6 / 15 s).

## Phase 2 (only after Edson's ear verdict, and with the owner of studio/voice + Oraculo)
1. A long-running speaker service under Oraculo's runner (holds the model warm), called by `oracle_say.py`.
2. **Cut-off on a press must keep working.** Today Oraculo stops her with `pkill -x afplay` (`Oraculo.swift` ~l.223) and `oracle_say.py` sees afplay's non-zero exit. A streamed player is not afplay: it must also stop when `~/.cache/oracle_ears_recording` appears (check between chunks), or Oraculo's hush must learn the new player.
3. **Fallback:** if the speaker is down, `oracle_say.py` falls back to Voicebox `/generate` (no repeat of the nine silent hours).
4. Keep the lock, the 90 s stale rule and the "never on top of him" wait exactly as they are.
5. Shorter reference (8 s, ~0.15–0.2 s first sound) only if Edson approves it by ear, with a transcript cut to match the audio exactly.

## Live since 2026-11-10 21:14 (Edson: "both are great", "yes, you can implement")
- Service `voice-fast` in `studio/oraculo/tools.json` (port 17495, log `~/Library/Logs/oraculo/voice-fast.log`); backup `tools.json.bak-2026-11-10`.
- `studio/voice/oracle_say.py` → `say_fast()` first (ffplay from the stream, press = kill player + drop the rest, logged as before); falls back to the old Voicebox path if the speaker is not healthy. Backup `oracle_say.py.bak-2026-11-10`.
- Undo: copy both backups back (the runner stops voice-fast when its entry leaves tools.json).
- Memory cost: a second copy of the 0.6B model (~2 GB) beside Voicebox's.
