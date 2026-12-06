#!/usr/bin/env python3
"""One command: long video in → finished vertical clips out. 100% local and free.

  python3 clip.py "My Video.mp4"                   # up to 5 clips → ~/Clipper/Clips/My Video/
  python3 clip.py video.mp4 --clips 3 --min 45 --max 60
  python3 clip.py video.mp4 --out ~/Desktop/clips
  python3 clip.py "https://www.youtube.com/watch?v=…"   # downloads it first
  python3 clip.py video.mp4 --plan                 # re-render from the edited clips.json

Steps: transcribe (faster-whisper) → pick stories → reframe + subtitles → MP4.
The transcript is cached, so re-runs on the same video skip straight to picking.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_TOOLS = os.path.join(HERE, ".tools", "env", "bin")      # ffmpeg/deno when installed without Homebrew
if os.path.isdir(_TOOLS) and _TOOLS not in os.environ.get("PATH", "").split(os.pathsep):
    os.environ["PATH"] = _TOOLS + os.pathsep + os.environ.get("PATH", "")
CLIPPER_HOME = os.path.expanduser(os.environ.get("CLIPPER_HOME", "~/Clipper"))


def safe_name(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    return re.sub(r"[^\w\- ]+", "", stem).strip() or "video"


def work_dir(src):
    st = os.stat(src)
    key = hashlib.sha1(f"{os.path.basename(src)}|{st.st_size}".encode()).hexdigest()[:10]
    return os.path.join(CLIPPER_HOME, ".work", key)


def write_summary(out, clips, src):
    lines = [f"Clips from: {os.path.basename(src)}", ""]
    for c in clips:
        a, b = c["segments"][0][0], c["segments"][-1][1]
        lines += [
            f"{c['name']}.mp4",
            f"  on-screen hook : {c['hook_title'].replace(chr(10), ' ')}",
            f"  opens with     : \"{c.get('hook_text', '')}\"",
            f"  source time    : {int(a // 60)}:{a % 60:04.1f} – {int(b // 60)}:{b % 60:04.1f}",
            f"  post caption   : \"{c.get('hook_text', '')}\" Watch till the end #fyp #storytime",
        ]
        if c.get("why"):
            lines.append(f"  why it works   : {c['why']}")
        lines.append("")
    with open(os.path.join(out, "clips.txt"), "w") as f:
        f.write("\n".join(lines))


def process(src, out=None, n_clips=5, use_plan=False, dur_range=(60, 90), log=print):
    import autoplan
    import render
    import transcribe

    src = os.path.abspath(os.path.expanduser(src))
    if not os.path.isfile(src):
        raise SystemExit(f"File not found: {src}")
    out = os.path.abspath(os.path.expanduser(out or os.path.join(CLIPPER_HOME, "Clips", safe_name(src))))
    os.makedirs(out, exist_ok=True)
    work = work_dir(src)
    t0 = time.time()

    log(f"▶ {os.path.basename(src)}")
    if not os.path.isfile(os.path.join(work, "energy.json")):
        log("Step 1/3: transcribing speech (local Whisper)…")
        transcribe.run(src, work, log=log)
    else:
        log("Step 1/3: transcript already cached ✓")

    plan_path = os.path.join(out, "clips.json")
    if use_plan and os.path.isfile(plan_path):
        log("Step 2/3: using your edited clips.json ✓")
        with open(plan_path) as f:
            clips = json.load(f)
    else:
        log(f"Step 2/3: finding the most gripping stories ({dur_range[0]}–{dur_range[1]} s)…")
        clips = autoplan.plan(work, n_clips, dur_range, log=log)
        with open(plan_path, "w") as f:
            json.dump(clips, f, indent=2)
        for c in clips:
            log(f"  • {c['name']} (~{c['est_seconds']:.0f}s) opens with: \"{c['hook_text']}\"")

    log(f"Step 3/3: editing {len(clips)} vertical clip(s)…")
    words = render.load_words(work)
    done = []
    for k, c in enumerate(clips, 1):
        log(f"  Clip {k}/{len(clips)}")
        done.append(render.render_clip(src, c, words, work, out, log=log))
    write_summary(out, clips, src)
    log(f"✓ {len(done)} clip(s) ready in {(time.time() - t0) / 60:.1f} min")
    return out, done


def main():
    ap = argparse.ArgumentParser(description="Turn a long video into vertical clips.")
    ap.add_argument("video", help="a video file, or a YouTube (or other) link")
    ap.add_argument("--clips", type=int, default=5, help="maximum number of clips")
    ap.add_argument("--min", type=int, default=60, help="minimum clip length (s)")
    ap.add_argument("--max", type=int, default=90, help="maximum clip length (s)")
    ap.add_argument("--out")
    ap.add_argument("--plan", action="store_true", help="re-render from the edited clips.json")
    a = ap.parse_args()
    import fetch
    if fetch.is_url(a.video):
        a.video = fetch.download(a.video, os.path.join(CLIPPER_HOME, "Downloads"))
    out, _ = process(a.video, a.out, a.clips, a.plan, (a.min, a.max))
    print(out)


if __name__ == "__main__":
    main()
