#!/usr/bin/env python3
"""Attach Freerouting SES wires to an existing tscircuit circuit.json (stdlib only).
usage: python3 -I ses2cj.py routed.ses base.circuit.json out.circuit.json"""
import json, re, sys, math

ses, base, out = sys.argv[1:4]
txt = open(ses).read()
res = re.search(r'\(routes\s*\(resolution\s+(\w+)\s+(\d+)\)', txt)
unit, per = res.group(1), int(res.group(2))
scale = {'um': 0.001, 'mm': 1.0, 'mil': 0.0254, 'inch': 25.4}[unit] / per

def sexp(s):
    toks = re.findall(r'\(|\)|"[^"]*"|[^\s()]+', s)
    st = [[]]
    for t in toks:
        if t == '(': st.append([])
        elif t == ')':
            if len(st) == 1: break
            x = st.pop(); st[-1].append(x)
        else: st[-1].append(t.strip('"'))
    return st[0]

tree = sexp(txt[txt.index('(network_out'):])
netout = tree[0]
cj = json.load(open(base))
cj = [e for e in cj if e['type'] != 'pcb_trace' and not e['type'].endswith('_error')]
pads = [e for e in cj if e['type'] == 'pcb_smtpad']

def touching_port(x, y):
    for p in pads:
        w, h = p.get('width', 0), p.get('height', 0)
        if p.get('shape') == 'circle': w = h = 2 * p['radius']
        if abs(x - p['x']) <= w / 2 + 0.05 and abs(y - p['y']) <= h / 2 + 0.05:
            return p.get('pcb_port_id')
    return None

n_wires = 0
for net in netout[1:]:
    if not isinstance(net, list) or net[0] != 'net': continue
    name = net[1]
    wires = []
    for w in net[2:]:
        if isinstance(w, list) and w[0] == 'wire':
            path = next(p for p in w[1:] if isinstance(p, list) and p[0] == 'path')
            layer, width = path[1], float(path[2]) * scale
            pts = [(float(path[i]) * scale, float(path[i + 1]) * scale) for i in range(3, len(path) - 1, 2)]
            wires.append((layer, width, pts))
    port = None
    for _, _, pts in wires:
        for x, y in (pts[0], pts[-1]):
            port = port or touching_port(x, y)
    for k, (layer, width, pts) in enumerate(wires):
        route = [{'route_type': 'wire', 'x': x, 'y': y, 'width': width, 'layer': 'top' if layer == 'F.Cu' else 'bottom'} for x, y in pts]
        if port: route[0]['start_pcb_port_id'] = port
        cj.append({'type': 'pcb_trace', 'pcb_trace_id': f'fr_{name}_{k}', 'connection_name': name, 'route': route})
        n_wires += 1
json.dump(cj, open(out, 'w'))
print('wires', n_wires, 'scale', scale)
