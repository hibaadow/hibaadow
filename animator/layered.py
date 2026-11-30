"""PAINT PUPPET v2: independently rigged layers + landmark-driven facial animation + phoneme visemes.

Pipeline (free, local, Intel-Mac friendly: numpy, OpenCV, scipy, MediaPipe Face Landmarker, rembg):
  1. MediaPipe finds 478 face landmarks per character (eyes, irises, brows, lips, jaw).
  2. rembg (u2net_human_seg) separates the people from the set.
  3. Each character is cut into layers (shoulders, head, hands). Holes they leave are inpainted on a background
     plate, so a layer can move without dragging the wall with it. Foreground props (mics) are re-laid on top.
  4. Inside the head layer, the face is animated by moving its own landmarks (brows up, lids down, irises
     sliding, lips shaping visemes, corners smiling, jaw opening) and mesh-warping the painted face to match:
     the features move, not the whole picture.
  5. Lip-sync: the line's phonemes (Kokoro's G2P) become visemes, spread across the voiced parts of the audio.
"""
import math
import numpy as np
import cv2
from scipy.spatial import Delaunay

# MediaPipe face-mesh index groups
LIPS_OUT = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
LIPS_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]
UPPER_LIP = [185, 40, 39, 37, 0, 267, 269, 270, 409, 191, 80, 81, 82, 13, 312, 311, 310, 415]
LOWER_LIP = [146, 91, 181, 84, 17, 314, 405, 321, 375, 95, 88, 178, 87, 14, 317, 402, 318, 324]
CORNERS = [61, 291, 78, 308]
CHIN = [152, 148, 176, 149, 150, 377, 400, 378, 379, 175, 199, 200, 18, 201, 421, 171, 396, 208, 428, 32, 262, 140, 369]
EYE_A_UP = [159, 158, 157, 160, 161, 173, 246, 56, 28, 27, 29, 30]
EYE_A_LO = [145, 144, 153, 154, 155, 163, 7]
EYE_B_UP = [386, 385, 384, 387, 388, 398, 466, 286, 258, 257, 259, 260]
EYE_B_LO = [374, 380, 381, 382, 373, 390, 249]
IRIS_A = list(range(468, 473)); IRIS_B = list(range(473, 478))
BROW_A = [70, 63, 105, 66, 107, 55, 65, 52, 53, 46]; BROW_B = [300, 293, 334, 296, 336, 285, 295, 282, 283, 276]
CHEEKS = [205, 425, 50, 280, 187, 411, 123, 352]
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149,
        150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]


def smooth(u):
    u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- face rig (mesh warp driven by landmarks)
class FaceRig:
    def __init__(self, lm, box, scale=1.0):
        self.lm0 = np.array(lm, np.float32)
        self.box = box                                           # (x0, y0, x1, y1) region the face warp may touch
        x0, y0, x1, y1 = box
        ring = [(x, y0) for x in np.linspace(x0, x1, 8)] + [(x, y1) for x in np.linspace(x0, x1, 8)] + \
               [(x0, y) for y in np.linspace(y0, y1, 8)[1:-1]] + [(x1, y) for y in np.linspace(y0, y1, 8)[1:-1]]
        self.ring = np.array(ring, np.float32)
        self.s = scale                                           # face size factor (pixels per unit movement)
        ys, xs = np.mgrid[y0:y1, x0:x1]
        self.grid = np.stack([xs.ravel(), ys.ravel()], 1).astype(np.float32)
        self.shape = (y1 - y0, x1 - x0)
        a, b = self.lm0[33], self.lm0[263]                       # eye corners -> face width / up vector
        self.width = float(np.linalg.norm(b - a))
        self.up = np.array([0, -1], np.float32)

    def pose(self, c):
        """c: dict of controls -> moved landmarks"""
        L = self.lm0.copy(); w = self.width; up = self.up
        jaw = c.get("open", 0.0) * 0.10 * w
        L[LOWER_LIP] += -up * jaw; L[CHIN] += -up * jaw * 0.75
        L[UPPER_LIP] += up * jaw * 0.12
        # mouth shape: wide (EE), round (OO), smile (corners up/out)
        mid = (self.lm0[61] + self.lm0[291]) / 2
        for idx, sgn in ((61, -1), (78, -1), (291, 1), (308, 1)):
            d = self.lm0[idx] - mid
            L[idx] += d * (0.10 * c.get("wide", 0) - 0.22 * c.get("round", 0) + 0.06 * c.get("smile", 0))
            L[idx] += up * 0.045 * w * c.get("smile", 0)
        if c.get("round", 0):
            for idx in UPPER_LIP + LOWER_LIP:
                L[idx] += (mid - L[idx]) * 0.10 * c["round"] * np.array([1, 0])
        L[CHEEKS] += up * 0.025 * w * c.get("smile", 0)
        # brows
        L[BROW_A] += up * 0.07 * w * c.get("brow", 0) + up * 0.05 * w * c.get("browA", 0)
        L[BROW_B] += up * 0.07 * w * c.get("brow", 0) + up * 0.05 * w * c.get("browB", 0)
        # lids: blink / squint (laugh)
        for upi, loi in ((EYE_A_UP, EYE_A_LO), (EYE_B_UP, EYE_B_LO)):
            lo_y = self.lm0[loi][:, 1].mean(); up_y = self.lm0[upi[:7]][:, 1].mean()
            close = max(c.get("blink", 0), 0.55 * c.get("squint", 0))
            L[upi[:7]] += -up * (lo_y - up_y) * 0.92 * close
            L[loi] += up * (lo_y - up_y) * 0.25 * c.get("squint", 0)
        # irises (look / eye roll)
        g = np.array([c.get("gx", 0), c.get("gy", 0)], np.float32) * 0.055 * w
        L[IRIS_A] += g; L[IRIS_B] += g
        return L

    def warp(self, img, c):
        """returns the face box warped to pose c"""
        x0, y0, x1, y1 = self.box
        src = np.vstack([self.lm0, self.ring]); dst = np.vstack([self.pose(c), self.ring])
        keep = (src[:, 0] >= x0) & (src[:, 0] <= x1) & (src[:, 1] >= y0) & (src[:, 1] <= y1)
        src, dst = src[keep], dst[keep]
        tri = Delaunay(dst)
        simp = tri.find_simplex(self.grid)
        ok = simp >= 0
        T = tri.transform[simp[ok]]
        bc = np.einsum("nij,nj->ni", T[:, :2], self.grid[ok] - T[:, 2])
        bary = np.c_[bc, 1 - bc.sum(1)]
        verts = tri.simplices[simp[ok]]
        sp = np.einsum("ni,nij->nj", bary, src[verts])
        mx = self.grid[:, 0].copy(); my = self.grid[:, 1].copy()
        mx[ok] = sp[:, 0]; my[ok] = sp[:, 1]
        mx = mx.reshape(self.shape); my = my.reshape(self.shape)
        out = cv2.remap(img, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        # mouth interior for wide openings (dark, with a hint of teeth), drawn inside the moved inner lips
        o = c.get("open", 0)
        if o > 0.25 and not c.get("drive_noint", False):
            inner = (self.pose(c)[LIPS_IN] - [x0, y0]).astype(np.int32)
            m = np.zeros(self.shape, np.float32); cv2.fillPoly(m, [inner], 1.0)
            m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None] * min(1, (o - 0.25) * 1.6) * 0.7
            dark = np.full_like(out, (30, 22, 48))
            out = (out * (1 - m) + dark * m).astype(np.uint8)
        return out


# ---------------------------------------------------------------- visemes from phonemes
VIS = {"closed": dict(open=0.0), "rest": dict(open=0.12), "open": dict(open=1.0), "mid": dict(open=0.55),
       "wide": dict(open=0.45, wide=1.0), "round": dict(open=0.5, round=1.0), "f": dict(open=0.18, wide=0.3),
       "teeth": dict(open=0.3, wide=0.5)}
PH = {**{ch: "closed" for ch in "mbp"}, **{ch: "f" for ch in "fv"}, **{ch: "round" for ch in "uʊoɔwʷ"},
      **{ch: "open" for ch in "aɑæʌɐ"}, **{ch: "wide" for ch in "iɪeɛj"}, **{ch: "mid" for ch in "əɜɚ"},
      **{ch: "teeth" for ch in "tdnszʃʒθðlɾɹrkgɡŋhʧʤ"}}
DUR = {"closed": 0.8, "f": 0.9, "round": 1.6, "open": 1.7, "wide": 1.4, "mid": 1.1, "teeth": 0.8}


def viseme_track(phonemes, audio, sr, t0):
    """[(time, viseme)] spread across the voiced parts of the audio (energy-gated)"""
    seq = [PH[ch] for ch in phonemes if ch in PH]
    env = np.convolve(np.abs(audio), np.ones(int(0.02 * sr)) / int(0.02 * sr), "same")
    voiced = env > 0.12 * np.percentile(env, 95)
    idx = np.where(voiced)[0]
    if len(idx) == 0 or not seq: return []
    # time axis = voiced samples only, so silences (pauses) get no visemes
    w = np.array([DUR[v] for v in seq]); cum = np.concatenate([[0], np.cumsum(w)]) / w.sum()
    out = []
    for k, v in enumerate(seq):
        s = idx[min(len(idx) - 1, int(cum[k] * (len(idx) - 1)))]
        out.append((t0 + s / sr, v))
    return out


def viseme_at(track, t, ends):
    """blend between neighbouring visemes (40 ms co-articulation); 'closed-ish' outside speech"""
    if not track or t < track[0][0] - 0.05 or t > ends + 0.05: return dict(open=0)
    k = max(0, np.searchsorted([a for a, _ in track], t) - 1)
    a0, v0 = track[k]; a1, v1 = track[min(k + 1, len(track) - 1)]
    u = smooth((t - a0) / max(0.04, a1 - a0)) if a1 > a0 else 0
    p, q = VIS[v0], VIS[v1]
    return {key: p.get(key, 0) * (1 - u) + q.get(key, 0) * u for key in set(p) | set(q)}


# ---------------------------------------------------------------- layers
def rotate_layer(rgba, pivot, ang, dx=0.0, dy=0.0):
    M = cv2.getRotationMatrix2D((float(pivot[0]), float(pivot[1])), ang, 1.0); M[:, 2] += (dx, dy)
    return cv2.warpAffine(rgba, M, (rgba.shape[1], rgba.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)


def over(base, rgba):
    a = rgba[..., 3:4].astype(np.float32) / 255
    return (base * (1 - a) + rgba[..., :3] * a).astype(np.uint8)


def make_rgba(img, mask):
    return np.dstack([img, np.clip(mask * 255, 0, 255).astype(np.uint8)])


def feather(m, r): return cv2.GaussianBlur(m.astype(np.float32), (0, 0), r) if r else m.astype(np.float32)
