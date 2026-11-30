"""THE WEDDING (original story, hyped) in the GOLD STYLE: faster cuts, camera shake, punch-in on every caption phrase.
Original characters only (stand-ins), no logos. usage: python fyregold.py <a> <b> <out.mp4> | --still <t> <png>"""
import json, math, os, random, subprocess, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "goldstyle")); sys.path.insert(0, os.path.join(HERE, "..", "fyre"))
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


# ---------------------------------------------------------------- scenes (all characters original)
BRIDE = dict(hair=(140, 60, 34), hair_l=(190, 100, 60), dress=(252, 250, 246))
JADE = dict(hair=(236, 200, 120), hair_l=(255, 230, 170), dress=(220, 110, 150))
NAN = dict(hair=(220, 220, 226), hair_l=(245, 245, 250), dress=(150, 120, 190))

def venue(cv, t, night=False):
    cv.grad(0, 0, W, 1250, (250, 226, 196) if not night else (90, 60, 70), (236, 196, 150) if not night else (60, 40, 50))
    for r in range(3):
        y0 = 180 + r * 90
        for k in range(11):
            x = 40 + k * 100; y = y0 + math.sin(k * 0.8 + r) * 30
            cv.glow(x, y, 34, (255, 220, 150), 90); cv.ell(x, y, 7, 7, (255, 236, 190), line=None)
    for k in range(4):
        cv.rect(80 + k * 260, 300, 120 + k * 260, 1250, (250, 244, 236), line=LINE, w=3)   # pillars
    cv.grad(0, 1250, W, H, (220, 180, 140), (170, 120, 90))

def groom(cv, x, fy, s=0.6, smile=0.7):
    man(cv, x, fy, s, shirt=(40, 44, 60), pants=(40, 44, 60), hair=(40, 28, 22), smile=smile)

def ryan(cv, x, fy, s=0.6, smile=0.6):
    man(cv, x, fy, s, shirt=(220, 110, 150), pants=(60, 60, 70), hair=(160, 110, 60), smile=smile)

def cake(cv, x, y, s=1.0, splat=0.0):
    if splat <= 0:
        for k, (w, h) in enumerate(((300, 140), (220, 120), (150, 100))):
            yy = y - sum(hh for _, hh in ((300, 140), (220, 120), (150, 100))[:k])
            cv.rect(x - w / 2 * s, yy - h * s, x + w / 2 * s, yy, (252, 246, 240), line=LINE, w=4, r=10)
            cv.shape([(x - w / 2 * s, yy - h * s + 20 * s), (x + w / 2 * s, yy - h * s + 20 * s)], None, line=(240, 170, 190), w=8, closed=False)
    else:
        for k in range(14):
            a = k * 0.45; r = 60 + 260 * splat * (0.6 + 0.4 * ((k * 37) % 10) / 10)
            cv.ell(x + math.cos(a) * r, y + math.sin(a) * r * 0.5, 40 * s, 24 * s, (252, 246, 240), line=LINE, w=3)

def table_(cv, x, y, w=420):
    cv.rect(x - w / 2, y, x + w / 2, y + 30, (250, 250, 250), line=LINE, w=4); cv.rect(x - w / 2 + 20, y + 30, x + w / 2 - 20, y + 220, (240, 236, 230), line=LINE, w=3)

def phone_text(cv, t, lines_, who="Jade"):
    cv.grad(0, 0, W, H, (240, 190, 170), (210, 150, 140))
    cv.rect(270, 300, 810, 1420, (24, 20, 24), line=LINE, w=6, r=60); cv.rect(292, 330, 788, 1390, (250, 246, 244), r=44)
    cv.text((540, 400), "Jade", 40, INK)
    y = 520
    for txt, mine, t0 in lines_:
        if t < t0: continue
        w = font(36 * SS).getlength(txt) / SS + 60
        x0 = 760 - w if mine else 320
        cv.rect(x0, y, x0 + w, y + 80, (90, 150, 240) if mine else (230, 226, 232), r=36)
        cv.text((x0 + w / 2, y + 40), txt, 34, (255, 255, 255) if mine else INK)
        y += 110

def s_hook(cv, t, lt, i):
    venue(cv, t)
    woman(cv, 300, 1700, 0.58, look=0.7, smile=-0.6, lids=0.2, **BRIDE)
    woman(cv, 640, 1700, 0.5, look=-0.3, smile=0.9, **JADE); ryan(cv, 840, 1700, 0.52, smile=0.8)
    label(cv, "my best friend + MY EX", 300, 60)
    if t >= ck(i, 2): label(cv, "as her DATE", 450, 70, (255, 220, 140))
    return (560, 1000, 1.12), (560, 1000, 1.0)

def s_setup(cv, t, lt, i):
    venue(cv, t); table_(cv, 540, 1250); cake(cv, 540, 1250, 1.2)
    label(cv, "the dream wedding", 300, 62)
    return (540, 960, 1.0), (540, 1000, 1.1)

def s_jade(cv, t, lt, i):
    venue(cv, t)
    woman(cv, 420, 1700, 0.6, look=0.6, smile=0.9, **BRIDE); woman(cv, 680, 1700, 0.6, look=-0.6, smile=0.9, **JADE)
    label(cv, "best friends since age 6", 300, 56)
    if t >= ck(i, 2): card(cv, 680, 1780, 220, 70, "Jade", 36)
    return (540, 1000, 1.0), (560, 980, 1.08)

def s_rsvp(cv, t, lt, i):
    phone_text(cv, t, [("can I bring a plus one?", False, ck(i, 1)), ("of course babe!!", True, ck(i, 3))])
    return (540, 860, 1.0), (540, 860, 1.06)

def s_aisle(cv, t, lt, i):
    venue(cv, t)
    cv.shape([(440, 1250), (640, 1250), (900, H), (180, H)], (236, 120, 130), line=None, smooth=False)   # aisle runner
    for k in range(3):
        for sg in (-1, 1):
            cv.rect(540 + sg * (260 + k * 70) - 70, 1350 + k * 170, 540 + sg * (260 + k * 70) + 70, 1420 + k * 170, (200, 170, 130), line=LINE, w=3, r=10)
    groom(cv, 540, 1240, 0.38)
    woman(cv, 540, lerp(1950, 1750, ease(prog(lt, 0, LINES[i]["dur"]))), 0.62, look=0, smile=0.9, **BRIDE)
    return (540, 1100, 1.0), (540, 1050, 1.1)

def lerp(a, b, u): return a + (b - a) * u

def s_row(cv, t, lt, i):
    venue(cv, t)
    for k in range(5):
        st = [NAN, JADE, BRIDE][k % 3]
        if k == 2:
            woman(cv, 540, 1700, 0.42, look=0, smile=0.9, **JADE)
        else:
            woman(cv, 140 + k * 200, 1700, 0.42, look=0, smile=0.6, hair=(90 + k * 20, 60, 40), hair_l=(140, 100, 70), dress=(120 + k * 20, 140, 180))
    if t >= ck(i, 1):
        cv.d.ellipse([(540 - 120) * SS, (1330 - 180) * SS, (540 + 120) * SS, (1330 + 180) * SS], outline=(230, 40, 40), width=10 * SS)
    label(cv, "row three…", 520, 70)
    return (540, 1100, 1.0), (540, 1250, 1.18)

def s_ex(cv, t, lt, i):
    venue(cv, t)
    woman(cv, 420, 1700, 0.6, look=0.6, smile=0.9, **JADE); ryan(cv, 680, 1700, 0.62, smile=0.8)
    label(cv, "MATCHING OUTFITS", 300, 66)
    if t >= ck(i, 3): label(cv, "it's my ex. RYAN.", 460, 70, (255, 200, 140))
    return (550, 1000, 1.0), (560, 980, 1.15)

def s_groom(cv, t, lt, i):
    venue(cv, t)
    groom(cv, 540, 1800, 0.9, smile=0.7 - 1.6 * ease(prog(lt, 0.8, 1.6)))
    return (540, 920, 1.25), (540, 900, 1.0)

def s_vows(cv, t, lt, i):
    venue(cv, t)
    groom(cv, 660, 1700, 0.62, smile=-0.2); woman(cv, 420, 1700, 0.6, look=0.6, smile=-0.3, lids=0.6, **BRIDE)
    for k in range(5):
        x = 120 + k * 210; cv.text((x, 560 + (k % 2) * 80), "psst", 34, (150, 90, 70))
    return (540, 1000, 1.06), (540, 1000, 1.0)

def s_speech(cv, t, lt, i):
    venue(cv, t, night=True)
    table_(cv, 540, 1350, 900)
    woman(cv, 470, 1700, 0.62, look=0.2, smile=0.9, arm_up=0.6, **JADE); ryan(cv, 700, 1700, 0.6, smile=0.9)
    cv.rect(560, 1020, 590, 1100, (250, 250, 250), line=LINE, w=3)            # glass
    label(cv, "the maid of honour speech", 300, 54)
    return (540, 1000, 1.0), (560, 980, 1.1)

def s_thanks(cv, t, lt, i):
    venue(cv, t, night=True)
    woman(cv, 540, 1800, 0.85, look=0.0, smile=1.0, arm_up=0.6, **JADE)
    if t >= ck(i, 1): card(cv, 540, 480, 860, 260, "", 40)
    if t >= ck(i, 1): cv.text((540, 440), "“thank you to the bride…", 40, INK)
    if t >= ck(i, 4): cv.text((540, 520), "…I found my soulmate”", 40, (200, 70, 110))
    return (540, 900, 1.1), (540, 920, 1.0)

def s_cake(cv, t, lt, i):
    venue(cv, t, night=True); table_(cv, 640, 1300)
    fall = ease(prog(t, ck(i, 1), ck(i, len(LINES[i]["chunks"]) - 1) + 0.3))
    if fall < 0.5: cake(cv, 640 + fall * 100, 1300 + fall * 100, 1.1)
    else: cake(cv, 700, 1500, 1.0, splat=(fall - 0.5) * 2)
    rx = lerp(300, 520, ease(prog(lt, 0, 1.2)))
    ryan(cv, rx, 1750, 0.55, smile=-0.4)
    return (560, 1100, 1.0), (600, 1200, 1.15)

def s_chaos(cv, t, lt, i):
    venue(cv, t, night=True)
    for k in range(10):
        cv.ell(80 + (k * 113) % 920, 1300 + (k * 71) % 500, 50, 28, (252, 246, 240), line=LINE, w=3)
    woman(cv, 380, 1700, 0.5, look=0.3, smile=-0.7, lids=0.3, **NAN)
    cv.ell(380, 1060, 70, 40, (252, 246, 240), line=LINE, w=3)                                    # cake on nan
    cv.rect(700, 1100, 960, 1300, (40, 36, 44), line=LINE, w=4, r=10); cv.text((830, 1200), "DJ", 50, (255, 220, 120))
    for k in range(3):
        r = 40 + k * 40 + (t * 120) % 40
        cv.d.arc([(830 - r) * SS, (1000 - r) * SS, (830 + r) * SS, (1000 + r) * SS], 200, 340, fill=(255, 220, 120), width=6 * SS)
    label(cv, "CAKE. EVERYWHERE.", 300, 70)
    return (540, 1080, 1.0), (540, 1080, 1.08)

def s_twist(cv, t, lt, i):
    venue(cv, t, night=True)
    groom(cv, 620, 1700, 0.62, smile=0.0); woman(cv, 400, 1700, 0.6, look=0.6, smile=-0.2, **BRIDE)
    cv.ell(620, 820, 26, 16, (252, 246, 240), line=LINE, w=2)
    label(cv, "the twist", 300, 80, (255, 220, 140))
    return (520, 1000, 1.0), (520, 980, 1.15)

def s_reveal(cv, t, lt, i):
    cv.grad(0, 0, W, H, (60, 30, 30), (20, 10, 10))
    groom(cv, 540, 1900, 1.0, smile=-0.3)
    if t >= ck(i, 2): card(cv, 540, 420, 880, 140, "“I need to tell you something about Jade…”", 36, INK)
    if t >= ck(i, len(LINES[i]["chunks"]) - 1): label(cv, "PART 2 TOMORROW", 600, 70, (255, 200, 140))
    return (540, 900, 1.2), (540, 900, 1.0)

def s_end(cv, t, lt, i):
    venue(cv, t)
    woman(cv, 540, 1750, 0.7, look=0, smile=0.4, **BRIDE)
    label(cv, "would you still be friends with her?", 300, 46)
    if t >= ck(i, 2): label(cv, "comment below", 450, 50)
    return (540, 1000, 1.0), (540, 980, 1.08)

SCENES = {"hook": s_hook, "setup": s_setup, "jade": s_jade, "rsvp": s_rsvp, "aisle": s_aisle, "row": s_row, "ex": s_ex,
          "groom": s_groom, "vows": s_vows, "speech": s_speech, "thanks": s_thanks, "cake": s_cake, "chaos": s_chaos,
          "twist": s_twist, "reveal": s_reveal, "end": s_end}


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
    amp = 10 if l["scene"] in ("hook", "ex", "thanks", "cake", "chaos", "reveal") else 3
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
