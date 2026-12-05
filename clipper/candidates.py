#!/usr/bin/env python3
"""Rank candidate moments to speed up picking the 5 most gripping clips.

Scores sliding windows of the transcript on signals that correlate with
retention: emotionally loaded words, questions/accusations, rapid back-and-forth,
loudness spikes (shouting, gasps, laughter) and reaction words.
The final pick is editorial — read the top windows in transcript.txt.

Usage: python3 candidates.py WORKDIR [--window 75] [--top 15]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import EMOTION, clean  # noqa: E402

REVEAL = set("""actually truth honestly secret found found_out admit admitted confess realize
realized turns turned apparently never always why how dare what""".split())
REACT = {"what", "no", "oh", "wow", "seriously", "really", "wait", "excuse", "omg"}


def main():
    work = sys.argv[1]
    win = float(sys.argv[sys.argv.index("--window") + 1]) if "--window" in sys.argv else 75
    top = int(sys.argv[sys.argv.index("--top") + 1]) if "--top" in sys.argv else 15
    words = [w for w in json.load(open(os.path.join(work, "transcript.json")))["words"]
             if w.get("type") == "word"]
    energy = {int(k): v for k, v in json.load(open(os.path.join(work, "energy.json"))).items()}
    base = sorted(energy.values())[len(energy) // 2] if energy else -30
    end = words[-1]["end"]
    rows = []
    t = 0.0
    while t + 30 < end:
        ws = [w for w in words if t <= w["start"] < t + win]
        if len(ws) < 40:
            t += 5
            continue
        c = [clean(w["text"]) for w in ws]
        emo = sum(x in EMOTION for x in c)
        rev = sum(x in REVEAL for x in c)
        q = sum(w["text"].endswith("?") for w in ws)
        ex = sum(w["text"].endswith("!") for w in ws)
        spk = sum(1 for a, b in zip(ws, ws[1:]) if a.get("speaker_id") != b.get("speaker_id"))
        loud = sum(1 for s in range(int(t), int(t + win)) if energy.get(s, -70) > base + 8)
        react = sum(x in REACT for x in c)
        score = 2 * emo + 1.5 * rev + 1.2 * q + ex + 0.6 * spk + 0.8 * loud + react
        rows.append((score, t, " ".join(w["text"] for w in ws[:28])))
        t += 5
    rows.sort(reverse=True)
    picked = []
    for r in rows:   # non-overlapping
        if all(abs(r[1] - p[1]) >= win for p in picked):
            picked.append(r)
        if len(picked) == top:
            break
    for s, t, txt in picked:
        print(f"{s:6.1f}  {int(t // 60):02d}:{t % 60:04.1f}  {txt}…")


if __name__ == "__main__":
    main()
