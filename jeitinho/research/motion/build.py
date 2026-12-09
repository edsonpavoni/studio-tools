#!/usr/bin/env python3
"""build: the six research files in sources/ → index.md (one reading page, every example playable) → index.html via jeitinho's render.py.
Each source is a markdown file of blocks:  ### Name · studio · year · country  followed by `- key: value` lines.
`see:` carries `<url> · kind: youtube|vimeo|page|mp4 · embed: <id|none>`. Thumbnails: YouTube from i.ytimg.com, Vimeo via oembed (cached in .thumbs.json)."""
import re, json, html, pathlib, subprocess, sys, urllib.request, urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "sources"
CACHE = HERE / ".thumbs.json"
RENDER = HERE.parent.parent / "render.py"

SECTIONS = [  # file stem → (heading, one-line intro)
    ("01-history",    "I · the motion brands",      "1980–2012. Broadcast design and the first living identities: the logo that mutates, the ident that is the brand."),
    ("02-systems",    "II · systems with a motion chapter", "2014–2026. Product design systems that wrote motion down: named easings, duration bands, springs, choreography."),
    ("03-generative", "III · programmatic identities", "2012–2026. Identities with an engine: rules, data, sound or physics make the motion, not keyframes."),
    ("04-principles", "IV · the thinking",          "Texts, talks and demos the craft keeps citing, with their numbers."),
    ("05-scenes",     "V · beyond English",         "The same question asked in Portuguese, Spanish, Japanese, Korean, Chinese, German, French, Dutch, Italian, Russian."),
    ("06-cultural",   "VI · museums, festivals, foundries, tools", "Motion in identities closer to ours: cultural houses, small studios, type foundries, the makers of the tools."),
    ("07-studios",    "VII · the studios, second pass", "The studios and foundries the first pass never reached: Pentagram, Collins, DixonBaxi, ManvsMachine, Buck, the foundries, the platforms."),
    ("08-scenes-2",   "VIII · beyond English, second pass", "The scenes the first pass left thin."),
    ("09-libraries",  "X · the libraries", "Appendix, 2026-10-23: what makes web and UI motion today, and the mental model each tool sells: timelines, springs, state machines, scroll, native CSS."),
    ("10-web-brand",  "XI · brand motion on the web", "Appendix: the sites where the brand's motion lives in the page itself, and the studios that make them."),
    ("11-ui-motion",  "XII · motion inside products", "Appendix: micro-interactions that became identity, how teams ship motion (tokens, Lottie, Rive, reduced motion), and the same in other languages."),
]

def load_cache():
    try: return json.loads(CACHE.read_text())
    except Exception: return {}
cache = load_cache()

def oembed(kind, ident):
    key = f"{kind}:{ident}"
    if key in cache: return cache[key]
    url = {"youtube": f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={ident}&format=json",
           "vimeo": f"https://vimeo.com/api/oembed.json?url=https://vimeo.com/{ident}"}[kind]
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=12) as r:
            d = json.loads(r.read()); cache[key] = {"title": d.get("title", ""), "thumb": d.get("thumbnail_url", ""), "ok": True}
    except Exception as e:
        cache[key] = {"title": "", "thumb": "", "ok": False, "err": str(e)[:80]}
    return cache[key]

NOTES_RE = re.compile(r"search terms|dead ends|consensus|patterns|what the austere|notes", re.I)

def og_image(url):
    key = f"og:{url}"
    if key in cache: return cache[key]
    img = ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/124 Safari/537.36"})
        with urllib.request.urlopen(req, timeout=10) as r:
            head = r.read(400_000).decode("utf-8", "replace")
        m = re.search(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)(?::secure_url)?["\'][^>]+content=["\']([^"\']+)', head, re.I) \
            or re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\'](?:og:image|twitter:image)', head, re.I)
        if m: img = urllib.parse.urljoin(url, html.unescape(m.group(1)))
    except Exception: pass
    cache[key] = img; return img

def prefetch_pages(urls):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as ex: list(ex.map(og_image, urls))

def parse(path):
    """→ (items, tail): items are blocks or ("h", text) sub-headings in order; tail is the closing notes markdown."""
    text = path.read_text(errors="replace")
    items, tail = [], []
    cur = None; in_tail = False
    for line in text.splitlines():
        if in_tail: tail.append(line); continue
        if line.startswith("## "):
            if NOTES_RE.search(line): in_tail = True; cur = None; tail.append(line); continue
            cur = None; items.append(("h", line[3:].strip())); continue
        if line.startswith("### "):
            cur = {"title": line[4:].strip(), "fields": {}, "_order": []}; items.append(cur); continue
        m = re.match(r"^[-*]\s+\**([A-Za-z ]+?)\**\s*(\([^)]*\))?\s*:\s*(.*)$", line)  # top-level bullets only; `- key (note): value`; indented sub-bullets continue the field
        if cur is not None and m:
            k = m.group(1).strip().lower(); v = ((m.group(2) + " ") if m.group(2) else "") + m.group(3).strip()
            cur["fields"][k] = v; cur["_order"].append(k); continue
        if cur is not None and line.strip() and cur["_order"]:
            k = cur["_order"][-1]; cur["fields"][k] += " " + line.strip()
    return items, "\n".join(tail)

def see_parts(s):
    url = re.search(r"https?://\S+", s); url = url.group(0).rstrip(".,;)") if url else ""
    kind = re.search(r"kind:\s*\**(\w+)", s); kind = kind.group(1).lower() if kind else ""
    emb = re.search(r"embed:\s*\**([\w-]+)", s); emb = emb.group(1) if emb else "none"
    if not kind:
        kind = "youtube" if "youtu" in url else "vimeo" if "vimeo.com" in url else "mp4" if url.endswith(".mp4") else "page"
    if emb in ("none", "None", "") :
        m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([\w-]{11})", url) if kind == "youtube" else re.search(r"vimeo\.com/(?:video/)?(\d+)", url) if kind == "vimeo" else None
        emb = m.group(1) if m else "none"
    return url, kind, emb

def card(b):
    f = b["fields"]
    parts = [p.strip() for p in re.split(r"\s+·\s+|\s+\|\s+", b["title"])]
    name = parts[0]; meta = " · ".join(parts[1:])
    url, kind, emb = see_parts(f.get("see", ""))
    thumb = ""; vtitle = ""
    if kind == "youtube" and emb != "none":
        o = oembed("youtube", emb); thumb = f"https://i.ytimg.com/vi/{emb}/hqdefault.jpg"; vtitle = o["title"]
        player = f"https://www.youtube-nocookie.com/embed/{emb}?autoplay=1&rel=0"
    elif kind == "vimeo" and emb != "none":
        o = oembed("vimeo", emb); thumb = o["thumb"]; vtitle = o["title"]
        player = f"https://player.vimeo.com/video/{emb}?autoplay=1"
    else:
        player = ""
    media = ""
    if kind == "mp4" and url:
        media = f'<video controls preload="metadata" src="{html.escape(url)}"></video>'
    elif player:
        media = (f'<a class="play" href="{html.escape(url)}" data-player="{html.escape(player)}" target="_blank" rel="noopener">'
                 f'<img loading="lazy" src="{html.escape(thumb)}" alt=""><span class="label">play</span></a>')
    elif url:
        og = og_image(url)
        pic = f'<img loading="lazy" src="{html.escape(og)}" alt="">' if og else ""
        media = f'<a class="play page" href="{html.escape(url)}" target="_blank" rel="noopener">{pic}<span class="label">open · {kind}</span><span class="mono quiet">{html.escape(urllib.parse.urlsplit(url).netloc)}</span></a>'
    rows = []
    if f.get("pick"): rows.append(f'<p class="pick"><span class="label">pick</span> {html.escape(f["pick"])}</p>')
    for k in ("model", "kind of motion", "moves", "says", "engine", "made with", "how", "tokens", "restraint", "principle", "found via"):
        if f.get(k): rows.append(f'<p><span class="label">{k}</span> {html.escape(f[k])}</p>')
    links = []
    if url: links.append(f'<a href="{html.escape(url)}" target="_blank" rel="noopener">see</a>')
    also = re.search(r"https?://\S+", f.get("also", "")); 
    if also: links.append(f'<a href="{html.escape(also.group(0).rstrip(".,;)"))}" target="_blank" rel="noopener">also</a>')
    return (f'<figure class="ex{" picked" if f.get("pick") else ""}" data-kind="{kind}">{media}<figcaption>'
            f'<p class="name">{html.escape(name)}</p><p class="quiet meta">{html.escape(meta)}</p>'
            + "".join(rows) + f'<p class="links">{" · ".join(links)}</p></figcaption></figure>')

def main():
    out = ["# jeitinho · motion", "",
           "*Research for the motion chapter of the studio design system, 2026-10-23. Eight angles on motion identities (I–VIII), one reading across (IX), then an appendix on the web and UI (X–XII). Each angle was a search agent; every example plays here or opens where it plays. The markdown sources are in `sources/`. What came out of it: the [manifesto](../../MOTION.html), the [two studies](studies/README.html) (raio, DtMF) and the [questions](QUESTIONS.html).*", ""]
    total = 0; counts = []
    reading = HERE / "READING.md"
    for stem, heading, intro in SECTIONS:
        if stem == "09-libraries" and reading.exists():  # the reading across sits between the identities and the appendix
            out += ["", reading.read_text().strip(), ""]; reading = None
        p = SRC / f"{stem}.md"
        if not p.exists(): continue
        items, tail = parse(p)
        prefetch_pages([see_parts(b["fields"]["see"])[0] for b in items if isinstance(b, dict) and b["fields"].get("see") and see_parts(b["fields"]["see"])[1] == "page"])
        n = sum(1 for b in items if isinstance(b, dict) and b["fields"].get("see"))
        counts.append((heading, n)); total += n
        out += [f"## {heading}", "", f"*{intro}* <span class=\"mono quiet\">{n}</span>", ""]
        open_grid = False
        for it in items:
            if isinstance(it, tuple):
                if open_grid: out += ["</div>", ""]; open_grid = False
                out += [f"### {it[1]}", ""]
            elif it["fields"].get("see"):
                if not open_grid: out += ['<div class="grid">']; open_grid = True
                out.append(card(it))
        if open_grid: out += ["</div>", ""]
        # the agent's closing notes (search terms, dead ends, patterns), kept as plain reading
        notes = re.sub(r"\n{3,}", "\n\n", tail).strip()
        notes = re.sub(r"^# .*$", "", notes, flags=re.M).strip()
        notes = re.sub(r"^## ", "#### ", notes, flags=re.M)  # the agent's closing notes stay inside the details, never page sections
        if notes:
            out += ['<details class="notes"><summary class="label">notes · search terms · dead ends</summary>', "", notes, "", "</details>", ""]
    def anchor(h): return re.sub(r"[^a-z0-9-]", "", h.lower().replace("·", "").replace(" ", "-"))  # pandoc's id for the heading
    out[3:3] = ["", " · ".join(f"[{h.split(' · ')[1]} {n}]({'#' + anchor(h)})" for h, n in counts) + f" · **{total} examples** · [reading across](#ix--reading-across)"]
    if reading and reading.exists(): out += ["", reading.read_text().strip(), ""]
    web = HERE / "READING-WEB.md"
    if web.exists(): out += ["", web.read_text().strip(), ""]
    out += ["<script>",
            "document.querySelectorAll('.ex a.play[data-player]').forEach(a=>a.addEventListener('click',e=>{",
            " e.preventDefault(); const f=document.createElement('iframe'); f.src=a.dataset.player; f.allow='autoplay; fullscreen; picture-in-picture'; f.allowFullscreen=true; a.replaceWith(f);}));",
            "</script>"]
    (HERE / "index.md").write_text("\n".join(out))
    CACHE.write_text(json.dumps(cache, indent=0))
    subprocess.run([sys.executable, str(RENDER), str(HERE / "index.md")], check=True)
    # the page's own face, appended once to the rendered html (render.py owns the template; this is the page's style block)
    h = (HERE / "index.html").read_text()
    face = (HERE / "face.css").read_text()
    if "/* motion gallery */" not in h:
        h = h.replace("</style>", f"/* motion gallery */\n{face}\n</style>", 1)
        (HERE / "index.html").write_text(h)
    print(f"{total} examples →", HERE / "index.html")

if __name__ == "__main__":
    main()
