"""Soundtrack for THE AGENCY: dark ambient bed, a ticking pulse that tightens as the risk climbs,
sound effects cued from timeline.json, and the voiceover. Writes $SCR/2am_mix.wav."""
import json, os, wave
import numpy as np

SCR = os.environ["SCR"]
HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, "timeline.json")))
L = TL["lines"]; DUR = TL["duration"]; SR = 44100; N = int(SR * DUR); tt = np.arange(N) / SR
rng = np.random.default_rng(3)
def env(pts): ts, vs = zip(*pts); return np.interp(tt, ts, vs).astype(np.float32)
def filt(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
    if lo: m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
    if hi: m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x)).astype(np.float32)
norm = lambda x: x / (np.max(np.abs(x)) + 1e-9)
def place(buf, sig, t0, g=1.0):
    i = int(t0 * SR); j = min(len(buf), i + len(sig))
    if 0 <= i < len(buf): buf[i:j] += sig[:j - i] * g
def burst(d, lo, hi, a=0.01, dec=4.0):
    n = int(d * SR); t = np.arange(n) / SR
    return norm(filt(rng.normal(0, 1, n).astype(np.float32), lo, hi)) * (np.minimum(1, t / a) * np.exp(-dec * t)).astype(np.float32)
def tone(f, d, dec=6.0, harm=((1, 1.0),)):
    t = np.arange(int(d * SR)) / SR
    return (sum(a * np.sin(2 * np.pi * f * h * t) for h, a in harm) * np.exp(-dec * t)).astype(np.float32)
def thump(d=0.4, f=55, dec=10):
    t = np.arange(int(d * SR)) / SR
    return (np.sin(2 * np.pi * f * t * (1 + 0.8 * np.exp(-t * 35))) * np.exp(-t * dec)).astype(np.float32)
def boom(d=2.5):
    t = np.arange(int(d * SR)) / SR
    return norm(np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t * 1.5) + 28) / SR) * np.exp(-t * 1.6) + burst(d, 30, 400, 0.005, 3) * 0.5).astype(np.float32)
ch = lambda i, k: L[i]["chunks"][min(k, len(L[i]["chunks"]) - 1)][0]
st = lambda i: L[i]["start"]

# ---- bed: soft drone, a music-box motif that turns sour, a pulse from the reveal on
note = lambda n: 440 * 2 ** ((n - 69) / 12)
drone = np.zeros(N, np.float32)
for m, w in ((45, 0.5), (52, 0.3), (57, 0.25), (60, 0.18)):
    drone += w * np.sin(2 * np.pi * note(m) * tt * (1 + 0.002 * np.sin(tt * 0.3 + m))).astype(np.float32)
drone = filt(drone, 40, 900) * (0.8 + 0.2 * np.sin(tt * 0.5)).astype(np.float32)
air = norm(filt(rng.normal(0, 1, N).astype(np.float32), 200, 2000)) * 0.15
# lo-fi: soft Rhodes-ish chords (Fmaj7 Em7 Dm7 Cmaj7), brushed beat, vinyl crackle, rain
def keys(f, d):
    t_ = np.arange(int(d * SR)) / SR
    return ((np.sin(2 * np.pi * f * t_) + 0.3 * np.sin(4 * np.pi * f * t_) + 0.1 * np.sin(6 * np.pi * f * t_))
            * np.exp(-t_ * 1.6) * np.minimum(1, t_ / 0.01)).astype(np.float32)
CH = [[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]]
bar = 60 / 112 * 4
music = np.zeros(N, np.float32); t = 0.0; k = 0
while t < DUR:
    for n in CH[k % 4]: place(music, keys(note(n), bar), t, 0.05)
    place(music, keys(note(CH[k % 4][0] - 12), bar), t, 0.06)
    for b in range(4):
        tb = t + b * bar / 4
        if b in (0, 2): place(music, thump(0.25, 55, 14), tb, 0.18)
        if b in (1, 3): place(music, burst(0.12, 1500, 6000, 0.002, 30), tb, 0.05)
        place(music, burst(0.04, 5000, 10000, 0.001, 80), tb + bar / 8, 0.02)
    t += bar; k += 1
music = filt(music, None, 3500)
crack = np.zeros(N, np.float32)
for k in range(int(DUR * 8)):
    i0 = int(rng.uniform(0, N - 200)); crack[i0:i0 + 40] += rng.normal(0, 1, 40).astype(np.float32) * 0.3
rainn = norm(filt(rng.normal(0, 1, N).astype(np.float32), 1200, 7000))
music = music * env([(0, 0.6), (1.0, 1), (DUR - 3, 1), (DUR, 0)]) + filt(crack, 1000, 6000) * 0.04 + rainn * 0.025

# ---- sfx (chaotic)
sfx = np.zeros(N, np.float32)
def whoosh(t0, g=0.1):
    n = int(0.3 * SR); w = filt(rng.normal(0, 1, n).astype(np.float32), 800, 6000); place(sfx, norm(w) * np.sin(np.linspace(0, np.pi, n)).astype(np.float32), t0, g)
def record_scratch(t0, g=0.18):
    n = int(0.35 * SR); tt_ = np.arange(n) / SR
    place(sfx, (filt(rng.normal(0, 1, n).astype(np.float32), 400, 3000) * np.sin(2 * np.pi * 9 * tt_) * np.exp(-tt_ * 6)).astype(np.float32), t0, g)
place(sfx, boom(1.6), 0.05, 0.6)
for l in L: whoosh(l["start"] - 0.05)
record_scratch(st(3)); record_scratch(st(9)); record_scratch(st(4) + 0.6)
for k in range(10): place(sfx, burst(0.03, 3000, 9000, 0.001, 90), st(5) + k * 0.05, 0.05)   # rain patter burst
place(sfx, boom(2.0), st(9) + 0.1, 0.6)
place(sfx, thump(0.4, 60, 10), ch(11, 1), 0.7)
for k in range(6): place(sfx, burst(0.025, 2000, 7000, 0.001, 120), ch(13, 3) + k * 0.06, 0.12)
place(sfx, boom(2.5), st(14), 0.4)
rainy = norm(filt(rng.normal(0, 1, N).astype(np.float32), 2000, 8000)) * env([(0, 0), (st(5), 0), (st(5) + 0.2, 0.7), (st(6), 0.7), (st(6) + 0.3, 0), (DUR, 0)])
sfx += rainy * 0.15

# ---- voice
vo = np.zeros(N, np.float32)
for l in L:
    a = np.load(f"{SCR}/vofyre/vo_{l['i']:02d}.npy").astype(np.float32); place(vo, a / (np.max(np.abs(a)) + 1e-9) * 0.9, l["start"])
duck = 1 - 0.3 * np.clip(np.convolve(np.abs(vo), np.ones(4410) / 4410, mode="same") / 0.08, 0, 1)
mix = music * duck + sfx * 0.55 + vo
mix = np.tanh(mix * 1.1) / np.tanh(1.1); mix = mix / np.max(np.abs(mix)) * 0.93
st2 = (np.stack([mix, mix], 1) * 32767).astype(np.int16)
with wave.open(f"{SCR}/fyre_mix.wav", "w") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st2.tobytes())
print("ok", DUR)
