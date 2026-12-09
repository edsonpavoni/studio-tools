#!/usr/bin/env python3
"""version.py: the door a session uses to make a version of the board Edson has open in trilha.

  version.py list                       the versions, which is current, which is being viewed
  version.py new "what this tries"      fork from what Edson is viewing (else the current one); it becomes current
  version.py new --major "approach"     a new approach: v2.00, v3.00 ...
  version.py view v1.10                 Edson's page switches to it, read-only (his page follows within 3 s)
  version.py current v1.10              make it the working version
  version.py path v1.10                 the version's ONE file (a .trilha, a zip: circuit.json, board.handroute, ... meta.json)
  version.py export v1.10 out.trilha    copy that file out (hand it to someone, attach it, keep it)
  version.py import some.trilha ["title"]   a .trilha file becomes a new version and the current one
  version.py status                     one line

The idea: Edson says "what if we move this and drop that". The session runs `new`, then changes the working board
(the drawing through the server's /save, or circuit.json after a `tsci build`), and Edson's page shows it on its own.
Never edit a version folder by hand, and never `new` without a title that says the idea.
Server: TRILHA_PORT (default 8481, live trilha). Stdlib only.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

PORT = int(os.environ.get("TRILHA_PORT", "8481"))
BASE = "http://127.0.0.1:%d" % PORT
LINK = "http://edsons-macbook-pro.local:%d/draw" % PORT


def call(path, post=False):
    req = urllib.request.Request(BASE + path, method="POST" if post else "GET", data=b"" if post else None)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except ValueError:
            return {"ok": False, "err": "HTTP %d" % e.code}
    except OSError as e:
        sys.exit("trilha is not answering on :%d (%s)" % (PORT, e))


def show(d):
    if not d.get("ok"):
        sys.exit("refused: %s" % d.get("err"))
    for v in sorted(d["versions"], key=lambda v: (-v["M"], -v["m"])):
        s = v["stats"]
        mark = "*" if v["cur"] else ("v" if v["id"] == d["viewing"] else " ")
        j = "" if s["jumpers"] is None else ", %d jumpers" % s["jumpers"]
        print("%s %s  %s  (%d strokes%s)" % (mark, v["id"], v["title"], s["strokes"], j))
    print("current %s%s   %s" % (d["current"], ", viewing " + d["viewing"] if d["viewing"] else "", LINK))


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return
    c = a[0]
    if c in ("list", "status"):
        d = call("/versions")
        if c == "list":
            show(d)
        else:
            print("current %s%s" % (d["current"], ", viewing " + d["viewing"] if d["viewing"] else ""))
    elif c == "new":
        major = "--major" in a
        title = " ".join(x for x in a[1:] if x != "--major").strip()
        if not title:
            sys.exit('give the idea in a line: version.py new "drop C3, move the hub"')
        show(call("/versions/new?kind=%s&title=%s" % ("major" if major else "minor", urllib.parse.quote(title)), True))
    elif c == "path" and len(a) == 2:
        d = call("/versions")
        v = next((v for v in d.get("versions", []) if v["id"] == a[1]), None)
        if not v:
            sys.exit("no version %s" % a[1])
        urllib.request.urlopen(BASE + "/versions/file?id=" + urllib.parse.quote(a[1]), timeout=30).read()   # the current one is packed fresh first
        print(v["file"])
    elif c == "export" and len(a) == 3:
        with urllib.request.urlopen(BASE + "/versions/file?id=" + urllib.parse.quote(a[1]), timeout=30) as r:
            open(a[2], "wb").write(r.read())
        print(a[2])
    elif c == "import" and len(a) in (2, 3):
        data = open(a[1], "rb").read()
        req = urllib.request.Request(BASE + "/versions/import?title=" + urllib.parse.quote(a[2] if len(a) == 3 else ""), data=data, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                show(json.load(r))
        except urllib.error.HTTPError as e:
            sys.exit("refused: %s" % json.load(e).get("err"))
    elif c in ("view", "current") and len(a) == 2:
        show(call("/versions/%s?id=%s" % (c, urllib.parse.quote(a[1])), True))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
