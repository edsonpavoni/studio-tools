## IX · reading across

*What the hundred-and-some examples say to jeitinho. Nothing here is decided; it is the orchestrator's reading, for Edson to argue with.*

**Where we stand.** jeitinho's motion vocabulary today is two elements out of twenty-five: `--ease: cubic-bezier(0.25,0.1,0.25,1)` and `--t: 320ms`, plus vow 9 ("a lift or a fade, never a flash"). That bezier is exactly the CSS `ease` keyword; the craft school (Kowalski, Carbon, Material) calls it too weak for movement and keeps it for hover and colour. 320 ms sits at the slow edge of interface motion (consensus 100–300 ms) and the fast edge of ceremony (400 ms and up needs a reason).

**The tool side, in one essay** (Edson's pick, 08:51: Emil Kowalski, *You Don't Need Animations*). Purpose first. Then frequency: what is seen once can delight, what is seen a hundred times a day must not move; keyboard-initiated actions are never animated. In a product everything stays under 300 ms (a 180 ms dropdown beats a 400 ms one); only marketing pages may be slow. Delays exist to prevent accidents, never on follow-ups: the second tooltip opens at once. And the sentence that is already jeitinho's register: "sometimes the best animation is no animation." For a studio whose tools have one advanced user and are used all day, this makes the frequency rule the first motion rule, before any curve.

**What everyone agrees on.** Movement decelerates (a strong ease-out); exits are shorter than entrances and accelerate away; light (colour, opacity) never bounces, only things with mass do; anything used tens of times a day is instant, delight is for rare moments; motion must be interruptible; reduced-motion users get fades. The common minimum any system ships: one ease-out curve, one shorter exit, one ceremony register, one reduced-motion fallback.

**Where they split.** Google and Apple moved to springs (two human numbers: duration + bounce, Apple's default bounce 0, above 0.4 "exaggerated"); enterprise systems stay on béziers and a duration table because it fits CSS tokens. Material ships 16 durations and 12 springs; Carbon 6 durations × 2 moods; the craft school runs on about three curves and a frequency rule. And the deepest split: Ant, TDesign, GOV.UK treat motion as something to minimise; Material Expressive, Duolingo and Liquid Glass treat it as the identity itself. A small system has to say which side it is on.

**Two kinds of motion, never confused.** Every mature system separates tool feedback (calm, fast, functional: IBM "productive", Material "standard") from identity motion (authored, rhythmic, allowed to be strange: IBM "expressive", the idents, the trailers). jeitinho's vows so far only speak of the first. The research is mostly about the second.

**What the austere identities do** (the ones closest to a studio of black, paper and one brass line):
- Move only to fit: the Whitney W changes its angle only to meet the format's edges; stroke, colour and type never change.
- Move only when the world moves: Nordkyn reads wind and temperature, Casa da Música reads the programme. Motion at the rate of a real input, never decoration.
- Construct, then rest: MIT Media Lab 2014 and Porto build the mark cell by cell on one grid, then hold still.
- Spend motion once, at a threshold: first launch, an opening, the season. The everyday surface stays still.
- Cut, don't tween: GT Cinetype moves like subtitles, Porto's tiles snap.
- One source, many cuts: Ars Electronica cut fifteen inserts from one film; MoMA ships a template, not a library.
- Confine it to a small, coarse window: Nothing's glyph matrix, Playdate's two values. The rest never moves.
- Legibility is the limit: DEMO lets a word distort as far as it likes while it stays readable at every frame.

**What the other languages added.** The non-English scenes gave rules the English web does not repeat: SmartHR (Japan) ships its motion logo as a sealed asset with placement rules and a list of forbidden changes, exactly like a static logo; Sony generates its motion logo from an algorithm so every entrance differs while the wordmark stays fixed; Toss (Korea) designed the logo with a native gesture, the flip, and says motion branding became possible only once it had "its own movement"; SRF (Switzerland) writes on-air motion as scripts that adapt to the amount of information; Robial animates Canal+ by its own construction lines, so showing how the mark is built *is* the motion; Canal Brasil (Tátil + Plau) makes the logo a family of thirteen logotypes that take turns, and recognition comes from the switching; Globo's *plim plim* has been restyled for fifty years while its rhythm and length stay fixed. A second pass added Russia, Ukraine, Georgia, China, Korea, Portugal and Spanish America (section VIII); many of those idents are archive uploads that can vanish.

**Three rules that arrived ready-made.** Brody's ORF 2 (1992): a flat static lockup in front, a soft endlessly moving layer behind; the mark never moves, the world does. Drupsteen's VPRO leaders (1971–77): same outline, a new skin and world each time, ten years before MTV. Hans Donner's Globo: the identity *is* the ident; the still logo is a frame of it.

**Questions this leaves on the table** (for Edson, not for an agent):
1. Does motion get more of the thirty elements? The minimum vocabulary above would cost four or five (an enter curve, an exit curve, two or three durations, a ceremony duration), taking jeitinho from 25 to about 30, the ceiling.
2. Béziers or springs? Béziers fit `studio.css` and tokens; springs fit the instrument (hands, theremin, drag) where velocity must carry over.
3. Which side: is motion something jeitinho minimises in the tools, and spends only on the studio's own identity moments (a sigil forming at launch, the codex's face turning with the sun)? That is the austere reading of everything above.
4. A vow? "Motion is spent once, at a threshold; the everyday surface is still" would be the eleventh, which means releasing one.
