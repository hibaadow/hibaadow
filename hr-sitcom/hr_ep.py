"""HR sitcom, illustrated version: the founder's ChatGPT art (office plate + cut-out character poses), animated with
pose-to-pose cuts, phoneme lip-sync and blinks on each drawing (face mesh warp), body bobs on stressed syllables,
Kevin's entrance, camera pushes and a close-up for Jade's look to camera. Voices: Kokoro stand-ins (ElevenLabs later).
usage: SCR=<scratch with kokoro/> python hr_ep.py out.mp4 | --sheet png"""
import math, os, random, subprocess, sys
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "animator"))
from layered import FaceRig, viseme_track, viseme_at, smooth
from kokoro_onnx import Kokoro
from mouth import open_mouth

SCR = os.environ["SCR"]; SR = 24000; FPS = 30; W, H = 1080, 1920; A = os.path.join(HERE, "assets")
K = W / 941                                                        # art space (941 wide) -> video
F_CAP = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 44)
F_SUB = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", 64)
HOOK = "POV: you work in HR and Kevin wants to report his coworker for breathing aggressively"

# ---------------------------------------------------------------- audio (stand-in voices)
INTRO = 6.6                                                       # sitcom opening before the office scene
LINES = [("K", "Jade! I need to file a formal complaint!", 1.28, "yell", INTRO + 0.85, 1.12),
         ("J", "Of course you do. Sit.", 0.84, "sigh", 0.95, 0.97),
         ("K", "It's Brenda! She breathes... aggressively!", 1.22, "whine", 0.3, 1.13),
         ("J", "Aggressively.", 0.68, "", 1.6, 0.95),
         ("K", "Like... with intent.", 0.86, "", 0.45, 1.04),
         ("J", "I have a master's degree.", 0.9, "whisper", 1.15, 1.0)]
VOICE = {"J": ("af_bella", 1.0), "K": ("am_puck", 1.07)}

def build_audio():
    kk = Kokoro(f"{SCR}/kokoro/kokoro-v1.0.onnx", f"{SCR}/kokoro/voices-v1.0.bin")
    segs, t = [], 0.0
    for who, text, sp, mode, gap, f in LINES:
        t += gap
        a, _ = kk.create(text, voice=VOICE[who][0], speed=sp, lang="en-us")
        a = np.asarray(a, np.float32); idx = np.where(np.abs(a) > 0.008)[0]; a = a[max(0, idx[0] - 240): idx[-1] + 1200]
        if f != 1: a = np.interp(np.linspace(0, len(a) - 1, int(len(a) / f)), np.arange(len(a)), a).astype(np.float32)
        a = a / np.abs(a).max() * 0.8
        if mode in ("yell", "whine"):                                  # push: louder, brighter, a bit of crack
            a = np.tanh(a * 2.4) / np.tanh(2.4)
            if mode == "whine":
                tt = np.arange(len(a)) / SR; idx = np.clip(np.arange(len(a)) + 0.0012 * SR * np.sin(2 * np.pi * 6 * tt), 0, len(a) - 1)
                a = np.interp(idx, np.arange(len(a)), a).astype(np.float32)
            a = (a / np.abs(a).max() * 0.9).astype(np.float32)
        if mode == "whisper":
            env = np.convolve(np.abs(a), np.ones(240) / 240, "same")
            n = np.random.default_rng(1).standard_normal(len(a)).astype(np.float32); n = n - np.convolve(n, np.ones(6) / 6, "same")
            a = 0.8 * (a - np.convolve(a, np.ones(9) / 9, "same")) + 0.35 * a + n * env * 2.2; a = a / np.abs(a).max() * 0.6
        ph = kk.tokenizer.phonemize(text, "en-us")
        segs.append(dict(who=who, text=text, t0=t, t1=t + len(a) / SR, a=a, track=viseme_track(ph, a, SR, t)))
        t += len(a) / SR
    segs[1]["sigh_at"] = segs[1]["t0"] - 0.75
    dur = t + 1.6; mix = np.zeros(int(dur * SR) + SR, np.float32); rng = np.random.default_rng(3)
    for s in segs: i = int(s["t0"] * SR); mix[i:i + len(s["a"])] += s["a"]
    def put(at, x, g=1.0): i = int(at * SR); mix[i:i + len(x)] += x[: len(mix) - i] * g
    n = int(0.35 * SR); tt = np.arange(n) / SR                                       # door slam off-screen
    n = int(0.7 * SR); br = rng.standard_normal(n); br = np.convolve(br, np.ones(14) / 14, "same") - np.convolve(br, np.ones(90) / 90, "same")
    put(segs[1]["sigh_at"], (br * np.sin(np.pi * np.arange(n) / n) ** 1.5 * np.linspace(1, 0.4, n)).astype(np.float32), 1.6)   # Jade's sigh
    mix[: int((INTRO + 0.6) * SR)] += theme(INTRO + 0.6, rng)
    for k in np.arange(INTRO - 2.0, INTRO - 0.1, 0.42): put(k, (rng.standard_normal(int(0.05 * SR)) * np.exp(-np.arange(int(0.05 * SR)) / 300) * np.hanning(int(0.05 * SR))).astype(np.float32), 0.25)   # footsteps
    n = int(0.35 * SR); tt = np.arange(n) / SR
    put(INTRO + 0.32, ((np.sin(2 * np.pi * 62 * tt) * 0.9 + np.convolve(rng.standard_normal(n), np.ones(30) / 30, "same") * 1.4) * np.exp(-tt / 0.07)).astype(np.float32), 0.9)
    tick = (rng.standard_normal(int(0.012 * SR)) * np.exp(-np.arange(int(0.012 * SR)) / 60)).astype(np.float32)
    for k in np.arange(segs[3]["t0"] - 1.35, segs[3]["t0"] - 0.1, 0.5): put(k, tick, 0.35)   # clock in the awkward silence
    n = int(0.35 * SR); w = rng.standard_normal(n); w = w - np.convolve(w, np.ones(12) / 12, "same")
    for at in (segs[5]["t0"] - 0.5,): put(at, (w * np.sin(np.pi * np.arange(n) / n) ** 2).astype(np.float32), 0.22)
    return segs, mix[: int(dur * SR)], dur

def theme(dur, rng):
    n = int(dur * SR); out = np.zeros(n + SR, np.float32); beat = 0.5                   # 120 bpm
    def note(f, at, d, kind, g):
        m = int(d * SR); tt = np.arange(m) / SR; i = int(at * SR)
        if i >= n: return
        if kind == "bass": w = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(4 * np.pi * f * tt) * np.exp(-tt / 0.05)) * np.exp(-tt / 0.18)
        elif kind == "keys": w = sum(np.sin(2 * np.pi * f * h * tt) / h ** 1.5 for h in (1, 2, 3, 4)) * np.exp(-tt / 0.22)
        elif kind == "brass": w = sum(np.sin(2 * np.pi * f * h * tt + 0.3 * h) / h for h in range(1, 7)) * np.minimum(1, tt / 0.03) * np.exp(-tt / 0.6)
        out[i:i + m] += (w * g).astype(np.float32)[: len(out) - i]
    bassline = [(65.4, 0), (65.4, 0.75), (98, 1.5), (110, 2), (98, 2.75), (82.4, 3.5)]
    chords = [(261.6, 329.6, 392), (220, 261.6, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7)]
    for bar in range(int(dur / 2) + 1):
        b0 = bar * 2.0
        for f, off in bassline: note(f * (1.0 if bar % 2 == 0 else 0.89), b0 + off * beat, 0.4, "bass", 0.55)
        for k in range(4):
            kk = int(0.15 * SR); tt = np.arange(kk) / SR; i = int((b0 + k * beat) * SR)
            if i + kk < n:
                if k % 2 == 0: out[i:i + kk] += (np.sin(2 * np.pi * 55 * tt * np.exp(-tt / 0.05)) * np.exp(-tt / 0.08) * 0.7).astype(np.float32)
                else: out[i:i + kk] += (rng.standard_normal(kk) * np.exp(-tt / 0.05) * 0.35).astype(np.float32)
            for hh in (0, 0.5):
                j = int((b0 + (k + hh) * beat) * SR); m = int(0.03 * SR)
                if j + m < n: x = rng.standard_normal(m); out[j:j + m] += ((x - np.convolve(x, np.ones(3) / 3, "same")) * np.exp(-np.arange(m) / 120) * 0.12).astype(np.float32)
        ch = chords[bar % 4]
        for off in (0.5, 1.5, 2.5, 3.25):
            for f in ch: note(f, b0 + off * beat, 0.3, "keys", 0.09)
    for f in (261.6, 329.6, 392, 523.2): note(f, dur - 0.95, 0.9, "brass", 0.11)                 # the button
    out = out[:n]; fade = np.ones(n); fade[-int(0.25 * SR):] = np.linspace(1, 0, int(0.25 * SR))
    return (out / (np.abs(out).max() + 1e-9) * 0.5 * fade).astype(np.float32)

def accents(a, t0):
    env = np.convolve(np.abs(a), np.ones(720) / 720, "same"); e = env[::240]; thr = np.percentile(e, 70)
    return [t0 + i * 240 / SR for i in range(2, len(e) - 2) if e[i] > thr and e[i] == e[i - 2:i + 3].max()]

def impulse(t, cues, decay=0.25):
    return sum(math.exp(-(t - c) / decay) * math.sin(min(t - c, 0.5) / 0.5 * math.pi * 1.25) for c in cues if 0 <= t - c < 1)

# ---------------------------------------------------------------- art
class Rig(FaceRig):
    """mouth control is absolute: opens a mouth painted closed without tearing the lips"""
    def __init__(self, lm, box):
        super().__init__(lm, box); self.rest = float(self.lm0[14][1] - self.lm0[13][1]) / self.width
    def pose(self, c):
        c = dict(c)
        if c.get("drive"):
            v = float(np.clip(c.get("open", 0), 0, 1)); gap = self.rest * (0.55 + 0.6 * v) if self.rest > 0.04 else self.rest + 0.09 * v
            c["open"] = float(np.clip((gap - self.rest) / 0.10, -0.45 * self.rest / 0.10, 0.9))
        return super().pose(c)

def load_pose(name):
    d = np.load(os.path.join(A, name + ".npz")); rgba = d["rgba"]; lm = d["lm"]; h, w = rgba.shape[:2]
    x0, y0 = lm.min(0); x1, y1 = lm.max(0); fw, fh = x1 - x0, y1 - y0
    box = (int(max(0, x0 - 0.3 * fw)), int(max(0, y0 - 0.25 * fh)), int(min(w, x1 + 0.3 * fw)), int(min(h, y1 + 0.2 * fh)))
    ys, xs = np.where(rgba[..., 3] > 128)
    return dict(rgba=rgba, lm=lm, rig=Rig(lm, box), eyes=np.linalg.norm(lm[263] - lm[33]), eyec=(lm[33] + lm[263]) / 2,
                feet=np.array([xs[ys > ys.max() - 40].mean(), ys.max()], np.float32), top=ys.min())

POSE = {n: load_pose(n) for n in ("02_jade_sideeye", "03_jade_typing", "04_jade_camera", "05_jade_eyeroll", "06_kevin_outraged")}
PLATE = cv2.resize(cv2.imread(os.path.join(A, "01_office.png")), (W, H), interpolation=cv2.INTER_CUBIC)

def desk_layer():
    """the desk and everything on it, in front of the characters (traced on the office plate)"""
    m = np.zeros((1671, 941), np.uint8)
    polys = [[(0, 1046), (440, 1030), (941, 1020), (941, 1228), (0, 1302)],                       # desk top and front edge
             [(305, 1066), (468, 1046), (486, 850), (772, 848), (738, 1088), (318, 1092)],          # laptop
             [(468, 998), (614, 998), (614, 1125), (468, 1125)], [(852, 940), (941, 940), (941, 1105), (852, 1105)],
             [(0, 1040), (95, 1040), (95, 1200), (0, 1200)], [(0, 1300), (62, 1300), (62, 1671), (0, 1671)]]   # pot, desk leg
    for p in polys: cv2.fillPoly(m, [np.array(p, np.int32)], 255)
    hsv = cv2.cvtColor(cv2.imread(os.path.join(A, "01_office.png")), cv2.COLOR_BGR2HSV)
    leaf = ((hsv[..., 0] > 25) & (hsv[..., 0] < 55) & (hsv[..., 1] > 90)).astype(np.uint8) * 255
    leaf[:880] = 0; leaf[:, 270:] = 0; leaf = cv2.morphologyEx(leaf, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    m = np.maximum(m, leaf)
    m = cv2.GaussianBlur(cv2.resize(m, (W, H)).astype(np.float32) / 255, (0, 0), 1.2)
    return m[..., None]
DESK = desk_layer()

# where each character sits in the approved concept (art space, 941 wide)
JADE_EYEC, JADE_EYES = np.array([248.7, 581.3]), 98.6
KEVIN_FEET, KEVIN_H = np.array([752.0, 1600.0]), 1350.0

def place(p, who):
    """similarity transform (art pixels of the pose -> video pixels) that puts the pose where the concept has it"""
    if who == "J":
        s = JADE_EYES / p["eyes"] * K; tx, ty = JADE_EYEC * K - p["eyec"] * s
    else:
        s = KEVIN_H / (p["feet"][1] - p["top"]) * K; tx, ty = KEVIN_FEET * K - p["feet"] * s
    return s, tx, ty

def draw(canvas, p, who, c, s, tx, ty, ang=0.0, pivot=None):
    img = p["rgba"].copy(); x0, y0, x1, y1 = p["rig"].box
    if c.get("blink", 0) > 0.02:                                   # lids via the face rig, mouth via the cartoon opener
        img[y0:y1, x0:x1, :3] = p["rig"].warp(np.ascontiguousarray(p["rgba"][..., :3]), {"blink": c["blink"]})
    if c.get("drive"):
        amt = float(np.clip(0.85 * c.get("open", 0) + 0.15 * c.get("wide", 0), 0, 1))
        img[..., :3] = open_mouth(np.ascontiguousarray(img[..., :3]), p["lm"], amt, c.get("round", 0))
    M = np.array([[s, 0, tx], [0, s, ty]], np.float32)
    if ang:
        R = cv2.getRotationMatrix2D((float(pivot[0]), float(pivot[1])), ang, 1.0); M = (np.vstack([R, [0, 0, 1]]) @ np.vstack([M, [0, 0, 1]]))[:2]
    lay = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    a = lay[..., 3:4].astype(np.float32) / 255
    return canvas * (1 - a) + lay[..., :3] * a

# ---------------------------------------------------------------- performance
def seg_at(t):
    for i, s in enumerate(SEGS):
        if s["t0"] - 0.06 <= t <= s["t1"] + 0.06: return i, s
    return None, None

def face(who, t):
    i, s = seg_at(t)
    c = {"blink": max([math.sin(math.pi * smooth((t - b) / 0.16)) if b <= t <= b + 0.16 else 0 for b in BLINK[who]] + [0])}
    if s is not None and s["who"] == who: c.update(viseme_at(s["track"], t, s["t1"])); c["drive"] = True
    acc = impulse(t, ACC[i]) if s is not None and s["who"] == who else 0.0
    return c, acc

INTRO_SHOTS = [("10_street.png", 0.0, 2.2, (330, 470, 1.0), (1180, 470, 1.08)),          # (file, start, end, from (cx, cy, z), to)
               ("11_building.png", 2.2, 4.5, (900, 470, 1.0), (920, 520, 1.15)),
               ("12_corridor.png", 4.5, INTRO, (830, 300, 1.0), (830, 300, 1.14))]
SHOT_IMG = {f: cv2.imread(os.path.join(A, f)) for f, *_ in INTRO_SHOTS}
F_TITLE = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 230)
F_TAG = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 46)

def intro(t):
    for f, a, b, p0, p1 in INTRO_SHOTS:
        if a <= t < b or f == INTRO_SHOTS[-1][0]:
            u = smooth((t - a) / (b - a)) * 0.6 + 0.4 * (t - a) / (b - a)
            cx, cy, z = [p0[k] + (p1[k] - p0[k]) * u for k in range(3)]; img = SHOT_IMG[f]; ih, iw = img.shape[:2]
            if f == "12_corridor.png": cy += 4 * math.sin((t - a) * 2 * math.pi * 2.4)     # walking towards us
            ch = ih / z; cw = ch * W / H; x0 = min(max(0, cx - cw / 2), iw - cw); y0 = min(max(0, cy - ch / 2), ih - ch)
            M = np.array([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]], np.float32)
            out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC)
            if f == "11_building.png":                                                    # title card
                pi = Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pi)
                k = smooth((t - a - 0.15) / 0.35)
                if k > 0:
                    d.text((540, 880), "HR", font=F_TITLE, fill=(255, 246, 232), anchor="mm", stroke_width=10, stroke_fill=(40, 24, 20))
                    d.text((540, 1050), "we're here to listen*", font=F_TAG, fill=(255, 246, 232), anchor="mm", stroke_width=6, stroke_fill=(40, 24, 20))
                    if t - a > 1.1: d.text((540, 1115), "*legally required", font=F_CAP, fill=(255, 210, 200), anchor="mm", stroke_width=5, stroke_fill=(40, 24, 20))
                out = cv2.cvtColor(np.array(pi), cv2.COLOR_RGB2BGR)
            return out.astype(np.float32)

def frame(t):
    T = [s["t0"] for s in SEGS]; E = [s["t1"] for s in SEGS]
    if t < INTRO:
        img = intro(t); z = 1.0
    elif t < T[5] - 0.45:
        img = PLATE.astype(np.float32)
        # Kevin: bursts in from the right, bobs on his stressed syllables, sways
        p = POSE["06_kevin_outraged"]; s, tx, ty = place(p, "K"); c, acc = face("K", t)
        te = t - INTRO; enter = 1 - smooth((te - 0.32) / 0.45); tx += 700 * enter - 30 * math.sin(min(1, max(0, (te - 0.77) / 0.25)) * math.pi) * (te > 0.77)
        ang = 2.2 * acc + 0.5 * math.sin(t * 1.3); piv = KEVIN_FEET * K
        if t - INTRO > 0.2: img = draw(img, p, "K", c, s, tx, ty, ang, piv)
        # Jade: typing without looking up -> deadpan side-eye in the silence -> eye roll
        name = "03_jade_typing" if t < E[2] + 0.25 else ("05_jade_eyeroll" if t >= E[4] + 0.05 else "02_jade_sideeye")
        p = POSE[name]; s, tx, ty = place(p, "J"); c, acc = face("J", t)
        if name == "05_jade_eyeroll": c["blink"] = 0
        if name == "03_jade_typing": ty += 1.5 * math.sin(t * 14)                               # little typing jiggle
        ang = 1.5 * acc + 0.35 * math.sin(t * 0.9 + 2); piv = np.array([248.7 * K, 1100 * K])
        img = draw(img, p, "J", c, s, tx, ty, ang, piv)
        img = img * (1 - DESK) + PLATE * DESK
        # camera: wide -> slow push on Jade in the silence and "Aggressively." -> back wide for Kevin -> eye-roll punch-in
        if E[2] + 0.25 <= t < T[4] - 0.15: z, cx, cy = 1.0 + 0.55 * smooth((t - E[2] - 0.25) / 2.6), 330, 760
        elif t >= E[4] + 0.05: z, cx, cy = 1.7, 300, 700
        else: z, cx, cy = 1.0, 540, 960
    else:
        # close-up: Jade whispers to the audience over a soft-focus office
        bg = cv2.GaussianBlur(PLATE, (0, 0), 14).astype(np.float32)
        p = POSE["04_jade_camera"]; c, acc = face("J", t)
        s = 1200 / p["rgba"].shape[1]; tx = (W - p["rgba"].shape[1] * s) / 2; ty = H - p["rgba"].shape[0] * s + 40
        ang = 1.2 * acc + 0.4 * math.sin(t * 0.8); img = draw(bg, p, "J", c, s, tx, ty + 6 * math.sin(t * 0.7), ang, (W / 2, H))
        z, cx, cy = 1.0 + 0.04 * smooth((t - T[5] + 0.45) / 3), 540, 960
    if z != 1.0:
        cw, ch = W / z, H / z; x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
        M = np.array([[z, 0, -x0 * z], [0, z, -y0 * z]], np.float32)
        img = cv2.warpAffine(np.clip(img, 0, 255).astype(np.uint8), M, (W, H), flags=cv2.INTER_CUBIC)
    out = Image.fromarray(cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(out)
    lines, cur = [], ""
    for word in HOOK.split():
        if d.textlength(cur + " " + word, font=F_CAP) > 880: lines.append(cur); cur = word
        else: cur = (cur + " " + word).strip()
    lines.append(cur)
    for k, ln in enumerate(lines if (t < 2.2 or t >= INTRO) else []):   # hook hidden during the title and corridor shots
        y = 130 + k * 60; tw = d.textlength(ln, font=F_CAP)
        d.rounded_rectangle([540 - tw / 2 - 16, y - 6, 540 + tw / 2 + 16, y + 54], 10, fill=(255, 255, 255))
        d.text((540, y + 24), ln, font=F_CAP, fill=(0, 0, 0), anchor="mm")
    i, s = seg_at(t)
    if s:
        words = s["text"].split(); n = math.ceil(len(words) / 3); k = min(n - 1, int((t - s["t0"]) / max(0.01, s["t1"] - s["t0"]) * n))
        d.text((540, 1560), "  ".join(words[k * 3:(k + 1) * 3]).upper(), font=F_SUB, fill=(255, 222, 120) if s["who"] == "J" else (255, 255, 255),
               anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    return out

SEGS, MIX, DUR = build_audio()
ACC = [accents(s["a"], s["t0"]) for s in SEGS]
rnd = random.Random(7); BLINK = {w: sorted(rnd.uniform(INTRO + 0.6, DUR) for _ in range(int(DUR / 3.0))) for w in "JK"}

if __name__ == "__main__":
    if "--sheet" in sys.argv:
        ts = [1.0, 3.4, 5.5, INTRO + 1.6, INTRO + 3.6, INTRO + 8.6, INTRO + 10.6, INTRO + 12.4]
        sheet = Image.new("RGB", (270 * len(ts), 480))
        for k, t in enumerate(ts): sheet.paste(frame(t).resize((270, 480)), (k * 270, 0))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1]); sys.exit()
    if "--still" in sys.argv:
        k = sys.argv.index("--still"); frame(float(sys.argv[k + 1])).save(sys.argv[k + 2]); sys.exit()
    out = sys.argv[1]; wav = out.replace(".mp4", ".wav"); sf.write(wav, MIX, SR)
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", out], stdin=subprocess.PIPE)
    for fi in range(int(DUR * FPS)): pr.stdin.write(frame(fi / FPS).tobytes())
    pr.stdin.close(); pr.wait(); print("done", out, round(DUR, 2))
