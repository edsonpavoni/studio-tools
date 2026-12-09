#!/usr/bin/env python3
"""The ears, step 2 (inside Oraculo since 2026-10-22; was OracleEars): transcribe one recording (Whisper large-v3 on Apple Silicon, local) and drop it in MsCurator's inbox.

Runs in its own venv: ~/.local/share/oracle-ears/venv (mlx-whisper). Voicebox's built-in Whisper is "base",
which invented text on long messages and lost three of them on 2026-10-19.

Each accepted line is appended to the inbox (the log) AND posted into the running "oracle" session's
inbox socket, so she hears him without a Monitor. Each new line is Edson speaking to her.
The inbox is APPEND-ONLY: rewriting it makes tail -F replay every old line.

Before anything reaches her, two checks throw out Whisper's inventions:
  1. no speech: less than MIN_SPEECH_S of sound above the silence threshold
  2. loops: a short phrase repeated more than 3 times ("1K is all about 1HP and 1K is all about...")
The sounds, in order: Tink = recording (Oraculo), Pop = stopped, Glass = the line reached her (here), Basso = it did not.
A rejected recording plays the low "Basso" sound so Edson knows to say it again. Its audio is KEPT in
~/.cache/oracle_ears_rejected/ (never deleted: a long message was lost once), and MsCurator gets a note.

A recording stopped by the ears' 15-minute limit (--limit) is ALWAYS delivered, with a note;
the checks may trim a looping tail but never drop it, UNLESS nothing real is left once Whisper's
silence phrases are removed (an accidental press while Edson sleeps: "Thank you for watching!",
"Takk for at du så med"...). Then it is dropped like a silent one; its audio is kept.

Usage: ears_transcribe.py /path/to/recording.m4a [--limit]
"""
import glob, json, os, re, socket, subprocess, sys, time, uuid
os.environ.setdefault("HF_HUB_OFFLINE", "1")  # model is on disk; skip the network check
os.environ["PATH"] = "/opt/homebrew/bin:" + os.environ.get("PATH", "/usr/bin:/bin")  # Whisper needs ffmpeg; login services lack Homebrew in PATH

INBOX = os.path.expanduser("~/.cache/oracle_inbox.txt")
LOG = os.path.expanduser("~/.cache/oracle_ears.log")
FFMPEG = "/opt/homebrew/bin/ffmpeg"
MIN_SPEECH_S = 0.6
KEEP = os.path.expanduser("~/.cache/oracle_ears_rejected")
# Each accepted line is also posted straight into Oracle's session inbox socket (Edson, 2026-10-20),
# so she hears him without a Monitor. Found by name, falling back to her session id.
ORACLE_NAMES = ("oracle", "oraculo")   # the same name in two tongues (Edson, 2026-10-22)
ORACLE_ID = "661b586a-b690-4084-a8d9-878b933661d0"


def log(msg):
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%F %T')} {msg}\n")


STATE = os.path.expanduser("~/.cache/oracle_ears_state.json")  # read by the button on her page (through the runner)


def set_state(state, note=""):
    try:
        tmp = STATE + ".tmp"
        with open(tmp, "w") as f:
            json.dump({"state": state, "since": time.time(), "note": note[:120]}, f)
        os.replace(tmp, STATE)
    except OSError:
        pass


def oracle_socket():
    """Socket of the running session named "oracle" (or with Oracle's id), or None."""
    found = []
    for f in glob.glob(os.path.expanduser("~/.claude/sessions/*.json")):
        try:
            d = json.load(open(f))
            os.kill(int(d["pid"]), 0)
        except Exception:
            continue
        sock = d.get("messagingSocketPath")
        if not sock or not os.path.exists(sock):
            continue
        if d.get("sessionId") == ORACLE_ID:
            return sock
        if d.get("name") in ORACLE_NAMES and d.get("nameSource") == "user":
            found.append(sock)
    return found[0] if len(found) == 1 else None


def deliver(line):
    """Append to the inbox (the log, append only), then post the same line into Oracle's session."""
    with open(INBOX, "a") as f:  # append only, never rewrite
        f.write(line + "\n")
    sock = oracle_socket()
    if not sock:
        log("post: no running oracle session (line is in the inbox file)")
        set_state("dropped", "her session is not running; the line is in the inbox file")
        subprocess.run(["afplay", "/System/Library/Sounds/Basso.aiff"])  # he should know it did not reach her
        return
    msg = json.dumps({"type": "user", "message": {"content": line}, "from": "oracle-ears",
                      "msg_id": str(uuid.uuid4()), "priority": "next"}) + "\n"
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    c.settimeout(3)
    try:
        c.connect(sock)
        c.sendall(msg.encode("utf-8"))
        log(f"post: sent to oracle ({sock})")
        set_state("delivered", line.split("] ", 1)[-1])
        subprocess.run(["afplay", "/System/Library/Sounds/Glass.aiff"])  # the third sound: she has it (2026-10-24)
    except OSError as e:
        log(f"post: socket error {e!r} (line is in the inbox file)")
        set_state("dropped", "her session did not answer; the line is in the inbox file")
    finally:
        c.close()


def speech_seconds(path):
    """Seconds of non-silent audio (ffmpeg silencedetect at -40 dB)."""
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path, "-af", "silencedetect=n=-40dB:d=0.3", "-f", "null", "-"],
                       capture_output=True, text=True)
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    total = int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3]) if dur else 0
    silent = sum(float(x) for x in re.findall(r"silence_duration: ([\d.]+)", r.stderr))
    return max(0.0, total - silent)


def is_loop(text):
    """True when a phrase of 1-8 words repeats back to back more than 3 times."""
    return re.search(r"\b((?:\S+\s+){1,8}?)\1{3,}", text + " ", re.I) is not None


MODEL = "mlx-community/whisper-large-v3-mlx"
# Names Whisper should know (it heard "MsCurator" as "Miss creator").
VOCAB = "Edson, Oracle, MsCurator, Ms. Curator, flasher, P2S, bloom bench, Sunrise Sunset, Orbital Temple."


def transcribe(path):
    import mlx_whisper
    r = mlx_whisper.transcribe(path, path_or_hf_repo=MODEL, initial_prompt=VOCAB,
                               condition_on_previous_text=False)
    text = r.get("text", "").strip()
    return re.sub(r"\s*([!?.])\1{2,}$", "", text)  # Whisper sometimes trails "!!!!!!!!"


def reject(why, speech=0.0):
    os.makedirs(KEEP, exist_ok=True)
    kept = os.path.join(KEEP, os.path.basename(path))
    try:
        os.replace(path, kept)
    except OSError:
        kept = "(not saved)"
    log(f"dropped ({why}); audio kept at {kept}")
    set_state("dropped", "nothing could be made of it" if speech < 3 else "could not be transcribed; say it again")
    if speech >= 3:  # he really said something: tell her, so nothing silently disappears
        deliver(f"[voice {time.strftime('%H:%M')}] (Edson spoke for about {speech:.0f} s but it could not be "
                f"transcribed; audio saved at {kept}. Ask him to say it again, or tell the setup session.)")
    subprocess.run(["afplay", "/System/Library/Sounds/Basso.aiff"])


# What Whisper invents over silence (seen 2026-10-20 on two 15-minute accidental recordings).
NOISE = re.compile(r"thank(?:s| you) (?:so much )?for watching[.!]?|takk for (?:at du så|ating|å se)\S*(?: med\S*)?[.!]?"
                   r"|(?:please )?(?:like and )?subscribe[.!]?|[\uFFFD\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]+", re.I)


def real_words(text):
    """Words left once Whisper's silence phrases and stray CJK/garbage characters are removed."""
    return re.findall(r"[^\W\d_]{2,}", NOISE.sub(" ", text))


def trim_loop(text):
    """Cut the text where a Whisper loop starts (used when the message must be delivered anyway)."""
    m = re.search(r"\b((?:\S+\s+){1,8}?)\1{3,}", text + " ", re.I)
    return (text[:m.start()] + m.group(1)).strip() if m else text


path = sys.argv[1]
LIMIT = "--limit" in sys.argv[2:]
try:
    speech = speech_seconds(path)
    if speech < MIN_SPEECH_S:
        # No words: nothing goes to MsCurator and nothing is kept (Edson, 2026-10-20).
        log(f"silent ({speech:.1f}s of sound), ignored")
        set_state("dropped", "nothing was heard")
        subprocess.run(["afplay", "/System/Library/Sounds/Basso.aiff"])
    elif LIMIT:
        text = trim_loop(transcribe(path))
        if len(real_words(text)) < 10:  # 15 minutes of real talk is far more than 10 words
            reject(f"limit, no real words: {text[:80]}")  # audio kept; no note to MsCurator
            text = ""
        if text:
            deliver(f"[voice {time.strftime('%H:%M')}] (recording hit the 15-minute limit; Edson may not have finished) "
                    f"{text.replace(chr(10), ' ')}")
        log(f"heard (limit): {text[:120]}")
    else:
        text = transcribe(path)
        if not real_words(text):
            reject(f"no real words: {text[:80]}", speech)
        elif speech < 1.5 and re.fullmatch(r"[\W_]*(thank you|thanks|thank you very much|bye|you|okay|ok)[\W_]*", text, re.I):
            reject(f"whisper's word for near-silence: {text[:40]}", speech)   # a 2 s take of room noise came back as "Thank you." (2026-10-24)
        elif is_loop(text):
            reject(f"whisper loop: {text[:80]}", speech)
        else:
            deliver(f"[voice {time.strftime('%H:%M')}] {text.replace(chr(10), ' ')}")
            log(f"heard: {text[:120]}")
except Exception as e:
    reject(f"error {e!r}")
finally:
    try:
        os.remove(path)
    except OSError:
        pass
