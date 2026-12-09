Approved: the line, smooth fill (Edson, 2026-10-23). Implemented on the real page.

# forno · motion study

*Revised 2026-10-23 after Edson's review: the one element is the line (raio's hairline, lit while heating).*

**What is this thing?** A notice on the oven door: what the P2S is printing now, what goes in next, whether anything is wrong with it. This is a copy of the board with jeitinho's motion. The real page (`studio/equipment/tools/p2s/board/index.html`) is untouched, and the printer is never contacted.

http://edsons-macbook-pro.local:8875/jeitinho/research/motion/studies/forno/

Links: `?scene=idle|starting|printing|warning|finished|failed` and `?one=line-layers|line-smooth|none`.

## Gestures applied (low volume: you glance at it a few times an hour)
- **construction**: once per visit. Header, alerts, next, now, runs and fits arrive in order and finish in under 700 ms.
- **catch-up**: the progress bar eases to the reported percent. With the line on, that catch-up lives in line·smooth, and the bar only shows under none. The numbers (percent, layer, temperatures, done about) snap.
- **fade**: the state pill crossfades its hue and its word (idle, starting, printing, paused, finished, failed). The stage, the pause/resume word, the GO word and the espia word fade too.
- **arrival / leaving**: when the oven empties, the Now card leaves and becomes the "Last" line, then Next opens as a full card. They change one after the other. A new camera frame arrives in the strip. The run that just ended arrives at the top of Runs. Alerts arrive and leave one at a time. A poll that reports the same state changes nothing.
- **swap**: GO's three states (go, then bed clear · start, then go given) take turns in the same place.
- **lift**: on every button, plus the frames and photo links.

## The one element: the line
raio's hairline, copied as it is: a 1.5 px stroke on the frame, `pathLength 1000`, a 70/930 dash, one lap in 3 s, linear.

**Which line.** The 1px frame of the top picture of the oven's state, which is raio's own shape: a frame around the picture of the work, with the dash lapping it.
- **While it heats and prints**, it is the edge of the Now card (the plate's frame). I first put it on the camera picture, then measured the page. On the iPad (1180 × 820) and the Mac (1440 × 800), the Now card is the only picture above the fold, and the camera starts at about 1000 px, so the dash would have run where nobody sees it.
- **When the print ends**, Now leaves and becomes the Last line, and the top card becomes the next job, so green there would be about the wrong part. The line moves to the bed picture under GO instead. That picture shows the finished part, captioned "bed after Ribbon-keys-v2: is it clear?", and it sits where the go that fades the line is given. When nothing is next, the line rests on the Last card's own frame.
- **I did not use the rule under Now**, because it leaves with Now and the green would have had nowhere to go.

What the line does:
- **Heating** (the printer says PREPARE: bed, then nozzle, before the first layer): the running red dash, exactly raio's. The "starting" scene heats for 9 s, about three laps.
- **Printing**: the same frame fills with the progress, in ink. There are two fills to compare:
  - **line·layers** (my recommendation): one segment per layer, with a hair between segments. It steps when the printer reports the next layer, with no easing. These are the strata's layer steps.
  - **line·smooth**: a smooth fill from the percent, using raio's catch-up.
- **Paused**: the dash stops where it is. If you pause while it heats, the dash freezes mid-lap, and when you resume it carries on from there. While printing, the fill holds.
- **Finished**: it rests green (ok, come and get it) until the next go, then fades back to the frame. There is no timer: "finished" can last hours, unlike raio's 60 s.
- **Failed**: it rests red, and also fades on the next go.
- **The rest of the time**: the 1px frame the picture already had.

With the line on, the progress bar under Now is hidden, because the frame is the progress. **none** brings the bar back, so you can compare. Ember is gone, and strata lives on as the layers fill. Under reduced motion, the dash is a still red frame.

## Questions
1. **line·layers or line·smooth?** They are the same line with a different fill. Layers steps when the machine lays a layer; smooth follows the percent.
2. **Where the green rests.** After the print, the green and red frame the bed photo under GO. That photo starts at about 846 px, so on the iPad in landscape and on the Mac it is just under the fold; the header pill already says "finished" in green above it. Is that enough, or should the green also show somewhere at the top?
3. **Hues.** The real page paints "printing" green (ok). The study follows the hue code: printing is blue (busy), finished is green until the next go, failed is red. The heating dash is red, as in raio, and the fill is ink. Should the real page follow?

## What was verified
Checked in headless Chromium and WebKit (Playwright) on 2026-10-23. Both gave the same results:
- **Starting**: the frame has the class `framing` and its stroke is `--bad`. The dasharray is 70/930 and the `lap` animation is running. The dash offset changes between two samples 500 ms apart. It is on the Now card's frame (764 × 478), whose top is at 255 px at 1180 × 820, 820 × 1180, 1440 × 800 and 1366 × 1024. The bar is hidden.
- **Paused while heating**: `animation-play-state: paused`, and the offset stays identical across 600 ms. On resume the animation runs again. When heating ends, the frame fills.
- **Printing, line·layers**: the stroke is ink (`--fg`). There is one dash pair per reported layer: 5 at layer 5/31, 7 at 7/31. Paused, the count holds.
- **Printing, line·smooth**: the dasharray grows with the percent (137 → 207 of 1000).
- **Printing, none**: the svg is hidden and the bar is back.
- **Finished**: green (`--ok`), opacity 1, on the bed photo under GO (top at 846 px at 1180 × 820), in the scene and after a live print ends. On the go tap it fades to rest. After start, it is heating again with the dash running.
- **Failed**: red (`--bad`). **Idle**: rest (opacity 0). **Warning**: filling.
- WebKit draws the layer segments on the frame (screenshot checked).
- Reduced motion: the dash is a still red frame with no animation.
- `?one=` and `?scene=` work. Reload keeps both. `?scene=reload` falls back to printing and the URL stays put (no loop).
- No console errors and no 404s in either engine. Every visible button is at least 44 px.
- augury: clean, one element.
- From the first round, untouched: the construction, catch-up, fade, arrival/leaving, swap and lift, the GO flow and the two-tap pause.

Simplified for the study: the 3D bed (cravado's viewer) is replaced by the slicer's plate picture, which is the page's own fallback. The camera frames all come from the real Ribbon-keys-v2 print.
