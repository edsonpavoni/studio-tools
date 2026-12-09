# "Hey Oracle" wake word: how open-source projects do it

Research date: 2026-10-20. This report checks the planned design against real projects. The plan is: Mac built-in mic always on → openWakeWord trained on "Hey Oracle" → Silero VAD ends the command after about 1.5 s of silence → muted while the Oracle speaks. The plan is in `studio/voice/BACKLOG.md`.

How each claim is tagged:
- **[src]**: from the linked page or file, read on 2026-10-20.
- **[measured]**: I ran it on this Mac on 2026-10-20.
- **[unverified]**: my inference or a single weak source. Check before relying on it.

GitHub stars and dates come from the GitHub API on 2026-10-20 (`gh api repos/...`).

---

## 0. Bottom line

The design is sound and matches how most open-source projects work. It needs six changes:

1. **Don't run upstream `openwakeword` on Apple Silicon. Use `pyopen-wakeword`.**
   - Upstream's ONNX backend gives near-zero scores on Apple Silicon ([#336](https://github.com/dscripka/openWakeWord/issues/336)) [src].
   - Its TFLite backend has no macOS arm64 wheel ([#309](https://github.com/dscripka/openWakeWord/issues/309)) [src].
   - `pyopen-wakeword` is Home Assistant's own re-implementation. It ships a universal2 macOS wheel with a bundled `libtensorflowlite_c.dylib`.
   - It ran correctly on this Mac [measured] (§3).
2. **Train with Piper's LibriTTS-R generator, not Voicebox.**
   - The Piper generator has 904 speakers [src]. Voicebox is one cloned voice at about real-time speed.
   - Use Voicebox clips, macOS `say` clips and Edson's real recordings for validation and for the verifier.
3. **1.5 s of silence is long.** Every project surveyed defaults to 0.2–0.7 s. Home Assistant's "relaxed" setting is 1.25 s. 1.5 s is defensible for dictating thoughts to Claude, but add three things:
   - about 1 s of pre-roll;
   - a "no speech starts within 2.5 s → it was a false wake" rule;
   - a hard maximum length.
4. **Add a second stage using the Whisper you already run.**
   - Transcribe the clip including the wake word. If "oracle" isn't in the text, drop it and save it as a hard negative.
   - The TaterTotterson trainer does this to collect false wakes [src].
5. **"Oracle" will appear in everyday audio.**
   - It is the persona's name, so Edson will say "the Oracle". It is also a company name heard on video and news.
   - Put these in `custom_negative_phrases` and mine false positives in shadow mode.
6. **Echo:**
   - Muting while `oracle_say.py` holds its lock, plus a 0.5–1 s tail, is the right call.
   - Don't turn on AVAudioEngine voice processing for the always-on stream. It ducks other audio (Edson's music) [src]. Whether it cancels `afplay` output from another process is unverified.

**Physical blocker to check first:** on Apple-silicon MacBooks, the built-in mic is cut in hardware whenever the lid is closed ([Apple Platform Security](https://support.apple.com/guide/security/hardware-microphone-disconnect-secbbd20b00b/web)) [src]. If the MacBook is ever in clamshell mode with an external display, the built-in mic is gone and the design needs a USB mic.

---

## 1. Project survey

### 1.1 openWakeWord (dscripka)
Repo: https://github.com/dscripka/openWakeWord. 2,857 stars, last push 2025-12-30, last release v0.6.0 on 2024-02-11 [src].

- **Wake engine** [src: [README](https://github.com/dscripka/openWakeWord/blob/main/README.md)]:
  - A frozen melspectrogram stage, then Google's speech-embedding backbone, then a small classifier per wake word.
  - Works on 80 ms frames of 16 kHz int16 audio.
  - CPU: "a single core of a Raspberry Pi 3 can run 15-20 openWakeWord models simultaneously in real-time."
- **Training** [src]:
  - The bundled models were trained on 100 % synthetic speech, with about 30,000 h of negative data.
  - The custom config ([custom_model.yml](https://github.com/dscripka/openWakeWord/blob/main/examples/custom_model.yml)) recommends:
    - positives: "minimum of 20,000 … often 100,000+ is best";
    - `steps: 50000`, `max_negative_weight: 1500`, `target_false_positives_per_hour: 0.2`, `layer_size: 32`;
    - `custom_negative_phrases` for confusable phrases.
  - The [automatic training notebook](https://github.com/dscripka/openWakeWord/blob/main/notebooks/automatic_model_training.ipynb):
    - uses `piper-sample-generator` with `en_US-libritts_r-medium.pt`, MIT room impulse responses, AudioSet and FMA background audio;
    - uses about 2,000 h of precomputed ACAV100M negative features, plus an 11 h false-positive validation set;
    - says training is "only supported on linux";
    - its small demo run "should take ~10 minutes on a free Google Colab instance with a T4 GPU."
  - The quick [Colab](https://colab.research.google.com/drive/1q1oe2zOyZp7UsB3jJiQ1IFn8z5YfjwEb) takes under 1 hour, "but the performance of the model may be low."
- **End of speech:** not part of openWakeWord (it is only a wake-word engine).
- **False wakes** [src]:
  - Default threshold 0.5.
  - The target is under 0.5 false accepts per hour and under 5 % false rejects, measured on the 5.5 h Dinner Party Corpus.
  - An optional Silero VAD gate (`vad_threshold`) only lets a wake through when VAD also hears speech.
  - Optional Speex noise suppression (Linux only).
  - `predict()` has `patience` (N consecutive 80 ms frames above threshold) and `debounce_time` ([model.py](https://github.com/dscripka/openWakeWord/blob/main/openwakeword/model.py)).
  - [Custom verifier models](https://github.com/dscripka/openWakeWord/blob/main/docs/custom_verifier_models.md) are a logistic-regression second stage per speaker:
    - at least 3 positive clips and about 10 s of non-wake speech from each user;
    - the docs call past false activations "one of the most effective ways to reduce false activations";
    - the docs also say it "is not intended to perform the task of speaker verification directly."
  - Shadow-mode tools: [`examples/capture_activations.py`](https://github.com/dscripka/openWakeWord/blob/main/examples/capture_activations.py) and [`examples/mine_false_positives.py`](https://github.com/dscripka/openWakeWord/blob/main/examples/mine_false_positives.py).
- **Echo:** not covered.
- **Mic and distance:** the false-reject tests mix in noise at 5–10 dB SNR and room reverb to simulate far-field audio [src].
- **Reported pitfalls** [src, issues]:
  - [#336](https://github.com/dscripka/openWakeWord/issues/336): the ONNX backend gives scores around 1e-5 on Apple Silicon (M-series, Python 3.10–3.14). The root cause is in the ONNX mel/embedding stage, not the classifier.
  - [#309](https://github.com/dscripka/openWakeWord/issues/309): no `tflite_runtime` wheel for macOS arm64.
  - [#331](https://github.com/dscripka/openWakeWord/issues/331), [#250](https://github.com/dscripka/openWakeWord/issues/250), [#299](https://github.com/dscripka/openWakeWord/issues/299): the official Colab is broken in 2026.
  - [#350](https://github.com/dscripka/openWakeWord/issues/350): one user tuned "Jarvis" on macOS and found threshold 0.25 detected 83 % against 48 % at 0.5. They saw no false positives in 5 minutes. That is a small test.
  - [#335](https://github.com/dscripka/openWakeWord/issues/335): one team followed the augmentation recipe and got about 177 false positives per hour. They blame background mixing on the positives.
  - [#110](https://github.com/dscripka/openWakeWord/issues/110): poor results from `automatic_model_training.ipynb`.
  - License: code is Apache-2.0. The bundled pre-trained models are CC BY-NC-SA 4.0. That is fine for personal use.

### 1.2 Home Assistant: Wyoming, microWakeWord, ESPHome Voice PE

**wyoming-openwakeword**: https://github.com/rhasspy/wyoming-openwakeword. 207 stars, v2.1.0 on 2025-10-28 [src].
- v2.0 switched to [`pyopen-wakeword`](https://github.com/rhasspy/pyopen-wakeword), which uses a precompiled TFLite C library. It also added `--refractory-seconds` ([CHANGELOG](https://github.com/rhasspy/wyoming-openwakeword/blob/main/CHANGELOG.md)) [src].
- `pyopen-wakeword` 1.1.0 on PyPI has a `macosx_15_0_universal2` wheel ([PyPI](https://pypi.org/project/pyopen-wakeword/)) [src].

**microWakeWord**: https://github.com/kahrendt/microWakeWord. 24 stars, last push 2026-07-09. The repo's `created_at` is 2026-07-08, so it looks recreated and the star count is not a fair measure of maturity [unverified].
- **Engine** [src: [README](https://github.com/kahrendt/microWakeWord/blob/main/README.md)]:
  - 40 spectrogram features every 10 ms, a MixConv streaming model run every 30 ms, built for TFLite Micro on an ESP32-S3.
  - "If the model consistently predicts the wake word over multiple windows, then we predict that the wake word has been said."
- **Training** [src]:
  - Uses Piper sample generator and precomputed negative spectrograms on Hugging Face.
  - Training optimises false accepts per hour on ambient audio.
  - The README warns: "Training a model that works well is still very difficult."
- Python wrapper: [`pymicro-wakeword`](https://github.com/OHF-Voice/pymicro-wakeword), 23 stars, universal2 macOS wheel ([PyPI](https://pypi.org/project/pymicro-wakeword/)) [src].
- Home Assistant docs say new wake words need "very powerful hardware and large datasets" ([Voice PE page](https://www.home-assistant.io/voice-pe/)) [src].

**Home Assistant Assist pipeline (server side)**: [assist_pipeline/vad.py](https://github.com/home-assistant/core/blob/dev/homeassistant/components/assist_pipeline/vad.py). The repo has 91.6k stars [src].
- **End of speech** [src]:
  - The VAD is `pymicro-vad` (microVAD), and the audio cleanup is `pyspeex-noise` ([manifest](https://github.com/home-assistant/core/blob/dev/homeassistant/components/assist_pipeline/manifest.json)).
  - `VoiceCommandSegmenter` defaults: `speech_seconds 0.3`, `command_seconds 1.0`, `silence_seconds 0.7`, `timeout_seconds 15.0`, `reset_seconds 1.0`.
  - Speech-probability threshold: 0.2 before the command starts, 0.5 during it.
  - The user-facing "finished speaking" setting maps to 0.7 s (default), 1.25 s (relaxed) or 0.25 s (aggressive).

**ESPHome Voice PE**: https://github.com/esphome/home-assistant-voice-pe. 773 stars, release 26.9.0 on 2026-09-17 [src].
- **Wake engine** [src: [home-assistant-voice.yaml](https://github.com/esphome/home-assistant-voice-pe/blob/dev/home-assistant-voice.yaml)]:
  - microWakeWord on the ESP32-S3, with models okay_nabu, hey_jarvis and hey_mycroft.
  - A separate internal **`stop`** model. It is enabled while a timer rings.
- **False wakes** [src]:
  - The "Wake word sensitivity" select sets a per-model cutoff measured as false accepts per hour on the Dinner Party Corpus. For example, okay_nabu at 0.85 → 0.000/h, 0.69 → 0.376/h, 0.56 → 0.751/h. hey_jarvis is 0.97 → 0.563/h.
  - Scores are averaged over a sliding window. An optional VAD model blocks wakes on non-speech ([ESPHome micro_wake_word docs](https://esphome.io/components/micro_wake_word/)).
- **Echo and barge-in** [src]:
  - The XMOS XU316 does "echo cancellation, stationary noise removal, and auto gain control" ([launch post](https://www.home-assistant.io/blog/2024/12/19/voice-preview-edition-the-era-of-open-voice/)).
  - The launch post says it hears "commands through loud music it is playing."
  - So the wake word **stays live while the device speaks**. A wake during a reply calls `voice_assistant.stop` (barge-in), and media is ducked 20 dB while listening.
- **Mic:** a dual-mic array on the XMOS chip. eeNews quotes far-field pickup "up to 3m" ([eeNews](https://www.eenewseurope.com/en/xmos-powers-open-source-voice-enabled-home-assistant/)) [src]. Home Assistant itself gives no distance figure.

**wyoming-satellite**: https://github.com/rhasspy/wyoming-satellite. 1,239 stars, **archived**. Its README says it is replaced by Linux Voice Assistant [src].
- `--wake-refractory-seconds`.
- Optional Silero VAD (`pysilero-vad`) before streaming.
- WebRTC gain control and noise suppression (`webrtc-noise-gain`), and TTS start/stop hooks ([README](https://github.com/rhasspy/wyoming-satellite/blob/master/README.md)) [src].

**Linux Voice Assistant**: https://github.com/OHF-Voice/linux-voice-assistant. 661 stars, last push 2026-10-01 [src].
- Runs openWakeWord or microWakeWord, with a `stop` model and `--refractory-seconds` default **2.0** ([README](https://github.com/OHF-Voice/linux-voice-assistant/blob/main/README.md)) [src].
- Echo: [docs/enabling_aec.md](https://github.com/OHF-Voice/linux-voice-assistant/blob/main/docs/enabling_aec.md) uses PulseAudio `module-echo-cancel aec_method=webrtc` or PipeWire's echo-cancel module, so the wake word works while audio plays [src].
- Mic advice [src]:
  - "preferably use a far-field microphone-array solution";
  - recommends XMOS boards (Satellite1 with noise suppression, echo cancellation, interference cancellation and gain control), and the ReSpeaker 2-Mic HAT as a budget option.

### 1.3 Rhasspy 2.5 and Rhasspy 3
- **Rhasspy 2.5**: https://github.com/rhasspy/rhasspy. 2,750 stars, **archived** [src].
  - **Wake engines:** Porcupine, Precise, Snowboy, Pocketsphinx, and Raven ([docs](https://rhasspy.readthedocs.io/en/latest/wake-word/)) [src].
    - Raven is template-based: at least 3 WAV clips, `probability_threshold` about 0.1–0.73, `minimum_matches`.
    - Pocketsphinx has the "worst false positive/negative performance."
    - Porcupine custom keyword files "expire after 30 days."
  - **End of speech:** [rhasspy-silence](https://github.com/rhasspy/rhasspy-silence) (archived) uses webrtcvad with `vad_mode 3`, `speech_seconds 0.3`, `silence_seconds 0.5`, `before_seconds 0.5`, `min_seconds 1`, `max_seconds 30` [src].
  - **Echo:** the wake word is "disabled automatically during voice command recording and audio output" via `hermes/hotword/toggleOff` ([docs](https://rhasspy.readthedocs.io/en/latest/wake-word/)) [src].
- **Rhasspy 3**: https://github.com/rhasspy/rhasspy3. 382 stars, **archived**, last push 2023-12-26, "very early developer preview" [src].
  - Wake programs: porcupine1, precise-lite, snowboy.
  - VAD programs: silero, webrtcvad, energy. Silero is the default in the example pipeline ([configuration.yaml](https://github.com/rhasspy/rhasspy3/blob/master/rhasspy3/configuration.yaml)) [src].

### 1.4 OpenVoiceOS and Mycroft
- **ovos-core**: https://github.com/OpenVoiceOS/ovos-core. 297 stars, pushed 2026-10-08.
- **Listener**: [ovos-dinkum-listener](https://github.com/OpenVoiceOS/ovos-dinkum-listener).
- Defaults are in [ovos-config mycroft.conf](https://github.com/OpenVoiceOS/ovos-config/blob/dev/ovos_config/mycroft.conf) [src]:
  - **Wake engine:**
    - `hey_mycroft` uses `ovos-ww-plugin-precise-onnx` with `trigger_level 3` and `sensitivity 0.5`.
    - Fallbacks: wakeforge (HuBERT), then Vosk fuzzy matching on phrases such as "hey mycroft", "hey microsoft" and "hey minecraft".
  - **End of speech:**
    - The VAD plugin is `ovos-vad-plugin-silero` (threshold 0.2), falling back to precise, then webrtcvad, then noise.
    - `silence_seconds 0.5`, `speech_seconds 0.1`, `before_seconds 0.5`, `silence_end 0.7`, `recording_timeout 10`, `recording_timeout_with_silence 3.0`.
  - **False wakes:**
    - `vad_pre_wake_enabled: true` only checks for the wake word when VAD hears speech.
    - An optional `ww_verifiers` plugin (`ovos-ww-verifier-silero`) double-checks each wake.
  - **Echo:**
    - `mute_during_output: false` by default. The config comment says to mute on devices without good noise cancellation, and to leave it off for barge-in.
    - `fake_barge_in: true` lowers output volume while recording.
- **precise-lite plugin**: https://github.com/OpenVoiceOS/ovos-ww-plugin-precise-lite. **Archived**; the README says "precise is no longer maintained" [src].
- **Mycroft Precise**: https://github.com/MycroftAI/mycroft-precise. 965 stars, last push 2023-11-25 [src].
  - A single GRU network. "Training takes lots of data" of real recordings ([README](https://github.com/MycroftAI/mycroft-precise)).
- **openWakeWord plugin**: [ovos-ww-plugin-openWakeWord](https://github.com/OpenVoiceOS/ovos-ww-plugin-openWakeWord) [src].
  - Documents the same tflite-runtime gap on Python 3.12+ (install with `--no-deps`, then use ONNX).
  - Exposes `threshold` and `custom_verifier_models`.

### 1.5 Willow
Repo: https://github.com/HeyWillow/willow. 3,127 stars, release 0.4.3 on 2026-07-21 [src].
- **Wake engine:**
  - Espressif WakeNet through the ESP-SR audio front end (AFE) on an ESP32-S3-BOX.
  - Wake words "Hi ESP" or "Alexa" ([heywillow.io](https://heywillow.io/)) [src].
  - Detection modes 1/2/3-channel at 90 or 95 ([main/audio.c](https://github.com/HeyWillow/willow/blob/main/main/audio.c)) [src].
  - Custom wake words: Espressif trains them over 2–3 weeks, from at least 20,000 corpus entries from about 500 speakers, for a one-time fee ([ESP-SR docs](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/wake_word_engine/ESP_Wake_Words_Customization.html)) [src].
- **End of speech:** AFE VAD with `vad_mode 3` and `vad_timeout` **300 ms**; `stream_timeout 5 s` [src: audio.c].
- **Echo:** `aec_init` true and `se_init` (blind source separation) true. Two mics plus one playback reference channel [src: audio.c].
- **Distance:** "wake and speech recognition from roughly 25 feet away" ([heywillow.io](https://heywillow.io/)) [src, vendor claim].
- **False wakes:** "low false activation", with no number given.

### 1.6 Picovoice Porcupine
Repo: https://github.com/Picovoice/porcupine. 4,957 stars, v4.0 on 2025-12-11 [src].
- **Engine:** proprietary DNN with SDKs for macOS arm64, Linux, Windows, iOS and others. It claims to be "11.0 times more accurate and 6.5 times faster" than PocketSphinx and Snowboy on a Raspberry Pi 3 ([README](https://github.com/Picovoice/porcupine)) [src].
- **Training:** custom words are made in Picovoice Console. There is no training data to prepare.
- **False wakes:** a `sensitivity` setting (0–1).
- **End of speech and echo:** not in Porcupine. Picovoice sells Cobra VAD separately. One demo using both is [garbit/whisper-voice-assistant](https://github.com/garbit/whisper-voice-assistant).
- **Pricing:** a Home Assistant forum post (2026-06-04) quotes a Picovoice email:
  - "After Free Tier AccessKeys are disabled on June 30, 2026, features using those keys will stop working."
  - "There is no non-commercial tier planned."
  - Source: [HA community](https://community.home-assistant.io/t/fyi-picovoice-confirmed-free-tier-accesskeys-will-stop-working-after-june-30-2026/1012744). This is the only source [src, single source].
  - The SDK "does not run without a valid key." **That rules Porcupine out for this project.**

### 1.7 Assistants that work on a Mac (wake word + VAD + STT loop)
**Finding:** there is no popular macOS-only open-source assistant with an always-on wake word. The well-starred options are cross-platform Python libraries that run on a Mac. The macOS-only repos found have 0–350 stars.

- **RealtimeSTT**: https://github.com/KoljaB/RealtimeSTT. 10,195 stars, pushed 2026-10-18 [src].
  - **Wake engine:** Porcupine or openWakeWord (`wakeword_backend`). openWakeWord defaults to the **onnx** backend, which hits #336 on Apple Silicon [inference].
  - **End of speech:** two VADs, WebRTC (sensitivity 3) and Silero (sensitivity 0.4).
  - **Defaults** ([audio_recorder.py](https://github.com/KoljaB/RealtimeSTT/blob/master/RealtimeSTT/audio_recorder.py)) [src]:
    - `post_speech_silence_duration 0.6`, `min_length_of_recording 0.5`, `pre_recording_buffer_duration 1.0`;
    - `wake_words_sensitivity 0.6`, `wake_word_timeout 5.0`, `wake_word_buffer_duration 0.1`.
- **huggingface/speech-to-speech**: https://github.com/huggingface/speech-to-speech. 13,515 stars [src].
  - Silero VAD v5, then Parakeet or MLX Whisper, then an MLX LLM, then Qwen3-TTS through mlx-audio on Apple Silicon ([README](https://github.com/huggingface/speech-to-speech)).
  - No wake word: it is turn-based.
- **GLaDOS**: https://github.com/dnhkng/GLaDOS. 5,750 stars [src].
  - 32 ms VAD chunks and a **416 ms** silence gap. If the user resumes speaking, the pending reply is cancelled. Playback can be interrupted.
  - The README says "macOS support remains experimental."
- **Pipecat**: https://github.com/pipecat-ai/pipecat. 16,627 stars [src].
  - VAD defaults: `confidence 0.7`, `start_secs 0.2`, `stop_secs 0.2`, `min_volume 0.6` ([vad_analyzer.py](https://github.com/pipecat-ai/pipecat/blob/main/src/pipecat/audio/vad/vad_analyzer.py)).
  - Pairs this with [smart-turn](https://github.com/pipecat-ai/smart-turn) (1,626 stars). Smart-turn is an 8M-parameter model on Whisper-tiny that runs "only … during periods of silence" to decide whether the speaker has finished.
- **dustinrouillard/voice-control** (3 stars, macOS, Rust): https://github.com/dustinrouillard/voice-control [src].
  - openWakeWord every 80 ms, then Silero VAD, then whisper.cpp.
  - `grace_ms 2500` (how long the command may take to start), `silence_ms 700`, `max_ms 8000`, 900 ms pre-roll.
  - It explains the pre-roll problem: the wake word is inside the buffer, so trailing silence alone would end the capture about 700 ms after the wake word. Silence only counts once the command has started; otherwise the grace timer drops the wake as false.
  - Low maturity, but the best write-up of this edge case.
- **mediar-ai/fazm**: https://github.com/mediar-ai/fazm. 347 stars, macOS voice agent with WhisperKit and Core ML [src].
  - A comment by its author on #309 suggests on-device SFSpeechRecognizer instead of a separate wake-word engine. That claim is unverified.
- **TaterTotterson/microWakeWord-Trainer-AppleSilicon**: https://github.com/TaterTotterson/microWakeWord-Trainer-AppleSilicon. 78 stars, pushed 2026-10-18 [src].
  - A signed macOS app that trains paired microWakeWord and openWakeWord models on Apple Silicon.
  - It saves wake captures, transcribes them with faster-whisper or MLX Whisper, files clips "only when STT returns text and the configured wake phrase is absent" as negatives, and retrains.
  - Its openWakeWord sibling ([TaterTotterson/openWakeWord-Trainer](https://github.com/TaterTotterson/openWakeWord-Trainer)) says: "Full synthetic model training is still happiest on Linux/NVIDIA" and Apple MPS is "best-effort."

### 1.8 openWakeWord training forks from 2026 (the upstream notebook is broken)
- **alfiedennen/openwakeword-colab-2026**: https://github.com/alfiedennen/openwakeword-colab-2026. 8 stars [src].
  - Fixes about 8 breakages. Takes "~75-90 min on Colab Pro" with an L4, about 2.5 h on a free T4.
  - Defaults: `n_samples 2000`, `steps 20000`, `target_false_positives_per_hour 0.5`, `max_negative_weight 1500`. Exports **ONNX only** (`tflite_export False`).
  - Its author warns that a simpler trainer "fired every 2-3 seconds on background noise in production."
- **Dethon/openwakeword-training**: https://github.com/Dethon/openwakeword-training. Linux plus NVIDIA, about 35 GB of disk, data download about 1 h / 33 GB [src].
  - Found that `augmentation_rounds > 1` silently truncates the data.
  - Found that the GPU melspectrogram path differs from the CPU path.
  - Measured a 24 h false-activation baseline of 0.460/h, which "trigger-level 2" (patience 2) cut by 64 %.
  - Wake words under loud music scored about 0.001 in every model generation.
  - Notes that training data licenses make models personal-use only.
- **lgpearson1771/openwakeword-trainer**: https://github.com/lgpearson1771/openwakeword-trainer. 17 stars, WSL2/Linux with CUDA [src].

---

## 2. Comparison table

| Project | Wake engine | End of speech | False-wake controls | Echo / barge-in | Status |
|---|---|---|---|---|---|
| openWakeWord | mel → embedding → small classifier; 80 ms frames | not included | threshold 0.5, `patience`, `debounce_time`, Silero gate, custom verifier | none | 2.9k★, last release Feb 2024 |
| HA Assist + Voice PE | microWakeWord on device / oWW on server | microVAD; 0.7 s silence (0.25 / 1.25 options); 15 s max | per-model cutoffs tuned to false accepts per hour; sliding window; VAD | XMOS AEC; wake word live during TTS; `stop` word; 20 dB duck | active (Sep 2026) |
| Linux Voice Assistant | oWW / mWW | via HA | refractory 2.0 s | PulseAudio/PipeWire WebRTC AEC | active |
| Rhasspy 2.5 / 3 | Porcupine, Precise, Raven, Snowboy… | webrtcvad, 0.5 s silence, 30 s max / Silero | thresholds, Raven min matches | wake word off during output | archived |
| OVOS | precise-onnx (trigger 3), wakeforge, vosk | Silero 0.2; 0.5 s silence; 10 s max | VAD pre-gate, verifier plugin | mute optional; fake barge-in ducking | active, small |
| Willow | ESP WakeNet | AFE VAD, 300 ms | WakeNet 90/95 modes | AFE AEC + BSS | 3.1k★ |
| Porcupine | proprietary | (Cobra, sold separately) | sensitivity | none | free tier ended 2026-06-30 |
| RealtimeSTT | Porcupine / oWW | WebRTC + Silero, 0.6 s | sensitivity 0.6, 5 s wake timeout | none | 10k★ |
| voice-control (macOS) | oWW | Silero; 2.5 s grace, 0.7 s silence, 8 s max | grace timeout drops false wakes | n/a | 3★ |

---

## 3. What I measured on this Mac (2026-10-20)

Setup:
- Python 3.14.7, a fresh venv.
- `pip install pyopen-wakeword pymicro-wakeword` installed pyopen-wakeword 1.1.0 and pymicro-wakeword 2.5.0, both from universal2 wheels.
- Test clips from macOS `say` at 16 kHz int16, voices Samantha and Daniel, each padded with 1 s of silence.
- The built-in **hey_jarvis** models of both engines, fed 10 ms chunks.

| Clip | openWakeWord max score | microWakeWord max score |
|---|---|---|
| "Hey Jarvis, what time is it?" (Daniel) | 0.996 | 0.906 |
| same (Samantha) | 0.999 | 0.996 |
| "…the market was quiet, hey Oracle." (Daniel) | 0.006 | 0.000 |
| same (Samantha) | 0.001 | 0.000 |

- Both engines together processed about 4 s of audio in about 0.14 s, roughly 3–4 % of real time on one core. That was a file batch; live CPU use was not measured.
- So `pyopen-wakeword` runs natively and correctly on Apple Silicon. It avoids both #336 and #309.
- `OpenWakeWord.from_model(path)` loads any custom `.tflite` classifier [measured, read the installed source].
- Caveats:
  - `OpenWakeWordFeatures.from_builtin()` must be used for the feature stage.
  - There is a harmless `__del__` warning when it is constructed wrongly.
  - The library has **no patience or refractory logic**, so we write that ourselves.

---

## 4. Recommendation for the Mac design

### 4.1 Wake engine
- **openWakeWord-format model, run through `pyopen-wakeword`** inside a small Python daemon, or ported to Swift later.
  - It is free, Apache code, local, and verified here.
  - It shares the Home Assistant ecosystem's training tools.
- Avoid:
  - upstream `openwakeword` on macOS (#336 ONNX near-zero scores, #309 no TFLite wheel);
  - Porcupine (free keys disabled 2026-06-30, single source);
  - Precise (unmaintained).
- microWakeWord is the alternative. It is smaller and Home Assistant's newer path, but the authors say it is harder to train well, and it is built for microcontrollers, which a Mac doesn't need.
- The training forks output ONNX by default, and pyopen-wakeword needs `.tflite`. Two ways to bridge that:
  - **(a)** Export `.tflite` too: upstream `train.py` does it through onnx_tf, and Dethon uses `onnx2tf`.
  - **(b)** Run the custom ONNX classifier in onnxruntime on embeddings from pyopen-wakeword's TFLite feature stage. #336 says the ONNX classifier itself behaves; only the ONNX mel/embedding stage is broken. **This route is untested.**

### 4.2 Training "Hey Oracle"
- **Phrase:** "Hey Oracle" is 4 syllables. Home Assistant advises 3–4 uncommon syllables, and says to spell it phonetically if the TTS mispronounces it ([HA docs](https://www.home-assistant.io/voice_control/create_wake_word/)) [src].
  - Listen to the Piper output first. Try "hey oracle" and "hey or-uh-kul".
- **Tooling, in order of preference:**
  1. **[alfiedennen/openwakeword-colab-2026](https://github.com/alfiedennen/openwakeword-colab-2026)** on Colab Pro with an L4. It is the one 2026 notebook known to run end to end. It takes about 75–90 min at its default 2,000 samples [src]. Change these settings:
     - `n_samples` 20,000, matching upstream's "minimum of 20,000"; `n_samples_val` 2,000;
     - `steps` 50,000; `target_false_positives_per_hour` 0.2; `max_negative_weight` 1500;
     - turn on the tflite export.
     - With 10× the samples, expect **several hours** [unverified estimate: clip generation and augmentation grow with sample count].
     - First run 2,000 samples as a quick smoke test, then do the full run.
  2. Local Linux plus NVIDIA: [Dethon/openwakeword-training](https://github.com/Dethon/openwakeword-training) (about 35 GB of disk, data about 1 h).
  3. Apple Silicon native: [TaterTotterson/openWakeWord-Trainer](https://github.com/TaterTotterson/openWakeWord-Trainer) is "best-effort". Its own README recommends NVIDIA for the final run. Good for the verifier and the retrain loop.
- **Positives:** use [piper-sample-generator](https://github.com/rhasspy/piper-sample-generator) (`pip install piper-sample-generator`) with `en_US-libritts_r-medium.pt`. It mixes 904 LibriTTS speakers, and the README says to keep `--max-speakers` below 904. Vary `--length-scales` for speaking speed [src].
- **Don't use Voicebox for the bulk set.** It is one cloned voice at about real-time speed, so 20,000 clips would take hours and give no speaker variety. A model trained on one voice learns that voice.
- **Use Voicebox and `say` clips (about 50 different `say` voices), plus 20–50 real recordings of Edson** at desk distance with typical room noise, for:
  - (a) the false-reject validation set;
  - (b) the openWakeWord custom verifier, which needs at least 3 positives and about 10 s of negative speech per speaker [src];
  - (c) Dethon-style `real_clip_sources` injection [src].
- **Negatives:**
  - The standard set: ACAV100M features (about 2,000 h), the 11 h validation set, MIT room impulse responses, AudioSet and FMA [src].
  - Plus `custom_negative_phrases`: "oracle", "the oracle", "hey Laura", "hey Aurora", "miracle", "auricle", "Oracle database", "hey Carol", "hey Oreo".
  - Plus negatives in the Oracle voice: sentences containing "Oracle" generated with Voicebox. The Oracle may say her own name.
  - Choosing the confusable list is my judgement, not a sourced list.
- **Watch the augmentation:** #335 found that background mixing on positives pushed false positives to about 177/h. Check false positives per hour on the validation set before deploying [src].

### 4.3 VAD and endpointing
- Silero VAD v5/v6 (MIT): 512-sample (32 ms) chunks at 16 kHz, under 1 ms per chunk on one CPU thread ([silero-vad](https://github.com/snakers4/silero-vad)) [src].
- Suggested settings, based on the projects above:
  - **Pre-roll ring buffer about 1.0 s**, as in RealtimeSTT (1.0 s) and voice-control (0.9 s). "Hey Oracle, open the…" is often one breath.
  - **Start grace about 2.5 s:** if no speech starts after the wake word ends, drop it as a false wake (voice-control pattern).
  - **Speech threshold:** about 0.5 during the command. Home Assistant uses 0.5 during and 0.2 before; OVOS uses 0.2. Speech must last at least 0.3 s to count (Home Assistant, Rhasspy).
  - **Silence to end: 1.0–1.5 s.**
    - Surveyed defaults are 0.2 s (Pipecat with smart-turn), 0.3 s (Willow), 0.416 s (GLaDOS), 0.5 s (Rhasspy, OVOS), 0.6 s (RealtimeSTT) and 0.7 s (Home Assistant, voice-control). The longest is Home Assistant "relaxed" at 1.25 s.
    - 1.5 s suits slow, thoughtful dictation to Claude, but every reply feels about 1 s slower.
    - Start at 1.2 s and tune in shadow mode. A later option is smart-turn, which ends sooner when the sentence is grammatically complete.
  - **Hard maximum 30–60 s.** Home Assistant uses 15 s, OVOS 10 s, Rhasspy 30 s. Messages to Claude run longer than smart-home commands.
- Audio format: the Mac mic delivers 44.1 or 48 kHz float. Resample to **16 kHz mono int16** for both the wake word and VAD, and feed 10 ms chunks to pyopen-wakeword.

### 4.4 False-wake mitigation (layered)
1. **Threshold plus patience:** start at 0.5 with patience 2 (two consecutive 80 ms frames). Dethon measured a 64 % cut with trigger level 2 [src]. Tune the threshold from shadow-mode logs; #350 found 0.5 can be conservative [src].
2. **Refractory:** 2 s, the Linux Voice Assistant default [src].
3. **VAD gate:** only accept a wake if Silero also scores speech in the same window. openWakeWord's `vad_threshold` and OVOS `vad_pre_wake_enabled` do this [src].
4. **Whisper check (the second stage):** Whisper large-v3 already runs. Transcribe the pre-roll plus command. If no token fuzzy-matches "oracle" (e.g. "oracle", "orical", "oracles"), discard the clip silently and save it to `negatives/` for the next retrain. This is the Tater auto-training pattern [src].
   - It also removes the empty-audio case, where Whisper is known to invent text such as "Thank you" ([openai/whisper#679](https://github.com/openai/whisper/discussions/679)) [src].
   - Strip "Hey Oracle" from the text before it reaches the inbox.
5. **Custom verifier** (openWakeWord, logistic regression on Edson's voice) only if steps 1–4 aren't enough. It makes the system ignore other voices, which is fine for a single-user studio [src].
6. **Shadow mode first**, as already planned:
   - Log wake scores and save 3 s clips around each would-be wake using `capture_activations.py`.
   - Run `mine_false_positives.py` on hours of Edson's typical audio (music, YouTube, calls) and add the hits as negatives [src].
   - Target: Home Assistant ships at up to about 0.5–0.6 false accepts per hour on the Dinner Party Corpus at default settings [src]. For a studio, under 1 false wake per day is a reasonable personal goal [judgement].

### 4.5 Echo handling on macOS
- **Current reality** (from `studio/voice/README.md`): the Oracle's TTS plays through **`afplay` in a separate process**, usually into AirPods. With AirPods in, the built-in mic hears almost nothing of the TTS.
- **Recommended:**
  - Gate the wake word and VAD **off while `oracle_say.py` holds its lock, plus a 0.5–1 s tail** for room reverb and audio buffers.
  - Rhasspy disables the wake word during output, and OVOS offers `mute_during_output` for devices without good noise cancellation [src].
  - Cost: no barge-in. Interrupting the Oracle needs the AirPods press, or a later Home Assistant-style "stop" model.
- **AVAudioEngine voice processing** (`inputNode.setVoiceProcessingEnabled(true)`): do not use it for the always-on stream.
  - Apple's WWDC19 talk says voice processing removes audio coming from the device and needs both the input and output nodes in that mode. It cannot be turned on while the engine runs ([WWDC19 510](https://developer.apple.com/videos/play/wwdc2019/510)) [src].
  - It **ducks other audio**. WWDC23 added `voiceProcessingOtherAudioDuckingConfiguration` to control that ([WWDC23 10235](https://developer.apple.com/videos/play/wwdc2023/10235)) [src]. Left on all day, it would turn down Edson's music.
  - Developers report surprises [src, secondary]:
    - the input arrives as 3 channels;
    - configuration-change notifications cause restart loops;
    - only 44.1 kHz works on macOS;
    - ScreenCaptureKit system audio was ducked to about −51 dB.
    - Sources: [Navi PR #38](https://github.com/LiamCarlin/Navi/pull/38), [OpenAI forum](https://community.openai.com/t/audio-notes-for-openai-realtime-on-apple-platforms/1108404), [dev.to](https://dev.to/thehwang/building-a-100-local-meeting-transcription-app-for-macos-with-whispercpp-and-screencapturekit-33m7), [GetStream #1364](https://github.com/GetStream/stream-video-swift/issues/1364).
  - **Unverified:** whether macOS voice processing cancels another process's audio, such as `afplay`. Sources disagree.
  - If barge-in is wanted later: play the TTS **through the same AVAudioEngine** that records, set the ducking to `.min`, and test.
- **5-minute test to add to the plan:**
  1. With AirPods out, play an Oracle line through the speakers while logging the wake score and Silero probability.
  2. Repeat with AirPods in.
  3. This tells us whether the mute gate is needed at all when AirPods are worn.

### 4.6 Mic and distance
- **MacBook built-in mic:** desk range only. It is cut when the lid is closed [src: Apple].
- **For the whole studio**, use a far-field USB array with an on-board DSP:
  - ReSpeaker USB Mic Array v2.0: XMOS XVF-3000, 4 mics, beamforming, noise suppression, de-reverberation and AEC, UAC 1.0 with no driver on Mac, and a 1-channel "processed audio for ASR" firmware.
  - The XVF3800 version claims 5 m pickup.
  - Source: [Seeed wiki](https://wiki.seeedstudio.com/ReSpeaker_Mic_Array_v2.0/) [src].
  - The array's on-board AEC most likely only cancels audio played through the array's own output [unverified].
- Distances quoted elsewhere: Voice PE "up to 3 m" (eeNews), Willow "roughly 25 feet" (vendor). Both are vendor claims.
- From Dethon [src]: wake words under music louder than the speaker failed in every model generation. Pause or duck music to wake reliably, or rely on the AirPods press when music is loud.

### 4.7 Pitfalls people report (checklist)
- Lid closed means no built-in mic (Apple hardware disconnect).
- openWakeWord ONNX backend near-zero scores on Apple Silicon (#336); no `tflite_runtime` wheel for macOS arm64 (#309). Use pyopen-wakeword.
- The official Colab is broken in 2026 (#331, #250, #299). Use the 2026 fork or Dethon's patches.
- `augmentation_rounds > 1` silently truncates the data; the GPU mel path differs from CPU (Dethon).
- Augmentation can raise false positives by a lot (#335). A balanced test split "lied" about production (alfiedennen).
- The default 0.5 threshold may cost a lot of recall in noise (#350). Tune from logs.
- Pre-roll and endpoint: the wake word is inside the buffer, so silence must only count after the command starts (voice-control).
- Music louder than speech defeats openWakeWord (Dethon).
- Voice processing ducks other audio, takes 3-channel or 44.1 kHz input, and needs the engine stopped to enable.
- Licensing: the pre-trained openWakeWord models and the training data are non-commercial. Fine here; matters if this ever ships.
- Porcupine free keys are dead since 2026-06-30 (single forum source).

---

## 5. Revised plan (replaces BACKLOG step list)
0. Confirm the MacBook lid stays open during studio use, or buy a USB array.
1. Build the daemon with pyopen-wakeword, Silero VAD and the Whisper check. Run it in **shadow mode** with a stock model ("hey_jarvis") to test the plumbing and log scores. That is about half a day, matching the BACKLOG estimate.
2. Train "Hey Oracle":
   - a 2,000-sample smoke run on Colab (about 1.5 h), then a 20,000-sample run (several hours, unverified);
   - include the confusable negatives;
   - export `.tflite`.
3. Shadow-mode "Hey Oracle" for 1–2 days. Collect false wakes and misses. Tune threshold, patience and silence.
4. Retrain with the mined negatives and Edson's real clips. Go live with the Whisper check on.
5. Only if needed: a custom verifier, a USB far-field array, or barge-in through same-engine voice processing.
