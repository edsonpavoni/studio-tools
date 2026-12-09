> **2026-10-21, on jeitinho.** The rules in §9 still hold; the palette moved to the studio's elements (`studio/jeitinho/`, skill `jeitinho`): accent = aurum, go = `--ok`, later = `--ext`, no = `--bad`, warn = `--warn`; sizes on jeitinho's scale (rows at 13). `design/theme.css` is now **linked** by `index.html` after `studio.css`, never pasted. Light mode = `data-face="sol"`.

# borogodo UI design (2026-10-12)

The dashboard today shows the crawl. It should show **the decision**: one page, three columns, one key per verdict, the biscoito's cull mode applied to grant calls. The 321 X items prove the pipeline works; they are not the Monday screen.

## 1. The Monday flow, 5 steps (15 min)

1. **Open 8802.** Header says `Mon Oct 19 · 23 new · 4 to decide · 1 watched page moved`. The Decide view is already open, cursor on the first undecided A, sorted by deadline, NEW items first.
2. **Walk the queue.** `j`/`k` moves. The drawer shows Claude's *why*, the *decision needed*, money, effort, deadline, snippet, cleaned page text, official link (`o`). Twenty seconds per item.
3. **Verdict.** `g` go · `l` later · `n` no. Each writes to disk and advances; `u` undoes. The header's **hours committed** counter climbs with every go (S=1 h, M=3 h, L=6 h), so he sees the week's desk time before he over-commits.
4. **Glance at Watch** (`3`): which official pages changed, added lines first, dates and amounts highlighted. `g` on a change makes a go item of it.
5. **Close the tab.** Nothing to export. `/borogodo` reads the decisions, dates go rows into the tracker and `_next.md`, blocklists the no rows, marks them handed off.

## 2. Screen layout

```
┌─ 🎯 borogodo  Mon Oct 19 · 23 new · 4 to decide · 5 h committed   [run ▾] [/ search] saved 09:12 ─┐
│ 1 Decide  2 Calendar  3 Watch  4 Audit                                                            │
├────────────┬──────────────────────────────────────────────────┬──────────────────────────────────┤
│ QUEUE      │ DL      CALL                        $     EFF NET │ apexart Open Call 2027–28        │
│ A to do  2 │ Oct 31  NEW apexart Open Call…    $10K   M  ●●●● │ A · exhibition · $10,000 · M · ●●●●│
│ B maybe  9 │ Nov 1   Existential Hope Meme…    $10K   S  ●●   │ Deadline Oct 31 (12 d) verified   │
│ done     8 │>Nov 17  Hopper Prize Fall 2026    $4.5K  S  ●●●  │                                   │
│            │ Nov 30  Beam Camp 2027 (×2)       $5K+   L  ●●●  │ WHY  Curatorial budget holds the  │
│ FILTERS    │ Nov 30  800 Monroe Sculpture       ?      L  ●●  │ Temple + 12 artists show…         │
│ ☐ new only │ Dec 6   2027 Residencies (NY)      ?      M  ●●  │ DECISION NEEDED  Propose as       │
│ ☐ hide done│ …                                                 │ curator or as artist?              │
│ type ▾     │                                                   │ NEXT  draft 300-word concept       │
│ effort ▾   │ ─ decided this week ─────────────────────────── │                                   │
│ source ▾   │ go   Nov 17 Hopper Prize (1 h)                    │ [o] official page  [p] page text   │
│            │ no   Oct 20 NPAF Hawai'i                          │ snippet … / page text (marked)     │
│ g go l later n no · j k move · u undo · o open · ? keys      │ note: ________________ (e)        │
└────────────┴──────────────────────────────────────────────────┴──────────────────────────────────┘
```

Rail 200 px, list flexible, drawer 380 px and always open (the item is text; the drawer *is* the lightbox). Dark theme, biscoito tokens. Rows: deadline with days (orange ≤ 10), NEW tag when `classified` equals the latest run, title, money, effort pill, network dots. Decided rows drop to a dimmed block under the queue, verdict first.

## 3. Views, and what each answers

| Key | View | Answers | Default content |
|---|---|---|---|
| `1` | **Decide** | What do I say yes to this week? | A then B, undecided, by deadline; NEW first within the same day. Duplicates (Hopper, Beam Camp listed twice) fold into one row, "×2" and both sources in the drawer. |
| `2` | **Calendar** | What comes back, and when? | Columns by month. C items by the month parsed from `next` ("re-check March 2027"); `later` items by deadline; `go` items by deadline in bold. Watch pages with an `expect` sit in their month too. |
| `3` | **Watch** | What moved on the official pages? | Existing diff view, added lines first, any date / `$` / `€` / "deadline" / "open" highlighted. Failed pages in a small footer. |
| `4` | **Audit** | Why was this rejected? | The X pile, collapsed by reason (first clause of `why`: "rule 3", "region-locked", "fee"…), then by source. Search works here. `r` reopens: sets `decided: reopen`, which Claude reads as "re-classify, you were wrong". |

Search (`/`) filters every view on title + why + source + money. Filters in the rail: new only, hide decided, type, effort, source. Filters live in the URL hash, as in biscoito.

## 4. Keyboard map

| Key | Action |
|---|---|
| `j` `k` / `↓` `↑` | next / previous row |
| `g` `l` `n` | go / later / no, then advance (the biscoito's `f` `r` `t`) |
| `u` | undo last verdict (stack, any depth) |
| `r` | reopen (Audit only, X → back to Claude) |
| `o` | open official URL in a new tab |
| `p` | toggle drawer between snippet and full page text |
| `e` | edit the note for this item (Esc leaves) |
| `1` `2` `3` `4` | views · `/` search · `?` keys · `Esc` clear search / blur |

Keys do nothing while an input has focus.

## 5. Data contract

**`server.py`** (stdlib, port 8802, replaces `python3 -m http.server`; `serve.sh` unchanged otherwise). Serves `index.html`, `runs/`, `state/`, and:

- `GET /api/state` → `{runs:[dates], latest, classified:{key:rec}, watch:[…], stats:{…}}`. The record is the TRIAGE-PLAN one plus three fields the UI owns: `decided` (`go|later|no|reopen|""`), `decided_at` (ISO), `note` (free text), and one Claude owns: `handed_off` (date, "" until the tracker has it).
- `POST /api/decide {key, decided, note}` → atomic write of `state/classified.json` (previous copy in `state/classified.prev.json`), appends one line to `state/decisions.jsonl` (`{at,key,title,decided,note}`), returns the record. Queued in the browser if the server is down, as biscoito does.
- `POST /api/watch-go {name, url, text}` → creates a record `fit:A, source:"watch", decided:"go"` so a watched opening becomes a row without a crawl.

`index.html` reads **only** `/api/state` and `runs/<date>/pages/<page>` (marked renders it). It never reads the yaml files.

**Handoff.** `/borogodo` reads every record with `decided != ""` and `handed_off == ""`: **go** → a row in `APPLICATION-TRACKER-2026.md` and a task in `_next.md` with the hours budget · **no** → a `blocklist.yaml` line with `why` · **later** → stays, deadline on the Calendar · **reopen** → re-classify with the web. Then it writes `handed_off` with the same atomic writer. `merge_classified.py` must never overwrite `decided`, `note`, `handed_off` on an existing key.

## 6. Build order

**v1, two hours:** `server.py` (GET state, POST decide, prev backup, jsonl log) · Decide view with rail counts, NEW tag, duplicate fold, decided block · drawer (why, decision needed, next, snippet, page text, official link) · keys `j k g l n u o p / ? 1–4` · hours counter · Calendar from `next` and `later` deadlines. Watch reuses today's code. Audit is a filtered list (fit X, search) with `r`.

**Later:** Audit grouped by reason · watch-go · notes · `expect` months from `watch.yaml` on the Calendar · handed_off date shown in the decided block · filters in the URL hash.

## 7. Three things not to build

1. **A 2D effort × money map.** Nineteen points do not need a scatter; a sorted row with a pill reads in one second and the real axis is the deadline.
2. **A kanban with drag.** Go/later/no is a keystroke, not a drag. Columns would hide the deadline order, which is the only order that matters on a Monday.
3. **Any writing inside the tool.** No application editor, no email, no LLM call from the page. The UI records a verdict; Claude and the pack files do the work. Notes stay one line.

---

## 8. Critique of v1 (2026-10-12, 16:30, pane 847 × 1050)

Measured in the running pane, not from memory. Body grid is `200px 1fr 400px`; at 847 px the list gets 247 px and the row's fixed columns need 345 px, so **the title cell measures 0 px**. Screenshots: `scratchpad/gh/design-1..7.png`. Ranked by what it costs on Monday morning.

| # | What is wrong | Why it matters on a Monday | The fix |
|---|---|---|---|
| 1 | **The list column collapses.** Row grid `96px 1fr 92px 34px 60px` with a 400 px drawer and a 200 px rail: at 847 px the title is 0 px wide; you see dates, money fragments and half a pill. | The title is the only thing he reads before `g`/`n`. Right now the Decide view cannot be used in the pane it lives in. | **Rule for 800–1600 px: the title is never narrower than 240 px.** To keep that, in order: (1) below 1100 px money leaves the row (it is in the drawer anyway), (2) the drawer is `clamp(300px, 34–42vw, 440px)`, not 400 fixed, (3) below 900 px the rail becomes a one-line strip under the header. Cells shrink too: deadline 76 px, effort 22, dots 44. Grid column is `minmax(0,1fr)`, every cell `min-width:0`. Result at 847: list 525 px, title ≈ 330 px; at 1200: title ≈ 300; at 1600: ≈ 670. CSS in `design/theme.css` §4. |
| 2 | **Header wraps to two lines (90 px)** and `5 Runs` is a `location.href` jump to another page with a different header and no way back but the browser button. | The header is the Monday sentence; when it wraps, the search box and the tabs drift and the sentence is lost. Leaving the app for "Runs" drops the selection and the undo stack. | One 44 px line, `flex-wrap:nowrap`, meta `flex:1; text-overflow:ellipsis`. Runs is not a view: a dim `runs ↗` link at the far right (`target=_blank`), removed from `1–5`. Four views, keys `1–4`. |
| 3 | **Decide looks mis-sorted.** Oct 31, Nov 2, Nov 17 … Dec 30, then Oct 26, Oct 30 — A items then B items, with no divider; the fit badge that would explain it is `--card` on `--bg` (invisible) and sits in the 0 px cell. | He will think the deadline sort is broken and stop trusting it. | Two section heads in the list: `A · TO DO (7)` and `B · MAYBE (7)`, the `.sec` style. Within each, deadline order, NEW first within a day. The fit badge stays (16 × 16, `--panel2` background, letter colored) because Audit and Calendar need it. |
| 4 | **NEW is a 10 px outline.** The one tag that says "this arrived since last Monday" is the faintest element in the row. | The header says *20 new*; the list does not show which twenty. | Solid chip: accent background, dark text, 10 px bold, 2 px radius, `NEW`. Nothing else in a row is filled, so it reads first. |
| 5 | **Blue means six things.** `--acc` is NEW, later, links, network dots, the active tab and the selection edge. The active tab is white on `#8ab4f8` (≈ 2.2 : 1). | Later and "new" share a color; nothing in the row says *verdict* by hue. White-on-light-blue tab text is hard to read in a bright room. | One accent (teal `#7fb7be`, biscoito's `--accent2`) for interface only. Verdicts get their own hues: go green, later lavender, no coral. Gold is time pressure only (≤ 10 d, not verified, past, L effort). Active tab: accent fill, dark text, as biscoito `button.on`. Tokens in §9. |
| 6 | **"unclear" twice per row** in Audit (deadline cell and money cell), and in Calendar items (`Oct 1 · unclear`). 316 rows of `unclear unclear`. | It is noise that looks like data; the eye cannot find the one row that does have a deadline. | Missing values render as `—` in `--faint`, never a word. The word "unclear" appears once, in the drawer line, where it is information. |
| 7 | **Drawer details:** the snippet URL inherits `h5`'s uppercase + letter-spacing and wraps across two lines in caps; deadline is ISO `2026-10-31` while the list says `Oct 31`; the key letter is baked into the button label (`g go`); the note is a resizable textarea labelled `NOTE (E)`. | The drawer is the lightbox; he reads it 20 times a session. Every inconsistency costs a glance. | `h5 a{text-transform:none; letter-spacing:0}`, domain only, right-aligned. Dates everywhere as `Sat Oct 31 · 19 d`. Buttons are `[kbd g] go` with the kbd as a chip; go/later/no fill with their hue on hover and when they are the current verdict. Note is a single-line input, label `NOTE` + `kbd e`. |
| 8 | **Watch view:** failed-page links are browser-default blue underlined (`.watch li a` is unstyled); error strings run to 80 characters ("Blocked by anti-bot protection: HTTP 403 with HTML content (2166 bytes)"); the counts line and the empty line say the same thing twice. | The failed list is the one actionable thing when nothing moved, and it looks like a 1998 page. | `.watch a{color:var(--text)}`; error shortened to the status: `403 · anti-bot`; footer section `FAILED (2)` under a rule. Empty state in §10. |
| 9 | **Calendar:** a past deadline (Mamidakis, Oct 1) sits in the Oct 2026 column as if it were coming; columns are 220 px min so the pane shows one and a sliver; the drawer still takes 400 px for a view where it is secondary. | The question is *what comes back, and when*; a past item answers *nothing*. | Items whose date is past go into a first column `PAST`, dimmed, or into the Audit pile if they are C with no `next`. Columns `minmax(200px,1fr)`. Drawer follows the same clamp as Decide. |
| 10 | **Help overlay is a run-on paragraph.** Eleven keys in one line, no groups, closes on any click. | He will open it twice, then never. | Four groups in a table: Move · Verdict · This item · Views. Exact text in §10. |
| 11 | **Empty states give no next move.** `Pick a row.` · `Nothing to decide. 🎉` · `No watched page changed in this run.` | An empty queue is the goal; the screen should say what the week now holds and where to look next. | One sentence of state + one dim line of next action, the `.empty` style. Strings in §10. |
| 12 | **Row density and the dots.** Rows are 32 px with 14 px text; Audit has 316 of them. Network is five text glyphs `●●●●○` with letter-spacing, which reads as a word. | At 316 rows the Audit scroll is three screens longer than it needs to be; glyph dots render differently per font. | `--row:30px`, body text 13 px, tabular numerals in the deadline and money cells. Dots are five 6 px circles (`.net i`), filled in accent, empty in `--line`. |

Not in the twelve, still worth a minute: the rail's `C watch` and `X rejected` are clickable but the active state is nearly invisible (fixed by `.q.on` in the theme); `hide decided` is a checkbox that hides a block which does not exist yet (0 decided) — keep it, it is right for next week; the `verified` date in the drawer line should also say `not verified` in gold (it does — keep).

## 9. Style spec

**Colors.** Surfaces are the biscoito's; one accent; four semantic hues, each meaning one thing. Light values under `prefers-color-scheme: light` (not `[data-theme=dark]`), dark forced under `[data-theme=dark]`.

| Token | Dark | Light | Means |
|---|---|---|---|
| `--bg` | `#141414` | `#f6f5f1` | page |
| `--panel` | `#1b1b1b` | `#ffffff` | header, rail, drawer |
| `--panel2` | `#232323` | `#efede7` | hover, buttons, badges |
| `--line` | `#2e2e2e` | `#e3e1da` | rules, empty dots |
| `--text` / `--dim` / `--faint` | `#e8e6e1` / `#9a978f` / `#6b6964` | `#1b1b1b` / `#6f6f6f` / `#9a9892` | three text levels |
| `--accent` | `#7fb7be` | `#1f6f78` | interface: NEW, links, active tab, selection edge, filled dots |
| `--go` | `#8fbf7f` | `#2a7a3b` | go verdict, S effort |
| `--later` | `#b3a6e6` | `#5b4ba8` | later verdict, C fit |
| `--no` | `#e07a5f` | `#b03a3a` | no verdict, past deadline, save error |
| `--warn` | `#e9c46a` | `#9a6b00` | deadline ≤ 10 d, not verified, L effort, reopen, B fit |
| `--sel` | `#1e2a2c` | `#e2eef0` | selected row / calendar item |

**Type scale, four sizes.** `11` labels (uppercase, `.06em`), kbd, pills, NEW · `12` meta (money, drawer line, saved, errors, page text) · `13` body (rows, drawer boxes, help) · `16` titles (header h1, drawer h2). System font. Tabular numerals on every number column.

**Row density.** `--row: 30px` min-height, padding `0 12px`, gap 8 px, no vertical padding (line-height 1.3 centres the text). Grid `76px minmax(0,1fr) 88px 22px 44px` → deadline, title, money, effort, dots. Below 1100 px money is gone: `76px minmax(0,1fr) 22px 44px`. Hover `--panel2`; selected `--sel` + `inset 3px 0 0 var(--accent)`. Deadline cell: `Oct 31` text + `19 d` in 11 px faint; gold bold when ≤ 10 d; coral when past; `—` faint when none. Section heads `.sec`: 11 px uppercase faint, rule above, count in regular weight, optional right-aligned sum (`5 h`).

**Fit badge.** 16 × 16, radius 3, `--panel2` fill, 10 px bold letter: A green, B gold, C lavender, X faint. Precedes the title. In Decide it is redundant with the section head and that is fine.

**NEW tag.** `NEW`, 10 px bold, `.04em`, line-height 14, padding `0 4px`, radius 2, accent fill, dark text. After the badge, before the title. The only filled chip in a row.

**Effort pill.** Mono 11 px letter in a 22 × 18 box, radius 3, `--line` border, `--bg` fill. S green, M dim, L gold with gold border. `title="S ≈ 1 h"` etc. `?` in faint when missing.

**Network dots.** Five 6 px circles, 3 px apart; filled = accent, empty = `--line`. Markup `<span class="net"><i class="on"></i>…<i></i></span>`.

**Focus / selection.** One selection, the keyboard cursor; no separate focus ring. Row: `--sel` fill + 3 px accent inset on the left. Rail queue item: same. Calendar item: `--sel` fill, its left bar keeps the verdict hue. Inputs: accent border on focus, no outline. Buttons never keep focus (keys must keep working after a click: `blur()` on click).

**The decided block.** Under the queue, `.sec` head `DECIDED THIS WEEK (3)` with `5 h` right-aligned. Rows at opacity .55 (.85 on hover/selected). First cell is the verdict word, 11 px bold uppercase in its hue (`GO` / `LATER` / `NO`), then the normal row without the NEW tag. Newest first. `u` undoes the top one. `hide decided` in the rail hides the block.

**Empty states.** `.empty`: 28 px padding, 13 px dim, one bold fact, then a dim 12 px `.next` line. Never an emoji in the list column.

**Header line, exact.** `🎯 borogodo` · meta · search · tabs · `runs ↗` · saved. Meta: **`run Mon Oct 12 · 20 new · 14 to decide · 0 h committed · watch quiet`**. Bold the numbers. `watch quiet` becomes `1 watched page moved` / `3 watched pages moved` in gold when ≥ 1. If the run is older than 7 days: `run Mon Oct 5 (stale)` in gold. Below 900 px the meta drops to 11 px and ellipsis takes the tail.

## 10. Microcopy

Exact strings. Lowercase where the rail and buttons already are; uppercase only through CSS on labels.

**Header**
- h1: `🎯 borogodo`
- meta: `run Mon Oct 12 · 20 new · 14 to decide · 0 h committed · watch quiet`
- meta, watch moved: `… · 1 watched page moved` / `… · 3 watched pages moved`
- meta, loading: `reading state…`
- meta, server down: `server down — ./serve.sh` (coral)
- search placeholder: `/ search`
- tabs: `1 Decide` `2 Calendar` `3 Watch` `4 Audit`
- link: `runs ↗`
- saved: `saved 09:12` · `saving…` · `queued · will save when the server is back` (gold) · `not saved · <error>` (coral)

**Rail**
- `QUEUE` · `A · to do` · `B · maybe` · `C · calendar` · `X · audit` · `decided`
- `FILTERS` · `new only` · `hide decided` · `TYPE` · `EFFORT` · `SOURCE` · selects default `all`
- keys legend (11 px faint, three lines): `g go · l later · n no` / `j k move · u undo` / `o open · p page · ? keys`

**List section heads**
- `A · TO DO (7)` · `B · MAYBE (7)` · `DECIDED THIS WEEK (3)` right: `5 h`
- Audit: `316 rejected · r reopens one for Claude` then per reason `<reason> (n)` in sentence case, not uppercase
- Calendar columns: `PAST` · `OCT 2026 (3)` · `NOV 2026 (5)` · … · `NO DATE (2)`

**Drawer**
- line: `A · exhibition · $10,000 · M (3 h) · ●●●●○` / `deadline Sat Oct 31 · 19 d · verified Oct 8 · artrabbit`
- not verified: `not verified` (gold) · past: `deadline passed Oct 1` (coral) · missing: `deadline unclear`
- buttons: `[g] go` · `[l] later` · `[n] no` · `clear` (only when decided) · `[o] open ↗` (right)
- labels: `WHY` · `NEXT` · `NOTE [e]` · `SNIPPET [p]` ↔ `PAGE TEXT [p]` with the domain link right-aligned
- note placeholder: `one line, for Claude`
- NEXT empty: `—` (faint) · page text missing: `no page text for this run`
- no row: `Pick a row · j k move`

**Empty states**
- Decide, queue empty, nothing decided: **`Queue empty.`** / `20 new were all rejected · 4 Audit has them`
- Decide, queue empty, some decided: **`Queue empty · 5 h committed.`** / `2 later are on the Calendar · /borogodo hands off the rest`
- Decide, filter hides everything: **`Nothing matches.`** / `Esc clears the search · filters are in the rail`
- Calendar: **`Nothing comes back yet.`** / `later verdicts and C items land here by month`
- Watch, nothing moved: **`Watch quiet · 58 pages read, none changed.`** / `FAILED (2)` section below if any
- Watch, failures only: **`Watch quiet.`** then `FAILED (2)` · each `united-states-artists · 403 · anti-bot`
- Audit: **`No rejects in this run.`**
- Audit, search: **`Nothing matches "<q>".`**

**Help overlay (`?`)**
```
MOVE        j k ↓ ↑   next / previous row
VERDICT     g         go — writes, advances, adds hours
            l         later — stays, lands on the Calendar
            n         no — writes, Claude blocklists it
            u         undo last verdict
            r         reopen (Audit only) — Claude re-classifies
THIS ITEM   o         open the official page
            p         snippet ↔ page text
            e         edit the note (Esc leaves)
VIEWS       1 2 3 4   Decide · Calendar · Watch · Audit
            /         search · Esc clears
            ?         this card
```
Footer line: `click anywhere or Esc to close`. Keys do nothing while an input has focus — say it nowhere; it is simply true.

**Toast** (bottom centre, 2 s): `go · Hopper Prize · +1 h` · `later · Beam Camp` · `no · NPAF` · `undone` · `reopened for Claude`.
