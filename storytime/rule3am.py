"""Storytime ep2: "The 3 AM Rule" — teen narrator, blocky avatar town, horror-mystery twist.
usage: SCR=<scratch> python3 rule3am.py --audio | --sheet out.png | out.mp4 --part k n
"""
import math, os, sys, json, subprocess
import numpy as np, cairo, cv2, soundfile as sf
from world3d import Mesh, Camera, render, add_box, add_gable, add_char, add_truck, yaw_tf, W, H

FPS = 30; SR = 24000
SCR = os.environ.get("SCR", "/tmp"); WORK = os.path.join(SCR, "rule3am_work"); os.makedirs(WORK, exist_ok=True)

SCRIPT = [
    ("aerial_dark", "In my town, there's only one rule."),
    ("street_dark", "Never, ever look out your window at 3 AM."),
    ("lamps_on", "Because at exactly 3 AM, every lamp on every roof turns on. All at once."),
    ("aerial_lit", "Nobody knows who turns them on. And nobody asks."),
    ("school", "My best friend Tyler said he looked once."),
    ("cu_tyler_sad", "After that, he didn't talk to anyone for a week."),
    ("cu_me_school", "I thought it was just a dumb story to scare little kids."),
    ("bed_259", "Until last night. It was 2:59, and I couldn't sleep."),
    ("bed_click", "Then, click. Every lamp in town turned on."),
    ("cu_bed", "And I did the one thing you're never supposed to do."),
    ("win_opp", "I looked."),
    ("win_opp", "Every house was glowing. Except one."),
    ("opp_house", "The house across the street. It's been empty my whole life."),
    ("opp_fig", "But someone was standing right in front of it."),
    ("cu_fig", "Just staring. Right at my window."),
    ("opp_wave", "Then it waved at me."),
    ("cu_bed2", "I dropped to the floor so fast."),
    ("bed_301", "When I looked again, it was gone."),
    ("school2", "The next morning, I told Tyler everything."),
    ("cu_tyler_shock", "He went completely pale."),
    ("cu_tyler_shock", "Then he said, dude. What house?"),
    ("day_lot", "There's no house across from you. It's been an empty lot for years."),
    ("cu_me_day", "I ran outside. He was right. Just grass."),
    ("bed_258", "So I don't know what I saw."),
    ("win_final", "But it's 2:58 right now. And there's a light on over there."),
    ("cu_fig2", "Follow for part two."),
]
VOICE, SPEED, GAP, PITCH = "am_puck", 1.3, 0.1, 1.12
CLOCK = {"bed_259": "2:59 AM", "bed_click": "3:00 AM", "cu_bed": "3:00 AM", "cu_bed2": "3:01 AM", "bed_301": "3:01 AM", "bed_258": "2:58 AM"}

def teenify(a):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", f"rubberband=pitch={PITCH}:formant=shifted,highpass=f=110,equalizer=f=2800:t=q:w=1.2:g=4,acompressor=threshold=0.08:ratio=5:attack=3:release=60:makeup=3,alimiter=limit=0.95",
                        "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"], input=a.astype(np.float32).tobytes(), capture_output=True)
    return np.frombuffer(p.stdout, np.float32).copy()

def tone(n, f, dur, amp, decay):
    L = int(dur * SR); t = np.arange(L) / SR; return amp * np.exp(-t * decay) * np.sin(2 * np.pi * f * t)

def build_audio():
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(SCR, "kokoro/kokoro-v1.0.onnx"), os.path.join(SCR, "kokoro/voices-v1.0.bin"))
    t = 0.5; tl = []; segs = []
    for sc, text in SCRIPT:
        a, _ = k.create(text, voice=VOICE, speed=SPEED, lang="en-us"); a = teenify(np.asarray(a, np.float32))
        nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, nz[0] - 400): nz[-1] + 900]
        d = len(a) / SR; tl.append(dict(scene=sc, text=text, t0=t, t1=t + d)); segs.append((t, a))
        t += d + GAP + (0.45 if sc in ("bed_click", "win_opp", "opp_wave", "cu_tyler_shock") else 0)
    total = t + 1.5; n = int(total * SR); voice = np.zeros(n, np.float32)
    for t0, a in segs: s0 = int(t0 * SR); voice[s0:s0 + len(a)] += a
    # creepy bed: drone + ticking clock + low piano
    tt = np.arange(n) / SR; mus = np.zeros(n, np.float32)
    mus += 0.035 * np.sin(2 * np.pi * 55 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * tt)) + 0.02 * np.sin(2 * np.pi * 82.4 * tt + np.sin(tt))
    notes = [69, 72, 71, 64, 69, 65, 64, 63]
    for i, b in enumerate(np.arange(0, total, 1.6)):
        s0 = int(b * SR); x = tone(n, 440 * 2 ** ((notes[i % 8] - 69) / 12), 1.5, 0.05, 2.2); L = min(len(x), n - s0); mus[s0:s0 + L] += x[:L]
    for b in np.arange(0, total, 1.0):
        s0 = int(b * SR); x = tone(n, 2400, 0.04, 0.05, 90); L = min(len(x), n - s0); mus[s0:s0 + L] += x[:L]
    sfx = np.zeros(n, np.float32); rng = np.random.default_rng(2)
    for e in tl[1:]:
        s0 = int((e["t0"] - 0.16) * SR); L = int(0.3 * SR); x = np.convolve(rng.standard_normal(L), np.ones(9) / 9, "same") * np.sin(np.pi * np.arange(L) / L) ** 2
        if s0 > 0: sfx[s0:s0 + L] += 0.08 * x
    def hit(at, kind):
        s0 = int(at * SR)
        if kind == "click":
            x = tone(n, 120, 0.4, 0.3, 9); x[:1200] += tone(n, 1800, 0.05, 0.35, 80)
        elif kind == "sting":
            L = int(1.6 * SR); t_ = np.arange(L) / SR; x = 0.25 * np.exp(-t_ * 2) * (np.sin(2 * np.pi * 311 * t_) + np.sin(2 * np.pi * 330 * t_) + 0.6 * np.sin(2 * np.pi * 466 * t_))
        else:  # heartbeat
            x = np.concatenate([tone(n, 50, 0.25, 0.5, 14), np.zeros(int(0.1 * SR)), tone(n, 45, 0.3, 0.4, 12)])
        L = min(len(x), n - s0); sfx[s0:s0 + L] += x[:L]
    for e in tl:
        if e["scene"] == "bed_click": hit(e["t0"] + 0.45, "click")
        if e["scene"] == "lamps_on": hit(e["t0"] + 0.5 * (e["t1"] - e["t0"]), "click")
        if e["scene"] in ("opp_fig", "opp_wave", "day_lot", "win_final"): hit(e["t1"] - 0.2, "sting")
        if e["scene"] in ("cu_fig", "cu_bed2", "cu_fig2"): hit(e["t0"], "beat"); hit(e["t0"] + 0.9, "beat")
    # music dips under the reveals
    mix = voice / max(1e-6, np.abs(voice).max()) * 0.95 + mus * 0.8 + sfx * 0.6
    mix = mix / max(1, np.abs(mix).max() / 0.95)
    sf.write(os.path.join(WORK, "audio.wav"), mix, SR)
    json.dump(dict(total=total, tl=tl), open(os.path.join(WORK, "timeline.json"), "w"), indent=1)
    print("duration", round(total, 2))

# ------------------------------------------------------------------ town
WALLS = [(0.96, 0.86, 0.70), (0.84, 0.90, 0.96), (0.96, 0.76, 0.70), (0.80, 0.90, 0.74), (0.98, 0.92, 0.62), (0.86, 0.79, 0.92), (0.92, 0.64, 0.48)]
ROOFS = [(0.62, 0.22, 0.20), (0.26, 0.32, 0.48), (0.36, 0.30, 0.28), (0.22, 0.46, 0.42), (0.55, 0.35, 0.2)]
ME_Z = 38.0; ME, OPP = 0, 1; MEX, OPPX = -12.5, 12.5

def build_town(skip_opp=False):
    m = Mesh(); rng = np.random.default_rng(3); houses = []
    def house(hid, x, z, yaw, w=9, d=9, h=None, wall=None, roof=None, dark=False):
        ob = m.new_obj(); tf = yaw_tf(yaw, (x, 0, z)); h = h or rng.uniform(5.5, 7.5); rh = 3.2
        wall = wall or WALLS[rng.integers(len(WALLS))]; roof = roof or ROOFS[rng.integers(len(ROOFS))]
        add_box(m, tf, (0, h / 2, 0), (w, h, d), wall, ob, 0)
        add_box(m, tf, (0, 1.25, d / 2 + 0.06), (1.5, 2.5, 0.14), (0.45, 0.28, 0.18), ob, 1)
        add_box(m, tf, (0, 0.12, d / 2 + 0.9), (2.6, 0.24, 1.6), (0.75, 0.72, 0.68), ob, 1)
        for wx in (-w * 0.3, w * 0.3):
            add_box(m, tf, (wx, h * 0.42, d / 2 + 0.05), (1.7, 1.5, 0.12), (0.30, 0.36, 0.45) if dark else (0.62, 0.80, 0.95), ob, 2, etype=0 if dark else (1 if rng.random() < 0.75 else 0))
        for sx in (-1, 1): add_box(m, tf, (sx * (w / 2 + 0.05), h * 0.42, 0), (0.12, 1.5, 1.7), (0.62, 0.80, 0.95), ob, 2, etype=0 if dark else (1 if rng.random() < 0.6 else 0))
        add_gable(m, tf, w, d, h, rh, roof, ob, 3)
        lp = tf((0, h + rh + 1.45, 0))
        add_box(m, tf, (0, h + rh + 0.5, 0), (0.28, 1.0, 0.28), (0.18, 0.18, 0.2), ob, 5)
        add_box(m, tf, (0, h + rh + 1.45, 0), (0.9, 0.9, 0.9), (0.3, 0.3, 0.35), ob, 6, etype=2, ekey=hid)
        add_box(m, tf, (0, h + rh + 1.98, 0), (1.15, 0.16, 1.15), (0.15, 0.15, 0.17), ob, 7)
        houses.append(dict(id=hid, lamp=lp, box=(x - d / 2, 0, z - w / 2, x + d / 2, h, z + w / 2)))
    def tree(x, z):
        ob = m.new_obj(); tf = yaw_tf(0, (x, 0, z)); s = rng.uniform(0.85, 1.2)
        add_box(m, tf, (0, 1.1 * s, 0), (0.6, 2.2 * s, 0.6), (0.45, 0.3, 0.2), ob, 0)
        add_box(m, tf, (0, 3.0 * s, 0), (3.0 * s, 2.2 * s, 3.0 * s), (0.30, 0.58, 0.28), ob, 1)
        add_box(m, tf, (0, 4.6 * s, 0), (2.0 * s, 1.5 * s, 2.0 * s), (0.36, 0.66, 0.32), ob, 2)
    hid = 2
    for row, X in enumerate((12.5, 33.0, 54.0)):
        for side in (-1, 1):
            for k in range(-4, 24):
                z = k * 13.0
                if row == 0 and z == ME_Z + 1:
                    if side == -1: house(ME, -X, ME_Z, math.pi / 2, wall=(0.62, 0.68, 0.76), roof=(0.25, 0.27, 0.33), h=6.6)
                    elif not skip_opp: house(OPP, X, ME_Z, -math.pi / 2, wall=(0.55, 0.52, 0.5), roof=(0.2, 0.2, 0.22), h=7.0, dark=True)
                    else: rng.uniform(); houses.append(dict(id=OPP, lamp=np.array([X, 12, ME_Z]), box=(0, -10, 0, 0, -9, 0)))
                    continue
                house(hid, side * X, z, -side * math.pi / 2); hid += 1
                if row == 0 and rng.random() < 0.7 and not (20 < z + 6.5 < 64): tree(side * 8.6, z + 6.5)
    for k in range(-6, 32):
        z0, z1 = k * 10.0, k * 10.0 + 10
        m.flat([(-4, 0.01, z0), (4, 0.01, z0), (4, 0.01, z1), (-4, 0.01, z1)], (0.27, 0.27, 0.30))
        for sx in (-1, 1):
            a, b = sorted((sx * 4.0, sx * 6.6)); m.flat([(a, 0.02, z0), (b, 0.02, z0), (b, 0.02, z1), (a, 0.02, z1)], (0.80, 0.79, 0.76))
        m.flat([(-0.12, 0.03, z0 + 2), (0.12, 0.03, z0 + 2), (0.12, 0.03, z0 + 6), (-0.12, 0.03, z0 + 6)], (0.97, 0.85, 0.35))
    # school
    ob = m.new_obj(); tf = yaw_tf(0, (200, 0, -14))
    add_box(m, tf, (0, 5, 0), (34, 10, 12), (0.72, 0.36, 0.30), ob, 0)
    for wy in (2.6, 6.6):
        for wx in range(-14, 15, 4):
            if wx == 0 and wy < 4: continue
            add_box(m, tf, (wx, wy, 6.05), (2.2, 1.8, 0.12), (0.62, 0.80, 0.95), ob, 1)
    add_box(m, tf, (0, 1.6, 6.06), (3.2, 3.2, 0.14), (0.3, 0.42, 0.62), ob, 1)
    add_box(m, tf, (0, 10.6, 0), (36, 1.2, 13), (0.45, 0.45, 0.48), ob, 2)
    m.flat([(186, 0.02, -8), (214, 0.02, -8), (214, 0.02, 12), (186, 0.02, 12)], (0.78, 0.76, 0.72))
    for x, z in ((190, 4), (210, 5), (186, -2), (214, -3)): tree(x, z)
    # bedroom at x=-300 (window faces the street: lamp glow comes through)
    tf = yaw_tf(0, (-300, 0, 0))
    ob = m.new_obj(); add_box(m, tf, (0, -0.1, 0), (10, 0.2, 10), (0.45, 0.32, 0.22), ob, 0)
    ob = m.new_obj(); add_box(m, tf, (0, 3.5, -5), (10, 7, 0.2), (0.16, 0.19, 0.32), ob, 0)
    add_box(m, tf, (-1.6, 3.6, -4.88), (2.6, 2.2, 0.06), (0.06, 0.08, 0.18), ob, 1, etype=2, ekey=ME)
    add_box(m, tf, (-1.6, 3.6, -4.84), (0.12, 2.2, 0.06), (0.12, 0.09, 0.08), ob, 2)
    add_box(m, tf, (-1.6, 3.6, -4.84), (2.6, 0.12, 0.06), (0.12, 0.09, 0.08), ob, 2)
    add_box(m, tf, (2.6, 3.8, -4.86), (1.2, 1.5, 0.05), (0.7, 0.3, 0.3), ob, 2)
    ob = m.new_obj(); add_box(m, tf, (-5, 3.5, 0), (0.2, 7, 10), (0.18, 0.21, 0.35), ob, 0)
    ob = m.new_obj(); add_box(m, tf, (5, 3.5, 0), (0.2, 7, 10), (0.18, 0.21, 0.35), ob, 0)
    ob = m.new_obj(); add_box(m, tf, (-2.5, 0.35, -1.6), (3.2, 0.7, 5.2), (0.42, 0.28, 0.2), ob, 0)
    add_box(m, tf, (-2.5, 0.8, -1.2), (3.3, 0.25, 4.4), (0.25, 0.42, 0.75), ob, 1)
    add_box(m, tf, (-2.5, 0.9, -3.7), (2.2, 0.3, 0.9), (0.95, 0.95, 0.95), ob, 2)
    ob = m.new_obj(); add_box(m, tf, (-0.2, 0.55, -3.7), (1.1, 1.1, 1.1), (0.5, 0.33, 0.22), ob, 0)
    add_box(m, tf, (-0.2, 1.3, -3.7), (0.8, 0.4, 0.35), (0.08, 0.08, 0.09), ob, 1)
    return m.finalize(), houses

STATIC, HOUSES = build_town(False)
STATIC_LOT, _ = build_town(True)
NL = max(h["id"] for h in HOUSES) + 2
LAMP_POS = np.zeros((NL, 3)); LAMP_BASE = np.zeros(NL); _r = np.random.default_rng(11)
for hh in HOUSES: LAMP_POS[hh["id"]] = hh["lamp"]; LAMP_BASE[hh["id"]] = _r.uniform(0.6, 1.05)
LAMP_BASE[OPP] = 0.0
OCC = np.array([h_["box"] for h_ in HOUSES])
# lamp "wave" order: by distance from my house
WAVE = np.linalg.norm(LAMP_POS[:, [0, 2]] - np.array([MEX, ME_Z]), axis=1) / 260.0

ME_STY = dict(skin=(0.98, 0.84, 0.73), hair=(0.42, 0.27, 0.15), shirt=(0.22, 0.36, 0.68), pants=(0.16, 0.16, 0.22), shoes=(0.95, 0.95, 0.95))
TYLER = dict(skin=(0.62, 0.44, 0.32), hair=(0.08, 0.06, 0.05), shirt=(0.85, 0.28, 0.25), pants=(0.25, 0.3, 0.42), shoes=(0.12, 0.12, 0.14), cap=(0.15, 0.2, 0.35))
SHADOW = dict(skin=(0.03, 0.03, 0.04), hair=(0.03, 0.03, 0.04), shirt=(0.04, 0.04, 0.05), pants=(0.03, 0.03, 0.04), shoes=(0.03, 0.03, 0.04), hoodie=False, bald=True)
KIDS = [dict(skin=(0.95, 0.80, 0.66), hair=(0.9, 0.8, 0.45), shirt=(0.55, 0.35, 0.75), pants=(0.25, 0.25, 0.3)),
        dict(skin=(0.55, 0.38, 0.27), hair=(0.08, 0.06, 0.05), shirt=(0.25, 0.65, 0.4), pants=(0.3, 0.3, 0.35), long=True)]

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, u): return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u
def flick(u, times, dur=0.05): return max([1.0 if 0 <= u - s < dur else 0.0 for s in times] + [0.0])
def S(N, p0, t0, p1, t1, fov=58): return dict(N=N, cam=lambda u: (lerp(p0, p1, ease(u)), lerp(t0, t1, ease(u))), fov=fov)

FIG = (7.3, 0, ME_Z)
SC = {
    "aerial_dark": S(1.0, (34, 46, -40), (0, 4, 55), (24, 40, -5), (-4, 4, 85)),
    "street_dark": S(1.0, (1.5, 5, -22), (0, 5.5, 40), (1.0, 5, 6), (0, 6, 70)),
    "lamps_on": S(1.0, (30, 38, 0), (-8, 4, 50), (26, 32, 22), (-10, 4, 52)),
    "aerial_lit": S(1.0, (20, 30, 10), (-6, 6, 50), (40, 60, -20), (-6, 0, 60)),
    "school": S(0.12, (200, 3.0, 11), (200, 1.7, 2), (200.4, 2.6, 8.5), (200, 1.7, 2)),
    "cu_tyler_sad": S(0.12, (198.6, 2.6, 6.2), (199.2, 2.3, 2.6), (198.75, 2.55, 5.9), (199.2, 2.3, 2.6), fov=52),
    "cu_me_school": S(0.12, (201.6, 2.6, 6.0), (201.0, 2.3, 2.6), (201.45, 2.55, 5.7), (201.0, 2.3, 2.6), fov=52),
    "bed_259": S(0.95, (-299.0, 2.6, 3.0), (-302.5, 1.8, -1.6), (-299.6, 2.4, 2.0), (-302.5, 1.8, -1.6)),
    "bed_click": S(0.95, (-299.6, 2.4, 2.0), (-302.0, 2.4, -3.0), (-300.0, 2.5, 1.2), (-302.0, 2.8, -3.6)),
    "cu_bed": S(0.95, (-301.75, 2.75, 1.0), (-302.5, 2.3, -1.9), (-301.9, 2.7, 0.65), (-302.5, 2.3, -1.9), fov=52),
    "win_opp": dict(N=1.0, fov=60, cam=lambda u: (lerp((-7.4, 6.2, ME_Z - 1.2), (-7.4, 6.0, ME_Z - 0.6), ease(u)), lerp((OPPX, 4.5, ME_Z), (OPPX, 4.0, ME_Z), ease(u)))),
    "opp_house": S(1.0, (-2.5, 2.0, ME_Z - 9), (OPPX, 5, ME_Z), (-1.5, 2.2, ME_Z - 5), (OPPX, 5, ME_Z)),
    "opp_fig": S(1.0, (-1.0, 2.2, ME_Z - 2.5), (FIG[0], 1.8, ME_Z), (0.5, 2.1, ME_Z - 1.5), (FIG[0], 1.8, ME_Z)),
    "cu_fig": S(1.0, (4.6, 2.5, ME_Z + 0.3), (FIG[0], 2.4, ME_Z), (5.2, 2.45, ME_Z + 0.15), (FIG[0], 2.4, ME_Z), fov=50),
    "opp_wave": S(1.0, (-3.0, 2.4, ME_Z - 1.5), (FIG[0], 2.0, ME_Z), (-2.0, 2.3, ME_Z - 1.0), (FIG[0], 2.0, ME_Z)),
    "cu_bed2": S(0.95, (-301.75, 2.55, 1.0), (-302.5, 2.0, -1.9), (-301.6, 2.4, 0.6), (-302.5, 2.0, -1.9), fov=52),
    "bed_301": S(0.95, (-299.0, 2.6, 3.0), (-302.5, 1.8, -1.6), (-299.6, 2.4, 2.0), (-302.5, 1.8, -1.6)),
    "school2": S(0.12, (200.4, 2.6, 8.5), (200, 1.7, 2), (200, 3.0, 10), (200, 1.7, 2)),
    "cu_tyler_shock": S(0.12, (198.6, 2.6, 6.2), (199.2, 2.3, 2.6), (198.8, 2.55, 5.6), (199.2, 2.3, 2.6), fov=52),
    "day_lot": S(0.15, (-5.0, 2.0, ME_Z - 6), (OPPX, 2, ME_Z), (-4.5, 2.4, ME_Z - 2), (OPPX, 2, ME_Z)),
    "cu_me_day": S(0.15, (-2.6, 2.6, ME_Z + 0.4), (-5.5, 2.3, ME_Z), (-2.9, 2.55, ME_Z + 0.3), (-5.5, 2.3, ME_Z), fov=52),
    "bed_258": S(0.95, (-299.6, 2.4, 2.0), (-302.5, 1.8, -1.6), (-299.0, 2.6, 3.0), (-302.5, 1.8, -1.6)),
    "win_final": dict(N=1.0, fov=60, cam=lambda u: (lerp((-7.4, 6.0, ME_Z - 0.6), (-7.4, 5.8, ME_Z), ease(u)), lerp((OPPX, 4.0, ME_Z), (OPPX, 3.2, ME_Z), ease(u)))),
    "cu_fig2": S(1.0, (5.6, 2.45, ME_Z + 0.1), (FIG[0], 2.4, ME_Z), (6.1, 2.42, ME_Z + 0.05), (FIG[0], 2.4, ME_Z), fov=50),
}
BEFORE_3AM = ("aerial_dark", "street_dark", "bed_259", "bed_258", "win_final", "cu_fig2")

def scene_state(name, u, t, ts):
    sc = SC[name]; N = sc["N"]; m = Mesh(); glows = []; static = STATIC
    I = LAMP_BASE.copy() + 0.05 * np.sin(t * 2.3 + np.arange(NL)); I[OPP] = 0
    if name in BEFORE_3AM: I[:] = 0
    if name == "lamps_on": I = np.where(u > 0.35 + WAVE * 0.5, I, 0)
    if name == "bed_click": I[ME] = 1.0 if u > 0.12 else 0
    if name.startswith(("school", "cu_tyler", "cu_me_school", "day_lot", "cu_me_day")): I[:] = 0
    if name in ("day_lot", "cu_me_day"): static = STATIC_LOT
    bedroom = name.startswith("bed") or name in ("cu_bed", "cu_bed2")
    if bedroom:
        add_char(m, (-302.5, 0, -1.9), 0.25, ME_STY, pose="sit", sit_h=1.05, t=t, look=(0.7, 0.3),
                 expr={"bed_259": "neutral", "bed_click": "shock", "cu_bed": "scared", "cu_bed2": "shock", "bed_301": "scared", "bed_258": "sad"}[name])
        glows.append((np.array([-301.6, 3.6, -4.7]), I[ME], 2.2))
    elif name in ("school", "school2", "cu_tyler_sad", "cu_me_school", "cu_tyler_shock"):
        tex = {"school": "sad", "cu_tyler_sad": "sad", "cu_me_school": "neutral", "school2": "neutral", "cu_tyler_shock": "shock"}[name]
        mex = {"school": "neutral", "cu_me_school": "confused", "school2": "scared", "cu_tyler_shock": "scared", "cu_tyler_sad": "neutral"}[name]
        add_char(m, (199.2, 0, 2.6), 0.45, TYLER, expr=tex, t=t, look=(0.6, -0.2))
        add_char(m, (201.0, 0, 2.6), -0.45, ME_STY, expr=mex, t=t, look=(-0.6, 0))
        for i, (x, z) in enumerate(((194, -3), (207, -4))): add_char(m, (x, 0, z), 0.4 - i * 0.8, KIDS[i], expr="happy", t=t)
    elif name in ("opp_fig", "cu_fig", "opp_wave", "win_opp", "cu_fig2", "win_final"):
        show = not (name == "win_opp" and ts < 1.2)
        if show:
            add_char(m, FIG, -math.pi / 2, SHADOW, pose="wave" if name == "opp_wave" and u > 0.25 else "stand", phase=t * 6, expr="void", t=t)
    elif name == "cu_me_day":
        add_char(m, (-5.5, 0, ME_Z), math.pi / 2, ME_STY, expr="shock", t=t, look=(0, 0))
    if name == "win_final":  # one window lit in the empty house
        ob = m.new_obj(); tf = yaw_tf(-math.pi / 2, (OPPX, 0, ME_Z))
        add_box(m, tf, (-2.7, 7.0 * 0.42, 4.62), (1.7, 1.5, 0.06), (1, 0.8, 0.45), ob, 0, etype=2, ekey=NL - 1); I[NL - 1] = 0.9
        glows.append((tf((-2.7, 2.94, 4.8)), 0.8, 1.6))
    cam_p, cam_t = sc["cam"](u)
    fov = sc["fov"] * (1.1 - 0.1 * ease(ts / 0.35))
    if name in ("cu_fig", "cu_fig2", "cu_bed2"):
        cam_p = cam_p + np.array([math.sin(t * 31), math.sin(t * 27 + 1), 0]) * 0.015
    return Camera(cam_p, cam_t, fov), m.finalize(), I, glows, N, static

# ------------------------------------------------------------------ overlays
def font(c, size, fam="Inter Black"):
    c.select_font_face(fam, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)

def caption(c, word, age):
    sc = 1 + 0.18 * max(0, 1 - age / 0.08); size = 104 * sc; font(c, size); e = c.text_extents(word)
    if e.width > 960: size *= 960 / e.width; font(c, size); e = c.text_extents(word)
    x = W / 2 - e.width / 2 - e.x_bearing; y = 1240
    c.move_to(x, y); c.text_path(word); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(0.05, 0.04, 0.04); c.set_line_width(size * 0.2); c.stroke_preserve(); c.set_source_rgb(1.0, 0.86, 0.1); c.fill(); c.new_path()

def window_frame(c):
    c.set_source_rgb(0.08, 0.06, 0.05)
    c.rectangle(0, 0, W, 150); c.rectangle(0, H - 330, W, 330); c.rectangle(0, 0, 70, H); c.rectangle(W - 70, 0, 70, H); c.fill()
    c.rectangle(W / 2 - 18, 0, 36, H); c.rectangle(0, 880, W, 30); c.fill()
    for sx in (0, 1):
        c.move_to(sx * W, 0); c.curve_to(sx * W + (1 - 2 * sx) * 190, 500, sx * W + (1 - 2 * sx) * 120, 1100, sx * W + (1 - 2 * sx) * 220, H - 360)
        c.line_to(sx * W, H - 360); c.close_path(); c.set_source_rgba(0.25, 0.15, 0.22, 0.92); c.fill()

def big_clock(c, txt, a=1.0):
    c.save(); rx, ry, rw, rh = 190, 150, 700, 210
    c.rectangle(rx, ry, rw, rh); c.set_source_rgba(0.05, 0.0, 0.0, 0.85 * a); c.fill()
    font(c, 170, "DejaVu Sans Mono"); e = c.text_extents(txt)
    c.move_to(W / 2 - e.width / 2 - e.x_bearing, ry + rh / 2 + e.height / 2); c.text_path(txt)
    c.set_source_rgba(1, 0.1, 0.08, 0.35 * a); c.set_line_width(26); c.stroke_preserve(); c.set_source_rgba(1, 0.2, 0.15, a); c.fill(); c.restore()

def load_tl():
    d = json.load(open(os.path.join(WORK, "timeline.json"))); tl = d["tl"]; shots = []
    for e in tl:
        v = shots[-1]["var"] + 1 if shots and shots[-1]["scene"] == e["scene"] else 0
        shots.append(dict(scene=e["scene"], t0=e["t0"], t1=e["t1"], var=v, text=e["text"]))
    for i, s in enumerate(shots): s["end"] = shots[i + 1]["t0"] if i + 1 < len(shots) else d["total"]
    shots[0]["t0"] = 0; words = []
    for e in tl:
        ws = e["text"].split(); wt = [len(w) + 2 for w in ws]; tot = sum(wt); t = e["t0"]
        for w_, k in zip(ws, wt):
            d_ = (e["t1"] - e["t0"]) * k / tot; words.append((t, t + d_, w_.strip(",.").lower())); t += d_
    return d["total"], tl, shots, words

def frame_at(t, shots, words, tl):
    sh = next((s for s in shots if s["t0"] <= t < s["end"]), shots[-1])
    u = (t - sh["t0"]) / max(0.01, sh["end"] - sh["t0"])
    if sh["var"] % 2: u = 1 - u
    cam, dyn, I, glows, N, static = scene_state(sh["scene"], u, t, t - sh["t0"])
    img = render(static, dyn, cam, N, I, LAMP_POS, glows, occ=OCC)
    surf = cairo.ImageSurface.create_for_data(img, cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    if sh["scene"] in ("win_opp", "win_final"): window_frame(c)
    if sh["scene"] in CLOCK: big_clock(c, CLOCK[sh["scene"]], min(1, (t - sh["t0"]) / 0.15))
    if sh["scene"] in ("cu_fig", "cu_fig2", "opp_wave"):  # red pulse vignette
        a = 0.25 + 0.15 * math.sin(t * 6)
        g = cairo.RadialGradient(W / 2, H / 2, H * 0.25, W / 2, H / 2, H * 0.75); g.add_color_stop_rgba(0, 0.6, 0, 0, 0); g.add_color_stop_rgba(1, 0.6, 0, 0, a)
        c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.8); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.4)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    cw = next((w for w in words if w[0] <= t < w[1]), None)
    if cw: caption(c, cw[2], t - cw[0])
    surf.flush(); return img

def main():
    if "--audio" in sys.argv: build_audio(); return
    total, tl, shots, words = load_tl()
    if "--sheet" in sys.argv:
        out = sys.argv[sys.argv.index("--sheet") + 1]; th = []
        for s in shots: th.append(cv2.resize(frame_at((s["t0"] + s["end"]) / 2, shots, words, tl)[:, :, :3], (216, 384)))
        while len(th) % 9: th.append(np.zeros_like(th[0]))
        cv2.imwrite(out, np.vstack([np.hstack(th[i:i + 9]) for i in range(0, len(th), 9)])); print("shots", len(shots), "dur", round(total, 1)); return
    out = sys.argv[1]; k, n = 0, 1
    if "--part" in sys.argv: i = sys.argv.index("--part"); k, n = int(sys.argv[i + 1]), int(sys.argv[i + 2])
    nfr = int(total * FPS); a, b = nfr * k // n, nfr * (k + 1) // n
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): ff.stdin.write(frame_at(fi / FPS, shots, words, tl).tobytes())
    ff.stdin.close(); ff.wait(); print("done", out, a, b)

if __name__ == "__main__":
    main()
