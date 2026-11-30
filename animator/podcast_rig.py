"""Podcast ep.1 rebuilt on PAINT PUPPET v2 (layers + facial rig + visemes). Same artwork, same audio as v1.
usage: SCR=<scratch> python podcast_rig.py <out.mp4> [--end seconds]  |  --still t png"""
import json, math, os, subprocess, sys
import numpy as np, cv2, soundfile as sf
from layered import FaceRig, viseme_track, viseme_at, rotate_layer, over, make_rgba, feather, smooth
import podcast_ep1 as v1                       # reuse the exact script timing and audio from version 1

HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30
img = cv2.imread(os.path.join(HERE, "assets", "podcast.png")); H, W = img.shape[:2]
LM = json.load(open(os.path.join(HERE, "assets", "podcast_landmarks.json")))
SEG = cv2.imread(os.path.join(HERE, "assets", "podcast_people.png"), 0).astype(np.float32) / 255
Yg, Xg = np.mgrid[0:H, 0:W].astype(np.float32)

def poly(pts, f=4):
    m = np.zeros((H, W), np.float32); cv2.fillPoly(m, [np.array(pts, np.int32)], 1.0); return feather(m, f)
def ell(c, ax, f=4):
    m = np.zeros((H, W), np.float32); cv2.ellipse(m, (int(c[0]), int(c[1])), (int(ax[0]), int(ax[1])), 0, 0, 360, 1.0, -1); return feather(m, f)

# ---------------------------------------------------------------- layers
segB = SEG * (Xg < 840); segL = SEG * (Xg >= 840)
headB = feather(segB * ell((515, 245), (150, 200), 0) * (Yg < 392), 5)
headL = feather(segL * ell((1262, 255), (150, 205), 0) * (Yg < 425), 5)
headL = np.maximum(headL, poly([(1160, 282), (1272, 282), (1280, 392), (1165, 398)], 4))      # her hand rests on her chin
handBup = poly([(686, 332), (832, 318), (836, 452), (690, 462)], 3)
handBlo = poly([(556, 486), (706, 490), (714, 566), (552, 566)], 3)
bodyB = feather(np.clip(segB - headB - handBup - handBlo, 0, 1) * (Yg > 330), 3)
bodyL = feather(np.clip(segL - headL, 0, 1) * (Yg > 340), 3)
mics = np.maximum(poly([(586, 338), (714, 338), (748, 522), (702, 540), (640, 474), (586, 446)], 2),
                  poly([(988, 342), (1138, 342), (1122, 444), (1032, 534), (988, 506)], 2))
moving = np.clip(headB + headL + handBup + handBlo, 0, 1)
hole = (cv2.dilate((moving > 0.05).astype(np.uint8), np.ones((15, 15), np.uint8)) * 255)
small = cv2.resize(img, (W // 2, H // 2)); hs = cv2.resize(hole, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST)
PLATE = cv2.resize(cv2.inpaint(small, hs, 9, cv2.INPAINT_TELEA), (W, H))
PLATE = np.where(hole[..., None] > 0, PLATE, img)                # background with the moving parts filled in
MIC = make_rgba(img, mics)

faceB = FaceRig(LM["B"], (400, 120, 650, 400)); faceL = FaceRig(LM["L"], (1110, 120, 1390, 420))
NECK_B, NECK_L = (522, 380), (1268, 410)
WRIST_UP, WRIST_LO = (712, 428), (690, 540)

# ---------------------------------------------------------------- lip-sync tracks from the episode's lines
TRACK = {"B": [], "L": []}
lines = {"B": [s[1] for s in v1.SCRIPT if s[0] == "B"], "L": [s[1] for s in v1.SCRIPT if s[0] == "L"]}
count = {"B": 0, "L": 0}
for who, t0, t1, a in v1.TIMELINE:
    if who in ("B", "L"):
        ph = v1.kk.tokenizer.phonemize(lines[who][count[who]], "en-us"); count[who] += 1
        TRACK[who].append((t0, t1, viseme_track(ph, a, v1.SR, t0)))

def mouth(who, t):
    for t0, t1, tr in TRACK[who]:
        if t0 - 0.1 <= t <= t1 + 0.1: return viseme_at(tr, t, t1)
    return {"open": 0.0}

def pulse(t, at, w=0.5):
    return max([math.sin(math.pi * smooth((t - a) / w)) if a <= t <= a + w else 0 for a in at] + [0])

def win(who, n):
    c = [x for x in v1.TIMELINE if x[0] == who]; return c[n][1], c[n][2]

# ---------------------------------------------------------------- performance (who does what, when)
def controls(who, t):
    other = "L" if who == "B" else "B"
    talk, listen = v1.speaking(who, t), v1.speaking(other, t)
    lg = v1.laughing(who, t)
    c = dict(mouth(who, t))
    side = 1 if who == "B" else -1                       # B looks right, L looks left
    c["gx"] = 0.6 * side; c["gy"] = 0.0
    c["smile"] = 0.15 + 0.45 * listen * smooth((t % 9) / 2) + 0.9 * lg
    c["brow"] = 0.25 * talk * (0.5 + 0.5 * math.sin(t * 3.7 + side)) + 0.4 * lg
    c["blink"] = pulse(t, v1.blinksB if who == "B" else v1.blinksL, 0.2)
    c["squint"] = 0.8 * lg
    if lg: c["open"] = max(c.get("open", 0), 0.6 + 0.25 * abs(math.sin(t * 17)))
    # scripted beats for the opening exchange
    if who == "B":
        s0, s1 = win("B", 0)
        c["brow"] += 0.9 * pulse(t, [s0, s0 + 0.9], 0.55)                       # "Girl," ... "officially"
        c["browA"] = 0.5 * pulse(t, [s1 - 0.6], 0.6)                           # one-brow raise on "dating"
    else:
        s0, s1 = win("L", 0)
        roll = pulse(t, [s0 - 0.25], 0.9)                                      # the eye roll before "Again?"
        c["gy"] -= 1.6 * roll; c["gx"] -= 0.4 * roll; c["brow"] += 0.7 * roll
        c["brow"] += 0.8 * pulse(t, [s0 + 0.1], 0.5)                            # "Again?"
        c["smile"] += 0.5 * smooth((t - s0 - 0.6) / 0.6) * (t < s1 + 1)          # smirk
    return c

def head_pose(who, t):
    other = "L" if who == "B" else "B"
    talk, listen, lg = v1.speaking(who, t), v1.speaking(other, t), v1.laughing(who, t)
    side = 1 if who == "B" else -1
    nod = listen * (2.2 * max(0, math.sin(t * 2.4)) ** 2)                      # listening nods
    ang = (2.4 * talk * math.sin(t * 2.1 + side) + 1.0 * math.sin(t * 0.6 + side) - 4.5 * lg * side
           + 1.6 * listen * side * math.sin(t * 0.9))
    dy = 2.0 * talk * math.sin(t * 4.3) + nod + 2.5 * lg * math.sin(t * 21)
    if who == "L":
        s0, _ = win("L", 0); r = pulse(t, [s0 - 0.25], 0.9); ang += 3.0 * r; dy -= 2.0 * r     # head tips back with the roll
    lean = smooth((t - v1.CHEERS_T) / 0.8)
    return ang - 2.5 * lean * side, 4.0 * lean * side, dy

def body_dy(who, t):
    return 1.6 * math.sin(t * 2 * math.pi / 3.8 + (0 if who == "B" else 1.3)) + 3.0 * v1.laughing(who, t) * math.sin(t * 23)

def hand_pose(which, t):
    talk = v1.speaking("B", t)
    if which == "up":
        return 12 * talk * math.sin(t * 3.0) + 5 * talk * math.sin(t * 7.1) - 6 * v1.laughing("B", t), 3 * talk * math.sin(t * 2.2)
    return 9 * talk * math.sin(t * 2.6 + 1.2), 0.0

# ---------------------------------------------------------------- frame
def head_layer(face, mask, who, t, pivot):
    canvas = img.copy()
    x0, y0, x1, y1 = face.box
    canvas[y0:y1, x0:x1] = face.warp(img, controls(who, t))
    ang, dx, dy = head_pose(who, t)
    return rotate_layer(make_rgba(canvas, mask), pivot, ang, dx, dy)

BODY_B, BODY_L = make_rgba(img, bodyB), make_rgba(img, bodyL)
HAND_UP, HAND_LO = make_rgba(img, handBup), make_rgba(img, handBlo)

def frame(t):
    out = PLATE.copy()
    out = over(out, rotate_layer(BODY_B, NECK_B, 0, 0, body_dy("B", t)))
    out = over(out, rotate_layer(BODY_L, NECK_L, 0, 0, body_dy("L", t)))
    out = over(out, head_layer(faceB, headB, "B", t, NECK_B))
    out = over(out, head_layer(faceL, headL, "L", t, NECK_L))
    a, d = hand_pose("lo", t); out = over(out, rotate_layer(HAND_LO, WRIST_LO, a, 0, body_dy("B", t)))
    a, d = hand_pose("up", t); out = over(out, rotate_layer(HAND_UP, WRIST_UP, a, 0, d + body_dy("B", t)))
    out = over(out, MIC)
    for fx in v1.P.effects: out = fx(t, out)
    return out

if __name__ == "__main__":
    if "--still" in sys.argv:
        k = sys.argv.index("--still"); cv2.imwrite(sys.argv[k + 2], frame(float(sys.argv[k + 1]))); sys.exit()
    out = sys.argv[1]
    end = float(sys.argv[sys.argv.index("--end") + 1]) if "--end" in sys.argv else v1.DUR
    wav = os.path.join(HERE, "out", "podcast_ep1.wav")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                          "-i", wav, "-t", str(end), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
    for i in range(int(end * FPS)):
        p.stdin.write(cv2.resize(frame(i / FPS), (1920, 1080), interpolation=cv2.INTER_CUBIC).tobytes())
    p.stdin.close(); p.wait(); print("done", out)
