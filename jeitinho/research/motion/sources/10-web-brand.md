# Brand motion on the web · sites and studios where motion is the brand (2015–2026)

Appendix for the jeitinho MOTION chapter. Every "see" link below was fetched on 2026-10-23 (HTTP 200 plus page title; final URL after redirects is the one given). The "made with" lines come from sniffing each page's HTML and first-party JS bundles for library signatures (three.js `WebGLRenderer`, `gsap`/`ScrollTrigger`, `lenis`, `@rive-app`/`.riv`, `lottie`, `_next/static`, Nuxt, `.glb` model files). If nothing was detected, the line says "unknown" or names only the framework. Awwwards years and credits come from awwwards.com/websites/sites_of_the_year/ (fetched the same day).

A note on "SOTY badge": Awwwards' Sites of the Year page shows the same "Site Of The Year" badge on two to five sites each year, so it marks the year's badged sites, not one overall winner.

No YouTube or Vimeo ids were needed: every entry kept below is a live page. Pages whose HTML is only a canvas are marked "(canvas-only HTML)".

## Products whose motion is the brand

### Linear · Linear (in-house) · 2019–2026 · US/Europe (remote)
- see: https://linear.app · kind: page · embed: none
- title: Linear – The system for product development
- also: https://linear.app/method
- kind of motion: product-demo-as-motion, micro-interactions, scroll-driven
- moves: (from the brand's known idiom; only Next.js is visible in the markup) The product UI is the hero. Issue lists, a command menu and the triage views animate into place as you scroll, with soft blur-in reveals and fine grid lines. The palette and type stay almost still (dark, one accent).
- made with: Next.js (`_next/static`); animation library unknown
- principle: let the product's own interface be the animation, and keep everything else monochrome and quiet so the UI motion reads as the brand.

### Vercel · Vercel design (Rauno Freiberg, Paco Coursey, Emil Kowalski among the designers who worked there) · 2020–2026 · US
- see: https://vercel.com · kind: page · embed: none
- title: Agentic Infrastructure - Vercel
- also: https://vercel.com/ship (the yearly Ship conference site) · https://rauno.me/craft (entries "Vercel Homepage", "Vercel Footer")
- kind of motion: WebGL hero, micro-interactions, generative
- moves: the triangle/prism mark and the hero light-and-grid field animate. The Geist grid, black and white, and the type stay rigid, and small state changes (deploy, copy, hover) carry the rest.
- made with: Next.js; small canvas pieces
- principle: one geometric mark that can glow or refract, on a strict grid, is enough of a motion identity.

### Stripe · Stripe (in-house) · 2020 gradient, 2020 globe, Sessions sites yearly · US/IE
- see: https://stripe.com · kind: page · embed: none
- title: Stripe | Financial Infrastructure to Grow Your Revenue
- also: https://stripe.com/blog/globe ("To design and develop an interactive globe") · https://stripe.com/blog/connect-front-end-experience · Sessions: https://stripe.com/sessions/2024 and https://stripesessions.com (Sessions 2027)
- kind of motion: generative, WebGL hero, micro-interactions
- moves: the slanted mesh gradient drifts slowly behind the hero. Its colour fields flow but never form a picture, and the type sits still above it. The globe page renders live payment arcs over a dotted Earth.
- made with: custom WebGL (gradient on a canvas; the globe is documented in Stripe's own blog post); Next.js
- principle: a slow ambient field behind still type can be a brand signature on its own, with no logo animation needed.

### AirPods Pro (scroll-driven product page) · Apple · 2019 original, now the AirPods Pro 3 page · US
- see: https://www.apple.com/airpods-pro/ · kind: page · embed: none
- title: AirPods Pro 3 - Apple
- also: https://www.apple.com/macbook-pro/ (same grammar)
- kind of motion: scroll-driven, product-demo-as-motion
- moves: the scroll bar scrubs the film. Pre-rendered frames of the product turn, open and explode on a canvas pinned to the viewport, with short headlines fading in between. The layout itself barely changes.
- made with: canvas image sequences scrubbed by scroll (canvas detected); Apple's own JS
- principle: give the reader's thumb the playhead. Scroll position is time, so the film never runs ahead of the person.

### Arc → Dia · The Browser Company · 2022–2025 · US
- see: https://arc.net (now "A farewell to Arc") · kind: page · embed: none
- title: A farewell to Arc
- also: https://www.diabrowser.com (title "Dia | The browser for better days at work.")
- kind of motion: product-demo-as-motion, kinetic type, micro-interactions
- moves: the current arc.net is a farewell letter, and the original motion site is no longer viewable. Arc's site was colour, springy UI clips and hand-made type. Dia's page plays short product clips and Lottie accents between calm paragraphs.
- made with: Next.js; Lottie on Dia
- principle: a farewell page is also brand motion. How a product leaves can be designed.

### Raycast · Raycast (in-house) · 2020–2026 · UK/DE
- see: https://www.raycast.com · kind: page · embed: none
- title: Raycast - Your shortcut to everything
- also: https://www.raycast.com/store
- kind of motion: product-demo-as-motion, WebGL hero, micro-interactions
- moves: glowing keycaps and the command bar light up in a dark, glassy hero. Extension icons and keyboard shortcuts animate as the demo, and the page chrome stays black and still.
- made with: Next.js; webm clips; canvas
- principle: when the product is a keyboard tool, animate the keys themselves.

### Family (wallet) · Family (Benji Taylor) · 2021–2025 · US
- see: https://family.co · kind: page · embed: none
- title: Family
- kind of motion: micro-interactions, product-demo-as-motion
- moves: wallet screens morph with spring physics. Sheets expand, tokens fly and numbers roll, all inside phone frames, on a near-white page that does not move. The page now also carries a video announcing Family's acquisition by Avara.
- made with: Next.js; heavy Lottie (about 48 hits); mp4 previews
- principle: a small set of very physical transitions (expand, morph, roll) used everywhere can become the identity.

### Clerk · Clerk (in-house) · 2021–2026 · US
- see: https://clerk.com · kind: page · embed: none
- title: Clerk | Authentication and User Management
- kind of motion: product-demo-as-motion, micro-interactions
- moves: the sign-in components assemble and animate on canvases (canvas detected about 61 times): cursors, toggles and avatars move inside the component frames. The surrounding page is a quiet light grid.
- made with: Next.js; many canvas elements
- principle: show the component working, not a picture of it.

### Resend · Resend (Zeno Rocha, Bu Kinoshita) · 2023–2026 · US/BR (Brazilian founders)
- see: https://resend.com · kind: page · embed: none
- title: Resend · Email for developers
- kind of motion: WebGL hero, product-demo-as-motion
- moves: the glossy 3D cube and the "3D broadcast / control / react" objects look real-time, but they are mp4 renders (`/static/cube.mp4`, `/static/landing-page/3d-*.mp4`). Everything else is black, still and typographic.
- made with: Next.js + pre-rendered 3D video loops
- principle: a rendered loop can do the job of WebGL at a fraction of the cost. Fake the real-time when the viewer cannot tell.

### Cosmos · Cosmos · 2023–2026 · US
- see: https://www.cosmos.so · kind: page · embed: none
- title: Cosmos
- kind of motion: micro-interactions, product-demo-as-motion
- moves: the search line cycles its phrase ("Find your next … lamp with character"), image tiles float and drift, and logo rows marquee. The layout stays sparse and grey.
- made with: Next.js; curtains.js (WebGL image planes) detected
- principle: let the content images move and keep the chrome still. A moodboard product should feel like a moving wall of pictures.

### Nothing · Nothing (in-house) · 2021–2026 · UK
- see: https://nothing.tech · kind: page · embed: none
- title: Nothing | UK
- kind of motion: kinetic type, micro-interactions
- moves: (known for; the storefront HTML is plain Shopify) The dot-matrix Ndot type and the Glyph-light patterns animate in banners and product modules. The commerce grid is plain.
- made with: Shopify storefront
- principle: one pixel grammar (the dot) runs from hardware LEDs to type to web, so even a store page carries the brand.

### Teenage Engineering · teenage engineering (in-house) · 2015–2026 · SE
- see: https://teenage.engineering/products/ep-133 · kind: page · embed: none
- title: EP–133 K.O. II - teenage engineering
- also: https://teenage.engineering
- kind of motion: micro-interactions (barely; the quiet counter-example)
- moves: very little. A static product grid, plain type and photographs, with an occasional short clip. The objects carry the energy and the site keeps out of their way.
- made with: hand-built, near-static HTML; one small canvas
- principle: if the product is loud, the page can be silent. Stillness is also a motion decision.

### Rive (its own site) · Rive · 2021–2026 · US
- see: https://rive.app · kind: page · embed: none
- title: Rive: interactive animation engine for games, apps, and UI
- kind of motion: micro-interactions, product-demo-as-motion, cursor-reactive
- moves: every card and hero is a live `.riv` state machine (editor.riv, community.riv, merch.riv, releases.riv) that reacts to hover. Static text sits between them.
- made with: Framer site + Rive runtime (`.riv` files detected)
- principle: if the tool makes interactive animation, every illustration on the site should be one, made in the tool.

### Figma Config site · Figma (in-house) · 2022–2026 · US
- see: https://config.figma.com · kind: page · embed: none
- title: Figma Config 2027 | May 25–27 in San Francisco
- kind of motion: kinetic type, micro-interactions, generative
- moves: the event identity is built from Rive state machines (`.riv` files detected) and GSAP. Shapes and letters bounce and rearrange, and the schedule and speakers are laid out normally.
- made with: Next.js + Rive + GSAP
- principle: a yearly event can reinvent its motion every edition while the grid and text stay a plain website.

### Airbnb Winter Release 2023 · Airbnb (in-house) · 2023 · US
- see: https://news.airbnb.com/airbnb-2023-winter-release · kind: page · embed: none
- title: Airbnb 2023 Winter Release: Introducing Guest Favorites, a collection of the 2 million most-loved homes on Airbnb
- also: https://www.airbnb.com/release (now redirects to the 2026 Summer Release)
- kind of motion: product-demo-as-motion
- moves: (archive only; the full-screen 2023 release microsite is gone) The release pages are narrated through animated UI clips and 3D-style icons inside an article layout. The original full-screen release microsite is gone, so this archive page is what remains.
- made with: unknown (news CMS; release hub on Next.js)
- principle: a seasonal "release" as a ritual. The brand's motion arrives as an event twice a year, not as a constant.

## Studios and their showpieces

### Lusion v3 · Lusion · 2023 (Awwwards SOTY badge 2023) · UK (Bristol)
- see: https://lusion.co · kind: page · embed: none
- title: Lusion - Award Winning 3D and Interactive Web Studio
- also: https://www.awwwards.com/sites/lusion-v3
- kind of motion: WebGL hero, cursor-reactive, page transitions
- moves: real-time 3D objects and physics fill the viewport and react to the cursor, and the work reel plays inside the scene. Text and nav stay small and flat over the canvas.
- made with: three.js (`WebGLRenderer` detected), custom shaders
- principle: the studio site is the demo reel. A single real-time scene says more than a list of credits.

### Active Theory · Active Theory · 2012–2026 (Active Theory v4 = Awwwards SOTY badge 2018; Prometheus Fuels = Awwwards SOTY badge 2021) · US (LA)
- see: https://activetheory.net · kind: page · embed: none
- title: Active Theory · Creative Digital Experiences
- also: https://prometheusfuels.ai (Prometheus Fuels, title "Prometheus Fuels — Carbon-Neutral Liquid Fuels")
- kind of motion: WebGL hero, page transitions, cursor-reactive
- moves: (Prometheus Fuels now redirects to prometheusfuels.ai and may not be the awarded version) On activetheory.net, the whole site is one continuous 3D environment, and navigating between projects flies the camera instead of loading pages (canvas-only HTML; no libraries visible in the markup).
- made with: in-house WebGL framework (not visible in the shipped HTML)
- principle: when every page lives in one world, a page transition becomes camera movement.

### KPR · Resn · 2022 (Awwwards SOTY badge 2022) · NZ (Wellington)
- see: https://kprverse.com · kind: page · embed: none
- title: KPR | Story
- also: https://resn.co.nz · Pioneer "Corn Revolutionized" (Awwwards SOTY badge 2020, Resn)
- kind of motion: scroll-driven, page transitions
- moves: an illustrated world and its lore unfold scene by scene as you scroll, with parallax layers, neon logo loops and gameplay clips. Text panels are pinned while the art moves.
- made with: Nuxt + GSAP ScrollTrigger (about 137 hits); three.module traces
- principle: scroll as chapter-turning. Each screen is one illustrated panel and motion carries you to the next.

### Pangram Pangram Foundry · Locomotive · 2021 (Awwwards SOTY badge 2021) · CA (Montreal)
- see: https://pangrampangram.com · kind: page · embed: none
- title: Pangram Pangram — Free to try, High-Quality Fonts for Designers – Pangram Pangram Foundry
- also: https://locomotive.ca/en (the studio's own site: three.js + GSAP + Lenis + barba detected)
- kind of motion: kinetic type, scroll-driven, page transitions
- moves: (the current Shopify store may differ from the 2021 awarded build; Awwwards tags: locomotive-scroll, parallax, typography) Typefaces are the moving image. Specimens scale, slide and change weight with scroll, and pages swap with smooth transitions.
- made with: Pangram site: unknown (Shopify-style storefront). Locomotive.ca: three.js, GSAP/ScrollTrigger, Lenis, barba.js. Locomotive also created the open-source locomotive-scroll.
- principle: for a type brand, the letters are the animation. No illustration needed.

### Immersive Garden · Immersive Garden · 2016–2026 (Orano = Awwwards SOTY badge 2018) · FR (Paris)
- see: https://immersive-g.com · kind: page · embed: none
- title: Immersive Garden
- also: https://immersive-g.com/projects
- kind of motion: WebGL hero, scroll-driven, page transitions
- moves: compressed 3D scenes (`scene_1/2/3_compressed.glb`) are scroll-scrubbed into each other on the about pages, and project images warp on hover. Type is set large and still.
- made with: Nuxt, three.js, GSAP/ScrollTrigger, Lenis
- principle: one 3D scene per idea, joined by scroll. The cut between scenes is the rhythm.

### Kode Sports Club · Merci-Michel · 2020 (Awwwards SOTY badge 2020) · FR (Paris)
- see: https://www.kodeclubs.com · kind: page · embed: none
- title: Kode Sports Club
- also: https://www.merci-michel.com (title "Merci-Michel — Gamification & Advergame Studio")
- kind of motion: WebGL hero, cursor-reactive
- moves: a 3D character and park (`Character.glb`, `Park.glb`) are explorable in the browser, so the gym brand becomes a toy world (canvas-heavy: about 310 canvas hits).
- made with: custom WebGL on canvas (glb models)
- principle: make the brand something to play with, not something to watch.

### Dogstudio · Dogstudio (dept.) · 2015–2026 · BE (Namur) / US (Chicago)
- see: https://dogstudio.co · kind: page · embed: none
- title: Dogstudio. Multidisciplinary Creative Studio.
- kind of motion: WebGL hero, cursor-reactive, page transitions
- moves: (not observed; only WordPress is visible in the base HTML) The studio's site is known for a WebGL hero that follows the cursor, with project transitions between full-bleed images. Current markup only shows WordPress; the WebGL is loaded later.
- made with: WordPress + custom WebGL (not visible in the base HTML)
- principle: one reactive hero object that looks back at you gives a studio a face.

### Obys Agency · Obys · 2015–2026 · UA (Kharkiv)
- see: https://obys.agency · kind: page · embed: none
- title: Obys Agency
- kind of motion: kinetic type, page transitions, cursor-reactive
- moves: (known for, not observed in detail) Huge serif and grotesk type splits, slides and masks between sections, and images reveal through type and clip shapes. Colours are few and fixed.
- made with: unknown (bundled; canvas present)
- principle: editorial type plus masking transitions is a full motion identity, with no 3D at all.

### Lenis + darkroom.engineering · darkroom.engineering (formerly Studio Freight) · 2022–2026 · US/distributed
- see: https://darkroom.engineering · kind: page · embed: none
- title: where things get developed - darkroom.engineering
- also: https://lenis.dev (Lenis smooth-scroll library; its showcase includes the Lando Norris site)
- kind of motion: scroll-driven, micro-interactions
- moves: smooth, inertial scrolling with case videos looping in grid tiles. The scroll feel itself is the signature. Lenis became the near-standard smooth-scroll layer of the award web.
- made with: Next.js, Lenis, GSAP
- principle: the way a page scrolls (weight, easing, inertia) is brand motion, even when nothing else animates.

### basement.studio · basement.studio · 2019–2026 · AR (Buenos Aires)
- see: https://basement.studio · kind: page · embed: none
- title: basement.studio | We make cool shit that performs.
- kind of motion: WebGL hero, cursor-reactive
- moves: a 3D office world with a character, a basketball and net, and a Christmas tree (`character-model.glb`, `basketball.glb`) sits in a retro-tech UI frame. CRT/filter effects run on the canvas while the info stays in plain panels.
- made with: Next.js, React, three.js (glb models), GSAP
- principle: put the studio's own room on the web. A playable place reads as culture, not just service.

### Star Atlas · Hello Monday · 2021 (Awwwards SOTY badge 2021) · DK/US
- see: https://staratlas.com · kind: page · embed: none
- title: Star Atlas | AAA Space Exploration MMO - Explore, Conquer, Earn
- also: https://www.hellomonday.com (studio site: PixiJS + GSAP detected)
- kind of motion: scroll-driven, WebGL hero
- moves: (the current site may be a redesign of the 2021 awarded version; Awwwards tags: 3d, three-js, gsap, storytelling) Cinematic game footage and ship renders drive full-screen scroll sections, and UI overlays animate in like a HUD.
- made with: Star Atlas: unknown. Hello Monday site: PixiJS, GSAP.
- principle: borrow the product's own screen language (here a game HUD) for the website chrome.

### Nomadic Tribe · makemepulse · 2019 (Awwwards SOTY badge 2019) · FR (Paris/Lyon)
- see: https://2019.makemepulse.com · kind: page · embed: none
- title: (empty title; canvas-only HTML)
- also: https://www.makemepulse.com (title "makemepulse — Global Creative Studio"; Nuxt + Lenis + GSAP + Lottie + three.js detected)
- kind of motion: WebGL hero, cursor-reactive
- moves: an illustrated 3D journey (the studio's greeting card) in which the camera travels while the viewer guides it. Nothing on the page is DOM except the canvas.
- made with: custom WebGL
- principle: a once-a-year greeting piece lets a studio test its motion voice without client limits.

### Unseen Studio · Unseen Studio · 2017–2026 · UK (Bristol)
- see: https://unseen.co · kind: page · embed: none
- title: Unseen Studio® – Brand, Digital & Motion
- also: https://www.awwwards.com/sites/unseen-studio (tags: sound-audio, transitions, storytelling)
- kind of motion: WebGL hero, page transitions, sound-reactive
- moves: a three.js scene with highway.js page transitions and GSAP scroll triggers. Project loops (The Island, Bloom Room) play inside the 3D space, with optional sound.
- made with: three.js, GSAP/ScrollTrigger, highway.js
- principle: brand, digital and motion as one practice. The studio's site behaves like its film work.

### Dala · Unseen Studio (served from craftedbygc.com, which now redirects to unseen.co) · 2023 · UK
- see: https://dala.craftedbygc.com · kind: page · embed: none
- title: Dala
- kind of motion: scroll-driven, WebGL hero
- moves: a 3D pyramid (`py-lod1…7.glb`) rotates, splits and refracts as you scroll through the product's pitch, while the copy is pinned in plain columns.
- made with: three.js, GSAP/ScrollTrigger
- principle: one abstract object can carry a whole SaaS story if every section changes only its state.

### Phantom · Phantom Studios · 2010s–2026 · UK (London) / NZ (Auckland)
- see: https://www.phantom.land · kind: page · embed: none
- title: Phantom Studios — Technology Creative Agency — London and Auckland
- also: https://www.awwwards.com/sites/phantom-land ("a shape-shifting vessel for our global work")
- kind of motion: WebGL hero, scroll-driven, cursor-reactive
- moves: a shape-shifting 3D form and an infinite scrolling wall of work, which drag and gestures can move.
- made with: Next.js, three.js, GSAP/ScrollTrigger
- principle: infinite scroll plus one morphing vessel. The archive becomes a single continuous object.

### Igloo Inc · abeto with Bureaux · 2024 (Awwwards SOTY badge 2024) · unknown
- see: https://www.igloo.inc · kind: page · embed: none
- title: Igloo Inc.
- also: https://www.awwwards.com/sites/igloo-inc · case study https://awwwards.com/igloo-inc-case-study.html · studio https://abeto.co
- kind of motion: WebGL hero, scroll-driven, page transitions
- moves: icy 3D scenes and infinite scrolling carry you through the portfolio companies (the parent of Pudgy Penguins). Awwwards tags: 3d, infinite-scroll, transitions. Described as having crystalline transitions between them (canvas-only HTML).
- made with: custom WebGL/WebGPU (abeto describes itself as "realtime experiences… WebGL/WebGPU")
- principle: give a holding company one material (ice) and let every portfolio item be a state of that material.

### Messenger · abeto · 2025 (Awwwards SOTY badge 2025) · unknown
- see: https://messenger.abeto.co · kind: page · embed: none
- title: Messenger
- also: https://www.awwwards.com/sites/messenger ("It's a small planet, but someone's gotta make the deliveries.")
- kind of motion: WebGL hero, cursor-reactive
- moves: a tiny planet you walk around delivering messages, with other live players (websockets). The whole site is a game (canvas-only HTML).
- made with: three.js, websockets (per Awwwards tags)
- principle: when the studio is the brand, a small game can be its business card.

### Lando Norris · OFF+BRAND · 2025 (Awwwards SOTY badge 2025) · UK/US
- see: https://landonorris.com · kind: page · embed: none
- title: McLaren Formula 1 Driver — Lando Norris
- also: https://www.awwwards.com/sites/lando-norris · studio https://off-brand.studio
- kind of motion: WebGL hero, scroll-driven, cursor-reactive, micro-interactions
- moves: the 3D helmet (`helmet-21.glb`) and race tracks (`tracks-05.glb`) turn and morph with scroll and cursor, and neon helmet colours wipe across sections. Rive handles small interactive pieces.
- made with: Webflow + three.js + GSAP/ScrollTrigger + Lenis + Rive (all detected); PixiJS traces
- principle: the person's own object (the helmet) as the recurring hero. One artefact, many states.

### Don't Board Me · The First The Last · 2024 (Awwwards SOTY badge 2024) · US (Miami) / AE (Dubai)
- see: https://dontboardme.com · kind: page · embed: none
- title: Main
- also: https://thefirstthelast.agency
- kind of motion: scroll-driven, kinetic type
- moves: illustrated characters and big type animate scene by scene as you scroll through the pet-boarding brand story.
- made with: Nuxt, GSAP/ScrollTrigger, Lenis, Lottie
- principle: a cheerful illustrated cast plus scroll timing can do what 3D does, with lighter pages.

### Noomo Agency · Noomo · 2023 (Awwwards SOTY badge 2023) · US (LA)
- see: https://noomoagency.com · kind: page · embed: none
- title: Digital Storytelling & 3D Website Design Agency | Noomo
- kind of motion: WebGL hero, scroll-driven
- moves: 3D letterforms of the name (`O.glb`, `4.glb`) move through scroll-driven scenes, and the 2025 showreel plays inside the site.
- made with: Nuxt, three.js, GSAP/ScrollTrigger
- principle: turn the studio name into 3D objects and let scroll choreograph them.

### Mana Yerba Mate · Louis Paquet · 2023 (Awwwards SOTY badge 2023) · CA (Montreal)
- see: https://en.manayerbamate.com · kind: page · embed: none
- title: MANA yerba mate | Energizing infusion | Made in Quebec - MANA yerba mate
- kind of motion: WebGL hero, scroll-driven
- moves: a real-time WebGL can (`MANA_canettes__v5_WEBGL.gltf`) spins and flips between flavours, and Lottie illustrations bounce around it. It is a working Shopify store.
- made with: Shopify + three.js + GSAP/ScrollTrigger + Lenis + Lottie
- principle: e-commerce can carry award-level motion if the hero is the product itself.

### Build in Amsterdam (studio site; makers of Mammut Expedition Baikal, SOTY badge 2020) · Build in Amsterdam · 2012–2026 · NL
- see: https://www.buildinamsterdam.com · kind: page · embed: none
- title: Build in Amsterdam
- also: the Mammut SOTY site eiger-extreme.mammut.com returned HTTP 500 on 2026-10-23 · Frans Hals Museum (Awwwards SOTY badge 2018) https://franshalsmuseum.nl/en
- kind of motion: scroll-driven, page transitions, product-demo-as-motion
- moves: the studio site plays full-bleed case videos with clean, fast transitions, and commerce and editorial blend in one scroll.
- made with: Next.js
- principle: commerce plus storytelling. Product pages that scroll like a film but still sell.

### Synchronized Studio · Zhenya Rynzhuk / Synchronized · 2020 (Awwwards SOTY badge 2020; Chungi Folio SOTY 2021) · unknown
- see: https://synchronized.studio · kind: page · embed: none
- title: Synchronized | Digital Creative Studio
- kind of motion: WebGL hero, page transitions, cursor-reactive
- moves: images warp, smear and ripple with drag and hover (PixiJS displacement), and the reel plays in a liquid frame.
- made with: Nuxt, PixiJS (about 436 hits), GSAP
- principle: a single distortion grammar (liquid image) applied to every picture becomes the studio's handwriting.

### 14islands · 14islands · 2010s–2026 · SE (Stockholm)
- see: https://www.14islands.com · kind: page · embed: none
- title: 14islands | Creative design & technology agency
- kind of motion: WebGL hero, scroll-driven
- moves: three.js scenes sit beside clean editorial blocks, and case videos load in high and low variants.
- made with: Next.js, three.js, react-three-fiber, Lenis
- principle: a Nordic restraint version of WebGL, with one scene per page and lots of white.

## Personal sites of the craft school

### Bruno Simon portfolio · Bruno Simon · 2019 (Awwwards SOTY badge 2019), rebuilt since · FR
- see: https://bruno-simon.com · kind: page · embed: none
- title: Bruno's
- kind of motion: WebGL hero, cursor-reactive
- moves: you drive a small car around a 3D world in which the projects are physical objects (canvas-only; respawns and KTX2 textures). The CV is a level.
- made with: three.js, GSAP
- principle: a portfolio can be a toy, and the person's taste shows in the physics.

### Jesper Landberg · Jesper Landberg · 2016–2026 · SE
- see: https://jesperlandberg.com · kind: page · embed: none
- title: Jesper Landberg
- kind of motion: WebGL hero, page transitions, scroll-driven
- moves: images bend and stretch with scroll velocity, and an award trophy model (`award.glb`) spins. The layout is strict and monospaced.
- made with: Nuxt, three.js, GSAP/ScrollTrigger
- principle: tie image distortion to scroll speed, so motion is a response to the reader and never runs on its own.

### Rauno Freiberg · Rauno Freiberg (Vercel) · 2020–2026 · EE/US
- see: https://rauno.me · kind: page · embed: none
- title: Rauno Freiberg
- also: https://rauno.me/craft (about 65 interaction studies: Toolbar Morph, Blur Reveal, Staggered Text, Radial Menu, Gooey Tooltip, Hold Enter to confirm…) · https://ui.land
- kind of motion: micro-interactions
- moves: almost nothing on the homepage. The craft page is a catalogue of tiny interaction prototypes (morphing toolbars, staggered text, gooey tooltips) shown as clips.
- made with: Next.js
- principle: the "craft school" thesis. Brand motion lives in a hundred small transitions done exactly right, not in a hero.

### ui.land · Rauno Freiberg · 2023–2026 · EE/US
- see: https://ui.land · kind: page · embed: none
- title: ui.land
- kind of motion: micro-interactions
- moves: a gallery of interface details. Each tile is a looping clip of one interaction, and the page frame is static.
- made with: Next.js
- principle: collect your gestures as a library, so the studio's motion vocabulary becomes a list you can name.

### Paco Coursey · Paco Coursey · 2018–2026 · US
- see: https://paco.me · kind: page · embed: none
- title: Paco Coursey
- kind of motion: micro-interactions
- moves: plain text with careful hover states and a few soft fades. Nearly static on purpose. He is the author of cmdk.
- made with: Next.js
- principle: the quiet site. Precision of hover and focus states is the whole identity.

### Emil Kowalski · Emil Kowalski · 2021–2026 · PL
- see: https://emilkowal.ski · kind: page · embed: none
- title: Emil Kowalski
- also: https://animations.dev (his course "animations.dev") · https://sonner.emilkowal.ski (Sonner toasts) · https://vaul.emilkowal.ski (Vaul drawer)
- kind of motion: micro-interactions
- moves: text and links, with small motion details. The motion lives in his open-source components: toasts that stack and spring, and a drawer that follows the finger.
- made with: Next.js; Sonner and Vaul are React libraries
- principle: ship the motion as components other people use. The brand travels inside other products.

### Maxime Heckel's blog · Maxime Heckel · 2019–2026 · FR/US
- see: https://blog.maximeheckel.com · kind: page · embed: none
- title: The Blog of Maxime Heckel
- kind of motion: micro-interactions, WebGL hero
- moves: long-form articles with live shader and react-three-fiber widgets embedded inline. The reading layout stays calm and the demos move.
- made with: Next.js, framer-motion, three.js / react-three-fiber
- principle: teach the motion inside the page. The explanation is the demo.

### Aristide Benoist · Aristide Benoist · 2017–2026 · FR
- see: https://aristidebenoist.com · kind: page · embed: none
- title: Aristide Benoist — Independent developer
- kind of motion: page transitions, kinetic type
- moves: (Awwwards tags: animation, svg, web-interactive) A minimal list of projects whose images slide and warp in with very tight, fast easing. The type is small and precise.
- made with: unknown (custom; libraries not visible in markup)
- principle: speed and easing are a signature. The same curve everywhere reads as one hand.

### Devouring Details · Rauno Freiberg · 2024–2026 · EE/US
- see: https://devouringdetails.com · kind: page · embed: none
- title: Devouring Details
- kind of motion: micro-interactions
- moves: an interactive book on interface details, with clips (blur-reveal, line-graph, minimap) and live demos between chapters.
- made with: Next.js + mp4 clips
- principle: write the motion rules down with examples, which is what a jeitinho chapter should be.

## Beyond English

### Garden Eight · Garden Eight · 2015–2026 · JP (Tokyo) / DK (Copenhagen)
- see: https://garden-eight.com · kind: page · embed: none
- title: Garden Eight
- also: https://www.awwwards.com/sites/garden-eight (tags: three-js, glsl, blender, nuxt-js)
- kind of motion: WebGL hero, scroll-driven, generative
- moves: soft 3D fields and plants (`about-plant2.glb`, `field2.glb`) sway and transition between sections, and case thumbnails are video loops.
- made with: Nuxt, three.js, GSAP (Blender assets)
- principle: a Japanese-Nordic calm, using organic 3D at low speed rather than spectacle.

### homunculus Inc. · homunculus · 2010s–2026 · JP
- see: https://homunculus.jp · kind: page · embed: none
- title: homunculus Inc. | 株式会社ホムンクルス
- kind of motion: WebGL hero, cursor-reactive, micro-interactions
- moves: a 3D face and eye (`face.glb`, `eye.glb`) watch and react to the cursor, with filter effects on transitions.
- made with: three.js, GSAP/ScrollTrigger
- principle: a gaze is the cheapest way to make a page feel alive. The page looks back at you.

### mount inc. · mount · 2006–2026 · JP (Tokyo)
- see: https://www.mount.jp · kind: page · embed: none
- title: mount inc.｜ブランド戦略+デザイン｜design practice
- also: ZOOM pen site by mount (Awwwards HM 2023) https://www.zoom-japan.com/ (listed by Awwwards; not separately fetched)
- kind of motion: page transitions, micro-interactions
- moves: (known for, not observed in detail) Restrained Japanese corporate grammar. Images fade and slide in, with grid and text discipline and little else.
- made with: unknown
- principle: the quiet Japanese school, where motion is timing and spacing, not effects.

### SHIFTBRAIN · SHIFTBRAIN Inc. · 2003–2026 · JP (Tokyo)
- see: https://shiftbrain.com · kind: page · embed: none
- title: SHIFTBRAIN Inc.
- kind of motion: page transitions
- moves: barba.js page transitions between sections, and staff/"human" thumbnails are short video loops (karuta clips).
- made with: WordPress + barba.js
- principle: people in small loops make a corporate site humane.

### Utsubo · Utsubo · 2010s–2026 · JP (Tokyo)
- see: https://www.utsubo.com · kind: page · embed: none
- title: Utsubo - Embark on New Frontiers of Digital Experiences
- also: https://www.awwwards.com/sites/utsubo (tags: three-js, horizontal-layout, gestures-interaction, react)
- kind of motion: WebGL hero, cursor-reactive
- moves: a horizontal 3D gallery dragged by gesture. The projects are planes in a scene.
- made with: React, three.js (per Awwwards tags)
- principle: change the axis. Horizontal travel alone makes a portfolio feel like a place.

### The's Interactive (더즈인터랙티브) · does.kr · 2010s–2026 · KR (Seoul)
- see: https://www.does.kr · kind: page · embed: none
- title: Home
- also: https://www.does.kr/project/ · press: https://ditoday.com/?p=129259 (Sangkwaehwan brand site, Awwwards SOTD + DEV, ICT Award Korea 2024 Grand Prix; the site itself could not be located)
- kind of motion: WebGL hero, page transitions
- moves: the studio shows corporate and brand platforms (Hanwha, Factorial Seongsu, Easy Tomorrow). The award piece was a keyboard-driven 3D showroom with game elements.
- made with: unknown
- principle: Korea's large-client school puts WebGL and gamification inside corporate brand platforms, not only showcase sites.

### Akaru · Akaru · 2008–2026 · FR (Lyon)
- see: https://www.akaru.fr · kind: page · embed: none
- title: Agence web lyon : création de site internet et design graphique
- kind of motion: WebGL hero, scroll-driven, page transitions
- moves: 3D slices and image grids (`SliceGrid3ImagesText.DRC`, glb models) assemble as you scroll. An earlier version (2015) could be steered from your phone via websockets.
- made with: Nuxt, GSAP/ScrollTrigger, Lenis, three.js (Draco models)
- principle: let a second device or input drive the page. Interaction as performance.

### La Haute Société · La Haute Société · 2005–2026 · FR
- see: https://www.lahautesociete.com · kind: page · embed: none
- title: La Haute Société
- kind of motion: WebGL hero, page transitions
- moves: project images live as WebGL planes (curtains.js) that ripple and transition. Text is static.
- made with: Nuxt, curtains.js
- principle: DOM images replaced by WebGL planes, so every photo can share one transition shader.

### Studio Feixen · Studio Feixen (Felix Pfäffli) · 2010s–2026 · CH (Lucerne)
- see: https://www.studiofeixen.ch · kind: page · embed: none
- title: Studio Feixen
- kind of motion: kinetic type, generative
- moves: the poster school translated to web. Bold shapes and type animate as Lottie loops and video clips, and the grid of work stays flat.
- made with: WordPress + Lottie
- principle: graphic-design motion (posters that move) needs no 3D. Flat colour plus timing is enough.

### Cappen · Cappen · 2010s–2026 · BR (Recife)
- see: https://cappen.com · kind: page · embed: none
- title: Cappen | Award-Winning Web Design & Development Studio
- also: https://www.awwwards.com/sites/cappen (tags: microinteractions, minimal, webgl)
- kind of motion: micro-interactions
- moves: minimal single-page portfolio with case loops (webm/mp4) and small hover reactions.
- made with: WordPress, GSAP
- principle: a Brazilian studio playing the international award game with restraint: few effects, done precisely.

### Bruno Arizio · Bruno Arizio · 2019–2026 · BR
- see: https://brunoarizio.com · kind: page · embed: none
- title: Bruno Arizio
- kind of motion: page transitions, WebGL hero, kinetic type
- moves: (Awwwards tags: three-js, glsl, gsap, infinite-scroll, filters-and-effects) A portfolio whose project images distort in WebGL and loop in an infinite gallery.
- made with: three.js, GLSL, GSAP (per Awwwards tags)
- principle: a solo developer's site can be the strongest proof of a motion voice.

## Where to keep looking (the award and gallery sites)

### Awwwards Sites of the Year · Awwwards · 2009–2026 · ES
- see: https://www.awwwards.com/websites/sites_of_the_year/ · kind: page · embed: none
- title: Sites Of The Year - Awwwards
- kind of motion: (index of all nine kinds)
- moves: sites carrying the SOTY badge, 2018–2025 (fetched): 2025 Lando Norris (OFF+BRAND), Messenger (abeto). 2024 Igloo Inc (abeto), Don't Board Me (The First The Last), Opal Tadpole (Claudio Guglieri). 2023 Lusion v3, Noomo, Mana Yerba Mate. 2022 KPR (Resn), The Other Side of Truth (The First The Last), Persepolis Reimagined (Monks). 2021 Pangram Pangram (Locomotive), Star Atlas (Hello Monday), Prometheus Fuels (Active Theory), Umami Land (Monks), Chungi Folio (Synchronized). 2020 Mammut (Build in Amsterdam), Kode (Merci-Michel), Dark Netflix (Monks), Synchronized, Pioneer (Resn). 2019 Bruno Simon, MA, Cool Club x FWA, Nomadic Tribe (makemepulse). 2018 Orano (Immersive Garden), koox, Frans Hals Museum (Build in Amsterdam), Active Theory v4.
- made with: n/a
- principle: SOTY is the spectacle end. Read it for what is possible, not for what a small studio should copy.

### The FWA · FWA · 2000–2026 · UK
- see: https://thefwa.com · kind: page · embed: none
- title: Awards - The FWA
- also: https://thefwa.com/cases
- kind of motion: (index; WebGL hero, page transitions)
- moves: daily FOTD awards that lean experimental and WebGL.
- made with: n/a
- principle: the older, more experimental lineage (Flash era to WebGL).

### CSS Design Awards · CSSDA · 2010s–2026 · UK/AU
- see: https://www.cssdesignawards.com · kind: page · embed: none
- title: CSS Design Awards - Website Awards - Best Web Design Inspiration - CSS Awards
- kind of motion: (index; WebGL hero, page transitions)
- moves: WOTD/WOTY with UI, UX and innovation scores (the WOTY page blocks scripts with a 403).
- made with: n/a
- principle: a second jury that weighs UI and UX more than spectacle.

### Recent (godly.website now redirects here) · unknown · 2026 · unknown
- see: https://recent.design · kind: page · embed: none
- title: Recent — Design Inspiration
- also: https://godly.website (302 → recent.design/?ref=godly)
- kind of motion: (index; all kinds, plus launch videos)
- moves: Godly's "astronomically good web design" gallery of video previews now lands on "Recent", which adds Motion and Launch-Video sections. Whether it is the same owner is not stated.
- made with: n/a
- principle: launch videos are now catalogued as their own genre next to websites.

### hoverstat.es · hoverstat.es · 2010s–2026 · UK
- see: https://www.hoverstat.es · kind: page · embed: none
- title: HOVERSTAT.ES | The home of alternative web-design.
- kind of motion: (index; leans micro-interactions, kinetic type)
- moves: curated "alternative" sites, often typographic and brutalist, many of them quiet.
- made with: n/a
- principle: the counter-canon to Awwwards, and the place to find quiet sites.

### Minimal Gallery · Minimal Gallery · 2010s–2026
- see: https://minimal.gallery · kind: page · embed: none
- title: Minimal Gallery – Hand-picked web design inspiration, premium templates, tools and more
- kind of motion: (index; micro-interactions)
- moves: hand-picked minimal sites, where motion when present is mostly hover states.
- made with: n/a
- principle: a reference for the quiet end of brand motion.

### Dark Mode Design · Dark Mode Design · 2020s–2026
- see: https://www.darkmodedesign.com · kind: page · embed: none
- title: Dark Mode Design 🌘 Handpicked website inspiration
- kind of motion: (index; product-demo-as-motion, micro-interactions)
- moves: dark-themed sites, many in the Linear/Vercel product idiom. Directly relevant to nigredo pages.
- made with: n/a
- principle: dark UI and glow is the house style of 2020s product motion. Study it before choosing to differ.

### Codrops (demos on GitHub) · Codrops (Manoela Ilic, Pedro Botelho) · 2009–2026 · PT
- see: https://github.com/codrops · kind: page · embed: none
- title: Codrops · GitHub
- also: (bot-walled, not verified: https://tympanus.net/codrops/ returned Cloudflare 403, https://www.siteinspire.com 429, https://www.lapa.ninja 403)
- kind of motion: (index; WebGL hero, page transitions)
- moves: source repos of the Codrops demos (WebGL image transitions, scroll effects, kinetic type), each with a live-demo link.
- made with: varies (three.js, OGL, GSAP, Lenis)
- principle: Codrops is where the award web's effects get open-sourced. Read the GitHub repos when the site blocks bots.

## Search terms that worked
- Direct fetch of `awwwards.com/websites/sites_of_the_year/` gave the full SOTY 2018–2025 list with URLs, the best single source.
- `awwwards.com/sites/<slug>` pages, read for meta description and tag links (three-js, gsap, webflow, sound-audio), gave quick stack and kind hints.
- Sniffing each site's HTML and JS bundles for `WebGLRenderer`, `gsap`, `ScrollTrigger`, `lenis`, `.riv`, `lottie`, `.glb` gave real stacks without guessing. It exposed, for example, that Resend's "3D" is pre-rendered mp4.
- "OFF+BRAND Lando Norris website case study" confirmed the studio (OFF+BRAND, via Webflow and DesignRush).
- "Igloo Inc website abeto case study" turned up the Awwwards case study (Bureaux plus abeto).
- Korean: "인터랙티브 웹사이트 수상 어워드 모션 웹 에이전시 Awwwards 한국" led to The's Interactive (더즈인터랙티브) and the Sangkwaehwan SOTD and DEV press.

## Dead ends
- spotify.design now redirects to open.spotify.com (the Spotify Design site is gone).
- Opal Tadpole (Awwwards SOTY badge 2024) at opalcamera.com/opal-tadpole now redirects to the op.al homepage, so the award page is lost.
- Airbnb's 2023 release microsite (airbnb.com/release) now redirects to the 2026 Summer Release. Only the news-page archive remains.
- jesperlandberg.dev does not resolve (the live site is jesperlandberg.com).
- figma.com/config and figma.com/blog/config-2024-brand return 404 (use config.figma.com).
- The Sangkwaehwan (상쾌환) site by The's Interactive could not be located (domain guesses failed, and the Awwwards slug 404s).
- Chinese studios: "获奖 网站 动效 WebGL 创意 网站 Awwwards 中国 工作室" returned only ACNPL\WGL (2014). Awwwards' `?country=china` filter is a keyword search, not a country filter. No verified 2020–2026 Chinese award site was found.
- Brazilian motion-heavy studios: the Portuguese search gave nothing for 2024. Awwwards Brazil hits are mostly old honourable mentions. Firma, Gringo and Beta were not verified as motion-web studios.
- Japanese search ("WebGL サイト 事例 アワード 受賞 2025") returned tutorials, not award lists. The studios were found from memory and then verified one by one.
- Codrops, Lapa Ninja, Siteinspire and the CSSDA WOTY page block scripted fetches (Cloudflare or Vercel challenges).
- Dala is not on the Sites of the Year page. Igloo Inc carries the 2024 SOTY badge, credited to abeto (with Bureaux).
- The SOTY page puts the same "Site Of The Year" badge on two to five sites per year, and the per-year annual-awards pages (`/annual-awards-20xx/site-of-the-year`) now 404. So "SOTY badge" here means "listed with the badge", not "the single overall winner".
- eiger-extreme.mammut.com (Mammut Expedition Baikal, SOTY badge 2020) returns HTTP 500. The entry was retitled to the Build in Amsterdam studio site.

## Patterns
- **One hero object, many states.** 2020–2026 brand motion converged on a single 3D artefact the page keeps returning to (Lando's helmet, Dala's pyramid, Mana's can, Noomo's letters, homunculus's eye). Scroll changes its state rather than adding new things.
- **Scroll is the playhead.** From Apple's AirPods page to KPR and Immersive Garden, time is bound to the reader's scroll (GSAP ScrollTrigger plus Lenis is now the default stack). The page never animates ahead of the person.
- **The scroll feel itself became brand.** Lenis (darkroom/Studio Freight) spread one inertial scroll feel across the award web. It is a hidden but shared signature, so it no longer differentiates anyone.
- **Product sites made the UI the film.** Linear, Raycast, Clerk, Family and Rive animate their real interface or components, not illustrations. "The product demo is the motion" replaced brand animation for software.
- **Fake real-time is respectable.** Resend's 3D is mp4. Apple scrubs image sequences. Pre-rendered loops give the look of WebGL with a fraction of the risk.
- **Studios publish worlds, not pages.** Bruno Simon, basement, Messenger, Kode and Active Theory make playable spaces, and navigation becomes camera or character movement.
- **The quiet school answers with micro-interactions.** Rauno, Paco, Emil, Teenage Engineering and mount show identity through exact hover, focus, spring and toast behaviour. They write it down as a craft list (rauno.me/craft, devouringdetails.com, animations.dev) and ship it as components (Sonner, Vaul, cmdk).
- **For a small studio system:** pick one material or object, bind its motion to scroll or cursor (never autoplay spectacle), keep type and grid still, and keep a named list of your micro-interactions. That list is the motion chapter.
