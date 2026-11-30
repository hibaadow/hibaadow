"""GOLD STYLE: a warmer, cinematic 2D look for the house videos (Pillow only).
Outlined, softly shaded shapes; warm golden palette; close-ups of hands and objects; slow camera drift; bloom + grain.
All characters are original."""
import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, SS = 1080, 1920, 2
EYE = 1.0          # eye size multiplier (the bright 'story' style uses bigger, more expressive eyes)
LINE = (64, 34, 22)
GOLD = (232, 170, 70); GOLD_L = (250, 206, 120); GOLD_D = (190, 120, 44)
WALL = (214, 132, 60); WALL_D = (170, 92, 40); WALL_L = (240, 172, 92)
SKIN = (246, 200, 160); SKIN_S = (222, 164, 124); SKIN_L = (255, 224, 192)
CREAM = (250, 238, 214); CREAM_S = (226, 200, 166)
FONTS = "/usr/share/fonts/truetype"


def font(size, bold=True):
    for f in ("dejavu/DejaVuSerif-Bold.ttf" if bold else "dejavu/DejaVuSerif.ttf", "dejavu/DejaVuSans-Bold.ttf"):
        p = os.path.join(FONTS, f)
        if os.path.exists(p):
            return ImageFont.truetype(p, int(size))
    return ImageFont.load_default()


def chaikin(pts, it=3, closed=True):
    for _ in range(it):
        out = []
        n = len(pts)
        rng = range(n) if closed else range(n - 1)
        for i in rng:
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            out += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        if not closed:
            out = [pts[0]] + out + [pts[-1]]
        pts = out
    return pts


class Cv:
    def __init__(self, bg=(0, 0, 0)):
        self.im = Image.new("RGB", (W * SS, H * SS), bg)
        self.d = ImageDraw.Draw(self.im, "RGBA")

    def S(self, pts):
        return [(x * SS, y * SS) for x, y in pts]

    def shape(self, pts, fill, line=LINE, w=4, smooth=True, closed=True):
        p = chaikin(pts, 3, closed) if smooth else pts
        if closed:
            self.d.polygon(self.S(p), fill=fill)
            if line: self.d.line(self.S(p + [p[0]]), fill=line, width=int(w * SS), joint="curve")
        else:
            self.d.line(self.S(p), fill=line if line else fill, width=int(w * SS), joint="curve")

    def ell(self, x, y, rx, ry, fill, line=LINE, w=4):
        self.d.ellipse([(x - rx) * SS, (y - ry) * SS, (x + rx) * SS, (y + ry) * SS], fill=fill,
                       outline=line, width=int(w * SS) if line else 0)

    def rect(self, x0, y0, x1, y1, fill, line=None, w=4, r=0):
        self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], radius=r * SS, fill=fill,
                                 outline=line, width=int(w * SS) if line else 0)

    def grad(self, x0, y0, x1, y1, c0, c1):
        for k in range(int(y0), int(y1), 3):
            u = (k - y0) / max(1, y1 - y0)
            c = tuple(int(a + (b - a) * u) for a, b in zip(c0, c1))
            self.d.rectangle([x0 * SS, k * SS, x1 * SS, (k + 3) * SS], fill=c)

    def text(self, xy, s, size, fill, anchor="mm", bold=True):
        self.d.text((xy[0] * SS, xy[1] * SS), s, font=font(size * SS, bold), fill=fill, anchor=anchor)

    def glow(self, x, y, r, col, a=90):
        g = Image.new("RGBA", (int(r * 2 * SS), int(r * 2 * SS)), (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse([0, 0, g.width - 1, g.height - 1], fill=col + (a,))
        g = g.filter(ImageFilter.GaussianBlur(r * SS / 3))
        self.im.paste(g, (int((x - r) * SS), int((y - r) * SS)), g)


def finish(cv, cam=(540, 960, 1.0), t=0.0):
    """camera crop/zoom, warm grade, bloom, vignette, grain"""
    cx, cy, z = cam
    w, h = W * SS / z, H * SS / z
    x0 = min(max(0, cx * SS - w / 2), W * SS - w); y0 = min(max(0, cy * SS - h / 2), H * SS - h)
    im = cv.im.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.LANCZOS)
    bloom = im.resize((W // 8, H // 8)).filter(ImageFilter.GaussianBlur(6)).resize((W, H))
    im = Image.blend(im, Image.eval(bloom, lambda v: min(255, int(v * 1.15))), 0.22)
    warm = Image.new("RGB", (W, H), (255, 190, 110))
    im = Image.blend(im, warm, 0.06)
    vig = Image.new("L", (W, H), 0); vd = ImageDraw.Draw(vig)
    for k in range(40):
        vd.ellipse([-260 + k * 9, -200 + k * 14, W + 260 - k * 9, H + 200 - k * 14], fill=int(110 - k * 2.8))
    vig = vig.filter(ImageFilter.GaussianBlur(80))
    dark = Image.new("RGB", (W, H), (40, 16, 6))
    im = Image.composite(dark, im, Image.eval(vig, lambda v: int(v * 0.9)))
    return im


# ---------------------------------------------------------------- set pieces
def salon(cv, t, tone=1.0):
    cv.grad(0, 0, W, 1250, WALL_L, WALL)
    for k in range(5):                                              # ornate wall panels
        x = 40 + k * 210
        cv.rect(x, 140, x + 180, 1180, None, line=WALL_D, w=5, r=12)
        cv.rect(x + 22, 170, x + 158, 1150, None, line=(226, 150, 74), w=3, r=8)
        for j in range(6):
            cv.ell(x + 90, 260 + j * 170, 22, 34, None, line=(230, 158, 80), w=3)
    cv.rect(0, 1180, W, 1210, (150, 80, 36))
    cv.grad(0, 1210, W, H, (190, 104, 48), (120, 58, 28))           # floor
    cv.glow(800, 300, 260, (255, 230, 170), 70)


def sofa(cv, x, y, s=1.0):
    cv.shape([(x - 420 * s, y - 120 * s), (x + 420 * s, y - 120 * s), (x + 440 * s, y + 150 * s), (x - 440 * s, y + 150 * s)], GOLD)
    cv.shape([(x - 400 * s, y - 330 * s), (x + 400 * s, y - 330 * s), (x + 380 * s, y - 100 * s), (x - 380 * s, y - 100 * s)], GOLD_L)
    for sg in (-1, 1):
        cv.shape([(x + sg * 470 * s, y - 230 * s), (x + sg * 380 * s, y - 250 * s), (x + sg * 380 * s, y + 140 * s), (x + sg * 470 * s, y + 130 * s)], GOLD_D)
    for k in range(3):
        cv.shape([(x - 360 * s + k * 250 * s, y - 120 * s), (x - 140 * s + k * 250 * s, y - 120 * s), (x - 130 * s + k * 250 * s, y - 30 * s), (x - 370 * s + k * 250 * s, y - 30 * s)], GOLD_L, w=3)


def capsule(cv, p0, p1, w, fill, line=LINE, lw=4):
    """a limb or finger: outlined, round-ended"""
    for col, ww in ((line, w + 2 * lw), (fill, w)):
        if col is None: continue
        cv.d.line([(p0[0] * SS, p0[1] * SS), (p1[0] * SS, p1[1] * SS)], fill=col, width=int(ww * SS))
        for (x, y) in (p0, p1):
            r = ww / 2; cv.d.ellipse([(x - r) * SS, (y - r) * SS, (x + r) * SS, (y + r) * SS], fill=col)


def hand(cv, x, y, s=1.0, rot=0.0, grip=0.5, side=1, sleeve=CREAM, arm_len=520):
    """forearm in a sleeve coming from below/side, hand reaching up; rot tilts the whole arm"""
    def R(px, py):
        c, si = math.cos(rot), math.sin(rot)
        return (x + (px * side * c - py * si) * s, y + (px * side * si + py * c) * s)
    capsule(cv, R(0, arm_len), R(0, 40), 120 * s, sleeve)                     # sleeve
    capsule(cv, R(0, 60), R(0, -10), 92 * s, SKIN)                            # wrist
    cv.shape([R(-52, -10), R(52, -10), R(58, -100), R(-54, -104)], SKIN, w=4, smooth=False)   # palm
    for k in range(4):
        fx = -40 + k * 27; L = (96 - abs(k - 1.6) * 14)
        base = R(fx, -100); mid = R(fx + 4 * grip, -100 - L * 0.55)
        tip = R(fx + 30 * grip, -100 - L * (1 - 0.5 * grip))
        capsule(cv, base, mid, 24 * s, SKIN, lw=3); capsule(cv, mid, tip, 22 * s, SKIN, lw=3)
    capsule(cv, R(48, -30), R(96, -88 + 30 * grip), 26 * s, SKIN, lw=3)        # thumb
    cv.shape([R(-30, -60), R(30, -60)], None, line=SKIN_S, w=3, closed=False)


def woman(cv, x, fy, s=1.0, hair=(48, 30, 24), hair_l=(90, 58, 40), dress=(36, 30, 52), look=0.0, lids=0.35, smile=0.4, sit=False, arm_up=0.0):
    """original character: long flowing hair, fitted dress, three-quarter view"""
    def P(px, py): return (x + px * s, fy + py * s)
    cv.shape([P(-120, -1060), P(120, -1080), P(172, -760), P(150, -520), P(-160, -520), P(-176, -800)], hair)
    if sit:
        capsule(cv, P(-40, -380), P(-60, -60), 62 * s, SKIN); capsule(cv, P(40, -380), P(60, -60), 62 * s, SKIN)
        cv.ell(x - 70 * s, fy - 40 * s, 52 * s, 22 * s, (40, 30, 34)); cv.ell(x + 70 * s, fy - 40 * s, 52 * s, 22 * s, (40, 30, 34))
        skirt = [P(-118, -470), P(118, -470), P(150, -330), P(-150, -330)]
    else:
        capsule(cv, P(-34, -300), P(-40, -40), 56 * s, SKIN); capsule(cv, P(34, -300), P(40, -40), 56 * s, SKIN)
        cv.ell(x - 46 * s, fy - 30 * s, 46 * s, 20 * s, (40, 30, 34)); cv.ell(x + 46 * s, fy - 30 * s, 46 * s, 20 * s, (40, 30, 34))
        skirt = [P(-118, -470), P(118, -470), P(160, -260), P(-160, -260)]
    cv.shape([P(-112, -760), P(112, -760), P(84, -600), P(118, -470), P(-118, -470), P(-84, -600)], dress, smooth=False)
    cv.shape(skirt, dress, smooth=False)
    cv.shape([P(-112, -760), P(112, -760), P(104, -700), P(-104, -700)], SKIN, w=3, smooth=False)
    cv.shape([P(-112, -716), P(112, -716), P(104, -690), P(-104, -690)], dress, line=None, smooth=False)
    capsule(cv, P(-26, -860), P(-22, -760), 1, SKIN, line=None); cv.shape([P(-28, -860), P(28, -860), P(30, -756), P(-30, -756)], SKIN, w=3, smooth=False)
    # arms
    capsule(cv, P(-118, -740), P(-150, -560), 46 * s, SKIN); capsule(cv, P(-150, -560), P(-130, -400), 40 * s, SKIN)
    if arm_up > 0:
        capsule(cv, P(118, -740), P(170, -580), 46 * s, SKIN); capsule(cv, P(170, -580), P(150 - 40 * arm_up, -620 - 200 * arm_up), 40 * s, SKIN)
    else:
        capsule(cv, P(118, -740), P(150, -560), 46 * s, SKIN); capsule(cv, P(150, -560), P(130, -400), 40 * s, SKIN)
    # head
    cv.shape([P(-82, -1000), P(82, -1000), P(92, -920), P(60, -850), P(0, -826), P(-60, -850), P(-92, -920)], SKIN, w=4)
    ex = look * 18
    for sg in (-1, 1):
        cx, cy = x + (sg * 38 + ex) * s, fy - 930 * s
        e = EYE
        cv.shape([(cx - 24 * s * e, cy), (cx, cy - 13 * s * e), (cx + 24 * s * e, cy), (cx, cy + 10 * s * e)], (255, 252, 246), w=3)
        cv.ell(cx + ex * 0.3 * s, cy, 9 * s * e, 10 * s * e, (70, 44, 30), line=None)
        if e > 1: cv.ell(cx + ex * 0.3 * s - 3 * s * e, cy - 4 * s * e, 3 * s * e, 3 * s * e, (255, 255, 255), line=None)   # catch-light
        cv.shape([(cx - 26 * s * e, cy - 2 * s), (cx, cy - 15 * s * e - 4 * (1 - lids) * s * e), (cx + 26 * s * e, cy - 2 * s), (cx, cy - 6 * s * e)], SKIN_S, line=LINE, w=3)
        cv.shape([(cx - 26 * s, cy - 34 * s), (cx, cy - 42 * s), (cx + 22 * s, cy - 32 * s)], None, line=hair, w=5, closed=False)
        cv.ell(cx, cy + 28 * s, 14 * s, 7 * s, (240, 160, 150), line=None)                    # blush
    cv.shape([P(-4, -910), P(6, -880), P(-6, -876)], None, line=SKIN_S, w=3, closed=False)
    cv.shape([P(-22, -862), P(0, -862 + 10 * smile), P(22, -862)], None, line=(190, 70, 70), w=5, closed=False)
    cv.shape([P(-96, -930), P(-70, -1030), P(60, -1060), P(110, -990), P(40, -1010), P(-30, -960)], hair, w=4)
    cv.shape([P(60, -1050), P(130, -980), P(156, -800), P(130, -600), P(104, -800), P(96, -950)], hair, w=4)
    cv.shape([P(-40, -1030), P(30, -1046), P(-10, -1000)], hair_l, line=None)


def phone_close(cv, t, caller="Matt Kaplan"):
    cv.grad(0, 0, W, H, (120, 60, 30), (60, 26, 14))
    cv.glow(540, 860, 520, (255, 190, 110), 60)
    x, y = 540, 900
    cv.rect(x - 230, y - 430, x + 230, y + 430, (24, 20, 24), line=LINE, w=6, r=60)
    cv.rect(x - 205, y - 400, x + 205, y + 400, (52, 40, 48), r=44)
    cv.text((x, y - 260), "incoming call", 34, (230, 210, 200), bold=False)
    cv.text((x, y - 190), caller, 52, (255, 246, 236))
    for k in range(3):
        r = 70 + k * 46 + (t * 90) % 46
        cv.d.ellipse([(x - r) * SS, (y + 60 - r) * SS, (x + r) * SS, (y + 60 + r) * SS], outline=(230, 80, 80, 160), width=4 * SS)
    cv.ell(x, y + 60, 62, 62, (210, 60, 60), line=LINE, w=4)
    hand(cv, x - 190, y + 360, 1.35, rot=0.35, grip=0.85)
    hand(cv, x + 200, y + 380, 1.35, rot=-0.35, grip=0.85, side=-1)


def cash_close(cv, t):
    cv.grad(0, 0, W, H, (214, 132, 60), (150, 78, 34))
    sofa(cv, 540, 1500, 1.3)
    n = 1 + int((t * 3) % 6)
    for k in range(n):
        a = -0.5 + k * 0.18
        cx, cy = 540 + k * 30, 900 - k * 10
        pts = [(cx + math.cos(a) * dx - math.sin(a) * dy, cy + math.sin(a) * dx + math.cos(a) * dy) for dx, dy in ((-200, -90), (200, -90), (200, 90), (-200, 90))]
        cv.shape(pts, (150, 200, 140), w=3, smooth=False)
        cv.ell(cx, cy, 40, 40, (120, 170, 110), line=(80, 120, 70), w=3)
        cv.text((cx, cy), "$", 44, (60, 100, 60))
    hand(cv, 400, 1050, 1.4, rot=0.5, grip=0.4)
    hand(cv, 720, 1020, 1.4, rot=-0.55, grip=0.7, side=-1)


def book_close(cv, t):
    cv.grad(0, 0, W, H, (150, 78, 40), (80, 36, 18))
    cv.glow(540, 760, 480, (255, 200, 140), 70)
    x, y = 540, 820
    cv.shape([(x - 300, y - 420), (x + 300, y - 420), (x + 300, y + 420), (x - 300, y + 420)], (210, 96, 126), w=6, smooth=False)
    cv.shape([(x - 300, y - 420), (x - 260, y - 420), (x - 260, y + 420), (x - 300, y + 420)], (170, 70, 100), w=4, smooth=False)
    cv.text((x + 20, y - 120), "DADDY", 110, (255, 240, 230))
    cv.text((x + 20, y + 10), "ISSUES", 110, (255, 240, 230))
    cv.text((x + 20, y + 300), "a memoir", 40, (255, 220, 220), bold=False)
    hand(cv, x - 300, y + 260, 1.3, rot=0.7, grip=0.8)
    hand(cv, x + 300, y + 250, 1.3, rot=-0.7, grip=0.8, side=-1)


def duo_mics(cv, t):
    salon(cv, t)
    cv.rect(160, 1100, 920, 1140, (120, 64, 30), line=LINE, w=4, r=10)
    for x, hair, hl, dress, lk in ((360, (236, 200, 120), (255, 230, 170), (200, 70, 100), 0.6), (720, (48, 30, 24), (90, 58, 40), (40, 70, 120), -0.6)):
        woman(cv, x, 1600, 0.62, hair, hl, dress, look=lk)
        cv.rect(x + (90 if lk > 0 else -110), 980, x + (110 if lk > 0 else -90), 1100, (40, 36, 40))
        cv.ell(x + (100 if lk > 0 else -100), 960, 34, 44, (70, 64, 70))
    cv.text((540, 260), "2018", 120, (255, 244, 220))


def narrator_tea(cv, t):
    salon(cv, t)
    sofa(cv, 540, 1420, 1.15)
    woman(cv, 520, 1620, 0.95, look=0.15, lids=0.45, smile=0.7 + 0.1 * math.sin(t * 2), sit=True, arm_up=0.7)
    cx, cy = 640, 960                                              # teacup in hand
    cv.shape([(cx - 60, cy - 50), (cx + 60, cy - 50), (cx + 44, cy + 30), (cx - 44, cy + 30)], (250, 246, 240), w=4)
    cv.ell(cx + 74, cy - 10, 22, 26, None, line=LINE, w=5)
    for k in range(3):
        yy = cy - 80 - ((t * 40 + k * 20) % 60)
        cv.shape([(cx - 20 + k * 20, yy + 30), (cx - 10 + k * 20, yy)], None, line=(255, 255, 255), w=3, closed=False)
    cv.text((540, 260), "the tea", 110, (255, 244, 220))


SHOTS = [("narrator", narrator_tea, (540, 960, 1.0), (540, 900, 1.12)),
         ("duo", duo_mics, (540, 980, 1.05), (540, 960, 1.0)),
         ("phone", phone_close, (540, 900, 1.0), (540, 900, 1.1)),
         ("cash", cash_close, (540, 980, 1.0), (560, 940, 1.08)),
         ("book", book_close, (540, 860, 1.12), (540, 860, 1.0))]
SHOT_LEN = 3.6


def frame(t):
    k = min(len(SHOTS) - 1, int(t // SHOT_LEN)); lt = t - k * SHOT_LEN; u = lt / SHOT_LEN
    name, fn, a, b = SHOTS[k]
    cv = Cv((0, 0, 0)); fn(cv, t)
    e = u * u * (3 - 2 * u)
    cam = tuple(a[j] + (b[j] - a[j]) * e for j in range(3))
    im = finish(cv, cam, t)
    if lt < 0.25:
        im = Image.blend(Image.new("RGB", (W, H), (255, 230, 190)), im, 0.6 + 0.4 * lt / 0.25)
    return im


if __name__ == "__main__":
    import subprocess, sys
    if sys.argv[1] == "--still":
        frame(float(sys.argv[2])).save(sys.argv[3]); sys.exit()
    out = sys.argv[1]; fps = 30; n = int(SHOT_LEN * len(SHOTS) * fps)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame(i / fps).tobytes())
    p.stdin.close(); p.wait()
