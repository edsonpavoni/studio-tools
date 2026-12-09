#!/usr/bin/env python3
"""augury: five questions about a tool page, read aloud, never blocking.  `augury.py <page.html> [...]`  or  `augury.py all` (every registered tool page)."""
import re, sys, pathlib, hashlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SCALE = {11, 13, 15, 26, 16, 34, 20}          # the four sizes + reading page allowances
PAGES = ["studio/oraculo/index.html", "studio/rascunho/index.html", "studio/trilha/ui.html", "studio/cravado/index.html", "studio/raio/board/index.html", "studio/dtmf/index.html", "studio/deixa/index.html",
         "studio/borogodo/index.html", "studio/borogodo/runs-overview.html", "studio/biscoito/index.html",
         "studio/instrument/tools/settings/index.html", "studio/equipment/tools/p2s/board/index.html",
         "studio/equipment/tools/p2s/dfm/shape-opt/viewer.html", "system/plans/prumo/index.html",
         "artworks/orbital-witnesses/tools/index.html", "artworks/orbital-witnesses/tools/ow-day.html",
         "studio/jeitinho/index.html", "studio/jeitinho/glyphs.html"]
HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")

def q(page: pathlib.Path):
    html = page.read_text(errors="replace")
    styles = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S))
    for css in page.parent.glob("*.css"):
        if css.name != "studio.css" and f'href="{css.name}"' in html: styles += "\n" + css.read_text(errors="replace")
    inline = " ".join(re.findall(r'style="([^"]*)"', html))
    defs = re.sub(r"--[\w-]+\s*:\s*#[0-9a-fA-F]{3,8}", "", styles)        # hex that defines a variable is fine
    loose = HEX.findall(defs) + HEX.findall(inline)
    script = "\n".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))
    in_js = len(HEX.findall(script))
    sizes = sorted({float(x) for x in re.findall(r"font(?:-size)?\s*:\s*[^;}]*?(\d+(?:\.\d+)?)px", styles)})
    off = [x for x in sizes if x not in SCALE]
    linked = 'studio.css' in html
    fresh = None
    if linked:
        src = (HERE / "studio.css").read_bytes()
        dirs = [d for d in [page.parent, *page.parent.parents] if d == ROOT or ROOT in d.parents]
        copy = next((d / "studio.css" for d in dirs if (d / "studio.css").exists()), None)
        fresh = copy is not None and hashlib.md5(copy.read_bytes()).hexdigest() == hashlib.md5(src).hexdigest()
    ipad = "apple-mobile-web-app-capable" in html or 'data-kind="instrument"' in html
    small = []
    if ipad:
        for sel, body in re.findall(r"([^{}]*?)\{([^{}]*)\}", styles):
            if re.search(r"button|\.btn|\.ctl|\.tool\b|\.tab", sel) and "svg" not in sel and "::before" not in sel:
                for prop, n in re.findall(r"(min-height|height|width)\s*:\s*(\d+)px", body):
                    if int(n) < 44: small.append(f"{sel.strip()[:30]} {prop}:{n}px")
    rel = page.relative_to(ROOT)
    print(f"\n{rel}")
    print(f"  1 loose hex      {len(loose):3d} in css/inline" + (f" (+{in_js} in script)" if in_js else "") + ("" if not loose else "  " + " ".join(sorted(set(x.lower() for x in loose))[:8])))
    print(f"  2 sizes off scale {len(off):3d}" + ("" if not off else "  " + " ".join(f'{x:g}' for x in off)))
    print(f"  3 studio.css      {'linked, fresh' if fresh else 'linked, STALE copy (transmute.py sync)' if linked else 'not linked'}")
    print(f"  4 under a finger  {'n/a (not an iPad page)' if not ipad else 'all ≥44px' if not small else f'{len(small)} declared under 44px  ' + '; '.join(small[:4])}")
    # 5 motion (MOTION.md): one element, named with a reason; no idle loop outside it; nothing moves on a reading page
    reading = 'data-kind="reading"' in html
    ones = len(re.findall(r'<html[^>]*\sdata-one="[^"]+"', html))
    bare = re.sub(r"/\*.*?\*/", "", styles, flags=re.S)
    reason = bool(re.search(r"\.one\b[^\n]*?/\*|/\*[^*]*\b(one element|the one)\b", styles + "\n" + html, re.I))
    loops = [sel.strip()[-30:] for sel, body in re.findall(r"([^{}]*?)\{([^{}]*)\}", bare) if "infinite" in body and ".one" not in sel and "prefers-reduced" not in sel]
    moving = bool(re.search(r"(transition|animation)\s*:(?!\s*none)", bare))
    if reading: print(f"  5 motion          {'reading page, still' if not moving else 'reading page with its own transition/animation (reading pages have no motion)'}")
    else:
        word = 'no one element (allowed; say so in the sentence)' if ones == 0 else 'one element' + ('' if reason else ', NO REASON beside it') if ones == 1 else f'{ones} data-one (two are zero)'
        print(f"  5 motion          {word}" + (f"  · {len(loops)} idle loop(s) outside .one: " + "; ".join(loops[:3]) if loops else ""))

args = sys.argv[1:] or ["all"]
pages = [ROOT / p for p in PAGES] if args == ["all"] else [pathlib.Path(a).resolve() for a in args]
for p in pages:
    if p.exists(): q(p)
    else: print(f"\n{p}: not found")
