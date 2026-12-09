#!/usr/bin/env python3
"""Oracle chat: the conversation between Edson and MsCurator, nothing else.

Reads two sources on every request and renders one page:
  - ~/.cache/oracle_inbox.txt            what Edson said by AirPods ([voice HH:MM] ...)
  - the MsCurator session transcript     what Edson typed, and every 🔊 line she spoke
                                         (plus her full on-screen reply when he typed)
Monitors, tool calls, cross-session reports and recaps are left out.

Run: python3 chat_server.py [port]   (default 8891) → http://localhost:8891
"""
import html, json, os, re, sys, glob
from datetime import datetime, timezone
from http.server import HTTPServer, BaseHTTPRequestHandler

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8891
SESSION = "661b586a-b690-4084-a8d9-878b933661d0"
INBOX = os.path.expanduser("~/.cache/oracle_inbox.txt")
PROJECTS = os.path.expanduser("~/.claude/projects")
NOISE = ("thank you for watching", "takk for", "subscribe")


def transcript_path():
    hits = glob.glob(os.path.join(PROJECTS, "*", SESSION + ".jsonl"))
    return hits[0] if hits else None


def local(ts):
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone()
    except Exception:
        return None


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")


def read_transcript():
    """Yield (dt, who, text, kind). kind: 'typed' | 'reply' | 'spoken'."""
    p = transcript_path()
    if not p:
        return []
    out, expect_full = [], False
    for line in open(p, encoding="utf-8", errors="replace"):
        try:
            m = json.loads(line)
        except Exception:
            continue
        t = m.get("type")
        if t not in ("user", "assistant"):
            continue
        txt = text_of(m.get("message", {}).get("content", "")).strip()
        dt = local(m.get("timestamp", ""))
        if not txt or dt is None:
            continue
        if t == "user":
            if (txt.startswith("<") or txt.startswith("[Image") or "[voice " in txt[:60]
                    or txt.startswith("Another Claude session sent a message")
                    or "<cross-session-message" in txt or "<command-name>" in txt
                    or "<local-command" in txt or txt in ("Tool loaded.",)):
                continue  # system notifications, cross-session messages, slash commands, pasted images, voice (shown from the inbox)
            txt = re.sub(r"\s*\[Image #\d+\]", "", txt)
            out.append((dt, "edson", txt, "typed"))
            expect_full = True
        else:
            spoken = [s.strip() for s in re.findall(r"^\s*🔊\s*(.+)$", txt, re.M)]
            if expect_full:
                body = re.sub(r"^\s*🔊.*$", "", txt, flags=re.M).strip()
                body = re.sub(r"\*\*(.+?)\*\*", r"\1", body)
                if body:
                    out.append((dt, "oracle", body, "reply"))
                expect_full = False
            for s in spoken:
                out.append((dt, "oracle", s, "spoken"))
    return out


def read_inbox():
    out = []
    if not os.path.exists(INBOX):
        return out
    today = datetime.now().astimezone()
    mtime = datetime.fromtimestamp(os.path.getmtime(INBOX)).astimezone()
    # inbox lines carry only HH:MM; date them by file order, newest = today
    for raw in open(INBOX, encoding="utf-8", errors="replace"):
        m = re.match(r"\[voice (\d\d):(\d\d)\]\s*(.*)", raw.strip())
        if not m:
            continue
        txt = m.group(3).strip()
        low = txt.lower()
        if any(n in low for n in NOISE) or len(txt) < 3:
            continue
        txt = re.sub(r"^\(recording hit the 15-minute limit[^)]*\)\s*", "", txt)
        out.append((int(m.group(1)), int(m.group(2)), txt))
    return out


def merge():
    tr = read_transcript()
    voice = read_inbox()
    # Place voice lines by matching time-of-day against the transcript's days (best effort).
    days = sorted({d.date() for d, *_ in tr}) or [datetime.now().date()]
    items = list(tr)
    last = None
    for hh, mm, txt in voice:
        # assign to the latest day whose transcript has a spoken reply at or after this time, else last day
        day = days[-1]
        cand = [d.date() for d, who, _, k in tr if k == "spoken" and (d.hour, d.minute) >= (hh, mm)]
        if cand:
            # pick the first day on/after the previous voice line's day
            for c in sorted(set(cand)):
                if last is None or c >= last:
                    day = c
                    break
        dt = datetime.combine(day, datetime.min.time()).replace(hour=hh, minute=mm, tzinfo=datetime.now().astimezone().tzinfo)
        items.append((dt, "edson", txt, "voice"))
        last = day
    items.sort(key=lambda x: x[0])
    return items


CSS = """
:root{--bg:#141414;--fg:#e8e4dc;--dim:#8a857c;--edson:#1f2a3a;--oracle:#2b2420;--gold:#c9a24a}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 -apple-system,Georgia,serif}
main{max-width:820px;margin:0 auto;padding:24px 16px 80px}
h1{font-weight:400;font-size:18px;color:var(--dim);margin:0 0 20px}
.day{color:var(--dim);font-size:13px;letter-spacing:.08em;text-transform:uppercase;margin:28px 0 8px}
.m{display:flex;gap:12px;margin:10px 0}
.m .t{color:var(--dim);font-size:12px;width:46px;flex:none;padding-top:9px;font-variant-numeric:tabular-nums}
.b{padding:10px 14px;border-radius:14px;max-width:88%;white-space:pre-wrap;word-wrap:break-word}
.edson .b{background:var(--edson)}
.oracle .b{background:var(--oracle)}
.oracle.spoken .b{border-left:3px solid var(--gold)}
.oracle.spoken .b::before{content:"🔊 ";opacity:.8}
.voice .b::before{content:"🎙 ";opacity:.7}
.reply .b{color:#cfc9bf;font-size:15px}
.who{font-size:11px;color:var(--dim);margin-bottom:2px}
footer{position:fixed;bottom:0;left:0;right:0;text-align:center;color:var(--dim);font-size:12px;padding:8px;background:linear-gradient(transparent,var(--bg) 40%)}
"""


def render():
    items = merge()
    parts = []
    day = None
    for dt, who, txt, kind in items:
        if dt.date() != day:
            day = dt.date()
            parts.append(f'<div class="day">{day.strftime("%A, %b %d")}</div>')
        parts.append(
            f'<div class="m {who} {kind}"><div class="t">{dt.strftime("%H:%M")}</div>'
            f'<div class="b">{html.escape(txt)}</div></div>'
        )
    body = "\n".join(parts) or "<p>No conversation yet.</p>"
    return f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Oracle</title><style>{CSS}</style>
<meta http-equiv="refresh" content="15"></head>
<body><main><h1>Edson &amp; the Oracle</h1>{body}</main>
<footer>refreshes every 15 s · 🎙 by voice · 🔊 spoken in your ear</footer>
<script>window.scrollTo(0,document.body.scrollHeight)</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        data = render().encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print(f"Oracle chat on http://localhost:{PORT}")
    HTTPServer(("127.0.0.1", PORT), H).serve_forever()
