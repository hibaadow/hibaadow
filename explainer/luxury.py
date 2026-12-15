"""EXPLAINER (infographic style): "They’re Quietly Influencing You: How Luxury Brands Make You Need Them", Part 2.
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
TITLE = ("They’re Quietly Influencing You:", "How Luxury Brands Make You Need Them")

SCENES = [
    ("hook", "A plain cotton T-shirt can cost five euros. Put the right logo on it, and it can cost five hundred. So what exactly are you paying for?"),
    ("scarcity", "Luxury brands often make fewer than people want, on purpose. In the past, some even destroyed unsold stock rather than discount it. Burberry admitted it in 2018, and the EU is now banning the practice."),
    ("nosale", "That's why you'll rarely see the big luxury houses on sale. A discount would tell you the price was never real."),
    ("waitlist", "For some famous bags, shoppers say you need a purchase history before you're even offered one. The brand doesn't publish a rule, and that mystery is part of the appeal."),
    ("veblen", "Luxury prices go up regularly, and demand often doesn't drop. For some buyers, a higher price makes it even more desirable. Economists call this a Veblen good."),
    ("store", "Inside the store, everything slows you down. Very few items on display. A doorman. Staff who take their time. It's designed to feel less like a shop, and more like an invitation."),
    ("entry", "Most people can't afford the bag. So the dream is sold in smaller pieces: perfume, lipstick, sunglasses, a keyring. For many luxury groups, that's a big part of the business."),
    ("logos", "Logos work both ways. A big logo says, I belong. But some of the wealthiest buyers choose no logo at all, because the people who matter can tell anyway."),
    ("social", "Today, the influence starts before you walk in: unboxing videos, celebrity airport looks, and that one bag that suddenly appears on every feed."),
    ("resale", "Even resale helps. When a bag resells for more than its shop price, buying it starts to feel less like spending, and more like investing."),
    ("outro", "So next time you want something just because it's hard to get, ask yourself: do I want it, or do I want how it makes me feel? Next, how apps keep you scrolling. That's Part 3."),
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
AM = ORANGE; PANEL = (0.11, 0.12, 0.13); RED = (1.0, 0.42, 0.4); GRN = (0.45, 0.85, 0.5); CHAMP = (0.95, 0.85, 0.65)
def card(c, x, y, w, h, v=1.0, col=None):
    rrect(c, x, y, w, h, 12); fill(c, PANEL, v, keep=True); stroke(c, 2.5, col or LINE, v)

def appear(u, start, dur=0.12): return ease((u - start) / dur)

def tee(c, x, y, s=1.0, logo=0, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-60, -80); c.line_to(-110, -50); c.line_to(-90, -10); c.line_to(-60, -25); c.line_to(-60, 90); c.line_to(60, 90); c.line_to(60, -25); c.line_to(90, -10); c.line_to(110, -50); c.line_to(60, -80)
    c.curve_to(40, -60, -40, -60, -60, -80); c.close_path(); fill(c, (0.96, 0.95, 0.92), a, keep=True); stroke(c, 3, (0.05, 0.05, 0.06), a)
    if logo == 1:   # big loud logo
        rrect(c, -42, -20, 84, 60, 8); fill(c, (0.08, 0.08, 0.1), a); label(c, 0, 10, "LOGO", 20, CHAMP, True, "c", mono=False)
    elif logo == 2:  # tiny discreet mark
        c.new_sub_path(); c.arc(30, -40, 5, 0, 2 * math.pi); fill(c, (0.6, 0.55, 0.5), a)
    c.restore()

def bag(c, x, y, s=1.0, col=None, a=1.0):
    col = col or (0.75, 0.5, 0.3); c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-35, -40); c.curve_to(-35, -90, 35, -90, 35, -40); stroke(c, 6, (0.4, 0.27, 0.16), a)
    rrect(c, -70, -45, 140, 110, 14); fill(c, col, a, keep=True); stroke(c, 3, (0.05, 0.05, 0.06), a)
    c.move_to(-70, -10); c.line_to(70, -10); stroke(c, 2, (0.4, 0.27, 0.16), a); rrect(c, -12, -18, 24, 18, 4); fill(c, CHAMP, a); c.restore()

def tagp(c, x, y, txt, col, s=1.0, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-110, -45); c.line_to(80, -45); c.line_to(115, 0); c.line_to(80, 45); c.line_to(-110, 45); c.close_path(); fill(c, (0.97, 0.95, 0.9), a, keep=True); stroke(c, 3, (0.05, 0.05, 0.06), a)
    label(c, -15, 0, txt, 32, col, True, "c", mono=False); c.restore()

def sc_hook(c, u, t):
    tee(c, 270, 300, 1.3, 0); tagp(c, 270, 500, "€5", (0.35, 0.35, 0.4), 0.8)
    v = appear(u, 0.35, 0.15)
    if v > 0: tee(c, 760, 300, 1.3, 1, v); tagp(c, 760, 500, "€500", RED, 0.8, v)
    if u > 0.7: label(c, 540, 80, "WHAT ARE YOU PAYING FOR?", 26, AM, True, "c", mono=False)

def sc_scarcity(c, u, t):
    label(c, 120, 90, "MADE", 15, DIM, True); label(c, 120, 200, "WANTED", 15, DIM, True)
    c.rectangle(240, 70, 300 * ease(u / 0.4), 40); fill(c, (0.5, 0.5, 0.55)); c.rectangle(240, 180, 720 * ease(u / 0.5), 40); fill(c, AM)
    if u > 0.5:
        v = appear(u, 0.5); card(c, 120, 300, 840, 210, v, RED)
        for k in range(4):
            x = 200 + k * 110; c.rectangle(x - 35, 400, 70, 60); fill(c, (0.45, 0.33, 0.22), v, keep=True); stroke(c, 2, (0.05, 0.05, 0.06), v)
            h = 40 + 15 * math.sin(t * 9 + k); c.move_to(x - 30, 400); c.curve_to(x - 15, 400 - h, x + 15, 400 - h * 0.6, x + 30, 400); c.set_source_rgba(1, 0.55, 0.15, 0.85 * v); c.fill()
        label(c, 640, 360, "2018: BURBERRY ADMITTED", 18, LINE, True); label(c, 640, 395, "DESTROYING UNSOLD STOCK", 18, LINE, True)
        label(c, 640, 450, "NOW BEING BANNED IN THE EU", 18, RED, True) if u > 0.75 else None

def sc_nosale(c, u, t):
    rrect(c, 330, 150, 420, 200, 16); fill(c, (0.9, 0.2, 0.22), keep=True); stroke(c, 3); label(c, 540, 250, "SALE", 80, (1, 1, 1), True, "c", mono=False)
    if u > 0.3: v = appear(u, 0.3); c.move_to(320, 140); c.line_to(320 + 440 * v, 140 + 220 * v); stroke(c, 12, (0.06, 0.07, 0.08)); c.move_to(320, 140); c.line_to(320 + 440 * v, 140 + 220 * v); stroke(c, 6, AM)
    if u > 0.6: label(c, 540, 450, "A DISCOUNT WOULD SAY", 20, DIM, True, "c"); label(c, 540, 490, "THE PRICE WAS NEVER REAL", 24, AM, True, "c")

def sc_waitlist(c, u, t):
    items = [("SCARF", 0.1), ("SHOES", 0.22), ("BELT", 0.34), ("JEWELLERY", 0.46)]
    for k, (n_, st) in enumerate(items):
        v = appear(u, st)
        if v > 0: card(c, 100, 80 + k * 95, 300, 75, v); label(c, 125, 117 + k * 95, n_, 18, LINE, True); label(c, 380, 117 + k * 95, "✓", 24, GRN, True, "r", mono=False)
    lab = "PURCHASE HISTORY"; label(c, 100, 55, lab, 13, DIM, True)
    unlocked = u > 0.62
    bag(c, 720, 330, 1.8, (0.75, 0.5, 0.3) if unlocked else (0.3, 0.3, 0.33))
    if not unlocked:
        rrect(c, 690, 250, 60, 50, 8); fill(c, AM, keep=True); stroke(c, 2); c.new_sub_path(); c.arc(720, 250, 20, math.pi, 2 * math.pi); stroke(c, 5, AM)
    else: label(c, 720, 470, "\"YOU'VE BEEN OFFERED ONE\"", 18, AM, True, "c")
    label(c, 540, 560, "THE BRAND DOESN'T PUBLISH A RULE", 13, DIM, True, "c") if u > 0.8 else None

def sc_veblen(c, u, t):
    c.move_to(120, 500); c.line_to(560, 500); c.move_to(120, 500); c.line_to(120, 120); stroke(c, 2, DIM)
    v = ease(u / 0.7); pts = [(120 + k * 22, 480 - (k ** 1.35) * 9) for k in range(int(21 * v))]
    if len(pts) > 1: poly(c, pts, 4, RED)
    label(c, 340, 540, "PRICE ↑", 16, RED, True, "c")
    for k in range(int(8 * v)): label(c, 650 + (k % 4) * 80, 230 + (k // 4) * 90, "♥", 44, AM, True, "c", mono=False)
    label(c, 790, 420, "DEMAND ↑", 16, AM, True, "c")
    if u > 0.75: card(c, 620, 80, 360, 90, appear(u, 0.75), AM); label(c, 640, 110, "ECONOMISTS CALL IT", 12, DIM, True); label(c, 640, 145, "A VEBLEN GOOD", 22, AM, True)

def sc_store(c, u, t):
    c.rectangle(80, 80, 920, 450); stroke(c, 3)
    for k, x in enumerate((300, 540, 780)):
        v = appear(u, 0.1 + k * 0.12); c.move_to(x - 70, 90); c.line_to(x - 25, 300); c.line_to(x + 25, 300); c.line_to(x + 70, 90); c.close_path(); c.set_source_rgba(1, 0.95, 0.8, 0.12 * v); c.fill()
        c.rectangle(x - 50, 380, 100, 20); fill(c, (0.25, 0.25, 0.28), v); bag(c, x, 360, 0.55, (0.75, 0.5, 0.3), v)
    c.save(); c.translate(140, 520)
    c.new_sub_path(); c.arc(0, -150, 22, 0, 2 * math.pi); stroke(c, 3); c.move_to(0, -128); c.line_to(0, -40); c.move_to(-30, -100); c.line_to(30, -100); c.move_to(0, -40); c.line_to(-20, 0); c.move_to(0, -40); c.line_to(20, 0); stroke(c, 3)
    c.restore(); label(c, 140, 555, "DOORMAN", 12, DIM, True, "c")
    if u > 0.6: label(c, 640, 480, "FEELS LIKE AN INVITATION", 20, AM, True, "c")

def sc_entry(c, u, t):
    tiers = [("THE BAG", 520, 120, 140), ("SUNGLASSES · WALLETS", 520, 230, 360), ("PERFUME · LIPSTICK · KEYRINGS", 520, 340, 620)]
    for k, (txt, cx, y, w) in enumerate(tiers):
        v = appear(u, 0.1 + k * 0.18)
        if v <= 0: continue
        c.rectangle(cx - w / 2, y, w, 90); fill(c, AM if k == 2 else PANEL, 0.25 if k == 2 else v, keep=True); stroke(c, 2.5, AM if k == 2 else LINE, v)
        label(c, cx, y + 45, txt, 16, LINE, True, "c")
    if u > 0.7: label(c, 520, 490, "THE \"ENTRY TICKET\" TO THE DREAM", 18, AM, True, "c")
    label(c, 900, 160, "FEW BUY", 13, DIM, True, "c"); label(c, 900, 380, "MOST BUY", 13, AM, True, "c")

def sc_logos(c, u, t):
    tee(c, 280, 280, 1.4, 1, appear(u, 0.05)); label(c, 280, 470, "LOUD: \"I BELONG\"", 16, AM, True, "c")
    if u > 0.4: tee(c, 760, 280, 1.4, 2, appear(u, 0.4)); label(c, 760, 470, "QUIET: \"IF YOU KNOW, YOU KNOW\"", 16, CHAMP, True, "c")

def sc_social(c, u, t):
    for k in range(3):
        v = appear(u, 0.05 + k * 0.15)
        if v <= 0: continue
        x = 140 + k * 290; rrect(c, x, 90, 190, 380, 24); fill(c, (0.03, 0.03, 0.04), v, keep=True); stroke(c, 3, LINE, v)
        c.save(); rrect(c, x + 10, 102, 170, 356, 16); c.clip(); c.rectangle(x + 10, 102, 170, 356); fill(c, (0.93, 0.91, 0.87), v)
        bag(c, x + 95, 290, 0.75, (0.75, 0.5, 0.3), v); label(c, x + 95, 420, ("UNBOXING", "AIRPORT LOOK", "IT BAG OF THE MONTH")[k], 10, (0.1, 0.1, 0.12), True, "c"); c.restore()
    if u > 0.7: label(c, 540, 520, "SAME BAG. EVERY FEED.", 20, AM, True, "c")

def sc_resale(c, u, t):
    tagp(c, 280, 220, "SHOP €", (0.35, 0.35, 0.4), 1.0)
    v = appear(u, 0.3, 0.2); tagp(c, 760, 220, "RESALE €€", RED, 0.9, v)
    if v > 0: poly(c, [(420, 220), (620, 220)], 4, AM, v); c.move_to(620, 205); c.line_to(640, 220); c.line_to(620, 235); stroke(c, 4, AM, v)
    if u > 0.65: label(c, 540, 400, "FEELS LESS LIKE SPENDING", 22, LINE, True, "c"); label(c, 540, 450, "MORE LIKE INVESTING", 26, AM, True, "c")

def sc_outro(c, u, t):
    label(c, 540, 140, "DO I WANT IT...", 34, LINE, True, "c", mono=False) if u > 0.05 else None
    label(c, 540, 210, "OR HOW IT MAKES ME FEEL?", 34, AM, True, "c", mono=False) if u > 0.25 else None
    if u > 0.55:
        v = appear(u, 0.55); rrect(c, 180, 330, 720, 140, 14); fill(c, PANEL, v, keep=True); stroke(c, 3, AM, v)
        label(c, 540, 370, "PART 3", 18, AM, True, "c"); label(c, 540, 420, "HOW APPS KEEP YOU SCROLLING", 24, LINE, True, "c")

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
    mins = 42 + int(t * 3); label(c, PW - 20, 22, f"PRICE: €{5 + int(t * 4):,}", 13, DIM, anchor="r")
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
    d.text((540, PY - 260), "PART 2", font=F_PART, fill=(255, 184, 51), anchor="mm")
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
