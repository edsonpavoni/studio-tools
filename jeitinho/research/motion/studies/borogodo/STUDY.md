Approved: tally (Edson, 2026-10-23). Implemented on the real page.

# borogodo · motion study

http://edsons-macbook-pro.local:8875/jeitinho/research/motion/studies/borogodo/

**borogodo is the hunt's desk: Monday's crawl in rows, each one decided in a keystroke (go, later, no).** You use it once a week, in one long run of keys, so Kowalski's rule comes first: a key never animates. This page is a copy with a mock of the server inside it (`mock.json`: 23 real public listings, trimmed, with the dates re-based to today; the one watched-page change is invented, and labelled as mock in it). No POST leaves the page. The real page, `studio/borogodo/`, is untouched; its face (`design/theme.css`) is linked live and only read.

## Gestures applied
- **Every key is a cut:** g, l, n, u, j, k, p, e, 1–4 and `/`. A decided row does what it does on the real page: it leaves the A/B queue at once and shows up dimmed in "decided this week", with its verdict word in place of the deadline. Focus moves to the next row as a cut. No row has a fade, an arrival or a leaving on a key.
- **Construction:** once per visit (and in the digest scene). The digest's rows arrive in reading order, 40 ms apart, and the class is dropped at 700 ms. A key pressed during the construction ends it at once, so nothing replays.
- **The week done:** when a verdict empties the queue, the words "Queue empty · N h committed" arrive. This happens once a week.
- **A watched page moves:** the machine reports it. Its block arrives once in Watch, and the header's word fades from "watch quiet" to "1 watched page moved" (yellow). The header counts snap.
- **The toast** appears as a cut, because it answers a key. It leaves after 2 s by fading out, because the clock ends it, not the hand.
- **The lift** (opacity .6 while pressed) is on a tapped row, calendar item, queue line and every button.
- **"saving… / saved"** is a cut, because it fires on every decision. **The turn** (sol) comes from studio.css.
- **44 px:** the nav, drawer and watch buttons get an invisible hit area, so their small face stays the same. The 32 px rows stay as they are (it is a desk page, used with keys).

## The one element: two candidates (switch at the top)
- **tally** (my recommendation): a 1 px line under the header, filled to the share of this week you have answered. It counts the verdicts given since the last hand-off against the A/B rows still open. On today's real state that is 2 ÷ 15, not 76 ÷ 89, so it starts near empty on a Monday. It snaps on every key; even the one element does not animate a verdict. When the last verdict lands, it sings once. It turns green (done, come and get it: /borogodo hands it off), and one ink stroke runs it end to end in 900 ms, like a pen drawn under a finished list. Then it rests green. Why: the one real event on this page is the week getting answered, and it happens once.
- **fuse**: the selected row carries its deadline as a 1 px line along its bottom. The full row is 60 days, and the line is yellow under 10 days. It shortens at the rate of time itself, one day being 1/60 of the row. It never moves on j or k. When your hand rests on a row for 900 ms, the last day of the line dims once (1.6 s), one day burning while you read. Why: the deadline is the only order that matters on a Monday. Against it: it fires on every row you stop on, so it is seen far more often than the tally.

Both rest under reduced motion. Rejected: **the sun**, the paper taking the light of the hour. It belongs to every sol page, not to borogodo, and it would break the two-faces vow.

## Questions
1. A tap on the drawer's go, later or no is a cut, like the key. Should a tap instead give the old row a 160 ms leaving before it moves to "decided"? A key pressed during the leaving would still win at once.
2. Should "Queue empty" arrive in green (ok), or stay plain ink as on the real page, leaving the green to the tally?
3. Should the tally also show on the real page when it is not chosen as the one element, as a still count with no song?

## Verified (Playwright, headless chromium, served at :8875)
- **Construction:** the class is on at 250 ms with 18 animations and is gone by 950 ms, with 0 running. Pressing j at 150 ms ends it with 0 animations.
- **g, l, n, j, k, u, 1–4:** `getAnimations()` on the list is 0 after every key, no row has an arrive or leave class, and focus moves to the next row. The toast is hidden by 2.5 s.
- **Tap:** a pressed row has opacity .6, and a tap selects it. Tapping go in the drawer runs 0 animations.
- **Undo scene:** g, then u, returns to 12 to decide and 3 decided.
- **Watch scene:** "watch quiet" fades to "1 watched page moved" in yellow, the block arrives and then rests, and "g → go" lands in Decide.
- **Done scene:** the empty state arrives (1 animation). The tally is full width with the classes done and sing, then rests green (rgb 47,125,79). It is hidden when fuse is chosen. u snaps it back.
- **Fuse:** it is 88 px for 8 days on a 645 px row, rests after 900 ms (1 animation on the tip), and j drops it with 0 animations.
- **Reduced motion:** the fuse and the tally run 0 animations.
- **Other checks:** `?one=` and `?scene=` work, and `?scene=reload` does not loop. Run page text loads from the mock. No request other than GET is sent. The strip's buttons are 44 px. The console shows no errors.
- **augury:** the same as the real page. It reports two sizes off the scale, 9 and 18, both inherited from the original.
