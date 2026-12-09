# Triage plan: turning 690 items into decisions (2026-10-12, MrGrants)

**The shape of the pile** (from `runs/2026-10-12/items.json`): 349 residencies, 115 exhibitions/open calls, 67 grants, 39 prizes, 120 unclear. 331 are due within 8 weeks, 168 have no parsed date, 27 are already past. 48 mention art + tech/science, 49 mention NYC, 26 say "emerging/student", 24 mention a fee.
**What that means:** most of it is residency noise from two directories. The real pile is ~150. The job is to spend Claude's reading on those 150 and Edson's attention on ~25.

## The four questions, as fields

Every item that survives gets one record in `state/classified.json`:

| Field | Values | Answers |
|---|---|---|
| `fit` | **A** do · **B** maybe (needs one decision) · **C** watch next cycle · **X** never | "is it good for us?" |
| `type` | cash grant · residency · exhibition · prize · commission · conference/talk | what it is |
| `money` | from the page, in words (cash / production / stipend+housing / nothing) | never from memory |
| `deadline` | ISO, verified on the official page for A and B | |
| `effort` | **S** < 1 h (form + existing texts) · **M** 2–4 h (new 500–1,000 words, re-pick samples) · **L** > 4 h (new proposal, budget, letters, references) | "how much to get it done?" |
| `network` | 1–5: who reads it, alumni density in NYC art + tech, warm path possible | the Barabási weight |
| `why` | one line | |
| `next` | the first concrete action, or the month to re-check (for C) | "what next?" |
| `decided` | Edson's word: go · later · no · (empty) | |

**Effort is cheap to estimate because the packs exist:** CV (2 pp), press kit (11 pp), work samples (BAF 6 images, Graham 20-image PDF, videos cut to 5:00), artist statements (BAF, CEF, Pollock), project texts (Don't Point at the Stars, You Have Been Denied, Starshade/Graham, FAARA seats, Pollock Witnesses), budgets, a venue letter, the reference list. An application is **S** if it only needs those; **M** if one text must be written; **L** if it needs a new project, a partner, or letters. The house rule still holds: **no application gets more than 3 hours of desk time** unless it is $20K+ or institution-led.

## The pipeline (three passes, cheapest first)

**Pass 1, code, 5 min: pre-filter.** `triage.py` drops: past deadlines, blocklist matches, "emerging / student / under 35", region-locked words (EU-only, Australia, Canada-only, India…), pay-to-show patterns ("exhibition fee", "$X per entry"), jobs, calls for papers, and residencies with no stipend word and no NYC/art-science word. Expected: 690 → ~150. Everything dropped is written to `triage/dropped.md` with the rule that dropped it, so nothing vanishes silently.

**Pass 2, Claude in parallel, ~25 min: classify.** The ~150 go to 5 agents, 30 each, with `PROFILE.md` and the item's `pages/` text. Each returns the record above, **without** web calls, `fit` A/B/C/X with a one-line reason. Rules for the agents: A only if deadline ≥ 5 days away and effort ≤ M, or effort L with money ≥ $10K / an institution we want. C is the "don't lose" bucket: every real fit whose cycle is closed or whose deadline is too close gets `next: re-check <month>` and is **added to `watch.yaml` automatically** (so the tool remembers it, not Edson). X goes to `blocklist.yaml` with the reason.

**Pass 3, Claude with the web, ~30 min: verify the A and B.** Expected 25–35 items. Open the official page, read deadline, money, eligibility, fee. Anything that fails drops to X or C. Output: `proposals/grants/hunts/2026-10-12_hunt.md`: the **Do** table (deadline · what · money · effort · hours · why), the **Maybe** list with the one decision each needs, the **Watch** list with months, and the counts of what was blocked.

**Pass 4, Edson, 15 min: decide.** go / later / no on the A and B rows. In the dashboard (a Triage tab with three buttons per row, persisted by a tiny `server.py` like biscoito's) or by replying with numbers. "go" rows enter `APPLICATION-TRACKER-2026.md` and `_next.md` with the hours budget; "later" rows keep their deadline on the Deadlines tab; "no" rows go to the blocklist.

## What we do not lose

- **The C bucket is the memory.** A good call that is closed today becomes a watch page with a re-check month. On Mondays the diff catches the opening; nobody has to remember.
- **Every X carries its reason** in `blocklist.yaml`. If a rule was wrong (a call we dismissed turns out open to O-1), the line is edited and the item comes back next Monday.
- **`state/classified.json` is permanent.** Weekly runs only classify the new items; the baseline is classified once.

## Order of work and a time box

1. Today, if Edson says go: Pass 1 + Pass 2 + Pass 3 (~1 h of Claude, 0 of Edson) → the hunt brief.
2. Tomorrow morning: Pass 4 (15 min) → "go" items dated in the tracker.
3. Then the Triage tab (1 h build) so Pass 4 is a click next Monday.
4. Weekly from Oct 19: the same three passes on the new items only (10–40 items; minutes).

**FAILED if** the brief has more than 8 "Do" rows (then it is not a brief, it is another pile) or if any "Do" row's money came from an aggregator instead of the official page.
