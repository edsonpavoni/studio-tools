"""Listening test: the same real Oracle lines, current Voicebox vs streamed. Writes WAVs + results.json; plays nothing."""
import json, os, random, re, sys, time, urllib.request
import numpy as np, soundfile as sf
from speaker_core import Speaker, SR, DATA

API = "http://127.0.0.1:17493"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")
LINES = [
    "Looking for the rated artwork ideas, honey.",
    "Done, honey. Kylie's note and the base print are crossed off, and Drum A is next.",
    "Your ideas page is ready, honey. It's like a cabinet of drawers, with the best ideas on top, filters, and a search.",
    "Yes, honey. Nothing more goes to her for now. Let her answer first, and give her room. When her reply comes, we work it out together with highstakes, and you decide what goes back.",
]
TAKES = 2


def sentences(t):
    return [s for s in re.split(r"(?<=[.!?])\s+", t.strip()) if s]


def call(path, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=120))


def voicebox(text, pid):
    """Exactly oracle_say.py's path: one /generate per sentence, poll until done."""
    t0 = time.perf_counter(); first = None; parts = []
    for s in sentences(text):
        g = call("/generate", {"profile_id": pid, "text": s, "language": "en", "engine": "qwen", "model_size": "0.6B"})
        while True:
            h = call(f"/history/{g['id']}")
            if h["status"] in ("completed", "failed"):
                break
            time.sleep(0.15)
        if h["status"] != "completed":
            continue
        p = h["audio_path"]; p = p if os.path.isabs(p) else os.path.join(DATA, p)
        a, sr = sf.read(p, dtype="float32")
        if first is None:
            first = time.perf_counter() - t0
        parts.append(a)
    return first, np.concatenate(parts)


def streamed(text, sp):
    t0 = time.perf_counter(); first = None; parts = []
    for s in sentences(text):
        for c in sp.chunks(s):
            if first is None:
                first = time.perf_counter() - t0
            parts.append(c)
    return first, np.concatenate(parts)


if __name__ == "__main__":
    pid = next(p["id"] for p in call("/profiles") if p["name"] == "Oracle")
    sp = Speaker()
    res = []
    for i, line in enumerate(LINES, 1):
        row = {"line": line, "takes": []}
        for k in range(1, TAKES + 1):
            for kind in ("voicebox", "streamed"):
                first, audio = voicebox(line, pid) if kind == "voicebox" else streamed(line, sp)
                f = f"L{i}-{kind}-{k}.wav"
                sf.write(os.path.join(OUT, f), audio, SR)
                row["takes"].append({"kind": kind, "take": k, "file": f, "first_audio_s": round(first, 2),
                                     "seconds": round(len(audio) / SR, 2)})
                print(i, kind, k, round(first, 2), flush=True)
        res.append(row)
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    print("done")
