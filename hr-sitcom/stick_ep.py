"""HR sitcom, stick-figure edition: big round heads with huge expressive eyes and thin stick limbs (our own Jade and
Kevin), drawn as smooth vectors (cairo) over the illustrated office, with the sitcom cold open, lip-sync from the
phonemes, blinks, side-eyes, eye rolls, deadpan lids, brows, gestures and camera moves. Audio/timing from hr_ep.py.
usage: SCR=<scratch with kokoro/> python stick_ep.py out.mp4 | --sheet png | --still t png"""
import math, os, subprocess, sys
import numpy as np, cv2, cairo
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import hr_ep as E
from layered import smooth

W, H, FPS = E.W, E.H, E.FPS; K = E.K; INTRO = E.INTRO
E.INTRO_SHOTS[:] = [("10_street.png", 0.0, 3.0, (330, 470, 1.0), (1180, 470, 1.08)),      # no illustrated Kevin in the cold open
                    ("11_building.png", 3.0, INTRO, (900, 470, 1.0), (920, 520, 1.18))]
INK = (0.09, 0.09, 0.11)

def ease(t, a, b): return smooth((t - a) / max(1e-3, b - a))
def mix(a, b, u): return a + (b - a) * u

# ---------------------------------------------------------------- drawing
def ellipse(cx, c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()

def ink(c, w):
    c.set_source_rgb(*INK); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()

def head(c, who, r, f):
    """drawn at the origin (head centre); f = face controls"""
    fx = f.get("face", 0) * 0.30 * r
    if who == "J":                                                       # bob, behind the head
        c.move_to(-1.06 * r, 0.62 * r)
        c.curve_to(-1.25 * r, -0.4 * r, -0.7 * r, -1.22 * r, 0.05 * r, -1.14 * r)
        c.curve_to(0.85 * r, -1.1 * r, 1.25 * r, -0.4 * r, 1.06 * r, 0.62 * r)
        c.curve_to(0.9 * r, 0.75 * r, 0.6 * r, 0.7 * r, 0.5 * r, 0.6 * r)
        c.line_to(-0.5 * r, 0.6 * r); c.curve_to(-0.6 * r, 0.7 * r, -0.9 * r, 0.75 * r, -1.06 * r, 0.62 * r); c.close_path()
        c.set_source_rgb(0.17, 0.11, 0.09); c.fill_preserve(); ink(c, 5)
    g = cairo.RadialGradient(-0.3 * r, -0.38 * r, 0.1 * r, 0, 0, 1.12 * r)
    g.add_color_stop_rgb(0, 0.95, 0.96, 0.98); g.add_color_stop_rgb(1, 0.74, 0.77, 0.83)
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source(g); c.fill_preserve(); ink(c, 5.5)
    if who == "J":                                                       # side-swept fringe + hoop
        a0, a1 = math.radians(196), math.radians(332)
        c.arc(0, 0, r + 1, a0, a1)
        c.curve_to(0.55 * r, -0.28 * r, -0.15 * r, -0.62 * r, r * math.cos(a0), r * math.sin(a0))
        c.close_path(); c.set_source_rgb(0.17, 0.11, 0.09); c.fill_preserve(); ink(c, 4.5)
        side = -1 if f.get("face", 0) > 0 else 1
        c.arc(side * 0.86 * r, 0.42 * r, 0.12 * r, 0, 2 * math.pi); c.set_source_rgb(0.86, 0.66, 0.22); c.set_line_width(5); c.stroke()
    else:                                                                # messy tuft
        pts = [(0.8, -0.62), (0.62, -1.12), (0.36, -0.86), (0.12, -1.2), (-0.14, -0.9), (-0.42, -1.12), (-0.62, -0.82), (-0.86, -0.55)]
        c.arc(0, 0, r + 1, math.radians(214), math.radians(322))
        for x, y in pts: c.line_to(x * r + 0.1 * fx, y * r)
        c.close_path(); c.set_source_rgb(0.33, 0.21, 0.14); c.fill_preserve(); ink(c, 4.5)
    # eyes
    look = f.get("look", (0, 0)); lid = max(f.get("lid", 0), f.get("blink", 0)); low = f.get("squint", 0)
    rx, ry = 0.27 * r, 0.335 * r; ey = -0.1 * r
    for i in (-1, 1):
        ex = fx + i * 0.272 * r
        ellipse(None, c, ex, ey, rx, ry); c.save(); c.clip_preserve()
        g = cairo.LinearGradient(0, ey - ry, 0, ey + ry); g.add_color_stop_rgb(0, 1, 1, 1); g.add_color_stop_rgb(1, 0.86, 0.88, 0.92)
        c.set_source(g); c.fill()
        px, py = ex + look[0] * 0.5 * rx, ey + look[1] * 0.55 * ry
        c.arc(px, py, 0.24 * rx, 0, 2 * math.pi); c.set_source_rgb(*INK); c.fill()
        c.arc(px + 0.08 * rx, py - 0.1 * ry, 0.07 * rx, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill()
        if lid > 0.01:
            y = ey - ry + 2 * ry * min(1, lid) + (2 if lid >= 0.98 else 0)
            c.rectangle(ex - rx - 2, ey - ry - 2, 2 * rx + 4, y - (ey - ry) + 2); c.set_source_rgb(0.79, 0.81, 0.86); c.fill()
            c.move_to(ex - rx, y + 0.08 * ry); c.curve_to(ex - 0.4 * rx, y - 0.06 * ry, ex + 0.4 * rx, y - 0.06 * ry, ex + rx, y + 0.08 * ry); ink(c, 4.5)
        if low > 0.01:
            y = ey + ry - 2 * ry * 0.45 * low
            c.rectangle(ex - rx - 2, y, 2 * rx + 4, ey + ry - y + 2); c.set_source_rgb(0.79, 0.81, 0.86); c.fill()
            c.move_to(ex - rx, y - 0.04 * ry); c.curve_to(ex - 0.4 * rx, y + 0.06 * ry, ex + 0.4 * rx, y + 0.06 * ry, ex + rx, y - 0.04 * ry); ink(c, 4)
        c.restore()
        ellipse(None, c, ex, ey, rx, ry); ink(c, 4.5)
        if who == "J":                                                   # lashes on the outer corner
            ox, oy = ex + i * rx * 0.92, ey - ry * 0.3
            for k in (0, 1):
                c.move_to(ox, oy + k * 0.18 * ry); c.line_to(ox + i * 0.22 * rx, oy - 0.2 * ry + k * 0.2 * ry); ink(c, 4)
        # brows: raise (both), browA/browB (one), sad (inner up), anger (inner down)
        rz = f.get("brow", 0) + (f.get("browR", 0) if i == 1 else 0)
        inner = (f.get("anger", 0) - f.get("sad", 0)) * 0.09 * r; by = ey - ry - 0.15 * r - rz * 0.12 * r
        x_in, x_out = ex - i * 0.12 * r, ex + i * 0.2 * r
        c.move_to(x_in, by + inner); c.curve_to(ex, by - 0.06 * r, ex + i * 0.12 * r, by - 0.05 * r, x_out, by + 0.02 * r - inner * 0.4)
        ink(c, 5.5 if who == "K" else 4.5)
    # mouth
    o = f.get("open", 0); wd = f.get("wide", 0); rd = f.get("round", 0); sm = f.get("smile", 0); sk = f.get("smirk", 0)
    mx, my = fx * 0.9, 0.5 * r; w = 0.22 * r * (1 + 0.45 * wd - 0.45 * rd)
    if o < 0.06:
        c.move_to(mx - w, my - sm * 0.06 * r); c.curve_to(mx - 0.3 * w, my + sm * 0.1 * r, mx + 0.3 * w, my + sm * 0.1 * r, mx + w, my - sm * 0.06 * r - sk * 0.12 * r)
        ink(c, 5)
    else:
        h = 0.05 * r + 0.32 * r * o
        def shape():
            c.move_to(mx - w, my); c.curve_to(mx - 0.4 * w, my - 0.05 * r, mx + 0.4 * w, my - 0.05 * r - sk * 0.05 * r, mx + w, my - sk * 0.06 * r)
            c.curve_to(mx + w * 0.95, my + h * 1.1, mx - w * 0.95, my + h * 1.1, mx - w, my); c.close_path()
        shape(); c.save(); c.clip_preserve(); c.set_source_rgb(0.25, 0.08, 0.11); c.fill()
        if rd < 0.5 and o > 0.25:
            c.rectangle(mx - w, my - 0.1 * r, 2 * w, 0.1 * r + 0.26 * h); c.set_source_rgb(1, 1, 1); c.fill()
        ellipse(None, c, mx, my + h * 0.95, 0.6 * w, 0.35 * h); c.set_source_rgb(0.86, 0.42, 0.48); c.fill()
        c.restore(); shape(); ink(c, 4.5)

def ik(sh, tgt, L1, L2, bend):
    dx, dy = tgt[0] - sh[0], tgt[1] - sh[1]; d = max(1e-3, min(math.hypot(dx, dy), L1 + L2 - 1))
    a = math.atan2(dy, dx); b = math.acos(max(-1, min(1, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))))
    e = (sh[0] + L1 * math.cos(a + bend * b), sh[1] + L1 * math.sin(a + bend * b))
    k = math.atan2(tgt[1] - e[1], tgt[0] - e[0]); return e, (e[0] + L2 * math.cos(k), e[1] + L2 * math.sin(k))

def body(c, who, hx, hy, r, arms, standing, floor=None, front_arm=None):
    top = hy + r * 0.98; tw = 0.6 * r; th = 1.45 * r; bot = top + 30 + th
    c.move_to(hx, hy + r * 0.9); c.line_to(hx, top + 34); ink(c, 6)                          # neck
    if standing:
        for i in (-1, 1):
            c.move_to(hx + i * 0.14 * r, bot - 8); c.curve_to(hx + i * 0.2 * r, bot + 0.4 * (floor - bot), hx + i * 0.22 * r, floor - 120, hx + i * 0.26 * r, floor - 10); ink(c, 7)
            ellipse(None, c, hx + i * 0.26 * r + i * 14, floor, 30, 13); c.set_source_rgb(*INK); c.fill()
    y0 = top + 26
    c.move_to(hx - tw / 2, y0 + 10); c.curve_to(hx - tw / 2, y0 - 4, hx + tw / 2, y0 - 4, hx + tw / 2, y0 + 10)
    c.line_to(hx + tw * 0.42, bot); c.line_to(hx - tw * 0.42, bot); c.close_path()
    col = (0.36, 0.22, 0.18) if who == "J" else (0.93, 0.92, 0.95)
    c.set_source_rgb(*col); c.fill_preserve(); ink(c, 4.5)
    if who == "J":                                                         # white tee + lanyard
        c.move_to(hx - 0.14 * r, y0 + 2); c.line_to(hx + 0.14 * r, y0 + 2); c.line_to(hx, y0 + 0.5 * r); c.close_path()
        c.set_source_rgb(0.97, 0.96, 0.94); c.fill_preserve(); ink(c, 3.5)
    else:                                                                  # tie
        c.move_to(hx - 0.07 * r, y0 + 4); c.line_to(hx + 0.07 * r, y0 + 4); c.line_to(hx + 0.09 * r, y0 + 0.95 * r)
        c.line_to(hx, y0 + 1.08 * r); c.line_to(hx - 0.09 * r, y0 + 0.95 * r); c.close_path()
        c.set_source_rgb(0.12, 0.16, 0.3); c.fill_preserve(); ink(c, 3.5)
    out = []
    for i, (tgt, kind) in zip((-1, 1), arms):
        sh = (hx + i * tw * 0.47, y0 + 16)
        e, h = ik(sh, (sh[0] + tgt[0], sh[1] + tgt[1]), 0.95 * r, 0.9 * r, -i if tgt[1] > -40 else i)
        out.append((sh, e, h, kind, i))
    def draw_arm(sh, e, h, kind, i):
        c.move_to(*sh); c.curve_to(e[0], e[1], e[0], e[1], h[0], h[1]); ink(c, 6.5)
        ang = math.atan2(h[1] - e[1], h[0] - e[0])
        if kind == "point": c.move_to(*h); c.line_to(h[0] + 32 * math.cos(ang), h[1] + 32 * math.sin(ang)); ink(c, 5)
        if kind == "up": c.move_to(*h); c.line_to(h[0], h[1] - 34); ink(c, 5)
        c.arc(h[0], h[1], 0.1 * r, 0, 2 * math.pi); c.set_source_rgb(0.86, 0.88, 0.92); c.fill_preserve(); ink(c, 4)
    for a in out:
        if a[4] != front_arm: draw_arm(*a[:4], a[4])
    return [a for a in out if a[4] == front_arm], draw_arm

# ---------------------------------------------------------------- performance
JX, JY, JR = 300, 700, 178                    # Jade in the chair (video px, wide shot)
KX, KY, KR = 868, 560, 166; FLOOR = 1560       # Kevin behind the desk on the right

def jade(t):
    T = [s["t0"] for s in E.SEGS]; En = [s["t1"] for s in E.SEGS]
    c, acc = E.face("J", t); c = dict(c); tilt = 2.2 * acc * (1 if int(t * 1.4) % 2 else -1) + 0.8 * math.sin(t * 0.7); dy = 4 * acc
    typing = t < En[2] + 0.25
    turn = ease(t, En[2] + 0.25, En[2] + 1.3)
    c["face"] = 0.5; c["look"] = (mix(0.35, 0.85, turn), mix(0.75, -0.05, turn)); c["lid"] = mix(0.5, 0.56, turn)
    if T[3] - 0.3 <= t <= En[3] + 0.6: c["browR"] = 1.3 * ease(t, T[3] - 0.3, T[3] + 0.1)
    roll = ease(t, En[4] + 0.05, En[4] + 0.35)
    if t >= En[4] + 0.05:
        c["look"] = (0.15, -1.15); c["lid"] = 0.22; c["brow"] = 0.8 * roll; tilt -= 5 * roll; c["blink"] = 0
    close = t >= T[5] - 0.45
    if close:
        c["face"] = 0.0; c["look"] = (0.0, 0.02); c["lid"] = 0.45 if t < En[5] + 0.6 else 0.45 + 0.5 * ease(t, En[5] + 0.6, En[5] + 0.8) * (1 - ease(t, En[5] + 0.9, En[5] + 1.1))
        c["browR"] = 0.8; c["smirk"] = 0.8 * ease(t, En[5] + 0.1, En[5] + 0.4)
        arms = [((60, 150), None), ((-69, -78), None)]
    elif typing:
        w = lambda k: 5 * math.sin(t * 16 + k)
        arms = [((150, 230 + w(0)), None), ((90, 225 + w(2)), None)]
    else:
        arms = [((110, 235), None), ((40, 238), None)]
    c["smile"] = c.get("smile", 0) - 0.15
    return c, tilt, dy, arms, close

def kevin(t):
    T = [s["t0"] for s in E.SEGS]; En = [s["t1"] for s in E.SEGS]
    c, acc = E.face("K", t); c = dict(c); tilt = 3.2 * acc * (1 if int(t * 1.6) % 2 else -1) + 0.6 * math.sin(t * 1.1); dy = 6 * acc
    c["face"] = -0.55; c["look"] = (-0.85, 0.05); c["sad"] = 0.7; c["brow"] = 0.3
    te = t - INTRO; x = KX + 420 * (1 - smooth((te - 0.3) / 0.42)) - 25 * math.sin(min(1, max(0, (te - 0.72) / 0.22)) * math.pi) * (te > 0.72)
    w = lambda f, k: math.sin(t * f + k)
    if T[0] - 0.5 <= t <= En[0] + 0.15:                                    # bursts in, arms flailing
        arms = [((-90 + 25 * w(13, 0), -150 + 20 * w(11, 1)), None), ((95 + 25 * w(12, 2), -150 + 20 * w(9, 3)), None)]; c["brow"] = 0.8
    elif T[2] - 0.1 <= t <= T[2] + 1.0:                                     # "It's Brenda!" points back out the door
        arms = [((-30, 230), None), ((200, -60), "point")]; c["look"] = (0.6, 0.0) if t < T[2] + 0.45 else (-0.85, 0.05)
    elif T[2] + 1.0 < t <= En[2] + 0.2:
        arms = [((-100, 70 + 15 * w(6, 0)), None), ((100, 70 + 15 * w(6.5, 1)), None)]
    elif T[4] + 0.2 <= t <= En[4] + 0.4:                                    # "with intent": deadly serious finger
        arms = [((-30, 230), None), ((10, -95), "up")]; c["sad"] = 0; c["anger"] = 1.0; c["brow"] = 0; c["lid"] = 0.32
    else:                                                                  # hands on hips, waiting
        arms = [((-70, 150), None), ((70, 150), None)]
    if t > En[4] + 0.4: c["sad"] = 0.2; c["smile"] = 0.35
    return c, tilt, dy, arms, x

# ---------------------------------------------------------------- frame
def camera(t):
    T = [s["t0"] for s in E.SEGS]; En = [s["t1"] for s in E.SEGS]
    if t >= T[5] - 0.45: return 1.85 + 0.06 * ease(t, T[5] - 0.45, En[5] + 2), JX + 20, JY + 90
    if En[2] + 0.25 <= t < T[4] - 0.15: return 1.15 + 0.45 * ease(t, En[2] + 0.25, En[2] + 2.8), 400, 820
    if t >= En[4] + 0.05: return 1.65, 360, 800
    return 1.08, 585, 990

def scene(t):
    z, cx, cy = camera(t); cw, ch = W / z, H / z
    x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
    M = np.array([[z, 0, -x0 * z], [0, z, -y0 * z]], np.float32)
    plate = cv2.warpAffine(E.PLATE, M, (W, H), flags=cv2.INTER_CUBIC).astype(np.float32)
    desk = cv2.warpAffine(E.DESK[..., 0], M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    c.translate(-x0 * z, -y0 * z); c.scale(z, z)
    # Kevin (behind the desk)
    if t - INTRO > 0.15:
        f, tilt, dy, arms, x = kevin(t)
        q = KR / 125; c.save(); c.translate(x, KY + dy); c.scale(q, q)
        body(c, "K", 0, 0, 125, arms, True, (FLOOR - KY - dy) / q)
        c.rotate(math.radians(tilt)); head(c, "K", 125, f); c.restore()
    f, tilt, dy, arms, close = jade(t)
    q = JR / 125; c.save(); c.translate(JX, JY + dy); c.scale(q, q)
    front, draw_arm = body(c, "J", 0, 0, 125, arms, False, front_arm=1 if close else None)
    c.save(); c.rotate(math.radians(tilt)); head(c, "J", 125, f); c.restore()
    for a in front: draw_arm(*a[:4], a[4])                                   # whisper hand in front of the face
    c.restore()
    s.flush(); px = np.ndarray((H, W, 4), np.uint8, s.get_data()).astype(np.float32)
    a = px[..., 3:4] / 255; img = plate * (1 - a) + px[..., :3]
    img = img * (1 - desk) + plate * desk
    return img

def frame(t):
    img = E.intro(t) if t < INTRO else scene(t)
    out = Image.fromarray(cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(out)
    if t < 3.0 or t >= INTRO:
        lines, cur = [], ""
        for word in E.HOOK.split():
            if d.textlength(cur + " " + word, font=E.F_CAP) > 880: lines.append(cur); cur = word
            else: cur = (cur + " " + word).strip()
        lines.append(cur)
        for k, ln in enumerate(lines):
            y = 130 + k * 60; tw = d.textlength(ln, font=E.F_CAP)
            d.rounded_rectangle([540 - tw / 2 - 16, y - 6, 540 + tw / 2 + 16, y + 54], 10, fill=(255, 255, 255))
            d.text((540, y + 24), ln, font=E.F_CAP, fill=(0, 0, 0), anchor="mm")
    i, s = E.seg_at(t)
    if s:
        words = s["text"].split(); n = math.ceil(len(words) / 3); k = min(n - 1, int((t - s["t0"]) / max(0.01, s["t1"] - s["t0"]) * n))
        d.text((540, 1560), "  ".join(words[k * 3:(k + 1) * 3]).upper(), font=E.F_SUB, fill=(255, 222, 120) if s["who"] == "J" else (255, 255, 255),
               anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    return out

if __name__ == "__main__":
    if "--sheet" in sys.argv:
        ts = [INTRO + 0.6, INTRO + 1.6, INTRO + 3.4, INTRO + 5.4, E.SEGS[3]["t0"] + 0.3, E.SEGS[4]["t0"] + 0.6, E.SEGS[4]["t1"] + 0.4, E.SEGS[5]["t0"] + 0.4]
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
