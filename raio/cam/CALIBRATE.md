# raio · cam · calibrating the bed camera

*How to get the best picture the InnoMaker can give, in the order where each step stays valid for the next.* 2026-10-22. Every frame goes through RaioEye (`:8878`), never a second capture program (that froze the stream on 2026-10-21 19:45).

**This camera's ceiling:** 1280 × 720 behind a 102° lens. From 300 mm the 150 mm field is about 260 px across, ≈ 0.6 mm per pixel. Good for seeing the work; not for reading small engraving. A sharper camera (Waveshare IMX179, $30) would repeat steps 5–8.

## Before anything
**0. Final mount, rigid.** The camera on the printed support, screws tight, the board not moving under a finger. Whether the support rides the head or sits on the frame decides step 8: on the frame, any mm mapping holds for one material height only.

**1. The light of a real job.** Room lights as they are when cutting, the lamp where it lives. Every number below depends on it.

## Picture
**2. Exposure.** Manual, gain 0, backlight compensation 0. Under 60 Hz lights the exposure must be a multiple of ≈ 83 (units of 100 µs: 83, 167, 250 = 1/120, 1/60, 1/40 s) or the image bands. Pick the largest that leaves no clipping on the bed (focus mode shows mean and clipped % of the centre region). Test: a white sheet on the bed reads mean 180–220, clipped 0 %.

**3. White balance.** Manual. White paper on the bed; move `white-balance-temp` (2800–6500 K) until red, green and blue are equal on it. Test: the paper's R:G:B within 3 %.

**4. In-camera sharpness 1–2** (default 3). Higher draws halos on edges and fools the focus number.

Commands (the installed config is the live one):
```
cam.py uvc show                         every control's current value
~/Library/Application Support/RaioEye/config.json → "uvc" block → edit → cam.py uvc apply
cam.py uvc auto                         back to automatic
```

## Focus
**5. The lens ring.** The only mechanical adjustment. A fine target flat on the bed at working height: printed small text, or a Siemens star (a printed radial pattern). Open `localhost:8878`, tap **focus**: a big sharpness number for the centre 40 % of the frame, updated twice a second, with the peak kept. Turn the ring slowly one way until the number falls, come back to the peak (◆ at peak = within 3 %), fix the ring with its set screw or a drop of glue. Test: re-read after the glue sets; within 5 % of the peak.

## Geometry (only if wanted)
**6. Lens distortion.** The maker states under −17 % barrel. 10–15 frames of a printed checkerboard held at different angles and positions → fisheye calibration → reprojection error (target under 0.5 px) → RaioEye serves undistorted frames. Straight bed edges come out straight.

**7. Bed in millimetres.** A dot grid engraved by the raio session at autofocus height (scale moves 0.5 %/mm), sized for this camera: 7 × 7 dots of 4 mm at 20 mm pitch (the 1.2 mm grid in `jobs/` was for an 8 MP camera; here those dots are 2 px). Fit pixel → raio mm. Test: nine crosses placed from the picture land within ≈ 1 mm (two pixels of this camera).

## Keep it
Write the values in `config.json` (`uvc` block, `uvc_locked_at`), the focus peak and date in this file's log. Redo steps 2–3 if the light changes, step 5 if the lens is touched, 6–7 if the camera moves.

**Profiles (2026-10-22).** Steps 2–3 give one answer per light, so `config.json` keeps them as `profiles` (`night`, `day`: each a `uvc` block + `color_gains`) and `"profile"` says which is in force: a name pins it, `auto` lets the sun choose (`site` = the studio's lat/lon; day = sun above `day_above_deg`, 5° ≈ half an hour after sunrise / before sunset). RaioEye applies the profile at start, on request (`GET /profile.json?check=1`, which `cam.py profile …` sends) and once an hour (Edson, 2026-10-22 08:39: every 5 s was too much), switching the camera controls and the colour gains when the sun has crossed, restarting the live capture under its viewers (they ride through). `cam.py profile` shows what is in force; `cam.py profile day|night|auto` pins or frees it (written to the installed config too, then the eye is asked to re-check); `cam.py profile save <name>` turns a fresh `uvc lock` / hand calibration into a profile.

## Log
- 2026-10-22 03:11 Focus meter added (`/focus.json`, *focus* button on the eye page). Noise between readings ≈ 3 %. Camera not yet on its support (it was looking up at the head's underside).
- 2026-10-22 03:17 Step 1 done by Edson (support printed, camera mounted; night light). Step 2, night: gain 0, backlight 0, sweep 83/167/250/333/417 → bed mean 108/148/172/189/201, clipped 0.01/3.8/10.8/15.8/22.6 %. 167 blows the desk-lamp spot and a glint on the sheet. **Night exposure = 83** (1/120 s).
- 2026-10-22 03:23 Sharpness set to 2 before focusing (fixed for good).
- 2026-10-22 03:29 **Step 5 focus done by Edson**, ring locked. Meter afterwards 10,830–10,950 (tenengrad, centre 40 %), jitter under 1 %; the flashing label text and the vise knob knurl are crisp.
- 2026-10-22 03:33 **Step 3 white balance, night**, on white paper Edson laid on the bed. The temperature control alone cannot neutralise this camera: 2800–6500 K gave R/G 0.61–0.86 with B/G 1.19–0.66 (red always low; auto reaches 0.95/1.03 by per-channel gains that UVC does not expose). Solution: manual 4000 K + a fixed correction in the capture (`color_gains` r 1.383, g 1.0, b 1.066 → ffmpeg colorchannelmixer, stills and live). Result on the paper: R/G 0.989, B/G 0.997, no clipping.
- 2026-10-22 03:40 Lens distortion and bed mapping not wanted (Edson: "we dont need to correct for the fish eye"). Night settings saved as profile `night` in config.json. **Morning:** redo steps 2 (exposure) and 3 (white balance on the same white paper) in daylight, save as `day`; focus stays.
- 2026-10-22 08:28 **Day, step 2 exposure**, same paper on the bed, window light, 08:28. Sweep 83/42/21/10/5 → paper mean 194/145/93/49/20, clipped 0 % at every step; 83 (the flicker-safe floor) is already in the 180–220 target with nothing clipped, so **day exposure = 83**, the same as night. The night profile in daylight gives an 11 % blue cast (paper R/G 0.89, B/G 1.11): the only thing that changes with the light is colour.
- 2026-10-22 08:30 **Day, step 3 white balance**, night gains kept: 4000/4600/5200/5800/6500 K → R/G 0.890/0.853/0.928/0.998/1.066, B/G 1.112/1.010/0.986/0.937/0.850. **Day = 5800 K + gains r 1.386, g 1.0, b 1.138** (the night r, the b raised by the residual 0.937). Verified through the eye: paper R/G 0.996, B/G 1.007, mean 194, clipped 0 %.
- 2026-10-22 08:33 Saved as profile `day`; `"profile": "auto"` with the Brooklyn site; `cam.py profile` and the auto selector added to `cam.py` (above, *Keep it*). Tested on the live eye: pin `night` → camera + gains flip within 5 s and the paper reads blue again (R/G 0.887); `auto` → back to `day` (R/G 0.994); a live viewer kept its stream through both flips (153 frames in 20 s). Today day runs ≈ 07:47–17:30. Evening with the desk lamp and some window light is between the two; if it looks off, pin one or add a `dusk` profile the same way.
