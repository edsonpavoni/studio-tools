# cravado · prototype versions (recommendation, 2026-10-26)

## What the others do
- **Shapr3D** (iPad CAD): versions live behind a long-press on the project, "Show Versions", one flat list (number, date, device), one explicit action: *Restore as Latest*. Viewing and promoting are separate.
- **Onshape**: a version graph (branches fork at a version); powerful, but a graph is wide and fiddly at finger scale. Useful idea: versions are read-only, and each branch records where it forked from.
- **Figma**: branch picker is opened from the file name in the toolbar; the main file is the anchor, branches sit under it.
- **Fusion 360**: the version is part of the file name in the title bar (V7), history in a side list.
- **GitHub branch picker**: tap the name, a list drops with a filter field, current marked with a check, a "default" badge.
- **Apple HIG**: a list of mutually exclusive choices = pop-up (selection) menu; on a wide view a popover is fine; actions do not belong mixed in with choices unless separated.

Takeaway: the name in the bar *is* the button (Figma, GitHub, Fusion), a grouped list beats a graph on a tablet (Shapr3D), and "look" must not equal "make current" (Shapr3D's Restore as Latest).

## Recommended interaction
Breadcrumb: `cravado › band-bench › v3.20 ▾`. The version segment is mono, the ▾ is the only hint. Tap it: a panel drops under the bar (fade + 4 px lift), full width of the 1px-ruled header, 2-level list: majors are serif group heads (with their approach in a few words), minors are 44 px rows under them.

```
cravado › band-bench › v3.20 ▾
┌──────────────────────────────────────────────────────────┐
│ v3  drum around the motor                                │
│  ● v3.20  five tips under one screwed clamp   ok  oct 26 │ ← current (dot, aurum)
│    v3.10  five lanes from one mouth           ok  oct 26 │
│    v3.00  drums around the motors            bad  oct 25 │
│ v2  GIM4305, drum on top                                 │
│    v2.10  five strips in one slot            bad  oct 25 │
│    v2.00  two drums on GIM4305              warn  oct 25 │
│ v1  first motor, winding drum            ▸ 3 versions    │ ← older majors folded
│ ──────────────────────────────────────────────────────── │
│ archived ▸ 2                                             │
│ ──────────────────────────────────────────────────────── │
│ new from v3.20:   + minor (v3.30)     + major (v4.00)    │
└──────────────────────────────────────────────────────────┘
```

- Row = mono number · serif one-line title (the old long name) · gate word in its hue (ok green / warn yellow / bad red, plain if no gate) · date. Newest first inside each major; current major open, older majors folded.
- **Tap a row = view it.** The bar then reads `v3.10 · viewing`, and a single lowercase action appears in the bar: `make current`. Current is changed only by that explicit word (no confirm dialog; it is reversible).
- **Long-press a row** (or Mac right-click): `make current`, `rename`, `archive`.
- **New**: the bottom row always forks from what you are *viewing* and names the number it will get. `+ minor` copies the assembly and asks for the one-line title; `+ major` does the same and also asks for the approach line of the new group.
- On the Mac the same panel opens from a click; arrow keys + return.

## Numbering rule
- `v<major>.<minor>`, minor always **two digits**, steps of **10**: v1.00 → v1.10 → v1.20. A new approach: v2.00.
- Why .10 and not .01: it is Edson's own example, and it leaves room for an in-between sibling (v3.15 forked from v3.10 later) without renumbering.
- Pitfall: v1.1 and v1.10 look equal as decimals and v1.100 breaks the width. So: never write v1.1; store **two integers** (`major`, `minor`) and sort on them, never on the string; reaching v1.90 is the hint that it is a new major (v1.91..99 remain if not).
- The long descriptive name becomes `title` (subtitle under the number); the number is the name.

## Two words, two things
The prototype number is the **version** (v3.20). An assembly's internal snapshots become **revisions**, written `r3` (engineering drawings already say "rev"). Full address: `v3.20 r3`. Rename `assembly.json` `version`/`versions` to `rev`/`revs` (read the old keys as a fallback once).

## Data shape
`assembly.json` adds:
```json
"proto": { "major": 3, "minor": 20, "title": "five tips under one screwed clamp",
           "approach": "drum around the motor", "from": "proto3b",
           "state": "live" }            // live | parked | archived
"rev": "r2", "revs": [{ "r": "r1", "at": "...", "note": "..." }]
```
`approach` is read from the `.00` of each major. Project file (`project.json`) adds `"current": "proto3a"` (the folder, so renumbering never breaks it). The gate colour stays computed (`worst`); folders keep their names.

## Proposed band-bench mapping (Edson decides; ? = uncertain)

| folder | proposed | title | gate | note |
|---|---|---|---|---|
| two-drum | v1.00 | two drums (first motor, winding drum v3) | bad | origin of drum v3 + key v4 |
| drum-guide | v1.10 · archived | drum guide (cheeks that turn) | bad | superseded by drum-v4 |
| drum-v4 | v1.20 · parked ? | radial slots, ribbons do not wind | bad | could be its own major; parked Oct 25 |
| two-drum-gim | v2.00 ? | two drums on GIM4305 | warn | motor change; drum+key kept, so could be v1.30 |
| proto2 | v2.10 | five strips in one slot | bad | |
| proto2b | v3.00 ? | drums around the motors | bad | Edson named it "2b"; the cup around the motor is a new architecture, so a major. Alt: v2.20 |
| proto3b | v3.10 | five lanes from one mouth | ok | from proto2b's mouth |
| proto3a | v3.20 · **current ?** | five tips under one screwed clamp, cut drum | ok | latest, green, already r2. No slot at all, so could be v4.00 |
| motor-columns | archived | motor columns | n/a | stale, wrong motor model |
| ribbon | archived | ribbon | n/a | stale, wrong motor model |

Alternative if Edson keeps his own naming: proto2 v2.00, proto2b v2.10, proto3a v3.00, proto3b v3.10, which puts 3A and 3B as the two siblings of approach 3.

## Sources
- Shapr3D, Project Versions: https://support.shapr3d.com/hc/en-us/articles/16074344685468
- Onshape, Versions and history: https://cad.onshape.com/help/Content/Document/versions_and_history.htm
- Onshape, Branching primer: https://cad.onshape.com/help/Content/Primer/branching.htm
- Figma, View and manage branches: https://help.figma.com/hc/en-us/articles/360063144053
- Apple HIG, Pull-down buttons: https://developer.apple.com/design/human-interface-guidelines/pull-down-buttons
- Apple HIG, Pop-up buttons: https://developer.apple.com/design/human-interface-guidelines/pop-up-buttons
- Apple HIG, Popovers: https://developer.apple.com/design/human-interface-guidelines/popovers
