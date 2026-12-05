#!/usr/bin/env bash
# One-time setup for Clipper on macOS (also works on Linux).
#   ./install.sh               install everything
#   ./install.sh --autostart   …and start the Inbox watcher automatically at login
set -euo pipefail
cd "$(dirname "$0")"
HERE="$(pwd)"
CLIPPER_HOME="${CLIPPER_HOME:-$HOME/Clipper}"

echo "== Clipper setup =="
if [[ "$(uname)" == "Darwin" ]]; then
  if ! command -v brew >/dev/null 2>&1; then
    echo "Homebrew is needed first. Install it from https://brew.sh then re-run ./install.sh"
    exit 1
  fi
  brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
  brew list python@3.12 >/dev/null 2>&1 || brew install python@3.12
  PY="$(brew --prefix)/bin/python3.12"
else
  PY="$(command -v python3)"
fi

FILTERS="$(ffmpeg -hide_banner -filters 2>/dev/null || true)"
if ! grep -q " ass " <<<"$FILTERS"; then
  echo "Your ffmpeg can't draw subtitles (missing libass). On a Mac: brew reinstall ffmpeg"
  exit 1
fi

echo "-- Python packages"
"$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt

echo "-- Face detector model"
mkdir -p models
[ -f models/face_res10.caffemodel ] || curl -fsSL -o models/face_res10.caffemodel \
  https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel
[ -f models/face_deploy.prototxt ] || curl -fsSL -o models/face_deploy.prototxt \
  https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt

echo "-- Whisper speech model (one-time download, ~480 MB)"
.venv/bin/python -c "import sys; sys.path.insert(0, '.'); import transcribe; transcribe.load_model()"

echo "-- Folders and launchers"
mkdir -p "$CLIPPER_HOME/Inbox" "$CLIPPER_HOME/Clips"
cat > clip <<EOF
#!/usr/bin/env bash
exec "$HERE/.venv/bin/python" "$HERE/clip.py" "\$@"
EOF
chmod +x clip
cat > "$CLIPPER_HOME/Start Clipper.command" <<EOF
#!/usr/bin/env bash
# Double-click to start watching ~/Clipper/Inbox. Close the window to stop.
export PATH="/opt/homebrew/bin:/usr/local/bin:\$PATH"
exec "$HERE/.venv/bin/python" "$HERE/watch.py"
EOF
chmod +x "$CLIPPER_HOME/Start Clipper.command"

if [[ "${1:-}" == "--autostart" && "$(uname)" == "Darwin" ]]; then
  PLIST="$HOME/Library/LaunchAgents/com.clipper.watch.plist"
  mkdir -p "$HOME/Library/LaunchAgents"
  cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.clipper.watch</string>
  <key>ProgramArguments</key><array>
    <string>$HERE/.venv/bin/python</string><string>$HERE/watch.py</string>
  </array>
  <key>EnvironmentVariables</key><dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
    <key>CLIPPER_HOME</key><string>$CLIPPER_HOME</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>LowPriorityIO</key><true/>
  <key>StandardOutPath</key><string>$CLIPPER_HOME/watch.log</string>
  <key>StandardErrorPath</key><string>$CLIPPER_HOME/watch.log</string>
</dict></plist>
EOF
  launchctl unload "$PLIST" 2>/dev/null || true
  launchctl load -w "$PLIST"
  echo "-- Auto-start on: the Inbox is watched in the background (log: $CLIPPER_HOME/watch.log)"
fi

echo
echo "✓ Done. Drop a video into $CLIPPER_HOME/Inbox"
[[ "${1:-}" == "--autostart" ]] || echo "  then double-click \"Start Clipper\" in $CLIPPER_HOME (or run: ./clip your-video.mp4)"
