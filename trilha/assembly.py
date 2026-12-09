#!/usr/bin/env python3
"""assembly.py — the assembly sheet of a board: where every polarised part goes, from the FINAL pad positions.

Why it exists: on 2026-11-05 a polarity answer was computed from footprint-local coordinates and a 470 uF
capacitor burst at first power-up. Every polarity statement here comes from netmap.extract(circuit, moves)
(the pads as drawn), and each one carries a landmark that does not depend on which face you look from
("nearer to the PD module by 3.5 mm").

usage:  assembly.py <board dir containing dist/index/{circuit.json,board.handroute}> [out.html]
Two views: PARTS FACE (the face the bodies sit on, as you hold the board to place parts: x mirrored)
and COPPER FACE (as drawn in trilha, where you solder).
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netmap

# polarised two-pin parts: comp -> (plus_pin, minus_pin, plus_word, minus_word, how to find the plus on the part)
POLAR = {
    "C_BULK": ("POS", "NEG", "+ (long leg)", "− (stripe side, short leg)", "electrolytic: the stripe marks the −"),
    "D_5V_R": ("K", "A", "K · band end (cathode)", "A · plain end (anode)", "diode: the dark band marks the cathode, K"),
    "U_PD": ("VOUT_P", "VOUT_N", "+ output", "− output", "the PD module's own + and − marks"),
}
# multi-pin modules whose pin ORDER matters: listed nearest to farthest from a landmark part, from the final pads
ORDER = {"U_CAN": ("U_PD", ["V3V3", "GND", "CAN_RX", "CAN_TX"], "the module's own list, top to bottom: 3.3V, GND, CAN RX, CAN TX; the chip faces UP")}
# parts added by hand on the bench, not in the netlist: (name, where, polarity rule, source)
ADDONS = [("C_RST (bench add-on)", "470 uF 25 V electrolytic across the XIAO C3's R (reset) button; Edson, 2026-11-06 13:49",
           "+ on the reset-pin side (the side that reads 3.3 V to GND with the board on; reported as the side nearer the board edge), - on the ground side. Check with the meter, not by position",
           "cures the cold-start stick: 6/6 up vs 1/9 (ss log); kept by Edson 14:14; not in circuit.json")]
NETCOL = {"GND": "#222", "VMOT": "#e23b3b", "CANH": "#ffb000", "CANL": "#33a8ff"}


def load(boarddir):
    g = os.path.join(boarddir, "dist", "index")
    h = json.load(open(os.path.join(g, "board.handroute")))
    bd = netmap.extract(os.path.join(g, "circuit.json"), moves=h.get("moves") or {},
                        board=h.get("board") or {}, faces=h.get("faces") or {})
    return h, bd


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def landmark(comp, bd, pplus, pminus, word="+"):
    """two landmarks, both independent of the viewing side: the nearby part the + pad faces, and the board end"""
    mid = ((pplus[0] + pminus[0]) / 2, (pplus[1] + pminus[1]) / 2)
    best = None
    for c in bd["comps"]:
        if c["name"] == comp:
            continue
        dp, dm = dist(pplus, (c["x"], c["y"])), dist(pminus, (c["x"], c["y"]))
        diff = dm - dp
        score = abs(diff) / max(dist(mid, (c["x"], c["y"])), 1.0)
        if abs(diff) >= 2.0 and (best is None or score > best[2]):
            best = (c["name"], diff, score)
    xs = [x for x, y in bd["outline"]]
    xl, xr = min(xs), max(xs)
    dx = pplus[0] - pminus[0]
    parts = []
    if best:
        parts.append("the %s hole is %s %s by %.1f mm" % (word, "nearer to" if best[1] > 0 else "farther from", best[0], abs(best[1])))
    if abs(dx) >= 2.0:
        parts.append("and it is the one toward the %s end of the board, the end with the XIAO being SW_R (the two holes are %.1f mm apart in x)" % ("SW_R" if dx > 0 else "SW_L", abs(dx)))
    return " ".join(parts) or "holes %.1f mm apart" % dist(pplus, pminus)


def render(boarddir):
    h, bd = load(boarddir)
    pads = {p["name"]: p for p in bd["pads"]}
    x0 = min(x for x, y in bd["outline"]) - 3
    x1 = max(x for x, y in bd["outline"]) + 3
    y0 = min(y for x, y in bd["outline"]) - 3
    y1 = max(y for x, y in bd["outline"]) + 3
    S = 10.0
    W, H = (x1 - x0) * S, (y1 - y0) * S

    def svg(mirror, title):
        def X(x):
            return round(((x1 - (x - x0)) if mirror else (x - x0)) * S, 1) if False else round((((x0 + x1) - x if mirror else x) - x0) * S, 1)

        def Y(y):
            return round((y1 - y) * S, 1)
        o = []
        o.append('<path d="M%s Z" fill="#c9b458" fill-opacity=".14" stroke="#c9b458" stroke-width="2"/>'
                 % " L".join("%s,%s" % (X(a), Y(b)) for a, b in bd["outline"]))
        for hl in bd["holes"]:
            try:
                d = hl.get("d") or hl.get("diameter")
                o.append('<circle cx="%s" cy="%s" r="%s" fill="#0b0b0b" stroke="#777"/>' % (X(hl["x"]), Y(hl["y"]), d * S / 2))
            except Exception:
                pass
        for c in bd["comps"]:   # body box from its pads
            cp = [p for p in bd["pads"] if p["name"].startswith(c["name"] + ".")]
            if not cp:
                continue
            xs = [X(p["x"]) for p in cp]
            ys = [Y(p["y"]) for p in cp]
            pad = 14
            o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="6" fill="none" stroke="#8a8a8a" stroke-dasharray="4 4"/>'
                     % (min(xs) - pad, min(ys) - pad, max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad))
            o.append('<text x="%s" y="%s" font-size="13" fill="#9a9a9a">%s</text>' % (min(xs) - pad, min(ys) - pad - 4, c["name"]))
        for p in bd["pads"]:
            cn = p["name"].split(".")[0]
            pin = p["name"].split(".")[1]
            col = NETCOL.get(p.get("net"), "#666")
            polar = POLAR.get(cn)
            r = p["d"] * S / 2
            o.append('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="#fff" stroke-opacity=".6"/>' % (X(p["x"]), Y(p["y"]), r, col))
            lab = pin
            if polar and pin == polar[0]:
                lab = "+" if cn != "D_5V_R" else "K"
            elif polar and pin == polar[1]:
                lab = "−" if cn != "D_5V_R" else "A"
            big = bool(polar and pin in polar[:2])
            o.append('<text x="%s" y="%s" text-anchor="middle" font-size="%s" font-weight="700" fill="#fff">%s</text>'
                     % (X(p["x"]), Y(p["y"]) + (6 if big else 4), 20 if big else 9, lab))
        return ('<h2>%s</h2><svg viewBox="0 0 %d %d" width="100%%" xmlns="http://www.w3.org/2000/svg" '
                'font-family="ui-monospace,Menlo,monospace">%s</svg>' % (title, W, H, "".join(o)))

    rows = []
    for comp, (pp, pm, pw, mw, how) in POLAR.items():
        a, b = pads.get("%s.%s" % (comp, pp)), pads.get("%s.%s" % (comp, pm))
        if not (a and b):
            continue
        rows.append('<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            comp, "%s at (%.2f, %.2f) on %s · %s at (%.2f, %.2f) on %s" % (
                pw.split(" ")[0], a["x"], a["y"], a["net"], mw.split(" ")[0], b["x"], b["y"], b["net"]),
            landmark(comp, bd, (a["x"], a["y"]), (b["x"], b["y"]), pw.split(" ")[0].replace("·", "")), how))
    for comp, (ref, pins, how) in ORDER.items():
        rp = next((c for c in bd["comps"] if c["name"] == ref), None)
        ps = [(pn, pads.get("%s.%s" % (comp, pn))) for pn in pins]
        if rp and all(p for _, p in ps):
            ps.sort(key=lambda t: dist((t[1]["x"], t[1]["y"]), (rp["x"], rp["y"])))
            rows.append('<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
                comp, " · ".join("%s (%.2f, %.2f)" % (n, p["x"], p["y"]) for n, p in ps),
                "pins in this order, from the one nearest to %s to the farthest: %s" % (ref, " → ".join(n for n, _ in ps)), how))
    for name, where, rule, why in ADDONS:
        rows.append('<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>' % (name, where, rule, why))
    css = ("body{background:#0b0b0b;color:#e8e0b0;font:15px/1.5 ui-monospace,Menlo,monospace;margin:0;padding:20px 16px}"
           "h1{font-size:18px;font-weight:400;letter-spacing:.08em}h2{font-size:14px;font-weight:400;color:#c9b458;margin:22px 0 6px}"
           "table{border-collapse:collapse}td{padding:6px 14px 6px 0;vertical-align:top;border-bottom:1px solid #222}p{color:#aaa;max-width:70ch}")
    doc = ('<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
           '<title>Assembly sheet</title><style>%s</style><h1>ASSEMBLY SHEET · polarised parts · from the final pads</h1>'
           '<p>Every + / − / band below is read from the pads as drawn (moves applied), never from the footprint. '
           'Check the landmark against the board in your hand before you solder, and check the part itself (stripe, band) last.</p>'
           '<table><tr><th align=left>part</th><th align=left>pads (board mm)</th><th align=left>landmark</th><th align=left>on the part</th></tr>%s</table>'
           '%s%s' % (css, "".join(rows),
                     svg(True, "PARTS FACE · the face the bodies sit on (x mirrored: this is how you hold the board to place parts)"),
                     svg(False, "COPPER FACE · as drawn in trilha, where you solder")))
    return doc


if __name__ == "__main__":
    bdir = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(bdir, "ASSEMBLY.html")
    open(out, "w").write(render(bdir))
    print("wrote", out)
