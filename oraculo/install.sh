#!/bin/zsh
# Oraculo: build ~/Applications/Oraculo.app, put her files in ~/Library/Application Support/Oraculo,
# install the LaunchAgent art.edsonpavoni.oraculo, and retire the four agents she replaces
# (iPadTools, OracleEars, RaioEye, the Voicebox server: their plists go to ~/Library/LaunchAgents/retired/,
# their app bundles stay in ~/Applications for --rollback).
#
#   ./install.sh              install or update. The app is recompiled only when Oraculo.swift changed:
#                             a new binary resets her grants (Dropbox, microphone, camera), and macOS asks again.
#                             supervisor.py, ears_transcribe.py and the sigils are always refreshed (no grant lost).
#   ./install.sh --rollback   unload Oraculo, bring the four old agents back from retired/.
#   ./install.sh --uninstall  remove the agent, the app and her support folder (logs kept).
# NO CFBundleIdentifier in Info.plist, on purpose (2026-10-22 20:00): on this macOS 26.5 an app bundle WITH an
# identifier gets its menu bar icon hidden unless the identifier is in System Settings › Menu Bar › "Allow in the
# Menu Bar", and new identifiers were not being added to that list (tested: the same app without an identifier shows
# its icon; with any identifier, old or new, it is hidden at window y = -22). Without an identifier the grants
# (Dropbox, microphone, camera) are keyed by the executable's path instead, which works the same.
set -e
SRC=${0:A:h}
LABEL=art.edsonpavoni.oraculo
APP="$HOME/Applications/Oraculo.app"
BIN="$APP/Contents/MacOS/Oraculo"
SUPPORT="$HOME/Library/Application Support/Oraculo"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
RETIRED="$HOME/Library/LaunchAgents/retired"
LOGS="$HOME/Library/Logs/oraculo"
DOMAIN=gui/$(id -u)
OLD=(art.edsonpavoni.ipad com.edsonpavoni.oracle-ears com.edsonpavoni.raio-eye com.edsonpavoni.voicebox-server)

stop_hand_runs() {
  pkill -x Oraculo 2>/dev/null || true                              # a prototype run by hand (build.sh)
  pkill -f "supervisor.py .*--port=" 2>/dev/null || true            # a runner tested by hand on another port
  pkill -f "RaioEye/cam.py serve" 2>/dev/null || true               # RaioEye's orphan, if any
}

if [[ $1 == --uninstall ]]; then
  launchctl bootout $DOMAIN/$LABEL 2>/dev/null || true
  stop_hand_runs
  rm -f "$PLIST"; rm -rf "$APP" "$SUPPORT"
  echo "removed the agent, $APP and $SUPPORT (logs in $LOGS kept; the old agents stay retired: --rollback brings them back)"
  exit 0
fi

if [[ $1 == --rollback ]]; then
  launchctl bootout $DOMAIN/$LABEL 2>/dev/null || true
  stop_hand_runs
  sleep 2
  for l in $OLD; do
    [[ -f "$RETIRED/$l.plist" ]] || { echo "no retired plist for $l"; continue }
    mv "$RETIRED/$l.plist" "$HOME/Library/LaunchAgents/$l.plist"
    launchctl bootstrap $DOMAIN "$HOME/Library/LaunchAgents/$l.plist" && echo "back: $l"
  done
  echo "Oraculo unloaded (her plist $PLIST kept); the old four run again. The old runner reads $SRC/old/tools.json only if its plist says so."
  exit 0
fi

mkdir -p "$APP/Contents/MacOS" "$SUPPORT/icons" "$HOME/Library/LaunchAgents" "$RETIRED" "$LOGS"
HASH=$(shasum "$SRC/Oraculo.swift" | cut -d' ' -f1)
REBUILT=0
if [[ ! -x $BIN || $(cat "$SUPPORT/app.sha" 2>/dev/null) != $HASH ]]; then
  echo "compiling Oraculo.swift (a new identity asks the grants again: Dropbox, microphone, camera; not with Oraculo Signing)"
  swiftc -O "$SRC/Oraculo.swift" -o "$BIN"
  cat > "$APP/Contents/Info.plist" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Oraculo</string>
  <key>CFBundleExecutable</key><string>Oraculo</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>1.0</string>
  <key>LSUIElement</key><true/>
  <key>NSMicrophoneUsageDescription</key><string>Oraculo listens when you press your AirPods, and sends what you said to the oracle session.</string>
  <key>NSCameraUsageDescription</key><string>Oraculo keeps raio's eye on the laser bed (a snapshot before a job, a view during it).</string>
</dict></plist>
PL
  # Signed with the studio's own identity when it exists (keychain oraculo-sign, made 2026-10-24), so the
  # designated requirement is the same after every rebuild and TCC keeps the grants. Ad-hoc otherwise.
  if security find-identity -v -p codesigning 2>/dev/null | grep -q "Oraculo Signing"; then
    security unlock-keychain -p oraculo-sign "$HOME/Library/Keychains/oraculo-sign.keychain-db" 2>/dev/null || true
    codesign --force -s "Oraculo Signing" "$APP" && echo "signed: Oraculo Signing (grants should survive the next rebuild)"
  else
    codesign --force -s - "$APP"
  fi
  echo $HASH > "$SUPPORT/app.sha"
  REBUILT=1
else
  echo "app unchanged (grants kept)"
fi
# her files, copied out of Dropbox: the runner, the ears' transcriber, the sigils
cp "$SRC/supervisor.py" "$SUPPORT/supervisor.py"
cp "$SRC/../voice/ears_transcribe.py" "$SUPPORT/ears_transcribe.py"
cp "$SRC/icons/"*.png "$SUPPORT/icons/"

cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>$BIN</string></array>
  <key>EnvironmentVariables</key><dict>
    <key>ORACULO_TOOLS</key><string>$SRC/tools.json</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>5</integer>
  <key>ProcessType</key><string>Interactive</string>
  <key>StandardOutPath</key><string>$LOGS/launchd.log</string>
  <key>StandardErrorPath</key><string>$LOGS/launchd.log</string>
</dict></plist>
PL
plutil -lint "$PLIST" >/dev/null

# retire the four she replaces (first run) and stop everything that holds a port she will own
for l in $OLD; do
  launchctl bootout $DOMAIN/$l 2>/dev/null && echo "retired: $l" || true
  [[ -f "$HOME/Library/LaunchAgents/$l.plist" ]] && mv "$HOME/Library/LaunchAgents/$l.plist" "$RETIRED/$l.plist"
done
launchctl bootout $DOMAIN/$LABEL 2>/dev/null || true
stop_hand_runs
# Servers started by hand (a tool's serve.sh) hold their ports; stop them so the runner owns them.
# Only python server.py processes on tools.json's ports.
python3 - "$SRC/tools.json" <<'PY'
import json, os, signal, subprocess, sys
cfg = json.load(open(sys.argv[1]))
for t in cfg["tools"]:
    pids = subprocess.run(["lsof", "-tnP", "-iTCP:%d" % t["port"], "-sTCP:LISTEN"],
                          capture_output=True, text=True).stdout.split()
    for pid in pids:
        cmd = subprocess.run(["ps", "-o", "command=", "-p", pid], capture_output=True, text=True).stdout
        if "server.py" in cmd or "board.py" in cmd:
            os.kill(int(pid), signal.SIGTERM)
            print("stopped hand-started %s server (pid %s)" % (t["id"], pid))
PY
sleep 2
launchctl bootstrap $DOMAIN "$PLIST"
# first start reads tools.json through Dropbox, which can take a few seconds; the camera prompt may wait for a click
for i in {1..30}; do
  curl -sf -m 3 http://localhost:8888/status -o /tmp/oraculo-status.json && break
  sleep 1
done
if [[ ! -s /tmp/oraculo-status.json ]]; then
  echo "the runner did not come up in 30 s; see $LOGS/oraculo.log and $LOGS/runner.log"; tail -5 "$LOGS/oraculo.log" 2>/dev/null; exit 1
fi
python3 - <<'PY'
import json
s = json.load(open("/tmp/oraculo-status.json"))
print("Oraculo is up: http://localhost:8888  (iPad: http://%s:8888)   access: %s" % (s["host"], s["access"]))
for t in s["tools"]:
    print("  %-9s %-8s %-9s :%d" % (t["id"], t["kind"], t["state"], t["port"]))
if s["strays"]:
    print("  strays: " + ", ".join("%s on %d" % (x["dir"], x["port"]) for x in s["strays"]))
PY
ACCESS=$(python3 -c 'import json;print(json.load(open("/tmp/oraculo-status.json"))["access"])')
if [[ $ACCESS != ok ]]; then
  echo
  echo "⚠️  She cannot read the Dropbox folder yet (access: $ACCESS). If macOS asked, click Allow; else, one time:"
  echo "   System Settings › Privacy & Security › Files and Folders › Oraculo › Dropbox on (or Full Disk Access › + › $APP)."
  echo "   Nothing to restart: the runner retries every 10 s and the wall recovers by itself."
elif [[ $REBUILT == 1 ]]; then
  echo "app recompiled: answer Allow to the microphone and camera prompts; if Dropbox stops being readable, re-add $APP under Files and Folders."
fi
