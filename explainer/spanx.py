"""EXPLAINER (infographic style): "How a 27-Year-Old Turned $5,000 Into a Billion-Dollar Brand" (Sara Blakely, Spanx), Part 1.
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
NAVY, LINE, DIM, ORANGE, GREEN = (0.08, 0.04, 0.07), (0.96, 0.92, 0.94), (0.55, 0.42, 0.5), (1.0, 0.55, 0.7), (0.4, 0.95, 0.6)
TITLE = ("How a 27-Year-Old Turned $5,000", "Into a Billion-Dollar Brand")

SCENES = [
    ("hook", "At twenty seven, she had five thousand dollars in savings, and an idea that started with a pair of scissors. Fourteen years later, she was called the youngest self-made female billionaire."),
    ("fax", "Sara Blakely spent seven years selling fax machines door to door. She heard no all day, every day, and learned not to take it personally."),
    ("scissors", "One night, getting ready for a party, she wanted a smooth look under white trousers. So she cut the feet off a pair of tights. It worked."),
    ("savings", "She put her entire savings, five thousand dollars, into the idea. To save money, she researched and wrote much of her own patent."),
    ("mills", "Hosiery mills turned her down again and again, until one owner changed his mind after his daughters said the idea was brilliant."),
    ("name", "She called it Spanx. Short, a little cheeky, and spelled with an X, to make it easier to trademark."),
    ("bathroom", "Then she landed a meeting with a buyer at Neiman Marcus, and took her into the ladies' room to show her the before and after, in person."),
    ("oprah", "In 2000, Oprah named Spanx one of her favourite things. Orders exploded, and it sold out."),
    ("billion", "In 2012, she was named the youngest self-made female billionaire. And she still owned the whole company, with no outside investors."),
    ("gift", "In 2021, a big investment valued Spanx at over a billion dollars. To celebrate, she gave every employee ten thousand dollars, and two first-class plane tickets."),
    ("outro", "From a pair of scissors, to a billion-dollar brand. So what can you steal from her playbook? That's Part 2."),
]
SUBS = {"hook": "At 27, she had $5,000 in savings, and an idea that started with a pair of scissors. 14 years later, she was called the youngest self-made female billionaire.",
        "savings": "She put her entire savings, $5,000, into the idea. To save money, she researched and wrote much of her own patent.",
        "gift": "In 2021, a big investment valued Spanx at over $1 billion. To celebrate, she gave every employee $10,000, and two first-class plane tickets."}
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
P = ORANGE; PANEL = (0.13, 0.07, 0.12); RED = (1.0, 0.4, 0.45); GOLD = (0.98, 0.8, 0.4)
def card(c, x, y, w, h, v=1.0, col=LINE):
    rrect(c, x, y, w, h, 12); fill(c, PANEL, v, keep=True); stroke(c, 2.5, col, v)

def appear(u, start, dur=0.12): return ease((u - start) / dur)

def girl(c, x, y, s=1.0, col=None, a=1.0):
    col = col or P; c.save(); c.translate(x, y); c.scale(s, s)
    c.new_sub_path(); c.arc(0, -60, 26, 0, 2 * math.pi); stroke(c, 3, LINE, a)
    c.move_to(-28, -70); c.curve_to(-32, -110, 32, -110, 28, -70); c.line_to(34, -20); c.move_to(-28, -70); c.line_to(-34, -20); stroke(c, 5, GOLD, a)  # blonde hair
    c.move_to(-30, 40); c.curve_to(-26, -20, 26, -20, 30, 40); stroke(c, 3, col, a); c.restore()

def stamp(c, x, y, txt, col, v, rot=-0.15, size=30):
    if v <= 0: return
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(0.6 + 0.4 * v, 0.6 + 0.4 * v)
    w = len(txt) * size * 0.68 + 30; rrect(c, -w / 2, -size, w, size * 2, 8); stroke(c, 5, col, v); label(c, 0, 0, txt, size, col, True, "c", mono=False); c.restore()

def sc_hook(c, u, t):
    girl(c, 250, 380, 1.6)
    card(c, 520, 110, 460, 150, appear(u, 0.1), P); label(c, 545, 150, "AGE 27 · SAVINGS", 15, DIM, True); label(c, 545, 215, "$5,000", 48, P, True, mono=False)
    if u > 0.5:
        card(c, 520, 300, 460, 150, appear(u, 0.5), GOLD); label(c, 545, 340, "14 YEARS LATER", 15, DIM, True); label(c, 545, 405, "BILLIONAIRE", 40, GOLD, True, mono=False)
    c.save(); c.translate(250, 520); c.rotate(t * 0.8)                                          # scissors
    for s_ in (-1, 1): c.move_to(0, 0); c.line_to(40, s_ * 8); stroke(c, 4, LINE); c.new_sub_path(); c.arc(-14, s_ * 12, 9, 0, 2 * math.pi); stroke(c, 3, P)
    c.restore()

def sc_fax(c, u, t):
    rrect(c, 120, 260, 260, 150, 14); fill(c, (0.25, 0.22, 0.26), keep=True); stroke(c, 3); c.rectangle(160, 230, 180, 40); fill(c, (1, 1, 1), keep=True); stroke(c, 2)
    label(c, 250, 380, "FAX", 22, LINE, True, "c")
    for k in range(7):
        v = appear(u, 0.1 + k * 0.1, 0.08)
        if v > 0: stamp(c, 520 + (k % 4) * 140, 140 + (k // 4) * 120 + (k % 2) * 20, "NO", RED, v, -0.2 + 0.1 * k, 24)
    label(c, 80, 90, "7 YEARS", 30, P, True, mono=False); label(c, 80, 130, "SELLING DOOR TO DOOR", 15, DIM, True)
    if u > 0.85: label(c, 540, 520, "LESSON: DON'T TAKE \"NO\" PERSONALLY", 18, P, True, "c")

def sc_scissors(c, u, t):
    v = ease((u - 0.15) / 0.5)
    for s_ in (-1, 1):                                                                          # a pair of tights, feet falling away
        x = 540 + s_ * 70
        c.move_to(x - 40, 80); c.line_to(x - 30, 380); c.line_to(x + 30, 380); c.line_to(x + 40, 80); c.close_path(); fill(c, (0.9, 0.75, 0.68), keep=True); stroke(c, 3)
        fy = 380 + 120 * v; c.move_to(x - 30, fy); c.line_to(x - 28, fy + 60); c.line_to(x + 40, fy + 60); c.line_to(x + 30, fy); c.close_path(); fill(c, (0.9, 0.75, 0.68), 1 - v * 0.8, keep=True); stroke(c, 3, LINE, 1 - v * 0.8)
    c.move_to(400, 380); c.line_to(680, 380); c.set_dash([8, 8]); stroke(c, 3, P); c.set_dash([])
    if u > 0.7: stamp(c, 850, 200, "IT WORKED", P, appear(u, 0.7), -0.1, 28)
    label(c, 80, 90, "1998", 30, P, True, mono=False); label(c, 80, 130, "WHITE TROUSERS PROBLEM", 15, DIM, True)

def sc_savings(c, u, t):
    c.move_to(200, 200); c.line_to(200, 470); c.curve_to(200, 520, 420, 520, 420, 470); c.line_to(420, 200); stroke(c, 4)   # jar
    lvl = 470 - 250 * (1 - ease((u - 0.1) / 0.4)); c.rectangle(205, lvl, 210, 470 - lvl + 30); fill(c, P, 0.4)
    label(c, 310, 160, "ALL OF IT", 18, P, True, "c")
    card(c, 560, 120, 420, 330, appear(u, 0.4)); label(c, 590, 160, "PATENT APPLICATION", 15, DIM, True)
    for k in range(int(8 * ease((u - 0.45) / 0.4))): c.move_to(590, 210 + k * 26); c.line_to(940 - (k % 3) * 60, 210 + k * 26); stroke(c, 2, LINE)
    if u > 0.85: label(c, 590, 425, "MOSTLY WRITTEN BY HER", 16, P, True)

def sc_mills(c, u, t):
    for k in range(5):
        x = 110 + k * 190; c.move_to(x, 440); c.line_to(x, 300); c.line_to(x + 50, 330); c.line_to(x + 50, 300); c.line_to(x + 100, 330); c.line_to(x + 100, 300)
        c.line_to(x + 150, 330); c.line_to(x + 150, 440); c.close_path(); stroke(c, 3); c.rectangle(x + 110, 240, 20, 60); stroke(c, 3)
        v = appear(u, 0.1 + k * 0.12, 0.08)
        if k < 4: stamp(c, x + 75, 380, "NO", RED, v, -0.15, 22)
        elif u > 0.7: stamp(c, x + 75, 380, "YES", (0.4, 0.95, 0.6), appear(u, 0.7), -0.15, 24); label(c, x + 75, 200, "his daughters", 14, P, True, "c", mono=False); label(c, x + 75, 175, "loved it", 14, P, True, "c", mono=False)

def sc_name(c, u, t):
    v = appear(u, 0.1, 0.2); label(c, 540, 260, "SPANK", 110, LINE if u < 0.5 else (0.4, 0.4, 0.45), True, "c", mono=False) if u < 0.5 else None
    if u >= 0.5: label(c, 540, 260, "SPAN", 110, LINE, True, "r", mono=False) if False else None
    if u >= 0.5:
        label(c, 490, 260, "SPAN", 110, LINE, True, "r", mono=False); label(c, 495, 260, "X", 110, P, True, "l", mono=False)
        hl_box(c, 490, 190, 90, 140, appear(u, 0.55), P); label(c, 540, 400, "EASIER TO TRADEMARK", 20, P, True, "c")
    label(c, 540, 480, "short · catchy · a little cheeky", 18, DIM, True, "c", mono=False)

def sc_bathroom(c, u, t):
    c.rectangle(110, 110, 300, 420); stroke(c, 4); c.new_sub_path(); c.arc(380, 330, 8, 0, 2 * math.pi); fill(c, P)
    label(c, 260, 170, "LADIES", 22, P, True, "c"); girl(c, 220, 400, 1.0); girl(c, 310, 400, 1.0, LINE)
    card(c, 520, 120, 210, 300, appear(u, 0.3)); label(c, 625, 150, "BEFORE", 16, DIM, True, "c")
    card(c, 770, 120, 210, 300, appear(u, 0.5), P); label(c, 875, 150, "AFTER", 16, P, True, "c")
    for x, smooth_ in ((625, False), (875, True)):
        c.move_to(x - 50, 200); c.line_to(x + 50, 200); c.line_to(x + 55, 390) if smooth_ else c.curve_to(x + 80, 280, x + 40, 330, x + 60, 390)
        c.line_to(x - 55, 390) if smooth_ else c.line_to(x - 60, 390); c.close_path(); stroke(c, 3, P if smooth_ else LINE)
    if u > 0.8: label(c, 750, 480, "NEIMAN MARCUS SAID YES", 20, P, True, "c")

def sc_oprah(c, u, t):
    rrect(c, 120, 110, 460, 300, 18); fill(c, (0.08, 0.05, 0.08), keep=True); stroke(c, 4); c.move_to(300, 410); c.line_to(260, 470); c.move_to(400, 410); c.line_to(440, 470); stroke(c, 4)
    for k in range(5):
        a = t * 1.2 + k * 1.25; label(c, 350 + 120 * math.cos(a), 260 + 70 * math.sin(a), "★", 30, GOLD, True, "c", mono=False)
    label(c, 350, 260, "FAVOURITE THINGS", 20, LINE, True, "c")
    label(c, 80, 80, "2000", 26, P, True, mono=False)
    n = int(9000 * ease((u - 0.2) / 0.5)); card(c, 660, 130, 330, 150, appear(u, 0.2)); label(c, 685, 170, "ORDERS", 15, DIM, True); label(c, 685, 235, f"{n:,}+", 40, P, True, mono=False)
    if u > 0.75: stamp(c, 825, 400, "SOLD OUT", RED, appear(u, 0.75), -0.12, 30)

def sc_billion(c, u, t):
    rrect(c, 140, 80, 330, 440, 8); fill(c, (0.95, 0.93, 0.9), keep=True); stroke(c, 3)                # a magazine cover (generic)
    label(c, 305, 130, "THE LIST", 30, (0.15, 0.1, 0.15), True, "c", mono=False); girl(c, 305, 400, 1.4, P); label(c, 305, 480, "YOUNGEST SELF-MADE", 15, (0.15, 0.1, 0.15), True, "c")
    label(c, 305, 505, "FEMALE BILLIONAIRE", 15, (0.15, 0.1, 0.15), True, "c")
    v = ease((u - 0.3) / 0.4); c.new_sub_path(); c.arc(780, 290, 140, -math.pi / 2, -math.pi / 2 + 2 * math.pi * v); stroke(c, 28, P)
    label(c, 780, 280, f"{int(100 * v)}%", 50, P, True, "c", mono=False); label(c, 780, 330, "OWNED BY HER", 15, DIM, True, "c")
    label(c, 80, 60, "2012", 24, P, True, mono=False)

def sc_gift(c, u, t):
    label(c, 540, 90, "2021: VALUED AT OVER $1 BILLION", 22, GOLD, True, "c")
    card(c, 140, 170, 360, 230, appear(u, 0.25), P); c.move_to(140, 170); c.line_to(320, 300); c.line_to(500, 170); stroke(c, 3, P, appear(u, 0.25))
    label(c, 320, 350, "$10,000", 36, P, True, "c", mono=False) if u > 0.35 else None
    for k in range(2):
        v = appear(u, 0.5 + k * 0.12)
        if v > 0: card(c, 600, 170 + k * 120, 360, 95, v, GOLD); label(c, 625, 205 + k * 120, "BOARDING PASS", 13, DIM, True); label(c, 625, 240 + k * 120, "FIRST CLASS ✈", 22, GOLD, True, mono=False)
    if u > 0.8: label(c, 540, 470, "FOR EVERY EMPLOYEE", 26, LINE, True, "c", mono=False)

def sc_outro(c, u, t):
    steps = ["SCISSORS", "$5,000", "100+ NOs", "OPRAH", "$1B+"]
    for k, s_ in enumerate(steps):
        v = appear(u, 0.05 + k * 0.08)
        if v > 0:
            x = 120 + k * 210; c.new_sub_path(); c.arc(x, 200, 60, 0, 2 * math.pi); stroke(c, 3, P if k < 4 else GOLD, v); label(c, x, 200, s_, 16, LINE, True, "c")
            if k: poly(c, [(x - 150, 200), (x - 60, 200)], 2, P, v, [5, 6])
    if u > 0.55:
        v = appear(u, 0.55); rrect(c, 200, 380, 680, 130, 14); fill(c, PANEL, v, keep=True); stroke(c, 3, P, v)
        label(c, 540, 420, "PART 2", 18, P, True, "c"); label(c, 540, 465, "STEAL HER PLAYBOOK", 26, LINE, True, "c")

DRAW = {n: globals()["sc_" + n] for n, _ in SCENES}

# ---------------------------------------------------------------- frame assembly
rnd = random.Random(3); STARS = [(rnd.uniform(0, PW), rnd.uniform(0, PH), rnd.uniform(0.6, 1.8)) for _ in range(140)]

def panel(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    g = cairo.LinearGradient(0, 0, 0, PH); g.add_color_stop_rgb(0, 0.07, 0.03, 0.06); g.add_color_stop_rgb(1, 0.13, 0.06, 0.11); c.rectangle(0, 0, PW, PH); c.set_source(g); c.fill()
    for x, y, r in STARS: c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.25 + 0.15 * math.sin(t * 2 + x)); c.fill()
    k = 0
    for i, s_ in enumerate(SEGS):
        if t >= s_["s0"]: k = i
    s_ = SEGS[k]; nxt = SEGS[k + 1]["s0"] if k + 1 < len(SEGS) else DUR
    u = (t - s_["s0"]) / max(0.1, nxt - s_["s0"])
    c.save(); DRAW[s_["name"]](c, max(0.0, min(1.0, u)), t); c.restore()
    label(c, 20, 22, "FOUNDER FILE", 13, DIM, True); c.arc(122, 22, 5, 0, 2 * math.pi); c.set_source_rgb(1, 0.3, 0.3); c.fill(); label(c, 132, 22, "LIVE", 13, DIM)
    mins = 42 + int(t * 3); label(c, PW - 20, 22, f"START-UP CAPITAL: $5,000  |  CASE 0{1 + mins // 60}{mins % 60:02d}", 13, DIM, anchor="r")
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
    d.text((540, PY - 260), "PART 1", font=F_PART, fill=(255, 140, 180), anchor="mm")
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
