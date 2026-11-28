"""NATALEE — frame renderer (Pillow, flat 2D), to the creator's own script.
Kayla is drawn as the house girl character (white stick figure, red hoodie, black joggers, long dark hair).

usage: python render.py <start_frame> <end_frame> <out.mp4>  |  python render.py --still <t> <out.png>"""
import importlib.util, json, math, os, subprocess, sys
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
def _load(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
am = _load("am", os.path.join(HERE, "..", "2am-delivery", "render.py"))       # shared toolkit (captions, cards, bubbles)
ml = _load("ml", os.path.join(HERE, "..", "man-by-the-lift", "render.py"))    # the girl character
m35, lb = am.m35, am.lb
Cv, camera, F, post = lb.Cv, lb.camera, lb.F, lb.post
clamp, lerp, ease, eout, prog, hrand = lb.clamp, lb.lerp, lb.ease, lb.eout, lb.prog, lb.hrand
W, H, FPS, SS = lb.W, lb.H, lb.FPS, lb.SS
BG, CARD, WHITE, GREY, RED, BLUE, AMBER, GREEN, PAPER, INK = am.BG, am.CARD, am.WHITE, am.GREY, am.RED, am.BLUE, am.AMBER, am.GREEN, am.PAPER, am.INK
card, slide, bubble, bg = am.card, am.slide, am.bubble, am.bg

TL = json.load(open(os.path.join(HERE, "timeline.json")))
LINES = TL["lines"]; DUR = TL["duration"]
am.LINES = LINES                     # captions + chunk timing read this
chunk_t = am.chunk_t
SUIT = (24, 26, 40); ELISE = (70, 40, 58)


def girl(cv, x, fy, s=1.0, look=0.0, bump=0.0, eyes=True, back=False, arms_up=0.0):
    ml.girl(cv, x, fy, s=s, eyes=eyes, look=look, back=back, arms_up=arms_up)
    if bump > 0 and not back:        # pregnancy bump over the hoodie
        hip = fy - 300 * s
        cv.ell(x + 8 * s, hip - 90 * s, 70 * s * bump, 62 * s * bump, m35.lb.HOODIE)
        cv.ell(x + 8 * s, hip - 90 * s, 70 * s * bump, 62 * s * bump, None, outline=m35.lb.HOODIE_D, w=4 * s)


def victor(cv, x, fy, s=1.0):
    m35.suit_man(cv, x, fy, s=s, shades=False, color=SUIT)


def elise(cv, x, fy, s=1.0):
    m35.suit_man(cv, x, fy, s=s, shades=False, color=ELISE, rim=(110, 70, 96))
    hy = fy - (310 + 300 + 64) * s
    cv.d.chord([(x - 64 * s) * SS, (hy - 74 * s) * SS, (x + 64 * s) * SS, (hy + 40 * s) * SS], 180, 360, fill=(30, 22, 22))
    cv.circ(x, hy - 76 * s, 28 * s, (30, 22, 22))            # bun


def phone(cv, x0=230, y0=330, w=620, h=1060):
    return m35.phone_frame(cv, x0, y0, w, h)


def toddler(cv, x, fy, s, ph):
    b = abs(math.sin(ph)) * 8 * s
    cv.line([(x - 10 * s, fy - 60 * s - b), (x - 16 * s, fy)], (220, 220, 230), 12 * s)
    cv.line([(x + 10 * s, fy - 60 * s - b), (x + 16 * s, fy)], (220, 220, 230), 12 * s)
    cv.rrect(x - 30 * s, fy - 130 * s - b, x + 30 * s, fy - 55 * s - b, 14 * s, (160, 190, 230))
    cv.circ(x, fy - 160 * s - b, 32 * s, (240, 240, 246))


def crib(cv, x, y, s=1.0, baby=True):
    cv.rect(x - 110 * s, y - 70 * s, x + 110 * s, y - 60 * s, (210, 200, 190))
    cv.rect(x - 110 * s, y + 40 * s, x + 110 * s, y + 50 * s, (210, 200, 190))
    for k in range(9):
        bx = x - 100 * s + k * 25 * s
        cv.rect(bx, y - 60 * s, bx + 5 * s, y + 40 * s, (200, 190, 180))
    for sg in (-1, 1):
        cv.rect(x + sg * 110 * s - 6 * s, y - 90 * s, x + sg * 110 * s + 6 * s, y + 90 * s, (180, 170, 160))
    if baby:
        cv.circ(x, y + 10 * s, 20 * s, (240, 236, 240)); cv.rrect(x - 26 * s, y + 20 * s, x + 26 * s, y + 40 * s, 8 * s, (200, 220, 245))


def police_lights(cv, t, x, y, a=1.0):
    on = int(t * 6) % 2
    cv.glow(x - 60, y, 220, (230, 30, 50) if on else (40, 90, 255), int(170 * a))
    cv.glow(x + 60, y, 220, (40, 90, 255) if on else (230, 30, 50), int(170 * a))


# ---------------------------------------------------------------- scenes
def sc_hook(cv, t, lt, i):
    bg(cv, RED, 40)
    q = eout(prog(lt, 0.2, 0.9))
    cv.text((540, 560 + am.slide(q, 30)), "THE DARK SIDE", "anton", 150, WHITE)
    cv.text((540, 720 + am.slide(q, 30)), "OF SURROGACY", "anton", 150, RED)
    cv.glow_ell(540, 640, 460, 160, RED, int(90 * q))
    girl(cv, 540, 1380, s=0.75, look=0.0, bump=1.0)
    return (540, 960, lerp(1.0, 1.05, prog(lt, 0, 3)))


def sc_broke(cv, t, lt, i):
    bg(cv, AMBER, 30)
    girl(cv, 300, 1380, s=0.85, look=0.8)
    u = prog(lt, 0.3, 0.7); y = 470 + slide(u)
    card(cv, 520, y, 990, y + 220); cv.text((560, y + 60), "BALANCE", "inters", 30, GREY, anchor="lm")
    cv.text((560, y + 145), "$212.40", "mono", 74, RED, anchor="lm")
    for k, (a, b) in enumerate((("RENT DUE", "$1,400"), ("GROCERIES", "$86"))):
        t0 = chunk_t(i, 3) + k * 0.4; u = prog(t, t0, t0 + 0.35)
        if u <= 0: continue
        y = 760 + k * 170 + slide(u)
        card(cv, 520, y, 990, y + 130); cv.text((560, y + 65), a, "interx", 40, WHITE, anchor="lm"); cv.text((950, y + 65), b, "mono", 40, AMBER, anchor="rm")
    return (540, 960, 1.0)


def sc_signup(cv, t, lt, i):
    bg(cv, BLUE, 28)
    sx0, sy0, sx1, sy1 = phone(cv)
    cx = (sx0 + sx1) / 2
    cv.rect(sx0, sy0 + 60, sx1, sy0 + 420, (230, 222, 240))
    cv.circ(cx, sy0 + 190, 70, (180, 150, 210)); cv.circ(cx, sy0 + 170, 26, (250, 246, 252)); cv.ell(cx, sy0 + 220, 40, 28, (250, 246, 252))
    cv.text((cx, sy0 + 320), "Surrogacy", "interx", 58, (70, 40, 110))
    cv.text((cx, sy0 + 380), "Agency", "inters", 30, (120, 100, 140))
    cv.text((cx, sy0 + 500), "Help a family", "interx", 46, WHITE); cv.text((cx, sy0 + 560), "grow.", "interx", 46, WHITE)
    if t >= chunk_t(i, 2):
        q = eout(prog(t, chunk_t(i, 2), chunk_t(i, 2) + 0.3))
        cv.rrect(sx0 + 60, sy0 + 640, sx1 - 60, sy0 + 720, 40, (40, 140, 90)); cv.text((cx, sy0 + 680), "Earn extra money", "interx", 34, WHITE)
    tap = prog(t, chunk_t(i, 3), chunk_t(i, 3) + 0.3)
    cv.rrect(sx0 + 90, sy1 - 200, sx1 - 90, sy1 - 100, 50, (150, 90, 220) if tap < 0.5 else (110, 60, 170))
    cv.text((cx, sy1 - 150), "APPLY" if tap < 1 else "APPLIED", "interx", 44, WHITE)
    return (540, 900, 1.0)


def sc_couple(cv, t, lt, i):
    bg(cv, (200, 120, 220), 26)
    u = prog(lt, 0, 0.4); y0 = 360 + slide(u)
    card(cv, 120, y0, 960, y0 + 980)
    cv.text((540, y0 + 70), "YOUR MATCH", "mono", 32, GREY)
    victor(cv, 420, y0 + 700, 0.55); elise(cv, 660, y0 + 700, 0.55)
    if t >= chunk_t(i, 1):
        cv.text((540, y0 + 790), "Sylvia & Guojun", "interx", 52, WHITE)
    if t >= chunk_t(i, 2):
        cv.rrect(250, y0 + 850, 830, y0 + 920, 20, (70, 40, 58)); cv.text((540, y0 + 885), "Want a second child", "inters", 32, (255, 200, 220))
    return (540, 900, 1.0)


def sc_pregnant(cv, t, lt, i):
    bg(cv, GREEN, 26)
    q = eout(prog(lt, 0.1, 0.6))
    cv.rrect(470, 420, 610, 1000, 60, (240, 240, 246)); cv.rrect(495, 560, 585, 700, 14, (210, 226, 240))
    cv.line([(540, 590), (540, 670)], (220, 40, 80), 12); cv.line([(500, 630), (580, 630)], (220, 40, 80), 12 * q)
    cv.glow(540, 630, 160, (255, 120, 160), int(110 * q))
    if t >= chunk_t(i, 2):
        cv.glow_ell(540, 1150, 500, 300, RED, 60)
        cv.text((540, 1150), "…then the strange part", "interx", 50, RED)
    return (540, 900, lerp(1.0, 1.08, ease(prog(lt, 0, 4))))


def sc_noshow(cv, t, lt, i):
    bg(cv, BLUE, 22)
    cv.rect(0, 1240, W, H, (26, 24, 34))
    for k, x in enumerate((180, 400, 620, 840)):              # waiting-room chairs
        cv.rrect(x - 80, 1080, x + 80, 1180, 16, (60, 64, 90)); cv.rect(x - 70, 1180, x - 60, 1240, (40, 40, 50)); cv.rect(x + 60, 1180, x + 70, 1240, (40, 40, 50))
    girl(cv, 180, 1240, s=0.62, look=0.9, bump=1.1)
    for k, x in enumerate((620, 840)):
        cv.rrect(x - 60, 1110, x + 60, 1150, 8, PAPER); cv.text((x, 1130), "RESERVED", "mono", 18, INK)
    labels = [("12-week scan", chunk_t(i, 0)), ("Anatomy scan", chunk_t(i, 2)), ("Heartbeat", chunk_t(i, 3))]
    for k, (a, t0) in enumerate(labels):
        u = prog(t, t0, t0 + 0.3)
        if u <= 0: continue
        y = 400 + k * 170 + slide(u)
        card(cv, 160, y, 920, y + 130); cv.text((200, y + 65), a, "interx", 40, WHITE, anchor="lm")
        cv.text((880, y + 65), "Hales: absent", "inters", 32, RED, anchor="rm")
    return (540, 960, 1.0)


def sc_onread(cv, t, lt, i):
    bg(cv, BLUE, 26)
    sx0, sy0, sx1, sy1 = phone(cv)
    cv.text(((sx0 + sx1) / 2, sy0 + 90), "Sylvia & Guojun", "interx", 36, WHITE)
    msgs = [("Scan pics! Baby's healthy", chunk_t(i, 0)), ("Week 18 update!", chunk_t(i, 1)), ("Felt the first kick today!!", chunk_t(i, 2))]
    y = sy0 + 200
    for txt, t0 in msgs:
        u = prog(t, t0, t0 + 0.3)
        if u <= 0: continue
        f = F("inters", 34); w = f.getlength(txt) + 60
        yy = y + slide(u, 30)
        cv.rrect(sx1 - 30 - w, yy, sx1 - 30, yy + 80, 30, (60, 120, 240)); cv.text((sx1 - 60 - w + 60, yy + 40), txt, "inters", 34, WHITE, anchor="lm")
        y += 120
    if t >= chunk_t(i, 3):
        cv.text((sx1 - 40, y), "Read 11:42 PM", "inters", 28, GREY, anchor="rt")
    return (540, 900, 1.0)


def sc_posting(cv, t, lt, i):
    bg(cv, (255, 120, 170), 26)
    u = prog(lt, 0, 0.4); y0 = 380 + slide(u)
    card(cv, 150, y0, 930, y0 + 920)
    cv.circ(220, y0 + 70, 34, (255, 150, 180)); cv.text((275, y0 + 70), "Kayla · surrogacy journey", "interx", 34, WHITE, anchor="lm")
    cv.rect(170, y0 + 130, 910, y0 + 690, (40, 34, 50))
    girl(cv, 540, y0 + 670, s=0.6, look=0.0, bump=1.15)
    cv.text((190, y0 + 750), "Week 20, carrying for a family!", "inters", 32, WHITE, anchor="lm")
    likes = int(lerp(3, 12480, eout(prog(t, chunk_t(i, 2), chunk_t(i, 3) + 1.0))))
    cv.text((190, y0 + 830), f"{likes:,} likes", "interx", 36, (255, 120, 150), anchor="lm")
    return (540, 900, 1.0)


def sc_dm(cv, t, lt, i):
    bg(cv, (180, 120, 255), 26)
    sx0, sy0, sx1, sy1 = phone(cv)
    cv.text(((sx0 + sx1) / 2, sy0 + 90), "Message request", "interx", 34, WHITE)
    cv.text(((sx0 + sx1) / 2, sy0 + 140), "New message", "inters", 28, GREY)
    if t >= chunk_t(i, 1):
        lines = ["Hey, this is gonna sound", "so weird, but I think I'm", "carrying a baby for the", "same couple that you are."]
        n = 1 + int(3 * clamp((t - chunk_t(i, 1)) / max(0.3, chunk_t(i, 3) - chunk_t(i, 1))))
        cv.rrect(sx0 + 30, sy0 + 220, sx1 - 70, sy0 + 260 + 60 * n, 30, (52, 44, 66))
        for k in range(n):
            cv.text((sx0 + 60, sy0 + 260 + k * 60), lines[k], "inters", 34, WHITE, anchor="lm")
    return (540, 900, 1.0)


def sc_more(cv, t, lt, i):
    bg(cv, (180, 120, 255), 30)
    names = ["Another surrogate"] * 6
    n = 1 + int(5 * eout(prog(lt, 0.3, LINES[i]["dur"] - 0.3)))
    for k in range(n):
        y = 380 + k * 112
        card(cv, 160, y, 920, y + 94, c=(40, 33, 52), r=22)
        cv.circ(215, y + 47, 28, (120 + k * 15, 90, 200)); cv.text((265, y + 47), names[k], "interx", 34, WHITE, anchor="lm")
        cv.text((880, y + 47), "same couple?", "inters", 28, RED, anchor="rm")
    cv.circ(880, 330, 46, RED); cv.text((880, 330), str(n), "interx", 50, WHITE)
    return (540, 960, 1.0)


def sc_eight(cv, t, lt, i):
    cv.rect(0, 0, W, H, (12, 8, 14)); cv.glow_ell(540, 820, 560, 420, RED, 50)
    victor(cv, 470, 1020, 0.42); elise(cv, 610, 1020, 0.42)
    for k in range(8):
        a = -math.pi / 2 + k * math.pi / 4
        x, y = 540 + math.cos(a) * 380, 820 + math.sin(a) * 380
        u = prog(lt, 0.1 + k * 0.08, 0.4 + k * 0.08)
        if u <= 0: continue
        cv.line([(x, y + 40), (540, 820)], (120, 40, 60), 3)
        girl(cv, x, y + 120, s=0.26, look=0.0, bump=1.2)
    return (540, 900, 1.0)


def sc_dig(cv, t, lt, i):
    bg(cv, BLUE, 24)
    u = prog(lt, 0, 0.4); y0 = 400 + slide(u)
    cv.rect(170, y0, 910, y0 + 900, (236, 232, 224))
    cv.text((540, y0 + 70), "BUSINESS REGISTRY", "mono", 30, (100, 96, 110))
    cv.text((540, y0 + 150), "THE SURROGACY AGENCY", "interx", 50, INK)
    cv.rect(220, y0 + 210, 860, y0 + 214, (190, 186, 180))
    cv.text((230, y0 + 280), "Status: Active", "inters", 32, (90, 86, 96), anchor="lm")
    cv.text((230, y0 + 400), "Registered officers:", "inters", 34, INK, anchor="lm")
    for k in range(2):
        cv.rrect(230, y0 + 470 + k * 110, 760, y0 + 540 + k * 110, 8, (30, 28, 34))
    return (540, 960, lerp(1.0, 1.1, ease(prog(lt, 1.5, 4.5))))


def sc_owners(cv, t, lt, i):
    sc_dig(cv, t, 0.5, i)
    y0 = 400
    nc = len(LINES[i]["chunks"])
    if t < chunk_t(i, nc - 2): return (540, 960, 1.0)
    for k, nm in enumerate(("Sylvia · Founder", "Guojun · Founder")):
        cv.rrect(230, y0 + 470 + k * 110, 860, y0 + 540 + k * 110, 8, (255, 226, 120))
        cv.text((250, y0 + 505 + k * 110), nm, "interx", 38, INK, anchor="lm")
    if t >= chunk_t(i, nc - 1):
        q = eout(prog(t, chunk_t(i, nc - 1), chunk_t(i, nc - 1) + 0.25))
        im = Image.new("RGBA", (760, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([14, 14, 746, 206], radius=12, outline=(210, 30, 50, 235), width=10)
        d.text((380, 112), "FOUNDED BY THE COUPLE", font=F("anton", int(lerp(110, 74, q))), fill=(210, 30, 50, 240), anchor="mm")
        im = im.rotate(-6, expand=True).resize((int(im.width * 0.9 * SS), int(im.height * 0.9 * SS)))
        cv.im.paste(im, (int(540 * SS - im.width / 2), int(1140 * SS - im.height / 2)), im)
    return (540, 960, 1.05)


def sc_police(cv, t, lt, i):
    cv.rect(0, 0, W, H, (10, 12, 26)); cv.glow_ell(800, 300, 400, 300, (120, 140, 220), 30)
    cv.poly([(0, 1000), (380, 820), (760, 900), (W, 760), (W, H), (0, H)], (18, 20, 30))        # hills
    hx = 640
    cv.rect(hx - 260, 640, hx + 260, 900, (44, 40, 56)); cv.poly([(hx - 290, 650), (hx, 520), (hx + 290, 650)], (34, 30, 44))
    for r in range(2):
        for c in range(4):
            lit = (r + c) % 2 == 0
            cv.rect(hx - 210 + c * 120, 680 + r * 100, hx - 150 + c * 120, 740 + r * 100, (255, 214, 150) if lit else (20, 20, 30))
    for k in range(14):                                         # gate bars
        gx = 120 + k * 34; cv.rect(gx, 980, gx + 8, 1180, (60, 60, 72))
    cv.rect(110, 980, 600, 994, (60, 60, 72))
    u = ease(prog(t, chunk_t(i, 1), chunk_t(i, 2) + 1.0))
    cx = lerp(-300, 760, u)
    cv.rrect(cx - 200, 1200, cx + 200, 1310, 30, (230, 232, 240)); cv.rrect(cx - 120, 1140, cx + 100, 1220, 30, (230, 232, 240))
    cv.rect(cx - 200, 1240, cx + 200, 1262, (30, 40, 90)); cv.text((cx, 1285), "POLICE", "interx", 30, (30, 40, 90))
    for wx in (cx - 130, cx + 130): cv.circ(wx, 1315, 40, (10, 10, 14))
    cv.rect(cx - 50, 1128, cx + 30, 1142, (200, 30, 40)); police_lights(cv, t, cx - 10, 1135, 0.9)
    return (540, lerp(900, 1000, ease(prog(lt, 0, 5))), 1.0)


def sc_cribs(cv, t, lt, i):
    cv.rect(0, 0, W, H, (36, 32, 40)); cv.rect(0, 1100, W, H, (54, 48, 52))
    cv.glow_ell(540, 400, 600, 300, (255, 230, 190), 40)
    n = int(1 + 14 * eout(prog(t, chunk_t(i, 0), chunk_t(i, 2) + 0.6)))
    k = 0
    for r in range(4):
        for c in range(5):
            if k >= n or k >= 15: break
            crib(cv, 140 + c * 200 + (r % 2) * 40, 520 + r * 200, 0.7); k += 1
    q = eout(prog(t, chunk_t(i, 2), chunk_t(i, 2) + 0.3))
    if q > 0:
        cv.rrect(330, 1260, 750, 1400, 30, (200, 30, 44)); cv.text((540, 1330), f"{n}+ BABIES" if n >= 15 else f"{n} BABIES", "anton", 90, WHITE)
    police_lights(cv, t, 1000, 300, 0.5)
    return (540, 960, 1.0)


def sc_chaos(cv, t, lt, i):
    cv.rect(0, 0, W, H, (34, 30, 38)); cv.rect(0, 1150, W, H, (52, 46, 50))
    for k in range(4): crib(cv, 160 + k * 250, 560, 0.6, baby=k % 2 == 0)
    for k in range(7):
        x = (120 + k * 140 + math.sin(t * 1.5 + k) * 40)
        toddler(cv, x, 1240 + (k % 2) * 40, 0.7, t * 6 + k)
    for k in range(6):                                          # bottles on the floor
        bx = 90 + k * 170; cv.rrect(bx, 1350, bx + 60, 1376, 10, (230, 230, 240)); cv.rect(bx + 60, 1356, bx + 74, 1370, (240, 160, 180))
    if t >= chunk_t(i, 2):
        for k, x in enumerate((360, 760)):
            m35.suit_man(cv, x, 1150, s=0.5, shades=False, color=(120, 160, 190), rim=(150, 190, 220))
        cv.text((560, 380), "NOT ENOUGH ADULTS", "anton", 70, AMBER)
    return (540 + math.sin(t * 30) * 2, 960, 1.0)


def sc_arrest(cv, t, lt, i):
    cv.rect(0, 0, W, H, (8, 8, 16)); police_lights(cv, t, 540, 500, 1.0)
    victor(cv, 440, 1300, 0.8); elise(cv, 660, 1300, 0.8)
    q = eout(prog(lt, 0.4, 0.8))
    if q > 0:
        im = Image.new("RGBA", (700, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([12, 12, 688, 188], radius=12, outline=(220, 30, 50, 240), width=10)
        d.text((350, 102), "ARRESTED", font=F("anton", int(lerp(150, 110, q))), fill=(220, 30, 50, 245), anchor="mm")
        im = im.rotate(7, expand=True).resize((int(im.width * 0.9 * SS), int(im.height * 0.9 * SS)))
        cv.im.paste(im, (int(540 * SS - im.width / 2), int(560 * SS - im.height / 2)), im)
    return (540, 960, 1.0)


def sc_why(cv, t, lt, i):
    cv.rect(0, 0, W, H, (8, 6, 12)); cv.glow_ell(540, 900, 500, 400, RED, int(50 + 30 * math.sin(t * 2)))
    q = eout(prog(t, chunk_t(i, 1), chunk_t(i, 1) + 0.4))
    cv.text((540, 760), "WHY", "anton", 220, WHITE)
    cv.text((540, 990), "17 BABIES?", "anton", 160 * (0.9 + 0.1 * q), RED)
    return (540, 900, lerp(1.0, 1.08, ease(prog(lt, 0, 3))))


def sc_end(cv, t, lt, i):
    bg(cv, RED, 36)
    girl(cv, 540, 1180, s=0.7, look=0.0, bump=1.2)
    u = prog(lt, 0.2, 0.6)
    cv.rrect(240, 1260 + slide(u, 30), 840, 1370 + slide(u, 30), 55, None, outline=WHITE, w=5)
    cv.text((540, 1315 + slide(u, 30)), "FOLLOW FOR PART 2", "interx", 46, WHITE)
    return (540, 960, 1.0)


def sc_intro(cv, t, lt, i):
    bg(cv, (180, 120, 255), 34)
    for k in range(7):                                           # rabbit hole spiral
        r = 420 - k * 56 + (t * 40) % 56
        cv.circ(540, 860, max(10, r), None, outline=(90 + k * 18, 60, 140 + k * 10), w=6)
    u = prog(lt, 0.1, 0.5); y = 380 + slide(u)
    card(cv, 170, y, 910, y + 220)
    cv.circ(270, y + 110, 62, (120, 80, 200)); cv.text((270, y + 110), "K", "interx", 70, WHITE)
    cv.text((360, y + 80), "Kaelyn", "interx", 52, WHITE, anchor="lm"); cv.text((360, y + 145), "a dark curiosity", "inters", 34, GREY, anchor="lm")
    if t >= chunk_t(i, 2):
        q = eout(prog(t, chunk_t(i, 2), chunk_t(i, 2) + 0.3))
        cv.rrect(330, 1220, 750, 1320, 50, RED); cv.text((540, 1270), "FOLLOW", "interx", 50, WHITE)
    return (540, 960, 1.0)


def sc_onread2(cv, t, lt, i):
    sc_onread(cv, LINES[i - 2]["start"] + 30, 30, i - 2)
    return (540, 900, lerp(1.0, 1.08, ease(prog(lt, 0, 3))))


def sc_arcadia(cv, t, lt, i):
    sc_police(cv, LINES[i - 1]["start"] + LINES[i - 1]["dur"] + 0.4 + lt, 3 + lt, i - 1)
    u = prog(lt, 0.3, 0.7); y = 300 + slide(u)
    card(cv, 240, y, 840, y + 150, c=(30, 24, 36))
    cv.circ(310, y + 75, 26, RED); cv.circ(310, y + 75, 10, WHITE)
    cv.text((360, y + 75), "Arcadia, California", "interx", 44, WHITE, anchor="lm")
    return (540, 1000, 1.0)


def sc_nightmare(cv, t, lt, i):
    cv.rect(0, 0, W, H, (8, 6, 12)); cv.glow_ell(540, 900, 500, 400, RED, int(50 + 30 * math.sin(t * 2)))
    for k in range(3): crib(cv, 300 + k * 240, 1200, 0.7, baby=False)
    q = eout(prog(t, chunk_t(i, len(LINES[i]["chunks"]) - 1), chunk_t(i, len(LINES[i]["chunks"]) - 1) + 0.4))
    cv.text((540, 700), "THE STUFF OF", "anton", 120, WHITE)
    cv.text((540, 860), "NIGHTMARES", "anton", 150 * (0.9 + 0.1 * q), RED)
    return (540, 900, lerp(1.0, 1.08, ease(prog(lt, 0, 3))))


def sc_end2(cv, t, lt, i):
    bg(cv, RED, 30)
    u = prog(lt, 0.2, 0.6); y = 420 + slide(u)
    card(cv, 170, y, 910, y + 520)
    cv.rect(220, y + 50, 860, y + 330, (70, 50, 110)); cv.text((540, y + 190), "THE JOURNEY", "anton", 110, WHITE)
    cv.text((540, y + 400), "The New Yorker · podcast", "inters", 38, GREY)
    cv.text((540, y + 465), "this season", "inters", 32, GREY)
    if t >= chunk_t(i, len(LINES[i]["chunks"]) - 2):
        cv.rrect(260, 1180, 820, 1290, 55, None, outline=WHITE, w=5); cv.text((540, 1235), "FOLLOW FOR MORE", "interx", 46, WHITE)
    return (540, 960, 1.0)


SCENES = {"intro": sc_intro, "onread2": sc_onread2, "arcadia": sc_arcadia, "nightmare": sc_nightmare, "hook": sc_hook, "broke": sc_broke, "signup": sc_signup, "couple": sc_couple, "pregnant": sc_pregnant, "noshow": sc_noshow,
          "onread": sc_onread, "posting": sc_posting, "dm": sc_dm, "more": sc_more, "eight": sc_eight, "dig": sc_dig, "owners": sc_owners,
          "police": sc_police, "cribs": sc_cribs, "chaos": sc_chaos, "arrest": sc_arrest, "why": sc_why, "end": sc_end2}


# ---------------------------------------------------------------- PART 2 scenes
def stamp(cv, text, x, y, q, col=(220, 30, 50), rot=7, size=130, w=760):
    if q <= 0: return
    im = Image.new("RGBA", (w, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([12, 12, w - 12, 208], radius=12, outline=col + (240,), width=10)
    d.text((w / 2, 112), text, font=F("anton", int(lerp(size * 1.35, size, q))), fill=col + (245,), anchor="mm")
    im = im.rotate(rot, expand=True).resize((int(im.width * 0.9 * SS), int(im.height * 0.9 * SS)))
    cv.im.paste(im, (int(x * SS - im.width / 2), int(y * SS - im.height / 2)), im)


def at(i, k):
    n = len(LINES[i]["chunks"]); return chunk_t(i, min(k, n - 1))


def doc(cv, y, head, rows, hi=-1):
    cv.rect(160, y, 920, y + 140 + 90 * len(rows), (236, 232, 224))
    cv.text((540, y + 60), head, "mono", 30, (100, 96, 110))
    cv.rect(200, y + 100, 880, y + 104, (190, 186, 180))
    for k, r in enumerate(rows):
        yy = y + 150 + k * 90
        if k == hi: cv.rect(190, yy - 38, 890, yy + 38, (255, 226, 120))
        cv.text((210, yy), r, "interx", 40, INK, anchor="lm")


def sea(cv, t, y0=1000, night=True):
    cv.rect(0, 0, W, y0, (8, 12, 30) if night else (120, 190, 230))
    if night:
        cv.circ(820, 330, 70, (240, 238, 220)); cv.glow(820, 330, 200, (240, 238, 220), 40)
    for k in range(10):
        y = y0 + k * 60
        c = (14 + k * 2, 30 + k * 4, 60 + k * 6) if night else (30, 110 + k * 6, 170 + k * 4)
        cv.rect(0, y, W, y + 60, c)
        for j in range(8):
            x = (j * 160 + t * (30 + k * 6)) % (W + 160) - 80
            cv.line([(x, y + 20), (x + 60, y + 14)], (c[0] + 30, c[1] + 40, c[2] + 50), 4)


def plane(cv, x, y, s=1.0, col=(230, 232, 240)):
    cv.rrect(x - 200 * s, y - 26 * s, x + 200 * s, y + 26 * s, 26 * s, col)
    cv.poly([(x - 20 * s, y), (x - 110 * s, y + 140 * s), (x - 50 * s, y + 140 * s), (x + 60 * s, y)], col)
    cv.poly([(x - 20 * s, y), (x - 110 * s, y - 140 * s), (x - 50 * s, y - 140 * s), (x + 60 * s, y)], col)
    cv.poly([(x - 200 * s, y), (x - 240 * s, y - 80 * s), (x - 190 * s, y - 80 * s), (x - 150 * s, y)], col)


def sc_hook(cv, t, lt, i):
    sea(cv, t, 1150)
    plane(cv, lerp(-250, 1300, prog(lt, 0, LINES[i]["dur"] + 1)), 600, 0.8)
    q = eout(prog(lt, 0.2, 0.8))
    cv.text((540, 860 + slide(q, 30)), "ARUBA · 2005", "anton", 130, WHITE)
    if t >= at(i, 3):
        cv.text((540, 1010), "NEVER CAME HOME", "anton", 90, RED)
    return (540, 960, lerp(1.0, 1.05, prog(lt, 0, 4)))


def sc_who(cv, t, lt, i):
    bg(cv, (255, 180, 120), 30)
    u = prog(lt, 0.1, 0.5); y = 360 + slide(u)
    card(cv, 170, y, 910, y + 330)
    cv.text((540, y + 90), "Natalee Holloway", "interx", 60, WHITE)
    cv.text((540, y + 170), "18 · Mountain Brook, Alabama", "inters", 38, GREY)
    if t >= at(i, 3):
        cv.text((540, y + 250), "Class of 2005 · college next", "inters", 36, (255, 200, 140))
    girl(cv, 540, 1500, s=0.62)
    cv.poly([(470, 760 + 0), (610, 760), (540, 735)], INK) if False else None
    return (540, 960, 1.0)


def sc_trip(cv, t, lt, i):
    sea(cv, t, 1200, night=False)
    cv.ell(540, 1210, 700, 90, (240, 220, 170))
    plane(cv, lerp(1300, 540, ease(prog(lt, 0, 2.0))), 560, 0.9, (250, 250, 255))
    u = prog(t, at(i, 2), at(i, 2) + 0.4)
    if u > 0:
        cv.rrect(260, 840 + slide(u, 30), 820, 960 + slide(u, 30), 40, (30, 60, 90)); cv.text((540, 900 + slide(u, 30)), "100+ CLASSMATES", "anton", 70, WHITE)
    return (540, 960, 1.0)


def sc_night(cv, t, lt, i):
    cv.rect(0, 0, W, H, (12, 8, 22)); cv.rect(0, 1200, W, H, (24, 20, 30))
    cv.rect(120, 520, 960, 1200, (34, 26, 48))
    on = 0.6 + 0.4 * (int(t * 3) % 2)
    cv.glow(540, 600, 360, (255, 80, 180), int(90 * on))
    cv.text((540, 610), "NIGHTCLUB", "anton", 110, (255, 120, 200))
    cv.text((540, 720), "May 30, 2005", "interx", 46, WHITE)
    if t >= at(i, 3):
        u = ease(prog(t, at(i, 3), at(i, 3) + 1.2)); cx = lerp(1300, 600, u)
        cv.rrect(cx - 220, 1230, cx + 220, 1340, 40, (60, 64, 76)); cv.rrect(cx - 130, 1170, cx + 110, 1250, 40, (60, 64, 76))
        for wx in (cx - 140, cx + 140): cv.circ(wx, 1345, 42, (10, 10, 14))
        cv.glow(cx - 220, 1280, 120, (255, 240, 200), 60)
    return (540, 960, 1.0)


def sc_flight(cv, t, lt, i):
    cv.rect(0, 0, W, H, (16, 18, 26))
    card(cv, 120, 320, 960, 760, c=(10, 10, 14))
    cv.text((540, 380), "DEPARTURES", "mono", 38, AMBER)
    for k, (a, b) in enumerate((("AUA → BHM", "BOARDING"), ("PASSENGER", "N. HOLLOWAY"), ("STATUS", "NO SHOW"))):
        cv.text((170, 470 + k * 90), a, "mono", 40, (220, 200, 120), anchor="lm")
        col = RED if (k == 2 and int(t * 3) % 2) else (220, 200, 120)
        cv.text((910, 470 + k * 90), b, "mono", 40, col, anchor="rm")
    if t >= at(i, 4):
        u = eout(prog(t, at(i, 4), at(i, 4) + 0.4))
        cv.rrect(330, 1000 + slide(u), 750, 1220 + slide(u), 30, (120, 70, 140)); cv.rect(480, 960 + slide(u), 600, 1000 + slide(u), (90, 50, 110))
        cv.rrect(560, 1100 + slide(u), 700, 1180 + slide(u), 10, (40, 60, 120)); cv.text((630, 1140 + slide(u)), "PASSPORT", "mono", 18, (220, 200, 120))
    return (540, 960, 1.0)


def sc_joran(cv, t, lt, i):
    bg(cv, (120, 130, 160), 26)
    victor(cv, 540, 1500, 0.75)
    u = prog(lt, 0.2, 0.6); y = 340 + slide(u)
    card(cv, 170, y, 910, y + 220)
    cv.text((540, y + 85), "Joran van der Sloot", "interx", 56, WHITE)
    cv.text((540, y + 160), "17 · Dutch student · lived on Aruba", "inters", 34, GREY)
    return (540, 960, 1.0)


def sc_story(cv, t, lt, i):
    bg(cv, BLUE, 24)
    n = 1 + int(3 * eout(prog(lt, 0.8, LINES[i]["dur"])))
    for k in range(n):
        y = 360 + k * 190
        x0 = 150 + (k % 2) * 60
        card(cv, x0, y, x0 + 720, y + 140, c=(40, 33, 52))
        cv.text((x0 + 40, y + 70), f"Account #{k + 1}", "interx", 42, WHITE, anchor="lm")
        for j in range(3): cv.rrect(x0 + 330 + j * 120, y + 55, x0 + 430 + j * 120, y + 85, 10, (70, 64, 84))
        if k < n - 1: cv.line([(x0 + 30, y + 70), (x0 + 690, y + 70)], RED, 6)
    cv.text((540, 1180), "STORY CHANGED", "anton", 70, AMBER)
    return (540, 960, 1.0)


def sc_arrests(cv, t, lt, i):
    cv.rect(0, 0, W, H, (8, 8, 16)); police_lights(cv, t, 540, 400, 0.5)
    victor(cv, 540, 1600, 0.6)
    stamp(cv, "ARRESTED", 540, 430, eout(prog(lt, 0.2, 0.5)))
    if t >= at(i, 3):
        stamp(cv, "RELEASED", 540, 680, eout(prog(t, at(i, 3), at(i, 3) + 0.3)), col=(255, 200, 60), rot=-5, size=110)
    if t >= at(i, len(LINES[i]["chunks"]) - 1):
        cv.text((540, 860), "lack of evidence", "interx", 46, WHITE)
    return (540, 960, 1.0)


def sc_search(cv, t, lt, i):
    sea(cv, t, 900, night=False)
    for k in range(3):
        bx = (200 + k * 300 + t * 20) % 1200 - 60
        cv.poly([(bx - 70, 1000 + k * 120), (bx + 70, 1000 + k * 120), (bx + 50, 1040 + k * 120), (bx - 50, 1040 + k * 120)], (230, 100, 50))
    if t >= at(i, 3):
        u = prog(t, at(i, 3), at(i, 3) + 0.4); y = 300 + slide(u)
        card(cv, 200, y, 880, y + 200, c=(30, 26, 40))
        cv.text((540, y + 70), "Beth Holloway", "interx", 52, WHITE); cv.text((540, y + 140), "never stopped looking", "inters", 36, (255, 200, 140))
    return (540, 960, 1.0)


def sc_extort(cv, t, lt, i):
    bg(cv, GREEN, 24)
    sx0, sy0, sx1, sy1 = phone(cv)
    cv.text(((sx0 + sx1) / 2, sy0 + 90), "2010", "interx", 34, WHITE)
    if t >= at(i, 2):
        cv.rrect(sx0 + 30, sy0 + 200, sx1 - 70, sy0 + 420, 30, (52, 44, 66))
        cv.text((sx0 + 60, sy0 + 260), "OFFER:", "mono", 30, GREY, anchor="lm")
        cv.text((sx0 + 60, sy0 + 330), "where Natalee is", "interx", 40, WHITE, anchor="lm")
    if t >= at(i, 4):
        v = 250000 if t > at(i, 4) + 0.6 else int(250000 * eout(prog(t, at(i, 4), at(i, 4) + 0.6)))
        cv.text(((sx0 + sx1) / 2, sy0 + 560), f"${v:,}", "anton", 110, GREEN)
    return (540, 900, 1.0)


def sc_sting(cv, t, lt, i):
    cv.rect(0, 0, W, H, (10, 14, 26))
    stamp(cv, "FBI STING", 540, 460, eout(prog(lt, 0.2, 0.5)), col=(80, 160, 255), size=120)
    if t >= at(i, 2):
        cv.text((540, 720), "$25,000 taken", "anton", 100, GREEN)
    if t >= at(i, len(LINES[i]["chunks"]) - 1):
        stamp(cv, "LOCATION: FALSE", 540, 960, eout(prog(t, at(i, len(LINES[i]["chunks"]) - 1), at(i, len(LINES[i]["chunks"]) - 1) + 0.3)), rot=-5, size=90, w=900)
    return (540, 960, 1.0)


def sc_lima(cv, t, lt, i):
    cv.rect(0, 0, W, H, (8, 6, 12)); cv.glow_ell(540, 800, 500, 400, RED, 40)
    u = prog(lt, 0.1, 0.5); y = 360 + slide(u)
    card(cv, 200, y, 880, y + 160, c=(30, 24, 36)); cv.circ(270, y + 80, 26, RED); cv.circ(270, y + 80, 10, WHITE)
    cv.text((320, y + 80), "Lima, Peru · May 30, 2010", "interx", 42, WHITE, anchor="lm")
    if t >= at(i, 1):
        cv.text((540, 800), "5 YEARS", "anton", 170, WHITE); cv.text((540, 950), "TO THE DAY", "anton", 110, RED)
    if t >= at(i, 4):
        cv.text((540, 1120), "Stephany Flores, 21", "interx", 52, WHITE)
    return (540, 960, 1.0)


def sc_peru(cv, t, lt, i):
    cv.rect(0, 0, W, H, (10, 10, 18))
    for k in range(12): cv.rect(120 + k * 74, 300, 136 + k * 74, 1000, (60, 64, 80))
    stamp(cv, "CONVICTED", 540, 640, eout(prog(t, at(i, 1), at(i, 1) + 0.3)))
    if t >= at(i, 3):
        cv.text((540, 1120), "28 YEARS · PERU", "anton", 110, WHITE)
    return (540, 960, 1.0)


def sc_dead(cv, t, lt, i):
    cv.rect(0, 0, W, H, (20, 18, 22))
    cv.rect(200, 360, 880, 1040, (236, 232, 224))
    cv.text((540, 460), "STATE OF ALABAMA · 2012", "mono", 30, (100, 96, 110))
    cv.text((540, 600), "Natalee Ann Holloway", "interx", 50, INK)
    if t >= at(i, 1):
        cv.text((540, 760), "declared legally dead", "interx", 46, (120, 30, 40))
    cv.glow(540, 1250, 120, (255, 200, 120), 60); cv.rect(525, 1200, 555, 1300, (240, 230, 210)); cv.ell(540, 1190, 14, 24, (255, 200, 90))
    return (540, 960, 1.0)


def sc_extradite(cv, t, lt, i):
    bg(cv, BLUE, 28)
    plane(cv, lerp(-250, 1300, prog(lt, 0, LINES[i]["dur"] + 0.5)), 520, 0.8)
    u = prog(lt, 0.4, 0.8); y = 760 + slide(u)
    card(cv, 170, y, 910, y + 220, c=(30, 26, 40))
    cv.text((540, y + 80), "2023 · Peru → Alabama", "interx", 52, WHITE)
    cv.text((540, y + 155), "federal charges: extortion", "inters", 38, (255, 200, 140))
    return (540, 960, 1.0)


def sc_confess(cv, t, lt, i):
    cv.rect(0, 0, W, H, (40, 28, 22)); cv.rect(0, 1150, W, H, (70, 48, 34))
    cv.rect(140, 520, 940, 760, (96, 64, 42)); cv.rect(160, 500, 920, 530, (120, 82, 54))
    cv.text((540, 640), "U.S. DISTRICT COURT · BIRMINGHAM", "mono", 28, (230, 210, 170))
    victor(cv, 540, 1600, 0.55)
    stamp(cv, "CONFESSION", 540, 930, eout(prog(t, at(i, 2), at(i, 2) + 0.3)), col=(240, 240, 250), rot=0, size=110)
    cv.text((540, 420), "Oct 18, 2023 · guilty plea", "inters", 38, (230, 210, 170))
    return (540, 960, 1.0)


def sc_sentence(cv, t, lt, i):
    cv.rect(0, 0, W, H, (10, 10, 18))
    for k in range(12): cv.rect(120 + k * 74, 300, 136 + k * 74, 1000, (60, 64, 80))
    cv.text((540, 640), "20 YEARS", "anton", 170, WHITE)
    if t >= at(i, 3):
        cv.text((540, 1120), "served alongside Peru's 28", "interx", 46, GREY)
    return (540, 960, 1.0)


def sc_never(cv, t, lt, i):
    sea(cv, t, 1000)
    q = eout(prog(lt, 0.2, 0.7))
    cv.text((540, 600), "NEVER FOUND", "anton", 140 * (0.9 + 0.1 * q), WHITE)
    if t >= at(i, 3):
        cv.text((540, 760), "never charged with her murder", "interx", 44, RED)
    return (540, 960, 1.0)


def sc_dutch(cv, t, lt, i):
    bg(cv, (255, 150, 60), 26)
    u = prog(lt, 0.1, 0.5); y = 360 + slide(u)
    doc(cv, y, "APRIL 2026 · CRIMINAL COMPLAINT", ["Filed by: Beth Holloway", "Country: Netherlands", "File sent: Aruba → Amsterdam"], hi=2 if t >= at(i, 4) else 1)
    return (540, 960, 1.0)


def sc_end(cv, t, lt, i):
    cv.rect(0, 0, W, H, (10, 8, 14))
    for k in range(5):
        x = 300 + k * 120; fl = 1 + 0.1 * math.sin(t * 7 + k)
        cv.glow(x, 1000, 120, (255, 190, 90), 70); cv.rect(x - 16, 1020, x + 16, 1160, (240, 230, 210)); cv.ell(x, 1000, 12 * fl, 22 * fl, (255, 200, 90))
    cv.text((540, 560), "JUSTICE FOR", "anton", 110, WHITE); cv.text((540, 700), "NATALEE", "anton", 150, (255, 190, 120))
    if t >= at(i, 3):
        cv.rrect(260, 1240, 820, 1350, 55, None, outline=WHITE, w=5); cv.text((540, 1295), "FOLLOW FOR MORE", "interx", 46, WHITE)
    return (540, 960, 1.0)


SCENES = {"hook": sc_hook, "who": sc_who, "trip": sc_trip, "night": sc_night, "flight": sc_flight, "joran": sc_joran, "story": sc_story,
          "arrests": sc_arrests, "search": sc_search, "extort": sc_extort, "sting": sc_sting, "lima": sc_lima, "peru": sc_peru,
          "dead": sc_dead, "extradite": sc_extradite, "confess": sc_confess, "sentence": sc_sentence, "never": sc_never,
          "dutch": sc_dutch, "end": sc_end}

def line_at(t):
    k = 0
    for j, l in enumerate(LINES):
        if t >= l["start"] - 0.25: k = j
    return k


def frame(t):
    i = line_at(t); l = LINES[i]; lt = t - l["start"]
    cv = Cv(BG)
    cam = SCENES[l["scene"]](cv, t, lt, i)
    if lt < 0.25:
        cx, cy, z = cam; cam = (cx, cy, z * (1 + 0.05 * (1 - eout(lt / 0.25))))
    img = camera(cv, *cam)
    img = post(img, t)
    d = ImageDraw.Draw(img, "RGBA")                              # small series tag
    am.draw_caption(img, t)
    if t < 0.4: img = Image.blend(Image.new("RGB", (W, H)), img, t / 0.4)
    if t > DUR - 0.6: img = Image.blend(img, Image.new("RGB", (W, H)), clamp((t - (DUR - 0.6)) / 0.6))
    return img


if __name__ == "__main__":
    if sys.argv[1] == "--still":
        frame(float(sys.argv[2])).save(sys.argv[3]); sys.exit()
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(frame(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
