#!/usr/bin/env python3
"""assembly.py: the two things a designing session does to an assembly from the shell. Standard library only.

    python3 assembly.py check    <assembly folder | assembly.json>          every item: kind, make, file found, studio ref resolved, rows status
    python3 assembly.py snapshot <assembly folder | assembly.json> vN "note" copies the manifest + its files into assembly/versions/vN/, appends to versions
    python3 assembly.py stamp    <assembly folder | assembly.json> [name ...]  writes <file>.stamp (the ledger hash of the part's rows) beside each green part
                                                                           just regenerated from the facts; the 3dprinter session refuses a part whose stamp
                                                                           is missing or differs from the live ledger hash (protocol rule 18)

The format (PROTOCOL.md rule 22), one file per assembly at <project>/parts/<folder>/assembly.json:
  {id, name, name_pt, version, created, note, stale?, parts: [item...], versions: [{v, at, note}]}
  item: {name, kind: studio|part|drawn, color, opacity}
    studio: studio: "<id on the shelf>", at [x,y,z] / rot [rx,ry,rz] or places [{at, rot}...]   (cravado places its canonical model)
    part:   file (placed), print_file (the same part in its print pose; listed and stamped too), make: print|cut|engrave, orient, rows: ["R1"...] (the ledger rows it depends on), at/rot/places, shown: false to list only
    drawn:  file (already placed in the project's coordinates)
"""
import json, pathlib, shutil, sys, time

HERE = pathlib.Path(__file__).resolve().parent


def find(arg):
    p = pathlib.Path(arg).expanduser().resolve()
    if p.is_dir():
        p = p / "assembly.json"
    if not p.is_file():
        sys.exit("no assembly.json at %s" % p)
    return p


def ledger_for(afile):
    lj = next((p / "cravado.json" for p in afile.parents if (p / "cravado.json").is_file() and p.name == "parts"), afile.parent.parent / "cravado.json")   # parts/<f>/ or parts/process/<f>/
    return json.loads(lj.read_text()) if lj.is_file() else None


def check(afile):
    sys.path.insert(0, str(HERE))
    import server
    job = server.status(ledger_for(afile))
    a = server.resolve_assembly(afile, job)
    print("%s · %s · %s · %d items" % (a.get("id"), a.get("name"), a.get("version"), len(a["items"])))
    ok = True
    for it in a["items"]:
        found = "ok" if it.get("found") else "MISSING"
        if not it.get("found"):
            ok = False
        if it["kind"] == "studio":
            flag = it.get("shelf", {})
            extra = "shelf: %s%s" % (flag.get("status", "?"), (" · to measure: " + ", ".join(flag["missing"])) if flag.get("missing") else "")
        elif it["kind"] == "part":
            extra = "%s · %s · rows %s · %s" % (it.get("make"), it.get("status"), " ".join("%s:%s" % kv for kv in it.get("row_status", {}).items()) or "none",
                                                 "stamped" if it.get("stamped") else ("stamp stale" if it.get("stamp") else "unstamped"))
        else:
            extra = "drawn"
        print("  %-7s %-16s %-8s %s" % (it["kind"], it["name"], found, extra))
    print("worst: %s · counts %s" % (a["worst"], a["counts"]))
    return 0 if ok else 1


def snapshot(afile, v, note):
    a = json.loads(afile.read_text())
    folder = afile.parent
    dest = folder / "assembly" / "versions" / v
    if dest.exists():
        sys.exit("%s exists" % dest)
    dest.mkdir(parents=True)
    for it in a.get("parts", []):
        f = it.get("file")
        if f and (folder / f).is_file():
            (dest / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(folder / f, dest / f)
    a["version"] = v
    a.setdefault("versions", []).append({"v": v, "at": time.strftime("%Y-%m-%d %H:%M"), "note": note})
    (dest / "assembly.json").write_text(json.dumps(a, indent=2, ensure_ascii=False) + "\n")
    afile.write_text(json.dumps(a, indent=2, ensure_ascii=False) + "\n")
    print("snapshot %s → %s (%d files)" % (v, dest, sum(1 for _ in dest.rglob("*") if _.is_file())))


def stamp(afile, names):
    sys.path.insert(0, str(HERE))
    import server
    job = server.status(ledger_for(afile))
    a = server.resolve_assembly(afile, job)
    n = 0
    for it in a["items"]:
        if it["kind"] != "part" or not it.get("file") or (names and it["name"] not in names):
            continue
        if not it.get("ledger_hash"):
            print("  %-16s not stamped: rows %s not all measured" % (it["name"], " ".join(it.get("rows", [])) or "none")); continue
        if it.get("status") != "green":
            print("  %-16s not stamped: status %s" % (it["name"], it.get("status"))); continue
        for fn in [it["file"]] + ([it["print_file"]] if it.get("print_file") else []):     # the placed file and the print-pose file
            f = afile.parent / fn
            f.with_suffix(f.suffix + ".stamp").write_text(it["ledger_hash"] + "\n")
        print("  %-16s stamped %s%s" % (it["name"], it["ledger_hash"], " (+ print file %s)" % it["print_file"] if it.get("print_file") else "")); n += 1
    print("%d stamped" % n)
    return 0


def main():
    if len(sys.argv) < 3:
        print(__doc__); return 2
    cmd, afile = sys.argv[1], find(sys.argv[2])
    if cmd == "check":
        return check(afile)
    if cmd == "stamp":
        return stamp(afile, sys.argv[3:])
    if cmd == "snapshot":
        if len(sys.argv) < 4:
            sys.exit("snapshot needs a version: v4")
        return snapshot(afile, sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main() or 0)
