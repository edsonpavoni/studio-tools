"""The board.json run_place hands place.mjs (netmap.extract at design positions + the placement file),
for a sandbox board: python bench/boardjson.py gamb|rev3 [placement.json] > board.json"""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import netmap
src = os.path.join(HERE, {"gamb": "sandbox/ss-gambiarra", "rev3": "sandbox/ss-rev3"}[sys.argv[1]])
conf = json.load(open(os.path.join(src, sys.argv[2] if len(sys.argv) > 2 else "placement.json")))
d = json.load(open(os.path.join(src, "dist", "index", "board.handroute")))
bd = netmap.extract(os.path.join(src, "dist", "index", "circuit.json"), board=d.get("board") or {})
bd.update({"plane": conf.get("plane") or d.get("plane"), "edge": conf.get("edge") or [],
           "fixed": conf.get("fixed") or [], "swaps": conf.get("swaps") or []})
json.dump(bd, sys.stdout)
