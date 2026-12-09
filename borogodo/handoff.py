#!/usr/bin/env python3
"""handoff.py: the decisions Edson made in the Decide view that the Monday pass has not carried
into the tracker / _next.md / blocklist yet (decided != "" and handed_off == "").

  ~/.venvs/borogodo/bin/python handoff.py            table of pending decisions
  ~/.venvs/borogodo/bin/python handoff.py --json     same, as JSON (for the command)
  ~/.venvs/borogodo/bin/python handoff.py --stamp    set handed_off = today on every pending record
  ~/.venvs/borogodo/bin/python handoff.py --stamp <key> [<key>…]   stamp only these keys

Folded duplicates: the UI shows one row per fold group (same fit + normalized title) and writes
the verdict on one record of it. Here a record whose normalized title matches a decided record
(same fit) is the same decision: the table shows one row with "×n", and --stamp copies
decided/decided_at (and the note) to the undecided siblings before stamping them all.

Writes are one short load→modify→save (atomic temp + rename, previous copy in
state/classified.prev.json), the same shape as server.py, so the two never hold the file open.
"""
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "state"
CLASSIFIED = STATE / "classified.json"
HOURS = {"S": 1, "M": 3, "L": 6}
STOP = {"the", "a", "an", "of", "for", "and", "fall", "2026", "2027"}


def load() -> dict:
    return json.loads(CLASSIFIED.read_text()) if CLASSIFIED.exists() else {}


def save(state: dict) -> None:
    if CLASSIFIED.exists():
        (STATE / "classified.prev.json").write_text(CLASSIFIED.read_text())
    tmp = CLASSIFIED.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    os.replace(tmp, CLASSIFIED)


def norm_title(title: str) -> str:
    words = re.sub(r"[^a-z0-9]+", " ", str(title or "").lower()).split()
    return " ".join(w for w in words if w not in STOP)


def fold_key(r: dict) -> str:
    return f"{r.get('fit', '')}|{norm_title(r.get('title', ''))}"


def pending(state: dict) -> list[dict]:
    """One row per decision: the decided record (leader) plus `siblings`, the records of the same
    fold group that carry no verdict of their own (or the same verdict), not yet handed off."""
    groups: dict[str, list[dict]] = {}
    for r in state.values():
        if norm_title(r.get("title", "")):
            groups.setdefault(fold_key(r), []).append(r)
    rows: list[dict] = []
    taken: set[str] = set()
    decided = [r for r in state.values() if r.get("decided") and not r.get("handed_off")]
    decided.sort(key=lambda r: r.get("decided_at", ""), reverse=True)  # the latest verdict leads its group
    for r in decided:
        if r["key"] in taken:
            continue
        sibs = [s for s in groups.get(fold_key(r), []) if s["key"] != r["key"] and s["key"] not in taken
                and not s.get("handed_off") and (not s.get("decided") or s["decided"] == r["decided"])]
        taken.add(r["key"])
        taken.update(s["key"] for s in sibs)
        rows.append({"rec": r, "siblings": sibs})
    order = {"go": 0, "reopen": 1, "no": 2, "later": 3}
    rows.sort(key=lambda g: (order.get(g["rec"]["decided"], 9), g["rec"].get("deadline", "")))
    return rows


def main() -> None:
    args = sys.argv[1:]
    state = load()
    rows = pending(state)
    if "--stamp" in args:
        keys = [a for a in args if a != "--stamp"]
        today = dt.date.today().isoformat()
        n = copied = 0
        for g in rows:
            r = g["rec"]
            if keys and r["key"] not in keys and not any(s["key"] in keys for s in g["siblings"]):
                continue
            for s in g["siblings"]:
                if not s.get("decided"):
                    s["decided"], s["decided_at"] = r["decided"], r.get("decided_at", "")
                    if r.get("note") and not s.get("note"):
                        s["note"] = r["note"]
                    copied += 1
                s["handed_off"] = today
                n += 1
            r["handed_off"] = today
            n += 1
        if n:
            save(state)
        print(f"stamped {n} record(s) handed_off={today} ({copied} folded sibling(s) got the verdict copied)")
        return
    if "--json" in args:
        out = [{**g["rec"], "folded": len(g["siblings"]) + 1, "sibling_keys": [s["key"] for s in g["siblings"]]}
               for g in rows]
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return
    if not rows:
        print("no pending decisions (every decided record is handed off)")
        return
    print(f"{len(rows)} pending decision(s):\n")
    print(f"{'decided':<7} {'fit':<3} {'eff':<3} {'h':>2} {'deadline':<22} title")
    for g in rows:
        r, sibs = g["rec"], g["siblings"]
        dup = f" ×{len(sibs) + 1}" if sibs else ""
        print(f"{r['decided']:<7} {r.get('fit',''):<3} {r.get('effort',''):<3} {HOURS.get(r.get('effort'), 3):>2} "
              f"{str(r.get('deadline',''))[:22]:<22} {r.get('title','')[:70]}{dup}")
        print(f"        key: {r['key']}")
        for s in sibs:
            print(f"        also: {s['key']}  ({s.get('source', '')})")
        if r.get("note"):
            print(f"        note: {r['note']}")
        if r["decided"] == "no":
            print(f"        why: {r.get('why','')[:160]}")
    go_h = sum(HOURS.get(g["rec"].get("effort"), 3) for g in rows if g["rec"]["decided"] == "go")
    print(f"\ngo hours: {go_h}")


if __name__ == "__main__":
    main()
