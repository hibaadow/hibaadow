"""YOUR MEMBERSHIP INCLUDES ATTITUDE (stick-figure sitcom, vertical). Script by the founder.
Sets: busy street, gym exterior, gym floor (broken machines), reception (with a treadmill behind glass), changing room.
ElevenLabs v3 voices, one directed line at a time; acting, cuts and sound placed from the dialogue timing.
usage: SCR=<scratch with kokoro/> python gym1.py out.mp4 [--part k n] | --voices | --sheet png | --audio-only"""
import math, os, random, subprocess, sys
import numpy as np, cv2, cairo, soundfile as sf
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ep2
from ep2 import rect, surf, arr, text, POSE, BASE, SR, FPS, W, H, F_SMALL
from ep1 import track_value, F_TITLE, F_SUB, F_UI, F_UIB
from stickdraw import ink, ellipse, figure, INK
from layered import viseme_track, smooth

VOICE = {"A": "cjVigY5qzO86Huf0OWal", "CH": "FGY2WhTYpPnrIDTdsKH5", "R": "CwhRBWXzGAHq8TQ4Fs17"}       # Eric, Laura, Roger
LINES = [
    ("A", "Hi, sorry. Do you know when the treadmills are getting fixed?", "[polite] Hi, sorry. Do you know when the treadmills are getting fixed?", 11.8),
    ("CH", "When they're fixed.", "[bored] When they're fixed.", 0.7),
    ("A", "Right... They've been broken for three weeks.", "[blinks] Right... They've been broken for three weeks.", 1.0),
    ("CH", "Okay? I don't fix treadmills.", "[irritated sigh] Okay? I don't fix treadmills.", 0.3),
    ("A", "I didn't ask you to fix them. I asked when they're getting fixed.", "[firm] I didn't ask you to fix them. I asked WHEN they're getting fixed.", 0.4),
    ("CH", "Is there a problem?", "[snippy] Is there a problem?", 1.4),
    ("A", "Yes. Three of them. They're over there.", "[dry] Yes. Three of them. They're over there.", 0.5),
    ("CH", "You're welcome to use the other equipment.", "[dismissive] You're welcome to use the other equipment.", 2.0),
    ("A", "The cable machine is broken, the exercise bike doesn't work, and there's no hot water in the showers.", "The cable machine is broken, the exercise bike doesn't work, and there's no hot water in the showers.", 0.5),
    ("CH", "Nobody else has complained.", "[rolls eyes] Nobody else has complained.", 0.4),
    ("A", "There's literally a man washing himself with a water bottle in the changing room.", "[stunned] There's literally a man washing himself with a water bottle in the changing room.", 0.4),
    ("CH", "Well, we're doing our best.", "[bored] Well, we're doing our best.", 2.8),
    ("A", "I can see that. Exhausting work.", "[sarcastic] I can see that. Exhausting work.", 0.6),
    ("CH", "You don't need to be rude.", "[offended] You don't need to be rude.", 0.4),
    ("A", "Apparently, there's a monopoly on that.", "[whispering] Apparently, there's a monopoly on that.", 1.3),
    ("A", "Can I speak to your manager, please?", "Can I speak to your manager, please?", 1.6),
    ("CH", "RYAN!", "[huge sigh] RYAN!", 0.5),
    ("R", "Hi there! What seems to be the issue?", "[fake friendly] Hi there! What seems to be the issue?", 2.2),
    ("A", "Half your equipment is broken, and your receptionist has an attitude.", "Half your equipment is broken, and your receptionist has an attitude.", 0.4),
    ("R", "First of all, I won't tolerate disrespect towards my staff.", "[rehearsed] First of all, I won't tolerate disrespect towards my staff.", 0.4),
    ("A", "Wonderful. Do you have a similar policy for customers?", "[dry] Wonderful. Do you have a similar policy for customers?", 0.4),
    ("R", "We're currently experiencing some maintenance challenges.", "We're currently experiencing some maintenance challenges.", 2.0),
    ("A", "Funny. You didn't experience any challenges taking €60 from my bank account this morning.", "[sarcastic] Funny. You didn't experience any challenges taking sixty euros from my bank account this morning.", 0.4),
    ("R", "Your membership gives you access to the facilities.", "Your membership gives you access to the facilities.", 0.4),
    ("A", "Access to what? A museum of broken treadmills?", "[stunned] Access to what? A museum of broken treadmills?", 0.4),
    ("A", "You know what? I'd like to cancel my membership.", "[decisive] You know what? I'd like to cancel my membership.", 1.4),
    ("CH", "There's a €50 cancellation fee!", "[suddenly cheerful] There's a fifty euro cancellation fee!", 0.3),
    ("A", "For cancelling a service you're barely providing?", "For cancelling a service you're barely providing?", 0.4),
    ("R", "It's in the terms and conditions.", "[smug] It's in the terms and conditions.", 0.4),
    ("A", "Is working equipment in there too, or was that just a creative suggestion?", "[deadpan] Is working equipment in there too, or was that just a creative suggestion?", 0.4),
    ("A", "At this point, the only thing getting a workout is my bank account.", "[deadpan] At this point, the only thing getting a workout is my bank account.", 7.0),
    ("CH", "Honestly, customers are so entitled these days.", "[complaining] Honestly, customers are so entitled these days.", 1.6),
]

def make_voices():
    import el
    out = os.path.join(HERE, "voices", "gym1"); os.makedirs(out, exist_ok=True)
    print("characters needed:", sum(len(p) for _, _, p, _ in LINES))
    for i, (w, sub, perf, gap) in enumerate(LINES):
        f = os.path.join(out, f"{i:02d}.wav")
        if os.path.exists(f): continue
        a = el.tts(VOICE[w], perf); sf.write(f, a, SR); print(i, w, round(len(a) / SR, 2))

def build():
    from kokoro_onnx import Kokoro
    kk = Kokoro(f"{ep2.SCR}/kokoro/kokoro-v1.0.onnx", f"{ep2.SCR}/kokoro/voices-v1.0.bin")
    segs, t = [], 0.0
    for i, (w, sub, perf, gap) in enumerate(LINES):
        t += gap; a, _ = sf.read(os.path.join(HERE, "voices", "gym1", f"{i:02d}.wav"), dtype="float32")
        a = a / (np.abs(a).max() + 1e-9) * 0.85
        ph = kk.tokenizer.phonemize(sub.replace("€60", "sixty euros").replace("€50", "fifty euro"), "en-us")
        segs.append(dict(i=i, who=w, text=sub, t0=t, t1=t + len(a) / SR, a=a, track=viseme_track(ph, a, SR, t)))
        t += len(a) / SR
    return segs

def ev(segs):
    T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    return dict(ext=2.4, floor=4.6, rec=10.4, a_in=(10.4, 11.4), phone_down=E(4) + 0.4, insert=(E(6) + 0.35, E(6) + 1.85),
                locker=(E(10) + 0.25, E(10) + 2.6), s3=E(14) + 0.3, r_in=(E(16) + 0.4, E(16) + 1.9), silence20=(E(20) + 0.2, T(21) - 0.1),
                s4=E(24) + 0.3, looks=E(29) + 0.2, out=E(29) + 2.0, walk=(E(29) + 2.2, E(29) + 4.0), buzz=E(29) + 4.1,
                email=(E(29) + 4.5, E(29) + 6.5), back=E(30) + 1.0, fail=E(31) + 0.35, end=E(31) + 1.9, dur=E(31) + 3.7)

# ---------------------------------------------------------------- sets
def street():
    s, c = surf(True)
    g = cairo.LinearGradient(0, 0, 0, 900); g.add_color_stop_rgb(0, 0.55, 0.75, 0.95); g.add_color_stop_rgb(1, 0.86, 0.92, 0.98); c.rectangle(0, 0, W, 900); c.set_source(g); c.fill()
    for x0, w, h, col in ((0, 260, 900, (0.78, 0.6, 0.5)), (250, 300, 1100, (0.7, 0.72, 0.78)), (540, 240, 800, (0.85, 0.75, 0.55)), (770, 320, 1000, (0.6, 0.66, 0.72))):
        rect(c, x0, 1300 - h, x0 + w, 1300, col, 5)
        for y in range(1300 - h + 40, 1230, 110):
            for x in range(x0 + 30, x0 + w - 60, 80): rect(c, x, y, x + 50, y + 70, (0.6, 0.78, 0.92), 3)
    rect(c, 0, 1300, W, 1460, (0.82, 0.82, 0.8), 3); rect(c, 0, 1460, W, H, (0.3, 0.31, 0.33)); rect(c, 0, 1455, W, 1475, (0.65, 0.65, 0.63), 3)
    for x in range(30, W, 220): rect(c, x, 1690, x + 120, 1705, (0.95, 0.9, 0.6))
    return arr(s, True)

def gym_ext():
    s, c = surf(True)
    g = cairo.LinearGradient(0, 0, 0, 700); g.add_color_stop_rgb(0, 0.55, 0.75, 0.95); g.add_color_stop_rgb(1, 0.86, 0.92, 0.98); c.rectangle(0, 0, W, 700); c.set_source(g); c.fill()
    rect(c, 30, 380, 1050, 1500, (0.2, 0.21, 0.25), 6)
    rect(c, 110, 430, 970, 590, (0.1, 0.1, 0.12), 5, 14); text(c, 540, 510, "FLEXZONE FITNESS", 74, (1.0, 0.3, 0.7))
    rect(c, 70, 650, 1010, 1180, (0.35, 0.45, 0.55), 5)
    for x in (120, 380, 640):                                               # treadmill silhouettes inside
        rect(c, x, 1080, x + 210, 1110, (0.15, 0.17, 0.2)); c.move_to(x + 190, 1080); c.line_to(x + 170, 930); ink(c, 8); rect(c, x + 130, 900, x + 210, 945, (0.15, 0.17, 0.2), 0, 6)
    c.set_source_rgba(1, 1, 1, 0.18)
    for x in (150, 500, 820): c.move_to(x, 650); c.line_to(x + 120, 650); c.line_to(x - 60, 1180); c.line_to(x - 180, 1180); c.close_path(); c.fill()
    rect(c, 240, 1180, 440, 1500, (0.32, 0.42, 0.52), 5); c.move_to(340, 1180); c.line_to(340, 1500); ink(c, 4)   # door
    rect(c, 0, 1500, W, 1700, (0.82, 0.82, 0.8), 3); rect(c, 0, 1700, W, H, (0.3, 0.31, 0.33)); rect(c, 0, 1695, W, 1715, (0.65, 0.65, 0.63), 3)
    return arr(s, True)

def gym_floor():
    s, c = surf(True)
    c.rectangle(0, 0, W, 1380); c.set_source_rgb(0.22, 0.23, 0.27); c.fill()
    rect(c, 30, 300, 1050, 900, (0.6, 0.68, 0.76), 5)                          # mirror wall
    c.set_source_rgba(1, 1, 1, 0.2)
    for x in (120, 450, 780): c.move_to(x, 300); c.line_to(x + 90, 300); c.line_to(x - 40, 900); c.line_to(x - 130, 900); c.close_path(); c.fill()
    text(c, 540, 220, "NO PAIN. NO GAIN.", 64, (1.0, 0.35, 0.7))
    c.rectangle(0, 1380, W, H - 1380); c.set_source_rgb(0.28, 0.28, 0.31); c.fill(); rect(c, 0, 1370, W, 1392, (0.15, 0.15, 0.17))
    for x in (40, 270, 500):                                                  # three broken treadmills
        rect(c, x, 1420, x + 210, 1460, (0.15, 0.16, 0.19), 4, 6); rect(c, x + 10, 1408, x + 200, 1424, (0.3, 0.3, 0.34), 3)
        c.move_to(x + 190, 1420); c.line_to(x + 170, 1150); ink(c, 9); rect(c, x + 110, 1100, x + 215, 1160, (0.15, 0.16, 0.19), 4, 8)
        rect(c, x + 115, 1150, x + 205, 1230, (0.98, 0.85, 0.2), 3); text(c, x + 160, 1176, "OUT OF", 18, INK); text(c, x + 160, 1204, "ORDER", 18, INK)
    rect(c, 740, 1240, 860, 1300, (0.15, 0.16, 0.19), 4, 6)                    # bike with a cracked screen
    c.move_to(790, 1300); c.line_to(770, 1450); ink(c, 9); c.move_to(730, 1450); c.line_to(870, 1450); ink(c, 9); ellipse(c, 830, 1420, 40, 40); c.set_source_rgb(0.15, 0.16, 0.19); c.fill_preserve(); ink(c, 4)
    rect(c, 745, 1185, 855, 1245, (0.45, 0.75, 0.9), 4, 4)
    for a, b in (((770, 1190), (800, 1220)), ((800, 1220), (790, 1240)), ((800, 1220), (840, 1200))): c.move_to(*a); c.line_to(*b); ink(c, 2.5)
    rect(c, 900, 950, 930, 1460, (0.4, 0.42, 0.46), 4); rect(c, 1030, 950, 1060, 1460, (0.4, 0.42, 0.46), 4); rect(c, 900, 940, 1060, 975, (0.4, 0.42, 0.46), 4)   # cable machine
    c.move_to(980, 975); c.line_to(980, 1260); ink(c, 3); c.arc(980, 1262, 6, 0, 2 * math.pi); c.set_source_rgb(0.7, 0.7, 0.7); c.fill()   # no handle
    for x in (930, 980, 1030): rect(c, x - 20, 1300, x + 20, 1440, (0.2, 0.2, 0.22), 3, 4)
    return arr(s, True)

def reception():
    s, c = surf(True)
    g = cairo.LinearGradient(0, 0, 0, 1300); g.add_color_stop_rgb(0, 0.16, 0.32, 0.36); g.add_color_stop_rgb(1, 0.12, 0.26, 0.3); c.rectangle(0, 0, W, 1300); c.set_source(g); c.fill()
    text(c, 540, 220, "FLEXZONE", 110, (1.0, 0.35, 0.7))
    rect(c, 40, 380, 290, 600, (0.95, 0.95, 0.93), 4, 4); text(c, 165, 450, "NO", 52, (0.9, 0.2, 0.3)); text(c, 165, 520, "EXCUSES", 40, INK)
    rect(c, 330, 330, 1045, 940, (0.32, 0.34, 0.38), 6)                       # glass window into the gym
    c.rectangle(340, 840, 695, 90); c.set_source_rgb(0.24, 0.24, 0.27); c.fill()
    rect(c, 280, 870, 550, 905, (0.15, 0.16, 0.19), 4, 6); c.move_to(530, 870); c.line_to(510, 700); ink(c, 8); rect(c, 460, 650, 560, 705, (0.15, 0.16, 0.19), 4, 8)
    for x, h in ((800, 160), (900, 120), (980, 200)): rect(c, x, 930 - h, x + 50, 930, (0.2, 0.2, 0.22), 3, 4)
    c.rectangle(0, 1300, W, H - 1300); c.set_source_rgb(0.78, 0.78, 0.8); c.fill(); rect(c, 0, 1290, W, 1310, (0.5, 0.5, 0.55))
    bg = arr(s, True)
    s, c = surf()                                                            # glass streaks (above the runner)
    c.set_source_rgba(1, 1, 1, 0.12)
    for x in (420, 760): c.move_to(x, 330); c.line_to(x + 110, 330); c.line_to(x - 60, 940); c.line_to(x - 170, 940); c.close_path(); c.fill()
    glass = arr(s)
    s, c = surf()                                                            # reception counter (in front of Chloe and Ryan)
    rect(c, 20, 1130, 720, 1175, (0.88, 0.82, 0.72), 5, 6); rect(c, 40, 1173, 700, 1520, (0.95, 0.95, 0.96), 5, 4)
    rect(c, 40, 1300, 700, 1350, (1.0, 0.35, 0.7), 0); text(c, 370, 1420, "RECEPTION", 40, (0.4, 0.4, 0.45))
    counter = arr(s)
    return bg, glass, counter

def locker():
    s, c = surf(True)
    c.rectangle(0, 0, W, 1500); c.set_source_rgb(0.82, 0.9, 0.94); c.fill()
    c.set_source_rgb(0.7, 0.8, 0.86); c.set_line_width(3)
    for y in range(0, 1500, 90): c.move_to(0, y); c.line_to(W, y); c.stroke()
    for x in range(0, W, 90): c.move_to(x, 0); c.line_to(x, 1500); c.stroke()
    for x in range(20, 360, 110): rect(c, x, 500, x + 100, 1500, (0.55, 0.58, 0.64), 4); rect(c, x + 30, 560, x + 70, 570, (0.3, 0.3, 0.34))
    c.move_to(800, 0); c.line_to(800, 300); c.line_to(700, 300); ink(c, 14); ellipse(c, 690, 320, 50, 20); c.set_source_rgb(0.7, 0.72, 0.75); c.fill_preserve(); ink(c, 4)
    rect(c, 0, 1500, W, H, (0.7, 0.74, 0.78)); rect(c, 380, 1480, 1000, 1530, (0.6, 0.42, 0.28), 4, 6)
    text(c, 860, 520, "HOT WATER", 28, (0.8, 0.2, 0.2)); text(c, 860, 560, "UNAVAILABLE", 28, (0.8, 0.2, 0.2))
    return arr(s, True)

# ---------------------------------------------------------------- acting
POSE = dict(POSE)
POSE.update({"scroll": ((60, 60), (-30, 40)), "counter": ((60, 200), (-40, 200)), "phoneLook": ((-20, 190), (-30, 40)),
             "bottle": ((-20, 190), (35, -175)), "run": ((-50, 120), (50, 120))})

def acting(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    K = {w: [] for w in ("A", "CH", "R", "G", "RN")}
    def k(who, t, d=0.22, pose=None, **p):
        if pose:
            p["armL"], p["armR"] = tuple(map(float, POSE[pose][0])), tuple(map(float, POSE[pose][1]))
            p.setdefault("kindL", None); p.setdefault("kindR", {"pointR": "point", "scroll": "phone", "phoneLook": "phone", "bottle": "bottle"}.get(pose))
        K[who].append((t, d, p))
    # gym floor walk-through
    k("A", 0, 0, visible=False)
    k("A", EV["floor"], 0, visible=True, x=-80.0, y=1000.0, q=0.85, legs="stand", floor=1700.0, face=-0.4, look=(-0.6, 0.2), lid=0.2, brow=0.3, walk=1.0, pose="rest")
    k("A", EV["floor"], 2.6, x=420.0); k("A", EV["floor"] + 2.7, 0.2, walk=0.0, sad=0.4, brow=0.7, look=(-0.8, 0.3))       # stops at the treadmills
    k("A", EV["floor"] + 3.4, 0.2, walk=1.0, sad=0.0); k("A", EV["floor"] + 3.4, 2.2, x=1000.0); k("A", EV["floor"] + 4.6, 0.3, look=(0.8, 0.2), face=0.4)
    # reception
    rec = EV["rec"]
    k("A", rec, 0, x=1250.0, y=720.0, q=0.9, floor=1560.0, face=-0.55, look=(-0.85, 0.1), lid=0.1, brow=0.2, smile=0.3, walk=1.0)
    k("A", EV["a_in"][0], 1.0, x=870.0); k("A", EV["a_in"][1], 0.1, walk=0.0)
    k("CH", 0, 0, x=250.0, y=860.0, q=0.9, legs="desk", face=0.1, look=(0.15, 0.9), lid=0.45, smile=-0.2, pose="scroll", wig=0.0)
    k("R", 0, 0, visible=False, x=-200.0, y=760.0, q=0.9, legs="desk", face=0.45, look=(0.85, 0.0), lid=0.1, smile=0.8, brow=0.5, pose="rest")
    k("RN", 0, 0, x=405.0, y=705.0, q=0.45, legs="stand", floor=880.0, face=-0.2, look=(-0.4, 0.0), lid=0.3, pose="run", walk=1.0)
    k("A", T(0) - 0.1, smile=0.35, brow=0.4)
    k("A", E(1) + 0.15, 0.08, lid=0.9); k("A", E(1) + 0.3, 0.1, lid=0.1, smile=0.0, brow=0.6)                               # blinks in disbelief
    k("CH", T(3) - 0.1, sad=0.0, anger=0.3, lid=0.5)
    k("A", T(4) - 0.1, lid=0.3, brow=0.2, anger=0.2)
    k("CH", EV["phone_down"], 0.3, pose="counter", kindR=None, face=0.45, look=(0.85, -0.3), lid=0.3, anger=0.6, brow=0.0)
    k("A", T(6) - 0.1, pose="pointR", lid=0.4, smirk=0.2, anger=0.0); k("A", E(6) + 0.3, pose="rest")
    k("CH", T(7) - 0.1, smile=0.2, anger=0.2, lid=0.45)
    k("A", T(8) - 0.1, pose="wide", brow=0.6, lid=0.25); k("A", E(8) + 0.2, pose="rest")
    k("CH", T(9) - 0.1, 0.2, look=(0.0, -1.15), lid=0.25); k("CH", E(9) + 0.1, 0.25, look=(0.85, -0.3), lid=0.45)            # eye roll
    k("A", T(10) - 0.1, pose="wide", brow=0.9, lid=0.0); k("A", E(10) + 0.2, pose="rest")
    k("CH", T(11) - 0.1, smile=-0.2, lid=0.55, anger=0.1)
    k("A", E(11) + 0.15, 0.3, look=(-0.6, 0.65), lid=0.4)                                                                    # looks at her phone, still playing
    k("A", T(12) - 0.1, look=(-0.85, 0.1), smirk=0.4, lid=0.45)
    k("CH", T(13) - 0.1, brow=1.0, anger=0.5, lid=0.1, smile=-0.4)
    k("A", E(13) + 0.25, 0.35, face=0.0, look=(0.0, 0.0), pose="mouth", front=True, lid=0.45, smirk=0.3)
    k("A", E(14) + 0.4, 0.3, face=-0.55, look=(-0.85, 0.1), pose="rest", front=False, smirk=0.0)
    k("A", T(15) - 0.1, smile=0.25, lid=0.2)
    k("CH", T(16) - 0.2, 0.25, face=-0.55, look=(-0.95, -0.2), lid=0.6, anger=0.4)
    k("R", EV["r_in"][0], 0, visible=True, walk=1.0); k("R", EV["r_in"][0], EV["r_in"][1] - EV["r_in"][0], x=640.0); k("R", EV["r_in"][1], 0.1, walk=0.0)
    k("CH", EV["r_in"][1] - 0.4, 0.3, face=0.45, look=(0.85, -0.3), lid=0.45)
    k("R", T(17) - 0.1, pose="wide", smile=0.9)
    k("R", T(19) - 0.1, pose="hips", smile=0.3, anger=0.35, brow=0.0, lid=0.3)
    k("A", T(20) - 0.1, lid=0.45, smirk=0.35)
    k("R", EV["silence20"][0], 0.2, lid=0.0, smile=0.6, gape=0.0, brow=0.6)                                                  # frozen smile
    k("R", T(21) - 0.1, lid=0.2, smile=0.5, brow=0.2, pose="rest")
    k("A", T(22) - 0.1, smirk=0.5, lid=0.45, browR=0.6)
    k("A", T(24) - 0.1, pose="wide", brow=0.8, browR=0.0, smirk=0.0); k("A", E(24) + 0.2, pose="rest")
    k("A", T(25) - 0.1, pose="hips", lid=0.35, anger=0.3)
    k("CH", T(26) - 0.15, 0.15, smile=1.0, brow=0.8, lid=0.0, anger=0.0)
    k("A", T(27) - 0.1, brow=0.9, lid=0.05, anger=0.2)
    k("R", T(28) - 0.1, smirk=0.6, smile=0.3, lid=0.4)
    k("CH", T(28), 0.3, smile=0.2, brow=0.0, lid=0.4)
    k("A", T(29) - 0.1, lid=0.5, anger=0.0, brow=0.0, smirk=0.3)
    k("CH", EV["looks"], 0.25, look=(1.0, -0.4), face=0.7, sad=0.4, smile=-0.2); k("R", EV["looks"], 0.25, look=(-1.0, 0.3), face=-0.6, sad=0.4, smile=0.0)
    # outside
    out = EV["out"]
    k("A", out, 0, x=340.0, y=950.0, q=0.85, floor=1620.0, face=0.5, look=(0.9, 0.0), lid=0.35, smirk=0.0, sad=0.2, walk=1.0, pose="rest")
    k("A", EV["walk"][0], EV["walk"][1] - EV["walk"][0], x=720.0); k("A", EV["walk"][1], 0.1, walk=0.0)
    k("A", EV["buzz"] + 0.1, 0.3, pose="phoneLook", look=(0.2, 0.9), face=0.2, lid=0.3)
    k("A", EV["email"][1], 0.35, face=0.0, look=(0.0, 0.0), lid=0.55, sad=0.3, pose="rest")
    # back at reception
    k("A", EV["back"], 0, visible=False)
    k("CH", EV["back"], 0, look=(1.0, -0.4), face=0.6, sad=0.0, anger=0.35, lid=0.45, smile=-0.1, pose="counter")
    k("R", EV["back"], 0, look=(-0.9, 0.3), face=-0.5, sad=0.0, smile=0.4, lid=0.3)
    k("RN", EV["fail"], 0.15, walk=0.0, lean=28.0, lid=0.0, brow=1.0, gape=0.5)
    # the changing room
    k("G", 0, 0, x=600.0, y=830.0, q=1.0, legs="stand", floor=1620.0, face=0.2, look=(0.3, -0.6), lid=0.35, sad=0.6, anger=0.4, pose="bottle", front=True)
    return K

SHOTS = {"st": (1.0, 540, 960), "ex": (1.0, 540, 960), "fl": (1.5, 330, 1150), "r_wide": (1.12, 560, 960), "r_ch": (2.0, 270, 880),
         "r_al": (2.0, 870, 800), "r_alcu": (2.7, 870, 730), "r_chcu": (2.7, 255, 840), "r_ry": (2.0, 640, 800), "r_two": (1.55, 420, 880),
         "r_end": (1.5, 440, 830), "ins": (1.9, 330, 1200), "lock": (1.0, 540, 960), "x_out": (1.0, 540, 960), "x_cu": (2.3, 720, 900)}
ep2.SHOTS.update(SHOTS)

def cuts(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    L = [(0, "st"), (EV["ext"], "ex"), (EV["floor"], "fl"), (EV["rec"], "r_wide"), (T(0) - 0.15, "r_al"), (T(1) - 0.1, "r_ch"), (T(2) - 0.15, "r_al"),
         (T(3) - 0.1, "r_ch"), (T(4) - 0.1, "r_al"), (EV["phone_down"], "r_chcu"), (T(6) - 0.1, "r_al"), (EV["insert"][0], "ins"), (EV["insert"][1], "r_ch"),
         (T(8) - 0.1, "r_al"), (T(9) - 0.1, "r_chcu"), (T(10) - 0.1, "r_al"), (EV["locker"][0], "lock"), (EV["locker"][1], "r_ch"), (T(12) - 0.1, "r_al"),
         (T(13) - 0.1, "r_ch"), (E(13) + 0.2, "r_alcu"), (EV["s3"], "r_wide"), (T(16) - 0.1, "r_chcu"), (EV["r_in"][0], "r_wide"), (T(17) - 0.1, "r_ry"),
         (T(18) - 0.1, "r_al"), (T(19) - 0.1, "r_ry"), (T(20) - 0.1, "r_al"), (EV["silence20"][0], "r_wide"), (T(21) - 0.1, "r_ry"), (T(22) - 0.1, "r_al"),
         (T(23) - 0.1, "r_ry"), (T(24) - 0.1, "r_alcu"), (EV["s4"], "r_wide"), (T(26) - 0.15, "r_chcu"), (T(27) - 0.1, "r_al"), (T(28) - 0.1, "r_ry"),
         (T(29) - 0.1, "r_alcu"), (EV["looks"], "r_two"), (EV["out"], "x_out"), (EV["email"][0], "email"), (EV["email"][1], "x_cu"),
         (EV["back"], "r_end"), (EV["end"], "black")]
    return sorted(L)

# ---------------------------------------------------------------- the episode
class Ep(ep2.Ep):
    def __init__(self):
        self.segs = build(); self.EV = ev(self.segs); self.dur = self.EV["dur"]
        self.K = acting(self.segs); self.cuts = cuts(self.segs)
        self.sets = dict(st=street(), ex=gym_ext(), fl=gym_floor(), rec=reception(), lock=locker())
        self.acc = {w: [] for w in ("A", "CH", "R")}
        for s in self.segs:
            env = np.convolve(np.abs(s["a"]), np.ones(1300) / 1300, "same"); e = env[::441]; thr = np.percentile(e, 70)
            self.acc[s["who"]] += [s["t0"] + i * 441 / SR for i in range(2, len(e) - 2) if e[i] > thr and e[i] == e[i - 2:i + 3].max()]
        rnd = random.Random(44); self.blink = {w: sorted(rnd.uniform(0.3, self.dur) for _ in range(int(self.dur / 3.0))) for w in ("A", "CH", "R", "G", "RN")}

    def camera(self, name, start, t):
        z, cx, cy = SHOTS[name]
        if name == "fl": cx = 330 + 420 * smooth((t - start) / 5.6)
        if name == "ex": z = 1.0 + 0.12 * smooth((t - start) / 2.2)
        if name != "fl": z *= 1 + 0.05 * smooth((t - start) / 5)
        cw, ch = W / z, H / z; x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
        return z, x0, y0, np.array([[z, 0, -x0 * z], [0, z, -y0 * z]], np.float32)

    def render_scene(self, t, name, start):
        z, x0, y0, M = self.camera(name, start, t); EV = self.EV
        if name == "st":
            s1, c = self.layers(z, x0, y0)
            for k, (spd, y, col) in enumerate(((260, 1560, (0.85, 0.25, 0.25)), (-200, 1800, (0.25, 0.45, 0.8)), (330, 1600, (0.95, 0.8, 0.3)))):
                x = (k * 400 + spd * t) % 1600 - 260
                rect(c, x, y - 70, x + 240, y, col, 4, 18); rect(c, x + 40, y - 120, x + 190, y - 66, col, 4, 14)
                for wx in (x + 50, x + 190): c.arc(wx, y, 26, 0, 2 * math.pi); c.set_source_rgb(0.12, 0.12, 0.14); c.fill()
            for k, (x0_, sp) in enumerate(((100, 70), (700, -60), (420, 50))):          # pedestrians
                c.save(); c.translate((x0_ + sp * t) % 1180 - 50, 1170); c.scale(0.35, 0.35)
                figure(c, ["C1", "C2", "K"][k], {"face": 0.5 if sp > 0 else -0.5, "look": (0.8 if sp > 0 else -0.8, 0), "lid": 0.3}, 0,
                       [((-20, 190), None), ((20, 190), None)], (400, 0.6 * math.sin(t * 9 + k))); c.restore()
            img = self.comp(self.sets["st"], (arr(s1), False), M=M)
        elif name in ("ex", "x_out", "x_cu"):
            s1, c = self.layers(z, x0, y0)
            if name != "ex": self.draw(c, "A", t)
            img = self.comp(self.sets["ex"], (arr(s1), False), M=M)
        elif name in ("fl", "ins"):
            s1, c = self.layers(z, x0, y0)
            if name == "fl": self.draw(c, "A", t)
            img = self.comp(self.sets["fl"], (arr(s1), False), M=M)
        elif name == "lock":
            s1, c = self.layers(z, x0, y0); self.draw(c, "G", t)
            for k in range(10):                                               # dribble of water from the bottle
                u = ((t * 2.5 + k / 10) % 1); c.move_to(640 + 10 * math.sin(k), 560 + u * 300); c.line_to(640 + 10 * math.sin(k), 575 + u * 300)
                c.set_source_rgba(0.4, 0.7, 1.0, 0.9); c.set_line_width(5); c.stroke()
            img = self.comp(self.sets["lock"], (arr(s1), False), M=M)
        else:                                                                # reception
            bg, glass, counter = self.sets["rec"]
            s1, c = self.layers(z, x0, y0)
            failed = t >= EV["fail"]
            for k in range(6):                                                # belt
                u = 0 if failed else (t * 1.6 + k / 6) % 1
                c.move_to(550 - (k / 6 + u / 6) * 270, 872); c.line_to(550 - (k / 6 + u / 6) * 270, 880); ink(c, 2)
            rect(c, 472, 660, 548, 695, (0.1, 0.1, 0.1) if failed else (0.3, 0.9, 0.5), 2, 4)
            self.draw(c, "RN", t); A = arr(s1)
            s2, c = self.layers(z, x0, y0); self.draw(c, "CH", t); self.draw(c, "R", t); B = arr(s2)
            s3, c = self.layers(z, x0, y0)
            stc = self.state("CH", t)[0]
            if stc["kindR"] != "phone":                                       # her phone on the counter, still playing
                rect(c, 300, 1122, 360, 1136, (0.93, 0.68, 0.64), 3, 4)
                if int(t * 4) % 2 == 0: c.arc(330, 1105, 10, 0, 2 * math.pi); c.set_source_rgba(1, 0.4, 0.8, 0.7); c.fill()
            self.draw(c, "A", t); C = arr(s3)
            img = self.comp(bg, (A, False), (glass, True), (B, False), (counter, True), (C, False), M=M)
        return cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)

    def email_screen(self, t, start):
        im = Image.new("RGB", (W, H), (24, 24, 28)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([170, 240, 910, 1720], 70, fill=(10, 10, 12)); d.rounded_rectangle([195, 265, 885, 1695], 55, fill=(40, 40, 60))
        d.text((540, 430), "18:05", font=F_TITLE, fill=(255, 255, 255), anchor="mm")
        u = smooth((t - start) / 0.3); y = 560 - (1 - u) * 60
        d.rounded_rectangle([225, y, 855, y + 330], 30, fill=(245, 245, 248))
        d.text((260, y + 50), "FlexZone Fitness", font=F_UIB, fill=(220, 40, 120), anchor="lm"); d.text((820, y + 50), "now", font=F_SMALL, fill=(130, 130, 140), anchor="rm")
        d.text((260, y + 115), "EXCITING NEWS! We're increasing", font=F_UI, fill=(30, 30, 40), anchor="lm")
        d.text((260, y + 165), "your membership fee to improve", font=F_UI, fill=(30, 30, 40), anchor="lm")
        d.text((260, y + 215), "your gym experience.", font=F_UI, fill=(30, 30, 40), anchor="lm")
        d.text((260, y + 275), "New price: €75/month", font=F_UIB, fill=(30, 30, 40), anchor="lm")
        return np.array(im)

    def frame(self, t):
        cur, start = self.cuts[0][1], 0.0
        for tk, name in self.cuts:
            if t >= tk: cur, start = name, tk
        if cur == "black":
            im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
            if t - start > 0.5:
                d.text((540, 900), "YOUR MEMBERSHIP", font=F_TITLE, fill=(255, 255, 255), anchor="mm")
                d.text((540, 1010), "INCLUDES ATTITUDE", font=F_TITLE, fill=(255, 80, 170), anchor="mm")
            return im
        im = Image.fromarray(self.email_screen(t, start) if cur == "email" else self.render_scene(t, cur, start)); d = ImageDraw.Draw(im)
        col = {"A": (255, 255, 255), "CH": (255, 175, 215), "R": (170, 215, 255)}
        for s in self.segs:
            if s["t0"] <= t <= s["t1"] + 0.15:
                words = s["text"].split(); per = 4; n = math.ceil(len(words) / per)
                k = min(n - 1, int((t - s["t0"]) / max(0.01, s["t1"] - s["t0"]) * n))
                d.text((540, 1600), " ".join(words[k * per:(k + 1) * per]), font=F_SUB, fill=col[s["who"]], anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
        return im

    def audio(self):
        EV = self.EV; n = int((self.dur + 1) * SR); mix = np.zeros(n, np.float32); rng = np.random.default_rng(17)
        def put(at, x, g=1.0, buf=None):
            b = mix if buf is None else buf; i = int(at * SR)
            if 0 <= i < len(b): b[i:i + len(x)] += (np.asarray(x, np.float32) * g)[: len(b) - i]
        def noise(m): return rng.standard_normal(m).astype(np.float32)
        def lp(x, k): return np.convolve(x, np.ones(k) / k, "same").astype(np.float32)
        def env(m, tau): return np.exp(-np.arange(m) / (tau * SR)).astype(np.float32)
        def thump(f, m, tau): tt = np.arange(m) / SR; return (np.sin(2 * np.pi * f * tt) * np.exp(-tt / tau)).astype(np.float32)
        def tone(fs, d, g=0.2): tt = np.arange(int(d * SR)) / SR; return (sum(np.sin(2 * np.pi * f * tt) for f in fs) / len(fs) * np.minimum(1, np.minimum(tt, d - tt) / 0.01) * g).astype(np.float32)
        def seg(a, b): return int(a * SR), int(b * SR)
        inside = [(EV["floor"], EV["out"]), (EV["back"], EV["end"])]
        # street / exterior ambience
        for a_, b_ in ((0, EV["floor"]), (EV["out"], EV["back"])):
            i, j = seg(a_, b_); mix[i:j] += lp(noise(j - i), 150) * 0.35 + lp(noise(j - i), 30) * 0.02
        for k in np.arange(0.3, EV["ext"], 0.9): put(k, lp(noise(int(0.6 * SR)), 60) * np.hanning(int(0.6 * SR)), 0.3)   # cars passing
        # gym music: four-on-the-floor, ducked under dialogue, muffled outside
        music = np.zeros(n, np.float32); beat = 60 / 124
        for b in np.arange(0, self.dur, beat):
            put(b, thump(55, 6000, 0.09) * 0.9, 1, music)
            put(b + beat / 2, (lambda x: x - lp(x, 3))(noise(1500)) * env(1500, 0.008) * 0.25, 1, music)
            if int(b / beat) % 4 == 2: put(b, lp(noise(4000), 3) * env(4000, 0.05) * 0.35, 1, music)
        bass = [55, 55, 65.4, 49]
        for k, b in enumerate(np.arange(0, self.dur, beat * 2)):
            f = bass[(k // 4) % 4]; tt = np.arange(int(beat * 1.6 * SR)) / SR
            put(b + beat / 2, np.sign(np.sin(2 * np.pi * f * tt)) * np.exp(-tt / 0.25) * 0.12, 1, music)
        speech = np.zeros(n, np.float32)
        for s in self.segs: i, j = seg(s["t0"], s["t1"]); speech[i:j] = 1
        speech = np.convolve(speech, np.ones(int(0.3 * SR)) / int(0.3 * SR), "same")
        gate = np.zeros(n, np.float32)
        for a_, b_ in inside: i, j = seg(a_, b_); gate[i:j] = 1
        mix += music * (0.32 - 0.18 * speech) * gate
        muff = lp(music, 40) * 0.12; i, j = seg(EV["ext"], EV["floor"]); mix[i:j] += muff[i:j]
        # weights clanking + treadmill hum and footfalls
        for a_, b_ in inside:
            t = a_ + 0.8
            while t < b_:
                tt = np.arange(int(0.5 * SR)) / SR
                put(t, sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt / 0.12) for f in (523, 1187, 1840, 2650)) * 0.05 + thump(90, len(tt), 0.05) * 0.2)
                t += rng.uniform(2.0, 4.2)
        i, j = seg(EV["rec"], min(EV["out"], self.dur)); tt = np.arange(j - i) / SR
        mix[i:j] += (np.sin(2 * np.pi * 118 * tt) * 0.01 + lp(noise(j - i), 8) * 0.01).astype(np.float32)
        for a_, b_ in ((EV["rec"], EV["out"]), (EV["back"], EV["fail"])):
            for k in np.arange(a_, b_, 0.32): put(k, thump(80, 2000, 0.02), 0.08)
        m = int(1.2 * SR); tt = np.arange(m) / SR                              # the last treadmill dies
        put(EV["fail"], np.sin(2 * np.pi * (180 * np.exp(-tt * 2.2)) * tt) * np.linspace(1, 0, m) * 0.15)
        put(EV["fail"] + 0.25, thump(70, 6000, 0.08) * 0.6 + lp(noise(6000), 20) * env(6000, 0.06) * 0.6)
        # Chloe's TikTok: tinny loop + swipes while she scrolls; Alex's footsteps; phone
        for k in np.arange(EV["rec"], EV["phone_down"], 0.25):
            tt = np.arange(int(0.2 * SR)) / SR; put(k, np.sin(2 * np.pi * rng.choice([880, 988, 1175, 1319]) * tt) * np.hanning(len(tt)) * 0.02)
        for k in np.arange(EV["rec"] + 0.5, EV["phone_down"], 2.1): x = noise(int(0.12 * SR)); put(k, (x - lp(x, 4)) * np.hanning(len(x)) * 0.05)
        for a_, b_ in (EV["a_in"], EV["walk"], (EV["floor"], EV["floor"] + 2.6), (EV["floor"] + 3.4, EV["floor"] + 5.6)):
            for k in np.arange(a_ + 0.05, b_, 0.36): put(k, thump(95, 3000, 0.025), 0.25)
        put(EV["phone_down"] + 0.25, thump(300, 2000, 0.015), 0.5)
        for k in (0, 0.42): m = int(0.28 * SR); tt = np.arange(m) / SR; put(EV["buzz"] + k, np.sign(np.sin(2 * np.pi * 170 * tt)) * np.hanning(m) * 0.2)
        put(EV["email"][0] + 0.1, tone((1318.5,), 0.4, 0.2) * env(int(0.4 * SR), 0.15)); put(EV["email"][0] + 0.26, tone((1760,), 0.5, 0.2) * env(int(0.5 * SR), 0.2))
        for s in self.segs: put(s["t0"], s["a"])
        mix = mix[: int(self.dur * SR)]; mix[int(EV["end"] * SR):] = 0
        return (mix / max(1.0, np.abs(mix).max() / 0.95)).astype(np.float32)

if __name__ == "__main__":
    if "--voices" in sys.argv: make_voices(); sys.exit()
    ep = Ep(); print("duration", round(ep.dur, 1))
    if "--sheet" in sys.argv:
        S_ = ep.segs; EV = ep.EV
        ts = [1.2, 3.5, EV["floor"] + 1.5, EV["floor"] + 3.0, EV["rec"] + 0.6, S_[1]["t0"] + 0.3, EV["phone_down"] + 0.5, EV["insert"][0] + 0.5,
              S_[9]["t0"] + 0.4, EV["locker"][0] + 1, S_[13]["t1"] + 0.8, EV["r_in"][0] + 0.8, S_[17]["t0"] + 0.5, EV["silence20"][0] + 0.8,
              S_[26]["t0"] + 0.3, EV["looks"] + 0.6, EV["walk"][0] + 0.8, EV["email"][0] + 1, S_[30]["t0"] + 1, EV["fail"] + 0.6]
        sheet = Image.new("RGB", (180 * 10, 320 * 2))
        for k, t in enumerate(ts): sheet.paste(ep.frame(t).resize((180, 320)), ((k % 10) * 180, (k // 10) * 320))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1]); sys.exit()
    if "--still" in sys.argv:
        k = sys.argv.index("--still"); ep.frame(float(sys.argv[k + 1])).save(sys.argv[k + 2]); sys.exit()
    out = sys.argv[1]
    if "--audio-only" in sys.argv: sf.write(out, ep.audio(), SR); sys.exit()
    part = (0, 1)
    if "--part" in sys.argv: k = sys.argv.index("--part"); part = (int(sys.argv[k + 1]), int(sys.argv[k + 2]))
    n = int(ep.dur * FPS); a, b = n * part[0] // part[1], n * (part[0] + 1) // part[1]
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for fi in range(a, b): pr.stdin.write(np.asarray(ep.frame(fi / FPS)).tobytes())
    pr.stdin.close(); pr.wait(); print("done", out, a, b)
