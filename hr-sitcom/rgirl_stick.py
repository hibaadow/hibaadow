"""RESPECTFULLY, GIRL. Ep.1 "She's Not Your Friend, Babe": stick-figure Bella (brunette, matcha) and Sophie (blonde,
iced coffee) in a pink and cream podcast studio. Audio and timing come from animator/rgirl_ep1.py (stand-in voices,
laughs, glass clink); everything here is drawn and acted to that timeline. Vertical 1080x1920.
usage: SCR=<scratch with kokoro/> python rgirl_stick.py out.mp4 [--part k n] | --sheet png | --audio wav"""
import math, os, random, subprocess, sys
import numpy as np, cv2, cairo
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "animator"))
import rgirl_ep1 as v1
import ep2
from ep2 import rect, surf, arr, text, POSE, BASE, W, H, FPS
from ep1 import track_value, F_SUB
from stickdraw import ink, ellipse, figure, INK
from layered import viseme_track, smooth

SR = v1.SR
FONT = "/usr/share/fonts/opentype/inter/"

# ---------------------------------------------------------------- the studio
def studio():
    s, c = surf(True)
    g = cairo.LinearGradient(0, 0, 0, 1300); g.add_color_stop_rgb(0, 0.98, 0.86, 0.89); g.add_color_stop_rgb(1, 0.95, 0.78, 0.83)
    c.rectangle(0, 0, W, 1300); c.set_source(g); c.fill()
    for x in range(60, W, 240): rect(c, x, 360, x + 200, 1250, (0.97, 0.82, 0.86), 3, 6)            # wall panels
    c.set_line_width(10); c.set_source_rgb(1.0, 0.45, 0.72)                                         # neon mic + heart
    c.arc(540, 330, 70, math.pi, 2 * math.pi); c.stroke(); c.rectangle(470, 330, 140, 110); c.stroke()
    c.move_to(540, 440); c.line_to(540, 510); c.stroke(); c.move_to(490, 510); c.line_to(590, 510); c.stroke()
    hx, hy, r = 650, 470, 30; c.move_to(hx, hy + r); c.curve_to(hx - 2.2 * r, hy - 0.6 * r, hx - 0.8 * r, hy - 2.0 * r, hx, hy - 0.8 * r)
    c.curve_to(hx + 0.8 * r, hy - 2.0 * r, hx + 2.2 * r, hy - 0.6 * r, hx, hy + r); c.stroke()
    text(c, 540, 600, "RESPECTFULLY, GIRL.", 48, (1.0, 0.4, 0.68))
    for x0 in (60, 790):                                                                            # shelves with books, candles, flowers
        rect(c, x0, 300, x0 + 230, 316, (0.97, 0.94, 0.9), 3)
        for k, col in enumerate(((0.95, 0.55, 0.7), (0.98, 0.9, 0.8), (0.85, 0.7, 0.9), (0.98, 0.75, 0.8))): rect(c, x0 + 15 + k * 32, 210, x0 + 42 + k * 32, 300, col, 3, 3)
        rect(c, x0 + 160, 255, x0 + 190, 300, (1, 0.97, 0.9), 3, 4); c.move_to(x0 + 175, 255); c.line_to(x0 + 175, 240); ink(c, 2)
        ellipse(c, x0 + 175, 232, 6, 10); c.set_source_rgb(1, 0.8, 0.3); c.fill()
    rect(c, 60, 1050, 1020, 1300, (0.98, 0.95, 0.9), 6, 60)                                         # cream sofa back
    for x0 in (90, 560): rect(c, x0, 960, x0 + 420, 1160, (0.99, 0.97, 0.93), 5, 50)
    rect(c, 0, 1290, W, H, (0.93, 0.83, 0.8)); ellipse(c, 540, 1620, 520, 170); c.set_source_rgb(0.98, 0.9, 0.9); c.fill_preserve(); ink(c, 3)
    bg = arr(s, True)
    s, c = surf()                                                                                    # sofa seat + arms + table (in front of the girls)
    rect(c, 60, 1150, 1020, 1300, (0.99, 0.96, 0.92), 6, 40); rect(c, 20, 1020, 140, 1320, (0.97, 0.93, 0.88), 6, 50); rect(c, 940, 1020, 1060, 1320, (0.97, 0.93, 0.88), 6, 50)
    ellipse(c, 540, 1500, 300, 60); c.set_source_rgb(1, 1, 1); c.fill_preserve(); ink(c, 5)              # marble table
    c.move_to(540, 1560); c.line_to(540, 1760); ink(c, 12); ellipse(c, 540, 1770, 120, 22); c.set_source_rgb(0.85, 0.72, 0.5); c.fill_preserve(); ink(c, 4)
    rect(c, 300, 1450, 430, 1480, (0.98, 0.7, 0.8), 3, 4); rect(c, 310, 1425, 420, 1452, (0.99, 0.82, 0.88), 3, 4)  # books
    rect(c, 505, 1380, 575, 1480, (0.92, 0.96, 1.0), 4, 10)                                          # vase of roses
    for x, y in ((515, 1360), (545, 1340), (575, 1362), (530, 1318), (562, 1316)):
        c.arc(x, y, 24, 0, 2 * math.pi); c.set_source_rgb(0.98, 0.55, 0.7); c.fill_preserve(); ink(c, 3)
    for x in (650, 700): rect(c, x, 1450, x + 34, 1484, (1, 0.97, 0.9), 3, 4)
    fg = arr(s)
    return bg, fg

def mic(c, x, y, side):
    """podcast mic on a boom arm: dark body, mesh head, pink band"""
    c.move_to(x + side * 170, 1260); c.line_to(x + side * 120, y + 70); c.line_to(x + side * 30, y + 30); ink(c, 6)
    c.save(); c.translate(x, y); c.rotate(-side * 0.6)
    rect(c, -22, -10, 22, 70, (0.18, 0.18, 0.21), 4, 10); rect(c, -24, -62, 24, -6, (0.35, 0.36, 0.4), 4, 22)
    for k in range(4): c.move_to(-18, -52 + k * 12); c.line_to(18, -52 + k * 12); c.set_source_rgb(0.2, 0.2, 0.24); c.set_line_width(2); c.stroke()
    rect(c, -23, -8, 23, 6, (1.0, 0.5, 0.75), 0); c.restore()

# ---------------------------------------------------------------- acting
GIRL = {"B": dict(x=330.0, y=840.0, side=1, cup="matcha", hand=-1), "L": dict(x=750.0, y=840.0, side=-1, cup="iced", hand=1)}
EV = v1.TIMELINE

def T(i): return EV[i][1]
def E(i): return EV[i][2]

def acting():
    K = {"B": [], "L": []}
    def k(who, t, d=0.25, **p): K[who].append((t, d, p))
    for who, g in GIRL.items():
        k(who, 0, 0, x=g["x"], y=g["y"], q=0.95, legs="sit", face=0.42 * g["side"], look=(0.85 * g["side"], 0.05), lid=0.25, smile=0.25, brow=0.1)
    # beats from the script
    k("B", T(4) - 0.1, smirk=0.5, lid=0.45, browR=0.6, tilt=-6.0); k("B", E(4) + 0.3, smirk=0.0, browR=0.0, tilt=0.0, lid=0.25)
    k("L", T(5) - 0.1, lid=0.5, browR=0.8, smile=0.0); k("L", E(5) + 0.3, browR=0.0, smile=0.25, lid=0.25)
    k("B", T(6) - 0.1, lid=0.5, smirk=0.4); k("B", E(6) + 0.05, 0.2, look=(0.1, -1.15), lid=0.2); k("B", E(6) + 0.8, 0.25, look=(0.85, 0.05), lid=0.25, smirk=0.0)
    k("L", T(7) - 0.1, smirk=0.5, lid=0.35); k("L", E(7) + 0.2, smirk=0.0, lid=0.25)
    k("B", T(13) - 0.1, brow=0.9, lid=0.45, smirk=0.4); k("B", E(13) + 0.3, brow=0.1, lid=0.25, smirk=0.0)
    k("L", T(14) - 0.1, lid=0.4, browR=0.7); k("L", E(14) + 0.3, browR=0.0, lid=0.25)
    k("B", T(16) - 0.4, 0.2, look=(0.1, -1.15), lid=0.2); k("B", T(16) + 0.4, 0.25, look=(0.85, 0.05), lid=0.25)        # eye roll
    k("L", T(17) - 0.1, brow=0.6, lid=0.3); k("L", E(17) + 0.2, brow=0.1)
    k("B", T(18) - 0.1, brow=0.6, sad=0.3); k("B", E(18) + 0.1, brow=0.1, sad=0.0)
    k("L", T(19) - 0.1, lid=0.0, brow=0.8, smile=0.0, look=(-0.85, -0.1)); k("L", E(19) + 0.1, lid=0.25, brow=0.4)
    k("B", T(20) - 0.4, 0.12, lid=0.0, brow=1.0, smile=0.0, gape=0.5); k("B", T(20) + 0.05, 0.15, gape=0.0)
    k("L", T(21) - 0.1, face=-0.2, look=(-0.2, -0.85), lid=0.1, smile=0.6, brow=0.7); k("L", E(21) + 0.1, face=-0.42, look=(-0.85, 0.05))
    k("B", T(23) - 0.1, sad=0.4, brow=0.4, smile=0.0, lid=0.3); k("B", E(23) + 0.3, sad=0.0, brow=0.1, smile=0.25)
    k("L", T(24) - 0.1, lid=0.3, brow=0.3, smile=0.1)
    k("L", T(26) - 0.1, smirk=0.6, lid=0.35); k("L", E(26) + 0.3, smirk=0.0)
    k("B", T(27) - 0.1, smile=0.6, lid=0.3, tilt=-4.0)
    for who in "BL": k(who, v1.CHEERS_T + 0.2, 0.4, smile=0.9, lid=0.2, brow=0.4)
    return K

def laughing(who, t):
    for kind, t0, t1, _ in EV:
        if kind == "laughBoth" or (kind == "laughB" and who == "B") or (kind == "laughL" and who == "L"):
            if t0 - 0.1 <= t <= t1 + 0.15: return smooth(min(t - t0 + 0.1, t1 + 0.15 - t) / 0.2)
    return 0.0

def arms_for(who, t, st):
    """free hand gestures while talking; cup hand sips, puts the drink down, raises it for the toast"""
    g = GIRL[who]; s = g["side"]; hand = g["hand"]
    speaking = any(k == who and t0 - 0.05 <= t <= t1 + 0.05 for k, t0, t1, _ in EV)
    cup_down = (who == "L" and T(5) - 0.6 <= t < T(9))                                # Sophie puts her coffee down for "she's furious"
    sip = 0.0
    sip_times = {"B": [E(2) + 0.1, T(19) + 0.2, T(27) - 1.1, E(9) + 0.2], "L": [1.8, E(11) + 0.1, E(17) + 0.1, E(23) + 0.2]}[who]
    for st_ in sip_times: sip = max(sip, math.sin(math.pi * smooth((t - st_) / 1.0)) if st_ <= t <= st_ + 1.0 else 0)
    if who == "B" and T(19) <= t < T(20): sip = 1.0                                   # still sipping when Sophie asks about the ex
    toast = smooth((t - v1.CHEERS_T - 0.2) / 0.6) if t > v1.CHEERS_T else 0.0
    # cup arm (outer side): rest at chest -> to the mouth -> raised towards the other girl
    rest = (35.0 * -hand, 45.0); mouth = (-hand * -40.0, -55.0) if False else (40.0 * -hand * -1 * -1, -58.0)
    mouth = (-55.0 * hand, -60.0); raised = (110.0 * -hand, -120.0)
    cup = tuple(rest[i] + (mouth[i] - rest[i]) * sip for i in range(2))
    if toast: cup = tuple(cup[i] + (raised[i] - cup[i]) * toast for i in range(2))
    cupkind = None if cup_down else g["cup"]
    if cup_down: cup = (20.0 * -hand, 190.0)
    # free arm: gestures while speaking, laughs hold the stomach
    if laughing(who, t) > 0.3: free = (-30.0 * hand, 120.0)
    elif speaking: free = (-120.0 * hand + 30 * math.sin(t * 5.3), -10 + 40 * math.sin(t * 3.7 + (0 if who == "B" else 1)))
    else: free = (-25.0 * hand, 190.0)
    arms = [None, None]
    arms[0 if hand == -1 else 1] = (cup, cupkind); arms[1 if hand == -1 else 0] = (free, None)
    front = (hand,) if (sip > 0.2 or toast > 0.1) else ()
    return arms, front, cup_down

class Ep(ep2.Ep):
    def __init__(self):
        self.segs = []
        lines = {"B": [s[1] for s in v1.SCRIPT if s[0] == "B"], "L": [s[1] for s in v1.SCRIPT if s[0] == "L"]}; cnt = {"B": 0, "L": 0}
        for kind, t0, t1, a in EV:
            if kind in ("B", "L"):
                txt = lines[kind][cnt[kind]]; cnt[kind] += 1
                self.segs.append(dict(who=kind, text=txt, t0=t0, t1=t1, a=a, track=viseme_track(v1.kk.tokenizer.phonemize(txt, "en-us"), a, SR, t0)))
        self.dur = v1.DUR; self.K = acting(); self.bg, self.fg = studio()
        self.acc = {w: [] for w in "BL"}
        for s in self.segs:
            env = np.convolve(np.abs(s["a"]), np.ones(1300) / 1300, "same"); e = env[::441]; thr = np.percentile(e, 70)
            self.acc[s["who"]] += [s["t0"] + i * 441 / SR for i in range(2, len(e) - 2) if e[i] > thr and e[i] == e[i - 2:i + 3].max()]
        rnd = random.Random(8); self.blink = {w: sorted(rnd.uniform(0.3, self.dur) for _ in range(int(self.dur / 3.0))) for w in "BL"}
        self.cuts = [(0.0, "wide")]
        for k, (kind, t0, t1, _) in enumerate(EV):
            self.cuts.append((t0 - 0.12, ("cu" + kind) if kind in ("B", "L") and k % 2 == 1 else "wide"))
        self.cuts.append((v1.CHEERS_T - 0.1, "wide"))

    def state(self, who, t):
        st, f, tilt, dy = super().state(who, t)
        lg = laughing(who, t)
        if lg > 0.05:
            f["open"] = max(f.get("open", 0), lg * (0.55 + 0.3 * abs(math.sin(t * 19)))); f["squint"] = 0.8 * lg; f["smile"] = 1.0; f["round"] = 0
            tilt += lg * (-7 * GIRL[who]["side"] + 3 * math.sin(t * 21)); dy += lg * 4 * math.sin(t * 19)
        other = "L" if who == "B" else "B"
        if not any(s["who"] == who and s["t0"] - 0.05 <= t <= s["t1"] + 0.05 for s in self.segs):
            nod = impulse_nods(self.acc[other], t); dy += 4 * nod
        return st, f, tilt, dy

    def frame(self, t):
        name = "wide"
        for tk, nm in self.cuts:
            if t >= tk: name, start = nm, tk
        if t >= v1.END_CARD + 0.5: return end_card()
        z, cx, cy = {"wide": (1.45, 540, 1060), "cuB": (2.2, 340, 900), "cuL": (2.2, 740, 900)}[name]
        cw, ch = W / z, H / z; x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
        M = np.array([[z, 0, -x0 * z], [0, z, -y0 * z]], np.float32)
        s1, c = self.layers(z, x0, y0)
        spit = T(20) - 0.4 <= t < T(20) + 0.15
        for who in "BL":
            st, f, tilt, dy = self.state(who, t); g = GIRL[who]
            arms, front, _ = arms_for(who, t, st)
            c.save(); c.translate(st["x"], st["y"] + dy); c.scale(st["q"], st["q"])
            figure(c, who, f, tilt, arms, ("sit", g["side"]), front=front); c.restore()
            mic(c, st["x"] + 120 * g["side"], 960, g["side"])
        if spit:                                                             # Bella nearly spits out her matcha
            u = (t - T(20) + 0.4) / 0.55
            for k in range(9):
                c.arc(330 + 40 + u * (60 + k * 22), 905 + (k % 3 - 1) * 18 + u * u * 80, 6, 0, 2 * math.pi); c.set_source_rgb(0.55, 0.78, 0.35); c.fill()
        A = arr(s1)
        s2, c = self.layers(z, x0, y0)                                       # cups put down on the table
        if T(5) - 0.6 <= t < T(9): rect(c, 680, 1418, 720, 1478, (0.92, 0.95, 1.0), 3, 4); rect(c, 683, 1440, 717, 1476, (0.62, 0.42, 0.25), 0)
        B = arr(s2)
        img = self.comp(self.bg, (A, False), (self.fg, True), (B, False), M=M)
        if t >= v1.END_CARD:
            u = smooth((t - v1.END_CARD) / 0.5); img = img * (1 - u) + end_card(True) * u
        im = Image.fromarray(cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(im)
        col = {"B": (255, 255, 255), "L": (255, 210, 235)}
        if t < v1.END_CARD:
            for s in self.segs:
                if s["t0"] <= t <= s["t1"] + 0.15:
                    words = s["text"].split(); per = 4; n = math.ceil(len(words) / per)
                    k = min(n - 1, int((t - s["t0"]) / max(0.01, s["t1"] - s["t0"]) * n))
                    d.text((540, 1640), " ".join(words[k * per:(k + 1) * per]), font=F_SUB, fill=col[s["who"]], anchor="mm", stroke_width=7, stroke_fill=(120, 30, 80))
        return im

def impulse_nods(cues, t, decay=0.35):
    v = 0.0
    for c0 in cues[::3]:
        u = t - c0
        if 0 <= u < 1: v += math.exp(-u / decay) * math.sin(min(u, 0.5) / 0.5 * math.pi)
    return v

_CARD = {}
def end_card(as_array=False):
    if "img" not in _CARD:
        g = np.linspace(0, 1, H)[:, None, None]
        base = np.broadcast_to(np.array([247, 200, 233], np.float32) * (1 - g) + np.array([236, 150, 210], np.float32) * g, (H, W, 3)).astype(np.uint8)
        im = Image.fromarray(base); d = ImageDraw.Draw(im)
        big = ImageFont.truetype(FONT + "Inter-ExtraBold.otf", 92); mid = ImageFont.truetype(FONT + "Inter-Medium.otf", 44); sm = ImageFont.truetype(FONT + "Inter-Bold.otf", 46)
        for k, ln in enumerate(("Pretty, Polite", "& Not to Be", "Played With")): d.text((540, 700 + k * 110), ln, font=big, fill=(255, 255, 255), anchor="mm")
        for k, ln in enumerate(("A girl's guide to confidence,", "boundaries and self-respect.")): d.text((540, 1080 + k * 60), ln, font=mid, fill=(120, 40, 90), anchor="mm")
        d.rounded_rectangle([360, 1240, 720, 1330], 45, fill=(255, 255, 255)); d.text((540, 1285), "Link in bio", font=sm, fill=(200, 60, 140), anchor="mm")
        _CARD["img"] = im; _CARD["arr"] = cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR).astype(np.float32)
    return _CARD["arr"] if as_array else _CARD["img"]

if __name__ == "__main__":
    if "--audio" in sys.argv: v1.mix(sys.argv[sys.argv.index("--audio") + 1]); sys.exit()
    ep = Ep(); print("duration", round(ep.dur, 1))
    if "--sheet" in sys.argv:
        ts = [1.0, T(0) + 1, T(1) + 0.5, T(4) + 0.3, E(4) + 0.5, T(8) + 0.5, T(13) + 0.3, T(15) + 0.5, T(19) + 0.5, T(20) - 0.2, T(21) + 0.5, T(22) + 0.5,
              T(24) + 2, T(26) + 1, T(27) - 0.6, v1.CHEERS_T + 0.9, v1.END_CARD + 1.5]
        sheet = Image.new("RGB", (180 * 9, 320 * 2))
        for k, t in enumerate(ts): sheet.paste(ep.frame(t).resize((180, 320)), ((k % 9) * 180, (k // 9) * 320))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1]); sys.exit()
    out = sys.argv[1]; part = (0, 1)
    if "--part" in sys.argv: k = sys.argv.index("--part"); part = (int(sys.argv[k + 1]), int(sys.argv[k + 2]))
    n = int(ep.dur * FPS); a, b = n * part[0] // part[1], n * (part[0] + 1) // part[1]
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): pr.stdin.write(np.asarray(ep.frame(fi / FPS)).tobytes())
    pr.stdin.close(); pr.wait(); print("done", out, a, b)
