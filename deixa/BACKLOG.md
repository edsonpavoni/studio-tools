# deixa · backlog

*What is open after the first night (2026-10-24 → 25). Done things leave this page; what was learned goes to `README.md`.*

## Next

- **Verify the automatic threshold on more phone-mic takes.** The 20:07 take (178 s) reported `floor=0.00 thr=0.12 max=0.90 open=76%`: the gate opened for three quarters of the take with the phone's own mic. Read `takes/log.txt` after each session; if `open` drops under ~50 % on a real read, raise `STEP` or add a hand threshold per script.
- **Older takes are not stabilized** (before 19:54, the stabilization wiring). `python3 server.py --stab takes/<script>/take-<stamp>.mp4` does one; a `stabilize all` in the script list sheet would do them from the phone.
- **The takes list on the phone is three names.** Give the ‹ sheet a real list: each take with its length, *transcribed*, *stabilized*, a play, and the transcription text folded under it.
- **Point the script session at the takes.** It already reads `takes/<script>/*.txt`; a `GET /take/text?name=` and a `/takes` with the transcription diffed against the script (what was skipped, what was added) would save it the reading.
- **Drop v0.** `https://edsons-macbook-pro.local:8894/` (pid in the script session's scratchpad) is still up; the brief says to point Edson away from it once the new page is proven. It is proven (17 takes). Kill it when Edson says so.
- **Disk.** `takes/` is in Dropbox at ~1 MB per second (1 GB on the first night). Decide: keep raw + stab, or keep only stab after a week; or move `takes/` out of Dropbox with a symlink.

## Later

- **Sigil.** *occult* was Edson's pick in a hurry (19:11); revisit with the Alchemy set open.
- **Motion.** The line is registered in `studio/jeitinho/MOTION.md`. The word above the panel fades; the sheets lift. Nothing else moves. The instrument's wider motion chapter is still on jeitinho's backlog.
- **A second script.** Everything is per script already (`takes/<script>/`); the list sheet orders by mtime. A `new script` act on the phone (name + an empty file) is one POST.
- **A camera on the Mac.** The server could also take the Mac's own camera for a desk read (Chrome, no certificate dance); same API.
- **Landscape takes.** The page is portrait (the manifest locks it). A landscape mode is CSS only; the lens ask already fits.
- **Teleprompter mirror hardware.** `mirror text` exists for a beam splitter; untested with glass.

## Not doing

- Speech recognition for the roll (fights MediaRecorder for the mic; the level gate is enough).
- A spoken slate (freezes the mic analyser on iOS).
- A portrait lens ask by default (the zoom bug).
