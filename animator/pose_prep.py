"""Prepare each pose image once: face landmarks (MediaPipe) for both girls, people mask (rembg), head masks,
neck pivots and an inpainted background plate. Saves assets/poses/<name>.npz.
usage: MODELS=<folder with face_landmarker.task> python pose_prep.py"""
import glob, json, os
import numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions
from rembg import new_session, remove
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.environ["MODELS"]
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149,
        150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=f"{MODELS}/face_landmarker.task", delegate=BaseOptions.Delegate.CPU), num_faces=1))
seg = new_session("u2net_human_seg")
CROPS = {"B": (150, 20, 840, 600), "L": (836, 20, 1560, 600)}


def landmarks(img, box):
    x0, y0, x1, y1 = box
    crop = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)
    r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(crop)))
    if not r.face_landmarks: return None
    return np.array([(x0 + p.x * (x1 - x0), y0 + p.y * (y1 - y0)) for p in r.face_landmarks[0]], np.float32)


for path in sorted(glob.glob(os.path.join(HERE, "assets", "poses", "p*.png"))):
    name = os.path.splitext(os.path.basename(path))[0]
    img = cv2.imread(path); H, W = img.shape[:2]
    people = np.array(remove(Image.open(path).convert("RGB"), session=seg, only_mask=True), np.float32) / 255
    out = {"people": people}; moving = np.zeros((H, W), np.float32)
    for who, box in CROPS.items():
        lm = landmarks(img, box)
        if lm is None:
            print(name, who, "no face found"); continue
        oval = lm[OVAL]; c = oval.mean(0); fw = np.ptp(oval[:, 0]); fh = np.ptp(oval[:, 1])
        chin = lm[152]
        # head layer = person mask inside an enlarged face ellipse (keeps the hair top), cut a little below the chin
        m = np.zeros((H, W), np.float32)
        cv2.ellipse(m, (int(c[0]), int(c[1] - 0.12 * fh)), (int(0.95 * fw), int(0.95 * fh)), 0, 0, 360, 1.0, -1)
        side = people * (np.arange(W)[None, :] < 836 if who == "B" else np.arange(W)[None, :] >= 836)
        yy = np.arange(H)[:, None]
        cut = np.clip((chin[1] + 0.22 * fh - yy) / (0.12 * fh), 0, 1)
        head = cv2.GaussianBlur(side * m * cut, (0, 0), 4)
        out[f"lm_{who}"] = lm; out[f"head_{who}"] = head.astype(np.float16)
        out[f"pivot_{who}"] = np.array([chin[0], chin[1] + 0.28 * fh], np.float32)
        out[f"fw_{who}"] = np.float32(fw)
        moving = np.maximum(moving, head)
        print(name, who, "face ok", [int(v) for v in c], "w", int(fw))
    hole = (cv2.dilate((moving > 0.05).astype(np.uint8), np.ones((17, 17), np.uint8)) * 255)
    small = cv2.resize(img, (W // 2, H // 2)); hs = cv2.resize(hole, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST)
    plate = cv2.resize(cv2.inpaint(small, hs, 9, cv2.INPAINT_TELEA), (W, H))
    out["plate"] = np.where(hole[..., None] > 0, plate, img)
    np.savez_compressed(os.path.join(HERE, "assets", "poses", name + ".npz"), **out)
