# borogodo 🎯

MrGrants' Monday hunt. Every Monday at 07:00 the Mac reads the pages where grant calls are announced, remembers what it has already seen, diffs the official pages we watch, and writes a digest. Then Claude (`/borogodo`) filters, verifies and writes the brief. **No LLM inside the crawler**; Claude is the judge.

**Built 2026-10-12.** Plan and decisions: `PLAN.md`. First real Monday: **Oct 19, 2026**.

**Look (2026-10-21):** on jeitinho. `index.html` links `studio.css` (synced copy; refresh with `python3 studio/jeitinho/transmute.py sync studio/borogodo`) and then `design/theme.css`, the page's own face. Load the `jeitinho` skill before touching the chrome. Sigil *drinking*.

## Run

```bash
"/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/borogodo/run.sh"          # the Monday run
./run.sh --only nyfa colossal      # some sources only (skips the watch pages)
./run.sh --dry                     # fetch + extract, do not update memory; writes runs/<date>-dry/
./run.sh --fresh                   # ignore today's page cache
./run.sh --watch-only              # just the watched official pages
./run.sh --selftest                # three known pages must read + offline checks (relative links, soft 404)
./run.sh --only <new> --baseline --no-follow   # after adding sources: mark what is there as seen (writes runs/<date>-partial/)
```

Output: `runs/<YYYY-MM-DD>/digest.md` (new items by source · watched pages that changed · blocked items), `pages/` (each new item's own page, cleaned, ≤ 8k chars), `items.json`, `watch.json`, `stats.json`.

Then in Claude Code: **`/borogodo`** → reads `PROFILE.md` + the digest → verifies the shortlist on the official pages → `proposals/grants/hunts/<date>_hunt.md` + blocklist lines + a tracker pointer.

Dashboard: `./serve.sh` → **http://127.0.0.1:8802**: Overview (counts, items per source, new items by deadline), Deadlines (every future deadline across runs, by week), Watched pages (diffs), Digest (the markdown).

## Files

| File | What |
|---|---|
| `sources.yaml` | The listing pages: **60 sources** (18 + 28 from the regional scouts on Oct 12 night + the Biennial Foundation news feed + 5 on Oct 13 morning: codaworx, and igbk, bbk-berlin, cnap, akimbo through Firecrawl + 8 from the second scouting pass on Oct 13: radartes, cipac, alternatif-art, devenir-art, culture-be, lightupthenorth, performingartsforum-ie, and art-it through Firecrawl; list by region below) with the regex that recognises an item link. Add a source: copy a block, `./run.sh --only <name> --dry`, read the dry digest. The bottom of the file lists every page tested and not wired, with the reason and the block that was tried. |
| `watch.yaml` | **377 official pages** diffed weekly (grouped by region; the biennial block, 21 pages, comes before the 83 pages of the second scouting pass, Oct 13, which are grouped by scout report at the end). 27 of them carry `engine: firecrawl`: the local browser cannot read them, so without the key they are reported as *blocked*, not failed. 242 carry an `expect` month. `why` says what it is, the money and who can apply; `expect: "<Month YYYY>"` is when the next cycle should open (for a window of three weeks or less it is the month before, and `why` starts with "Short window"). |
| `blocklist.yaml` | Calls we will not look at again, with the reason and an optional `until:` date (275 rules: most from the scouts' eligibility dead ends, 16 from the biennials scout incl. the pay-to-play biennials, 50 from the second scouting pass on Oct 13, 23 from Edson's "no" in the Decide view, handed off Oct 13). Claude appends to it. Ends with the "do not link" list of hijacked domains. |
| `scouting/` | The regional scout reports the sources, watch pages and blocklist rules came from (see *Scouting*). |
| `PROFILE.md` | Eligibility facts, skip rules, scoring, the brief's format. The heart of the Monday pass. |
| `hunt.py` / `fetch.py` | The crawl. Crawl4AI (local Chromium → markdown); Firecrawl free tier as fallback if `system/secrets/firecrawl.txt` exists. |
| `state/seen.json` | Memory: every item ever seen, by canonical URL. `state/watch/*.md` last week's text of each watched page. |
| `state/fx.json` | The exchange rates (per 1 USD) and the date behind the `(~$…)` values in `state/classified.json`. Taken Oct 13, 2026 from open.er-api.com; refresh it when converting again. |
| **Foreign money rule** | In a record's `money`, every amount in another currency carries its approximate US dollar value right after it: `€157,000 (~$175K)`, `JPY 2,500,000 (~$16K)`. The original figure stays as written; under $10K it is rounded to the nearest $100 (nearest $10 under $1K), above to the nearest $1K (Edson, Oct 13). |
| `runs/` | One folder per run. Dry runs go to `<date>-dry/`. |
| *(schedule)* | Monday 07:00, kept by Oraculo's runner since 2026-10-27: the `borogodo-crawl` entry under `schedules` in `studio/oraculo/tools.json` runs `run.sh` here (at the next wake if the Mac was asleep). Log: `~/Library/Logs/oraculo/borogodo-crawl.log`. The old LaunchAgent never ran after Oct 13 (a bare zsh agent cannot open Dropbox, "resource deadlock avoided"); its plists are in `launchd/old/`, the old log stays at `~/.cache/borogodo/launchd.log`. |

Python env: `~/.venvs/borogodo` (3.12, outside Dropbox). Page cache: `~/.cache/borogodo/` (one day). Rebuild the env: see `run.sh`.

## Sources by region (60)

| Region | Sources |
|---|---|
| General aggregators (10) | artconnect, deadlinecalls, colossal (roundup), nyfa, eflux, aaartsalliance, contemporaryperformance, artrabbit, onthemove, hyperallergic |
| NYC (1) | bronxarts |
| US public art + art-tech (6) | creativewest (CaFÉ), utah-publicart (national RFQ list), azarts, txarts, rhizome-community, codaworx (44 RFQs with budget and an eligibility line; local browser) |
| Brazil (3) | funarte, mapacultural, artvsm (PT newsletter archive) |
| Latin America + diaspora, Spain (7) | contemporaryand (C&), hipermedula, recursosculturales, pac, arteinformado, mesh (Mexico), radartes (Spanish, worldwide; a JSON feed of 850 calls, kept: free to enter and funded, 230 on Oct 13) |
| Europe (16) | visarte (CH), kunsten (BE), curatorspace + artquest (UK), visualartists-ie, exibart (IT), artinfoland (worldwide, light festivals); since Oct 13: cipac, alternatif-art, devenir-art (FR), culture-be (BE), lightupthenorth (UK light festivals), performingartsforum-ie (IE; mirrors Per Cent for Art briefs); **through Firecrawl only**: igbk (DE), bbk-berlin (DE), cnap (FR, needs `country: FR`) |
| Asia (8) | culture360 (ASEF), airj + jdn-art 登竜門 (Japan), taiwan-publicart (JSON API), artres-tw, clab (Taiwan), artscience-telegram (art+science channel); **through Firecrawl only**: art-it (Japan, 212 calls a page). Korea has no listing that passes; its boards are watch pages |
| Gulf, Africa, Canada (4) | sharjah (monthly roundup page), culturefundingwatch, rcaaq (Québec); **through Firecrawl only**: akimbo (Canada) |
| Residency directories (2) | resartis, artistcommunities |
| Art + science (2) | leonardo, arselectronica (3 calls on Oct 13; read from the server's HTML with `type: html` since Oct 13, because the browser's markdown drops the call cards) |
| Biennials (1) | biennialfoundation (news feed: director appointments and members' open calls, title-filtered) |

Four source shapes: `listing` (links on a page, the default), `roundup` (each new post is parsed for external links), `html` (one GET with urllib; every match of the `card` regex over the raw HTML is one item; for Ars Electronica), `json` (an API read with urllib: `items_path`, `title_key`, `url_key` or `url_template`, `deadline_key`, `snippet_keys`, `where`; used for the Taiwan public-art portal and Radartes). `title_link: true` (Oct 13) is for listings that link each item more than once with an image link first (IGBK): the first link that has a text gives the title, not the slug of the image link. `text_before: true` is for pages where the item's text sits above its link (the Telegram channel). Links written as `[text](url "title")` are read since Oct 12 night (kunsten, exibart, artres and Visual Artists Ireland need it). Relative links (`](/rfp/…)`) are resolved against the page URL since Oct 13 (CODAworx needs it; the 63 other listing pages gave the same items before and after).

**Firecrawl sources** (`engine: firecrawl`: igbk, bbk-berlin, cnap, akimbo, art-it): read only through Firecrawl. Without the key file they are skipped, listed in the digest as "Sources skipped (need the Firecrawl key)", marked `blocked: true` in `stats.json`, and do not count as failed sources. `country: FR` on a source or a watch page asks Firecrawl for an exit in that country (CNAP answers only from France); it also applies to the source's item pages. **The key file exists since Oct 13, 2026**, and all five were dry-run with it that day (igbk 26 items, bbk-berlin 24, cnap 27 over four type pages, akimbo 20, art-it 212; titles checked: real call titles) and baselined (`runs/2026-10-13-partial/`). They cost 8 credits a week (cnap is 4 pages), plus 1 per new item page for igbk, bbk-berlin, cnap and akimbo (art-it has `follow: false`). The German and French deadline labels ("Einreichungsfrist: 15-Okt-2026", "Date limite de dépôt") are not read by the date guess: the date is in the snippet.

**Credits (Oct 13).** With the key in place `fetch.py` also falls back to Firecrawl for any page the local browser fails on, so every run can spend credits: a Monday run is about 8 (the five sources) + 27 (watch pages marked `engine: firecrawl`) + the local failures of the day (5 on Oct 13: riyadh-art-opencalls, tuwaiq-sculpture, nyfa-iamp, princeton-hodder, first-plinth) + the new item pages of the four followed Firecrawl sources. About 810 credits were left on Oct 13, to last until Nov 12. Pass `--no-follow` on test runs. Today's page cache is shared by both engines: a page a scout read thin with the local browser earlier in the day is served from the cache even to an `engine: firecrawl` entry (seen Oct 13; the Monday run starts with an empty day, so it is not affected).

**What `fetch.py` checks on a Firecrawl page (Oct 13)**: the site's real status (`metadata.statusCode`, 400+ = failed), a soft-404 / parked-domain text check on bodies under 5,000 chars ("Page not Found", "AccessDenied", domain-for-sale markers incl. Rakko and GoDaddy, a redirect to a parking host), `maxAge: 0` (a live read, never Firecrawl's cached copy), one retry after 15 s on HTTP 429, and a `↪ redirects to` line on stderr when the page lands on another URL. Tested with mocked responses only.

## How it decides what is "new"

An item is its canonical URL (no tracking params, no trailing slash). First seen → in the digest → remembered. Seen before → silent. Matches `blocklist.yaml` → listed at the bottom with the reason, remembered, never fetched. A watched page is "changed" when any line longer than 20 chars was added or removed since last week. A watch page marked `engine: firecrawl` is fetched through Firecrawl; with no key in `system/secrets/firecrawl.txt` it is `status: "blocked"` (error "needs Firecrawl key") and the digest lists it on its own line, "Blocked (need the Firecrawl key or a hand check)", so it does not read as a new failure every Monday. `stats.json` counts `watch.blocked`.

## Known limits (Oct 12)

- **Instagram** cannot be crawled. Edson's saved posts stay manual: drop screenshots into the Monday session and `/borogodo` treats them as items.
- **Silver Art Projects**: silverart.com does not resolve here; we watch its submit.art application pages (last cycle + next cycle's URL) and the AAA board where it posts.
- **NYFA pages 2 and 3 are not read.** The page parameter is `_page`, and the source now reads `?_page=2` and `?_page=3`, but with the local browser every URL renders page 1 (the ~21 newest) plus 2–3 rotating featured slots: 26 items from three reads against 23 from one, of "51 Results" (Oct 13). Newest first, so the weekly delta is covered; the older half is not.
- **Anti-bot**: United States Artists (403 on Oct 12, read on Oct 13), Cold Spring Harbor return 403 to a headless browser. With a Firecrawl key in `system/secrets/firecrawl.txt` the fallback kicks in; without it a watch page marked `engine: firecrawl` is listed as blocked and any other page as failed.
- **Dropped watch pages (Oct 13)**: Space Art Tanegashima (the domain is parked, for sale); Lumiere Durham was never in `watch.yaml` and is over (2025 was Artichoke's last). Added: `lumino-montreal` (Quartier des Spectacles' calls list; Luminothérapie is LUMINO now).
- **Dropped sources**: TransArtists (JS app, renders nothing), SciArt Magazine (no page any more), Prosas (needs a login; Funarte + Mapa Cultural are the open Brazilian sources since Oct 12 evening).
- **Tested Oct 12 evening and not wired** (details as comments at the bottom of `sources.yaml`): Submittable Discover (renders, but 95% literary and no URL filter: 4 art items in 100); starts.eu/calls (one call, watch it instead); Science Gallery open calls (2020 archive); Creative Capital, LMCC, Pioneer Works, Socrates, Wave Hill, Culture Push, BAC, Residency Unlimited (no listing page; their own calls are in `watch.yaml`); Dance/USA (no classifieds); Americans for the Arts PAN calls (member login). **Queens Council on the Arts' site is hijacked** (gambling spam on Oct 12), do not link it.
- **What a Firecrawl key would unlock** (the key exists since Oct 13, see *Firecrawl sources* → Credits; this list was written before it; one line `fc-…` in `system/secrets/firecrawl.txt`; the fallback then runs by itself on failed pages, and a source can ask for it with `engine: firecrawl`). Collected from the scouts, best first:
  - *Listings*: IGBK, akimbo.ca, CNAP and bbk berlin are **wired since Oct 13** (`engine: firecrawl`, see *Firecrawl sources*); CODAworx needed no key (wired, local browser). Tested through Firecrawl on Oct 12 and not worth wiring: Creative Scotland (Scottish jobs and workshops), Coffeepaste (jobs and castings). Firecrawl does not open SP Cultura, artscienceexhibits.com or Bandadas. Not tested: e-artnow (403), Asia Art Archive (403), ArtHub Korea (403). Full test report: `scouting/firecrawl-tests.md`.
  - *Watch pages that fail or render empty*: rumositaucultural.org.br (403), Tabakalera residencies, AIR Niederösterreich, MMCA residency pages (JS), Paradise Art Lab (403), Hyundai VH Award (Cloudflare), Taoyuan Museum of Fine Arts (HTTP 428), Constellations de Metz (home page only, the call page is not found yet), WRO Media Art Biennale (now `/en/wro2027/`), oei.int (Laç(z)os Artísticos), Gasworks, PARADISE AIR Longstay, Tai Kwun, and the Oct 12 failures: Medialab Matadero, Fête des Lumières Lyon, DAAD Artists-in-Berlin, Swatch Art Peace Hotel, Vivid Sydney EOI, United States Artists, Cold Spring Harbor (hard); Rijksakademie, SAT Montréal, City of Light Jyväskylä, SESI-SP editais, FILE (read, but under 300 chars).
  - *US agency pages behind anti-bot walls* (not tried through Firecrawl): Austin AIPP, San Diego, Nashville Metro Arts, LA County Arts, LA DCA, LAWA/LAX, SFO Museum, NEFA, South Arts, NJ Transit, MTA Arts & Design.
  - *Low value*: SP Cultura oportunidades (60 s timeout, city-locked), state Mapas Culturais CE/PE, Bandadas, Arte por Excelencias, Cultunet, artscienceexhibits.com, mophradat (Arab world only).
  - **A key does not help with**: the Saudi ministry sites (`visualarts.moc.gov.sa`, `daf.moc.gov.sa`: unreachable from the US), WeChat-only calls (mainland China light festivals, Sixi, Shangyuan), members-only boards (NAVA, PAN listserv), newsletters (Portland Winter Light, MUTEK, Residency Unlimited e-blast).
- **Boards that list calls without linking them** are watch pages, not sources (the diff shows the new text): publicartist.org, Americans for the Arts PAN board, Forecast Public Art's list, Creative Capital's list, Arte al Día Open Calls, IGBK, Riyadh Art's feed, the ACC Gwangju and G.MAP notice boards.
- **Blocklist and roundup pages**: a rule is matched against title + URL + the first 400 chars of the snippet, so a monthly roundup post that names a blocked program in its first lines is blocked whole. Keep rules specific (program name, not a common word).
- **ArtConnect** shows 12 cards per page; we read 2–3 pages per category, newest first. Enough for a weekly delta.
- The per-run page budget (`--follow-cap`, default 120) is shared round-robin across sources, so one flooding source cannot starve the others. Dates in the digest are regex guesses (a "Deadline:" line, "in N days", else the first date near the item). Claude verifies before anything is written as a deadline.
- Directories (ResArtis, Artist Communities) dumped ~400 items on the first run; from week two only the new ones appear.

## Scouting

`scouting/` holds one report per region, written Oct 12, 2026 by scout agents that searched in the local languages and tested every listing with our crawler: `brazil.md`, `latam-iberia.md`, `europe.md`, `japan-korea.md`, `china-sea.md`, `gulf-india-africa-oceania-canada.md`, `usa-deep.md`, and `biennials.md` (integrated Oct 12 night, see *Biennials*). Each has the same sections: Listing sources · Watch pages · Live calls · Dead ends · Notes.

**Second pass, Oct 13, 2026**: six more reports, searched through Firecrawl instead of web search (brief: `scouting/BRIEF-2.md`; helper: `scouting/fc.py <who> search|scrape|spent`, 65 credits a scout, ledgers in `scouting/.credits/`): `usa-labs.md` (US science institutions), `turkey-caucasus-central-asia.md`, `new-leads.md` (the leads of `firecrawl-tests.md`, settled), `france.md`, `uk-ireland.md`, `india-south-asia.md`. Integrated the same day: 8 sources wired of 13 dry-run (the rejected ones and the reason are at the bottom of `sources.yaml`), 83 watch pages added and 10 existing entries corrected, 50 blocklist rules, 19 records in `state/classified.json` (source `scout:<report>`) for the live calls, the Tashkent Biennale line of `biennials.md` corrected (it is alive). The brief for the Monday reader: `proposals/grants/hunts/2026-10-12_hunt.md`, *Fifth pass*. The first snapshots of the new watch pages were taken on Oct 13; what the older pages had changed since Oct 12 is kept in `runs/2026-10-13-partial/watch.json` (69 pages, about half of them only lost lines).

Re-run a regional scout: give an agent `scouting/BRIEF.md` (the brief; `BIENNIALS-BRIEF.md` for biennials; add `BRIEF-2.md` to search through Firecrawl with `fc.py`) plus the region and the output file name (the Oct 12 pass used web search and ran out of search budget early; each report's Notes lists what was not reached). The scout only writes its report. Then integrate by hand or with an agent: wire the WIRE/ADD rows in `sources.yaml` (dry-run each: ≥ 4 real items, readable titles, no menu links), append the watch pages to `watch.yaml` (dedupe by URL and name), add one blocklist rule per program ruled out on eligibility, then `./run.sh --only <new sources> --baseline --no-follow` so only what is new shows next Monday, and `./run.sh --watch-only` for the first snapshots.

## Biennials

`scouting/biennials.md` maps **373 biennials and triennials** and sorts each by route: (a) open call, (b) pavilion or collateral event, (c) curator-invited, (d) national pavilion, (e) pay-to-play. About 50 take artists by open call and about 20 of those are alive, international and able to hold the work; they run on fixed clocks 12 to 24 months before the show, and the report's **month calendar (Oct 2026 – Dec 2028)** is the method. Those dates are the `expect` of the biennial block at the end of `watch.yaml` (months marked "projection" come from the last cycle, not from an announcement). **Rule for curated-only biennials: act when the artistic director is announced**, in the 60 days that follow, while the list is empty (one page, one image, one sentence on why this edition). The page watched for those is the biennial's news page, and the trigger feed is the `biennialfoundation` source. Pay-to-play biennials (Florence, London Art Biennale, Chianciano, ECC "Personal Structures") are in `blocklist.yaml`: never pay to show.

**Do not link (hijacked domains, never cite them in a brief):** queenscouncilarts.org, latamuda (latamuda.com), arte-sur.org, residenciasenred.org, thelighthouseworks.com, kunsthalletbilisi.com (Oct 13). The full list with what each one serves is at the end of `blocklist.yaml`.

## Maintenance

A source that fails two Mondays in a row is flagged at the top of the digest: fix the URL or the `item` regex in `sources.yaml` (a 5-minute job: `./run.sh --only <name> --dry`, open the cached page in `~/.cache/borogodo/`, look at the hrefs). If a source changes its HTML the item regex still works as long as the URL shape holds; that was the design choice.

## Motion (jeitinho, 2026-10-23)

The page carries the register of gestures from `studio/jeitinho/MOTION.md` through its `studio.css` and `motion.js` copies (refreshed by `python3 studio/jeitinho/transmute.py sync <this folder>`; never edited). **The one element: tally.** A 1px line under the header showing the share of the week answered; it snaps on every key and, when the last verdict lands, turns green with one ink stroke end to end (900 ms), then rests green. Every keystroke stays a cut (frequency first); the markdown library is deferred so the page never waits on the CDN. Its study, with every state playable without the machine: `studio/jeitinho/research/motion/studies/borogodo/`.

**If a scheduled crawl fails with "Executable doesn't exist ... chrome-headless-shell"** (Playwright's headless Chromium went missing after an update, seen 2026-10-27): `~/.venvs/borogodo/bin/python -m playwright install chromium`, then run again.
