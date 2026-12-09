#!/usr/bin/env python3
"""png.py · a quick look at a ghost (stdlib only): pads grey, copper traces coloured by net,
jumpers/jumper-layer wires red. For checking with the eye that a measured route is a route.
  python3 png.py <circuit.json> <board.handroute> (--ses s | --ghost g) out.png [--px 10]"""
import json
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import fastghost  # noqa: E402


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cj"); ap.add_argument("drawing"); ap.add_argument("out")
    ap.add_argument("--ses"); ap.add_argument("--ghost"); ap.add_argument("--px", type=float, default=10)
    a = ap.parse_args(argv)
    d = json.load(open(a.drawing)) if os.path.exists(a.drawing) else {}
    m = fastghost.board_model(a.cj, d)
    xs = [p[0] for p in m["outline"]] + [p["x"] for p in m["pads"]]
    ys = [p[1] for p in m["outline"]] + [p["y"] for p in m["pads"]]
    x0, x1, y0, y1 = min(xs) - 2, max(xs) + 2, min(ys) - 2, max(ys) + 2
    S = a.px
    W, H = int((x1 - x0) * S), int((y1 - y0) * S)
    img = bytearray(b"\x10\x10\x14" * W * H)

    def put(x, y, c):
        i, j = int((x - x0) * S), int((y1 - y) * S)
        if 0 <= i < W and 0 <= j < H:
            img[(j * W + i) * 3:(j * W + i) * 3 + 3] = bytes(c)

    def disc(x, y, r, c):
        n = int(r * S) + 1
        for di in range(-n, n + 1):
            for dj in range(-n, n + 1):
                if di * di + dj * dj <= (r * S) ** 2:
                    put(x + di / S, y + dj / S, c)

    def line(a_, b_, w, c):
        L = max(abs(b_[0] - a_[0]), abs(b_[1] - a_[1])) * S * 2 + 1
        for k in range(int(L) + 1):
            t = k / L
            disc(a_[0] + t * (b_[0] - a_[0]), a_[1] + t * (b_[1] - a_[1]), w / 2, c)

    for p, q in zip(m["outline"], m["outline"][1:] + m["outline"][:1]):
        line(p, q, 0.2, (90, 90, 110))
    for p in m["pads"]:
        g = p["geom"]
        if g[0] == "c":
            disc(g[1], g[2], g[3], (120, 120, 120))
        else:
            for i in range(int(g[3] * S) + 1):
                for j in range(int(g[4] * S) + 1):
                    put(g[1] - g[3] / 2 + i / S, g[2] - g[4] / 2 + j / S, (120, 120, 120))
    pal = [(80, 200, 255), (120, 255, 120), (255, 210, 80), (255, 120, 220), (170, 140, 255), (80, 255, 210), (255, 160, 90)]
    nets = sorted(m["nets"])
    col = {n: pal[i % len(pal)] for i, n in enumerate(nets)}
    if a.ses:
        s = fastghost.parse_ses(a.ses)
        for w in s["wires"]:
            c = col.get(w["net"], (255, 255, 255)) if w["layer"] == fastghost.CU else (255, 60, 60)
            for p, q in zip(w["pts"], w["pts"][1:]):
                line(p, q, w["width"] if w["layer"] == fastghost.CU else 0.15, c)
        for v in s["vias"]:
            disc(v["x"], v["y"], 0.5, (255, 60, 60))
    if a.ghost:
        g = json.load(open(a.ghost))
        for i, t in enumerate(g["traces"]):
            for p, q in zip(t["pts"], t["pts"][1:]):
                line(p, q, 0.3, pal[hash(t["source_trace_id"]) % len(pal)])
        for j in g["jumpers"]:
            line(j["a"], j["b"], 0.12, (255, 60, 60))
    raw = b"".join(b"\x00" + bytes(img[r * W * 3:(r + 1) * W * 3]) for r in range(H))
    chunk = lambda t, d_: struct.pack(">I", len(d_)) + t + d_ + struct.pack(">I", zlib.crc32(t + d_) & 0xffffffff)
    open(a.out, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
                            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    print(a.out, W, H)


if __name__ == "__main__":
    main(sys.argv[1:])
