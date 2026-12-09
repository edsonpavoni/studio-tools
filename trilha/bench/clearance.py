"""trilha-fast: the clearance a ghost actually keeps, so windowed routing can be compared with the full-board
route (did a window let a trace pass too close to something just outside it?).
  python bench/clearance.py <circuit.json as drawn> <ghost.json> [label]
Prints the smallest copper-to-copper gap (mm) between a trace and a pad of another net, and between traces of
different nets, plus how many fall under 0.25 mm (the 0.3 mm rule less a grid cell's rounding)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import netmap, verify
cj, gp = sys.argv[1], sys.argv[2]
bd = netmap.extract(cj)
g = json.load(open(gp))
w = g.get("width", 0.3)
st2net = {}
c = json.load(open(cj))
sp2net = {}
for e in c:
    if e.get("type") == "source_trace":
        for s in e.get("connected_source_port_ids", []):
            sp2net.setdefault(s, e["source_trace_id"])
strokes = [{"pts": t["pts"], "w": w, "id": t["source_trace_id"]} for t in g["traces"]]
pads = bd["pads"]
# a trace's net = the net of the pads it touches (by netmap's net name)
def pad_net(p): return p.get("net")
tnet = []
for s in strokes:
    ns = {pad_net(p) for p in pads if verify._stroke_pad_surf(s, p) <= 0.08 and pad_net(p)}
    tnet.append(ns)
tp, tt = [], []
for i, s in enumerate(strokes):
    for p in pads:
        if pad_net(p) in tnet[i] or not tnet[i]:
            continue
        tp.append(verify._stroke_pad_surf(s, p))
for i in range(len(strokes)):
    for j in range(i + 1, len(strokes)):
        if tnet[i] & tnet[j]:
            continue
        tt.append(verify._dist_strokes(strokes[i]["pts"], strokes[j]["pts"]) - w)
lab = sys.argv[3] if len(sys.argv) > 3 else gp
print(json.dumps({"label": lab, "traces": len(strokes), "min_trace_pad_mm": round(min(tp), 3) if tp else None,
                  "min_trace_trace_mm": round(min(tt), 3) if tt else None,
                  "under_0.25": sum(1 for x in tp + tt if x < 0.25)}))
