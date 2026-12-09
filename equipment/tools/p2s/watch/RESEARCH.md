# Watching a print cheaply · research, 2026-10-22

Edson asked (03:42) for a local triage layer so the session looks at a camera frame only when it matters, without losing quality, and for research into what others know first. This is a summary of the findings. Sources are at the end; anything anecdotal is marked as such.

## What is already running on the P2S
The printer's own AI is on: `spaghetti_detector`, `first_layer_inspector` and `printing_monitor`, with `print_halt` true at medium sensitivity (read from the MQTT `xcam` block, 2026-10-22). On spaghetti the printer pauses itself, and `p2s.py watch` reports the pause at once as an ALERT.

## What others found
- **Bambu's AI in practice (anecdotal, mostly X1C and H2D):** it misses some failures (30 min of spaghetti on black filament), and it pauses falsely on supports or infill and on "nozzle clumping". Dark filament makes detection harder. One owner had a layer shift caught once and missed on the repeat of the same print. No reports exist for the P2S yet. Detached parts and printing into air are not documented as detected.
- **Obico (The Spaghetti Detective):** an open-source YOLO model that can run offline. It catches spaghetti, detachment, layer shifts and big blobs. It misses clogs, under-extrusion and early first-layer failures. Its false alarms are the same kinds as Bambu's (supports, dark-on-dark). It has no official Apple Silicon build; its ONNX weights could probably run with onnxruntime, but nobody documents that.
- **Comparing frames to a render of the G-code** (Petsiuk & Pearce; Duet3D): it works in the lab, but needs heavy calibration, and on real prints false alarms from shadows outnumbered true ones. Skip it.
- **Frame differencing:** the known problems are auto-exposure and the moving toolhead. The fix is to mask the head or compare frames taken with the head in the same place.
- **When failures happen:** most are first-layer adhesion problems (anecdotal, but every source agrees). Obico samples every 30–60 s.
- **Signals besides the camera:** HMS and error codes, pauses, filament runout, temperatures, and a layer counter that stops moving while the state still says printing. The P2S extruder also senses clogs itself (Bambu's claim).
- **Academic work:** CAXTON (Nature Communications 2022) reaches 84% on extrusion parameters but does not detect warping or adhesion. YOLO spaghetti detectors reach about 77% mAP. A small model on its own is a mediocre detector.

## Our own baseline (11 watched prints, 2026-10-20 to 22)
Between two normal 5-min frames, 0–15% of the bed area changes, and up to about 24% when the head swings across or a tall part grows. A detector has to beat that noise.

## Sources
Obico: obico.io/blog/how-obico-ai-failure-detection-works · github TheSpaghettiDetective/obico-server (prediction.py, detection_model.py) · github nberktumer/ha-bambu-lab-p1-spaghetti-detection
Bambu forum: /t/spaghetti-detection-big-time-failure/5494 · /t/ai-nozzle-clumping-false-positives/159066 · /t/h2d-appears-to-be-false-spaghetti-alerting/247112 · /t/major-xy-layer-shift-near-end-of-print/216350
Papers: arxiv.org/abs/2111.02703 (Petsiuk & Pearce) · duet3d.com/blog/FDM-anomaly-detection-research · pmc.ncbi.nlm.nih.gov/articles/PMC9378646 (CAXTON)
