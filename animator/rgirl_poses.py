"""Podcast ep.1, pose-to-pose: the founder's 8 ChatGPT poses, cut on the lines, each one animated with the face rig
(phoneme lip-sync for the speaker only, blinks, brows) and head moves driven by the voice (accents on stressed
syllables, nods while listening, shaking laughs). Same audio as v1.
usage: SCR=<scratch> python podcast_poses.py out.mp4 [--from s --to s]  |  --still t png"""
import math, os, random, subprocess, sys
import numpy as np, cv2
from layered import FaceRig, viseme_track, viseme_at, rotate_layer, over, make_rgba, smooth
import rgirl_ep1 as v1

HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30; SR = v1.SR
POSES = {}
for n in ("p1_rant", "p2_original", "p3_rant2", "p4_unbothered", "p5_eyeroll", "p6_laugh", "p7_shocked", "p8_serious"):
    img = cv2.imread(os.path.join(HERE, "assets", "poses", n + ".png"))
    d = dict(np.load(os.path.join(HERE, "assets", "poses", n + ".npz")))
    if img.shape[1] != 1672:                                   # two ChatGPT exports are 1 px narrower
        sx = 1672 / img.shape[1]; img = cv2.resize(img, (1672, 941))
        for key in list(d):
            if key.startswith(("head_", "people", "plate")):
                d[key] = cv2.resize(d[key].astype(np.float32) if d[key].dtype == np.float16 else d[key], (1672, 941))
            elif key.startswith(("lm_", "pivot_")):
                d[key] = d[key] * np.array([sx, 1], np.float32)
    POSES[n] = {"img": img, **d}

# which pose plays during each event of the timeline (lines + laughs)
SEQ = ["p1_rant", "p5_eyeroll", "p3_rant2", "p2_original", "p8_serious", "p5_eyeroll", "p1_rant", "p2_original", "p6_laugh",
       "p3_rant2", "p2_original", "p8_serious", "p5_eyeroll", "p1_rant", "p7_shocked", "p6_laugh", "p3_rant2", "p2_original",
       "p1_rant", "p5_eyeroll", "p7_shocked", "p4_unbothered", "p6_laugh", "p8_serious", "p2_original", "p8_serious",
       "p4_unbothered", "p4_unbothered", "p4_unbothered"]
assert len(SEQ) == len(v1.TIMELINE), (len(SEQ), len(v1.TIMELINE))
EVENTS = v1.TIMELINE
CUTS = [EVENTS[0][1] - 0.5] + [e[1] - 0.12 for e in EVENTS[1:]]


class Rig(FaceRig):
    """face rig whose mouth control is ABSOLUTE: it can close a mouth that was painted open, or open a closed one"""
    def __init__(self, lm, box):
        super().__init__(lm, box)
        self.rest = float(self.lm0[14][1] - self.lm0[13][1]) / self.width        # painted lip gap

    def pose(self, c):
        c = dict(c)
        if "open" in c and c.get("drive", False):
            v = float(np.clip(c["open"], 0, 1))
            if self.rest > 0.04:      # painted open: modulate around the painted gap, never fold the lips over
                gap = self.rest * (0.55 + 0.6 * v)
            else:                     # painted closed: open from the rest gap
                gap = self.rest + 0.085 * v
            c["open"] = float(np.clip((gap - self.rest) / 0.10, -0.45 * self.rest / 0.10, 0.9))
        L = super().pose(c)
        return L


def face_box(lm, W, H, m=0.85):
    x0, y0 = lm.min(0); x1, y1 = lm.max(0); w = x1 - x0; h = y1 - y0
    return (int(max(0, x0 - m * w * 0.6)), int(max(0, y0 - m * h * 0.6)), int(min(W, x1 + m * w * 0.6)), int(min(H, y1 + m * h * 0.5)))

for p in POSES.values():
    H, W = p["img"].shape[:2]
    for who in "BL":
        if f"lm_{who}" in p:
            p[f"rig_{who}"] = Rig(p[f"lm_{who}"], face_box(p[f"lm_{who}"], W, H))
            p[f"headrgba_{who}"] = None

# ---------------------------------------------------------------- lip-sync + acting cues from the audio
lines = {"B": [s[1] for s in v1.SCRIPT if s[0] == "B"], "L": [s[1] for s in v1.SCRIPT if s[0] == "L"]}
TRACK = {"B": [], "L": []}; ACC = {"B": [], "L": []}; cnt = {"B": 0, "L": 0}
for who, t0, t1, a in EVENTS:
    if who not in ("B", "L"): continue
    ph = v1.kk.tokenizer.phonemize(lines[who][cnt[who]], "en-us"); cnt[who] += 1
    TRACK[who].append((t0, t1, viseme_track(ph, a, SR, t0)))
    env = np.convolve(np.abs(a), np.ones(int(0.03 * SR)) / int(0.03 * SR), "same")
    hop = int(0.01 * SR); e = env[::hop]; thr = np.percentile(e, 70)
    peaks = [i for i in range(2, len(e) - 2) if e[i] > thr and e[i] == e[i - 2:i + 3].max()]
    strong = sorted(peaks, key=lambda i: -e[i])[: max(2, len(peaks) // 4)]
    ACC[who] += [(t0 + i * hop / SR, 1.0 if i in strong else 0.45) for i in peaks]

def mouth(who, t):
    for t0, t1, tr in TRACK[who]:
        if t0 - 0.08 <= t <= t1 + 0.08:
            c = viseme_at(tr, t, t1); c["drive"] = True; return c
    return None

def impulse(t, cues, decay=0.32):
    """sum of damped kicks: sharp attack, overshoot, settle (feels like a real head accent)"""
    v = 0.0
    for t0, g in cues:
        u = t - t0
        if 0 <= u < 1.2: v += g * math.exp(-u / decay) * math.sin(min(u, 0.6) / 0.6 * math.pi * 1.25)
    return v

rnd = random.Random(4)
BLINK = {w: sorted(rnd.uniform(0, v1.DUR) for _ in range(int(v1.DUR / 3.2))) for w in "BL"}
NOD = {"B": [], "L": []}
for who, t0, t1, a in EVENTS:                       # listener nods at the speaker's phrase ends
    if who in ("B", "L"):
        other = "L" if who == "B" else "B"
        NOD[other] += [(t0 + 0.9, 1.0), (t1 - 0.2, 0.8)] + [(t0 + k * 1.7 + 1.6, 0.6) for k in range(int((t1 - t0) / 1.7))]

def noise(t, seed):                                 # smooth, non-repeating idle drift
    return sum(math.sin(t * f + seed * k) / f for k, f in enumerate((0.37, 0.61, 1.13), 1)) * 0.6

def event_at(t):
    k = 0
    for j, c in enumerate(CUTS):
        if t >= c: k = j
    return k

# ---------------------------------------------------------------- per-character performance
def perform(p, who, t, k):
    kind = EVENTS[k][0]; side = 1 if who == "B" else -1
    talking = kind == who and EVENTS[k][1] - 0.1 <= t <= EVENTS[k][2] + 0.1
    laughing = (kind == "laughBoth") or (kind == "laughL" and who == "L") or (kind == "laughB" and who == "B")
    acc = impulse(t, ACC[who]) if talking else 0.0
    nod = impulse(t, NOD[who], 0.4) if not talking else 0.0
    ang = 2.6 * acc * (1 if int(t * 1.3) % 2 else -1) * side + 0.9 * noise(t, 3 if who == "B" else 7)
    dy = 5.0 * acc + 4.5 * nod
    c = {"blink": max([math.sin(math.pi * smooth((t - b) / 0.2)) if b <= t <= b + 0.2 else 0 for b in BLINK[who]] + [0])}
    c["brow"] = 0.55 * acc
    if talking:
        m = mouth(who, t)
        if m: c.update(m)
    if laughing:
        ang += 3.5 * math.sin(t * 21) * side * 0.4 - 2.5 * side
        dy += 3.0 * math.sin(t * 19)
    if not talking and not laughing: c["smile"] = 0.25 * nod
    if kind == "L" and who == "L" and k == SEQ.index("p5_eyeroll"):           # extra head toss on the eye roll
        ang += 2.5 * math.exp(-max(0, t - EVENTS[k][1]) / 0.6) * (t >= EVENTS[k][1] - 0.1)
    lean = smooth((t - v1.CHEERS_T) / 0.7)
    return c, ang, dy, lean * 4 * side

def render_pose(name, t, k):
    p = POSES[name]; out = p["plate"].copy()
    for who in "BL":
        if f"rig_{who}" not in p: continue
        rig = p[f"rig_{who}"]; c, ang, dy, dx = perform(p, who, t, k)
        canvas = p["img"].copy(); x0, y0, x1, y1 = rig.box
        canvas[y0:y1, x0:x1] = rig.warp(p["img"], c)
        layer = make_rgba(canvas, p[f"head_{who}"].astype(np.float32))
        out = over(out, rotate_layer(layer, p[f"pivot_{who}"], ang, dx, dy))
    for fx in v1.P.effects: out = fx(t, out)
    return out

def frame(t):
    k = event_at(t); name = SEQ[k]
    img = render_pose(name, t, k)
    if k > 0 and t - CUTS[k] < 0.16:                    # quick pose-to-pose dissolve
        prev = render_pose(SEQ[k - 1], t, k - 1)
        u = smooth((t - CUTS[k]) / 0.16); img = cv2.addWeighted(prev, 1 - u, img, u, 0)
    kind = EVENTS[k][0]
    close = kind in ("B", "L") and k % 2 == 1                  # alternate: speaker close-up / wide two-shot
    H, W = img.shape[:2]
    if close:
        cx, cy = (530, 330) if kind == "B" else (1250, 340); z = 1.55 + 0.04 * smooth((t - CUTS[k]) / 4)
    else:
        cx, cy = W / 2, H / 2; z = 1.0 + 0.02 * smooth((t - CUTS[k]) / 4)
    cw, ch = W / z, H / z; x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
    M = np.array([[z, 0, -x0 * z], [0, z, -y0 * z]], np.float32)
    img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    if t >= v1.END_CARD:                                        # pink end screen
        u = smooth((t - v1.END_CARD) / 0.5); img = (img * (1 - u) + end_card(W, H) * u).astype(np.uint8)
    return img

_CARD = {}
def end_card(W, H):
    if (W, H) in _CARD: return _CARD[(W, H)]
    from PIL import Image, ImageDraw, ImageFont
    g = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array([233, 200, 247], np.float32), np.array([210, 150, 236], np.float32)     # BGR pinks
    base = np.broadcast_to(top * (1 - g) + bot * g, (H, W, 3)).astype(np.uint8)
    im = Image.fromarray(cv2.cvtColor(base, cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im)
    F = "/usr/share/fonts/opentype/inter/"
    big = ImageFont.truetype(F + "Inter-ExtraBold.otf", int(H * 0.075)); mid = ImageFont.truetype(F + "Inter-Medium.otf", int(H * 0.038))
    small = ImageFont.truetype(F + "Inter-Bold.otf", int(H * 0.034))
    d.text((W / 2, H * 0.4), "Pretty, Polite & Not to Be Played With", font=big, fill=(255, 255, 255), anchor="mm")
    d.text((W / 2, H * 0.52), "A girl's guide to confidence, boundaries and self-respect.", font=mid, fill=(120, 40, 90), anchor="mm")
    d.rounded_rectangle([W / 2 - W * 0.09, H * 0.62, W / 2 + W * 0.09, H * 0.7], 40, fill=(255, 255, 255))
    d.text((W / 2, H * 0.66), "Link in bio", font=small, fill=(200, 60, 140), anchor="mm")
    _CARD[(W, H)] = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR); return _CARD[(W, H)]

if __name__ == "__main__":
    if "--still" in sys.argv:
        i = sys.argv.index("--still"); cv2.imwrite(sys.argv[i + 2], frame(float(sys.argv[i + 1]))); sys.exit()
    out = sys.argv[1]
    a = float(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0.0
    b = float(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else v1.DUR
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(int(round(a * FPS)), int(round(b * FPS))):
        p.stdin.write(cv2.resize(frame(i / FPS), (1920, 1080), interpolation=cv2.INTER_CUBIC).tobytes())
    p.stdin.close(); p.wait(); print("done", out)
