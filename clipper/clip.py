#!/usr/bin/env python3
"""One command: long video in → finished vertical clips out. 100% local and free.

  python3 clip.py "My Video.mp4"                  # 5 clips → ~/Clipper/Clips/My Video/
  python3 clip.py video.mp4 --clips 3             # number of clips
  python3 clip.py video.mp4 --out ~/Desktop/clips
  python3 clip.py video.mp4 --plan                # re-render using the edited clips.json
                                                  # in the output folder (no re-pick)

Steps: transcribe (faster-whisper) → auto-pick moments → reframe + subtitles → MP4.
The transcript is cached, so re-runs on the same video skip straight to rendering.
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
CLIPPER_HOME = os.path.expanduser(os.environ.get("CLIPPER_HOME", "~/Clipper"))


def safe_name(path):
    stem = os.path.splitext(os.path.basename(path))[0]
    return re.sub(r"[^\w\- ]+", "", stem).strip() or "video"


def work_dir(src):
    st = os.stat(src)
    key = hashlib.sha1(f"{os.path.basename(src)}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:10]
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
            f"  post caption   : \"{c.get('hook_text', '')}\" 😳 Watch till the end #fyp #viral",
            "",
        ]
    with open(os.path.join(out, "clips.txt"), "w") as f:
        f.write("\n".join(lines))


def process(src, out=None, n_clips=5, use_plan=False):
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

    print(f"▶ {os.path.basename(src)}")
    if not os.path.isfile(os.path.join(work, "energy.json")):
        print("1/3 Transcribing (local Whisper — first run downloads the model once)…")
        transcribe.run(src, work)
    else:
        print("1/3 Transcript cached ✓")

    plan_path = os.path.join(out, "clips.json")
    if use_plan and os.path.isfile(plan_path):
        print("2/3 Using your edited clips.json ✓")
        with open(plan_path) as f:
            clips = json.load(f)
    else:
        print(f"2/3 Finding the {n_clips} most gripping moments…")
        clips = autoplan.plan(work, n_clips)
        with open(plan_path, "w") as f:
            json.dump(clips, f, indent=2)
        for c in clips:
            print(f"    {c['name']}  ~{c.get('est_seconds', 0):.0f}s  hook: \"{c.get('hook_text', '')}\"")

    print("3/3 Rendering vertical clips…")
    words = render.load_words(work)
    done = []
    for c in clips:
        done.append(render.render_clip(src, c, words, work, out))
    write_summary(out, clips, src)
    print(f"✓ {len(done)} clips in {out}  ({(time.time() - t0) / 60:.1f} min)")
    return out, done


def main():
    ap = argparse.ArgumentParser(description="Turn a long video into vertical clips.")
    ap.add_argument("video")
    ap.add_argument("--clips", type=int, default=5)
    ap.add_argument("--out")
    ap.add_argument("--plan", action="store_true", help="re-render from the edited clips.json")
    a = ap.parse_args()
    process(a.video, a.out, a.clips, a.plan)


if __name__ == "__main__":
    main()
