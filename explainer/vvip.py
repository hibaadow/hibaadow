"""EXPLAINER (infographic style): "How Luxury Hotels Prepare for VVIP Guests", Part 1.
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
NAVY, LINE, DIM, ORANGE, GREEN = (0.05, 0.05, 0.08), (0.93, 0.9, 0.84), (0.5, 0.46, 0.38), (0.95, 0.78, 0.38), (0.35, 0.9, 0.55)
TITLE = ("How Luxury Hotels Prepare", "for VVIP Guests")

SCENES = [
    ("arrival", "When a VVIP checks into a luxury hotel, it looks effortless. A smile, a key, and the door opens. But that moment can take weeks to prepare."),
    ("profile", "It starts with a profile. Hotels keep notes on returning guests: their favorite pillow, the temperature they sleep at, the drink they order, even the newspaper they read."),
    ("homework", "For a first-time guest, the team does its homework: past stays at other hotels, public interviews, and quiet calls to the guest's assistant."),
    ("suite", "Then the suite is rebuilt around them. The minibar is restocked with their favorites. Flowers they're allergic to disappear. Some hotels even swap the artwork, or the mattress."),
    ("security", "Security is planned like an operation. A private entrance, a reserved elevator, sometimes an entire floor blocked off, and the guest checked in under a different name."),
    ("briefing", "Before arrival, staff get a briefing. Everyone learns the guest's name, their preferences, and the rules: no photos, no autographs, no staring, and nothing shared online."),
    ("nda", "Many staff sign non-disclosure agreements. Discretion isn't a bonus. It's the job."),
    ("checkin", "On arrival, there's no front desk. Check-in happens in the suite, and the butler already knows how they take their coffee."),
    ("invisible", "During the stay, the goal is to be invisible. Housekeeping works when the guest is out, and requests are handled before anyone has to ask twice."),
    ("never", "And the golden rule? Never say no. If something seems impossible, the answer is: let me see what I can do."),
    ("outro", "Every detail gets logged for next time. Which raises a question. What's the most outrageous request a hotel has ever said yes to? That's Part 2."),
]
SUBS = {}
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
GOLD = ORANGE; PANEL = (0.1, 0.09, 0.13)
def card(c, x, y, w, h, v=1.0, col=LINE):
    rrect(c, x, y, w, h, 12); fill(c, PANEL, v, keep=True); stroke(c, 2.5, col, v)

def tower(c, x, y, floors=12, glow=-1, block=-1):
    for k in range(floors):
        fy = y - k * 32; c.rectangle(x, fy - 30, 260, 30)
        fill(c, GOLD if k == glow else (0.75, 0.2, 0.25) if k == block else (0.13, 0.12, 0.17), 0.85 if k in (glow, block) else 1, keep=True); stroke(c, 1.5, DIM)
        for w_ in range(6): c.rectangle(x + 15 + w_ * 40, fy - 22, 22, 14); fill(c, (1, 0.9, 0.6) if (k * 7 + w_) % 5 == 0 else (0.25, 0.24, 0.3))

def sc_arrival(c, u, t):
    tower(c, 400, 560, 16, glow=15 if u > 0.4 else -1)
    c.move_to(0, 562); c.line_to(1080, 562); stroke(c, 2, DIM)
    x = -260 + 520 * ease(u / 0.5)                                                           # black car arriving
    rrect(c, x, 505, 230, 45, 14); fill(c, (0.08, 0.08, 0.1), keep=True); stroke(c, 2.5); rrect(c, x + 50, 475, 120, 35, 12); fill(c, (0.08, 0.08, 0.1), keep=True); stroke(c, 2.5)
    for wx in (x + 45, x + 185): c.arc(wx, 552, 14, 0, 2 * math.pi); fill(c, (0.3, 0.3, 0.32))
    if u > 0.4: label(c, 690, 80, "PRESIDENTIAL SUITE", 16, GOLD, True); poly(c, [(680, 90), (660, 90), (660, 95)], 2, GOLD)
    label(c, 70, 90, "PREP TIME", 14, DIM, True); label(c, 70, 122, f"{int(1 + 20 * ease(u)):d} DAYS", 26, GOLD, True)

def sc_profile(c, u, t):
    card(c, 160, 90, 760, 440); c.arc(270, 190, 55, 0, 2 * math.pi); stroke(c, 3); c.arc(270, 175, 22, 0, 2 * math.pi); stroke(c, 2.5)
    c.move_to(230, 230); c.curve_to(240, 200, 300, 200, 310, 230); stroke(c, 2.5)
    label(c, 360, 160, "GUEST PROFILE", 16, DIM, True); label(c, 360, 200, "VVIP-01  ·  RETURNING", 22, LINE, True)
    rows = [("PILLOW", "Buckwheat, firm"), ("ROOM TEMP", "19 °C"), ("DRINK", "Sparkling water, no ice"), ("NEWSPAPER", "Financial, printed")]
    for k, (a_, b_) in enumerate(rows):
        v = ease((u - 0.12 - k * 0.15) / 0.12)
        if v > 0: label(c, 200, 290 + k * 55, a_, 15, DIM, True); label(c, 420, 290 + k * 55, b_, 20, GOLD if v > 0.9 else LINE, True); c.move_to(200, 312 + k * 55); c.line_to(880, 312 + k * 55); stroke(c, 1, DIM, v)

def sc_homework(c, u, t):
    srcs = [(70, "PAST STAYS", "3 hotels"), (400, "INTERVIEWS", "likes quiet"), (730, "ASSISTANT", "call booked")]
    for k, (x, a_, b_) in enumerate(srcs):
        v = ease((u - k * 0.2) / 0.18)
        if v <= 0: continue
        card(c, x, 90, 280, 130, v); label(c, x + 20, 125, a_, 16, DIM, True); label(c, x + 20, 175, b_, 22, LINE, True)
        poly(c, [(x + 140, 220), (540, 380)], 3, GOLD, v, [6, 8])
    card(c, 380, 380, 320, 110, ease((u - 0.6) / 0.15), GOLD); label(c, 540, 435, "PROFILE COMPLETE", 20, GOLD, True, "c")

def sc_suite(c, u, t):
    c.rectangle(140, 70, 800, 480); stroke(c, 4)                                                # floor plan
    c.rectangle(560, 110, 330, 230); stroke(c, 2.5, DIM); rrect(c, 620, 150, 210, 160, 10); stroke(c, 3); label(c, 725, 230, "BED", 16, DIM, True, "c")
    rrect(c, 190, 380, 280, 110, 20); stroke(c, 3); label(c, 330, 435, "LOUNGE", 16, DIM, True, "c")
    c.rectangle(190, 110, 140, 90); stroke(c, 3); label(c, 260, 155, "MINIBAR", 14, DIM, True, "c")
    steps = [((190, 110, 140, 90), "RESTOCKED"), ((420, 110, 90, 90), "NO LILIES"), ((560, 110, 330, 230), "NEW MATTRESS"), ((560, 380, 330, 110), "ART SWAPPED")]
    c.arc(465, 155, 28, 0, 2 * math.pi); stroke(c, 3); c.move_to(445, 135); c.line_to(485, 175); stroke(c, 4, (1, 0.4, 0.4)) if u > 0.35 else None
    c.rectangle(600, 400, 250, 70); stroke(c, 3)
    for k, ((x, y, w, h), txt) in enumerate(steps):
        v = ease((u - 0.1 - k * 0.2) / 0.12)
        if v > 0: hl_box(c, x - 6, y - 6, w + 12, h + 12, v); label(c, x, y + h + 24, txt, 14, GOLD, True)

def sc_security(c, u, t):
    tower(c, 100, 560, 14, block=13 if u > 0.45 else -1)
    c.rectangle(370, 120, 40, 440); stroke(c, 3, GOLD if u > 0.25 else DIM)                    # private elevator
    ey = 540 - 400 * ease((u - 0.25) / 0.4); c.rectangle(374, ey - 30, 32, 30); fill(c, GOLD)
    labels = [(0.1, "PRIVATE ENTRANCE", 520), (0.25, "RESERVED ELEVATOR", 300), (0.45, "FLOOR 14 BLOCKED", 130)]
    for th, txt, y in labels:
        if u > th: poly(c, [(410, y), (560, y)], 2, GOLD, 1, [5, 6]); label(c, 575, y, txt, 18, GOLD, True)
    if u > 0.65: card(c, 600, 400, 400, 100, ease((u - 0.65) / 0.1), GOLD); label(c, 620, 430, "CHECKED IN AS", 14, DIM, True); label(c, 620, 470, "MR. A. SMITH", 24, LINE, True)

def sc_briefing(c, u, t):
    for k in range(7):                                                                         # staff line-up
        x = 140 + k * 70; c.arc(x, 380, 16, 0, 2 * math.pi); stroke(c, 3); c.move_to(x, 396); c.line_to(x, 460); stroke(c, 3)
        c.move_to(x - 18, 420); c.line_to(x + 18, 420); stroke(c, 3); c.move_to(x, 460); c.line_to(x - 12, 500); stroke(c, 3); c.move_to(x, 460); c.line_to(x + 12, 500); stroke(c, 3)
    rules = ["NO PHOTOS", "NO AUTOGRAPHS", "NO STARING", "NOTHING ONLINE"]
    card(c, 640, 80, 370, 400)
    label(c, 665, 115, "BRIEFING 08:00", 15, DIM, True)
    for k, r in enumerate(rules):
        v = ease((u - 0.25 - k * 0.12) / 0.1)
        if v > 0:
            y = 175 + k * 75; c.arc(685, y, 16, 0, 2 * math.pi); stroke(c, 3, (1, 0.4, 0.4), v)
            c.move_to(674, y - 11); c.line_to(696, y + 11); stroke(c, 3, (1, 0.4, 0.4), v); label(c, 715, y, r, 20, LINE, True)

def sc_nda(c, u, t):
    card(c, 330, 60, 420, 500); label(c, 540, 110, "NON-DISCLOSURE AGREEMENT", 16, LINE, True, "c")
    for k in range(8): c.move_to(370, 160 + k * 30); c.line_to(710 - (k % 3) * 40, 160 + k * 30); stroke(c, 2, DIM)
    c.move_to(370, 470); c.line_to(600, 470); stroke(c, 2, DIM)
    v = ease((u - 0.2) / 0.35); pts = [(380 + 200 * x / 20, 455 - 18 * math.sin(x * 1.3) - 6 * math.sin(x * 3.1)) for x in range(int(21 * v))]
    if len(pts) > 1: poly(c, pts, 3, LINE)
    if u > 0.6:
        w_ = ease((u - 0.6) / 0.1); c.save(); c.translate(560, 320); c.rotate(-0.2); c.scale(0.6 + 0.4 * w_, 0.6 + 0.4 * w_)
        rrect(c, -150, -36, 300, 72, 10); stroke(c, 6, (1, 0.4, 0.4), w_); label(c, 0, 0, "CONFIDENTIAL", 34, (1, 0.4, 0.4), True, "c"); c.restore()

def sc_checkin(c, u, t):
    c.rectangle(120, 80, 400, 470); stroke(c, 3); label(c, 320, 120, "SUITE 1401", 16, GOLD, True, "c")
    c.rectangle(260, 250, 120, 300); stroke(c, 3); c.arc(360, 400, 6, 0, 2 * math.pi); fill(c, GOLD)
    if u > 0.25: card(c, 600, 120, 360, 190, ease((u - 0.25) / 0.12)); label(c, 625, 155, "CHECK-IN", 14, DIM, True); label(c, 625, 205, "IN SUITE  ✓", 26, GOLD, True, mono=False); label(c, 625, 255, "FRONT DESK: SKIPPED", 15, DIM, True)
    if u > 0.5:
        x, y = 760, 470; rrect(c, x - 45, y - 50, 90, 70, 10); fill(c, (0.95, 0.93, 0.9), keep=True); stroke(c, 3)
        c.arc(x + 50, y - 15, 18, -1.4, 1.4); stroke(c, 4, (0.95, 0.93, 0.9))
        for k in range(3): c.move_to(x - 20 + k * 20, y - 60); c.curve_to(x - 30 + k * 20, y - 80, x - 10 + k * 20, y - 95, x - 20 + k * 20, y - 115); stroke(c, 3, LINE, 0.4 + 0.3 * math.sin(t * 3 + k))
        label(c, 600, 560, "OAT FLAT WHITE, NO SUGAR", 15, GOLD, True)

def sc_invisible(c, u, t):
    c.move_to(80, 300); c.line_to(1000, 300); stroke(c, 3, DIM)
    segs = [(80, 300, "IN"), (300, 560, "OUT"), (560, 760, "IN"), (760, 1000, "OUT")]
    for x0, x1, s_ in segs:
        c.rectangle(x0, 270, x1 - x0, 60); fill(c, GOLD if s_ == "OUT" else (0.2, 0.2, 0.26), 0.35 if s_ == "OUT" else 1); label(c, (x0 + x1) / 2, 300, "GUEST " + s_, 15, LINE, True, "c")
    for k, x in enumerate((330, 420, 500, 800, 880)):
        if u > 0.2 + k * 0.1: c.arc(x, 380, 14, 0, 2 * math.pi); stroke(c, 3, GOLD); label(c, x, 410, "HK", 12, GOLD, True, "c")
    for k, h in enumerate(("08", "11", "14", "17", "20")): label(c, 80 + k * 230, 240, h + ":00", 13, DIM)
    card(c, 160, 450, 340, 100); label(c, 180, 480, "REQUESTS", 14, DIM, True); label(c, 180, 520, f"{int(14 * ease(u / 0.8))}", 28, GOLD, True)
    card(c, 580, 450, 340, 100); label(c, 600, 480, "ASKED TWICE", 14, DIM, True); label(c, 600, 520, "0", 28, GOLD, True)

def sc_never(c, u, t):
    rrect(c, 160, 120, 300, 140, 24); stroke(c, 4); label(c, 310, 190, "NO.", 60, LINE, True, "c", mono=False)
    if u > 0.25: v = ease((u - 0.25) / 0.1); c.move_to(170, 130); c.line_to(170 + 280 * v, 130 + 120 * v); stroke(c, 8, (1, 0.4, 0.4))
    if u > 0.45:
        v = ease((u - 0.45) / 0.15); rrect(c, 360, 320, 580, 150, 24); fill(c, PANEL, v, keep=True); stroke(c, 4, GOLD, v)
        label(c, 650, 375, "LET ME SEE", 34, GOLD, True, "c", mono=False); label(c, 650, 425, "WHAT I CAN DO.", 34, GOLD, True, "c", mono=False)

def sc_outro(c, u, t):
    card(c, 160, 70, 760, 280); label(c, 190, 105, "GUEST PROFILE · UPDATED", 15, DIM, True)
    notes = ["Prefers lounge lights at 30%", "Took the stairs twice", "Loved the room-service fries"]
    for k, n_ in enumerate(notes):
        v = ease((u - 0.05 - k * 0.12) / 0.1)
        if v > 0: label(c, 200, 160 + k * 55, "+ " + n_, 20, GOLD, True)
    if u > 0.55:
        v = ease((u - 0.55) / 0.1); rrect(c, 220, 400, 640, 120, 14); fill(c, PANEL, v, keep=True); stroke(c, 3, GOLD, v)
        label(c, 540, 440, "PART 2", 18, GOLD, True, "c"); label(c, 540, 482, "THE MOST OUTRAGEOUS 'YES'", 24, LINE, True, "c")

DRAW = {n: globals()["sc_" + n] for n, _ in SCENES}

# ---------------------------------------------------------------- frame assembly
rnd = random.Random(3); STARS = [(rnd.uniform(0, PW), rnd.uniform(0, PH), rnd.uniform(0.6, 1.8)) for _ in range(140)]

def panel(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    g = cairo.LinearGradient(0, 0, 0, PH); g.add_color_stop_rgb(0, 0.04, 0.04, 0.07); g.add_color_stop_rgb(1, 0.09, 0.08, 0.12); c.rectangle(0, 0, PW, PH); c.set_source(g); c.fill()
    for x, y, r in STARS: c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.25 + 0.15 * math.sin(t * 2 + x)); c.fill()
    k = 0
    for i, s_ in enumerate(SEGS):
        if t >= s_["s0"]: k = i
    s_ = SEGS[k]; nxt = SEGS[k + 1]["s0"] if k + 1 < len(SEGS) else DUR
    u = (t - s_["s0"]) / max(0.1, nxt - s_["s0"])
    c.save(); DRAW[s_["name"]](c, max(0.0, min(1.0, u)), t); c.restore()
    label(c, 20, 22, "GUEST OPS", 13, DIM, True); c.arc(122, 22, 5, 0, 2 * math.pi); c.set_source_rgb(1, 0.3, 0.3); c.fill(); label(c, 132, 22, "LIVE", 13, DIM)
    mins = 42 + int(t * 3); label(c, PW - 20, 22, f"LOCAL 1{7 + mins // 60}:{mins % 60:02d}  |  GUEST VVIP-01", 13, DIM, anchor="r")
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
    d.text((540, PY - 260), "PART 1", font=F_PART, fill=(242, 199, 97), anchor="mm")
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
