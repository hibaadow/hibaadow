#!/usr/bin/env python3
"""Drop-folder automation: put a video in ~/Clipper/Inbox, get clips in ~/Clipper/Clips.

  python3 watch.py            # keep watching (Ctrl+C to stop)
  python3 watch.py --once     # process whatever is in the Inbox, then exit

Finished source videos move to Inbox/Done. If one fails, it moves to Inbox/Failed
with a .log file explaining why. On a Mac you get a notification when clips are ready.
"""
import os
import shutil
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from clip import CLIPPER_HOME, process  # noqa: E402

INBOX = os.path.join(CLIPPER_HOME, "Inbox")
EXTS = (".mp4", ".mov", ".m4v", ".mkv", ".webm")


def notify(title, msg):
    if sys.platform == "darwin":
        msg = msg.replace('"', "'")
        subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "{title}"'],
                       capture_output=True)


def ready_files():
    """Videos whose size has stopped changing (fully copied/downloaded)."""
    files = [os.path.join(INBOX, f) for f in sorted(os.listdir(INBOX))
             if f.lower().endswith(EXTS) and not f.startswith(".")]
    sizes = {f: os.path.getsize(f) for f in files}
    time.sleep(3)
    return [f for f in files if os.path.exists(f) and os.path.getsize(f) == sizes[f] > 0]


def handle(path):
    name = os.path.basename(path)
    try:
        out, done = process(path, log=lambda m: print(m, flush=True))
        dest = os.path.join(INBOX, "Done")
        os.makedirs(dest, exist_ok=True)
        shutil.move(path, os.path.join(dest, name))
        notify("Clips ready ✂️", f"{len(done)} clips from {name}")
        if sys.platform == "darwin":
            subprocess.run(["open", out])
    except Exception:
        dest = os.path.join(INBOX, "Failed")
        os.makedirs(dest, exist_ok=True)
        with open(os.path.join(dest, name + ".log"), "w") as f:
            f.write(traceback.format_exc())
        shutil.move(path, os.path.join(dest, name))
        traceback.print_exc()
        notify("Clipping failed", f"{name}: see Inbox/Failed")


def main():
    os.makedirs(INBOX, exist_ok=True)
    os.makedirs(os.path.join(CLIPPER_HOME, "Clips"), exist_ok=True)
    once = "--once" in sys.argv
    print(f"Watching {INBOX} — drop a video in to clip it. (Ctrl+C to stop)", flush=True)
    while True:
        for f in ready_files():
            handle(f)
        if once:
            break
        time.sleep(7)


if __name__ == "__main__":
    main()
