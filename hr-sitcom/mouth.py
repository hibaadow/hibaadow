"""Cartoon mouth opening on a painted face: the lower lip and chin slide down rigidly below the painted lip line,
and the gap shows a drawn mouth interior (dark, teeth at the top). Keeps the artist's lips intact."""
import numpy as np, cv2

UP_IN = [78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308]
LO_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308]

def lip_line(lm):
    """x -> y of the line where the lips meet, from corner to corner"""
    pts = (lm[UP_IN] + lm[LO_IN]) / 2
    pts = pts[np.argsort(pts[:, 0])]
    return pts

def open_mouth(img, lm, amount, rnd=0.0, interior=(34, 30, 72), teeth=(232, 232, 238)):
    """img: BGR uint8 (modified copy returned); amount 0..1 of the mouth width; rnd narrows it for oo"""
    if amount <= 0.02: return img
    line = lip_line(lm); x0, x1 = line[0, 0], line[-1, 0]; mw = x1 - x0
    cx = (x0 + x1) / 2; half = mw / 2 * (1 - 0.35 * rnd)
    g = amount * mw * 0.32                                         # gap height in pixels
    lip_h = np.linalg.norm(lm[17] - lm[14]) * 1.4 + 6               # painted lower lip thickness
    H, W = img.shape[:2]
    bx0, bx1 = int(max(0, x0 - mw * 0.5)), int(min(W, x1 + mw * 0.5))
    ly = np.interp(np.arange(bx0, bx1), line[:, 0], line[:, 1])
    by0 = int(max(0, ly.min() - 4)); by1 = int(min(H, ly.max() + lip_h * 3 + g + 10))
    ys, xs = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
    L = ly[None, :].astype(np.float32)
    u = np.clip((xs - cx) / (mw / 2 * 1.25), -1, 1)
    across = np.clip(np.cos(u * np.pi / 2), 0, 1) ** 0.8                           # full at the centre, none past the corners
    below = ys - L
    fall = np.clip(1 - (below - lip_h) / (lip_h * 2.2), 0, 1)       # lower lip moves fully, chin less, then nothing
    d = g * across * np.where(below > 0, fall, 0)
    region = img[by0:by1, bx0:bx1]
    moved = cv2.remap(img, xs, ys - d, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    out = img.copy(); out[by0:by1, bx0:bx1] = moved
    # the opening: a lens between the lip line and the moved lower lip, pinched at the corners
    n = 40; xx = np.linspace(cx - half, cx + half, n); top = np.interp(xx, line[:, 0], line[:, 1])
    s = np.sin(np.linspace(0, np.pi, n)) ** 0.75
    poly = np.concatenate([np.c_[xx, top - 1], np.c_[xx[::-1], (top + g * s)[::-1] + 1]]).astype(np.float32)
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(poly * 4).astype(np.int32)], 255, cv2.LINE_AA, 2)
    t = np.zeros((H, W), np.uint8)
    if amount > 0.4 and rnd < 0.5:                                  # upper teeth
        tp = np.concatenate([np.c_[xx, top - 1], np.c_[xx[::-1], (top + g * s * 0.26)[::-1]]])
        cv2.fillPoly(t, [np.round(tp * 4).astype(np.int32)], 255, cv2.LINE_AA, 2)
    m = cv2.GaussianBlur(m, (0, 0), 0.6).astype(np.float32)[..., None] / 255
    t = (cv2.GaussianBlur(t, (0, 0), 0.6).astype(np.float32)[..., None] / 255) * m
    out = out * (1 - m) + np.array(interior, np.float32) * (m - t) + np.array(teeth, np.float32) * t
    return np.clip(out, 0, 255).astype(np.uint8)
