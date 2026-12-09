#!/usr/bin/env python3
"""Measure a tscircuit circuit.json route: nets complete, widths, clearances, layers, jumpers.
Usage: python3 -I check.py circuit.json [label]"""
import json, sys, math, collections

path = sys.argv[1]
label = sys.argv[2] if len(sys.argv) > 2 else path
d = json.load(open(path))
by = collections.defaultdict(list)
for e in d:
    by[e['type']].append(e)

# ---- nets: union-find over source ports via source_traces / source_nets
par = {}
def find(a):
    par.setdefault(a, a)
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
def union(a, b): par[find(a)] = find(b)
for st in by['source_trace']:
    ids = list(st.get('connected_source_port_ids', [])) + list(st.get('connected_source_net_ids', []))
    for i in ids[1:]: union(ids[0], i)
for ic in by['source_component_internal_connection']:
    ids = ic.get('source_port_ids', [])
    for i in ids[1:]: union(ids[0], i)
port_src = {p['pcb_port_id']: p.get('source_port_id') for p in by['pcb_port']}
net_ports = collections.defaultdict(list)
for pp, sp in port_src.items():
    if sp and sp in par: net_ports[find(sp)].append(pp)
nets = {k: v for k, v in net_ports.items() if len(v) >= 2}
port_net = {p: k for k, v in nets.items() for p in v}
netname = {}
for sn in by['source_net']:
    if sn['source_net_id'] in par: netname[find(sn['source_net_id'])] = sn['name']

# ---- pads as polygons/circles
def pad_geom(p):
    s = p.get('shape')
    x, y = p['x'], p['y']
    if s in ('circle',):
        return ('c', x, y, p['radius'])
    if s == 'pill' or s == 'rotated_pill':
        w, h = p['width'], p['height']; r = min(w, h) / 2
        rot = math.radians(p.get('ccw_rotation', 0) or 0)
        L = max(w, h) / 2 - r
        ux, uy = (math.cos(rot), math.sin(rot)) if w >= h else (-math.sin(rot), math.cos(rot))
        return ('cap', x - ux * L, y - uy * L, x + ux * L, y + uy * L, r)
    if s == 'polygon':
        return ('poly', [(q['x'], q['y']) for q in p['points']])
    w, h = p.get('width', 0), p.get('height', 0)
    rot = math.radians(p.get('ccw_rotation', 0) or 0)
    c, sn = math.cos(rot), math.sin(rot)
    pts = []
    for dx, dy in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)):
        pts.append((x + dx * c - dy * sn, y + dx * sn + dy * c))
    return ('poly', pts)

def seg_seg(a, b, c, d_):
    def pt_seg(p, a, b):
        ax, ay = a; bx, by_ = b; px, py = p
        dx, dy = bx - ax, by_ - ay
        L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
        return math.hypot(px - ax - t * dx, py - ay - t * dy)
    def ccw(A, B, C): return (C[1]-A[1])*(B[0]-A[0]) - (B[1]-A[1])*(C[0]-A[0])
    d1, d2, d3, d4 = ccw(a, b, c), ccw(a, b, d_), ccw(c, d_, a), ccw(c, d_, b)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) and d1*d2 != 0 and d3*d4 != 0:
        return 0.0
    return min(pt_seg(a, c, d_), pt_seg(b, c, d_), pt_seg(c, a, b), pt_seg(d_, a, b))

def inside(pt, poly):
    x, y = pt; n = len(poly); ins = False
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1) % n]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1) + x1: ins = not ins
    return ins

def seg_pad(a, b, g):
    """edge distance from segment centreline to pad copper"""
    if g[0] == 'c':
        return max(0, seg_seg(a, b, (g[1], g[2]), (g[1], g[2])) - g[3])
    if g[0] == 'cap':
        return max(0, seg_seg(a, b, (g[1], g[2]), (g[3], g[4])) - g[5])
    poly = g[1]
    if inside(a, poly) or inside(b, poly): return 0.0
    return min(seg_seg(a, b, poly[i], poly[(i+1) % len(poly)]) for i in range(len(poly)))

pads = []  # (net, layer, geom, port)
for p in by['pcb_smtpad']:
    pads.append((port_net.get(p.get('pcb_port_id')), p.get('layer', 'top'), pad_geom(p), p.get('pcb_port_id')))
for p in by['pcb_plated_hole']:
    g = ('c', p['x'], p['y'], p.get('outer_diameter', 1) / 2) if 'outer_diameter' in p else ('poly', pad_geom({**p, 'shape': 'rect', 'width': p.get('outer_width', 1), 'height': p.get('outer_height', 1)})[1])
    pads.append((port_net.get(p.get('pcb_port_id')), 'both', g, p.get('pcb_port_id')))

# ---- traces -> segments; net of a trace from its endpoints' ports or connection_name
st_key = {}
for st in by['source_trace']:
    ids = st.get('connected_source_port_ids', []) + st.get('connected_source_net_ids', [])
    if ids: st_key[st['source_trace_id']] = find(ids[0])
segs = []  # (net, layer, a, b, width, trace_id)
vias = len(by['pcb_via'])
widths = []
layers = collections.Counter()
for t in by['pcb_trace']:
    net = None
    for r in t['route']:
        for k in ('start_pcb_port_id', 'end_pcb_port_id'):
            if r.get(k) in port_net: net = port_net[r[k]]
    if net is None:
        cn = t.get('source_trace_id') or t.get('connection_name') or ''
        net = st_key.get(cn) or st_key.get(cn.split('__')[0])
    rt = t['route']
    for i in range(len(rt) - 1):
        a, b = rt[i], rt[i+1]
        if a.get('route_type') != 'wire' or b.get('route_type') != 'wire': continue
        if a.get('layer') != b.get('layer'): continue
        w = a.get('width', 0.15)
        widths.append(w); layers[a['layer']] += 1
        segs.append((net, a['layer'], (a['x'], a['y']), (b['x'], b['y']), w, t['pcb_trace_id']))

# ---- copper connectivity (same layer): pads<->segs, segs<->segs
cpar = {}
def cf(a):
    cpar.setdefault(a, a)
    while cpar[a] != a:
        cpar[a] = cpar[cpar[a]]; a = cpar[a]
    return a
def cu(a, b): cpar[cf(a)] = cf(b)
for i, s in enumerate(segs):
    cf(('s', i))
    for j, p in enumerate(pads):
        if p[1] not in (s[1], 'both'): continue
        if seg_pad(s[2], s[3], p[2]) <= s[4] / 2 + 1e-3: cu(('s', i), ('p', p[3]))
# trace-trace contact (bucketed)
G = 2.0
grid = collections.defaultdict(list)
def cells(s):
    x0, x1 = sorted((s[2][0], s[3][0])); y0, y1 = sorted((s[2][1], s[3][1]))
    m = s[4] + 0.5
    for gx in range(int(math.floor((x0-m)/G)), int(math.floor((x1+m)/G)) + 1):
        for gy in range(int(math.floor((y0-m)/G)), int(math.floor((y1+m)/G)) + 1):
            yield (gx, gy)
for i, s in enumerate(segs):
    for c in cells(s): grid[c].append(i)
min_tt = (1e9, None); checked = set()
for c, ids in grid.items():
    for ii in range(len(ids)):
        for jj in range(ii+1, len(ids)):
            i, j = ids[ii], ids[jj]
            if (i, j) in checked: continue
            checked.add((i, j))
            a, b = segs[i], segs[j]
            if a[1] != b[1]: continue
            dist = seg_seg(a[2], a[3], b[2], b[3]) - a[4]/2 - b[4]/2
            if dist <= 1e-3 and (a[0] == b[0] or a[0] is None or b[0] is None):
                cu(('s', i), ('s', j))
            if a[0] != b[0] and dist < min_tt[0]:
                min_tt = (dist, (netname.get(a[0], a[0]), netname.get(b[0], b[0]), a[2]))
min_tp = (1e9, None); shorts = 0
for s in segs:
    for p in pads:
        if p[0] == s[0] or p[1] not in (s[1], 'both'): continue
        dist = seg_pad(s[2], s[3], p[2]) - s[4]/2
        if dist < min_tp[0]: min_tp = (dist, (netname.get(s[0], s[0]), p[3], s[2]))
        if dist < 0: shorts += 1
complete = 0; incomplete = []
for k, ports in nets.items():
    roots = {cf(('p', pp)) for pp in ports}
    if len(roots) == 1: complete += 1
    else: incomplete.append((netname.get(k, k[-12:]), len(ports), len(roots)))
jumpers = [c for c in by['pcb_component'] if 'jumper' in json.dumps(c).lower()]
src_j = [c for c in by['source_component'] if 'jumper' in (c.get('ftype') or '')]
errs = collections.Counter(e['type'] for e in d if e['type'].endswith('_error'))
print(f"== {label}")
print(f"nets(>=2 pads) {len(nets)} | copper-complete {complete} | pcb_traces {len(by['pcb_trace'])} segs {len(segs)} layers {dict(layers)} vias {vias}")
if widths: print(f"width min {min(widths):.3f} max {max(widths):.3f}")
print(f"min trace-trace gap (diff nets) {min_tt[0]:.3f} {min_tt[1]}")
print(f"min trace-pad gap (diff nets) {min_tp[0]:.3f} {min_tp[1]} | trace-pad overlaps {shorts}")
print(f"jumper components: {len(src_j)} source / {len(jumpers)} pcb  errors {dict(errs)}")
print("incomplete:", sorted(incomplete, key=lambda x: -x[1])[:40])
