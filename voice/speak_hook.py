#!/usr/bin/env python3
"""Claude Code Stop hook: speak MsCurator's 🔊 lines in the Oracle voice; keep her 🧭 line as the advice.

Only the MsCurator session speaks (SESSION below). Every other session is ignored,
so 20 agents never talk at once. Lines in her reply that start with 🔊 are spoken;
a reply without one stays silent. Speech runs detached so the session never waits.
"""
import json, os, re, subprocess, sys

SESSION = "661b586a-b690-4084-a8d9-878b933661d0"  # MsCurator
SAY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "oracle_say.py")


def turn_text(ev):
    """Every text she wrote in this turn, not only the last message: a 🔊 line written before a tool call
    (e.g. before a SendMessage) was silently skipped (2026-11-10 21:14, the voice-fast test line)."""
    try:
        out = []
        for line in reversed(open(ev["transcript_path"]).read().splitlines()):
            m = json.loads(line)
            if m.get("type") == "user":
                c = m.get("message", {}).get("content")
                if isinstance(c, str) or (isinstance(c, list) and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c)):
                    break  # the prompt that started this turn
            if m.get("type") == "assistant":
                c = m["message"]["content"]
                out.append("\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"))
        t = "\n".join(reversed(out)).strip()
        if t:
            return t
    except Exception:
        pass
    return last_reply(ev)


def last_reply(ev):
    if ev.get("last_assistant_message"):
        return ev["last_assistant_message"]
    try:  # older Claude Code: read the transcript
        for line in reversed(open(ev["transcript_path"]).read().splitlines()):
            m = json.loads(line)
            if m.get("type") == "assistant":
                c = m["message"]["content"]
                return "".join(b.get("text", "") for b in c if isinstance(b, dict))
    except Exception:
        pass
    return ""


ev = json.load(sys.stdin)
if ev.get("session_id") != SESSION:
    sys.exit(0)
lines = [m.group(1).strip() for m in re.finditer(r"^\s*🔊\s*(.+)$", turn_text(ev), re.M)]
text = " ".join(l.strip("*_\"' ") for l in lines if l)
# The one thing Edson should be doing now: a line of her reply that starts with 🧭. Oraculo's menu
# shows it under her name (2026-10-22). Only the latest 🧭 counts; a reply without one changes nothing.
ADVICE = os.path.expanduser("~/.cache/oraculo_advice.txt")
now = [m.group(1).strip().strip("*_\"' ") for m in re.finditer(r"^\s*🧭\s*(.+)$", turn_text(ev), re.M)]
if now:
    try:
        open(ADVICE, "w").write(now[-1] + "\n")
    except OSError:
        pass
    # and onto her slip (studio/oraculo/next.json, read by the page on :8888), through next.py so the stamp is right
    NEXT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "oraculo", "next.py")
    subprocess.Popen([sys.executable, NEXT, "advice", now[-1]], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
if text:
    subprocess.Popen([sys.executable, SAY, text], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
