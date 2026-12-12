"""Shared drawing for the stick-figure HR series (cairo vectors). Local units: head radius 100.
head(): pale round head, huge touching oval eyes with heavy lids, brows, small mouth (visemes).
figure(): coloured tank-top body, stick arms (2-bone IK) with cartoon hands, stick legs with flat feet, props in hand."""
import math
import cairo

INK = (0.09, 0.09, 0.11); LIDC = (0.71, 0.74, 0.8)
TOP = {"B": (0.93, 0.6, 0.7), "L": (0.97, 0.93, 0.85), "A": (0.5, 0.53, 0.58), "CH": (0.12, 0.12, 0.14), "R": (0.18, 0.24, 0.42), "G": (0.86, 0.88, 0.92), "RN": (0.95, 0.55, 0.2),
       "E": (0.62, 0.18, 0.24), "T": (0.55, 0.75, 0.95), "J": (0.6, 0.27, 0.6), "K": (0.47, 0.72, 0.36), "D": (0.2, 0.32, 0.55), "M": (0.22, 0.23, 0.27), "S": (0.93, 0.5, 0.66),
       "C1": (0.25, 0.62, 0.62), "C2": (0.93, 0.6, 0.3)}
HAIR = {"B": "auburn", "L": "long", "A": "buzz", "CH": "pony", "R": "slick", "RN": "buzz", "E": "auburn", "T": "spiky", "J": "bun", "D": "curly", "M": "slick", "S": "long", "C1": "pony", "C2": "bob"}
LASHES = {"J", "S", "C1", "C2", "E", "CH", "B", "L"}
HOOPS = {"B", "L"}
HAIRCOL = {"B": (0.28, 0.16, 0.1), "CH": (0.95, 0.8, 0.42), "R": (0.12, 0.1, 0.1), "RN": (0.5, 0.3, 0.15)}
LONG = ("long", "auburn")
HAIRC = {"buzz": (0.25, 0.18, 0.12), "auburn": (0.58, 0.27, 0.16), "spiky": (0.95, 0.83, 0.5), "bun": (0.12, 0.09, 0.09), "curly": (0.14, 0.1, 0.08), "slick": (0.32, 0.27, 0.24), "long": (0.96, 0.82, 0.45),
         "pony": (0.42, 0.24, 0.14), "bob": (0.1, 0.08, 0.08)}

def hair_back(c, style, r, fx, col=None):
    col = col or HAIRC.get(style)
    if style == "bun":
        c.arc(-0.05 * r + 0.3 * fx, -1.05 * r, 0.38 * r, 0, 2 * math.pi)
    elif style in LONG:
        c.move_to(-1.0 * r, -0.2 * r); c.curve_to(-1.25 * r, 0.6 * r, -1.15 * r, 1.25 * r, -0.85 * r, 1.45 * r); c.line_to(0.85 * r, 1.45 * r)
        c.curve_to(1.15 * r, 1.25 * r, 1.25 * r, 0.6 * r, 1.0 * r, -0.2 * r); c.close_path()
    elif style == "pony":
        c.move_to(0.75 * r, -0.55 * r); c.curve_to(1.4 * r, -0.6 * r, 1.45 * r, 0.3 * r, 1.15 * r, 0.75 * r); c.curve_to(1.05 * r, 0.2 * r, 0.95 * r, -0.2 * r, 0.6 * r, -0.4 * r); c.close_path()
    elif style == "bob":
        c.move_to(-1.08 * r, 0.55 * r); c.curve_to(-1.25 * r, -0.5 * r, -0.6 * r, -1.2 * r, 0, -1.14 * r); c.curve_to(0.6 * r, -1.2 * r, 1.25 * r, -0.5 * r, 1.08 * r, 0.55 * r); c.close_path()
    else: return
    c.set_source_rgb(*col); c.fill_preserve(); ink(c, 4.5)

def hair_front(c, style, r, fx, col=None):
    col = col or HAIRC.get(style)
    if style == "buzz":                                                        # short cropped hair
        a0 = math.radians(202)
        c.arc(0, 0, r + 1, a0, math.radians(338)); c.curve_to(0.55 * r, -0.66 * r, -0.55 * r, -0.66 * r, r * math.cos(a0), r * math.sin(a0)); c.close_path()
        c.set_source_rgb(*col); c.fill_preserve(); ink(c, 4); return
    if style in ("bun", "pony", "bob"):
        a0, a1 = math.radians(205), math.radians(335)
        c.arc(0, 0, r, a0, a1); c.curve_to(0.5 * r, -0.6 * r, -0.4 * r, -0.62 * r, r * math.cos(a0), r * math.sin(a0)); c.close_path()
    elif style == "auburn":                                                    # deep side part, swept fringe
        a0, a1 = math.radians(195), math.radians(345)
        c.arc(0, 0, r + 1, a0, a1); c.curve_to(0.75 * r, -0.45 * r, 0.1 * r, -0.62 * r, -0.45 * r, -0.66 * r); c.curve_to(-0.8 * r, -0.55 * r, -0.95 * r, -0.3 * r, r * math.cos(a0), r * math.sin(a0)); c.close_path()
    elif style == "spiky":                                                     # messy blond spikes over a hairline
        a0 = math.radians(205)
        c.arc(0, 0, r + 1, a0, math.radians(335)); c.curve_to(0.5 * r, -0.52 * r, -0.5 * r, -0.55 * r, r * math.cos(a0), r * math.sin(a0)); c.close_path()
        c.set_source_rgb(*col); c.fill_preserve(); ink(c, 4)
        c.move_to(0.9 * r, -0.42 * r)
        for x, y in ((0.86, -0.75), (0.7, -1.12), (0.5, -0.92), (0.26, -1.24), (0.02, -0.98), (-0.26, -1.2), (-0.46, -0.92), (-0.76, -1.06), (-0.9, -0.42)): c.line_to(x * r, y * r)
        c.arc(0, 0, r + 1, a0, math.radians(335)); c.close_path()
    elif style == "long":                                                      # curtain fringe
        a0, a1 = math.radians(200), math.radians(340)
        c.arc(0, 0, r, a0, a1); c.curve_to(0.6 * r, -0.4 * r, 0.15 * r, -0.75 * r, 0, -0.62 * r); c.curve_to(-0.15 * r, -0.75 * r, -0.6 * r, -0.4 * r, r * math.cos(a0), r * math.sin(a0)); c.close_path()
    elif style == "slick":                                                     # gelled side part
        a0, a1 = math.radians(195), math.radians(345)
        c.arc(0, 0, r + 2, a0, a1); c.curve_to(0.7 * r, -0.62 * r, 0.1 * r, -0.95 * r, -0.35 * r, -0.72 * r); c.curve_to(-0.7 * r, -0.55 * r, -0.9 * r, -0.4 * r, r * math.cos(a0), r * math.sin(a0)); c.close_path()
        c.set_source_rgb(*col); c.fill_preserve(); ink(c, 4)
        c.move_to(-0.35 * r, -0.72 * r); c.curve_to(-0.2 * r, -0.85 * r, 0.1 * r, -0.98 * r, 0.3 * r, -0.97 * r); ink(c, 3); return
    elif style == "curly":
        c.arc(0, 0, r + 1, math.radians(198), math.radians(342)); c.curve_to(0.5 * r, -0.5 * r, -0.5 * r, -0.5 * r, r * math.cos(math.radians(198)), r * math.sin(math.radians(198))); c.close_path()
        c.set_source_rgb(*col); c.fill_preserve(); ink(c, 4)
        for a in range(200, 345, 18):
            x, y = 0.98 * r * math.cos(math.radians(a)), 0.98 * r * math.sin(math.radians(a))
            c.arc(x, y, 0.15 * r, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill_preserve(); ink(c, 3.5)
        return
    else: return
    c.set_source_rgb(*col); c.fill_preserve(); ink(c, 4)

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
    if HAIR.get(who) not in LONG: hair_back(c, HAIR.get(who), r, fx, HAIRCOL.get(who))
    g = cairo.RadialGradient(-0.25 * r, -0.3 * r, 0.2 * r, 0.1 * r, 0.1 * r, 1.1 * r)
    g.add_color_stop_rgb(0, 0.92, 0.93, 0.96); g.add_color_stop_rgb(0.75, 0.86, 0.88, 0.92); g.add_color_stop_rgb(1, 0.76, 0.79, 0.85)
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source(g); c.fill_preserve()
    fl = f.get("flush", 0)
    if fl > 0.01:                                                              # face going red with rage
        g2 = cairo.RadialGradient(0, 0.25 * r, 0.1 * r, 0, 0.1 * r, 1.05 * r)
        g2.add_color_stop_rgba(0, 0.93, 0.35, 0.33, 0.55 * fl); g2.add_color_stop_rgba(1, 0.85, 0.3, 0.3, 0.25 * fl)
        c.set_source(g2); c.fill_preserve()
    ink(c, 5)
    hair_front(c, HAIR.get(who), r, fx, HAIRCOL.get(who))
    if who in HOOPS:                                                           # gold hoops
        for sx in (-1, 1):
            c.arc(sx * 0.93 * r, 0.38 * r, 0.13 * r, 0, 2 * math.pi); c.set_source_rgb(0.88, 0.7, 0.25); c.set_line_width(6); c.stroke()
    if who == "A":                                                             # red sweatband
        c.save(); c.arc(0, 0, r - 2, 0, 2 * math.pi); c.clip(); c.rectangle(-r, -0.6 * r, 2 * r, 0.17 * r); c.set_source_rgb(0.85, 0.2, 0.2); c.fill()
        c.move_to(-r, -0.6 * r); c.line_to(r, -0.6 * r); ink(c, 3); c.move_to(-r, -0.43 * r); c.line_to(r, -0.43 * r); ink(c, 3); c.restore()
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
        if who in LASHES:
            ox, oy = ex + i * rx * 0.95, ey - ry * 0.25
            for k in (0, 1): c.move_to(ox, oy + k * 0.2 * ry); c.line_to(ox + i * 0.2 * rx, oy - 0.16 * ry + k * 0.2 * ry); ink(c, 3.5)
        if f.get("rage", 0) > 0.5:                                             # furious V brows
            c.move_to(ex - i * 0.14 * r, ey - ry + 0.02 * r); c.line_to(ex + i * 0.26 * r, ey - ry - 0.2 * r); ink(c, 8)
            continue
        rz = f.get("brow", 0) + (f.get("browR", 0) if i == 1 else 0)
        inner = (f.get("anger", 0) - f.get("sad", 0)) * 0.1 * r; by = ey - ry - 0.13 * r - rz * 0.12 * r
        c.move_to(ex - i * 0.1 * r, by + inner); c.curve_to(ex - i * 0.02 * r, by - 0.05 * r, ex + i * 0.1 * r, by - 0.05 * r, ex + i * 0.18 * r, by + 0.02 * r - 0.4 * inner)
        ink(c, 4)
    if f.get("shades", 0) > 0.5:                                               # sunglasses
        for i in (-1, 1):
            ex = fx + i * 0.3 * r; c.new_sub_path(); c.arc(ex, -0.08 * r, 0.3 * r, 0, 2 * math.pi)
            c.set_source_rgb(0.08, 0.08, 0.1); c.fill_preserve(); ink(c, 4)
        c.move_to(fx - 0.05 * r, -0.12 * r); c.line_to(fx + 0.05 * r, -0.12 * r); ink(c, 5)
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
    if legs and legs[0] == "sit":
        side = legs[1]
        for i in (-1, 1):
            hip = (i * 0.14 * r, bot - 6); knee = (side * 0.95 * r + i * 0.1 * r, bot + 0.05 * r); foot = (side * 1.05 * r + i * 0.1 * r, bot + 1.35 * r)
            c.move_to(*hip); c.line_to(*knee); c.line_to(*foot); ink(c, 6)
            c.move_to(foot[0], foot[1]); c.line_to(foot[0] + side * 28, foot[1]); ink(c, 6)
        legs = None
    if legs:
        floor, step = legs
        for i in (-1, 1):
            sw = step * i * 0.35 * r; hip = (i * 0.14 * r, bot - 6); foot = (i * 0.34 * r + sw, floor)
            c.move_to(*hip); c.line_to(*foot); ink(c, 6)
            c.move_to(foot[0] - (4 if i > 0 else 30), foot[1]); c.line_to(foot[0] + (30 if i > 0 else 4), foot[1]); ink(c, 6)
    if HAIR.get(who) in LONG:                                                  # long hair falls behind the body
        c.save(); c.rotate(math.radians(tilt)); hair_back(c, HAIR[who], r, 0, HAIRCOL.get(who)); c.restore()
    c.move_to(-tw / 2, y0 + 0.2 * r); c.curve_to(-tw / 2, y0 - 0.02 * r, tw / 2, y0 - 0.02 * r, tw / 2, y0 + 0.2 * r)
    c.curve_to(tw * 0.52, y0 + th * 0.55, tw * 0.46, bot - 0.1 * r, tw * 0.44, bot); c.line_to(-tw * 0.44, bot)
    c.curve_to(-tw * 0.46, bot - 0.1 * r, -tw * 0.52, y0 + th * 0.55, -tw / 2, y0 + 0.2 * r); c.close_path()
    c.set_source_rgb(*TOP[who]); c.fill_preserve(); ink(c, 4)
    if who == "M":                                                             # suit: shirt V + tie
        c.move_to(-0.2 * r, y0 + 0.05 * r); c.line_to(0.2 * r, y0 + 0.05 * r); c.line_to(0, y0 + 0.9 * r); c.close_path(); c.set_source_rgb(0.96, 0.96, 0.97); c.fill_preserve(); ink(c, 3.5)
        c.move_to(-0.06 * r, y0 + 0.1 * r); c.line_to(0.06 * r, y0 + 0.1 * r); c.line_to(0.08 * r, y0 + 0.75 * r); c.line_to(0, y0 + 0.88 * r); c.line_to(-0.08 * r, y0 + 0.75 * r); c.close_path()
        c.set_source_rgb(0.42, 0.2, 0.55); c.fill_preserve(); ink(c, 3)
    if who == "R":                                                             # manager badge
        c.rectangle(-0.38 * r, y0 + 0.45 * r, 0.26 * r, 0.14 * r); c.set_source_rgb(1, 1, 1); c.fill_preserve(); ink(c, 2.5)
    if who == "CH":                                                            # staff polo collar
        c.move_to(-0.16 * r, y0 + 0.04 * r); c.line_to(0, y0 + 0.3 * r); c.line_to(0.16 * r, y0 + 0.04 * r); ink(c, 3.5)
    if who == "G":                                                             # towel round the waist
        c.rectangle(-0.5 * r, bot - 0.45 * r, r, 0.55 * r); c.set_source_rgb(0.98, 0.98, 0.98); c.fill_preserve(); ink(c, 4)
    if who == "S":                                                             # blazer over white top
        c.move_to(-0.17 * r, y0 + 0.05 * r); c.line_to(0.17 * r, y0 + 0.05 * r); c.line_to(0, y0 + 0.7 * r); c.close_path(); c.set_source_rgb(0.98, 0.97, 0.96); c.fill_preserve(); ink(c, 3.5)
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
        if kind in ("matcha", "iced"):                                       # clear cup with a straw
            x, y = h[0] - i * 2, h[1] - 18
            c.move_to(x - 20, y - 34); c.line_to(x + 20, y - 34); c.line_to(x + 15, y + 30); c.line_to(x - 15, y + 30); c.close_path()
            c.set_source_rgba(0.95, 0.97, 1.0, 0.9); c.fill_preserve(); ink(c, 3.5)
            c.move_to(x - 17, y - 12); c.line_to(x + 17, y - 12); c.line_to(x + 14, y + 28); c.line_to(x - 14, y + 28); c.close_path()
            c.set_source_rgb(*((0.55, 0.78, 0.35) if kind == "matcha" else (0.62, 0.42, 0.25))); c.fill()
            if kind == "iced":
                for dx, dy in ((-7, -6), (6, -2)): c.rectangle(x + dx - 5, y + dy - 5, 10, 10); c.set_source_rgba(1, 1, 1, 0.8); c.fill()
            c.move_to(x + 4, y + 10); c.line_to(x + 12, y - 62); c.set_source_rgb(0.95, 0.45, 0.65); c.set_line_width(5); c.stroke()
        if kind == "bottle":
            c.new_sub_path(); c.rectangle(h[0] - 10, h[1] - 50, 20, 52); c.set_source_rgba(0.6, 0.85, 1.0, 0.9); c.fill_preserve(); ink(c, 3)
        if kind == "phone":
            c.new_sub_path(); c.rectangle(h[0] - 12, h[1] - 34, 24, 46); c.set_source_rgb(0.93, 0.68, 0.64); c.fill_preserve(); ink(c, 3)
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
