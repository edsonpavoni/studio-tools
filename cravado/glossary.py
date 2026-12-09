#!/usr/bin/env python3
"""glossary.py: the EN → PT-BR technical glossary cravado's Portuguese is written from. Standard library only.

    python3 glossary.py term <english words>      the PT-BR for a term (exact alias, then the longest known sub-phrase)
    python3 glossary.py core                      the terms cravado itself uses (tagged cravado-core)
    python3 glossary.py check                     every PT string in the ledger, the parts and the pages, against the glossary:
                                                  'evitar' words (wrong translations seen in the wild), the four known corrections,
                                                  and English glossary terms left untranslated

Edson, 2026-10-21 14:08: "this is only really useful if we have an actual glossary of technical mechanical, electrical terms.
The automatic translation does not do good." The glossary (599 rows, every one cited) was researched by the band-bench
session's agent; the source archive is artworks/sunrise-sunset/band-bench/research/glossary-en-ptbr/, this folder's
glossary/ is cravado's copy. A session writing any `_pt` twin (a card, a row, a dim, an assembly note) looks a term up
here before writing it; `check` is run before telling Edson the Portuguese is done.
"""
import csv, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
CSV = HERE / "glossary" / "glossary.csv"
PROJECT_LEDGERS = [p["path"] for p in json.loads((HERE / "projects.json").read_text()).get("projects", [])] if (HERE / "projects.json").is_file() else []

# wrong words the glossary agent found in cravado's own Portuguese (2026-10-21), and what to say instead
CORRECTIONS = [
    (r"\bajuste localizado\b", "ajuste intermediário", "location fit"),
    (r"\bcentro a centro\b", "distância entre centros", "centre-to-centre"),
    (r"\btorres?\b", "ressalto (boss) / espaçador (standoff)", "boss / standoff: 'torre' is the slicer's prime tower"),
    (r"\bdiâmetro primitivo\b", "diâmetro do círculo de furação (unsettled; 'círculo de parafusos' weakly sourced)", "bolt circle: 'diâmetro primitivo' is a gear's pitch diameter"),
]


def load():
    rows = list(csv.DictReader(CSV.open(encoding="utf-8")))
    index = {}
    for r in rows:
        for alias in r["en"].split(" / "):
            a = re.sub(r"\s*\([^)]*\)\s*$", "", alias).strip().lower()
            index.setdefault(a, r)          # the first row wins: shop-floor before formal
    return rows, index


def tokens(note):
    return [t.strip() for t in (note or "").split(";")]


def lookup(term, index=None):
    index = index or load()[1]
    t = term.strip().lower()
    if t in index:
        return index[t], t
    words = t.split()
    for n in range(len(words) - 1, 0, -1):
        for i in range(0, len(words) - n + 1):
            sub = " ".join(words[i:i + n])
            if sub in index:
                return index[sub], sub
    return None, None


def say(r, matched=None):
    flags = [t for t in tokens(r["note"]) if t in ("check", "formal", "chão de fábrica") or t.startswith("evitar")]
    return "%s → %s  [%s%s]%s" % (r["en"], r["pt_br"], r["domain"], (" · " + " · ".join(flags)) if flags else "", (" (matched '%s')" % matched) if matched and matched != r["en"].lower() else "")


def pt_strings():
    """Every Portuguese string cravado shows: ledger *_pt fields, parts *_pt, the pages' pt: dictionaries."""
    out = []
    def walk(obj, where):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if k.endswith("_pt") and isinstance(v, str):
                    out.append((where + "." + k, v))
                elif k.endswith("_pt") and isinstance(v, list):
                    for i, s in enumerate(v):
                        if isinstance(s, str):
                            out.append(("%s.%s[%d]" % (where, k, i), s))
                else:
                    walk(v, where + "." + k)
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk(v, "%s[%d]" % (where, i))
    for lp in PROJECT_LEDGERS:
        p = pathlib.Path(lp)
        if p.is_file():
            walk(json.loads(p.read_text()), p.parent.parent.name)
    for pj in sorted((HERE / "parts").glob("*/part.json")):
        walk(json.loads(pj.read_text()), "parts/" + pj.parent.name)
    for page in sorted(HERE.glob("*.html")):
        src = page.read_text()
        m = re.search(r"pt:\s*\{(.*?)\n\s*\},?\n", src, re.S)
        if m:
            for sm in re.finditer(r"(\w+):\s*'((?:[^'\\]|\\.)*)'", m.group(1)):
                out.append((page.name + ".pt." + sm.group(1), sm.group(2)))
    return out


def check():
    rows, index = load()
    strings = pt_strings()
    print("%d Portuguese strings read" % len(strings))
    evitar = []
    for r in rows:
        for t in tokens(r["note"]):
            if t.startswith("evitar:"):
                bad = t.split(":", 1)[1].strip().strip("'\"")
                bad = re.sub(r"\s*\(.*$", "", bad)
                if len(bad) > 2:
                    evitar.append((bad.lower(), r))
    good = {r["pt_br"].strip().lower() for r in rows} | {"atual", "projeto", "desenho"}   # right for another term (desenho = drawing; the glossary row says desenho técnico); not a finding by itself
    evitar = [(b, r) for b, r in evitar if b not in good]
    found = 0
    print("\n— wrong words (evitar) —")
    for where, s in strings:
        low = s.lower()
        for bad, r in evitar:
            if re.search(r"\b" + re.escape(bad) + r"\b", low):
                print("  %s: '%s' → say %s (%s)" % (where, bad, r["pt_br"], r["en"])); found += 1
    print("\n— known corrections —")
    for where, s in strings:
        for pat, good, why in CORRECTIONS:
            if re.search(pat, s, re.I):
                print("  %s: /%s/ → %s  · %s\n      %s" % (where, pat, good, why, s[:110])); found += 1
    print("\n— English glossary terms left in Portuguese strings —")
    en_terms = [a for a in index if len(a) > 3 and " " not in a and a not in ("base", "flange", "rotor", "motor", "pino", "disco", "total", "lite", "card", "ok", "set")]
    for where, s in strings:
        low = s.lower()
        hits = [a for a in en_terms if re.search(r"\b" + re.escape(a) + r"\b", low) and index[a]["pt_br"].lower() != a]
        if hits:
            print("  %s: %s  · %s" % (where, ", ".join("%s → %s" % (a, index[a]["pt_br"]) for a in hits[:4]), s[:90])); found += 1
    print("\n%d findings" % found)
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__); return 2
    cmd = sys.argv[1]
    rows, index = load()
    if cmd == "term":
        r, m = lookup(" ".join(sys.argv[2:]), index)
        print(say(r, m) if r else "not in the glossary: %s" % " ".join(sys.argv[2:])); return 0 if r else 1
    if cmd == "core":
        for r in rows:
            if "cravado-core" in tokens(r["note"]):
                print(say(r))
        return 0
    if cmd == "check":
        return check()
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main() or 0)
