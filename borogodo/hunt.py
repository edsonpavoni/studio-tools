#!/usr/bin/env python3
"""hunt.py: the Monday crawl.

Reads sources.yaml, fetches every listing page, pulls the item links out of the
markdown, drops what state/seen.json already knows, fetches the new items' own
pages, and writes runs/<date>/digest.md + pages/ + stats.json.

No LLM in here. Claude reads the digest (/borogodo) and does the judging.

  ./run.sh                   # the Monday run
  ./run.sh --only nyfa colossal
  ./run.sh --dry             # fetch + extract, do not touch seen.json
  ./run.sh --baseline        # first run: mark everything seen, still write the digest
  ./run.sh --selftest        # three known pages must read; relative links and the soft-404 check (offline)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import html
import re
import sys
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, urlunparse

import yaml

from fetch import SECRET, Page, clean, fetch_many

HERE = Path(__file__).resolve().parent
STATE = HERE / "state"
RUNS = HERE / "runs"
SEEN = STATE / "seen.json"
# [text](url) or [text](url "title"). The href may be relative (/rfp/…, ../x, ?page=2): extract_items resolves it against the page URL.
LINK = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\(<?([^)\s<>]+)>?(?:\s+\"[^\"]*\")?\)")
DATE = re.compile(
    r"(?i)\b((?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}"
    r"|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?,?\s+\d{4}"
    r"|\d{1,2}/\d{1,2}/\d{4}|\d{4}-\d{2}-\d{2})\b"
)
DEADLINE = re.compile(r"(?i)(deadline|due|closes?|apply by|submissions? (?:close|due)|until)[^\n]{0,60}")
MONEY = re.compile(r"(?:[$€£]\s?\d[\d,.]*\s?[kK]?|\b\d[\d,.]*\s?(?:USD|EUR|GBP|BRL|R\$)|\bR\$\s?\d[\d,.]*)")
NOISE_TITLES = re.compile(r"(?i)^(see more|read more|enter now|apply(?: now)?|more|details|learn more|visit|website|"
                          r"weiterlesen|mehr erfahren|lire la suite|en savoir plus|leer m[aá]s|ver m[aá]s|saiba mais)?\s*[-→>.…]*\s*$")
RELATIVE = re.compile(r"(?i)\b(?:in\s+)?(\d{1,3})\s+days?(?:\s+remaining|\s+left)?\b|\b(today|tomorrow)\b", re.I)
GLOBAL_EXCLUDE = re.compile(r"(?i)(facebook\.com|pinterest\.com|twitter\.com|//(www\.)?x\.com/|instagram\.com|linkedin\.com|threads\.net|"
                            r"mailto:|wp-content/|/feed/?$|newsletter|patreon\.com|\.shop/|/shop/?$|youtube\.com|tiktok\.com|"
                            r"sharer|/tag/|/category/|/author/|privacy|terms|login|sign-?in|sign-?up)")


def canon(url: str) -> str:
    """Canonical URL for dedupe: no fragment, no tracking params, no trailing slash noise."""
    p = urlparse(url.strip())
    q = {k: v for k, v in parse_qs(p.query).items() if not k.startswith(("utm_", "fbclid", "gclid", "ref"))}
    path = p.path.rstrip("/") or "/"
    return urlunparse((p.scheme.lower(), p.netloc.lower(), path, "", urlencode(q, doseq=True), ""))


def load_seen() -> dict:
    if SEEN.exists():
        return json.loads(SEEN.read_text())
    return {"items": {}, "runs": []}


def save_seen(seen: dict) -> None:
    STATE.mkdir(exist_ok=True)
    SEEN.write_text(json.dumps(seen, indent=1, ensure_ascii=False))


CARD_CUT = re.compile(r"(?i)\s*\b(application fee|entry fee|event dates?|deadline|posted)\b.*$")
SECTION_SEGMENT = re.compile(r"(?i)^(opportunit(y|ies)|calls?|open-calls?|news|items?|posts?|pages?|editais|oportunidades?)$")


def _generic_segment(s: str) -> bool:
    """A path segment that cannot be a title: short (≤ 5 chars), ALL-CAPS (CAFE), or a number (18333)."""
    return len(s) <= 5 or s.isdigit() or (s.isupper() and s.isalpha())


def slug_title(url: str, text: str = "") -> str:
    """Title from the URL slug: the last meaningful path segment, file extension and uuid suffix stripped.
    Generic tail segments (…/18333/CAFE, …/foo/123) are skipped; when none is left the first line of
    the link text (`text`) is used, cut before the card's fee/deadline fields, ~100 chars."""
    seg = [x for x in urlparse(url).path.split("/") if x]
    seg = [re.sub(r"\.(html?|php|aspx?|jsp|pdf)$", "", x, flags=re.I) for x in seg]  # Bronx Arts: slug.html
    seg = [re.sub(r"-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", "", x) for x in seg]  # uuid suffix
    good = list(seg)
    while good and _generic_segment(good[-1]):
        good.pop()
    skipped = len(seg) - len(good)
    first = (text or "").strip().split("\n")[0].strip()
    if first and not NOISE_TITLES.match(first):
        first = CARD_CUT.sub("", first).strip() or first
        if len(first) > 100:
            first = first[:100].rsplit(" ", 1)[0]
    else:
        first = ""
    # the tail was generic: the link text wins when it says more than the segment left (…/opportunity/18333/CAFE)
    if not good or (skipped and first and (len(first) > len(good[-1]) or SECTION_SEGMENT.match(good[-1]))):
        if first:
            return first
        if not seg:
            return url
        good = good or [seg[-1]]
    return re.sub(r"[-_]+", " ", good[-1]).strip().capitalize()


def find_deadline(text: str, fallback: bool = True) -> str:
    """A date near a deadline word; else a relative 'in N days'; else (if fallback) any date."""
    dl = DEADLINE.search(text)
    if dl:
        d = DATE.search(dl.group(0))
        if d:
            return d.group(0)
    r = RELATIVE.search(text)
    if r:
        if r.group(1):
            return (dt.date.today() + dt.timedelta(days=int(r.group(1)))).isoformat() + f" (in {int(r.group(1))} d)"
        return (dt.date.today() + dt.timedelta(days=1 if r.group(2).lower() == "tomorrow" else 0)).isoformat()
    if fallback:
        d = DATE.search(text)
        if d:
            return d.group(0)
    return ""


def extract_items(page: Page, src: dict, item_re: re.Pattern, exclude_re: re.Pattern | None) -> list[dict]:
    """Walk the markdown, take every link whose href matches `item`, and the text
    that follows it up to the next item link as the snippet."""
    md = page.markdown or ""
    # relative hrefs (CODAworx: /rfp/rfp-detail/…) are resolved against the page URL; what is not http(s) after that
    # (#anchor, mailto:, javascript:, tel:) is not a link to an item
    hits = [(m.start(), m.end(), m.group(1), urljoin(page.url, m.group(2))) for m in LINK.finditer(md)
            if not m.group(2).startswith("#")]
    hits = [h for h in hits if h[3].startswith(("http://", "https://"))]
    idx = [i for i, (_, _, _, href) in enumerate(hits)
           if item_re.search(href) and not (exclude_re and exclude_re.search(href))
           and not GLOBAL_EXCLUDE.search(href)]
    items: list[dict] = []
    by_url: dict[str, dict] = {}
    for n, i in enumerate(idx):
        start, end, text, href = hits[i]
        nxt = hits[idx[n + 1]][0] if n + 1 < len(idx) else min(len(md), end + 1500)
        title = link_text = clean(text)
        block = clean(md[start:nxt], 700)
        if src.get("text_before"):
            # the item's text sits ABOVE its link (Telegram: the permalink closes the post). The first
            # item on the page has no clean start, so it is skipped (it is the oldest post anyway).
            if n == 0:
                continue
            block = clean(md[hits[idx[n - 1]][1]:start], 700)
            lines = block.split("\n")   # the first line long enough to be a title (skips the channel-name header)
            title = link_text = next((l for l in lines if len(l) > 30), lines[0])[:140]
        if "\n" in title and len(title) <= 120:
            title = title.split("\n")[0].strip() or title   # a short multi-line card (登竜門): its first line is the title
        key = canon(href)
        if key in by_url:
            # same URL again (a "See more" link): keep the longer title, longer block
            it = by_url[key]
            title = title.split("\n")[0].strip() or title
            # `title_link: true`: a title that was only a slug fallback (the first link was an image) gives way to the
            # first link that has a text of its own, even a shorter one
            if ((len(title) > len(it["title"]) or it.get("_slug")) and not NOISE_TITLES.match(title)
                    and src.get("title_from_slug") != "strict"):
                it["title"] = title[:200]
                it.pop("_slug", None)
            if len(block) > len(it["snippet"]):
                it["snippet"] = block
            continue
        if NOISE_TITLES.match(title):
            # title is noise; take the first line of the block instead
            title = block.split("\n")[0][:140]
        if src.get("title_from_slug") or len(title) > 120 or NOISE_TITLES.match(title):
            # the link text is a whole card (deadlinecalls): the slug is the cleaner title; when the slug
            # is only generic tokens (…/18333/CAFE) the link text's first line is used instead
            title = slug_title(href, link_text if not NOISE_TITLES.match(link_text) else title)
        it = {"title": title[:200], "url": href, "key": key, "snippet": block, "source": src["name"]}
        if src.get("title_link") and not link_text.strip():
            it["_slug"] = True   # `title_link: true` (IGBK): this link had no text (an image), so the title above is a fallback
        by_url[key] = it
        items.append(it)
    return finish_items(items, src)


def finish_items(items: list[dict], src: dict) -> list[dict]:
    """The source's keep/drop filters, then a deadline and a money guess for each item."""
    keep = src.get("keep_if_title")
    if keep:
        kr = re.compile(keep)
        items = [it for it in items if kr.search(it["title"]) or kr.search(it["snippet"][:200])]
    drop = src.get("drop_if")
    if drop:
        dr = re.compile(drop)
        items = [it for it in items if not (dr.search(it["title"]) or dr.search(it["snippet"][:200]))]
    for it in items:
        it.pop("_slug", None)
        it["deadline"] = it.get("deadline") or find_deadline(it["snippet"], src.get("date_fallback", True))
        m = MONEY.findall(it["snippet"])
        it["money"] = ", ".join(dict.fromkeys(x.strip() for x in m))[:60]
    return items


UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"


def json_items(src: dict) -> list[dict] | None:
    """type: json. One GET with urllib (no browser), the list at `items_path` (dotted), one item per row.
    Keys: title_key, url_key or url_template ("https://…/{id}", filled from the row), deadline_key,
    snippet_keys, where ({key: value}, rows must match). Returns None when the API cannot be read."""
    try:
        req = urllib.request.Request(src["url"], headers={"User-Agent": UA, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            rows = json.loads(resp.read())
        for k in filter(None, str(src.get("items_path", "")).split(".")):
            rows = rows[k]
    except Exception as e:  # noqa: BLE001
        print(f"  ✗ {src['name']}: {src['url']} {e!r}"[:300], file=sys.stderr)
        return None
    items: list[dict] = []
    for r in rows:
        if any(r.get(k) != v for k, v in (src.get("where") or {}).items()):
            continue
        url = str(r.get(src["url_key"]) or "") if src.get("url_key") else src["url_template"].format(**r)
        title = clean(str(r.get(src.get("title_key", "title")) or ""))
        if not url or not title:
            continue
        parts = [str(r[k]) for k in src.get("snippet_keys", []) if r.get(k)]
        snippet = clean(html.unescape(re.sub(r"<[^>]+>", " ", "\n".join(parts))), 700)
        items.append({"title": title[:200], "url": url, "key": canon(url), "snippet": snippet, "source": src["name"],
                      "deadline": str(r.get(src.get("deadline_key", "")) or "")[:10]})
    return finish_items(items, src)


def html_page(src: dict) -> Page | None:
    """type: html. For a listing whose cards are in the server's HTML but not in the browser's markdown (Ars Electronica:
    the whole card is one <a> that leaves the site). One GET with urllib; every match of the `card` regex is one item:
    its first href, the link's title attribute (else the first line of its text) and its text become
    "[title](href)" + text, which extract_items then reads like any listing. Returns None when the page cannot be read."""
    try:
        req = urllib.request.Request(src["url"], headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print(f"  ✗ {src['name']}: {src['url']} {e!r}"[:300], file=sys.stderr)
        return None
    blocks = []
    for m in re.finditer(src["card"], raw):
        card = m.group(0)
        href = re.search(r"""href\s*=\s*["']([^"']+)["']""", card)
        if not href:
            continue
        text = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", card)
        text = re.sub(r"</(?:span|h\d|p|div|li)>|<br\s*/?>", "\n", text)
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))
        text = "\n".join(l for l in (re.sub(r"\s+", " ", l).strip() for l in text.split("\n")) if l)
        t = re.search(r"""title\s*=\s*(["'])(.*?)\1""", card)
        title = html.unescape(t.group(2)).strip() if t and t.group(2).strip() else text.split("\n")[0]
        title = re.sub(r"[\[\]]", "", title)
        blocks.append(f"[{title}]({html.unescape(href.group(1)).strip()})\n{text}")
    md = "\n\n".join(blocks)
    return Page(src["url"], True, 200, md, md, [], "urllib")


def load_blocklist() -> list[tuple[re.Pattern, str]]:
    f = HERE / "blocklist.yaml"
    if not f.exists():
        return []
    today = dt.date.today()
    rules = []
    for b in yaml.safe_load(f.read_text()).get("block", []):
        until = b.get("until")
        if until and dt.date.fromisoformat(str(until)) <= today:
            continue  # the block has expired: a new cycle may be open
        rules.append((re.compile(b["match"], re.I), b.get("reason", "")))
    return rules


def blocked_by(it: dict, rules) -> str:
    hay = f"{it['title']} {it['url']} {it['snippet'][:400]}"
    for rx, reason in rules:
        if rx.search(hay):
            return reason or rx.pattern
    return ""


def round_robin(pending: list[tuple[str, dict]], cap: int) -> list[tuple[str, dict]]:
    """Take one pending (engine, item) per source in turn, sources in first-seen order, until `cap`."""
    queues: dict[str, list[tuple[str, dict]]] = {}
    for e, it in pending:
        queues.setdefault(it["source"], []).append((e, it))
    out: list[tuple[str, dict]] = []
    while len(out) < cap and any(queues.values()):
        for name in list(queues):
            if queues[name]:
                out.append(queues[name].pop(0))
                if len(out) >= cap:
                    break
    return out


def run_watch(args: argparse.Namespace) -> list[dict]:
    """Fetch every watch page, compare with last week's text, return what changed."""
    f = HERE / "watch.yaml"
    if not f.exists():
        return []
    cfg = yaml.safe_load(f.read_text())["watch"]
    (STATE / "watch").mkdir(parents=True, exist_ok=True)
    # entries marked `engine: firecrawl` cannot be read by the local browser; without the key they are "blocked", not "failed"
    fc = [w["url"] for w in cfg if w.get("engine") == "firecrawl"]
    where = {w["url"]: w["country"] for w in cfg if w.get("country")}   # `country: FR` = Firecrawl exit in that country
    pages = fetch_many([w["url"] for w in cfg if w.get("engine") != "firecrawl"], use_cache=not args.fresh, country=where)
    if fc and SECRET.exists():
        pages.update(fetch_many(fc, engine="firecrawl", use_cache=not args.fresh, country=where))
    changes: list[dict] = []
    for w in cfg:
        p = pages.get(w["url"])
        snap = STATE / "watch" / f"{w['name']}.md"
        if w.get("engine") == "firecrawl" and not SECRET.exists():
            changes.append({**w, "status": "blocked", "error": "needs Firecrawl key"})
            continue
        if not p or not p.ok:
            changes.append({**w, "status": "failed", "error": (p.error if p else "no page")[:120]})
            continue
        text = clean(p.fit or p.markdown)
        lines = [l for l in text.split("\n") if len(l) > 20]
        if snap.exists():
            old = [l for l in snap.read_text().split("\n") if len(l) > 20]
            oset, nset = set(old), set(lines)
            added = [l for l in lines if l not in oset]
            removed = [l for l in old if l not in nset]
            if added or removed:
                changes.append({**w, "status": "changed", "added": added[:25], "removed": removed[:10]})
        else:
            changes.append({**w, "status": "first"})
        if not args.dry:
            snap.write_text(text)
    return changes


def watch_digest(changes: list[dict]) -> list[str]:
    """The digest's "Watched official pages" section: what changed, then the failures, then the pages we cannot read."""
    if not changes:
        return []
    ch = [c for c in changes if c["status"] == "changed"]
    fs = [c for c in changes if c["status"] == "first"]
    fl = [c for c in changes if c["status"] == "failed"]
    bl = [c for c in changes if c["status"] == "blocked"]
    lines = ["## Watched official pages", "",
             f"{len(ch)} changed · {len(fs)} first snapshot · {len(fl)} failed · {len(bl)} blocked", ""]
    for c in ch:
        lines += [f"### {c['name']} — {c.get('why', '')}", f"{c['url']}", ""]
        lines += [f"+ {l[:200]}" for l in c["added"]]
        lines += [f"- {l[:160]}" for l in c["removed"]]
        lines.append("")
    if fl:
        lines += ["Failed: " + ", ".join(f"{c['name']} ({c['error'][:40]})" for c in fl), ""]
    if bl:
        lines += ["Blocked (need the Firecrawl key or a hand check): " + ", ".join(c["name"] for c in bl), ""]
    return lines


def run(args: argparse.Namespace) -> int:
    cfg = yaml.safe_load((HERE / "sources.yaml").read_text())
    sources = cfg["sources"]
    if args.only:
        sources = [s for s in sources if s["name"] in args.only]
    seen = load_seen()
    today = dt.date.today().isoformat()
    # a dry run or a partial (--only) run never overwrites the day's real digest
    out = RUNS / (today + ("-dry" if args.dry else "-partial" if args.only else ""))
    (out / "pages").mkdir(parents=True, exist_ok=True)
    stats = {"date": today, "sources": {}, "new": 0, "seen": 0}
    new_by_source: dict[str, list[dict]] = {}
    pending_follow: list[tuple[str, dict]] = []
    rules = load_blocklist()
    blocked: list[dict] = []
    stats["blocked"] = 0
    src_country = {s["name"]: s["country"] for s in sources if s.get("country")}   # Firecrawl exit country, per source
    need_key: list[str] = []   # `engine: firecrawl` sources skipped because the key file does not exist

    # 1. listing pages, grouped by engine
    for engine in ("crawl4ai", "firecrawl"):
        batch = [s for s in sources if s.get("engine", "crawl4ai") == engine]
        urls = [u for s in batch if s.get("type") not in ("json", "html") for u in (s.get("urls") or [s.get("url")])]
        if not batch:
            continue
        if engine == "firecrawl" and not SECRET.exists():
            # no key: these sources are skipped, not failed (same rule as the watch pages marked `engine: firecrawl`)
            for s in batch:
                n = len(s.get("urls") or [s.get("url")])
                stats["sources"][s["name"]] = {"pages_ok": 0, "pages": n, "items": 0, "new": 0, "blocked": True}
                new_by_source[s["name"]] = []
                need_key.append(s["name"])
                print(f"  {s['name']:<24} skipped: needs the Firecrawl key ({n} page{'s' if n != 1 else ''})")
            continue
        where = {u: s["country"] for s in batch if s.get("country") for u in (s.get("urls") or [s.get("url")])}
        pages = fetch_many(urls, engine=engine, use_cache=not args.fresh, country=where) if urls else {}
        for s in batch:
            is_json = s.get("type") == "json"   # an API, read with urllib; no item regex, no browser
            item_re = None if is_json else re.compile(s["item"])
            excl = re.compile(s["exclude"]) if s.get("exclude") else None
            s_urls = s.get("urls") or [s["url"]]
            items: list[dict] = []
            ok = 0
            if is_json:
                got = json_items(s)
                ok, items = (0, []) if got is None else (1, got)
            if s.get("type") == "html":   # cards read from the server's HTML with urllib, then the normal extraction
                pages = {**pages, s["url"]: html_page(s)}
            for u in ([] if is_json else s_urls):
                p = pages.get(u)
                if not p or not p.ok:
                    print(f"  ✗ {s['name']}: {u} {p.error if p else 'no page'}", file=sys.stderr)
                    continue
                ok += 1
                items += extract_items(p, s, item_re, excl)
            # roundup: the "items" are posts; fetch the NEW posts and parse them for real items
            if s.get("type") == "roundup":
                posts = [it for it in items if it["key"] not in seen["items"]]
                if args.baseline and not args.all_roundups:
                    posts = posts[:1]  # on the first run read only the latest roundup
                for it in items:
                    seen["items"].setdefault(it["key"], {"first": today, "source": s["name"], "title": it["title"], "post": True})
                real: list[dict] = []
                if posts:
                    ppages = fetch_many([it["url"] for it in posts], engine=engine, use_cache=not args.fresh,
                                        country=s.get("country"))
                    rr = re.compile(s["roundup_item"])
                    for it in posts:
                        pp = ppages.get(it["url"])
                        if pp and pp.ok:
                            got = extract_items(pp, s, rr, None)
                            for g in got:
                                g["via"] = it["url"]
                            real += got
                items = real
            dedup: dict[str, dict] = {}
            for it in items:
                dedup.setdefault(it["key"], it)
            items = list(dedup.values())
            fresh = [it for it in items if it["key"] not in seen["items"]]
            for it in fresh:
                why = blocked_by(it, rules)
                if why:
                    it["blocked"] = why
                    blocked.append(it)
            fresh = [it for it in fresh if not it.get("blocked")]
            stats["sources"][s["name"]] = {"pages_ok": ok, "pages": len(s_urls), "items": len(items), "new": len(fresh)}
            stats["new"] += len(fresh)
            stats["seen"] += len(items) - len(fresh)
            new_by_source[s["name"]] = fresh
            for it in fresh:
                if s.get("follow", True) and not is_json:
                    pending_follow.append((engine, it))
            print(f"  {s['name']:<24} pages {ok}/{len(s_urls)}  items {len(items):>3}  new {len(fresh):>3}")

    # 2. detail pages for the new items (capped per run, round-robin across sources so one
    #    flooding source cannot starve the rest: one pending item per source in turn until the cap)
    pending_follow = round_robin(pending_follow, args.follow_cap)
    if pending_follow and not args.no_follow:
        for engine in ("crawl4ai", "firecrawl"):
            urls = [it["url"] for e, it in pending_follow if e == engine]
            if not urls:
                continue
            where = {it["url"]: src_country[it["source"]] for e, it in pending_follow if it["source"] in src_country}
            pages = fetch_many(urls, engine=engine, use_cache=not args.fresh, country=where)
            for e, it in pending_follow:
                p = pages.get(it["url"])
                if p and p.ok:
                    slug = re.sub(r"[^a-z0-9]+", "-", it["title"].lower())[:60].strip("-") or "item"
                    fn = out / "pages" / f"{it['source']}__{slug}.md"
                    fn.write_text(f"# {it['title']}\n\n{it['url']}\n\n" + clean(p.fit or p.markdown, 8000))
                    it["page"] = fn.name
                    # a better deadline/money read from the full page
                    body = clean(p.fit or p.markdown)
                    if not it["deadline"]:
                        it["deadline"] = find_deadline(body, False)
                    if not it["money"]:
                        it["money"] = ", ".join(dict.fromkeys(x.strip() for x in MONEY.findall(body)))[:60]

    # 2b. watch pages
    changes = [] if (args.no_watch or args.only) else run_watch(args)
    stats["watch"] = {"changed": sum(c["status"] == "changed" for c in changes),
                      "failed": sum(c["status"] == "failed" for c in changes),
                      "first": sum(c["status"] == "first" for c in changes),
                      "blocked": sum(c["status"] == "blocked" for c in changes)}
    stats["blocked"] = len(blocked)

    # 3. digest
    lines = [f"# borogodo digest, {today}", "",
             f"{stats['new']} new items from {len(stats['sources']) - len(need_key)} sources "
             f"({stats['seen']} already seen). Read with `/borogodo`. Nothing here is verified yet.", ""]
    failed = [n for n, v in stats["sources"].items() if v["pages_ok"] == 0 and not v.get("blocked")]
    if failed:
        lines += ["⚠️ **Sources that failed:** " + ", ".join(failed), ""]
    if need_key:
        lines += ["Sources skipped (need the Firecrawl key in `system/secrets/firecrawl.txt`): " + ", ".join(need_key), ""]
    stats["sources_blocked"] = len(need_key)
    for s in sources:
        fresh = new_by_source.get(s["name"], [])
        if not fresh:
            continue
        lines += [f"## {s['name']} ({len(fresh)} new)" + (f" — {s['note']}" if s.get("note") else ""), ""]
        for it in fresh:
            dl = f" · **{it['deadline']}**" if it["deadline"] else ""
            money = f" · {it['money']}" if it["money"] else ""
            pg = f" · [page](pages/{it['page']})" if it.get("page") else ""
            snippet = it["snippet"].replace("\n", " ")[:320]
            lines += [f"- **{it['title']}**{dl}{money} · [link]({it['url']}){pg}", f"  {snippet}", ""]
    lines += watch_digest(changes)
    if blocked:
        lines += [f"## Blocked by blocklist.yaml ({len(blocked)})", ""]
        lines += [f"- {it['title'][:90]} · {it['blocked']} · [link]({it['url']})" for it in blocked]
        lines.append("")
    (out / "digest.md").write_text("\n".join(lines))
    (out / "watch.json").write_text(json.dumps(changes, indent=1, ensure_ascii=False))
    (out / "items.json").write_text(json.dumps(new_by_source, indent=1, ensure_ascii=False))
    (out / "stats.json").write_text(json.dumps(stats, indent=1))

    # 4. memory
    if not args.dry:
        for name, fresh in new_by_source.items():
            for it in fresh:
                seen["items"][it["key"]] = {"first": today, "source": name, "title": it["title"], "deadline": it["deadline"]}
        for it in blocked:
            seen["items"][it["key"]] = {"first": today, "source": it["source"], "title": it["title"], "blocked": it["blocked"]}
        seen["runs"].append({"date": today, "new": stats["new"], "sources": len(stats["sources"]) - len(need_key)})
        save_seen(seen)
    print(f"\n→ {out / 'digest.md'}  ({stats['new']} new, {stats['blocked']} blocked, "
          f"{stats['watch']['changed']} watched pages changed, {stats['watch']['failed']} failed, "
          f"{stats['watch']['blocked']} watch pages blocked (Firecrawl)"
          + (f", {len(need_key)} sources skipped (Firecrawl)" if need_key else "") + ")")
    return 0


def selftest() -> int:
    pages = fetch_many(["https://deadlinecalls.com/calls/", "https://www.nyfa.org/opportunities/",
                        "https://www.thisiscolossal.com/category/opportunities/"], use_cache=False)
    bad = [u for u, p in pages.items() if not p.ok or len(p.markdown) < 2000]
    # offline: a relative item link resolves against the page URL; anchors and mailto: are not items; soft 404s are caught
    from fetch import soft_fail
    pg = Page("https://www.codaworx.com/directories/opencalls", True, 200,
              "[A call](/rfp/rfp-detail/a-call)\nBudget $ 10,000\n[B](https://www.codaworx.com/rfp/rfp-detail/b)\n[top](#top) [mail](mailto:x@y.z)")
    got = [it["url"] for it in extract_items(pg, {"name": "t"}, re.compile(r"codaworx\.com/rfp/rfp-detail/[a-z0-9-]+$|#top|mailto"), None)]
    if got != ["https://www.codaworx.com/rfp/rfp-detail/a-call", "https://www.codaworx.com/rfp/rfp-detail/b"]:
        bad.append(f"relative links: {got}")
    if not soft_fail("# Page not Found") or soft_fail("Open call, deadline Nov 3. " * 10):
        bad.append("soft_fail")
    print("selftest:", "OK" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="source names")
    ap.add_argument("--dry", action="store_true", help="do not update seen.json")
    ap.add_argument("--baseline", action="store_true", help="first run: latest roundup only")
    ap.add_argument("--all-roundups", action="store_true")
    ap.add_argument("--fresh", action="store_true", help="ignore today's cache")
    ap.add_argument("--no-follow", action="store_true")
    ap.add_argument("--no-watch", action="store_true", help="skip the watch pages")
    ap.add_argument("--watch-only", action="store_true")
    ap.add_argument("--follow-cap", type=int, default=120, help="detail pages per run, round-robin across sources")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.watch_only:
        res = run_watch(a)
        for c in res:
            print(c["status"], c["name"], c.get("error", ""), len(c.get("added", [])))
        print("watch:", ", ".join(f"{sum(c['status'] == k for c in res)} {k}" for k in ("changed", "first", "failed", "blocked")))
        sys.exit(0)
    sys.exit(selftest() if a.selftest else run(a))
