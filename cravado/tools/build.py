#!/usr/bin/env python3
"""build.py · cravado-fast's one build-check-reply tool.

    python3 tools/build.py <part script> [--set NAME=VALUE ...] [--say "words"] [--preview] [--reset [NAME ...]] [--accept]

Why (research: Cravado drawing to 3D speed, items #9 and #11): a 3D answer used to re-type its build script (≈1,200
tokens a call, ≈10 s) and then probe and reply in separate calls. This is one Bash call: pass the numbers, the fork's
server rebuilds through the warm worker (≈0.13 s for the v5.22 drum), the checks come back as numbers, and --say
lands in the thread.

  --set NAME=VALUE   change a PARAMS knob (written to <script stem>.params.json beside the script); repeatable
  --reset [NAME..]   back to the script's defaults (all, or only those names)
  --preview          skip the print-pose exports (then --accept writes them)
  --accept           full export, print files included
  --say "words"      one line into the project's thread after the build (only if the build is ok, unless --say-anyway)
  (no flags)         a plain rebuild with the current values; works for scripts without a PARAMS header too

Prints one JSON object: {ok, ms, worker, files, checks: {stem: {watertight, volume_mm3, delta_mm3}}, error}.
Exit 1 when the build fails or a checked model is not watertight. Talks to cravado's server on :8874.
"""
import argparse, json, pathlib, sys, urllib.parse, urllib.request

PORT = 8874
F = pathlib.Path(__file__).resolve().parent.parent

ap = argparse.ArgumentParser()
ap.add_argument("script")
ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
ap.add_argument("--say")
ap.add_argument("--say-anyway", action="store_true")
ap.add_argument("--preview", action="store_true")
ap.add_argument("--accept", action="store_true")
ap.add_argument("--reset", nargs="*")
a = ap.parse_args()

script = pathlib.Path(a.script).expanduser().resolve()
ROOT = F.parent.parent                       # 0000 AI: 0.3 builds the real projects (studio/... or artworks/...), the server re-checks
try:
    script.relative_to(ROOT)
except ValueError:
    sys.exit("build.py: the script must be inside 0000 AI (%s)" % ROOT)
if not script.is_file():
    sys.exit("build.py: no such script: %s" % script)
folder = script.parent
ledger = next((p / "parts" / "cravado.json" for p in folder.parents if (p / "parts" / "cravado.json").is_file()), None)


def post(path, body):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, path), data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=300).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}")


values = {}
for kv in a.set:
    if "=" not in kv:
        sys.exit("build.py: --set wants NAME=VALUE, got %r" % kv)
    k, v = kv.split("=", 1)
    values[k.strip()] = float(v)

body = {"a": folder.name, "script": script.name, "check": True, "preview": a.preview}
if ledger:
    body["project"] = str(ledger)
if a.reset is not None:
    res = post("/api/params/reset", {**body, **({"names": a.reset} if a.reset else {})})
    if values:
        res = post("/api/params", {**body, "values": values})
elif a.accept:
    res = post("/api/params/accept", body)
else:
    res = post("/api/params", {**body, "values": values})

checks = {}
for stem, c in (res.get("checks") or {}).items():
    af, bf = (c or {}).get("after") or {}, (c or {}).get("before") or {}
    checks[stem] = {"watertight": af.get("watertight"), "volume_mm3": af.get("volume_mm3")}
    if bf.get("volume_mm3") is not None and af.get("volume_mm3") is not None:
        checks[stem]["delta_mm3"] = round(af["volume_mm3"] - bf["volume_mm3"], 2)
    if af.get("error"):
        checks[stem]["error"] = af["error"]
ok = bool(res.get("ok")) and all(c.get("watertight") is not False for c in checks.values())
out = {"ok": ok, "ms": res.get("ms"), "worker": res.get("worker"), "files": res.get("files", []), "checks": checks,
       "overrides": res.get("overrides"), "error": (res.get("error") or "")[-1500:]}
if not res.get("ok") and res.get("stdout"):
    out["stdout"] = res["stdout"][-800:]

if a.say and (ok or a.say_anyway):
    if not ledger:
        out["said"] = "no project ledger above the script: not said"
    else:
        q = "project=" + urllib.parse.quote(str(ledger))
        r = post("/api/chat?" + q, {"who": "it", "kind": "text", "text": a.say})
        out["said"] = bool(r.get("ok"))
print(json.dumps(out, indent=1))
sys.exit(0 if ok else 1)
