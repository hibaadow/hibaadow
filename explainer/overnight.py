"""EXPLAINER (infographic style): "What Happens to a Plane Overnight", Part 1.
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
NAVY, LINE, DIM, ORANGE, GREEN = (0.03, 0.06, 0.14), (0.86, 0.92, 0.98), (0.33, 0.43, 0.58), (0.35, 0.85, 1.0), (0.35, 0.9, 0.55)
TITLE = ("What Happens to a Plane", "Overnight")

SCENES = [
    ("gate", "When the last passenger walks off at midnight, the plane doesn't go to sleep. Its night shift is just beginning."),
    ("clean", "First, the cleaners. A team can clean an entire cabin in about an hour: seat pockets, tray tables, carpets, and every toilet."),
    ("catering", "Catering trucks take away every used trolley, and replace them with fresh ones for tomorrow's flights."),
    ("service", "Then the less glamorous trucks arrive. The toilets are emptied, and the fresh water tanks are refilled."),
    ("techlog", "Engineers check the tech log, the plane's diary. Every fault the crew reported has to be fixed, or safely deferred, before the next flight."),
    ("walk", "Out on the ramp, they walk around the aircraft with torches: tires, brakes, engine blades, oil levels, and anything that looks out of place."),
    ("navdata", "Every twenty eight days, the plane's navigation database gets updated, so it knows about new routes, changed procedures, and new obstacles."),
    ("fuel", "If it's flying early, it might be refuelled overnight. Fuel is planned by weight, not by volume, for the exact route, plus reserves."),
    ("deice", "In winter, there's one more job before sunrise: de-icing. Even a thin layer of frost on the wings can change how they create lift."),
    ("never", "But many planes don't get a night off at all. Long-haul jets can fly for most of the day, which is why every hour on the ground is planned to the minute."),
    ("outro", "By the time you board at six A M, the plane has been cleaned, restocked, checked and updated, while you were asleep. So what happens when they find something that can't be fixed overnight? That's Part 2."),
]
SUBS = {"navdata": "Every 28 days, the plane’s navigation database gets updated, so it knows about new routes, changed procedures, and new obstacles.",
        "outro": "By the time you board at 6 a.m., the plane has been cleaned, restocked, checked and updated, while you were asleep. So what happens when they find something that can’t be fixed overnight? That’s Part 2."}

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
CY = ORANGE; PANEL = (0.06, 0.1, 0.2); RED = (1.0, 0.4, 0.4)
def card(c, x, y, w, h, v=1.0, col=LINE):
    rrect(c, x, y, w, h, 12); fill(c, PANEL, v, keep=True); stroke(c, 2.5, col, v)

def plane(c, x, y, s=1.0, cut=False):
    """side view, nose to the right"""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-430, -10); c.line_to(-470, -120); c.line_to(-420, -120); c.line_to(-350, -40); c.close_path(); fill(c, (0.75, 0.82, 0.92), keep=True); stroke(c, 2.5, (0.1, 0.12, 0.2))
    c.move_to(-440, 0); c.curve_to(-450, -30, -430, -50, -390, -55); c.line_to(360, -55); c.curve_to(440, -50, 470, -20, 460, 0)
    c.curve_to(450, 20, 420, 28, 360, 30); c.line_to(-380, 30); c.curve_to(-420, 28, -440, 15, -440, 0); c.close_path()
    fill(c, (0.88, 0.92, 0.97), keep=True); stroke(c, 3, (0.1, 0.12, 0.2))
    for k in range(20): c.arc(-330 + k * 34, -28, 6, 0, 2 * math.pi); fill(c, (1, 0.9, 0.55) if cut else (0.3, 0.45, 0.65))
    c.move_to(395, -40); c.line_to(430, -40); c.line_to(440, -25); c.line_to(400, -25); c.close_path(); fill(c, (0.2, 0.3, 0.45))
    rrect(c, -80, 30, 150, 40, 18); fill(c, (0.7, 0.76, 0.86), keep=True); stroke(c, 2.5, (0.1, 0.12, 0.2))
    for wx in (-260, 250): c.move_to(wx, 30); c.line_to(wx, 70); stroke(c, 4, (0.1, 0.12, 0.2)); c.arc(wx, 78, 12, 0, 2 * math.pi); fill(c, (0.1, 0.12, 0.2))
    c.restore()

def gauge(c, x, y, title, val, col=None, w=260):
    col = col or CY; card(c, x, y, w, 80); label(c, x + 16, y + 22, title, 13, DIM, True)
    c.rectangle(x + 16, y + 44, w - 32, 18); stroke(c, 2, DIM); c.rectangle(x + 18, y + 46, (w - 36) * max(0, min(1, val)), 14); fill(c, col)

def ground(c): c.move_to(0, 470); c.line_to(1080, 470); stroke(c, 2, DIM)

def sc_gate(c, u, t):
    ground(c); plane(c, 470, 400, 0.95, cut=u < 0.5)
    c.rectangle(890, 200, 190, 150); stroke(c, 3, DIM); c.move_to(890, 300); c.line_to(840, 345); c.line_to(790, 350); stroke(c, 10, (0.2, 0.3, 0.45))
    for k in range(8):
        x = 820 + 300 * ease((u - k * 0.06) / 0.35)
        if 820 < x < 1060: c.arc(x, 330, 6, 0, 2 * math.pi); fill(c, LINE)
    label(c, 60, 80, "LAST PASSENGER OFF", 14, DIM, True); label(c, 60, 115, "00:12", 30, CY, True)

def sc_clean(c, u, t):
    c.save(); c.translate(0, 40); plane(c, 540, 330, 1.05, cut=True); c.restore()
    v = ease(u / 0.85); x0 = 540 - 345; c.rectangle(x0, 315, 690 * v, 30); fill(c, CY, 0.25)
    c.move_to(x0 + 690 * v, 300); c.line_to(x0 + 690 * v, 360); stroke(c, 3, CY)
    gauge(c, 70, 80, "CABIN CLEAN", v); label(c, 360, 125, f"{int(v * 100)}%", 26, CY, True)
    for k, txt in enumerate(("SEAT POCKETS", "TRAY TABLES", "CARPETS", "TOILETS")):
        if u > 0.15 + k * 0.17: label(c, 120 + k * 230, 520, "✓ " + txt, 16, LINE, True, mono=False)

def sc_catering(c, u, t):
    ground(c); plane(c, 380, 400, 0.85)
    lift = 120 * ease(u / 0.3)
    c.rectangle(720, 400, 260, 60); fill(c, (0.15, 0.22, 0.34), keep=True); stroke(c, 3)
    for wx in (760, 940): c.arc(wx, 465, 14, 0, 2 * math.pi); fill(c, LINE)
    c.move_to(760, 400); c.line_to(820, 400 - lift); stroke(c, 4, DIM); c.move_to(900, 400); c.line_to(840, 400 - lift); stroke(c, 4, DIM)
    c.rectangle(700, 330 - lift, 240, 80); fill(c, (0.88, 0.92, 0.97), keep=True); stroke(c, 3, (0.1, 0.12, 0.2)); label(c, 820, 370 - lift, "CATERING", 16, (0.1, 0.12, 0.2), True, "c")
    for k in range(4):                                                                       # trolleys: used ones leave, fresh ones arrive
        v = ease((u - 0.35 - k * 0.1) / 0.15)
        x = 560 + k * 45; y = 120
        c.rectangle(x, y, 32, 52); fill(c, (0.5, 0.55, 0.65) if v < 0.5 else CY, 0.9)
    label(c, 560, 100, "USED  →  FRESH", 14, DIM, True)

def sc_service(c, u, t):
    ground(c); plane(c, 540, 380, 0.9)
    for k, (x, title, a0, a1, col) in enumerate(((150, "WASTE TANK", 1.0, 0.0, (0.7, 0.55, 0.35)), (650, "FRESH WATER", 0.2, 1.0, CY))):
        v = ease((u - 0.15 - k * 0.15) / 0.5); gauge(c, x, 80, title, a0 + (a1 - a0) * v, col, 280)
        c.rectangle(x + 40, 410, 180, 55); fill(c, (0.15, 0.22, 0.34), keep=True); stroke(c, 3)
        c.move_to(x + 130, 410); c.curve_to(x + 130, 380, 540 + (k * 2 - 1) * 120, 400, 540 + (k * 2 - 1) * 120, 405); stroke(c, 4, col)

def sc_techlog(c, u, t):
    card(c, 250, 70, 580, 470); label(c, 280, 110, "TECH LOG · EI-NXT", 18, CY, True)
    items = [("Seat 23C recline stuck", "FIXED"), ("Reading light 14A", "FIXED"), ("Galley oven 2", "DEFERRED*"), ("Lav 3 tap slow", "FIXED")]
    for k, (a_, b_) in enumerate(items):
        y = 170 + k * 80; label(c, 280, y, a_, 20, LINE, True, mono=False)
        if u > 0.2 + k * 0.17: label(c, 800, y, b_, 18, GREEN if b_ == "FIXED" else (1, 0.75, 0.3), True, "r")
        c.move_to(280, y + 30); c.line_to(800, y + 30); stroke(c, 1, DIM)
    if u > 0.85: label(c, 280, 510, "*allowed by the rules, logged with a time limit", 13, DIM, mono=False)

def sc_walk(c, u, t):
    ground(c); plane(c, 540, 380, 1.0)
    x = 120 + 840 * ease(u / 0.9)
    c.move_to(x, 470); c.line_to(x + 160, 300); c.line_to(x + 230, 360); c.close_path(); c.set_source_rgba(1, 0.95, 0.6, 0.25); c.fill()
    c.arc(x, 440, 9, 0, 2 * math.pi); stroke(c, 3); c.move_to(x, 449); c.line_to(x, 470); stroke(c, 3)
    for k, (px, py, txt) in enumerate(((280, 470, "TIRES"), (300, 455, "BRAKES"), (465, 430, "ENGINE BLADES"), (560, 410, "OIL"), (820, 330, "PROBES"))):
        if x > px - 60: hl_box(c, px - 30, py - 30, 60, 40, min(1, (x - px + 60) / 60)); label(c, px, py - 80 - (k % 2) * 30, txt, 14, CY, True, "c")

def sc_navdata(c, u, t):
    card(c, 120, 140, 300, 200); label(c, 150, 180, "NAV DATABASE", 15, DIM, True); label(c, 150, 230, "CYCLE 2701", 26, CY, True); label(c, 150, 280, "VALID 28 DAYS", 15, LINE, True)
    v = ease((u - 0.15) / 0.6); poly(c, [(420, 240), (640, 240)], 3, CY, 1, [6, 8])
    c.arc(420 + 220 * ((t * 0.8) % 1), 240, 6, 0, 2 * math.pi); fill(c, CY)
    card(c, 640, 120, 320, 240); label(c, 670, 160, "FLIGHT COMPUTER", 15, DIM, True); gauge(c, 660, 210, "LOADING", v, CY, 280)
    if u > 0.8: label(c, 800, 330, "UPDATED ✓", 22, GREEN, True, "c", mono=False)
    for k, txt in enumerate(("NEW ROUTES", "CHANGED PROCEDURES", "NEW OBSTACLES")):
        if u > 0.3 + k * 0.15: label(c, 140 + k * 300, 450, "+ " + txt, 17, LINE, True)

def sc_fuel(c, u, t):
    ground(c); plane(c, 470, 380, 0.85)
    c.rectangle(760, 400, 260, 65); fill(c, (0.15, 0.22, 0.34), keep=True); stroke(c, 3); label(c, 890, 432, "FUEL", 18, CY, True, "c")
    c.move_to(760, 440); c.curve_to(700, 440, 640, 430, 560, 420); stroke(c, 5, CY)
    v = ease((u - 0.1) / 0.7); card(c, 60, 70, 380, 150)
    label(c, 85, 105, "BLOCK FUEL (EXAMPLE)", 14, DIM, True); label(c, 85, 160, f"{int(18400 * v):,} kg", 36, CY, True); label(c, 85, 200, "TRIP + RESERVES", 14, LINE, True)

def sc_deice(c, u, t):
    ground(c)
    wing = [(160, 360), (900, 300), (940, 330), (200, 400)]
    c.move_to(*wing[0]); [c.line_to(*p) for p in wing[1:]]; c.close_path(); fill(c, (0.85, 0.9, 0.96), keep=True); stroke(c, 3, (0.1, 0.12, 0.2))
    frost = 1 - ease((u - 0.3) / 0.5); c.move_to(*wing[0]); [c.line_to(*p) for p in wing[1:]]; c.close_path(); c.set_source_rgba(1, 1, 1, 0.6 * frost); c.fill()
    c.rectangle(700, 410, 220, 55); fill(c, (0.15, 0.22, 0.34), keep=True); stroke(c, 3)
    bx = 760 - 500 * ease((u - 0.25) / 0.6); c.move_to(810, 410); c.line_to(bx + 60, 240); stroke(c, 5, DIM)
    if 0.25 < u < 0.9:
        for k in range(14): c.arc(bx + 60 + (k % 5) * 10 - 20, 250 + k * 9, 4, 0, 2 * math.pi); c.set_source_rgba(1, 0.6, 0.2, 0.8); c.fill()
    for k in range(30): x_ = (k * 97 + t * 30) % 1080; y_ = (k * 53 + t * 60) % 470; c.arc(x_, y_, 2, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.6); c.fill()
    label(c, 60, 90, "FROST ON WING", 14, DIM, True); label(c, 60, 125, "REMOVED" if u > 0.8 else "LIFT AFFECTED", 24, GREEN if u > 0.8 else RED, True)

def sc_never(c, u, t):
    label(c, 60, 80, "ONE DAY · LONG-HAUL JET (EXAMPLE)", 15, DIM, True)
    for h in range(0, 25, 4): label(c, 80 + h * 38, 440, f"{h:02d}", 13, DIM)
    blocks = [(0, 1.5, "GND"), (1.5, 9.5, "FLIGHT"), (9.5, 11.5, "GND"), (11.5, 20, "FLIGHT"), (20, 24, "GND")]
    for k, (a_, b_, kind) in enumerate(blocks):
        v = ease((u - k * 0.1) / 0.15)
        if v <= 0: continue
        x0, x1 = 80 + a_ * 38, 80 + a_ * 38 + (b_ - a_) * 38 * v
        c.rectangle(x0, 300, x1 - x0, 90); fill(c, CY if kind == "FLIGHT" else (0.3, 0.35, 0.45), 0.85)
        label(c, (x0 + x1) / 2, 345, kind, 14, (0.02, 0.05, 0.12) if kind == "FLIGHT" else LINE, True, "c")
    if u > 0.6: label(c, 540, 520, "GROUND TIME: PLANNED TO THE MINUTE", 18, CY, True, "c")

def sc_outro(c, u, t):
    for k, it in enumerate(("CLEANED", "RESTOCKED", "CHECKED", "UPDATED")):
        if u > 0.05 + k * 0.1: label(c, 140 + k * 220, 120, "✓ " + it, 22, GREEN, True, mono=False)
    plane(c, 540, 300, 0.7, cut=True)
    if u > 0.55:
        v = ease((u - 0.55) / 0.1); rrect(c, 200, 410, 680, 120, 14); fill(c, PANEL, v, keep=True); stroke(c, 3, CY, v)
        label(c, 540, 450, "PART 2", 18, CY, True, "c"); label(c, 540, 492, "WHEN IT CAN'T BE FIXED OVERNIGHT", 24, LINE, True, "c")

DRAW = {n: globals()["sc_" + n] for n, _ in SCENES}

# ---------------------------------------------------------------- frame assembly
rnd = random.Random(3); STARS = [(rnd.uniform(0, PW), rnd.uniform(0, PH), rnd.uniform(0.6, 1.8)) for _ in range(140)]

def panel(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    g = cairo.LinearGradient(0, 0, 0, PH); g.add_color_stop_rgb(0, 0.02, 0.04, 0.11); g.add_color_stop_rgb(1, 0.05, 0.09, 0.2); c.rectangle(0, 0, PW, PH); c.set_source(g); c.fill()
    for x, y, r in STARS: c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.25 + 0.15 * math.sin(t * 2 + x)); c.fill()
    k = 0
    for i, s_ in enumerate(SEGS):
        if t >= s_["s0"]: k = i
    s_ = SEGS[k]; nxt = SEGS[k + 1]["s0"] if k + 1 < len(SEGS) else DUR
    u = (t - s_["s0"]) / max(0.1, nxt - s_["s0"])
    c.save(); DRAW[s_["name"]](c, max(0.0, min(1.0, u)), t); c.restore()
    label(c, 20, 22, "NIGHT SHIFT", 13, DIM, True); c.arc(122, 22, 5, 0, 2 * math.pi); c.set_source_rgb(1, 0.3, 0.3); c.fill(); label(c, 132, 22, "LIVE", 13, DIM)
    mins = 12 + int(t * 2.9); label(c, PW - 20, 22, f"LOCAL 0{mins // 60}:{mins % 60:02d}  |  AIRCRAFT EI-NXT", 13, DIM, anchor="r")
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
    d.text((540, PY - 260), "PART 1", font=F_PART, fill=(90, 215, 255), anchor="mm")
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
