"""Storytime ep1: "The Lamp on My Roof" — narrated story over a blocky 3D town.
usage: SCR=<scratch> python3 lamps.py --audio            (narration + timeline, run first)
       SCR=<scratch> python3 lamps.py --sheet out.png
       SCR=<scratch> python3 lamps.py out.mp4 --part k n
"""
import math, os, sys, json, subprocess
import numpy as np, cairo, cv2, soundfile as sf
from world3d import Mesh, Camera, render, add_box, add_gable, add_char, add_truck, yaw_tf, W, H

FPS = 30; SR = 24000
SCR = os.environ.get("SCR", "/tmp"); WORK = os.path.join(SCR, "lamps3_work"); os.makedirs(WORK, exist_ok=True)

# ------------------------------------------------------------------ script: (scene, sentence)
SCRIPT = [
    ("aerial_dusk", "Okay so, in my town, every single house has a magic lamp on the roof!"),
    ("street", "If someone inside loves somebody, boom, it glows!"),
    ("rich", "The more love, the brighter it gets!"),
    ("rich", "The mayor's house is so bright you can see it from space. Probably."),
    ("myhouse", "And then there's my house. Yeah."),
    ("roofup", "Dark! Zero! Nothing! My whole entire life!"),
    ("kids", "Kids at school literally call me Blackout Boy!"),
    ("cu_me_sad", "Even the lunch lady looks at me weird!"),
    ("window", "Every night, I count the lights from my window!"),
    ("window", "Three hundred and eleven glowing!"),
    ("topdown", "And one dark one. Mine!"),
    ("truck_in", "Then one day, a moving truck pulls up right next door!"),
    ("june_in", "And out jumps this girl. June!"),
    ("june_roof", "And guess what? Her lamp was almost dark too!"),
    ("bench", "At lunch, she sat right next to me. On purpose!"),
    ("cu_me_shock", "Nobody ever sits next to me!"),
    ("cu_june", "She didn't ask about my roof. She asked if I liked pancakes."),
    ("cu_me_confused", "Who even asks that?!"),
    ("walk", "After that, we walked home together every single day!"),
    ("flick1", "Then one night, I looked up, and my lamp flickered!"),
    ("bedroom", "I almost fell out of bed!"),
    ("flick2", "The next night, it flickered again. Way longer!"),
    ("june_bright", "And next door, June's lamp was getting brighter too."),
    ("aerial_night", "And that's when I figured it out!"),
    ("aerial_night", "The lamp doesn't care how many people love you!"),
    ("two_glow", "It counts how many people YOU love!"),
    ("cu_me_smile", "And I loved someone. For the first time ever."),
    ("truck_load", "But then, June's dad got a new job. In another city."),
    ("truck_out", "The truck came back on Sunday."),
    ("cu_me_sad2", "I didn't even say goodbye."),
    ("roof_wait", "That night, I just stared at my roof, waiting for it to go dark again."),
    ("roof_wait", "But it didn't."),
    ("aerial_end", "It stayed on!"),
    ("porch", "A week later, a box shows up on my porch!"),
    ("porch_close", "Inside was a tiny lamp, and a note."),
    ("porch_close", "So you can see mine too."),
    ("outro", "But here's the craziest part. June's old house is totally empty."),
    ("outro", "And last night, its lamp turned back on!"),
    ("bed_final", "Follow for part two!"),
]
VOICE, SPEED, GAP = "am_puck", 1.42, 0.08
PITCH = 1.3

def build_audio():
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(SCR, "kokoro/kokoro-v1.0.onnx"), os.path.join(SCR, "kokoro/voices-v1.0.bin"))
    t = 0.6; tl = []; segs = []
    for i, (sc, text) in enumerate(SCRIPT):
        a, _ = k.create(text, voice=VOICE, speed=SPEED, lang="en-us"); a = np.asarray(a, np.float32)
        a = kidify(a)
        nz = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, nz[0] - 400): nz[-1] + 900]
        d = len(a) / SR; tl.append(dict(scene=sc, text=text, t0=t, t1=t + d)); segs.append((t, a))
        t += d + GAP + (0.12 if text.endswith((".", "?")) and i + 1 < len(SCRIPT) and SCRIPT[i + 1][0] != sc else 0)
    total = t + 1.2; n = int(total * SR); voice = np.zeros(n, np.float32)
    for t0, a in segs: s0 = int(t0 * SR); voice[s0:s0 + len(a)] += a
    mus = music(total, tl)
    sfx = np.zeros(n, np.float32); rng = np.random.default_rng(5)
    for e in tl[1:]:  # whoosh on every cut
        s0 = int((e["t0"] - 0.18) * SR); L = int(0.32 * SR); tt = np.arange(L) / SR
        nse = rng.standard_normal(L).astype(np.float32); nse = np.convolve(nse, np.ones(9) / 9, "same")
        env = np.sin(np.pi * tt / tt[-1]) ** 2
        if s0 > 0: sfx[s0:s0 + L] += 0.10 * env * nse
    for e in tl:  # sparkle when a lamp flickers / turns on
        if any(w in e["text"] for w in ("flickered", "turned back on", "tiny lamp")):
            s0 = int((e["t1"] - 0.35) * SR)
            for j, fq in enumerate((1568, 2093, 2637)):
                L = int(0.5 * SR); tt = np.arange(L) / SR; ss = s0 + int(j * 0.06 * SR)
                sfx[ss:ss + L] += 0.06 * np.exp(-tt * 7) * np.sin(2 * np.pi * fq * tt)
    mix = voice / max(1e-6, np.abs(voice).max()) * 0.95 + mus * 0.7 + sfx
    mix = mix / max(1, np.abs(mix).max() / 0.95)
    sf.write(os.path.join(WORK, "audio.wav"), mix, SR)
    json.dump(dict(total=total, tl=tl), open(os.path.join(WORK, "timeline.json"), "w"), indent=1)
    print("duration", round(total, 2))

def kidify(a):
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", f"rubberband=pitch={PITCH}:formant=shifted,highpass=f=130,equalizer=f=3000:t=q:w=1.2:g=5,acompressor=threshold=0.08:ratio=6:attack=3:release=60:makeup=3,alimiter=limit=0.95", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"],
                       input=a.astype(np.float32).tobytes(), capture_output=True)
    return np.frombuffer(p.stdout, np.float32).copy()

def music(total, tl):
    n = int(total * SR); out = np.zeros(n, np.float32); f = lambda m: 440 * 2 ** ((m - 69) / 12)
    prog = [[60, 64, 67, 71], [55, 59, 62, 67], [57, 60, 64, 69], [53, 57, 60, 65]]  # Cmaj7 G Am F
    beat = 0.25
    sad0 = next(e["t0"] for e in tl if e["scene"] == "truck_load"); sad1 = next(e["t0"] for e in tl if e["scene"] == "porch")
    for b in range(int(total / beat)):
        tb = b * beat; sad = sad0 <= tb < sad1
        if sad and b % 2: continue
        ch = prog[(b // 16) % 4]; m = ch[[0, 1, 2, 3, 2, 1, 2, 3][b % 8]] + 12
        s0 = int(b * beat * SR); L = min(n - s0, int(1.6 * SR))
        if L <= 0: break
        tt = np.arange(L) / SR; env = np.exp(-tt * 2.6) * np.minimum(1, tt / 0.005)
        out[s0:s0 + L] += 0.045 * env * (np.sin(2 * np.pi * f(m) * tt) + 0.25 * np.sin(4 * np.pi * f(m) * tt))
        if not sad and b % 2 == 0:  # soft kick + shaker
            Lk = min(n - s0, int(0.18 * SR)); tk = np.arange(Lk) / SR
            out[s0:s0 + Lk] += 0.09 * np.exp(-tk * 22) * np.sin(2 * np.pi * (55 + 90 * np.exp(-tk * 30)) * tk)
        if b % 16 == 0:
            L2 = min(n - s0, int(4 * SR)); t2 = np.arange(L2) / SR
            out[s0:s0 + L2] += 0.04 * np.exp(-t2 * 0.8) * np.sin(2 * np.pi * f(ch[0] - 12) * t2)
    fade = np.minimum(1, np.arange(n) / SR / 1.5) * np.minimum(1, (total - np.arange(n) / SR) / 2.0)
    return out * fade

# ------------------------------------------------------------------ town
ROAD_HALF, SIDE = 4.0, 6.6
WALLS = [(0.96, 0.86, 0.70), (0.84, 0.90, 0.96), (0.96, 0.76, 0.70), (0.80, 0.90, 0.74), (0.98, 0.92, 0.62), (0.86, 0.79, 0.92), (0.92, 0.64, 0.48)]
ROOFS = [(0.62, 0.22, 0.20), (0.26, 0.32, 0.48), (0.36, 0.30, 0.28), (0.22, 0.46, 0.42), (0.55, 0.35, 0.2)]
HOUSES = []  # dict(id, x, z, side, lamp_pos)
ME_Z, JUNE_Z, RICH_Z = 38.0, 51.0, 12.0
ME, JUNE, RICH = 0, 1, 2

def build_town():
    m = Mesh(); rng = np.random.default_rng(3)
    def house(hid, x, z, yaw, w=9, d=9, h=None, wall=None, roof=None, lamp_s=0.9):
        ob = m.new_obj(); tf = yaw_tf(yaw, (x, 0, z)); h = h or rng.uniform(5.5, 7.5); rh = 3.2 if w < 12 else 4.2
        wall = wall or WALLS[rng.integers(len(WALLS))]; roof = roof or ROOFS[rng.integers(len(ROOFS))]
        add_box(m, tf, (0, h / 2, 0), (w, h, d), wall, ob, 0)
        add_box(m, tf, (0, 1.25, d / 2 + 0.06), (1.5, 2.5, 0.14), (0.45, 0.28, 0.18), ob, 1)
        add_box(m, tf, (0, 0.12, d / 2 + 0.9), (2.6, 0.24, 1.6), (0.75, 0.72, 0.68), ob, 1)
        rows = [h * 0.42] if h < 9 else [h * 0.28, h * 0.68]
        for wy in rows:
            for wx in (-w * 0.3, w * 0.3):
                add_box(m, tf, (wx, wy, d / 2 + 0.05), (1.7, 1.5, 0.12), (0.62, 0.80, 0.95), ob, 2, etype=1 if rng.random() < 0.75 else 0)
            for sx in (-1, 1): add_box(m, tf, (sx * (w / 2 + 0.05), wy, 0), (0.12, 1.5, 1.7), (0.62, 0.80, 0.95), ob, 2, etype=1 if rng.random() < 0.6 else 0)
        add_gable(m, tf, w, d, h, rh, roof, ob, 3)
        if rng.random() < 0.5: add_box(m, tf, (w * 0.28, h + rh * 0.7, -d * 0.2), (0.9, 2.2, 0.9), (0.55, 0.32, 0.28), ob, 4)
        lp = tf((0, h + rh + 1.0 + lamp_s / 2, 0))
        add_box(m, tf, (0, h + rh + 0.5, 0), (0.28, 1.0, 0.28), (0.18, 0.18, 0.2), ob, 5)
        add_box(m, tf, (0, h + rh + 1.0 + lamp_s / 2, 0), (lamp_s, lamp_s, lamp_s), (0.3, 0.3, 0.35), ob, 6, etype=2, ekey=hid)
        add_box(m, tf, (0, h + rh + 1.08 + lamp_s, 0), (lamp_s + 0.25, 0.16, lamp_s + 0.25), (0.15, 0.15, 0.17), ob, 7)
        HOUSES.append(dict(id=hid, x=x, z=z, lamp=lp, h=h + rh, box=(x - d / 2, 0, z - w / 2, x + d / 2, h, z + w / 2)))
    def tree(x, z):
        ob = m.new_obj(); tf = yaw_tf(0, (x, 0, z)); s = rng.uniform(0.85, 1.2)
        add_box(m, tf, (0, 1.1 * s, 0), (0.6, 2.2 * s, 0.6), (0.45, 0.3, 0.2), ob, 0)
        add_box(m, tf, (0, 3.0 * s, 0), (3.0 * s, 2.2 * s, 3.0 * s), (0.30, 0.58, 0.28), ob, 1)
        add_box(m, tf, (0, 4.6 * s, 0), (2.0 * s, 1.5 * s, 2.0 * s), (0.36, 0.66, 0.32), ob, 2)
    hid = 3
    for row, X in enumerate((12.5, 33.0, 54.0)):
        for side in (-1, 1):
            for k in range(-4, 24):
                z = k * 13.0
                if row == 0 and side == -1 and z == ME_Z + 1: house(ME, -X, ME_Z, math.pi / 2, wall=(0.62, 0.68, 0.76), roof=(0.25, 0.27, 0.33), h=6.6); continue
                if row == 0 and side == -1 and z == JUNE_Z + 1: house(JUNE, -X, JUNE_Z, math.pi / 2, wall=(0.98, 0.88, 0.68), roof=(0.62, 0.22, 0.2), h=6.2); continue
                if row == 0 and side == 1 and abs(z - RICH_Z) < 1:
                    house(RICH, X + 2, RICH_Z, -math.pi / 2, w=15, d=12, h=11, wall=(0.97, 0.95, 0.9), roof=(0.2, 0.24, 0.34), lamp_s=1.5); continue
                if row == 0 and side == 1 and abs(z - RICH_Z) < 14: continue
                house(hid, side * X, z, -side * math.pi / 2); hid += 1
                if row == 0 and rng.random() < 0.7 and not (side == -1 and 25 < z + 6.5 < 64): tree(side * 8.6, z + 6.5)
    # flat: road, sidewalks, centre dashes, front paths
    for k in range(-6, 32):
        z0, z1 = k * 10.0, k * 10.0 + 10
        m.flat([(-ROAD_HALF, 0.01, z0), (ROAD_HALF, 0.01, z0), (ROAD_HALF, 0.01, z1), (-ROAD_HALF, 0.01, z1)], (0.27, 0.27, 0.30))
        for sx in (-1, 1):
            a, b = sorted((sx * ROAD_HALF, sx * SIDE))
            m.flat([(a, 0.02, z0), (b, 0.02, z0), (b, 0.02, z1), (a, 0.02, z1)], (0.80, 0.79, 0.76))
        m.flat([(-0.12, 0.03, z0 + 2), (0.12, 0.03, z0 + 2), (0.12, 0.03, z0 + 6), (-0.12, 0.03, z0 + 6)], (0.97, 0.85, 0.35))
    # school set (far away at x=200)
    ob = m.new_obj(); tf = yaw_tf(0, (200, 0, -14))
    add_box(m, tf, (0, 5, 0), (34, 10, 12), (0.72, 0.36, 0.30), ob, 0)
    for wy in (2.6, 6.6):
        for wx in range(-14, 15, 4):
            if wx == 0 and wy < 4: continue
            add_box(m, tf, (wx, wy, 6.05), (2.2, 1.8, 0.12), (0.62, 0.80, 0.95), ob, 1)
    add_box(m, tf, (0, 1.6, 6.06), (3.2, 3.2, 0.14), (0.3, 0.42, 0.62), ob, 1)
    add_box(m, tf, (0, 10.6, 0), (36, 1.2, 13), (0.45, 0.45, 0.48), ob, 2)
    m.flat([(186, 0.02, -8), (214, 0.02, -8), (214, 0.02, 12), (186, 0.02, 12)], (0.78, 0.76, 0.72))
    ob = m.new_obj(); tf = yaw_tf(0, (200, 0, 0))
    add_box(m, tf, (0, 0.5, 0), (3.6, 0.15, 1.0), (0.62, 0.42, 0.26), ob, 1)
    add_box(m, tf, (0, 0.95, -0.45), (3.6, 0.8, 0.12), (0.62, 0.42, 0.26), ob, 2)
    for sx in (-1.6, 1.6): add_box(m, tf, (sx, 0.22, 0), (0.15, 0.45, 0.9), (0.2, 0.2, 0.22), ob, 0)
    for x, z in ((190, 4), (210, 5), (186, -2), (214, -3)): tree(x, z)
    # bedroom set at x=-300
    ob = m.new_obj(); tf = yaw_tf(0, (-300, 0, 0))
    add_box(m, tf, (0, -0.1, 0), (10, 0.2, 10), (0.55, 0.38, 0.25), ob, 0)
    ob = m.new_obj(); add_box(m, tf, (0, 3.5, -5), (10, 7, 0.2), (0.20, 0.26, 0.42), ob, 0)
    add_box(m, tf, (-1.6, 3.6, -4.88), (2.6, 2.2, 0.06), (0.1, 0.12, 0.25), ob, 1, etype=2, ekey=0)
    add_box(m, tf, (-1.6, 3.6, -4.84), (0.12, 2.2, 0.06), (0.15, 0.1, 0.08), ob, 2)
    add_box(m, tf, (-1.6, 3.6, -4.84), (2.6, 0.12, 0.06), (0.15, 0.1, 0.08), ob, 2)
    add_box(m, tf, (2.6, 3.8, -4.86), (1.2, 1.5, 0.05), (0.85, 0.55, 0.3), ob, 2)
    ob = m.new_obj(); add_box(m, tf, (-5, 3.5, 0), (0.2, 7, 10), (0.22, 0.28, 0.45), ob, 0)
    ob = m.new_obj(); add_box(m, tf, (5, 3.5, 0), (0.2, 7, 10), (0.22, 0.28, 0.45), ob, 0)
    ob = m.new_obj(); add_box(m, tf, (-2.5, 0.35, -1.6), (3.2, 0.7, 5.2), (0.42, 0.28, 0.2), ob, 0)
    add_box(m, tf, (-2.5, 0.8, -1.2), (3.3, 0.25, 4.4), (0.25, 0.42, 0.75), ob, 1)
    add_box(m, tf, (-2.5, 0.9, -3.7), (2.2, 0.3, 0.9), (0.95, 0.95, 0.95), ob, 2)
    ob = m.new_obj(); add_box(m, tf, (-0.2, 0.55, -3.7), (1.1, 1.1, 1.1), (0.5, 0.33, 0.22), ob, 0)
    add_box(m, tf, (-0.2, 1.3, -3.7), (0.8, 0.4, 0.35), (0.08, 0.08, 0.09), ob, 1)
    for k in range(6):  # back-yard trees behind left row for skyline
        tree(-22 + k * 0.0, 20 + k * 13)
    return m.finalize()

STATIC = build_town()
NL = max(h["id"] for h in HOUSES) + 2
LAMP_POS = np.zeros((NL, 3)); LAMP_BASE = np.zeros(NL)
_r = np.random.default_rng(11)
for hh in HOUSES: LAMP_POS[hh["id"]] = hh["lamp"]; LAMP_BASE[hh["id"]] = _r.uniform(0.55, 1.05)
LAMP_BASE[RICH] = 1.25; LAMP_BASE[ME] = 0.0
OCC = np.array([h_["box"] for h_ in HOUSES])

ME_STY = dict(skin=(0.98, 0.84, 0.73), hair=(0.42, 0.27, 0.15), shirt=(0.22, 0.32, 0.58), pants=(0.16, 0.16, 0.22))
JUNE_STY = dict(skin=(0.98, 0.85, 0.74), hair=(0.86, 0.45, 0.20), shirt=(1.0, 0.78, 0.25), pants=(0.36, 0.46, 0.72), long=True)
KIDS = [dict(skin=(0.95, 0.80, 0.66), hair=(0.3, 0.2, 0.1), shirt=(0.85, 0.25, 0.25), pants=(0.2, 0.2, 0.3)),
        dict(skin=(0.55, 0.38, 0.27), hair=(0.08, 0.06, 0.05), shirt=(0.25, 0.65, 0.4), pants=(0.3, 0.3, 0.35)),
        dict(skin=(0.9, 0.74, 0.6), hair=(0.9, 0.8, 0.45), shirt=(0.55, 0.35, 0.75), pants=(0.25, 0.25, 0.3))]

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, u): return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * u
def face(frm, to): return math.atan2(to[0] - frm[0], to[1] - frm[1])

# ------------------------------------------------------------------ scenes
# each: N, cam(u) -> (pos, tgt), actors(m, u, t), lamps(I, u, t)
def flick(t, times, dur=0.16):
    return max([1.0 if 0 <= t - s < dur else 0.0 for s in times] + [0.0])

def S(N, p0, t0, p1, t1, fov=58):
    return dict(N=N, cam=lambda u: (lerp(p0, p1, ease(u)), lerp(t0, t1, ease(u))), fov=fov)

MEX = -12.5
SC = {
    "aerial_dusk": S(0.55, (34, 46, -40), (0, 4, 55), (24, 40, -5), (-4, 4, 85)),
    "street": S(0.6, (1.5, 5, -22), (0, 5.5, 40), (1.0, 5, 6), (0, 6, 70)),
    "rich": S(0.6, (2, 4, -2), (15, 9, 13), (-1, 6, 3), (15, 10, 12)),
    "myhouse": S(0.62, (1.5, 3.4, 27), (-8, 4.0, 38), (0.5, 3.0, 30), (-8.5, 4.5, 38)),
    "kids": S(0.15, (200, 3.2, 13), (200, 1.6, 2), (200.5, 2.6, 10), (200, 1.6, 2)),
    "roofup": S(0.65, (-2.5, 1.3, 41.5), (MEX, 11, 38), (-3.0, 1.4, 40.5), (MEX, 12.5, 38)),
    "window": S(1.0, (-7.4, 6.2, 37), (6, 2, 90), (-7.4, 6.2, 37), (8, 3, 105), fov=62),
    "topdown": S(1.0, (MEX + 24, 46, 30), (MEX, 4, 40), (MEX + 11, 24, 34), (MEX, 8, 39)),
    "truck_in": S(0.3, (5, 3.5, 34), (-2, 2, 55), (4, 3.2, 38), (-3, 2, 52)),
    "june_in": S(0.3, (1.5, 2.8, 42), (-4, 1.8, 50), (1.0, 2.6, 44), (-5, 1.8, 50)),
    "june_roof": S(0.55, (-3, 3, 44), (MEX, 11, 51), (-3.5, 3.5, 45), (MEX, 12.5, 51)),
    "bench": S(0.1, (200, 2.6, 9), (200, 1.5, 0), (200, 2.3, 7), (200, 1.5, 0)),
    "bench_close": S(0.1, (199.2, 2.3, 4.0), (200.3, 1.9, 0), (199.4, 2.3, 3.4), (200.2, 1.9, 0)),
    "walk": dict(N=0.58, fov=58, cam=None),
    "flick1": S(1.0, (-1, 4, 31), (MEX, 10.5, 38), (-1.5, 4.5, 32.5), (MEX, 11, 38)),
    "flick2": S(1.0, (0, 5, 30), (MEX, 11, 38), (-1, 5.5, 31.5), (MEX, 11, 38)),
    "june_bright": S(1.0, (2, 7, 30), (MEX, 10, 46), (2, 7.5, 33), (MEX, 10.5, 46)),
    "aerial_night": S(1.0, (30, 38, 0), (-8, 4, 50), (26, 32, 22), (-10, 4, 52)),
    "two_glow": S(1.0, (1.5, 4.2, 37.5), (MEX, 7.5, 46.5), (0.8, 4.4, 39.0), (MEX, 8.5, 46.5)),
    "truck_load": S(0.35, (2.5, 2.8, 42), (-4, 1.8, 49), (2, 2.6, 43.5), (-4.5, 1.8, 49)),
    "truck_out": S(0.4, (-4.5, 2.6, 36), (-2, 2.2, 70), (-4.3, 2.8, 38), (-1, 2.2, 90)),
    "alone": S(0.62, (-2.3, 2.3, 49.5), (-5.5, 1.9, 44), (-2.9, 2.2, 48), (-5.5, 1.9, 44)),
    "roof_wait": S(1.0, (-0.5, 4.5, 30), (MEX, 11, 38), (-1.5, 4.0, 33), (MEX, 11.5, 38)),
    "aerial_end": S(1.0, (14, 22, 20), (MEX, 8, 38), (30, 42, 5), (-6, 4, 55)),
    "porch": S(0.25, (-4, 2.8, 35), (-7.4, 0.6, 39.3), (-4.6, 2.4, 36.2), (-7.4, 0.6, 39.3)),
    "porch_close": S(0.85, (-5.4, 1.8, 38.0), (-7.4, 0.9, 39.4), (-5.8, 1.6, 38.6), (-7.4, 0.95, 39.4)),
    "outro": S(1.0, (6, 14, 36), (MEX, 8, 52), (-1, 8, 45), (MEX, 10, 51)),
    "cu_me_sad": S(0.15, (200.7, 2.65, 3.5), (197.6, 2.3, 3.0), (200.3, 2.6, 3.4), (197.6, 2.3, 3.0), fov=52),
    "cu_me_shock": S(0.1, (200.3, 2.15, 2.8), (199.3, 1.85, 0.1), (200.15, 2.1, 2.45), (199.3, 1.85, 0.1), fov=52),
    "cu_me_confused": S(0.1, (199.75, 2.15, 2.95), (199.3, 1.85, 0.1), (199.65, 2.1, 2.6), (199.3, 1.85, 0.1), fov=52),
    "cu_june": S(0.1, (199.5, 2.15, 2.65), (200.75, 1.85, 0.1), (199.65, 2.1, 2.3), (200.75, 1.85, 0.1), fov=52),
    "cu_me_smile": S(1.0, (-7.95, 2.7, 44.8), (-5.0, 2.3, 44.0), (-7.6, 2.65, 44.7), (-5.0, 2.3, 44.0), fov=52),
    "cu_me_sad2": S(0.62, (-4.0, 2.65, 46.7), (-5.5, 2.3, 44.0), (-4.15, 2.6, 46.4), (-5.5, 2.3, 44.0), fov=52),
    "bedroom": S(0.85, (-299.0, 2.6, 3.0), (-302.5, 1.8, -1.6), (-299.6, 2.4, 2.0), (-302.5, 1.8, -1.6)),
    "bed_final": S(0.85, (-301.75, 2.75, 1.0), (-302.5, 2.3, -1.9), (-301.9, 2.7, 0.65), (-302.5, 2.3, -1.9), fov=52),
    "outro2": S(1.0, (20, 30, 10), (-6, 6, 50), (45, 75, -30), (-6, 0, 60)),
}

def walk_pos(u): return np.array([-5.0, 0, 8 + 26 * u])

def scene_state(name, u, t, ts, var=0, text=""):
    """returns cam, dynamic mesh, lamp intensities, extra glows, overlays"""
    sc = SC[name]; N = sc["N"]; m = Mesh(); glows = []
    I = LAMP_BASE.copy()
    I += 0.05 * np.sin(t * 2.3 + np.arange(len(I)))
    I[ME] = 0.0; I[JUNE] = 0.0
    junef = 0.12 + 0.12 * flick(t % 1.7, [0.2, 0.9], 0.2)
    order = list(SC)
    pos_ = order.index(name)
    if pos_ >= order.index("june_roof") and name not in ("bench", "bench_close", "kids"): I[JUNE] = junef
    if name == "flick1": I[ME] = 0.9 * flick(u, [0.82], 0.07) if var == 0 else 0.6 * flick(u, [0.15, 0.22], 0.05)
    if name == "flick2": I[ME] = 0.85 * flick(u, [0.25, 0.32, 0.55, 0.62, 0.8], 0.05)
    if name == "june_bright": I[ME] = 0.35 + 0.15 * math.sin(t * 5); I[JUNE] = 0.15 + 0.6 * ease(u)
    if pos_ >= order.index("aerial_night") and name not in ("bench", "bench_close", "kids"):
        I[ME] = 0.85 + 0.08 * math.sin(t * 1.7); I[JUNE] = 0.8
    if name == "truck_out": I[JUNE] = 0.8 * (1 - ease((u - 0.4) / 0.4))
    if pos_ > order.index("truck_out"): I[JUNE] = 0.0
    if name == "roof_wait": I[ME] = 0.85 if u < 0.45 else (0.85 - 0.5 * flick(u, [0.5], 0.04) + 0.25 * ease((u - 0.6) / 0.3))
    if name in ("aerial_end", "porch", "porch_close", "outro", "outro2"): I[ME] = 1.1
    if name == "outro": I[JUNE] = 0.0 if var == 0 else (0.9 * flick(u, [0.35, 0.45], 0.05) + (1.0 if u > 0.6 else 0))
    if name == "outro2": I[JUNE] = 1.0
    if name == "bedroom": I[ME] = 0.9 * flick(u, [0.08, 0.14, 0.5, 0.58], 0.05)
    if name == "bed_final": I[ME] = 0.6 + 0.4 * flick(u, [0.2, 0.3, 0.6], 0.06)
    if name in ("bedroom", "bed_final"): glows.append((np.array([-301.6, 3.6, -4.7]), I[ME], 2.2))
    # actors
    if name == "myhouse":
        add_char(m, (-6.4, 0, 37.5), face((-6.4, 37.5), (1.5, 27)), ME_STY, expr="neutral", t=t)
    elif name == "cu_me_sad":
        add_char(m, (197.6, 0, 3.0), math.pi / 2, ME_STY, expr="sad", t=t, look=(0.6, -0.4))
        add_char(m, (202.6, 0, 3.6), -math.pi / 2, KIDS[1], expr="happy", t=t)
    elif name in ("cu_me_shock", "cu_me_confused", "cu_june"):
        ex = {"cu_me_shock": "shock", "cu_me_confused": "confused", "cu_june": "neutral"}[name]
        add_char(m, (199.3, 0, 0.1), 0.35, ME_STY, pose="sit", expr=ex, t=t, look=(-0.8, 0) if name != "cu_june" else (-0.9, 0))
        add_char(m, (200.75, 0, 0.1), -0.45, JUNE_STY, pose="sit", expr="happy", t=t, look=(0.6, 0))
    elif name == "cu_me_smile":
        add_char(m, (-5.0, 0, 44.0), -math.pi / 2 + 0.25, ME_STY, expr="smile", t=t, look=(0.3, 0.6))
        add_char(m, (-5.2, 0, 45.4), -math.pi / 2 + 0.25, JUNE_STY, expr="happy", t=t)
    elif name == "cu_me_sad2":
        add_char(m, (-5.5, 0, 44), face((-5.5, 44), (-4.4, 46.0)), ME_STY, expr="sad", t=t, look=(0, -0.6))
    elif name in ("bedroom", "bed_final"):
        add_char(m, (-302.5, 0, -1.9), 0.25, ME_STY, pose="sit", sit_h=1.05, expr="shock" if (name == "bed_final" or u > 0.15) else "neutral", t=t, look=(0.7, 0.3))
    elif name == "kids":
        add_char(m, (197.6, 0, 3.0), math.pi / 2, ME_STY, expr="sad", t=t)
        for i, (x, z) in enumerate(((201.4, 2.2), (202.6, 3.6), (202.9, 1.2))):
            add_char(m, (x, 0, z), -math.pi / 2 + (i - 1) * 0.2, KIDS[i], pose="point" if i == 0 else "stand", expr="happy", t=t)
    elif name == "roofup":
        add_char(m, (-7.0, 0, 36.2), -math.pi / 2 + 0.2, ME_STY, t=t)
    elif name == "truck_in":
        add_truck(m, (-2, 0, 51 + 60 * (1 - ease(min(1, u / 0.85)))), math.pi, lights=0)
    elif name == "june_in":
        add_truck(m, (-2, 0, 53), math.pi)
        x = -0.8 - 4.8 * ease(min(1, u / 0.75)); wk = u < 0.75
        add_char(m, (x, 0, 49.5), -math.pi / 2 if wk else -2.3, JUNE_STY, pose="walk" if wk else "wave", phase=t * 9, expr="happy", t=t)
    elif name == "june_roof":
        add_truck(m, (-2, 0, 53), math.pi); add_char(m, (-6.2, 0, 50.5), -math.pi / 2, JUNE_STY, t=t)
    elif name == "bench":
        add_char(m, (199.3, 0, 0.1), 0, ME_STY, pose="sit", expr="neutral" if u < 0.55 else "shock", t=t, look=(-0.6, 0))
        if u < 0.55:
            add_char(m, (205 - 4.4 * ease(u / 0.55), 0, 1.6), -math.pi / 2, JUNE_STY, pose="walk", phase=t * 9, expr="happy", t=t)
        else:
            add_char(m, (200.75, 0, 0.1), -0.25, JUNE_STY, pose="sit", expr="happy", t=t)
        for i, (x, z) in enumerate(((192, -4), (207.5, -5), (210, -2))): add_char(m, (x, 0, z), 0.5 - i * 0.5, KIDS[i])
    elif name == "bench_close":
        add_char(m, (199.3, 0, 0.1), 0.35, ME_STY, pose="sit"); add_char(m, (200.75, 0, 0.1), -0.45, JUNE_STY, pose="sit")
    elif name == "walk":
        p = walk_pos(u)
        add_char(m, p, 0, ME_STY, pose="walk", phase=t * 8.5, expr="happy", t=t); add_char(m, p + [-1.25, 0, 0.1], 0, JUNE_STY, pose="walk", phase=t * 8.5 + 1.2, expr="happy", t=t)
        pos = p + [3.6, 2.6, 7.5]; tgt = p + [-0.6, 1.7, 0]
        return Camera(pos, tgt, sc["fov"] * (1.1 - 0.1 * ease(ts / 0.35))), m.finalize(), I, glows, N
    elif name == "two_glow":
        add_char(m, (-5.0, 0, 44.0), -math.pi / 2 + 0.25, ME_STY); add_char(m, (-5.2, 0, 45.4), -math.pi / 2 + 0.25, JUNE_STY)
    elif name == "truck_load":
        add_truck(m, (-2, 0, 53), math.pi); add_char(m, (-4.6, 0, 48.5), face((-4.6, 48.5), (-5.6, 44.5)), JUNE_STY, expr="sad", t=t)
        add_char(m, (-5.6, 0, 44.5), face((-5.6, 44.5), (-4.6, 48.5)), ME_STY, expr="sad", t=t)
    elif name == "truck_out":
        add_truck(m, (-2, 0, 53 + 110 * ease(u) ** 1.5), 0)
        add_char(m, (-5.6, 0, 44.5), 0.05, ME_STY)
    elif name == "alone":
        add_char(m, (-5.5, 0, 44), face((-5.5, 44), (-2.3, 49.5)), ME_STY, expr="sad", t=t)
    elif name in ("porch", "porch_close"):
        ob = m.new_obj(); tf = yaw_tf(0.3, (-7.4, 0, 39.4))
        add_box(m, tf, (0, 0.35, 0), (0.9, 0.7, 0.9), (0.76, 0.58, 0.38), ob, 0)
        add_box(m, tf, (0, 0.71, 0), (0.92, 0.03, 0.12), (0.85, 0.75, 0.55), ob, 1)
        if name == "porch_close":
            add_box(m, tf, (0, 0.82, 0), (0.08, 0.2, 0.08), (0.2, 0.2, 0.22), ob, 2)
            add_box(m, tf, (0, 1.02, 0), (0.24, 0.24, 0.24), (1, 0.9, 0.5), ob, 3, etype=2, ekey=len(LAMP_BASE) - 1)
            I[-1] = 1.0
            glows.append((yaw_tf(0.3, (-7.4, 0, 39.4))((0, 1.02, 0)), 1.0, 0.9))
    uu = 1 - u if var % 2 else u
    cam_p, cam_t = sc["cam"](uu)
    if var: cam_p = cam_t + (cam_p - cam_t) * (1 - (0.0 if name == "bench_close" else 0.22) * min(var, 2)) + np.array([0.6 * var, 0.2, 0]) * (1 if var % 2 else -1)
    if text.endswith("!"):
        cam_p = cam_p + np.array([math.sin(t * 41), math.sin(t * 37 + 1), 0]) * 0.05 * np.linalg.norm(cam_p - cam_t) * 0.1
    fov = sc["fov"] * (1.1 - 0.1 * ease(ts / 0.35))
    return Camera(cam_p, cam_t, fov), m.finalize(), I, glows, N

# ------------------------------------------------------------------ overlays
def font(c, size, w=cairo.FONT_WEIGHT_BOLD, fam="Inter Black"):
    c.select_font_face(fam, cairo.FONT_SLANT_NORMAL, w); c.set_font_size(size)

def caption(c, word, age):
    sc = 1 + 0.18 * max(0, 1 - age / 0.08); size = 104 * sc; font(c, size)
    e = c.text_extents(word)
    if e.width > 960: size *= 960 / e.width; font(c, size); e = c.text_extents(word)
    x = W / 2 - e.width / 2 - e.x_bearing; y = 1240
    c.move_to(x + 5, y + 7); c.text_path(word); c.set_source_rgba(0, 0, 0, 0.35); c.fill()
    c.move_to(x, y); c.text_path(word); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(0.05, 0.04, 0.04); c.set_line_width(size * 0.2); c.stroke_preserve()
    c.set_source_rgb(1.0, 0.86, 0.1); c.fill(); c.new_path()

def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def window_frame(c):
    c.set_source_rgb(0.10, 0.07, 0.06)
    c.rectangle(0, 0, W, 150); c.rectangle(0, H - 330, W, 330); c.rectangle(0, 0, 70, H); c.rectangle(W - 70, 0, 70, H); c.fill()
    c.rectangle(W / 2 - 18, 0, 36, H); c.rectangle(0, 880, W, 30); c.fill()
    c.set_source_rgba(0.2, 0.15, 0.13, 1); c.rectangle(0, H - 360, W, 40); c.fill()
    for sx in (0, 1):  # curtains
        c.move_to(sx * W, 0); c.curve_to(sx * W + (1 - 2 * sx) * 190, 500, sx * W + (1 - 2 * sx) * 120, 1100, sx * W + (1 - 2 * sx) * 220, H - 360)
        c.line_to(sx * W, H - 360); c.close_path(); c.set_source_rgba(0.35, 0.2, 0.3, 0.92); c.fill()

def counter(c, glowing, total, a=1.0):
    x, y, w, h = 190, 210, 700, 230
    rr(c, x, y, w, h, 28); c.set_source_rgba(0.06, 0.07, 0.14, 0.88 * a); c.fill_preserve(); c.set_source_rgba(1, 0.8, 0.35, a); c.set_line_width(6); c.stroke()
    font(c, 34); c.set_source_rgba(1, 0.85, 0.5, a); c.move_to(x + 40, y + 62); c.show_text("LAMPS GLOWING"); c.new_path()
    font(c, 120); txt = f"{glowing}"; c.move_to(x + 40, y + 195); c.set_source_rgba(1, 0.82, 0.38, a); c.show_text(txt)
    e = c.text_extents(txt); font(c, 60); c.move_to(x + 60 + e.x_advance, y + 192); c.set_source_rgba(1, 1, 1, a); c.show_text(f"/ {total}"); c.new_path()

def note(c, a):
    c.save(); c.translate(W / 2, 760); c.rotate(-0.05)
    rr(c, -330, -200, 660, 400, 10); c.set_source_rgba(0.99, 0.97, 0.9, a); c.fill()
    for k in range(6): c.move_to(-300, -110 + k * 55); c.line_to(300, -110 + k * 55); c.set_source_rgba(0.6, 0.75, 0.9, 0.5 * a); c.set_line_width(2); c.stroke()
    c.select_font_face("DejaVu Serif", cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(54); c.set_source_rgba(0.15, 0.2, 0.45, a)
    c.move_to(-280, -50); c.show_text("So you can see"); c.move_to(-280, 30); c.show_text("mine too."); c.move_to(120, 130); c.show_text("— J"); c.new_path()
    c.restore()

# ------------------------------------------------------------------ main
def load_tl():
    d = json.load(open(os.path.join(WORK, "timeline.json"))); tl = d["tl"]
    shots = []
    for e in tl:
        v = shots[-1]["var"] + 1 if shots and shots[-1]["scene"] == e["scene"] else 0
        shots.append(dict(scene=e["scene"], t0=e["t0"], t1=e["t1"], var=v, text=e["text"]))
    for i, s in enumerate(shots): s["end"] = shots[i + 1]["t0"] if i + 1 < len(shots) else d["total"]
    shots[0]["t0"] = 0
    words = []
    for e in tl:
        ws = e["text"].replace("—", " ").split(); wt = [len(w) + 2 for w in ws]; tot = sum(wt); t = e["t0"]
        for w_, k in zip(ws, wt):
            d_ = (e["t1"] - e["t0"]) * k / tot; words.append((t, t + d_, w_.strip(".,!?").lower() if False else w_.strip(",.")))
            t += d_
    return d["total"], tl, shots, words

def frame_at(t, shots, words, tl):
    sh = next((s for s in shots if s["t0"] <= t < s["end"]), shots[-1])
    u = (t - sh["t0"]) / max(0.01, sh["end"] - sh["t0"])
    cam, dyn, I, glows, N = scene_state(sh["scene"], u, t, t - sh["t0"], sh["var"], sh["text"])
    img = render(STATIC, dyn, cam, N, I, LAMP_POS, glows, occ=OCC)
    surf = cairo.ImageSurface.create_for_data(img, cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    if sh["scene"] == "window":
        window_frame(c)
        cnt = next(e for e in tl if e["text"].startswith("Three hundred and eleven"))
        g = int(311 * ease((t - (cnt["t0"] - 2.0)) / 2.6)); counter(c, g, 312)
    if sh["scene"] in ("bedroom", "bed_final"):
        pc = cam.to_cam(np.array([-300.2, 1.75, -3.5]))
        if pc[2] > 0.3:
            x, y = cam.proj(pc); sz = max(26, 0.55 * cam.foc / pc[2])
            font(c, sz, fam="DejaVu Sans Mono"); txt = "3:00 AM"; e = c.text_extents(txt)
            for rad, al in ((0.0, 1.0),):
                c.move_to(x - e.width / 2, y + e.height / 2); c.text_path(txt)
                c.set_source_rgba(1, 0.1, 0.1, 0.35); c.set_line_width(sz * 0.25); c.stroke_preserve(); c.set_source_rgb(1, 0.18, 0.15); c.fill()
        fl = I[ME] if "I" in dir() else 0
    if sh["scene"] == "porch_close":
        ne = next(e for e in tl if e["text"].startswith("So you can"))
        if t >= ne["t0"] - 0.3: note(c, ease((t - ne["t0"] + 0.3) / 0.4))
    # fade from/to black at shot boundaries is not needed; vignette
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.8); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.35)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    cw = next((w for w in words if w[0] <= t < w[1]), None)
    if cw: caption(c, cw[2].lower(), t - cw[0])
    surf.flush()
    return img

def main():
    if "--audio" in sys.argv: build_audio(); return
    total, tl, shots, words = load_tl()
    if "--sheet" in sys.argv:
        out = sys.argv[sys.argv.index("--sheet") + 1]; th = []
        for s in shots:
            img = frame_at((s["t0"] + s["end"]) / 2, shots, words, tl); th.append(cv2.resize(img[:, :, :3], (216, 384)))
        while len(th) % 9: th.append(np.zeros_like(th[0]))
        cv2.imwrite(out, np.vstack([np.hstack(th[i:i + 9]) for i in range(0, len(th), 9)])); print("shots", len(shots), "dur", round(total, 1)); return
    out = sys.argv[1]; k, n = 0, 1
    if "--part" in sys.argv: i = sys.argv.index("--part"); k, n = int(sys.argv[i + 1]), int(sys.argv[i + 2])
    nfr = int(total * FPS); a, b = nfr * k // n, nfr * (k + 1) // n
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b):
        ff.stdin.write(frame_at(fi / FPS, shots, words, tl).tobytes())
    ff.stdin.close(); ff.wait(); print("done", out, a, b)

if __name__ == "__main__":
    main()
