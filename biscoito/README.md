# biscoito → http://127.0.0.1:8801

**Use when:** choosing photos of the works for anything: grant work samples, press kit, websites, Instagram, a cover. Look at every photo of a work in one grid, rate it, reject it, and drop it into a *moment* (a named, ordered selection), then export the moment as a list of full paths with credits.

Created 2026-10-10. Local only, Python stdlib + macOS `sips`. **It never moves, renames or writes a source photo.**

## Start / stop

```
"/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/biscoito/serve.sh"
```

Running it twice is harmless (it says "already running"). Stop: `kill $(lsof -tiTCP:8801 -sTCP:LISTEN)`. Server log: `.cache/server.log`.

New photos in a source folder: reload with `http://127.0.0.1:8801/api/photos?refresh=1` (or restart), then press **Build** in the header (or run `python3 build_cache.py`). Thumbnails are built only for what is missing.

## Event vs work (v3, 2026-10-10 afternoon)

- **Event** = the shoot or occasion (one per collection: *Birth of a Temple*, *Open Studio*, *What We Cannot Forget*…).
- **Works** = the artworks a photo shows. **A photo can show several**: a Birth of a Temple frame with the Witnesses on the wall is *Birth of a Temple* **and** *Orbital Witnesses*. To find every photo of the Witnesses, filter **Works → Orbital Witnesses**, not the event.
- Known works: Orbital Witnesses, Orbital Temple, Birth of a Temple, Memorial Inumeráveis, O.K., Space is our environment. Add more with **+** in the sidebar's Works section, "+ work" in the photo view, or "+ new work…" in the bulk bar.
- Defaults come from the folder: Orbital Witnesses and Open Studio → Orbital Witnesses; Orbital Temple, its exhibitions and OSSIE → Orbital Temple; Inumeráveis at What We Cannot Forget → Memorial Inumeráveis; Birth of a Temple → Birth of a Temple (`works_default()` in `server.py`). A photo whose works were changed keeps its own list in `state.json`.

**Works on 2026-10-10:** Orbital Temple 821 · Orbital Witnesses 461 · Birth of a Temple 199 · Memorial Inumeráveis 9 · O.K. 0 · Space is our environment 0. 40 photos have two or more works.

**Seeded by eye (Korolkovas, Birth of a Temple; contact sheets of all 199 frames):**
- + Orbital Witnesses (39, Witnesses clearly visible): 0036 0042 0044 9298 9299 9309 9311 9337 9349 9454 9455 9457 9459 9500 9509 9513 9517 9550 9553 9555 9556 9557 9561 9592 9649 9651 9659 9688 9723 9756 9758 9760 9819 9830 9895 9904 9906 9918 9963.
- + Orbital Temple (6, the launch broadcast is the subject): 9557 9561 9649 9651 9659 (SpaceX webcast: Earth view, rocket) and 9768 (payload-stack webcast).
- **To review: Witnesses maybe visible (small, blurred or at the frame edge), not tagged:** 9238 9297 9344 9439 9467 9614 9696 9699 9702 9822 9826 9873 9923 9949 9958 9962 9965 9982 9983 9984 9986 9989 9991. Open them with search (e.g. `9696`) and press `W` `1` where they are.
- **To review for Orbital Temple: the countdown is the subject, not the broadcast** (not tagged): 9298 9299 9335 9473 9500 9550 9553 9555 9556.

## Using it (v2, 2026-10-10)

**Top bar:** *group* (none / event / **work** (a photo with two works appears in both groups) / photographer / collection / month / stars: sticky, collapsible section headers with counts, "select group" on each) · *sort* (date ↑ / date ↓ / stars / favorites first / filename / recently rated) · thumbnail size · **Rate unrated** (cull mode) · **?** (all keys) · save status.

**Sidebar:**
- **Stats** for the current view: shown, rated, ♥ favorites, rejected, count per star, unrated.
- **Clear filters** (shows how many are active).
- **Filters**, all combinable; every option shows how many photos it would give: ♥ favorites only · stars ≥ N · exactly N stars (click the active one again to turn it off) · unrated / rated · rejects hide / show / only · has note · shape · moment (in any / in none / in a given moment) · **tags** (chips) · **works** · **event** · **photographer** · **year** (tick several to OR them).
- **Events:** every collection belongs to an event derived from its folder (`orbital-temple-at-what-we-cannot-forget` → *What We Cannot Forget*, `-two-picks` / `-selected` / `-tests` dropped). ✎ next to an event renames it; type an existing name to **merge** two events. ✎ next to a collection moves that collection to another event (empty = back to the automatic one). Saved in `state.json` → `events`.
- **Moments** (count / max) and **Collections** grouped by event.
- **No results?** The grid lists every active filter as a chip with how many photos you would see without it; one click removes it (e.g. "♥ favorites only × → 199").

**Grid:** click opens the photo. ⌘/Ctrl-click or the circle selects, Shift-click selects a range, ⌘A or *Select all visible* selects everything shown, Esc clears. With a selection, the **bulk bar** sets stars, ♥ / unfavorite, reject / unreject, adds / removes a **work**, adds / removes a tag, adds to / removes from a moment, or compares 2 to 4 side by side.

**Photo (lightbox) keys:** `←` `→` · `1`–`5` stars · `0` clear · `F` favorite ♥ · `X` reject · `T` add tags (type, comma for several, Enter; Esc leaves) · `W` works picker, then `1`–`9` toggles a work (W or Esc to stop) · `M` then the moment's key (`1`–`9`, then `a`, `b`, `d`…) · `N` note · `S` select · `Esc` close.

**Rate unrated (cull mode, `R` in the grid):** one photo at a time, full screen, over the current view (**all active filters, works included**), unrated and not rejected (if none, it offers the whole view). `1`–`5` rate and go to the next · `X` reject and go to the next · `F` ♥ · `0` clear · `←` `→` move without rating · `Z` undo the last action (any number of steps) · `Esc` back. Shows "37 / 412" and how many were rated this pass.

**Moment view:** click a moment. Rename, describe, set a max, drag to reorder, `×` removes, **Export** (copies the list and writes `exports/<moment-name>.md`, with ★, ♥, #tags and notes). **+** next to *Moments* creates one; *Delete moment* removes the selection only.

**Links keep the view:** filters, grouping, sorting and size live in the URL (`#g=event&s=date-desc&ev=Birth+of+a+Temple&fav=1`), so a bookmarked link reopens the same view; the last view is also remembered in the browser. Also `&photo=<id>`, `&sel=<id,id>`, `&compare=<id,id>`, `&cull=1`.

**Saving:** every change goes to the server within ~0.3 s ("saved hh:mm:ss"). If the server is down, edits wait in the browser and are pushed when it is back. The server's `state.json` is the truth. **After an update of the tool, reload any open tab** (an old tab would save without the new fields).

## Files

| File | What |
|---|---|
| `server.py` | HTTP server + API. **`SOURCE_ROOTS` at the top is the list of folders indexed** (globs allowed, e.g. `artworks/*/PR/photos`). |
| `build_cache.py` | Builds the 1600 px preview and 480 px thumbnail of every photo, 5 at a time, incremental. Progress in `.cache/progress.json`, log in `.cache/build.log`. |
| `index.html` | The whole UI, one file, no CDN. |
| `state.json` | Version 3. Per photo: `stars`, `fav`, `reject`, `note`, `tags`, `works` (only when changed from the default), `rated_at`, `moments` (derived), `path`. Plus `moments` (ordered), `events` (collection → event overrides), `works_list`, `migrations`. Backups: `state.pre-v3.json` (v2, before works), `state.pre-migration.json` (v1). Atomic writes; previous version in `state.prev.json`; `state.pre-migration.json` is the v1 file from before the 2026-10-10 upgrade. Older files are migrated on server start without losing anything; a page from an older version gets 409 and asks to be reloaded. |
| `exports/` | One `.md` per exported moment. |
| `.cache/` | Thumbnails, previews, `meta.json` (dims). **Excluded from Dropbox sync** (`xattr -w com.apple.fileprovider.ignore#P 1 .cache`, set by `serve.sh` and the server). Safe to delete: it rebuilds. ~290 MB for 1,445 photos. |

API: `GET /api/photos` · `GET/POST /api/state` · `POST /api/export {moment_id}` · `GET/POST /api/build` · `/thumb/<id>` · `/large/<id>` · `/orig/<id>` (original, read-only).

## How photos are indexed

- Each first-level folder inside a source root is a **collection**, named `YYYY-MM-DD_<work-or-event>_by-<firstname-lastname>`; date, work and photographer credit come from the name (`uarx` → UARX, `estudio-em-obra` → Estúdio Em Obra; add more in `CREDIT_OVERRIDES`).
- Taken: `.jpg .jpeg .png .heic .tif`. Skipped: RAW (`.CR3 .RW2 .ARW .DNG`), video, gif.
- Skipped folders: anything ending `_instagram` (1080 px copies), `jpg_baixa`, `img 800`, `img 1280`, `videos`, `Video Edits`, and `tiff/` when a sibling `jpg/` holds the same frames. Same filename + same size inside one collection is counted once.
- A photo's id is a hash of its path only, so ratings survive Dropbox touching the file. **Renaming or moving a photo loses its rating** (the old entry stays in `state.json` with its path, so it can be re-linked by hand).
- Cloud-only Dropbox files are downloaded when their preview is first built (the orbital-temple set was partly online-only).

**Indexed on 2026-10-10: 1,445 photos in 12 collections, 6 events**

| Collection | Credit | Photos |
|---|---|---|
| 2026-02-04 Orbital Witnesses (`selected/`) | Chiara Mecozzi | 31 |
| 2026-05-03 Orbital Witnesses | Edson Pavoni | 51 |
| 2026-05-30 Open Studio (incl. `seleced/`) | Edson Pavoni | 306 |
| 2026-06-22 Witnesses Selected | Edson Pavoni | 34 |
| 2022-09-12 Orbital Temple Two Picks | Clara Marques | 2 |
| 2022-09-12 Orbital Temple | Clara Marques | 787 |
| 2022-09-14 Orbital Temple Selected | Clara Marques | 10 |
| 2023-06-17 Orbital Temple at What We Cannot Forget (`jpg/`) | Estúdio Em Obra | 4 |
| 2025-10-16 Orbital Temple Tests | Unknown | 8 |
| 2026-08-04 OSSIE Integration | UARX | 4 |
| 2026-10-01 Birth of a Temple | Alex Korolkovas | 199 |
| 2023-06-17 Inumeráveis at What We Cannot Forget (`jpg/`) | Estúdio Em Obra | 9 |

Not indexed (nothing usable inside): `2026-06-18_witnesses-raw` (RW2 only), `exhibitions/birth-of-a-temple/.../2026-10-01_birth-of-a-temple_by-edson-pavoni` (RW2 + MP4 only), `av/2026-10-01_birth-of-a-temple/PR/photos/` (empty). The Mecozzi CR3 files are RAW and skipped; their JPG selects are in.

## Pre-filled moments (seeded once, when `state.json` did not exist)

| Moment | Photos | From |
|---|---|---|
| Press kit (BAC, Oct 2026) | 17 | `<img>` files in `proposals/grants/in-progress/brooklyn-arts-fund-2027/submission/press-kit/PressKit_Edson-Pavoni_2026-10.html`, matched back to the originals (`bot-NNNN` / `cover_NNNN` → Korolkovas `…A__NNNN.jpg`; `ow-NN-mecozzi` → `EdsonOrbitalWitnesses-NN.jpg`; `ot-NNNN_marques` → Clara Marques `_MG_NNNN`, preferring `_edit` files and the selected folder; `inu-NNN_em-obra` → Inumeráveis `230619_edson_pavoni-NNN.jpg`, added by migration on 2026-10-10) |
| BAC Brooklyn Arts Fund work samples (max 10) | 9 | `…/work-samples/PICKS.md`, list A |
| BAC Creative Equations work samples (max 10) | 8 | `…/work-samples/PICKS.md`, list B |
| orbitaltemple.art · edsonpavoni.art: Orbital Witnesses · edsonpavoni.art: Birth of a Temple · Instagram · Cover / hero | 0 | empty |

**Not matched (not in the indexed photo folders):**
- BAF #1 `artworks/orbital-witnesses/media/film-2026-10/rough-cut-v0.mp4` (video)
- CEF #1 Estadão clipping `artworks/orbital-temple/press/clippings/2022-11-09_estadao_artista-leva-ao-espaco-memorial/page-A20_full.jpg` (press, not a PR photo folder)
- CEF #8 *Sound Hallucinations* `group_cuts - 4min.mov` (video)
- Press kit: `img/estadao-2022-11-09_A20.jpg` (clipping), `img/inu-arch-01_bullejos.jpg` and `img/inu-web-002.jpg` (Inumeráveis images by Bullejos / from the web: not in `artworks/inumeraveis/PR/photos`)
- Note: press-kit `cover_*_graded.jpg` files are graded copies; the moment points to the ungraded Korolkovas original of the same frame.

The list is also stored in `state.json` → `seed_unmatched`.

## Testing without touching the real state

`PP_PORT=8811 PP_DIR=/some/dir python3 server.py` runs a second instance that reads and writes `state.json` and `exports/` in `/some/dir` (copy the real `state.json` there first). The thumbnail cache is shared. Never test against port 8801.

## How it fails

- **Port 8801 busy:** `server.py` exits with a message instead of picking another port. Check `lsof -iTCP:8801 -sTCP:LISTEN`.
- **A preview fails to build:** usually a cloud-only file mid-download; the builder reads the file fully and retries once. Remaining failures are listed in `.cache/progress.json` → `failed_paths`; press **Build** again.
- **Two tabs open:** last save wins (the whole state is saved each time). Use one tab.

## Motion (jeitinho, 2026-10-23)

The page carries the register of gestures from `studio/jeitinho/MOTION.md` through its `studio.css` and `motion.js` copies (refreshed by `python3 studio/jeitinho/transmute.py sync <this folder>`; never edited). **No one element** (Edson: none). The register only: construction once, the re-flow on filter/sort (only sleeves on screen travel), leavings, the large view arriving and leaving by hand (Esc is a cut), marks fading by hand and instant by key, the lift. The server serves `/motion.js` beside `studio.css`. Its study, with every state playable without the machine: `studio/jeitinho/research/motion/studies/biscoito/`.
