#!/usr/bin/env python3
"""triage.py: Pass 1 of TRIAGE-PLAN.md. Cheap rules, no LLM.

Reads runs/<date>/items.json, applies the drop rules, writes
  triage/<date>/candidates.json   the survivors, with flags (fee, nyc, artsci, kind, days)
  triage/<date>/candidates.md     the same, readable, split into batches for the agents
  triage/<date>/dropped.md        every dropped item with the rule that dropped it

  ./run.sh is not needed; this is plain Python:  ~/.venvs/borogodo/bin/python triage.py [date]
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hunt import load_blocklist, blocked_by  # noqa: E402

MON = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def parse_date(s: str) -> dt.date | None:
    """Tolerant: a malformed date (13/40/2026, a dd/mm string) is 'no date', not a crash."""
    try:
        return _parse_date(s)
    except ValueError:
        return None


def _parse_date(s: str) -> dt.date | None:
    if not s:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return dt.date(*map(int, m.groups()))
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        return dt.date(int(m[3]), int(m[1]), int(m[2]))
    m = re.search(r"([a-z]+)\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", s, re.I)
    if m and m[1][:3].lower() in MON:
        return dt.date(int(m[3]), MON[m[1][:3].lower()], int(m[2]))
    m = re.search(r"(\d{1,2})\s+([a-z]+)\.?,?\s+(\d{4})", s, re.I)
    if m and m[2][:3].lower() in MON:
        return dt.date(int(m[3]), MON[m[2][:3].lower()], int(m[1]))
    return None


RULES = [  # (name, regex on title+snippet lowercased). First match drops.
    ("job / internship", r"\bjobs?\b|internship|vacancy|hiring|\b(director|manager|coordinator|curator|assistant|associate)\b.*\b(position|role)\b|senior curator|development associate"),
    ("call for papers / academic", r"call for papers|call for abstracts|phd|doctoral|dissertation|symposium paper|journal issue|peer.review"),
    ("emerging / student / age cap", r"\bemerging\b(?!.*(mid.career|all career))|early.career|under 3\d|aged? 18.(to|-).?3\d|students? only|\bstudents?\b.*\bonly\b|undergraduate|graduate students"),
    ("explicitly region-locked", r"(based|residing|living|resident|residents|citizens?|nationals?) (in|of) (the )?(uk|united kingdom|eu|european union|europe|australia|new zealand|canada|india|africa|asia|scotland|wales|ireland|germany|france|italy|spain|netherlands|portugal|sweden|norway|denmark|finland|poland|texas|california|ohio|michigan|florida|illinois|colorado|washington state|new jersey|connecticut|massachusetts|pennsylvania|georgia|arizona|minnesota)\b|(uk|eu|european|australian|canadian|indian|african|asian|scottish|irish)[- ]based (artists|applicants|only)|only open to (uk|eu|european|australian|canadian) "),
    ("pay-to-show", r"exhibition fee|hanging fee|participation fee of|wall fee|per (artwork|piece|entry) fee|\$\d{2,3} per (work|entry|piece)|booth fee"),
    ("citizenship required", r"(must be|only) (a )?(us|u\.s\.|united states) citizen|green card (holder|required)|permanent resident(s)? (only|required)"),
    ("faith-tied", r"\bchristian\b|church|ministry|faith.based"),
    ("medium we don't do", r"\b(photojournalism|photograph(y|ers) (only|grant|prize)|poetry|poets|novel|fiction|screenwrit|playwright|printmaking|ceramics?|textile|quilt|jewel|craft prize|comics|illustrators?)\b"),
]
RESIDENCY = re.compile(r"residenc")
FUNDED = re.compile(r"stipend|funded|fully.funded|honorari|grant|fee.?waived|free of charge|no cost|bursar|travel (costs?|expenses|support)|per diem|\$\s?\d|€\s?\d|£\s?\d")
NYC = re.compile(r"new york|nyc|brooklyn|manhattan|queens|bronx|staten island|hudson valley|upstate")
ARTSCI = re.compile(r"science|scien|space|satellite|technolog|digital|new media|media art|kinetic|light art|sound art|electronic|robot|\bai\b|astro|cosm|planet|climate|ecolog|lab\b")
FEE = re.compile(r"entry fee|application fee|submission fee|paid entry|\$\d{1,3} (fee|to apply|entry)|fee:? ?\$\d")
FREE = re.compile(r"free entry|no fee|free to (apply|enter|submit)|no application fee|fees?:? ?free")
KIND = [("conference", r"conference|symposium|speaker|talk\b"), ("prize", r"prize|award|competition"),
        ("grant", r"grant|fund\b|funding|fellowship|stipend|bursar|commission"),
        ("residency", r"residenc"), ("exhibition", r"exhibit|open call|submissions|gallery|biennal|festival|show\b")]


def main(date: str) -> None:
    run = HERE / "runs" / date
    items = [x for s, xs in json.loads((run / "items.json").read_text()).items() for x in xs]
    out = HERE / "triage" / date
    out.mkdir(parents=True, exist_ok=True)
    rules = load_blocklist()
    today = dt.date.today()
    kept, dropped = [], []
    for x in items:
        text = f"{x['title']} {x['snippet']}".lower()
        page = run / "pages" / x["page"] if x.get("page") else None
        ptext = page.read_text().lower()[:6000] if page and page.exists() else ""
        hay = text + " " + ptext[:2500]
        d = parse_date(x.get("deadline", ""))
        x["days"] = (d - today).days if d else None
        x["date"] = d.isoformat() if d else ""
        why = ""
        if d and d < today:
            why = "deadline past"
        elif blocked_by(x, rules):
            why = "blocklist: " + blocked_by(x, rules)
        else:
            for name, rx in RULES:
                # the medium rule reads the title only: a grant page that lists "photography" among
                # eligible disciplines is not a photography call (Artadia was dropped that way on Oct 12)
                if re.search(rx, x["title"].lower() if name.startswith("medium") else hay):
                    why = name
                    break
        kind = next((k for k, rx in KIND if re.search(rx, text)), "other")
        x["kind"] = kind
        x["nyc"] = bool(NYC.search(hay))
        x["artsci"] = bool(ARTSCI.search(hay))
        x["fee"] = "free" if FREE.search(hay) else "fee" if FEE.search(hay) else ""
        x["funded"] = bool(FUNDED.search(hay))
        if not why and kind == "residency" and not x["funded"] and not x["nyc"] and not x["artsci"]:
            why = "residency, no money word, not NYC / art-science"
        if not why and kind == "exhibition" and x["fee"] == "fee" and not x["nyc"] and not x["artsci"]:
            why = "exhibition with a fee, no NYC / art-science angle"
        (dropped if why else kept).append((x, why))

    # order: soonest real deadline first, then no-date; NYC and art-science first inside a day
    kept.sort(key=lambda t: (t[0]["days"] if t[0]["days"] is not None else 9999, not t[0]["nyc"], not t[0]["artsci"]))
    cands = [x for x, _ in kept]
    (out / "candidates.json").write_text(json.dumps(cands, indent=1, ensure_ascii=False))

    n = 5
    size = -(-len(cands) // n)
    md = [f"# Triage candidates, {date}: {len(cands)} of {len(items)} (dropped {len(dropped)})", ""]
    for b in range(n):
        chunk = cands[b * size:(b + 1) * size]
        if not chunk:
            break
        md += [f"## Batch {b + 1} ({len(chunk)} items, #{b * size + 1}–#{b * size + len(chunk)})", ""]
        for i, x in enumerate(chunk, b * size + 1):
            flags = " ".join(f for f in [x["kind"], "NYC" if x["nyc"] else "", "art+sci" if x["artsci"] else "", x["fee"], "funded" if x["funded"] else ""] if f)
            dl = f"{x['date']} ({x['days']} d)" if x["date"] else "no date"
            md += [f"### #{i} {x['title']}", f"- source: {x['source']} · {flags} · deadline: {dl} · money: {x.get('money') or '—'}",
                   f"- url: {x['url']}" + (f" · page: runs/{date}/pages/{x['page']}" if x.get("page") else ""),
                   f"- {x['snippet'][:400]}", ""]
    (out / "candidates.md").write_text("\n".join(md))

    dm = [f"# Dropped, {date}: {len(dropped)} of {len(items)}", "", "Rule → items. If a rule is wrong, fix it in `triage.py` and run again.", ""]
    by: dict[str, list] = {}
    for x, why in dropped:
        by.setdefault(why.split(":")[0], []).append((x, why))
    for why, xs in sorted(by.items(), key=lambda t: -len(t[1])):
        dm += [f"## {why} ({len(xs)})", ""]
        dm += [f"- {x['title'][:90]} · {x['source']} · [link]({x['url']})" + (f" · {w}" if ":" in w else "") for x, w in xs]
        dm.append("")
    (out / "dropped.md").write_text("\n".join(dm))
    print(f"{len(items)} items → {len(cands)} candidates, {len(dropped)} dropped")
    for why, xs in sorted(by.items(), key=lambda t: -len(t[1])):
        print(f"  {len(xs):>4}  {why}")
    print(f"→ {out / 'candidates.md'}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else sorted(p.name for p in (HERE / 'runs').iterdir() if re.fullmatch(r'\d{4}-\d{2}-\d{2}', p.name))[-1])
