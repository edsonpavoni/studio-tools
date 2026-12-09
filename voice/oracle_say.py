#!/usr/bin/env python3
"""Speak text in the Oracle voice (Voicebox, Qwen 0.6B).

Plays sentence by sentence: the next sentence generates while the current one plays.
A lock file keeps two calls from talking over each other; the second waits its turn (and is dropped if
its turn takes more than STALE_S). While Edson records (~/.cache/oracle_ears_recording exists) she waits;
a press while she talks cuts her off (Oraculo kills afplay) and the rest of that line is dropped.

Usage: oracle_say.py "Studio, honey. The print is done."
"""
import fcntl, json, os, queue, re, subprocess, sys, threading, time, urllib.request

API = "http://127.0.0.1:17493"
PROFILE = "Oracle"
DATA = os.path.expanduser("~/Library/Application Support/sh.voicebox.app")
LOCK = os.path.expanduser("~/.cache/oracle_say.lock")
LOG = os.path.expanduser("~/.cache/oracle_say.log")


def call(path, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def profile_id():
    return next(p["id"] for p in call("/profiles") if p["name"] == PROFILE)


def make(pid, text):
    g = call("/generate", {"profile_id": pid, "text": text, "language": "en",
                           "engine": "qwen", "model_size": "0.6B"})
    for _ in range(600):
        h = call(f"/history/{g['id']}")
        if h["status"] == "completed":
            p = h["audio_path"]
            return p if os.path.isabs(p) else os.path.join(DATA, p)
        if h["status"] == "failed":
            return None
        time.sleep(0.15)


RECORDING = os.path.expanduser("~/.cache/oracle_ears_recording")  # Oraculo keeps this while Edson's mic is open
STALE_S = 90  # a line that could not start within this long (not counting his recording time) is dropped


def recording():
    return os.path.exists(RECORDING)


def wait_while_recording():
    """She never talks on top of him: while he records, every sentence waits (2026-10-24)."""
    while recording():
        time.sleep(0.2)


FAST = "http://127.0.0.1:17495"  # studio/voice-fast speaker: same voice, streamed (~0.3 s to first sound, 2026-11-10)


def say_fast(text):
    """Stream from the warm speaker into ffplay. Returns False when the speaker is not there (then Voicebox says it).
    A press (his mic opens) kills the player and drops the rest of the line, as Oraculo's hush does to afplay."""
    try:
        if not json.load(urllib.request.urlopen(FAST + "/health", timeout=1)).get("ok"):
            return False
        r = urllib.request.urlopen(urllib.request.Request(FAST + "/stream", data=json.dumps({"text": text}).encode(),
                                   headers={"Content-Type": "application/json"}), timeout=30)
    except Exception:
        return False
    wait_while_recording()
    p = subprocess.Popen(["/opt/homebrew/bin/ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet",
                          "-f", "f32le", "-ar", "24000", "-ch_layout", "mono", "-i", "-"], stdin=subprocess.PIPE)
    cut = False
    try:
        while True:
            if recording():
                cut = True
                break
            b = r.read(9600)  # 0.1 s of audio
            if not b:
                break
            p.stdin.write(b)
        if not cut:
            p.stdin.close()
            while p.poll() is None:  # let the buffered tail play, still listening for a press
                if recording():
                    cut = True
                    break
                time.sleep(0.05)
    except (BrokenPipeError, OSError):
        pass
    if cut:
        p.kill()
        r.close()
        with open(LOG, "a") as lg:
            lg.write(f"{time.strftime('%F %T')} cut off by a press: {text[:80]}\n")
    p.wait()
    return True


def say(text):
    parts = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
    if not parts:
        return
    if say_fast(text):
        return
    pid = profile_id()
    q = queue.Queue()

    def producer():
        # 2026-10-25: if Voicebox goes away mid-line (the runner restarted it at 17:25 the day before), the queue must still end,
        # or the player waits forever holding the lock and every later line is dropped as stale (nine silent hours).
        try:
            for s in parts:
                q.put(make(pid, s))
        except Exception as e:
            with open(LOG, "a") as lg:
                lg.write(f"{time.strftime('%F %T')} {e!r} mid-line: {text[:80]}\n")
        finally:
            q.put(None)

    threading.Thread(target=producer, daemon=True).start()
    while (f := q.get()) is not None:
        if not f:  # a sentence Voicebox failed on: skip it, say the rest
            continue
        wait_while_recording()
        r = subprocess.run(["afplay", f])
        if r.returncode != 0 and recording():  # a press cut her off: the rest of this line is dropped
            with open(LOG, "a") as lg:
                lg.write(f"{time.strftime('%F %T')} cut off by a press: {text[:80]}\n")
            return


def stale_holder():
    """A say process older than 15 minutes is stuck (nothing she says takes that long): end it so the lock frees (2026-10-25)."""
    try:
        out = subprocess.run(["pgrep", "-f", "oracle_say.py"], capture_output=True, text=True).stdout.split()
        for pid in out:
            if int(pid) == os.getpid():
                continue
            et = subprocess.run(["ps", "-o", "etimes=", "-p", pid], capture_output=True, text=True).stdout.strip()
            if et.isdigit() and int(et) > 900:
                os.kill(int(pid), 15)
                with open(LOG, "a") as lg:
                    lg.write(f"{time.strftime('%F %T')} ended a say process stuck for {et}s (pid {pid})\n")
    except Exception:
        pass


def take_lock(lk):
    """The lock, waited for in small steps. Time spent while Edson records does not count against the line."""
    waited = 0.0
    while True:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            if waited == 0.0:
                stale_holder()
            time.sleep(0.2)
            if not recording():
                waited += 0.2
            if waited > STALE_S:
                return False


if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or sys.stdin.read()
    os.makedirs(os.path.dirname(LOCK), exist_ok=True)
    with open(LOCK, "w") as lk:
        if not take_lock(lk):
            with open(LOG, "a") as lg:
                lg.write(f"{time.strftime('%F %T')} stale after {STALE_S}s in the queue, dropped: {text[:80]}\n")
            sys.exit(0)
        try:
            say(text)
        except Exception as e:  # Voicebox closed, profile missing...
            with open(LOG, "a") as lg:
                lg.write(f"{time.strftime('%F %T')} {e!r}: {text[:80]}\n")
