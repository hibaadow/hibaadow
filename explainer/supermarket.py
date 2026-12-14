"""EXPLAINER (infographic style): "They’re Quietly Influencing You: How Supermarkets Make You Spend More", Part 1.
Dark-navy cutaway animation in a 16:9 panel inside a vertical frame (title on top, blurred reflection below),
calm narrator, small subtitles, HUD readouts, orange highlight boxes. Narration: Kokoro (am_michael) stand-in;
drop ElevenLabs files into voices/NN.wav to replace it. Everything re-times to the narration.
usage: SCR=<scratch with kokoro/> python suitcase.py out.mp4 [--part k n] | --sheet png | --audio wav"""
import math, os, random, subprocess, sys
import numpy as np, cv2, cairo, soundfile as sf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); SCR = os.environ.get("SCR", "/tmp")
SR = 24000; FPS = 30; W, H = 1080, 1920; PW, PH = 1080, 608; PY = 560
FONT = "/usr/share/fonts/opentype/inter/"
F_PART = ImageFont.truetype(FONT + "Inter-ExtraBold.otf", 46); F_TITLE = ImageFont.truetype(FONT + "Inter-Bold.otf", 44)
F_SUBT = ImageFont.truetype(FONT + "Inter-Medium.otf", 30)
NAVY, LINE, DIM, ORANGE, GREEN = (0.06, 0.07, 0.08), (0.94, 0.94, 0.92), (0.45, 0.47, 0.5), (1.0, 0.72, 0.2), (0.45, 0.85, 0.5)
TITLE = ("They’re Quietly Influencing You:", "How Supermarkets Make You Spend More")

SCENES = [
    ("hook", "You walked in for milk. You walked out with a full basket. That wasn't an accident. Supermarkets are designed, down to the inch, to make you spend more."),
    ("layout", "Ever noticed that milk and eggs are almost always at the back? Everyday essentials are often placed deep in the store, so you walk past everything else to reach them."),
    ("entrance", "The entrance is usually flowers, fruit and vegetables. Bright colours and fresh smells put you in a good mood, and in-store bakeries fill the air with the smell of fresh bread."),
    ("decomp", "Store designers call the first few steps inside the decompression zone. You slow down and settle in. And the trolleys keep getting bigger. Some research suggests bigger trolleys can mean bigger shops."),
    ("music", "Even the music is chosen for you. In one classic study, slower background music made shoppers walk more slowly, and spend more."),
    ("eyelevel", "The priciest brands usually sit at eye level. Cheaper options are often up high, or down low, where you have to look for them. Brands even pay for the best shelf spots."),
    ("kids", "And the products made for children? They're often placed at a child's eye level, not yours."),
    ("endcap", "The displays at the end of each aisle feel like deals. But often, they're simply products a brand paid to promote, and not always cheaper."),
    ("pricing", "Prices ending in ninety nine feel much cheaper than the round number above them. And offers like three for five euros can make you buy three, when you only needed one."),
    ("checkout", "Then comes the queue. Sweets and snacks at the checkout target the last-second impulse, right when you're tired of making decisions."),
    ("outro", "So next time, make a list, eat before you go, and look high and low on the shelf. But supermarkets aren't the only ones doing this. Next, how luxury brands make you feel like you need them. That's Part 2."),
]
SUBS = {"pricing": "Prices ending in .99 feel much cheaper than the round number above them. And offers like 3 for €5 can make you buy three, when you only needed one."}
# ---------------------------------------------------------------- narration + timing
def build():
    segs, t = [], 0.6
    kk = None
    for i, (name, text) in enumerate(SCENES):
        f = os.path.join(HERE, "voices", f"{i:02d}.wav")
        if os.path.exists(f):
            a, sr = sf.read(f, dtype="float32"); a = a.mean(1) if a.ndim > 1 else a
            if sr != SR: a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a).astype(np.float32)
        else:
            if kk is None:
                from kokoro_onnx import Kokoro
                kk = Kokoro(f"{SCR}/kokoro/kokoro-v1.0.onnx", f"{SCR}/kokoro/voices-v1.0.bin")
            a, _ = kk.create(text, voice="am_michael", speed=0.98, lang="en-us"); a = np.asarray(a, np.float32)
        idx = np.where(np.abs(a) > 0.008)[0]; a = a[max(0, idx[0] - 240): idx[-1] + 2400]; a = a / np.abs(a).max() * 0.8
        d = len(a) / SR
        segs.append(dict(name=name, text=SUBS.get(name, text), a=a, t0=t, t1=t + d, s0=t - 0.35, s1=t + d + 0.55))
        t += d + 0.9
    return segs, t + 2.2

SEGS, DUR = build()

# ---------------------------------------------------------------- drawing helpers (panel space 1080x608)
def stroke(c, w=3, col=LINE, a=1.0):
    c.set_source_rgba(*col, a); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def fill(c, col, a=1.0, keep=False):
    c.set_source_rgba(*col, a); c.fill_preserve() if keep else c.fill()

def label(c, x, y, s, size=16, col=LINE, bold=False, anchor="l", mono=True):
    c.select_font_face("DejaVu Sans Mono" if mono else "Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); e = c.text_extents(s)
    dx = {"l": 0, "c": -e.width / 2, "r": -e.width}[anchor]
    c.move_to(x + dx - e.x_bearing, y - e.height / 2 - e.y_bearing); c.set_source_rgb(*col); c.show_text(s); c.new_path()

def bag(c, x, y, s=1.0, col=(0.95, 0.55, 0.3), handle=True):
    c.save(); c.translate(x, y); c.scale(s, s)
    rrect(c, -22, -16, 44, 32, 6); fill(c, col, keep=True); stroke(c, 2.5, (0.1, 0.12, 0.2))
    if handle: c.move_to(-8, -16); c.line_to(-8, -22); c.line_to(8, -22); c.line_to(8, -16); stroke(c, 2.5, (0.1, 0.12, 0.2))
    c.rectangle(10, -6, 9, 16); fill(c, (1, 1, 1)); c.restore()

def path_point(pts, u):
    L = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; tot = sum(L); d = (u % 1) * tot
    for i, l in enumerate(L):
        if d <= l: k = d / l; return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k)
        d -= l
    return pts[-1]

def poly(c, pts, w=3, col=LINE, a=1.0, dash=None):
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]
    if dash: c.set_dash(dash)
    stroke(c, w, col, a); c.set_dash([])

def hl_box(c, x, y, w, h, u, col=ORANGE):
    a = min(1, u * 4); rrect(c, x, y, w, h, 8); stroke(c, 4, col, a)
    c.rectangle(x, y, w, h); c.set_source_rgba(*col, 0.08 * a); c.fill()

def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)

def belt(c, x0, x1, y, t, speed=60):
    c.rectangle(x0, y, x1 - x0, 14); fill(c, (0.15, 0.22, 0.34)); c.rectangle(x0, y, x1 - x0, 14); stroke(c, 2, DIM)
    for k in range(int((x1 - x0) / 30) + 1):
        x = x0 + ((k * 30 + t * speed) % (x1 - x0)); c.move_to(x, y + 2); c.line_to(x, y + 12); stroke(c, 1.5, DIM)

# ---------------------------------------------------------------- scenes  (u = 0..1 through the scene, t = seconds)
AM = ORANGE; PANEL = (0.11, 0.12, 0.13); RED = (1.0, 0.42, 0.4); GRN = (0.45, 0.85, 0.5)
def card(c, x, y, w, h, v=1.0, col=None):
    rrect(c, x, y, w, h, 12); fill(c, PANEL, v, keep=True); stroke(c, 2.5, col or LINE, v)

def appear(u, start, dur=0.12): return ease((u - start) / dur)

def person(c, x, y, s=1.0, col=None, a=1.0):
    col = col or LINE; c.save(); c.translate(x, y); c.scale(s, s)
    c.new_sub_path(); c.arc(0, -150, 22, 0, 2 * math.pi); stroke(c, 3, col, a)
    c.move_to(0, -128); c.line_to(0, -40); c.move_to(-30, -100); c.line_to(30, -100); c.move_to(0, -40); c.line_to(-20, 0); c.move_to(0, -40); c.line_to(20, 0); stroke(c, 3, col, a)
    c.restore()

def trolley(c, x, y, s=1.0, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-70, -60); c.line_to(-50, 0); c.line_to(50, 0); c.line_to(70, -60); c.close_path(); stroke(c, 3, LINE, a)
    for k in range(4): c.move_to(-60 + k * 40, -55); c.line_to(-45 + k * 32, -3); stroke(c, 1.5, DIM, a)
    c.move_to(-70, -60); c.line_to(-95, -80); stroke(c, 3, LINE, a)
    for wx in (-40, 40): c.new_sub_path(); c.arc(wx, 14, 9, 0, 2 * math.pi); stroke(c, 3, LINE, a)
    c.restore()

def item(c, x, y, col, kind=0, s=1.0, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    if kind == 0: rrect(c, -16, -40, 32, 40, 4)
    elif kind == 1: c.new_sub_path(); c.arc(0, -18, 18, 0, 2 * math.pi)
    else: rrect(c, -22, -30, 44, 30, 6)
    fill(c, col, a, keep=True); stroke(c, 2, (0.05, 0.05, 0.06), a); c.restore()

COLS = [(0.95, 0.45, 0.4), (0.4, 0.75, 0.95), (0.95, 0.8, 0.35), (0.55, 0.85, 0.5), (0.85, 0.55, 0.9), (1.0, 0.65, 0.3)]

def sc_hook(c, u, t):
    card(c, 80, 90, 280, 160, appear(u, 0.0)); label(c, 105, 125, "SHOPPING LIST", 14, DIM, True); label(c, 105, 180, "• milk", 26, LINE, True, mono=False)
    n = int(14 * ease((u - 0.2) / 0.6))
    for k in range(n): item(c, 480 + (k % 7) * 70, 420 - (k // 7) * 60, COLS[k % 6], k % 3)
    c.move_to(450, 430); c.line_to(980, 430); stroke(c, 3, LINE)
    if u > 0.75: label(c, 720, 140, "NOT AN ACCIDENT.", 34, AM, True, "c", mono=False)

def floorplan(c, a=1.0):
    c.rectangle(120, 60, 840, 470); stroke(c, 3, LINE, a)
    for k in range(5): c.rectangle(250 + k * 130, 150, 60, 270); fill(c, (0.18, 0.19, 0.21), a, keep=True); stroke(c, 2, DIM, a)
    c.rectangle(470, 520, 140, 14); fill(c, AM, a); label(c, 540, 560, "ENTRANCE", 13, AM, True, "c")

def sc_layout(c, u, t):
    floorplan(c)
    rrect(c, 760, 75, 180, 50, 8); fill(c, (0.4, 0.75, 0.95), keep=True); stroke(c, 2); label(c, 850, 100, "MILK & EGGS", 13, (0.05, 0.05, 0.06), True, "c")
    path = [(540, 520), (540, 470), (220, 470), (220, 110), (360, 110), (360, 470), (490, 470), (490, 110), (620, 110), (620, 470), (750, 470), (750, 100), (840, 100)]
    v = ease((u - 0.1) / 0.75); L = [math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)]; tot = sum(L); d = v * tot; pts = [path[0]]
    for i, l in enumerate(L):
        if d <= 0: break
        k = min(1, d / l); pts.append((path[i][0] + (path[i + 1][0] - path[i][0]) * k, path[i][1] + (path[i + 1][1] - path[i][1]) * k)); d -= l
    if len(pts) > 1: poly(c, pts, 4, AM, 1, [8, 8])
    label(c, 160, 40, f"AISLES PASSED: {min(5, int(v * 6))}", 15, AM, True)

def sc_entrance(c, u, t):
    for k in range(6):                                                         # flowers
        x = 160 + k * 40; c.move_to(x, 470); c.line_to(x, 380); stroke(c, 3, GRN)
        c.new_sub_path(); c.arc(x, 370, 16, 0, 2 * math.pi); fill(c, COLS[k % 6], appear(u, k * 0.05))
    for k in range(8): item(c, 440 + (k % 4) * 45, 470 - (k // 4) * 40, COLS[(k + 2) % 6], 1, 1.0, appear(u, 0.15 + k * 0.03))
    rrect(c, 760, 330, 160, 140, 10); stroke(c, 3); c.rectangle(785, 360, 110, 70); stroke(c, 2, AM); label(c, 840, 450, "BAKERY", 12, DIM, True, "c")
    for k in range(4):
        y0 = 320 - ((t * 40 + k * 30) % 120); c.move_to(800 + k * 25, y0); c.curve_to(790 + k * 25, y0 - 20, 810 + k * 25, y0 - 40, 800 + k * 25, y0 - 60); stroke(c, 3, AM, 0.6)
    if u > 0.55: card(c, 380, 90, 320, 120, appear(u, 0.55), AM); label(c, 540, 125, "MOOD", 15, DIM, True, "c"); label(c, 540, 170, "↑  GOOD", 30, GRN, True, "c", mono=False)

def sc_decomp(c, u, t):
    c.rectangle(120, 380, 840, 150); c.set_source_rgba(1, 0.72, 0.2, 0.12 * appear(u, 0.05)); c.fill()
    label(c, 540, 410, "DECOMPRESSION ZONE", 18, AM, True, "c") if u > 0.1 else None
    person(c, 300 + 120 * ease(u / 0.5), 520, 0.8)
    trolley(c, 600, 240, 0.8, appear(u, 0.4)); trolley(c, 830, 250, 1.4, appear(u, 0.55))
    if u > 0.7: label(c, 715, 330, "BIGGER TROLLEY → BIGGER SHOP*", 16, AM, True, "c"); label(c, 715, 358, "*some research suggests", 12, DIM, mono=False)

def sc_music(c, u, t):
    bpm = int(120 - 50 * ease((u - 0.15) / 0.5)); card(c, 100, 100, 330, 170); label(c, 125, 140, "MUSIC TEMPO", 14, DIM, True); label(c, 125, 210, f"{bpm} BPM", 44, AM, True, mono=False)
    for k in range(8):
        h = 30 + 40 * abs(math.sin(t * (bpm / 30) + k)); c.rectangle(130 + k * 34, 250 - h * 0.6 + 60, 20, h * 0.6); fill(c, AM, 0.5)
    gap = 120 - 55 * ease((u - 0.2) / 0.5)
    for k in range(6): x = 520 + k * gap * 0.75; label(c, x, 380 + (k % 2) * 30, "👣" if False else "•", 40, LINE, True, "c", mono=False)
    label(c, 520, 470, "WALKING SPEED ↓", 18, LINE, True); label(c, 520, 505, "SPENDING ↑ (one classic study)", 15, AM, True)

def shelf_rows(c, highlight=None, kid=False, a=1.0):
    rows = [(120, "TOP: OFTEN CHEAPER"), (230, "EYE LEVEL: PREMIUM"), (340, "KIDS' EYE LEVEL"), (450, "BOTTOM: VALUE")]
    for k, (y, lab) in enumerate(rows):
        c.rectangle(360, y + 60, 620, 10); fill(c, (0.5, 0.45, 0.4), a)
        for j in range(8): item(c, 395 + j * 75, y + 58, COLS[(j + k) % 6], k % 3, 0.9 + (0.2 if k == 1 else 0), a)
        hl = (highlight == k)
        if hl: hl_box(c, 352, y - 10, 636, 82, 1.0)
        label(c, 340, y + 30, lab, 13, AM if hl else DIM, True, "r")

def sc_eyelevel(c, u, t):
    shelf_rows(c, 1 if u > 0.2 else None)
    person(c, 160, 530, 1.4); c.move_to(160, 320); c.line_to(355, 260); c.set_dash([6, 6]); stroke(c, 2, AM, appear(u, 0.15)); c.set_dash([])
    if u > 0.6: card(c, 40, 60, 300, 90, appear(u, 0.6), AM); label(c, 60, 90, "BRANDS PAY FOR", 13, DIM, True); label(c, 60, 125, "THE BEST SPOTS", 20, AM, True)

def sc_kids(c, u, t):
    shelf_rows(c, 2 if u > 0.2 else None)
    person(c, 200, 530, 0.85); c.move_to(200, 400); c.line_to(355, 370); c.set_dash([6, 6]); stroke(c, 2, AM, appear(u, 0.15)); c.set_dash([])
    if u > 0.4:
        for j in range(3): x = 480 + j * 150; c.new_sub_path(); c.arc(x, 380, 22, 0, 2 * math.pi); stroke(c, 3, (1, 0.85, 0.3)); c.new_sub_path(); c.arc(x - 7, 375, 3, 0, 2 * math.pi); c.arc(x + 7, 375, 3, 0, 2 * math.pi); fill(c, (1, 0.85, 0.3))

def sc_endcap(c, u, t):
    for k in range(4): c.rectangle(150 + k * 220, 160, 90, 300); fill(c, (0.18, 0.19, 0.21), keep=True); stroke(c, 2, DIM)
    for k in range(4):
        v = appear(u, 0.1 + k * 0.1); g = 0.5 + 0.5 * math.sin(t * 4 + k)
        rrect(c, 135 + k * 220, 470, 120, 70, 8); fill(c, AM, (0.3 + 0.3 * g) * v, keep=True); stroke(c, 2.5, AM, v); label(c, 195 + k * 220, 505, "PROMO!", 14, (0.05, 0.05, 0.06), True, "c") if v > 0.5 else None
    if u > 0.6: card(c, 300, 60, 480, 80, appear(u, 0.6), RED); label(c, 540, 100, "NOT ALWAYS A DISCOUNT", 22, RED, True, "c")

def tag(c, x, y, txt, col, s=1.0, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-110, -50); c.line_to(80, -50); c.line_to(120, 0); c.line_to(80, 50); c.line_to(-110, 50); c.close_path(); fill(c, (0.97, 0.95, 0.9), a, keep=True); stroke(c, 3, (0.05, 0.05, 0.06), a)
    c.new_sub_path(); c.arc(85, 0, 8, 0, 2 * math.pi); stroke(c, 2, (0.05, 0.05, 0.06), a)
    label(c, -15, 0, txt, 34, col, True, "c", mono=False); c.restore()

def sc_pricing(c, u, t):
    tag(c, 260, 200, "€5.00", (0.4, 0.4, 0.45), 1.0, appear(u, 0.0)); tag(c, 260, 360, "€4.99", RED, 1.1, appear(u, 0.15))
    if u > 0.3: label(c, 460, 360, "← FEELS MUCH CHEAPER", 16, AM, True)
    if u > 0.55:
        v = appear(u, 0.55); rrect(c, 640, 120, 330, 140, 14); fill(c, (0.95, 0.2, 0.25), v, keep=True); stroke(c, 3, (0.05, 0.05, 0.06), v)
        label(c, 805, 190, "3 FOR €5", 40, (1, 1, 1), True, "c", mono=False)
        for k in range(3): item(c, 720 + k * 80, 380, COLS[k], 0, 1.3, appear(u, 0.65 + k * 0.08))
        label(c, 805, 420, "NEEDED: 1", 16, DIM, True, "c")

def sc_checkout(c, u, t):
    c.rectangle(80, 380, 560, 30); fill(c, (0.18, 0.19, 0.21), keep=True); stroke(c, 2)
    for k in range(6): item(c, 120 + ((k * 90 + t * 60) % 500), 378, COLS[k], k % 3)
    c.rectangle(680, 180, 200, 300); stroke(c, 3); label(c, 780, 165, "CHECKOUT TREATS", 13, AM, True, "c")
    for r in range(4):
        for j in range(3): item(c, 720 + j * 60, 240 + r * 70, COLS[(r + j) % 6], 2, 0.9)
    v = ease((u - 0.1) / 0.6); card(c, 80, 90, 460, 110); label(c, 105, 125, "DECISION FATIGUE", 14, DIM, True)
    c.rectangle(105, 150, 410 * v, 24); fill(c, RED); c.rectangle(105, 150, 410, 24); stroke(c, 2)
    if u > 0.75: label(c, 80, 470, "Some countries now limit sweets at checkouts.", 14, DIM, mono=False)

def sc_outro(c, u, t):
    tips = ["MAKE A LIST", "EAT BEFORE YOU GO", "LOOK HIGH AND LOW"]
    for k, tp in enumerate(tips):
        v = appear(u, 0.05 + k * 0.12)
        if v > 0: label(c, 200, 100 + k * 70, "✓  " + tp, 26, GRN, True, mono=False)
    if u > 0.55:
        v = appear(u, 0.55); rrect(c, 180, 360, 720, 140, 14); fill(c, PANEL, v, keep=True); stroke(c, 3, AM, v)
        label(c, 540, 400, "PART 2", 18, AM, True, "c"); label(c, 540, 450, "HOW LUXURY BRANDS MAKE YOU NEED THEM", 22, LINE, True, "c")

DRAW = {n: globals()["sc_" + n] for n, _ in SCENES}

# ---------------------------------------------------------------- frame assembly
rnd = random.Random(3); STARS = [(rnd.uniform(0, PW), rnd.uniform(0, PH), rnd.uniform(0.6, 1.8)) for _ in range(140)]

def panel(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    g = cairo.LinearGradient(0, 0, 0, PH); g.add_color_stop_rgb(0, 0.05, 0.06, 0.07); g.add_color_stop_rgb(1, 0.1, 0.11, 0.12); c.rectangle(0, 0, PW, PH); c.set_source(g); c.fill()
    for x, y, r in STARS: c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.25 + 0.15 * math.sin(t * 2 + x)); c.fill()
    k = 0
    for i, s_ in enumerate(SEGS):
        if t >= s_["s0"]: k = i
    s_ = SEGS[k]; nxt = SEGS[k + 1]["s0"] if k + 1 < len(SEGS) else DUR
    u = (t - s_["s0"]) / max(0.1, nxt - s_["s0"])
    c.save(); DRAW[s_["name"]](c, max(0.0, min(1.0, u)), t); c.restore()
    label(c, 20, 22, "SHOPPER FILE", 13, DIM, True); c.arc(122, 22, 5, 0, 2 * math.pi); c.set_source_rgb(1, 0.3, 0.3); c.fill(); label(c, 132, 22, "LIVE", 13, DIM)
    mins = 42 + int(t * 3); label(c, PW - 20, 22, f"BASKET: €{4 + int(t * 0.5)}.{int(t * 37) % 100:02d}", 13, DIM, anchor="r")
    if t - s_["s0"] < 0.35 and k > 0:                                                    # quick fade between scenes
        c.rectangle(0, 0, PW, PH); c.set_source_rgba(*NAVY, 1 - (t - s_["s0"]) / 0.35); c.fill()
    s.flush(); a = np.ndarray((PH, PW, 4), np.uint8, s.get_data())[..., :3].copy()
    return cv2.cvtColor(a, cv2.COLOR_BGR2RGB)

def frame(t):
    p = panel(t); im = np.zeros((H, W, 3), np.uint8)
    blur = cv2.GaussianBlur(cv2.resize(p, (PW // 4, PH // 4)), (0, 0), 3); blur = cv2.resize(blur, (W, H)); im[:] = (blur * 0.35).astype(np.uint8)
    im[:PY - 40] = (im[:PY - 40] * 0.2).astype(np.uint8)
    im[PY:PY + PH] = p
    ref = cv2.GaussianBlur(p[::-1], (0, 0), 9); im[PY + PH:PY + 2 * PH] = (ref * 0.3).astype(np.uint8)[: H - PY - PH]
    out = Image.fromarray(im); d = ImageDraw.Draw(out)
    d.text((540, PY - 260), "PART 1", font=F_PART, fill=(255, 184, 51), anchor="mm")
    for k, ln in enumerate(TITLE): d.text((540, PY - 185 + k * 58), ln, font=F_TITLE, fill=(255, 255, 255), anchor="mm")
    for s_ in SEGS:
        if s_["t0"] <= t <= s_["t1"] + 0.2:
            words = s_["text"].split(); per = 7; n = math.ceil(len(words) / per)
            k = min(n - 1, int((t - s_["t0"]) / max(0.01, s_["t1"] - s_["t0"]) * n)); txt = " ".join(words[k * per:(k + 1) * per])
            tw = d.textlength(txt, font=F_SUBT); d.rectangle([540 - tw / 2 - 10, PY + PH - 58, 540 + tw / 2 + 10, PY + PH - 16], fill=(0, 0, 0))
            d.text((540, PY + PH - 37), txt, font=F_SUBT, fill=(255, 255, 255), anchor="mm")
    return out

# ---------------------------------------------------------------- sound: narration + soft ambient score + UI blips
def audio():
    n = int(DUR * SR); mix = np.zeros(n, np.float32); tt = np.arange(n) / SR
    pad = sum(np.sin(2 * np.pi * f * tt + p) for f, p in ((110, 0), (164.8, 1), (220, 2), (277.2, 3))) / 4
    mix += (pad * (0.5 + 0.5 * np.sin(2 * np.pi * 0.05 * tt)) * 0.05).astype(np.float32)
    notes = [440, 554.4, 659.3, 880, 659.3, 554.4]
    for k, b in enumerate(np.arange(0, DUR, 0.5)):
        m = int(0.45 * SR); x = np.arange(m) / SR; i = int(b * SR)
        mix[i:i + m] += (np.sin(2 * np.pi * notes[k % 6] * x) * np.exp(-x / 0.25) * 0.018)[: n - i]
    for s_ in SEGS[1:]:
        m = int(0.08 * SR); x = np.arange(m) / SR; i = int(s_["s0"] * SR); mix[i:i + m] += (np.sin(2 * np.pi * 1500 * x) * np.exp(-x / 0.02) * 0.08)[: n - i]
    for s_ in SEGS: i = int(s_["t0"] * SR); mix[i:i + len(s_["a"])] += s_["a"][: n - i]
    return (mix / max(1.0, np.abs(mix).max() / 0.95)).astype(np.float32)

if __name__ == "__main__":
    print("duration", round(DUR, 1))
    if "--audio" in sys.argv: sf.write(sys.argv[sys.argv.index("--audio") + 1], audio(), SR); sys.exit()
    if "--sheet" in sys.argv:
        ts = [s_["t0"] + (s_["t1"] - s_["t0"]) * 0.6 for s_ in SEGS]
        sheet = Image.new("RGB", (180 * 6, 320 * 2))
        for k, t in enumerate(ts): sheet.paste(frame(t).resize((180, 320)), ((k % 6) * 180, (k // 6) * 320))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1]); sys.exit()
    out = sys.argv[1]; part = (0, 1)
    if "--part" in sys.argv: k = sys.argv.index("--part"); part = (int(sys.argv[k + 1]), int(sys.argv[k + 2]))
    n = int(DUR * FPS); a, b = n * part[0] // part[1], n * (part[0] + 1) // part[1]
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): pr.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
    pr.stdin.close(); pr.wait(); print("done", out, a, b)
