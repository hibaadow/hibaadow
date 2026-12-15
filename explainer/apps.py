"""EXPLAINER (infographic style): "They’re Quietly Influencing You: How Apps Keep You Scrolling", Part 3.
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
TITLE = ("They’re Quietly Influencing You:", "How Apps Keep You Scrolling")

SCENES = [
    ("hook", "You opened the app to check one thing. Forty minutes later, you're still scrolling. That's not a lack of willpower. It's design."),
    ("infinite", "Infinite scroll removed the natural stopping point. No last page. No end of the chapter. Nothing telling your brain you're done. Its inventor, Aza Raskin, has said he regrets how it's being used."),
    ("slot", "Pull to refresh works a lot like a slot machine. Sometimes you get something great, sometimes nothing, and that unpredictability keeps you pulling."),
    ("algo", "The feed learns from everything: what you watch, how long you pause, what you replay, and what you skip. Then it shows you more of whatever keeps you watching."),
    ("autoplay", "Autoplay starts the next video before you've decided to stop. Stopping takes effort. Carrying on takes none."),
    ("badges", "Notification badges are usually red, a colour that grabs attention, and many alerts are designed to pull you straight back in."),
    ("streak", "Streaks turn opening an app into a habit you're scared to break. Miss one day, and your progress is gone."),
    ("likes", "Likes and views give you a small hit of social approval. And because they arrive at random, you keep coming back to check."),
    ("stories", "Content that disappears after twenty four hours adds urgency. If you don't look now, you might miss it."),
    ("tips", "So what can you do? Turn off notifications you don't need, switch your screen to grayscale, set app time limits, and keep your phone out of the bedroom."),
    ("outro", "Because if you're not paying for the product, your attention is. Next, how restaurants quietly make you order more. That's Part 4."),
]
SUBS = {"stories": "Content that disappears after 24 hours adds urgency. If you don’t look now, you might miss it."}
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
AM = ORANGE; PANEL = (0.11, 0.12, 0.13); RED = (1.0, 0.3, 0.32); GRN = (0.45, 0.85, 0.5); BLUE = (0.45, 0.7, 1.0)
def card(c, x, y, w, h, v=1.0, col=None):
    rrect(c, x, y, w, h, 12); fill(c, PANEL, v, keep=True); stroke(c, 2.5, col or LINE, v)

def appear(u, start, dur=0.12): return ease((u - start) / dur)

def phone(c, x, y, w=220, h=420, a=1.0, gray=False):
    rrect(c, x, y, w, h, 28); fill(c, (0.03, 0.03, 0.04), a, keep=True); stroke(c, 3, LINE, a)
    c.save(); rrect(c, x + 10, y + 14, w - 20, h - 28, 20); c.clip(); c.rectangle(x + 10, y + 14, w - 20, h - 28); fill(c, (0.12, 0.12, 0.14), a)
    return (x + 10, y + 14, w - 20, h - 28)

def end_phone(c): c.restore()

POSTCOLS = [(0.95, 0.5, 0.45), (0.45, 0.7, 1.0), (0.95, 0.8, 0.35), (0.55, 0.85, 0.55), (0.85, 0.55, 0.9), (1.0, 0.65, 0.3)]
def feed(c, sx, sy, sw, sh, off, a=1.0, gray=False):
    for k in range(-1, 8):
        y = sy + k * 130 - (off % 130); col = POSTCOLS[(k + int(off // 130)) % 6]
        if gray: g = sum(col) / 3; col = (g, g, g)
        rrect(c, sx + 12, y + 10, sw - 24, 110, 10); fill(c, col, 0.85 * a)

def sc_hook(c, u, t):
    sx, sy, sw, sh = phone(c, 140, 80, a=1.0); feed(c, sx, sy, sw, sh, t * 160); end_phone(c)
    mins = int(1 + 40 * ease(u / 0.7)); card(c, 480, 130, 460, 160, 1.0, AM); label(c, 505, 170, "\"JUST CHECKING ONE THING\"", 15, DIM, True)
    label(c, 505, 240, f"{mins} MIN LATER", 44, AM, True, mono=False)
    if u > 0.7: label(c, 710, 400, "NOT WILLPOWER. DESIGN.", 26, LINE, True, "c", mono=False)

def sc_infinite(c, u, t):
    sx, sy, sw, sh = phone(c, 140, 80); feed(c, sx, sy, sw, sh, t * 220); end_phone(c)
    label(c, 260, 530, "∞", 46, AM, True, "c", mono=False)
    for k, txt in enumerate(("NO LAST PAGE", "NO END OF CHAPTER", "NO \"YOU'RE DONE\"")):
        v = appear(u, 0.1 + k * 0.15)
        if v > 0: label(c, 480, 140 + k * 60, "✕  " + txt, 22, RED, True, mono=False)
    if u > 0.65: card(c, 480, 340, 480, 130, appear(u, 0.65), AM); label(c, 505, 375, "ITS INVENTOR, AZA RASKIN,", 14, DIM, True); label(c, 505, 425, "has said he regrets it", 24, AM, True, mono=False)

def sc_slot(c, u, t):
    rrect(c, 120, 120, 420, 320, 24); fill(c, (0.35, 0.1, 0.12), keep=True); stroke(c, 3)
    syms = ["♥", "★", "✉", "♥", "☺", "★"]
    for k in range(3):
        x = 180 + k * 120; rrect(c, x, 190, 100, 140, 10); fill(c, (0.95, 0.93, 0.88), keep=True); stroke(c, 2)
        spin = t * 12 + k * 1.7 if (u < 0.35 + k * 0.15) else 0
        label(c, x + 50, 260, syms[int(spin + k * 2) % 6] if spin else ["♥", "✉", "★"][k], 46, RED, True, "c", mono=False)
    c.move_to(560, 180); c.line_to(560, 300); stroke(c, 6, LINE); c.new_sub_path(); c.arc(560, 170, 16, 0, 2 * math.pi); fill(c, RED)
    sx, sy, sw, sh = phone(c, 700, 80, 220, 420); end_phone(c)
    pull = 40 * abs(math.sin(t * 3)) if u < 0.8 else 0; c.new_sub_path(); c.arc(810, 130 + pull, 14, 0, 5.2); stroke(c, 3, AM)
    label(c, 810, 300, "PULL TO", 18, LINE, True, "c"); label(c, 810, 330, "REFRESH", 18, AM, True, "c")
    label(c, 330, 490, "SOMETIMES GREAT. SOMETIMES NOTHING.", 16, AM, True, "c")

def sc_algo(c, u, t):
    sx, sy, sw, sh = phone(c, 120, 80); rrect(c, sx + 12, sy + 80, sw - 24, 200, 12); fill(c, POSTCOLS[1]); end_phone(c)
    sig = [("WATCHED", "100%"), ("PAUSED", f"{1.2 + 2 * ease(u):.1f}s"), ("REPLAYED", "x2"), ("SKIPPED", "0.4s")]
    for k, (a_, b_) in enumerate(sig):
        v = appear(u, 0.1 + k * 0.12)
        if v > 0:
            poly(c, [(360, 280), (470, 120 + k * 90)], 2, AM, v, [5, 6]); card(c, 470, 85 + k * 90, 300, 70, v)
            label(c, 490, 120 + k * 90, a_, 15, DIM, True); label(c, 750, 120 + k * 90, b_, 20, AM, True, "r")
    if u > 0.7: label(c, 880, 300, "MORE OF", 18, LINE, True, "c"); label(c, 880, 330, "WHATEVER", 18, AM, True, "c"); label(c, 880, 360, "KEEPS YOU", 18, LINE, True, "c")

def sc_autoplay(c, u, t):
    rrect(c, 160, 90, 760, 400, 16); fill(c, (0.07, 0.07, 0.08), keep=True); stroke(c, 3)
    n = max(0, 5 - int(5 * ease((u - 0.15) / 0.6)))
    c.new_sub_path(); c.arc(540, 270, 90, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - n / 5)); stroke(c, 10, AM)
    label(c, 540, 270, str(n) if n else "▶", 70, LINE, True, "c", mono=False); label(c, 540, 400, "NEXT VIDEO IN...", 16, DIM, True, "c")
    if u > 0.75: label(c, 540, 540, "STOPPING TAKES EFFORT. CONTINUING TAKES NONE.", 15, AM, True, "c")

def sc_badges(c, u, t):
    for k, (x, y) in enumerate(((200, 150), (380, 150), (560, 150), (200, 330), (380, 330), (560, 330))):
        rrect(c, x - 60, y - 60, 120, 120, 26); fill(c, POSTCOLS[k], 0.8)
        v = appear(u, 0.1 + k * 0.08)
        if v > 0: c.new_sub_path(); c.arc(x + 55, y - 55, 22 * v, 0, 2 * math.pi); fill(c, RED); label(c, x + 55, y - 55, str((k * 7) % 9 + 1), 18, (1, 1, 1), True, "c", mono=False)
    if u > 0.6: card(c, 700, 160, 300, 220, appear(u, 0.6), RED); label(c, 720, 200, "RED", 30, RED, True, mono=False); label(c, 720, 250, "GRABS", 22, LINE, True); label(c, 720, 290, "ATTENTION", 22, LINE, True)

def sc_streak(c, u, t):
    days = int(1 + 99 * ease(u / 0.55))
    c.move_to(330, 420); c.curve_to(210, 380, 260, 240, 330, 160); c.curve_to(400, 240, 450, 380, 330, 420); c.close_path(); fill(c, AM, 0.9)
    label(c, 330, 340, str(days), 54, (0.1, 0.08, 0.05), True, "c", mono=False); label(c, 330, 470, "DAY STREAK", 16, AM, True, "c")
    if u > 0.6:
        v = appear(u, 0.6); card(c, 560, 170, 400, 200, v, RED); label(c, 585, 210, "MISS ONE DAY?", 18, DIM, True)
        label(c, 585, 280, f"{days} → 0", 42, RED, True, mono=False)

def sc_likes(c, u, t):
    sx, sy, sw, sh = phone(c, 140, 80); rrect(c, sx + 12, sy + 60, sw - 24, 240, 12); fill(c, POSTCOLS[4]); end_phone(c)
    rnd = [0.1, 0.18, 0.21, 0.4, 0.43, 0.45, 0.7, 0.88]
    n = sum(1 for r in rnd if u > r)
    label(c, 250, 470, f"♥ {n * 3 + (n > 5) * 17}", 26, RED, True, "c", mono=False)
    for k, r in enumerate(rnd):
        if r < u < r + 0.12: yy = 380 - (u - r) * 900; label(c, 250 + (k % 3 - 1) * 40, yy, "♥", 32, RED, True, "c", mono=False)
    label(c, 520, 180, "SOCIAL APPROVAL", 24, LINE, True); label(c, 520, 240, "ARRIVING AT RANDOM", 24, AM, True); label(c, 520, 300, "→ YOU KEEP CHECKING", 20, DIM, True)

def sc_stories(c, u, t):
    for k in range(5):
        x = 180 + k * 180; v = 1 - ease((u - 0.1) / 0.8) * (0.2 + k * 0.16)
        c.new_sub_path(); c.arc(x, 250, 60, -math.pi / 2, -math.pi / 2 + 2 * math.pi * max(0, v)); stroke(c, 8, AM)
        c.new_sub_path(); c.arc(x, 250, 48, 0, 2 * math.pi); fill(c, POSTCOLS[k], 0.8)
        label(c, x, 340, f"{max(0, int(24 * v))}h left", 14, DIM, True, "c")
    if u > 0.55: label(c, 540, 450, "LOOK NOW, OR MISS IT.", 30, AM, True, "c", mono=False)

def sc_tips(c, u, t):
    sx, sy, sw, sh = phone(c, 120, 80); feed(c, sx, sy, sw, sh, 0, 1.0, gray=u > 0.35); end_phone(c)
    tips = ["TURN OFF EXTRA NOTIFICATIONS", "SWITCH TO GRAYSCALE", "SET APP TIME LIMITS", "NO PHONE IN THE BEDROOM"]
    for k, tp in enumerate(tips):
        v = appear(u, 0.1 + k * 0.15)
        if v > 0: label(c, 430, 140 + k * 85, "✓  " + tp, 22, GRN, True, mono=False)

def sc_outro(c, u, t):
    label(c, 540, 150, "IF YOU'RE NOT PAYING FOR THE PRODUCT...", 24, LINE, True, "c", mono=False) if u > 0.05 else None
    label(c, 540, 220, "YOUR ATTENTION IS.", 40, AM, True, "c", mono=False) if u > 0.3 else None
    if u > 0.6:
        v = appear(u, 0.6); rrect(c, 180, 330, 720, 140, 14); fill(c, PANEL, v, keep=True); stroke(c, 3, AM, v)
        label(c, 540, 370, "PART 4", 18, AM, True, "c"); label(c, 540, 420, "HOW RESTAURANTS MAKE YOU ORDER MORE", 22, LINE, True, "c")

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
    mins = 42 + int(t * 3); label(c, PW - 20, 22, f"SCREEN TIME: {int(t * 0.33) // 60}h {int(t * 0.33) % 60:02d}m", 13, DIM, anchor="r")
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
    d.text((540, PY - 260), "PART 3", font=F_PART, fill=(255, 184, 51), anchor="mm")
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
