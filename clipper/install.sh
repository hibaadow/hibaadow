#!/usr/bin/env bash
# One-time setup for Clipper on macOS (also works on Linux). Everything is free.
#   ./install.sh               install everything
#   ./install.sh --autostart   …and keep the Clipper app running from login
#   ./install.sh --with-ai     …and add the free local AI story reviewer (Ollama, ~5 GB)
#   (flags can be combined)
set -euo pipefail
cd "$(dirname "$0")"
HERE="$(pwd)"
CLIPPER_HOME="${CLIPPER_HOME:-$HOME/Clipper}"
AUTOSTART=0
WITH_AI=0
for a in "$@"; do
  case "$a" in
    --autostart) AUTOSTART=1 ;;
    --with-ai) WITH_AI=1 ;;
  esac
done

echo "== Clipper setup =="
if [[ "$(uname)" == "Darwin" ]]; then
  if ! command -v brew >/dev/null 2>&1; then
    echo "Homebrew is needed first. Install it from https://brew.sh then re-run ./install.sh"
    exit 1
  fi
  brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
  brew list python@3.12 >/dev/null 2>&1 || brew install python@3.12
  brew list deno >/dev/null 2>&1 || brew install deno        # lets yt-dlp read YouTube links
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
.venv/bin/pip install -q -U "yt-dlp[default]"             # always the newest: YouTube changes often

echo "-- Face detector model"
mkdir -p models
[ -f models/face_res10.caffemodel ] || curl -fsSL -o models/face_res10.caffemodel \
  https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel
[ -f models/face_deploy.prototxt ] || curl -fsSL -o models/face_deploy.prototxt \
  https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt

echo "-- Whisper speech model (one-time download, ~480 MB)"
.venv/bin/python -c "import sys; sys.path.insert(0, '.'); import transcribe; transcribe.load_model()"

if [[ $WITH_AI == 1 ]]; then
  echo "-- Local AI story reviewer (Ollama + qwen2.5:7b, free, ~5 GB)"
  if [[ "$(uname)" == "Darwin" ]]; then
    brew list ollama >/dev/null 2>&1 || brew install ollama
    brew services start ollama >/dev/null 2>&1 || true
  fi
  if command -v ollama >/dev/null 2>&1; then
    for _ in $(seq 1 15); do ollama list >/dev/null 2>&1 && break; sleep 1; done
    ollama pull qwen2.5:7b
  else
    echo "   Install Ollama from https://ollama.com, then run: ollama pull qwen2.5:7b"
  fi
fi

echo "-- Folders and launchers"
mkdir -p "$CLIPPER_HOME/Inbox" "$CLIPPER_HOME/Clips"

printf '%s\n' '#!/usr/bin/env bash' \
  "exec \"$HERE/.venv/bin/python\" \"$HERE/clip.py\" \"\$@\"" > clip
chmod +x clip

LAUNCHER="$CLIPPER_HOME/Open Clipper.command"
printf '%s\n' '#!/usr/bin/env bash' \
  '# Double-click to open Clipper in your browser. Keep this window open while it works.' \
  'export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"' \
  'if curl -s -o /dev/null http://localhost:8765; then open http://localhost:8765; exit 0; fi' \
  "exec \"$HERE/.venv/bin/python\" \"$HERE/server.py\"" > "$LAUNCHER"
chmod +x "$LAUNCHER"
rm -f "$CLIPPER_HOME/Start Clipper.command"     # launcher from older versions

if [[ $AUTOSTART == 1 && "$(uname)" == "Darwin" ]]; then
  AGENTS="$HOME/Library/LaunchAgents"
  PLIST="$AGENTS/com.clipper.app.plist"
  mkdir -p "$AGENTS"
  if [ -f "$AGENTS/com.clipper.watch.plist" ]; then          # older version's watcher
    launchctl unload "$AGENTS/com.clipper.watch.plist" 2>/dev/null || true
    rm -f "$AGENTS/com.clipper.watch.plist"
  fi
  cat > "$PLIST" <<PLIST_END
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.clipper.app</string>
  <key>ProgramArguments</key><array>
    <string>$HERE/.venv/bin/python</string><string>$HERE/server.py</string><string>--no-open</string>
  </array>
  <key>EnvironmentVariables</key><dict>
    <key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
    <key>CLIPPER_HOME</key><string>$CLIPPER_HOME</string>
  </dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>LowPriorityIO</key><true/>
  <key>StandardOutPath</key><string>$CLIPPER_HOME/clipper.log</string>
  <key>StandardErrorPath</key><string>$CLIPPER_HOME/clipper.log</string>
</dict></plist>
PLIST_END
  launchctl unload "$PLIST" 2>/dev/null || true
  launchctl load -w "$PLIST"
  echo "-- Auto-start on: Clipper runs in the background from login"
fi

echo
echo "✓ Done."
if [[ $AUTOSTART == 1 && "$(uname)" == "Darwin" ]]; then
  echo "  Clipper is at http://localhost:8765 (bookmark it)."
  sleep 2
  open http://localhost:8765 || true
else
  echo "  Double-click \"Open Clipper\" in $CLIPPER_HOME to start."
fi
