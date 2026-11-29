"""Tea Time ep. 1 (Call Her Daddy split) in the GOLD STYLE. Uses ../tea-board/timeline.json for voice timing + captions.
All characters are original (stylised stand-ins labelled by name); no logos, no likenesses.

usage: python goldtea.py <start_frame> <end_frame> <out.mp4>  |  python goldtea.py --still <t> <out.png>"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gold import (Cv, W, H, SS, LINE, GOLD, GOLD_L, GOLD_D, WALL, WALL_D, WALL_L, SKIN, CREAM, finish, font, salon, sofa,
                  hand, woman, capsule, phone_close, cash_close, book_close)

HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, "..", "tea-board", "timeline.json")))
LINES = TL["lines"]; DUR = TL["duration"]; FPS = 30
ALEX = dict(hair=(236, 200, 120), hair_l=(255, 230, 170), dress=(200, 70, 100))
SOFIA = dict(hair=(58, 34, 26), hair_l=(100, 64, 44), dress=(44, 74, 128))
NARR = dict(hair=(120, 52, 30), hair_l=(170, 90, 50), dress=(238, 226, 200))     # the narrator: auburn, cream dress
INK = (70, 40, 26)


def clamp(v, a=0.0, b=1.0): return max(a, min(b, v))
def ease(u): u = clamp(u); return u * u * (3 - 2 * u)
def prog(t, a, b): return clamp((t - a) / max(1e-6, b - a))
def ck(i, k): ch = LINES[i]["chunks"]; return ch[min(k, len(ch) - 1)][0]


def label(cv, txt, y=250, size=64, col=(255, 244, 222)):
    w = font(size * SS).getlength(txt) / SS + 80
    cv.rect(540 - w / 2, y - size * 0.85, 540 + w / 2, y + size * 0.85, (60, 28, 14, 150), r=size * 0.8)
    cv.text((540, y), txt, size, col)


def card(cv, x, y, w, h, txt, size=40, col=INK, bg=(252, 242, 222)):
    cv.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, bg, line=LINE, w=4, r=24)
    cv.text((x, y), txt, size, col)


# ---------------------------------------------------------------- scenes (cv, t, lt, i) -> camera (cx, cy, z) start/end
def s_hook(cv, t, lt, i):
    salon(cv, t); sofa(cv, 540, 1420, 1.15)
    woman(cv, 520, 1620, 0.95, look=0.15, lids=0.45, smile=0.75, sit=True, arm_up=0.7, **NARR)
    teacup(cv, t, 640, 960)
    label(cv, "the Call Her Daddy tea", 250, 62)
    return (540, 900, 1.12), (540, 960, 1.0)

def teacup(cv, t, cx, cy):
    cv.shape([(cx - 60, cy - 50), (cx + 60, cy - 50), (cx + 44, cy + 30), (cx - 44, cy + 30)], (250, 246, 240), w=4)
    cv.ell(cx + 74, cy - 10, 22, 26, None, line=LINE, w=5)
    for k in range(3):
        yy = cy - 80 - ((t * 40 + k * 20) % 60)
        cv.shape([(cx - 20 + k * 20, yy + 30), (cx - 10 + k * 20, yy)], None, line=(255, 255, 255), w=3, closed=False)

def mics(cv, xs):
    cv.rect(140, 1100, 940, 1140, (120, 64, 30), line=LINE, w=4, r=10)
    for x, d in xs:
        cv.rect(x + d * 100 - 10, 980, x + d * 100 + 10, 1100, (40, 36, 40)); cv.ell(x + d * 100, 960, 34, 44, (70, 64, 70))

def s_start(cv, t, lt, i):
    salon(cv, t)
    woman(cv, 360, 1600, 0.62, look=0.6, smile=0.8, **ALEX); woman(cv, 720, 1600, 0.62, look=-0.6, smile=0.8, **SOFIA)
    mics(cv, ((360, 1), (720, -1)))
    label(cv, "2018 · best friends", 250, 60)
    if t >= ck(i, 2): card(cv, 360, 1690, 200, 70, "Alex", 36); card(cv, 720, 1690, 200, 70, "Sofia", 36)
    return (540, 1000, 1.0), (540, 960, 1.06)

def s_blow(cv, t, lt, i):
    salon(cv, t)
    woman(cv, 300, 1650, 0.5, look=0.5, smile=0.9, **ALEX); woman(cv, 520, 1650, 0.5, look=-0.4, smile=0.9, **SOFIA)
    n = 1 + int(5 * ease(prog(lt, 0.2, 2.2)))
    for k in range(n):
        cv.rect(640 + k * 60, 1100 - k * 90, 690 + k * 60, 1100, (120, 190, 120), line=LINE, w=3, r=6)
    label(cv, "picked up by Barstool Sports", 250, 50)
    return (540, 960, 1.0), (560, 940, 1.06)

def s_contract(cv, t, lt, i):
    cv.grad(0, 0, W, H, (170, 92, 44), (90, 40, 20)); cv.glow(540, 820, 460, (255, 200, 140), 60)
    tear = ease(prog(t, ck(i, 3), ck(i, 3) + 0.8))
    for side, dx in ((-1, -tear * 90), (1, tear * 90)):
        x0 = 300 + (0 if side < 0 else 240) + dx; x1 = 540 + (0 if side < 0 else 240) + dx
        cv.shape([(x0, 420), (x1, 420 + side * 10), (x1 - side * 20 * tear, 1200), (x0, 1210)], (252, 246, 232), w=4, smooth=False)
        for k in range(10): cv.rect(x0 + 30, 520 + k * 60, x1 - 30, 528 + k * 60, (222, 210, 190))
    cv.text((540, 470), "CONTRACT · 2020", 40, INK)
    hand(cv, 250 - tear * 60, 1150, 1.3, rot=0.5, grip=0.8); hand(cv, 830 + tear * 60, 1150, 1.3, rot=-0.5, grip=0.8, side=-1)
    if tear > 0.3: label(cv, "everything falls apart", 1380, 54)
    return (540, 860, 1.08), (540, 880, 1.0)

def s_secret(cv, t, lt, i):
    cv.grad(0, 0, W, H, (90, 46, 26), (40, 18, 10)); cv.glow(420, 700, 360, (255, 190, 120), 70)
    woman(cv, 430, 1700, 0.85, look=-0.4, lids=0.6, smile=0.2, arm_up=1.0, **ALEX)
    cv.rect(480, 820, 530, 920, (24, 20, 24), line=LINE, w=3, r=10)                  # phone at her ear
    label(cv, "Sofia's claim", 250, 56)
    if t >= ck(i, 3): card(cv, 760, 520, 360, 110, "secret talks?", 40, (150, 40, 40))
    return (480, 900, 1.15), (500, 940, 1.02)

def s_split(cv, t, lt, i):
    salon(cv, t)
    q = ease(prog(lt, 0.3, 2.5))
    woman(cv, 420 - q * 180, 1620, 0.6, look=-0.8, smile=0.0, **ALEX)
    woman(cv, 660 + q * 180, 1620, 0.6, look=0.8, smile=-0.3, lids=0.6, **SOFIA)
    label(cv, "best friends → strangers", 250, 56)
    return (540, 980, 1.06), (540, 960, 1.0)

def s_alexside(cv, t, lt, i):
    salon(cv, t)
    cv.rect(150, 480, 930, 1040, (30, 22, 20), line=LINE, w=6, r=20); cv.rect(175, 505, 905, 1015, (90, 120, 160))
    woman(cv, 540, 1330, 0.6, look=0.0, smile=0.4, **ALEX)
    cv.rect(140, 1040, 940, 1700, (110, 52, 24), line=LINE, w=5)
    label(cv, "2024 documentary: Call Her Alex", 300, 46)
    return (540, 820, 1.08), (540, 800, 1.0)

def s_money(cv, t, lt, i):
    cash_close(cv, t)
    if t >= ck(i, 2): card(cv, 540, 340, 760, 120, "Spotify · ~$60M (reported)", 44, (40, 110, 60))
    if t >= ck(i, 5): card(cv, 540, 500, 760, 120, "SiriusXM · $125M+ (reported)", 42, (40, 110, 60))
    return (540, 900, 1.0), (560, 900, 1.06)

def s_sofia(cv, t, lt, i):
    salon(cv, t)
    woman(cv, 540, 1650, 0.72, look=0.3, smile=0.7, **SOFIA); mics(cv, ((540, 1),))
    label(cv, "Sofia with an F", 250, 66)
    return (540, 960, 1.0), (540, 920, 1.08)

def s_book(cv, t, lt, i):
    book_close(cv, t); label(cv, "memoir · Nov 10, 2026", 260, 50)
    return (540, 860, 1.12), (540, 860, 1.0)

def s_paid(cv, t, lt, i):
    cv.grad(0, 0, W, H, (200, 120, 56), (130, 64, 28))
    for x, who, amt, st in ((320, "Alex", "$$$", ALEX), (760, "Sofia", "$", SOFIA)):
        cv.rect(x - 170, 560, x + 170, 940, (250, 244, 230), line=LINE, w=4, r=16)
        cv.text((x, 660), "PAY SLIP", 34, INK); cv.text((x, 790), amt, 110, (40, 120, 60)); cv.text((x, 890), who, 40, INK)
    hand(cv, 320, 1180, 1.1, rot=0.15, grip=0.8); hand(cv, 760, 1180, 1.1, rot=-0.15, grip=0.8, side=-1)
    label(cv, "Sofia's claim", 300, 56)
    return (540, 860, 1.0), (540, 860, 1.06)

def s_call(cv, t, lt, i):
    phone_close(cv, t); label(cv, "per Sofia's book", 300, 48)
    return (540, 900, 1.0), (540, 880, 1.1)

def s_real(cv, t, lt, i):
    salon(cv, t)
    q = ease(prog(lt, 0.2, 1.4))
    for x, st, dx, rot in ((360, ALEX, -q * 40, 0), (720, SOFIA, q * 40, 0)):
        cv.rect(x - 170 + dx, 520, x + 170 + dx, 1100, (252, 246, 232), line=LINE, w=4)
        woman(cv, x + dx, 1080, 0.46, look=0, smile=0.5, **st)
    cv.text((540, 800), "?", 200, (190, 50, 50))
    label(cv, "was it ever real?", 300, 60)
    return (540, 860, 1.06), (540, 860, 1.0)

def s_note(cv, t, lt, i):
    cv.grad(0, 0, W, H, (240, 200, 150), (200, 140, 80))
    cv.rect(140, 600, 940, 1060, (252, 246, 232), line=LINE, w=5, r=30)
    cv.text((540, 760), "this is Sofia's", 60, INK); cv.text((540, 880), "version of events", 60, (180, 70, 90))
    return (540, 860, 1.0), (540, 860, 1.05)

def s_end(cv, t, lt, i):
    salon(cv, t); sofa(cv, 540, 1420, 1.15)
    woman(cv, 520, 1620, 0.95, look=0.0, lids=0.4, smile=0.9, sit=True, arm_up=0.7, **NARR)
    teacup(cv, t, 640, 960)
    label(cv, "team Alex or team Sofia?", 250, 60)
    if t >= ck(i, 3): label(cv, "tell me in the comments", 400, 44)
    return (540, 960, 1.0), (540, 900, 1.1)

SCENES = {"hook": s_hook, "start": s_start, "blow": s_blow, "contract": s_contract, "secret": s_secret, "split": s_split,
          "alexside": s_alexside, "money": s_money, "sofia": s_sofia, "book": s_book, "paid": s_paid, "call": s_call,
          "real": s_real, "note": s_note, "end": s_end}


# ---------------------------------------------------------------- captions (warm style)
HI = {"*": (255, 214, 120), "_": (255, 176, 180)}

def parse(cap):
    out, cur = [], None
    for w in cap.split():
        lead = w.lstrip('"')[:1]
        if cur is None and lead in HI: cur = HI[lead]
        col = cur or (255, 250, 240)
        core = w.rstrip('.,?!"')
        if cur is not None and len(core) > 1 and core[-1] in HI: cur = None
        out.append((w.replace("*", "").replace("_", ""), col))
    return out

def caption(img, t):
    cur = None
    for l in LINES:
        for k, (c0, c1, cap) in enumerate(l["chunks"]):
            end = l["chunks"][k + 1][0] if k + 1 < len(l["chunks"]) else l["start"] + l["dur"] + 0.3
            if c0 - 0.04 <= t < end and cap: cur = (cap, c0)
    if not cur: return
    cap, c0 = cur; words = parse(cap)
    sc = 1 + 0.06 * (1 - ease(clamp((t - c0) / 0.15)))
    f = font(64 * sc)
    lines, line, wl = [], [], 0
    for w, c in words:
        ww = f.getlength(w + " ")
        if wl + ww > 900 and line: lines.append(line); line, wl = [], 0
        line.append((w, c)); wl += ww
    lines.append(line)
    d = ImageDraw.Draw(img, "RGBA")
    for li, ln in enumerate(lines):
        tot = sum(f.getlength(w + " ") for w, _ in ln) - f.getlength(" ")
        x = 540 - tot / 2; y = 1560 + li * 80 - (len(lines) - 1) * 40
        for w, c in ln:
            for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3), (3, 4)):
                d.text((x + dx, y + dy), w, font=f, fill=(60, 26, 10, 230), anchor="lm")
            d.text((x, y), w, font=f, fill=c + (255,), anchor="lm")
            x += f.getlength(w + " ")


def line_at(t):
    k = 0
    for j, l in enumerate(LINES):
        if t >= l["start"] - 0.2: k = j
    return k


def frame(t):
    i = line_at(t); l = LINES[i]; lt = t - l["start"]
    cv = Cv((0, 0, 0))
    a, b = SCENES[l["scene"]](cv, t, lt, i)
    nxt = LINES[i + 1]["start"] if i + 1 < len(LINES) else DUR
    u = ease(prog(t, l["start"] - 0.2, nxt))
    cam = tuple(a[j] + (b[j] - a[j]) * u for j in range(3))
    im = finish(cv, cam, t)
    if 0 <= lt + 0.2 < 0.2:                                            # soft warm flash on each cut
        im = Image.blend(Image.new("RGB", (W, H), (255, 228, 180)), im, 0.7 + 0.3 * (lt + 0.2) / 0.2)
    caption(im, t)
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([30, 60, 250, 120], radius=30, fill=(60, 28, 14, 170)); d.text((140, 90), "tea time", font=font(32), fill=(255, 230, 190), anchor="mm")
    if t > DUR - 0.6: im = Image.blend(im, Image.new("RGB", (W, H)), clamp((t - (DUR - 0.6)) / 0.6))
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
