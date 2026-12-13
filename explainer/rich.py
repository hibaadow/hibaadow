"""EXPLAINER (infographic style): "How the Ultra-Rich Actually Live", Part 1.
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
TITLE = ("How the Ultra-Rich", "Actually Live")

SCENES = [
    ("hook", "For the ultra-rich, money doesn't just buy nicer things. It buys time, privacy, and a life where almost nothing goes wrong."),
    ("staff", "A large estate can run with a whole team: housekeepers, chefs, drivers, security, and an estate manager who runs it like a small company."),
    ("morning", "Their day is planned before they wake up. The calendar is already sorted, the car is waiting, and breakfast follows a nutritionist's plan."),
    ("office", "Their money is often handled by a family office: a private team of advisers, lawyers and accountants who work for just one family."),
    ("travel", "They rarely queue. Private jets use separate terminals, where checks can take minutes, and the car can sometimes drive right up to the plane."),
    ("homes", "Many own several homes, each staffed and ready, so they can arrive with no luggage. Clothes, toiletries and favourite foods are already there."),
    ("privacy", "Privacy costs extra. Homes may be owned through companies, staff often sign NDAs, and some families never post anything that shows where they are."),
    ("security", "Security is quiet but constant: trained drivers, planned routes with backups, and in some homes, a safe room."),
    ("shopping", "Shopping comes to them. Stores open after hours, personal shoppers send pieces ahead, and the most wanted items can be offered before they ever reach the shop floor."),
    ("time", "Because the real luxury isn't the jet or the yacht. It's never having to wait, never having to explain, and never having to say: I'll do it myself."),
    ("outro", "So who are the people making all of this happen? That's Part 2: the secret world of the staff who keep it all running."),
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
GOLD = ORANGE; PANEL = (0.1, 0.09, 0.13); RED = (1.0, 0.4, 0.4)
def card(c, x, y, w, h, v=1.0, col=LINE):
    rrect(c, x, y, w, h, 12); fill(c, PANEL, v, keep=True); stroke(c, 2.5, col, v)

def appear(u, start, dur=0.12): return ease((u - start) / dur)

def house(c, x, y, s=1.0, col=None):
    col = col or LINE; c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-50, 0); c.line_to(-50, -50); c.line_to(0, -90); c.line_to(50, -50); c.line_to(50, 0); c.close_path(); stroke(c, 3, col)
    c.rectangle(-12, -30, 24, 30); stroke(c, 2.5, col); c.restore()

def sc_hook(c, u, t):
    words = [("TIME", 240), ("PRIVACY", 540), ("ZERO PROBLEMS", 840)]
    for k, (w_, x) in enumerate(words):
        v = appear(u, 0.15 + k * 0.18)
        if v > 0: c.arc(x, 260, 95, 0, 2 * math.pi * v); stroke(c, 4, GOLD); label(c, x, 260, w_, 20 if k < 2 else 16, LINE, True, "c")
    v = ease(u / 0.8); label(c, 540, 470, f"${int(1 + 999 * v):,} MILLION", 34, GOLD, True, "c", mono=False)

def sc_staff(c, u, t):
    card(c, 390, 70, 300, 80, appear(u, 0.0), GOLD); label(c, 540, 110, "ESTATE MANAGER", 18, GOLD, True, "c")
    teams = [("HOUSEKEEPING", 6), ("CHEFS", 2), ("DRIVERS", 3), ("SECURITY", 5), ("GARDENS", 4)]
    for k, (n_, cnt) in enumerate(teams):
        v = appear(u, 0.15 + k * 0.1)
        if v <= 0: continue
        x = 70 + k * 192; poly(c, [(540, 150), (x + 85, 250)], 2, GOLD, v, [5, 6])
        card(c, x, 250, 170, 110, v); label(c, x + 85, 285, n_, 13, DIM, True, "c"); label(c, x + 85, 330, str(cnt), 30, LINE, True, "c")
    if u > 0.7: label(c, 540, 450, f"TOTAL STAFF: {int(20 * appear(u, 0.7, 0.2))}", 22, GOLD, True, "c")

def sc_morning(c, u, t):
    rows = [("06:00", "CALENDAR SORTED"), ("06:30", "CAR WAITING OUTSIDE"), ("07:00", "BREAKFAST: NUTRITIONIST PLAN"), ("07:15", "BRIEFING NOTES ON DESK")]
    for k, (h, txt) in enumerate(rows):
        v = appear(u, 0.1 + k * 0.17)
        if v <= 0: continue
        y = 110 + k * 105; card(c, 140, y, 800, 80, v); label(c, 170, y + 40, h, 24, GOLD, True); label(c, 300, y + 40, txt, 20, LINE, True)
        label(c, 900, y + 40, "✓", 28, GREEN, True, "r", mono=False)

def sc_office(c, u, t):
    card(c, 380, 80, 320, 120, appear(u, 0.0), GOLD); label(c, 540, 125, "FAMILY OFFICE", 22, GOLD, True, "c"); label(c, 540, 165, "WORKS FOR ONE FAMILY", 14, DIM, True, "c")
    roles = ["ADVISERS", "LAWYERS", "ACCOUNTANTS", "INVESTMENTS"]
    for k, r in enumerate(roles):
        v = appear(u, 0.2 + k * 0.12)
        if v <= 0: continue
        x = 140 + k * 220; c.arc(x + 60, 330, 55, 0, 2 * math.pi); stroke(c, 3, LINE, v); label(c, x + 60, 330, r, 12, LINE, True, "c")
        poly(c, [(x + 60, 275), (540, 200)], 2, GOLD, v, [5, 6])
    if u > 0.7: house(c, 540, 520, 1.0, GOLD); label(c, 640, 490, "1 FAMILY", 18, GOLD, True)

def sc_travel(c, u, t):
    label(c, 80, 100, "COMMERCIAL AIRPORT", 15, DIM, True); label(c, 80, 260, "PRIVATE TERMINAL", 15, GOLD, True)
    a_ = ease(u / 0.8); c.rectangle(80, 130, 820 * a_, 40); fill(c, (0.35, 0.33, 0.4)); label(c, 80 + 820 * a_ + 15, 150, f"{int(150 * a_)} MIN", 18, LINE, True)
    b_ = ease(u / 0.25); c.rectangle(80, 290, 82 * b_, 40); fill(c, GOLD); label(c, 80 + 82 * b_ + 15, 310, f"{int(15 * b_)} MIN", 18, GOLD, True)
    c.move_to(100, 520); c.line_to(980, 520); stroke(c, 2, DIM)                                       # car driving to the jet
    x = 120 + 520 * ease((u - 0.3) / 0.5); rrect(c, x, 480, 120, 34, 10); fill(c, (0.08, 0.08, 0.1), keep=True); stroke(c, 2.5)
    c.move_to(760, 500); c.line_to(1000, 500); c.curve_to(1040, 500, 1040, 470, 1000, 465); c.line_to(780, 465); c.close_path(); fill(c, (0.9, 0.88, 0.84), keep=True); stroke(c, 2.5)
    c.move_to(800, 465); c.line_to(770, 430); c.line_to(790, 430); c.line_to(830, 465); stroke(c, 2.5)
    if u > 0.75: label(c, 720, 420, "CAR TO PLANE", 15, GOLD, True)

def sc_homes(c, u, t):
    cities = [("LONDON", 150, 200), ("NEW YORK", 420, 150), ("DUBAI", 690, 260), ("SAINT-TROPEZ", 870, 140)]
    for k, (n_, x, y) in enumerate(cities):
        v = appear(u, 0.05 + k * 0.13)
        if v <= 0: continue
        house(c, x, y + 60, 0.9, GOLD); label(c, x, y + 90, n_, 14, LINE, True, "c"); label(c, x, y + 118, "STAFFED ✓ READY ✓", 12, GREEN, True, "c", mono=False)
    if u > 0.65:
        v = appear(u, 0.65); card(c, 330, 400, 420, 120, v, GOLD); label(c, 540, 440, "LUGGAGE NEEDED", 15, DIM, True, "c"); label(c, 540, 485, "0", 36, GOLD, True, "c")

def sc_privacy(c, u, t):
    house(c, 160, 350, 1.4)
    chain = ["OWNED BY: HOLDING CO. LTD", "STAFF: NDA SIGNED", "SOCIAL MEDIA: NO LOCATION"]
    for k, txt in enumerate(chain):
        v = appear(u, 0.15 + k * 0.2)
        if v <= 0: continue
        y = 130 + k * 140; poly(c, [(250, 300), (360, y + 40)], 2, GOLD, v, [5, 6]); card(c, 360, y, 600, 85, v); label(c, 390, y + 42, txt, 20, LINE, True)
    if u > 0.7:
        x, y = 920, 455; c.arc(x, y - 10, 18, math.pi, 2 * math.pi); c.line_to(x, y + 20); c.close_path(); stroke(c, 3, RED); c.move_to(x - 28, y - 30); c.line_to(x + 28, y + 26); stroke(c, 4, RED)

def sc_security(c, u, t):
    pts = [(100, 450), (300, 450), (300, 250), (650, 250), (650, 120), (960, 120)]
    alt = [(300, 450), (600, 450), (600, 380), (960, 380), (960, 120)]
    poly(c, pts, 4, GOLD, appear(u, 0.05, 0.3)); poly(c, alt, 3, DIM, appear(u, 0.35, 0.3), [8, 8])
    p = path_point(pts, ease(u / 0.9) * 0.999); rrect(c, p[0] - 30, p[1] - 15, 60, 30, 8); fill(c, (0.08, 0.08, 0.1), keep=True); stroke(c, 2.5)
    label(c, 100, 90, "ROUTE A", 15, GOLD, True); label(c, 620, 410, "BACKUP ROUTE", 14, DIM, True)
    if u > 0.65:
        card(c, 740, 430, 260, 120, appear(u, 0.65)); c.rectangle(770, 450, 60, 80); stroke(c, 4, GOLD); c.arc(815, 490, 6, 0, 2 * math.pi); fill(c, GOLD)
        label(c, 850, 470, "SAFE", 18, GOLD, True); label(c, 850, 505, "ROOM", 18, GOLD, True)

def sc_shopping(c, u, t):
    c.rectangle(120, 120, 460, 380); stroke(c, 3); rrect(c, 260, 150, 180, 50, 8); fill(c, PANEL, keep=True); stroke(c, 2.5, RED); label(c, 350, 175, "CLOSED", 20, RED, True, "c")
    c.rectangle(150, 240, 400, 240); c.set_source_rgba(1, 0.85, 0.45, 0.15 + 0.1 * math.sin(t * 2)); c.fill()
    c.move_to(190, 300); c.line_to(510, 300); stroke(c, 4, DIM)
    for k in range(6): x = 210 + k * 55; c.move_to(x, 300); c.line_to(x - 20, 380); c.line_to(x + 20, 380); c.close_path(); stroke(c, 2.5, GOLD if k % 2 else LINE)
    label(c, 350, 455, "PRIVATE APPOINTMENT", 14, GOLD, True, "c")
    if u > 0.45:
        v = appear(u, 0.45); card(c, 640, 180, 340, 220, v, GOLD); label(c, 665, 215, "NEW ARRIVAL", 14, DIM, True)
        label(c, 665, 265, "NOT IN STORE YET", 20, GOLD, True); label(c, 665, 315, "OFFERED TO:", 14, DIM, True); label(c, 665, 355, "TOP CLIENTS ONLY", 20, LINE, True)

def sc_time(c, u, t):
    lines = ["NEVER WAIT.", "NEVER EXPLAIN.", "NEVER \"I'LL DO IT MYSELF.\""]
    for k, ln in enumerate(lines):
        v = appear(u, 0.15 + k * 0.22, 0.15)
        if v > 0: c.save(); c.translate(0, 20 * (1 - v)); label(c, 540, 170 + k * 120, ln, 40 if k < 2 else 32, GOLD if k == 2 else LINE, True, "c", mono=False); c.restore()

def sc_outro(c, u, t):
    roles = ["BUTLER", "CHEF", "PILOT", "NANNY", "BODYGUARD", "ASSISTANT"]
    for k, r in enumerate(roles):
        v = appear(u, 0.05 + k * 0.07)
        if v > 0:
            x = 110 + k * 172; c.arc(x, 180, 24, 0, 2 * math.pi); stroke(c, 3, LINE, v); c.move_to(x - 30, 250); c.curve_to(x - 25, 215, x + 25, 215, x + 30, 250); stroke(c, 3, LINE, v)
            label(c, x, 280, r, 13, DIM, True, "c")
    if u > 0.55:
        v = appear(u, 0.55); rrect(c, 200, 380, 680, 130, 14); fill(c, PANEL, v, keep=True); stroke(c, 3, GOLD, v)
        label(c, 540, 420, "PART 2", 18, GOLD, True, "c"); label(c, 540, 465, "THE STAFF WHO RUN IT ALL", 26, LINE, True, "c")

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
    label(c, 20, 22, "LIFESTYLE OPS", 13, DIM, True); c.arc(122, 22, 5, 0, 2 * math.pi); c.set_source_rgb(1, 0.3, 0.3); c.fill(); label(c, 132, 22, "LIVE", 13, DIM)
    mins = 42 + int(t * 3); label(c, PW - 20, 22, f"LOCAL 0{6 + mins // 60}:{mins % 60:02d}  |  CLIENT: FAMILY-01", 13, DIM, anchor="r")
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
