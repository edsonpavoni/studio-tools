#!/usr/bin/env python3
"""assembly.py: the two things a designing session does to an assembly from the shell. Standard library only.

    python3 assembly.py check    <assembly folder | assembly.json>          every item: kind, make, file found, studio ref resolved, rows status; then warnings (!)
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
import collections, json, math, os, pathlib, re, shutil, sys, time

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


MAKES = ("print", "cut", "engrave", "buy", "none", "?", None)


def stl_faces(f):
    """the triangles of an STL as a flat list of numbers, 9 a triangle; ValueError when the file is cut"""
    import array
    raw = f.read_bytes()
    n = int.from_bytes(raw[80:84], "little") if len(raw) >= 84 else 0
    if n and len(raw) == 84 + 50 * n:
        out = array.array("f")
        for i in range(84, len(raw), 50):
            out.frombytes(raw[i + 12:i + 48])
        return out
    if raw[:5] == b"solid" and b"vertex" in raw:
        if b"endsolid" not in raw[-300:]:
            raise ValueError("the STL is cut")
        words = raw.split()
        out = [float(w) for i, w in enumerate(words) if words[max(0, i - 1)] == b"vertex" or words[max(0, i - 2)] == b"vertex" or words[max(0, i - 3)] == b"vertex"]
        if len(out) % 9:
            raise ValueError("the STL is cut")
        return out
    if n:
        raise ValueError("the STL is cut (%d bytes, %d triangles need %d)" % (len(raw), n, 84 + 50 * n))
    raise ValueError("the STL is empty: no triangle")


def drawn_sizes(t):
    """the sizes a piece can be listed by: its extents along its own faces' directions (a rail drawn at an angle is not its box)"""
    area, way = collections.Counter(), {}
    for i in range(0, len(t), 9):
        a, b, c = t[i:i + 3], t[i + 3:i + 6], t[i + 6:i + 9]
        u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        size = math.sqrt(sum(x * x for x in n))
        if size > 1e-9:
            key = tuple(round(x / size, 2) + 0.0 for x in n); turned = max(key, tuple(-x + 0.0 for x in key))
            area[turned] += size
            s = 1 if turned == key else -1; w = way.setdefault(turned, [0, 0, 0])        # the exact direction: 0.01 off is 10 mm on a 2 m board
            for k in range(3):
                w[k] += s * n[k]
    pts = {(t[i], t[i + 1], t[i + 2]) for i in range(0, len(t), 3)}
    ways = [way[m] for m, _ in area.most_common(80)]
    if len(ways) > 1:                                    # and across both largest faces: the length of a tube with no ends
        (a, b, c), (x, y, z) = ways[:2]; ways.append([b * z - c * y, c * x - a * z, a * y - b * x])
    out = []
    for m in ways:
        k = math.sqrt(sum(x * x for x in m)) or 1; d = [(p[0] * m[0] + p[1] * m[1] + p[2] * m[2]) / k for p in pts]
        out.append(max(d) - min(d))
    if len(area) > 6:                                    # a round piece drawn with few sides: its diameter is corner to corner
        mid = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        for m in ways[:1] + ways[-1:]:
            k = math.sqrt(sum(x * x for x in m)) or 1; far = 0
            for p in pts:
                q = [p[i] - mid[i] for i in range(3)]; h = sum(q[i] * m[i] for i in range(3)) / k
                far = max(far, sum(x * x for x in q) - h * h)
            out.append(2 * math.sqrt(far))
    return out


def warnings(it, folder, rows, sizes):
    """what is wrong with one item although its file is there"""
    w = []
    if not it.get("name"):
        w.append("no name")
    if it.get("error"):
        w.append(it["error"])
    if it.get("kind") not in ("studio", "part", "drawn"):
        w.append("unknown kind: %s" % it.get("kind"))
    if it.get("make") not in MAKES:
        w.append("unknown make: %s" % it.get("make"))
    lost = [str(r) for r in it.get("rows") or [] if r not in rows]
    if lost:
        w.append("not a row of the ledger: %s" % ", ".join(lost))
    xyz = lambda v: v is None or (isinstance(v, list) and len(v) == 3 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v))
    places = it.get("places") if it.get("places") is not None else []
    if not all(xyz(it.get(k)) for k in ("at", "rot")) or not isinstance(places, list) or not all(isinstance(q, dict) and xyz(q.get("at")) and xyz(q.get("rot")) for q in places):
        w.append("the position cannot be read (at, rot, places)")
    f = folder / str(it.get("file") or "")
    if it.get("file") and f.is_file() and f.stat().st_size and f.suffix.lower() == ".stl":
        try:
            t = stl_faces(f)
        except ValueError as e:
            w.append(str(e)); return w
        # the listed size against the drawn one. `count` = one box standing for several, never drawn to size
        listed = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", it["size_mm"])] if isinstance(it.get("size_mm"), str) and not it.get("count") else []
        if listed:
            sizes.append(1); drawn, left = drawn_sizes(t), []
            for x in sorted(listed, reverse=True):
                near = min(drawn, key=lambda y: abs(y - x), default=None)
                if near is None or abs(near - x) > 2:
                    left.append(x)
            if left:
                b = [max(t[k::3]) - min(t[k::3]) for k in range(3)]
                w.append("size_mm says %s, no such size is drawn for %s (its box: %s)" % (it["size_mm"], ", ".join("%g" % x for x in left), " × ".join("%.0f" % x for x in b)))
    return w


def check(afile):
    sys.path.insert(0, str(HERE))
    import server
    job = server.status(ledger_for(afile))
    a = server.resolve_assembly(afile, job)
    print("%s · %s · %s · %d items" % (a.get("id"), a.get("name"), a.get("version"), len(a["items"])))
    ok, n, sizes, rows = True, 0, [], {r.get("id") for r in job.get("rows") or []}
    for it in a["items"]:
        gone = [f for f in (it.get("file"), it.get("print_file")) if isinstance(f, str) and f and (not (afile.parent / f).is_file() or not (afile.parent / f).stat().st_size)]
        found = "ok" if it.get("found") and not gone else "MISSING" if not it.get("found") or not (afile.parent / gone[0]).is_file() else "EMPTY"
        if found != "ok":
            ok = False
        if it["kind"] == "studio":
            flag = it.get("shelf", {})
            extra = "shelf: %s%s" % (flag.get("status", "?"), (" · to measure: " + ", ".join(flag["missing"])) if flag.get("missing") else "")
        elif it["kind"] == "part":
            extra = "%s · %s · rows %s · %s" % (it.get("make"), it.get("status"), " ".join("%s:%s" % kv for kv in it.get("row_status", {}).items()) or "none",
                                                 "stamped" if it.get("stamped") else ("stamp stale" if it.get("stamp") else "unstamped"))
        else:
            extra = "drawn"
        print("  %-7s %-16s %-8s %s" % (it["kind"], it.get("name") or "(no name)", found, extra + (" · not there or empty: " + ", ".join(gone) if gone else "")))
        for w in warnings(it, afile.parent, rows, sizes):
            print("    ! %s" % w); n += 1
    print("%d warnings · %d listed sizes compared with the drawing" % (n, len(sizes)))
    print("worst: %s · counts %s" % (a["worst"], a["counts"]))
    return 0 if ok else 1


def snapshot(afile, v, note):
    sys.path.insert(0, str(HERE))
    import server
    if not re.fullmatch(r"[A-Za-z0-9._-]+", v) or ".." in v or v.startswith("."):
        sys.exit("a version is a name like v4 or v4.2: %s" % v)
    a = server.load(afile)
    folder = afile.parent
    dest = folder / "assembly" / "versions" / v
    if dest.exists():
        sys.exit("%s exists" % dest)
    tmp = dest.with_name(".%s.making" % v)               # made beside and named at the end: a stop in the middle leaves no half version
    shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)

    def keep(f):
        """copies one file (with its stamp and its drawing) and returns its name in the copy"""
        src = folder / f
        if not src.is_file():
            return f
        out = f if ".." not in pathlib.PurePath(f).parts and not os.path.isabs(f) else "elsewhere/" + re.sub(r"[^A-Za-z0-9./-]+", lambda m: "_%d_" % len(m[0]), f.replace("../", "up/")).replace("/", "__")      # from another folder: kept inside
        for s, d in ((src, tmp / out), (pathlib.Path(str(src) + ".stamp"), tmp / (out + ".stamp")), (src.with_suffix(".svg"), (tmp / out).with_suffix(".svg"))):
            if s.is_file():
                d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(s, d)
        return out
    a["version"] = v
    a.setdefault("versions", []).append({"v": v, "at": time.strftime("%Y-%m-%d %H:%M"), "note": note})
    old = dict(a, parts=[dict(it, **{k: keep(it[k]) for k in ("file", "print_file", "flat") if isinstance(it.get(k), str) and it[k]}) for it in a.get("parts") or []])
    for f in folder.glob("*.params.json"):
        shutil.copy2(f, tmp / f.name)                    # the sliders those models were built with
    server.save(tmp / "assembly.json", old)
    os.replace(tmp, dest)
    server.save(afile, a)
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
