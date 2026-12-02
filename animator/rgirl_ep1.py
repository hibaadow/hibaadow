"""RESPECTFULLY, GIRL. Ep.1 "She's Not Your Friend, Babe" (audio + rig, from the podcast ep.1 setup)."""
"""PODCAST EP.1: two-hander on the founder's podcast-studio image, animated with Paint Puppet.
Brunette (left, af_bella, confident/sarcastic) and Blonde (right, af_nova brightened, soft/playful).
usage: SCR=<scratch with kokoro/> python podcast_ep1.py out/podcast_ep1.mp4  |  --still <t> <png>"""
import math, os, sys
import numpy as np, cv2, soundfile as sf
from engine import Puppet, Part, Field, Face, poly_mask, ellipse_mask, radial_taper, candle, render, smooth

HERE = os.path.dirname(os.path.abspath(__file__)); SCR = os.environ.get("SCR", "/tmp"); SR = 44100; FPS = 30
B, L = "B", "L"
SCRIPT = [  # (who, line, pause_after[, pitch x, speed x])   B = Bella (brunette, matcha)   L = Sophie (blonde, iced coffee)
    (B, "Can we talk about girls who are your biggest supporters until something actually goes well for you?", 0.2),
    (L, "Oh, the part-time best friends.", 0.35),
    (B, "Girl, I told my friend I got a promotion, and do you know what she said?", 0.3),
    (L, "Congratulations?", 0.45),
    (B, "Must be nice.", 1.1, 1.1, 0.85),
    (L, "Oh... she's furious.", 0.3),
    (B, "Then she goes, well, money isn't everything.", 0.3, 1.05, 0.95),
    (L, "Nobody said it was, babe. We're celebrating a promotion, not abandoning our moral values.", 0.1),
    ("laughB", 1.6, 0.25),
    (B, "But when I was unemployed? Calling me every single day. Checking on me. Giving me advice.", 0.3),
    (L, "Some people love being your support system, because it makes them feel superior.", 0.3),
    (B, "And the minute you start doing better?", 0.2),
    (L, "Suddenly you're acting different.", 0.25),
    (B, "You've changed.", 0.4, 1.14, 0.85),
    (L, "I would hope so. Imagine spending five years working on yourself, and remaining exactly the same.", 0.1),
    ("laughBoth", 1.8, 0.3),
    (B, "And why do they always disguise their little insults as jokes?", 0.25),
    (L, "Because if you confront them, suddenly you're sensitive.", 0.3),
    (B, "Exactly! She said my new apartment was cute, but she could never live somewhere that small.", 0.45),
    (L, "Doesn't she live with her ex?", 0.5),
    (B, "Sophie!", 0.35, 1.08, 1.0),
    (L, "I'm just trying to understand the property portfolio.", 0.1),
    ("laughBoth", 2.2, 0.4),
    (B, "But genuinely, how do you deal with someone like that?", 0.35),
    (L, "Stop giving everyone front-row seats to your life. You don't need to announce every achievement, explain every decision, or confront every little comment. Sometimes, you just need to create distance.", 0.3),
    (B, "No dramatic friendship breakup?", 0.3),
    (L, "Babe, you're setting a boundary, not releasing a Netflix documentary.", 1.2),
    (B, "Pretty, polite, and not to be played with.", 0.3, 1.0, 0.92),
    (L, "Exactly.", 0.0),
]
VOICE = {B: ("af_bella", 1.04, 1.0), L: ("af_nova", 1.0, 1.05)}

# ---------------------------------------------------------------- audio
from kokoro_onnx import Kokoro
kk = Kokoro(f"{SCR}/kokoro/kokoro-v1.0.onnx", f"{SCR}/kokoro/voices-v1.0.bin")
rng = np.random.default_rng(7)

def resamp(a, sr_in, pitch=1.0):
    n = int(len(a) * SR / sr_in / pitch)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)

def trim(a, thr=0.01):
    i = np.where(np.abs(a) > thr)[0]
    return a if len(i) == 0 else a[max(0, i[0] - 300): i[-1] + 1500]

def speak(who, text, pm=1.0, sm=1.0):
    v, sp, pf = VOICE[who]; pf *= pm
    a, sr = kk.create(text, voice=v, speed=sp * sm, lang="en-us", sentence_pause=0.2, clause_pause=0.08)
    a = trim(np.asarray(a, np.float32)); a = resamp(a, sr, pf)
    return a / (np.max(np.abs(a)) + 1e-9) * 0.85

def laugh(who, dur):
    """a giggle built from short voiced 'ha' syllables (pitch falling, getting breathier) + breath"""
    v, _, pf = VOICE[who]
    base, sr = kk.create("Ha!", voice=v, speed=1.35, lang="en-us"); base = trim(np.asarray(base, np.float32))
    out = np.zeros(int(dur * SR), np.float32); t = 0.05; k = 0
    while t < dur - 0.35:
        p = pf * (1.22 - 0.05 * k) * rng.uniform(0.97, 1.03)
        s = resamp(base, sr, p); s = s[: int(0.16 * SR)] * np.hanning(min(len(s), int(0.16 * SR)))[: len(s)]
        g = (0.75 - 0.07 * k) * rng.uniform(0.85, 1.0)
        i = int(t * SR); j = min(len(out), i + len(s)); out[i:j] += s[: j - i] / (np.max(np.abs(s)) + 1e-9) * g
        t += rng.uniform(0.13, 0.19); k += 1
    n = int(0.45 * SR); br = rng.normal(0, 1, n).astype(np.float32)
    br = np.convolve(br, np.ones(30) / 30, "same") * np.sin(np.linspace(0, np.pi, n)) * 0.25
    i = int((dur - 0.5) * SR); out[i:i + n] += br[: len(out) - i]
    return out

TIMELINE = []            # (who/kind, t0, t1, audio)
t = 0.5
for item in SCRIPT:
    if item[0] in (B, L):
        a = speak(item[0], item[1], *item[3:]); TIMELINE.append((item[0], t, t + len(a) / SR, a)); t += len(a) / SR + item[2]
    else:
        kind, d, gap = item
        TIMELINE.append((kind, t, t + d, None)); t += d + gap
END_CARD = t + 1.4                                              # pink end screen
DUR = END_CARD + 4.5
CHEERS_T = TIMELINE[-1][1]

def env_for(who):
    e = np.zeros(int(DUR * SR) + SR, np.float32)
    for k, t0, t1, a in TIMELINE:
        if k == who:
            m = np.convolve(np.abs(a), np.ones(1500) / 1500, "same"); m = np.clip(m / (np.percentile(m, 95) + 1e-9), 0, 1)
            i = int(t0 * SR); e[i:i + len(m)] = m
    return e
ENV = {B: env_for(B), L: env_for(L)}
def laughing(who, t):
    v = 0.0
    for k, t0, t1, _ in TIMELINE:
        if k == "laughBoth" or (k == "laughL" and who == L) or (k == "laughB" and who == B):
            v = max(v, smooth((t - t0 + 0.1) / 0.25) * (1 - smooth((t - t1 + 0.1) / 0.35)))
    return v
def speaking(who, t):
    for k, t0, t1, _ in TIMELINE:
        if k == who and t0 - 0.1 <= t <= t1 + 0.1: return smooth(min(t - t0 + 0.1, t1 + 0.1 - t) / 0.25)
    return 0.0
def mouth(who):
    def f(t):
        i = int(t * SR)
        talk = float(ENV[who][i]) if 0 <= i < len(ENV[who]) else 0.0
        lg = laughing(who, t)
        return max(talk, lg * (0.8 + 0.2 * abs(math.sin(t * 19))))
    return f
def line_window(who, n):
    c = [x for x in TIMELINE if x[0] == who]; return (c[n][1], c[n][2]) if n < len(c) else (99, 99)

def mix(path):
    n = int(DUR * SR); out = np.zeros(n, np.float32)
    for k, t0, t1, a in TIMELINE:
        i = int(t0 * SR)
        if a is not None:
            pan = 0.0
            out[i:i + len(a)] += a[: n - i]
        elif k in ("laughL", "laughB"):
            x = laugh(L if k == "laughL" else B, t1 - t0); out[i:i + len(x)] += x[: n - i] * 0.8
        elif k == "laughBoth":
            x = laugh(L, t1 - t0); y = laugh(B, t1 - t0 - 0.15)
            out[i:i + len(x)] += x[: n - i] * 0.7; j = i + int(0.15 * SR); out[j:j + len(y)] += y[: n - j] * 0.7
    # glass clink on "cheers"
    i = int((CHEERS_T + 0.9) * SR); m = np.arange(int(0.6 * SR)) / SR
    cl = sum(np.sin(2 * np.pi * f * m) * np.exp(-m * d) for f, d in ((2850, 9), (4120, 12), (5600, 16))) * 0.08
    out[i:i + len(cl)] += cl[: n - i]
    # podcast polish: gentle compression, small studio room, room tone
    out = np.tanh(out * 1.6) / np.tanh(1.6)
    rev = np.zeros_like(out)
    for d, g in ((0.023, 0.12), (0.041, 0.08), (0.067, 0.05)):
        k = int(d * SR); rev[k:] += out[:-k] * g
    tone = np.convolve(rng.normal(0, 1, n).astype(np.float32), np.ones(200) / 200, "same") * 0.06
    out = (out + rev) * 0.85 + tone
    out = out / np.max(np.abs(out)) * 0.9
    sf.write(path, np.stack([out, out], 1), SR)

# ---------------------------------------------------------------- rig
img = cv2.imread(os.path.join(HERE, "assets", "podcast.png")); S = img.shape
P = Puppet(img); Y = P.Y

def head_motion(who, pivot_side):
    def f(t):
        s, lg = speaking(who, t), laughing(who, t)
        other = L if who == B else B
        listen = speaking(other, t)
        ang = (1.6 * math.sin(t * 2.3 + (0 if who == B else 1.7)) * s            # talking bob
               + 1.2 * math.sin(t * 0.7 + (0 if who == B else 2)) * (1 - s)        # idle sway
               + 1.8 * listen * (0.5 + 0.5 * math.sin(t * 1.6)) * pivot_side       # listening tilt/nods
               - 4.5 * lg * pivot_side)                                           # laugh: head back/away
        dy = (-2.5 * math.sin(t * 4.4) * s + 3.0 * lg * math.sin(t * 22)           # emphasis nods, laugh shake
              + 2.0 * listen * max(0, math.sin(t * 2.1)))                          # nodding while listening
        lean = smooth((t - CHEERS_T) / 0.8) * 1                                     # lean in at the end
        return (ang - 2.0 * lean * pivot_side, 3.0 * lean * pivot_side, dy, 1, 1)
    return f

# Brunette (left)
B_NECK = (522, 372)
b_head = ellipse_mask(S, (515, 250), (125, 175), 30) * np.clip((395 - Y) / 50, 0, 1)
P.add(Part("brunette head", b_head, B_NECK, head_motion(B, 1)))
B_WRIST_UP = (712, 425)
P.add(Part("brunette raised hand", poly_mask(S, [(690, 340), (790, 325), (825, 380), (800, 440), (700, 450)], 8) * radial_taper(S, B_WRIST_UP, 8, 40),
           B_WRIST_UP, lambda t: (9 * speaking(B, t) * math.sin(t * 3.1) - 4 * laughing(B, t), 0, 3 * speaking(B, t) * math.sin(t * 2.3), 1, 1)))
B_WRIST_LO = (688, 540)
P.add(Part("brunette lower hand", poly_mask(S, [(565, 492), (700, 498), (708, 562), (560, 560)], 8) * radial_taper(S, B_WRIST_LO, 8, 50),
           B_WRIST_LO, lambda t: (6 * speaking(B, t) * math.sin(t * 2.7 + 1), 0, 0, 1, 1)))
# Blonde (right): her hand + forearm rest under her chin, so they move with the head
L_NECK = (1272, 398)
l_head = ellipse_mask(S, (1262, 262), (130, 175), 30) * np.clip((430 - Y) / 50, 0, 1)
l_head = np.maximum(l_head, poly_mask(S, [(1165, 290), (1270, 290), (1275, 380), (1170, 385)], 10) * 0.9)
P.add(Part("blonde head", l_head, L_NECK, head_motion(L, -1)))
P.add(Part("blonde fingers", ellipse_mask(S, (1190, 330), (24, 34), 6), (1195, 360),
           lambda t: (5 * max(0, math.sin(t * 5)) * speaking(B, t) * 0.6, 0, 0, 1, 1)))

# eyes: blinks + eye rolls (irises drift up and to the side)
def eye_field(centre, r, who, rolls):
    m = ellipse_mask(S, centre, (r, r * 0.8), 3)
    def fn(t, X, Yy):
        roll = max([math.sin(math.pi * smooth((t - a) / 0.9)) if a <= t <= a + 0.9 else 0 for a in rolls] + [0])
        look = 2.0 * (1 if who == B else -1) * (1 - roll)
        return 0 * X + look - 3.5 * roll, 0 * X - 8.0 * roll
    return Field("eyes " + who, m, fn)
L_ROLL = [line_window(L, 0)[0] + 0.05]
B_ROLL = [line_window(B, 1)[1] - 1.1]
for c in ((495, 232), (551, 222)): P.field(eye_field(c, 16, B, B_ROLL))
for c in ((1215, 228), (1281, 245)): P.field(eye_field(c, 17, L, L_ROLL))

blinksB = [1.9, 5.3, 9.6, 13.1, 17.8, 22.4, 26.0, 30.7, 35.2, 39.0, 43.5]
blinksL = [3.1, 7.4, 11.2, 15.9, 20.3, 24.6, 28.8, 33.3, 37.4, 41.8, 45.9]
P.faces.append(Face(S, eyes=[(495, 228), (551, 218)], mouth=(540, 293), blink_times=blinksB, env=mouth(B), lid_h=10, mouth_w=20, open_px=9, mouth_col=(40, 30, 80)))
P.faces.append(Face(S, eyes=[(1215, 224), (1281, 241)], mouth=(1222, 309), blink_times=blinksL, env=mouth(L), lid_h=10, mouth_w=20, open_px=9, mouth_col=(40, 30, 80)))

# breathing + laugh shoulder shake
def body_field(who, cx):
    m = poly_mask(S, [(cx - 230, 380), (cx + 230, 380), (cx + 260, 760), (cx - 260, 760)], 40)
    return Field("body " + who, m, lambda t, X, Yy: (0 * X, -np.clip((760 - Yy) / 380, 0, 1) * (2.0 * math.sin(t * 2 * math.pi / 3.8 + cx) + 3.0 * laughing(who, t) * math.sin(t * 24))))
P.field(body_field(B, 470)); P.field(body_field(L, 1300))

P.effects += [candle((935, 870), 45, seed=1), candle((262, 95), 30, seed=2), candle((1440, 140), 30, seed=3), candle((1515, 335), 30, seed=4)]
def neon(t, im):
    fl = 0.92 + 0.08 * math.sin(t * 9) * math.sin(t * 2.3)
    g = np.zeros(im.shape[:2], np.float32); cv2.ellipse(g, (858, 185), (90, 120), 0, 0, 360, 1.0, -1)
    g = cv2.GaussianBlur(g, (0, 0), 30)[..., None] * 0.12 * fl
    return np.clip(im + g * np.array([200, 120, 255], np.float32), 0, 255).astype(np.uint8)
P.effects.append(neon)
P.camera = lambda t: (835 + 4 * math.sin(t * 0.21), 470 + 3 * math.sin(t * 0.17), 1.0 + 0.012 * math.sin(t * 0.13))

if __name__ == "__main__":
    if "--still" in sys.argv:
        k = sys.argv.index("--still"); cv2.imwrite(sys.argv[k + 2], P.frame(float(sys.argv[k + 1]))); sys.exit()
    out = sys.argv[1]; wav = out.replace(".mp4", ".wav")
    mix(wav); print("duration", round(DUR, 1))
    render(P, DUR, out, FPS, audio=wav)
    print("done", out)
