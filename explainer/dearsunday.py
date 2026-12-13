"""EXPLAINER (infographic style): "How One Skincare Brand Made Dark Spots and Hyperpigmentation Its Entire Business" (Dear Sunday, brand concept), Part 1.\nBrief and script by the founder; the international growth is an imagined scenario, labelled on screen.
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
F_PART = ImageFont.truetype(FONT + "Inter-ExtraBold.otf", 46); F_TITLE = ImageFont.truetype(FONT + "Inter-Bold.otf", 40)
F_SUBT = ImageFont.truetype(FONT + "Inter-Medium.otf", 30)
NAVY, LINE, DIM, ORANGE, GREEN = (0.04, 0.07, 0.17), (0.97, 0.94, 0.88), (0.45, 0.52, 0.66), (0.69, 0.82, 0.93), (0.6, 0.9, 0.75)
TITLE = ("How One Skincare Brand Made Dark Spots", "and Hyperpigmentation Its Entire Business")

SCENES = [
    ("industry", "The beauty industry has spent decades telling women how to achieve perfect skin."),
    ("problem", "But one skincare founder wanted to solve a much more specific problem. Hyperpigmentation."),
    ("spots", "The stubborn dark spots that stay long after a breakout. The uneven skin tone. The marks that seem to take forever to fade."),
    ("shelf", "Walk into almost any beauty store, and you'll find vitamin C serums, exfoliating acids, toners, and countless products promising glowing skin."),
    ("question", "But why did taking care of one concern have to involve so many different products?"),
    ("inspiration", "That question became the inspiration behind Dear Sunday. A skincare brand built around the idea that treating dark spots shouldn't feel like a chemistry experiment."),
    ("product", "Its signature product was a rich, leave-on facial cream mask, designed to target the appearance of hyperpigmentation, while supporting the skin's moisture barrier."),
    ("formula", "The formulation concept brought together targeted skincare ingredients, with nourishing, moisturising ingredients."),
    ("feelings", "But the founder understood something else about the beauty industry. People don't just buy products. They buy feelings, experiences, and identities."),
    ("aesthetic", "So instead of following the clinical aesthetic of traditional skincare brands, Dear Sunday took inspiration from Scandinavian interiors, vintage fashion magazines, and the feeling of a slow Sunday morning."),
    ("packaging", "The packaging was designed to be something you wouldn't hide inside your bathroom cabinet. Something you would proudly leave on your vanity. Something you would want to photograph."),
    ("map", "In this imagined launch story, the product began going viral across Scandinavia, Ireland, and Asia. From Stockholm to Dublin, to Singapore, Seoul and Tokyo,"),
    ("social", "Dear Sunday started appearing in skincare routines, bathroom shelf tours, and aesthetic Sunday reset videos."),
    ("ritual", "The brand wasn't simply selling a cream. It was turning skincare into a ritual."),
    ("body", "And the facial cream mask was only the beginning. Dear Sunday also envisioned a rich body cream, bringing the same approach to uneven skin tone beyond the face. Underarms. The neck. Even knuckles."),
    ("philosophy", "Two products. One philosophy. Skincare that feels as beautiful as it looks."),
    ("outro", "But could a small, independent skincare brand compete with some of the biggest names in the beauty industry? That is where the Dear Sunday story really begins."),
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
            a, _ = kk.create(text, voice="am_michael", speed=1.27, lang="en-us"); a = np.asarray(a, np.float32)
        idx = np.where(np.abs(a) > 0.008)[0]; a = a[max(0, idx[0] - 240): idx[-1] + 2400]; a = a / np.abs(a).max() * 0.8
        d = len(a) / SR
        segs.append(dict(name=name, text=SUBS.get(name, text), a=a, t0=t, t1=t + d, s0=t - 0.35, s1=t + d + 0.55))
        t += d + 0.2
    return segs, t + 1.8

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
PB = ORANGE; IVORY = LINE; PANEL = (0.07, 0.11, 0.24); NAVY2 = (0.1, 0.16, 0.33); RED = (0.95, 0.5, 0.5)
SPOT = (0.55, 0.38, 0.3)

def card(c, x, y, w, h, v=1.0, col=None):
    rrect(c, x, y, w, h, 12); fill(c, PANEL, v, keep=True); stroke(c, 2.5, col or IVORY, v)

def appear(u, start, dur=0.12): return ease((u - start) / dur)

def serif(c, x, y, s, size, col=None, italic=True, anchor="c", a=1.0):
    c.select_font_face("Liberation Serif", cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); e = c.text_extents(s); dx = {"l": 0, "c": -e.width / 2, "r": -e.width}[anchor]
    c.move_to(x + dx - e.x_bearing, y - e.height / 2 - e.y_bearing); c.set_source_rgba(*(col or IVORY), a); c.show_text(s); c.new_path()

def tartan(c, x, y, w, h, a=1.0):
    """accent band in the packaging's blush pink (replaces the earlier plaid)"""
    c.rectangle(x, y, w, h); c.set_source_rgba(0.89, 0.8, 0.78, a); c.fill()
    c.rectangle(x, y + h * 0.45, w, max(1.5, h * 0.06)); c.set_source_rgba(0.97, 0.94, 0.9, 0.8 * a); c.fill()

BLUSH, BLUSH_D, EMBOSS = (0.89, 0.8, 0.78), (0.8, 0.69, 0.67), (0.66, 0.53, 0.52)
def jar(c, x, y, s=1.0, a=1.0):
    """the real Dear Sunday jar, redrawn: blush-pink matte jar and lid, embossed serif wordmark"""
    c.save(); c.translate(x, y); c.scale(s, s)
    rrect(c, -95, -45, 190, 130, 20); fill(c, BLUSH, a, keep=True); stroke(c, 2.5, (0.05, 0.08, 0.18), a)
    c.rectangle(-95, -45, 190, 18); c.set_source_rgba(*BLUSH_D, 0.35 * a); c.fill()
    serif(c, 0, 25, "Dear Sunday.", 26, EMBOSS, italic=False, a=a)
    rrect(c, -100, -78, 200, 36, 12); fill(c, BLUSH, a, keep=True); stroke(c, 2.5, (0.05, 0.08, 0.18), a)
    c.restore()

def body_cream(c, x, y, s=1.0, a=1.0):
    """envisioned body cream, drawn in the same blush-and-ivory family (concept)"""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(-55, 110); c.line_to(55, 110); c.line_to(48, -90); c.line_to(-48, -90); c.close_path(); fill(c, (0.97, 0.94, 0.9), a, keep=True); stroke(c, 2.5, (0.05, 0.08, 0.18), a)
    rrect(c, -40, -128, 80, 40, 10); fill(c, BLUSH, a, keep=True); stroke(c, 2.5, (0.05, 0.08, 0.18), a)
    c.rectangle(-55, 92, 110, 18); c.set_source_rgba(*BLUSH, a); c.fill()
    serif(c, 0, -15, "Dear", 22, EMBOSS, italic=False, a=a); serif(c, 0, 12, "Sunday.", 22, EMBOSS, italic=False, a=a)
    label(c, 0, 45, "BODY CREAM", 9, EMBOSS, True, "c"); c.restore()

def box(c, x, y, s=1.0, a=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.rectangle(-80, -90, 160, 180); fill(c, (0.97, 0.94, 0.9), a, keep=True); stroke(c, 2.5, (0.05, 0.08, 0.18), a)
    c.rectangle(-80, 70, 160, 20); c.set_source_rgba(*BLUSH, a); c.fill()
    serif(c, 0, -40, "Dear Sunday.", 22, EMBOSS, italic=False, a=a); label(c, 0, 5, "FACE CREAM MASK", 10, EMBOSS, True, "c")
    label(c, 0, 25, "HYPERPIGMENTATION CARE", 7, EMBOSS, True, "c"); c.restore()

_PHOTO = {}
def photo(c, x, y, w, h, a=1.0, zoom=1.0, cx=0.5, cy=0.5):
    """paint the founder's packaging photo, cropped to cover (x, y, w, h), with rounded corners"""
    if "s" not in _PHOTO:
        im = cv2.imread(os.path.join(HERE, "assets", "dearsunday_packaging.png"))
        bgra = np.ascontiguousarray(np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]))
        _PHOTO["arr"] = bgra; _PHOTO["s"] = cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, im.shape[1], im.shape[0]); _PHOTO["wh"] = (im.shape[1], im.shape[0])
    iw, ih = _PHOTO["wh"]; sc = max(w / iw, h / ih) * zoom
    c.save(); rrect(c, x, y, w, h, 14); c.clip()
    c.translate(x + w / 2 - iw * sc * cx, y + h / 2 - ih * sc * cy); c.scale(sc, sc); c.set_source_surface(_PHOTO["s"], 0, 0); c.paint_with_alpha(a); c.restore()
    rrect(c, x, y, w, h, 14); stroke(c, 2.5, IVORY, a)

def bottle(c, x, y, h, col, a=1.0):
    rrect(c, x - 18, y - h, 36, h, 6); fill(c, col, a, keep=True); stroke(c, 2, (0.05, 0.08, 0.18), a)
    c.rectangle(x - 8, y - h - 18, 16, 18); fill(c, (0.2, 0.22, 0.28), a)

def sc_industry(c, u, t):
    heads = ["PERFECT SKIN", "FLAWLESS IN 7 DAYS", "THE GLOW ISSUE", "NO MORE FLAWS"]
    for k, h_ in enumerate(heads):
        v = appear(u, 0.05 + k * 0.15)
        if v <= 0: continue
        x = 140 + k * 200; y = 110 + k * 20; c.save(); c.translate(x, y); c.rotate(-0.08 + k * 0.05)
        rrect(c, 0, 0, 210, 290, 6); fill(c, (0.97, 0.94, 0.88), v, keep=True); stroke(c, 2, (0.05, 0.08, 0.18), v)
        serif(c, 105, 40, "VOGUE-ISH" if False else "BEAUTY", 26, (0.06, 0.1, 0.25), italic=False, a=v)
        c.new_sub_path(); c.arc(105, 150, 50, 0, 2 * math.pi); stroke(c, 2, (0.3, 0.36, 0.5), v)
        label(c, 105, 250, h_, 12, (0.06, 0.1, 0.25), True, "c"); c.restore()
    label(c, 540, 540, "DECADES OF \"PERFECT SKIN\"", 18, PB, True, "c") if u > 0.7 else None

def sc_problem(c, u, t):
    serif(c, 540, 170, "one very specific problem:", 34, IVORY, a=appear(u, 0.05))
    v = appear(u, 0.35, 0.2); c.save(); c.translate(540, 330); c.scale(0.8 + 0.2 * v, 0.8 + 0.2 * v)
    label(c, 0, 0, "HYPERPIGMENTATION", 62, PB, True, "c", mono=False) if v > 0 else None; c.restore()
    if u > 0.6:
        for k in range(14):
            rx, ry = (k * 137) % 900 + 90, 440 + (k * 61) % 100; c.new_sub_path(); c.arc(rx, ry, 4 + k % 5, 0, 2 * math.pi); c.set_source_rgba(*SPOT, appear(u, 0.6 + k * 0.02)); c.fill()

def sc_spots(c, u, t):
    layers = [("EPIDERMIS", 170, (0.93, 0.8, 0.72)), ("BASAL LAYER", 250, (0.86, 0.7, 0.62)), ("DERMIS", 330, (0.78, 0.6, 0.55))]
    for k, (n_, y, col) in enumerate(layers):
        v = appear(u, k * 0.1)
        c.rectangle(80, y, 640, 80 if k < 2 else 200); fill(c, col, 0.85 * v, keep=True); stroke(c, 1.5, (0.05, 0.08, 0.18), v)
        label(c, 740, y + 40, n_, 15, IVORY, True) if v > 0.5 else None
    c.move_to(80, 170); [c.line_to(80 + i * 40, 170 + 6 * math.sin(i)) for i in range(17)]; stroke(c, 3, (0.05, 0.08, 0.18))
    for k in range(22):                                                        # melanin clusters rising toward the surface
        v = appear(u, 0.3 + k * 0.015, 0.1); x = 120 + (k * 53) % 560; y = 260 - 60 * ease((u - 0.3) / 0.5) * ((k % 3) / 2) + (k % 4) * 8
        c.new_sub_path(); c.arc(x, y, 5, 0, 2 * math.pi); c.set_source_rgba(*SPOT, v); c.fill()
    for k, txt in enumerate(("DARK SPOTS AFTER BREAKOUTS", "UNEVEN SKIN TONE", "SLOW TO FADE")):
        if u > 0.45 + k * 0.15: label(c, 740, 470 + k * 30 - 30, "· " + txt, 14, PB, True)
    label(c, 80, 100, "ILLUSTRATION · NOT A CLINICAL RESULT", 12, DIM, True)

PRODUCTS = [("VIT C", (0.98, 0.75, 0.35)), ("AHA", (0.75, 0.88, 0.95)), ("BHA", (0.95, 0.9, 0.8)), ("TONER", (0.8, 0.9, 0.85)), ("SERUM", (0.9, 0.78, 0.85)),
            ("ACID", (0.85, 0.85, 0.95)), ("ESSENCE", (0.95, 0.85, 0.7)), ("PEEL", (0.75, 0.8, 0.9)), ("SPOT", (0.9, 0.8, 0.75))]
def shelf(c, n, u_fall=0.0, a=1.0):
    for y in (300, 480): c.rectangle(120, y, 840, 14); fill(c, (0.55, 0.45, 0.38), a, keep=True); stroke(c, 2, (0.05, 0.08, 0.18), a)
    for k in range(n):
        name, col = PRODUCTS[k % len(PRODUCTS)]; row = k // 5; x = 190 + (k % 5) * 170; y = 300 if row == 0 else 480
        dy = 600 * ease(u_fall - (k % 5) * 0.03) if u_fall > 0 else 0
        bottle(c, x, y + dy, 110 + (k * 37) % 50, col, a); label(c, x, y + dy - 40, name, 11, (0.05, 0.08, 0.18), True, "c")

def sc_shelf(c, u, t):
    shelf(c, int(1 + 8 * ease(u / 0.8)))
    label(c, 540, 80, "THE BEAUTY AISLE", 16, PB, True, "c")

def sc_question(c, u, t):
    shelf(c, 9, 0, 0.6)
    v = appear(u, 0.1, 0.2); card(c, 330, 120, 420, 150, v, PB); label(c, 540, 160, "STEPS FOR ONE CONCERN", 14, DIM, True, "c")
    label(c, 540, 220, f"{int(1 + 8 * ease((u - 0.15) / 0.5))}", 54, PB, True, "c", mono=False)
    if u > 0.65: serif(c, 870, 240, "?", 120, IVORY, a=appear(u, 0.65))

def sc_inspiration(c, u, t):
    shelf(c, 9, ease((u - 0.05) / 0.4) * 1.3, 1 - appear(u, 0.35))
    v = appear(u, 0.4, 0.2)
    if v > 0:
        jar(c, 540, 330, 1.3 * (0.8 + 0.2 * v), v)
        serif(c, 540, 110, "Dear Sunday.", 64, IVORY, italic=False, a=v)
    if u > 0.75:
        c.save(); c.translate(860, 470)
        c.move_to(-22, -40); c.line_to(-22, 0); c.line_to(-40, 40); c.line_to(40, 40); c.line_to(22, 0); c.line_to(22, -40); stroke(c, 3, IVORY, 0.8)
        c.move_to(-50, -50); c.line_to(50, 50); stroke(c, 5, RED); c.restore(); label(c, 860, 540, "NOT A CHEMISTRY EXPERIMENT", 12, DIM, True, "c")

def sc_product(c, u, t):
    v = appear(u, 0.0, 0.2); c.save(); c.translate(0, 20 * (1 - v)); jar(c, 205, 340, 1.4, v); box(c, 460, 330, 1.0, v); c.restore()
    calls = [("LEAVE-ON", 140), ("RICH FACIAL CREAM MASK", 215), ("TARGETS THE APPEARANCE", 290), ("OF DARK SPOTS", 318), ("SUPPORTS THE", 395), ("MOISTURE BARRIER", 423)]
    for k, (txt, y) in enumerate(calls):
        w_ = appear(u, 0.12 + k * 0.1)
        if w_ > 0:
            if txt not in ("OF DARK SPOTS", "MOISTURE BARRIER"): poly(c, [(560, 330), (670, y)], 2, PB, w_, [5, 6])
            label(c, 680, y, txt, 17, IVORY if k not in (2, 3) else PB, True)

def sc_formula(c, u, t):
    v = ease(u / 0.6); off = 150 * (1 - v)
    for k, (txt, col) in enumerate((("TARGETED", PB), ("NOURISHING", (0.97, 0.94, 0.88)))):
        x = 420 - off + k * (240 + 2 * off); c.new_sub_path(); c.arc(x, 300, 150, 0, 2 * math.pi); c.set_source_rgba(*col, 0.12); c.fill_preserve(); stroke(c, 3, col)
        label(c, x + (-60 if k == 0 else 60), 300, txt, 16, col, True, "c")
    if u > 0.7: jar(c, 540, 310, 0.55, appear(u, 0.7))
    label(c, 540, 520, "FORMULATION CONCEPT", 14, DIM, True, "c")

def sc_feelings(c, u, t):
    serif(c, 540, 130, "People don't just buy products.", 34, IVORY, a=appear(u, 0.05))
    for k, w_ in enumerate(("FEELINGS", "EXPERIENCES", "IDENTITIES")):
        v = appear(u, 0.35 + k * 0.15, 0.12)
        if v > 0: c.save(); c.translate(0, 25 * (1 - v)); label(c, 540, 250 + k * 85, w_, 44, PB if k == 1 else IVORY, True, "c", mono=False); c.restore()

def sc_aesthetic(c, u, t):
    v0 = 1 - appear(u, 0.25); rrect(c, 420, 130, 240, 300, 6); fill(c, (1, 1, 1), 0.9 * v0, keep=True); stroke(c, 2, (0.6, 0.6, 0.65), v0)
    label(c, 540, 280, "CLINICAL", 22, (0.4, 0.4, 0.45), True, "c") if v0 > 0.1 else None
    tiles = [("SCANDINAVIAN INTERIORS", 90), ("VINTAGE MAGAZINES", 400), ("SLOW SUNDAY MORNINGS", 710)]
    for k, (txt, x) in enumerate(tiles):
        v = appear(u, 0.35 + k * 0.15)
        if v <= 0: continue
        card(c, x, 140, 280, 300, v, PB); label(c, x + 140, 470, txt, 13, IVORY, True, "c")
        if k == 0:                                                         # chair + window
            c.rectangle(x + 40, 170, 100, 120); stroke(c, 2.5, IVORY, v); c.move_to(x + 90, 170); c.line_to(x + 90, 290); stroke(c, 2, IVORY, v)
            c.move_to(x + 170, 380); c.line_to(x + 170, 320); c.line_to(x + 240, 320); c.move_to(x + 170, 350); c.line_to(x + 240, 350); c.line_to(x + 240, 410); stroke(c, 3, IVORY, v)
        elif k == 1:
            rrect(c, x + 70, 170, 140, 200, 4); fill(c, (0.97, 0.94, 0.88), v); serif(c, x + 140, 200, "Sunday", 26, (0.06, 0.1, 0.25), a=v)
            c.new_sub_path(); c.arc(x + 140, 290, 40, 0, 2 * math.pi); stroke(c, 2, (0.3, 0.36, 0.5), v)
        else:
            c.new_sub_path(); c.arc(x + 210, 200, 30, 0, 2 * math.pi); c.set_source_rgba(1, 0.9, 0.6, v); c.fill()
            rrect(c, x + 80, 300, 90, 80, 10); stroke(c, 3, IVORY, v); c.new_sub_path(); c.arc(x + 175, 335, 18, -1.4, 1.4); stroke(c, 3, IVORY, v)
            for j in range(3): c.move_to(x + 105 + j * 20, 290); c.curve_to(x + 95 + j * 20, 270, x + 115 + j * 20, 255, x + 105 + j * 20, 235); stroke(c, 2, IVORY, 0.5 * v)

def sc_packaging(c, u, t):
    if u < 0.28:                                                            # sketch phase: dashed jar outline drawing in
        v = ease(u / 0.28); c.set_dash([6, 6]); rrect(c, 420, 240, 240 * v, 150, 24); stroke(c, 2, PB); rrect(c, 410, 205, 260 * v, 40, 14); stroke(c, 2, PB); c.set_dash([])
        serif(c, 540, 320, "Dear Sunday.", 30, PB, italic=False, a=v); label(c, 540, 470, "PACKAGING SKETCH", 14, DIM, True, "c")
    elif u < 0.55:
        c.rectangle(240, 440, 600, 14); fill(c, (0.55, 0.45, 0.38)); c.new_sub_path(); c.arc(540, 230, 150, math.pi, 2 * math.pi); stroke(c, 3, IVORY, 0.6)
        jar(c, 470, 360, 1.0); box(c, 680, 350, 0.95)
        for k, txt in enumerate(("NOT FOR THE CABINET", "MADE FOR THE VANITY")):
            if u > 0.3 + k * 0.1: label(c, 140 + k * 600, 110, txt, 15, PB, True)
    else:                                                                    # the real product photo, framed like a camera shot
        v = appear(u, 0.55, 0.1); z = 1.0 + 0.08 * ease((u - 0.55) / 0.45)
        c.rectangle(150, 478, 780, 12); fill(c, (0.55, 0.45, 0.38), v)
        c.save(); c.translate(540, 330); c.scale(z, z); c.translate(-540, -330); jar(c, 400, 350, 1.45, v); box(c, 700, 365, 1.25, v); c.restore()
        for (x, y, sx, sy) in ((150, 90, 1, 1), (930, 90, -1, 1), (150, 530, 1, -1), (930, 530, -1, -1)):
            c.move_to(x, y + 34 * sy); c.line_to(x, y); c.line_to(x + 34 * sx, y); stroke(c, 5, IVORY, v)
        if u < 0.62: c.rectangle(0, 0, 1080, 608); c.set_source_rgba(1, 1, 1, 0.6 * (1 - (u - 0.55) / 0.07)); c.fill()

CITIES = [("STOCKHOLM", 560, 150), ("DUBLIN", 470, 175), ("SINGAPORE", 820, 380), ("SEOUL", 868, 228), ("TOKYO", 912, 248)]
def worldmap(c, a=1.0):
    blobs = [(170, 200, 160, 110), (280, 380, 80, 120), (520, 200, 90, 70), (560, 330, 80, 110), (760, 230, 180, 110), (860, 430, 70, 40)]
    for x, y, w, h in blobs:
        c.save(); c.translate(x, y); c.scale(w, h); c.new_sub_path(); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.set_source_rgba(0.69, 0.82, 0.93, 0.12 * a); c.fill_preserve(); stroke(c, 1.5, DIM, a)

def sc_map(c, u, t):
    worldmap(c)
    for k, (n_, x, y) in enumerate(CITIES):
        v = appear(u, 0.1 + k * 0.12)
        if v <= 0: continue
        for r in (10, 22 + 8 * math.sin(t * 4 + k)): c.new_sub_path(); c.arc(x, y, r, 0, 2 * math.pi); stroke(c, 2.5, PB, v)
        label(c, x + (-28 if k in (1, 3) else 40), y + (-26 if k == 3 else 0), n_, 13, IVORY, True, "r" if k in (1, 3) else "l")
    if u > 0.75: poly(c, [(470, 175), (560, 150), (868, 228), (912, 248), (820, 380)], 2, PB, appear(u, 0.75), [6, 8])
    rrect(c, 360, 520, 360, 40, 8); fill(c, PANEL, keep=True); stroke(c, 2, PB); label(c, 540, 540, "IMAGINED LAUNCH SCENARIO", 14, PB, True, "c")

def phone(c, x, y, kind, v):
    rrect(c, x, y, 190, 360, 24); fill(c, (0.03, 0.05, 0.1), v, keep=True); stroke(c, 3, IVORY, v)
    c.save(); rrect(c, x + 10, y + 12, 170, 336, 16); c.clip(); c.rectangle(x + 10, y + 12, 170, 336); fill(c, (0.95, 0.92, 0.86), v)
    if kind == 0:   # routine
        jar(c, x + 95, y + 190, 0.6, v); label(c, x + 95, y + 300, "MY SUNDAY ROUTINE", 10, (0.06, 0.1, 0.25), True, "c")
    elif kind == 1:  # shelf tour
        for j in range(3): c.rectangle(x + 20, y + 110 + j * 80, 150, 6); fill(c, (0.55, 0.45, 0.38), v)
        jar(c, x + 95, y + 160, 0.35, v); label(c, x + 95, y + 330, "SHELF TOUR", 10, (0.06, 0.1, 0.25), True, "c")
    else:            # sunday reset
        c.new_sub_path(); c.arc(x + 140, y + 70, 22, 0, 2 * math.pi); c.set_source_rgba(1, 0.85, 0.5, v); c.fill()
        tartan(c, x + 10, y + 230, 170, 40, v); jar(c, x + 95, y + 190, 0.4, v); label(c, x + 95, y + 310, "SUNDAY RESET", 10, (0.06, 0.1, 0.25), True, "c")
    c.restore()
    label(c, x + 30, y + 345, "♥", 18, RED, True, mono=False) if v > 0.9 else None

def sc_social(c, u, t):
    for k in range(3):
        v = appear(u, 0.05 + k * 0.18, 0.15)
        if v > 0: c.save(); c.translate(0, 30 * (1 - v)); phone(c, 140 + k * 290, 90, k, v); c.restore()
    label(c, 540, 485, "ILLUSTRATED · FICTIONAL SCENARIO", 12, DIM, True, "c")

def sc_ritual(c, u, t):
    tartan(c, 0, 470, 1080, 30, 0.8)
    items = ["SUNLIGHT", "COFFEE", "CREAM MASK", "SLOW MORNING"]
    for k, txt in enumerate(items):
        v = appear(u, 0.1 + k * 0.15)
        if v <= 0: continue
        x = 160 + k * 250; c.new_sub_path(); c.arc(x, 280, 80, 0, 2 * math.pi); stroke(c, 3, PB, v)
        if k == 2: jar(c, x, 290, 0.45, v)
        elif k == 0: c.new_sub_path(); c.arc(x, 280, 30, 0, 2 * math.pi); c.set_source_rgba(1, 0.85, 0.5, v); c.fill()
        elif k == 1: rrect(c, x - 30, 260, 50, 45, 8); stroke(c, 3, IVORY, v); c.new_sub_path(); c.arc(x + 22, 282, 12, -1.4, 1.4); stroke(c, 3, IVORY, v)
        else: serif(c, x, 285, "Sun.", 34, IVORY, a=v)
        label(c, x, 400, txt, 13, IVORY, True, "c")
        if k: poly(c, [(x - 170, 280), (x - 80, 280)], 2, PB, v, [5, 6])
    serif(c, 540, 110, "not a cream. a ritual.", 40, IVORY, a=appear(u, 0.6))

def sc_body(c, u, t):
    jar(c, 150, 300, 0.75); label(c, 150, 400, "FACE", 12, IVORY, True, "c")
    v = appear(u, 0.15, 0.2)
    if v > 0: body_cream(c, 330, 300, 0.75 * (0.8 + 0.2 * v), v); label(c, 330, 420, "ENVISIONED BODY CREAM", 11, PB, True, "c")
    bx, by = 760, 300                                                          # simple line figure with the target areas
    c.new_sub_path(); c.arc(bx, by - 170, 38, 0, 2 * math.pi); stroke(c, 3, IVORY)
    c.move_to(bx - 15, by - 132); c.line_to(bx - 15, by - 110); c.move_to(bx + 15, by - 132); c.line_to(bx + 15, by - 110); stroke(c, 3, IVORY)
    c.move_to(bx - 70, by - 105); c.line_to(bx + 70, by - 105); c.line_to(bx + 55, by + 90); c.line_to(bx - 55, by + 90); c.close_path(); stroke(c, 3, IVORY)
    for sx in (-1, 1):
        c.move_to(bx + sx * 70, by - 105); c.line_to(bx + sx * 120, by + 10); c.line_to(bx + sx * 135, by + 100); stroke(c, 3, IVORY)
    spots = [("NECK", bx, by - 118, 0.3, (bx + 120, by - 190)), ("UNDERARMS", bx - 72, by - 85, 0.45, (bx - 260, by - 60)),
             ("UNDERARMS", bx + 72, by - 85, 0.45, None), ("KNUCKLES", bx + 137, by + 108, 0.6, (bx + 120, by + 170)), ("KNUCKLES", bx - 137, by + 108, 0.6, None)]
    for name, x, y, st, lab in spots:
        w_ = appear(u, st, 0.1)
        if w_ <= 0: continue
        r = 16 + 3 * math.sin(t * 4); c.new_sub_path(); c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(0.89, 0.8, 0.78, 0.35 * w_); c.fill_preserve(); stroke(c, 2.5, PB, w_)
        if lab: label(c, lab[0], lab[1], name, 16, PB, True, "c")
    label(c, 540, 560, "UNEVEN TONE, BEYOND THE FACE", 16, IVORY, True, "c") if u > 0.75 else None

def sc_philosophy(c, u, t):
    jar(c, 380, 330, 0.9); body_cream(c, 700, 310, 0.8)
    for k, (txt, y) in enumerate((("TWO PRODUCTS.", 100), ("ONE PHILOSOPHY.", 170))):
        if u > 0.05 + k * 0.2: label(c, 540, y, txt, 40, IVORY if k == 0 else PB, True, "c", mono=False)
    if u > 0.55: serif(c, 540, 470, "skincare that feels as beautiful as it looks", 28, IVORY, a=appear(u, 0.55))

def sc_outro(c, u, t):
    for k, (x, h) in enumerate(((150, 400), (300, 470), (790, 430), (940, 380))):     # giant industry towers
        c.rectangle(x - 60, 520 - h, 120, h); fill(c, (0.12, 0.16, 0.28), keep=True); stroke(c, 2, DIM)
    jar(c, 540, 470, 0.55)
    label(c, 540, 120, "SMALL & INDEPENDENT", 16, PB, True, "c") if u > 0.15 else None
    label(c, 540, 160, "vs. THE BIGGEST NAMES", 16, DIM, True, "c") if u > 0.3 else None
    if u > 0.7:
        v = appear(u, 0.7); rrect(c, 300, 230, 480, 110, 14); fill(c, PANEL, v, keep=True); stroke(c, 3, PB, v)
        label(c, 540, 268, "END OF PART 1", 16, PB, True, "c"); serif(c, 540, 310, "the story really begins", 30, IVORY, a=v)

DRAW = {n: globals()["sc_" + n] for n, _ in SCENES}

# ---------------------------------------------------------------- frame assembly
rnd = random.Random(3); STARS = [(rnd.uniform(0, PW), rnd.uniform(0, PH), rnd.uniform(0.6, 1.8)) for _ in range(140)]

def panel(t):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, PW, PH); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    g = cairo.LinearGradient(0, 0, 0, PH); g.add_color_stop_rgb(0, 0.04, 0.07, 0.17); g.add_color_stop_rgb(1, 0.07, 0.11, 0.25); c.rectangle(0, 0, PW, PH); c.set_source(g); c.fill()
    for x, y, r in STARS: c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.25 + 0.15 * math.sin(t * 2 + x)); c.fill()
    k = 0
    for i, s_ in enumerate(SEGS):
        if t >= s_["s0"]: k = i
    s_ = SEGS[k]; nxt = SEGS[k + 1]["s0"] if k + 1 < len(SEGS) else DUR
    u = (t - s_["s0"]) / max(0.1, nxt - s_["s0"])
    c.save(); DRAW[s_["name"]](c, max(0.0, min(1.0, u)), t); c.restore()
    label(c, 20, 22, "BRAND STORY", 13, DIM, True); c.arc(132, 22, 5, 0, 2 * math.pi); c.set_source_rgb(0.69, 0.82, 0.93); c.fill()
    label(c, PW - 20, 22, "BRAND CONCEPT · IMAGINED LAUNCH STORY", 13, DIM, anchor="r")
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
    d.text((540, PY - 260), "PART 1", font=F_PART, fill=(176, 209, 237), anchor="mm")
    for k, ln in enumerate(TITLE): d.text((540, PY - 185 + k * 54), ln, font=F_TITLE, fill=(255, 255, 255), anchor="mm")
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
