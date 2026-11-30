"""Multi-voice, emotional voiceover for MY STORY. Each line = several segments (speaker + emotion), each read in one
pass in that speaker's voice, then joined with short gaps. Writes $SCR/vostory2/vo_XX.npy + timeline.json."""
import json, os, subprocess, sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cast import VOICES, EMO, STORY, SAY
SCR = os.environ["SCR"]; OUT = f"{SCR}/vostory2"; os.makedirs(OUT, exist_ok=True); SR = 24000
kk = Kokoro(f"{SCR}/kokoro/kokoro-v1.0.onnx", f"{SCR}/kokoro/voices-v1.0.bin")

def trim(a, thr=0.008):
    idx = np.where(np.abs(a) > thr)[0]
    return a if len(idx) == 0 else a[max(0, idx[0] - int(0.02 * SR)): idx[-1] + int(0.06 * SR)]

def pitch(a, f):
    if f == 1.0: return a
    n = int(len(a) / f); return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)

def say(who, emo, text):
    v, bs, bp = VOICES[who]; sp, pf, g, trem = EMO[emo]
    spoken = " ".join(SAY.get(w, w) for w in text.split())
    a, _ = kk.create(spoken, voice=v, speed=bs * sp, lang="en-us", sentence_pause=0.22, clause_pause=0.1)
    a = pitch(trim(np.asarray(a, np.float32)), bp * pf)
    a = a / (np.max(np.abs(a)) + 1e-9) * 0.8
    if trem:                                                     # crying: shaky voice (tremolo + slight vibrato)
        t = np.arange(len(a)) / SR
        a = a * (1 - 0.28 * (0.5 + 0.5 * np.sin(2 * np.pi * 6.5 * t)))
        idx = np.clip(np.arange(len(a)) + (0.0009 * SR * np.sin(2 * np.pi * 5 * t)), 0, len(a) - 1)
        a = np.interp(idx, np.arange(len(a)), a).astype(np.float32)
    if emo == "yelling": a = np.tanh(a * 1.8) / np.tanh(1.8)   # a bit of push
    return (a * g).astype(np.float32)

def mark(who, emo, text):
    """caption markers: other characters' speech in the second colour, Mia's big emotions in the first"""
    m = "_" if who != "M" else ("*" if emo in ("yelling", "shocked", "angry", "excited") else "")
    return " ".join(f"{m}{w}{m}" if m else w for w in text.split())

def chunks(text, n=5):
    w = text.split(); out, cur = [], []
    for x in w:
        cur.append(x)
        if len(cur) >= n or (len(cur) >= 3 and x[-1] in ".,?!"): out.append(" ".join(cur)); cur = []
    if cur: out.append(" ".join(cur))
    return out

meta, S = [], 0.5
for i, (scene, segs) in enumerate(STORY):
    parts, caps, tcur = [], [], 0.0
    for k, (who, emo, text) in enumerate(segs):
        a = say(who, emo, text)
        if k: gap = np.zeros(int((0.28 if who != segs[k - 1][0] else 0.16) * SR), np.float32); parts.append(gap); tcur += len(gap) / SR
        d = len(a) / SR; cs = chunks(text); L = [max(3, len(c)) for c in cs]; tot = sum(L); t0 = tcur
        for c, l in zip(cs, L):
            caps.append([t0, t0 + d * l / tot, mark(who, emo, c)]); t0 += d * l / tot
        parts.append(a); tcur += d
    a = np.concatenate(parts)
    sf.write(f"{OUT}/raw_{i:02d}.wav", a, SR)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{OUT}/raw_{i:02d}.wav", "-af", "aresample=44100,aecho=0.8:0.5:40|80:0.05|0.025", "-ac", "1", f"{OUT}/vo_{i:02d}.wav"], check=True)
    b, _ = sf.read(f"{OUT}/vo_{i:02d}.wav", dtype="float32"); np.save(f"{OUT}/vo_{i:02d}.npy", b)
    dur = len(a) / SR
    meta.append({"i": i, "scene": scene, "start": round(S, 3), "dur": round(dur, 3),
                 "chunks": [[round(S + c0, 3), round(S + c1, 3), cap] for c0, c1, cap in caps],
                 "text": " ".join(t for _, _, t in segs)})
    S += dur + (0.35 if i + 1 < len(STORY) and STORY[i + 1][0] in ("kids", "aisle", "speech", "cry", "lesson", "end") else 0.18)
end = meta[-1]["start"] + meta[-1]["dur"] + 3.5
json.dump({"lines": meta, "duration": round(end, 2)}, open(os.path.join(HERE, "timeline.json"), "w"), indent=1)
print(f"total {end:.1f}s")
