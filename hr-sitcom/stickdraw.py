"""Shared drawing for the stick-figure HR series (cairo vectors). Local units: head radius 100.
head(): pale round head, huge touching oval eyes with heavy lids, brows, small mouth (visemes).
figure(): coloured tank-top body, stick arms (2-bone IK) with cartoon hands, stick legs with flat feet, props in hand."""
import math
import cairo

INK = (0.09, 0.09, 0.11); LIDC = (0.71, 0.74, 0.8)
TOP = {"J": (0.6, 0.27, 0.6), "K": (0.47, 0.72, 0.36)}

def ink(c, w):
    c.set_source_rgb(*INK); c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()

def ellipse(c, x, y, rx, ry):
    c.save(); c.translate(x, y); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()

def ik(sh, tgt, L1, L2, bend):
    dx, dy = tgt[0] - sh[0], tgt[1] - sh[1]; d = max(1e-3, min(math.hypot(dx, dy), L1 + L2 - 1))
    a = math.atan2(dy, dx); b = math.acos(max(-1, min(1, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))))
    e = (sh[0] + L1 * math.cos(a + bend * b), sh[1] + L1 * math.sin(a + bend * b))
    k = math.atan2(tgt[1] - e[1], tgt[0] - e[0]); return e, (e[0] + L2 * math.cos(k), e[1] + L2 * math.sin(k))

def mug(c, x, y, s=1.0):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.move_to(14, -6); c.curve_to(34, -8, 34, 18, 14, 16); ink(c, 5)
    c.rectangle(-16, -22, 32, 44); c.set_source_rgb(0.98, 0.97, 0.95); c.fill_preserve(); ink(c, 4)
    c.rectangle(-14, -20, 28, 6); c.set_source_rgb(0.45, 0.27, 0.16); c.fill()
    c.restore()

def head(c, who, f):
    r = 100; fx = f.get("face", 0) * 0.3 * r
    if who == "J":
        c.arc(-0.05 * r + 0.3 * fx, -1.05 * r, 0.38 * r, 0, 2 * math.pi); c.set_source_rgb(0.12, 0.09, 0.09); c.fill_preserve(); ink(c, 4.5)
    g = cairo.RadialGradient(-0.25 * r, -0.3 * r, 0.2 * r, 0.1 * r, 0.1 * r, 1.1 * r)
    g.add_color_stop_rgb(0, 0.92, 0.93, 0.96); g.add_color_stop_rgb(0.75, 0.86, 0.88, 0.92); g.add_color_stop_rgb(1, 0.76, 0.79, 0.85)
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source(g); c.fill_preserve()
    fl = f.get("flush", 0)
    if fl > 0.01:                                                              # face going red with rage
        g2 = cairo.RadialGradient(0, 0.25 * r, 0.1 * r, 0, 0.1 * r, 1.05 * r)
        g2.add_color_stop_rgba(0, 0.93, 0.35, 0.33, 0.55 * fl); g2.add_color_stop_rgba(1, 0.85, 0.3, 0.3, 0.25 * fl)
        c.set_source(g2); c.fill_preserve()
    ink(c, 5)
    if who == "J":
        a0, a1 = math.radians(205), math.radians(335)
        c.arc(0, 0, r, a0, a1); c.curve_to(0.5 * r, -0.6 * r, -0.4 * r, -0.62 * r, r * math.cos(a0), r * math.sin(a0))
        c.close_path(); c.set_source_rgb(0.12, 0.09, 0.09); c.fill_preserve(); ink(c, 4)
    look = f.get("look", (0, 0)); lid = min(1.0, max(f.get("lid", 0), f.get("blink", 0))); low = f.get("squint", 0)
    rx, ry = 0.3 * r, 0.39 * r; ey = -0.1 * r
    for i in (-1, 1):
        ex = fx + i * 0.3 * r
        ellipse(c, ex, ey, rx, ry); c.save(); c.clip_preserve(); c.set_source_rgb(1, 1, 1); c.fill()
        px, py = ex + look[0] * 0.55 * rx, ey + look[1] * 0.6 * ry
        c.arc(px, py, 0.17 * rx, 0, 2 * math.pi); c.set_source_rgb(*INK); c.fill()
        if lid > 0.01:
            y = ey - ry + 2 * ry * lid
            c.rectangle(ex - rx - 3, ey - ry - 3, 2 * rx + 6, y - ey + ry + 3); c.set_source_rgb(*LIDC); c.fill()
            c.move_to(ex - rx, y + 0.1 * ry); c.curve_to(ex - 0.4 * rx, y - 0.05 * ry, ex + 0.4 * rx, y - 0.05 * ry, ex + rx, y + 0.1 * ry); ink(c, 4)
        ang_ = f.get("anger", 0)
        if f.get("rage", 0) > 0.5 and ang_ > 0.5:                              # glare: lid slants down towards the nose
            yo, yi = ey - ry * 0.72, ey - ry * 0.12
            c.move_to(ex + i * (rx + 3), ey - ry - 3); c.line_to(ex + i * (rx + 3), yo); c.line_to(ex - i * (rx + 3), yi); c.line_to(ex - i * (rx + 3), ey - ry - 3); c.close_path()
            c.set_source_rgb(*LIDC); c.fill()
            c.move_to(ex + i * rx, yo); c.line_to(ex - i * rx, yi); ink(c, 4.5)
        if low > 0.01:
            y = ey + ry - 0.9 * ry * low
            c.rectangle(ex - rx - 3, y, 2 * rx + 6, ey + ry - y + 3); c.set_source_rgb(*LIDC); c.fill()
            c.move_to(ex - rx, y - 0.05 * ry); c.curve_to(ex - 0.4 * rx, y + 0.08 * ry, ex + 0.4 * rx, y + 0.08 * ry, ex + rx, y - 0.05 * ry); ink(c, 3.5)
        c.restore(); ellipse(c, ex, ey, rx, ry); ink(c, 4)
        if who == "J":
            ox, oy = ex + i * rx * 0.95, ey - ry * 0.25
            for k in (0, 1): c.move_to(ox, oy + k * 0.2 * ry); c.line_to(ox + i * 0.2 * rx, oy - 0.16 * ry + k * 0.2 * ry); ink(c, 3.5)
        if f.get("rage", 0) > 0.5:                                             # furious V brows
            c.move_to(ex - i * 0.14 * r, ey - ry + 0.02 * r); c.line_to(ex + i * 0.26 * r, ey - ry - 0.2 * r); ink(c, 8)
            continue
        rz = f.get("brow", 0) + (f.get("browR", 0) if i == 1 else 0)
        inner = (f.get("anger", 0) - f.get("sad", 0)) * 0.1 * r; by = ey - ry - 0.13 * r - rz * 0.12 * r
        c.move_to(ex - i * 0.1 * r, by + inner); c.curve_to(ex - i * 0.02 * r, by - 0.05 * r, ex + i * 0.1 * r, by - 0.05 * r, ex + i * 0.18 * r, by + 0.02 * r - 0.4 * inner)
        ink(c, 4)
    o = f.get("open", 0); wd = f.get("wide", 0); rd = f.get("round", 0); sm = f.get("smile", 0); sk = f.get("smirk", 0)
    mx, my = fx * 1.05, 0.52 * r; w = 0.17 * r * (1 + 0.5 * wd - 0.45 * rd)
    if f.get("rage", 0) > 0.5:
        if o < 0.06:                                                           # clenched, downturned
            c.move_to(mx - w, my + 0.07 * r); c.curve_to(mx - 0.4 * w, my - 0.03 * r, mx + 0.4 * w, my - 0.03 * r, mx + w, my + 0.07 * r); ink(c, 5); return
        h = 0.1 * r + 0.34 * r * o; w2 = w * 1.55
        def rshape():
            c.move_to(mx - w2, my + 0.1 * r); c.curve_to(mx - 0.5 * w2, my - 0.08 * r, mx + 0.5 * w2, my - 0.08 * r, mx + w2, my + 0.1 * r)
            c.curve_to(mx + w2 * 0.8, my + h + 0.05 * r, mx - w2 * 0.8, my + h + 0.05 * r, mx - w2, my + 0.1 * r); c.close_path()
        rshape(); c.save(); c.clip_preserve(); c.set_source_rgb(0.2, 0.06, 0.08); c.fill()
        c.rectangle(mx - w2, my - 0.1 * r, 2 * w2, 0.11 * r + 0.18 * h); c.set_source_rgb(1, 1, 1); c.fill()
        c.rectangle(mx - w2, my + h - 0.02 * r, 2 * w2, 0.2 * r); c.fill()
        c.restore(); rshape(); ink(c, 4.5); return
    if o < 0.06:
        c.move_to(mx - w, my - sm * 0.05 * r); c.curve_to(mx - 0.3 * w, my + sm * 0.08 * r, mx + 0.3 * w, my + sm * 0.08 * r, mx + w, my - sm * 0.05 * r - sk * 0.1 * r); ink(c, 4.5)
    else:
        h = 0.05 * r + 0.26 * r * o
        def shape():
            c.move_to(mx - w, my); c.curve_to(mx - 0.4 * w, my - 0.04 * r, mx + 0.4 * w, my - 0.04 * r - sk * 0.04 * r, mx + w, my - sk * 0.05 * r)
            c.curve_to(mx + w, my + h * 1.15, mx - w, my + h * 1.15, mx - w, my); c.close_path()
        shape(); c.save(); c.clip_preserve(); c.set_source_rgb(0.2, 0.08, 0.1); c.fill()
        if rd < 0.5 and o > 0.25: c.rectangle(mx - w, my - 0.1 * r, 2 * w, 0.1 * r + 0.25 * h); c.set_source_rgb(1, 1, 1); c.fill()
        ellipse(c, mx, my + h, 0.6 * w, 0.35 * h); c.set_source_rgb(0.85, 0.4, 0.45); c.fill()
        c.restore(); shape(); ink(c, 4)

def figure(c, who, f, tilt, arms, legs=None, front=()):
    """arms: [((dx, dy), kind), ((dx, dy), kind)] hand targets from each shoulder (left, right); kind: None, point, up,
    mug. legs: None (hidden) or (floor_y, step). front: arm sides (-1/1) drawn over the head."""
    r = 100; y0 = 0.82 * r; th = 2.5 * r; bot = y0 + th; tw = 0.92 * r
    if legs:
        floor, step = legs
        for i in (-1, 1):
            sw = step * i * 0.35 * r; hip = (i * 0.14 * r, bot - 6); foot = (i * 0.34 * r + sw, floor)
            c.move_to(*hip); c.line_to(*foot); ink(c, 6)
            c.move_to(foot[0] - (4 if i > 0 else 30), foot[1]); c.line_to(foot[0] + (30 if i > 0 else 4), foot[1]); ink(c, 6)
    c.move_to(-tw / 2, y0 + 0.2 * r); c.curve_to(-tw / 2, y0 - 0.02 * r, tw / 2, y0 - 0.02 * r, tw / 2, y0 + 0.2 * r)
    c.curve_to(tw * 0.52, y0 + th * 0.55, tw * 0.46, bot - 0.1 * r, tw * 0.44, bot); c.line_to(-tw * 0.44, bot)
    c.curve_to(-tw * 0.46, bot - 0.1 * r, -tw * 0.52, y0 + th * 0.55, -tw / 2, y0 + 0.2 * r); c.close_path()
    c.set_source_rgb(*TOP[who]); c.fill_preserve(); ink(c, 4)
    if who == "K":
        c.move_to(-0.08 * r, y0 + 0.12 * r); c.line_to(0.08 * r, y0 + 0.12 * r); c.line_to(0.1 * r, y0 + 1.1 * r); c.line_to(0, y0 + 1.25 * r); c.line_to(-0.1 * r, y0 + 1.1 * r); c.close_path()
        c.set_source_rgb(0.75, 0.2, 0.18); c.fill_preserve(); ink(c, 3.5)
    out = []
    for i, (tgt, kind) in zip((-1, 1), arms):
        sh = (i * tw * 0.44, y0 + 0.3 * r)
        e, h = ik(sh, (sh[0] + tgt[0], sh[1] + tgt[1]), 1.05 * r, 1.0 * r, -i if tgt[1] > -40 else i)
        out.append((sh, e, h, kind, i))
    def arm(sh, e, h, kind, i):
        c.move_to(*sh); c.curve_to(e[0], e[1], e[0], e[1], h[0], h[1]); ink(c, 5.5)
        if kind == "mug": mug(c, h[0] - i * 4, h[1] - 6, 1.05)
        ang = math.atan2(h[1] - e[1], h[0] - e[0])
        c.save(); c.translate(*h); c.rotate(ang)
        c.move_to(0, -9); c.curve_to(18, -14, 26, -2, 22, 6); c.curve_to(16, 14, 2, 12, 0, 9); ink(c, 4.5)
        c.move_to(4, -9); c.line_to(10, -20); ink(c, 4)
        if kind == "point": c.move_to(22, 0); c.line_to(50, 0); ink(c, 4.5)
        c.restore()
        if kind == "up": c.move_to(h[0], h[1] - 8); c.line_to(h[0], h[1] - 42); ink(c, 4.5)
    for a in out:
        if a[4] not in front: arm(*a)
    c.save(); c.rotate(math.radians(tilt)); head(c, who, f); c.restore()
    for a in out:
        if a[4] in front: arm(*a)
