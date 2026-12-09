#!/usr/bin/env python3
"""capitu from a session: the door a Claude session uses to put a simulation on the bench, or to read one cold.
    python3 studio/capitu/capitu.py list
    python3 studio/capitu/capitu.py status <id>                  one screen: phase, engine, every parameter with its source, limits, provisional, versions, link
    python3 studio/capitu/capitu.py new <project dir> <id> --name "…" --what "…" [--from <id>] [--engine ribbon-arch] [--set gap=193 --set lengths=850,790,730]
                                                                 writes <project>/sims/<id>/sim.json (copied from --from, else the registry's first sim of that engine), registers it, prints the link
    python3 studio/capitu/capitu.py phase <id> idea|study|build
    python3 studio/capitu/capitu.py open <id>                    prints the link
    python3 studio/capitu/capitu.py preset <id> list             the presets: number · name · what differs from the current version
    python3 studio/capitu/capitu.py preset <id> save [--name "…"] [--from v2] [--set t=0.2 --set lengths=900,850]
                                                                 a new preset (the next number, never reused) from a version (current by default) with --set changes
    python3 studio/capitu/capitu.py preset <id> name <n> "…"     the appendix name ("" clears it) · preset <id> drop <n>
A session that is told "use capitu to make a simulation of this idea as it is now" runs `new` with --set for what the idea changes, then
sends Edson the link. Paths are relative to 0000 AI. Standard library only."""
import json, pathlib, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REG = HERE / "sims.json"
URL = "http://edsons-macbook-pro.local:8885/#/s/%s"


def registry():
    try: return json.loads(REG.read_text())
    except Exception: return {"sims": []}


def save_registry(r):
    REG.write_text(json.dumps(r, indent=2) + "\n")


def load(sid):
    row = next((s for s in registry()["sims"] if s["id"] == sid), None)
    if not row: sys.exit("unknown sim: %s (capitu.py list)" % sid)
    return row, json.loads((ROOT / row["path"] / "sim.json").read_text())


def write(row, sim):
    (ROOT / row["path"] / "sim.json").write_text(json.dumps(sim, indent=2, ensure_ascii=False) + "\n")


def cmd_list():
    for s in registry()["sims"]:
        try: d = json.loads((ROOT / s["path"] / "sim.json").read_text()); print("%-18s %-12s %-6s %s  %s" % (s["id"], d.get("project_name", s.get("project", "")), d.get("phase", "idea"), d.get("name", ""), URL % s["id"]))
        except Exception as e: print("%-18s missing (%s)" % (s["id"], e))


def cmd_status(sid):
    row, d = load(sid)
    print("%s · %s · phase %s · %s" % (d.get("name", sid), d.get("project_name", d.get("project")), d.get("phase", "idea"), URL % sid))
    print("  what:    %s" % d.get("what", ""))
    e = d.get("engine", {}); print("  engine:  %s · %s · %s" % (e.get("id"), e.get("module"), e.get("model", "")))
    for i in d.get("inputs", []): print("  input:   %s = %s" % (i.get("id"), i.get("path")))
    m = d.get("material", {}); print("  material: %s (%s%s)" % (m.get("family"), m.get("from", ""), (", pinned " + m["pinned"]) if m.get("pinned") else ""))
    print("  params:")
    for p in d.get("params", []):
        extra = " · “%s” %s %s" % (p["words"], p.get("who", ""), p.get("at", "")) if p.get("words") else ""
        prov = " · PROVISIONAL: %s" % p["provisional"] if p.get("provisional") else ""
        print("    %-9s %-14s %-4s from %s%s%s" % (p["id"], json.dumps(p["value"]), p.get("unit", ""), p.get("from", "assumed"), extra, prov))
    print("  limits:")
    for l in d.get("limits", []):
        w = l.get("waived"); print("    %-9s %s %s · %s%s" % (l["id"], l["value"], l.get("unit", ""), l.get("from", ""), (" · WAIVED by %s, %s: %s" % (w["who"], w["at"], w["why"])) if w else ""))
    for p in d.get("provisional", []): print("  provisional: %s" % p)
    for v in d.get("versions", []): print("  %s · %s · %s" % (v["v"], v["at"], v.get("note", "")))
    rp = ROOT / row["path"] / "report.json"
    if rp.is_file():
        r = json.loads(rp.read_text()); print("  last run: %s · %s" % (r.get("run", {}).get("at"), r.get("verdict", {}).get("line", "")))
    else: print("  last run: none recorded (the bench solves live)")
    if d.get("report_text"): print("  batch report (text): %s" % d["report_text"])


def parse_set(s):
    k, v = s.split("=", 1)
    if "," in v: return k, [float(x) if "." in x else int(x) for x in v.split(",")]
    if v in ("true", "false"): return k, v == "true"
    try: return k, (float(v) if "." in v else int(v))
    except ValueError: return k, v


def cmd_new(args):
    proj, sid = args[0], args[1]
    opts = {"name": sid, "what": "", "from": None, "engine": "ribbon-arch", "set": []}
    i = 2
    while i < len(args):
        a = args[i]
        if a == "--set": opts["set"].append(args[i + 1]); i += 2
        elif a.startswith("--"): opts[a[2:]] = args[i + 1]; i += 2
        else: i += 1
    reg = registry()
    if any(s["id"] == sid for s in reg["sims"]): sys.exit("a sim with that id exists: %s" % sid)
    base_row = next((s for s in reg["sims"] if s["id"] == opts["from"]), None) if opts["from"] else None
    if not base_row:
        for s in reg["sims"]:
            try:
                if json.loads((ROOT / s["path"] / "sim.json").read_text()).get("engine", {}).get("id") == opts["engine"]: base_row = s; break
            except Exception: pass
    if not base_row: sys.exit("no sim to copy from for engine %s; pass --from <id>" % opts["engine"])
    base = json.loads((ROOT / base_row["path"] / "sim.json").read_text())
    at = time.strftime("%Y-%m-%d %H:%M")
    sim = {**base, "sim": sid, "name": opts["name"], "name_pt": opts.get("name_pt", opts["name"]), "phase": "idea", "what": opts["what"] or base.get("what", ""),
           "project": proj.rstrip("/"), "project_name": pathlib.Path(proj).name, "versions": [{"v": "v1", "at": at, "note": "new from %s (capitu.py new)" % base["sim"]}]}
    sim.pop("report_text", None); sim.pop("provisional", None); sim.pop("presets", None); sim.pop("preset_next", None)   # a new sim starts with no presets: the base's hold the base's numbers
    for p in sim["params"]:
        p = dict(p);
    for s in opts["set"]:
        k, v = parse_set(s)
        for p in sim["params"]:
            if p["id"] == k: p["value"] = [v] if p.get("kind") == "list" and not isinstance(v, list) else v; p["from"] = "intent"; p["at"] = at; p.pop("words", None); p.pop("provisional", None); p.pop("measured", None)
        if k == "material": sim["material"] = {"family": v, "from": "extrapolated"}
    d = ROOT / proj / "sims" / sid; d.mkdir(parents=True, exist_ok=True)
    (d / "sim.json").write_text(json.dumps(sim, indent=2, ensure_ascii=False) + "\n")
    (d / "NOTES.md").write_text("# %s · notes (capitu)\n\n- %s · v1 · new from %s. Phase: idea.\n" % (sid, at, base["sim"]))
    reg["sims"].append({"id": sid, "project": pathlib.Path(proj).name, "path": str((ROOT / proj / "sims" / sid).relative_to(ROOT))})
    save_registry(reg)
    print(URL % sid)


def version_params(d, v=None):
    v = v or d.get("current") or (d.get("versions") or [{}])[-1].get("v")
    top = {p["id"]: p["value"] for p in d.get("params", [])}
    ver = next((x for x in d.get("versions", []) if x.get("v") == v), None)
    if ver and ver.get("params"): top.update(ver["params"])
    return top, (ver or {}).get("material") or d.get("material", {}).get("family", "bronze")


def cmd_preset(a):
    row, d = load(a[0]); op = a[1] if len(a) > 1 else "list"; ps = d.setdefault("presets", [])
    if op == "list":
        base, bmat = version_params(d)
        if not ps: print("no presets yet · %s" % (URL % a[0]))
        for p in ps:
            diff = ["%s %s" % (k, "/".join(map(str, v)) if isinstance(v, list) else v) for k, v in p["params"].items() if base.get(k) != v] + (["material %s" % p["material"]] if p.get("material") != bmat else [])
            print("%3d · %-28s %s  (%s)" % (p["n"], p.get("name") or "", " · ".join(diff) or "as the version", p.get("at", "")))
        return
    if op == "save":
        opts = {"name": "", "from": None, "set": []}; i = 2
        while i < len(a):
            if a[i] == "--set": opts["set"].append(a[i + 1]); i += 2
            elif a[i].startswith("--"): opts[a[i][2:]] = a[i + 1]; i += 2
            else: i += 1
        params, mat = version_params(d, opts["from"])
        for x in opts["set"]:
            k, v = parse_set(x)
            if k == "material": mat = v
            elif k in params: params[k] = [v] if isinstance(params[k], list) and not isinstance(v, list) else v   # a list of one (one strip) stays a list
            else: sys.exit("no parameter %s in %s" % (k, a[0]))
        n = max([d.get("preset_next", 1)] + [p["n"] + 1 for p in ps])
        ps.append({"n": n, "name": opts["name"], "at": time.strftime("%Y-%m-%d %H:%M"), "params": params, "material": mat, "by": "session"})
        d["preset_next"] = n + 1; write(row, d); print("preset %d%s · %s" % (n, " · " + opts["name"] if opts["name"] else "", URL % a[0])); return
    if op == "name":
        p = next((x for x in ps if x["n"] == int(a[2])), None) or sys.exit("no preset %s" % a[2]); p["name"] = a[3].strip(); write(row, d); print("%d · %s" % (p["n"], p["name"])); return
    if op == "drop":
        d["presets"] = [x for x in ps if x["n"] != int(a[2])]; write(row, d); print("dropped %s" % a[2]); return
    sys.exit("preset list | save | name | drop")


def main(a):
    if not a or a[0] in ("-h", "--help"): print(__doc__); return
    if a[0] == "list": cmd_list()
    elif a[0] == "status": cmd_status(a[1])
    elif a[0] == "new": cmd_new(a[1:])
    elif a[0] == "phase":
        row, d = load(a[1]); d["phase"] = a[2]; write(row, d); print("%s → %s" % (a[1], a[2]))
    elif a[0] == "open": print(URL % a[1])
    elif a[0] == "preset": cmd_preset(a[1:])
    else: print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
