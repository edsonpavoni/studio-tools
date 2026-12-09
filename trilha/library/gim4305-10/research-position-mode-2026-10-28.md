---
format: trilha research note (companion to gim4305-10.trilhaPartDoc; does NOT edit it)
part: Steadywin GIM4305-10 + GDJ4 driver, RS485 menu "Version: 1.21"
question: why does CAN position mode (FB) behave badly, has anyone seen it, and what is the best recipe for slow, precise motion held for hours
date: 2026-10-28 (late evening)
author: trilha research session (Claude)
reads_with: gim4305-10.trilhaPartDoc (S1–S19 there; new sources here start at S20)
sources:
  S20: "smc-powers (Steadywin reseller) GDJ4-class pages with the same RS485 menu ('P/d … For PWM control only', x 1–5, l 0–6) and a vendor 'Continuous data in position mode' CAN trace: http://shop.smc-powers.com/DRIVER4GIM43-Motor.html ; http://shop.smc-powers.com/GIM4310-110KV-MIT-CAN-DRV.html ; http://shop.smc-powers.com/GIM4305-Driver-PWM-CAN.html (TLS certificate expired; fetched with curl -k)"
  S21: "smc-powers 'New driver' for GIM43 with MIT + CyberBeast protocol (0x93 torque / 0x94 speed / 0x95 position for N ms, voltage + temperature readout): http://shop.smc-powers.com/DRV-GIM43-CyberBeast.html"
  S22: "Tonight's bench log, read-only: artworks/sunrise-sunset/band-bench/core-gim/bench/{core.log, ccmd.txt, segs.py, sweep.sh, host.sh} and core-gim/src/main.cpp (command parser `f <id> <deg> <v> <kp> <kd> <t>`)"
  S23: "devemin on X, 2024-11-02, Steadywin GIM + Motor Wizard (GDS-family): https://x.com/devemin/status/1852630042473578763"
  S24: "Pupper V3: hardware interface https://github.com/Nate711/pupperv3-monorepo/blob/HEAD/ros2_ws/src/control_board_hardware_interface/ (README + src/control_board_hardware_interface.cpp); docs https://pupper-v3-documentation.readthedocs.io/en/latest/guide/building.html ; GIM4305 listing variants https://aifitlab.com/products/steadywin-gim4305-planetary-reducer-servo-motor (read via .json)"
  S25: "GDS-protocol hosts (not GDJ4): LuHer10/LARA_V2 code/steadywin/steadywin.h (move_smooth_deg) https://github.com/LuHer10/LARA_V2 ; CU-Robotics/firmware src/sensors/can/GIM.hpp https://github.com/CU-Robotics/firmware"
  S26: "tszyihuang/jigsaw-arm (GIM4310 over RS485 'custom protocol V3.03b3' = GDZ-family; pid_tune.py edits position/speed-loop PID): https://github.com/tszyihuang/jigsaw-arm"
  S27: "SimpleFOC forum: GIM4310 https://community.simplefoc.com/t/gim4310-motor-and-simplefoc/3570 ; GIM4305 tuning https://community.simplefoc.com/t/tunning-advice-for-geared-motors-gim4305/5734"
  S28: "Video sweep: YouTube search pages + yt-dlp descriptions/auto-captions (2x7xaoYfE9M, icNvWD9XM2k, Ujg0G2jGC5M, F0wmPP_5Fvw, ckMny3p3KVU, z463Q46tr4U, TYuFSpO224g, DdbXsjFuA0I, yt6syIFMIpo, 2poAOtDFiBs, JMXz5tzpq7U); bilibili search API for GIM4310/GIM4305/GIM6010/GIM8108/稳定赢/伺泰威 (Steadywin's Chinese company name: 江西伺泰威自动化设备有限公司, bilibili account 伺泰威电机)"
  S29: "Local Steadywin PDFs re-read for this question: steadywin-gdj4-driver-manual-zh-V1.1.pdf (CAN field text), steadywin-gim-product-manual-zh-GDK-2026.pdf (MIT control law, §4 MIT modes), steadywin-gim-driver-protocol-spec-GDS.pdf"
  S12/S13/S14: "as in the partDoc: ji zhi candoc.txt, jizhiCloseLoop.py, tamago117/pyGIM4310 (re-read in full tonight; repo = 2 commits, 2023-10-12)"
---

# FB position mode on GDJ4 1.21: research note, Oct 28 2026

## 0. Read this first (the three things that change the picture)

1. **Most of the "stops ~20° short, Kp/Kd/t make no difference" runs did not carry the values in the brief.** In `ccmd.txt` those lines read `f 2 90  10 0.3 3 1` (double space: an empty shell variable in the sweep call). core-gim parses `f <id> <deg> <v> <kp> <kd> <t>` with sscanf, which collapses whitespace, so the wire carried **v = 5–20 rad/s, Kp = 0.3 or 1, Kd = 1 or 3, t = 0.3 or 1** — not v 3 / Kp 5–20 / Kd 0.3–1 [S22 ccmd.txt, main.cpp:131-133]. The swept numbers (10, 20, 5) landed in v, a field that was never reached, so "no visible difference" is expected. Only three batches carried the intended values: `f 2 30 3 10 0.3 1`, `f 2 ±90 3 40 0.5 1`, and the v-sweep `f 2 ±90 {0.3…2} 10 0.3 1` [S22]. `sweep.sh` itself is correct (its template `f $ID $g $V $KP $KD $T` matches the parser); the bad lines have the wrong field count and two trailing blanks, so some other generator wrote values in sweep.sh's CLI order (kp kd v t) into `f` lines with the v slot empty. The trap is that sweep.sh's CLI order (`<id> <kp> <kd> <v> <t>`) differs from the `f` order (`v kp kd t`). Suggest core-gim echo the parsed fields (`> f v=… kp=… kd=… t=…`) so a shift is visible on the next run [S22 sweep.sh, ccmd.txt; inferred].
2. **Still, FB is genuinely weak at rest, and the streamed-ramp run (22:07, never summarized: segs.py skips `g`) proves it.** FB, Kp 10, Kd 0.3, t 1, v = ramp speed, target streamed at 100 Hz from 0 → 90° at 10°/s: the output **sits still for ~2 s while the error grows to ~20–30°, jumps ~25–30° at ~0.9 rad/s, stops dead (~0 current), waits again** — stick-slip in steps of 28.4 → 58.5 → 85.4°. Then 85 → 0 at 30°/s ends at 6.9°, and the 2°/s ramp 6.9 → 20° never moves it (13° error, |i| ≤ 0.2 A noise for 10 s) — but that last segment is confounded: `g` puts the ramp speed in v, and 2°/s = 0.035 rad/s ≈ 1 LSB, i.e. effectively v = 0 [S22 core.log 22:07:26–22:07:56; main.cpp ramp code]. Without it the claim still stands on three unconfounded observations: the Kp 40 run held 17° past the target at ~0 A; the Kp 1 run held 22° short at ~0.07 A; the 10°/s stick-slip bursts ran at ~0.9 rad/s ≫ v 0.17 rad/s. With the documented law i = Kp·e, those errors ask for 0.4–12 A; the gearbox breaks away at ~0.15 A. So the effective stiffness of FB at small errors is ≲ 0.5 A/rad regardless of Kp, or there is a dead zone of ~15–25° (output) — FB on 1.21 is **not** the documented PD law at small errors [S22; S29; inferred].
3. **Steadywin's own trace shows v is not a speed limit in FB.** The reseller's "Continuous data in position mode" (same menu, same FB frame) sends v ≈ +0.48 and −1.52 rad/s, Kp ≈ 267, Kd ≈ 2.6, t ≈ −2.05 A, and the replies show the output running at **−28 → −39 rad/s, then +23 → +40 rad/s** toward the targets [S20; decode §2.3]. This contradicts the sibling semantics adopted in partDoc Read-this-first #4/#5 and §5.7 ("v = max speed, t = max current; v = 0 or t = 0 allows no motion"), and matches tonight's v-sweep (v 0.3–2 → identical motion, peaks 5–11 rad/s) [S12; S22]. **Proposed partDoc correction (not applied):** in FB on GDJ4 1.21, v and t are not demonstrated limits; the earlier "v = 0 or t = 0 → no motion" was recorded under the 200-cycle timeout and is confounded.

Net answer: **leave FB for precision work. Run the motor in torque mode (F9) with the position loop on the host** — the bench already does this at 22:08–22:10, tracking 1°/s within ±0.8° — and arm the CAN timeout as the host-loss watchdog (§5).

---

## 1. Q1 — Has anyone reported this FB behaviour?

**No GDJ4-specific report found** of stopping short, overshoot, v not limiting or Kd being ineffective. Where I looked:

| where | query / route | result | tag |
|---|---|---|---|
| GitHub code search (gh api) | `GIM4310 0xFB`, `GIM4305 0xFB`, `GIM4310 position_mode`, `GDJ4`, `GIM4310`, the FB byte string | only tamago117/pyGIM4310 uses FB; the rest are GDS-protocol (0x95 etc.) or unrelated | [S14; S25] |
| pyGIM4310 | full repo (2 commits, 2023-10-12) | position path `set_position(p, Kp, Kd)` sends FB then (p, Kp, Kd, **v 0, c 0**); its usage block is commented out; the active demo is `set_current(±2)` (F9). No report of FB working | [S14] |
| ji zhi repo (S12/S13) | all 6 scripts | the only closed loop the author kept, `jizhiCloseLoop.py`, does **not** use FB: speed mode (FA), host P-loop on an **external** 14-bit encoder, `velocity_command = -adaptive_gain * error`, frames every 50 ms, `kp=0.0, kd=0.0, t=0.1` | [S13] |
| SimpleFOC forum | GIM4310 thread, GIM4305 tuning thread | about SimpleFOC boards, not GDJ4. Quotes: "In position control with the default control parameters, the motor became unstable if I used a mass that was not so big." (fdurante, 2024-10-21); "was tryna get it work with angle -velocity-torque mode but had no result after days of trials." (Dimitri_1955, 2024-10-31) | [S27] |
| X/Twitter | Steadywin GIM + logic analyzer | devemin (2024-11-02, GDS family, Motor Wizard): "位置制御でスピードベースと電流ベースがあるんだけど、それGUI ソフト（Motor Wizard）で切り替えてからCAN コマンド送ると挙動が変わってる気がするけど、そんなコマンドはプロトコルドキュメントにないんだよなぁ" ("position control has a speed-based and a current-based variant; switching in Motor Wizard seems to change how CAN commands behave, but no such command is in the protocol document"). The closest public parallel to GDJ4's Position vs Pos-3loop | [S23] |
| Arduino forum (S16), Bart Dring (S17) | re-checked | already in the partDoc; no FB reports | [S16; S17] |
| CSDN / Zhihu / Gitee / bilibili | 稳定赢, 伺泰威, GIM4310/4305, 位置模式, FF…FB | CSDN/Zhihu hits are all Damiao (DM-J4310) MIT; bilibili has Steadywin's official channel (伺泰威电机) with product intros only (GIM6010-8, GIM8108-8, GIM3505-8 带驱动版, 上位机 install); nothing on GDJ4 CAN | [S28] |
| YouTube | GIM4305/4310/6010/8108, Steadywin MIT, GDJ4 | 11 candidate videos; descriptions and auto-captions carry nothing on position mode, v/t fields, timeout or tuning (captions are music or unrelated; the GIM6010 videos are about Tinymovr and SWD flashing) | [S28] |
| Taobao / AliExpress Q&A, Reddit | — | not reachable by fetch (blocked / login), as in the partDoc §8 | [S28] |

Closest documented statement from Steadywin itself (GDK manual, MIT position use): "这是一个只有比例环的位置控制，所以可能会有一定的稳态误差" ("this is position control with only a proportional loop, so there may be some steady-state error") [S29 GDK manual p.11-12]. It covers the low-Kp runs (§4), not the stiffness collapse in the `g` run.

## 2. Q2 — What v, Kp, Kd and t mean in FB (and Pos-3loop)

### 2.1 What the documents say
| source | p | v | Kp, Kd | t | tag |
|---|---|---|---|---|---|
| GDJ4 ZH manual V1.1 (the only GDJ4 doc) | "指定位置 … 旋转到 … 指定位置，并保持" (rotate to the given position and hold) | "指定速度 … 指定电机转速" (given speed: the motor speed) | "设定位置环 PD 控制 P 值 / D 值" (position-loop PD P/D) | "指定扭矩 … 指定电机恒定扭矩 … 单位安培" (given torque: the motor's constant torque, in A) | [S29 lines ~360-395] |
| GDJ4 menu (manual + reseller) | — | — | menu p/d: "For PWM control only" / "invalid for can control" | — | [S1 p.9; S20] |
| ji zhi sibling | target | "在位置控制下可达到的最大速度" (max speed) | gain / damping, no integral | "可达到的最大力矩" (max torque) | [S12 lines 92-95] |
| GDK manual (newer driver, MIT mode) | iqref = ((p_des − p)·Kp + (v_des − v)·Kd + τ/k_tff)/k_out; position use = P only, "可能会有一定的稳态误差" | v_des | Kp, Kd | feed-forward | [S29 GDK p.11-12] |
| Steadywin vendor trace (§2.3) | target ±full scale | ≈ 0.5 rad/s sent, 40 rad/s reached → not a limit | 267 / 2.6 | −2.05 A sent with both directions → not a signed feed-forward, not a cap that blocks + motion | [S20] |

- No newer GDJ4 manual, no firmware release notes, and no document naming "Pos-3loop" were found (EN + ZH searches; steadywin.cn download page still lists only V1.1) [S18; S28].
- Units/scaling are unchanged from the partDoc §5.5 (P ±6.25·Pmax rad, V ±65 rad/s, Kp 0–500, Kd 0–5, t ±4 A); the sibling says the speed full scale "针对不同型号电机不同" (differs per motor model; its example uses 200 rad/s) — so V full scale is the one field whose scale could differ on 1.21 [S12 line 71-73; inferred].

### 2.2 What the bench says (Oct 28, FB, timeout 0, unloaded, 15 V, l = 1.5 A) [S22, decoded with segs.py and by hand]
| wire values (v, Kp, Kd, t) | step | peak | settled | settled error | ω max | |i| at rest |
|---|---|---|---|---|---|---|
| 3, 10, 0.3, 1 | 0 → 30 | 27.3 | 27.3 | 2.7 short | 1.4 | ~0.1 |
| 3, 40, 0.5, 1 | 0 → 90 | 110.9 | 107.4 | **17.4 over, held at ~0 A** | 4.6 | ~0.1 |
| 3, 40, 0.5, 1 | 107 → −90 | −152.4 | −81.7 | 8.3 short | 11.2 | ~0 |
| 5–20, **0.3**, **3**, 0.3–1 | ±90 | — | ±68–72 | **18–23 short** | 1.8–3.4 | ~0.1 |
| 10, **1**, **3**, 1 | ±90 | — | ±68 | 22 short | 1.9–3.3 | ~0.1 |
| 10, 0.3, **1**, 1 | ±90 | 88.8 / −100.9 | 88.8 / −100.5 | 1.2 / 10.5 over | 3.6 / 7.7 | ~0 |
| 0.3–2, 10, 0.3, 1 | ±90 | +125 / −174 | 86–88 / −84…−87 | 2–6 | 5.2 / 11 | ~0.1 |
| ramp `g` 10°/s, 10, 0.3, 1 | streamed 0 → 90 | — | stick-slip, 25–30° steps | lag up to ~25° | ~1 | ~0 between steps |
| ramp `g` 2°/s (v field = 0.035 rad/s ≈ 1 LSB: confounded) | streamed 7 → 20 | — | 7.4 (no motion) | 12.6 | 0 | ~0 |

Readings:
- t (0.3 vs 1 A) changed nothing; v (0.3…20) changed nothing; Kp 0.3 vs 1 changed nothing; **Kd did change the outcome** (Kd 3 → ~20° short and slow; Kd 1 → reaches/overshoots) [S22].
- At rest the driver tolerates 13–22° errors with ~0 current at Kp 1–40. Under i = Kp·e that is 0.2–15 A of demand; the gearbox breakaway is ~0.15 A (bench, 22:10). So the rest behaviour is a **dead zone / near-zero stiffness of order 15–25° output**, not P-only friction error, except for the Kp 0.3 runs where friction alone predicts e ≈ 0.15 A / 0.3 A/rad ≈ 29° [S22; inferred].
- The asymmetric peaks (5 rad/s going up, 11 going down) are the travel length: the −90 step starts from ≈ +86, so it travels ≈ 176° vs 90° [S22].

### 2.3 The vendor trace, decoded (Pmax 2 scales assumed; frames identical on three reseller pages) [S20]
```
send 00 00 80 F8 88 86 63 E8  -> p 0x0000 (-12.50 rad)  v 0x80F (+0.48 rad/s)  Kp 0x888 (267)  Kd 0x866 (2.62)  t 0x3E8 (-2.05 A)
recv 01 FF FF 80 07 AB / D4 7E 49 67 3C / 8F 12 38 77 AC / 3E BA 32 67 DA  -> v  0.0, -27.7, -36.3, -39.4 rad/s ; i -0.17…-0.38 A
send FF FF 7D 08 88 86 63 E8  -> p 0xFFFF (+12.50 rad)  v 0x7D0 (-1.52 rad/s)  same Kp, Kd, t
recv 01 00 1F 80 08 23 / 17 B5 AC 98 D8 / 44 40 C0 C9 38 / 7C 2D CB 57 F7 / B8 E6 CF 28 31  -> v 0, +22.6, +32.9, +38.2, +40.2 rad/s
```
- v sent opposite in sign to the motion and ~80× below the speed reached → v is neither a limit nor a velocity target here [S20; inferred].
- The same negative t drove both directions → t is not a signed feed-forward in FB; whether it is a |cap| (2.05 A) or ignored is open [S20; inferred].
- Steadywin's own "example" gains are huge (Kp ≈ 267, Kd ≈ 2.6), far above anything tried on the bench in FB [S20; S22].

### 2.4 Position vs Pos-3loop [inferred, untested]
- Menu text: Position, Speed, Current, **Pos-3loop** (new in 1.21), Custom [measured Oct 28].
- The sibling calls FB "位置速度力矩三闭环模式" (position-speed-torque three-loop) [S12 line 17]; GDS users report a "speed-based" and a "current-based" position control switched outside the CAN protocol [S23].
- Best guess: **Position = position → current (PD-like, what FB ran tonight)**, **Pos-3loop = position → speed → current cascade** where v may finally act as a speed limit. Which one FB selects, or whether FB just uses whatever the menu stored, is unknown — tonight the menu was set to Position, so FB ran in that context.

## 3. Q3 — Host code that achieves good position control on this family

| project | driver / protocol | how it gets position control | tag |
|---|---|---|---|
| tamago117/pyGIM4310 | GDJ4-class FF…FB/FA/F9 | position path present but unused; demo is F9 current ±2 A | [S14] |
| ji zhi jizhiCloseLoop.py | sibling FF… frames | **FA speed mode + host P-loop on an external encoder**, 20 Hz, adaptive gain near target, v clamp 5–8 rad/s, t = 0.1·FS | [S13] |
| Pupper V3 (Stanford / Hands-On Robotics) | GIM4305 with **GDS34 / GDZ34** boards, flashed with Pupper's own firmware; host speaks "cheetah" (MIT) protocol, scales P 95.5 / V 30 / T 18 / Kp 500 / Kd 5 | plain MIT PD on the driver, Kp ≈ 5, Kd ≈ 0.25 in their real2sim data; host streams p, v, Kp, Kd. **Not GDJ4** | [S24] |
| KinovaPy / MITModeTutorial (S15) | plain-Katz GIM4305 | MIT PD, FC/FD/FE only | [S15] |
| LARA_V2, CU-Robotics | GDS protocol (0x95 position for N ms, runtime PID registers) | LARA adds `move_smooth_deg(ang, step_size)`: host streams small position steps at a set °/s | [S25] |
| jigsaw-arm | GDZ RS485 V3.03b3 | position/speed-loop PID exposed and tunable (`pid_tune.py`) — the GDZ board has what GDJ4 hides | [S26] |
| core-gim (tonight) | GDJ4 1.21 | **F9 + host PID** (i = kp·e + kd·(ω_t − ω) + ki∫e + friction ff, 100 Hz): 10°/s ramp error < 2°, 1°/s within ±0.8°, settle 0.03° | [S22; coordinator update 22:10] |

- Nobody public runs smooth slow positioning through GDJ4 FB. The two GDJ4-protocol users who closed a loop both did it on the host (FA + host loop; F9 + host loop tonight) [S13; S22].
- The CyberBeast/"New driver" for GIM43 (same Ø, 0–36 V, voltage + temperature over CAN, 0x95 timed position moves) is a drop-in board alternative if the GDJ4 ever has to go [S21].

## 4. Q4 — Why FB stops short / overshoots: candidate mechanisms ranked

| # | mechanism | fits | contradicted by | status |
|---|---|---|---|---|
| a | **host argument shift** (Kp 0.3–1, Kd 3 sent instead of Kp 5–20, Kd 0.3–1) | the "Kp/Kd/t make no difference" claim; slow approach (Kd 3); ~20° short at Kp 0.3 (friction/Kp ≈ 29°) | — | **confirmed** [S22] |
| b | **dead zone / near-zero stiffness at small error** (~15–25° output ≈ 150–250° rotor) | Kp 40 run held 17° over at ~0 A; `g` stick-slip in ~28° steps at 10°/s; Kp 1 run held 22° at ~0.07 A (the 2°/s no-motion segment had v ≈ 0, so it does not count) | the v-sweep runs landed within 2–6° (they arrive with momentum, so the landing point is set by the dynamics, not the hold) | **strong, cause unknown** [S22; inferred] |
| c | v is a profile speed / internal planner | — | vendor trace (v 0.5 → 40 rad/s); v-sweep identical; v 5–20 identical | rejected [S20; S22] |
| d | units mismatch p rotor vs output (×10) | — | targets land in the right place within 2–6° in the v-sweep; reported p matches hand turns (84° for ~90°) | rejected [S22; partDoc §5.5] |
| e | Kp in FB scaled far below the doc (e.g. raw code ÷ something, or A→N·m·GR mix-up), so effective Kp ≈ Kp/20…/80 | the stiffness gap of ~20× | Kp 10 vs 40 holds about the same error | possible; testable by Kp 100–267 (§6 test 1) [inferred] |
| f | FB uses the menu p/d (50/50, "for PWM only") or the Pos-3loop speed loop with a speed dead zone | menu "Position + m" holds and springs back at t = 0 | — | testable: change menu p/d, rerun one FB step [inferred] |

## 5. Q5 — Recipe for 0.5–10°/s output, held for hours

### 5.1 Choice
| option | verdict | why |
|---|---|---|
| FB, final target, driver plans | no | v is not a speed limit; overshoot 35–85° at Kp 10; dead zone at rest [S20; S22] |
| FB, streamed target | no | stick-slip in 25–30° steps at 10°/s; no motion at 2°/s [S22 22:07] |
| Pos-3loop | unknown | untested; worth one test (§6 test 2), not a plan |
| FA speed + host position loop (ji zhi pattern) | fallback | FA tracks 1 → 0.88 rad/s, 2 → 1.88 (≈6–12 % low), but its dead band at sculpture speeds (0.5°/s = 0.009 rad/s output) is unknown, and its speed loop has no stated integrator [S13; S22] |
| Custom (menu `p t`) | unknown | "not available for retail"; may be plain MIT (would accept FC + p/v/Kp/Kd/t like Pupper's firmware). One test if curious |
| **F9 torque + host position loop** | **recommended** | already measured: 10°/s ramp < 2°, 1°/s ±0.8°, settle 0.03°; full control of the friction compensation the gearbox needs; Steadywin's own manual warns torque mode free-runs unloaded, so the safety in 5.3 is mandatory [S22; S29 GDK "空载情况下，即使给定很小的力矩，电机也会加速到最大转速旋转"] |

### 5.2 Recipe: F9 + host loop (exact frames)
Assumes partDoc §5.3–5.5 layout, Pmax 2, master ID 100, `l` 1.5 A, frames to each driver at 100 Hz (200 Hz if both motors and the bus allow; 1 Mbit/s carries ~7000 frames/s).
1. RS485 once per unit, from rest: `t2000` (CAN timeout 2000 cycles ≈ 50 ms at 40 kHz, 100 ms at 20 kHz; must be verified, §6 test 3). Keep `l1.5`. Menu run mode: leave as is (F9 overrides it over CAN — verify the motor still obeys F9 after a power cycle).
2. Enter (as the bench did at 22:08:41): read frame in rest → p_now; `FF FF FF FF FF FF FF F9`; zero-current frame (p = p_now, v 0x800, Kp 0, Kd 0, t 0x800 = 0 A); `FF FF FF FF FF FF FF FC`; zero-current frame again within 2 ms; then stream.
3. Each tick (10 ms): t_cmd = clamp(kp·e + kd·(ω_t − ω) + ki·∫e + ff·sign(ω_t), ±ilim), with e = θ_t − θ (output rad), θ_t ramping at the sculpture speed. **Frame = exactly what the bench proved: p = the last reply position, v 0, Kp 0, Kd 0, t = t_cmd** (core-gim `frame(m.id, m.p, 0, 0, 0, m.icmd)`) [S22 main.cpp]. Bytes: `P_hi P_lo 80 00 00 00 0T TT` with T = round((t + 4)/8 · 4095): +0.20 A → `… 08 66`; −0.20 A → `… 07 99`; +0.10 A → `… 08 33`; 0 A → `… 08 00`. Variant to verify before use: fixed p = 0x8000 (`80 00 80 00 00 00 0T TT`) — whether F9 ignores p on 1.21 is not established.
3b. Resolution at sculpture speeds: the reply velocity LSB is 130/4096 rad/s = **1.82°/s at the output**, larger than 0.5–1°/s targets, so kd·(ω_t − ω) on the reply ω is quantized to 0 or one step. Derive ω on the host from filtered position differences (position LSB = 0.022° at Pmax 2; Pmax 1 halves it if the travel stays within ±1 output turn). 0.5°/s is untested (bench minimum 1°/s) [S22; partDoc §5.5; inferred].
4. Start gains from tonight's bench: kp 3–5 A/rad, kd 0.2 A·s/rad, ki 8 A/(rad·s) with anti-windup ±ilim/2, ff 0.1 A (just under the 0.15 A breakaway), ilim 0.8 A [S22 host.sh runs 22:09–22:10].
5. Hold for hours: keep the loop running at the target; add an error dead band of ~0.05° on the integrator only (stops ±1-count hunting in 15 arcmin backlash); log i²-filtered current as the thermal proxy (no temperature over CAN); unloaded, the gearbox friction holds with ~0 A [S22; partDoc #15; inferred].
6. Exit: zero-current frame, then `FF FF FF FF FF FF FF FD`.

### 5.3 Host-loss risks of F9 (and the fixes)
| risk | what happens | fix | tag |
|---|---|---|---|
| host dies with timeout 0 | driver keeps the last t: up to ilim (0.8 A) of torque with no loop → unloaded output runs toward full speed; loaded, it drives into the load | **never run F9 with CAN timeout 0 on the sculpture**; timeout armed (step 1) | [S29 GDK; S3 main.cpp:217-226; inferred] |
| timeout fires | upstream mbed: currents and gains to zero → output goes **limp** (gravity load falls/back-drives through the 10:1); Steadywin text: "stop the motor"; may be a brake (Oct 28 "heavy" feel at t = 200) | measure (test 3); if limp is unacceptable under the real load, add a mechanical brake/detent or counterbalance | [S1 p.10; S3; partDoc §7.4, §7.9] |
| one-frame lag | the reply is generated before the new command acts → loop delay ≈ 1 tick (10 ms) | fine at ≤ 10°/s; keep kd modest | [partDoc §5.5] |
| current-reply noise ±0.2 A | the D/I terms on current are useless; use position/velocity only | as designed | [measured Oct 28] |
| supply dip resets the driver | replies continue, driver in rest, F9 setting possibly lost | partDoc §9.7 detector (position jump, ~0 A under demand) → redo step 2, re-home | [partDoc §9.7] |
| CAN bus-off / TX queue full | loop stalls → timeout | `gim_bus_health` every 100 ms; TX non-blocking | [partDoc §9] |
| no thermal telemetry | long holds under load heat the winding unseen | irms guard already in core-gim (warn 0.8, stop 1.2 A rms) | [S22 main.cpp] |

## 6. The three bench tests that settle what remains
1. **FB, done right (timeout 0, menu run mode Position, ±90° and a streamed 2°/s ramp):** (a) v 3, Kp 10, Kd 1, t 1 — does the ~20° stop-short go away with the intended values? (b) same with v = 0, then t = 0, then t = −1 A — are v/t used at all now the timeout is off? (c) Kp 100 and Kp 267/Kd 2.6 (the vendor's own values) on a streamed 2°/s ramp **with v held at 3 rad/s (not the ramp speed)** — does the dead zone shrink with Kp (scaling, §4e) or not (dead zone, §4b)? (d) change menu `p`/`d` to 100/0 and repeat one step (§4f). Before each run confirm the absolute p is mid-window: core-gim prints only p − zero, and at 22:00:07 both drivers read ≈ +716°, the Pmax 2 full-scale edge where host targets clamp at ±12.5 rad.
2. **Pos-3loop (`p` → `v` in the menu), same FB frames,** v = 0.5 then 2 rad/s, 0 → 90°, then a 2°/s streamed ramp: does the peak speed follow v, and does it track slow ramps without stick-slip? If yes, it is the low-CPU alternative to the host loop.
3. **Host loss in F9 with `t2000`:** stream the host loop holding against a hand push, stop sending for 1 s, then resume WITHOUT FC. Read (i) time to release (gives the loop rate: ~50 ms ⇒ 40 kHz, ~100 ms ⇒ 20 kHz), (ii) limp vs brake by hand feel, (iii) whether frames alone restore torque (mbed behaviour) or FC is needed (exit to rest). This defines the safety envelope of the recommended recipe. In the same session, run the host loop at 0.5°/s with host-derived ω (step 3b) to check the slowest sculpture speed.

## 7. Extra ask (coordinator, 22:10): videos and torque-mode host control
- YouTube and bilibili turned up nothing on GDJ4 position mode, the v/t fields, the CAN timeout, Kp/Kd tuning or slow motion. Checked: the 11 YouTube videos in S28 (Steadywin GIM3505/6010/8108 demos, the Tinymovr GIM6010 integration, SWD flashing, CubeMars MIT position loop) and Steadywin's bilibili channel 伺泰威电机 (product intros, 上位机 install, power-off memory) [S28].
- No public source documents F9 + a host position loop on GDJ4. The closest are pyGIM4310's F9 ±2 A demo [S14] and ji zhi's FA + host loop on an external encoder [S13]. Risks: §5.3.
