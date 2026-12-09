#!/usr/bin/env python3
"""Cable outputs for trilha: a printed cap over n directly soldered cables. The size follows the pin count.

    python3 cable_output.py 3            # rule for one cap with 3 pins
    python3 cable_output.py 4 --rows 2   # 2 x 2
    python3 cable_output.py --cards 3 4  # (re)write library/cable-output-n3, cable-output-n4 (card.json with the box)
    python3 cable_output.py --family     # the whole family: in line n=1..12 and two rows (n=2,4..12 even) = 18 cards, each with a fallback box

A card is the FALLBACK BOX of one size. When cravado's real cap for that size exists, it drops into the card's folder (cap.stl / step) and
the card gets a "model" block like library/hubcap-gambiarra (rank "maker"); the box stays as the fallback. Nothing else changes: the board's
parts3d.map names the card, the footprint and the rule do not move.

geometry(n, rows)  ->  pads [(x, y)] (pin1.. row-major, y up), pegs [(x, y)], body (w, h), hang
Pure function of rule.json, so the cap in the tscircuit footprint, trilha's envelope (card box) and cravado's part list are one thing.
"""
import argparse, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULE = json.load(open(os.path.join(HERE, "rule.json")))


def geometry(n, rows=1, rule=None):
    r = rule or RULE
    cols = math.ceil(n / rows)
    pads = []
    for k in range(n):
        row, col = divmod(k, cols)
        pads.append((round((col - (cols - 1) / 2) * r["pitch"], 4), round(((rows - 1) / 2 - row) * r["row_pitch"], 4)))
    half = (cols - 1) * r["pitch"] / 2
    peg_x = half + r["peg_beyond_pad"]
    body_w = 2 * (peg_x + r["body_beyond_peg"])
    body_h = max(r["across_min"], (rows - 1) * r["row_pitch"] + r["across_margin"])
    if rows == 1 and body_w <= r.get("soft_max_body", 0) + 1e-9:   # short one-row caps take the SOFT beam, 6.8 wide (cravado 2026-11-05)
        body_h = max(body_h, r["across_soft"])
    return {"n": n, "rows": rows, "cols": cols, "pads": pads,
            "pegs": [(-round(peg_x, 4), 0.0), (round(peg_x, 4), 0.0)],
            "body": (round(body_w, 3), round(body_h, 3)), "hang": r["hang"]}


def card(n, rows=1):
    g = geometry(n, rows)
    tag = "n%d" % n if rows == 1 else "n%d-%drows" % (n, rows)
    w, h = g["body"]
    return {
        "id": "cable-output-" + tag,
        "name": "Cable output cap, %d pin%s%s (printed)" % (n, "" if n == 1 else "s", "" if rows == 1 else ", %d rows" % rows),
        "search": "", "photos": [], "pinout": [], "links": [],
        "facts": [
            ["what", "printed cap over %d directly soldered cables: the cable ends rise through %d holes (0.9, ring 2.0, pitch %.1f) and are soldered on the top copper; the cap holds them under the board" % (n, n, RULE["pitch"])],
            ["size", "%.1f x %.1f, hangs %.1f under the board; 2 pegs %.1f apart (hole %.1f)" % (w, h, RULE["hang"], 2 * g["pegs"][1][0], RULE["peg_hole"])],
            ["rule", "library/cable-output/rule.json: the size follows the pin count (trilha proposal, cravado designs the real part)"],
        ],
        "identity": {"maker": "ours (cravado to design)", "mpn": None, "lcsc": None,
                     "variant": "n=%d, rows=%d" % (n, rows), "match": {"mpn": [], "lcsc": [], "text": []}},
        "cravado": None,
        "_model": "fallback box only (trilha, rule.json). The real cap per size is cravado's (after the first test succeeds): drop cap.stl here and add a model block like library/hubcap-gambiarra/card.json",
        "box": {"w": {"v": w, "src": "rule", "who": "trilha", "at": "2026-11-05"},
                "h": {"v": h, "src": "rule", "who": "trilha", "at": "2026-11-05"},
                "z": {"v": RULE["hang"], "src": "rule", "who": "trilha", "at": "2026-11-05"}},
    }


def write_cards(specs):
    out = []
    for n, rows in specs:
        c = card(n, rows)
        d = os.path.join(os.path.dirname(HERE), c["id"])
        os.makedirs(d, exist_ok=True)
        json.dump(c, open(os.path.join(d, "card.json"), "w"), indent=1, ensure_ascii=False)
        out.append(c["id"])
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("n", nargs="*", type=int)
    ap.add_argument("--rows", type=int, default=1)
    ap.add_argument("--cards", action="store_true")
    ap.add_argument("--family", action="store_true")
    a = ap.parse_args(argv)
    if a.family:
        specs = [(n, 1) for n in range(1, 13)] + [(n, 2) for n in range(2, 13, 2)]
        print(" ".join(write_cards(specs)))
    elif a.cards:
        print(" ".join(write_cards([(n, a.rows) for n in a.n])))
    else:
        for n in a.n:
            print(json.dumps(geometry(n, a.rows)))


if __name__ == "__main__":
    main(sys.argv[1:])
