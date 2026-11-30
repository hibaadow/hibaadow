"""FYRE FESTIVAL (hyped) in the GOLD STYLE: faster cuts, camera shake, punch-in on every caption phrase.
Original characters only (stand-ins), no logos. usage: python fyregold.py <a> <b> <out.mp4> | --still <t> <png>"""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "goldstyle"))
from gold import (Cv, W, H, SS, LINE, GOLD, GOLD_L, GOLD_D, SKIN, SKIN_S, CREAM, finish, font, salon, sofa, hand, woman,
                  capsule, cash_close)
import goldtea as gt

TL = json.load(open(os.path.join(HERE, "timeline.json")))
LINES = TL["lines"]; DUR = TL["duration"]; FPS = 30
gt.LINES = LINES                                  # captions read this
INK = (70, 40, 26)
M1 = dict(hair=(240, 206, 140), hair_l=(255, 232, 180), dress=(250, 250, 250))
M2 = dict(hair=(60, 36, 28), hair_l=(110, 70, 48), dress=(240, 120, 140))
GUEST = dict(hair=(150, 80, 40), hair_l=(200, 120, 60), dress=(120, 170, 220))
clamp, ease, prog = gt.clamp, gt.ease, gt.prog
ck, label, card = gt.ck, gt.label, gt.card


def man(cv, x, fy, s=1.0, shirt=(236, 236, 240), pants=(70, 74, 90), hair=(70, 48, 34), smile=0.7, arm_up=0.0):
    """original guy: short hair, open-collar shirt"""
    def P(px, py): return (x + px * s, fy + py * s)
    capsule(cv, P(-36, -420), P(-44, -40), 64 * s, pants); capsule(cv, P(36, -420), P(44, -40), 64 * s, pants)
    cv.shape([P(-120, -800), P(120, -800), P(110, -400), P(-110, -400)], shirt, smooth=False)
    cv.shape([P(-30, -800), P(30, -800), P(0, -740)], SKIN, w=3, smooth=False)
    capsule(cv, P(-122, -780), P(-160, -560), 54 * s, shirt); capsule(cv, P(-160, -560), P(-140, -420), 42 * s, SKIN)
    if arm_up:
        capsule(cv, P(122, -780), P(200, -900), 54 * s, shirt); capsule(cv, P(200, -900), P(220, -1040), 42 * s, SKIN)
    else:
        capsule(cv, P(122, -780), P(160, -560), 54 * s, shirt); capsule(cv, P(160, -560), P(140, -420), 42 * s, SKIN)
    cv.shape([P(-28, -880), P(28, -880), P(30, -790), P(-30, -790)], SKIN, w=3, smooth=False)
    cv.shape([P(-80, -1040), P(80, -1040), P(88, -950), P(56, -880), P(0, -864), P(-56, -880), P(-88, -950)], SKIN, w=4)
    cv.shape([P(-86, -1000), P(-70, -1080), P(60, -1090), P(92, -1010), P(40, -1040), P(-20, -1030)], hair, w=4)
    for sg in (-1, 1):
        cv.ell(x + sg * 34 * s, fy - 965 * s, 8 * s, 9 * s, (60, 40, 30), line=None)
        cv.shape([(x + (sg * 34 - 20) * s, fy - 992 * s), (x + (sg * 34 + 18) * s, fy - 996 * s)], None, line=hair, w=5, closed=False)
    cv.shape([P(-24, -905), P(0, -905 + 12 * smile), P(24, -905)], None, line=(150, 60, 50), w=5, closed=False)


def sea(cv, t, y0=1150):
    cv.grad(0, 0, W, y0, (120, 200, 235), (190, 230, 245)); cv.glow(820, 300, 220, (255, 240, 180), 110)
    cv.ell(820, 300, 80, 80, (255, 240, 190), line=None)
    cv.grad(0, y0, W, y0 + 300, (40, 160, 190), (30, 120, 160))
    for k in range(12):
        x = (k * 110 + t * 60) % (W + 200) - 100
        cv.shape([(x, y0 + 40 + (k % 3) * 70), (x + 70, y0 + 32 + (k % 3) * 70)], None, line=(200, 240, 250), w=4, closed=False)
    cv.grad(0, y0 + 300, W, H, (246, 222, 170), (226, 196, 140))


def palm(cv, x, y, s=1.0):
    cv.shape([(x - 14 * s, y), (x + 14 * s, y), (x + 40 * s, y - 520 * s), (x + 14 * s, y - 520 * s)], (150, 100, 60), w=4)
    for a in (-2.6, -2.0, -1.2, -0.5, 0.2):
        ex, ey = x + 27 * s + math.cos(a) * 220 * s, y - 520 * s + math.sin(a) * 120 * s + 60 * s
        cv.shape([(x + 27 * s, y - 520 * s), (ex, ey - 30 * s), (ex + 10 * s, ey + 20 * s)], (70, 150, 80), w=3)


def tent(cv, x, y, s=1.0, wet=0.0):
    cv.shape([(x - 200 * s, y), (x, y - 230 * s), (x + 200 * s, y)], (236, 236, 228), w=4, smooth=False)
    cv.shape([(x - 40 * s, y), (x, y - 120 * s), (x + 40 * s, y)], (80, 80, 90), w=3, smooth=False)
    if wet: cv.ell(x, y + 10 * s, 220 * s, 26 * s, (110, 130, 150), line=None)


def rain(cv, t, n=70):
    for k in range(n):
        x = (k * 97 + t * 200) % (W + 200) - 100; y = (k * 211 + t * 1500) % H
        cv.shape([(x, y), (x - 14, y + 44)], None, line=(190, 210, 235), w=3, closed=False)


def night(cv, t):
    cv.grad(0, 0, W, H, (20, 24, 50), (60, 40, 50))
    for k in range(40): cv.ell((k * 173) % W, (k * 97) % 900, 3, 3, (255, 250, 220), line=None)


# ---------------------------------------------------------------- scenes
def s_hook(cv, t, lt, i):
    cv.grad(0, 0, W, H, (240, 170, 80), (180, 90, 40)); cv.glow(540, 860, 520, (255, 230, 170), 90)
    q = ease(prog(lt, 0.2, 0.8))
    cv.rect(300, 720, 780, 1180, (250, 250, 248), line=LINE, w=5, r=20)                         # foam box
    cv.shape([(380, 900), (700, 900), (700, 960), (380, 960)], (236, 210, 160), w=4, smooth=False)  # bread
    cv.shape([(390, 860), (690, 870), (700, 900), (380, 900)], (255, 210, 60), w=4, smooth=False)   # cheese
    cv.shape([(380, 820), (700, 820), (700, 860), (380, 860)], (236, 210, 160), w=4, smooth=False)
    cv.ell(540, 1080, 120, 50, (140, 190, 110), line=LINE, w=3)                                       # sad salad
    if LINES[i]["scene"] == "hook":
        label(cv, "a LUXURY festival?", 300, 70)
        if t >= ck(i, 3): label(cv, "THE CHEESE SANDWICH", 480, 56, (255, 220, 120))
    return (540, 900, 1.15), (540, 920, 1.0)

def s_promo(cv, t, lt, i):
    sea(cv, t)
    cv.shape([(160, 1150), (920, 1150), (860, 1260), (220, 1260)], (250, 250, 252), w=5, smooth=False)     # yacht
    cv.shape([(320, 1150), (760, 1150), (720, 1060), (360, 1060)], (240, 240, 246), w=4, smooth=False)
    woman(cv, 400, 1160, 0.42, look=0.4, smile=0.9, **M1); woman(cv, 640, 1160, 0.42, look=-0.4, smile=0.9, **M2)
    palm(cv, 980, 1400, 0.9)
    label(cv, "FYRE FESTIVAL · 2017", 260, 66)
    if t >= ck(i, 4): label(cv, "private island · Bahamas", 410, 46)
    return (540, 1000, 1.0), (560, 960, 1.08)

def s_tickets(cv, t, lt, i):
    cv.grad(0, 0, W, H, (250, 200, 120), (210, 130, 60))
    villa_x = 540
    cv.rect(160, 520, 920, 1000, (252, 244, 226), line=LINE, w=5, r=14); cv.shape([(130, 540), (540, 360), (950, 540)], (200, 110, 70), w=5, smooth=False)
    for k in range(3): cv.rect(220 + k * 240, 640, 360 + k * 240, 840, (150, 210, 235), line=LINE, w=4, r=10)
    for k, (txt, t0) in enumerate((("luxury villas!", ck(i, 2)), ("gourmet food!", ck(i, 3)), ("huge headliners!", ck(i, 4)))):
        if t >= t0: card(cv, 540, 1140 + k * 105, 560, 90, txt, 42, (150, 60, 40))
    label(cv, "tickets: $$$$", 260, 70)
    return (540, 960, 1.0), (540, 960, 1.1)

def s_problem(cv, t, lt, i):
    cv.grad(0, 0, W, H, (90, 50, 30), (40, 20, 12))
    man(cv, 540, 1600, 0.8, smile=0.9)
    for k in range(6):
        x, y = 200 + (k * 157) % 700, 420 + (k * 89) % 400
        cv.text((x, y), "?", 110, (255, 200, 120))
    label(cv, "the plan:", 260, 60)
    return (540, 960, 1.0), (540, 900, 1.12)

def s_arrive(cv, t, lt, i):
    sea(cv, t, 1000)
    for k in range(4): tent(cv, 170 + k * 250, 1400 + (k % 2) * 40, 0.8)
    for k, st in enumerate((GUEST, M2)): woman(cv, 380 + k * 320, 1720, 0.4, look=0, smile=-0.4, lids=0.7, **st)
    label(cv, "expectation: villa", 260, 50)
    if t >= ck(i, 2): label(cv, "reality: disaster tents", 400, 56, (255, 200, 120))
    return (540, 1100, 1.05), (540, 1060, 1.0)

def s_tents(cv, t, lt, i):
    cv.grad(0, 0, W, H, (90, 100, 120), (60, 66, 80))
    for k in range(6): tent(cv, 140 + (k % 3) * 400, 900 + (k // 3) * 400, 0.9, wet=1)
    cv.rect(380, 1500, 700, 1600, (210, 200, 180), line=LINE, w=4, r=10)
    rain(cv, t)
    label(cv, "TENTS!", 260, 100, (255, 230, 160))
    return (540, 960, 1.1), (540, 960, 1.0)

def s_sandwich(cv, t, lt, i):
    s_hook(cv, t, lt, i)
    hand(cv, 760, 1450, 1.2, rot=-0.4, grip=0.7, side=-1)
    label(cv, "the gourmet food", 300, 62)
    return (540, 920, 1.0), (540, 900, 1.15)

def s_luggage(cv, t, lt, i):
    night(cv, t)
    cv.rect(560, 700, 1060, 1200, (160, 60, 40), line=LINE, w=5)
    for k in range(9): cv.rect(570 + k * 54, 710, 586 + k * 54, 1190, (130, 46, 30))
    for k in range(12):
        x, y = 140 + (k * 137) % 800, 1150 + (k * 71) % 400
        cv.rect(x, y, x + 110, y + 80, [(80, 120, 200), (200, 80, 90), (90, 160, 100), (220, 180, 80)][k % 4], line=LINE, w=3, r=12)
    for k in range(3):
        bx = 200 + k * 260 + math.sin(t * 3 + k) * 60
        cv.glow(bx, 1300, 140, (255, 250, 200), 80)
    label(cv, "luggage. in the dark.", 260, 60)
    return (540, 1100, 1.0), (520, 1120, 1.1)

def s_music(cv, t, lt, i):
    night(cv, t)
    cv.rect(140, 600, 940, 1200, (40, 34, 40), line=LINE, w=5)                    # empty stage
    cv.rect(140, 560, 940, 620, (90, 60, 40), line=LINE, w=4)
    cv.ell(540, 1000, 40, 70, (70, 64, 70)); cv.rect(530, 1060, 550, 1200, (50, 46, 50))
    if t >= ck(i, 3): label(cv, "NO FESTIVAL", 260, 100, (255, 200, 120))
    return (540, 960, 1.0), (540, 980, 1.08)

def s_cancel(cv, t, lt, i):
    cv.grad(0, 0, W, H, (240, 170, 80), (170, 80, 36))
    cv.rect(180, 520, 900, 1200, (252, 246, 232), line=LINE, w=5, r=16)
    cv.text((540, 700), "FESTIVAL", 90, INK); cv.text((540, 840), "CANCELLED", 100, (200, 40, 40))
    cv.text((540, 1020), "day one", 60, INK)
    return (540, 880, 1.15), (540, 880, 1.0)

def s_stranded(cv, t, lt, i):
    cv.grad(0, 0, W, H, (230, 200, 150), (190, 150, 100))
    cv.rect(120, 380, 960, 620, (30, 30, 36), line=LINE, w=5, r=14)
    cv.text((540, 450), "DEPARTURES", 40, (255, 200, 90)); cv.text((540, 540), "DELAYED   DELAYED", 50, (255, 120, 100))
    for k in range(7):
        st = [GUEST, M1, M2][k % 3]
        woman(cv, 110 + k * 145, 1700 + (k % 2) * 40, 0.32, look=0, smile=-0.5, lids=0.75, **st)
    return (540, 1000, 1.0), (540, 1020, 1.06)

def s_guilty(cv, t, lt, i):
    cv.grad(0, 0, W, H, (120, 70, 40), (60, 30, 16))
    cv.rect(200, 420, 880, 700, (110, 62, 34), line=LINE, w=5)
    cv.text((540, 560), "U.S. DISTRICT COURT", 40, (255, 230, 190))
    man(cv, 540, 1600, 0.7, smile=-0.3, shirt=(60, 64, 80))
    if t >= ck(i, 1): label(cv, "GUILTY: wire fraud", 840, 64, (255, 220, 140))
    if t >= ck(i, 3): label(cv, "6 years", 1000, 80, (255, 160, 140))
    return (540, 960, 1.0), (540, 940, 1.08)

def s_again(cv, t, lt, i):
    cv.grad(0, 0, W, H, (250, 190, 100), (220, 120, 50))
    man(cv, 540, 1650, 0.8, smile=1.0, arm_up=1.0)
    label(cv, "out early · 2022", 260, 56)
    if t >= ck(i, 3): label(cv, "FYRE FESTIVAL II", 420, 80, (255, 240, 200))
    return (540, 960, 1.08), (540, 960, 1.0)

def s_ebay(cv, t, lt, i):
    cv.grad(0, 0, W, H, (245, 240, 232), (220, 214, 204))
    cv.rect(140, 380, 940, 1260, (255, 255, 255), line=LINE, w=4, r=20)
    cv.text((540, 470), "FOR SALE", 60, INK)
    cv.rect(220, 540, 860, 900, (250, 180, 90), line=LINE, w=4, r=12); cv.text((540, 720), "the Fyre brand", 60, (255, 255, 255))
    cv.text((540, 1000), "online auction · 2025", 44, INK)
    if t >= ck(i, 3): label(cv, "ON EBAY", 1160, 80, (255, 220, 120))
    return (540, 880, 1.0), (540, 880, 1.1)

def s_end(cv, t, lt, i):
    sea(cv, t)
    for k in range(3): tent(cv, 240 + k * 300, 1500, 0.7)
    woman(cv, 540, 1800, 0.6, look=0, smile=0.9, **gt.NARR)
    label(cv, "would you have bought a ticket?", 300, 50)
    if t >= ck(i, 3): label(cv, "comment below", 450, 46)
    return (540, 1050, 1.0), (540, 1000, 1.08)

SCENES = {"hook": s_hook, "promo": s_promo, "tickets": s_tickets, "problem": s_problem, "arrive": s_arrive, "tents": s_tents,
          "sandwich": s_sandwich, "luggage": s_luggage, "music": s_music, "cancel": s_cancel, "stranded": s_stranded,
          "guilty": s_guilty, "again": s_again, "ebay": s_ebay, "end": s_end}


def line_at(t):
    k = 0
    for j, l in enumerate(LINES):
        if t >= l["start"] - 0.12: k = j
    return k


def frame(t):
    i = line_at(t); l = LINES[i]; lt = t - l["start"]
    cv = Cv((0, 0, 0))
    a, b = SCENES[l["scene"]](cv, t, lt, i)
    nxt = LINES[i + 1]["start"] if i + 1 < len(LINES) else DUR
    u = ease(prog(t, l["start"] - 0.12, nxt))
    cx, cy, z = (a[j] + (b[j] - a[j]) * u for j in range(3))
    for c0, c1, _cap in l["chunks"]:                                     # punch-in on every phrase
        if 0 <= t - c0 < 0.16: z *= 1 + 0.045 * (1 - (t - c0) / 0.16)
    rnd = random.Random(int(t * 30))                                     # chaotic camera shake
    amp = 9 if l["scene"] in ("hook", "tents", "sandwich", "cancel", "stranded", "luggage") else 4
    cx += rnd.uniform(-amp, amp); cy += rnd.uniform(-amp, amp)
    im = finish(cv, (cx, cy, z), t)
    if 0 <= lt + 0.12 < 0.12:
        im = Image.blend(Image.new("RGB", (W, H), (255, 236, 200)), im, 0.55 + 0.45 * (lt + 0.12) / 0.12)
    gt.caption(im, t)
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([30, 60, 250, 120], radius=30, fill=(150, 40, 30, 200)); d.text((140, 90), "chaos", font=font(34), fill=(255, 236, 200), anchor="mm")
    if t > DUR - 0.5: im = Image.blend(im, Image.new("RGB", (W, H)), clamp((t - (DUR - 0.5)) / 0.5))
    return im


if __name__ == "__main__":
    if sys.argv[1] == "--still":
        frame(float(sys.argv[2])).save(sys.argv[3]); sys.exit()
    a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b):
        p.stdin.write(frame(fi / FPS).tobytes())
    p.stdin.close(); p.wait()
