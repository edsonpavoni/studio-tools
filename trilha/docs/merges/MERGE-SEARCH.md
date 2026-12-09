# MERGE-SEARCH · the adaptive search loop with a live view (trilha-stage3, 2026-11-04)

Edson's direction, 11-04:
1. Search three variables together:
   - placement with anchors: on gambiarra the two switches and the PD, USB down, are fixed;
   - pin swaps on the MCU;
   - bridges (wire links), condensed into a few hubs, ideally none.
2. Run an adaptive loop: try something, read the result, choose the next try.
3. Show the search live in the interface.

The rule: every move acts on whole components (pins + 3D body), bodies never overlap, and they keep 0.5 mm apart.

This folder, `studio/trilha-stage3`, is an APFS clone of live `studio/trilha` made at 07:56. Live already carried trilha-stage2 (the envelope) by then. `LIVE-AT-CLONE.sha256` holds the hashes for the drift check.

**What was not touched:**
- **Live trilha:** `studio/trilha` on 8481 was not edited, restarted or called.
- **The real board:** `artworks/sunrise-sunset/pcb/gambiarra` was only read. Its `node_modules` was `cp -c`-cloned into the scratchpad for the tsci builds.
- **cravado and the docs.**

**Where staging ran:**
- Only on :8492, plus the test servers on 8496 and 8497.
- `current-board` points at `sandbox/ss-gambiarra`. It pointed at `sandbox/ss-rev3` during the rev3 run, then was put back.
- The sandbox files that `/search/apply` writes (`board.handroute`, `ghost.json`) were backed up first and restored at the end.

## What it does

**`search.py` (new), the engine.** It runs as its own process group: `nice -n 10`, under `~/.venvs/trilha` (which has shapely), with cores−2 workers (12 on this Mac). `server.py` only starts it, reads its `status.json` and stops it. Live's Homebrew `python3` stays stdlib-only.

**The variables:**
- **Placement.** Whole parts, moved and turned on a 0.5 mm grid.
  - These never move:
    - `placement.json` `fixed`;
    - `envelope.json`'s fixed anchors;
    - the `still` parts. By default these are the bridge hubs HL/HR: they are the motor-cable entries, and the prototype never moved them either. `search.json` `still` changes this.
  - Every proposal goes through `envelope.py` (`layout_problems`, the same gate as `/place`) before it is routed. A clash is refused and never routed. Pairs of held, unmoved parts are left out, the same as `/place`.
- **Pin swaps.** The card says what is possible: new card key `interchangeable.groups`. The XIAO card lists D0..D10; 3V3, GND and 5V are not in it.
  - The board says what is allowed: `search.json` `swap` (`false`, or `{"U1": [[pins]]}`).
  - Hubs have no card match, so the bridges are declared per board.
- **Bridges.** `search.json` `links: [{parts: [HL, HR], slots: [I1..I8]}]` means slot k on HL is wired to slot k on HR.
  - A slot permutation moves a signal's link on both hubs at once.
  - `unbridge` drops a link and joins the two half-nets in copper instead. This is how the bridge count goes down.

**Netlist edits.** They are made on an in-memory copy of circuit.json only, with no tsci build:
- Every `source_trace` is rewritten through the pin permutation, and a dropped link's traces are removed and replaced by one joining trace.
- netmap's union-find then derives the nets. This is the fasteval/fast.py idea, made general: it works by port, for any part.
- Moves stay trilha moves (`{name: [dx, dy, rot]}`). `netmap.apply_moves` inside `fastghost` applies them, so there is one geometry.

**The loop.** Each worker is a climber.
1. **Start.** A worker starts from one of these:
   - **the drawing.** If the drawing's bodies clash, half the workers move the clashing parts the least that clears them, and the other half re-place them at random.
   - **a random valid layout.**
   - **"bad":** the worst of 6 random valid layouts.
   - **the best so far plus a kick.** This is used for restarts.
2. **Route** with fastroute: one layer, 0.3/0.3, multi-start 4, one thread.
3. **Read the unrouted pairs** (net + islands of pads). With probability 0.75, aim the next proposal at one of them:
   - swap a swappable pin of that net, toward the other island;
   - move that net's slot, sometimes unbridging it;
   - move the part that owns an island toward the other island, or turn it;
   - push aside a movable body that the segment between the two nearest island pads crosses.

   Otherwise make a random proposal: nudge, turn, jump, pin, slot or unbridge.
4. **Accept** a proposal if it is better, or if it is sideways: same jumpers, copper ≤ +3 %, no more bridges. Otherwise reject it.
   - A worker restarts after `stale` (30 on gambiarra, 20 on rev3) tries without gain.
5. **A new global best is routed again** with the tool's own settings (all threads, as `/ghost` routes) and counts only if it still wins. fastroute moves by ±1 to 3 jumpers between one thread and all threads, which is why the extra route is needed.
6. **Stop** at 0 jumpers, at the time budget, on `/search/stop`, or if the server goes away (the supervisor watches the server's pid).

**The objective:** fewest jumpers, then least copper (copper within 2 % counts as a tie), then fewest bridges.

**What the server does:**
- **`POST /search/start?start=drawing|random|bad&minutes=5[&seed&workers]`** writes `job.json` to `$TMPDIR/trilha-search-job-*` and starts the search. Only one search runs at a time.
- **`GET /search/status[?v=N]`** returns `status.json`:
  - state, elapsed, evaluation count, tries/s, bodies refused;
  - the drawing's score;
  - the best, with its state, score, patch, `.tsx` diff, traces and jumper lines;
  - the best-so-far history;
  - the last 60 tries, each with kept/dropped and why;
  - notes.

  With `?v=` equal to the page's version, the traces are left out.
- **`POST /search/stop`** writes a stop file. After 8 s it sends `killpg` SIGTERM, then SIGKILL. The fastroute children die with the group.
- **`POST /search/apply`**:
  - First, the server's own envelope check of the best layout, with the held parts as fixed. If that fails, nothing is saved.
  - Then it writes only `moves` into `board.handroute` (with a history snapshot, as `/place` does).
  - **The search's ghost is installed only when the netlist patch is empty.** With swaps or slots in the patch, that ghost was routed on a netlist the board does not have yet. Stamped with the moves hash, it would claim 0 jumpers the board cannot route until the .tsx is patched and rebuilt.
  - The patch list and the `.tsx` diff are returned and shown. They are never applied silently.
  - **When the patch is not empty, the best's score holds only after the patch is applied to the source and rebuilt.** The board as saved (new moves, old netlist) routes worse until then, and the apply note says so.

**The page** (Components view › **Search**, under Place):
- Controls:
  - **from:** the drawing, random, or a bad start;
  - **minutes**;
  - **search · stop · apply** (apply needs two taps).
- **The best layout so far as a drawing:** outline, every body under the best's moves (moved parts in aurum, bare-face bodies dashed), the ghost's traces thin in copper, and jumpers dashed red.
- **The score line:** jumpers · routed/pairs · mm · bridges.
- **The best-so-far sparkline:** jumpers over time, stepped.
- **A status line:** the drawing's score, the start scores, when and by which move the best came, the free parts, and the last note.
- **The last 12 tries:** move, kept or dropped, why, and the worker. Above them: tries, tries/s, and bodies refused.
- **The winner's patch list and its `.tsx` diff.**

The page polls once a second while the view is open and a search runs. Polling is simpler and steadier on iPad than SSE over ThreadingHTTPServer.

## Numbers

All runs: staging on :8492, server on Homebrew `python3` (the live configuration), search under `~/.venvs/trilha`, 12 workers, nice 10. Load included the other sessions' work.

### Gambiarra sandbox (31 pairs, anchors SW_L, SW_R, U_PD; free: U1, U_CAN, D_5V_R, C_BULK; 11 swappable XIAO pins; 8 bridge slots)

| run | start | first best | 31/31 (0 jumpers) at | evaluations | tries/s |
|---|---|---|---|---|---|
| headless, `start=bad`, seed 1 | worst of 6 random valid layouts per worker: 3–6 jumpers | 5 jumpers at 19.6 s | **41.0 s** (5 → 3 → 2 → 1 → 0) | 77 (+36 refused by the bodies) | 1.9 |
| page, `start=bad`, seed 2 | 1–4 jumpers | 1 jumper at 13.5 s | **20.6 s** | 21 (+5 refused) | 1.3 |
| page, `start=drawing` | the drawing: 0 jumpers, but **3 body problems** (D_5V_R on U1 and on U_PD, U1 in the standoff) → repaired or re-placed | — | **7.0 s** | 15 | 2.1 |
| page, `start=bad`, seed 7 (recorded, screenshots) | 1–4 jumpers | 1 jumper at 18.8 s | **28.2 s**, then 617 mm at 29.7 s | 27 (+5 refused) | 1.7 |

- One evaluation takes 0.2–0.6 s alone and 1–2 s under the full pool.
- About 15 s of each run is start-up: a worker builds its envelope (0.5 s), then in "bad" mode routes 6 random layouts to pick the worst.
- The search's winners keep the 8 bridges. Under the objective's order, dropping a bridge has to win on copper length too, and it rarely does: an unbridged half-net crossing the board costs copper. See open problem 3.
- **Every accepted state passed the envelope check:** the best's `env_problems` is `[]` in every run, and `/search/apply` re-checked with the server's own envelope code.

**The recorded run (seed 7).** Screenshots were taken at 8, 22, 35 and 55 s:
- At 8 s the page shows the drawing's score while the workers start.
- At 22 s: "1 jumper · 30/31 · 581 mm". The drawing, the sparkline and 7 tries are listed.
- At 35 s: "done · 0 jumpers", "0 jumpers · 31/31 · 617 mm · 8 bridges".
  - The winning move was `pins U1.D3↔D6 (SWL_R, SW_R.NC)`.
  - The patch list reads `.U1 > .D10 → .U1 > .D3 (SW_R.NC)` and `.U1 > .D3 → .U1 > .D6 (SWL_R)`, with the `.tsx` diff below it.

The screenshots are in the session scratchpad (`s3/rec-*.png`).


### rev3 sandbox (134 pairs, 45 free parts, 11 fixed (connectors, XIAO, switches), no swaps (its placement.json), no bridges)

`start=drawing`, 8 min, seed 1.

| | jumpers (pairs routed) | copper | body problems |
|---|---|---|---|
| the drawing as saved | 13 (121/134) | 1727 mm | **4**: C_BULK_A on Q5 and on R_GD, 0.42 mm from Q1; U1 on U6 |
| the drawing with its clashes cleared by the smallest moves (Q1, R_GD, U6, Q5, 0.5–2.5 mm each) | 13 (121/134) | 1679 mm | 0 |
| **search best** (found at 353.9 s by `toward R_T2 -4.0,+0.5 · CANH is unrouted`) | **10 (124/134)** | 1757 mm | **0** |

- The best-so-far went 14 → 13 → 11 at 44 s, then 10 at 354 s.
- There were 526 evaluations and 319 proposals refused by the bodies, at about 1.6 tries/s (about 10 s per fastroute evaluation; 12 workers).
- The starts ranged from 11 to 30 jumpers. Half the workers clear clashes with the smallest moves, and half re-place the clashing parts at random. The search moved 45 parts in all.
- **Re-checked independently:** `fastghost.py` on a scratch copy with the winner's moves gives 124/134, 10 jumpers, twice. `verify.check` at 0.3 mm gives 0 shorts and 0 gaps (the 10 incomplete nets are the 10 jumpers).
- For comparison: MERGE-ENVELOPE's `/place` saved 15 jumpers on rev3, and the drawing routes at 13.

## How it was tested

Python: `~/.venvs/trilha/bin/python -m unittest discover -s tests`. Node: `node --test tests/js/`.

| point | Python | Node |
|---|---|---|
| baseline (stage3 = live at 07:56) | 149 OK | 34 pass |
| final | **161 OK** (149 + 12) | **38 pass** (34 + 4) |

**New: `tests/test_search.py` (12 tests).** They skip without shapely.
- **NetlistPatch:**
  - **The in-memory patch against three real `tsci build`s.** The cases are pin swap U1 D1↔D10, slot swap I3↔I5 on both hubs, and dropping the I6 bridge (joining V3V3_C and V3V3_X).
    - The builds were made by `bench/search_tsci.py`. It writes each patched `.tsx` through `tsx_preview`, the same text the page shows as the diff. It runs `tsci build` in a scratchpad copy (node_modules `cp -c` from the real gambiarra, read only) and freezes the output in `tests/fixtures/search/` (652 KB).
    - The check is net membership by pad name, plus every pad position to 0.01 mm: **all 3 identical**. This also proves the patch list rebuilds into exactly the netlist the search routed.
  - Identity, a pin moving to a free pin, an unbridge, and the patch list with its preview.
  - Note: `search.py` reads `interchangeable` from trilha's own `library/` (job `lib` overrides). `test_envelope_hook` swaps `envelope.TRILHA_LIB` for its frozen cards, and those cards do not carry the key.
- **Proposals:**
  - the variables (movable, held, swap group without GND/3V3, the slots);
  - 400 random proposals:
    - held parts are never moved;
    - only interchangeable pins and slots trade, within their own part;
    - a slot moves on HL and HR identically;
    - moves stay on the 0.5 mm grid in quarter turns;
    - all 6 kinds occur;
  - the aimed proposals touch the unrouted net (more than 150 of 200);
  - **envelope rejection:** C_BULK onto U_PD is refused, and a pin swap has no body to check;
  - the objective's order.
- **HttpSearch** (scratch server on 8496, scratch board copy):
  - **start → status → stop:** a second start is refused, and after the stop the process group is gone (`pgrep -g`);
  - **start → done at 0 jumpers → apply:**
    - nothing is written before apply;
    - `?v=` leaves the traces out;
    - apply writes exactly the best moves, holds the anchors and hubs, and never touches circuit.json;
    - the ghost is installed only if the patch is empty.

**New: `tests/js/search.test.mjs` (4 tests).** It loads the page's own helpers from ui.html through ui-harness and checks: the score line, the sparkline path, the layout drawing (the moved and turned body exactly where it should be, plus traces and jumpers), and the order of the last tries.

**Seen on the page:** headless Chromium (Playwright) at iPad size against :8492, screenshots during a run. The view, score, sparkline, tries and patch list update. No console errors came from the new code; two 404s are page resources that live has too.

## FILE LIST: what to copy into live

From `studio/trilha-stage3/` to `studio/trilha/`.

**Drift check first.** Live's `server.py` and `ui.html` were last changed at 07:51, before the clone. Check again:
```bash
cd "studio/trilha" && shasum -a 256 -c ../trilha-stage3/LIVE-AT-CLONE.sha256 | grep -v ': OK$'
```

New files:
1. `search.py`
2. `tests/test_search.py`
3. `tests/js/search.test.mjs`
4. `tests/fixtures/search/` (the folder: `pin`, `slot`, `unbridge` `.circuit.json` + `.state.json`)
5. `bench/search_tsci.py`
6. `sandbox/ss-gambiarra/dist/index/search.json`. The tests need it. It also says: hubs still, links I1..I8, unbridge on.
7. `sandbox/ss-rev3/dist/index/search.json`. It sets placement only: no swaps (rev 3f's by-side pin assignment) and no links.

Changed (replace whole):
8. `server.py`: the search section (`search_start`, `search_status`, `search_stop`, `search_apply`), `GET /search/status`, and the three POSTs.
9. `ui.html`: the Search section in the Components panel, its CSS, the `sr*` functions, the poll on entering the view, and a re-render when the bodies load.

Changed card. **Add one key; do not replace the file** (live's library moves on):
10. `library/xiao-esp32s3/card.json`: add the top-level key `"interchangeable"` exactly as in staging (`{"_": …, "groups": [{"pins": ["D0" … "D10"], "why": …}]}`). Every other key is unchanged. (A first draft put it under `"search"`, which is the card's image-search string. That was caught and restored before any test ran.)

**Not to copy:**
- `current-board`, `recent-boards.json` and `projects.json`: staging's pointer files. The `/open` used for the rev3 run wrote them.
- `LIVE-AT-CLONE.sha256`.
- `envelopes.json` caches in the sandbox, written by the Components view.
- The docs: README, FILES, CHANGELOG, BACKLOG.

**After copying:**
1. The suites should give ****161 OK** (149 + 12)** and ****38 pass** (34 + 4)**.
2. Restart trilha through Oraculo, because server.py changed (MERGE-AB's swap section says how).
3. Open the Components view and look for the Search section. On the real gambiarra:
   - a `search.json` beside its circuit.json, a copy of the sandbox one, gives the slots;
   - without one there are no bridges to permute, but placement and the XIAO swaps still run.
4. `/search/start` needs `~/.venvs/trilha` with shapely, as the envelope does. The server itself stays on Homebrew python3.
5. **On the real gambiarra the search has almost nothing to move until three files change** (the Trilha session's call):
   - Its `placement.json` still fixes U1, U_CAN, C_BULK and D_5V_R (MERGE-ENVELOPE). With HL/HR held, no part is free, and only the XIAO pin swaps would run.
   - A useful search needs:
     - the sandbox `placement.json` (anchors SW_L, SW_R, U_PD only);
     - the sandbox `envelope.json`;
     - a `search.json` like the sandbox one (links I1..I8, hubs still).
   - Without them, the first press looks like it does nothing.

## Open problems

1. **fastroute's thread count changes its answer.** One thread versus all threads differs by 1–3 jumpers on rev3 (for example 11 against 14). The workers climb on one-thread scores, so a climber can chase a number that the board's own ghost will not show. That is why a new best is re-routed on all threads before it counts. A cheaper fix would be the same thread count everywhere: `/ghost` on one thread, at some cost in wall time.
2. **rev3 is slow per evaluation.** About 10 s, at fastroute's `max-time`, which makes about 1 try/s for the whole pool. The KRT incremental evaluator (`incremental.mjs`, about 20 ms a move) could pre-screen proposals before fastroute. It is not wired in here.
3. **Bridges almost never drop under the requested order** (jumpers, then copper, then bridges). On gambiarra every unbridge tried added a jumper or copper. If Edson wants fewer bridges even at some copper cost, swap the 2nd and 3rd keys in `better()`. It is one line, and `search.json` could carry the choice.
4. **The hubs are held (`still`).** They are not in `placement.json` `fixed`. In the sandbox design HL overlaps SW_L by 7.74 mm² (the hub's silkscreen, ±15.6, against the switch's mesh). That pair is ignored as drawn, because both are held and unmoved. The hub's real body (±13.55 in its comment) may clear the switch; cravado decides.
5. **Hub cards do not match their components** (identity has no MPN/text match), so the bridges come from `search.json`, not from the card. A `links` key on the hub card plus a `match.text` would let the card say it.
6. **Patch list labels for unnamed nets** use the first port's name (`SW_R.NC`). The `.tsx` diff is exact. The list reads less well.
7. **The `.tsx` preview rewrites every `.PART > .PIN` selector in the file, comments included.** It is shown for Edson to apply by hand, never written.
8. **Firmware.** A pin swap moves a signal to another GPIO. The patch list names the pins, but `firmware-gim`'s pin map has to change with it. This is Edson's call, the same as `/place`'s pin trades.
9. **The search's numbers carry load from other sessions.** The pair and jumper counts are exact. The seconds are not.
