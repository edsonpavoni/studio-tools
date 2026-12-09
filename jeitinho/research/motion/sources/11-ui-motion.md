# 11 · UI motion in products (appendix)

Research pass 2026-10-23. Each "see" link was checked: every YouTube id returned a title from YouTube oEmbed (titles below are the oEmbed titles, copied exactly). Every page returned HTTP 200 and was read. Pages marked "(spec, no playback)" are live and give the rules, but they do not play motion themselves. They are kept because they are the source for the rule, and each one is paired with an "also" that does play. Numbers appear only where a source gave them.

## Micro-interactions that became identity

### Dynamic Island · Apple · 2022 · USA
- see: https://www.youtube.com/watch?v=m6WMwSj_EbA · kind: youtube · embed: m6WMwSj_EbA
- title: WWDC23: Design dynamic Live Activities | Apple
- also: https://www.youtube.com/watch?v=ux6zXguiqxM (Apple Event, September 7, 2022: the launch reveal)
- moves: The black pill around the camera cutout stretches and morphs into compact, minimal and expanded shapes as a live activity (timer, call, music) arrives or is long-pressed. The hardware cutout stays put, so the motion grows a piece of hardware into software.
- how: native system springs. Third-party apps get the shapes through ActivityKit Live Activities, and the system owns the transitions between them.
- principle: Let one fixed object in your frame be the place where status lives, and make it change shape instead of throwing up new panels.

### Rubber-band scrolling · Apple · 2007 · USA
- see: https://www.youtube.com/watch?v=FSv5x3V_KHY · kind: youtube · embed: FSv5x3V_KHY
- title: Audience Reacts to Steve Jobs Scrolling on an iPhone (2007)
- also: https://developer.apple.com/videos/play/wwdc2018/803/ (WWDC18 "Designing Fluid Interfaces", Apple's own account of momentum, interruption and rubber-banding)
- moves: A list flicked past its end keeps going, stretches with growing resistance, then springs back. The audience gasps at the first flick and the overscroll.
- how: native physics: deceleration plus a damped spring at the boundary, built into the iOS scroll view.
- principle: The edge of the content should push back like a material, not stop like a wall.

### Liquid Glass · Apple · 2025 · USA
- see: https://www.youtube.com/watch?v=jGztGfRujSE · kind: youtube · embed: jGztGfRujSE
- title: iOS 26: Introducing Liquid Glass
- also: https://www.youtube.com/watch?v=IrGYUq1mklk (WWDC25: Meet Liquid Glass, session 219, chapters include "Dynamics")
- moves: Controls are drawn as refracting glass that bends the content behind it, and toolbars and tab bars shrink and grow as you scroll. Apple's HIG says the glass "responds to direct touch interaction with greater emphasis" but gives "a more subdued effect" on a trackpad.
- how: system material in SwiftUI/UIKit, with motion tuned to the input method (stated in the Apple HIG Motion page).
- principle: Use the same motion at different strengths for different inputs: strong under a finger, quiet under a pointer.

### Family wallet: trays, morphing labels, scaled delight · Benji Taylor / Family · 2024 · USA
- see: https://benji.org/family-values · kind: page · embed: none
- title: Benji Taylor (essay "Family Values", 8 July 2024)
- moves: Tab switches slide left or right to match the tap. A button label morphs letter by letter where the letters are shared ("Continue" becomes "Confirm"). Trays rise over the screen, each at a different height so the change reads, and can grow into full screens. The page includes with-motion and without-motion demos at 1x and 0.5x.
- how: unknown. The essay sets three principles (simplicity, fluidity, delight) and says the app took about 2 years to build.
- principle: Scale delight inversely to frequency: frequent actions get subtle touches (commas sliding as you type an amount), rare ones get the show (confetti after a backup).

### Arc Boosts and Peek · The Browser Company · 2022 · USA
- see: https://www.youtube.com/watch?v=53KQ2wUZG2s · kind: youtube · embed: 53KQ2wUZG2s
- title: Arc Browser | Introducing Boosts with Julius
- also: https://www.youtube.com/watch?v=biPlFWl64ws (Peek by Arc | The best tab never made)
- moves: A Boost restyles a live website on the spot, so colours and fonts change while the page stays put. Peek floats a link up as a card over the current tab instead of opening a new tab. The sidebar holding your tabs stays still.
- how: unknown (native macOS app). The launch videos are part of the identity: playful, personal, presented by named team members.
- principle: Motion can say "temporary": a floating card means the page will go away, a new tab means it stays.

### Raycast: deliberately almost none · Raycast · 2020 · UK/Germany
- see: https://www.youtube.com/watch?v=eRBCx3W4QOA · kind: youtube · embed: eRBCx3W4QOA
- title: Raycast 101: The launcher 🚀
- moves: The launcher appears at once on a hotkey, the result list filters as you type, and Enter acts. There is hardly any transition. The moving thing is the selection highlight.
- how: native macOS. The restraint is a product decision: the "animation" is the speed of the response.
- principle: For a tool you summon a hundred times a day, the best motion is the time it doesn't take.

### Linear: fast transitions and the command menu · Linear · 2019– · USA/Finland
- see: https://www.youtube.com/watch?v=9Q5BoiIFBiY · kind: youtube · embed: 9Q5BoiIFBiY
- title: Intro to Linear
- also: https://www.youtube.com/watch?v=pCil7YNhNCU (Config 2025: Crafting quality that endures, Karri Saarinen)
- moves: Cmd+K opens a command palette almost at once, and issues move between states and views with short fades and slides. Most of the screen stays still. The feel comes from keyboard speed rather than from the animation.
- how: web app (Electron on desktop) with a local sync engine, so the UI changes before the server answers. Motion tokens are not public.
- principle: Make the change local and instant first, and keep the animation small enough not to undo that speed.

### Things 3: Magic Plus · Cultured Code · 2017 · Germany
- see: https://www.youtube.com/watch?v=e1kClg3NAgM · kind: youtube · embed: e1kClg3NAgM
- title: Things 3 Magic + Button
- moves: You drag the floating "+" onto the list. The rows part to open a gap where it lands, and the new to-do appears right there. Dropping it at the left edge, on Inbox, or onto a heading gives different results. Checking off a to-do fills the box and the row slides away after a short pause.
- how: native iOS/macOS (Cultured Code's own animation work). No public spec.
- principle: Let the gesture carry the meaning: where an object is dropped decides what it becomes.

### Craft · Craft Docs · 2020 · Hungary
- see: https://www.youtube.com/watch?v=qD665WBmGhs · kind: youtube · embed: qD665WBmGhs
- title: Introducing Craft for iPhone, iPad, and Mac
- moves: Text blocks become cards and cards open into pages with a zoom, so you see the page "come out of" its parent. Typing is never animated.
- how: native Apple-platform app. Unknown beyond that.
- principle: Animate where you are in the structure (into or out of a page), never the act of writing.

### Telegram: animated backgrounds and message send · Telegram · 2021 · UAE (team founded in Russia)
- see: https://telegram.org/blog/animated-backgrounds · kind: page · embed: none
- title: Animated Backgrounds (Telegram blog, 25 June 2021; autoplaying MP4 demos on the page)
- also: https://telegram.org/blog/animated-emoji
- moves: A gradient wallpaper with 3 or 4 colours shifts every time you send a message. On iOS, the text or media you typed changes into the message bubble as it flies from the input field into the chat. Stickers and emoji fly in from the keyboard.
- how: native clients. Animated stickers and emoji use Telegram's .tgs format (Lottie-based vector animation, seen on the page's sticker source tags).
- principle: Link the motion to the user's own act (sending), so the decoration counts as feedback.

### iMessage effects · Apple · 2016 · USA
- see: https://www.youtube.com/watch?v=VZt1vQs15Fw · kind: youtube · embed: VZt1vQs15Fw
- title: How To Send Messages With Special Effects On iPhone
- moves: Bubble effects (Slam, Loud, Gentle, Invisible Ink) shake, scale or blur one bubble. Screen effects (balloons, confetti, lasers, fireworks) take over the whole chat for a few seconds, then leave.
- how: native, chosen by the sender with a long-press on Send.
- principle: Full-screen effects must be opt-in and authored by a person, never triggered by the system.

### Robinhood confetti, and its removal · Robinhood · 2021 · USA
- see: https://www.youtube.com/watch?v=lxzMNomgQS8 · kind: youtube · embed: lxzMNomgQS8
- title: How Robinhood Gets Casual Traders Hooked
- also: https://www.cnbc.com/2021/03/31/robinhood-gets-rid-of-confetti-feature-amid-scrutiny-over-gamification.html
- moves: Confetti fell across the screen after "firsts" (first trade, first cash-management step, a successful referral). Robinhood removed it on 31 March 2021 after Massachusetts regulators named the confetti in their gamification complaint.
- how: unknown. Robinhood's reason was to remove a "distraction". Regulators had read the confetti as a reward for risky trading.
- principle: Celebrating an action endorses it. Never celebrate something you would not advise.

### Slack reactions · Slack · 2015– · USA
- see: https://www.youtube.com/watch?v=5QXF0mFJQTk · kind: youtube · embed: 5QXF0mFJQTk
- title: Slack emoji reactions for getting work done
- moves: A reaction pill appears under the message and its counter goes up when others add the same emoji. The message never moves.
- how: unknown (web/Electron).
- principle: Small social feedback belongs in a pill attached to the object, and only the count changes.

### Discord Super Reactions · Discord · 2023 · USA
- see: https://www.youtube.com/watch?v=IIRLMV9SZds · kind: youtube · embed: IIRLMV9SZds
- title: Hype up the chat with Super Reactions
- moves: A paid reaction bursts out of its pill with a particle animation over the message, then settles into a normal reaction pill (published 6 April 2023).
- how: unknown. It is gated behind Nitro, so motion is sold as a premium feature.
- principle: A bigger motion makes a stronger statement. If you add a loud version of a gesture, keep the quiet one the default.

### Spotify Wrapped (in-app stories) · Spotify · 2016– · Sweden
- see: https://www.youtube.com/watch?v=UR9KUwrdoIs · kind: youtube · embed: UR9KUwrdoIs
- title: Spotify - 10 Years of Wrapped (Case Study) | Campaign
- moves: Once a year, full-screen story cards with kinetic type, shapes and the user's own numbers play one after another to music, built to be screenshotted and shared. The rest of the year the player UI stays still.
- how: unknown (each year has its own art direction).
- principle: Save the loudest motion for one yearly ritual, and keep the everyday tool quiet.

### Gmail Undo Send · Google · 2015 (on by default) · USA
- see: https://www.youtube.com/watch?v=qCQBNGpex3s · kind: youtube · embed: qCQBNGpex3s
- title: How to: Undo send in Gmail
- moves: After Send, a small toast slides up in the corner with "Undo". It stays for a set grace period, then slides away. Nothing else on screen moves.
- how: the toast timing is the actual send delay, a user setting.
- principle: A toast that lasts as long as the time to undo turns motion into a safety net.

### Figma multiplayer cursors and FigJam stamps · Figma · 2016 / 2021 · USA
- see: https://www.youtube.com/watch?v=m3ixzUD_GVU · kind: youtube · embed: m3ixzUD_GVU
- title: Figma Tip: Using audio and cursor chat in Figma and FigJam
- also: https://www.youtube.com/watch?v=btceHaD8kzA (5 FigJam Must Knows) · https://www.figma.com/blog/how-figmas-multiplayer-technology-works/
- moves: Named, coloured cursors glide across the canvas as collaborators move. Cursor chat bubbles trail behind a cursor and fade out. In FigJam, stamps pop onto the board and emotes float up and disappear.
- how: real-time multiplayer sync (Figma's blog describes the architecture). Other people's cursors are smoothed between network updates.
- principle: The other people present are the motion: show them as moving marks, not as notifications.

### Superhuman: keyboard-first · Superhuman · 2017– · USA
- see: https://www.youtube.com/watch?v=4XKq7qGnJus · kind: youtube · embed: 4XKq7qGnJus
- title: Introducing Superhuman
- moves: Pressing a key archives an email, which leaves the list as the next one moves up. A command palette appears at once. The motion is short and only confirms what the keystroke did.
- how: unknown. The brand promise is speed, so motion is kept below the threshold of waiting.
- principle: When speed is the product, motion only confirms what happened and never makes you wait.

### Warp terminal · Warp · 2022– · USA
- see: https://www.youtube.com/watch?v=xhkoXsE9Wqc · kind: youtube · embed: xhkoXsE9Wqc
- title: Warp terminal deep dive
- moves: Command output is grouped into blocks that you can select and move through. The text input behaves like an editor, and panels open with short transitions. The terminal text itself never animates.
- how: Rust app rendered on the GPU (as Warp states publicly). Motion is minimal.
- principle: Organise the output into blocks people can move between, and let the content stay still.

### Arc Search: "Browse for me" · The Browser Company · 2024 · USA
- see: https://www.youtube.com/watch?v=FHA5YZEAYOc · kind: youtube · embed: FHA5YZEAYOc
- title: Why is Arc Search a better mobile browser?
- moves: When you ask a question, the app builds a page for you while you watch, and sections appear one by one as the content arrives. Pinch-to-summarise and tab archiving are also animated.
- how: unknown (native iOS).
- principle: If the machine is building something, let the user watch it being built rather than waiting on a spinner.

### Nothing OS Glyphs · Nothing · 2022– · UK
- see: https://www.youtube.com/watch?v=yKy4ncqWzjk · kind: youtube · embed: yKy4ncqWzjk
- title: Nothing Designers Review YOUR Glyph Toys
- moves: LED segments on the phone's back light up in patterns for ringtones, timers and progress. Glyph Toys are small light animations made by the community, which Nothing's designers review in the video.
- how: hardware LED interface with a public developer kit for "Glyph Toys".
- principle: Brand motion can leave the screen: a few lights, one pattern language, opened up to the community.

### One UI 7 · Samsung · 2025 · South Korea
- see: https://www.youtube.com/watch?v=h6yiSJ0XDIg · kind: youtube · embed: h6yiSJ0XDIg
- title: One UI 7 | A true AI companion | Samsung
- moves: The official film shows the redesigned lock screen, Now Bar and app transitions. Samsung marketed the release on smoother, more continuous animation. No timing values are published.
- how: Android 15 base with Samsung's own animation work. No public motion spec was found.
- principle: A platform update can be sold on smoothness alone, so smoothness is a brand quality.

### Material 3 Expressive in Android 16 · Google · 2025 · USA
- see: https://www.youtube.com/watch?v=n17dnMChX14 · kind: youtube · embed: n17dnMChX14
- title: Introducing: Material 3 Expressive
- also: https://www.youtube.com/watch?v=6IsFP3gD28E (Build next-level UX with Material 3 Expressive, I/O 2025) · https://www.youtube.com/watch?v=wZJZcoPVagk (MotionScheme in Compose)
- moves: Shapes morph, buttons squish and spring back, and a dismissed notification pulls its neighbours along. Motion is defined by springs (stiffness and damping) instead of duration plus easing.
- how: the Compose `MotionScheme` (expressive and standard) supplies spring specs to components. The M3 site renders client-side, so stiffness and damping values were not quoted here.
- principle: Define motion as a few named springs, not durations, so an interrupted gesture still moves smoothly.

### Number Flow (the number-ticker pattern) · Maxwell Barvian · 2024 · USA
- see: https://number-flow.barvian.me/ · kind: page · embed: none
- title: NumberFlow (live demos: click to change the number, Shuffle, sandbox)
- moves: When a value changes, each digit rolls up or down to its new value like an odometer, and characters that appear or vanish fade. The `trend` prop sets the direction (default is the sign of new minus old).
- how: dependency-free React/web component with three timing controls (`transformTiming`, `spinTiming`, `opacityTiming`). `respectMotionPreference` defaults to true.
- principle: When a number changes, show which way it went: rolling digits read faster than a swap.

### Sonner (toast) · Emil Kowalski · 2023 · Poland/USA
- see: https://sonner.emilkowal.ski/ · kind: page · embed: none
- title: Sonner (interactive demo page)
- moves: Toasts stack like cards with the older ones shrunk behind, spread out on hover, and swipe away. The swipe direction depends on where the toast sits on screen (per the docs).
- how: React component, CSS transitions. Adopted as shadcn/ui's toast.
- principle: Stack messages on top of each other, not in a growing list, so the newest is in front and the rest stay in view.

### Vaul (drawer) · Emil Kowalski · 2023 · Poland/USA
- see: https://vaul.emilkowal.ski/ · kind: page · embed: none
- title: Vaul ("Open Drawer" live demo)
- also: https://www.youtube.com/watch?v=BvtyeikReYs (Shadcn Drawer Deep Dive, Vaul By Emil Kowalski)
- moves: A bottom sheet follows the finger, snaps to set heights, and the page behind scales back slightly, the way iOS sheets do.
- how: React (Radix Dialog base). It is shadcn/ui's Drawer.
- principle: A sheet should follow the hand and show depth by shrinking what is behind it, not by darkening it.

### Skeleton screens vs spinners · Nielsen Norman Group · 2023 · USA
- see: https://www.youtube.com/watch?v=4GWqJEfzvmg · kind: youtube · embed: 4GWqJEfzvmg
- title: Skeleton Screens vs. Progress Bars vs. Spinners
- also: https://www.nngroup.com/articles/skeleton-screens/
- moves: Grey layout blocks stand in for content, either still or with a pulse or left-to-right shimmer (DoorDash). NN/g: no indicator under 1 s; skeleton for full-page loads under about 10 s; spinner for one module waiting 2–10 s; progress bar over 10 s.
- how: guideline (Samhita Tankala, 4 June 2023).
- principle: Pick the loading motion by how long the wait is and how much of the screen it covers, not by taste.

## How teams operationalise motion

### W3C Design Tokens: duration, cubicBezier, transition · Design Tokens Community Group · 2025 · international
- see: https://www.designtokens.org/tr/drafts/format/ · kind: page (spec, no playback) · embed: none
- title: Design Tokens Format Module 2025.10
- also: https://www.youtube.com/watch?v=6CSSWE5xDvI (LottieFiles Motion Tokens Explained, 2026)
- moves: Nothing plays on the page. It defines `duration` as `{ "value": 200, "unit": "ms" }` (unit "ms" or "s"). `cubicBezier` is four numbers, x limited to [0,1] and y unbounded (e.g. Decelerate `[0, 0, 0.5, 1]`). `transition` is a composite of duration, delay and timingFunction.
- how: JSON tokens that tools (Tokens Studio, Style Dictionary) turn into CSS, Swift and Kotlin.
- principle: Store motion as data next to colour, with durations in ms and curves as four numbers, so a single file feeds the web page, the app and the generator.

### Figma Motion (native timeline in Figma) · Figma · 2026 · USA
- see: https://www.youtube.com/watch?v=wpGI6BmhbJU · kind: youtube · embed: wpGI6BmhbJU
- title: Learn Figma Motion in 8 minutes
- also: https://www.youtube.com/watch?v=6Id4INKEwb8 (Figma Tutorial: Smart Animate and Drag Triggers, the older prototype method)
- moves: A timeline inside the design file where layers get keyframes and easing curves, then export (video published 24 June 2026). Smart Animate, the older method, tweens matching layers between frames.
- how: Figma's own tool. Motion is authored where the design lives instead of in After Effects.
- principle: Make motion in the same file as the design so it can't drift from the source.

### Lottie's origin at Airbnb · Airbnb (Salih Abdul-Karim, Brandon Withrow, Gabriel Peal, Leland Richardson) with Hernan Torrisi's Bodymovin · 2017 · USA/Argentina
- see: https://www.youtube.com/watch?v=zE7ORCJ8gKw · kind: youtube · embed: zE7ORCJ8gKw
- title: High Quality Animation in Native Products - Salih Abdul-Karim - Android Summit 2017
- also: https://airbnb.io/lottie/
- moves: After Effects vector animations play natively in iOS, Android and React Native apps at any size and can be scrubbed. The talk shows Airbnb's in-app pieces.
- how: Bodymovin (Torrisi, 2015) exports AE to JSON, and Airbnb wrote native players and open-sourced them as Lottie in February 2017.
- principle: Let the motion designer's file be what ships, not a reference video that an engineer has to copy.

### dotLottie and LottieFiles Motion System · LottieFiles · 2023–2026 · Malaysia/USA
- see: https://www.youtube.com/watch?v=x8UtGj-mdnE · kind: youtube · embed: x8UtGj-mdnE
- title: What is dotLottie? Everything you need to know about this Lottie file format
- also: https://www.youtube.com/watch?v=e80g69c8974 (Introducing Motion System: Bring motion to your design system, 17 June 2026) · https://dotlottie.io/
- moves: dotLottie packs several animations, themes and state machines into one compressed file. Motion System packs easing curves and presets into a shareable library.
- how: an open container format plus Lottie Creator. Motion Tokens (Feb 2026) let code change text, colour and transforms at runtime.
- principle: Ship motion as a versioned asset package with themes, not as one-off JSON files.

### Duolingo characters in Rive · Duolingo · 2022–2023 · USA
- see: https://www.youtube.com/watch?v=fgOqvyPif3g · kind: youtube · embed: fgOqvyPif3g
- title: How we animate the Duolingo world - The innovative tech behind our characters
- also: https://blog.duolingo.com/world-character-visemes/
- moves: Lily and the other World Characters blink, idle, react and lip-sync to the audio. Each character has 20+ mouth shapes (visemes) chosen by speech timing data, layered over separate pose states.
- how: Rive state machines (blog, 10 Nov 2022, Jasmine Vahidsafa). The app sets inputs and the file decides which animation to blend. Shown at Duocon 2023.
- principle: Build the character as a state machine the app controls through inputs, not as a list of clips.

### Rive state machines in production · Rive · 2021– · USA
- see: https://www.youtube.com/watch?v=7Vb1LosMzwk · kind: youtube · embed: 7Vb1LosMzwk
- title: Rive 101 - State Machine Layers
- moves: Layers of states (idle, hover, pressed, success) run in parallel and blend, driven by boolean, number and trigger inputs.
- how: the Rive editor exports a .riv file, and runtimes for web, iOS, Android, Flutter and game engines read the inputs. Hernan Torrisi, who created Bodymovin, later joined Rive.
- principle: The handoff is a list of inputs (states and triggers), not a timeline.

### Jitter (web motion tool for UI) · Jitter · 2021– · France
- see: https://www.youtube.com/watch?v=xAS11m1tFIk · kind: youtube · embed: xAS11m1tFIk
- title: Jitter. A SUPER FAST UI/UX Animation Tool!
- also: https://jitter.video/
- moves: Figma frames are imported and animated on a simple timeline (move, scale, fade, morph), then exported to video, GIF or Lottie.
- how: browser tool with a Figma import plugin.
- principle: Motion handoff improves when a designer can make the real animation in minutes.

### GitLab Pajamas motion · GitLab · 2020s · remote/USA
- see: https://design.gitlab.com/product-foundations/motion · kind: page (spec, no playback; the page's own video is still a TODO) · embed: none
- title: Animation fundamentals | Pajamas Design System
- also: https://www.youtube.com/watch?v=4GWqJEfzvmg (skeleton pulse behaviour in context)
- moves: Nothing plays. The rules: 100 ms list-item hover and focus, 200 ms hover and focus on interactive elements, 500 ms action feedback, 600 ms position changes. `$gl-easing-out-cubic` = `cubic-bezier(0.22, 0.61, 0.36, 1)`. Skeletons pulse with a linear 1 s timing.
- how: SCSS tokens, with `prefers-reduced-motion` required.
- principle: Four durations, each tied to a kind of event, and one ease-out curve are enough for a whole product.

### Baemin Motion System 2.0 (springs and motion tokens) · Woowa Brothers (배달의민족) · 2025 · South Korea
- see: https://www.youtube.com/watch?v=DX3GBKycgJM · kind: youtube · embed: DX3GBKycgJM
- title: 배민 모션시스템 二.O: ≪春의 호흡≫ 제 1형 Spring 주무르기 #우아콘2025 #우아한형제들
- moves: A WOOWACON 2025 talk by UX engineer 허준 (Heo Jun). It shows physics-based springs replacing fixed durations in the Baemin delivery app, with on-screen demos of spring parameters.
- how: why springs had been hard to adopt, how the team fixed that, and how they built a motion-token system that is easier to use (from the session description).
- principle: Springs only reach production when they are wrapped in a few named tokens that designers and developers share.

### Compositor-only properties · web.dev / Chrome (Paul Lewis; Kayce Basques & Rachel Andrew) · 2015 / 2020 · USA/UK
- see: https://web.dev/articles/animations-guide · kind: page (CodePen before/after demos linked) · embed: none
- title: How to create high-performance CSS animations
- also: https://web.dev/articles/stick-to-compositor-only-properties-and-manage-layer-count
- moves: The demos compare a box moved with `top/left` (50% of frames dropped) to one moved with `transform` (1% dropped). Lewis gives a compositing budget of about 4–5 ms during scroll and transitions.
- how: animate only `transform` and `opacity`. Use `will-change: transform` sparingly, add it just before the change and remove it after, and never use `*`, which causes "layer explosion".
- principle: Animate only position, scale, rotation and opacity. Anything that triggers layout belongs in a cut, not a tween.

### Reduced motion: vestibular safety · Val Head, A List Apart · 2015 (upd. 2020) · USA
- see: https://alistapart.com/article/designing-safer-web-animation-for-motion-sensitivity/ · kind: page (essay, no playback; links out to examples) · embed: none
- title: Designing Safer Web Animation For Motion Sensitivity – A List Apart
- also: https://developer.apple.com/design/human-interface-guidelines/motion (Apple HIG: "Make motion optional", "Let people cancel motion")
- moves: Nothing plays. It lists triggers: large movement relative to the screen, parallax and scrolljacking that don't match scroll speed, and zooms that cover a large virtual distance (iOS 7). Opacity, colour and blur changes are "unlikely to be problematic".
- how: `prefers-reduced-motion` and OS settings. Apple says to avoid motion on frequent interactions and to back motion up with haptics or audio.
- principle: Under reduced motion, replace travel with crossfades. Keep the information and drop the distance.

### Nubank in-app illustration and motion system (Rive) · illo for Nubank · c.2025 · Brazil
- see: https://illo.tv/nubank-illustration-system · kind: page (autoplay MP4s: new card, deposit, card limit, "bill has been paid" icons) · embed: none
- title: Nubank Illustration system (illo)
- moves: Small in-app illustrations (coins, cards, icons) use layered transparency and minimal UI to suggest depth, and loop or play once on events like a deposit or a paid bill.
- how: every in-app animation was built in Rive so it plugs straight into the app. Nubank job postings ask for Rive and CSS, and for motion that respects `prefers-reduced-motion`.
- principle: Give the brand one material quality (here, transparency) and let every small animation show it.

## Beyond English

### HarmonyOS NEXT motion · Huawei · 2024 · China
- see: https://www.youtube.com/watch?v=5sg-bbpza1w · kind: youtube · embed: 5sg-bbpza1w
- title: 「花生」HarmonyOS NEXT显微镜级观察：极致流畅全新动画，从零做起真挺好～
- also: https://developer.huawei.com/consumer/en/design/ (HarmonyOS NEXT Design, official; motion section rendered client-side)
- moves: A close, frame-by-frame review (Chinese) of HarmonyOS NEXT's new animations. App icons open into windows and close back into their icons, and lists and cards move continuously.
- how: ArkUI curves: standard Bézier plus physical `springMotion` / `responsiveSpringMotion` (the latter for dragging). Third-party guides summarise Huawei's principles as natural, fluid and meaningful (自然、流畅、有意义), not verified on an official page.
- principle: Use one spring for following the finger and another for settling on its own, and never mix them up.

### ColorOS 15 · OPPO · 2024 · China
- see: https://www.youtube.com/watch?v=nu2jtnRLuJ8 · kind: youtube · embed: nu2jtnRLuJ8
- title: OPPO ColorOS 15 | Smart and Smooth
- moves: Launch film for ColorOS 15 (20 Nov 2024), tagline "Smarter. Smoother. Superior.": icons, windows and the home screen move continuously, and smoothness is the selling point.
- how: unknown (OPPO's "Luminous Rendering Engine" is marketing language and wasn't checked here).
- principle: In crowded Android markets, smoothness is how a brand stands apart. Test motion under load, not one animation at a time.

### OriginOS 7 · vivo · 2026 · China
- see: https://www.youtube.com/watch?v=FAlYeoXdR40 · kind: youtube · embed: FAlYeoXdR40
- title: OriginOS 7: Experience Origin Design Your Way
- moves: The official film (29 Sept 2026) shows "light & shadow aesthetics": light and shadow sliding across the home screen and notifications, and panels that react to touch.
- how: unknown.
- principle: Light can move instead of objects: shifting a highlight costs less attention than moving a panel.

### Toss: "Interaction, moving instinct" · Toss (Viva Republica) · 2021 · South Korea
- see: https://www.youtube.com/watch?v=FAaWMY3gLbI · kind: youtube · embed: FAaWMY3gLbI
- title: 토스ㅣSimplicity 21 - 인터랙션, 본능을 움직이다
- moves: Interaction designer 김지혜 (Kim Ji-hye) presents interactions in the Toss finance app meant to reach "deep into the user's perception and move instinct", and the product problems they solved (from the session description; watch for the specific screens).
- how: talk at Toss's Simplicity 21 conference. (Toss's motion chapter is already in the gallery; this is the in-app case.)
- principle: In a money app, motion should make the user certain of what happened, not excited about it.

### Klarna "smoooth" app · Klarna · 2019 · Sweden
- see: https://www.youtube.com/watch?v=r0eDBI7ll9Q · kind: youtube · embed: r0eDBI7ll9Q
- title: The smoooth Klarna app
- moves: The app film turns the brand word "smoooth" into UI: payment cards slide, split into instalments ("slice it") and settle, and the reminder and chat screens open with soft transitions.
- how: unknown (Klarna engineering talks describe a React Native app; see "Building Universal Apps at Scale" on YouTube, not verified as motion-specific).
- principle: If the brand has a word, make the transitions do what the word says.

## Search terms that worked
- Searching YouTube's own results page (scraped with curl) worked far better than WebSearch for finding video ids. These queries hit: "Meet Liquid Glass WWDC25", "Arc browser boosts", "Things 3 magic plus button", "Duolingo Rive character animation", "Lottie Airbnb Salih Abdul-Karim", "WWDC23 Design dynamic Live Activities", "Material 3 Expressive Google I/O 2025 motion", "Tokens Studio motion tokens" (which found LottieFiles Motion Tokens), "Mercari design system motion" (which found LottieFiles Motion System), "Discord Nitro animation super reactions", "Arc browser little arc peek".
- Korean "배민 앱 모션" found the Baemin Motion System 2.0 talk at once. "Toss 모션 인터랙션" found Simplicity 21.
- "HarmonyOS NEXT 动效 设计" found good Chinese-language reviews (English "HarmonyOS motion design" returned only generic motion-design videos).
- "Robinhood removes confetti animation 2021 Massachusetts" (WebSearch) gave the dated CNBC source.
- Fetching design-system and company pages directly (benji.org, illo.tv, telegram.org/blog, design.gitlab.com, designtokens.org, web.dev, Apple HIG as `.md`) was more reliable than searching.
- Apple HIG pages render client-side, but adding `.md` to the URL returns the full text.

## Dead ends
- Twitter's 2016 heart as "Lottie's origin": no source links them. Lottie came from Bodymovin (Hernan Torrisi, 2015) and Airbnb (open-sourced Feb 2017). The "Twitter Heart" video by Sosolimited is a data sculpture for the like-button rebrand, not the in-app animation. LottieFiles' "twitter heart" files are community remakes. Dropped.
- Instagram heart: no official or design-team video found, only tutorials. Dropped.
- Airbnb 2023 app motion: Airbnb's 2023 release video covers host features, and airbnb.design/introducing-lottie/ now returns 404. Airbnb is covered through Lottie instead.
- Stripe Dashboard, Notion, Headspace, Pinterest, Google Photos, Cursor/VS Code, Framer canvas: nothing found from the company that shows the in-product motion. Restraint is easy to claim and hard to film.
- Shopify Polaris motion: polaris.shopify.com/design/motion now redirects to a "Polaris references" shell with no motion content.
- Wise (wise.design/foundations/motion) returns 404. SAP Fiori animation page returns 403. PatternFly motion URL returns 404.
- LINE Design System (designsystem.line.me) and Mercado Libre Andes (andes.mercadolibre.com) are live but show no public motion chapter. Mercari's DevDojo design-system talks are not about motion. Nothing found for PayPay, Cookpad, Kakao, Naver, Rakuten.
- No public motion specs found for Nubank (NuDS), iFood ("Pomodoro" not confirmed), Itaú, PicPay, Inter, Rappi, BBVA, Revolut, N26, Zalando, Monzo, Spotify Encore, or "Globo Design System". The Itaú rebrand film (2023) is about the brand, not the app.
- WeChat restraint, Alipay and Douyin "glitch" UI: no official motion page or video found. Ant Design's motion spec is already in the gallery.
- One UI 7: the most-viewed "official animation" video is a re-upload of a deleted leak (Ice Universe). Samsung's regional channel film is used instead.
- "Morphing button to loader": only tutorials found, no named product case. Skipped.
- Benji Taylor's Family: no video on YouTube. The demos live only on benji.org.
- Material 3 motion pages (m3.material.io) render client-side, so the spring values couldn't be quoted.

## Patterns
- Product motion has moved from easing curves to springs: Apple since iOS 7 and its 2018 fluid-interfaces session, Material 3 Expressive (2025), HarmonyOS `springMotion`, and Baemin's Motion System 2.0. The reason is that a spring can be interrupted mid-gesture and keep its velocity, and a timed curve can't.
- Motion that became identity is almost always tied to one place and one object: the Dynamic Island pill, the Things "+", Telegram's send-to-bubble, Gmail's undo toast, Slack's reaction pill. The product owns one gesture, not a style.
- How loud a motion is follows how often it happens (Family states this outright, and Spotify's yearly Wrapped and iMessage's opt-in screen effects follow it): frequent actions get small motion, rare ones get the show. Robinhood is the cautionary tale: celebrating an action endorses it.
- Restrained products (Raycast, Linear, Superhuman, Warp, Craft) don't skip motion. They keep it under the threshold of waiting, so speed becomes the brand. Their main moving part is a highlight or a list closing up.
- Motion now ships as data: W3C duration, cubicBezier and transition tokens; GitLab's four durations and one curve; LottieFiles Motion Tokens and Motion System; Rive state-machine inputs. The handoff has gone from a reference video to a file the runtime reads.
- Character and illustration motion has moved from Lottie (timelines) to Rive (state machines with inputs): Duolingo's 20+ visemes per character, Nubank's in-app illustration system.
- Performance and accessibility rules are the same everywhere: animate only transform and opacity; use `will-change` only briefly; honour `prefers-reduced-motion` (Number Flow defaults to it, GitLab requires it); under reduced motion, crossfade instead of travel.
- Outside the English-language web, phone makers (Huawei, OPPO, vivo, Samsung) sell smoothness itself as a brand promise in launch films. App teams (Baemin, Toss) explain their motion in conference talks rather than in public guideline pages.
