"""HR sitcom: 2D cartoon test (vertical 1080x1920). Characters drawn in code with real lip-sync (phoneme visemes),
blinks, eye rolls, brows, gestures (2-bone arms), head bobs on stressed syllables, a camera cut to Jade looking at
the audience, comedic SFX and captions. Voices: Kokoro stand-ins until ElevenLabs is connected.
usage: SCR=<scratch with kokoro/> python hr_test.py out.mp4 [--still t png]"""
import math, os, random, subprocess, sys
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "animator"))
from layered import viseme_track, viseme_at, smooth
from kokoro_onnx import Kokoro

SCR = os.environ["SCR"]; SR = 24000; FPS = 30; W, H = 1080, 1920; S = 2
OL = (28, 24, 30)
F_CAP = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 44)
F_SUB = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", 62)
F_SMALL = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 30 * S)
F_TINY = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 17 * S)
HOOK = "POV: you work in HR and Kevin wants to report his coworker for breathing aggressively"

# ---------------------------------------------------------------- script (who, text, speed, mode, silence before)
LINES = [("K", "Jade! I need to file a formal complaint.", 1.18, "", 0.95),
         ("J", "Of course you do. Sit.", 0.9, "flat", 0.35),
         ("K", "It's Brenda. She breathes... aggressively.", 1.1, "", 0.35),
         ("J", "Aggressively.", 0.78, "flat", 1.5),
         ("K", "Like... with intent.", 0.98, "", 0.4),
         ("J", "I have a master's degree.", 0.92, "whisper", 1.15)]
VOICE = {"J": ("af_bella", 1.0), "K": ("am_puck", 1.07)}
TAIL = 1.6

def build_audio():
    kk = Kokoro(f"{SCR}/kokoro/kokoro-v1.0.onnx", f"{SCR}/kokoro/voices-v1.0.bin")
    segs, t = [], 0.0
    for who, text, sp, mode, gap in LINES:
        t += gap
        a, _ = kk.create(text, voice=VOICE[who][0], speed=sp, lang="en-us")
        a = np.asarray(a, np.float32); idx = np.where(np.abs(a) > 0.008)[0]; a = a[max(0, idx[0] - 240): idx[-1] + 1200]
        f = VOICE[who][1]
        if f != 1: a = np.interp(np.linspace(0, len(a) - 1, int(len(a) / f)), np.arange(len(a)), a).astype(np.float32)
        a = a / np.abs(a).max() * 0.8
        if mode == "whisper":                                  # breathy, close, quiet
            env = np.convolve(np.abs(a), np.ones(240) / 240, "same")
            n = np.random.default_rng(1).standard_normal(len(a)).astype(np.float32)
            n = n - np.convolve(n, np.ones(6) / 6, "same")
            a = 0.5 * (a - np.convolve(a, np.ones(9) / 9, "same")) * 1.6 + 0.35 * a + n * env * 2.2
            a = a / np.abs(a).max() * 0.6
        ph = kk.tokenizer.phonemize(text, "en-us")
        segs.append(dict(who=who, text=text, mode=mode, t0=t, t1=t + len(a) / SR, a=a, track=viseme_track(ph, a, SR, t)))
        t += len(a) / SR
    dur = t + TAIL; mix = np.zeros(int(dur * SR) + SR, np.float32)
    for s in segs:
        i = int(s["t0"] * SR); mix[i:i + len(s["a"])] += s["a"]
    rng = np.random.default_rng(3)
    def put(at, x, g=1.0):
        i = int(at * SR); mix[i:i + len(x)] += x[: len(mix) - i] * g
    # door bang: low thump + knock
    n = int(0.35 * SR); tt = np.arange(n) / SR
    bang = (np.sin(2 * np.pi * 62 * tt) * 0.9 + np.convolve(rng.standard_normal(n), np.ones(30) / 30, "same") * 1.4) * np.exp(-tt / 0.07)
    put(0.32, bang.astype(np.float32), 0.9)
    # clock ticks in the awkward silence before "Aggressively."
    tick = (rng.standard_normal(int(0.012 * SR)) * np.exp(-np.arange(int(0.012 * SR)) / 60)).astype(np.float32)
    s3 = segs[3]["t0"]
    for k in np.arange(s3 - LINES[3][4] + 0.15, s3 - 0.1, 0.5): put(k, tick, 0.35)
    # whoosh on the cut to the close-up
    n = int(0.35 * SR); w = rng.standard_normal(n); w = w - np.convolve(w, np.ones(12) / 12, "same")
    put(segs[5]["t0"] - 0.55, (w * np.sin(np.pi * np.arange(n) / n) ** 2).astype(np.float32), 0.22)
    mix = mix[: int(dur * SR)]
    return segs, mix, dur

# syllable accents (head bobs) per segment
def accents(a, t0):
    env = np.convolve(np.abs(a), np.ones(720) / 720, "same"); hop = 240; e = env[::hop]; thr = np.percentile(e, 70)
    pk = [i for i in range(2, len(e) - 2) if e[i] > thr and e[i] == e[i - 2:i + 3].max()]
    return [(t0 + i * hop / SR, 1.0) for i in pk]

def impulse(t, cues, decay=0.25):
    v = 0.0
    for c, g in cues:
        u = t - c
        if 0 <= u < 1: v += g * math.exp(-u / decay) * math.sin(min(u, 0.5) / 0.5 * math.pi * 1.25)
    return v

# ---------------------------------------------------------------- drawing helpers (coordinates in 1080 space)
class Pen:
    def __init__(s, img): s.d = ImageDraw.Draw(img)
    def ell(s, c, rx, ry, fill, w=6, ol=OL):
        s.d.ellipse([(c[0] - rx) * S, (c[1] - ry) * S, (c[0] + rx) * S, (c[1] + ry) * S], fill=fill, outline=ol if w else None, width=int(w * S))
    def poly(s, pts, fill, w=6, ol=OL):
        s.d.polygon([(x * S, y * S) for x, y in pts], fill=fill, outline=ol if w else None, width=int(w * S))
    def line(s, pts, col=OL, w=6):
        s.d.line([(x * S, y * S) for x, y in pts], fill=col, width=int(w * S), joint="curve")
        for p in (pts[0], pts[-1]): s.d.ellipse([(p[0] - w / 2) * S, (p[1] - w / 2) * S, (p[0] + w / 2) * S, (p[1] + w / 2) * S], fill=col)
    def cap(s, a, b, r, fill, w=6):
        s.line([a, b], OL, 2 * r + 2 * w); s.line([a, b], fill, 2 * r)
    def rect(s, x0, y0, x1, y1, fill, w=6, r=0):
        s.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill, outline=OL if w else None, width=int(w * S))
    def chord(s, c, rx, ry, a0, a1, fill, w=5):
        s.d.chord([(c[0] - rx) * S, (c[1] - ry) * S, (c[0] + rx) * S, (c[1] + ry) * S], a0, a1, fill=fill, outline=OL if w else None, width=int(w * S))
    def text(s, xy, txt, font, fill=OL, anchor="mm"):
        s.d.text((xy[0] * S, xy[1] * S), txt, font=font, fill=fill, anchor=anchor)

def ik(sh, target, L1, L2, bend):
    dx, dy = target[0] - sh[0], target[1] - sh[1]; d = max(1e-3, min(math.hypot(dx, dy), L1 + L2 - 1))
    a = math.atan2(dy, dx); c = (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d); b = math.acos(max(-1, min(1, c)))
    e = (sh[0] + L1 * math.cos(a + bend * b), sh[1] + L1 * math.sin(a + bend * b))
    k = math.atan2(target[1] - e[1], target[0] - e[0])
    return e, (e[0] + L2 * math.cos(k), e[1] + L2 * math.sin(k))

# ---------------------------------------------------------------- characters
JADE = dict(skin=(246, 214, 190), hair=(48, 30, 28), top=(229, 168, 64), shirt=(250, 247, 240), brow=(48, 30, 28), lips=(190, 82, 92))
KEVIN = dict(skin=(250, 222, 196), hair=(232, 192, 88), top=(146, 196, 246), tie=(214, 60, 60), legs=(60, 64, 78), brow=(190, 150, 60), lips=(170, 90, 90))
R = 95

def draw_face(p, P, hc, tilt, f, who):
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    X = lambda x, y: (hc[0] + x * ca - y * sa, hc[1] + x * sa + y * ca)
    # hair behind
    if who == "J":
        p.ell(X(0, -R - 22), 42, 38, P["hair"])                                      # bun
        p.ell(X(0, 8), R + 14, R + 10, P["hair"])
    p.ell(hc, R, R * 1.02, P["skin"])                                                 # head
    if who == "J":
        p.chord(hc, R, R * 1.02, 180 + 22 - tilt, 360 - 8 - tilt, P["hair"])           # side-swept fringe
    else:
        p.chord(hc, R, R * 1.02, 196 - tilt, 344 - tilt, P["hair"])
        q = [X(-40, -R + 2), X(-10, -R - 34), X(40, -R - 40), X(60, -R - 8), X(30, -R + 12)]
        p.poly(q, P["hair"], 5)                                                       # quiff
    # eyes
    look = f.get("look", (0, 0)); lid = f.get("lid", 0.0)
    for side in (-1, 1):
        ec = X(side * 38, -6)
        p.ell(ec, 25, 31, (255, 255, 255), 5)
        p.ell((ec[0] + look[0] * 11, ec[1] + look[1] * 15), 11.5, 13, OL, 0)
        p.ell((ec[0] + look[0] * 11 + 4, ec[1] + look[1] * 15 - 5), 3.5, 3.5, (255, 255, 255), 0)
        l = max(lid, f.get("blink", 0))
        if l > 0.93:
            p.ell(ec, 26, 32, P["skin"], 0); p.line([(ec[0] - 24, ec[1] + 4), (ec[0], ec[1] + 9), (ec[0] + 24, ec[1] + 4)], OL, 5)
        elif l > 0.02:
            y0 = -31 + 62 * l; s = math.degrees(math.asin(max(-1, min(1, y0 / 31))))
            p.chord(ec, 26, 32, 180 - s, 360 + s, P["skin"], 5)
    if who == "J":                                                                    # glasses
        for side in (-1, 1): p.d.ellipse([(X(side * 38, -6)[0] - 34) * S, (X(side * 38, -6)[1] - 34) * S, (X(side * 38, -6)[0] + 34) * S, (X(side * 38, -6)[1] + 34) * S], outline=OL, width=4 * S)
        p.line([X(-6, -10), X(6, -10)], OL, 4)
    # brows: raise (all), raiseR (one), anger (inner down)
    for side in (-1, 1):
        r = f.get("brow", 0) + (f.get("browR", 0) if side == 1 else 0); an = f.get("anger", 0)
        p.line([X(side * 16, -52 - r + 9 * an), X(side * 40, -60 - r), X(side * 62, -54 - r)], P["brow"], 7)
    p.line([X(-3, 14), X(-8, 26), X(2, 28)], OL, 4)                                   # nose
    # mouth
    o = f.get("open", 0); wd = f.get("wide", 0); rd = f.get("round", 0); sm = f.get("smile", 0); sk = f.get("smirk", 0)
    mc = X(0, 52); mw = 26 * (1 + 0.35 * wd - 0.45 * rd)
    if o < 0.08:
        pts = [X(-mw + 2 * u * mw, 52 - (6 * sm + (6 * sk if u > 0.5 else 0)) * (2 * abs(u - 0.5)) ** 1.4 * 2 + 5 * sm * (1 - (2 * abs(u - 0.5)))) for u in np.linspace(0, 1, 9)]
        p.line(pts, OL, 6)
    else:
        mh = 5 + 30 * o
        p.ell((mc[0], mc[1] + mh * 0.35), mw, mh / 2 + 2, (92, 30, 40), 5)
        if o > 0.3 and rd < 0.5: p.chord((mc[0], mc[1] + mh * 0.35), mw - 3, mh / 2, 200, 340, (255, 255, 255), 0)
        p.chord((mc[0], mc[1] + mh * 0.35 + 2), mw - 6, mh / 2 - 1, 25, 155, (226, 110, 120), 0)

def draw_body(p, P, who, hc, arms, standing):
    sy = hc[1] + R + 32; x = hc[0]
    if standing:                                                                      # legs + shoes
        for side in (-1, 1):
            p.cap((x + side * 32, sy + 230), (x + side * 40, sy + 470), 20, P["legs"])
            p.ell((x + side * 52, sy + 488), 40, 18, (90, 60, 44))
    p.cap((x, hc[1] + R - 20), (x, sy + 10), 16, P["skin"])                           # neck
    p.poly([(x - 82, sy + 8), (x + 82, sy + 8), (x + 70, sy + 250), (x - 70, sy + 250)], P["top"])
    if who == "J":
        p.poly([(x - 26, sy + 8), (x + 26, sy + 8), (x, sy + 70)], P["shirt"], 5)
        p.line([(x - 30, sy + 10), (x - 8, sy + 120)], (70, 110, 200), 6); p.line([(x + 30, sy + 10), (x + 8, sy + 120)], (70, 110, 200), 6)
        p.rect(x - 26, sy + 115, x + 26, sy + 160, (255, 255, 255), 4, 6); p.text((x, sy + 138), "HR", F_TINY)
    else:
        p.poly([(x - 22, sy + 8), (x + 22, sy + 8), (x, sy + 36)], (255, 255, 255), 5)
        p.poly([(x - 10, sy + 30), (x + 10, sy + 30), (x + 16, sy + 150), (x, sy + 172), (x - 16, sy + 150)], P["tie"], 5)

def draw_arms(p, P, hc, arms):
    sy = hc[1] + R + 32; x = hc[0]
    for side, (tgt, finger) in zip((-1, 1), arms):
        sh = (x + side * 72, sy + 30)
        e, h = ik(sh, (sh[0] + tgt[0], sh[1] + tgt[1]), 105, 100, -side if tgt[1] > -40 else side)
        p.cap(sh, e, 19, P["top"]); p.cap(e, h, 17, P["top"])
        if finger:
            ang = math.atan2(h[1] - e[1], h[0] - e[0]) if finger == "point" else -math.pi / 2
            p.cap(h, (h[0] + 34 * math.cos(ang), h[1] + 34 * math.sin(ang)), 6, P["skin"], 5)
        p.ell(h, 20, 20, P["skin"], 6)

# ---------------------------------------------------------------- set
def background():
    img = Image.new("RGB", (W * S, H * S), (205, 226, 214)); p = Pen(img)
    p.rect(-10, 1150, W + 10, 1290, (180, 206, 192), 6)
    p.rect(-10, 1290, W + 10, H + 10, (216, 182, 140), 6)
    for y in (1380, 1500, 1650, 1830): p.line([(-10, y), (W + 10, y)], (186, 150, 110), 4)
    p.rect(40, 520, 330, 880, (255, 255, 255), 8, 6); p.rect(62, 542, 308, 858, (176, 214, 240), 5)   # window
    for bx, bw, bh in ((70, 50, 160), (128, 42, 230), (176, 56, 120), (240, 60, 190)): p.rect(bx, 858 - bh, bx + bw, 858, (140, 176, 206), 0)
    p.line([(185, 542), (185, 858)], (255, 255, 255), 8)
    p.rect(70, 1180, 170, 1300, (200, 110, 80), 6, 10)                                                    # plant
    for a in (-60, -30, 0, 30, 60): p.cap((120, 1180), (120 + 90 * math.sin(math.radians(a)), 1180 - 110 * math.cos(math.radians(a))), 12, (88, 160, 96), 5)
    return img

def door(p, openu):
    p.rect(850, 600, 1050, 1290, (60, 52, 58), 6)
    if openu < 0.05:
        p.rect(850, 600, 1050, 1290, (150, 98, 64), 6); p.rect(880, 640, 1020, 900, (170, 116, 78), 5, 6); p.rect(880, 950, 1020, 1240, (170, 116, 78), 5, 6)
        p.ell((875, 960), 10, 10, (230, 190, 80), 4)
    else:
        wx = 850 + 200 * (1 - openu) * 0.9 + 18
        p.poly([(1050, 600), (wx, 560), (wx, 1330), (1050, 1290)], (150, 98, 64), 6)

def desk(p, t):
    p.rect(100, 1080, 700, 1120, (168, 108, 66), 6, 6); p.rect(130, 1118, 670, 1430, (128, 78, 50), 6)
    p.rect(185, 1170, 615, 1330, (255, 250, 236), 6, 10)
    p.text((400, 1210), "JADE  ·  HUMAN RESOURCES", F_TINY); p.text((400, 1255), "we're here to listen*", F_TINY)
    p.text((400, 1300), "*legally required", F_TINY, (170, 70, 70))
    p.poly([(150, 1082), (330, 1082), (318, 940), (162, 940)], (190, 196, 206), 6)                     # laptop (back)
    p.ell((240, 1010), 20, 20, (255, 255, 255), 4); p.text((240, 1010), "HR", F_TINY)
    p.rect(560, 1010, 640, 1080, (255, 255, 255), 5, 8); p.line([(640, 1030), (662, 1040), (640, 1062)], OL, 6)   # mug
    p.text((600, 1045), "OKAY", F_TINY)

def clock(p, t):
    c = (540, 600); p.ell(c, 58, 58, (255, 255, 255), 7)
    sec = math.floor(t * 2) / 2 * 6 * 2 * math.pi / 360 * 2
    for a, L, wdt in ((t * 0.05, 30, 7), (t * 0.4, 42, 5), (sec, 48, 3)):
        p.line([c, (c[0] + L * math.sin(a), c[1] - L * math.cos(a))], OL if wdt > 3 else (210, 60, 60), wdt)

# ---------------------------------------------------------------- performance
def seg_at(t):
    for i, s in enumerate(SEGS):
        if s["t0"] - 0.05 <= t <= s["t1"] + 0.05: return i, s
    return None, None

def blinkv(t, who):
    return max([math.sin(math.pi * smooth((t - b) / 0.18)) if b <= t <= b + 0.18 else 0 for b in BLINK[who]] + [0])

def ease(t, a, b): return smooth((t - a) / max(1e-3, b - a))

def perform(t):
    i, s = seg_at(t); st = {}
    T = [x["t0"] for x in SEGS]; E = [x["t1"] for x in SEGS]
    for who in "JK":
        f = {"blink": blinkv(t, who)}; tilt = 0.9 * math.sin(t * 0.8 + (1 if who == "K" else 3)); dy = 0
        talking = s is not None and s["who"] == who
        if talking:
            m = viseme_at(s["track"], t, s["t1"]); f.update(m)
            acc = impulse(t, ACC[i]); tilt += 3.2 * acc * (1 if int(t * 1.4) % 2 else -1); dy += 5 * acc; f["brow"] = 6 * acc
        st[who] = [f, tilt, dy]
    fJ, fK = st["J"][0], st["K"][0]
    # ---- Jade: types without looking up, then the slow deadpan stare, flat "Aggressively", eye roll, whisper to camera
    look_up = ease(t, E[2] + 0.3, E[2] + 1.2)
    fJ["look"] = (-0.7 * (1 - look_up) + 0.85 * look_up, 0.75 * (1 - look_up))
    fJ["lid"] = 0.42 * (1 - look_up) + 0.38 * look_up
    if T[3] - 0.2 <= t <= E[3] + 0.4: fJ["browR"] = 14 * ease(t, T[3] - 0.2, T[3] + 0.2)
    if T[0] <= t <= T[0] + 0.35: fJ["lid"] = 0.0; fJ["brow"] = fJ.get("brow", 0) + 10                 # tiny startle at the bang
    roll = ease(t, E[4] + 0.05, E[4] + 0.3) * (1 - ease(t, E[4] + 0.75, E[4] + 0.95))
    if roll: fJ["look"] = (0.3 * (1 - roll) + 0.1 * roll, -1.2 * roll); fJ["lid"] = 0.25; fJ["brow"] = 8 * roll
    cu = t >= T[5] - 0.45
    if cu: fJ["look"] = (0, 0.05); fJ["lid"] = 0.32; fJ["browR"] = 10; fJ["smirk"] = 0.0 if t < E[5] else 0.6
    fJ.setdefault("smile", 0); fJ["smile"] -= 0.2
    # ---- Kevin: bursts in flailing, points at the door for Brenda, deadly serious finger on "with intent"
    fK["look"] = (-0.9, 0.15); fK["anger"] = 0.6; fK.setdefault("brow", 0)
    if t > E[4] + 0.1: fK["anger"] = 0.2; fK["smile"] = 0.3
    # arms (hand targets relative to shoulders)
    typing = t < E[2] + 0.4
    w = lambda k: 6 * math.sin(t * 17 + k)
    if cu: armJ = [((70, 125), None), ((-48, -62 + 2 * math.sin(t * 3)), None)]
    elif typing: armJ = [((44, 120 + w(0)), None), ((-44, 120 + w(2)), None)]
    else: armJ = [((72, 122), None), ((-72, 122), None)]
    flail = T[0] - 0.4 <= t <= E[0] + 0.1; pointB = T[2] - 0.1 <= t <= T[2] + 1.0
    finger = T[4] + 0.3 <= t <= E[4] + 0.3
    if flail: armK = [((-80 + 25 * math.sin(t * 13), -130 + 20 * math.sin(t * 11)), None), ((80 + 25 * math.sin(t * 12), -130 + 20 * math.sin(t * 9)), None)]
    elif pointB: armK = [((-20, 200), None), ((190, -30), "point")]
    elif s is not None and s["who"] == "K": armK = [((-70, 95 + 10 * math.sin(t * 6)), None), ((70, 95 + 10 * math.sin(t * 6.5)), None)]
    elif finger: armK = [((-20, 200), None), ((-10, -70), "up")]
    else: armK = [((-20, 200), None), ((20, 200), None)]
    kx = 1200 + (790 - 1200) * min(1.15, ease(t, 0.38, 0.8) * 1.1) if t < 0.95 else 790
    return st, armJ, armK, kx

def render(t):
    img = BG.copy(); p = Pen(img)
    st, armJ, armK, kx = perform(t)
    clock(p, t); door(p, ease(t, 0.3, 0.42))
    f, tilt, dy = st["K"]; hcK = (kx, 760 + dy)
    draw_body(p, KEVIN, "K", hcK, armK, True); draw_face(p, KEVIN, hcK, tilt, f, "K"); draw_arms(p, KEVIN, hcK, armK)
    f, tilt, dy = st["J"]; hcJ = (400, 830 + dy)
    draw_body(p, JADE, "J", hcJ, armJ, False); draw_face(p, JADE, hcJ, tilt, f, "J"); draw_arms(p, JADE, hcJ, armJ)
    desk(p, t)
    # camera: slow push during the awkward silence + "Aggressively.", hard cut to a close-up for the whisper
    T = [x["t0"] for x in SEGS]
    if t >= T[5] - 0.45: z, cx, cy = 2.25, 420, 850
    else:
        u = ease(t, SEGS[2]["t1"] + 0.2, SEGS[3]["t1"] + 0.3) * (1 - ease(t, SEGS[3]["t1"] + 0.4, SEGS[3]["t1"] + 0.7))
        z = 1.22 + 0.2 * u; cx = 560 + (430 - 560) * u; cy = 1020 + (900 - 1020) * u
    cw, ch = W * S / z, H * S / z; x0 = min(max(0, cx * S - cw / 2), W * S - cw); y0 = min(max(0, cy * S - ch / 2), H * S - ch)
    out = img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
    d = ImageDraw.Draw(out)
    # hook caption
    lines, cur = [], ""
    for word in HOOK.split():
        if d.textlength(cur + " " + word, font=F_CAP) > 880: lines.append(cur); cur = word
        else: cur = (cur + " " + word).strip()
    lines.append(cur)
    for k, ln in enumerate(lines):
        y = 150 + k * 60; tw = d.textlength(ln, font=F_CAP)
        d.rounded_rectangle([540 - tw / 2 - 16, y - 6, 540 + tw / 2 + 16, y + 54], 10, fill=(255, 255, 255))
        d.text((540, y + 24), ln, font=F_CAP, fill=(0, 0, 0), anchor="mm")
    # subtitles (3-4 words at a time)
    i, s = seg_at(t)
    if s:
        words = s["text"].split(); n = math.ceil(len(words) / 3); k = min(n - 1, int((t - s["t0"]) / max(0.01, s["t1"] - s["t0"]) * n))
        txt = "  ".join(words[k * 3:(k + 1) * 3]).upper(); col = (255, 214, 90) if s["who"] == "J" else (255, 255, 255)
        d.text((540, 1600), txt, font=F_SUB, fill=col, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    return out

SEGS, MIX, DUR = build_audio()
ACC = [accents(s["a"], s["t0"]) for s in SEGS]
rnd = random.Random(5); BLINK = {w: sorted(rnd.uniform(0.5, DUR) for _ in range(int(DUR / 2.8))) for w in "JK"}
BG = background()

if __name__ == "__main__":
    if "--still" in sys.argv:
        k = sys.argv.index("--still"); render(float(sys.argv[k + 1])).save(sys.argv[k + 2]); sys.exit()
    if "--sheet" in sys.argv:                                  # contact sheet of key moments for checking
        ts = [1.4, SEGS[2]["t0"] + 0.4, SEGS[3]["t0"] + 0.3, SEGS[4]["t1"] + 0.2, SEGS[5]["t0"] + 0.4]
        sheet = Image.new("RGB", (432 * len(ts), 768))
        for k, t in enumerate(ts): sheet.paste(render(t).resize((432, 768)), (k * 432, 0))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1]); print([(s["who"], round(s["t0"], 2), round(s["t1"], 2)) for s in SEGS], DUR); sys.exit()
    out = sys.argv[1]; wav = out.replace(".mp4", ".wav"); sf.write(wav, MIX, SR)
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", out], stdin=subprocess.PIPE)
    for fi in range(int(DUR * FPS)): pr.stdin.write(render(fi / FPS).tobytes())
    pr.stdin.close(); pr.wait(); print("done", out, round(DUR, 2))
