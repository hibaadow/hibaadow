"""EXPLAINER (infographic style): "How a 110-Year-Old Cup Broke the Internet" (Stanley), Part 1.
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
NAVY, LINE, DIM, ORANGE, GREEN = (0.04, 0.06, 0.05), (0.92, 0.95, 0.92), (0.42, 0.5, 0.45), (0.42, 0.85, 0.55), (0.42, 0.85, 0.55)
TITLE = ("How a 110-Year-Old Cup", "Broke the Internet")

SCENES = [
    ("hook", "In late 2023, a car burned out, and the cup inside survived, with ice still rattling. Within days, the brand behind it was everywhere. But this overnight success was more than a hundred years in the making."),
    ("origin", "Stanley was founded in 1913 by William Stanley Junior, who created a vacuum-insulated steel bottle. For a century, it was the green flask in your granddad's toolbox."),
    ("flop", "In 2016, Stanley launched a big tumbler called the Quencher. It didn't sell well, and it wasn't a priority for the company."),
    ("blog", "But the three women behind a shopping blog called The Buy Guide loved it. They bought thousands of cups themselves, and sold them to their followers in days."),
    ("relaunch", "In 2020, Stanley brought in Terence Reilly, the marketer credited with reviving Crocs. He leaned into women, bright colors, and limited drops."),
    ("drops", "Every new color became an event. Limited editions sold out fast, and resale prices climbed way above retail."),
    ("fire", "Then, in November 2023, a TikTok of a burned-out car showed the cup still standing, with ice inside. Stanley's president offered to replace her car. The video was watched tens of millions of times."),
    ("queue", "In January 2024, people queued outside stores before opening for a limited Valentine's edition, and some scuffles were caught on camera."),
    ("numbers", "Stanley's revenue reportedly jumped from about seventy three million dollars in 2019 to around seven hundred and fifty million in 2023."),
    ("lesson", "The lesson? The product didn't change. The audience did. Stanley stopped selling only to campers, and started listening to the people who were already obsessed."),
    ("outro", "But hype that big comes with a backlash. So what happened when the internet turned on the cup? That's Part 2."),
]
SUBS = {"numbers": "Stanley’s revenue reportedly jumped from about $73 million in 2019 to around $750 million in 2023."}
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
G = ORANGE; PANEL = (0.08, 0.1, 0.09); RED = (1.0, 0.4, 0.4); PINK = (1.0, 0.55, 0.7)
def card(c, x, y, w, h, v=1.0, col=LINE):
    rrect(c, x, y, w, h, 12); fill(c, PANEL, v, keep=True); stroke(c, 2.5, col, v)

def appear(u, start, dur=0.12): return ease((u - start) / dur)

def tumbler(c, x, y, s=1.0, col=None, a=1.0):
    """generic 40oz-style tumbler: tapered body, handle, lid, straw (no logo)"""
    col = col or G; c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-48, -110); c.line_to(48, -110); c.line_to(38, 20); c.line_to(30, 90); c.line_to(-30, 90); c.line_to(-38, 20); c.close_path()
    fill(c, col, a, keep=True); stroke(c, 3, (0.05, 0.06, 0.06), a)
    c.move_to(-38, 20); c.line_to(38, 20); stroke(c, 2, (0.05, 0.06, 0.06), a)
    c.move_to(48, -90); c.curve_to(95, -90, 95, 10, 40, 5); stroke(c, 10, col, a); c.move_to(48, -90); c.curve_to(95, -90, 95, 10, 40, 5); stroke(c, 2, (0.05, 0.06, 0.06), a)
    rrect(c, -52, -128, 104, 22, 8); fill(c, (0.92, 0.92, 0.9), a, keep=True); stroke(c, 2.5, (0.05, 0.06, 0.06), a)
    c.move_to(10, -128); c.line_to(22, -185); stroke(c, 6, (0.92, 0.92, 0.9), a)
    c.restore()

def flask(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    rrect(c, -40, -120, 80, 220, 20); fill(c, (0.33, 0.52, 0.35), keep=True); stroke(c, 3, (0.05, 0.06, 0.06))
    rrect(c, -30, -150, 60, 35, 8); fill(c, (0.25, 0.4, 0.27), keep=True); stroke(c, 3, (0.05, 0.06, 0.06))
    for k in range(3): c.move_to(-40, -40 + k * 40); c.line_to(40, -40 + k * 40); stroke(c, 2, (0.2, 0.32, 0.22))
    c.restore()

def person(c, x, y, s=1.0, col=None, a=1.0):
    col = col or LINE; c.save(); c.translate(x, y); c.scale(s, s)
    c.new_sub_path(); c.arc(0, -40, 14, 0, 2 * math.pi); stroke(c, 3, col, a); c.move_to(-22, 10); c.curve_to(-18, -20, 18, -20, 22, 10); stroke(c, 3, col, a); c.restore()

def sc_hook(c, u, t):
    c.move_to(0, 470); c.line_to(1080, 470); stroke(c, 2, DIM)
    burnt = appear(u, 0.25, 0.25)
    col = (0.25 + 0.5 * (1 - burnt), 0.25 * (1 - burnt) + 0.12, 0.12)
    c.move_to(150, 460); c.line_to(170, 390); c.line_to(260, 340); c.line_to(480, 340); c.line_to(560, 390); c.line_to(600, 460); c.close_path(); fill(c, col, keep=True); stroke(c, 3, (0.05, 0.05, 0.05))
    for wx in (230, 520): c.arc(wx, 465, 28, 0, 2 * math.pi); fill(c, (0.1, 0.1, 0.1))
    if 0.1 < u < 0.5:
        for k in range(9):
            fx = 180 + k * 45; h = 60 + 30 * math.sin(t * 9 + k)
            c.move_to(fx - 18, 345); c.curve_to(fx - 10, 345 - h, fx + 10, 345 - h * 0.6, fx + 18, 345); c.set_source_rgba(1, 0.55 + 0.2 * math.sin(k), 0.15, 0.8); c.fill()
    tumbler(c, 800, 360, 1.1)
    if u > 0.5:
        for k in range(4): c.rectangle(780 + k * 12, 270 + (k % 2) * 14 + 4 * math.sin(t * 8 + k), 14, 14); c.set_source_rgba(1, 1, 1, 0.85); c.fill()
        label(c, 900, 120, "ICE STILL INSIDE", 18, G, True)
    if u > 0.7: label(c, 540, 560, "THE 110-YEAR 'OVERNIGHT' SUCCESS", 20, LINE, True, "c")

def sc_origin(c, u, t):
    label(c, 80, 110, "1913", 64, G, True, mono=False); label(c, 80, 170, "WILLIAM STANLEY JR.", 18, LINE, True)
    label(c, 80, 205, "VACUUM-INSULATED STEEL BOTTLE", 15, DIM, True)
    flask(c, 720, 330, 1.2)
    if u > 0.5:
        card(c, 80, 300, 420, 160, appear(u, 0.5)); label(c, 105, 340, "FOR 100 YEARS:", 15, DIM, True); label(c, 105, 390, "Granddad's green flask", 22, LINE, True, mono=False)
        label(c, 105, 430, "camping · work sites · toolboxes", 15, DIM, mono=False)

def sc_flop(c, u, t):
    tumbler(c, 300, 360, 1.3, (0.6, 0.62, 0.6))
    label(c, 600, 120, "2016", 48, G, True, mono=False); label(c, 600, 175, "THE QUENCHER LAUNCHES", 18, LINE, True)
    v = ease(u / 0.8); c.move_to(600, 450); c.line_to(1000, 450); stroke(c, 2, DIM)
    pts = [(600 + k * 20, 260 + 140 * (k / 20) ** 0.7 + 10 * math.sin(k)) for k in range(int(21 * v))]
    if len(pts) > 1: poly(c, pts, 4, RED)
    if u > 0.75: label(c, 800, 490, "SALES: NOT GREAT", 18, RED, True, "c")

def sc_blog(c, u, t):
    card(c, 80, 90, 440, 200, appear(u, 0.0), PINK); label(c, 110, 130, "A SHOPPING BLOG", 15, DIM, True); label(c, 110, 185, "3 WOMEN · 1 OBSESSION", 22, LINE, True)
    for k in range(3): person(c, 140 + k * 70, 260, 0.9, PINK)
    stock = int(5000 * (1 - ease((u - 0.35) / 0.45)))
    card(c, 600, 90, 380, 200, appear(u, 0.15)); label(c, 625, 130, "CUPS IN STOCK", 15, DIM, True); label(c, 625, 200, f"{stock:,}", 46, G, True, mono=False)
    if u > 0.8: label(c, 790, 260, "SOLD OUT IN DAYS", 18, RED, True, "c")
    for k in range(14):
        v = appear(u, 0.3 + k * 0.03, 0.1)
        if v > 0: person(c, 120 + k * 62, 470, 0.7, LINE, v)

def sc_relaunch(c, u, t):
    card(c, 100, 90, 440, 220, appear(u, 0.0)); label(c, 125, 130, "2020", 15, DIM, True); label(c, 125, 180, "NEW PRESIDENT", 24, LINE, True)
    label(c, 125, 225, "TERENCE REILLY", 20, G, True); label(c, 125, 265, "credited with reviving Crocs", 15, DIM, mono=False)
    for k, txt in enumerate(("TARGET: WOMEN", "BRIGHT COLORS", "LIMITED DROPS")):
        v = appear(u, 0.3 + k * 0.15)
        if v > 0: card(c, 620, 90 + k * 110, 360, 85, v, G); label(c, 645, 132 + k * 110, txt, 20, LINE, True)
    tumbler(c, 320, 470, 0.6, PINK)

SW = [(1.0, 0.55, 0.7), (0.55, 0.8, 0.95), (0.95, 0.85, 0.45), (0.75, 0.6, 0.9), (0.5, 0.85, 0.6), (0.95, 0.5, 0.35)]
def sc_drops(c, u, t):
    for k, col in enumerate(SW):
        v = appear(u, 0.05 + k * 0.09)
        if v <= 0: continue
        x = 120 + (k % 3) * 300; y = 260 + (k // 3) * 0
        tumbler(c, x + 60, 330, 0.75, col, v)
        if u > 0.2 + k * 0.09: rrect(c, x, 400, 130, 36, 8); fill(c, RED); label(c, x + 65, 418, "SOLD OUT", 14, (1, 1, 1), True, "c")
    if u > 0.75: card(c, 700, 80, 300, 100, appear(u, 0.75), G); label(c, 720, 110, "RESALE PRICE", 14, DIM, True); label(c, 720, 150, "WAY ABOVE RETAIL", 18, G, True)

def sc_fire(c, u, t):
    rrect(c, 380, 40, 320, 540, 40); fill(c, (0.03, 0.03, 0.03), keep=True); stroke(c, 4)
    c.save(); rrect(c, 395, 55, 290, 510, 30); c.clip(); c.rectangle(395, 55, 290, 510); fill(c, (0.18, 0.12, 0.1))
    c.move_to(410, 400); c.line_to(670, 400); stroke(c, 2, DIM); tumbler(c, 540, 330, 0.9); c.restore()
    label(c, 410, 80, "NOV 2023", 14, LINE, True)
    views = int(90 * ease((u - 0.2) / 0.6)); label(c, 780, 150, "VIEWS", 15, DIM, True); label(c, 780, 210, f"{views}M+", 40, G, True, mono=False)
    if u > 0.55: card(c, 740, 300, 300, 140, appear(u, 0.55), G); label(c, 760, 335, "STANLEY'S PRESIDENT:", 13, DIM, True); label(c, 760, 380, "\"We'll replace", 18, LINE, True, mono=False); label(c, 760, 412, "your car.\"", 18, LINE, True, mono=False)
    label(c, 120, 300, "♥", 50, PINK, True, "c", mono=False) if int(t * 3) % 2 == 0 else None

def sc_queue(c, u, t):
    c.rectangle(760, 150, 280, 330); stroke(c, 3); rrect(c, 800, 120, 200, 50, 8); fill(c, (0.8, 0.15, 0.2), keep=True); stroke(c, 2); label(c, 900, 145, "STORE", 18, (1, 1, 1), True, "c")
    label(c, 900, 260, "OPENS 8:00", 16, DIM, True, "c")
    n = int(16 * ease(u / 0.6))
    for k in range(n): person(c, 700 - k * 42, 460 + (k % 2) * 8, 0.8, PINK if k % 3 == 0 else LINE)
    label(c, 80, 90, "JAN 2024", 15, DIM, True); label(c, 80, 130, "LIMITED VALENTINE'S DROP", 20, PINK, True)
    if u > 0.7: label(c, 80, 190, "SOME SCUFFLES ON CAMERA", 16, RED, True)

def sc_numbers(c, u, t):
    base = 480; label(c, 80, 90, "REPORTED REVENUE", 15, DIM, True)
    for k, (yr, val, col) in enumerate((("2019", 73, DIM), ("2023", 750, G))):
        v = ease((u - 0.1 - k * 0.25) / 0.35); h = 350 * val / 750 * v
        x = 260 + k * 380; c.rectangle(x, base - h, 180, h); fill(c, col)
        label(c, x + 90, base + 30, yr, 20, LINE, True, "c")
        if v > 0.9: label(c, x + 90, base - h - 30, f"~${val}M", 28, col, True, "c", mono=False)
    if u > 0.8: label(c, 760, 120, "~10x", 54, G, True, "c", mono=False)

def sc_lesson(c, u, t):
    label(c, 540, 90, "THE PRODUCT DIDN'T CHANGE.", 28, LINE, True, "c", mono=False)
    label(c, 540, 140, "THE AUDIENCE DID.", 28, G, True, "c", mono=False) if u > 0.2 else None
    for k in range(3): person(c, 200 + k * 70, 360, 1.1, DIM, 1 - 0.7 * appear(u, 0.5, 0.2))
    label(c, 270, 430, "CAMPERS", 16, DIM, True, "c")
    poly(c, [(420, 330), (620, 330)], 4, G, appear(u, 0.4), [8, 8])
    for k in range(5): person(c, 700 + k * 60, 360, 1.1, PINK, appear(u, 0.5 + k * 0.05))
    label(c, 820, 430, "ALREADY OBSESSED", 16, PINK, True, "c") if u > 0.7 else None

def sc_outro(c, u, t):
    tumbler(c, 540, 300, 1.2)
    if u > 0.2:
        for k, (dx, dy) in enumerate(((-260, -120), (250, -90), (-230, 80), (260, 110))):
            v = appear(u, 0.2 + k * 0.08); label(c, 540 + dx, 300 + dy, "⚠", 40, RED, True, "c", mono=False) if v > 0.5 else None
    if u > 0.55:
        v = appear(u, 0.55); rrect(c, 200, 430, 680, 120, 14); fill(c, PANEL, v, keep=True); stroke(c, 3, G, v)
        label(c, 540, 470, "PART 2", 18, G, True, "c"); label(c, 540, 512, "WHEN THE INTERNET TURNED ON IT", 24, LINE, True, "c")

DRAW = {n: globals()["sc_" + n] for n, _ in SCENES}

# ---------------------------------------------------------------- frame assembly
rnd = random.Random(3); STARS = [(rnd.uniform(0, PW), rnd.uniform(0, PH), rnd.uniform(0.6, 1.8)) for _ in range(140)]

def panel(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    g = cairo.LinearGradient(0, 0, 0, PH); g.add_color_stop_rgb(0, 0.03, 0.05, 0.04); g.add_color_stop_rgb(1, 0.07, 0.1, 0.08); c.rectangle(0, 0, PW, PH); c.set_source(g); c.fill()
    for x, y, r in STARS: c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.25 + 0.15 * math.sin(t * 2 + x)); c.fill()
    k = 0
    for i, s_ in enumerate(SEGS):
        if t >= s_["s0"]: k = i
    s_ = SEGS[k]; nxt = SEGS[k + 1]["s0"] if k + 1 < len(SEGS) else DUR
    u = (t - s_["s0"]) / max(0.1, nxt - s_["s0"])
    c.save(); DRAW[s_["name"]](c, max(0.0, min(1.0, u)), t); c.restore()
    label(c, 20, 22, "BRAND FILE", 13, DIM, True); c.arc(122, 22, 5, 0, 2 * math.pi); c.set_source_rgb(1, 0.3, 0.3); c.fill(); label(c, 132, 22, "LIVE", 13, DIM)
    mins = 42 + int(t * 3); label(c, PW - 20, 22, f"TREND: VIRAL  |  CASE 0{1 + mins // 60}{mins % 60:02d}", 13, DIM, anchor="r")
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
    d.text((540, PY - 260), "PART 1", font=F_PART, fill=(110, 220, 140), anchor="mm")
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
