#!/usr/bin/env python3
"""merge_classified.py: Pass 2 → state. Merges triage/<date>/classified-*.json into
state/classified.json (keyed by canonical URL), reports A/B/C and the candidates
nobody classified.   ~/.venvs/borogodo/bin/python merge_classified.py <date>
"""
import datetime as dt
import glob
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hunt import canon  # noqa: E402

date = sys.argv[1]
tri = HERE / "triage" / date
cands = {c["key"]: c for c in json.loads((tri / "candidates.json").read_text())}
state_f = HERE / "state" / "classified.json"
state = json.loads(state_f.read_text()) if state_f.exists() else {}
got = {}
for f in sorted(glob.glob(str(tri / "classified-*.json"))):
    try:
        recs = json.loads(Path(f).read_text())
    except Exception as e:  # noqa: BLE001
        print("BAD JSON", f, e)
        continue
    for r in recs:
        k = canon(r.get("url", ""))
        if not k:
            continue
        r["key"] = k
        r["classified"] = date
        r.setdefault("decided", "")
        c = cands.get(k)
        if c:
            r["source"] = c["source"]
            r.setdefault("page", c.get("page", ""))
        prev = got.get(k)
        if not prev or "ABCX".index(r["fit"]) < "ABCX".index(prev["fit"]):
            got[k] = r  # two agents saw it: keep the more optimistic call for the verify pass
kept = 0
for k, r in got.items():
    old = state.get(k, {})
    if old.get("verified"):
        kept += 1  # a record verified on the official page is never replaced by a listing-only read
        continue
    # the UI and the handoff own these three; a re-classification never resets them
    for f in ("decided", "decided_at", "note", "handed_off"):
        r[f] = old.get(f, "") or r.get(f, "")
    state[k] = r
state_f.write_text(json.dumps(state, indent=1, ensure_ascii=False))

missing = [c for k, c in cands.items() if k not in got]
(tri / "unclassified.md").write_text("\n".join(
    f"- **{c['title'][:90]}** · {c['source']} · {c['date'] or 'no date'} · {c.get('money') or ''} · {c['url']}\n  {c['snippet'][:280]}"
    for c in missing))
counts = {f: sum(1 for r in got.values() if r["fit"] == f) for f in "ABCX"}
print(f"{kept} existing verified records kept as they were")
print(f"{len(got)} classified ({counts}), {len(missing)} candidates unclassified → triage/{date}/unclassified.md; state has {len(state)}")
for f in "AB":
    print(f"\n== {f}")
    for r in sorted((r for r in got.values() if r["fit"] == f), key=lambda r: r.get("deadline", "")):
        print(f"  {r.get('deadline','?'):<12} {r['effort']} n{r['network']}  {r['title'][:70]}  · {r.get('money','')[:40]}")
print("\n== C")
for r in sorted((r for r in got.values() if r["fit"] == "C"), key=lambda r: r.get("next", "")):
    print(f"  {r['title'][:60]:<62} {r.get('next','')[:60]}")
