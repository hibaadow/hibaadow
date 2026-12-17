"""Boutique skit ep1: "The Little Bag" (long cut). Original chibi characters, soft-shaded 2.5D look, word-pop captions.
usage: SCR=<scratch> python3 boutique1.py out.mp4 [--sheet sheet.png]
"""
import math, os, sys, subprocess
import numpy as np, cairo, cv2, soundfile as sf

W, H, FPS = 1080, 1920, 30
SCR = os.environ.get("SCR", "/tmp")
SR = 24000

# ------------------------------------------------------------------ script
# (speaker, spoken text, caption, shot, girl_expr, sa_expr, pause_after)
G, S = "G", "S"
LINES = [
    (G, "Hi. I'll take this one. Wrap it. I don't carry things.", "HI. I'LL TAKE THIS ONE. WRAP IT. I DON'T *CARRY THINGS.", "wide", "snob", "unbothered", 0.3, "place"),
    (S, "Of course. Will that be all, or are you still looking down on people?", "OF COURSE. WILL THAT BE ALL, OR ARE YOU STILL *LOOKING DOWN ON PEOPLE?", "closeS", "snob", "unbothered", 0.25, ""),
    (G, "Excuse me?", "*EXCUSE ME?", "closeG", "shock", "unbothered", 0.2, ""),
    (S, "Sorry. Looking around.", "SORRY. *LOOKING AROUND.", "closeS", "shock", "smug", 0.3, ""),
    (G, "Do you know how much I spend here?", "DO YOU KNOW HOW MUCH I *SPEND HERE?", "closeG", "snob", "unbothered", 0.2, ""),
    (S, "Not enough for me to remember your name.", "NOT ENOUGH FOR ME TO *REMEMBER YOUR NAME.", "closeS", "snob", "unbothered", 0.1, ""),
    (None, "", "", "crashG", "shock", "unbothered", 1.2, "cut"),
    (G, "Sweetie. I could buy this entire store.", "SWEETIE. I COULD BUY THIS *ENTIRE STORE.", "closeG", "snob", "unbothered", 0.2, ""),
    (S, "And still not afford manners.", "AND STILL NOT AFFORD *MANNERS.", "closeS", "snob", "smug", 0.3, ""),
    (G, "I want the one in the window.", "I WANT THE ONE IN THE *WINDOW.", "two", "snob", "unbothered", 0.2, ""),
    (S, "That one's sold.", "THAT ONE'S *SOLD.", "closeS", "snob", "unbothered", 0.2, ""),
    (G, "To who?", "TO *WHO?", "closeG", "squint", "unbothered", 0.2, ""),
    (S, "Someone who said please.", "SOMEONE WHO SAID *PLEASE.", "closeS", "squint", "smug", 0.1, ""),
    (None, "", "", "crashG", "shock", "smug", 1.2, "cut"),
    (G, "Please.", "*...PLEASE.", "closeG", "squint", "unbothered", 0.3, ""),
    (S, "Still sold.", "STILL *SOLD.", "closeS", "squint", "smug", 0.35, ""),
    (G, "Fine. Charge everything on that shelf. Every colour.", "FINE. CHARGE EVERYTHING ON THAT SHELF. *EVERY COLOUR.", "closeG", "snob", "unbothered", 0.2, ""),
    (S, "That's sixty two thousand euro.", "THAT'S *€62,000|sixty,two,thousand,euro", "closeS", "snob", "unbothered", 0.3, ""),
    (G, "Cute. Have it delivered. I don't carry things.", "CUTE. HAVE IT DELIVERED. I DON'T *CARRY THINGS.", "closeG", "snob", "unbothered", 0.4, "home,shades"),
    (None, "", "", "walk", "snob", "unbothered", 1.9, "walk"),
    (S, "Sixty two grand, and she still couldn't buy a personality.", "€62K|sixty,two,grand AND SHE STILL COULDN'T BUY A *PERSONALITY.", "closeS", "snob", "smug", 0.3, ""),
    (G, "I heard that.", "I *HEARD THAT.", "wide", "snob", "smug", 0.3, "peek"),
    (S, "You were meant to.", "YOU WERE *MEANT TO.", "closeS", "snob", "smug", 1.3, ""),
]
VOICE = {G: ("af_nicole", 0.95), S: ("af_bella", 1.0)}

# ------------------------------------------------------------------ audio
def build_audio():
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(SCR, "kokoro/kokoro-v1.0.onnx"), os.path.join(SCR, "kokoro/voices-v1.0.bin"))
    t = 0.5; events = []; tracks = {G: [], S: []}
    for i, (sp, say, cap, shot, ge, se, pause, _tg) in enumerate(LINES):
        if sp:
            v, spd = VOICE[sp]
            a, sr = k.create(say, voice=v, speed=spd, lang="en-us")
            a = np.asarray(a, np.float32)
            nz = np.where(np.abs(a) > 0.01)[0]
            a = a[max(0, nz[0] - 600): nz[-1] + 1200]
            d = len(a) / SR
            tracks[sp].append((t, a))
        else:
            d = 0.0
        events.append(dict(i=i, sp=sp, t0=t, t1=t + d, end=t + d + pause))
        t += d + pause
    total = t + 0.3
    n = int(total * SR)
    voice = {sp: np.zeros(n, np.float32) for sp in (G, S)}
    for sp, lst in tracks.items():
        for t0, a in lst:
            s0 = int(t0 * SR); voice[sp][s0:s0 + len(a)] += a[: n - s0]
    return events, total, voice

def music(total, events):
    """soft lounge pad + light pluck; cuts out for the price beat, back from line 4"""
    n = int(total * SR); tt = np.arange(n) / SR; out = np.zeros(n, np.float32)
    chords = [[57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65], [52, 55, 59, 62]]  # Am7 Fmaj7 G7 Em7
    f = lambda m: 440 * 2 ** ((m - 69) / 12)
    bar = 2.4
    for bi in range(int(total / bar) + 1):
        ch = chords[bi % 4]; s0 = int(bi * bar * SR); s1 = min(n, int((bi + 1) * bar * SR))
        if s0 >= n: break
        seg = tt[s0:s1] - bi * bar
        env = np.minimum(1, seg / 0.3) * np.minimum(1, (bar - seg) / 0.3)
        for m in ch:
            out[s0:s1] += 0.035 * env * (np.sin(2 * np.pi * f(m) * seg) + 0.3 * np.sin(2 * np.pi * f(m) * 2 * seg))
        for k_ in range(4):  # plucks
            ps = s0 + int(k_ * bar / 4 * SR); m = ch[(k_ * 2 + bi) % 4] + 12
            L = min(n - ps, int(0.5 * SR))
            if L <= 0: continue
            st = np.arange(L) / SR
            out[ps:ps + L] += 0.03 * np.exp(-st * 7) * np.sin(2 * np.pi * f(m) * st)
    # bass
    for bi in range(int(total / bar) + 1):
        s0 = int(bi * bar * SR); s1 = min(n, s0 + int(bar * SR))
        if s0 >= n: break
        seg = tt[s0:s1] - bi * bar; root = chords[bi % 4][0] - 24
        out[s0:s1] += 0.05 * np.exp(-seg * 1.5) * np.sin(2 * np.pi * f(root) * seg)
    # gain curve: cut at price beat
    g = np.ones(n, np.float32)
    for j, e in enumerate(events):
        if "cut" not in LINES[e["i"]][7]: continue
        a, b = int((e["t0"] - 0.05) * SR), int((events[j + 1]["t0"] + 0.5) * SR)
        g[a:b] = 0.0
        r = int(1.2 * SR); g[b:b + r] = np.linspace(0, 1, len(g[b:b + r]))
    return out * g

def envelope(x):
    hop = SR // FPS; nfr = len(x) // hop + 1
    e = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-9) for i in range(nfr)])
    e = np.clip(e / 0.09, 0, 1) ** 0.8
    return np.convolve(e, [0.25, 0.5, 0.25], "same")

# ------------------------------------------------------------------ helpers
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u
def mix(c1, c2, u): return tuple(lerp(a, b, u) for a, b in zip(c1, c2))
def shade(col, k): return tuple(min(1, max(0, v * k)) for v in col)

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def ball_grad(cx, cy, r, base, hi=1.22, lo=0.72):
    g = cairo.RadialGradient(cx - r * 0.35, cy - r * 0.45, r * 0.05, cx, cy, r * 1.15)
    g.add_color_stop_rgb(0, *shade(base, hi)); g.add_color_stop_rgb(0.55, *base); g.add_color_stop_rgb(1, *shade(base, lo))
    return g

def lin_grad(x0, y0, x1, y1, base, hi=1.15, lo=0.75):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    g.add_color_stop_rgb(0, *shade(base, hi)); g.add_color_stop_rgb(0.5, *base); g.add_color_stop_rgb(1, *shade(base, lo))
    return g

def circle(c, x, y, r): c.new_sub_path(); c.arc(x, y, r, 0, 2 * math.pi)

# ------------------------------------------------------------------ characters
SKIN_G = (0.62, 0.40, 0.27)
SKIN_S = (0.96, 0.80, 0.68)
GIRL = dict(pretty=True, skin=(0.98, 0.86, 0.77), hair=(0.88, 0.74, 0.47), top=(0.74, 0.57, 0.38), legs=(0.08, 0.08, 0.09), shoe=(0.04, 0.04, 0.04), kind="sleek")
SA = dict(skin=(0.50, 0.31, 0.20), hair=(0.08, 0.07, 0.08), top=(0.10, 0.10, 0.12), legs=(0.10, 0.10, 0.12), shoe=(0.05, 0.05, 0.05), kind="bob")
BAG = (0.80, 0.72, 0.93)

HEAD_Y, HR = -370, 135
HANDS = {
    "down": ((-88, -120), (88, -120)),
    "hold": ((-88, -120), (108, -232)),
    "place": ((-88, -120), (205, -210)),
    "chest": ((-40, -200), (40, -200)),
    "walk": ((-80, -125), (80, -125)),
    "shoulder": ((-88, -120), (58, -262)),
}

def draw_bag(c, x, y, s=1.0):
    """bag hanging from handle top at (x,y)"""
    c.save(); c.translate(x, y); c.scale(s, s)
    c.new_sub_path(); c.arc(0, 18, 22, math.pi, 2 * math.pi); c.set_source_rgb(0.86, 0.7, 0.35); c.set_line_width(5); c.stroke()
    rrect(c, -38, 16, 76, 58, 14); c.set_source(lin_grad(0, 16, 0, 74, BAG)); c.fill()
    c.move_to(-38, 36); c.curve_to(-10, 52, 10, 52, 38, 36); c.set_source_rgba(*shade(BAG, 0.8), 1); c.set_line_width(3); c.stroke()
    circle(c, 0, 46, 6); c.set_source_rgb(0.9, 0.75, 0.38); c.fill()
    c.restore()

def draw_char(c, P, x, y, s, st, bag_in_hand=False):
    c.save(); c.translate(x, y + st.get("bob", 0)); c.scale(s, s)
    look = st.get("look", 0.0)
    # floor shadow
    c.save(); c.scale(1, 0.22); circle(c, 0, 0, 120); c.restore()
    c.set_source_rgba(0, 0, 0, 0.18); c.fill()
    # legs
    for sx in (-1, 1):
        lift = st.get("step", 0) * sx
        rrect(c, sx * 34 - 20, -100 - max(0, lift) * 14, 40, 92, 18); c.set_source(lin_grad(sx * 34 - 20, 0, sx * 34 + 20, 0, P["legs"])); c.fill()
        c.save(); c.translate(sx * 34 + 4 * sx, -8 - max(0, lift) * 14); c.scale(1, 0.55); circle(c, 0, 0, 30); c.restore()
        c.set_source(ball_grad(sx * 38, -12, 30, P["shoe"])); c.fill()
    # hands
    lh, rh = st.get("hands", HANDS["down"])
    def arm(sx, hand):
        sh = (sx * 62, -228)
        c.move_to(*sh); c.line_to(*hand); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(38)
        c.set_source_rgb(*shade(P["top"], 0.9)); c.stroke()
        circle(c, hand[0], hand[1], 22); c.set_source(ball_grad(hand[0], hand[1], 22, P["skin"])); c.fill()
    if P["kind"] == "sleek":  # long straight back hair, behind the body
        c.save(); c.translate(0, HEAD_Y); c.rotate(st.get("tilt", 0))
        c.move_to(-152, -20); c.curve_to(-165, -175, 165, -175, 152, -20); c.line_to(168, 215); c.curve_to(90, 235, -90, 235, -168, 215); c.close_path()
        c.set_source(lin_grad(-165, 0, 165, 0, P["hair"], 2.6, 0.8)); c.fill(); c.restore()
    # torso
    c.move_to(-58, -245); c.curve_to(-92, -200, -96, -120, -90, -88); c.line_to(90, -88); c.curve_to(96, -120, 92, -200, 58, -245); c.close_path()
    c.set_source(lin_grad(-95, 0, 95, 0, P["top"], 1.1, 0.8)); c.fill()
    if P["kind"] == "puff":  # knit ribs at hem
        for i in range(-80, 90, 16):
            c.move_to(i, -100); c.line_to(i, -88); c.set_source_rgba(*shade(P["top"], 0.8), 1); c.set_line_width(3); c.stroke()
    elif P["kind"] == "sleek":  # leather jacket, white tee, gold chain
        c.move_to(-42, -245); c.line_to(0, -150); c.line_to(42, -245); c.set_source_rgb(0.97, 0.97, 0.96); c.fill()
        for sx in (-1, 1):
            c.move_to(sx * 42, -245); c.line_to(sx * 8, -150); c.line_to(sx * 50, -175); c.line_to(sx * 66, -238); c.close_path()
            c.set_source_rgb(*shade(P["top"], 0.82)); c.fill()
            c.move_to(sx * 70, -150); c.line_to(sx * 70, -100); c.set_source_rgba(1, 1, 1, 0.18); c.set_line_width(4); c.stroke()
        c.new_sub_path(); c.arc(0, -232, 30, 0.15 * math.pi, 0.85 * math.pi); c.set_source_rgb(0.9, 0.74, 0.32); c.set_line_width(5); c.stroke()
    else:  # blazer lapels + gold badge
        c.move_to(-30, -245); c.line_to(0, -170); c.line_to(30, -245); c.set_source_rgb(0.95, 0.94, 0.92); c.fill()
        c.move_to(-30, -245); c.line_to(0, -170); c.line_to(30, -245); c.set_source_rgba(0, 0, 0, 0.5); c.set_line_width(3); c.stroke()
        rrect(c, 32, -200, 34, 12, 3); c.set_source_rgb(0.86, 0.7, 0.35); c.fill()
    arm(-1, lh); arm(1, rh)
    if bag_in_hand: draw_bag(c, rh[0], rh[1] - 4, 0.95)
    # neck shadow
    c.save(); c.scale(1, 0.4); circle(c, 0, -250 / 0.4, 55); c.restore(); c.set_source_rgba(0, 0, 0, 0.18); c.fill()
    # head
    c.save(); c.translate(0, HEAD_Y); c.rotate(st.get("tilt", 0))
    hx = look * 14
    if P["kind"] == "bob":  # back hair
        c.move_to(-160, -10); c.curve_to(-170, -170, 170, -170, 160, -10); c.line_to(158, 95); c.line_to(-158, 95); c.close_path()
        c.set_source(lin_grad(-160, 0, 160, 0, P["hair"], 1.8, 0.8)); c.fill()
    circle(c, 0, 0, HR); c.set_source(ball_grad(0, 0, HR, P["skin"])); c.fill()
    # ears/earrings
    for sx in (-1, 1):
        circle(c, sx * 128, 18, 20); c.set_source(ball_grad(sx * 128, 18, 20, P["skin"])); c.fill()
        if P["kind"] in ("puff", "sleek"):
            c.new_sub_path(); c.arc(sx * 130, 62, 24, 0, 2 * math.pi); c.set_source_rgb(0.9, 0.74, 0.32); c.set_line_width(6); c.stroke()
        else:
            circle(c, sx * 130, 44, 8); c.set_source(ball_grad(sx * 130, 44, 8, (0.95, 0.93, 0.9))); c.fill()
    draw_face(c, P, st, hx)
    # front hair
    if P["kind"] == "sleek":
        c.save(); circle(c, 0, 0, HR + 2); c.clip()
        for sx in (-1, 1):
            c.move_to(0, -200); c.line_to(0, -134); c.curve_to(sx * 40, -110, sx * 105, -80, sx * 118, 40); c.line_to(sx * 160, 40); c.line_to(sx * 160, -200); c.close_path()
            c.set_source(lin_grad(-130, -150, 130, 0, P["hair"], 2.8, 0.9)); c.fill()
        c.restore()
        for sx in (-1, 1):
            for off in (0, 24):
                c.move_to(sx * (14 + off), -128 + off * 0.3); c.curve_to(sx * (55 + off), -104, sx * (92 + off * 0.4), -62, sx * (100 + off * 0.2), 20)
                c.set_source_rgba(*shade(P["hair"], 1.35), 0.55); c.set_line_width(5); c.stroke()
        c.move_to(0, -134); c.line_to(0, -120); c.set_source_rgba(1, 1, 1, 0.12); c.set_line_width(3); c.stroke()
        sh = st.get("shades", 0.0); sy = lerp(-100, 8, sh)
        for sx in (-1, 1):
            rrect(c, hx + sx * 50 - 38, sy - 24, 76, 50, 20); c.set_source(lin_grad(0, sy - 24, 0, sy + 26, (0.10, 0.09, 0.1), 1.6, 0.7)); c.fill()
            c.move_to(hx + sx * 50 - 22, sy - 12); c.line_to(hx + sx * 50 - 8, sy - 18); c.set_source_rgba(1, 1, 1, 0.5); c.set_line_width(5); c.stroke()
        c.move_to(hx - 12, sy - 8); c.line_to(hx + 12, sy - 8); c.set_source_rgb(0.1, 0.09, 0.1); c.set_line_width(7); c.stroke()
    elif P["kind"] == "puff":
        c.save(); circle(c, 0, 0, HR + 2); c.clip()
        c.move_to(-150, -40)
        for i in range(9):
            x0 = -150 + i * 33.3; c.curve_to(x0 + 6, -10 - (i % 2) * 8, x0 + 28, -10 - (i % 2) * 8, x0 + 33.3, -40 - (i % 3) * 6)
        c.line_to(150, -200); c.line_to(-150, -200); c.close_path()
        c.set_source(ball_grad(0, -60, 150, P["hair"], 2.0, 0.7)); c.fill(); c.restore()
        for i in range(13):  # curly outline
            a = math.pi + i * math.pi / 12; r = 20 + (i % 3) * 4
            circle(c, math.cos(a) * (HR - 6), math.sin(a) * (HR - 6) - 4, r)
        c.set_source(ball_grad(0, -80, 150, P["hair"], 2.0, 0.7)); c.fill()
        # puff bun
        for i in range(12):
            a = i * math.pi / 6; circle(c, math.cos(a) * 52, -205 + math.sin(a) * 44, 34)
        circle(c, 0, -205, 60); c.set_source(ball_grad(-10, -215, 90, P["hair"], 2.2, 0.7)); c.fill()
    else:
        c.save(); circle(c, 0, 0, HR + 2); c.clip()
        c.move_to(-150, -48); c.curve_to(-60, -40, 60, -40, 150, -48); c.line_to(150, -200); c.line_to(-150, -200); c.close_path()
        c.set_source(lin_grad(-120, -150, 120, -40, P["hair"], 2.4, 0.9)); c.fill(); c.restore()
        c.new_sub_path(); c.arc(0, 0, HR + 6, math.pi * 1.05, math.pi * 1.95); c.set_source_rgb(*P["hair"]); c.set_line_width(14); c.stroke()
    c.restore(); c.restore()

def draw_face(c, P, st, hx):
    ex = st.get("expr", "happy"); amp = st.get("talk", 0.0); blink = st.get("blink", 0.0)
    ink = (0.08, 0.06, 0.06)
    # blush
    pretty = P.get("pretty")
    for sx in (-1, 1):
        if pretty:
            circle(c, hx + sx * 74, 40, 21); c.set_source_rgba(1.0, 0.52, 0.6, 0.30); c.fill()
            c.save(); c.translate(hx + sx * 46 + st.get("look", 0) * 6, -2); c.scale(28, 17); circle(c, 0, 0, 1); c.restore()
            c.set_source_rgba(0.72, 0.48, 0.52, 0.35); c.fill()
        else:
            circle(c, hx + sx * 72, 42, 24); c.set_source_rgba(0.95, 0.45, 0.45, 0.22); c.fill()
    if pretty: circle(c, hx + 44, 50, 3.2); c.set_source_rgba(0.35, 0.22, 0.18, 0.8); c.fill()
    # eyes
    ew, eh = {"shock": (18, 27), "squint": (15, 7), "deadpan": (15, 13), "snob": (15, 13), "unbothered": (15, 14)}.get(ex, (14, 20))
    eh = max(1.5, eh * (1 - blink))
    for sx in (-1, 1):
        ox = hx + sx * 46 + st.get("look", 0) * 6
        if ex == "smug" and sx == 1 and blink < 0.5:
            c.move_to(ox - 16, 8); c.curve_to(ox - 6, -6, ox + 6, -6, ox + 16, 8); c.set_source_rgb(*ink); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke(); continue
        if ex == "polite" and blink < 0.5:  # happy closed eyes
            c.move_to(ox - 15, 12); c.curve_to(ox - 6, -2, ox + 6, -2, ox + 15, 12); c.set_source_rgb(*ink); c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke(); continue
        c.save(); c.translate(ox, 10); c.scale(ew, eh); circle(c, 0, 0, 1); c.restore(); c.set_source_rgb(*ink); c.fill()
        if eh > 6: circle(c, ox - ew * 0.3, 10 - eh * 0.35, ew * 0.3); c.set_source_rgba(1, 1, 1, 0.9); c.fill()
        if ex in ("deadpan", "snob", "unbothered"):  # heavy lids
            c.rectangle(ox - 22, -20, 44, 26); c.set_source(ball_grad(0, 0, HR, P["skin"])); c.fill()
            c.move_to(ox - 20, 5); c.line_to(ox + 20, 5); c.set_source_rgb(*ink); c.set_line_width(5); c.stroke()
        if pretty:  # lashes on the outer corner
            ly = 5 if ex in ("deadpan", "snob", "unbothered") else 10 - eh * 0.8
            for j in range(3):
                x0 = ox + sx * (8 + j * 7); c.move_to(x0, ly + j * 2); c.line_to(x0 + sx * (8 + j * 2), ly - 10 + j * 3)
                c.set_source_rgb(*ink); c.set_line_width(4); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    # brows
    c.set_source_rgb(*shade(P["hair"], 0.55 if pretty else 1.0)); c.set_line_width(7 if pretty else 10); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for sx in (-1, 1):
        bx = hx + sx * 46
        if ex == "shock": c.move_to(bx - 20, -50); c.curve_to(bx - 8, -64, bx + 8, -64, bx + 20, -50)
        elif ex == "squint": c.move_to(bx - 20, -32 - (sx > 0) * 18); c.line_to(bx + 20, -32 + (sx < 0) * 0 - (sx > 0) * 22 + (sx < 0) * 8)
        elif ex in ("deadpan", "unbothered"): c.move_to(bx - 20, -30); c.line_to(bx + 20, -30)
        elif ex == "snob": c.move_to(bx - 20, -34 - (sx > 0) * 22); c.line_to(bx + 20, -40 - (sx > 0) * 14)
        elif ex == "smug": c.move_to(bx - 20, -36 + sx * 6); c.line_to(bx + 20, -36 - sx * 6 if sx > 0 else -42)
        else: c.move_to(bx - 20, -36); c.curve_to(bx - 8, -46, bx + 8, -46, bx + 20, -38)
        c.stroke()
    # mouth
    mx, my = hx, 62
    if amp > 0.06:
        w = 18 + 8 * amp; h = 5 + 19 * amp
        c.save(); c.translate(mx, my + h * 0.3); c.scale(w, h); circle(c, 0, 0, 1); c.restore()
        c.set_source_rgb(0.42, 0.10, 0.12); c.fill_preserve(); c.set_source_rgb(*((0.86, 0.36, 0.47) if pretty else ink)); c.set_line_width(7 if pretty else 4); c.stroke()
        if h > 14:
            c.save(); c.translate(mx, my + h * 0.3 + h * 0.5); c.scale(w * 0.6, h * 0.35); circle(c, 0, 0, 1); c.restore()
            c.set_source_rgb(0.9, 0.45, 0.5); c.fill()
        return
    c.set_source_rgb(*((0.86, 0.36, 0.47) if pretty else ink)); c.set_line_width(11 if pretty else 7); c.set_line_cap(cairo.LINE_CAP_ROUND)
    if ex == "happy": c.move_to(mx - 26, my - 4); c.curve_to(mx - 10, my + 16, mx + 10, my + 16, mx + 26, my - 4); c.stroke()
    elif ex in ("polite", "smug", "snob", "unbothered"): c.move_to(mx - 22, my - 2); c.curve_to(mx - 8, my + 10, mx + 14, my + 8, mx + 26, my - 8); c.stroke()
    elif ex == "shock": c.save(); c.translate(mx, my + 4); c.scale(10, 13); circle(c, 0, 0, 1); c.restore(); c.fill()
    elif ex == "squint": c.move_to(mx - 18, my + 4); c.line_to(mx + 18, my - 2); c.stroke()
    else: c.move_to(mx - 20, my + 2); c.line_to(mx + 20, my + 2); c.stroke()

# ------------------------------------------------------------------ boutique background
FLOOR = 1480
PED_X, PED_TOP = 548, 1300
def draw_bg(c):
    g = cairo.LinearGradient(0, 0, 0, 1350); g.add_color_stop_rgb(0, 0.86, 0.78, 0.68); g.add_color_stop_rgb(1, 0.95, 0.89, 0.80)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    # arches with lit cubbies
    cols = [(0.85, 0.55, 0.6), (0.2, 0.2, 0.22), (0.92, 0.88, 0.8), (0.55, 0.35, 0.25), (0.75, 0.82, 0.7), (0.3, 0.32, 0.45)]
    for ai, ax in enumerate((-60, 300, 660, 1020)):
        c.new_sub_path(); c.arc(ax + 150, 620, 150, math.pi, 0); c.line_to(ax + 300, 1340); c.line_to(ax, 1340); c.close_path()
        c.set_source_rgb(0.98, 0.94, 0.87); c.fill()
        c.new_sub_path(); c.arc(ax + 150, 620, 150, math.pi, 0); c.set_source_rgb(0.80, 0.66, 0.42); c.set_line_width(8); c.stroke()
        for r in range(4):
            sy = 700 + r * 160
            c.rectangle(ax + 10, sy, 280, 8); c.set_source_rgb(0.82, 0.70, 0.5); c.fill()
            for b in range(2):
                bx = ax + 60 + b * 120; col = cols[(ai * 3 + r + b) % 6]
                rrect(c, bx, sy - 70, 70, 62, 10); c.set_source(lin_grad(bx, 0, bx + 70, 0, col)); c.fill()
                c.new_sub_path(); c.arc(bx + 35, sy - 70, 20, math.pi, 0); c.set_source_rgb(*shade(col, 0.8)); c.set_line_width(5); c.stroke()
    # pendant globes
    for lx, ly in ((180, 330), (540, 260), (900, 330), (360, 420), (740, 420)):
        c.move_to(lx, 0); c.line_to(lx, ly - 40); c.set_source_rgb(0.7, 0.58, 0.35); c.set_line_width(3); c.stroke()
        g = cairo.RadialGradient(lx, ly, 5, lx, ly, 140); g.add_color_stop_rgba(0, 1, 0.95, 0.8, 0.9); g.add_color_stop_rgba(0.3, 1, 0.9, 0.7, 0.35); g.add_color_stop_rgba(1, 1, 0.9, 0.7, 0)
        circle(c, lx, ly, 140); c.set_source(g); c.fill()
        circle(c, lx, ly, 38); c.set_source(ball_grad(lx, ly, 38, (1, 0.96, 0.86), 1.05, 0.9)); c.fill()
    # floor
    g = cairo.LinearGradient(0, 1340, 0, H); g.add_color_stop_rgb(0, 0.88, 0.82, 0.74); g.add_color_stop_rgb(1, 0.97, 0.94, 0.89)
    c.rectangle(0, 1340, W, H - 1340); c.set_source(g); c.fill()
    for i in range(-6, 14):
        c.move_to(540 + i * 140, H); c.line_to(540 + (i - 4) * 40 + 160, 1340); c.set_source_rgba(0.75, 0.68, 0.58, 0.25); c.set_line_width(2); c.stroke()
    # bench
    rrect(c, 760, 1250, 320, 90, 40); c.set_source(lin_grad(0, 1250, 0, 1340, (0.78, 0.74, 0.6))); c.fill()

def draw_pedestal(c):
    x0, w = PED_X - 105, 210
    c.rectangle(x0, PED_TOP, w, FLOOR - PED_TOP); c.set_source(lin_grad(x0, 0, x0 + w, 0, (0.97, 0.94, 0.88), 1.04, 0.8)); c.fill()
    c.save(); c.translate(PED_X, PED_TOP); c.scale(1, 0.18); circle(c, 0, 0, 105); c.restore()
    c.set_source_rgb(1, 0.98, 0.94); c.fill_preserve(); c.set_source_rgb(0.85, 0.7, 0.4); c.set_line_width(5); c.stroke()
    c.save(); c.translate(PED_X, FLOOR); c.scale(1, 0.18); c.arc(0, 0, 105, 0, math.pi); c.restore(); c.set_source_rgb(0.85, 0.7, 0.4); c.set_line_width(5); c.stroke()

# ------------------------------------------------------------------ shots / camera
GX0, SX, CS = 300, 800, 1.15
CAMS = {
    "wide": (540, 1100, 1.0, 3),
    "closeG": (GX0 + 10, 1140, 2.7, 18),
    "crashG": (GX0 + 10, 1100, 3.4, 22),
    "crashS": (SX, 1070, 3.4, 22),
    "closeS": (SX, 1110, 2.7, 18),
    "walk": (540, 1100, 1.0, 3),
    "two": (555, 1120, 1.4, 8),
}

def cam_matrix(cx, cy, z):
    return np.array([[z, 0, W / 2 - cx * z], [0, z, H / 2 - cy * z]], np.float32)

def bg_for(name, base):
    cx, cy, z, blur = CAMS[name]
    m = cam_matrix(cx, cy, z)
    img = cv2.warpAffine(base, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return cv2.GaussianBlur(img, (0, 0), blur)

# ------------------------------------------------------------------ captions
def cap_words(ev):
    sp, say, cap = LINES[ev["i"]][:3]
    if not cap: return []
    toks = cap.split(" "); words = []
    for tk in toks:
        hi = tk.startswith("*"); tk = tk.lstrip("*")
        disp, _, alias = tk.partition("|")
        wt = len(alias.replace(",", " ")) if alias else len(disp)
        words.append((disp, hi, wt + 3))
    tot = sum(w for *_, w in words); t = ev["t0"]; span = ev["t1"] - ev["t0"]; out = []
    for disp, hi, w in words:
        d = span * w / tot; out.append((t, t + d, disp, hi)); t += d
    return out

def draw_caption(c, word, hi, age):
    c.select_font_face("Inter Black", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    sc = 1 + 0.25 * max(0, 1 - age / 0.09)
    size = 118 * sc
    c.set_font_size(size); e = c.text_extents(word)
    if e.width > 980: size *= 980 / e.width; c.set_font_size(size); e = c.text_extents(word)
    x = W / 2 - e.width / 2 - e.x_bearing; y = 1390
    c.move_to(x, y); c.text_path(word)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgb(0, 0, 0); c.set_line_width(size * 0.16); c.stroke_preserve()
    c.set_source_rgb(*((1.0, 0.84, 0.1) if hi else (1, 1, 1))); c.fill(); c.new_path()

# ------------------------------------------------------------------ main render
def main():
    events, total, voice = build_audio()
    env = {sp: envelope(voice[sp]) for sp in voice}
    mus = music(total, events)
    mixd = voice[G] + voice[S] + mus
    mixd = mixd / max(1e-6, np.abs(mixd).max()) * 0.92
    awav = os.path.join(SCR, "boutique1.wav"); sf.write(awav, mixd, SR)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); draw_bg(cairo.Context(surf))
    base = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
    bgs = {k: bg_for(k, base) for k in CAMS}
    words = [w for ev in events for w in cap_words(ev)]

    nfr = int(total * FPS)
    sheet = "--sheet" in sys.argv
    out = sys.argv[1]
    if sheet:
        frames_idx = [int((ev["t0"] + ev["end"]) / 2 * FPS) for ev in events]
        thumbs = []
    else:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-i", awav, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
        frames_idx = range(nfr)
    tag = lambda k: next(e for e in events if k in LINES[e["i"]][7])
    place_ev, home_ev, walk_ev, peek_ev = tag("place"), tag("home"), tag("walk"), tag("peek")
    shades_ev = tag("shades")
    for fi in frames_idx:
        t = fi / FPS
        ev = next((e for e in events if e["t0"] <= t < e["end"]), events[-1])
        line = LINES[ev["i"]]; shot = line[3]
        cx, cy, z, _ = CAMS[shot]
        u = (t - ev["t0"]) / max(0.01, ev["end"] - ev["t0"])
        push = 1 + (0.12 * ease(u / 0.25) if shot.startswith("crash") else 0.03 * u)
        bg = bgs[shot]
        if push != 1:
            m = np.array([[push, 0, W / 2 * (1 - push)], [0, push, H / 2 * (1 - push)]], np.float32)
            bg = cv2.warpAffine(bg, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        frame = np.ascontiguousarray(bg.copy())
        fs = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H)
        c = cairo.Context(fs)
        c.save(); c.translate(W / 2, H / 2); c.scale(z * push, z * push); c.translate(-cx, -cy)
        k = min(fi, len(env[G]) - 1)
        blink = lambda off: 1.0 if ((t + off) % 3.7) < 0.12 else 0.0
        # girl state
        gx = GX0; gst = dict(expr=line[4], talk=env[G][k], blink=blink(0), look=0.6, bob=math.sin(t * 2.2) * 3)
        hands = HANDS["shoulder"] if "pose:shoulder" in line[7] else HANDS["hold"]; bag_hand = True
        if t >= place_ev["t0"]:
            pu = ease((t - place_ev["t0"]) / (place_ev["t1"] - place_ev["t0"] + 0.1))
            (l0, r0), (l1, r1) = HANDS["hold"], HANDS["place"]
            hands = (l0, (lerp(r0[0], r1[0], pu), lerp(r0[1], r1[1], pu)))
            if pu >= 1: bag_hand = False
            if t > place_ev["end"]: hands = HANDS["down"]
        if t >= home_ev["t0"]:
            hands = HANDS["down"]; bag_hand = False
        if t >= walk_ev["t0"]:
            wu = (t - walk_ev["t0"]) / (walk_ev["end"] - walk_ev["t0"])
            wu2 = ease((wu - 0.25) / 0.75)
            gx = lerp(GX0, -320, wu2); gst["look"] = -1.0
            if 0 < wu2 < 1: gst["step"] = math.sin(t * 14); gst["bob"] = -abs(math.sin(t * 14)) * 12; hands = HANDS["walk"]
        if t >= peek_ev["t0"]:
            pk = ease((t - peek_ev["t0"]) / 0.5); gx = lerp(-320, 45, pk); gst["look"] = 1.0; gst["step"] = 0; gst["bob"] = 0; hands = HANDS["down"]
            gst["tilt"] = 0.12 * pk
        if t >= shades_ev["t0"]: gst["shades"] = ease((t - shades_ev["t0"]) / 0.5)
        if line[4] == "shock" and shot == "crashG": gst["blink"] = 0
        sst = dict(expr=line[5], talk=env[S][k], blink=blink(1.3), look=-0.6, bob=math.sin(t * 1.8 + 1) * 2, hands=HANDS["chest"])
        if (shot == "walk" and t > walk_ev["t0"] + 0.4) or shot == "wide" and t >= peek_ev["t0"]: sst["look"] = -1.0
        draw_char(c, SA, SX, FLOOR, CS, sst)
        draw_pedestal(c)
        if not bag_hand: draw_bag(c, PED_X, PED_TOP - 72, 1.1)
        gst["hands"] = hands
        draw_char(c, GIRL, gx, FLOOR + 40, CS, gst, bag_in_hand=bag_hand)
        c.restore()
        # vignette
        g = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.75); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.35)
        c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
        cw = next((w for w in words if w[0] <= t < w[1]), None)
        if cw: draw_caption(c, cw[2], cw[3], t - cw[0])
        fs.flush()
        if sheet: thumbs.append(cv2.resize(frame[:, :, :3], (270, 480)))
        else: ff.stdin.write(frame.tobytes())
    if sheet:
        while len(thumbs) % 7: thumbs.append(np.zeros_like(thumbs[0]))
        rows = [np.hstack(thumbs[i:i + 7]) for i in range(0, len(thumbs), 7)]
        cv2.imwrite(sys.argv[sys.argv.index("--sheet") + 1], np.vstack(rows)); print("duration", round(total, 2))
    else:
        ff.stdin.close(); ff.wait(); print("done", out, round(total, 2))

if __name__ == "__main__":
    main()
