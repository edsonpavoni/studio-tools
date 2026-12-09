# estalo

**The drawer of ideas not yet made.** Every artwork idea one line, the most Edson on top; a tap pulls its card out.
*Estalo* is the snap of an idea arriving ("deu um estalo").

http://edsons-macbook-pro.local:8895/ (https on the same port). Always on under Oraculo (`studio/oraculo/tools.json`, id `estalo`). Sigil: *insight*. Built 2026-11-17 by the new-ideas session, which owns the catalog.

## What it reads

One file: `_ideas.md` at the 0000 AI root, the ARTWORK IDEAS CATALOG. **The markdown stays the one source.** Sessions and agents (MrGrants, the new-ideas session) keep reading and writing it; estalo writes one thing into it, a rating (below). The server parses the file again whenever it changes on disk and the page looks every 30 s, so an idea added in a session shows up by itself.

## The page

- **The drawer (left).** One row per idea: VE, name, status, first line. Grouped by tier when sorted by VE.
- **The words above it.** `idea · proposed · in progress · made · fragments` turn each kind on or off (open ideas are on by default, made works off). `sort` by VE, impact, unique, concept or name. `no pixels` keeps the purely physical works. `acaso` pulls a card at random from what is showing. `lineage` shows one family in its own order.
- **Search.** Every word typed must be in the idea (name, description, conceptual line, tags, context).
- **The card (right).** Status and tier, the VE with its three axes, the description, the conceptual line, any extra block of the entry (philosophical context, kin), the tags (a tap filters by one), each lineage as a chain to walk, the sources and the line in `_ideas.md`.
- **Keys.** `/` search · `↑ ↓` or `j k` through the drawer · `esc`.
- A card has an address: `…:8895/#aura-objects`.

## Rating an idea (since 2026-11-17, Edson: "I want to be able to change the ratings of ideas on the tool")

On the card, each axis (impact, unique, concept) is five ticks. A tap sets a draft: the VE answers at once and shows what it was. `save` writes it, `cancel` drops it; moving to another card drops it too. Nothing is written by a slip of the finger.

A save (`POST /rate {id, a, b, c}`) changes, in `_ideas.md`:

- the entry's score line and its heading. VE is always the catalog's formula, `ceil(avg(A, B, C) × 10) / 10`, with `+` when the work has no pixels. 22 entries carry a VE set by hand that differs from the formula; rating one of them brings it back to the formula.
- its line in the top index, moved to where the new VE belongs (a made work keeps its place by year; an idea the index never listed is left out, as before).
- its score wherever a lineage quotes it.
- the day's line in the change log (one line per day, each change added to it) and the "last updated" date.
- "score proposed by the session, awaiting Edson's calibration" in the entry becomes "score calibrated by Edson in estalo, <date>".

The entry stays where it sits in the file; the page sorts by the number, not by the section. The first write of a day leaves a copy in `backup/`. A write that would lose an entry is refused and nothing is written. Writes are taken only from this Mac's own names and private addresses.

A test desk, the real catalog untouched: `ESTALO_CATALOG=/tmp/copy.md python3 server.py --port <a free port>`.

## What the parser expects of an entry

```
### VE 4.4+ — Title [idea | proposed | in-progress | completed]
The description, one paragraph.
_The conceptual line, in Edson's voice._
`A4 · B4 · C5 · no-pixels` · `tag` `tag`
**Any label:** an extra block, shown under its label.
→ source: where it came from
```

Lineages are the `**Name:**` lines under `## Lineages & Connections` followed by a chain with arrows; fragments are the `- **"…"**` lines under `## Raw Fragments`.

```bash
python3 server.py --check     # counts, entries missing a part, lineage names not in the catalog, lines it could not read
python3 server.py --dump      # the parsed catalog as JSON
```

A heading the parser cannot read turns estalo's lamp yellow on Oraculo (`/oraculo.json`).

## Files

`server.py` (parser, doors, the rating write) · `index.html` (the page) · `studio.css`, `motion.js` (jeitinho's copies, never edited) · `icon-180.png` (from `studio/oraculo/make_icons.py`).

## Not yet

- Writing anything but a rating from the page (a new idea, a status, a text). That is the new-ideas session's work, in the markdown.
- The sigil is a first pick (*insight*, the 200 px preview); Edson's word settles it.
- The catalog's header says 148 entries; the file holds 165 headed entries. The count in the header is kept by hand.
