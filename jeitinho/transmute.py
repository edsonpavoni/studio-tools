#!/usr/bin/env python3
"""transmute: elements.json → studio.css.  `transmute.py` writes studio/jeitinho/studio.css.
`transmute.py sync` refreshes every generated copy under 0000 AI (tool servers only serve their own folder, so each tool keeps a copy;
the copies are identical by construction and augury.py reports a stale one).  `transmute.py sync <folder>` adds a copy to a folder.
motion.js (the register of gestures as verbs) rides along: into a folder named on the command line, and wherever a copy already is."""
import json, os, sys, re, hashlib, pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TOK = json.loads((HERE / "elements.json").read_text())
HEADER = "/* studio.css · jeitinho · transmuted by studio/jeitinho/transmute.py from elements.json · do not edit · refresh: python3 studio/jeitinho/transmute.py sync · vows: studio/jeitinho/VOWS.md */"

def face(name):
    return "".join(f"--{k}:{v['$value']};" for k, v in TOK["face"][name].items())

def fam(v): return ",".join(f'"{f}"' if " " in f else f for f in v)

t, s = TOK["type"], TOK["space"]
ez = s["ease"]["$value"]
def bez(k): return "cubic-bezier(" + ",".join(str(x) for x in s[k]["$value"]) + ")"
css = f"""{HEADER}
:root{{color-scheme:dark;{face("nigredo")}
  --sans:{fam(t["sans"]["$value"])};--serif:{fam(t["serif"]["$value"])};--mono:{fam(t["mono"]["$value"])};
  --fs-label:{t["fs-label"]["$value"]};--fs-meta:{t["fs-meta"]["$value"]};--fs-body:{t["fs-body"]["$value"]};--fs-name:{t["fs-name"]["$value"]};
  --hit:{s["hit"]["$value"]};--edge:{s["edge"]["$value"]};--gap:{s["gap"]["$value"]};--radius:{s["radius"]["$value"]};
  --ease:{bez("ease")};--ease-out:{bez("ease-out")};--ease-in:{bez("ease-in")};--t-quick:{s["t-quick"]["$value"]};--t:{s["t"]["$value"]};--t-slow:{s["t-slow"]["$value"]}}}
html[data-face="albedo"]{{color-scheme:light;{face("albedo")}}}
@media (prefers-color-scheme:light){{html[data-face="sol"]{{color-scheme:light;{face("albedo")}}}}}

/* base */
*{{box-sizing:border-box}}
html,body{{margin:0;min-height:100%;background:var(--bg);color:var(--fg);font:var(--fs-body)/1.5 var(--sans);
  -webkit-font-smoothing:antialiased;-webkit-text-size-adjust:100%;-webkit-tap-highlight-color:transparent}}
b,strong{{font-weight:500}}
a{{color:var(--accent);text-decoration:none;border-bottom:1px solid var(--rule-strong)}}
hr{{border:0;border-top:1px solid var(--rule);margin:var(--gap) 0}}
button,input,select,textarea{{font:inherit;color:inherit;background:transparent;border:1px solid var(--rule-strong);border-radius:var(--radius);padding:5px 11px}}
button{{color:var(--quiet);font-size:var(--fs-label);letter-spacing:.12em;text-transform:uppercase;cursor:pointer;transition:color var(--t-quick) var(--ease),border-color var(--t-quick) var(--ease)}}
button:hover,button.on{{color:var(--fg);border-color:var(--quiet)}}
button:active,.lift:active{{opacity:.6;transition-duration:var(--t-quick)}}  /* the lift: any tappable thing may carry .lift */
code,kbd,.mono,.num{{font-family:var(--mono);font-size:var(--fs-meta)}}
.num{{font-variant-numeric:tabular-nums}}
.label{{font-size:var(--fs-label);letter-spacing:.12em;text-transform:uppercase;color:var(--quiet)}}
.name{{font:400 var(--fs-name)/1.15 var(--serif);letter-spacing:.02em;color:var(--fg)}}
.quiet{{color:var(--quiet)}} .faint{{color:var(--faint)}}
.ok{{color:var(--ok)}} .warn{{color:var(--warn)}} .bad{{color:var(--bad)}} .busy{{color:var(--busy)}}
/* the glyph (GLYPHS, Edson 2026-10-27): an interface mark drawn in a 24-unit box, shown at 20px, stroke 1.5, round ends, no fill, the ink of its place. The glyphs are on studio/jeitinho/glyphs.html; a tool copies one, never draws its own */
.glyph{{width:20px;height:20px;display:block;fill:none;stroke:currentColor;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}}
.glyph .fill{{fill:currentColor;stroke:none}}   /* the few solid parts: the night disc's half, a stroke's start dot, the hamsa */

/* the six vessels: boards and consoles only (vow 10) */
.card{{background:var(--surface);border:1px solid var(--rule);border-radius:var(--radius);padding:16px 18px;min-width:0}}
.card>.label{{display:block;margin-bottom:8px}}
.kv{{display:grid;grid-template-columns:auto 1fr;gap:3px 14px;margin:8px 0}}
.kv dt{{color:var(--quiet)}} .kv dd{{margin:0;font-variant-numeric:tabular-nums}}
.bar{{height:2px;background:var(--rule-strong);position:relative;margin:8px 0;overflow:hidden}}
.bar>i,.bar>b{{position:absolute;inset:0 auto 0 0;background:var(--fg);transition:width var(--t-slow) var(--ease-out)}}
.pill{{display:inline-block;font-size:var(--fs-label);letter-spacing:.12em;text-transform:uppercase;padding:2px 8px;border:1px solid currentColor;border-radius:var(--radius);color:var(--quiet)}}
.dot{{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--bad);box-shadow:0 0 10px var(--bad);flex:none;vertical-align:middle}}
.dot.ok{{background:var(--ok);box-shadow:0 0 10px var(--ok)}} .dot.warn{{background:var(--warn);box-shadow:0 0 10px var(--warn)}} .dot.busy{{background:var(--busy);box-shadow:0 0 10px var(--busy)}} .dot.plain{{background:var(--quiet);box-shadow:none}}
.stamp{{font:var(--fs-label) var(--mono);letter-spacing:.06em;color:var(--faint)}}

/* motion: the register of gestures (MOTION.md, Edson 2026-10-23). A tool picks a gesture, never a curve. the lift = button:active above; the fade = a hue or a word changing */
.fade{{transition:color var(--t-quick) var(--ease),background-color var(--t-quick) var(--ease),border-color var(--t-quick) var(--ease),opacity var(--t-quick) var(--ease)}}
@keyframes arrive{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
.arrive{{animation:arrive var(--t) var(--ease-out) both}}                 /* the arrival: add when shown, remove when hidden */
@keyframes leave{{to{{opacity:0}}}}
.leave{{animation:leave 160ms var(--ease-in) both;pointer-events:none}}   /* the leaving: opacity only, quicker; JS hides on animationend */
.construct>*:not(.leave){{animation:arrive var(--t) var(--ease-out) both}} /* the construction: first load, reading order, 40 ms apart; the page drops the class after 700 ms */
.construct>*:nth-child(2){{animation-delay:40ms}}.construct>*:nth-child(3){{animation-delay:80ms}}.construct>*:nth-child(4){{animation-delay:120ms}}
.construct>*:nth-child(5){{animation-delay:160ms}}.construct>*:nth-child(6){{animation-delay:200ms}}.construct>*:nth-child(7){{animation-delay:240ms}}.construct>*:nth-child(8){{animation-delay:280ms}}
.construct>*:nth-child(9){{animation-delay:320ms}}.construct>*:nth-child(10){{animation-delay:360ms}}.construct>*:nth-child(11){{animation-delay:400ms}}.construct>*:nth-child(n+12){{animation-delay:440ms}}
html,body{{transition:background-color var(--t-slow) var(--ease),color var(--t-slow) var(--ease)}}  /* the turn: the face follows the sun */
[data-kind="reading"] *,[data-kind="reading"] *::before,[data-kind="reading"] *::after{{transition:none!important;animation:none!important}} /* reading pages have no motion (Edson, 2026-10-23) */
@media (prefers-reduced-motion:reduce){{
  :root{{--t:var(--t-quick);--t-slow:var(--t-quick)}}
  @keyframes arrive{{from{{opacity:0;transform:none}}to{{opacity:1;transform:none}}}}
  .one,.one *{{animation:none!important;transition:none!important}}      /* the one element rests in its resting frame */
}}

/* reading pages: <html data-kind="reading">, markdown rendered inside <main> */
[data-kind="reading"] main{{max-width:860px;margin:0 auto;padding:36px var(--edge) 120px;font-size:16px;line-height:1.55}}
[data-kind="reading"] h1{{font:400 34px/1.15 var(--serif);margin:0 0 6px}}
[data-kind="reading"] h2{{font:400 var(--fs-label)/1 var(--sans);letter-spacing:.14em;text-transform:uppercase;color:var(--quiet);margin:56px 0 16px;padding-top:18px;border-top:1px solid var(--rule)}}
[data-kind="reading"] h3{{font:400 20px/1.3 var(--serif);margin:28px 0 8px}}
[data-kind="reading"] em{{color:var(--quiet)}}
[data-kind="reading"] li{{margin:5px 0}}
[data-kind="reading"] code{{background:var(--surface);padding:1px 5px}}
[data-kind="reading"] pre{{background:var(--surface);border:1px solid var(--rule);padding:14px 16px;overflow-x:auto;color:var(--quiet)}}
[data-kind="reading"] pre code{{background:none;padding:0;font-size:12.5px}}
[data-kind="reading"] table{{border-collapse:collapse;width:100%;margin:14px 0 20px;font-size:13.5px;display:block;overflow-x:auto}}
[data-kind="reading"] th,[data-kind="reading"] td{{text-align:left;vertical-align:top;padding:7px 10px;border-bottom:1px solid var(--rule);white-space:nowrap}}
[data-kind="reading"] th{{color:var(--quiet);font-weight:500;font-size:var(--fs-label);letter-spacing:.1em;text-transform:uppercase}}
[data-kind="reading"] blockquote{{border-left:1px solid var(--rule-strong);margin:12px 0;padding:2px 14px;color:var(--quiet)}}
[data-kind="reading"] s{{display:inline-block;width:14px;height:14px;border:1px solid var(--rule-strong);vertical-align:-2px;margin-right:5px;text-decoration:none}}
"""

def main():
    out = HERE / "studio.css"
    out.write_text(css)
    print("wrote", out.relative_to(ROOT), f"({len(css)} bytes, {len(TOK['face']['nigredo'])+len(TOK['type'])+len(TOK['space'])} elements)")
    if len(sys.argv) > 1 and sys.argv[1] == "sync":
        targets = [pathlib.Path(a).resolve() / "studio.css" for a in sys.argv[2:]]
        for p in ROOT.rglob("studio.css"):
            if p == out or "node_modules" in p.parts or ".git" in p.parts: continue
            try:
                if p.read_text().startswith("/* studio.css · jeitinho"): targets.append(p)
            except OSError: pass
        js = (HERE / "motion.js").read_text()
        for p in sorted(set(targets)):
            p.write_text(css); print("synced", p.relative_to(ROOT))
            # motion.js rides along: into a folder named on the command line, and wherever a copy already is
            j = p.with_name("motion.js")
            if p.parent in [x.parent for x in [pathlib.Path(a).resolve() / "studio.css" for a in sys.argv[2:]]] or j.exists():
                j.write_text(js); print("synced", j.relative_to(ROOT))

if __name__ == "__main__": main()
