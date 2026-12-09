#!/usr/bin/env python3
"""Claude Code Stop hook, every session: whatever local link a session hands Edson in its reply
lands on Oraculo's wall (the "Handed" rows), so he can open it on the iPad.

Finds every http://<local host>:<port>/<path> in the last reply (localhost, 127.0.0.1, the Mac's
.local name, a LAN address), rewrites the host to the Mac's name, and POSTs it to the runner:
    POST http://127.0.0.1:8888/hand   {"url", "label", "project", "session"}
The runner keeps the latest 30, bridges the port at once, and the wall shows them newest first.
The wall itself (:8888/) is not handed. Silent and quick (1 s) when the runner is away.
"""
import json, os, re, socket, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 0000 AI
HOSTS = r"(?:localhost|127\.0\.0\.1|[\w-]+\.local|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+)"
URL = re.compile(r"https?://" + HOSTS + r":(\d{2,5})(/[^\s)\]>\"'`]*)?", re.I)
MD = re.compile(r"\[([^\]]{1,80})\]\(\s*(https?://" + HOSTS + r":\d{2,5}[^\s)]*)\s*\)", re.I)


def mac_name():
    n = socket.gethostname().lower()
    return n if n.endswith(".local") else n + ".local"


def last_reply(ev):
    if ev.get("last_assistant_message"):
        return ev["last_assistant_message"]
    try:
        for line in reversed(open(ev["transcript_path"]).read().splitlines()):
            m = json.loads(line)
            if m.get("type") == "assistant":
                c = m["message"]["content"]
                return "".join(b.get("text", "") for b in c if isinstance(b, dict))
    except Exception:
        pass
    return ""


def label_for(path, labels):
    if path in labels:
        return labels[path]
    p = (path or "/").rstrip("/")
    seg = p.rsplit("/", 1)[-1] if p else ""
    seg = re.sub(r"\.(html?|md|pdf|png|jpe?g|svg|json|txt)$", "", seg, flags=re.I)
    return seg.replace("-", " ").replace("_", " ") or (p.strip("/").split("/")[0] if p.strip("/") else "root")


ev = json.load(sys.stdin)
text = last_reply(ev)
if not text:
    sys.exit(0)
name = mac_name()
labels = {}
for m in MD.finditer(text):
    u = URL.match(m.group(2))
    if u:
        labels[u.group(2) or "/"] = m.group(1).strip("*_` ")
cwd = ev.get("cwd") or os.getcwd()
project = os.path.relpath(cwd, ROOT) if cwd.startswith(ROOT) else os.path.basename(cwd)
if project == ".":
    project = "0000 AI"
seen = set()
for m in reversed(list(URL.finditer(text))):      # last posted = top of the wall: the reply's first link ends on top
    port, path = int(m.group(1)), (m.group(2) or "/")
    path = path.rstrip(".,;:")
    if port == 8888 and path in ("/", ""):
        continue
    url = "http://%s:%d%s" % (name, port, path)
    if url in seen:
        continue
    seen.add(url)
    body = json.dumps({"url": url, "label": label_for(path, labels)[:80], "project": project,
                       "session": (ev.get("session_id") or "")[:8]}).encode()
    try:
        req = urllib.request.Request("http://127.0.0.1:8888/hand", data=body,
                                     headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=1).read()
    except Exception:
        pass
