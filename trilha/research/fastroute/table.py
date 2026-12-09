#!/usr/bin/env python3
"""table.py · results/<board>.jsonl -> the markdown table in FORK.md (median wall time of the
reps; quality columns show every distinct result of the reps, "a/b" when they differ)."""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def fmt(vals):
    u = []
    for v in vals:
        if v not in u:
            u.append(v)
    return "/".join(str(x) for x in u)


def main(board):
    rows = [json.loads(l) for l in open(os.path.join(HERE, "results", board + ".jsonl"))]
    by = collections.OrderedDict()
    for r in rows:
        by.setdefault(r["label"], []).append(r)
    print("| engine / settings | runs | wall s (median) | router s (median) | pairs on copper | jumpers (copper islands - 1) | jumper-layer wires (bends) | violations < 0.3 mm | shorts | keep-out hits | min width |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for label, rs in by.items():
        ok = [r for r in rs if r.get("ok")]
        if not ok:
            print("| %s | %d | failed: %s | | | | | | | | |" % (label, len(rs), rs[-1].get("error", "")[:120].replace("|", "/").replace("\n", " ")))
            continue
        pairs = ok[0]["pairs"]
        jw = fmt(["%d (%d)" % (r["j_wires"], r["j_bends"]) for r in ok]) if any(r["j_wires"] for r in ok) or "2L" in label else "–"
        print("| %s | %d | %.2f | %.2f | %s / %d | %s | %s | %s | %s | %s | %s |" % (
            label, len(ok), statistics.median(r["wall"] for r in ok), statistics.median(float(r["router"]) for r in ok),
            fmt([r["copper_pairs"] for r in ok]), pairs, fmt([r["jumpers_needed"] for r in ok]), jw,
            fmt([r["violations"] for r in ok]), fmt([r["shorts"] for r in ok]), fmt([r["keepout_hits"] for r in ok]),
            fmt([r["min_width"] for r in ok])))


if __name__ == "__main__":
    main(sys.argv[1])
