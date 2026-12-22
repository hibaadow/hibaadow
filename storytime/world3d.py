"""Tiny flat-shaded 3D renderer for blocky storytime videos (painter's algorithm, cairo, numpy).
y is up. Objects are convex solids; faces are culled by (face centre - solid centre) normals."""
import math
import numpy as np, cairo, cv2

W, H = 1080, 1920

class Mesh:
    def __init__(self):
        self.V = []; self.F = []   # F: (vidx tuple, normal, centre, colour, etype, ekey, obj, order, sortmode, flat)
        self.objc = {}; self._obj = 0; self.FX = []
    def new_obj(self):
        self._obj += 1; return self._obj
    def solid(self, verts, faces, colour, obj, order=0, etype=0, ekey=0, sortmode=0, etypes=None):
        verts = [np.asarray(v, float) for v in verts]; base = len(self.V); self.V.extend(verts)
        cen = np.mean(verts, 0)
        self.objc.setdefault(obj, []).append(cen)
        for fi_, f in enumerate(faces):
            et_ = etypes[fi_] if etypes else etype
            fc = np.mean([verts[i] for i in f], 0); n = fc - cen; ln = np.linalg.norm(n)
            n = n / ln if ln > 1e-9 else np.array([0, 1, 0.0])
            self.F.append((tuple(base + i for i in f), n, fc, colour, et_, ekey, obj, order, sortmode, False))
    def flat(self, verts, colour, obj=0):
        verts = [np.asarray(v, float) for v in verts]; base = len(self.V); self.V.extend(verts)
        fc = np.mean(verts, 0)
        self.F.append((tuple(base + i for i in range(len(verts))), np.array([0, 1, 0.0]), fc, colour, 0, 0, obj, 0, 0, True))
    def finalize(self):
        n = len(self.F)
        FI = -np.ones((n, 5), int); FN = np.zeros((n, 3)); FC = np.zeros((n, 3)); COL = np.zeros((n, 3))
        ET = np.zeros(n, int); EK = np.zeros(n, int); OC = np.zeros((n, 3)); ORD = np.zeros(n); SM = np.zeros(n, int); FL = np.zeros(n, bool)
        oc = {k: np.mean(v, 0) for k, v in self.objc.items()}
        for i, (vi, nn, fc, col, et, ek, ob, od, sm, fl) in enumerate(self.F):
            FI[i, :len(vi)] = vi; FN[i] = nn; FC[i] = fc; COL[i] = col; ET[i] = et; EK[i] = ek
            OC[i] = oc.get(ob, fc); ORD[i] = od; SM[i] = sm; FL[i] = fl
        return dict(FX=list(self.FX), V=np.array(self.V) if self.V else np.zeros((0, 3)), FI=FI, FN=FN, FC=FC, COL=COL, ET=ET, EK=EK, OC=OC, ORD=ORD, SM=SM, FL=FL)

BOXF = [(0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1), (4, 5, 7, 6)]
def box_corners(c, s):
    c = np.asarray(c, float); h = np.asarray(s, float) / 2
    return [c + h * np.array([(i & 1) * 2 - 1, ((i >> 1) & 1) * 2 - 1, ((i >> 2) & 1) * 2 - 1]) for i in range(8)]

def rot_x(p, pivot, a):
    p = np.asarray(p, float) - pivot; y = p[1] * math.cos(a) - p[2] * math.sin(a); z = p[1] * math.sin(a) + p[2] * math.cos(a)
    return np.array([p[0], y, z]) + pivot

def yaw_tf(yaw, pos):
    cy, sy = math.cos(yaw), math.sin(yaw); pos = np.asarray(pos, float)
    def f(p):
        p = np.asarray(p, float); return np.array([p[0] * cy + p[2] * sy, p[1], -p[0] * sy + p[2] * cy]) + pos
    return f

def add_box(m, tf, c, s, col, obj, order=0, etype=0, ekey=0, sortmode=0, rot=None):
    cs = box_corners(c, s)
    if rot: cs = [rot_x(p, rot[0], rot[1]) for p in cs]
    m.solid([tf(p) for p in cs], BOXF, col, obj, order, etype, ekey, sortmode)

def add_gable(m, tf, w, d, h, rh, col, obj, order):
    o = 0.45; v = [(-w / 2 - o, h, -d / 2 - o), (w / 2 + o, h, -d / 2 - o), (w / 2 + o, h, d / 2 + o), (-w / 2 - o, h, d / 2 + o), (-w / 2 - o, h + rh, 0), (w / 2 + o, h + rh, 0)]
    m.solid([tf(p) for p in v], [(0, 1, 2, 3), (3, 2, 5, 4), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)], col, obj, order)

# ------------------------------------------------------------------ characters
def add_char(m, pos, yaw, sty, pose="stand", phase=0.0, sit_h=0.55, expr="neutral", t=0.0, look=(0.0, 0.0)):
    """blocky figure, feet at pos, facing +z rotated by yaw. sty: dict(skin, hair, shirt, pants, long)"""
    ob = m.new_obj(); y0 = 0.0; legs_a = (0, 0); arms_a = (0, 0)
    if pose == "walk":
        sw = math.sin(phase) * 0.6; legs_a = (sw, -sw); arms_a = (-sw * 0.8, sw * 0.8); y0 = abs(math.cos(phase)) * 0.06
    elif pose == "sit":
        y0 = sit_h - 1.0; legs_a = (-math.pi / 2, -math.pi / 2); arms_a = (-0.35, -0.35)
    elif pose == "point":
        arms_a = (0, -math.pi / 2)
    elif pose == "wave":
        arms_a = (0, -2.7 + 0.25 * math.sin(phase))
    tf = yaw_tf(yaw, np.asarray(pos, float) + [0, y0, 0])
    S = 1
    for i, sx in enumerate((-1, 1)):
        add_box(m, tf, (sx * 0.25, 0.5, 0), (0.48, 1.0, 0.48), sty["pants"], ob, sortmode=S, rot=(np.array([0, 1.0, 0]), legs_a[i]))
        add_box(m, tf, (sx * 0.74, 1.5, 0), (0.46, 1.0, 0.46), sty["shirt"] if not sty.get("bare") else sty["skin"], ob, sortmode=S, rot=(np.array([0, 1.95, 0]), arms_a[i]))
        hand = rot_x(np.array([sx * 0.74, 0.95, 0]), np.array([0, 1.95, 0]), arms_a[i])
        add_box(m, tf, hand, (0.4, 0.22, 0.4), sty["skin"], ob, sortmode=S)
    add_box(m, tf, (0, 1.5, 0), (1.02, 1.0, 0.52), sty["shirt"], ob, sortmode=S)
    sh = tuple(min(1, v * 0.78) for v in sty["shirt"])
    if sty.get("hoodie", True):
        add_box(m, tf, (0, 1.22, 0.27), (0.6, 0.28, 0.04), sh, ob, sortmode=S)
        add_box(m, tf, (0, 1.97, -0.12), (0.9, 0.16, 0.36), sh, ob, sortmode=S)
    shoe = sty.get("shoes", (0.95, 0.95, 0.95))
    for i, sx in enumerate((-1, 1)):
        add_box(m, tf, rot_x(np.array([sx * 0.25, 0.1, 0.05]), np.array([0, 1.0, 0]), legs_a[i]), (0.52, 0.22, 0.6), shoe, ob, sortmode=S)
    fx = len(m.FX); m.FX.append(dict(expr=expr, blink=1.0 if ((t + fx * 1.3) % 3.4) < 0.12 else 0.0, look=look))
    hc = box_corners((0, 2.42, 0), (0.84, 0.84, 0.84))
    m.solid([tf(p) for p in hc], BOXF, sty["skin"], ob, 0, ekey=fx, sortmode=S, etypes=[0, 0, 0, 0, 0, 4])
    add_box(m, tf, (0, 2.9, -0.02), (0.9, 0.2, 0.9), sty["hair"], ob, sortmode=S)
    add_box(m, tf, (0, 2.55 - (0.35 if sty.get("long") else 0), -0.44), (0.9, 0.72 + (0.7 if sty.get("long") else 0), 0.14), sty["hair"], ob, sortmode=S)
    if not sty.get("bald"):
        add_box(m, tf, (0.12, 2.78, 0.4), (0.62, 0.16, 0.1), sty["hair"], ob, sortmode=S)
    if sty.get("cap"):
        add_box(m, tf, (0, 2.98, -0.02), (0.94, 0.24, 0.94), sty["cap"], ob, sortmode=S)
        add_box(m, tf, (0, 2.9, 0.62), (0.8, 0.06, 0.45), sty["cap"], ob, sortmode=S)
    if sty.get("long"):
        for sx in (-1, 1): add_box(m, tf, (sx * 0.46, 2.3, -0.1), (0.1, 0.9, 0.62), sty["hair"], ob, sortmode=S)


def add_truck(m, pos, yaw, lights=0.0):
    ob = m.new_obj(); tf = yaw_tf(yaw, pos)
    add_box(m, tf, (0, 2.1, -1.0), (2.6, 3.4, 5.6), (0.92, 0.92, 0.9), ob, 1)
    add_box(m, tf, (0, 1.4, 2.8), (2.6, 2.2, 2.0), (0.85, 0.3, 0.25), ob, 1)
    add_box(m, tf, (0, 1.95, 3.82), (2.2, 0.8, 0.05), (0.45, 0.6, 0.7), ob, 2)
    for sx in (-1, 1):
        add_box(m, tf, (sx * 0.9, 0.95, 3.82), (0.45, 0.3, 0.05), (1, 0.95, 0.8), ob, 2, etype=3)
        for z in (2.6, -2.6): add_box(m, tf, (sx * 1.32, 0.45, z), (0.4, 0.9, 0.9), (0.08, 0.08, 0.09), ob, 0)

# ------------------------------------------------------------------ renderer
def sky_cols(N):
    day = ((0.33, 0.6, 0.98), (0.78, 0.89, 1.0)); dusk = ((0.32, 0.30, 0.62), (1.0, 0.64, 0.45)); night = ((0.02, 0.03, 0.09), (0.10, 0.12, 0.30))
    if N <= 0.5: a, b, u = day, dusk, N / 0.5
    else: a, b, u = dusk, night, (N - 0.5) / 0.5
    mx = lambda p, q: tuple(p[i] + (q[i] - p[i]) * u for i in range(3))
    return mx(a[0], b[0]), mx(a[1], b[1])

def light_params(N):
    pts = [(0, 0.62, 0.55, (1, 1, 1)), (0.5, 0.48, 0.42, (1.0, 0.86, 0.76)), (1.0, 0.30, 0.16, (0.55, 0.62, 0.95))]
    for (n0, a0, d0, t0), (n1, a1, d1, t1) in zip(pts, pts[1:]):
        if N <= n1:
            u = (N - n0) / (n1 - n0); return a0 + (a1 - a0) * u, d0 + (d1 - d0) * u, np.array([t0[i] + (t1[i] - t0[i]) * u for i in range(3)])
    return pts[-1][1], pts[-1][2], np.array(pts[-1][3])

RNG = np.random.default_rng(7)
STARS = RNG.normal(size=(260, 3)); STARS[:, 1] = np.abs(STARS[:, 1]) + 0.15; STARS /= np.linalg.norm(STARS, axis=1)[:, None]
CLOUDS = [(RNG.uniform(-300, 400), RNG.uniform(70, 110), RNG.uniform(-200, 420), RNG.uniform(10, 18)) for _ in range(26)]
L = np.array([0.45, 0.8, 0.3]); L /= np.linalg.norm(L)
LAMPC = np.array([1.0, 0.82, 0.38]); WINC = np.array([1.0, 0.78, 0.42])

class Camera:
    def __init__(self, pos, tgt, fov=58):
        self.pos = np.asarray(pos, float); f = np.asarray(tgt, float) - self.pos; f /= np.linalg.norm(f)
        up = np.array([0, 1.0, 0]) if abs(f[1]) < 0.985 else np.array([0, 0, 1.0])
        r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
        self.B = np.stack([r, u, f]); self.foc = (H / 2) / math.tan(math.radians(fov) / 2)
    def to_cam(self, P): return (np.asarray(P, float) - self.pos) @ self.B.T
    def proj(self, Pc): return np.stack([W / 2 + Pc[..., 0] / Pc[..., 2] * self.foc, H / 2 - Pc[..., 1] / Pc[..., 2] * self.foc], -1)

def draw_face(c, q, fx):
    """q: 4 projected corners of the head front (p4,p5,p7,p6 = bl, br, tr, tl in head-local). fx: expr dict"""
    p4, p5, p7, p6 = [np.asarray(v) for v in q]
    def P(s, t): return (1 - s) * (1 - t) * p4 + s * (1 - t) * p5 + s * t * p7 + (1 - s) * t * p6
    size = np.linalg.norm(p5 - p4)
    if size < 6: return
    ex = fx["expr"]; bl = fx["blink"]; lx, ly = fx["look"]
    if ex == "void":
        for sx in (0.31, 0.69):
            q_ = [P(sx + 0.09 * math.cos(a), 0.56 + 0.06 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 16)]
            c.new_path(); c.move_to(*q_[0])
            for v in q_[1:]: c.line_to(*v)
            c.close_path(); c.set_source_rgb(1, 1, 1); c.fill()
        return
    def ell(sc, tc, rs, rt, n=20):
        c.new_path()
        for k in range(n):
            a = 2 * math.pi * k / n; x, y = P(sc + rs * math.cos(a), tc + rt * math.sin(a))
            (c.move_to if k == 0 else c.line_to)(x, y)
        c.close_path()
    def line(pts, w, col):
        c.new_path(); x, y = P(*pts[0]); c.move_to(x, y)
        for pt in pts[1:]: x, y = P(*pt); c.line_to(x, y)
        c.set_source_rgb(*col); c.set_line_width(max(1, w * size)); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke()
    ink = (0.06, 0.05, 0.05)
    big = {"shock": 1.25, "scared": 1.2}.get(ex, 1.0)
    for sx in (0.31, 0.69):
        if ex in ("happy", "smile") and ex == "happy":
            line([(sx - 0.1, 0.52), (sx, 0.62), (sx + 0.1, 0.52)], 0.05, ink); continue
        ry = 0.13 * big * (1 - 0.9 * bl); rx = 0.1 * big
        if ex == "sad": ry *= 0.85
        ell(sx, 0.55, rx, max(0.01, ry)); c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgb(*ink); c.set_line_width(max(1, 0.022 * size)); c.stroke()
        if bl < 0.5:
            pr = 0.055 * (0.8 if ex == "shock" else 1.0)
            ell(sx + lx * 0.035, 0.53 + ly * 0.035, pr, pr * 1.15); c.set_source_rgb(*ink); c.fill()
            ell(sx + lx * 0.035 - 0.02, 0.56 + ly * 0.035, 0.018, 0.02); c.set_source_rgb(1, 1, 1); c.fill()
    # brows
    bt = 0.76
    for sx, d in ((0.31, -1), (0.69, 1)):
        if ex == "shock": pts = [(sx - 0.11, bt + 0.06), (sx, bt + 0.1), (sx + 0.11, bt + 0.06)]
        elif ex in ("sad", "scared"): pts = [(sx - 0.11 * d, bt + 0.06), (sx + 0.11 * d, bt - 0.03)]
        elif ex == "angry": pts = [(sx - 0.11 * d, bt - 0.04), (sx + 0.11 * d, bt + 0.05)]
        elif ex == "confused": pts = [(sx - 0.11, bt + (0.08 if d > 0 else 0)), (sx + 0.11, bt + (0.1 if d > 0 else -0.01))]
        elif ex in ("happy", "smile", "excited"): pts = [(sx - 0.11, bt), (sx, bt + 0.05), (sx + 0.11, bt)]
        else: pts = [(sx - 0.11, bt + 0.01), (sx + 0.11, bt + 0.01)]
        line(pts, 0.06, ink)
    # mouth
    mt = 0.27
    if ex in ("shock", "scared"):
        ell(0.5, mt, 0.07, 0.09); c.set_source_rgb(0.3, 0.06, 0.08); c.fill_preserve(); c.set_source_rgb(*ink); c.set_line_width(max(1, 0.02 * size)); c.stroke()
    elif ex in ("happy", "excited"):
        c.new_path(); pts = [(0.32, mt + 0.05)] + [(0.5 + 0.18 * math.cos(a), mt + 0.05 - 0.13 * math.sin(a)) for a in np.linspace(0, math.pi, 12)][::-1]
        x, y = P(*pts[0]); c.move_to(x, y)
        for pt in pts[1:]: x, y = P(*pt); c.line_to(x, y)
        c.close_path(); c.set_source_rgb(0.35, 0.07, 0.09); c.fill_preserve(); c.set_source_rgb(*ink); c.set_line_width(max(1, 0.02 * size)); c.stroke()
    elif ex == "smile": line([(0.36, mt + 0.04), (0.5, mt - 0.03), (0.64, mt + 0.04)], 0.045, ink)
    elif ex == "sad": line([(0.37, mt - 0.03), (0.5, mt + 0.03), (0.63, mt - 0.03)], 0.045, ink)
    elif ex == "confused": line([(0.38, mt), (0.5, mt + 0.02), (0.62, mt - 0.03)], 0.045, ink)
    else: line([(0.4, mt), (0.6, mt)], 0.045, ink)

def clip_near(pc, near=0.08):
    out = []; n = len(pc)
    for i in range(n):
        a, b = pc[i], pc[(i + 1) % n]; ia, ib = a[2] > near, b[2] > near
        if ia: out.append(a)
        if ia != ib:
            t = (near - a[2]) / (b[2] - a[2]); out.append(a + (b - a) * t)
    return out

def occluded(p0, p1, occ):
    if occ is None or not len(occ): return False
    d = p1 - p0; d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    t1 = (occ[:, :3] - p0) / d; t2 = (occ[:, 3:] - p0) / d
    tmin = np.minimum(t1, t2).max(1); tmax = np.maximum(t1, t2).min(1)
    return bool(np.any((tmax >= np.maximum(tmin, 0)) & (tmin <= 0.985)))

def render(static, dyn, cam, N, lampI, lamp_pos, extra_glows=(), fog_d=220.0, far=330.0, clouds=True, occ=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    top, bot = sky_cols(N)
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(0.62, *bot); g.add_color_stop_rgb(1, *bot)
    c.rectangle(0, 0, W, H); c.set_source(g); c.fill()
    if N > 0.55:  # stars + moon
        sc = STARS @ cam.B.T; ok = sc[:, 2] > 0.05; pp = cam.proj(sc[ok]); a = min(1, (N - 0.55) / 0.3)
        for (x, y), k in zip(pp, range(ok.sum())):
            if 0 <= x < W and 0 <= y < H: c.arc(x, y, 1.6 + (k % 3) * 0.9, 0, 6.3); c.set_source_rgba(1, 1, 0.95, a * (0.5 + 0.5 * ((k * 37) % 10) / 10)); c.fill()
        mc = cam.to_cam(cam.pos + np.array([-0.5, 0.45, 0.75]) * 500)
        if mc[2] > 0:
            x, y = cam.proj(mc)
            gg = cairo.RadialGradient(x, y, 10, x, y, 200); gg.add_color_stop_rgba(0, 0.9, 0.92, 1, 0.35 * a); gg.add_color_stop_rgba(1, 0.9, 0.92, 1, 0)
            c.arc(x, y, 200, 0, 6.3); c.set_source(gg); c.fill(); c.arc(x, y, 48, 0, 6.3); c.set_source_rgba(0.97, 0.96, 0.9, a); c.fill()
    if clouds and N < 0.8:
        a = 1 - N / 0.8; ccol = (1.0, 0.97, 0.92) if N < 0.3 else (1.0, 0.82, 0.72)
        for (x, y, z, r) in CLOUDS:
            pc = cam.to_cam([x, y, z])
            if pc[2] < 5: continue
            px, py = cam.proj(pc); rr = r * cam.foc / pc[2]
            if rr < 3 or px < -3 * rr or px > W + 3 * rr: continue
            for dx, dy, k in ((-1.1, 0.2, 0.75), (0, -0.2, 1.0), (1.1, 0.15, 0.8), (0.5, 0.35, 0.7), (-0.5, 0.4, 0.7)):
                c.arc(px + dx * rr, py + dy * rr, rr * k, 0, 6.3)
            c.set_source_rgba(*ccol, 0.92 * a); c.fill()
            c.arc(px, py + 0.45 * rr, rr * 0.9, 0, 6.3); c.set_source_rgba(0.85, 0.8, 0.85, 0.25 * a); c.fill()
    # ground plane
    amb, dif, tint = light_params(N)
    ground = np.array([[-2000, 0, -2000], [2000, 0, -2000], [2000, 0, 2000], [-2000, 0, 2000.0]])
    gc = clip_near(list(cam.to_cam(ground)))
    if len(gc) >= 3:
        pts = cam.proj(np.array(gc)); c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.close_path(); gcol = np.array([0.42, 0.66, 0.36]) * (amb + dif * L[1]) * tint
        gg = cairo.LinearGradient(0, H / 2 - cam.B[2][1] * cam.foc, 0, H)
        hz = np.array(bot); gg.add_color_stop_rgb(0, *hz); gg.add_color_stop_rgb(0.18, *(gcol * 0.6 + hz * 0.4)); gg.add_color_stop_rgb(1, *gcol)
        c.set_source(gg); c.fill()
    # merge static + dynamic
    if dyn is not None and len(dyn["FI"]):
        off = len(static["V"]); FId = dyn["FI"].copy(); FId[FId >= 0] += off
        A = {k: np.concatenate([static[k], dyn[k]]) for k in ("FN", "FC", "COL", "ET", "EK", "OC", "ORD", "SM", "FL")}
        A["V"] = np.concatenate([static["V"], dyn["V"]]); A["FI"] = np.concatenate([static["FI"], FId]); A["FX"] = dyn["FX"]
    else: A = static
    Vc = cam.to_cam(A["V"]); P2 = cam.proj(np.where(Vc[:, 2:3] > 0.08, Vc, 1))
    FI = A["FI"]; valid = FI >= 0; zs = np.where(valid, Vc[np.maximum(FI, 0), 2], -1e9)
    fd = np.linalg.norm(A["FC"] - cam.pos, axis=1)
    front = A["FL"] | (np.einsum("ij,ij->i", A["FN"], cam.pos - A["FC"]) > 0)
    cen_c = cam.to_cam(A["FC"]); inview = (zs.max(1) > 0.08) & (np.abs(cen_c[:, 0]) < cen_c[:, 2] * 1.1 + 25) & (fd < far)
    vis = np.where(front & inview)[0]
    od = np.linalg.norm(A["OC"][vis] - cam.pos, axis=1); od = np.where(A["FL"][vis], 1e9 + fd[vis], od)
    sec = np.where(A["SM"][vis] == 1, -fd[vis], A["ORD"][vis])
    order = vis[np.lexsort((sec, -od))]
    # shading
    lam = np.clip(A["FN"] @ L, 0, 1); col = A["COL"] * (amb + dif * lam)[:, None] * tint
    ET = A["ET"]; wN = np.clip((N - 0.2) / 0.6, 0, 1)
    w = ET == 1; col[w] = col[w] * (1 - wN) + WINC * wN * 0.95
    lp = ET == 2; I = np.clip(lampI[A["EK"][lp]], 0, 1.2)[:, None]
    col[lp] = np.array([0.28, 0.30, 0.36]) * (1 - np.minimum(I, 1)) * (amb + 0.2) + np.minimum(1, LAMPC * (0.6 + 0.6 * I)) * np.minimum(I, 1)
    hl = ET == 3; col[hl] = col[hl] * (1 - wN) + np.array([1, 0.95, 0.8]) * wN
    fog = 1 - np.exp(-fd / fog_d); fog = np.where(ET >= 2, fog * 0.4, fog)
    col = col * (1 - fog[:, None]) + np.array(bot)[None, :] * fog[:, None]
    col = np.clip(col, 0, 1)
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(0.8)
    for i in order:
        idx = FI[i][FI[i] >= 0]
        if (Vc[idx, 2] > 0.08).all(): pts = P2[idx]
        else:
            cl = clip_near(list(Vc[idx]))
            if len(cl) < 3: continue
            pts = cam.proj(np.array(cl))
        c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.close_path(); c.set_source_rgb(*col[i]); c.fill_preserve(); c.stroke()
        if ET[i] == 4 and len(pts) == 4 and A.get("FX"): draw_face(c, pts, A["FX"][A["EK"][i]])
    # lamp glows
    c.set_operator(cairo.OPERATOR_ADD)
    gl = [(lamp_pos[k], lampI[k], 2.6) for k in range(len(lamp_pos)) if lampI[k] > 0.02] + list(extra_glows)
    vis_g = 0.35 + 0.65 * N
    for p, I, R in gl:
        pc = cam.to_cam(p)
        if pc[2] < 0.5: continue
        x, y = cam.proj(pc); r = R * (0.8 + 0.6 * min(I, 1.3)) * cam.foc / pc[2]
        if r < 1 or x < -r or x > W + r or y < -r or y > H + r: continue
        if occluded(cam.pos, np.asarray(p, float), occ): continue
        a = min(1, I) * vis_g * (1 - 0.5 * (1 - math.exp(-pc[2] / fog_d)))
        gg = cairo.RadialGradient(x, y, 0, x, y, r); gg.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.8 * a); gg.add_color_stop_rgba(0.3, 1, 0.7, 0.3, 0.3 * a); gg.add_color_stop_rgba(1, 1, 0.6, 0.2, 0)
        c.arc(x, y, r, 0, 6.3); c.set_source(gg); c.fill()
    c.set_operator(cairo.OPERATOR_OVER)
    surf.flush()
    img = np.ndarray((H, W, 4), np.uint8, surf.get_data()).copy()
    # bloom
    small = cv2.resize(img[:, :, :3], (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    br = np.clip(small - 175, 0, 255) * 1.6
    bl = cv2.GaussianBlur(br, (0, 0), 6) + cv2.GaussianBlur(br, (0, 0), 18)
    up = cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR)
    img[:, :, :3] = np.clip(img[:, :, :3].astype(np.float32) + up * (0.35 + 0.5 * N), 0, 255).astype(np.uint8)
    return img
