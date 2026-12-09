#!/usr/bin/env python3
"""server.py: borogodo's local server (stdlib only), port 8802.

Serves index.html, runs/ and state/ as files, plus:
  GET  /api/state              {runs, latest, classified, watch, stats, items, watch_expect}
  POST /api/decide             {key, decided: go|later|no|reopen|"", note}
  POST /api/watch-go           {name, url, text}  → a go record from a watched page
Writes are atomic (temp file + rename), the previous state is kept in
state/classified.prev.json, and every verdict is appended to state/decisions.jsonl.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import pathlib as _p; sys.path.insert(0, str(_p.Path(__file__).resolve().parents[1] / "oraculo")); from both import BothServer  # http + https on one port (2026-10-27)
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "state"
CLASSIFIED = STATE / "classified.json"
RUNS = HERE / "runs"
PORT = 8802


def load() -> dict:
    return json.loads(CLASSIFIED.read_text()) if CLASSIFIED.exists() else {}


def save(state: dict) -> None:
    STATE.mkdir(exist_ok=True)
    if CLASSIFIED.exists():
        (STATE / "classified.prev.json").write_text(CLASSIFIED.read_text())
    tmp = CLASSIFIED.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    os.replace(tmp, CLASSIFIED)


def runs() -> list[str]:
    if not RUNS.exists():
        return []
    return sorted(p.name for p in RUNS.iterdir() if re.fullmatch(r"\d{4}-\d{2}-\d{2}", p.name))


def read_json(p: Path, default):
    try:
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return default


def watch_expect() -> list[dict]:
    """[{name, url, why, expect}] for every watch.yaml entry that has an `expect` (no yaml module:
    the file is a flat list of `- name:` blocks with one `key: value` per line, which this reads)."""
    f = HERE / "watch.yaml"
    if not f.exists():
        return []
    entries: list[dict] = []
    cur: dict | None = None
    for raw in f.read_text().split("\n"):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- "):
            cur = {}
            entries.append(cur)
            line = line[2:].strip()
        if cur is None or ":" not in line:
            continue
        k, _, v = line.partition(":")
        k, v = k.strip(), v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        if k in ("name", "url", "why", "expect"):
            cur[k] = v
    return [{"name": e.get("name", ""), "url": e.get("url", ""), "why": e.get("why", ""), "expect": e["expect"]}
            for e in entries if e.get("expect")]


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(HERE), **k)

    def log_message(self, *a):  # quiet
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/state":
            rs = runs()
            latest = rs[-1] if rs else ""
            run = RUNS / latest if latest else None
            self._json({
                "runs": rs, "latest": latest,
                "classified": load(),
                "watch": read_json(run / "watch.json", []) if run else [],
                "stats": read_json(run / "stats.json", {}) if run else {},
                "items": read_json(run / "items.json", {}) if run else {},
                "watch_expect": watch_expect(),
            })
            return
        if self.path.startswith("/api/run/"):
            d = self.path.split("/")[3].split("?")[0]
            run = RUNS / d
            self._json({"stats": read_json(run / "stats.json", {}), "items": read_json(run / "items.json", {}),
                        "watch": read_json(run / "watch.json", []),
                        "digest": (run / "digest.md").read_text() if (run / "digest.md").exists() else ""})
            return
        super().do_GET()

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        now = dt.datetime.now().isoformat(timespec="seconds")
        if self.path == "/api/decide":
            state = load()
            key = body.get("key", "")
            rec = state.get(key)
            if not rec:
                self._json({"error": "unknown key"}, 404)
                return
            if "decided" in body:
                rec["decided"] = body["decided"] or ""
                rec["decided_at"] = now if body["decided"] else ""
                if body["decided"] in ("reopen", ""):
                    rec["handed_off"] = ""
            if "note" in body:
                rec["note"] = body["note"]
            save(state)
            with (STATE / "decisions.jsonl").open("a") as f:
                f.write(json.dumps({"at": now, "key": key, "title": rec.get("title", ""),
                                    "decided": rec.get("decided", ""), "note": rec.get("note", "")}, ensure_ascii=False) + "\n")
            self._json(rec)
            return
        if self.path == "/api/watch-go":
            state = load()
            url = body.get("url", "")
            key = "watch:" + hashlib.sha1(url.encode()).hexdigest()[:12]
            rec = {"key": key, "title": body.get("name", url), "url": url, "fit": "A", "type": "watch",
                   "money": "", "deadline": body.get("deadline", ""), "effort": "M", "network": 3,
                   "why": "opened on a watched page: " + body.get("text", "")[:300], "next": "verify and apply",
                   "source": "watch", "classified": dt.date.today().isoformat(),
                   "decided": "go", "decided_at": now, "note": "", "handed_off": ""}
            state[key] = rec
            save(state)
            self._json(rec)
            return
        self._json({"error": "no such endpoint"}, 404)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    print(f"borogodo on http://127.0.0.1:{port}")
    BothServer(("0.0.0.0", port), H).serve_forever()   # 0.0.0.0 for the iPad hub (2026-10-21)
