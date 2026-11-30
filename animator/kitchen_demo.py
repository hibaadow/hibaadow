"""10-second demo: the kitchen painting brought to life (chopping, head nod, hair sway, breathing, blink, lip-sync,
steam, candle flicker, sound). usage: SCR=<scratch with kokoro/> python kitchen_demo.py out.mp4 [--still t png]"""
import math, os, subprocess, sys
import numpy as np, cv2, soundfile as sf
from engine import Puppet, Part, Field, Face, poly_mask, ellipse_mask, radial_taper, steam, candle, render, smooth

HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.environ.get("SCR", "/tmp")
DUR, FPS, SR = 10.0, 30, 44100
LINE_T0 = 2.4
LINE = "Okay, so you will not believe what my boyfriend did last night."

# ---------------------------------------------------------------- voice (Mia = voice A) + lip-sync envelope
def make_voice():
    from kokoro_onnx import Kokoro
    kk = Kokoro(f"{SCR}/kokoro/kokoro-v1.0.onnx", f"{SCR}/kokoro/voices-v1.0.bin")
    a, sr = kk.create(LINE, voice="af_bella", speed=1.08, lang="en-us")
    a = np.asarray(a, np.float32); a /= np.max(np.abs(a)) + 1e-9
    a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a).astype(np.float32)
    return a

VOICE = make_voice()
_env = np.convolve(np.abs(VOICE), np.ones(int(0.04 * SR)) / int(0.04 * SR), mode="same")
_env = np.clip(_env / (np.percentile(_env, 95) + 1e-9), 0, 1)
def mouth_env(t):
    i = int((t - LINE_T0) * SR)
    return float(_env[i]) if 0 <= i < len(_env) else 0.0
LINE_END = LINE_T0 + len(VOICE) / SR

# ---------------------------------------------------------------- choreography
CHOPS = [t for t in np.arange(0.35, DUR - 0.3, 0.42) if not (LINE_T0 + 0.2 < t < LINE_END - 0.1)]
def chop(t):
    """0 = knife up, 1 = knife down on the board; fast strike, slower lift"""
    v = 0.0
    for c in CHOPS:
        u = t - c
        if -0.12 <= u < 0: v = max(v, smooth((u + 0.12) / 0.12))
        elif 0 <= u < 0.28: v = max(v, 1 - smooth(u / 0.28))
    return v
talking = lambda t: smooth((t - LINE_T0 + 0.3) / 0.4) * (1 - smooth((t - LINE_END) / 0.5))

# ---------------------------------------------------------------- rig
img = cv2.imread(os.path.join(HERE, "assets", "kitchen.png"))
P = Puppet(img); S = img.shape

ELBOW, WRIST = (478, 612), (752, 728)
BLADE = [(738, 690), (872, 688), (910, 714), (1004, 778), (1002, 797), (985, 800), (878, 788), (738, 788)]
fore = P.add(Part("forearm", poly_mask(S, [(440, 590), (520, 585), (800, 680)] + BLADE[1:] + [(450, 660)], 6)
                  * radial_taper(S, ELBOW, 25, 110), ELBOW, lambda t: (-1.3 * chop(t) + 0.5 * talking(t), 0, 0, 1, 1)))
hand = P.add(Part("knife hand", poly_mask(S, BLADE, 5) * radial_taper(S, WRIST, 10, 60), WRIST,
                  lambda t: (-1.8 * chop(t), 0, 0, 1, 1), parent=fore))
P.add(Part("left hand", poly_mask(S, [(952, 712), (1062, 712), (1070, 790), (1000, 800), (958, 780)], 6), (1010, 750),
           lambda t: (0, -1.2 * chop(t) + 1.0 * math.sin(t * 1.3), 0, 1, 1)))
HEAD_PIV = (728, 302)
head_mask = ellipse_mask(S, (736, 175), (120, 165), 30) * np.clip((345 - P.Y) / 60, 0, 1)
P.add(Part("head", head_mask, HEAD_PIV,
           lambda t: (1.4 * math.sin(t * 0.9) - 1.2 * chop(t) * (1 - talking(t)) + 2.5 * talking(t) * math.sin(t * 2.2),
                      0, 1.2 * chop(t) * (1 - talking(t)) - 3 * talking(t), 1, 1)))

# breathing: chest rises, shoulders follow a little
torso = poly_mask(S, [(520, 330), (850, 330), (880, 700), (520, 720)], 40)
P.field(Field("breath", torso, lambda t, X, Y: (0 * X, -np.clip((720 - Y) / 390, 0, 1) * 2.2 * math.sin(t * 2 * math.pi / 3.6))))
# hair: long locks swing with a delay down their length (secondary motion)
hairL = poly_mask(S, [(395, 230), (610, 230), (620, 570), (375, 570)], 25)
hairR = poly_mask(S, [(770, 260), (845, 260), (840, 560), (760, 560)], 18)
def hair_sway(t, X, Y):
    lag = np.clip((Y - 230) / 330, 0, 1)
    dx = lag ** 1.5 * (4.5 * np.sin(2 * math.pi * 0.45 * t - lag * 2.2) + 1.6 * chop(t))
    return dx, 0.6 * lag * np.sin(2 * math.pi * 0.45 * t - lag * 2.2)
P.field(Field("hair L", hairL, hair_sway)); P.field(Field("hair R", hairR, hair_sway))

face = Face(S, eyes=[(704, 186), (768, 182)], mouth=(737, 240), blink_times=[1.4, 5.9, 8.7], env=mouth_env,
            lid_h=9, mouth_w=14, open_px=6, mouth_col=(38, 30, 70))
P.faces.append(face)

P.effects += [steam((1255, 470), 150, 430, 30, strength=0.55), candle((195, 548), 60, seed=1), candle((915, 480), 55, seed=2),
              candle((1665, 520), 40, seed=3)]
P.camera = lambda t: (836 + 10 * math.sin(t * 0.3), 470 - 6 * smooth(t / DUR), 1.0 + 0.035 * smooth(t / DUR))

# ---------------------------------------------------------------- sound design
def mix(path):
    n = int(DUR * SR); tt = np.arange(n) / SR; rng = np.random.default_rng(1)
    def filt(x, lo=None, hi=None):
        X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); m = np.ones_like(f)
        if lo: m *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4)
        if hi: m *= 1 / (1 + (f / hi) ** 4)
        return np.fft.irfft(X * m, len(x)).astype(np.float32)
    out = np.zeros(n, np.float32)
    simmer = filt(rng.normal(0, 1, n).astype(np.float32), 200, 2500); simmer /= np.max(np.abs(simmer))
    bub = np.zeros(n, np.float32)
    for k in range(int(DUR * 9)):
        i = int(rng.uniform(0, n - 3000)); m = np.arange(1200) / SR
        bub[i:i + 1200] += np.sin(2 * np.pi * rng.uniform(300, 900) * m * (1 + 3 * m)) * np.exp(-m * 60) * 0.4
    out += simmer * 0.03 + bub * 0.05
    room = filt(rng.normal(0, 1, n).astype(np.float32), 60, 400); out += room / np.max(np.abs(room)) * 0.02
    for c in CHOPS:                                              # knife hits the board when chop() reaches 1
        i = int(c * SR); m = np.arange(int(0.09 * SR)) / SR
        hit = (filt(rng.normal(0, 1, len(m)).astype(np.float32), 1500, 7000) * np.exp(-m * 70) * 0.6
               + np.sin(2 * np.pi * 180 * m) * np.exp(-m * 50) * 0.5)
        if i + len(m) < n: out[i:i + len(m)] += hit * 0.5
    for k, f0 in enumerate((262, 330, 392, 494)):                # soft piano chord bed
        for b in range(int(DUR / 2.5) + 1):
            i = int((b * 2.5 + k * 0.04) * SR); m = np.arange(int(2.4 * SR)) / SR
            note = np.sin(2 * np.pi * f0 * m) * np.exp(-m * 1.3) * 0.025
            if i >= n: continue
            j = min(n, i + len(note)); out[i:j] += note[:j - i]
    i = int(LINE_T0 * SR); j = min(n, i + len(VOICE)); out[i:j] += VOICE[:j - i] * 0.85
    out = np.tanh(out * 1.2) / np.tanh(1.2) * 0.9
    sf.write(path, out, SR)


if __name__ == "__main__":
    if "--still" in sys.argv:
        k = sys.argv.index("--still"); cv2.imwrite(sys.argv[k + 2], P.frame(float(sys.argv[k + 1]))); sys.exit()
    out = sys.argv[1]; wav = out.replace(".mp4", ".wav")
    mix(wav)
    render(P, DUR, out, FPS, audio=wav)
    print("done", out)
