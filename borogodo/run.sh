#!/bin/zsh
# borogodo: run the Monday crawl with its own venv (Python 3.12, outside Dropbox).
# Usage: ./run.sh [--only nyfa colossal] [--dry] [--baseline] [--fresh] [--selftest]
set -e
HERE="${0:A:h}"
VENV="$HOME/.venvs/borogodo"
if [ ! -x "$VENV/bin/python" ]; then
  echo "venv missing: uv venv --python 3.12 $VENV && uv pip install --python $VENV/bin/python crawl4ai pyyaml && $VENV/bin/crawl4ai-setup" >&2
  exit 1
fi
cd "$HERE"
exec "$VENV/bin/python" hunt.py "$@"
