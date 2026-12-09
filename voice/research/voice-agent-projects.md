# Wake words and hands-free loops in voice-driven agent projects

Research for the "Hey Oracle" wake word. Done 2026-10-20.

Star counts and "last push" dates were read from the GitHub API on 2026-10-20 (`gh api repos/<owner>/<repo>`). "Last push" means the most recent push to any branch. Claims about closed products come from their own marketing pages and are marked as such.

## Our setup, for reference

- **Input:** an AirPods single press starts and stops recording on the MacBook's built-in mic (`OracleEars.swift`). `ears_transcribe.py` transcribes with mlx-whisper large-v3, drops silent or looping takes, and appends one line to `~/.cache/oracle_inbox.txt`. MsCurator watches that file with a Monitor.
- **Output:** the Stop hook (`speak_hook.py`) speaks the 🔊 lines through `oracle_say.py` (Voicebox, Qwen3-TTS 0.6B, Oracle voice). `oracle_say.py` already holds a lock file, `~/.cache/oracle_say.lock`, while it speaks.
- **Plan already in `BACKLOG.md`:**
  - an always-on Mac mic running openWakeWord, trained on "Hey Oracle" samples made with Voicebox;
  - a tink sound, then recording until about 1.5 s of silence (Silero VAD);
  - the mic muted while `oracle_say.py` speaks;
  - shadow mode first, speaker verification later.

This report checks that plan against what others have built.

---

## 1. Project by project

### 1.1 mbailey/voicemode

**1,408 stars · last push 2026-10-17 · 63 open issues** ([repo](https://github.com/mbailey/voicemode))

This is the most-used Claude Code voice project, and it is an MCP server. Claude calls a `converse` tool that speaks, then listens ([README](https://github.com/mbailey/voicemode#readme)).

- **Wake / activation:** there is no wake word yet. Each turn is a tool call the agent makes. The author confirms that turn-based `/voicemode:converse` is the default ([#358](https://github.com/mbailey/voicemode/issues/358)).
  - A wake word is the open "north star" issue [#485](https://github.com/mbailey/voicemode/issues/485), opened 2026-06-26. It merged three older requests: [#58](https://github.com/mbailey/voicemode/issues/58) (wake word), [#457](https://github.com/mbailey/voicemode/issues/457) (ambient always-on) and [#210](https://github.com/mbailey/voicemode/issues/210) ("over" as a spoken end-of-turn word).
  - The plan in #485 has a lightweight always-on detector ("e.g. openWakeWord / Porcupine") gating STT, a Silero-gated ambient loop "with mic gating so the assistant doesn't hear itself", and an optional "over" word.
  - In 2025 the author spiked a wake and end-phrase branch built on whisper.cpp's `whisper-stream`, called `let-me-finish` ([#58](https://github.com/mbailey/voicemode/issues/58)). A contributor measured that approach at "~15-40% CPU continuous" and proposed "Stage 1: openWakeWord (2-5% CPU, always-on) → Stage 2: whisper-stream (on-demand)" (same thread).
- **End of turn:** WebRTC VAD with a fixed silence threshold. `VOICEMODE_SILENCE_THRESHOLD_MS` defaults to 1000, and `VOICEMODE_VAD_AGGRESSIVENESS` defaults to 3 ([config.py](https://github.com/mbailey/voicemode/blob/master/voice_mode/config.py)).
  - Users complain that a pause to think ends the turn: "if I pause VAD kicks in, starts processing my message and I can't interject again" ([#312](https://github.com/mbailey/voicemode/issues/312)).
  - One user built a workaround: Vosk listens for "... over" and sends `skip-forward` to end the turn (#312, comment of 2026-07-08).
- **Self-trigger:** the loop is half-duplex. The mic is only open in the listen phase of `converse`.
- **Barge-in and push-to-talk work:**
  - The feature request for barge-in is [#211](https://github.com/mbailey/voicemode/issues/211).
  - Barge-in PRs [#238](https://github.com/mbailey/voicemode/pull/238) and [#268](https://github.com/mbailey/voicemode/pull/268) were closed. [#281](https://github.com/mbailey/voicemode/pull/281) is still open. It fixes a bug where only about 0.5 s of audio survived an interrupt and STT produced nonsense like "are.", "This." and "Bye.".
  - What shipped is a **control channel** ([PR #484](https://github.com/mbailey/voicemode/pull/484)), described in #312. `voicemode control pause|resume|stop|skip_forward` runs over a Unix socket, and "`stop` lands under ~200 ms".
  - **macOS media keys and a Bluetooth headset's play/pause** were bound to that channel through Hammerspoon ([PR #486](https://github.com/mbailey/voicemode/pull/486)). Next cuts the speech. Play/Pause pauses VoiceMode only while a converse is live.
  - A user points out that `skip_forward` already acts as press-to-barge-in plus press-to-end-turn. Only a held "hold-to-talk" is missing ([#312](https://github.com/mbailey/voicemode/issues/312), rwunsch, 2026-09-06).
- **Routing into the agent:** the reply comes back as the MCP tool result. The project's limit is that the agent must call the tool; nothing pushes speech in from outside.
- **Complaints:**
  - VAD cuts off pauses ([#312](https://github.com/mbailey/voicemode/issues/312)).
  - Noisy places break silence detection ([#210](https://github.com/mbailey/voicemode/issues/210)).
  - Long replies cannot be interrupted ([#211](https://github.com/mbailey/voicemode/issues/211)).
  - `stop` sometimes loops: "`Calling voicemode N times…` … tokens are consumed but nothing happens" (#312).
  - The wake-word branch was hard to install ([#58](https://github.com/mbailey/voicemode/issues/58)).

**Two lessons from #485 matter directly to us.** Both come from jp-cruz, who builds [ConvoBox](https://github.com/LegionForge/convobox):

1. **The state machine they used:** "listening → transcribing → injecting → waiting → speaking → listening, with the mic gated (not just ignored) during waiting/speaking".
   - A "keep it brief" instruction mattered a lot, because "a 50-line reply becomes a minute of TTS".
   - Even with AEC on, they hit "20 false barge-ins in about 90 seconds". Their advice: add "a rate-limit or minimum-gap-since-last-response check".
2. **A Claude Code background monitor line was treated as background context, not as a turn.** They emitted `[VOICE INPUT] The user just said out loud: What is 47 times 6?`. Claude "noticed it … but didn't answer it — it asked for human confirmation before proceeding". This was Claude Code 2.1.238 in default permission mode.
   - **Our inbox runs on a Monitor too.** Their test was different, though: a plugin's `monitors/monitors.json` background monitor that the session never asked for. MsCurator starts her own Monitor on instruction and is told that each line is Edson speaking, so our risk is lower. It is still a known weak point. See the Stop-hook pattern in 1.4.

### 1.2 ahmadriaz110/claude-voice-agent

**0 stars · created 2026-09 · last push 2026-09-18** ([repo](https://github.com/ahmadriaz110/claude-voice-agent))

This is one person's daily setup, documented in unusual detail. It is built on voicemode 8.12.0 plus patches and drives the Claude **desktop app**.

- **Wake / activation:** there is no dedicated wake-word model.
  - An energy-gated "burst" detector gets the audio. Each burst of speech is sent to local Whisper with `language=en` and the prompt `"Hey Claude."`. The text is then matched against a list of phrases.
  - That list includes real mis-hearings seen on their mic: "hey clause", "hey cloud", "egg lard", "hey clyde", "a cloth", "dick lord" and others ([bargein_daemon.py](https://github.com/ahmadriaz110/claude-voice-agent/blob/main/daemon/bargein_daemon.py), `WAKE_PHRASES`).
  - On top of that is a speaker check. The task brief said resemblyzer, but the primary model is **ECAPA-TDNN** (speechbrain). **resemblyzer is only the fallback** ([README, Components](https://github.com/ahmadriaz110/claude-voice-agent#components)).
  - Settings worth copying:
    - `WAKE_HANGOVER_S = 1.6`, so "hey Claude [pause] open the site" stays one burst;
    - `WAKE_COOLDOWN_S = 3.0`, cut from 8 because a second "hey Claude" was being dropped;
    - `CMD_WINDOW_S = 4.0`, where a phrase-less follow-up from the enrolled speaker counts as the command;
    - `CONTINUE_S = 2.5`, so speech right after a listen window closes still counts.
  - Whisper had to be forced to English because a 1 s clip of "hey Claude" came out as Hindi (code comments).
- **End of turn:**
  - The patched voicemode takes its noise floor "from non-speech frames only". Upstream sampled it from your own first words.
  - Silence is set to **1.8 s** "so people who pause to think are not cut off" ([README](https://github.com/ahmadriaz110/claude-voice-agent#speaker-verification-and-interrupts)).
- **Self-trigger and barge-in:** this design assumes **speakers**. The README says "the mic hears the TTS through the speakers, so loudness cannot decide what an interruption is".
  - The daemon embeds the last 1.7 s and compares it with **your print** and with **a print of the TTS voice**.
  - Measured scores:
    - you: 0.5–0.8 when clean, and 0.3–0.4 when talking over the TTS;
    - the TTS: about 0.07;
    - other people or a video in the room: 0.0–0.1.
  - A stop goes as one JSON line to voicemode's `control.sock`. They found that the CLI "cost about 3 s per stop".
  - Other lessons: only cut speech whose tool call started *before* the injection landed, or "it was cutting every answer at 1.5 s". A 2 s pre-roll ring buffer keeps the first syllables.
- **Routing:** text is pasted into the Claude desktop composer through the macOS Accessibility (AX) API, and a Return is posted. The prefix is `[voice] `, "so the agent can tell mic-originated text from typed text and confirm anything destructive".
  - Injected text is saved to `inject_pending.jsonl` before delivery and replayed after a restart.
  - There is a retry queue and a delivery marker.
- **Complaints and known limits** (its own [Known limits](https://github.com/ahmadriaz110/claude-voice-agent#known-limits)):
  - Injections only arrive at Claude's next tool boundary.
  - Audio playing in the room delays acceptance "by a second or two".
  - Whisper turned one call into "one sentence repeated 280 times".
  - A PortAudio -9986 error makes the wake word go deaf, so a launchd job restarts the daemon.

**Caution for us:** ECAPA works here because the TTS voice (Kokoro) is a *different person* from the user. If the Oracle voice is cloned from Edson, a speaker check probably cannot tell him from the TTS. `README.md` says the Oracle was cloned from `oracle/source/`, described as "Edson's recordings of the voice", which does not say whose voice it is. This depends on that answer, which I don't have.

### 1.3 Bol ("hey Bol"), Ski, Heard ("Hey Parrot")

**Bol, abhiyan100/bol: 1 star · last push 2026-09-04 · MIT** ([repo](https://github.com/abhiyan100/bol))

- **Wake:** "hey Bol", detected by a **5 MB sherpa-onnx keyword spotter**, with Silero VAD and Parakeet-MLX STT, all local ([README, How it works](https://github.com/abhiyan100/bol#how-it-works)).
  - Hold right Option is the backup "for noisy rooms".
  - They turned off a one-syllable trigger by default because it "false-fires in a real room" ("type" fires inside "prototype").
- **End of turn:** a fixed pause, `pause_ms = 2000`.
  - Enter is never pressed automatically. You say **"send it"**, and after a paste Bol "listens ten seconds for it". "Scratch that" clears the input.
- **Follow-up window:** `awake_s = 0` by default. Setting it to 60 means "follow-ups need no trigger word for a minute" ([Configure](https://github.com/abhiyan100/bol#configure)).
- **Routing:** it pastes into whatever app has focus. Claude Code hooks (Stop, PostToolUse, Notification) tell it exactly when a turn ends; nothing is scraped from the screen. Talk-back speaks a summary from a local 1.2B model.
- **Self-trigger:** not documented. The maker says the mic "stays open while it runs" ([Product Hunt, maker's description](https://www.producthunt.com/products/bol)).
- **Complaints:** none visible; the Product Hunt page has no user reviews.

**Ski (heyski.io): closed product · release repo [pattern-ai-labs/ski-releases](https://github.com/pattern-ai-labs/ski-releases) has 14 stars, last push 2026-09-09**

- **Activation:** a **hotkey**, or fn/globe held as push-to-talk. **There is no wake word**, which corrects the task brief.
- **Claimed features:** "Smart end-of-speech", "Full-duplex echo cancel" and "Full-duplex barge-in … on open speakers — no push-to-talk" ([heyski.io](https://heyski.io)). **No method is published.**
- **Routing:** "a small skill your agent already understands", and "the widget and your agent talk through plain files inside your own project" (heyski.io). That is close to our inbox file.
- **Launch:** Product Hunt on 2026-07-30. No reviews yet ([Product Hunt](https://www.producthunt.com/products/ski)).

**Heard, heardlabs/heard: 208 stars · last push 2026-10-16 · Apache 2.0** ([repo](https://github.com/heardlabs/heard))

- **The open repo only speaks.** It installs Stop, PreToolUse, PostToolUse and UserPromptSubmit hooks and speaks a short *summary*, not the whole reply. "Hooks return immediately, so Claude Code never waits on speech" ([README](https://github.com/heardlabs/heard#readme)).
- **"Hey Parrot" and all voice input are in the closed $30/mo "Power" app** (README pricing table). How Parrot wakes is **not documented**; I found no evidence.
- **Routing (app):** voice goes into a per-agent "Heard inbox", which the agent reads with a `heard_inbox` tool "between steps". This is the same pull model as ours.
- **Complaints:**
  - "Ambient mode permanently disabled when 'Hey Siri' is enabled (corespeechd counted as an active call)" ([#31](https://github.com/heardlabs/heard/issues/31)). Worth knowing on macOS.
  - Hooks point at a missing Python interpreter while the health check says ok ([#29](https://github.com/heardlabs/heard/issues/29)).

### 1.4 johnmatthewtennant/mcp-voice-hooks

**128 stars · last push 2026-07-31** ([repo](https://github.com/johnmatthewtennant/mcp-voice-hooks))

- **Activation:** a browser tab running the Web Speech API listens all the time once you click "Start Listening".
  - The optional **"Wait for Trigger Word"** mode queues what you say until you speak a send word such as "send" or "go". It works like Bol's "send it" ([README](https://github.com/johnmatthewtennant/mcp-voice-hooks#readme)).
- **End of turn:** the browser recognizer's own pause detection.
- **Routing, which is the part worth copying:** Claude Code hooks call a local server ([hooks.json](https://github.com/johnmatthewtennant/mcp-voice-hooks/blob/master/plugin/hooks/hooks.json)).
  - The **Stop hook returns `decision: "block"`** with the waiting utterances as the `reason`. When nothing is waiting it blocks with "Stopping is not allowed without first checking for voice input" and has Claude wait up to 300 s ([unified-server.ts](https://github.com/johnmatthewtennant/mcp-voice-hooks/blob/master/src/unified-server.ts)).
  - PostToolUse also blocks when utterances are pending, so speech gets in **mid-task**.
- **Sounds:** the macOS system sounds Tink, Purr and Pop at 40% volume, used as chime, listening and processing cues (unified-server.ts).
- **Complaints:**
  - "Claude hears itself speaking" ([#2](https://github.com/johnmatthewtennant/mcp-voice-hooks/issues/2), open since 2025-08).
  - Tools that need approval get auto-approved ([#3](https://github.com/johnmatthewtennant/mcp-voice-hooks/issues/3)).
  - Background agents finishing don't trigger hooks (README Known Limitations).

### 1.5 Pipecat and smart-turn

**pipecat-ai/pipecat: 16,627 stars · last push 2026-10-20** ([repo](https://github.com/pipecat-ai/pipecat)). **pipecat-ai/smart-turn: 1,626 stars · last push 2026-01-29** ([repo](https://github.com/pipecat-ai/smart-turn))

- **Wake:** text-based. `WakeCheckFilter` regex-matches wake phrases in transcripts and passes frames for a `keepalive_timeout` (default 3 s) ([source](https://github.com/pipecat-ai/pipecat/blob/main/src/pipecat/processors/filters/wake_check_filter.py)).
  - That filter is deprecated since 0.0.106 in favour of `WakePhraseUserTurnStartStrategy`.
  - In the new strategy's default mode, **the wake phrase unlocks talk for `timeout` seconds and the timer resets on user or bot speech**. That is a built-in follow-up window. `single_activation=True` requires the phrase every turn ([source](https://github.com/pipecat-ai/pipecat/blob/main/src/pipecat/turns/user_start/wake_phrase_user_turn_start_strategy.py)).
- **End of turn:** Silero VAD plus a turn analyzer. The options include Smart Turn v2 and v3, an HTTP version, and a **CoreML version (`local_coreml_smart_turn.py`)**, which is the Mac-native path ([dir](https://github.com/pipecat-ai/pipecat/tree/main/src/pipecat/audio/turn/smart_turn)).
- **Smart Turn v3.2:**
  - Whisper-Tiny backbone, about 8M parameters, 8 MB int8 on CPU, 23 languages (English and Portuguese included);
  - "as little as 10ms on some CPUs";
  - meant to run on the whole turn (up to 8 s) only once VAD sees silence ([README](https://github.com/pipecat-ai/smart-turn#readme)).
- **Smart Turn complaints:**
  - Real-world "Incomplete" precision of **52%**, against 95% for "Complete" ([#41](https://github.com/pipecat-ai/smart-turn/issues/41)).
  - The score only becomes confident "after 1200ms of silence" ([#32](https://github.com/pipecat-ai/smart-turn/issues/32)).
  - It ends turns too early on short words like "haan" and "hmm" ([#18](https://github.com/pipecat-ai/smart-turn/issues/18)).
- **Self-trigger:** user-mute strategies (`always`, `first_speech`, `function_call`, `mute_until_first_bot_complete`) ([dir](https://github.com/pipecat-ai/pipecat/tree/main/src/pipecat/turns/user_mute)). Echo cancellation is left to the transport, such as WebRTC.
- **Pipecat complaint worth noting:** "Interruption loses played TTS text from assistant context … bot repeats itself" ([#4996](https://github.com/pipecat-ai/pipecat/issues/4996)). After a barge-in, the agent should be told how much of its reply was actually heard.

### 1.6 LiveKit Agents and livekit-wakeword

**livekit/agents: 14,852 stars · last push 2026-10-20** ([repo](https://github.com/livekit/agents)). **livekit/livekit-wakeword: 291 stars · last push 2026-09-30** ([repo](https://github.com/livekit/livekit-wakeword))

- **Wake:** Agents itself has no wake word. **livekit-wakeword** is a separate library: an openWakeWord-compatible front end with a new conv-attention classifier head, and custom phrases trained from one YAML config on synthetic speech (Piper for English).
  - On LiveKit's own "hey livekit" test, the claims are FPPH **0.08** against openWakeWord's 8.50, and recall 86.1% against 68.6% ([README](https://github.com/livekit/livekit-wakeword#why-livekit-wakeword)). These numbers are the vendor's own.
  - There are Python, Rust and Swift (macOS 14+, CoreML execution provider) runtimes.
  - The docs point at cloud GPUs (SkyPilot) for training. **Training on a Mac is unverified.**
  - Complaint: it worked badly in very noisy rooms with many people talking, and more noise was added to the training data ([#64](https://github.com/livekit/livekit-wakeword/issues/64)).
- **End of turn:** the turn detector, now an *audio* model.
  - `v1-mini` "runs locally on CPU, free to use in any context". The full `v1` is served on LiveKit Inference and needs Cloud keys.
  - 14 languages, under the LiveKit Model License ([docs](https://docs.livekit.io/agents/build/turns/turn-detector/)).
  - The old text-based plugin is deprecated ([plugin README](https://github.com/livekit/agents/blob/main/livekit-plugins/livekit-plugins-turn-detector/README.md)).
  - "Dynamic endpointing" adapts the silence delay between `min_delay` and `max_delay` from your own pause statistics ([turns docs](https://docs.livekit.io/agents/logic/turns/)).
- **Self-trigger and barge-in:**
  - `interruption.mode` is `"adaptive"` or `"vad"`. Adaptive filters out backchannels like "hmm" ([turns docs](https://docs.livekit.io/agents/logic/turns/)). Adaptive runs on LiveKit-hosted inference, and self-hosted users ask for a local version ([#6033](https://github.com/livekit/agents/issues/6033)).
  - `resume_false_interruption` resumes speech if a "barge-in" turns out to have no words.
- **Complaints:**
  - The Silero v6.2 checkpoint caused "false speech detection and agent self-interruption" ([#6956](https://github.com/livekit/agents/issues/6956)).
  - `min_interruption_duration` is ignored when `min_interruption_words` is set ([#3515](https://github.com/livekit/agents/issues/3515)).

### 1.7 Claude Code, Codex, Cursor and Aider projects with wake words

None of the four official tools has a wake word.

| Tool | How voice works | Wake word | Source |
|---|---|---|---|
| Claude Code `/voice` | Hold `Space`, or tap mode. STT runs on Anthropic's servers. Tap mode stops "after 15 seconds of silence". `autoSubmit` only sends if the transcript has at least three words. | none | [docs](https://code.claude.com/docs/en/voice-dictation) |
| Aider `/voice` | Type `/voice`, then press Enter to stop | none | [docs](https://aider.chat/docs/usage/voice.html) |
| Cursor | Voice Mode is dictation into the Agent prompt, with optional submit keywords. A full spoken conversation is still a request. | none found | [forum](https://forum.cursor.com/t/full-conversational-voice-mode-for-cursor-agents/165288) |
| Codex CLI | Hold-space dictation (`voice_transcription`). A realtime `/voice` mode is described only on a third-party blog. **Unverified.** | none found | [blog](https://codex.danielvaughan.com/2026/08/04/voice-driven-development-codex-cli-gpt-live-full-duplex-push-to-talk-realtime-v3/) |

Community projects that do have wake words. All are small, so treat them as reference code, not dependencies.

- **tachyurgy/hey-claude** (0 stars, last push 2026-06-06, [repo](https://github.com/tachyurgy/hey-claude)). **This is the closest to our stack:** openWakeWord, then end-of-speech by silence, then **MLX Whisper**, then `claude --bg "<command>"`, on Apple Silicon.
  - It ships bundled "hey claude", "hey computer", "hey assistant" and "hey agent" models, trained "100% synthetic … You never record yourself" on a cloud GPU.
  - When it wakes it plays a chime plus a spoken line, with "shuffle-bag" variety so the lines don't repeat back to back ([author's write-up](https://levelbrook.com/writing/hey-claude-on-device-wake-word/)).
- **rotembab/jarvis-claude-mod** (1 star, last push 2026-10-09, Windows, [repo](https://github.com/rotembab/jarvis-claude-mod)):
  - "Hey Jarvis" uses a model of about 200 KB; plain "Jarvis" only counts at the start of a sentence;
  - a chime, then **0.7 s** of silence ends the turn;
  - **"For about 8 seconds after Jarvis finishes … just speak, no wake word needed"**;
  - AEC "learns your room during the first second or two he speaks";
  - `/jarvis bargein wake` limits interruption to the wake word when speakers self-trigger.
- **Redskull-127/sidekick** (0 stars, a Claude Code plugin, [repo](https://github.com/Redskull-127/sidekick)):
  - macOS on-device speech recognition;
  - the echo filter works on **words**: it drops leading words that match what it was saying, and "the first two words that aren't its own cut the speech short";
  - "stop" or "wait" cancels the turn; three long silences end talk mode.
- **Itsme23476/jarvis-claude-code** (15 stars, [repo](https://github.com/Itsme23476/jarvis-claude-code)): 950 ms of silence ends a turn. Detection is paused while a turn runs and while audio plays. Whisper's silence hallucinations ("you", "thank you") are filtered server-side.
- **JWitcoff/Claude_Chat** (2 stars, [repo](https://github.com/JWitcoff/Claude_Chat)): `WAKE_WORDS=hey claude,claude`, an early sprint.

### 1.8 GLaDOS (dnhkng/GLaDOS)

**5,750 stars · last push 2026-10-11** ([repo](https://github.com/dnhkng/GLaDOS))

- **Wake:** optional and transcript-based. Each transcribed word is compared with `wake_word` by **Levenshtein distance**, with `SIMILARITY_THRESHOLD = 2` ([speech_listener.py](https://github.com/dnhkng/GLaDOS/blob/main/src/glados/core/speech_listener.py)). It can't be used in native-audio mode.
- **End of turn:** 32 ms VAD chunks and a **416 ms** silence gap. "If the user resumes before the pending response begins delivery, the new speech can extend that turn and invalidate the pending response" ([README](https://github.com/dnhkng/GLaDOS#readme)).
- **Self-trigger and barge-in:**
  - When `interruptible` is on, it needs 3 VAD frames of speech onset normally and **5 frames while she is speaking**, so "a single noisy 32 ms frame must not stop a reply". Pre-roll is kept.
  - The README's fix for "GLaDOS hears her own voice" is "Use headphones or echo cancellation; disable `interruptible`".
- **Also notable:** the model may choose "an intentional silence". The router checks "both confidence and the margin over the next choice" (README).

### 1.9 june (mezbaul-h/june)

**788 stars · last push 2024-08-12, so inactive** ([repo](https://github.com/mezbaul-h/june))

- There is no wake word: "Simply start speaking … maintain silence for 3 seconds" ([README](https://github.com/mezbaul-h/june#readme)).
- It is half-duplex, so it never listens while speaking.
- Complaints:
  - silence limit not configurable ([#16](https://github.com/mezbaul-h/june/issues/16));
  - macOS doesn't pick up sound ([#9](https://github.com/mezbaul-h/june/issues/9));
  - TTS stops before the end ([#11](https://github.com/mezbaul-h/june/issues/11)).

### 1.10 Verbi (PromtEngineer/Verbi)

**1,124 stars · last push 2025-11-22** ([repo](https://github.com/PromtEngineer/Verbi))

- There is no wake word. It loops forever: record, transcribe, respond, play ([run_voice_assistant.py](https://github.com/PromtEngineer/Verbi/blob/main/run_voice_assistant.py)).
- End of turn comes from the `speech_recognition` energy threshold with `pause_threshold=1` s ([audio.py](https://github.com/PromtEngineer/Verbi/blob/main/voice_assistant/audio.py)).
- It never listens while playing, so it can't hear itself, but it can't be interrupted either. Users ask for "Stop playback with ESC key" ([#17](https://github.com/PromtEngineer/Verbi/issues/17)).
- Most other issues are install errors.

### 1.11 RealtimeSTT and RealtimeTTS (KoljaB)

**RealtimeSTT: 10,195 stars · last push 2026-10-18** ([repo](https://github.com/KoljaB/RealtimeSTT)). **RealtimeTTS: 4,042 stars · last push 2026-10-19** ([repo](https://github.com/KoljaB/RealtimeTTS))

- **Wake:** Porcupine or openWakeWord backends ([wake-words.md](https://github.com/KoljaB/RealtimeSTT/blob/master/docs/wake-words.md)).
  - Porcupine is pinned to **pvporcupine 1.9.5, "the last free version before they went commercial"**. It has built-in keywords only, so no custom "hey oracle" ([#147](https://github.com/KoljaB/RealtimeSTT/issues/147)).
  - openWakeWord takes custom `.onnx` models.
- **Follow-up window built in:**
  - `wake_word_activation_delay`: the time it stays in normal voice activation before switching to wake-word mode;
  - `wake_word_timeout` (5 s): how long it waits for speech after a wake ([configuration.md](https://github.com/KoljaB/RealtimeSTT/blob/master/docs/configuration.md)).
- **End of turn:**
  - WebRTC or Silero VAD, with `post_speech_silence_duration` defaulting to 0.6 s;
  - `pre_recording_buffer_duration` of 1.0 s;
  - `early_transcription_on_silence`, which "starts an early final transcription … discarded if speech resumes". That is a latency trick.
- **Self-trigger:** the author's advice is "Easy way: mute the mic when TTS is running" (`recorder.abort()/stop()`, then `clear_audio_queue()` and `wakeup()`). AEC: "Haven't nailed this reliably yet" ([#156](https://github.com/KoljaB/RealtimeSTT/issues/156)).
- **Complaint:** after the first loop it records without the wake word ([#296](https://github.com/KoljaB/RealtimeSTT/issues/296)). This is the activation delay biting people who didn't expect it.
- **RealtimeTTS** now recommends a **Qwen3-TTS engine** (the same model family as our Voicebox voice) with streaming first chunks. The main path is NVIDIA GPU, and there is a CPU server ([README](https://github.com/KoljaB/RealtimeTTS#readme)). **Mac and MLX support is unverified.**

### 1.12 Wake-word engines (components, not apps)

| Engine | Custom "hey oracle"? | Evidence | Notes |
|---|---|---|---|
| **openWakeWord** ([repo](https://github.com/dscripka/openWakeWord), 2,857 stars, last push 2025-12-30) | Yes. Train on synthetic TTS clips; the Colab is claimed "<1 hour" | [README](https://github.com/dscripka/openWakeWord#training-new-models) | Built-in Silero `vad_threshold` gate. Optional **custom verifier**, a per-speaker second stage. Targets <0.5 false accepts per hour. **The training notebook is brittle**: [#296](https://github.com/dscripka/openWakeWord/issues/296), [#331](https://github.com/dscripka/openWakeWord/issues/331), [#250](https://github.com/dscripka/openWakeWord/issues/250). **The default 0.5 threshold misses in noise**: 0.25 measured 83% against 48% recall ([#350](https://github.com/dscripka/openWakeWord/issues/350)). The documented augmentation can give about 177 false positives per hour ([#335](https://github.com/dscripka/openWakeWord/issues/335)). Speex noise suppression is Linux-only. |
| **livekit-wakeword** ([repo](https://github.com/livekit/livekit-wakeword)) | Yes. One YAML config, synthetic data | [README](https://github.com/livekit/livekit-wakeword#training-a-custom-wake-word) | Reads openWakeWord models. Much lower claimed false positives. Swift package for macOS. Training on a Mac is unverified. |
| **sherpa-onnx KWS** ([repo](https://github.com/k2-fsa/sherpa-onnx), 15,387 stars) | Yes, **with no training**. Keywords are written as tokens, each with a boost (`:1.5`) and a threshold (`#0.35`) | [docs](https://k2-fsa.github.io/sherpa/onnx/kws/index.html) | This is what Bol uses. English model `kws-zipformer-gigaspeech-3.3M`. **Not shown to work on Edson's voice or accent.** |
| **Porcupine** | Yes, via the Picovoice Console | [RealtimeSTT #147](https://github.com/KoljaB/RealtimeSTT/issues/147) | Needs an AccessKey. **Current free-tier terms are unverified**; the pricing page didn't load. |
| **Whisper transcript match** | Yes | claude-voice-agent, GLaDOS | Uses the STT we already run. Too heavy to run on every sound all day with large-v3, but fine as a *second-stage* check on a short clip. |

---

## 2. Patterns across projects

**Wake**

- The projects that work well use **two stages**: a cheap always-on detector (keyword spotter or openWakeWord), then the heavy STT. Bol, hey-claude and the voicemode #485 plan all do this.
- The projects that skip stage 1 pay in CPU or false wakes. Examples: whisper-stream at 15–40% CPU, and claude-voice-agent's list of mis-hearings like "egg lard".
- **Pre-roll** (300 ms to 2 s of buffered audio) is everywhere, so the first word isn't clipped. Examples: Bol, claude-voice-agent, RealtimeSTT, GLaDOS.

**End of turn**

- Silence settings vary widely: GLaDOS 416 ms, RealtimeSTT 0.6 s, Jarvis 0.7 s, voicemode 1000 ms and Verbi 1 s, claude-voice-agent 1.8 s, Bol 2 s, june 3 s.
- Projects aimed at people who think out loud moved *longer* (claude-voice-agent went to 1.8 s, Bol uses 2 s).
- The escape hatches are an explicit end word ("over", "send it") or a key press.

**Self-trigger**

- **With headphones, gating the mic while speaking is enough**, and most projects do it: ConvoBox, #457, RealtimeSTT's advice, jarvis-claude-code, Verbi, june.
- Projects using open speakers add AEC, speaker verification or a word-level echo filter. They still report false barge-ins: ConvoBox's "20 in 90 s", mcp-voice-hooks #2, LiveKit #6956.

**Routing**

| Pattern | Who | Fit for us |
|---|---|---|
| Tool-call pull (MCP `converse`) | voicemode, Heard inbox | Only works when the agent asks |
| Hook push (Stop or PostToolUse `block` + reason) | mcp-voice-hooks | **Strong**: lands as a directive, even mid-task |
| Paste into the composer (AX / focused app) | claude-voice-agent, Bol | Fragile against window state |
| Spawn a new agent (`claude --bg`) | hey-claude | Loses context |
| Background monitor line | us; tested by jp-cruz (#485) | Claude may treat it as background |

---

## 3. Ideas, checked against the evidence

1. **Smart-turn instead of a fixed silence.** It is real and cheap: 8 MB, CoreML path in Pipecat. **It is not a drop-in replacement.** "Incomplete" precision is 52% and it is only confident after about 1.2 s of silence ([#41](https://github.com/pipecat-ai/smart-turn/issues/41), [#32](https://github.com/pipecat-ai/smart-turn/issues/32)).
   - Use it as an **early commit**: at about 600 ms of silence, if smart-turn says "complete", send. Otherwise wait for the fallback (1.5–2 s).
   - That lowers latency on clear sentences without cutting off thinking pauses.
2. **A short acknowledgement sound.** Nearly everyone does this:
   - Jarvis plays a chime;
   - mcp-voice-hooks uses Tink, Purr and Pop at 40%;
   - voicemode adds 0.1 s of leading silence "to help Bluetooth devices wake up" ([config.py](https://github.com/mbailey/voicemode/blob/master/voice_mode/config.py));
   - hey-claude adds spoken lines chosen by shuffle-bag.

   We already use Tink and Pop. Keep the wake sound different from the press sound, so a false wake is noticeable.
3. **A follow-up window with no wake word right after the Oracle speaks.** Several projects ship this:
   - Jarvis: about 8 s;
   - claude-voice-agent: 4 s command window and 2.5 s continuation;
   - Bol: `awake_s`;
   - Pipecat: timeout reset by bot speech;
   - RealtimeSTT: `wake_word_activation_delay`.

   RealtimeSTT #296 shows the risk: users who don't know about the window think the wake word is broken. Signal it with a sound or the menu bar.
4. **Interrupting TTS by speaking.** With AirPods in the ears and the MacBook mic, echo coupling should be low. Barge-in by voice may well work with just a VAD gate plus a word filter like sidekick's. Still:
   - ConvoBox's "minimum gap since last response" guard is cheap insurance;
   - a press-to-stop already works and is deterministic. voicemode moved toward deterministic control (media keys, `control.sock`) because "false positives can be frustrating" ([#312](https://github.com/mbailey/voicemode/issues/312)).

   Also tell the agent what was actually heard before the cut (Pipecat [#4996](https://github.com/pipecat-ai/pipecat/issues/4996)).
5. **A confidence threshold for "repeat that".** **No project I found does this with STT confidence.** The nearest are:
   - GLaDOS checks confidence and margin for *routing*;
   - Bol relies on a human "send it";
   - others drop hallucinations by rule (jarvis-claude-code drops "you"/"thank you", claude-voice-agent drops repeated segments, and our own `ears_transcribe.py` drops loops).

   **This is our own idea, not borrowed.** Our installed mlx-whisper returns `avg_logprob`, `no_speech_prob` and `compression_ratio` for every segment (checked in `~/.local/share/oracle-ears/venv/.../mlx_whisper/transcribe.py`, lines 275–277). `compression_ratio` above about 2.4 is Whisper's own built-in sign of a loop, a ready-made second check next to our regex. If the mean logprob falls below a calibrated value, play the Basso sound and have the Oracle say "say that again?". Calibrate the cut-off on a week of Edson's real takes.

**More ideas from the projects**

- **Prefix voice text and confirm destructive actions** (claude-voice-agent `[voice] `). We already write `[voice HH:MM]`.
- **A spoken send word or end word** ("send it", "over") for noisy rooms or long thoughts: Bol, voicemode #210, mcp-voice-hooks.
- **Shadow mode before going live.** This is our own BACKLOG plan. No project documents it, but livekit-wakeword and openWakeWord both measure false positives per hour on hours of real non-wake audio, which is the same idea.
- **Hey Siri conflict:** Heard's ambient mode broke when "Hey Siri" was on ([#31](https://github.com/heardlabs/heard/issues/31)). Test with Siri on.
- **Recover a deaf mic:** claude-voice-agent restarts the daemon when PortAudio errors silence the wake word. An always-on mic process needs a watchdog.
- **Keep spoken replies short.** ConvoBox and #457 inject a "reply in 1–3 sentences" instruction. Heard speaks summaries. Our 🔊-line rule already does this.
- **Cooldown after a wake:** 3 s, not 8 s, or a quick second command gets dropped (claude-voice-agent).

---

## 4. Ranked: the 5 most useful ideas or components for our setup

They are ranked by fit with what we have (MacBook mic, mlx-whisper, Stop hook, AirPods, `oracle_say.lock`), then by effort, then by evidence from real users.

1. **Gate the mic while the Oracle speaks, add a short follow-up window, and add a minimum gap.** It is the cheapest piece, it is backed by the most evidence, and our lock file is already the "speaking" flag.
   - Keep the wake detector deaf while `~/.cache/oracle_say.lock` is held, plus about 300 ms.
   - Then open a no-wake-word window of about 6–8 s with a distinct sound.
   - Use a minimum gap or rate limit so echo can't cause a loop.
   - Sources: [voicemode #485 (ConvoBox comment)](https://github.com/mbailey/voicemode/issues/485), [#457](https://github.com/mbailey/voicemode/issues/457), [jarvis-claude-mod](https://github.com/rotembab/jarvis-claude-mod), [Pipecat WakePhraseUserTurnStartStrategy](https://github.com/pipecat-ai/pipecat/blob/main/src/pipecat/turns/user_start/wake_phrase_user_turn_start_strategy.py), [RealtimeSTT config](https://github.com/KoljaB/RealtimeSTT/blob/master/docs/configuration.md).
2. **Two-stage wake: a cheap keyword spotter, then a Whisper check on the clip.** This fits the BACKLOG plan; the question is only which stage-1 engine. Start with whichever works on Edson's voice in shadow mode.
   - (a) **sherpa-onnx KWS**: no training, so "HEY ORACLE" can be tested today, the way Bol does it. Not yet shown to work on his voice.
   - (b) **openWakeWord or livekit-wakeword**, trained on synthetic clips. Our plan to make the clips with Voicebox in many voices matches how hey-claude and openWakeWord train. Expect to tune the threshold below 0.5 ([#350](https://github.com/dscripka/openWakeWord/issues/350)). The Colab may need fixing.
   - Stage 2 runs the clip through mlx-whisper with `language="en"` and an `initial_prompt` of "Hey Oracle". `ears_transcribe.py` starts a new process for each recording, so large-v3 reloads every time. For a per-wake check, run Whisper as a long-lived process that keeps the model loaded, or use a small model only for the check. Otherwise each wake costs seconds. Accept fuzzy matches (Levenshtein ≤ 2, like GLaDOS) plus a list of mis-hearings seen in the logs (like claude-voice-agent).
   - Sources: [Bol](https://github.com/abhiyan100/bol#how-it-works), [sherpa-onnx KWS](https://k2-fsa.github.io/sherpa/onnx/kws/index.html), [hey-claude](https://github.com/tachyurgy/hey-claude), [livekit-wakeword](https://github.com/livekit/livekit-wakeword), [openWakeWord](https://github.com/dscripka/openWakeWord).
3. **A Stop-hook `decision: block` as a delivery backstop for the Monitor.** If MsCurator ends a turn while voice lines are waiting, the Stop hook blocks with the lines as `reason`. They then arrive as a directive, not as background.
   - This fixes the risk jp-cruz measured, using a hook we already run.
   - The hook needs to remember how far through the inbox it has delivered, so lines the Monitor already passed on aren't sent twice. It should also respect `stop_hook_active`, so it can't block forever.
   - Copy the `[voice]` prefix and the confirm-destructive-actions rule.
   - Sources: [mcp-voice-hooks unified-server.ts](https://github.com/johnmatthewtennant/mcp-voice-hooks/blob/master/src/unified-server.ts), [hooks.json](https://github.com/johnmatthewtennant/mcp-voice-hooks/blob/master/plugin/hooks/hooks.json), [voicemode #485](https://github.com/mbailey/voicemode/issues/485).
4. **Endpointing: about 1.5–2 s of silence, with smart-turn as an early commit and an optional spoken end word.**
   - People who think out loud get cut off at 1 s (voicemode #312), and projects moved to 1.8–2 s.
   - Smart-turn v3 (Pipecat's CoreML path) can send early on clear sentences; never let it end a turn on its own.
   - Add "over" or "send it" for long thoughts.
   - Sources: [smart-turn](https://github.com/pipecat-ai/smart-turn), [Pipecat CoreML smart-turn](https://github.com/pipecat-ai/pipecat/tree/main/src/pipecat/audio/turn/smart_turn), [claude-voice-agent](https://github.com/ahmadriaz110/claude-voice-agent#speaker-verification-and-interrupts), [voicemode #210](https://github.com/mbailey/voicemode/issues/210).
5. **"Say that again" from Whisper confidence, plus the hallucination filters we already have.** Use `avg_logprob` and `no_speech_prob` from mlx-whisper to trigger Basso and a spoken "say that again?". Filter "you" / "thank you" on short clips, which is common in wake-triggered recordings.
   - It is new; I found no project doing it. It is cheap, because the numbers are already in the transcribe result.
   - Sources: [jarvis-claude-code](https://github.com/Itsme23476/jarvis-claude-code) (silence hallucination filter), [claude-voice-agent](https://github.com/ahmadriaz110/claude-voice-agent) (repeat filter), our own `ears_transcribe.py`.

**Not in the top 5:**

- **Speaker verification** (ECAPA or the openWakeWord custom verifier). Wait until shadow mode shows false wakes from other people. **If the Oracle is cloned from Edson's own voice, it can't separate him from the TTS anyway.**
- **Voice barge-in during TTS.** Keep the AirPods press as the stop control first; voice barge-in can come later.

---

## 5. Unverified or uncertain

- **Heard "Hey Parrot":** how it wakes is unknown; it's in the closed app.
- **Ski:** its echo cancellation and "smart end-of-speech" are claims with no published method. Its activation is a hotkey, not a wake word.
- **Codex CLI realtime `/voice`:** only on a third-party blog.
- **Cursor:** the "no conversational voice" staff reply is undated.
- **Porcupine:** current free-tier terms weren't checked (the page didn't load).
- **livekit-wakeword:** the accuracy numbers are the vendor's own. Training on Apple Silicon is not verified.
- **RealtimeTTS Qwen engine:** not verified on Mac.
- **sherpa-onnx KWS** on "hey oracle" with Edson's voice and accent is untested. All the wake models above are trained mainly on synthetic **English** voices.
- **The Monitor finding** is one person's test (Claude Code 2.1.238, default permissions), using a plugin background monitor that nobody asked for. Ours is a Monitor the session started itself, and it has worked in practice. Treat it as a risk, not a proven fault.
- **Small projects:** claude-voice-agent, Bol, hey-claude, jarvis-claude-mod and sidekick have 0 to 15 stars. Their numbers are single-developer measurements.
