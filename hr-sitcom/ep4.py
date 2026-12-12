"""HR CONFIDENTIAL, Episode 4: "Jade's Day Off". A crossover built entirely from ElevenLabs performances already
recorded for episodes 1 and 2 (no new credits): Jade is on holiday, Jessica covers HR, Kevin files his complaint and it
goes very badly. Ends on Jade at the beach. Vertical, stick-figure style.
usage: SCR=<scratch with kokoro/> python ep4.py out.mp4 [--part k n] | --sheet png | --audio-only"""
import math, os, random, subprocess, sys
import numpy as np, cv2, cairo, soundfile as sf
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ep1, ep2
from ep2 import rect, surf, arr, text, POSE, SR, FPS, W, H, F_SMALL
from ep1 import draw_door, clock_hands, F_TITLE, F_SUB, F_UI, F_UIB, thought_echo
from stickdraw import ink, ellipse, mug, INK
from layered import viseme_track, smooth

ep2.BASE["shades"] = 0.0

# (who, recording, subtitle, silence before)   who: K Kevin, S Jessica, M Mark, N Jade's inner voice
LINES = [
    ("K", "ep1/02", "I need to file a formal complaint!", 2.0),
    ("S", "ep2/08", "Daniel, we're extremely concerned about your behaviour towards management.", 0.5),
    ("K", "ep1/04", "There's NOTHING good about this morning, Jade!", 0.4),
    ("K", "ep1/06", "Sarah humiliated me! In front of the entire department!", 1.4),
    ("S", "ep2/10", "Mark has a very direct communication style.", 0.5),
    ("K", "ep1/08", "She asked me why I was late.", 0.5),
    ("S", "ep2/12", "That's insubordination.", 0.4),
    ("K", "ep1/10", "That's completely irrelevant!", 0.3),
    ("S", "ep2/16", "We've conducted a very thorough investigation.", 0.5),
    ("K", "ep1/12", "I was ONLY forty-five minutes late!", 0.4),
    ("S", "ep2/14", "I'm so glad we're understanding each other.", 0.6),
    ("K", "ep1/23", "I think I deserve compensation for emotional distress!", 0.5),
    ("S", "ep2/25", "Unfortunately, we've decided to terminate your employment.", 0.6),
    ("K", "ep1/25", "So you're taking management's side?!", 2.4),
    ("S", "ep2/27", "For failing to demonstrate our company values.", 0.5),
    ("K", "ep1/27", "I'd like to speak to someone above you!", 0.4),
    ("S", "ep2/29", "Security will escort you out.", 0.6),
    ("M", "ep2/32", "Is he gone?", 3.9),
    ("S", "ep2/33", "Of course, babe.", 0.5),
    ("N", "ep1/01", "And there it is.", 6.2),
]

def build():
    from kokoro_onnx import Kokoro
    kk = Kokoro(f"{ep2.SCR}/kokoro/kokoro-v1.0.onnx", f"{ep2.SCR}/kokoro/voices-v1.0.bin")
    segs, t = [], 0.0
    for i, (w, src, sub, gap) in enumerate(LINES):
        t += gap; a, sr = sf.read(os.path.join(HERE, "voices", src + ".wav"), dtype="float32")
        if a.ndim > 1: a = a.mean(1)
        a = a / (np.abs(a).max() + 1e-9) * 0.85
        if w == "N": a = thought_echo(np.interp(np.linspace(0, len(a) - 1, int(len(a) * 24000 / SR)), np.arange(len(a)), a).astype(np.float32))
        if w == "N": a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / 24000)), np.arange(len(a)), a).astype(np.float32)
        track = [] if w == "N" else viseme_track(kk.tokenizer.phonemize(sub, "en-us"), a, SR, t)
        segs.append(dict(i=i, who=w, text=sub, t0=t, t1=t + len(a) / SR, a=a, track=track))
        t += len(a) / SR
    return segs

def ev(segs):
    T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    beach = E(18) + 1.6; end = E(19) + 1.4
    return dict(bang=0.9, k_in=(1.0, 1.9), freeze=(E(2) + 0.05, T(3) - 0.1), silence13=(E(12) + 0.2, T(13) - 0.1),
                k_out=(E(16) + 0.35, E(16) + 1.5), slam=E(16) + 1.7, m_door=E(16) + 2.6, m_walk=(E(16) + 2.7, E(16) + 3.6),
                kiss=E(18) + 0.25, heart=E(18) + 0.6, beach=beach, buzz=beach + 1.0, email=(beach + 1.4, beach + 3.8),
                end=end, dur=end + 2.0)

def beach_set():
    s, c = surf(True)
    g = cairo.LinearGradient(0, 0, 0, 1000); g.add_color_stop_rgb(0, 0.45, 0.72, 0.96); g.add_color_stop_rgb(1, 0.82, 0.93, 0.99)
    c.rectangle(0, 0, W, 1000); c.set_source(g); c.fill()
    c.arc(850, 260, 90, 0, 2 * math.pi); c.set_source_rgb(1, 0.9, 0.45); c.fill()
    for cx, cy in ((200, 220), (600, 150)):
        for dx, dy, r in ((0, 0, 45), (50, -18, 55), (100, 5, 40)): c.arc(cx + dx, cy + dy, r, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill()
    g = cairo.LinearGradient(0, 900, 0, 1180); g.add_color_stop_rgb(0, 0.2, 0.55, 0.8); g.add_color_stop_rgb(1, 0.35, 0.75, 0.85)
    c.rectangle(0, 900, W, 280); c.set_source(g); c.fill()
    for y in (980, 1060, 1130): c.move_to(0, y); [c.curve_to(x + 30, y - 12, x + 60, y + 12, x + 90, y) for x in range(0, W, 90)]; c.set_source_rgba(1, 1, 1, 0.6); c.set_line_width(3); c.stroke()
    g = cairo.LinearGradient(0, 1180, 0, H); g.add_color_stop_rgb(0, 0.98, 0.88, 0.66); g.add_color_stop_rgb(1, 0.95, 0.8, 0.56)
    c.rectangle(0, 1180, W, H - 1180); c.set_source(g); c.fill()
    c.move_to(820, 1700); c.line_to(760, 620); ink(c, 9)                                                   # umbrella
    for k in range(6):
        a0, a1 = math.pi + k * math.pi / 6, math.pi + (k + 1) * math.pi / 6
        c.move_to(760, 620); c.arc(760, 620, 330, a0, a1); c.close_path(); c.set_source_rgb(*((0.95, 0.35, 0.45) if k % 2 == 0 else (1, 1, 1))); c.fill_preserve(); ink(c, 4)
    return arr(s, True)

def chair(c):
    c.move_to(260, 1180); c.line_to(200, 900); c.line_to(250, 880); c.line_to(330, 1160); ink(c, 8)          # deck chair
    rect(c, 230, 1140, 720, 1200, (0.3, 0.55, 0.85), 5, 12); c.move_to(230, 1200); c.line_to(250, 1300); ink(c, 8); c.move_to(700, 1200); c.line_to(690, 1300); ink(c, 8)
    c.move_to(210, 890); c.line_to(300, 1160); c.line_to(340, 1150); c.line_to(250, 875); c.close_path(); c.set_source_rgb(0.3, 0.55, 0.85); c.fill_preserve(); ink(c, 5)

def acting(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    K = {w: [] for w in ("K", "S", "M", "J")}
    def k(who, t, d=0.22, pose=None, **p):
        if pose:
            p["armL"], p["armR"] = tuple(map(float, POSE[pose][0])), tuple(map(float, POSE[pose][1]))
            p.setdefault("kindL", "point" if pose == "pointJ" else None); p.setdefault("kindR", {"pointR": "point", "iced": "iced"}.get(pose))
        K[who].append((t, d, p))
    # HR office
    k("S", 0, 0, x=335.0, y=752.0, q=0.92, legs="desk", face=0.15, look=(0.3, 0.55), lid=0.2, smile=0.5, brow=0.3, typing=1.0, pose="typing")
    k("K", 0, 0, visible=False, x=960.0, y=650.0, q=0.9, legs="stand", floor=1390.0, face=-0.6, look=(-0.85, 0.05), lid=0.2, rage=1.0, anger=0.9, flush=0.4, pose="flail", wig=1.0)
    k("K", EV["bang"], 0, visible=True, walk=1.0); k("K", EV["k_in"][0], EV["k_in"][1] - EV["k_in"][0], x=790.0); k("K", EV["k_in"][1], 0.1, walk=0.0)
    k("M", 0, 0, visible=False, x=960.0, y=650.0, q=0.9, legs="stand", floor=1390.0, face=-0.6, look=(-0.85, 0.1), lid=0.4, smirk=0.6, pose="rest")
    k("S", EV["bang"] + 0.1, 0.25, typing=0.0, face=0.45, look=(0.85, 0.0), lid=0.15, smile=0.75, brow=0.5, pose="folder")
    k("K", T(0) + 0.6, wig=0.0, pose="chest")
    k("S", T(1) - 0.1, sad=0.45, smile=0.3, tilt=6.0)
    k("K", T(2) - 0.1, pose="wide")
    k("S", EV["freeze"][0], 0.15, lid=0.0, smile=0.6, sad=0.0, tilt=0.0, brow=0.9)                  # "...Jade?" frozen smile
    k("S", EV["freeze"][1], 0.3, lid=0.2, brow=0.4)
    k("K", T(3) - 0.1, pose="chest"); k("S", T(4) - 0.1, smile=0.6, tilt=-4.0, lid=0.3)
    k("K", T(5) - 0.1, pose="wide"); k("S", T(6) - 0.1, smile=0.85, tilt=0.0, lid=0.2)
    k("K", T(7) - 0.1, pose="wave"); k("S", T(8) - 0.1, tilt=-5.0, smile=0.55)
    k("K", T(9) - 0.1, pose="shrug"); k("S", T(10) - 0.1, smile=0.95, brow=0.6, tilt=5.0)
    k("K", T(11) - 0.1, pose="chest"); k("S", T(12) - 0.1, sad=0.5, smile=0.25, tilt=5.0)
    k("K", EV["silence13"][0], 0.15, lid=0.0, gape=0.45, rage=0.0, anger=0.0, brow=1.0, flush=0.0, pose="rest")        # stunned
    k("K", T(13) - 0.1, 0.15, gape=0.0, rage=1.0, anger=0.9, flush=0.5, pose="pointJ", lid=0.2, brow=0.0)
    k("S", T(14) - 0.1, smile=0.75, lid=0.08, sad=0.0, tilt=0.0)
    k("K", T(15) - 0.1, pose="crossed"); k("S", T(16) - 0.1, smile=0.45, lid=0.3)
    k("K", EV["k_out"][0] - 0.2, 0.2, face=0.6, look=(0.85, 0.0), walk=1.0, pose="rest"); k("K", EV["k_out"][0], EV["k_out"][1] - EV["k_out"][0], x=965.0)
    k("K", EV["slam"] - 0.1, 0, visible=False)
    k("S", EV["k_out"][0], 0.3, look=(1.0, 0.0), smile=0.6)
    k("M", EV["m_door"], 0, visible=True, walk=1.0); k("M", EV["m_walk"][0], EV["m_walk"][1] - EV["m_walk"][0], x=600.0); k("M", EV["m_walk"][1], 0.1, walk=0.0)
    k("S", EV["m_door"] + 0.2, 0.3, look=(0.9, -0.35), smile=1.0, lid=0.25, brow=0.5)
    k("M", EV["kiss"], 0.45, lean=-12.0, look=(-0.9, 0.3), lid=0.8); k("S", EV["kiss"], 0.45, lean=7.0, lid=0.85, look=(0.6, -0.4))
    # the beach
    b = EV["beach"]
    for who in ("S", "M"): k(who, b, 0, visible=False)
    k("J", 0, 0, visible=False)
    k("J", b, 0, visible=True, x=470.0, y=860.0, q=1.0, legs="sit", face=0.1, look=(0.2, -0.1), lid=0.6, smile=0.5, shades=1.0, pose="iced", tilt=-6.0)
    k("J", EV["buzz"] + 0.1, 0.3, smile=0.0, look=(0.3, 0.8), tilt=0.0)
    k("J", EV["email"][0] - 0.05, 0, shades=0.0, lid=0.4)
    k("J", EV["email"][1], 0.35, face=0.0, look=(0.0, 0.0), lid=0.55, smile=-0.25, sad=0.3)
    return K

POSE = dict(POSE); POSE.update({"iced": ((-20, 190), (40, 40))})
ep2.POSE.update(POSE)
SHOTS = {"h_wide": (1.22, 590, 930), "h_jes": (1.95, 345, 830), "h_kev": (1.95, 790, 800), "h_kevcu": (2.6, 790, 700), "h_jescu": (2.7, 340, 790),
         "h_two": (1.45, 570, 880), "h_kiss": (2.0, 430, 800), "b_wide": (1.0, 540, 960), "b_cu": (2.3, 470, 880)}
ep2.SHOTS.update(SHOTS)

def cuts(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]
    L = [(0, "h_wide"), (T(0) - 0.1, "h_kev"), (T(1) - 0.1, "h_jes"), (T(2) - 0.1, "h_kevcu"), (EV["freeze"][0], "h_jescu"), (T(3) - 0.1, "h_kev")]
    for i in range(4, 13): L.append((T(i) - 0.1, "h_jes" if LINES[i][0] == "S" else "h_kev"))
    L += [(EV["silence13"][0], "h_kevcu"), (T(13) - 0.1, "h_kevcu"), (T(14) - 0.1, "h_jes"), (T(15) - 0.1, "h_kev"), (T(16) - 0.1, "h_jes"),
          (EV["k_out"][0] - 0.2, "h_wide"), (T(17) - 0.1, "h_two"), (T(18) - 0.1, "h_jescu"), (EV["kiss"] + 0.05, "h_kiss"),
          (EV["beach"], "b_wide"), (EV["email"][0], "email"), (EV["email"][1], "b_cu"), (EV["end"], "black")]
    return sorted(L)

class Ep(ep2.Ep):
    def __init__(self):
        self.segs = build(); self.EV = ev(self.segs); self.dur = self.EV["dur"]
        self.K = acting(self.segs); self.cuts = cuts(self.segs)
        self.hr = ep2.hr_office(); self.beach = beach_set()
        self.acc = {w: [] for w in "KSMN"}
        for s in self.segs:
            env = np.convolve(np.abs(s["a"]), np.ones(1300) / 1300, "same"); e = env[::441]; thr = np.percentile(e, 70)
            self.acc[s["who"]] += [s["t0"] + i * 441 / SR for i in range(2, len(e) - 2) if e[i] > thr and e[i] == e[i - 2:i + 3].max()]
        rnd = random.Random(4); self.blink = {w: sorted(rnd.uniform(0.3, self.dur) for _ in range(int(self.dur / 3.0))) for w in ("K", "S", "M", "J")}

    def state(self, who, t):
        st, f, tilt, dy = super().state(who, t)
        f["shades"] = st["shades"]
        if who == "K" and st["rage"] > 0.5:
            f["sad"] = 0.0; f["smile"] = -0.8; f["lid"] = max(f["lid"], 0.24)
            if any(s["who"] == "K" and s["t0"] - 0.05 <= t <= s["t1"] + 0.05 for s in self.segs): f["flush"] = 0.75; tilt *= 1.5
        return st, f, tilt, dy

    def render_scene(self, t, name, start):
        z, x0, y0, M = self.camera(name, start, t); EV = self.EV
        if t < EV["beach"]:
            bg, desk = self.hr
            s1, c = self.layers(z, x0, y0); clock_hands(c, t + 200)
            op = 0.0
            for a, b in ((EV["bang"] - 0.05, EV["slam"]), (EV["m_door"], EV["beach"])):
                if a <= t < b: op = min(1.0, (t - a) / 0.12)
            draw_door(c, op); self.draw(c, "S", t); A = arr(s1)
            s2, c = self.layers(z, x0, y0)
            rect(c, 175, 1028, 300, 1046, (0.93, 0.8, 0.55), 3, 3); rect(c, 300, 1028, 425, 1046, (0.96, 0.84, 0.6), 3, 3)
            self.draw(c, "K", t); self.draw(c, "M", t)
            if EV["heart"] <= t < EV["beach"]:
                u = smooth((t - EV["heart"]) / 0.3); hx, hy, r = 390, 640 - 60 * u, 30 * u
                c.move_to(hx, hy + r); c.curve_to(hx - 2.2 * r, hy - 0.6 * r, hx - 0.8 * r, hy - 2.0 * r, hx, hy - 0.8 * r)
                c.curve_to(hx + 0.8 * r, hy - 2.0 * r, hx + 2.2 * r, hy - 0.6 * r, hx, hy + r); c.set_source_rgb(0.92, 0.25, 0.35); c.fill_preserve(); ink(c, 3)
            B = arr(s2)
            img = self.comp(bg, (A, False), (desk, True), (B, False), M=M)
        else:
            s1, c = self.layers(z, x0, y0); chair(c); self.draw(c, "J", t)
            if EV["buzz"] <= t < EV["email"][0] and int(t * 6) % 2 == 0:
                for r_ in (20, 34): c.arc(700, 1120, r_, -1.0, 1.0); ink(c, 4); c.arc(700, 1120, r_, math.pi - 1.0, math.pi + 1.0); ink(c, 4)
            img = self.comp(self.beach, (arr(s1), False), M=M)
        return cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)

    def email_screen(self, t, start):
        im = Image.new("RGB", (W, H), (24, 24, 28)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([170, 240, 910, 1720], 70, fill=(10, 10, 12)); d.rounded_rectangle([195, 265, 885, 1695], 55, fill=(40, 90, 130))
        d.text((540, 430), "14:12", font=F_TITLE, fill=(255, 255, 255), anchor="mm")
        u = smooth((t - start) / 0.3); y = 560 - (1 - u) * 60
        d.rounded_rectangle([225, y, 855, y + 330], 30, fill=(245, 245, 248))
        d.text((260, y + 50), "Jessica (HR)", font=F_UIB, fill=(200, 40, 100), anchor="lm"); d.text((820, y + 50), "now", font=F_SMALL, fill=(130, 130, 140), anchor="rm")
        d.text((260, y + 115), "URGENT: Kevin's appeal", font=F_UIB, fill=(30, 30, 40), anchor="lm")
        d.text((260, y + 170), "He says he will only speak", font=F_UI, fill=(30, 30, 40), anchor="lm")
        d.text((260, y + 220), "to Jade. Please come back", font=F_UI, fill=(30, 30, 40), anchor="lm")
        d.text((260, y + 270), "early from your holiday :)", font=F_UI, fill=(30, 30, 40), anchor="lm")
        return np.array(im)

    def frame(self, t):
        cur, start = self.cuts[0][1], 0.0
        for tk, name in self.cuts:
            if t >= tk: cur, start = name, tk
        if cur == "black":
            im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
            if t - start > 0.5:
                d.text((540, 900), "HR CONFIDENTIAL", font=F_TITLE, fill=(255, 255, 255), anchor="mm")
                d.text((540, 1010), "Episode 4 · Jade's Day Off", font=F_SMALL, fill=(200, 200, 200), anchor="mm")
            return im
        im = Image.fromarray(self.email_screen(t, start) if cur == "email" else self.render_scene(t, cur, start)); d = ImageDraw.Draw(im)
        if self.EV["beach"] <= t < self.EV["beach"] + 1.6:
            d.text((540, 300), "MEANWHILE, ON JADE'S HOLIDAY", font=F_UIB, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
        col = {"K": (255, 255, 255), "S": (255, 190, 215), "M": (170, 215, 255), "N": (200, 230, 255)}
        for s in self.segs:
            if s["t0"] <= t <= s["t1"] + 0.15:
                words = s["text"].split(); per = 4; n = math.ceil(len(words) / per)
                k = min(n - 1, int((t - s["t0"]) / max(0.01, s["t1"] - s["t0"]) * n))
                d.text((540, 1600), " ".join(words[k * per:(k + 1) * per]), font=F_SUB, fill=col[s["who"]], anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
        return im

    def audio(self):
        EV = self.EV; n = int((self.dur + 1) * SR); mix = np.zeros(n, np.float32); rng = np.random.default_rng(23)
        def put(at, x, g=1.0):
            i = int(at * SR)
            if 0 <= i < n: mix[i:i + len(x)] += (np.asarray(x, np.float32) * g)[: n - i]
        def noise(m): return rng.standard_normal(m).astype(np.float32)
        def lp(x, k): return np.convolve(x, np.ones(k) / k, "same").astype(np.float32)
        def env(m, tau): return np.exp(-np.arange(m) / (tau * SR)).astype(np.float32)
        def thump(f, m, tau): tt = np.arange(m) / SR; return (np.sin(2 * np.pi * f * tt) * np.exp(-tt / tau)).astype(np.float32)
        def click(g=1.0): x = noise(400); return (x - lp(x, 3)) * env(400, 0.003) * g
        def step(): x = noise(400); return thump(95, 3000, 0.025) * 0.5 + np.pad((x - lp(x, 3)) * env(400, 0.003) * 0.35, (0, 2600))
        i, j = 0, int(EV["beach"] * SR); mix[i:j] += lp(noise(j - i), 40) * 0.04
        i, j = int(EV["beach"] * SR), int(EV["end"] * SR); m = j - i
        mix[i:j] += lp(noise(m), 60) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.15 * np.arange(m) / SR)).astype(np.float32) * 0.25   # waves
        t = 0.0
        while t < EV["bang"] - 0.1: put(t, click(rng.uniform(0.15, 0.3))); t += rng.uniform(0.07, 0.15)              # Jessica typing
        put(EV["bang"] - 0.05, click(0.6)); put(EV["bang"], thump(62, 9000, 0.09) * 0.9 + lp(noise(9000), 25) * env(9000, 0.08) * 1.4, 0.9)
        for k in np.arange(EV["k_in"][0], EV["k_in"][1], 0.33): put(k, step(), 0.55)
        for k in np.arange(math.ceil(EV["silence13"][0] * 2) / 2, EV["silence13"][1], 0.5): put(k, click(0.45))
        for k in np.arange(EV["k_out"][0], EV["k_out"][1], 0.3): put(k, step(), 0.6)
        put(EV["slam"], thump(55, 12000, 0.12) + lp(noise(12000), 20) * env(12000, 0.1) * 1.6)
        put(EV["m_door"], click(0.6))
        for k in np.arange(EV["m_walk"][0], EV["m_walk"][1], 0.36): put(k, step(), 0.55)
        put(EV["heart"], thump(900, 2500, 0.02), 0.15)
        for k in (0, 0.42): m = int(0.28 * SR); tt = np.arange(m) / SR; put(EV["buzz"] + k, np.sign(np.sin(2 * np.pi * 170 * tt)) * np.hanning(m) * 0.2)
        tt = np.arange(int(0.5 * SR)) / SR
        put(EV["email"][0] + 0.1, np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt / 0.18), 0.2); put(EV["email"][0] + 0.26, np.sin(2 * np.pi * 1760 * tt) * np.exp(-tt / 0.25), 0.2)
        for s in self.segs: put(s["t0"], s["a"])
        mix = mix[: int(self.dur * SR)]; mix[int(EV["end"] * SR):] = 0
        return (mix / max(1.0, np.abs(mix).max() / 0.95)).astype(np.float32)

if __name__ == "__main__":
    ep = Ep(); print("duration", round(ep.dur, 1))
    if "--sheet" in sys.argv:
        S_ = ep.segs; EV = ep.EV
        ts = [0.5, 1.5, S_[1]["t0"] + 1, EV["freeze"][0] + 0.5, S_[6]["t0"] + 0.3, S_[12]["t0"] + 1, EV["silence13"][0] + 0.8, S_[13]["t0"] + 0.5,
              EV["k_out"][0] + 0.5, S_[17]["t0"] + 0.3, EV["heart"] + 0.4, EV["beach"] + 0.8, EV["email"][0] + 1, S_[19]["t0"] + 0.5]
        sheet = Image.new("RGB", (180 * 7, 320 * 2))
        for k, t in enumerate(ts): sheet.paste(ep.frame(t).resize((180, 320)), ((k % 7) * 180, (k // 7) * 320))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1]); sys.exit()
    out = sys.argv[1]
    if "--audio-only" in sys.argv: sf.write(out, ep.audio(), SR); sys.exit()
    part = (0, 1)
    if "--part" in sys.argv: k = sys.argv.index("--part"); part = (int(sys.argv[k + 1]), int(sys.argv[k + 2]))
    n = int(ep.dur * FPS); a, b = n * part[0] // part[1], n * (part[0] + 1) // part[1]
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): pr.stdin.write(np.asarray(ep.frame(fi / FPS)).tobytes())
    pr.stdin.close(); pr.wait(); print("done", out, a, b)
