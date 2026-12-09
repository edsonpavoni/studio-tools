# DtMF · *Debi tirar mas fotos*

**A shutter on your phone that opens on an AI agent.** Open a web page on the iPhone, tap anywhere along the right edge, and the photo is already inside the [Claude Code](https://claude.com/claude-code) session you named, as a JPEG the model reads well. Hold instead and it is a short clip, sent as a contact sheet and frames the model can read. The phone keeps nothing.

<p>
<img src="docs/shot-idle.png" width="240" alt="The camera fills the screen; the session name sits bottom left, the shutter bottom right">
<img src="docs/shot-sessions.png" width="240" alt="Tapping the name lists the running sessions, white over the picture">
</p>

*Interface renders from the real page with a stand-in camera and a made-up session list.*

## What it is for

You are working with an agent on something physical: a circuit board, a sculpture, a wall, a page of notes, a broken part. You want it to *see* the thing, now, without AirDrop, a cable, a share sheet, or picking a file. DtMF is the shortest path from "I am looking at it" to "the session has it": one page, one tap, one named session.

It was built for one hand: the whole right column of the screen is the shutter, so you can shoot while holding something with the other hand, with a thumb that cannot reach the bottom corner.

## How it works

```
iPhone Safari / Home Screen app            your Mac
┌──────────────────────────┐   HTTPS    ┌──────────────────────────────┐
│ live camera (getUserMedia)│ ─────────▶ │ server.py (Python stdlib)    │
│ tap = JPEG ≤ 2576 px      │  /photo    │  ├ writes inbox/<session>/…  │
│ hold = frames + sheet+mp4 │  /clip     │  └ one line into the session │
└──────────────────────────┘            │     inbox socket → the agent │
                                         └──────────────────────────────┘
```

- **The page** (`index.html`, no build step, no dependencies) opens the phone's back camera, grabs frames from the live stream on a canvas, and POSTs them. Photos are JPEG, long edge ≤ 2,576 px (the largest size Claude keeps), quality 0.85, upright, no metadata.
- **The server** (`server.py`, pure standard library) saves each send under `inbox/<session>/`, then writes one line into that Claude Code session's inbox socket: *"New photo from the iPhone (DtMF): <path>. Read it to see it."* The agent reads the file like any other.
- **Which session:** the bar lists the running, *named* Claude Code sessions. The choice is remembered on the phone and on the Mac, so Safari, the Home Screen app and a second phone all open on the same agent.
- **Seen:** the server watches the session's transcript; when the agent reads the file, the landing circle fills and the bar says *seen*.

## Using it

| Gesture | Result |
|---|---|
| Tap the right edge (or the shutter drawn in it) | A photo. A dot leaves the shutter, crosses the bar and lands in the circle by the session name; green = the session has it. |
| Hold the right edge | A clip, up to 60 s, no audio. Rings turn blue and a clock counts; release to send. |
| Tap the session name | The running sessions, bottom up (scrolls if there are many). Tap one. |
| Tap the rest of the viewfinder | Next camera. |

Under the name a word says the state: *not connected* (red), *<name> not running* (yellow), *pick a session*, or the size of the last send.

### What the agent receives

- **Photo:** `inbox/<session>/dtmf-<stamp>-<4 hex>.jpg`.
- **Clip:** `inbox/<session>/dtmf-<stamp>-<4 hex>-clip/` with `sheet.jpg` (a contact sheet, every chosen frame with its time burnt in; the agent reads this first), up to 12 frames `f01-0.0s.jpg …`, `clip.mp4` when the phone can record one, and `meta.json`. More frames: `ffmpeg -i clip.mp4 -vf fps=2,scale=1568:-1 more-%02d.jpg`.

## The library

`inbox/` is the working copy an agent reads. Every send is also copied onto a keeping shelf, named by the day:

```
library/2026/2026-10-23/083903_dtmf_eece.jpg     the photo
library/2026/2026-10-23/083903_dtmf_eece.json    its sidecar: description, project, tags (the source of truth)
library/2026/2026-10-23/084120_dtmf_a1b2-clip/   a clip, as sent; its meta.json is the sidecar
library/index.jsonl                              one line per send, rebuilt from the sidecars (safe to delete)
```

The line DtMF sends to the session asks it, after it has read the picture and answered, to file one neutral archive line with `describe.py <id> "…" --project P --tags a,b`. The session already has the context, so the description costs almost nothing. Sends no session described get one later from `python3 library.py sweep` (a headless Claude reads the picture with the session's name, the note and earlier descriptions as context). `python3 library.py migrate --apply` copies everything already in the inbox onto the shelf; `undescribed`, `reindex` and `show <id>` are the rest. The shelf is private data and is git-ignored.

**The gallery** is at `https://<your-mac>.local:8881/library/`: every send newest first, by the day, with its line under it. Search by what it shows, filter by session, project or tag, open one (a clip plays), correct its line, hand a picture back to any running session, or tick several and *copy to a folder* (`library/selections/<stamp>_<name>/` with a `manifest.json`) to cut a video or build a document from. It only reaches the shelf through its own API (paths resolved under `library/`, pictures and videos only, nothing hidden); raw `/library/*` URLs are refused.

**From a session:** `python3 library.py search "words" [--project P --session S --since D --kind clip --json]`, `export <ids> --name N`, `show <id>`; the `/library` command in the studio's Claude Code setup teaches a session to use them (and to look at the picture before trusting a line).

**Backfilling:** `python3 library.py sweep --older-than 0 --limit 0` describes every send still without a line, one worker per session in time order, so each line can use the ones before it as context. The headless Claude gets one tool (Read, on the shelf), no hooks, no MCP, no user settings; its reply is validated before it is written. The picture's own text and the notes are treated as data.

## Setup

**Requirements:** a Mac (the server finds sessions and writes to their inbox sockets through [`../rascunho/server.py`](../rascunho), which lives in this repository: keep the two folders side by side), Python 3.9+, Claude Code sessions running with names, an iPhone on the same Wi-Fi, and [mkcert](https://github.com/FiloSottile/mkcert).

The phone's live camera only runs on a secure origin, so the Mac serves HTTPS with its own certificate:

```bash
cd studio/dtmf
mkdir -p certs
mkcert -cert-file certs/cert.pem -key-file certs/key.pem "$(scutil --get LocalHostName).local" localhost 127.0.0.1
cp "$(mkcert -CAROOT)/rootCA.pem" certs/rootCA.pem
python3 server.py            # :8881 the page (HTTPS) · :8882 the "door" (HTTP)
```

On the phone, open `http://<your-mac>.local:8882/` (the door) once: it walks through installing and trusting the certificate (Settings › Profile Downloaded › Install, then Settings › General › About › Certificate Trust Settings). Then open `https://<your-mac>.local:8881/`, allow the camera, and Share › **Add to Home Screen**.

Without certificates the server falls back to plain HTTP and the page says the camera needs the secure address.

## Files

| File | What |
|---|---|
| `index.html` | The whole page: camera, bar, sends, clip builder. |
| `server.py` | HTTPS on 8881 (page + API), HTTP door on 8882. API: `GET /sessions`, `POST /photo`, `POST /clip`, `GET /sends`, `GET·POST /last`, `GET /ca.pem`. |
| `setup.html` | The door: the certificate steps for the phone. |
| `studio.css` · `motion.js` | Generated copies of the [jeitinho](#design) design tokens and motion gestures. Do not edit. |
| `docs/` | The README's pictures. |
| `library.py` · `describe.py` | The shelf, search/export, the sweep, and the describe command (see *The library*). |
| `gallery.py` · `library.html` | The gallery page and its API (`/library/`). |
| `inbox/` · `library/` · `certs/` | Created at run time. **Never committed** (see `.gitignore` in the parent folder): your photos and clips, and the private key. |

## Security notes

- Everything stays on your network: nothing is sent to a cloud service, nothing is stored on the phone.
- The server refuses to serve `inbox/`, `certs/`, `*.py` and anything outside its folder (paths are resolved the way the file server resolves them, so `..` tricks fail). The TLS handshake runs per connection with a timeout, so one silent connection cannot freeze the port.
- The API has **no authentication**: anyone on your Wi-Fi who can reach the port can list your session names and post an image into a session. Run it on a network you trust, not on a shared or public one. The private key (`certs/key.pem`) never leaves the Mac; only the root certificate is served, as `/ca.pem`.
- Uploads are size-capped (24 MB per photo, 48 MB per clip); the server re-encodes anything that is not already a JPEG of the right size.

## Known edges

- iOS sometimes refuses the camera to a page opened from the Home Screen icon (an open WebKit bug); the page says so. Open the same address in Safari.
- iOS stops the camera stream when the page goes to the background; the page reopens it when you return.
- Frames are grabbed from the video stream (up to 4K if the phone allows it), not from the still-photo pipeline: fine for an agent, not for a print.
- No haptics: Safari on iOS has no vibration API. The landing circle's small bounce is the confirmation.

## Design

An *instrument* in [jeitinho](../), the studio's design system: true black, one serif for names, mono for values, four sizes, hue code (blue = working, green = done, yellow = look, red = stop). Over a live picture the text is white with a soft shadow, not grey: grey disappears on bright scenes. Motion follows the studio register, with one element, the **iris**: the shutter's outer ring closes to the inner one in 120 ms and reopens over 480 ms, the breath of a real shutter. The glyph is *integrity* from the Alchemy set by chinnan (The Noun Project).

## License

MIT, see `LICENSE`. © 2026 Edson Pavoni.
