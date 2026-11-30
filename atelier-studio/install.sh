#!/usr/bin/env bash
# macOS / Linux installer. Creates a private virtual environment in .venv
set -e
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "Please install FFmpeg first:  macOS: brew install ffmpeg   Ubuntu: sudo apt install ffmpeg"; exit 1; }
command -v espeak-ng >/dev/null || echo "Tip: install espeak-ng too (brew install espeak-ng / sudo apt install espeak-ng) - Kokoro uses it for unusual words."
python3 -m venv .venv
. .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python -m atelier check
echo
echo "Installed. Start the studio with:  ./start.sh"
