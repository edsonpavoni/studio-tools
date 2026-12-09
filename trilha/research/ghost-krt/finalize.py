#!/usr/bin/env python3
"""Stamp source_trace_id on ghost traces (trilha netmap labels by it) and add jumper candidates.
usage: python3 -I finalize.py in.circuit.json out.circuit.json [failed.json]"""
import json, sys
cj = json.load(open(sys.argv[1]))
sp = {p['pcb_port_id']: p['source_port_id'] for p in cj if p['type'] == 'pcb_port'}
port_st = {}
for st in cj:
    if st['type'] == 'source_trace':
        for s in st.get('connected_source_port_ids', []): port_st.setdefault(s, st['source_trace_id'])
n = 0
for t in cj:
    if t['type'] != 'pcb_trace' or t.get('source_trace_id'): continue
    for r in t['route']:
        p = r.get('start_pcb_port_id') or r.get('end_pcb_port_id')
        if p and sp.get(p) in port_st:
            t['source_trace_id'] = port_st[sp[p]]; n += 1; break
if len(sys.argv) > 3:
    for f in json.load(open(sys.argv[3])):
        cj.append({'type': 'pcb_autorouting_error', 'pcb_error_id': 'jumper_' + f['name'], 'error_type': 'pcb_autorouting_error',
                   'message': f"single-layer ghost: no route, jumper candidate {f['from']} -> {f['to']} ({f['len']} mm straight)"})
json.dump(cj, open(sys.argv[2], 'w'))
print('stamped', n)
