"""HR sitcom, classic stick-figure look: pale round heads sitting straight on coloured tank-top bodies, huge touching
oval eyes with heavy lids, thin stick arms and long stick legs with small feet, in a flat cartoon office.
Timing/audio from hr_ep.py, drawing helpers from stick_ep.py. usage: SCR=... python stick2.py out.mp4 | --sheet png"""
import math, os, subprocess, sys
import numpy as np, cv2, cairo
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import stick_ep as S
from stick_ep import E, ease, mix, ink, ellipse, ik, INK
from layered import smooth

W, H, FPS, INTRO = E.W, E.H, E.FPS, E.INTRO
F_CAP = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 40) if os.path.exists("/usr/share/fonts/opentype/inter/Inter-Medium.otf") else E.F_CAP
HEADC = (0.87, 0.89, 0.93); LIDC = (0.71, 0.74, 0.8)

# ---------------------------------------------------------------- flat cartoon office (drawn once)
def office():
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
    def rect(x0, y0, x1, y1, col, w=0, r=0):
        if r: c.new_sub_path(); c.arc(x1 - r, y0 + r, r, -math.pi / 2, 0); c.arc(x1 - r, y1 - r, r, 0, math.pi / 2); c.arc(x0 + r, y1 - r, r, math.pi / 2, math.pi); c.arc(x0 + r, y0 + r, r, math.pi, 1.5 * math.pi); c.close_path()
        else: c.rectangle(x0, y0, x1 - x0, y1 - y0)
        c.set_source_rgb(*col); c.fill_preserve()
        if w: ink(c, w)
        else: c.new_path()
    g = cairo.LinearGradient(0, 0, 0, 1180); g.add_color_stop_rgb(0, 0.97, 0.9, 0.76); g.add_color_stop_rgb(1, 0.93, 0.84, 0.68)
    c.rectangle(0, 0, W, 1180); c.set_source(g); c.fill()
    rect(0, 0, W, 70, (0.99, 0.95, 0.86)); c.move_to(0, 70); c.line_to(W, 70); c.set_source_rgb(0.8, 0.7, 0.55); c.set_line_width(4); c.stroke()
    # floor: light tiles
    g = cairo.LinearGradient(0, 1180, 0, H); g.add_color_stop_rgb(0, 0.9, 0.86, 0.79); g.add_color_stop_rgb(1, 0.95, 0.92, 0.86)
    c.rectangle(0, 1180, W, H - 1180); c.set_source(g); c.fill()
    c.set_source_rgba(0.75, 0.7, 0.62, 0.7); c.set_line_width(3)
    for y in (1250, 1350, 1480, 1650, 1870): c.move_to(0, y); c.line_to(W, y); c.stroke()
    for k in range(-6, 9): c.move_to(540 + k * 90, 1180); c.line_to(540 + k * 260, H); c.stroke()
    rect(0, 1160, W, 1192, (0.82, 0.72, 0.58), 3)                                            # skirting
    # window with city
    rect(640, 290, 1060, 880, (0.88, 0.9, 0.93), 5, 6)
    g = cairo.LinearGradient(0, 310, 0, 860); g.add_color_stop_rgb(0, 0.62, 0.8, 0.95); g.add_color_stop_rgb(1, 0.82, 0.91, 0.98)
    c.rectangle(662, 312, 376, 546); c.set_source(g); c.fill()
    for x, w, h in ((670, 60, 260), (735, 48, 380), (790, 70, 220), (868, 52, 330), (925, 80, 260), (1010, 40, 300)):
        c.rectangle(x, 858 - h, w, h); c.set_source_rgb(0.56, 0.69, 0.83); c.fill()
    for x in (850,): c.rectangle(x - 6, 312, 12, 546); c.set_source_rgb(0.88, 0.9, 0.93); c.fill()
    c.rectangle(662, 575, 376, 12); c.fill()
    rect(625, 872, 1075, 900, (0.92, 0.93, 0.95), 4, 4)
    # framed picture
    rect(40, 300, 370, 540, (0.55, 0.33, 0.2), 5, 4); rect(62, 322, 348, 518, (0.93, 0.85, 0.72), 3)
    c.move_to(80, 500); c.curve_to(150, 380, 220, 470, 330, 360); c.line_to(330, 500); c.close_path(); c.set_source_rgb(0.82, 0.68, 0.52); c.fill()
    rect(110, 360, 190, 430, (0.86, 0.75, 0.6))
    # clock
    c.arc(520, 330, 62, 0, 2 * math.pi); c.set_source_rgb(0.58, 0.36, 0.22); c.fill_preserve(); ink(c, 5)
    c.arc(520, 330, 50, 0, 2 * math.pi); c.set_source_rgb(0.99, 0.97, 0.93); c.fill_preserve(); ink(c, 3)
    for k in range(12):
        a = k * math.pi / 6; c.move_to(520 + 42 * math.cos(a), 330 + 42 * math.sin(a)); c.line_to(520 + 47 * math.cos(a), 330 + 47 * math.sin(a)); ink(c, 3)
    # plant in the corner
    rect(30, 1060, 130, 1190, (0.85, 0.55, 0.38), 4, 8)
    for a in (-55, -25, 5, 35, 60):
        aa = math.radians(a); c.move_to(80, 1065); c.curve_to(80 + 40 * math.sin(aa), 980, 80 + 120 * math.sin(aa), 950 - 60 * math.cos(aa), 80 + 140 * math.sin(aa), 930 - 90 * math.cos(aa))
        c.set_source_rgb(0.33, 0.6, 0.36); c.set_line_width(22); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    # chair (behind Jade)
    rect(200, 760, 470, 1090, (0.55, 0.17, 0.16), 5, 60); rect(230, 790, 440, 1050, (0.62, 0.21, 0.19), 0, 45)
    s.flush(); bg = np.ndarray((H, W, 4), np.uint8, s.get_data())[..., :3].copy()
    # desk + monitor in front of Jade (separate layer)
    d = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(d)
    rect(445, 880, 625, 1010, (0.17, 0.18, 0.22), 5, 10); rect(515, 1005, 555, 1055, (0.2, 0.2, 0.24), 4); rect(470, 1048, 600, 1062, (0.2, 0.2, 0.24), 3, 4)
    rect(250, 1045, 430, 1060, (0.15, 0.15, 0.18), 3, 4)                                             # keyboard
    rect(20, 1052, 680, 1100, (0.66, 0.3, 0.2), 5, 8)
    rect(40, 1098, 660, 1470, (0.52, 0.2, 0.14), 5, 4)
    for x0, x1 in ((70, 340), (360, 630)):
        rect(x0, 1130, x1, 1440, (0.6, 0.26, 0.18), 4, 4); rect(x0 + 24, 1160, x1 - 24, 1410, (0.7, 0.4, 0.22), 3, 3)
    d.flush(); desk = np.ndarray((H, W, 4), np.uint8, d.get_data()).astype(np.float32).copy()
    return bg, desk

BG, DESK = office()

def clock_hands(c, t):
    for a, L, wdt, col in ((t * 0.05 + 2.2, 26, 6, INK), (t * 0.4 + 0.5, 38, 4, INK), (math.floor(t * 2) / 2 * 0.21, 42, 2.5, (0.75, 0.2, 0.2))):
        c.move_to(520, 330); c.line_to(520 + L * math.sin(a), 330 - L * math.cos(a)); c.set_source_rgb(*col); c.set_line_width(wdt); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()

# ---------------------------------------------------------------- characters (local units: head radius 100)
def head(c, who, f):
    r = 100; fx = f.get("face", 0) * 0.3 * r
    if who == "J":                                                             # high bun
        c.arc(-0.05 * r + 0.3 * fx, -1.05 * r, 0.38 * r, 0, 2 * math.pi); c.set_source_rgb(0.12, 0.09, 0.09); c.fill_preserve(); ink(c, 4.5)
    g = cairo.RadialGradient(-0.25 * r, -0.3 * r, 0.2 * r, 0.1 * r, 0.1 * r, 1.1 * r)
    g.add_color_stop_rgb(0, 0.92, 0.93, 0.96); g.add_color_stop_rgb(0.75, 0.86, 0.88, 0.92); g.add_color_stop_rgb(1, 0.76, 0.79, 0.85)
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source(g); c.fill_preserve(); ink(c, 5)
    if who == "J":                                                             # hairline sweep
        c.arc(0, 0, r, math.radians(205), math.radians(335)); c.curve_to(0.5 * r, -0.6 * r, -0.4 * r, -0.62 * r, r * math.cos(math.radians(205)), r * math.sin(math.radians(205)))
        c.close_path(); c.set_source_rgb(0.12, 0.09, 0.09); c.fill_preserve(); ink(c, 4)
    look = f.get("look", (0, 0)); lid = max(f.get("lid", 0), f.get("blink", 0)); low = f.get("squint", 0)
    rx, ry = 0.3 * r, 0.39 * r; ey = -0.1 * r
    for i in (-1, 1):
        ex = fx + i * 0.3 * r
        ellipse(None, c, ex, ey, rx, ry); c.save(); c.clip_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
        px, py = ex + look[0] * 0.55 * rx, ey + look[1] * 0.6 * ry
        c.arc(px, py, 0.17 * rx, 0, 2 * math.pi); c.set_source_rgb(*INK); c.fill()
        if lid > 0.01:
            y = ey - ry + 2 * ry * min(1, lid)
            c.rectangle(ex - rx - 3, ey - ry - 3, 2 * rx + 6, y - ey + ry + 3); c.set_source_rgb(*LIDC); c.fill()
            c.move_to(ex - rx, y + 0.1 * ry); c.curve_to(ex - 0.4 * rx, y - 0.05 * ry, ex + 0.4 * rx, y - 0.05 * ry, ex + rx, y + 0.1 * ry); ink(c, 4)
        if low > 0.01:
            y = ey + ry - 0.9 * ry * low
            c.rectangle(ex - rx - 3, y, 2 * rx + 6, ey + ry - y + 3); c.set_source_rgb(*LIDC); c.fill()
            c.move_to(ex - rx, y - 0.05 * ry); c.curve_to(ex - 0.4 * rx, y + 0.08 * ry, ex + 0.4 * rx, y + 0.08 * ry, ex + rx, y - 0.05 * ry); ink(c, 3.5)
        c.restore(); ellipse(None, c, ex, ey, rx, ry); ink(c, 4)
        if who == "J":
            ox, oy = ex + i * rx * 0.95, ey - ry * 0.25
            for k in (0, 1): c.move_to(ox, oy + k * 0.2 * ry); c.line_to(ox + i * 0.2 * rx, oy - 0.16 * ry + k * 0.2 * ry); ink(c, 3.5)
        rz = f.get("brow", 0) + (f.get("browR", 0) if i == 1 else 0)
        inner = (f.get("anger", 0) - f.get("sad", 0)) * 0.1 * r; by = ey - ry - 0.13 * r - rz * 0.12 * r
        c.move_to(ex - i * 0.1 * r, by + inner); c.curve_to(ex - i * 0.02 * r, by - 0.05 * r, ex + i * 0.1 * r, by - 0.05 * r, ex + i * 0.18 * r, by + 0.02 * r - 0.4 * inner)
        ink(c, 4)
    o = f.get("open", 0); wd = f.get("wide", 0); rd = f.get("round", 0); sm = f.get("smile", 0); sk = f.get("smirk", 0)
    mx, my = fx * 1.05, 0.52 * r; w = 0.17 * r * (1 + 0.5 * wd - 0.45 * rd)
    if o < 0.06:
        c.move_to(mx - w, my - sm * 0.05 * r); c.curve_to(mx - 0.3 * w, my + sm * 0.08 * r, mx + 0.3 * w, my + sm * 0.08 * r, mx + w, my - sm * 0.05 * r - sk * 0.1 * r); ink(c, 4.5)
    else:
        h = 0.05 * r + 0.26 * r * o
        def shape():
            c.move_to(mx - w, my); c.curve_to(mx - 0.4 * w, my - 0.04 * r, mx + 0.4 * w, my - 0.04 * r - sk * 0.04 * r, mx + w, my - sk * 0.05 * r)
            c.curve_to(mx + w, my + h * 1.15, mx - w, my + h * 1.15, mx - w, my); c.close_path()
        shape(); c.save(); c.clip_preserve(); c.set_source_rgb(0.2, 0.08, 0.1); c.fill()
        if rd < 0.5 and o > 0.25: c.rectangle(mx - w, my - 0.1 * r, 2 * w, 0.1 * r + 0.25 * h); c.set_source_rgb(1, 1, 1); c.fill()
        ellipse(None, c, mx, my + h, 0.6 * w, 0.35 * h); c.set_source_rgb(0.85, 0.4, 0.45); c.fill()
        c.restore(); shape(); ink(c, 4)

TOP = {"J": (0.6, 0.27, 0.6), "K": (0.47, 0.72, 0.36)}                      # Jade: plum tank, Kevin: green shirt

def figure(c, who, f, tilt, arms, legs, front_arm=None):
    """legs: None (hidden behind the desk) or (floor_y, step) in local units; head drawn last, rotated by tilt"""
    r = 100; y0 = 0.82 * r; th = 2.5 * r; bot = y0 + th; tw = 0.92 * r
    if legs:
        floor, step = legs
        for i in (-1, 1):
            sw = step * i * 0.35 * r
            hip = (i * 0.14 * r, bot - 6); foot = (i * 0.34 * r + sw, floor)
            c.move_to(*hip); c.line_to(*foot); ink(c, 6)
            c.move_to(foot[0] - (4 if i > 0 else 30), foot[1]); c.line_to(foot[0] + (30 if i > 0 else 4), foot[1]); ink(c, 6)
    c.move_to(-tw / 2, y0 + 0.2 * r); c.curve_to(-tw / 2, y0 - 0.02 * r, tw / 2, y0 - 0.02 * r, tw / 2, y0 + 0.2 * r)
    c.curve_to(tw * 0.52, y0 + th * 0.55, tw * 0.46, bot - 0.1 * r, tw * 0.44, bot); c.line_to(-tw * 0.44, bot)
    c.curve_to(-tw * 0.46, bot - 0.1 * r, -tw * 0.52, y0 + th * 0.55, -tw / 2, y0 + 0.2 * r); c.close_path()
    c.set_source_rgb(*TOP[who]); c.fill_preserve(); ink(c, 4)
    if who == "K":                                                             # collar + tie
        c.move_to(-0.08 * r, y0 + 0.12 * r); c.line_to(0.08 * r, y0 + 0.12 * r); c.line_to(0.1 * r, y0 + 1.1 * r); c.line_to(0, y0 + 1.25 * r); c.line_to(-0.1 * r, y0 + 1.1 * r); c.close_path()
        c.set_source_rgb(0.75, 0.2, 0.18); c.fill_preserve(); ink(c, 3.5)
    out = []
    for i, (tgt, kind) in zip((-1, 1), arms):
        sh = (i * tw * 0.44, y0 + 0.3 * r)
        e, h = ik(sh, (sh[0] + tgt[0], sh[1] + tgt[1]), 1.05 * r, 1.0 * r, -i if tgt[1] > -40 else i)
        out.append((sh, e, h, kind, i))
    def arm(sh, e, h, kind, i):
        c.move_to(*sh); c.curve_to(e[0], e[1], e[0], e[1], h[0], h[1]); ink(c, 5.5)
        ang = math.atan2(h[1] - e[1], h[0] - e[0])
        c.save(); c.translate(*h); c.rotate(ang)                               # little cartoon hand: palm + thumb
        c.move_to(0, -9); c.curve_to(18, -14, 26, -2, 22, 6); c.curve_to(16, 14, 2, 12, 0, 9); ink(c, 4.5)
        c.move_to(4, -9); c.line_to(10, -20); ink(c, 4)
        if kind == "point": c.move_to(22, 0); c.line_to(48, 0); ink(c, 4.5)
        c.restore()
        if kind == "up": c.move_to(h[0], h[1] - 8); c.line_to(h[0], h[1] - 42); ink(c, 4.5)
    for a in out:
        if a[4] != front_arm: arm(*a)
    c.save(); c.rotate(math.radians(tilt)); head(c, who, f); c.restore()
    for a in out:
        if a[4] == front_arm: arm(*a)

# ---------------------------------------------------------------- performance (reuses stick_ep's acting, re-scaled)
JX, JY, JQ = 335, 752, 0.92                 # Jade's head centre and scale (head radius 92 px)
KX, KY, KQ = 835, 650, 0.9; KFLOOR = 1390

def scene(t):
    z, cx, cy = camera(t); cw, ch = W / z, H / z
    x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
    M = np.array([[z, 0, -x0 * z], [0, z, -y0 * z]], np.float32)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    c.translate(-x0 * z, -y0 * z); c.scale(z, z)
    clock_hands(c, t)
    f, tilt, dy, arms, close = S.jade(t)
    c.save(); c.translate(JX, JY + dy); c.scale(JQ, JQ)
    sc = 100 / 125; arms = [((a[0] * sc, a[1] * sc), k) for a, k in arms]
    figure(c, "J", f, tilt, arms, None, front_arm=1 if close else None); c.restore()
    s.flush(); chars = np.ndarray((H, W, 4), np.uint8, s.get_data()).astype(np.float32).copy()
    s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s2); c.set_antialias(cairo.ANTIALIAS_BEST)
    c.translate(-x0 * z, -y0 * z); c.scale(z, z)
    if t - INTRO > 0.15:                                                     # Kevin stands in front of the desk area, full body
        f, tilt, dy, arms, x = S.kevin(t); x = KX + (x - S.KX)
        te = t - INTRO; walking = 0.2 < te < 0.8
        step = 0.6 * math.sin(te * 16) if walking else 0.0
        c.save(); c.translate(x, KY + dy); c.scale(KQ, KQ)
        sc = 100 / 125; arms = [((a[0] * sc, a[1] * sc), k) for a, k in arms]
        figure(c, "K", f, tilt, arms, ((KFLOOR - KY - dy) / KQ, step)); c.restore()
    s2.flush(); kev = np.ndarray((H, W, 4), np.uint8, s2.get_data()).astype(np.float32).copy()
    bg = cv2.warpAffine(BG, M, (W, H), flags=cv2.INTER_CUBIC).astype(np.float32)
    desk = cv2.warpAffine(DESK, M, (W, H), flags=cv2.INTER_CUBIC)
    img = bg * (1 - chars[..., 3:4] / 255) + chars[..., :3]                 # Jade, then the desk in front of her, then Kevin
    img = img * (1 - desk[..., 3:4] / 255) + desk[..., :3]
    img = img * (1 - kev[..., 3:4] / 255) + kev[..., :3]
    return img

def camera(t):
    T = [s["t0"] for s in E.SEGS]; En = [s["t1"] for s in E.SEGS]
    if t >= T[5] - 0.45: return 2.2 + 0.06 * ease(t, T[5] - 0.45, En[5] + 2), JX + 10, JY + 110
    if En[2] + 0.25 <= t < T[4] - 0.15: return 1.25 + 0.45 * ease(t, En[2] + 0.25, En[2] + 2.8), 420, 860
    if t >= En[4] + 0.05: return 1.8, 380, 840
    return 1.25, 575, 930

def frame(t):
    img = E.intro(t) if t < INTRO else scene(t)
    out = Image.fromarray(cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(out)
    if t < 3.0 or t >= INTRO:                                                # caption like the reference: POV + Part 1
        lines, cur = [], ""
        for word in E.HOOK.split():
            if d.textlength(cur + " " + word, font=F_CAP) > 900: lines.append(cur); cur = word
            else: cur = (cur + " " + word).strip()
        lines += [cur, "Part 1"]
        for k, ln in enumerate(lines):
            y = 150 + k * 54; tw = d.textlength(ln, font=F_CAP)
            d.rectangle([540 - tw / 2 - 12, y - 4, 540 + tw / 2 + 12, y + 48], fill=(255, 255, 255))
            d.text((540, y + 22), ln, font=F_CAP, fill=(0, 0, 0), anchor="mm")
    return out

if __name__ == "__main__":
    if "--sheet" in sys.argv:
        ts = [INTRO + 0.5, INTRO + 1.6, INTRO + 3.4, INTRO + 5.4, E.SEGS[3]["t0"] + 0.3, E.SEGS[4]["t0"] + 0.6, E.SEGS[4]["t1"] + 0.4, E.SEGS[5]["t0"] + 0.4]
        sheet = Image.new("RGB", (270 * len(ts), 480))
        for k, t in enumerate(ts): sheet.paste(frame(t).resize((270, 480)), (k * 270, 0))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1]); sys.exit()
    if "--still" in sys.argv:
        k = sys.argv.index("--still"); frame(float(sys.argv[k + 1])).save(sys.argv[k + 2]); sys.exit()
    out = sys.argv[1]; wav = out.replace(".mp4", ".wav"); import soundfile as sf; sf.write(wav, E.MIX, E.SR)
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", out], stdin=subprocess.PIPE)
    for fi in range(int(E.DUR * FPS)): pr.stdin.write(frame(fi / FPS).tobytes())
    pr.stdin.close(); pr.wait(); print("done", out, round(E.DUR, 2))
