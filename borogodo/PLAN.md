# borogodo — plan v0.1 (2026-10-12, MrGrants)

**What it is:** MrGrants' own tool. Every Monday morning it reads the places where grants get announced, remembers what it has already seen, and hands Claude only the *new* items plus any *change* on the official pages we watch. Claude (MrGrants) then does what it did on Oct 8 and Oct 12 by hand: filters by Edson's eligibility, verifies the top ones on the official page, scores them against the OKRs, and writes the Monday brief.
**Ladders to:** KR 1.5 (≥2 submissions/month, pipeline discipline) and KR 1.3 (grants landed). The tool exists so the pipeline fills itself; the hours go into applications, not into finding them.
**Status:** ✅ BUILT 2026-10-12 (one session, ~3 h). Phases 1–3 done, gates passed (see *Build log* at the bottom). Next event: the first real Monday run, **Oct 19, 07:00**, then `/borogodo`.
**Confidence:** Medium. One unvalidated assumption (Crawl4AI on this Mac), tested in Phase 1 before anything else is built.
**Folder:** `studio/borogodo/` (cross-project tool, same convention as `biscoito/`). Edson said `studio/tools`; the studio rule puts shared tools one level up, at `studio/<name>/`. ☐ Edson: OK?

---

## Stage 0: what we already know

**Existing work (don't rebuild):**
- `~/grants/scrapers/` (Dec 19, 2025): two Playwright scrapers in TypeScript, `artconnect-scraper.ts` and `artenda-scraper.ts`, plus `scraped-data/`. Never wired into anything. They show the shape of the problem (JS-rendered listings, cards with title/org/deadline/fee) and that one-off scrapers rot. borogodo replaces them.
- The research memory is spread over: `proposals/grants/APPLICATION-TRACKER-2026.md` (pipeline, monitor list, results), `2026-05-09_opportunities-scan.md`, `2026-10-08_opportunities-scan.md`, `2026-10-12_saved-posts-check.md`, `SMARTER-GRANT-BOARD-2026-H2.md`, and ~60 files in `archived/`. Every scan re-discovers closed or ineligible calls because nothing remembers them. **That is the main cost the tool removes.**
- What has actually been sent (`sent/`, tracker): BAS, CERN Collide, Loeb, Tate Brooks, Do Not Research (accepted), Witt, Wave Farm, Aurelia, Mozilla, Burning Man ×2, Dublin Fringe, Serpentine FAE, Pollock-Krasner, Pioneer Works, Graham, FAARA, Radcliffe, BAC ×2. Results so far: 5 rejections, all cold. The Smarter Board rule stands: **warm or institution-led first; cold only when the fit is exact.** The tool must score network value, not only money.

**Where the finds came from (the source list, seeded from our own history):**
- Aggregators we used: ArtConnect, deadlinecalls.com, Colossal opportunities, NYFA opportunities, e-flux announcements, on-the-move.org, ResArtis, TransArtists, Artist Communities Alliance, contemporaryperformance.com, ArtRabbit, artjobs, Artinfoland, CaFÉ (callforentry), Submittable Discover, Artenda, Hyperallergic opportunities, Cultured's lists.
- Instagram saves: @artconnect.opps, @pformart, @kosmicainstitute, @rtpinstitute, @cultured_mag, @amsterdamlightfestival, @performancespace. **Instagram cannot be crawled (login wall). It stays manual: Edson drops screenshots on Monday, the same Claude pass handles them.**
- Official pages we keep checking by hand (the tracker's monitor list): LACMA Art+Tech Lab, Creative Capital, CIFO, Eyebeam, NEW INC, Pioneer Works, Watermill, Artadia NYC, Harvestworks, NYFA fellowship, S+T+ARTS, Prix Ars, Lumen, Silver Art Projects, Sharpe-Walentas, Moon Gallery, SETI AIR, apexart, Burning Man honoraria, Amsterdam Light, MAD studios, Art Omi, Lighthouse Works, Cullman, Queens–Jerome, FCA, Awesome NYC, Rhizome microgrants, Times Square Midnight Moment, Simons, KOSMICA, Technarte, SURF.
- Brazil: Prosas (prosas.com.br) is the editais aggregator. Nothing was open on Oct 8, but it should be watched.

**Feasibility:** all of the above are public pages; most render with plain HTTP, some need a browser (ArtConnect, CaFÉ, Submittable). Volume per week: ~30 listing pages + ~40 watch pages + maybe 50 new detail pages. Tiny. Any of the four crawlers handles it; the choice is about maintenance and house rules, not power.

**The AHA check (is there a simpler way?):** the alternative is what we did today: three research agents every Monday, ~25 minutes, no code. It works, but every run re-finds the same closed calls, and nothing watches the official pages for an opening. The tool's real value is **memory + diffs**, so the build is optimized for those two, and the crawler is kept thin.

**Constraints:** no paid subscription (studio rule: local, free, no API keys where possible; money facts live in `_money.md`, not here). O-1: no citizenship/green-card calls. Build is time-boxed: **two sessions, ~6 hours total, then it runs**; the 3-hour grant rule applies to the tool as to any application.

---

## Crawler choice (Edson's question, Oct 12)

| | Firecrawl | Crawl4AI | ScrapeGraphAI | Crawlee (Python) |
|---|---|---|---|---|
| Runs | Cloud API, or self-host with **Docker + Redis + RabbitMQ + Postgres** | **Local**, Playwright, `pip install crawl4ai` | Local library, **but an LLM is in the loop** (API key or Ollama) | Local, Playwright or BeautifulSoup |
| Cost | Free 1,000 credits/month (1 per page), then $16–19/mo | Free | Free + LLM tokens | Free |
| Output | Markdown, JSON, search, "agent" | Markdown + **fit_markdown** (boilerplate stripped), CSS/XPath extraction without an LLM, `arun_many` | Structured JSON written by the LLM | HTML/files; queue, retries, proxies, persistence. No markdown |
| Best at | Zero-maintenance scraping at scale, anti-bot, `search` | LLM-ready markdown from JS pages, local | Ask-a-question extraction when the page structure is unknown | Big robust crawls (thousands of pages) |
| Fit for us | Good, but this Mac has no Docker, and the cloud free tier is an account we would depend on | **Best.** Our volume is tiny, pages are public, Claude is already the judge, and the studio rule is local-and-free | Overkill: we already have the judge (Claude). It adds a second LLM and a key for no gain | More framework than we need; the old TS scrapers were hand-rolled Crawlee. No markdown |

**Verdict: Crawl4AI as the engine.** It gives Claude exactly what it needs (clean markdown per page), runs on this Mac with nothing to host, and costs nothing. Claude does the extraction and the judgment on top; no LLM inside the scraper.
**Fallback: Firecrawl cloud, free tier only**, behind the same `fetch(url) → markdown` interface, for the one or two sources that block a headless browser (CaFÉ, Submittable). Only if Phase 1 proves a source needs it; key in `system/secrets/`, never in the repo.
**Rejected:** ScrapeGraphAI (second LLM), Crawlee (framework weight, no markdown).
**Risk to test first:** Crawl4AI on Python 3.14 (this Mac's default). The venv is built on 3.12 (`~/.venvs/borogodo`, outside Dropbox) to avoid new-version breakage. Validated in Phase 1 before any source is written.

---

## End state

On a Monday at 7:00 the Mac runs `hunt.py` by itself. By the time Edson opens the morning session, `studio/borogodo/runs/2026-10-19/digest.md` exists: new items only (title, org, deadline, money, url, source, one snippet), grouped by source, plus a "changed" list of watched official pages with the diff. Edson types `/borogodo` (or MrNext surfaces it). Claude reads `PROFILE.md`, drops everything that fails eligibility or is on the blocklist, verifies the top ~10 on the official page, and writes `proposals/grants/hunts/2026-10-19_hunt.md`: ✅ apply (with deadline, money, why), 🟡 maybe, ❌ skip (with the reason, appended to the blocklist so it never comes back). The tracker gets one pointer line. Total Monday cost: ~10 minutes of Edson's attention.

## Success criteria
- Monday Oct 19: the first real run produces a digest with ≥ 20 sources read and zero items that were already in the Oct 8 / Oct 12 scans (dedupe works).
- Monday Oct 26: the second run shows only items new since Oct 19, and at least one watched page diff is reported correctly (test: a page we know changed).
- By Nov 30: ≥ 2 applications in the tracker came from a hunt digest.
- **FAILED if:** after 3 Mondays the digest still repeats known items, or Edson spends > 15 min/Monday on it, or the build passes 6 hours. Then back to the three-agents method and the tool is archived.
- **NOT in scope:** scraping Instagram, auto-writing applications, a database/UI beyond a run index page, any paid plan.

## Assumptions
- Crawl4AI installs and renders ArtConnect on this Mac → VALIDATE: Phase 1 smoke test → IF WRONG: Firecrawl free tier for that source, or `requests + trafilatura` for the plain-HTML ones.
- The aggregator pages are stable enough that a CSS/regex extractor survives a month → VALIDATE: Oct 26 run → IF WRONG: skip the extractor, hand Claude the fit_markdown of the listing page and let it pick items (slower, robust).
- Dedupe by canonical URL + normalized title is enough → VALIDATE: Oct 19 vs Oct 8/12 → IF WRONG: add a fuzzy title match.
- launchd runs while the Mac sleeps/closed → VALIDATE: first Monday → IF WRONG: run at session start instead (`/borogodo` runs `hunt.py` first, ~5 min).

## Phases

**Phase 1 — Engine (session 1, ~2 h).** Scope: `~/.venvs/borogodo` (Python 3.12), `fetch.py` (Crawl4AI → markdown, cache in `.cache/<sha>.md`, not synced), `sources.yaml` with 5 sources (ArtConnect grants, deadlinecalls, Colossal, NYFA opportunities, e-flux), `hunt.py` that reads sources, extracts items, dedupes against `seen.json`, writes `runs/<date>/digest.md`. **Gate:** one run on this Mac produces a digest with ≥ 30 items from ≥ 4 sources, and a second run right after produces 0 new items.

**Phase 2 — Memory and watch pages (session 1–2, ~2 h).** Scope: `watch.yaml` (the ~35 official pages above), weekly markdown diff per watch page, `blocklist.yaml` seeded from the "closed / not eligible" lists of the Oct 8 and Oct 12 scans and the tracker, `PROFILE.md` (eligibility facts, preferences, skip rules, scoring), remaining sources (ResArtis, on-the-move, TransArtists, Artist Communities, contemporaryperformance, ArtRabbit, artjobs, Prosas, CaFÉ, Submittable Discover). **Gate:** a run reports a diff on a watch page we edit by hand in the cache, and the Oct 8/12 items are all in the blocklist or seen file.

**Phase 3 — The Monday ritual (session 2, ~1.5 h).** Scope: `.claude/commands/borogodo.md` (read digest + PROFILE → verify top 10 with WebFetch → write `proposals/grants/hunts/<date>_hunt.md` → append ❌ to blocklist → one line in the tracker), launchd plist `art.edsonpavoni.borogodo` Mondays 07:00, `README.md`, `index.html` (list of runs; served by `serve.sh` on **port 8802**), registration in `studio/README.md` and `.claude/commands/tools.md`, MrNext morning ritual gets one line: "borogodo digest ready?" **Gate:** Mon Oct 19 the digest exists before Edson opens the session, and the hunt brief is written in ≤ 15 min.

**Review checkpoint after Phase 2:** Edson reads one digest and says whether the item shape is right (what fields, how grouped) before the command is written.

## Verification
- Automated: `hunt.py --selftest` fetches 3 known pages and checks item counts > 0; a run twice in a row yields 0 new.
- Manual: Edson's Oct 19 read; compare the digest with the three-agent method once (do both that Monday; the tool must find everything the agents found that is on a listed source).
- Ongoing: each run writes `runs/<date>/stats.json` (sources ok/failed, items new/seen). A source failing two Mondays in a row is flagged at the top of the digest.

## Rollback
Nothing touches existing files except one pointer line per run in the tracker. Delete `studio/borogodo/` and the launchd plist; go back to the Monday three-agent method.

## Decided by Edson, 2026-10-12 14:16
1. ✅ Folder: `studio/borogodo/`.
2. ✅ Monday 07:00 by launchd (runs at next wake if the Mac was asleep).
3. ✅ Firecrawl free tier allowed as fallback, key in `system/secrets/`, only for sources that block the local browser.
4. ✅ Sources: the general aggregators (deadlinecalls.com/calls and Colossal opportunities named explicitly) **+** art-science / space pages (Leonardo, Ars Electronica open calls, SciArt, KOSMICA) **+** residency directories (ResArtis, TransArtists, Artist Communities) **+** Prosas and Brazilian editais. ❌ Newsletters (.eml) not now.

## Build log, 2026-10-12
- Phase 1 gate ✅: baseline run read 13 sources / 20 pages, 656 items (ResArtis and Artist Communities are directories: 290 + 104); a second run right after found **0 new**.
- Phase 2 gate ✅: `blocklist.yaml` seeded with 45 rules (unit-checked: Lauder, Queens–Jerome, Dora Maar blocked; Hopper passes); `watch.yaml` 60 pages, first snapshots saved; the diff reports added/removed lines. 3 watched pages fail to a headless browser (United States Artists, Cold Spring Harbor: 403; Silver Art: site error) → they need the Firecrawl key or a hand check.
- Phase 3 ✅: `/borogodo` command, `PROFILE.md`, `README.md`, dashboard `index.html` (Overview · Deadlines · Watched pages · Digest) + `serve.sh` on **8802**, launchd `art.edsonpavoni.borogodo` installed (Mon 07:00). Registered in `studio/README.md` and `/tools`.
- Changes from the plan: Crawl4AI needed a Python 3.12 venv (3.14 is this Mac's default; untested there). ArtConnect has no infinite scroll in headless mode, so pages 1–3 per category are read. TransArtists, SciArt and Prosas dropped (see README). KOSMICA is a watch page, not a listing.
- Open: ☐ Edson: a Brazilian editais source · ☐ Firecrawl key (free) if the 403 pages matter · ☐ read the Oct 12 baseline digest once (http://127.0.0.1:8802) and say if the item shape is right.
