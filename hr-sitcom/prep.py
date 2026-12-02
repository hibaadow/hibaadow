"""Cut each character pose off its flat grey background and find its face landmarks.
Saves assets/<name>.npz with: rgba (cut-out), lm (478 MediaPipe points, if a face is found).
usage: MODELS=<folder with face_landmarker.task> python prep.py"""
import glob, os
import numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions

HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "assets")
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=f"{os.environ['MODELS']}/face_landmarker.task", delegate=BaseOptions.Delegate.CPU), num_faces=1))

def cutout(img):
    h, w = img.shape[:2]
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    border = np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])
    bg = np.median(border, 0)
    ff = np.zeros((h + 2, w + 2), np.uint8); work = img.copy()
    seeds = [(x, 0) for x in range(0, w, 25)] + [(x, h - 1) for x in range(0, w, 25)] + [(0, y) for y in range(0, h, 25)] + [(w - 1, y) for y in range(0, h, 25)]
    for sx, sy in seeds:
        if ff[sy + 1, sx + 1] == 0 and np.linalg.norm(lab[sy, sx] - bg) < 14:
            cv2.floodFill(work, ff, (sx, sy), (0, 0, 0), (7, 7, 7), (7, 7, 7), 4 | cv2.FLOODFILL_MASK_ONLY | (255 << 8))
    fg = (ff[1:-1, 1:-1] == 0).astype(np.uint8)
    # enclosed background pockets (e.g. between an arm and the body): very close to the background colour
    close = (np.linalg.norm(lab - bg, axis=2) < 5).astype(np.uint8)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(close)
    for k in range(1, n):
        if st[k, cv2.CC_STAT_AREA] > 1500: fg[lbl == k] = 0
    n, lbl, st, _ = cv2.connectedComponentsWithStats(fg)          # keep the character, drop specks
    keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); fg = (lbl == keep).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    a = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 0.8)
    return np.dstack([img, (np.clip(a, 0, 1) * 255).astype(np.uint8)])

def landmarks(img, crops=((0, 0, 1, 1), (0, 0, 0.6, 0.3), (0.1, 0, 0.6, 0.25), (0, 0.1, 0.5, 0.5))):
    h, w = img.shape[:2]
    for fx0, fy0, fx1, fy1 in crops:                               # small faces: retry on crops around the head
        x0, y0, x1, y1 = int(fx0 * w), int(fy0 * h), int(fx1 * w), int(fy1 * h)
        r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2RGB))))
        if r.face_landmarks:
            return np.array([(x0 + p.x * (x1 - x0), y0 + p.y * (y1 - y0)) for p in r.face_landmarks[0]], np.float32)
    return None

for path in sorted(glob.glob(os.path.join(A, "0[2-9]_*.png"))):
    name = os.path.splitext(os.path.basename(path))[0]; img = cv2.imread(path)
    out = {"rgba": cutout(img)}; lm = landmarks(img)
    if lm is not None: out["lm"] = lm
    np.savez_compressed(os.path.join(A, name + ".npz"), **out)
    print(name, "face" if lm is not None else "NO FACE", "alpha cover %.2f" % (out["rgba"][..., 3] > 128).mean())
lm = landmarks(cv2.imread(os.path.join(A, "00_concept.png")))     # where Jade's face sits in the approved layout
if lm is not None: np.save(os.path.join(A, "concept_lm.npy"), lm); print("concept face", lm[1].astype(int))
