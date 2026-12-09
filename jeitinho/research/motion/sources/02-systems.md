# 02 · Design systems with a motion chapter (2014–2026)

Angle: published design systems and product brands whose motion chapter is explicit. Verified 2026-10-23. Every "see" link was checked: YouTube and Vimeo through oEmbed (titles quoted), pages and mp4 files through HTTP 200 plus a read of the motion text. Token values come from the doc page or the system's own source code, and the source is named where it is code.

---

### Material Design "material motion" · Google · 2014 · USA
- see: https://m1.material.io/motion/material-motion.html · kind: page · embed: none
- also: https://m1.material.io/motion/duration-easing.html · and the Google Design essay https://design.google/library/making-motion-meaningful (it embeds the Eames "Solar Do-Nothing Machine" (YouTube kv6YvKPXQzk, title: "SOLAR DO-NOTHING MACHINE") and Ralph Steiner's "Mechanical Principles" 1930 (YouTube mkQ2pXkYjRM, title: "Mechanical Principles (1930) by Ralph Steiner [4min selection]") as references)
- moves: Motion is "material": surfaces respond, move along arcs, and ease to rest as though they had mass. The archived 2014 spec still plays its do/don't clips as webm/mp4 files (for example responsive-03-surfaceconnection-v3.mp4, which returns HTTP 200). Duration changes with the device: tablet is about 30% longer, wearables about 30% shorter, desktop 150–200 ms.
- tokens: standard cubic-bezier(0.4,0,0.2,1); deceleration (0,0,0.2,1); acceleration (0.4,0,1,1); sharp (0.4,0,0.6,1). Mobile is about 300 ms, enter 225 ms, exit 195 ms, large full-screen transitions 375 ms, and "transitions that exceed 400ms may feel too slow".
- principle: Exits run a little faster than entrances (195 vs 225 ms), and duration scales with the size of the screen.

### Material motion system (container transform, shared axis, fade through) · Google · 2018–2020 · USA
- see: https://www.youtube.com/watch?v=xiNtXsWRD3g · kind: youtube · embed: xiNtXsWRD3g · title: "Material Design Components: Material Motion - MAD Skills" (Android Developers)
- also: https://m2.material.io/design/motion/the-motion-system.html
- moves: Every navigation is reduced to four transition patterns, picked by the relationship between the two screens. Container transform is for an element that becomes a page, shared axis for spatial or sequential steps, fade through for unrelated screens, and fade for elements that enter or leave within a screen.
- tokens: the patterns are not tied to their own published values here (they reuse the M2 durations and easing).
- principle: Choose a transition by the relationship between two states, not by taste. A short list of patterns covers almost every case.

### Material 3 "Easing and duration" · Google · 2021 · USA
- see: https://m3.material.io/styles/motion/easing-and-duration · kind: page · embed: none
- also: https://m3.material.io/styles/motion/overview/how-it-works
- moves: Easing comes in two families, emphasized and standard, each with decelerate (enter) and accelerate (exit) variants. Durations form a 16-step scale named short/medium/long/extra-long 1–4.
- tokens (from Compose MotionTokens.kt, which mirrors the spec): emphasized cubic-bezier(0.2,0,0,1); emphasized-decelerate (0.05,0.7,0.1,1); emphasized-accelerate (0.3,0,0.8,0.15); standard (0.2,0,0,1); standard-decelerate (0,0,0,1); standard-accelerate (0.3,0,1,1); legacy (0.4,0,0.2,1). Durations: short1–4 = 50/100/150/200 ms, medium1–4 = 250/300/350/400, long1–4 = 450/500/550/600, extra-long1–4 = 700/800/900/1000.
- principle: Give durations a fixed scale in 50 ms steps and pair every easing with an enter version and an exit version.

### Material 3 Expressive, motion physics · Google · 2025 · USA
- see: https://www.youtube.com/watch?v=n17dnMChX14 · kind: youtube · embed: n17dnMChX14 · title: "Introducing: Material 3 Expressive" (Google Design)
- also: https://m3.material.io/blog/m3-expressive-motion-theming (title "M3 Expressive: New Motion System"); a third-party deep dive: https://www.youtube.com/watch?v=wZJZcoPVagk (title: "The NEW Material3 Expressive Motion Physics Animation System", Philipp Lackner)
- moves: Springs replace easing and duration. There are two schemes: Expressive, the default, which overshoots, and Standard, which is damped and calmer. Each has two token families at three speeds. Spatial springs (position, size, shape) may bounce. Effects springs (color, opacity) are critically damped and never bounce.
- tokens (Compose ExpressiveMotionTokens.kt / StandardMotionTokens.kt):
  - Expressive spatial: fast 800 stiffness / 0.6 damping, default 380 / 0.8, slow 200 / 0.8.
  - Standard spatial: fast 1400 / 0.9, default 700 / 0.9, slow 300 / 0.9.
  - Effects springs (both schemes): 3800 / 1600 / 800 stiffness, damping 1.0.
- principle: Split motion into "space" (it may bounce) and "light/colour" (it never bounces), and make the house style one dial: the damping.

### IBM Design Language, Animation · IBM · 2016–2019 · USA
- see: https://www.ibm.com/design/language/videos/animation/animation-overview-pe.mp4 · kind: mp4 · embed: none
- also: https://www.ibm.com/design/language/animation/overview/ · the BUCK films for the language: https://vimeo.com/325231806 (title: "IBM Design Language - Philosophy", BUCK) and https://vimeo.com/344602201 (title: "IBM Design Language-Plex", BUCK)
- moves: Brand animation is guided by four words: effective, concise, simple, engineered. All motion is of two types. Productive motion "leans toward efficiency and responsiveness". Expressive motion "is enthusiastic and vibrant". IBM frames the pair as "man and machine, organic and engineered".
- tokens: none on this page (they live in Carbon, next entry).
- principle: Name two registers of motion (working and celebrating) and let every moment declare which one it is in.

### Carbon Motion · IBM · 2018– · USA
- see: https://carbondesignsystem.com/elements/motion/overview/ · kind: page · embed: none
- also: https://ibm.github.io/motion/ (IBM Motion Generator v0.5.0, an interactive curve and duration player)
- moves: The productive/expressive pair becomes code. Each register has standard, entrance and exit curves. Productive is for micro-interactions, expressive for "occasional, important moments". Duration grows with the size of the change.
- tokens:
  - Productive curves: standard cubic-bezier(0.2,0,0.38,0.9), entrance (0,0,0.38,0.9), exit (0.2,0,1,0.9).
  - Expressive curves: standard (0.4,0.14,0.3,1), entrance (0,0,0.3,1), exit (0.4,0.14,1,1).
  - Durations: fast-01 70 ms, fast-02 110, moderate-01 150, moderate-02 240, slow-01 400, slow-02 700 (background dimming).
- principle: One easing matrix (register × enter/standard/exit) plus six durations is a complete motion vocabulary.

### Fluent 2 Motion · Microsoft · 2023 · USA
- see: https://fluent2.microsoft.design/motion · kind: page (inline demo players in each section) · embed: none
- also: https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/motion
- moves: Four principles: functional, natural (inertia, gravity, weight), consistent, appealing. Larger elements and longer distances get more time. Top-level navigation uses a quick fade rather than sliding big surfaces. Staggering is the default choreography, and important elements get longer, more prominent moves. It asks for a "no motion" setting, per WCAG.
- tokens (from @fluentui/tokens source):
  - Durations: ultraFast 50 ms, faster 100, fast 150, normal 200, gentle 250, slow 300, slower 400, ultraSlow 500.
  - Curves: accelerateMax (0.9,0.1,1,0.2), accelerateMid (1,0,1,1), accelerateMin (0.8,0,0.78,1), decelerateMax (0.1,0.9,0.2,1), decelerateMid (0,0,0,1), decelerateMin (0.33,0,0.1,1), easyEaseMax (0.8,0,0.2,1), easyEase (0.33,0,0.67,1), linear.
- principle: Build curves in strength steps (min/mid/max) so emphasis can be dialled without inventing new curves.

### Motion in Windows 11 · Microsoft · 2021 · USA
- see: https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/motion · kind: page (click-to-play GIFs) · embed: none
- also: https://fluent2.microsoft.design/motion
- moves: Five principles: connected, consistent, responsive, delightful (brief, "fleeting"), resourceful (reuse system controls). The page itself shows stills by default for accessibility and animates on click.
- tokens:
  - Direct entrance: cubic-bezier(0,0,0,1), 167/250/333 ms.
  - Point-to-point: (0.55,0.55,0,1), 167/250/333 ms.
  - Direct exit: (0,0,0,1), 167 ms, always combined with a fade.
  - Gentle exit: (1,0,1,1), 167 ms.
  - Fade: linear, 83 ms.
  - Elastic "strong entrance" in 3 keyframes: (0.85,0,0,1) 167 ms → (0.85,0,0.75,1) 167 ms → (0.85,0,0,1) 333 ms.
- principle: Time on a frame grid (83/167/250/333 ms = 5/10/15/20 frames at 60 fps), and every exit fades.

### Designing Fluid Interfaces (WWDC18, session 803) · Apple · 2018 · USA
- see: https://developer.apple.com/videos/play/wwdc2018/803/ · kind: page (video plays on page) · embed: none
- also: https://developer.apple.com/design/human-interface-guidelines/motion
- moves: This is the design thinking behind the iPhone X gestures. Respond instantly. Every animation must be interruptible and redirectable mid-flight. Throw projection uses velocity and deceleration. Springs are described to designers by two numbers only, damping ratio and response; mass and stiffness stay "behind the scenes".
- tokens: "start with 100% damping (no overshoot)". Tap-presented Now Playing uses 100% damping. Swipe-to-dismiss, which carries momentum, uses 80% damping for "a little bit of bounce".
- principle: Overshoot is earned by momentum: no gesture velocity means no bounce.

### Animate with springs (WWDC23, session 10158) · Apple · 2023 · USA
- see: https://developer.apple.com/videos/play/wwdc2023/10158/ · kind: page (video plays on page) · embed: none
- also: https://developer.apple.com/design/human-interface-guidelines/motion
- moves: SwiftUI springs are specified by duration + bounce, so a designer can read them. Springs keep velocity when retargeted. Bounce 0 is "smooth", positive is bouncy, negative is "flattened". Presets are .smooth, .snappy, .bouncy.
- tokens: bounce is a percent from -100% to 100%. Bounce 0 is "a smooth, gradual change". About 15% "doesn't feel very bouncy yet, but … feels a little more brisk". 100% oscillates like a cosine.
- principle: Specify a spring with two human numbers (how long, how bouncy) and default to zero bounce.

### Liquid Glass (WWDC25 "Meet Liquid Glass", session 219) · Apple · 2025 · USA
- see: https://developer.apple.com/videos/play/wwdc2025/219/ · kind: page (video plays on page) · embed: none
- also: https://developer.apple.com/videos/play/wwdc2025/356/ ("Get to know the new design system") · HIG motion: https://developer.apple.com/design/human-interface-guidelines/motion
- moves: Material and motion are designed "as one". Objects "materialize" by modulating lensing instead of fading. Controls morph between states. The glass has a "gel-like flexibility" and gets thicker, with deeper shadows, as it grows. Reduced Motion "disables any elastic properties". The HIG adds: make motion optional, keep feedback brief and precise, avoid motion on frequent interactions, let people cancel.
- tokens: not published.
- principle: Let the substance define the motion. If your material is glass, ink or graphite, its appear/disappear verb should come from that substance and not from a generic fade.

### Atlassian Design System, Motion · Atlassian · 2024–2026 · Australia
- see: https://atlassian.design/foundations/motion · kind: page · embed: none
- also: https://atlassian.design/foundations/motion/applying-motion
- moves: Four principles: human, clarity ("a clarifying layer, not decoration"), accessible, performant. Interactions take 50–150 ms and transitions 150–400 ms. Entrances and exits are deliberately asymmetric. Entrances use ease-out and a bolder curve. Exits use ease-in and are "shorter, faster, and less dramatic", typically 50–100 ms shorter. Elements exit the way they came. Use only one or two properties, preferably transform and opacity.
- tokens:
  - Durations: instant 0, xxshort 50, xshort 100, short 150, medium 200, long 250, xlong 400, xxlong 600 ms.
  - Curves: ease-out bold (0,0.4,0,1); ease-in-out bold (0.4,0,0,1); ease-in practical (0.6,0,0.8,0.6); ease-out practical (0.4,1,0.6,1).
  - Keyframes: scale small 95→100%. Flag: enter 250 ms bold, exit 200 ms practical.
- principle: Entrances are bold and exits are practical. An exit is always shorter than its entrance.

### Salesforce Lightning "Kinetics" · Salesforce · 2019 · USA
- see: https://v1.lightningdesignsystem.com/kinetics/choreography/making-things-move/ · kind: page (HTML5 video demos inline) · embed: none
- also: same site, Kinetics section
- moves: Speed comes from element size relative to the viewport: small moves faster, large moves slower. Easing comes from the trigger and the metaphor. User-triggered motion uses ease-out, system-triggered uses ease-in-out. Moving into view uses ease-out, moving out uses ease-in. Color and opacity get no easing ("like a dimmer switch"), and robotic things get linear motion. It warns that scrolljacking and parallax harm some users.
- tokens: --kx-duration-xshort 75 ms, short 150, normal 250, long 400, xlong 600. Icons use short, vertical navigation normal, panels long.
- principle: Ease only things that have mass. Light and color change without acceleration.

### Spectrum 2, Motion · Adobe · 2024– · USA
- see: https://spectrum.adobe.com/page/motion/ · kind: page (static frames; the guidance is still "in development") · embed: none
- also: same
- moves: Motion is split into directional, interaction and wayfinding. Linear direction means progress, diagonal means a context switch (the external-link arrow), clockwise means a waiting loop. Microinteractions include buttons that scale down on press. Use motion sparingly and only on the most important actions. Large-surface motion must honor reduced-motion settings. Consider RTL and culture.
- tokens: not published on the page.
- principle: Give direction a meaning (forward, out, waiting) and never use it decoratively.

### Pajamas, Animation fundamentals · GitLab · 2019– · USA (remote)
- see: https://design.gitlab.com/product-foundations/motion · kind: page · embed: none
- also: same
- moves: Five purposes: feedback, focus, explanation, engagement, emotional. Three principles: realistic, purposeful, optional/accessible (prefers-reduced-motion). Duration scales with distance and complexity. "Too much animation can distract a user and disrupt their task."
- tokens: $gl-easing-linear; $gl-easing-default = ease (hover); $gl-easing-out-cubic = cubic-bezier(0.22,0.61,0.36,1) (focus/action). Durations: 100 ms list hover, 200 ms interactive hover/focus, 500 ms action feedback, 600 ms position/complex. Skeleton pulse is linear over 1 s.
- principle: Before animating anything, list the purposes motion may serve and refuse the rest.

### Ant Design, Motion (动效) · Ant Group / Alibaba · 2016– · China
- see: https://ant.design/docs/spec/motion · kind: page (GIF demos) · embed: none
- also: https://motion.ant.design/ (Ant Motion, the React animation library)
- moves: Three principles: natural (a button "dips and springs back like a leaf on water"), performant (transitions as short as possible; disappearance is faster and happens as one unit, with no stagger), concise (not dramatic).
- tokens (antd v5 source, seed.ts + genCommonMapToken.ts):
  - Durations: motionUnit 0.1 s, giving Fast 0.1 s, Mid 0.2 s, Slow 0.3 s.
  - Curves: easeOutCirc (0.08,0.82,0.17,1), easeInOutCirc (0.78,0.14,0.15,0.86), easeOut (0.215,0.61,0.355,1), easeInOut (0.645,0.045,0.355,1), easeOutBack (0.12,0.4,0.29,1.46), easeInBack (0.71,-0.46,0.88,0.6), easeOutQuint (0.23,1,0.32,1), easeInQuint (0.755,0.05,0.855,0.06).
- principle: Make the whole timing scale one variable (a unit × 1/2/3) and stagger entrances only, never exits.

### TDesign, 动效 Motion · Tencent · 2022– · China
- see: https://tdesign.tencent.com/design/motion · kind: page (interactive demos: axis switcher, container, fade) · embed: none
- also: source of the page: github.com/Tencent/tdesign → site/src/pages/design/motion.vue
- moves: Three principles: understanding, focusing, empathy (理解、聚焦、共情). Motion is micro (inside an element: icons, checkbox, input shake) or macro, and macro has three modes: axis movement, container transformation, fade in/out. The mode is chosen by the spatial relationship of the elements. The page includes a motion self-check form, because "adding motion … is not a must".
- tokens (tdesign-common _variables.less): easing cubic-bezier(0.38,0,0.24,1); ease-out (0,0,0.15,1); ease-in (0.82,0,1,0.9). Durations: base 0.2 s, moderate 0.24 s, slow 0.28 s.
- principle: Keep a self-check list that every new animation must pass before it ships.

### SEED Design, Motion · Daangn / Karrot (당근) · 2023– · South Korea
- see: https://seed-design.io/docs/foundation/motion · kind: page (no live demo; tokens only) · embed: none
- also: same
- moves: Two scales, split at a hard 0.2 s line. Micro motion (button press, input focus, scroll) is 0.2 s or less. Macro motion (page transitions, modals, slide menus) is longer than 0.2 s. There are four timing roles: easing, enter, exit, expressive.
- tokens: durations d1–d6 = 50/100/150/200/250/300 ms. Curves: easing (0.35,0,0.35,1), enter (0,0,0.15,1), exit (0.35,0,1,1), enter-expressive (0.03,0.4,0.1,1), exit-expressive (0.35,0,0.95,0.55). pressed-scale is 150 ms on (0,0,0.15,1).
- principle: Draw one numeric line between micro and macro motion (here 200 ms) and give each side its own curves.

### Spindle, アニメーション · CyberAgent / Ameba · 2021– · Japan
- see: https://spindle.ameba.design/styles/animation/property/ · kind: page · embed: none
- also: https://spindle.ameba.design/styles/animation/
- moves: Easing and duration variables are packaged into "Animation Types", which components consume. There are only two curves: Ease Out ("gives the motion contrast", メリハリ) and Ease In Out ("no sudden movement, a sense of safety", 安心感). If the user can predict the end state, keep it short.
- tokens: Fast 150 ms (closing dialogs, when the user wants speed), Neutral 350 ms (general), Slow 500 ms (large objects, large changes). Curve values are not printed on the page.
- principle: Three durations and two curves can be enough. Name them by feeling (fast/neutral/slow) and not by number.

### Porsche Design System, Motion · Porsche · 2023– · Germany
- see: https://designsystem.porsche.com/v3/styles/motion · kind: page (clickable "play" demos: moving, enter/exit, show/hide, expand) · embed: none
- also: https://designsystem.porsche.com/v4/scss/motion/usage/
- moves: There are three easings by role. Base is for hover/active, tabs and fades. "In" is for things that appear fast and settle (banner, toast, modal). "Out" is for closing and leaving.
- tokens: durations short 0.25 s, moderate 0.4 s, long 0.6 s, very-long 1.2 s. Curves served in the page CSS: (0.25,0.1,0.25,1) for base, (0,0,0.2,1) and (0.4,0,0.5,1) for in and out (the page shows graphs, not numbers).
- principle: A luxury brand can be slower. Porsche's shortest step (250 ms) is where most product systems sit in the middle.

### Audi CI: UI animation and motion branding · Audi (Strichpunkt; Blackspace) · 2018 / 2023 · Germany
- see: https://blackspace.com/work/audi-logo-ending · kind: page (mp4s inline, e.g. 2023_BS_Audi_Logo_Ending_Opener.mp4, HTTP 200) · embed: none
- also: https://www.designweek.co.uk/issues/5-11-march-2018/audi-rebrands-taking-digital-first-identity/ · Audi CI portal (UI guide): https://www.audi.com/ci/en/guides/user-interface/introduction.html
- moves: The 2018 digital-first CI defined an S-curve easing taken from the car itself: "powerful acceleration at the start, and swift deceleration at the end" (Strichpunkt, via Design Week). The UI guide has "Response Effect" and "Functional Animation" chapters and limits ambient motion to background layers. Blackspace's 2023 logo opener and closer merge the four rings with the film.
- tokens: not published openly (the UI-animation subpages now return 404).
- principle: Take the curve from the product's physical behavior. A car accelerates hard and brakes smoothly, and the UI does the same.

### Duolingo world characters · Duolingo · 2022– · USA
- see: https://www.youtube.com/watch?v=fgOqvyPif3g · kind: youtube · embed: fgOqvyPif3g · title: "How we animate the Duolingo world - The innovative tech behind our characters" (Duolingo)
- also: https://blog.duolingo.com/world-character-visemes/
- moves: Characters are a motion system in their own right. They are built in Rive state machines (idle, talking, reacting), which blend states at runtime instead of playing fixed clips, and lip-sync uses visemes at scale. Character motion is how the brand's emotion shows up (encouragement, celebration).
- tokens: not published (state machines, not curves).
- principle: When the brand has a character, its motion is states plus transitions between them, not timelines.

### Lottie · Airbnb · 2017 · USA
- see: https://airbnb.io/lottie/ · kind: page (live animations) · embed: none
- also: Airbnb engineering post "Introducing Lottie" on Medium (blocked by Cloudflare for scripted fetch; open it in a browser)
- moves: This is not a guideline but the infrastructure that let brand motion leave After Effects intact. A designer's animation is exported as JSON and rendered natively on iOS, Android and the web. It made "motion as an asset in the system" possible.
- tokens: n/a.
- principle: Ship motion as data the system can play, so the designer's timing survives to production unchanged.

### GOV.UK Design System · Government Digital Service · 2018– · UK
- see: https://design-system.service.gov.uk/styles/ · kind: page · embed: none
- also: same
- moves: The Styles index has no motion or animation chapter at all (checked 2026-10-23). The near-absence of animation is itself the stance: content, speed and accessibility come first.
- tokens: none.
- principle: "No motion" is a legitimate, documented choice. If you choose it, say so.

---

## Search terms that worked
- **English:** "motion guidelines duration tokens" + system name; direct doc URLs (/motion, /foundations/motion, /styles/motion) checked with curl worked far better than search. Reading token source on GitHub (androidx MotionTokens.kt, ExpressiveMotionTokens.kt; microsoft/fluentui tokens; ant-design seed.ts; Tencent tdesign-common _variables.less) gave exact values when doc sites were JS-only.
- **Chinese:** "TDesign 动效 设计原则 时长 缓动" gave only generic results. The value came from the TDesign repo (site/src/pages/design/motion.vue, found via `gh api search/code`). Ant Design's 动效 page is at /docs/spec/motion.
- **Japanese:** "デザインシステム モーションガイドライン イージング デュレーション" surfaced only Western systems. Spindle (Ameba) was found by probing its /styles/ tree (アニメーション → プロパティ).
- **Korean:** "디자인 시스템 모션" / "TDS motion" returned nothing for Toss. SEED Design (당근) was found at seed-design.io/docs/foundation/motion.
- **German:** "Deutsche Bahn Marke Motion Bewegung" returned the 2026 DB rebrand press (sleeper/Schwellen motif "to show movement") but no public motion spec.
- **YouTube:** searching with allowed_domains=youtube.com, then confirming with oEmbed, worked well (Google Design, Android Developers, Duolingo).

## Dead ends
- **Shopify Polaris** motion page: polaris.shopify.com/tokens/motion now redirects to shopify.dev/docs/api/polaris, and the motion chapter is retired.
- **SAP Fiori** motion design: www.sap.com/design-system/... returns 403 to scripted fetch, so it is not verified (it may open fine in a browser).
- **Pinterest Gestalt** motion: behind Okta sign-in. **Uber Base**: JS shell only, not verifiable. **Primer**: no motion page.
- **Audi** CI "UI Animation" subpages: 404 after the CI portal moved.
- **Arco Design**, **Semi Design** (ByteDance): the doc pages are JS-only and the token files were not found at the guessed paths, so they are dropped rather than guessed.
- **Toss TDS, LINE Design System, Telekom Scale, DB, Mercedes MBUX, BMW, Spotify Encore, Wise, Monzo, Revolut, Stripe, Linear, Vercel Geist, Raycast, Arc, Nike, Meta, Telegram:** no public motion chapter was found or verified. Geist has no motion section.
- **Siemens iX** /docs/styles/motion and **PatternFly** /design-foundations/motion return 404. **SmartHR** motion tokens path returns 404. Digital Agency (デジタル庁) DADS has no motion section in its nav.
- **Material 3 Expressive spring values:** third-party sites disagree (0.73 vs 0.8 damping). The Compose source settled it: 0.8.
- **WebSearch budget:** it ran out about two-thirds of the way through, so the Korean, Spotify and automotive searches were cut short. Car-UI systems (MBUX, BMW) deserve a later pass, probably through agency case studies.

## Patterns
- **Duration band.** Almost everyone lives between 50 and 600 ms. Micro interactions take 50–150 ms, component transitions 150–300 ms, and large surfaces 400–600 ms. Above about 400 ms needs a reason (Material 2014: "may feel too slow"). The brand outliers are Porsche (shortest step 250 ms, 1.2 s top) and Carbon's 700 ms background dim.
- **Size sets speed.** Bigger elements and longer distances get more time (Salesforce, Fluent, Pajamas, Carbon). Duration is a function, not a choice.
- **Asymmetric enter/exit.** Entrances decelerate (ease-out) and run longer. Exits accelerate (ease-in), run shorter and often fade. Material 2014 uses 225 vs 195 ms, Atlassian exits are 50–100 ms shorter, Windows always fades on exit, and Ant Design exits as one unit with no stagger.
- **Two registers.** Nearly every system names a calm/working register and a loud/celebrating one: IBM productive/expressive, M3 standard/expressive, SEED easing/expressive, Atlassian practical/bold. The difference is usually only curve strength or spring damping.
- **Light does not bounce.** Color and opacity change without acceleration or overshoot (Salesforce "dimmer switch"; M3 effects springs critically damped, damping 1.0). Only things with mass ease or bounce.
- **Reduced motion is universal.** Every system names it (Apple, Atlassian, Spectrum, Fluent "no motion", Pajamas prefers-reduced-motion). Apple's Liquid Glass shows the mature version: reduce motion removes elasticity but keeps the material.
- **Disagreement: bezier vs spring.** Google (2025) and Apple (2018→2023) moved to springs that are interruptible, keep velocity, and are described by two human numbers (Apple: duration + bounce; earlier damping + response). Enterprise systems (Carbon, Fluent, Atlassian, Ant, TDesign, SEED) stay on cubic-bezier plus a duration table, which is easier to put in CSS tokens.
- **Disagreement: how much motion at all.** Ant, TDesign ("not a must", with a self-check form), Pajamas and GOV.UK treat motion as something to minimise. Material Expressive, Duolingo and Liquid Glass treat it as the identity itself. A small studio system has to decide which side it is on and write that decision down.
