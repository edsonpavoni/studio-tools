#!/usr/bin/env python3
"""espia: forno peeks at every camera frame so the session does not have to (Edson, 2026-10-22).

The watch takes a frame every 5 min for the board. espia decides which ones the session must look at:
  start     the first 15 min of printing (most failures are first-layer adhesion: watch/RESEARCH.md)
  change    a sudden big change on the bed (a part knocked loose, a blob, spaghetti spreading)
  texture   a jump in fine edges on the bed (spaghetti is many thin strands)
  heartbeat 30 min since the session last looked, so it is never blind for long
  end       the end photo
Everything else is saved for the board and stays quiet. The printer's own AI (spaghetti, first layer,
pause on failure) and its HMS errors, runout and pauses wake the session at once, separately, in p2s.py watch.

Thresholds come from 11 watched prints (2026-10-20 to 22): normal frame-to-frame change 0-0.24, edge jump < 0.03.

  ~/.venvs/dfm/bin/python watch/espia.py replay snaps/watch_*     how it would have woken on past prints
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

W, H = 320, 180
TOP = 54                 # rows above ~30 % of the frame are the gantry and the toolhead body: not the bed
CHANGE_PX = 35           # grey-level step that counts as a changed pixel
CHANGE_WAKE = 0.30       # share of the bed region changed since the last frame
TEXTURE_WAKE = 0.03      # rise in the share of edge pixels since the last frame
START_MIN, HEARTBEAT_MIN = 15, 30


def grey(path):
    return np.asarray(Image.open(path).convert("L").resize((W, H)), dtype=np.float32)[TOP:]


def edges(a):
    return float((((np.abs(np.diff(a, axis=1))[:-1, :] + np.abs(np.diff(a, axis=0))[:, :-1])) > 40).mean())


def score(path, prev=None):
    """→ {change, texture, edges}; change/texture are None for the first frame"""
    a = grey(path)
    out = {"edges": round(edges(a), 4), "change": None, "texture": None}
    if prev is not None:
        b = grey(prev)
        out["change"] = round(float((np.abs(a - b) > CHANGE_PX).mean()), 4)
        out["texture"] = round(out["edges"] - edges(b), 4)
    return out


def decide(s, printing_min, since_look_min):
    """→ reason to wake the session, or None"""
    if printing_min is not None and printing_min <= START_MIN:
        return "start"
    if s["change"] is not None and s["change"] > CHANGE_WAKE:
        return f"change {s['change']:.2f}"
    if s["texture"] is not None and s["texture"] > TEXTURE_WAKE:
        return f"texture +{s['texture']:.3f}"
    if since_look_min >= HEARTBEAT_MIN:
        return "heartbeat"
    return None


def small(path):
    """a 960 px copy for the session to look at (a third of the cost of the full frame); the board keeps the full one"""
    out = Path(path).with_name(Path(path).stem + "_look.jpg")
    im = Image.open(path)
    im.thumbnail((960, 540))
    im.save(out, quality=82)
    return out


def replay(dirs):
    for d in dirs:
        fs = sorted(Path(d).glob("*_layer*.jpg"), key=lambda p: p.stat().st_mtime)
        fs = [f for f in fs if not f.stem.endswith("_look")]
        if len(fs) < 2:
            continue
        prev, t0, last, woke = None, fs[0].stat().st_mtime, None, []
        for f in fs:
            t = f.stat().st_mtime
            s = score(f, prev)
            why = decide(s, (t - t0) / 60, (t - last) / 60 if last else 1e9)
            if why:
                woke.append(f"{f.stem[:5]} {why}")
                last = t
            prev = f
        print(f"{Path(d).name}: {len(woke)} of {len(fs)} frames → " + " · ".join(woke))


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "replay":
        replay(sys.argv[2:])
    else:
        print(__doc__)
