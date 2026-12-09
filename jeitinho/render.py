#!/usr/bin/env python3
"""render: markdown → a reading page on jeitinho.  `render.py <file.md> [...]`
Writes <file>.html beside each .md (pandoc, gfm, one template), and makes sure a studio.css copy sits in that folder.
The one renderer for READMEs, research, specs and plans (vow: reading pages have one look). Needs pandoc."""
import sys, subprocess, pathlib, shutil

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = HERE / "reading.pandoc.html"

def render(md: pathlib.Path):
    md = md.resolve()
    out = md.with_suffix(".html")
    css = md.parent / "studio.css"
    if not css.exists() or css.read_bytes() != (HERE / "studio.css").read_bytes():
        shutil.copyfile(HERE / "studio.css", css)
    title = next((l[2:].strip() for l in md.read_text(errors="replace").splitlines() if l.startswith("# ")), md.stem)
    subprocess.run(["pandoc", "-s", "--from", "gfm", "--to", "html5", "--template", str(TEMPLATE),
                    "--metadata", f"pagetitle={title}", "--metadata", f"source={md.name}", str(md), "-o", str(out)], check=True)
    print("rendered", out)

for a in sys.argv[1:]:
    p = pathlib.Path(a)
    for md in (sorted(p.glob("*.md")) if p.is_dir() else [p]):
        render(md)
