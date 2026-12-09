#!/usr/bin/env python3
"""say.py · cravado (the drawing session or the cravado session) answers Edson in the page's thread (server :8874).

    python3 tools/say.py --project <ledger path> "words" [--image file.png]
    python3 tools/say.py --space home "words"
    python3 tools/say.py --project <ledger> --status "rebuilding the foot"   (a thinking line while working; the next answer replaces it)

The message lands in the conversation the page shows (it polls), as cravado's. A picture is copied beside the project's sketches."""
import argparse, base64, json, sys, urllib.parse, urllib.request
ap = argparse.ArgumentParser()
ap.add_argument("text")
g = ap.add_mutually_exclusive_group(required=True)
g.add_argument("--project"); g.add_argument("--space")
ap.add_argument("--image")
ap.add_argument("--status", action="store_true", help="a thinking line (what is being done now), not an answer")
a = ap.parse_args()
q = ("project=" + urllib.parse.quote(a.project)) if a.project else ("space=" + urllib.parse.quote(a.space))
body = {"who": "it", "kind": "status" if a.status else ("image" if a.image else "text"), "text": a.text}
if a.image:
    body["image"] = "data:image/png;base64," + base64.b64encode(open(a.image, "rb").read()).decode()
req = urllib.request.Request("http://127.0.0.1:8874/api/chat?" + q, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
r = json.loads(urllib.request.urlopen(req, timeout=10).read())
print("ok" if r.get("ok") else r)
