#!/bin/zsh
# ninhada by hand: rebuild every litter's gallery, then serve dfm/ on 8876 for the Mac and the iPad.
# Oraculo's runner (studio/oraculo, tools.json) normally owns this port; this script is for a Mac without it.
cd "$(dirname "$0")/.."
for L in gen-design ipad-stand hub-veins; do (cd "$L" && ~/.venvs/shapeopt/bin/python scripts/build_gallery.py) || echo "gallery of $L not rebuilt"; done
echo "→ http://localhost:8876/ninhada/"
exec python3 -m http.server 8876 --bind 0.0.0.0
