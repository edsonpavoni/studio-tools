"""fetch.py: one function, `fetch_many(urls) -> {url: Page}`.

Engine: Crawl4AI (local headless Chromium) by default. Fallback: Firecrawl cloud,
free tier only, used for a source marked `engine: firecrawl` in sources.yaml or when
the local engine fails twice. The key lives in `system/secrets/firecrawl.txt`
(one line, `fc-...`), never here.

Cache: `~/.cache/borogodo/<sha1>.md` (outside Dropbox), keyed by URL + day, so a
re-run on the same day costs nothing and a Monday run always fetches fresh.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

CACHE = Path.home() / ".cache" / "borogodo"
CACHE.mkdir(parents=True, exist_ok=True)
ROOT = Path(__file__).resolve().parents[2]  # 0000 AI/
SECRET = ROOT / "system" / "secrets" / "firecrawl.txt"


@dataclass
class Page:
    url: str
    ok: bool
    status: int | None
    markdown: str = ""
    fit: str = ""
    links: list[dict] = field(default_factory=list)
    engine: str = "crawl4ai"
    error: str = ""
    final_url: str = ""   # where the request landed, when it is not the URL asked for (Firecrawl only)


def _key(url: str, day: str) -> Path:
    return CACHE / (hashlib.sha1(f"{day} {url}".encode()).hexdigest() + ".json")


def _today() -> str:
    return dt.date.today().isoformat()


def _from_cache(url: str) -> Page | None:
    p = _key(url, _today())
    if p.exists():
        d = json.loads(p.read_text())
        return Page(**d)
    return None


def _to_cache(page: Page) -> None:
    _key(page.url, _today()).write_text(json.dumps(page.__dict__))


async def _crawl4ai(urls: list[str], concurrency: int = 4) -> dict[str, Page]:
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig

    out: dict[str, Page] = {}
    cfg = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        page_timeout=60000,
        delay_before_return_html=1.5,
        remove_overlay_elements=True,  # cookie walls (ArtConnect) were the whole "fit" text on Oct 12
        scan_full_page=True,   # scroll, so infinite-scroll listings (ArtConnect) load
        scroll_delay=0.4,
        verbose=False,
    )
    sem = asyncio.Semaphore(concurrency)
    async with AsyncWebCrawler(config=BrowserConfig(headless=True, verbose=False)) as crawler:

        async def one(u: str) -> None:
            async with sem:
                try:
                    r = await crawler.arun(u, config=cfg)
                    md = r.markdown
                    raw = getattr(md, "raw_markdown", None) or str(md or "")
                    fit = getattr(md, "fit_markdown", None) or raw
                    if len(fit) < 600 < len(raw):  # fit collapsed to a banner: keep the page
                        fit = raw
                    links = (r.links or {}).get("internal", []) + (r.links or {}).get("external", [])
                    out[u] = Page(u, bool(r.success), r.status_code, raw, fit,
                                  [{"href": l.get("href"), "text": l.get("text")} for l in links],
                                  "crawl4ai", "" if r.success else str(r.error_message)[:300])
                except Exception as e:  # noqa: BLE001
                    out[u] = Page(u, False, None, error=repr(e)[:300])

        await asyncio.gather(*(one(u) for u in urls))
    return out


# A page that answers HTTP 200 and is not the page: a soft 404 (CODAworx /rfps/, ~500 chars), an error body
# (Bandadas "AccessDenied") or a parked domain (space-art-tanegashima.jp on the Rakko market, ~3,000 chars).
# Only looked for in a short body, so a long real page that happens to say "access denied" still reads.
SOFT_LIMIT = 5000
SOFT_FAIL = re.compile(
    r"(?i)page not found|404 not found|error 404|accessdenied|access denied|"
    r"domain (?:name )?(?:\S+ ){0,3}?(?:is |may be )?(?:for sale|parked)|buy this domain|get this domain|parked domain|"
    r"rakko|ラッコドメイン|ドメイン(?:を|の)?(?:販売|売買|売却|購入)|sedo\.com|sedoparking|hugedomains|afternic|dan\.com/buy|"
    r"godaddy\.com/forsale|requête non autorisée|website under maintenance"
)
PARKING_HOST = re.compile(r"(?i)^https?://[^/]*(forsale\.godaddy\.com|sedo\.com|dan\.com|hugedomains\.com|afternic\.com|rakkodomain|rakko\.jp)")
RATE_LIMIT_SLEEP = 15  # seconds; the plan tested on Oct 12 allows 10 requests a minute and answers 429 "retry after 15s"


def soft_fail(md: str) -> str:
    """The marker that makes a short page a non-page ("" when it reads as a real page)."""
    if len(md) > SOFT_LIMIT:
        return ""
    m = SOFT_FAIL.search(re.sub(r"[\s#*_\\]+", " ", md))   # "The domain name / ## x.ch / is for sale!" is three lines
    return m.group(0) if m else ""


def _same_url(a: str, b: str) -> bool:
    norm = lambda u: re.sub(r"^https?://(www\.)?", "", (u or "").split("#")[0]).rstrip("/").lower()  # noqa: E731
    return norm(a) == norm(b)


def _firecrawl(url: str, country: str | None = None) -> Page:
    """One Firecrawl scrape. Inert without the key file. `country` (ISO code, e.g. FR) asks for an exit in that
    country: CNAP only answers from France. Always a live read (maxAge 0), never Firecrawl's cached copy."""
    if not SECRET.exists():
        return Page(url, False, None, engine="firecrawl", error="no key in system/secrets/firecrawl.txt")
    key = SECRET.read_text().strip()
    payload: dict = {"url": url, "formats": ["markdown", "links"], "maxAge": 0}
    if country:
        payload["location"] = {"country": str(country).upper()}
    body = json.dumps(payload).encode()
    d: dict = {}
    for attempt in (1, 2):
        req = urllib.request.Request(
            "https://api.firecrawl.dev/v2/scrape", data=body,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                d = json.loads(resp.read())
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt == 1:   # rate limit: wait and try once more, do not mark the page failed
                print(f"  … firecrawl 429 on {url}: sleeping {RATE_LIMIT_SLEEP}s, then one retry", file=sys.stderr)
                time.sleep(RATE_LIMIT_SLEEP)
                continue
            return Page(url, False, e.code, engine="firecrawl", error=f"firecrawl HTTP {e.code} {e.reason}"[:300])
        except Exception as e:  # noqa: BLE001
            return Page(url, False, None, engine="firecrawl", error=repr(e)[:300])
    data = d.get("data") or {}
    meta = data.get("metadata") or {}
    md = data.get("markdown") or ""
    links = [{"href": l, "text": ""} for l in data.get("links") or []]
    try:
        status = int(meta.get("statusCode") or 200)
    except (TypeError, ValueError):
        status = 200
    final = meta.get("url") or ""
    if not final or _same_url(final, url):
        final = ""
    else:
        print(f"  ↪ firecrawl: {url} redirects to {final}", file=sys.stderr)
    error = ""
    if d.get("success") is False:
        error = f"firecrawl: {d.get('error') or 'success false'}"
    elif status >= 400:
        error = f"HTTP {status} (the site's own status, via firecrawl)"
    elif not md:
        error = "firecrawl: empty page"
    elif PARKING_HOST.search(final):
        error = f"parked domain: lands on {final[:80]}"
    elif soft_fail(md):
        error = f"soft 404 or parked page: '{soft_fail(md)}' in a {len(md)}-char body"
    return Page(url, not error, status, md, md, links, "firecrawl", error[:300], final)


def fetch_many(urls: list[str], engine: str = "crawl4ai", use_cache: bool = True,
               country: str | dict[str, str] | None = None) -> dict[str, Page]:
    """Fetch every URL (deduped), from today's cache when possible. `country`: one ISO code for all the URLs or
    {url: code}; it only reaches Firecrawl (the engine or the fallback), the local browser has no exit to choose."""
    urls = list(dict.fromkeys(u for u in urls if u))
    where = (lambda u: country.get(u)) if isinstance(country, dict) else (lambda u: country)
    out: dict[str, Page] = {}
    todo: list[str] = []
    for u in urls:
        c = _from_cache(u) if use_cache else None
        if c and c.ok:
            out[u] = c
        else:
            todo.append(u)
    if todo:
        if engine == "firecrawl":
            for u in todo:
                out[u] = _firecrawl(u, where(u))
        else:
            got = asyncio.run(_crawl4ai(todo))
            out.update(got)
            # fallback: anything the local browser could not read
            for u in todo:
                if not out[u].ok and SECRET.exists():
                    out[u] = _firecrawl(u, where(u))
        for u in todo:
            if out[u].ok:
                _to_cache(out[u])
    return out


_WS = re.compile(r"[ \t]+")


def clean(md: str, limit: int = 0) -> str:
    """Markdown → plain-ish text: drop images, keep link texts, collapse whitespace."""
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", md)
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    md = re.sub(r"[*_`#>]+", " ", md)
    md = _WS.sub(" ", md)
    md = re.sub(r"\s*\n\s*", "\n", md).strip()
    return md[:limit] + ("…" if limit and len(md) > limit else "") if limit else md


if __name__ == "__main__":
    import sys

    for u, p in fetch_many(sys.argv[1:], use_cache=False).items():
        print(p.ok, p.status, p.engine, len(p.markdown), u, p.error)
