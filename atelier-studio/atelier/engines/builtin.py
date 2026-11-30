"""Built-in 'living painting' animator (CPU only, no models, no downloads).

It never repaints the character. Every frame is your original artwork, gently
re-sampled through a smooth displacement field:

* idle head sway + nods that follow the speech rhythm
* breathing in the chest/shoulders
* natural random blinking (eyelid skin is stretched down over the eye)
* jaw drop + painted mouth interior driven by the voice audio (lip sync)
* smile / frown via mouth-corner lift
* camera moves (push in, pull out, pan, handheld drift)
* atmosphere overlays: dust motes, rain, snow, fireflies, candle flicker,
  film grain, vignette

Faces are located by three points you click in the UI (left eye, right eye,
mouth centre), stored normalised 0..1 so they survive any resize. This works
on oil paintings and stylised 3D characters where face detectors often fail.
"""
from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass, field

import cv2
import numpy as np
from PIL import Image, ImageOps


# ------------------------------------------------------------------ settings
@dataclass
class Motion:
    camera: str = "slow_push"      # static|slow_push|slow_pull|pan_left|pan_right|drift
    camera_amount: float = 1.0
    head: float = 1.0              # idle head motion intensity (0 = still)
    breathing: float = 1.0
    blink: bool = True
    smile: float = 0.0             # -1 frown .. +1 smile
    jaw: float = 1.0               # lip-sync jaw strength
    eye_scale: float = 1.0         # >1 for big cartoon eyes
    mouth_scale: float = 1.0
    mouth_color: tuple[int, int, int] | None = None  # override interior colour
    teeth: bool = True
    seed: int = 7

    @classmethod
    def from_dict(cls, d: dict | None) -> "Motion":
        d = dict(d or {})
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        if known.get("mouth_color") is not None:
            known["mouth_color"] = tuple(known["mouth_color"])
        return cls(**known)


@dataclass
class Face:
    left_eye: tuple[float, float]
    right_eye: tuple[float, float]
    mouth: tuple[float, float]

    @classmethod
    def from_dict(cls, d: dict | None) -> "Face | None":
        if not d or not all(d.get(k) for k in ("left_eye", "right_eye", "mouth")):
            return None
        return cls(tuple(d["left_eye"]), tuple(d["right_eye"]), tuple(d["mouth"]))


@dataclass
class RenderSpec:
    image: str
    out_path: str
    width: int = 1080
    height: int = 1920
    fps: int = 24
    duration: float = 6.0
    fit: str = "contain_blur"      # contain_blur | cover | contain
    face: Face | None = None
    motion: Motion = field(default_factory=Motion)
    effects: list[str] = field(default_factory=list)
    mouth_curve: np.ndarray | None = None   # per-frame openness 0..1
    talk_curve: np.ndarray | None = None    # per-frame 'is speaking' 0..1 (for nods)


# ------------------------------------------------------------------ helpers
def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * min(max(t, 0.0), 1.0))


def load_art(path: str) -> np.ndarray:
    img = Image.open(path)
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (0, 0, 0, 255))
        bg.alpha_composite(img)
        img = bg
    return np.asarray(img.convert("RGB")).astype(np.float32)


def compose_canvas(art: np.ndarray, W: int, H: int, fit: str):
    """Place artwork on the canvas. Returns (canvas, scale, offset_x, offset_y)."""
    h, w = art.shape[:2]
    s_cover, s_contain = max(W / w, H / h), min(W / w, H / h)
    if fit == "cover":
        s = s_cover
        canvas = None
    else:
        s = s_contain
        if fit == "contain":
            canvas = np.zeros((H, W, 3), np.float32)
        else:  # contain_blur: soft, darkened copy of the art fills the bars
            bw, bh = int(round(w * s_cover)), int(round(h * s_cover))
            bg = cv2.resize(art, (bw, bh), interpolation=cv2.INTER_AREA)
            x0, y0 = (bw - W) // 2, (bh - H) // 2
            bg = bg[y0:y0 + H, x0:x0 + W]
            k = int(max(W, H) * 0.06) | 1
            small = cv2.resize(bg, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
            bg = cv2.resize(cv2.GaussianBlur(small, (k // 4 | 1, k // 4 | 1), 0), (W, H))
            canvas = bg * 0.72
    nw, nh = int(round(w * s)), int(round(h * s))
    interp = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
    fg = cv2.resize(art, (nw, nh), interpolation=interp)
    ox, oy = (W - nw) // 2, (H - nh) // 2
    if canvas is None:
        return fg[-oy:-oy + H, -ox:-ox + W].copy(), s, ox, oy
    canvas[oy:oy + nh, ox:ox + nw] = fg
    return canvas, s, ox, oy


class _Rig:
    """Face geometry in canvas pixels plus a face-aligned frame (ex, ey)."""

    def __init__(self, face: Face, art_w, art_h, s, ox, oy):
        def to_px(p):
            return np.array([p[0] * art_w * s + ox, p[1] * art_h * s + oy], np.float32)

        self.le, self.re, self.m = to_px(face.left_eye), to_px(face.right_eye), to_px(face.mouth)
        if self.le[0] > self.re[0]:
            self.le, self.re = self.re, self.le
        v = self.re - self.le
        self.d = float(np.hypot(*v)) or 1.0
        self.ex = v / self.d                                  # along eye line
        self.ey = np.array([-self.ex[1], self.ex[0]], np.float32)  # down the face
        if np.dot(self.m - (self.le + self.re) / 2, self.ey) < 0:
            self.ey = -self.ey
        self.eyes_mid = (self.le + self.re) / 2
        # vertical eye->mouth distance in eye-distance units
        self.k = max(0.5, float(np.dot(self.m - self.eyes_mid, self.ey)) / self.d)
        self.pivot = self.m + self.ey * (0.9 * self.k * self.d)   # neck
        self.head_c = self.eyes_mid + self.ey * (0.25 * self.k * self.d)

    def calibrate_eyes(self, base: np.ndarray):
        """Measure each eye's half-width / half-height (in units of d) by walking
        out from its centre until the colour matches nearby skin. Works for
        realistic and cartoon proportions alike."""
        H, W = base.shape[:2]

        def px(p):
            return base[int(np.clip(p[1], 0, H - 1)), int(np.clip(p[0], 0, W - 1))]

        sizes = []
        for eye in (self.le, self.re):
            skin = np.median([px(eye + self.ey * self.d * f + self.ex * self.d * g)
                              for f in (0.45, 0.55, 0.65) for g in (-0.1, 0, 0.1)], axis=0)

            def walk(direction, limit):
                run = 0
                for step in range(1, int(limit * self.d)):
                    c = px(eye + direction * step)
                    run = run + 1 if np.linalg.norm(c - skin) < 38 else 0
                    if run >= max(2, int(self.d * 0.015)):
                        return (step - run) / self.d
                return None

            up = walk(-self.ey, 0.45)
            side = [walk(self.ex, 0.6), walk(-self.ex, 0.6)]
            side = [v for v in side if v is not None]
            eh = float(np.clip(up, 0.07, 0.4)) if up is not None else 0.15
            ew = float(np.clip(min(side), 0.15, 0.55)) if side else 0.3
            sizes.append((ew, eh))
        self.eye_sizes = sizes

    def local(self, X, Y, origin):
        dx, dy = X - origin[0], Y - origin[1]
        return ((dx * self.ex[0] + dy * self.ex[1]) / self.d,
                (dx * self.ey[0] + dy * self.ey[1]) / self.d)

    def to_img(self, lx, ly):
        """Face-local displacement (units of d) -> image dx, dy."""
        return ((lx * self.ex[0] + ly * self.ey[0]) * self.d,
                (lx * self.ex[1] + ly * self.ey[1]) * self.d)


# --------------------------------------------------------------- motion curves
def _blink_curve(n, fps, rng):
    c = np.zeros(n)
    t = rng.uniform(0.6, 2.0)
    while t < n / fps:
        dur = rng.uniform(0.2, 0.3)
        i0 = int(t * fps)
        steps = max(5, int(dur * fps))
        shape = np.sin(np.linspace(0, np.pi, steps)) ** 0.7
        c[i0:i0 + steps] = np.maximum(c[i0:i0 + steps], shape[: len(c[i0:i0 + steps])])
        # occasional double blink
        t += dur + (0.25 if rng.random() < 0.15 else rng.uniform(2.2, 5.5))
    return c


def _camera(motion: Motion, t: float, dur: float, W, H, focus, rng_phase):
    a = motion.camera_amount
    p = _ease(t / max(dur, 1e-3))
    cx, cy = W / 2, H / 2
    fx, fy = focus
    zoom, px, py = 1.0, 0.0, 0.0
    if motion.camera == "slow_push":
        zoom = 1.0 + 0.08 * a * p
        px, py = (fx - cx) * 0.25 * p * a, (fy - cy) * 0.25 * p * a
    elif motion.camera == "slow_pull":
        zoom = 1.0 + 0.08 * a * (1 - p)
        px, py = (fx - cx) * 0.25 * (1 - p) * a, (fy - cy) * 0.25 * (1 - p) * a
    elif motion.camera in ("pan_left", "pan_right"):
        zoom = 1.0 + 0.07 * a
        sgn = 1 if motion.camera == "pan_right" else -1
        px = sgn * (p - 0.5) * W * 0.05 * a
    elif motion.camera == "drift":
        zoom = 1.035 + 0.01 * math.sin(t * 0.21 + rng_phase)
        px = W * 0.006 * a * (math.sin(t * 0.37 + rng_phase) + 0.5 * math.sin(t * 0.83))
        py = H * 0.004 * a * (math.sin(t * 0.29 + 2 * rng_phase) + 0.5 * math.sin(t * 0.71))
    return zoom, px, py


# ------------------------------------------------------------------ effects
class _Effects:
    def __init__(self, names, W, H, fps, seed):
        self.names = set(names or [])
        self.W, self.H, self.fps = W, H, fps
        self.rng = np.random.default_rng(seed + 101)
        r = self.rng
        self.dust = r.uniform(0, 1, (70, 5))      # x, y, size, phase, speed
        self.snow = r.uniform(0, 1, (160, 4))
        self.flies = r.uniform(0, 1, (26, 4))
        self.rain = r.uniform(0, 1, (260, 3))
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r2 = ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2
        self.vignette = (1 - 0.38 * _smoothstep(0.35, 1.5, r2))[..., None]

    def apply(self, frame: np.ndarray, t: float) -> np.ndarray:
        W, H = self.W, self.H
        unit = min(W, H) / 1080
        if "candle_flicker" in self.names:
            f = 1 + 0.035 * (math.sin(t * 7.3) * 0.5 + math.sin(t * 13.1 + 1) * 0.3 + math.sin(t * 2.1) * 0.6)
            frame = frame * np.array([f * 1.02, f, f * 0.95], np.float32)
        glow = None
        if self.names & {"dust", "snow", "fireflies", "rain"}:
            glow = np.zeros((H, W), np.float32)
        if "dust" in self.names:
            for x, y, s, ph, sp in self.dust:
                px = (x * W + math.sin(t * 0.3 * sp + ph * 6) * 40 * unit + t * 6 * unit) % W
                py = (y * H - t * (8 + 14 * sp) * unit + math.sin(t * 0.5 + ph * 9) * 20 * unit) % H
                b = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * (1 + sp * 2) + ph * 10))
                cv2.circle(glow, (int(px), int(py)), max(1, int((1 + 2.5 * s) * unit)), 90 * b, -1, cv2.LINE_AA)
        if "snow" in self.names:
            for x, y, s, ph in self.snow:
                px = (x * W + math.sin(t * 0.8 + ph * 6) * 25 * unit) % W
                py = (y * H + t * (40 + 80 * s) * unit) % H
                cv2.circle(glow, (int(px), int(py)), max(1, int((1.5 + 4 * s) * unit)), 150 + 80 * s, -1, cv2.LINE_AA)
        if "fireflies" in self.names:
            for x, y, ph, sp in self.flies:
                px = x * W + math.sin(t * (0.4 + sp * 0.5) + ph * 9) * W * 0.06
                py = y * H + math.cos(t * (0.3 + sp * 0.4) + ph * 5) * H * 0.04
                b = max(0.0, math.sin(t * (1.2 + sp) + ph * 12)) ** 2
                cv2.circle(glow, (int(px), int(py)), max(2, int(5 * unit)), 255 * b, -1, cv2.LINE_AA)
        if "rain" in self.names:
            ln = 38 * unit
            for x, y, s in self.rain:
                px = (x * W + t * 120 * unit) % W
                py = (y * H + t * (900 + 500 * s) * unit) % H
                cv2.line(glow, (int(px), int(py)), (int(px - ln * 0.18), int(py - ln)), 60 + 50 * s, 1, cv2.LINE_AA)
        if glow is not None:
            glow = cv2.GaussianBlur(glow, (0, 0), 1.6 * unit + 0.4)
            tint = np.array([1.0, 0.93, 0.78], np.float32) if self.names & {"dust", "fireflies"} \
                else np.array([0.92, 0.96, 1.0], np.float32)
            frame = frame + glow[..., None] * tint * (1 - frame / 300)
        if "vignette" in self.names:
            frame = frame * self.vignette
        if "film_grain" in self.names:
            g = self.rng.standard_normal((H // 2, W // 2)).astype(np.float32)
            g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
            frame = frame + g[..., None] * 5.0
        return frame


EFFECTS = {
    "dust": "Floating dust motes in warm light",
    "fireflies": "Fireflies",
    "snow": "Falling snow",
    "rain": "Rain streaks",
    "candle_flicker": "Candle / fireplace light flicker",
    "film_grain": "Film grain",
    "vignette": "Soft vignette",
}
CAMERAS = ["static", "slow_push", "slow_pull", "pan_left", "pan_right", "drift"]


# ------------------------------------------------------------------ renderer
def render(spec: RenderSpec, progress=None) -> str:
    W, H, fps = spec.width, spec.height, spec.fps
    W -= W % 2
    H -= H % 2
    art = load_art(spec.image)
    base, s, ox, oy = compose_canvas(art, W, H, spec.fit)
    mo = spec.motion
    rng = np.random.default_rng(mo.seed)
    n = max(1, int(round(spec.duration * fps)))
    rig = _Rig(spec.face, art.shape[1], art.shape[0], s, ox, oy) if spec.face else None
    if rig is not None:
        rig.calibrate_eyes(base)

    mouth = np.zeros(n) if spec.mouth_curve is None else np.pad(spec.mouth_curve, (0, max(0, n - len(spec.mouth_curve))))[:n]
    talk = np.zeros(n) if spec.talk_curve is None else np.pad(spec.talk_curve, (0, max(0, n - len(spec.talk_curve))))[:n]
    talk_s = np.convolve(talk, np.ones(9) / 9, mode="same")
    blinks = _blink_curve(n, fps, rng) if (rig and mo.blink) else np.zeros(n)
    ph = rng.uniform(0, 2 * np.pi, 6)
    effects = _Effects(spec.effects, W, H, fps, mo.seed)
    focus = tuple(rig.head_c) if rig else (W / 2, H / 2)

    # mouth interior colour: darkened, reddened sample of the lips
    if rig is not None:
        mx, my = int(np.clip(rig.m[0], 0, W - 1)), int(np.clip(rig.m[1], 0, H - 1))
        r = max(1, int(rig.d * 0.04))
        lip = base[max(0, my - r):my + r + 1, max(0, mx - r):mx + r + 1].reshape(-1, 3).mean(0)
        interior = np.array(mo.mouth_color, np.float32) if mo.mouth_color else \
            np.clip(lip * np.array([0.42, 0.2, 0.2]) + np.array([18, 4, 6]), 0, 255)
        teeth_col = np.clip(np.array([236, 228, 214], np.float32) * 0.85 + lip * 0.1, 0, 255)

    half = 2  # global displacement solved at 1/2 resolution, then upsampled
    gy, gx = np.mgrid[0:H:half, 0:W:half].astype(np.float32)
    fy_full, fx_full = np.mgrid[0:H, 0:W].astype(np.float32)

    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", spec.out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(n):
            t = i / fps
            zoom, px, py = _camera(mo, t, spec.duration, W, H, focus, ph[0])
            cx, cy = W / 2, H / 2

            def cam(X, Y):
                return cx + (X - cx) / zoom + px, cy + (Y - cy) / zoom + py

            QX, QY = cam(gx, gy)
            DX = np.zeros_like(QX)
            DY = np.zeros_like(QY)
            o = float(mouth[i]) * mo.jaw
            if rig is not None:
                d = rig.d
                # --- head: rotation about the neck + small nods / sway
                ang = math.radians(1.8 * mo.head) * (0.6 * math.sin(2 * math.pi * 0.11 * t + ph[1])
                                                     + 0.4 * math.sin(2 * math.pi * 0.27 * t + ph[2]))
                ang += math.radians(1.2 * mo.head) * talk_s[i] * math.sin(2 * math.pi * 0.6 * t + ph[3])
                nod = 0.02 * mo.head * (math.sin(2 * math.pi * 0.17 * t + ph[4])) + 0.03 * mo.head * talk_s[i] * (
                    0.5 + 0.5 * math.sin(2 * math.pi * 1.7 * t))
                breath = mo.breathing * math.sin(2 * math.pi * t / 4.2 + ph[5])
                hx, hy = rig.local(QX, QY, rig.head_c)
                r_head = np.sqrt((hx / 1.45) ** 2 + (hy / (1.25 + 0.6 * rig.k)) ** 2)
                w_head = 1 - _smoothstep(0.85, 1.6, r_head)
                ca, sa = math.cos(ang), math.sin(ang)
                rx, ry = QX - rig.pivot[0], QY - rig.pivot[1]
                rot_x = rig.pivot[0] + ca * rx - sa * ry - QX
                rot_y = rig.pivot[1] + sa * rx + ca * ry - QY
                lift = -0.012 * breath  # head rides up with each breath
                tx, ty = rig.to_img(0.0, nod + lift)
                DX += w_head * (rot_x + tx)
                DY += w_head * (rot_y + ty)
                # --- breathing: chest/shoulders rise and expand slightly
                bx, by = rig.local(QX, QY, rig.m + rig.ey * (2.6 * d))
                w_chest = np.exp(-(bx / 2.4) ** 2 - (by / 1.8) ** 2) * (1 - w_head)
                cdx, cdy = rig.to_img(bx * 0.012 * breath, -0.035 * breath * np.ones_like(bx))
                DX += w_chest * cdx
                DY += w_chest * cdy
                # --- smile: lift mouth corners + cheeks
                if abs(mo.smile) > 1e-3:
                    mxl, myl = rig.local(QX, QY, rig.m)
                    mw = 0.3 * mo.mouth_scale
                    bump = (np.exp(-(((mxl - mw) / 0.14) ** 2) - (myl / 0.12) ** 2)
                            + np.exp(-(((mxl + mw) / 0.14) ** 2) - (myl / 0.12) ** 2))
                    sdx, sdy = rig.to_img(np.zeros_like(bump), -0.05 * mo.smile * bump)
                    DX += sdx
                    DY += sdy
            # upsample the smooth field and resolve source coordinates
            DXf = cv2.resize(DX, (W, H), interpolation=cv2.INTER_LINEAR)
            DYf = cv2.resize(DY, (W, H), interpolation=cv2.INTER_LINEAR)
            QXf, QYf = cam(fx_full, fy_full)
            S0x, S0y = QXf - DXf, QYf - DYf          # content coords before jaw/eyes
            SX, SY = S0x.copy(), S0y.copy()
            mouth_mask = None
            teeth = None
            if rig is not None:
                # --- jaw drop (lip sync): everything below the lip line moves down
                J = 0.2 * o * mo.mouth_scale
                if J > 0.004:
                    lx, ly = rig.local(S0x, S0y, rig.m)
                    wx = np.exp(-(lx / 0.75) ** 2)
                    wy = _smoothstep(-0.02, 0.02, ly) * (1 - _smoothstep(1.0, 1.9, ly))
                    w_jaw = wx * wy
                    jdx, jdy = rig.to_img(0.0, J)
                    SX -= w_jaw * jdx
                    SY -= w_jaw * jdy
                    # upper lip lifts a touch
                    w_up = wx * np.exp(-((ly + 0.05) / 0.06) ** 2) * (ly < 0)
                    udx, udy = rig.to_img(0.0, -0.18 * J)
                    SX -= w_up * udx
                    SY -= w_up * udy
                    # the opening itself, in pre-jaw coordinates
                    mw = 0.26 * mo.mouth_scale * (1 - 0.15 * o)
                    ell = (lx / mw) ** 2 + ((ly - J / 2) / max(J / 2, 1e-3)) ** 2
                    mouth_mask = 1 - _smoothstep(0.7, 1.0, ell)
                    if mo.teeth and o > 0.35:
                        teeth = mouth_mask * _smoothstep(J * 0.42, J * 0.18, ly) * min(1, (o - 0.35) * 2.2) * 0.75
                # --- blinks: stretch the upper-lid skin (sampled just above the
                # lash line) down over each eye, like a real eyelid closing
                c = float(blinks[i])
                if c > 0.02:
                    lash_masks = []
                    for eye, (ew0, eh0) in zip((rig.le, rig.re), rig.eye_sizes):
                        ew, eh = ew0 * mo.eye_scale, eh0 * mo.eye_scale
                        gap, band = 0.02, 0.05
                        lx, ly = rig.local(SX, SY, eye)
                        inside_x = np.clip(1 - (lx / ew) ** 2, 0, 1)
                        hgt = eh * np.sqrt(inside_x)
                        src_top = -hgt - gap - band          # skin band above the lashes
                        top = -hgt - gap
                        lid = -hgt + 2.1 * hgt * c          # lid edge (slight overshoot)
                        span = np.maximum(lid - src_top, 1e-4)
                        soft = _smoothstep(lid + 0.012, lid - 0.012, ly) * (ly >= src_top)
                        src_ly = src_top + (ly - src_top) * (band / span)
                        wgt = _smoothstep(1.12, 0.9, np.abs(lx) / ew) * soft
                        ddx, ddy = rig.to_img(0.0, src_ly - ly)
                        SX += wgt * ddx
                        SY += wgt * ddy
                        lash_masks.append(np.exp(-((ly - lid) / 0.018) ** 2)
                                          * _smoothstep(1.0, 0.75, np.abs(lx) / ew) * (top < lid))
            frame = cv2.remap(base, SX, SY, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            if mouth_mask is not None:
                frame = frame * (1 - mouth_mask[..., None]) + interior * mouth_mask[..., None]
                if teeth is not None:
                    frame = frame * (1 - teeth[..., None]) + teeth_col * teeth[..., None]
            if rig is not None and blinks[i] > 0.02:
                for lm in lash_masks:  # dark lash line follows the moving lid
                    frame *= (1 - 0.4 * min(1.0, blinks[i] * 1.5) * lm)[..., None]
            frame = effects.apply(frame, t)
            proc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
            if progress and i % 6 == 0:
                progress(i / n)
    finally:
        proc.stdin.close()
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("FFmpeg failed while encoding the animation")
    return spec.out_path
