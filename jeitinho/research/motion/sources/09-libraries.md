# 09 · Motion libraries for web and UI (2014–2026)

Appendix for the jeitinho MOTION chapter. Every "see" link was checked live on 2026-10-23 (HTTP 200 plus page title). Entries tagged [fetched] were also read by fetch, and their "moves" line comes from that read. In the others, "moves" describes the page from its title and type and should be eyeballed once. Repo creation dates, licenses and maintenance state come from the GitHub API on the same day. A "—" means the fact could not be verified, so it is left out on purpose. Every "see" here is a page, so every embed is "none". No YouTube or Vimeo id could be verified from an official channel inside the search budget.

## JavaScript libraries

### Motion (formerly Framer Motion) · Matt Perry / Motion Division · 2018 · Netherlands (Amsterdam)
- see: https://motion.dev/examples · kind: page · embed: none
- title: Examples: React, JavaScript, and Vue animation snippets | Motion
- also: https://motion.dev/docs/react-layout-animations · https://motion.dev/docs/react-animate-presence · https://github.com/motiondivision/motion
- model: Declarative, with spring physics by default. You give a value a target and it settles. It also does layout animation (automatic FLIP and shared elements via `layout` / `layoutId`) and exit animation (`AnimatePresence`). The engine is a hybrid: the browser's Web Animations API where it can, JS where it must. MIT. The mini `animate()` is 3.2 kb, and React is where it is strongest.
- moves: A grid of live snippets: springs, drag, layout reflows, exit animations, scroll-linked progress.
- principle: Describe end states and let the engine find the path. Layout changes should animate, not jump.

### GSAP (GreenSock Animation Platform) · GreenSock (Jack Doyle), now Webflow · 2008, v3 2019, free since 2025 · USA
- see: https://gsap.com/showcase/ · kind: page · embed: none
- title: GSAP Showcase
- also: https://gsap.com/scroll/ · https://gsap.com/docs/v3/Plugins/ScrollTrigger/ · https://gsap.com/docs/v3/Plugins/Flip/ · https://gsap.com/docs/v3/Plugins/SplitText/ · https://gsap.com/blog/3-13/
- model: Imperative tweens composed into timelines with labels and offsets. It is the most exact way to choreograph a sequence. ScrollTrigger pins and scrubs to scroll, Flip animates layout changes, SplitText breaks up type. Since 3.13 (29 April 2025, paid for by Webflow) everything is "100% FREE … even for commercial use", bonus plugins included. The license is GSAP's own, not MIT/OSI, so check the terms if open-source purity matters.
- moves: Award-site case studies: pinned scroll scenes, text reveals, morphing SVG, page-to-page choreography.
- principle: When the story has an order, write it as one timeline with named beats, not as scattered transitions.

### anime.js v4 · Julian Garnier · 2016, v4 · France (Paris) [fetched]
- see: https://animejs.com/ · kind: page · embed: none
- title: Anime.js | JavaScript Animation Engine
- also: https://github.com/juliangarnier/anime
- model: A light, framework-free tween engine. v4 is modular: timelines, a Scroll Observer for scroll sync, Draggable (snap, flick, throw) and `createSpring`. MIT.
- moves: The homepage is itself a demo: staggered grids, timelines, draggable objects and spring easing all play in place.
- principle: One small engine with stagger built in covers most brand motion without a framework.

### React Spring · Paul Henschel / Poimandres (pmndrs) · 2018 · Germany
- see: https://www.react-spring.dev/examples · kind: page · embed: none
- title: Examples | React Spring
- also: https://github.com/pmndrs/react-spring
- model: Physics only, with no durations. Every value is a spring (mass, tension, friction), so an interrupted animation carries its velocity into the next one. Hooks API; MIT.
- moves: Interactive sandboxes: draggable cards, trails, parallax, morphing shapes, all springing.
- principle: A motion that can be interrupted should be a spring, because springs keep their velocity and timelines don't.

### AutoAnimate · FormKit (Justin Schroeder) · 2022 · USA
- see: https://auto-animate.formkit.com/ · kind: page · embed: none
- title: AutoAnimate - Add motion to your apps with a single line of code
- also: https://github.com/formkit/auto-animate
- model: Zero config. Point it at a parent element and it animates the children as they are added, removed or moved (automatic FLIP). Works with React, Vue, Solid, Svelte or plain JS. MIT.
- moves: Lists that reorder, accordions, and cards that slide in and out as you click the demo controls.
- principle: The cheapest motion that pays off is making list and DOM changes visible. One line, everywhere.

### Theatre.js · Theatre.js Oy · 2021 (repo from 2013) · Finland [fetched]
- see: https://www.theatrejs.com/ · kind: page · embed: none
- title: Theatre.js - animation toolbox for the web
- also: https://www.theatrejs.com/docs/latest · https://github.com/theatre-js/theatre
- model: A visual keyframe editor (dope sheet, graph editor) that runs in the browser on top of your code. It drives DOM, Three.js or any JS value, and the edits export as JSON that the small core plays back. Apache-2.0. The repo was last pushed in August 2024, so treat it as dormant.
- moves: Demo videos of a 3D butterfly scene keyframed in the sequence editor.
- principle: When the curve needs a designer's hand, let the designer key it in the browser and ship the JSON.

### Lenis · darkroom.engineering (formerly Studio Freight) · 2022 · —
- see: https://lenis.darkroom.engineering/ · kind: page · embed: none
- title: Lenis – Smooth Scroll
- also: https://github.com/darkroomengineering/lenis
- model: Smooth scroll that keeps native scrolling, so position: sticky, the native scrollbar and the browser's find still work. It eases the scroll value instead of hijacking the page, and pairs with GSAP ScrollTrigger. MIT.
- moves: The page scrolls with easing, and scroll-linked sections move in sync.
- principle: Smooth the scroll value, never replace the scroll: native behaviours must survive.

### Locomotive Scroll v5 · Locomotive · 2016, v5 rewrite · Canada [fetched]
- see: https://scroll.locomotive.ca/docs · kind: page · embed: none
- title: Introduction | Locomotive Scroll Documentation
- also: https://github.com/locomotivemtl/locomotive-scroll · https://locomotive.ca/
- model: Attribute-driven viewport detection and parallax (`data-scroll`, `data-scroll-speed`) using IntersectionObserver. v5 is a full rewrite that uses Lenis 1.3.17 as its scroll engine. About 9.4 kB gzipped. MIT.
- moves: The docs pages show parallax layers and in-view reveals as you scroll.
- principle: Parallax as HTML attributes: speed belongs in the markup, next to the element it moves.

### Barba.js · Luigi De Rosa (v1); barba team (v2) · 2015 · Italy [fetched]
- see: https://barba.js.org/ · kind: page · embed: none
- title: barba.js
- also: https://github.com/barbajs/barba
- model: Turns a multi-page site into PJAX. It swaps a container and gives you leave/enter hooks, and you bring your own animation engine (usually GSAP). MIT. Last pushed December 2024. Native cross-document View Transitions now cover much of what it did.
- moves: The site animates between its own pages. The /showcase/ page was empty (submit form only) when fetched, so watch the home page navigation itself.
- principle: A page change is two animations, leave and enter, with a data swap between them.

### Swup · Georgy Marchuk (gmrchk) and the swup team · 2017 · Czech Republic [fetched]
- see: https://swup.js.org/getting-started/demos/ · kind: page · embed: none
- title: Demos — swup
- also: https://swup.js.org/ · https://github.com/swup/swup
- model: Page transitions for server-rendered sites, driven by CSS classes (`is-animating`, `is-leaving`), with a plugin system. One plugin wires up View Transitions. Still maintained in 2026. MIT.
- moves: Linked demos: Basic (fade), Slide, Overlay, Slideshow (both pages visible), Reveal (masks and gradients), plus fragment modals and cached infinite scroll.
- principle: Let CSS classes own the look of a transition and let the library own only the timing of the swap.

### Splitting.js · Stephen Shaw · 2018 · USA (Houston)
- see: https://splitting.js.org/ · kind: page · embed: none
- title: Splitting.js
- also: https://github.com/shshaw/Splitting
- model: Splits text, grids and images into spans and writes CSS custom properties (`--char-index`, `--word-index`) on them, so the staggering happens in pure CSS. Tiny; MIT. Last pushed June 2024.
- moves: Letter-by-letter reveals, wave text and image-grid effects, all done in CSS on the demo page.
- principle: Stagger by index variables in CSS, and JS only has to count once.

### NumberFlow · Max Barvian · 2024 · USA (San Diego)
- see: https://number-flow.barvian.me/ · kind: page · embed: none
- title: NumberFlow for React - An animated number component
- also: https://github.com/barvian/number-flow
- model: A component that animates a changing number digit by digit, with digits rolling like an odometer. It is formatting-aware (Intl.NumberFormat), accessible, dependency-free, and available for React, Vue, Svelte and vanilla. MIT.
- moves: Prices, counters and percentages whose digits roll into their new values.
- principle: Numbers change in place; only the digits that changed move.

### Kinesis · Amine Bouyarmane · — · — [fetched]
- see: https://kinesisjs.com/ · kind: page · embed: none
- title: Kinesis: interactive motion, written in CSS
- also: https://github.com/amineyarman/Kinesis.js
- model: Tilt, parallax, magnetic, drag and scroll effects written as CSS properties and animated with springs. The same names work in JS. 14 KB, no dependencies, MIT.
- moves: The hero postcard tilts toward the pointer while its sun, mountains and title shift at different depths.
- principle: Pointer-reactive depth can be declared like any other style, without a scripting layer.

## Designer tools that export motion

### Lottie (lottie-web) · Airbnb; built on Bodymovin by Hernan Torrisi · 2017 (repo from 2015) · USA / Argentina [fetched]
- see: https://github.com/airbnb/lottie-web · kind: page · embed: none
- title: GitHub - airbnb/lottie-web: Render After Effects animations natively on Web, Android and iOS, and React Native.
- also: https://lottie.airbnb.tech/ (docs; airbnb.io/lottie redirects here)
- model: After Effects animation exported as JSON (Bodymovin) and played by native or web runtimes. Vector, scalable, timeline-only. Interactivity has to be scripted around it. The lottie-web player is not tiny. MIT.
- moves: The README's example GIFs (Example1–4, community animations) loop vector character and icon animations. The docs site is JS-rendered and did not expose its media to fetch.
- principle: When motion is drawn by an animator, ship the animator's file, not a re-coded copy.

### dotLottie + LottieFiles · LottieFiles · 2023 (dotLottie) · Malaysia [fetched]
- see: https://lottiefiles.com/featured · kind: page · embed: none
- title: Featured Free Lottie Animations - Curated Motion Designs
- also: https://dotlottie.io/ · https://github.com/LottieFiles/dotlottie-web
- model: A .lottie file packs several animations, shared assets, themes (dark mode, brand swaps) and interactive state machines (click, hover, complete) into one compressed file. The new web player is Rust + WASM. MIT player. The state machines narrow the old gap between Lottie (playback) and Rive (interaction).
- moves: A wall of community Lottie animations playing in the browser.
- principle: Ship one motion file per symbol, with themes inside it, so dark mode doesn't need a second export.

### Rive · Rive Inc. (Guido and Luigi Rosso) · 2020 (formerly Flare, 2Dimensions) · USA [fetched]
- see: https://rive.app/marketplace/ · kind: page · embed: none
- title: Rive - Marketplace
- also: https://rive.app/docs/editor/state-machine/state-machine · https://github.com/rive-app/rive-wasm
- model: An editor plus open runtimes. The animation and its logic live in one binary file, as state machines with inputs and listeners, and data binding lets app data drive properties. GPU Rive Renderer. Runtimes are MIT with no royalties, but authoring is locked to the Rive editor. One customer reports files dropping from about 150 KB to 15 KB.
- moves: Community files playing and reacting to hover and click: characters, buttons, loaders.
- principle: An interactive symbol is a state machine. Design its states and transitions, not just its loops.

### Jitter · Jitter · — · — [fetched]
- see: https://jitter.video/templates/ · kind: page · embed: none
- title: Free motion graphics templates · Jitter
- also: https://jitter.video/
- model: A collaborative, Figma-like motion tool in the browser for brand teams. Presets and a timeline, with export to video, GIF and Lottie ("20,000 creative teams" per its site).
- moves: Template previews: animated product shots, type, logos and UI loops.
- principle: Brand motion should start from presets the whole team can remix, not from a blank timeline.

### Flow · JABT Labs · — · — [fetched]
- see: https://createwithflow.com/ · kind: page · embed: none
- title: Flow
- also: https://createwithflow.com/
- model: Imports Sketch, Figma and SVG, animates between layers and properties on a timeline, and exports Lottie, Swift, React, web, animated SVG, GIF, APNG and video. The site's latest copyright is 2023, so check that it is still maintained before relying on it.
- moves: Product animations that move from design frames to code.
- principle: Animating between design states, not drawing keyframes, matches how product designers think.

### Lottielab · Lottielab · — · —
- see: https://www.lottielab.com/ · kind: page · embed: none
- title: Lottielab | Create & edit Lottie animations
- also: https://www.lottielab.com/
- model: A browser editor that makes and edits Lottie files directly, with no After Effects in the chain. Exports Lottie, video and GIF.
- moves: Animated product and illustration samples on the landing page.
- principle: Edit the shipping format directly so that what the designer sees is what the app plays.

### Spline · Spline · 2020 · USA [fetched]
- see: https://spline.design/ · kind: page · embed: none
- title: Spline - 3D Design tool in the browser with real-time collaboration
- also: https://spline.design/
- model: A collaborative 3D tool in the browser with states, events, transitions, timeline, physics and particles. Exports a `<spline-viewer>` web embed plus iOS/Android, and integrates with Webflow. The runtime cost is heavy compared with 2D.
- moves: Interactive 3D hero scenes you can press and drag.
- principle: 3D for brand works best as a few states with events between them, not as a free camera.

### Unicorn Studio · Unicorn Studio · — (SDK repo 2025) · — [fetched]
- see: https://www.unicorn.studio/ · kind: page · embed: none
- title: Unicorn Studio — Craft Interactive Graphics that Ship
- also: https://www.unicorn.studio/docs/ · https://github.com/hiunicornstudio/unicornstudio.js
- model: A layer-based WebGL effects editor (shaders, gradients, distortion, mouse and scroll response) for designers. You publish a live embed through the JS SDK. The production runtime is about 50 KB gzipped and needs WebGL2.
- moves: Shader-driven hero graphics that ripple, glow and react to the cursor.
- principle: Shader effects become a design material when designers stack them as layers; the runtime cost should be a known, fixed number.

### Webflow Interactions (with GSAP) · Webflow · — · USA [fetched]
- see: https://webflow.com/interactions-animations · kind: page · embed: none
- title: Build web animations visually with Webflow Interactions
- also: https://gsap.com/blog/3-13/
- model: A visual trigger → timeline builder (scroll, hover, click, page load) inside the site builder. The page's own description: "Now powered by GSAP for smoother, more precise motion design." Locked to Webflow hosting.
- moves: The feature page itself runs GSAP-driven reveal animations and embeds a video and Lottie media of the interactions panel.
- principle: Every motion is a trigger plus a timeline; name both.

### Framer (sites) · Framer · — · Netherlands
- see: https://www.framer.com/community/gallery/ · kind: page · embed: none
- title: Framer Gallery: Explore the best websites built with Framer
- also: https://www.framer.com/design/ (the old /features/animations URL redirects here) · https://www.framer.com/developers/
- model: A no-code site builder whose effects (appear, scroll, hover, page transitions) sit on the Motion library's springs and layout engine. Locked to Framer hosting.
- moves: A list of standout Framer sites (name, creator, "Open" link). The motion plays on the live sites one click away, not on the gallery page itself.
- principle: Default to springs and appear-on-scroll presets, but keep the set small enough that the site still feels like one hand made it.

### Figma Smart Animate · Figma · 2019 · USA [fetched]
- see: https://help.figma.com/hc/en-us/articles/360039818874-Create-advanced-animations-with-smart-animate · kind: page · embed: none
- title: Smart animate layers between frames – Figma Learn - Help Center
- also: https://help.figma.com/hc/en-us/articles/360039818874
- model: Prototype-only interpolation between frames: layers with the same name morph. You choose easing and spring presets per transition. Nothing ships as code.
- moves: GIFs of smart animate on scale, position, opacity, rotation and fill: a bar chart shifting, tabs pushing under a fixed nav bar, layers reordering in slide transitions.
- principle: Match layers by name across states, and the transition writes itself.

### Figma Motion · Figma · 2026 (Config, June) · USA [fetched]
- see: https://www.figma.com/blog/introducing-figma-motion/ · kind: page · embed: none
- title: Introducing Figma Motion: Your canvas now has a timeline
- also: https://www.figma.com/blog/
- model: A timeline on the canvas. Keyframe position, scale, rotation and opacity, use presets (fade, move, scale) and auto-keyframing, pin comments to moments, or prompt the agent for a starting motion. Frames export as MP4, GIF, SVG or WebM; Dev Mode's Motion tab gives CSS, JSON, React or motion.dev code. Open beta: Starter users get limited exports, full seats get motion primitives and export, and the agent plus design-system integration need paid plans. Post by David Hornsby, 24 June 2026.
- moves: Stills and captioned demo assets of the canvas timeline. The fetch could not confirm playing video, so treat it as the announcement, not a live demo.
- principle: Motion is now authored where the layout is authored. Specify it in tokens (duration, easing) so the export stays honest.

## CSS native

### View Transitions API · W3C CSSWG / Chrome team (demos by Bramus) · 2023 same-document, 2024 cross-document · — [fetched]
- see: https://view-transitions.chrome.dev/ · kind: page · embed: none
- title: View Transitions
- also: https://developer.chrome.com/docs/web-platform/view-transitions · https://webkit.org/blog/16967/two-lines-of-cross-document-view-transitions-code/
- model: The browser snapshots the old and new state and animates between them with pseudo-elements you style in CSS. `view-transition-name` makes shared-element morphs. Cross-document mode (`@view-transition { navigation: auto; }`) does page transitions with no JS. Zero runtime.
- moves: Demos: Pagination, Stack Navigator, Profiles, Cards, Video Zoom, Sortable, "My Patagonia Trip".
- principle: Page and state transitions are a browser feature now. Name the shared elements and style the pseudo-elements.

### Scroll-driven animations (`animation-timeline`) · CSSWG / Bramus (demo site) · 2023 (Chrome 115) · — [fetched]
- see: https://scroll-driven-animations.style/ · kind: page · embed: none
- title: Scroll-driven Animations
- also: https://developer.chrome.com/blog/scroll-triggered-animations
- model: Plain CSS keyframes whose clock is scroll position (`scroll()`) or an element's visibility (`view()`). They run off the main thread with no JS. Scroll-*triggered* (fire-once) animations are the next step.
- moves: Reading progress bar, cover flow, stacking cards, all pure CSS.
- principle: If an animation's clock is the scroll, write it as CSS keyframes on a scroll timeline, not as a JS listener.

### `@starting-style` · CSSWG · 2023–2024 · —
- see: https://developer.mozilla.org/en-US/docs/Web/CSS/@starting-style · kind: page · embed: none
- title: @starting-style CSS at-rule - CSS | MDN
- also: https://developer.mozilla.org/en-US/docs/Web/CSS/@starting-style
- model: Declares the "from" style for an element's first render, so entry transitions (popovers, dialogs, new list items) work from `display: none` with plain `transition`. Exit transitions use `transition-behavior: allow-discrete`.
- moves: Live MDN examples of elements fading and sliding in on insertion.
- principle: Entrances belong in CSS; JS mount hooks are no longer needed for a fade-in.

### `linear()` easing · CSSWG (Jake Archibald's proposal) · 2023 · —
- see: https://developer.mozilla.org/en-US/docs/Web/CSS/easing-function/linear · kind: page · embed: none
- title: linear() CSS function - CSS | MDN
- also: https://linear-easing-generator.netlify.app/
- model: A piecewise-linear easing that takes many points, so it can approximate any curve, including springs and bounces, in plain CSS. The physics runs at authoring time, not at runtime.
- moves: MDN live examples comparing linear() curves against standard easings.
- principle: Springs expressed as a CSS linear() keyframe cost nothing at runtime.

### `interpolate-size` / `calc-size()` · CSSWG / Chrome · 2024 · —
- see: https://developer.chrome.com/docs/css-ui/animate-to-height-auto · kind: page · embed: none
- title: Animate to height: auto; (and other intrinsic sizing keywords) in CSS | Chrome for Developers
- also: https://developer.mozilla.org/en-US/docs/Web/CSS/interpolate-size
- model: `interpolate-size: allow-keywords` on `:root` lets `height: auto` (and min/max/fit-content) transition. Ends the max-height hack and the JS measurement step. Chromium first.
- moves: Embedded demos of accordions and disclosures opening smoothly to auto height.
- principle: One line on :root, and every disclosure animates to its natural size.

### Web Animations API (WAAPI) · W3C · 2014 onward · — [fetched]
- see: https://developer.mozilla.org/en-US/docs/Web/API/Element/animate · kind: page · embed: none
- title: Element: animate() method - Web APIs | MDN
- also: https://developer.mozilla.org/en-US/docs/Web/API/Web_Animations_API · https://motion.dev/docs/improvements-to-the-web-animations-api-dx
- model: `element.animate(keyframes, options)`. The same engine as CSS animations, but scriptable, with play/pause/reverse/finished promises and compositor acceleration. It is the layer that Motion One and Motion's hybrid engine build on.
- moves: Live MDN examples: "Rotating and scaling" (a result pane) and "Implicit to/from keyframes" (three buttons that start animations).
- principle: Before reaching for a library, ask if `element.animate()` plus a promise is enough.

### `prefers-reduced-motion` · W3C Media Queries 5 · 2017 (Safari) onward · —
- see: https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion · kind: page · embed: none
- title: prefers-reduced-motion CSS media feature - CSS | MDN
- also: https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion
- model: A media query that reflects the operating-system setting. The live example animates, then stops when the setting is on. Libraries read it too (Motion's `useReducedMotion`, GSAP's `matchMedia`).
- moves: An animated box that stops when reduced motion is set on the OS.
- principle: Reduced motion means replacing movement (with fades or instant states), not deleting feedback.

## WebGL and 3D

### Three.js · Ricardo Cabello (mrdoob) and contributors · 2010 · Spain
- see: https://threejs.org/examples/ · kind: page · embed: none
- title: three.js examples
- also: https://threejs.org/ · https://github.com/mrdoob/three.js
- model: Scene graph, cameras, materials and loaders on WebGL (and WebGPU). Huge ecosystem; animation is via its AnimationMixer or any tween library. MIT. A heavy bundle for a hero.
- moves: Hundreds of live examples: shaders, particles, glTF characters, post-processing.
- principle: Use 3D on the web only when the object is the message; everything else stays DOM.

### React Three Fiber + drei · Paul Henschel / Poimandres · 2019 · Germany [fetched]
- see: https://r3f.docs.pmnd.rs/getting-started/examples · kind: page · embed: none
- title: Examples - React Three Fiber
- also: https://r3f.docs.pmnd.rs/ · https://github.com/pmndrs/react-three-fiber
- model: A React renderer for Three.js: the scene becomes JSX components and per-frame motion happens in `useFrame`. drei adds ready helpers (controls, text, environments). Pairs with react-spring or Motion for 3D springs. MIT.
- moves: A grid of hosted demos and CodeSandboxes: caustics, monitors, Lusion connectors, a racing game, pinball in 70 lines, Arkanoid.
- principle: Treat a 3D scene as components with state, and animate it like UI.

### OGL · Nathan Gordon (oframe) · 2018 · —
- see: https://oframe.github.io/ogl/examples/ · kind: page · embed: none
- title: OGL WebGL Library
- also: https://github.com/oframe/ogl
- model: Minimal WebGL with a Three-like API that stays close to raw GL. Small, shader-first, a favourite on agency sites. No license detected in the GitHub metadata.
- moves: An examples index of particles, flowmaps, MSDF text, post effects and mouse-reactive meshes.
- principle: For one shader effect, use a minimal GL layer, not a whole engine.

### curtains.js · Martin Laxenaire · 2018 · France (Lyon)
- see: https://www.curtainsjs.com/ · kind: page · embed: none
- title: curtains.js | Home
- also: https://github.com/martinlaxenaire/curtainsjs
- model: Turns DOM images and videos into WebGL planes that keep CSS layout, so shaders distort real page content. MIT. Last pushed April 2025; the author's newer WebGPU successor is gpu-curtains.
- moves: Images on the page ripple and distort with scroll and hover.
- principle: Let CSS place things and let the shader only bend what CSS already placed.

### p5.js · Lauren Lee McCarthy / Processing Foundation · 2014 (repo 2013) · USA
- see: https://p5js.org/examples/ · kind: page · embed: none
- title: Examples
- also: https://github.com/processing/p5.js
- model: Processing's sketch model (setup and a draw loop) for the browser canvas. Immediate-mode drawing, great for generative identity. LGPL-2.1.
- moves: Live sketches: noise fields, particles, typography and interaction.
- principle: A generative identity is a draw loop plus a few parameters; publish the parameters.

### PixiJS · Goodboy Digital, now the PixiJS team · 2013 · UK
- see: https://pixijs.com/8.x/examples · kind: page · embed: none
- title: index | PixiJS
- also: https://pixijs.com/ · https://github.com/pixijs/pixijs
- model: A fast 2D WebGL/WebGPU renderer (sprites, filters, text) with a scene graph. Pick it for many moving 2D things at 60 fps. MIT.
- moves: Example gallery: sprite swarms, filters, masks, particle containers.
- principle: When the DOM can't hold the number of moving things, move them to a 2D GPU canvas.

## Primitives and component sets

### Vaul · Emil Kowalski · 2023 · Poland [fetched]
- see: https://vaul.emilkowal.ski/ · kind: page · embed: none
- title: Vaul
- also: https://github.com/emilkowalski/vaul · https://emilkowal.ski/ui/building-a-drawer-component
- model: A React drawer with native-feeling drag, snap points and a scaled background. The README now says "This repo is unmaintained." MIT.
- moves: A bottom sheet you drag, fling and snap. The page behind it scales back.
- principle: A gesture should follow the finger 1:1 and finish with the finger's velocity.

### Sonner · Emil Kowalski · 2023 · Poland
- see: https://sonner.emilkowal.ski/ · kind: page · embed: none
- title: Sonner
- also: https://github.com/emilkowalski/sonner
- model: An opinionated React toast. Toasts stack, expand on hover and swipe to dismiss. It became the default toast in shadcn/ui. MIT.
- moves: Toasts stacking, fanning out on hover and swiping away.
- principle: Notifications stack into one object and only expand when the user asks.

### Radix Primitives · Radix (WorkOS) · — · —
- see: https://www.radix-ui.com/primitives/docs/components/accordion · kind: page · embed: none
- title: Accordion – Radix Primitives
- also: https://www.radix-ui.com/primitives
- model: Unstyled, accessible behaviour primitives (dialog, popover, accordion). They expose `data-state` attributes and keep exiting elements mounted so CSS or Motion can animate them. MIT.
- moves: The accordion demo at the top of the page, documented with a collapse and expand animation driven by the `--radix-accordion-content-height` CSS variable.
- principle: Behaviour publishes state (open/closed) and style animates it; never mix the two.

### shadcn/ui · shadcn (now at Vercel) · 2023 · —
- see: https://ui.shadcn.com/docs/components/sheet · kind: page · embed: none
- title: Sheet - shadcn/ui
- also: https://ui.shadcn.com/ · https://github.com/Wombosvideo/tw-animate-css
- model: Copy-paste components (Radix plus Tailwind) that you own. Motion comes from tw-animate-css class utilities and data-state selectors, which keeps it small and editable.
- moves: The Sheet preview slides a panel in from the edge over a fading overlay, with the motion coming from tw-animate-css classes.
- principle: Own the component code, so the motion tokens are yours to tune.

### Motion-Primitives · ibelick (Julien Thibeaut) · 2024 · France (Paris)
- see: https://motion-primitives.com/ · kind: page · embed: none
- title: Motion-Primitives - UI kit to make beautiful, animated interfaces, faster.
- also: https://github.com/ibelick/motion-primitives
- model: Copy-paste React + Tailwind components built on Motion: text effects, morphing dialogs, magnetic elements, infinite sliders. MIT.
- moves: Morphing dialogs, text shimmer and scramble, animated groups and tilts.
- principle: A small set of named motion primitives, reused, reads as a voice; fifty one-offs read as noise.

### Magic UI · Dillion Verma · 2023 · —
- see: https://magicui.design/ · kind: page · embed: none
- title: Magic UI
- also: https://github.com/magicuidesign/magicui
- model: Copy-paste animated landing-page components (marquees, beams, number tickers, globes) for React/Tailwind/Motion. MIT.
- moves: Marquees, animated beams, shimmering buttons, an interactive globe.
- principle: Landing-page effects are commodities; a studio's mark is in which few it refuses.

### Aceternity UI · Manu Arora · — · —
- see: https://ui.aceternity.com/ · kind: page · embed: none
- title: Aceternity UI — React & Tailwind CSS Component Library
- also: https://ui.aceternity.com/
- model: Showy copy-paste effects (3D cards, spotlights, parallax scroll, background beams) built with Tailwind and Motion.
- moves: Spotlight hovers, 3D tilting cards, beam backgrounds, parallax hero scrolls.
- principle: Spectacle components are best as a single hero moment, then the page goes quiet.

### Animata · Codse · 2024 · —
- see: https://animata.design/ · kind: page · embed: none
- title: Free Animated React Components | Animata
- also: https://github.com/codse/animata
- model: Hundreds of copy-paste React + Tailwind animations and interactions. MIT.
- moves: Animated text, cards, backgrounds and widgets in a browsable catalogue.
- principle: Treat a catalogue as a study source, then rewrite the one you keep in your own grammar.

### tailwindcss-animate → tw-animate-css · Jamie Kyle; Luca (Wombosvideo) · 2022 → 2025 · — / Switzerland (Zurich)
- see: https://ui.shadcn.com/docs/components/dialog · kind: page · embed: none
- title: Dialog - shadcn/ui
- also: https://github.com/Wombosvideo/tw-animate-css · https://github.com/jamiebuilds/tailwindcss-animate
- model: Utility classes (`animate-in`, `fade-in`, `slide-in-from-top`, `duration-*`) that compose enter and exit keyframes in pure CSS. The v4 replacement is CSS-first. MIT. These classes are what animate shadcn/ui's components.
- moves: The shadcn Dialog preview zooms and fades in over a fading overlay, using `animate-in fade-in zoom-in-95` from these utilities.
- principle: Enter and exit as composable utilities: fade + slide + zoom, each with its own token.

### Rombo for Tailwind · Rombo Limited · 2024 · UK [fetched]
- see: https://rombo.co/tailwind/ · kind: page · embed: none
- title: Rombo | Animation library for Tailwind CSS Library
- also: https://rombo.co/tailwind/
- model: A Tailwind plugin of motion utilities, with presets (bounce, typewriter, confetti) and arbitrary values like `motion-rotate-in-[0.5turn]`. Open source, MIT.
- moves: Interactive playground where class names animate live samples.
- principle: Expose motion as utilities with arbitrary values, so tokens and one-offs share one syntax.

## Easing and spring tools

### easings.net · Andrey Sitnik (Evil Martians) · 2012 · —
- see: https://easings.net/ · kind: page · embed: none
- title: Easing Functions Cheat Sheet
- also: https://github.com/ai/easings.net
- model: A reference of Penner-style easings, each with a hover preview and its CSS cubic-bezier or a JS function. GPL-3.0 (site source).
- moves: Each curve card animates a dot along its easing when hovered.
- principle: Name easings by feel (out-quart, in-out-back) and keep a short list.

### cubic-bezier.com · Lea Verou · — · —
- see: https://cubic-bezier.com/ · kind: page · embed: none
- title: cubic-bezier.com
- also: https://cubic-bezier.com/
- model: Drag the two Bezier handles and compare your curve against `ease`, `linear` and the rest in a side-by-side race.
- moves: Two squares race across the screen with the two easings.
- principle: Judge an easing by racing it against a known one, not by the shape of its graph.

### Linear easing generator · Jake Archibald · 2023 · UK
- see: https://linear-easing-generator.netlify.app/ · kind: page · embed: none
- title: Linear easing generator
- also: https://github.com/jakearchibald/linear-easing-generator
- model: Paste a JS easing function (a spring, a bounce) or an SVG path and get a simplified `linear()` string, with a precision slider. Apache-2.0.
- moves: A live preview animates the generated easing next to its plotted curve.
- principle: Bake physics into CSS at build time; trade a few points of precision for zero runtime.

### CSS Spring Easing Generator · Kevin Grajeda · — · — [fetched]
- see: https://www.kvin.me/css-springs · kind: page · embed: none
- title: CSS Spring Easing Generator
- also: https://www.kvin.me/css-springs
- model: Springs for CSS `linear()` set by perceptual duration and bounce (Apple's parameterisation) instead of mass/stiffness/damping, with presets.
- moves: Previews bounce and settle as you drag the duration and bounce sliders.
- principle: Specify springs by duration and bounce, two numbers a designer can feel.

### Josh W. Comeau's spring physics playgrounds · Josh W. Comeau · 2020 (updated 2025) · Canada [fetched]
- see: https://www.joshwcomeau.com/animation/a-friendly-introduction-to-spring-physics/ · kind: page · embed: none
- title: A Friendly Introduction to Spring Physics Animation in JavaScript • Josh W. Comeau
- also: https://www.joshwcomeau.com/
- model: An interactive essay with embedded spring widgets (tension, friction, mass) that explains why springs feel natural and how they handle interruption.
- moves: Live springs you can tune and fling inside the article.
- principle: Teach your own motion system by letting people play with its parameters.

### Apple "Animate with springs" (SwiftUI Spring) · Apple · 2023 (WWDC23) · USA
- see: https://developer.apple.com/videos/play/wwdc2023/10158/ · kind: page · embed: none
- title: Animate with springs - WWDC23 - Videos - Apple Developer
- also: https://developer.apple.com/documentation/swiftui/spring
- model: Apple's reference that every animation should be a spring, specified by `duration` and `bounce` instead of physical constants, with velocity kept across interruptions. This is the parameterisation that web spring generators copy.
- moves: The session video shows interface elements springing, with bounce and duration tuned on screen.
- principle: Two knobs, duration and bounce, are the whole spring vocabulary a brand needs.

## Retired

### Velocity.js · Julian Shapiro · 2014 · USA
- see: http://velocityjs.org/ · kind: page · embed: none
- title: Velocity.js
- also: https://github.com/julianshapiro/velocity
- model: A jQuery-`$.animate()` replacement that showed JS animation could beat jQuery. MIT; last pushed October 2020. Effectively dead, replaced by WAAPI, GSAP and Motion.
- moves: The old site still plays its demo animations.
- principle: Speed was once the selling point; now the browser's own engine is the baseline.

### Popmotion → Motion · Matt Perry · 2014 · Netherlands (Amsterdam)
- see: https://github.com/Popmotion/popmotion · kind: page · embed: none
- title: GitHub - Popmotion/popmotion: Simple animation libraries for delightful user interfaces
- also: https://motion.dev/
- model: A functional animation toolkit (tweens, springs, inertia as composable functions) that became the engine under Framer Motion and now Motion. Repo last pushed March 2024; popmotion.io returns 403. No live demo; the motion lives on in Motion's examples.
- moves: None on the repo; see Motion's examples page.
- principle: Good primitives outlive their brand name.

### Motion One → Motion · Matt Perry · 2021 → merged Nov 2024 · Netherlands (Amsterdam) [fetched]
- see: https://motion.dev/blog/should-i-use-framer-motion-or-motion-one · kind: page · embed: none
- title: Should I use Framer Motion or Motion One? | Motion Magazine
- also: https://motion.dev/docs/improvements-to-the-web-animations-api-dx
- model: A tiny WAAPI-based library, folded into the unified "Motion" package with Framer Motion. Its WAAPI-first idea now drives Motion's hybrid engine. (The old URL `/magazine/motion-one-is-now-motion` returns 404.)
- moves: The article carries an update note dated 12 Nov 2024 saying the two "have combined to form Motion". It shows code snippets (motion.div with whileHover, Motion One springs), not live demos.
- principle: Build on the browser's engine first and add JS only for what it can't do.

### TweenMax / TweenLite → GSAP 3 · GreenSock · 2008 → 2019 · USA
- see: https://gsap.com/showcase/ · kind: page · embed: none
- title: GSAP Showcase
- also: https://github.com/greensock/GSAP
- model: The Flash-era (ActionScript) tween classes, merged into the single `gsap` object in v3 (2019).
- moves: See GSAP above.
- principle: Collapse the API to one verb (`to`) and one container (timeline).

### SplitType · Luke Peavey · 2014 (repo) · USA (New York)
- see: https://github.com/lukePeavey/SplitType · kind: page · embed: none
- title: GitHub - lukePeavey/SplitType
- also: https://github.com/lukePeavey/SplitType
- model: Splits text into lines, words and characters for animation. The demo site splittype.com now redirects to a password page, and the repo was last pushed December 2023. GSAP SplitText, free since 2025, has taken its place.
- moves: No demo exists any more. Kept only as a pointer to why GSAP SplitText took over.
- principle: Text-splitting moved into the main engine once it became free.

## Search terms that worked
- Direct fetches of each library's own demo/docs page beat searching. Nearly every library keeps a live examples page (`/examples`, `/showcase`, `/docs`).
- GitHub REST API `api.github.com/repos/<owner>/<repo>` for creation dates, licenses, archive and last-push state, and `api.github.com/users/<login>` for maintainers' names and cities: fast and factual.
- "Figma 2025 motion animation timeline feature announcement" found Figma Motion (actually Config 2026, June).
- "アニメーションライブラリ 比較 2025 GSAP Motion anime.js" (Japanese) confirmed the common split: GSAP for timelines and scroll, Motion for React, anime.js for light vanilla, with anime.js v4 adding springs.
- "前端动画库 对比 2025 GSAP Motion Lottie Rive" (Chinese) surfaced that dotLottie added state machines in 2025, blurring Lottie vs Rive.

## Dead ends
- popmotion.io: 403 to automated fetches.
- splittype.com: redirects to a password page.
- motion.dev/magazine/motion-one-is-now-motion: 404.
- www.createwithflow.com timed out; the bare domain createwithflow.com works.
- kinetic.motion.dev: no response (guessed URL, not used).
- No official Rive YouTube video id could be confirmed through search. The Japanese and Chinese results were mostly SEO comparison farms (wmtips, learnwithhasan, jisaku): useful only as a sanity check, not as sources.
- Unicorn Studio's maker and Flow's current maintenance could not be confirmed from their own pages.
- Framer's "Spring Editor" (the old framer.com spring curve tool) has no live URL any more: framer.com/motion and /features/animations now redirect to motion.dev and framer.com/design. Kevin Grajeda's CSS Spring Easing Generator and Apple's WWDC23 session stand in for it.
- barba.js.org/showcase/ was empty (submit form only) when fetched.
- lottie.airbnb.tech is JS-rendered, so its media was invisible to fetch; the lottie-web README GIFs were used instead.

## Patterns
- **Native CSS is eating the middle.** View Transitions (including cross-document), scroll-driven animations, `@starting-style`, `interpolate-size` and `linear()` now do in zero bytes what Barba, ScrollMagic-style listeners, mount hooks and height hacks used JS for. Libraries retreat to choreography, gestures and physics.
- **Springs vs timelines is a question of intent.** Springs (Motion, React Spring, Apple) win for interactive, interruptible UI because they keep velocity. Timelines (GSAP, Theatre.js, Lottie) win for authored, ordered storytelling. A small system needs both: spring tokens for UI, one timeline per narrative moment.
- **Springs are being parameterised for humans.** Apple's duration + bounce replaced mass/stiffness/damping, and the web generators (kvin.me, Jake Archibald's tool) now compile those two numbers into CSS `linear()`. Physics at authoring time, none at runtime.
- **Designer files vs code is converging on interactive files.** Lottie (playback JSON) moved to dotLottie (themes, state machines); Rive ships state machines plus data binding; Figma Motion (2026) puts a timeline on the canvas and exports CSS/React. The lock-in question moves from "which format" to "whose editor".
- **Consolidation.** Popmotion and Motion One folded into Motion, Webflow bought GSAP and made it free (2025), Locomotive Scroll v5 now runs on Lenis. Fewer, bigger engines; small libraries survive as thin, opinionated layers (AutoAnimate, NumberFlow, Kinesis).
- **The copy-paste component era.** shadcn/ui, Motion-Primitives, Magic UI, Aceternity and Animata ship motion as source you own, not as a dependency. Great for study, dangerous for identity: a studio's voice is in the few effects it keeps and rewrites.
- **Reduced motion has to be designed, not bolted on.** The media query is universal and the libraries expose hooks (`useReducedMotion`, `gsap.matchMedia`), but most showcases ignore it. The rule worth keeping: under reduced motion, swap movement for opacity or instant state and keep the feedback.
- **WebGL went to the designer.** Unicorn Studio, Spline and curtains.js let designers stack shaders and 3D states without engine code, at a known runtime cost (for example about 50 KB gzipped for Unicorn's runtime). The discipline left is budget: one GPU moment per page.
