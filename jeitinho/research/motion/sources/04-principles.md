# Motion, part 04: principles and craft

The canonical texts, talks and demos, plus the makers whose motion craft people study. Prepared for the jeitinho MOTION chapter, 2026-10-23.

Verification: every YouTube id was checked through oEmbed (`title:` is quoted as returned). Every page was fetched live (HTTP 200 plus its `<title>`) except the Medium essays, which return 403 to scripts. Those were verified through Pasquale D'Silva's own Medium RSS feed, which gives the full text and the publish dates. Numbers are quoted only where the source states them. Where a talk's detail could not be read, the "says" line keeps to what was verified.

---

## A. The canon (animation principles carried into UI)

### The 12 Principles of Animation (Disney, from Thomas & Johnston's *The Illusion of Life*, 1981) · Alan Becker (demonstrator) · 2017 series · USA
- see: https://www.youtube.com/watch?v=uDqjIdI4bF4 · kind: youtube · embed: uDqjIdI4bF4
- title: "12 Principles of Animation (Official Full Series)" (AlanBeckerTutorials)
- says: Squash and stretch, anticipation, staging, straight-ahead vs pose-to-pose, follow-through and overlapping action, slow in/slow out, arcs, secondary action, timing, exaggeration, solid drawing, appeal. Each one is animated on screen. Every UI source below cites "slow in / slow out" (easing) and "timing" first. D'Silva warns that knowing the list "is not enough" (see the next entry).
- principle: Of the twelve, a UI studio needs about three: slow-in/slow-out (easing), timing, and follow-through (a single overshoot at most).

### Transitional Interfaces · Pasquale D'Silva · 2013 (9 Apr) · Australia/USA
- see: https://medium.com/@pasql/transitional-interfaces-926eb80d64e3 · kind: page · embed: none (the essay has 11 embedded GIF demos)
- also: https://medium.com/@pasql/sculpting-software-animation-7d818ddcd40a (2018 follow-up, 20 GIF/MP4 demos)
- says: "Nearly nothing in the real world does anything as jarringly as just swapping states. It would feel like a glitch." Animation is functional, not "delight". It "leverages an overlooked dimension — time! An invisible fabric which stitches space together." A list insert should first make room, then bring the item in. In 2018 he added: "Designing animation is sculpting time… the best animation feels invisible". He also attacks "the heavy-handed use of springs" as "mushy", because an oscillating element "holds our attention for no reason". His fix is a spring that is "cushioned with a single, intentional overshoot."
- principle: Motion exists to connect two states. If you allow a spring, allow at most one overshoot, never a wobble.

### Designing Meaningful Animation · Val Head · 2016 (book *Designing Interface Animation*, Rosenfeld 2016) · USA
- see: https://www.youtube.com/watch?v=OqvQhZ0bTYY · kind: youtube · embed: OqvQhZ0bTYY
- title: "Designing Meaningful Animation - Val Head - btconfDUS 2016" (beyond tellerrand)
- also: https://alistapart.com/article/designing-interface-animation-interview-with-val-head/ (A List Apart interview, 13 Sep 2016)
- says: Any animation "says something", so it must be intentional. Animation that fits the design "can become almost invisible". A brand's voice-and-tone document is "a great place to start for deciding how your brand expresses itself in motion". Run a motion audit before you write a motion style guide.
- principle: Write motion as part of the voice (the same adjectives as the typography) and audit what already moves before you add vocabulary.

### Communicating Animation · Rachel Nabors · 2016 (book *Animation at Work*, A Book Apart 2017) · USA
- see: https://www.youtube.com/watch?v=teQkx1SVq4g · kind: youtube · embed: teQkx1SVq4g
- title: "Rachel Nabors: "Communicating Animation" — Clarity 2016" (Design Systems Advocate, Jina Anne)
- also: https://www.youtube.com/watch?v=bM4qJpg7KhI ("Rachel Nabors – Animating the User Experience – btconfDUS2015")
- says: A design-systems conference talk on how teams specify and hand off animation, with motion treated as part of the system, not a one-off. I could not read a transcript, so no numbers are claimed here. Her book is the standard short text on "animation as communication" for web teams.
- principle: A motion rule only exists if it can be written down and handed to someone else (name, duration, curve, purpose).

### Creating Usability with Motion: The UX in Motion Manifesto · Issara Willenskomer · 2017 (republished on UX Mag 2022) · USA
- see: https://uxmag.com/articles/creating-usability-with-motion-the-ux-in-motion-manifesto · kind: page · embed: none (animated GIF for each principle)
- also: https://www.youtube.com/watch?v=rhddX5_uJSs (title: "Enterprise UX SF "Meaningful Motion" Issara Willenskomer", Momentum Design Lab)
- says: Motion supports usability in four ways: expectation, continuity, narrative and relationship. It does this through 12 principles: easing, offset & delay, parenting, transformation, value change, masking, overlay, cloning, obscuration, parallax, dimensionality, dolly & zoom. Motion is behaviour, not ornament, so it either helps or hurts. The manifesto gives no millisecond values.
- principle: Before naming a curve, name the job (expectation, continuity, narrative or relationship). A motion with no job gets cut.

---

## B. Platform doctrine (the big systems, with numbers)

### Material Design Motion (M1/M2 duration & easing) · Google · 2014–2018 · USA
- see: https://www.youtube.com/watch?v=cQzien5H2Do · kind: youtube · embed: cQzien5H2Do
- title: "Material Design Motion" (Google Design)
- also: https://m1.material.io/motion/duration-easing.html
- says: Mobile transitions run about 300 ms, up to 375 ms for large full-screen changes, and ">400ms may feel too slow". Tablet is about 30% longer (390 ms), wearables about 30% shorter (210 ms), desktop 150–200 ms. Entering elements take 225 ms and leaving elements 195 ms. Curves: standard `cubic-bezier(0.4,0,0.2,1)`, decelerate/enter `(0,0,0.2,1)`, accelerate/exit `(0.4,0,1,1)`, sharp `(0.4,0,0.6,1)`. "Motion appears more natural… when acceleration and deceleration occur asymmetrically."
- principle: Exit a little faster than you enter, and decelerate in while accelerating out.

### Material 3 Expressive: the motion physics system · Google · 2025 · USA
- see: https://www.youtube.com/watch?v=n17dnMChX14 · kind: youtube · embed: n17dnMChX14
- title: "Introducing: Material 3 Expressive" (Google Design)
- also: https://www.youtube.com/watch?v=6IsFP3gD28E (title: "Build next-level UX with Material 3 Expressive", Android Developers)
- says: Material moves from duration+curve to springs, split into two families. **Spatial** springs (position, size, shape) may overshoot. **Effects** springs (colour, opacity) never do. The official Compose tokens are: Expressive spatial default damping 0.8 / stiffness 380 (fast 0.6/800, slow 0.8/200), Standard spatial default 0.9/700 (fast 0.9/1400, slow 0.9/300), and all effects springs damping 1.0 (stiffness 3800 fast, 1600 default, 800 slow). The easing tokens survive: emphasized `(0.2,0,0,1)`, emphasized-decelerate `(0.05,0.7,0.1,1)`, emphasized-accelerate `(0.3,0,0.8,0.15)`, legacy `(0.4,0,0.2,1)`. Durations run in steps from 50 ms (short1) to 1000 ms (extraLong4). Source: androidx `ExpressiveMotionTokens.kt`, `StandardMotionTokens.kt`, `MotionTokens.kt`.
- principle: Things that move may bounce. Things that only fade or change colour are critically damped, so a fade never overshoots. This is close to jeitinho's "a lift or a fade, never a flash".

### Designing Fluid Interfaces · Chan Karunamuni, Nathan de Vries, Marcos Alonso (Apple) · 2018 (WWDC18 #803) · USA
- see: https://developer.apple.com/videos/play/wwdc2018/803/ · kind: page · embed: none
- says: Fluid interfaces are responsive, interruptible and redirectable: "the thought and gesture happen in parallel." Apple prefers describing elastic behaviour by damping and response rather than duration. Its advice: "we recommend starting with 100% damping, or no overshoot", and it uses 80% damping for the Now Playing dismiss "to have a little bit of bounce". Gesture hysteresis is "usually 10 points in iOS". Rubber-banding at an edge must always tell you that you have reached it, and the end of a throw is projected from momentum.
- principle: Any motion the hand can start, the hand must be able to catch and reverse mid-flight, so motion never locks input.

### Animate with springs · Jacob Xiao (Apple) · 2023 (WWDC23 #10158) · USA
- see: https://developer.apple.com/videos/play/wwdc2023/10158/ · kind: page · embed: none
- says: Springs are "the only type of animation that maintains continuity both for static cases and cases with an initial velocity". An ease-in-out "jerks to a halt as the gesture ends". The API is two numbers, a perceptual **duration** and a **bounce**. Bounce 0 is "smooth", about 0.15 is "brisk", 0.3 is "noticeable", and "be cautious about using values higher than around 0.4". "When you're not sure, use a spring with bounce 0." Choose the duration first, then the bounce. Examples use 0.4–0.6 s.
- principle: If you use springs at all, give them the same two knobs as a curve (duration plus bounce) and default bounce to 0.

### Meet Liquid Glass · Chan Karunamuni, Shubham, Bruno (Apple) · 2025 (WWDC25 #219) · USA
- see: https://developer.apple.com/videos/play/wwdc2025/219/ · kind: page · embed: none
- also: https://www.youtube.com/watch?v=IrGYUq1mklk (title: "WWDC25: Meet Liquid Glass | Apple", Apple Developer)
- says: The material "responds to interaction by instantly flexing and energizing with light" and "illuminates from within as a form of feedback". It "dynamically morphs between the controls". "Instead of fading, Liquid Glass objects materialize in and out by gradually modulating the light bending." Elements "lift up into Liquid Glass temporarily" so "the resting state stay[s] visually quiet". Reduce Motion "disables any elastic properties".
- principle: Feedback can be a change of light or lift at rest, not a flash. Under reduced motion, keep the light and drop the elasticity.

### Productive vs expressive motion (Carbon) · IBM Design · c. 2019– · USA
- see: https://carbondesignsystem.com/elements/motion/overview/ · kind: page · embed: none
- says: There are two motion moods. Productive motion "creates a sense of efficiency and responsiveness". Expressive motion is "enthusiastic, vibrant, and highly visible" and reserved for significant moments. Productive standard `(0.2,0,0.38,0.9)`, enter `(0,0,0.38,0.9)`, exit `(0.2,0,1,0.9)`. Expressive standard `(0.4,0.14,0.3,1)`, enter `(0,0,0.3,1)`, exit `(0.4,0.14,1,1)`. Durations: fast-01 70 ms, fast-02 110, moderate-01 150, moderate-02 240, slow-01 400, slow-02 700 (background dimming).
- principle: Two registers are enough: a quiet working register and a rare ceremonial one, each with its own curve.

### Executing UX Animations: Duration and Motion Characteristics · Page Laubheimer (Nielsen Norman Group) · 2020 · USA
- see: https://www.nngroup.com/articles/animation-duration/ · kind: page · embed: none
- says: Most UI animation should run 100–400 ms. Simple feedback (toggles, checkboxes) about 100 ms, modals and substantial changes 200–300 ms, and at 500 ms things "start to feel like a drag". Entering needs slightly longer than exiting (a popup about 300 ms in, 200–250 ms out). Ease-out to enter, ease-in to exit, avoid linear.
- principle: Duration scales with distance and size. Small feedback gets about 100 ms, room changes get about 250 ms.

### The Basics of Easing · Paul Lewis (Google, web.dev) · 2014 · UK
- see: https://web.dev/articles/the-basics-of-easing · kind: page · embed: none (links to live demos for each curve)
- says: Nothing in nature moves linearly. Ease-out is the default for UI because its fast start "feels responsive". Ease-in feels sluggish at the start and abrupt at the end. For ease-in-out, "something in the range of 300-500ms is typically suitable".
- principle: Never start a UI motion slowly, because the first frames are the ones the user is watching.

---

## C. The contemporary craft school (design engineers)

### "You Don't Need Animations" / "Great Animations" / animation standards · Emil Kowalski · 2023–2026 · Poland/USA
- see: https://emilkowal.ski/ui/you-dont-need-animations · kind: page · embed: none (live toggle demos on page)
- pick: Edson, 2026-10-23 08:51: "this is gold". Its rules: purpose first; weigh how often it is seen; never animate keyboard-initiated actions; under 300 ms in a product (180 ms dropdown beats 400); delays only to prevent accidents, never on follow-ups (a second tooltip opens at once); a faster spinner reads as faster loading. "Sometimes the best animation is no animation."
- also: https://emilkowal.ski/ui/great-animations · https://animations.dev/ · standards: https://github.com/emilkowalski/skills/blob/main/skills/review-animations/STANDARDS.md
- says: Animation frequency decides everything. 100+ times a day (keyboard shortcuts, command palette): "No animation. Ever." Tens of times a day: remove or drastically reduce. Occasional (modals, drawers, toasts): standard. Rare (onboarding, celebrations): delight is allowed. "UI animations stay under 300ms", and "a 180ms dropdown feels more responsive than a 400ms one". Durations: press feedback 100–160 ms, tooltips 125–200, dropdowns 150–250, modals/drawers 200–500. Default easing is ease-out, specifically `cubic-bezier(0.23,1,0.32,1)`, and "never ease-in on UI". Use ease-in-out `(0.77,0,0.175,1)` for on-screen moves. Never `scale(0)`: start from 0.9–0.97 plus opacity 0. Press feedback is `scale(0.97)` at 160 ms ease-out. Prefer CSS transitions over keyframes because transitions can be interrupted. Animate only transform and opacity. Under reduced motion, swap the bounce for a fade.
- principle: Before choosing a curve, ask how often the user will see this motion. The more often, the less motion.

### Vaul drawer & Sonner toast · Emil Kowalski · 2023 · Poland/USA
- see: https://vaul.emilkowal.ski/ · kind: page · embed: none (the drawer itself is the live demo)
- also: https://sonner.emilkowal.ski/ · essay: https://emilkowal.ski/ui/building-a-drawer-component
- says: The drawer uses `transform 0.5s cubic-bezier(0.32, 0.72, 0, 1)`, a curve "closely matching iOS" and taken from Ionic. A fast enough flick closes it on momentum. Dragging past the top is damped, so the drawer moves less the further you pull (a rubber band). Sonner deliberately runs a little slower than usual and uses `ease` rather than `ease-out` "to feel more elegant". Its enter direction matches the swipe-to-dismiss direction.
- principle: A sheet that comes in from an edge should leave the same way, with the drag and the animation sharing one curve.

### Invisible Details of Interaction Design · Rauno Freiberg (Vercel) · 2023 · Estonia/USA
- see: https://rauno.me/craft/interaction-design · kind: page · embed: none (screen-recording video demos inline)
- also: https://ui.land/
- says: Interactions should be interruptible, like flipping a book's page. iOS Settings is criticised because swiping back "does not interrupt the animation". Lightweight actions can fire mid-gesture, but destructive ones wait for release. A thrown app "retains the momentum and angle at which it was thrown". Pinch should scale immediately: a threshold-triggered animation gives "zero affordance". Frequent and keyboard-driven actions should have no motion. He removed motion from a bookmarking tool's core actions and it felt faster. Motion should show where a thing lives (an app slides out of the Dynamic Island if it came from there).
- principle: Motion follows the hand and the map: it starts where the thing came from and carries the velocity it was given.

### Family Values · Benji Taylor (Family / Avara) · 2024 · UK/USA
- see: https://benji.org/family-values · kind: page · embed: none (side-by-side 1x / 0.5x video demos)
- says: Three values: simplicity, fluidity, delight. "We fly instead of teleport." Tab transitions move in the direction of the tap. Trays vary in height so each step reads as a step, and persistent components stay put across screens. Delight (confetti, shimmer, ripple) is used selectively, with more of it on less-used features. He draws this as a "Delight-Impact Curve".
- principle: Keep delight for rare moments. Frequent paths get fluidity, and only rare ones get decoration.

### Details that make interfaces feel better · Jakub Krehel · 2025 · Czechia
- see: https://jakub.kr/writing/details-that-make-interfaces-feel-better · kind: page · embed: none (interactive demos on page)
- also: https://jakub.kr/work/shared-layout-animations
- says: An enter animation starts from `translateY(8px)`, `blur(8px)`, `opacity:0` and runs 800 ms on `cubic-bezier(0.25,0.46,0.45,0.94)`. Sections stagger by 100 ms, title words by 80 ms. The UI spring is `duration 0.45, bounce 0`. A subtle exit goes to `x:-70%`, opacity 0, `blur(4px)`. Transitions suit interactions and keyframes suit one-time staged sequences.
- principle: A page reveal can be slow and staggered. An interaction response must be short, so these belong in two different registers.

### A Friendly Introduction to Spring Physics · Josh W. Comeau · 2020 (updated 2025) · Canada
- see: https://www.joshwcomeau.com/animation/a-friendly-introduction-to-spring-physics/ · kind: page · embed: none (draggable spring sandbox on page)
- says: Springs feel "believable" where a fixed duration and curve cannot. Mass makes motion slower but gives it more inertia. Tension/stiffness makes it snappier. Friction/damping kills oscillation, so high friction gives smooth, non-bouncy motion. The sandbox example uses mass 1.75, tension 200, friction 12. Springs are for motion, not colour or opacity, and CSS `linear()` can now approximate them.
- principle: Use springs for things that travel and plain curves for things that fade.

### Motion `spring` (formerly Framer Motion) · Matt Perry · 2019– · UK
- see: https://motion.dev/docs/spring · kind: page · embed: none
- also: https://www.youtube.com/watch?v=OK7lcB0ZXws (title: "Matt Perry | Framer, Motion, and the Future of Web Animation", Jack Vaughan)
- says: Motion offers Apple-style springs on the web. `visualDuration` is "the time… the animation will take to visually appear to reach its target", and `bounce` sets the bounciness. `spring()` can also generate a CSS transition string (`"all " + spring(0.5)`), so a spring can live in plain CSS as a `linear()` curve.
- principle: A spring can be stored as a design token: name it by its visual duration and bounce, then export it to CSS.

### Functional Animation / Interactive SVG · Sarah Drasner; Cassie Evans (GSAP) · 2016 / 2021 · USA / UK
- see: https://www.youtube.com/watch?v=HaD5z2KqcGk · kind: youtube · embed: HaD5z2KqcGk
- title: "Sarah Drasner: Functional Animation - CSSConf.Asia 2016" (JSConf)
- also: https://www.youtube.com/watch?v=tTyKSnzwt-A (title: "Interactive Web Animation with SVG - Cassie Evans", beyond tellerrand)
- says: These two talks are the web-animation school's case that animation is functional and can be programmed into SVG brand marks and illustrations, not only into UI chrome. No numbers are claimed here because the transcripts were not read.
- principle: The identity (logo, sigils) can carry its own motion, kept separate from the interface's motion.

### Rive state machines · Rive · 2021– · USA
- see: https://www.youtube.com/watch?v=D0Y0EMg1b0g · kind: youtube · embed: D0Y0EMg1b0g
- title: "Feature Focus - State Machine Basics" (Rive)
- also: https://rive.app/docs/editor/state-machine/state-machine
- says: "State Machines are a visual way to connect animations together and define the logic that drives the transitions". States (idle, hovered, clicked) are timeline animations, and transitions link them into a map. This builds "interactive motion graphics that are ready to be implemented".
- principle: Define motion between named states (rest, hover, press, done), not as free animations.

---

## D. Standards (accessibility and tokens)

### WCAG 2.3.3 Animation from Interactions (+ prefers-reduced-motion) · W3C WAI · 2018 (WCAG 2.1) · international
- see: https://www.w3.org/WAI/WCAG21/Understanding/animation-from-interactions.html · kind: page · embed: none
- says: Level AAA: "Motion animation triggered by interaction can be disabled", unless the motion is essential. Motion can cause "dizziness, nausea, headaches" for people with vestibular disorders. The page's examples are parallax with a site-wide off switch, and a page-flip that is disabled under the OS reduced-motion setting. Auto-playing motion falls under 2.2.2.
- principle: Under reduced motion every movement (lift, slide, scale, parallax) becomes a fade or nothing. Opacity is the motion that is always allowed.

### Design Tokens Format Module (duration, cubicBezier, transition) · W3C Design Tokens Community Group · 2025.10 · international
- see: https://www.designtokens.org/tr/drafts/format/ · kind: page · embed: none
- says: There are three motion types. `duration` is `{value, unit: "ms"|"s"}`. `cubicBezier` is "an array containing four numbers" (examples: Accelerate `[0.5,0,1,1]`, Decelerate `[0,0,0.5,1]`). `transition` is a composite of `duration`, `delay` and `timingFunction` (example: 200 ms, 0 delay, `[0.5,0,1,1]`). There is no spring type. The spec is a Community Group report, not a W3C Standard.
- principle: Store motion as three tokens (curve, duration, transition = curve+duration+delay) so it can travel to other tools. Springs still need their own convention.

---

## E. Asia (system doctrine outside the US)

### Ant Design motion principles (自然 · 高效 · 克制) · Ant Group · c. 2016– · China
- see: https://ant.design/docs/spec/motion-cn · kind: page · embed: none (one GIF per principle; links to motion.ant.design)
- says: There are three principles. Natural (自然): motion follows natural laws. Efficient (高效): "尽量节省过渡的时间" (save transition time, finish quickly). Restraint (克制): "尽量避免夸张的动效…不去做太多的修饰而干扰用户" (avoid exaggerated motion and decoration that disturbs the user). The page gives no numbers.
- principle: The vow can be three words: natural, quick, restrained.

### 모션, 금융을 즐겁고 쉬운 경험으로 만드는 방법 (Motion makes finance easy and fun) · Ko Hyun-sun (Toss) · 2022 · South Korea
- see: https://toss.im/tossfeed/article/why-motion-in-finance · kind: page · embed: none
- says: Moving graphics are "intuitive enough to understand content without reading", and animation is "most effective for conveying emotion". Toss puts a whole meaning (account locked, shipping) into one movement. It saves celebration (confetti) for rare emotional events such as payday or a credit-score rise, and uses playful motion to soften bad news. Assets stay light (Lottie, short PNG sequences).
- principle: One motion carries one meaning. Celebration is a rare event, not a texture.

---

## F. Film and motion-graphics craft that designers cite

### Psycho / North by Northwest titles · Saul Bass · 1960 / 1959 · USA
- see: https://www.youtube.com/watch?v=aj6aBuC1Lb8 · kind: youtube · embed: aj6aBuC1Lb8
- title: "Saul Bass: Psycho (1960) title sequence" (MovieTitles)
- also: https://www.youtube.com/watch?v=1ON67uYwGaw (title: "Saul Bass: North by Northwest (1959) title sequence")
- says: Flat bars and type slide, split and cross, and the motion carries the film's theme before any image appears. This is the origin of "kinetic typography" as identity.
- principle: An identity can move with a few flat shapes on a hard grid. Simple geometry plus timing is enough.

### Dr. Strangelove titles · Pablo Ferro · 1964 · USA (born Cuba)
- see: https://www.youtube.com/watch?v=e5hX0RdD34s · kind: youtube · embed: e5hX0RdD34s
- title: "Dr.  Strangelove (1964) title sequence" (MovieTitles)
- also: https://www.artofthetitle.com/title/dr-strangelove/ · https://www.youtube.com/watch?v=OQygyWx0dqs (title: "How Pablo Ferro revolutionized movie title design", Little White Lies)
- says: Hand-lettered credit cards (Art of the Title: grease pencil on glass) sit over slow, unhurried footage of mid-air refuelling. Kubrick "filled the screen with my lettering". The contrast between slow footage and dense, irregular hand type is the whole effect.
- principle: The hand-drawn mark can stay still while the world moves slowly behind it. Motion does not need to belong to the type.

### Se7en titles · Kyle Cooper (R/GA) · 1995 · USA
- see: https://www.youtube.com/watch?v=-BJkDyCdw0c · kind: youtube · embed: -BJkDyCdw0c
- title: "Se7en (1995) title sequence" (MovieTitles)
- also: https://www.artofthetitle.com/title/se7en/
- says: Type was hand-etched into black scratchboard "because it was from the mind of the killer", then smeared and jittered in film transfer and cut up by hand in post. The jitter is the authored voice.
- principle: Jitter, flicker and strobe belong to the artwork register. Keep them out of the tool register, where feedback stays calm.

### Powers of Ten · Charles & Ray Eames (for IBM) · 1977 · USA
- see: https://www.youtube.com/watch?v=0fKBhvDjuy0 · kind: youtube · embed: 0fKBhvDjuy0
- title: "Powers of Ten™ (1977)" (Eames Office)
- says: One continuous zoom by a factor of ten every ten seconds, from a picnic to 10^24 m and back into a carbon nucleus, in 9 minutes. It is the canonical "dolly & zoom" and "contextual zooming": one unbroken camera means you never lose your place.
- principle: Show a change of scale as one continuous move at a constant rate, never as a cut.

### Visual music: Begone Dull Care / An Optical Poem · Norman McLaren & Evelyn Lambart / Oskar Fischinger · 1949 / 1938 · Canada / Germany
- see: https://www.youtube.com/watch?v=0r2COvWPO4Y · kind: youtube · embed: 0r2COvWPO4Y
- title: "BEGONE DULL CARE | Full Animated Film | National Film Board of Canada" (NFB)
- also: https://www.youtube.com/watch?v=6Xc4g00FFLk (title: "An Optical Poem - produced by Oskar Fischinger  1938", unofficial upload)
- says: McLaren painted and scratched directly onto film stock to an Oscar Peterson score. Fischinger choreographed paper shapes to Liszt. In both, motion is timed to music, not to physics. D'Silva later echoed them: "Animation is visual music… rhythm, timing, tempo."
- principle: Rhythm is a second source of motion besides physics. Tools ease, while the art can move on the beat.

### Aparelho Cinecromático · Abraham Palatnik · 1951 (piece shown: 1964) · Brazil
- see: https://www.youtube.com/watch?v=95vTgFEoYyg · kind: youtube · embed: 95vTgFEoYyg
- title: "Abraham Palatnik: Aparelho Cinecromático (1964)" (VernissageTV)
- says: This is Brazil's founding kinetic-light work, shown at the 1st São Paulo Biennial in 1951. Coloured light moves slowly behind a translucent screen, driven by motors and timed with no narrative. The motion is light changing and drifting, never snapping.
- principle: Brazil's own motion lineage is light that drifts slowly. A lift or a fade of light is already a Brazilian vow.

---

## Search terms that worked
- **English:** "Designing Fluid Interfaces WWDC 2018", "UX in Motion Manifesto", "Meaningful Transitions", "Pablo Ferro Art of the Title". YouTube results pages scraped directly were the best way to find talk ids, for example "Val Head interface animation talk", "Rachel Nabors animation talk", "Material 3 Expressive motion springs" and "Cassie Evans GSAP SVG". Medium RSS (`medium.com/feed/@pasql`) recovered the D'Silva texts. Raw androidx token files on GitHub gave the official M3 spring numbers.
- **Portuguese:** "Palatnik cinecromático" (YouTube) worked. "motion design princípios interface brasil curvas de easing" returned only English pages.
- **Chinese:** "动效设计 原则 缓动曲线 弹簧动画 设计规范 时长" led to woshipm and Tencent CDC summaries (feedback within 100 ms, micro-motion ≤ 500 ms) and to Ant Design's 自然/高效/克制.
- **Korean:** "toss.tech 인터랙션 모션 애니메이션 디자인 스프링" led to the Toss feed essay.
- **Japanese:** "UIアニメーション 原則 イージング デザイン 記事" mostly surfaced Japanese translations of web.dev and English posts.

## Dead ends
- ui-transitions.com (Johannes Tonollo's FH Potsdam thesis "Meaningful Transitions") is now a hijacked spam domain. The German-language source is lost there. Look for the PDF elsewhere.
- Material m2/m3 pages and the M3 Expressive blog render with JavaScript and gave no text to the fetcher. The numbers above come from the official Compose token sources and the m1 page instead.
- web.archive.org was rate-limited (429) or blocked for the fetcher.
- No Brazilian UI-motion thinker was verifiable (Lobo/Mateus de Paula Santos and "Luciana" could not be confirmed as motion-principle authors). Palatnik is the verified Brazilian anchor.
- Linear's "Invisible details" (Andreas Eldh, 2020) is about menu safe-triangles and has no motion numbers, so it was dropped. No official Paco Coursey motion essay was found.
- I found no Japanese design system (SmartHR, Ameba, Digital Agency) with a public motion chapter.
- Emil Kowalski's YouTube talk exists only as a third-party re-upload, so his own pages were used.
- The Motion docs list `stiffness` default as 1 on the spring page, which conflicts with common knowledge. Not used.

## Consensus and disagreement
- **Duration:** almost total agreement that UI motion lives in **100–300 ms**. Feedback is about 100 ms (NN/g; Kowalski 100–160; Carbon 70–110), menus and popovers 150–250, modals and sheets 200–300 (up to 500 for a drawer). "≥400–500 ms feels like a drag" (Material, NN/g, Kowalski). Long, staggered motion (Krehel's 800 ms reveal, Carbon's 700 ms dim) is allowed only for one-off reveals and ceremony. jeitinho's 320 ms sits at the slow edge of UI and the fast edge of ceremony.
- **Easing shape:** everyone rejects linear for movement and ease-in for anything the user is waiting on. The default is a strong **ease-out / decelerate**: Material `(0.2,0,0,1)` emphasized, Kowalski `(0.23,1,0.32,1)`, Carbon enter `(0,0,0.38,0.9)`. jeitinho's `(0.25,0.1,0.25,1)` is the CSS `ease` keyword, which Kowalski calls "too weak" for UI and keeps for hover and colour changes.
- **Enter vs exit:** agreement that exit is **shorter** than enter (Material 225/195 ms; NN/g about 300 vs 200–250 ms) and accelerates away. Kowalski differs: he uses ease-out for both enter and exit and treats ease-in as never right.
- **Springs vs béziers:** Apple and M3 Expressive moved to springs because only springs keep gesture velocity and allow interruption. The web school (Comeau, Perry, Kowalski) agrees for drag and gesture work, but keeps curves for fades and colour. M3 encodes this exactly: effects springs have damping 1.0. Everyone who uses springs warns against bounce. Apple defaults to 0 and calls >0.4 exaggerated. D'Silva allows "a single, intentional overshoot", and Kowalski allows bounce 0.1–0.3 only for drag-dismiss and play.
- **When not to animate:** strong recent agreement (Kowalski, Rauno, Family, Ant's 克制, D'Silva) that **frequency kills motion**. Anything keyboard-driven or used tens to hundreds of times a day should be instant, and delight goes only on rare moments. The 2013–2016 "delight" era (Dribbble) is now explicitly criticised.
- **Interruptibility:** Apple (redirectable), Rauno, Kowalski (CSS transitions over keyframes) and Apple WWDC23 all agree that motion must never lock input and must be retargetable mid-flight.
- **Reduced motion:** agreement that a reduced-motion user gets **fades instead of movement**. WCAG 2.3.3 (AAA) says motion from interaction must be disableable. Kowalski swaps bounce for fade, and Liquid Glass keeps light but drops elasticity. Opacity is the one motion everyone allows.
- **Vocabulary size:** the systems disagree. Material ships 16 durations and 7+ curves plus 12 springs. Carbon ships 6 durations × 2 moods. The craft school runs on about 3 curves and a frequency rule. The common minimum is one ease-out curve, one shorter exit, one "ceremony" register and one reduced-motion fallback.
- **Brand vs tool:** the film tradition (Bass, Ferro, Cooper, McLaren, Palatnik) and Carbon's productive/expressive split both separate authored, rhythmic or jittery identity motion from calm tool feedback. Head and Willenskomer put motion inside the brand voice, but only with a stated purpose.
