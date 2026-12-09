#!/usr/bin/env python3
"""Builds connectors.html from data/*.json (the four research files). Run: python3 build_gallery.py"""
import json, glob, html, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
fam = {}
for f in sorted(glob.glob('data/[a-e]-*.json')):
    for x in json.load(open(f)): fam[x['slug']] = x
e = lambda s: html.escape(str(s)) if s is not None else ''

# hand-written verdict chips: (laser-board fit, latch, leads). Read from the data's own notes.
chips = {
 'molex-microfit': ('SMD + metal tabs, or THT', 'latch + keyed', 'Molex pre-crimped leads; the $464 tool is not worth it'),
 'molex-minifit': ('THT only', 'latch + keyed', 'PC-PSU leads; too big, scale only'),
 'xt30': ('THT, 2 pegs + 2 pins', 'friction, D-keyed', 'solder cups, no crimp'),
 'wago-2060': ('SMD, pads only', 'no plug (push-in wire)', 'none: bare wire'),
 'wago-2059-250': ('2059 SMD pads / 250 THT', 'no plug', 'none: bare wire'),
 'phoenix-pluggable-381': ('THT only', 'friction (screw flange option)', 'none: bare wire in a screw'),
 'screw-terminal-508': ('THT only', 'no plug', 'none: bare wire'),
 'jst-xh': ('SMD + brass tabs (we use it), or THT', 'friction ramp, keyed', 'JST leads ~US$0.90; we own the kit'),
 'jst-ph': ('SMD + tabs, or THT', 'friction, keyed', 'JST/Adafruit leads ~$0.4-0.75'),
 'jst-vh': ('THT (legs clamp the pad)', 'real latch, keyed', 'leads out of stock; big crimp'),
 'molex-kk': ('THT', 'friction ramp', 'no pre-crimped leads found'),
 'dupont': ('header, THT or SMD', 'none, no key', 'we own the tool; fails in use'),
 'jst-sh': ('SMD + tabs, 1.0 mm pitch', 'friction, keyed', 'Qwiic cables $0.95'),
 'jst-gh': ('SMD + tabs, 1.25 mm pitch', 'latch + keyed', 'Holybro/JST leads'),
 'jst-zh': ('SMD + tabs, 1.5 mm pitch', 'friction, keyed', 'JST, Pololu leads'),
 'molex-picoblade': ('SMD + tabs, 1.25 mm pitch', 'friction, keyed', 'Adafruit 1:1 cables $0.95'),
 'hirose-df13': ('SMD, 1.25 mm, thin stock', 'detent, keyed', 'being phased out'),
 'grove-hy20': ('SMD or THT, 2.0 mm', 'only if the cable is "buckled"', 'cables everywhere, $0.4 each'),
 'molex-microlock-plus': ('SMD + metal tabs, 1.25 mm', 'latch, audible click', 'no loose 1.25 mm leads'),
 'harwin-gecko': ('THT latch barbs, 1.25 mm dual row', 'latch or jackscrews', 'pre-made only, tool $1,300'),
 'millmax-solder-cup': ('THT', 'friction (4 fingers)', 'solder cups, no crimp'),
 'adafruit-magnetic-pogo': ('THT tails', 'magnet', 'solder to the pins'),
 'pogo-stack': ('SMD or THT pogo, board to board', 'screws or a lid', 'n/a'),
 'jst-pa': ('SMD + metal side fittings, or THT', 'latch + keyed', 'JST lead exists, bags of 1000'),
 'm8-circular': ('panel mount, not on the board', 'screw coupling, IP67', 'moulded cables'),
 'direct-solder-tie': ('any pad', 'permanent', 'none'),
}
push_extra = []
if os.path.exists('data/e-push-in.json'):
    push_extra = [x['slug'] for x in json.load(open('data/e-push-in.json')) if x['slug'] not in ('wago-2060','wago-2059-250')]
groups = [
 ('push', 'Push-in terminals · what you like',
  'Strip the wire, push it in, press the button to release. No plug, no crimp, no tool. The family of the WAGO 2060 you picked.',
  ['wago-2060','wago-2059-250'] + push_extra),
 ('power', 'Motor power · 24 V, 3 A, two pins, keyed',
  'Whatever carries the motor lead has to be impossible to reverse and not warm at 3 A.',
  ['molex-microfit','jst-vh','xt30','phoenix-pluggable-381','molex-minifit','screw-terminal-508']),
 ('signal', 'Bus and sensors · 2.0 and 2.54 mm',
  'Pitch big enough for the laser board (pads ≥ 1 mm, gaps 0.30 mm).',
  ['jst-xh','jst-ph','jst-pa','molex-kk','dupont']),
 ('small', 'Small pitch · 1.0 to 1.5 mm',
  'Pretty and small. On the laser board these are the marginal ones, and the motor driver and the Rollers force two of them on us anyway.',
  ['jst-gh','jst-sh','jst-zh','molex-picoblade','molex-microlock-plus','hirose-df13','grove-hy20']),
 ('odd', 'Beautiful, odd, or no plug at all',
  '',
  ['harwin-gecko','millmax-solder-cup','adafruit-magnetic-pogo','pogo-stack','m8-circular','direct-solder-tie']),
]
ctxname = {'on-board':'on a board','mated':'mated','cutout':'cutout'}

def card(s):
    x = fam.get(s)
    if not x: return ''
    c = chips.get(s) or (str(x['hold_down_tabs'] or '')[:60], str(x['lock'] or '')[:60], str(x['precrimped_leads'] or '')[:60])
    imgs = ''.join(
      f'<figure><a href="{e(i["file"])}" class="zoom"><img loading="lazy" src="{e(i["file"])}" alt="{e(i["shows"])}"></a>'
      f'<figcaption><span class="ctx {i["context"]}">{ctxname.get(i["context"],i["context"])}</span> {e(i["shows"])} '
      f'<span class="faint">· <a href="{e(i["source_url"])}">{e(i.get("credit") or "source")}</a></span></figcaption></figure>'
      for i in x['images'])
    def kv(k, v):
        return f'<div><dt class="label">{k}</dt><dd>{e(v) if v else "<span class=faint>not found</span>"}</dd></div>'
    facts = ''.join([
      kv('pitch · pins', f'{x["pitch_mm"]} mm · {x["pins"]}' if x['pitch_mm'] else x['pins']),
      kv('current', f'{x["current_a"]}' + (f' · {x["voltage_v"]}' if x.get('voltage_v') else '')),
      kv('height', x['height_mm']), kv('lock', x['lock']),
      kv('SMD hold-down', x['hold_down_tabs']), kv('mating cycles', x['mating_cycles']),
      kv('leads', x['precrimped_leads']), kv('crimp tool', x['crimp_tool']),
      kv('LCSC', x['lcsc']), kv('US source', x['us_source_price'])])
    links = ' · '.join(f'<a href="{e(u)}">{e(u.split("/")[2])}</a>' for u in ([x['datasheet_url']] if x.get('datasheet_url') else []) + [u for u in x.get('sources', []) if u != x.get('datasheet_url')][:5])
    return f'''<article class="fam" id="{s}">
<header><h3 class="name">{e(x["name"])}</h3><span class="quiet">{e(x["maker"])}</span></header>
<div class="chips"><span><b class="label">laser board</b> {e(c[0])}</span><span><b class="label">hold</b> {e(c[1])}</span><span><b class="label">leads</b> {e(c[2])}</span></div>
<div class="shots">{imgs}</div>
<p class="note"><b class="label">looks</b> {e(x["beauty_note"])}</p>
<p class="note"><b class="label">fails</b> {e(x["failure_note"])}</p>
<details><summary class="label">numbers and sources</summary><dl class="kvs">{facts}</dl><p class="faint src">{links}</p></details>
</article>'''

body = ''
for gid, title, sub, slugs in groups:
    body += f'<section id="{gid}"><h2 class="name">{e(title)}</h2><p class="quiet">{e(sub)}</p>' + ''.join(card(s) for s in slugs) + '</section>'
missing = [s for s in fam if not any(s in g[3] for g in groups)]
if missing: body += '<section><h2 class="name">Other</h2>' + ''.join(card(s) for s in missing) + '</section>'

def prices():
    if not os.path.exists('data/prices.json'): return ''
    d = json.load(open('data/prices.json'))
    rows = sorted([r for r in d['rows'] if r['pair_total_q10'] is not None], key=lambda r: r['pair_total_q10'])
    mx = max(r['pair_total_q10'] for r in rows)
    def m(v): return f'${v:.2f}' if isinstance(v,(int,float)) else '<span class="faint">n/a</span>'
    tr = ''.join(f'<tr><td>{e(r["label"])}</td><td class="num">{m(r["pair_total_q10"])}<i style="width:{r["pair_total_q10"]/mx*100:.0f}%"></i></td><td class="num">{m(r["pair_total_q100"])}</td><td class="num">{m(r["premade_lead_price"])}</td><td>{e(r["tool_to_buy"]) if r["tool_to_buy"] else "<span class=faint>none</span>"}</td></tr>' for r in rows)
    notes = ''.join(f'<li>{e(n)}</li>' for n in d['notes'][1:])
    return f'<section id="price"><h2 class="name">What one connection costs</h2><p class="quiet">{e(d["notes"][0])} Updated {e(d["updated"])}.</p><table class="prices"><tr><th class="label">family</th><th class="label">pair, 10 pcs</th><th class="label">pair, 100 pcs</th><th class="label">ready-made lead</th><th class="label">tool to buy</th></tr>{tr}</table><details><summary class="label">how these were priced</summary><ul class="faint">{notes}</ul></details></section>'

page = open('connectors.template.html').read().replace('{{BODY}}', body).replace('{{PRICES}}', prices())
open('connectors.html', 'w').write(page)
print(len(fam), 'families,', sum(len(x['images']) for x in fam.values()), 'photos; missing from groups:', missing)
