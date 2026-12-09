#!/usr/bin/env python3
"""
session.py — transcribe one or more loose recordings (a meeting, a working
session, a field recorder's WAVs) into one Markdown transcript.

transcribe.py is for WhatsApp exports. This is for everything else: files that
come straight off a DJI mic, a phone memo, a Zoom recorder. Several files are
treated as ONE session in the order given, and timecodes run continuously
across them.

Before Whisper hears anything, each file goes through prep():

  1. highpass 80 Hz        — field mics carry rumble (handling, HVAC, wind) that
                             inflates level without carrying any speech
  2. lowpass 8 kHz         — Whisper resamples to 16 kHz anyway; nothing above
                             8 kHz survives, so cut it before it feeds the gain
  3. afftdn                — gentle broadband denoise (room hiss, fans)
  4. dynaudnorm            — levels a near voice and a far voice toward each
                             other; the single biggest win on a two-person
                             recording with one mic
  5. loudnorm -16 LUFS     — sets the overall level; quiet recordings (-40 LUFS
                             is common on a clip-on mic across a table) are
                             where Whisper hallucinates and drops words
  6. 16 kHz mono PCM       — what Whisper consumes

Two files come out of prep per input:
  <name>.clean.wav   16 kHz mono — fed to Whisper, then deleted unless --keep-wav
  <name>.m4a         the same cleaned audio, AAC 64 kb/s mono — for listening
                     and archiving (~30 MB per hour instead of ~500 MB)

Usage:
  ~/.venvs/pt-transcriber/bin/python session.py A.WAV B.WAV C.WAV \\
      --out-dir "/path/to/folder" --title "Session name" \\
      --vocab "Orbital Temple, Gabi, Nima"

Output in --out-dir:
  TRANSCRIPT.md   one document, timecoded, with each file's section
  TRANSCRIPT.vtt  captions, continuous timecodes, to jump to any sentence
  <name>.m4a      the cleaned audio
  .cache/         one JSON per file; re-runs skip files already transcribed
"""

import argparse
import json
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path

DEFAULT_MODEL = "mlx-community/whisper-large-v3-mlx"

# The whole prep chain in one place, so it can be tuned and read.
PREP_FILTERS = ",".join([
    "highpass=f=80",
    "lowpass=f=8000",
    "afftdn=nf=-25",
    "dynaudnorm=f=250:g=15:p=0.9:m=20",
    "loudnorm=I=-16:TP=-1.5:LRA=11",
])


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"command failed: {' '.join(cmd)}\n{r.stderr[-2000:]}")
    return r.stdout


def duration_of(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nw=1:nk=1", str(path)])
    return float(out.strip())


def loudness_of(path: Path) -> str:
    """Integrated loudness, for the report. Cheap enough to run twice."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
                        "-af", "loudnorm=print_format=summary", "-f", "null", "-"],
                       capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Input Integrated" in line:
            return line.split(":", 1)[1].strip()
    return "?"


def prep(src: Path, out_dir: Path) -> tuple[Path, Path]:
    wav = out_dir / f"{src.stem}.clean.wav"
    m4a = out_dir / f"{src.stem}.m4a"
    if not wav.exists():
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
             "-af", PREP_FILTERS, "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le", str(wav)])
    if not m4a.exists():
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav),
             "-c:a", "aac", "-b:a", "64k", str(m4a)])
    return wav, m4a


def is_removable(path: Path) -> bool:
    """True for SD cards, the DJI receiver, USB drives: anything mounted under
    /Volumes/ that is not the Mac's own disk. The internal disk also appears
    there (as /Volumes/Macintosh HD), so compare devices, not names."""
    p = path.resolve()
    if not str(p).startswith("/Volumes/"):
        return False
    return p.stat().st_dev != Path("/").stat().st_dev


def flags_for(segments: list, seconds: float) -> list:
    """Same two failure modes transcribe.py guards against."""
    flags = []
    if segments:
        gap = seconds - segments[-1]["end"]
        if gap > 10:
            flags.append(f"transcript ends {gap:.0f}s before the audio does (possible truncation)")
        texts = [s["text"].strip() for s in segments]
        for i in range(len(texts) - 2):
            if texts[i] and texts[i] == texts[i + 1] == texts[i + 2]:
                flags.append(f"three identical segments at {tc(segments[i]['start'])} (possible loop)")
                break
    else:
        flags.append("no speech found")
    return flags


def tc(t: float, vtt: bool = False) -> str:
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    if vtt:
        return f"{int(h):02d}:{int(m):02d}:{s:06.3f}"
    return f"{int(h)}:{int(m):02d}:{int(s):02d}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="audio files, in session order")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--title", default="Session transcript")
    ap.add_argument("--language", default="pt", help="pt handles Portuguese with English mixed in")
    ap.add_argument("--vocab", default="", help="names and terms to bias Whisper toward, comma-separated")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--keep-wav", action="store_true", help="keep the 16 kHz clean WAVs")
    ap.add_argument("--force", action="store_true", help="re-transcribe even if cached")
    ap.add_argument("--keep-originals", action="store_true",
                    help="never delete source files (by default, originals on an SD card or "
                         "external drive are deleted once their cleaned .m4a is verified)")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    cache = out_dir / ".cache"
    cache.mkdir(parents=True, exist_ok=True)

    lead = {"pt": "Conversa em português do Brasil, com algumas palavras em inglês."}.get(
        args.language, "")
    prompt = f"{lead} {args.vocab}".strip() or None

    import mlx_whisper  # late import keeps --help fast

    # Read every source up front. Field recorders and SD cards unmount mid-run
    # (it happened on the first real session, 2026-09-27); a missing file found
    # 20 minutes in wastes the run. Fail now, before any work.
    missing = [f for f in args.files if not Path(f).exists()]
    if missing:
        sys.exit("not found (card unplugged?):\n  " + "\n  ".join(missing))
    staging = Path(tempfile.mkdtemp(prefix="session-"))
    removable = {Path(f).stem: Path(f) for f in args.files if is_removable(Path(f))}
    sources = []
    for f in map(Path, args.files):
        if (cache / f"{f.stem}.json").exists() and (out_dir / f"{f.stem}.m4a").exists() and not args.force:
            sources.append(f)  # done already; no need to read it again
            continue
        print(f"· {f.name}: copying off the source volume", flush=True)
        local = staging / f.name
        shutil.copy2(f, local)
        sources.append(local)

    parts = []
    for src in sources:
        cached = cache / f"{src.stem}.json"
        m4a = out_dir / f"{src.stem}.m4a"
        if cached.exists() and m4a.exists() and not args.force:
            # Done on an earlier run: everything needed is in the cache and the m4a.
            result = json.loads(cached.read_text())
            before = result.get("before", "?")
            after = result.get("after") or loudness_of(m4a)
            seconds = result.get("seconds") or duration_of(m4a)
        else:
            print(f"· {src.name}: prep", flush=True)
            before = loudness_of(src)
            wav, m4a = prep(src, out_dir)
            after = loudness_of(wav)
            seconds = duration_of(wav)
            print(f"· {src.name}: transcribing {seconds/60:.1f} min", flush=True)
            r = mlx_whisper.transcribe(
                str(wav), path_or_hf_repo=args.model, language=args.language,
                initial_prompt=prompt, condition_on_previous_text=False,
                word_timestamps=False, verbose=None)
            result = {"before": before, "after": after, "seconds": seconds,
                      "segments": [{"start": s["start"], "end": s["end"], "text": s["text"]}
                                   for s in r["segments"]]}
            cached.write_text(json.dumps(result, ensure_ascii=False, indent=1))
            if not args.keep_wav:
                wav.unlink(missing_ok=True)
        parts.append({"src": src, "m4a": m4a, "seconds": seconds, "before": before,
                      "after": after, "segments": result["segments"],
                      "flags": flags_for(result["segments"], seconds)})
    shutil.rmtree(staging, ignore_errors=True)

    # Markdown + VTT, with timecodes continuous across files.
    md = [f"# {args.title}", "",
          f"Machine transcript (Whisper `{args.model.split('/')[-1]}`, language `{args.language}`). "
          "**Nobody has listened against it yet.** Speakers are not separated: Whisper hears words, not voices. "
          "Check any number, date or name against the audio before quoting it.", "",
          "| # | Source | Starts at | Length | Loudness before → after | Cleaned audio |",
          "|---|---|---|---|---|---|"]
    offset = 0.0
    for i, p in enumerate(parts, 1):
        p["offset"] = offset
        md.append(f"| {i} | `{p['src'].name}` | {tc(offset)} | {tc(p['seconds'])} | "
                  f"{p['before']} → {p['after']} | `{p['m4a'].name}` |")
        offset += p["seconds"]
    md += ["", f"Audio prep: `{PREP_FILTERS}` → 16 kHz mono.", ""]

    vtt = ["WEBVTT", ""]
    for i, p in enumerate(parts, 1):
        md += ["---", "", f"## Part {i} · `{p['src'].name}` · starts {tc(p['offset'])}", ""]
        for f in p["flags"]:
            md += [f"> ⚠️ CHECK THIS AUDIO: {f}", ""]
        for s in p["segments"]:
            text = s["text"].strip()
            if not text:
                continue
            a, b = p["offset"] + s["start"], p["offset"] + s["end"]
            md.append(f"**[{tc(a)}]** {text}  ")
            vtt += [f"{tc(a, True)} --> {tc(b, True)}", text, ""]
        md.append("")

    (out_dir / "TRANSCRIPT.md").write_text("\n".join(md))
    (out_dir / "TRANSCRIPT.vtt").write_text("\n".join(vtt))
    print(f"✓ {out_dir / 'TRANSCRIPT.md'}")

    # Free the card: delete an original ONLY when it lives on removable media,
    # it has a transcript in the cache, and its cleaned .m4a is the same length.
    # Originals on the Mac's own disk are never touched.
    if not args.keep_originals:
        for p in parts:
            orig = removable.get(p["src"].stem)
            if not orig or not orig.exists():
                continue
            cached = cache / f"{orig.stem}.json"
            ok = cached.exists() and p["m4a"].exists() and \
                abs(duration_of(p["m4a"]) - duration_of(orig)) < 1.0
            if ok:
                orig.unlink()
                print(f"· deleted original from removable media: {orig}")
            else:
                print(f"· KEPT {orig}: could not verify its .m4a against it")


if __name__ == "__main__":
    main()
