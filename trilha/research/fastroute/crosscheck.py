#!/usr/bin/env python3
"""crosscheck.py · feed a route to the UNMODIFIED research/ghost-krt/check.py, so the tables
do not rest on measure.py alone (which shares pad geometry with fastghost.py).
Writes <out>: the moved circuit.json + one pcb_trace per copper wire, then runs check.py.
  python3 crosscheck.py <circuit.json> <board.handroute> (--ses s | --ghost g) <out.circuit.json>"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FORK = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, FORK)
sys.path.insert(0, HERE)
import fastghost  # noqa: E402
import measure  # noqa: E402

a = sys.argv[1:]
cj_path, dr, kind, src, out = a[0], a[1], a[2], a[3], a[4]
d = json.load(open(dr)) if os.path.exists(dr) else {}
m = fastghost.board_model(cj_path, d)
cj = [e for e in m["cj"] if e["type"] != "pcb_trace"]
f, by = measure.label_by_stid(m["cj"])
if kind == "--ses":
    wires = [(w["net"], w["width"], w["pts"]) for w in fastghost.parse_ses(src)["wires"] if w["layer"] == fastghost.CU]
    stid = lambda lab: m["stid"][lab]
else:
    g = json.load(open(src))
    wires = [(t["source_trace_id"], 0.3, t["pts"]) for t in g["traces"]]
    # KRT may name a trace by a source_net_*: check.py maps only source_trace ids, so use
    # the net's representative source_trace (same net, by measure's labelling)
    lab_of = {}
    for t in by("source_trace"):
        ids = t.get("connected_source_port_ids", [])
        if ids:
            lab_of[t["source_trace_id"]] = f(("p", ids[0]))
    for n in by("source_net"):
        lab_of[n["source_net_id"]] = f(("n", n["source_net_id"]))
    rep = {}
    for sid, root in lab_of.items():
        if sid.startswith("source_trace"):
            rep.setdefault(root, sid)
    stid = lambda sid: rep[lab_of[sid.split("__")[0]]]
for k, (n, w, pts) in enumerate(wires):
    cj.append({"type": "pcb_trace", "pcb_trace_id": "x%d" % k, "connection_name": stid(n),
               "route": [{"route_type": "wire", "x": x, "y": y, "width": w, "layer": "top"} for x, y in pts]})
json.dump(cj, open(out, "w"))
print(subprocess.run([sys.executable, "-I", os.path.join(FORK, "research", "ghost-krt", "check.py"), out, os.path.basename(src)],
                     capture_output=True, text=True).stdout)
