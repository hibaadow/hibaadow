"""PAINT PUPPET: a free 2.5D animation engine for painted illustrations (numpy + OpenCV + Pillow + ffmpeg).

The painting itself is deformed, so the oil-paint texture is preserved:
  * Part      a soft-masked region of the image (polygon or ellipse, feathered) with a pivot ("bone").
              Parts can have a parent, so a hand follows its forearm, which follows the elbow.
              motion(t) -> (angle_deg, dx, dy, sx, sy) relative to the pivot.
  * Field     secondary motion as a displacement field (hair sway, breathing, cloth ripple).
  * Face rig  blink (lid squash), lip-sync (lower-lip drop + mouth interior) driven by an audio envelope.
  * Effects   drawn on top after warping: steam/smoke particles, candle flicker glow, sparkles.
  * Camera    gentle cinematic push/pan applied last.
Every frame builds one backward map (dst -> src) and calls cv2.remap once, so it is fast enough on an Intel Mac.
"""
import math
import subprocess
import numpy as np
import cv2


# ---------------------------------------------------------------- masks
def poly_mask(shape, pts, feather=10):
    m = np.zeros(shape[:2], np.float32)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 1.0)
    if feather: m = cv2.GaussianBlur(m, (0, 0), feather)
    return m


def ellipse_mask(shape, c, axes, feather=10, angle=0):
    m = np.zeros(shape[:2], np.float32)
    cv2.ellipse(m, (int(c[0]), int(c[1])), (int(axes[0]), int(axes[1])), angle, 0, 360, 1.0, -1)
    if feather: m = cv2.GaussianBlur(m, (0, 0), feather)
    return m


def radial_taper(shape, pivot, r0, r1):
    """0 at the pivot, 1 beyond r1: stops a rotating limb from tearing at its joint"""
    h, w = shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot(xx - pivot[0], yy - pivot[1])
    u = np.clip((d - r0) / max(1e-6, r1 - r0), 0, 1)
    return u * u * (3 - 2 * u)


def smooth(u):
    u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- rig
class Part:
    def __init__(self, name, mask, pivot, motion, parent=None):
        self.name, self.mask, self.pivot, self.motion, self.parent = name, mask, pivot, motion, parent


class Field:
    """secondary motion: fn(t, X, Y) -> (dx, dy) arrays, applied where mask is 1"""
    def __init__(self, name, mask, fn):
        self.name, self.mask, self.fn = name, mask, fn


def inverse_affine(X, Y, pivot, ang, dx, dy, sx=1.0, sy=1.0):
    """for output coords X,Y, where did that pixel come from under rotate/scale about pivot then translate"""
    px, py = pivot
    x, y = X - px - dx, Y - py - dy
    a = -math.radians(ang); c, s = math.cos(a), math.sin(a)
    xr, yr = x * c - y * s, x * s + y * c
    return xr / sx + px, yr / sy + py


class Puppet:
    def __init__(self, image_bgr):
        self.img = image_bgr
        self.h, self.w = image_bgr.shape[:2]
        self.Y, self.X = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.parts, self.fields, self.faces, self.effects = [], [], [], []
        self.camera = lambda t: (self.w / 2, self.h / 2, 1.0)

    def add(self, part): self.parts.append(part); return part
    def field(self, f): self.fields.append(f); return f

    def _chain(self, p):
        out = []
        while p: out.append(p); p = p.parent
        return out                                  # child first ... root last

    def source_map(self, t):
        SX, SY = self.X.copy(), self.Y.copy()
        # fields first (secondary motion), then parts: undo the root's motion first, then each child's (backward mapping)
        for f in self.fields:
            dx, dy = f.fn(t, self.X, self.Y)
            SX -= f.mask * dx; SY -= f.mask * dy
        for p in sorted(self.parts, key=lambda q: len(self._chain(q))):
            ang, dx, dy, sx, sy = p.motion(t)
            if ang == 0 and dx == 0 and dy == 0 and sx == 1 and sy == 1: continue
            px, py = p.pivot
            ix, iy = inverse_affine(SX, SY, (px, py), ang, dx, dy, sx, sy)
            SX = SX + p.mask * (ix - SX); SY = SY + p.mask * (iy - SY)
        for f in self.faces:
            SX, SY = f.warp(t, SX, SY, self.X, self.Y)
        return SX, SY

    def frame(self, t):
        SX, SY = self.source_map(t)
        out = cv2.remap(self.img, SX.astype(np.float32), SY.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        for f in self.faces: out = f.paint(t, out)
        for e in self.effects: out = e(t, out)
        cx, cy, z = self.camera(t)
        if z != 1.0 or cx != self.w / 2 or cy != self.h / 2:
            M = np.float32([[z, 0, self.w / 2 - cx * z], [0, z, self.h / 2 - cy * z]])
            out = cv2.warpAffine(out, M, (self.w, self.h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        return out


# ---------------------------------------------------------------- face rig
class Face:
    """blink = vertical squash of the lids toward the lash line; lip-sync = lower lip pulled down + dark mouth interior"""
    def __init__(self, shape, eyes, mouth, blink_times=(), env=None, lid_h=14, mouth_w=26, open_px=9, mouth_col=(52, 30, 92)):
        self.eyes, self.mouth, self.blinks, self.env = eyes, mouth, list(blink_times), env
        self.lid_h, self.mw, self.open_px, self.col = lid_h, mouth_w, open_px, mouth_col
        self.eye_masks = [ellipse_mask(shape, e, (lid_h * 2.2, lid_h * 1.6), feather=4) for e in eyes]
        self.lip_mask = ellipse_mask(shape, (mouth[0], mouth[1] + 12), (mouth_w * 1.3, 16), feather=5)

    def blink_amt(self, t):
        a = 0.0
        for b in self.blinks:
            u = (t - b) / 0.18
            if 0 <= u <= 1: a = max(a, math.sin(math.pi * u))
        return a

    def open_amt(self, t):
        return float(self.env(t)) if self.env else 0.0

    def warp(self, t, SX, SY, X, Y):
        b = self.blink_amt(t)
        if b > 0:
            for (ex, ey), m in zip(self.eyes, self.eye_masks):
                # pull the upper lid down: sample from above the eye
                SY = SY - m * b * self.lid_h * np.clip((ey + self.lid_h - Y) / (2 * self.lid_h), 0, 1)
        o = self.open_amt(t)
        if o > 0.02:
            SY = SY - self.lip_mask * o * self.open_px * np.clip((Y - self.mouth[1]) / 14.0, 0, 1)
        return SX, SY

    def paint(self, t, img):
        o = self.open_amt(t)
        if o > 0.05:
            ov = img.copy()
            cv2.ellipse(ov, (int(self.mouth[0]), int(self.mouth[1] + 2 + o * self.open_px * 0.35)),
                        (int(self.mw * (0.55 + 0.25 * o)), max(1, int(o * self.open_px * 0.55))), 0, 0, 360, self.col, -1)
            ov = cv2.GaussianBlur(ov, (0, 0), 1.2)
            cy = self.mouth[1] + 2 + o * self.open_px * 0.35
            m = ellipse_mask(img.shape, (self.mouth[0], cy), (self.mw * (0.55 + 0.25 * o), max(1, o * self.open_px * 0.55)), feather=1.5)[..., None]
            img = (img * (1 - m * 0.85) + ov * m * 0.85).astype(np.uint8)
        return img


# ---------------------------------------------------------------- effects
def steam(origin, width=140, rise=420, n=26, seed=3, strength=0.5):
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 1, n); xo = rng.uniform(-width / 2, width / 2, n); sp = rng.uniform(0.25, 0.4, n); sz = rng.uniform(28, 60, n)
    def fx(t, img):
        ov = np.zeros_like(img, dtype=np.float32); a = np.zeros(img.shape[:2], np.float32)
        for k in range(n):
            u = (ph[k] + t * sp[k]) % 1.0
            x = origin[0] + xo[k] * (1 - 0.4 * u) + 40 * math.sin(6 * u + k) * u
            y = origin[1] - u * rise
            r = sz[k] * (0.6 + 1.4 * u)
            al = strength * math.sin(math.pi * u) ** 1.5
            cv2.circle(a, (int(x), int(y)), int(r), al, -1)
        a = cv2.GaussianBlur(a, (0, 0), 18)
        a = np.clip(a, 0, 0.55)[..., None]
        return (img * (1 - a) + np.array([240, 244, 250], np.float32) * a).astype(np.uint8)
    return fx


def candle(pos, radius=70, color=(120, 200, 255), seed=0):
    def fx(t, img):
        fl = 0.75 + 0.15 * math.sin(t * 17 + seed) + 0.1 * math.sin(t * 31 + 2 * seed)
        g = np.zeros(img.shape[:2], np.float32)
        cv2.circle(g, (int(pos[0]), int(pos[1])), int(radius * (0.9 + 0.1 * fl)), 1.0, -1)
        g = cv2.GaussianBlur(g, (0, 0), radius / 2.5)[..., None] * 0.22 * fl
        return np.clip(img + g * np.array(color, np.float32), 0, 255).astype(np.uint8)
    return fx


# ---------------------------------------------------------------- export
def render(puppet, seconds, out, fps=30, audio=None, size=(1920, 1080)):
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-"]
    if audio: cmd += ["-i", audio, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(int(seconds * fps)):
        f = puppet.frame(i / fps)
        if (f.shape[1], f.shape[0]) != size: f = cv2.resize(f, size, interpolation=cv2.INTER_CUBIC)
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
