#!/usr/bin/env python3
"""Transcribe a video locally with faster-whisper (free, offline after first run).

Writes into WORKDIR:
  transcript.json   words with start/end times
  transcript.txt    readable transcript with [mm:ss] timestamps
  energy.json       loudness per second (spots shouting, gasps, laughter)

Usage: python3 transcribe.py SOURCE.mp4 WORKDIR

Environment:
  CLIPPER_MODEL  whisper model: tiny, base, small (default), medium, large-v3
                 bigger = more accurate but slower
  CLIPPER_LANG   language code, e.g. "en" (default: auto-detect)
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_model():
    from faster_whisper import WhisperModel
    name = os.environ.get("CLIPPER_MODEL", "small")
    local = os.path.join(HERE, "models", f"whisper-{name}")
    src = local if os.path.isfile(os.path.join(local, "model.bin")) else name
    return WhisperModel(src, device="cpu", compute_type="int8",
                        cpu_threads=os.cpu_count() or 4,
                        download_root=os.path.join(HERE, "models"))


def decode_audio(src):
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", src, "-vn", "-f", "f32le",
                          "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32)


def transcribe(src, log=print):
    model = load_model()
    audio = decode_audio(src)
    total = len(audio) / 16000
    segs, info = model.transcribe(audio, language=os.environ.get("CLIPPER_LANG") or None,
                                  word_timestamps=True, vad_filter=False,
                                  condition_on_previous_text=False, beam_size=5)
    words, last = [], -10
    for seg in segs:
        pct = 100 * seg.end / max(total, 1)
        if pct - last >= 5:
            log(f"  transcribing… {pct:3.0f}%")
            last = pct
        for w in seg.words or []:
            t = w.word.strip()
            if t:
                words.append({"text": t, "start": round(w.start, 3), "end": round(w.end, 3),
                              "type": "word", "prob": round(w.probability, 3)})
    return {"language_code": info.language, "words": words}


def loudness_per_second(src):
    """Momentary loudness (LUFS) per second via ffmpeg's ebur128 filter."""
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-vn", "-af",
         "ebur128=metadata=1,ametadata=print:key=lavfi.r128.M:file=-",
         "-f", "null", "-"],
        capture_output=True, text=True)
    out, t = {}, None
    for line in p.stdout.splitlines():
        if line.startswith("frame:"):
            t = float(line.split("pts_time:")[1])
        elif "lavfi.r128.M=" in line and t is not None:
            out.setdefault(int(t), []).append(float(line.split("=")[1]))
    return {k: max(v) for k, v in sorted(out.items())}


def readable(words):
    lines, cur, start = [], [], 0.0
    for w in words:
        if not cur:
            start = w["start"]
        cur.append(w["text"])
        if w["text"].endswith((".", "?", "!")) and len(cur) > 6:
            lines.append(f"[{int(start // 60):02d}:{start % 60:05.2f}] {' '.join(cur)}")
            cur = []
    if cur:
        lines.append(f"[{int(start // 60):02d}:{start % 60:05.2f}] {' '.join(cur)}")
    return "\n".join(lines)


def run(src, work, log=print):
    os.makedirs(work, exist_ok=True)
    res = transcribe(src, log)
    with open(os.path.join(work, "transcript.json"), "w") as f:
        json.dump(res, f)
    with open(os.path.join(work, "transcript.txt"), "w") as f:
        f.write(readable(res["words"]))
    log("  measuring loudness…")
    with open(os.path.join(work, "energy.json"), "w") as f:
        json.dump(loudness_per_second(src), f)
    log(f"  {len(res['words'])} words transcribed (language: {res['language_code']})")


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
