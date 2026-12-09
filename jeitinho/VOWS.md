# jeitinho · vows

*jeitinho is the studio's design system. Its parts have alchemical names because the tools do: the sigils come from the* Alchemy *set, the faces are nigredo and albedo, the accent is aurum, the oven is forno.*

*Ten vows, no more. Taking one means releasing one. A vow may be broken for a reason; write the reason in a comment beside the break, and Edson will say what he wants changed in that context. Nothing here is enforced by a machine.*

## The naming, before anything is drawn

**What is this thing?** Rabisco is a sheet of paper, so it is paper and has no chrome. The hub is a wall of plaques, so it is black with a glyph. Trilha is Edson's own PCB software, a board under a lamp. Forno (the print board) is a notice on the oven door. The answer decides the face (nigredo or albedo), the density, whether there is a vessel at all, and which sigil the tool bears. The elements below then supply the words. The soul of the tool lives in the naming, not in the vows.

## Who it is for

An advanced user, always Edson. Things can be small and need not be intuitive. **Functional and absurdly clean beats intuitive.** No tooltips, no onboarding, no labels that explain what a glyph already says.

## The ten vows

1. **Rules are 1px.** Hairlines divide; nothing else does. No shadow, no gradient, no emoji in chrome.
2. **Two faces: nigredo and albedo.** Nigredo (#000) for tools and instruments. Albedo (#f5f2eb) when the thing is paper, and as the day side of boards and reading pages that follow the sun. No charcoal between them.
3. **One accent, aurum, or none.** Status hues mean one thing each and are never the accent. The code (Edson, 2026-10-22): **plain** = nothing needs him · **busy** (blue) = hands off, working · **ok** (green) = done, come and get it · **warn** (yellow) = wants a look, not now · **bad** (red) = stop and look. A hue is a call and names what clears it. A tool with another state finds a word for it, never a fifth hue.
4. **Sans never bold. Serif only to name a thing. Mono only for values.** An uppercase letter-spaced label names a category; a lowercase word acts.
5. **Four sizes.** Label 11, meta 13, body 15, name 26. Reading pages may add body 16.
6. **Every tool bears a sigil.** One glyph from the *Alchemy* set (chinnan, The Noun Project), bone on black: on the home screen, on its hub tile, in its own corner. Sigils are part of the language, not decoration; a tool without one is not finished. The set and the register live in `studio/oraculo/icons/README.md`.
7. **Quiet for what is not active, ink for what is.** The active tool, the live value, the name: full ink. Everything else ash.
8. **44px under a finger.** On the iPad every target is at least 44px, extended invisibly if the glyph is small.
9. **Feedback is a lift or a fade, never a flash.** Motion is spent on arrivals and on what the machine does; the everyday surface is still. Each page may break this for one element, and says why beside it. (The chapter: `MOTION.md`. Reading pages have no motion.)
10. **Boards may look alike. Instruments must not.** The six vessels (card, key/value, bar, pill, dot, stamp) are for boards and consoles. An instrument draws what it needs from the elements and never borrows a vessel.

## The ceiling

Ten vows · thirty elements · six vessels. The numbers live here so growth is a decision.

## The moon

Once a month a short session reads every page, releases what no longer holds, and writes `MOON-<date>.md`. If the moon stops, delete jeitinho rather than obey a stale one.

## The lexicon

| Word | Is | File |
|---|---|---|
| jeitinho | the system | `studio/jeitinho/` |
| the naming | the question asked first | here |
| vows | the ten rules | `VOWS.md` |
| elements | the vocabulary of colour, type, space | `elements.json` |
| nigredo · albedo | the black face · the paper face | `data-face` |
| sol | a page that follows the sun (albedo by day, nigredo by night) | `data-face="sol"` |
| aurum | the one accent, brass gold | `--accent` |
| the hues | plain · busy · ok · warn · bad, one meaning each | `--busy --ok --warn --bad`, vow 3 |
| sigil | a tool's glyph from the Alchemy set | `studio/oraculo/icons/` |
| vessels | the six board pieces | in `studio.css` |
| glyph | an interface mark: 24 box, 20px, stroke 1.5, round ends, no fill, the ink of its place; the case is `glyphs.html` | `.glyph` in `studio.css` |
| transmute | elements → `studio.css` | `transmute.py` |
| render | markdown → a reading page, the one renderer | `render.py` |
| augury | four questions about a page, read aloud, never blocking | `augury.py` |
| codex | the living page: elements, vessels, sigils, vows | `index.html` |
| moon | the monthly reading | `MOON-<date>.md` |

In CSS the elements keep plain names (`--bg --fg --quiet --rule --accent`) so a session can build without a glossary. The ritual names are for jeitinho's parts and for talking about it.

## Scope

jeitinho binds the studio's own tools: `studio/`, `system/`, the tools folders of the artworks. Commercial projects do not follow it; a client's tool has the client's face.

## Names

Tools get clever Brazilian Portuguese names: rabisco, trilha, cravado, forno (a folder may keep an older name: rabisco lives in `studio/rascunho`). One word, lowercase on the page, a sigil beside it.
