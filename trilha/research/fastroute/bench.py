#!/usr/bin/env python3
"""bench.py · KRT ghost vs fastroute vs Freerouting on one sandbox board (2026-11-04).

Every run is measured by measure.py on the board as drawn (never the router's own word).
Each config runs REPS times; the table gives the median wall time and every run's result.

  python3 bench.py <board-dir> [--reps 3] [--only krt,fastroute,freerouting] [--quick]

Writes results/<board>.jsonl (one line per run) beside this file. Router files are kept in
~/.local/share/trilha-fastroute/runs/bench/<board>/ (outside Dropbox).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FORK = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, FORK)
sys.path.insert(0, HERE)
import fastghost  # noqa: E402
import measure  # noqa: E402
import netmap  # noqa: E402

RUNS = os.path.expanduser("~/.local/share/trilha-fastroute/runs/bench")
NODE = shutil.which("node") or "/opt/homebrew/bin/node"


def krt(cj_path, drawing, tries, out_dir):
    """ghost.mjs exactly as server.make_ghost calls it: moved copy, keep-outs, no plane."""
    moves = drawing.get("moves") or {}
    cj = json.load(open(cj_path))
    netmap.apply_moves(cj, moves)
    os.makedirs(out_dir, exist_ok=True)
    tmp = os.path.join(out_dir, "circuit.json")
    json.dump(cj, open(tmp, "w"))
    out = os.path.join(out_dir, "ghost.json")
    cmd = [NODE, os.path.join(FORK, "ghost.mjs"), tmp, "--tries", str(tries), "--out", out]
    kos = netmap.extract(cj_path, moves=moves, board=drawing.get("board") or {})["keepouts"]
    if kos:
        kf = os.path.join(out_dir, "keepouts.json")
        json.dump(kos, open(kf, "w"))
        cmd += ["--keepouts", kf]
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1200)
    wall = time.time() - t0
    if r.returncode:
        raise RuntimeError(r.stderr[-400:])
    g = json.load(open(out))
    return {"wall": round(wall, 2), "router": g["secs"], "own_routed": g["routed"],
            "own_jumpers": len(g["jumpers"])}, out


def specctra(cj_path, drawing, engine, layers, out_dir, **kw):
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    t0 = time.time()
    g, m, ses = fastghost.route(cj_path, drawing, engine, layers, keep=out_dir, **kw)
    wall = time.time() - t0
    json.dump(g, open(os.path.join(out_dir, "ghost.json"), "w"))
    return {"wall": round(wall, 2), "router": g["router_secs"], "own_routed": g["routed"],
            "own_jumpers": len(g["jumpers"])}, os.path.join(out_dir, "board.ses")


def configs(quick=False):
    c = [("krt", "KRT ghost.mjs tries=1", dict(tries=1)),
         ("krt", "KRT ghost.mjs tries=3 (server default)", dict(tries=3))]
    for ms, th in ((1, 1), (1, 0), (4, 0), (8, 0)):
        c.append(("fastroute", "fastroute 1L multi-start=%d threads=%s max-time=30" % (ms, th or "all"),
                  dict(layers=1, multi_start=ms, threads=th, max_time=30)))
    for mt in (5, 10):
        c.append(("fastroute", "fastroute 1L multi-start=4 threads=all max-time=%d" % mt,
                  dict(layers=1, multi_start=4, threads=0, max_time=mt)))
    for v in (500, 1000, 2000):
        c.append(("fastroute", "fastroute 2L(J) via=%d multi-start=4 max-time=30" % v,
                  dict(layers=2, multi_start=4, threads=0, max_time=30, via_cost=v)))
    c.append(("freerouting", "Freerouting 2.5.0 1L", dict(layers=1, max_time=300)))
    for v in (500, 1000, 2000):
        c.append(("freerouting", "Freerouting 2.5.0 2L(J) via=%d" % v, dict(layers=2, max_time=300, via_cost=v)))
    return c


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--match", default="")
    a = ap.parse_args(argv)
    bd = os.path.abspath(a.board)
    name = os.path.basename(bd.rstrip("/"))
    cj = os.path.join(bd, "dist", "index", "circuit.json")
    dp = os.path.join(bd, "dist", "index", "board.handroute")
    drawing = json.load(open(dp)) if os.path.exists(dp) else {}
    assert not drawing.get("plane"), "the drawing still has a plane: GND is routed here"
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    res_path = os.path.join(HERE, "results", name + ".jsonl")
    only = set(a.only.split(",")) - {""}
    for k, (eng, label, kw) in enumerate(configs()):
        if only and eng not in only:
            continue
        if a.match and a.match not in label:
            continue
        for rep in range(a.reps):
            od = os.path.join(RUNS, name, "c%02d" % k, "r%d" % rep)
            try:
                if eng == "krt":
                    t, gpath = krt(cj, drawing, kw["tries"], od)
                    meas = measure.measure(cj, drawing, ghost_path=gpath)
                else:
                    t, ses = specctra(cj, drawing, eng, out_dir=od, **kw)
                    meas = measure.measure(cj, drawing, ses_path=ses)
                row = dict(board=name, engine=eng, label=label, rep=rep, ok=True, **t, **meas)
            except Exception as e:     # a run that fails is a result too
                row = dict(board=name, engine=eng, label=label, rep=rep, ok=False, error=str(e)[-500:])
            row["at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            open(res_path, "a").write(json.dumps(row, default=str) + "\n")
            print("%-55s r%d  %s" % (label, rep, {k_: row.get(k_) for k_ in (
                "wall", "router", "copper_pairs", "pairs", "jumpers_needed", "j_wires", "violations", "shorts", "keepout_hits", "error")}), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
