#!/bin/sh
# RETIRED 2026-10-22: the ears live inside Oraculo now (studio/oraculo/Oraculo.swift; ./install.sh there). Kept for the record and for --rollback.
# Rebuild and reinstall OracleEars after editing OracleEars.swift or ears_transcribe.py.
set -e
cd "$(dirname "$0")"; A="$HOME/Applications/OracleEars.app"
swiftc -O OracleEars.swift -o "$A/Contents/MacOS/OracleEars"
mkdir -p "$A/Contents/Resources" && cp ears_transcribe.py "$A/Contents/Resources/"
codesign --force --sign - "$A"
launchctl kickstart -k "gui/$(id -u)/com.edsonpavoni.oracle-ears"
echo "OracleEars reinstalled"
