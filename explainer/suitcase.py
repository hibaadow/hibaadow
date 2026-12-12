"""EXPLAINER (infographic style): "What Happens to Your Suitcase After Check-In", Part 1.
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
F_PART = ImageFont.truetype(FONT + "Inter-ExtraBold.otf", 46); F_TITLE = ImageFont.truetype(FONT + "Inter-Bold.otf", 52)
F_SUBT = ImageFont.truetype(FONT + "Inter-Medium.otf", 30)
NAVY, LINE, DIM, ORANGE, GREEN = (0.04, 0.09, 0.19), (0.85, 0.9, 0.97), (0.35, 0.45, 0.6), (1.0, 0.65, 0.2), (0.35, 0.9, 0.55)
TITLE = ("What Happens to Your Suitcase", "After Check-In")

SCENES = [
    ("checkin", "You hand over your suitcase, watch it slide away on the belt... and that's the last you'll see of it for hours."),
    ("network", "But behind that wall, your bag is starting a journey through one of the most complicated machines in the entire airport."),
    ("scanner", "First, the tag. Its barcode gets read by a ring of laser scanners, from every angle, in a fraction of a second."),
    ("data", "That ten digit number links your bag to your flight, your booking, and you."),
    ("ct", "Next comes security. Every checked bag goes through a scanner that builds a three dimensional image of everything inside."),
    ("review", "If the computer spots something it doesn't recognise, the image is sent to a human screener. Most bags are cleared in seconds."),
    ("sorting", "Then the sorting begins. Bags race along conveyors and switch tracks like trains. In some airports, they move at up to ten meters per second."),
    ("store", "Check in early, and your bag might wait in an early bag store: a giant automated shelf that can hold thousands of suitcases."),
    ("loading", "Closer to departure, it's sent to your gate's loading area, packed into a container or a cart, and lifted into the hold."),
    ("hold", "And no, the hold isn't a freezing, airless box. It's pressurized, and part of it can be heated, which is how pets can travel down there."),
    ("outro", "So your suitcase gets scanned, sorted and tracked more times than you'll check your phone at the gate. Which raises a question. If the system is this good... how do bags still get lost?"),
]
SUBS = {"data": "That 10-digit number links your bag to your flight, your booking, and you.",
        "ct": "Next comes security. Every checked bag goes through a scanner that builds a 3D image of everything inside.",
        "sorting": "Then the sorting begins. Bags race along conveyors and switch tracks like trains. In some airports, they move at up to 10 m/s."}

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
    c.move_to(x + dx - e.x_bearing, y - e.height / 2 - e.y_bearing); c.set_source_rgb(*col); c.show_text(s)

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
def sc_checkin(c, u, t):
    c.rectangle(80, 330, 380, 120); fill(c, (0.12, 0.2, 0.32), keep=True); stroke(c, 3)            # desk
    rrect(c, 300, 250, 120, 80, 6); fill(c, (0.08, 0.14, 0.24), keep=True); stroke(c, 3); label(c, 360, 290, "BAG DROP", 14, ORANGE, True, "c")
    belt(c, 120, 900, 470, t)
    c.rectangle(860, 240, 200, 260); fill(c, (0.1, 0.16, 0.27), keep=True); stroke(c, 3)            # wall + flaps
    for k in range(5): c.rectangle(870 + k * 18, 330, 14, 140); fill(c, (0.2, 0.3, 0.45))
    x = 200 + 700 * ease((u - 0.15) / 0.75)
    if x < 880: bag(c, x, 448, 1.6)
    ty = 330 + 60 * ease(u / 0.2); c.rectangle(240, 250 + 0, 34, max(0, ty - 250)); fill(c, (1, 1, 1), 0.9)   # tag printing
    label(c, 360, 560, "LAST SEEN 06:42", 14, DIM, anchor="c")

NET = [[(40, 300), (260, 300), (260, 160), (560, 160), (560, 420), (1040, 420)], [(40, 300), (420, 300), (420, 520), (900, 520), (900, 230), (1040, 230)],
       [(260, 160), (260, 60), (760, 60), (760, 300), (1040, 300)], [(560, 420), (560, 560), (1040, 560)]]
def network(c, t, reveal=1.0, speed=0.08, cols=None):
    for k, pts in enumerate(NET): poly(c, pts, 10, (0.16, 0.24, 0.37), reveal); poly(c, pts, 2, DIM, reveal)
    for k in range(18):
        pts = NET[k % 4]; p = path_point(pts, t * speed * (1 + 0.15 * (k % 3)) + k / 18)
        bag(c, p[0], p[1], 0.55, cols[k % len(cols)] if cols else ((0.95, 0.55, 0.3), (0.4, 0.7, 0.95), (0.9, 0.85, 0.4))[k % 3], False)

def sc_network(c, u, t):
    network(c, t, ease(u / 0.6))
    w = 1080 * (1 - ease(u / 0.35)); c.rectangle(0, 0, w, PH); fill(c, (0.1, 0.16, 0.27))           # wall sliding away
    if u > 0.5: label(c, 540, 585, "MILES OF CONVEYOR BELTS", 15, ORANGE, True, "c")

def sc_scanner(c, u, t):
    belt(c, 0, 1080, 400, t, 80)
    cx = 540; c.arc(cx, 330, 150, math.pi, 2 * math.pi); stroke(c, 18, (0.16, 0.24, 0.37)); c.arc(cx, 330, 150, math.pi, 2 * math.pi); stroke(c, 3)
    bx = -60 + 1200 * u; bag(c, bx, 378, 1.5)
    for k in range(9):
        a = math.pi + (k + 0.5) * math.pi / 9; px, py = cx + 150 * math.cos(a), 330 + 150 * math.sin(a)
        if abs(bx - cx) < 160: c.move_to(px, py); c.line_to(bx + 18, 372); stroke(c, 1.5, (1, 0.25, 0.3), 0.6 + 0.4 * math.sin(t * 30 + k))
    rrect(c, 760, 70, 280, 120, 10); fill(c, (0.08, 0.14, 0.24), keep=True); stroke(c, 2)            # barcode inset
    for k in range(40):
        w_ = 2 + (k * 7919 % 3); c.rectangle(780 + k * 6, 85, w_, 60); fill(c, (1, 1, 1))
    label(c, 900, 168, "0125 123456", 18, LINE, True, "c")
    label(c, 70, 90, "SCAN 360°", 18, ORANGE, True); label(c, 70, 118, "READ TIME < 0.1 s", 14, DIM)

def sc_data(c, u, t):
    cards = [(80, "TAG", "0125 123456"), (420, "FLIGHT", "EI 105 · 08:15"), (760, "PASSENGER", "SEAT 23A")]
    for k, (x, a_, b_) in enumerate(cards):
        v = ease((u - k * 0.22) / 0.2)
        if v <= 0: continue
        c.save(); c.translate(0, 20 * (1 - v)); rrect(c, x, 220, 240, 150, 12); fill(c, (0.08, 0.14, 0.24), v, keep=True); stroke(c, 3, ORANGE if k == 2 else LINE, v)
        label(c, x + 20, 255, a_, 16, DIM, True); label(c, x + 20, 310, b_, 22, LINE, True); c.restore()
        if k: poly(c, [(x - 100, 295), (x, 295)], 3, ORANGE, v, [6, 8])
    bag(c, 200, 450, 1.4)

def suitcase_xray(c, cx, cy, s, t, flag=False):
    c.save(); c.translate(cx, cy); c.scale(s, s)
    rrect(c, -120, -80, 240, 160, 16); fill(c, (0.15, 0.4, 0.6), 0.25, keep=True); stroke(c, 3, (0.5, 0.85, 1.0))
    for (x, y, w, h, col) in ((-100, -60, 80, 50, (0.95, 0.6, 0.2)), (-10, -55, 100, 40, (0.4, 0.8, 1.0)), (-95, 5, 60, 60, (0.3, 0.9, 0.5)), (-20, 10, 70, 55, (0.95, 0.6, 0.2))):
        rrect(c, x, y, w, h, 8); fill(c, col, 0.55)
    c.restore()

def sc_ct(c, u, t):
    rrect(c, 330, 150, 420, 300, 30); fill(c, (0.1, 0.16, 0.27), keep=True); stroke(c, 3)
    c.arc(540, 300, 110, t * 4, t * 4 + 4.5); stroke(c, 6, ORANGE); c.arc(540, 300, 130, -t * 3, -t * 3 + 3.5); stroke(c, 3, (0.5, 0.85, 1.0))
    belt(c, 0, 1080, 450, t, 50)
    suitcase_xray(c, 540, 300, 0.75, t)
    label(c, 60, 90, "3D CT SCAN", 20, ORANGE, True); label(c, 60, 120, "SLICES / BAG  ~ 600", 14, DIM)

def sc_review(c, u, t):
    suitcase_xray(c, 330, 300, 1.2, t)
    hl_box(c, 300, 300, 110, 90, ease(u / 0.2))
    if u > 0.25: label(c, 305, 285, "UNKNOWN ITEM", 14, ORANGE, True)
    if u > 0.35:
        poly(c, [(420, 345), (700, 345)], 3, ORANGE, 1, [6, 8])
        rrect(c, 700, 260, 260, 180, 12); fill(c, (0.08, 0.14, 0.24), keep=True); stroke(c, 3); label(c, 830, 290, "SCREENER", 16, DIM, True, "c")
        c.arc(830, 360, 26, 0, 2 * math.pi); stroke(c, 3); c.move_to(790, 420); c.curve_to(800, 390, 860, 390, 870, 420); stroke(c, 3)
    if u > 0.7:
        v = ease((u - 0.7) / 0.1); c.save(); c.translate(330, 300); c.rotate(-0.15); c.scale(0.6 + 0.4 * v, 0.6 + 0.4 * v)
        rrect(c, -110, -32, 220, 64, 10); stroke(c, 6, GREEN, v); label(c, 0, 0, "CLEARED", 34, GREEN, True, "c"); c.restore()

def sc_sorting(c, u, t):
    network(c, t, 1.0, 0.25)
    for k, (x, y) in enumerate(((260, 300), (560, 420), (420, 300), (900, 520))):
        on = int(t * 2 + k) % 2; c.arc(x, y, 9, 0, 2 * math.pi); fill(c, GREEN if on else ORANGE)
    rrect(c, 790, 40, 250, 90, 10); fill(c, (0.08, 0.14, 0.24), keep=True); stroke(c, 2)
    label(c, 810, 70, "BAG SPEED", 14, DIM, True); label(c, 810, 106, f"{min(10.0, 1 + 9 * ease(u / 0.6)):4.1f} m/s", 26, ORANGE, True)

def sc_store(c, u, t):
    rows, cols = 5, 9; filled = int(12 + 33 * ease(u / 0.9))
    for r in range(rows):
        for k in range(cols):
            x, y = 120 + k * 95, 90 + r * 85; c.rectangle(x, y, 80, 60); stroke(c, 2, DIM)
            if r * cols + k < filled: bag(c, x + 40, y + 34, 1.1, ((0.95, 0.55, 0.3), (0.4, 0.7, 0.95), (0.9, 0.85, 0.4))[(r + k) % 3], False)
    r_ = (filled // cols) % rows; sx = 120 + (filled % cols) * 95 + 40
    c.rectangle(sx - 30, 60 + r_ * 85, 60, 8); fill(c, ORANGE)
    label(c, 540, 560, f"STORED: {3200 + filled * 13:,}", 18, ORANGE, True, "c")

def plane_side(c, x, y, s, hold_hl=0.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-420, 0); c.curve_to(-470, -10, -470, -90, -400, -100); c.line_to(380, -100); c.curve_to(470, -95, 490, -20, 440, 0); c.close_path()
    fill(c, (0.85, 0.9, 0.97), keep=True); stroke(c, 3, (0.1, 0.12, 0.2))
    for k in range(18): c.arc(-330 + k * 40, -65, 8, 0, 2 * math.pi); fill(c, (0.3, 0.45, 0.65))
    c.move_to(-410, -40); c.line_to(440, -40); stroke(c, 2, DIM)
    if hold_hl:
        rrect(c, -300, -36, 560, 32, 6); fill(c, ORANGE, 0.35 * hold_hl, keep=True); stroke(c, 3, ORANGE, hold_hl)
    c.move_to(-60, -40); c.line_to(80, 40); c.line_to(150, 40); c.line_to(60, -40); fill(c, (0.75, 0.8, 0.88))
    c.restore()

def sc_loading(c, u, t):
    plane_side(c, 600, 260, 1.0)
    c.move_to(140, 520); c.line_to(420, 520); stroke(c, 3, DIM)
    for k in range(3):                                                                    # cart train
        x = -200 + 520 * ease(u / 0.5) + k * 110; rrect(c, x, 440, 95, 70, 6); fill(c, (0.12, 0.2, 0.32), keep=True); stroke(c, 3)
        c.arc(x + 20, 520, 10, 0, 2 * math.pi); fill(c, LINE); c.arc(x + 75, 520, 10, 0, 2 * math.pi); fill(c, LINE)
    c.move_to(560, 500); c.line_to(700, 270); stroke(c, 12, (0.16, 0.24, 0.37)); c.move_to(560, 500); c.line_to(700, 270); stroke(c, 2, DIM)   # belt loader
    if u > 0.5:
        p = path_point([(560, 490), (700, 262)], ease((u - 0.5) / 0.4)); bag(c, p[0], p[1] - 10, 0.9)

def sc_hold(c, u, t):
    plane_side(c, 540, 330, 1.15, ease(u / 0.3))
    if u > 0.3: label(c, 300, 440, "PRESSURIZED", 18, ORANGE, True)
    if u > 0.5:
        hl_box(c, 640, 290, 150, 40, ease((u - 0.5) / 0.15), (1.0, 0.4, 0.4)); label(c, 640, 460, "HEATED ZONE", 18, (1.0, 0.5, 0.5), True)
        c.save(); c.translate(715, 312); c.scale(0.6, 0.6)                                    # tiny pet carrier
        rrect(c, -30, -20, 60, 40, 6); stroke(c, 3); [c.move_to(-25 + k * 10, -15) or c.line_to(-25 + k * 10, 15) for k in range(6)]; stroke(c, 2); c.restore()

def sc_outro(c, u, t):
    network(c, t, 0.35, 0.12)
    n = int(40 * ease(u / 0.5)); label(c, 540, 220, f"{n}", 120, ORANGE, True, "c", mono=False); label(c, 540, 300, "SCANS, SORTS & TRACKING EVENTS", 18, LINE, True, "c")
    if u > 0.62:
        v = ease((u - 0.62) / 0.1); rrect(c, 240, 400, 600, 110, 14); fill(c, (0.08, 0.14, 0.24), v, keep=True); stroke(c, 3, ORANGE, v)
        label(c, 540, 437, "PART 2", 18, ORANGE, True, "c"); label(c, 540, 475, "HOW DO BAGS STILL GET LOST?", 22, LINE, True, "c")

DRAW = {n: globals()["sc_" + n] for n, _ in SCENES}

# ---------------------------------------------------------------- frame assembly
rnd = random.Random(3); STARS = [(rnd.uniform(0, PW), rnd.uniform(0, PH), rnd.uniform(0.6, 1.8)) for _ in range(140)]

def panel(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    g = cairo.LinearGradient(0, 0, 0, PH); g.add_color_stop_rgb(0, 0.03, 0.07, 0.16); g.add_color_stop_rgb(1, 0.06, 0.12, 0.24); c.rectangle(0, 0, PW, PH); c.set_source(g); c.fill()
    for x, y, r in STARS: c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.25 + 0.15 * math.sin(t * 2 + x)); c.fill()
    k = 0
    for i, s_ in enumerate(SEGS):
        if t >= s_["s0"]: k = i
    s_ = SEGS[k]; nxt = SEGS[k + 1]["s0"] if k + 1 < len(SEGS) else DUR
    u = (t - s_["s0"]) / max(0.1, nxt - s_["s0"])
    c.save(); DRAW[s_["name"]](c, max(0.0, min(1.0, u)), t); c.restore()
    label(c, 20, 22, "BAGTRACK", 13, DIM, True); c.arc(122, 22, 5, 0, 2 * math.pi); c.set_source_rgb(1, 0.3, 0.3); c.fill(); label(c, 132, 22, "LIVE", 13, DIM)
    mins = 42 + int(t * 3); label(c, PW - 20, 22, f"LOCAL 0{6 + mins // 60}:{mins % 60:02d}  |  TAG 0125 123456", 13, DIM, anchor="r")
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
    d.text((540, PY - 260), "PART 1", font=F_PART, fill=(255, 200, 40), anchor="mm")
    for k, ln in enumerate(TITLE): d.text((540, PY - 180 + k * 64), ln, font=F_TITLE, fill=(255, 255, 255), anchor="mm")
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
