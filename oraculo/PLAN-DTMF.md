# DtMF · Debi tirar mas fotos

**What is this thing?** A shutter on the iPhone that opens on an agent: one button, a photo, and it is already in the session Edson picked, in the format the model reads best. The phone keeps nothing.

**Status 2026-10-23 08:10: built as route C**, the live camera in the page, on Edson's drawing of the same morning: `studio/dtmf/` (README there), https://edsons-macbook-pro.local:8881, the certificate's door on :8882. Hold the shutter = a clip (frames + contact sheet + mp4, no audio), added the same morning. The plan below stays as the record of the choice. Sigil: *integrity* #556634 from the Alchemy set, **without the dot in the middle, the two circles only** (the same glyph with its dot is cravado's; the hollow one is DtMF's).

## The experience, as asked

1. Tap the icon on the iPhone's Home Screen.
2. The camera is open, with one shutter, and the agent's name in a selection box at the top (the last one used, already selected).
3. Take the picture. It goes, by itself, to that agent.
4. The phone does not store the photo. The agent receives a JPEG already sized and oriented for the model.

Everything below is measured against those four lines.

## What exists already (nothing to invent on the Mac side)

- **The send path.** Rabisco already does "a picture to a session by name": `studio/rascunho/server.py` lists the running sessions (`GET /sessions`, from `~/.claude/sessions/*.json`), saves the file in `inbox/<name>/`, posts one line into the session's inbox socket, and watches the transcript to mark it *seen*. DtMF is the same send with a camera as the source. The code to reuse: `list_sessions`, `resolve_session`, `post_line`, `watch_seen`.
- **The wall.** Oraculo serves every tool to the phone at `http://edsons-macbook-pro.local:<port>` and adds any page to the Home Screen with its sigil (`icon-180.png`, manifest, Apple meta tags).
- **Image tools on the Mac.** No Pillow, no ImageMagick. `sips` (built into macOS) converts HEIC to JPEG, resizes (`-Z 2576`) and deletes properties. Enough for a backstop; the real optimisation happens on the phone.
- **Xcode 26.3** is installed (for the native route). **Tailscale is not** (for the away-from-home route).

## What the model wants (checked 2026-10-23, platform.claude.com/docs/build-with-claude/vision)

- Formats: **JPEG, PNG, GIF, WebP only. HEIC is not accepted**, and an iPhone shoots HEIC by default. Conversion is mandatory somewhere.
- Resolution: Claude 4.7 and later (the models our sessions run) take up to **2,576 px on the long edge** (4,784 visual tokens); older models 1,568 px. Anything larger is downscaled server-side anyway. **Target: long edge 2,576 px, JPEG quality ~85, about 0.6 to 1 MB.** For a quick look a 1,568 px image costs a third of the tokens; the choice can be a setting on the page.
- Orientation: the model reads pixels, not EXIF. A portrait photo must be rotated into its pixels before it leaves the phone. Metadata (GPS included) is not read by the model and should be stripped: it is not needed and it lands in Dropbox otherwise.
- Max 10 MB per image; irrelevant after resizing.

## Four ways to do it

### A · A page of Oraculo's on the Home Screen, camera through the file input · **the v1**

A small web page (jeitinho, *instrument* kind, iPhone-sized) served by a `dtmf` entry in `tools.json`. The picker at the top lists the sessions from rabisco's `/sessions` and remembers the last choice. The one button is a `<label>` for `<input type="file" accept="image/*" capture="environment">`: on iOS that opens the camera directly, not the photo library. On `change`, the page draws the photo on a canvas at 2,576 px long edge (Safari applies the EXIF orientation while drawing, so the pixels come out upright), exports a JPEG at 0.85 (no metadata survives a canvas export), and `POST`s it with the session name. The Mac saves it in `inbox/<session>/dtmf-<stamp>.jpg`, runs `sips` only if what arrived is not a JPEG, and posts the line to the session.

- **Taps:** icon → button → shutter → *Use Photo*. iOS always shows *Retake / Use Photo* after the shutter in this mode; that one extra tap cannot be removed on this route.
- **Storage on the phone:** a photo taken through the file input is handed to the page and is **not written to the camera roll** (the W3C capture spec leaves it to the browser; iOS has never saved these, per the only reports found, which are old: **test it on iOS 26 first**, see T1).
- **Works over plain HTTP** on the studio Wi-Fi, so it works today on the wall's address. No certificate.
- **Risk:** home-screen (standalone) web apps have a history of file-input and camera bugs on iOS. If standalone misbehaves, the fallback is a Safari bookmark on the Home Screen (same icon, a Safari bar on top). T2 checks.
- **Effort:** one evening. One page, one `server.py` of ~120 lines that imports rabisco's functions, one `tools.json` entry, one sigil.

### B · An iOS Shortcut · the v0, no code at all

A Shortcut named DtMF on the Home Screen with the sigil as its icon (Shortcuts accepts any image): **Take Photo** (camera opens at once; the result is an image in memory, **not saved** unless a *Save to Photo Album* action is added) → **Resize Image** to 2,576 → **Convert Image** to JPEG, *preserve metadata* off → **Get Contents of URL**, `POST` to the Mac with the session name. The picker is a **Choose from List** fed by `GET /sessions`, shown before the camera; "remember the last one" is a small file the Shortcut reads and writes in iCloud Drive.

- **Taps:** icon → (list) → shutter → *Use Photo*. Same count as A, and the camera opens faster because there is no page to load.
- **Can also run from the Action Button, Back Tap, or a Lock Screen widget**: that is the true one-button version, and no route below can match it.
- **Can work away from home** the day Tailscale (or any VPN to the Mac) exists; nothing in the Shortcut changes but the host.
- **Weakness:** the picker is a system list, not "a selection box at the top of the camera"; Shortcuts cannot draw that. And it is configuration living in Edson's phone, not a file in the studio (export it as a `.shortcut` into `studio/dtmf/` for the record).
- **Zero Mac code if it posts to rabisco's `/send` as a PNG**, since that endpoint only checks the PNG signature: the agent would read "New rabisco from the iPad". Good enough to feel the loop in ten minutes; the proper endpoint comes with A.

### C · The page with a live camera inside it (getUserMedia) · the v2, the exact experience

Same page as A, but the camera is a `<video>` inside the page: the agent picker sits literally on top of the viewfinder, the shutter is ours, the frame is grabbed from the stream, and there is **no *Use Photo* step**: icon → shutter, done. That is the experience as written.

- **Needs HTTPS.** `getUserMedia` only runs in a secure context, and `http://edsons-macbook-pro.local` is not one. Two ways to get it:
  - **Tailscale** on the Mac and the phone: `tailscale cert` gives a real Let's Encrypt certificate for `<mac>.<tailnet>.ts.net`, trusted by iOS with no profile, and the phone reaches the Mac **from anywhere**, not only the studio Wi-Fi. The machine name goes on a public certificate log (the docs say so); name it plainly.
  - **mkcert** on the Mac and its root certificate installed on the phone as a profile (Settings › General › VPN & Device Management, then Certificate Trust Settings). Wi-Fi only; no third party; a profile to install once.
- **Resolution:** a camera stream is limited to video frames (1080p or 4K depending on constraints), lower than a still from the file input but above the model's 2,576 px after the usual 4K. Fine for an agent.
- **Risk:** the same standalone-mode camera bugs as A, reported in 2024 on WebKit's tracker, still open. Test in Safari first.
- **Effort:** A plus a day for the certificate and the viewfinder.

### D · A native iOS app (SwiftUI + AVFoundation) · the v3, if the web page feels wrong

The real app: AVFoundation camera, our shutter, the picker on top, Bonjour to find the Mac (no address to type), `URLSession` to post. The photo lives only in memory. Full control of the feel, haptics, the Action Button.

- **Costs:** Xcode (installed), an Apple ID in Xcode. With a **free** account the app re-signs every **7 days** (plug in, Run from Xcode again; wireless debugging makes it a tap); with the **$99/year** account it lasts a year and can ship through TestFlight. iOS will ask *Local Network* permission once.
- **Effort:** a weekend for the first build, then upkeep with each iOS release.
- **Verdict:** only if A or C disappoints in the hand. The web page gets the Home Screen icon, the standalone window and the same photo; what it lacks is the Action Button, which B has.

### Rejected

- **Telegram, iMessage, e-mail to a bot the Mac polls:** two apps, a message box, the photo stored in the chat, and a third party in the loop.
- **Continuity Camera:** the Mac pulls a photo from the iPhone, but the action starts on the Mac.
- **AirDrop to a folder:** three sheets of taps and the file lands in Downloads.

## Recommendation

**B this week (ten minutes, no code, nothing new in the studio), A when the prototype is done, C the day Tailscale arrives.** B teaches what the loop feels like and gives the Action Button; A is the studio tool with its sigil on the wall; C is the exact experience and the one that works from outside. D stays on the shelf.

## The Mac side, one design for all routes

```
studio/dtmf/                 the tool (name: DtMF; port 8881, free as of 2026-10-23)
  README.md                  what is this thing, the four lines, the tests
  server.py                  stdlib. GET / (the page) · GET /sessions (rabisco's list, re-served)
                             · POST /photo  (X-Session, X-Note; body = image) · GET /sends
  index.html                 the page (route A; route C later behind the same POST)
  inbox/<session>/dtmf-<stamp>.jpg
  icon-180.png · manifest.webmanifest · studio.css (transmute sync)
```

`POST /photo`: save the body; if it is not a JPEG (`FF D8` magic) or its long edge is over 2,576, run `sips -s format jpeg -Z 2576 -s formatOptions 85 in --out out.jpg` and keep the result; delete every property `sips` knows (`-d` for each of the GPS and maker keys, or simply re-encode, which drops most). Then exactly what rabisco does: resolve the session, post the line ("New photo from the iPhone (DtMF): `<path>`. Read it." plus the reply hint), start the *seen* watcher, log the send. Import those four functions from `../rascunho/server.py` rather than copying them: it is importable (its `main()` is guarded), and a change there reaches both tools.

Whether the phone optimises (A, B) or not, the endpoint ends in the same file: **JPEG, long edge ≤ 2,576, upright, no metadata.** That is the contract the agent can trust.

## Tests before the first line of code (the gates)

| # | Question | How | Pass |
|---|---|---|---|
| T1 | Does a photo taken through `<input capture>` land in Photos on iOS 26? | A one-line test page on the wall; shoot; open Photos | nothing new in Photos |
| T2 | Does the file input open the camera from a Home Screen (standalone) page? | Same page, added to the Home Screen | camera opens, photo arrives |
| T3 | Is a portrait photo upright after the canvas export? | Shoot in portrait; open the JPEG on the Mac | upright, EXIF gone |
| T4 | Size and time on the studio Wi-Fi | 2,576 px, q 0.85 | under 1 MB, under 2 s |
| T5 | Does the session see it? | Post through rabisco's line; watch the transcript | *seen* within a few seconds, the agent describes the photo |
| T6 (B only) | Does Shortcuts' *Take Photo* leave anything in Photos? | Run the Shortcut without *Save to Photo Album* | nothing new in Photos |

T1 and T2 decide between A and C's fallback; nothing else is worth building before they pass.

## Questions, 2026-10-23

**AirDrop.** Neither a web page nor a native app can send by AirDrop on its own: it is a system feature that only opens through the share sheet (Web Share API on a page, `UIActivityViewController` in an app), so it always costs the Share tap, the Mac tap, an Accept on the Mac and a file in Downloads. **Local network** is the silent way, and every route here uses it: the page posts to the wall's address; a native app would find the Mac by Bonjour, no address typed.

**Internet fallback.** With **Tailscale** on both the Mac and the phone, the same address works in the studio and away, so the fallback is automatic for the page and the app alike. Without Tailscale, an app (or a Shortcut) can upload the JPEG into our inbox folder in **Dropbox** (`studio/dtmf/inbox/<session>/`), and the Mac's server, watching the folder, posts it to the session a few seconds later. Fast path on Wi-Fi, Dropbox when away.

**Against the manual way** (Camera, Share, AirDrop, Accept on the Mac, drag from Downloads into the session: about seven taps, a Mac action, a HEIC left in the camera roll and a full-size file in Downloads): B is three taps plus the list, A four, C two, D two or one with the Action Button, all with nothing on the Mac and nothing in the camera roll.

**Signing, in plain words.** iOS launches only apps signed by an Apple developer identity with a *provisioning profile* that lists the phone. Nothing public is involved: Xcode's Run button builds, signs and installs the app on Edson's own phone, no App Store, no review. With a **free Apple ID** (a Personal Team in Xcode) the profile lasts **7 days**; on day 8 the icon stays but the app will not open until it is Run from Xcode again (cable or wireless debugging; data on the phone survives; three such apps at a time). With the **paid program** (99 USD/year) the profile lasts a year and TestFlight installs from a link without Xcode. The page and the Shortcut need no signing at all, which is why D is last.

## Decisions for Edson

- **Wi-Fi only, or from anywhere?** Anywhere means Tailscale on the Mac and the phone (free for one person) and route C's certificate for free with it.
- **How long does the Mac keep the photos?** The agent needs the file when it reads it; after that `inbox/` is a record. Proposal: keep 30 days, then a sweep (like rabisco's sheets).
- **One tool or a feature of rabisco?** The send is rabisco's; the camera is not. Proposal: its own name and sigil on the wall, its server importing rabisco's send. (He named it; that answers it.)
- **Native app, free or paid account**, only if D ever comes.

## Phases

0. **Now:** nothing is built. This plan, the sigil reserved in `icons/README.md` (*integrity*, hollow), the name in the Next list.
1. **v0, Shortcut (B):** ten minutes on the phone, posting to rabisco's `/send` as PNG. Export the `.shortcut` into `studio/dtmf/` for the record. Run T6 and T5.
2. **v1, the page (A):** after the prototype. T1 to T5 first; then `studio/dtmf/` as above, `tools.json` entry, sigil, a row in `studio/README.md`, augury. The Shortcut switches its URL to `/photo`.
3. **v2, live camera (C):** when Tailscale is on the Mac. Certificate, viewfinder, picker over the camera, no *Use Photo*.
4. **v3, native (D):** only on evidence from the hand.

## Sources

- Claude vision: formats, tiers, 2,576 px, tokens, metadata not read — platform.claude.com/docs/en/build-with-claude/vision (read 2026-10-23)
- Media capture and saving left to the browser; iOS not saving file-input captures (old, to re-test) — lists.w3.org/Archives/Public/public-device-apis/2014Oct/0023.html
- getUserMedia in home-screen web apps: fixed once (bugs.webkit.org 185448), 2024 reports still open (273938, 282327)
- Shortcuts *Take Photo* needs *Save to Photo Album* to reach Photos — matthewcassinelli.com, appleinsider.com (iOS 17 camera actions)
- Tailscale HTTPS certificates (`tailscale cert`, Let's Encrypt, public log note) — tailscale.com/kb/1153/enabling-https
- Free Apple ID signing: 7-day expiry, re-run from Xcode — 9to5mac.com (2016), developer.apple.com/forums/thread/71283
