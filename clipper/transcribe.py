#!/usr/bin/env python3
"""Transcribe a source video with word-level timestamps + speaker labels.

Default engine: local faster-whisper (CTranslate2 model dir in $WHISPER_MODEL,
default ./models/whisper-small). Optional: --engine elevenlabs (scribe API,
adds speaker labels; uses ElevenLabs credits). Writes:
  <workdir>/transcript.json   raw API response (words with start/end/speaker)
  <workdir>/transcript.txt    readable transcript with [mm:ss] timestamps, for
                              picking moments
  <workdir>/energy.json       per-second loudness (helps spot shouting/conflict)

Usage: python3 transcribe.py SOURCE.mp4 WORKDIR [--engine whisper|elevenlabs]
"""
import json
import os
import subprocess
import sys
import urllib.request
import uuid


def extract_audio(src, out):
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-vn", "-ac", "1",
         "-ar", "16000", "-b:a", "64k", out],
        check=True,
    )


def elevenlabs_stt(audio_path):
    key = os.environ.get("ELEVENLABS_API_KEY", "proxy-injected")
    boundary = uuid.uuid4().hex
    fields = {
        "model_id": "scribe_v1",
        "timestamps_granularity": "word",
        "diarize": "true",
        "tag_audio_events": "true",
    }
    body = b""
    for k, v in fields.items():
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode()
    with open(audio_path, "rb") as f:
        data = f.read()
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
             f"filename=\"audio.mp3\"\r\nContent-Type: audio/mpeg\r\n\r\n").encode()
    body += data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/speech-to-text", data=body, method="POST",
        headers={"xi-api-key": key,
                 "Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=1800) as r:
        return json.loads(r.read())


def whisper_stt(audio_path):
    from faster_whisper import WhisperModel
    here = os.path.dirname(os.path.abspath(__file__))
    mdir = os.environ.get("WHISPER_MODEL", os.path.join(here, "models", "whisper-small"))
    model = WhisperModel(mdir, device="cpu", compute_type="int8",
                         cpu_threads=os.cpu_count() or 4)
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", audio_path, "-f", "f32le",
                          "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.float32)
    segs, info = model.transcribe(audio, language=os.environ.get("LANG_CODE", "en"),
                                  word_timestamps=True, vad_filter=False,
                                  condition_on_previous_text=False, beam_size=5)
    words = []
    for seg in segs:
        print(f"  {seg.start:7.1f}s  {seg.text.strip()[:70]}", flush=True)
        for w in seg.words or []:
            words.append({"text": w.word.strip(), "start": round(w.start, 3),
                          "end": round(w.end, 3), "type": "word",
                          "prob": round(w.probability, 3)})
    return {"language_code": info.language, "words": words}


def loudness_per_second(src):
    """Momentary loudness sampled once per second via ebur128."""
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", src, "-vn", "-af",
         "ebur128=metadata=1,ametadata=print:key=lavfi.r128.M:file=-",
         "-f", "null", "-"],
        capture_output=True, text=True,
    )
    out, t = {}, None
    for line in p.stdout.splitlines():
        if line.startswith("frame:"):
            t = float(line.split("pts_time:")[1])
        elif "lavfi.r128.M=" in line and t is not None:
            v = float(line.split("=")[1])
            out.setdefault(int(t), []).append(v)
    return {k: max(v) for k, v in sorted(out.items())}


def fmt(t):
    return f"{int(t // 60):02d}:{t % 60:05.2f}"


def readable(words):
    lines, cur, cur_spk, start = [], [], None, 0
    for w in words:
        if w.get("type") == "spacing":
            continue
        spk = w.get("speaker_id")
        if cur and (spk != cur_spk or w["text"].rstrip().endswith((".", "?", "!")) and len(cur) > 12):
            if w["text"].rstrip().endswith((".", "?", "!")) and spk == cur_spk:
                cur.append(w["text"])
                lines.append(f"[{fmt(start)}] {cur_spk + ': ' if cur_spk else ''}{' '.join(cur)}")
                cur = []
                continue
            lines.append(f"[{fmt(start)}] {cur_spk + ': ' if cur_spk else ''}{' '.join(cur)}")
            cur = []
        if not cur:
            start, cur_spk = w["start"], spk
        cur.append(w["text"])
    if cur:
        lines.append(f"[{fmt(start)}] {cur_spk + ': ' if cur_spk else ''}{' '.join(cur)}")
    return "\n".join(lines)


def main():
    src, work = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    audio = os.path.join(work, "audio.mp3")
    print("extracting audio…")
    extract_audio(src, audio)
    engine = sys.argv[sys.argv.index("--engine") + 1] if "--engine" in sys.argv else "whisper"
    print(f"transcribing ({engine})…")
    res = elevenlabs_stt(audio) if engine == "elevenlabs" else whisper_stt(audio)
    with open(os.path.join(work, "transcript.json"), "w") as f:
        json.dump(res, f)
    with open(os.path.join(work, "transcript.txt"), "w") as f:
        f.write(readable(res["words"]))
    print("measuring loudness…")
    with open(os.path.join(work, "energy.json"), "w") as f:
        json.dump(loudness_per_second(src), f)
    print("done:", len(res["words"]), "tokens")


if __name__ == "__main__":
    main()
