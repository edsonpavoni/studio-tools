#!/usr/bin/env python3
"""estalo's server. The drawer of ideas not yet made: it reads the catalog (`_ideas.md` at the 0000 AI root) and hands it
to the page as data. Built 2026-11-17. README.md is the tour. http and https on one port (studio/oraculo/both.py).
Pure standard library.

The catalog stays the one source: sessions and agents (MrGrants, the new-ideas session) keep reading and writing the
markdown; estalo never writes it. The file is parsed again whenever it changes on disk, so the page is never stale.

The doors
  GET /              the page
  GET /ideas.json    {stamp, updated, ideas[], lineages[], fragments[], odd[]}
  GET /oraculo.json  the hue for Oraculo: plain, or warn when a heading of the catalog could not be read
  POST /rate         {id, a, b, c} → the three axes of one idea, written into the catalog; answers with the new catalog

The one thing estalo writes (Edson, 2026-11-17: "I want to be able to change the ratings of ideas on the tool"): a
rating. It changes the entry's score line and heading (VE = ceil(avg(A, B, C) × 10) / 10, the catalog's own formula),
its line in the top index, its score wherever a lineage quotes it, and adds to the day's line in the change log. The
first write of a day leaves a copy in backup/. A write that would lose an entry is refused. Everything else in the
catalog is still the new-ideas session's work.
  GET /studio.css /motion.js /icon-180.png /sigil.png /manifest.webmanifest

From a session
  python3 server.py --dump            the parsed catalog as JSON on stdout
  python3 server.py --check           counts, and every line the parser could not place
"""
import argparse, datetime, ipaddress, json, math, os, pathlib, re, shutil, socket, sys, threading, unicodedata
from http.server import BaseHTTPRequestHandler

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                    # 0000 AI
sys.path.insert(0, str(ROOT / "studio" / "oraculo"))
from both import BothServer                                # noqa: E402

CATALOG = pathlib.Path(os.environ.get("ESTALO_CATALOG") or ROOT / "_ideas.md")   # ESTALO_CATALOG=<copy>: a test desk, the real catalog untouched
BACKUP = HERE / "backup"
LOCK = threading.Lock()
HOSTS = {"localhost", "edsons-macbook-pro.local", "edsons-macbook-pro", socket.gethostname().lower().rstrip(".")}
SIGIL = ROOT / "studio" / "oraculo" / "icons" / "insight.png"
FILES = {"/": ("index.html", "text/html; charset=utf-8"), "/index.html": ("index.html", "text/html; charset=utf-8"),
         "/studio.css": ("studio.css", "text/css; charset=utf-8"), "/motion.js": ("motion.js", "text/javascript; charset=utf-8"),
         "/icon-180.png": ("icon-180.png", "image/png"), "/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json")}

HEAD = re.compile(r"^### VE (\d\.\d)(\+)? — (.+?) \[(idea|proposed|in-progress|completed)\](.*)$")
SCORE = re.compile(r"A(\d)\s*·\s*B(\d)\s*·\s*C(\d)")
TICK = re.compile(r"`([^`]+)`")
FRAG = re.compile(r'^- \*\*"?(.+?)"?\*\*\s*(?:_\((.+?)\)_)?\s*(?:—\s*(.*))?$')
LINEAGE = re.compile(r"^\*\*(.+?):\*\*\s*$")


def slug(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def key(text):
    """A title boiled down for matching: no accents, no marks, no parentheses."""
    t = re.sub(r"\(.*?\)", " ", text)
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", t)


def tier(ve):
    return "now" if ve >= 4.5 else "strong" if ve >= 3.5 else "niche" if ve >= 2.5 else "parked"


def parse(text):
    lines = text.split("\n")
    ideas, fragments, lineages, odd = [], [], [], []
    section, cur, seen = "", None, {}
    updated = ""
    m = re.search(r"_Last updated: ([0-9-]+)", text)
    if m:
        updated = m.group(1)

    def close():
        nonlocal cur
        if cur:
            cur["text"] = " ".join(cur.pop("_text")).strip()
            ideas.append(cur)
        cur = None

    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        i += 1
        if ln.startswith("## "):
            close()
            section = ln[3:].strip()
            continue
        if ln.strip() == "---":
            close()
            continue
        if ln.startswith("### "):
            close()
            m = HEAD.match(ln)
            if not m:
                if ln.startswith("### VE"):
                    odd.append({"line": i, "text": ln[:160]})
                continue
            ve, plus, title, status, rest = m.groups()
            sid = slug(title)
            seen[sid] = seen.get(sid, 0) + 1
            if seen[sid] > 1:
                sid = "%s-%d" % (sid, seen[sid])
            cur = {"id": sid, "title": title.strip(), "ve": float(ve), "plus": bool(plus), "status": status,
                   "tier": tier(float(ve)), "anti": "ANTI-EXAMPLE" in rest, "line": i,
                   "_text": [], "concept": "", "a": None, "b": None, "c": None, "nopixels": bool(plus),
                   "tags": [], "extra": [], "sources": []}
            continue
        if cur is not None:
            s = ln.strip()
            if not s:
                continue
            sm = SCORE.search(s)
            if s.startswith("`") and sm:
                cur["a"], cur["b"], cur["c"] = (int(x) for x in sm.groups())
                ticks = TICK.findall(s)
                cur["nopixels"] = cur["nopixels"] or any("no-pixels" in t for t in ticks)
                cur["tags"] = [t for t in ticks[1:] if "·" not in t and t != "no-pixels"]
            elif s.startswith("→"):
                cur["sources"].append(s[1:].strip())
            elif s.startswith("_") and s.endswith("_") and not cur["concept"]:
                cur["concept"] = s.strip("_").strip()
            elif re.match(r"^\*\*[^*]+:\*\*", s):
                lab, body = re.match(r"^\*\*([^*]+):\*\*\s*(.*)$", s).groups()
                cur["extra"].append({"label": lab.strip(), "text": body.strip()})
            else:
                cur["_text"].append(s)
            continue
        if section.startswith("Raw Fragments") and ln.startswith("- **"):
            m = FRAG.match(ln)
            if m:
                fragments.append({"text": m.group(1).strip(), "where": (m.group(2) or "").strip(), "note": (m.group(3) or "").strip()})
            else:
                odd.append({"line": i, "text": ln[:160]})
            continue
        if section.startswith("Lineages"):
            m = LINEAGE.match(ln)
            if m and i < len(lines) and re.search(r"[→←]", lines[i]):
                lineages.append(chain(m.group(1), lines[i], ideas))
                i += 1
    close()
    by = {x["id"]: x for x in ideas}
    for x in ideas:
        x["lineages"] = []
    for n, lin in enumerate(lineages):
        for node in lin["nodes"]:
            if node.get("id") and n not in by[node["id"]]["lineages"]:
                by[node["id"]]["lineages"].append(n)
    return {"updated": updated, "ideas": ideas, "lineages": lineages, "fragments": fragments, "odd": odd}


def chain(name, body, ideas):
    """One lineage line → its nodes, in order. A node that names a cataloged idea carries its id; the rest stay words."""
    nodes = []
    for part in re.split(r"\s*(?:→|←|\s=\s|(?<=\))\s/\s)\s*", body.replace("**", "")):
        part = part.strip()
        if not part:
            continue
        label = re.split(r"\s\((?=\d\.\d|—)", part)[0].strip()
        note = ""
        m = re.search(r"\(\d\.\d\+?\s*—\s*(.+)$", part)
        if m:
            note = m.group(1).rstrip(")").strip()
        hit = match(label, ideas)
        node = {"label": label}
        if hit:
            node["id"] = hit["id"]
        if note:
            node["note"] = note
        nodes.append(node)
    return {"name": re.sub(r"^The\s+", "", name).strip(), "nodes": nodes}


def bare(text):
    return key(re.sub(r"^(the|an|a)\s+", "", text.strip(), flags=re.I))


def words(text):
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in ("the", "a", "an", "of", "to", "for", "with", "s")}


def match(name, ideas):
    """The cataloged idea a shortened name points at (the index and the lineages shorten titles), or None."""
    hit, best = None, 0
    shared = {}                                                 # "Preventing AI" opens two titles: a base that is not one idea's alone decides nothing
    for x in ideas:
        b = bare(re.split(r"\s[(/]|: ", x["title"])[0])
        shared[b] = shared.get(b, 0) + 1
    for k in [bare(name)] + [bare(h) for h in name.split(" / ")]:   # "Chapel / Diverse Views of Heaven": either half may be the cataloged name
        for x in ideas:
            full, base = bare(x["title"]), bare(re.split(r"\s[(/]|: ", x["title"])[0])
            score = 0
            if k == full:
                score = 100
            elif k and (full.startswith(k) or k.startswith(full)):
                score = 60 + min(len(k), len(full))
            elif k and len(base) >= 5 and (k.startswith(base) or base.startswith(k)) and shared[base] == 1:
                score = 30 + min(len(k), len(base))
            if score > best:
                hit, best = x, score
    if hit is None:                                             # "PCB + Natural Object" for "PCB That Grows Around a Natural Object": every word of the short name is in one title only
        w = words(name)
        if len(w) >= 2:
            cands = [x for x in ideas if w <= words(x["title"])]
            if len(cands) == 1:
                hit = cands[0]
    return hit


def very(a, b, c):
    """VE as the catalog defines it: ceil(avg × 10) / 10, floored at 1.0."""
    return max(1.0, math.ceil((a + b + c) * 10 / 3 - 1e-9) / 10)


VETOK = re.compile(r"`VE (\d\.\d)(\+)?`")


def rank(line):
    m = VETOK.search(line)
    return (float(m.group(1)), 1 if m.group(2) else 0) if m else None


def reindex(lines, ideas, x, new):
    """Move the idea's mention in the top index to where its new VE belongs. Returns a word on what was done."""
    try:
        top = next(i for i, l in enumerate(lines) if l.startswith("## Top index"))
    except StopIteration:
        return "no top index"
    end = next((i for i in range(top + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    open_at = next((i for i in range(top, end) if lines[i].startswith("### Ideas")), None)
    token = "`VE %s`" % new
    for i in range(top, end):
        l = lines[i]
        if not l.startswith("- ") or not VETOK.search(l):
            continue
        head, _, rest = l.partition(VETOK.search(l).group(0) + " · ")
        single = " — " in rest or rest.count("**") == 2
        if single:
            name = re.search(r"\*\*(.+?)\*\*", rest)
            if not name or match(re.sub(r"\s*\(w/.*?\)", "", name.group(1)), ideas) is not x:
                continue
            if open_at is None or i < open_at:                      # the made works are listed by year: only the number changes
                lines[i] = VETOK.sub(token, l, count=1)
                return "index"
            moved = VETOK.sub(token, l, count=1)
            del lines[i]
            end -= 1
        else:
            items = rest.split(" · ")
            j = next((n for n, it in enumerate(items) if match(re.sub(r"\*\*|\s*\[[a-z-]+\]|`[^`]*`", "", it).strip(), ideas) is x), None)
            if j is None:
                continue
            item = items.pop(j)
            if items:
                lines[i] = head + VETOK.search(l).group(0) + " · " + " · ".join(items)
            else:
                del lines[i]
                end -= 1
            row = next((n for n in range(open_at or top, end) if lines[n].startswith("- " + token + " · ") and " — " not in lines[n]
                        and lines[n].count("**") != 2), None)
            if row is not None:                                     # a row of names with this very score exists: join it
                lines[row] += " · " + item
                return "index"
            moved = "- %s · %s" % (token, item)
        want = rank(moved)
        at = next((n for n in range((open_at or top) + 1, end) if lines[n].startswith("- ") and rank(lines[n]) is not None and rank(lines[n]) < want), None)
        if at is None:
            at = max(n for n in range(top, end) if lines[n].startswith("- ")) + 1
        lines.insert(at, moved)
        return "index"
    return "not in the index"


def rate(text, sid, a, b, c, today):
    """The catalog with one idea's three axes changed. Returns (new text, what happened) or raises ValueError."""
    before = parse(text)
    x = next((y for y in before["ideas"] if y["id"] == sid), None)
    if x is None:
        raise ValueError("no such idea")
    if (x["a"], x["b"], x["c"]) == (a, b, c):
        return text, {"same": True}
    lines = text.split("\n")
    h = x["line"] - 1
    m = HEAD.match(lines[h])
    if not m:
        raise ValueError("the heading moved")
    old = "%s%s" % (m.group(1), m.group(2) or "")
    new = "%.1f%s" % (very(a, b, c), "+" if x["nopixels"] else "")
    lines[h] = re.sub(r"^### VE \d\.\d\+?", "### VE " + new, lines[h], count=1)
    s = next((i for i in range(h + 1, min(h + 30, len(lines))) if lines[i].startswith("`") and SCORE.search(lines[i])
              and not lines[i].startswith("###")), None)
    stop = next((i for i in range(h + 1, len(lines)) if lines[i].startswith("#") or lines[i].strip() == "---"), len(lines))
    was = "A%s · B%s · C%s" % (x["a"] if x["a"] is not None else "·", x["b"] if x["b"] is not None else "·", x["c"] if x["c"] is not None else "·")
    now = "A%d · B%d · C%d" % (a, b, c)
    if s is not None and s < stop:
        lines[s] = SCORE.sub(now, lines[s], count=1)
    else:                                                           # an entry that never had a score line gets one, before its sources
        at = next((i for i in range(h + 1, stop) if lines[i].startswith("→")), stop)
        while at > h + 1 and not lines[at - 1].strip():
            at -= 1
        lines.insert(at, "`%s%s`" % (now, " · no-pixels" if x["nopixels"] else ""))
        stop += 1
    for i in range(h + 1, stop):                                    # a score the session proposed is now his
        lines[i] = lines[i].replace("score proposed by the session, awaiting Edson's calibration", "score calibrated by Edson in estalo, " + today)
    did = reindex(lines, before["ideas"], x, new)
    lin = next((i for i, l in enumerate(lines) if l.startswith("## Lineages")), None)
    if lin is not None:
        lend = next((i for i in range(lin + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        labels = {n["label"] for l in before["lineages"] for n in l["nodes"] if n.get("id") == sid}
        for i in range(lin, lend):
            for lab in labels:
                lines[i] = re.sub("(?<![\\w])(" + re.escape(lab) + r"\*{0,2} \()\d\.\d\+?", lambda mm: mm.group(1) + new, lines[i])
    note = "%s %s %s → %s %s" % (x["title"], was, old, now, new)
    last = max(i for i, l in enumerate(lines) if l.strip())
    mark = "- **%s (estalo)** — Ratings changed by Edson on the page: " % today
    if lines[last].startswith(mark):
        lines[last] += " · " + note
    else:
        lines.insert(last + 1, mark + note)
    out = "\n".join(lines)
    out = re.sub(r"_Last updated: [0-9-]+", "_Last updated: " + today, out, count=1)
    after = parse(out)
    y = next((z for z in after["ideas"] if z["id"] == sid), None)
    if len(after["ideas"]) != len(before["ideas"]) or len(after["fragments"]) != len(before["fragments"]) or after["odd"] != before["odd"] \
            or y is None or (y["a"], y["b"], y["c"]) != (a, b, c) or abs(y["ve"] - very(a, b, c)) > 1e-6 \
            or len(out) < len(text) - 400 or abs(out.count("\n") - text.count("\n")) > 3:
        raise ValueError("the write would damage the catalog; nothing was written")
    return out, {"title": x["title"], "was": "%s %s" % (was, old), "now": "%s %s" % (now, new), "index": did}


def write_rating(sid, a, b, c):
    with LOCK:
        today = datetime.date.today().isoformat()
        text = CATALOG.read_text(encoding="utf-8")
        out, what = rate(text, sid, a, b, c, today)
        if not what.get("same"):
            BACKUP.mkdir(exist_ok=True)
            keep = BACKUP / ("_ideas.%s.md" % today)
            if not keep.exists():
                shutil.copy2(CATALOG, keep)
            tmp = CATALOG.with_name(CATALOG.name + ".estalo-tmp")
            tmp.write_text(out, encoding="utf-8")
            os.replace(tmp, CATALOG)
        return what


_cache = {"stamp": None, "body": b""}


def catalog():
    st = CATALOG.stat()
    stamp = "%d-%d" % (st.st_mtime_ns, st.st_size)
    if _cache["stamp"] != stamp:
        data = parse(CATALOG.read_text(encoding="utf-8"))
        data["stamp"] = stamp
        _cache.update(stamp=stamp, data=data, body=json.dumps(data, ensure_ascii=False).encode("utf-8"))
    return _cache


class Estalo(BaseHTTPRequestHandler):
    server_version = "estalo/0.1"

    def log_message(self, *a):
        pass

    def send(self, code, body, kind, cache="no-store"):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        try:
            if path == "/ideas.json":
                return self.send(200, catalog()["body"], "application/json; charset=utf-8")
            if path == "/oraculo.json":
                odd = catalog()["data"]["odd"]
                hue = {"hue": "warn", "why": "%d unread line%s" % (len(odd), "" if len(odd) == 1 else "s")} if odd else {"hue": "plain", "why": ""}
                return self.send(200, json.dumps(hue).encode(), "application/json")
            if path == "/sigil.png":
                return self.send(200, SIGIL.read_bytes(), "image/png", "max-age=3600")
            if path in FILES:
                name, kind = FILES[path]
                return self.send(200, (HERE / name).read_bytes(), kind)
        except FileNotFoundError:
            pass
        except Exception as e:                                  # a broken catalog must not take the server down
            return self.send(500, ("estalo: %s" % e).encode(), "text/plain; charset=utf-8")
        self.send(404, b"not here", "text/plain")

    do_HEAD = do_GET

    def stranger(self):
        """A write is taken only from this Mac's own names and private addresses, and never from another site's page."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
        ok = host in HOSTS or host.endswith(".ts.net")
        if not ok:
            try:
                ip = ipaddress.ip_address(host)
                ok = ip.is_private or ip.is_loopback
            except ValueError:
                ok = False
        origin = self.headers.get("Origin")
        if ok and origin:
            ok = origin.split("://", 1)[-1].rsplit(":", 1)[0].strip("[]").lower() == host
        return not ok

    def do_POST(self):
        if self.path.split("?")[0] != "/rate":
            return self.send(404, b"not here", "text/plain")
        if self.stranger():
            return self.send(403, b"not from here", "text/plain")
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 < n < 4096:
                raise ValueError("no body")
            d = json.loads(self.rfile.read(n))
            a, b, c = (d.get(k) for k in "abc")
            if not all(type(v) is int and 1 <= v <= 5 for v in (a, b, c)):
                raise ValueError("each axis is a whole number from 1 to 5")
            what = write_rating(str(d.get("id", "")), a, b, c)
            body = dict(catalog()["data"], did=what)
            return self.send(200, json.dumps(body, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")
        except ValueError as e:
            return self.send(400, json.dumps({"error": str(e)}).encode(), "application/json")
        except Exception as e:
            return self.send(500, json.dumps({"error": "estalo: %s" % e}).encode(), "application/json")


def main():
    ap = argparse.ArgumentParser(description="estalo: the drawer of ideas not yet made")
    ap.add_argument("--port", type=int, default=8895)
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.dump or a.check:
        data = parse(CATALOG.read_text(encoding="utf-8"))
        if a.dump:
            print(json.dumps(data, ensure_ascii=False, indent=1))
            return
        ideas = data["ideas"]
        by = {}
        for x in ideas:
            by[x["status"]] = by.get(x["status"], 0) + 1
        print("%d ideas %s · %d fragments · %d lineages" % (len(ideas), by, len(data["fragments"]), len(data["lineages"])))
        for x in ideas:
            miss = [f for f in ("text", "concept") if not x[f]] + (["scores"] if x["a"] is None else [])
            if miss:
                print("  line %d · %s · missing %s" % (x["line"], x["title"], ", ".join(miss)))
        for lin in data["lineages"]:
            loose = [n["label"] for n in lin["nodes"] if "id" not in n]
            print("  %s: %d nodes%s" % (lin["name"], len(lin["nodes"]), (" · not in the catalog: " + " | ".join(loose)) if loose else ""))
        for o in data["odd"]:
            print("  unread line %d: %s" % (o["line"], o["text"]))
        return
    srv = BothServer(("0.0.0.0", a.port), Estalo)
    print("estalo on http%s://edsons-macbook-pro.local:%d/" % ("(s)" if srv.tls else "", a.port), flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
