"""HR CONFIDENTIAL, Episode 2: "It's Not What You Know, It's Who You Date" (stick-figure edition, vertical).
Script by the founder. ElevenLabs v3 voices, one generated line at a time with its own acting direction; acting
keyframes, camera cuts and sound effects are all placed relative to the dialogue timing.
usage: SCR=<scratch with kokoro/> python ep2.py out.mp4 [--part k n] | --voices | --sheet png | --audio-only"""
import math, os, random, subprocess, sys
import numpy as np, cv2, cairo, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "animator"))
from layered import viseme_track, viseme_at, smooth
from stickdraw import figure, ink, ellipse, mug, INK
import ep1
from ep1 import track_value, impulse, draw_door, clock_hands, F_SUB, F_CAP, F_UI, F_UIB, F_TITLE

SCR = os.environ.get("SCR", "/tmp"); SR = 44100; FPS = 30; W, H = 1080, 1920
VOICE = {"D": "iP95p4xoKVk53GoZ742B", "M": "pNInz6obpgDQGcFmaJgB", "S": "cgSgspJ2msm6clMCkdW9", "C": "XrExE9yKIg1WjnnlVkGX"}  # Chris, Adam, Jessica, Matilda
F_SMALL = ImageFont.truetype(ep1.FONT + "Inter-Medium.otf", 30)

# (who, subtitle text, performance for ElevenLabs, silence before)    who: D Daniel, M Mark, S Jessica, C coworker
LINES = [
    ("M", "Are you actually stupid, or do you just enjoy wasting my time?", "[aggressive, condescending] Are you actually stupid... or do you just ENJOY wasting my time?", 3.4),
    ("D", "Excuse me?", "[confused, taken aback] Excuse me?", 1.3),
    ("M", "I've explained this twice. Do I need to draw you a picture?", "[sneering, slow and patronising] I've explained this TWICE. Do I need to draw you a picture?", 0.45),
    ("D", "You can explain something without speaking to me like I'm an idiot.", "[calm but firm] You can explain something... without speaking to me like I'm an idiot.", 0.7),
    ("M", "Who do you think you're talking to?", "[offended, ego bruised, quietly menacing] Who do you think you're talking to?", 1.7),
    ("D", "Apparently, someone who needs a management course.", "[dry, matter-of-fact] Apparently... someone who needs a management course.", 0.6),
    ("C", "", "[trying not to laugh] Pfft... [giggles quietly] hehe.", 0.25),
    ("M", "My office. NOW.", "[furious, shouting] My office. NOW.", 0.9),
    ("S", "Daniel, we're extremely concerned about your behaviour towards management.", "[fake sympathetic, sickly sweet corporate voice] Daniel... we're extremely concerned about your behaviour towards management.", 2.4),
    ("D", "He called me stupid in front of everyone.", "[incredulous but controlled] He called me stupid. In front of everyone.", 0.5),
    ("S", "Mark has a very direct communication style.", "[patronising, sweetly] Mark has a very... direct communication style.", 0.4),
    ("D", "And when I'm direct?", "[pointed] And when I'm direct?", 0.9),
    ("S", "That's insubordination.", "[sweet smile, without missing a beat] That's insubordination.", 0.3),
    ("D", "So when he insults me, it's a communication style. When I defend myself, it's misconduct?", "[slowly, in disbelief] So when he insults me... it's a communication style. When I defend myself... it's misconduct?", 2.2),
    ("S", "I'm so glad we're understanding each other.", "[patronising smile, chirpy] I'm so glad we're understanding each other.", 0.6),
    ("D", "Did you even speak to the witnesses?", "[suspicious, frustrated] Did you even speak to the witnesses?", 1.4),
    ("S", "We've conducted a very thorough investigation.", "[proudly, professional] We've conducted a very thorough investigation.", 0.45),
    ("D", "Who did you speak to?", "[flat] Who did you speak to?", 0.5),
    ("S", "Mark.", "[cheerfully] Mark.", 0.4),
    ("D", "Anyone else?", "[deadpan] Anyone else?", 3.0),
    ("S", "Mark was very thorough.", "[sweetly, proud] Mark was VERY thorough.", 0.5),
    ("D", "Outstanding detective work.", "[whispering to the audience, sarcastic] Outstanding detective work.", 1.5),
    ("D", "Wait. Aren't you two dating?", "[realising, eyes narrowing] Wait... aren't you two dating?", 3.2),
    ("S", "My personal life is completely irrelevant to this investigation.", "[flustered, then forcing fake calm] My personal life is completely irrelevant to this investigation.", 0.9),
    ("D", "Your boyfriend IS the investigation!", "[exasperated, raising his voice] Your boyfriend IS the investigation!", 0.4),
    ("S", "Unfortunately, we've decided to terminate your employment.", "[fake regretful, sugary sweet] Unfortunately... we've decided to terminate your employment.", 2.0),
    ("D", "For asking to be treated with respect?", "[stunned, hurt] For asking to be treated with respect?", 0.6),
    ("S", "For failing to demonstrate our company values.", "[robotic corporate sweetness] For failing to demonstrate our company values.", 0.5),
    ("D", "Do you sell those posters ironically?", "[dry, deadpan] Do you sell those posters... ironically?", 2.6),
    ("S", "Security will escort you out.", "[sweetly, but cold] Security will escort you out.", 0.8),
    ("D", "Don't worry. I know where the door is.", "[calm, dignified] Don't worry. I know where the door is.", 0.7),
    ("D", "It's the same one accountability walked out of.", "[quiet, cutting] It's the same one accountability walked out of.", 0.7),
    ("M", "Is he gone?", "[smug, low] Is he gone?", 4.2),
    ("S", "Of course, babe.", "[genuinely affectionate, soft and sweet] Of course, babe.", 0.5),
    ("D", "I'd give them zero stars, but apparently constructive feedback is gross misconduct.", "[to camera, tired, deadpan] I'd give them zero stars... but apparently, constructive feedback is gross misconduct.", 6.0),
]

# ---------------------------------------------------------------- voices + timing
def make_voices():
    import el
    out = os.path.join(HERE, "voices", "ep2"); os.makedirs(out, exist_ok=True)
    for i, (w, sub, perf, gap) in enumerate(LINES):
        a = el.tts(VOICE[w], perf); sf.write(os.path.join(out, f"{i:02d}.wav"), a, SR); print(i, w, round(len(a) / SR, 2))

def build():
    from kokoro_onnx import Kokoro
    kk = Kokoro(f"{SCR}/kokoro/kokoro-v1.0.onnx", f"{SCR}/kokoro/voices-v1.0.bin")
    segs, t = [], 0.0
    for i, (w, sub, perf, gap) in enumerate(LINES):
        t += gap; a, sr = sf.read(os.path.join(HERE, "voices", "ep2", f"{i:02d}.wav"), dtype="float32")
        a = a / (np.abs(a).max() + 1e-9) * (0.55 if w == "C" else 0.85)
        ph = kk.tokenizer.phonemize(sub, "en-us") if sub else ""
        segs.append(dict(i=i, who=w, text=sub, t0=t, t1=t + len(a) / SR, a=a, track=viseme_track(ph, a, SR, t) if sub else []))
        t += len(a) / SR
    return segs

def ev(segs):
    T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    hr = E(7) + 0.8; out = E(33) + 1.6; end = E(34) + 1.0
    return dict(hr=hr, out=out, end=end, dur=end + 1.8, mark_in=(0.9, 2.4), typing_stop=E(0) + 0.05, folder=hr + 0.5,
                buzzJ=E(21) + 0.4, phoneJ=(E(21) + 0.7, E(21) + 2.5), flip=E(22) + 0.25, poster=(E(27) + 0.55, E(27) + 2.2),
                stand=T(30) - 0.2, d_door=(E(31) + 0.35, E(31) + 2.0), d_walk=(E(31) + 0.5, E(31) + 1.85),
                m_door=E(31) + 2.9, m_walk=(E(31) + 3.0, E(31) + 4.0), kiss=E(33) + 0.25, heart=E(33) + 0.65,
                buzzD=out + 0.8, email=(out + 1.2, out + 3.5), silence18=(E(18) + 0.2, T(19) - 0.1), silence12=(E(12) + 0.2, T(13) - 0.1))

# ---------------------------------------------------------------- sets
def rect(c, x0, y0, x1, y1, col, w=0, r=0):
    if r:
        c.new_sub_path(); c.arc(x1 - r, y0 + r, r, -math.pi / 2, 0); c.arc(x1 - r, y1 - r, r, 0, math.pi / 2)
        c.arc(x0 + r, y1 - r, r, math.pi / 2, math.pi); c.arc(x0 + r, y0 + r, r, math.pi, 1.5 * math.pi); c.close_path()
    else: c.rectangle(x0, y0, x1 - x0, y1 - y0)
    c.set_source_rgb(*col); c.fill_preserve()
    if w: ink(c, w)
    else: c.new_path()

def surf(rgb=False):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24 if rgb else cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST); return s, c

def arr(s, rgb=False):
    s.flush(); a = np.ndarray((H, W, 4), np.uint8, s.get_data())
    return a[..., :3].copy() if rgb else a.astype(np.float32).copy()

def text(c, x, y, s, size, col=INK, bold=True):
    c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size)
    e = c.text_extents(s); c.move_to(x - e.width / 2 - e.x_bearing, y - e.height / 2 - e.y_bearing); c.set_source_rgb(*col); c.show_text(s)

def openplan(monitor=True):
    s, c = surf(True)
    g = cairo.LinearGradient(0, 0, 0, 1240); g.add_color_stop_rgb(0, 0.9, 0.92, 0.94); g.add_color_stop_rgb(1, 0.84, 0.87, 0.9)
    c.rectangle(0, 0, W, 1240); c.set_source(g); c.fill()
    rect(c, 40, 200, 1040, 720, (0.86, 0.88, 0.9), 5, 6)
    g = cairo.LinearGradient(0, 220, 0, 700); g.add_color_stop_rgb(0, 0.6, 0.79, 0.95); g.add_color_stop_rgb(1, 0.82, 0.9, 0.97)
    c.rectangle(60, 220, 960, 480); c.set_source(g); c.fill()
    for x, w, h in ((70, 70, 260), (150, 60, 380), (220, 90, 200), (330, 70, 330), (420, 100, 240), (540, 60, 400), (610, 90, 280), (720, 70, 350), (800, 100, 230), (920, 110, 310)):
        c.rectangle(x, 700 - h, w, h); c.set_source_rgb(0.56, 0.69, 0.83); c.fill()
    c.set_source_rgb(0.86, 0.88, 0.9)
    for x in (300, 550, 800): c.rectangle(x - 6, 220, 12, 480); c.fill()
    for x in (250, 800):                                                    # pendant lamps
        c.move_to(x, 0); c.line_to(x, 120); ink(c, 3)
        c.move_to(x - 60, 160); c.curve_to(x - 50, 110, x + 50, 110, x + 60, 160); c.close_path(); c.set_source_rgb(0.25, 0.27, 0.3); c.fill_preserve(); ink(c, 4)
    g = cairo.LinearGradient(0, 1240, 0, H); g.add_color_stop_rgb(0, 0.72, 0.7, 0.68); g.add_color_stop_rgb(1, 0.8, 0.78, 0.75)
    c.rectangle(0, 1240, W, H - 1240); c.set_source(g); c.fill()
    rect(c, 0, 1225, W, 1250, (0.7, 0.72, 0.75), 3)
    for x in (960,):                                                         # plant
        rect(c, x - 50, 1080, x + 50, 1240, (0.85, 0.85, 0.85), 4, 8)
        for a in (-50, -20, 10, 40):
            aa = math.radians(a); c.move_to(x, 1085); c.curve_to(x + 40 * math.sin(aa), 1000, x + 110 * math.sin(aa), 960, x + 130 * math.sin(aa), 940 - 80 * math.cos(aa))
            c.set_source_rgb(0.33, 0.6, 0.36); c.set_line_width(20); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    bg = arr(s, True)
    s, c = surf()                                                            # back row of desks (in front of the coworkers)
    for x0 in (-20, 415):
        rect(c, x0 + 90, 870, x0 + 230, 960, (0.17, 0.18, 0.22), 4, 8); rect(c, x0 + 150, 955, x0 + 170, 985, (0.2, 0.2, 0.24), 3)
    rect(c, 60, 980, 1020, 1010, (0.85, 0.85, 0.87), 4, 6); rect(c, 80, 1008, 1000, 1180, (0.78, 0.79, 0.82), 4, 4)
    back = arr(s)
    s, c = surf()                                                            # Daniel's desk (foreground)
    if monitor:
        rect(c, 360, 1150, 600, 1320, (0.17, 0.18, 0.22), 5, 10); rect(c, 465, 1315, 500, 1375, (0.2, 0.2, 0.24), 4); rect(c, 420, 1368, 550, 1384, (0.2, 0.2, 0.24), 3, 4)
        rect(c, 170, 1370, 340, 1386, (0.15, 0.15, 0.18), 3, 4)
    rect(c, -20, 1380, 660, 1430, (0.86, 0.86, 0.88), 5, 8); rect(c, 0, 1428, 640, 1900, (0.76, 0.77, 0.8), 5, 4)
    mug(c, 610, 1350, 1.0)
    fg = arr(s)
    return bg, back, fg

def hr_office():
    bg, desk = ep1.office()
    s = cairo.ImageSurface.create_for_data(np.ascontiguousarray(np.dstack([bg, np.full(bg.shape[:2], 255, np.uint8)])), cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    rect(c, 30, 280, 340, 560, (0.55, 0.33, 0.2), 5, 4); rect(c, 48, 298, 322, 542, (0.99, 0.98, 0.95), 3)   # the values poster
    rect(c, 48, 298, 322, 350, (0.2, 0.36, 0.6), 0); text(c, 185, 324, "OUR VALUES", 26, (1, 1, 1))
    for k, w_ in enumerate(("RESPECT.", "INTEGRITY.", "FAIRNESS.")): text(c, 185, 395 + k * 52, w_, 36, (0.15, 0.2, 0.35))
    bgp = arr(s, True)
    return bgp, desk

def exterior():
    s, c = surf(True)
    g = cairo.LinearGradient(0, 0, 0, 900); g.add_color_stop_rgb(0, 0.55, 0.76, 0.95); g.add_color_stop_rgb(1, 0.85, 0.92, 0.98)
    c.rectangle(0, 0, W, 900); c.set_source(g); c.fill()
    for cx, cy, sc in ((200, 220, 1.0), (760, 150, 0.8)):
        for dx, dy, r in ((0, 0, 50), (55, -20, 60), (110, 5, 45), (55, 20, 50)):
            c.arc(cx + dx * sc, cy + dy * sc, r * sc, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill()
    rect(c, 60, 300, 1020, 1280, (0.62, 0.68, 0.76), 6)                      # office building
    for y in range(330, 1000, 110):
        for x in range(90, 1000, 120): rect(c, x, y, x + 95, y + 85, (0.55, 0.72, 0.88), 3)
    rect(c, 330, 1010, 750, 1280, (0.4, 0.44, 0.5), 5); rect(c, 360, 1040, 720, 1280, (0.62, 0.78, 0.9), 4)
    c.move_to(540, 1040); c.line_to(540, 1280); ink(c, 5)
    rect(c, 380, 960, 700, 1005, (0.15, 0.2, 0.3), 4, 6); text(c, 540, 983, "SYNERGEX GLOBAL", 30, (1, 1, 1))
    g = cairo.LinearGradient(0, 1280, 0, 1700); g.add_color_stop_rgb(0, 0.82, 0.82, 0.8); g.add_color_stop_rgb(1, 0.76, 0.76, 0.74)
    c.rectangle(0, 1280, W, 420); c.set_source(g); c.fill()
    c.set_source_rgba(0.6, 0.6, 0.58, 0.8); c.set_line_width(3)
    for x in range(-200, 1300, 180): c.move_to(x, 1280); c.line_to(x - 120, 1700); c.stroke()
    rect(c, 0, 1695, W, 1730, (0.65, 0.65, 0.63), 3); rect(c, 0, 1730, W, H, (0.3, 0.31, 0.33), 0)
    for x in range(40, 1080, 220): rect(c, x, 1820, x + 120, 1835, (0.95, 0.9, 0.6), 0)
    c.move_to(940, 1690); c.line_to(940, 700); ink(c, 10)                    # street lamp
    c.move_to(940, 700); c.curve_to(940, 640, 900, 640, 860, 660); ink(c, 8); ellipse(c, 860, 675, 26, 14); c.set_source_rgb(1, 0.95, 0.7); c.fill_preserve(); ink(c, 4)
    return arr(s, True)

# ---------------------------------------------------------------- acting
POSE = dict(ep1.POSE)
POSE.update({"typing": ((95, 175), (55, 170)), "knees": ((-60, 200), (-120, 200)), "self": ((-20, 190), (-62, 28)),
             "pointR": ((-20, 190), (205, -15)), "mime": ((-60, -50), (60, -50)), "mouth": ((-20, 190), (-55, -62)),
             "box": ((75, 150), (-75, 150)), "folder": ((60, 195), (70, 190)), "clasp": ((55, 190), (-55, 190)),
             "phone": ((60, 195), (205, 195)), "lean": ((60, 195), (40, 170))})
BASE = dict(face=0.0, look=(0.0, 0.0), lid=0.3, brow=0.0, browR=0.0, smile=0.0, smirk=0.0, sad=0.0, anger=0.0, tilt=0.0, lean=0.0,
            armL=(-20.0, 190.0), armR=(20.0, 190.0), kindL=None, kindR=None, front=False, typing=0.0, gape=0.0, wig=0.0, walk=0.0,
            visible=True, x=0.0, y=0.0, q=1.0, legs="stand", floor=1400.0, rage=0.0, flush=0.0, squint=0.0)

def acting(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    K = {w: [] for w in ("D", "M", "S", "C1", "C2")}
    def k(who, t, d=0.22, pose=None, **p):
        if pose:
            p["armL"], p["armR"] = tuple(map(float, POSE[pose][0])), tuple(map(float, POSE[pose][1]))
            p.setdefault("kindL", None); p.setdefault("kindR", "point" if pose in ("pointR",) else None)
        K[who].append((t, d, p))
    # ---------- scene 1: the open-plan office
    k("D", 0, 0, x=310.0, y=1060.0, q=0.95, legs="desk", face=0.15, look=(0.25, 0.5), lid=0.35, typing=1.0, pose="typing")
    k("M", 0, 0, visible=False, x=1250.0, y=930.0, q=1.0, floor=1760.0, face=-0.6, look=(-0.9, 0.35), lid=0.35, anger=0.45, smirk=0.35, pose="hips")
    k("M", EV["mark_in"][0], 0, visible=True, walk=1.0); k("M", EV["mark_in"][0], EV["mark_in"][1] - EV["mark_in"][0], x=790.0)
    k("M", EV["mark_in"][1] - 0.1, 0.1, walk=0.0)
    for who, x in (("C1", 140.0), ("C2", 575.0)):
        k(who, 0, 0, x=x, y=835.0, q=0.55, legs="desk", face=0.1, look=(0.0, 0.5), lid=0.3, typing=1.0, pose="typing")
    k("D", T(0) + 0.25, 0.25, typing=0.0, face=0.5, look=(0.9, -0.45), lid=0.05, brow=0.7, pose="rest")
    k("C1", EV["typing_stop"], 0.25, typing=0.0, face=0.5, look=(0.9, 0.45), lid=0.05, brow=0.6, pose="rest")
    k("C2", EV["typing_stop"], 0.25, typing=0.0, face=0.3, look=(0.5, 0.5), lid=0.05, brow=0.6, pose="rest")
    k("M", T(2) - 0.1, pose="mime", wig=1.0, smirk=0.6, anger=0.3)
    k("M", E(2) + 0.1, wig=0.0, pose="hips")
    k("D", T(3) - 0.1, lid=0.35, brow=0.0, anger=0.25)
    k("C1", E(3) + 0.25, 0.2, look=(1.0, 0.0), face=0.6); k("C2", E(3) + 0.25, 0.2, look=(-1.0, 0.0), face=-0.6)      # coworkers exchange a look
    k("M", E(3) + 0.15, 0.12, lid=0.0, brow=0.9, anger=0.0, smirk=0.0, gape=0.25)                                 # Mark freezes
    k("M", T(4) - 0.15, 0.25, gape=0.0, lid=0.3, anger=0.85, brow=0.0, pose="self")
    k("C1", T(4), 0.25, look=(0.9, 0.45), face=0.5); k("C2", T(4), 0.25, look=(0.5, 0.5), face=0.3)
    k("D", T(5) - 0.1, lid=0.45, smirk=0.25, anger=0.1)
    k("C2", T(6) - 0.12, 0.15, pose="mouth", front=True, squint=0.8, gape=0.0); k("C2", E(6) + 0.6, 0.3, pose="rest", front=False, squint=0.0)
    k("C1", T(6), 0.2, look=(1.0, 0.0), face=0.6, smile=0.4)
    k("M", T(7) - 0.12, 0.12, pose="pointR", rage=1.0, flush=0.5, anger=1.0)
    # ---------- scene 2-4: the HR office
    hr = EV["hr"]
    k("M", hr, 0, visible=False, rage=0.0, flush=0.0, x=960.0, y=650.0, q=0.9, floor=1390.0, face=-0.6, look=(-0.85, 0.1), anger=0.3, smirk=0.6, lid=0.4, pose="rest")
    k("S", hr, 0, x=335.0, y=752.0, q=0.92, legs="desk", face=0.45, look=(0.6, 0.55), lid=0.2, smile=0.45, brow=0.4, pose="folder")
    k("S", hr + 1.0, 0.3, look=(0.85, 0.0))
    k("D", hr, 0, x=800.0, y=800.0, q=0.9, legs="sit", face=-0.45, look=(-0.85, 0.0), lid=0.35, brow=0.0, anger=0.15, smirk=0.0, pose="knees")
    k("S", T(8) - 0.1, sad=0.5, smile=0.25, tilt=6.0, brow=0.6)
    k("D", T(9) - 0.1, pose="wide", brow=0.7, anger=0.2)
    k("S", T(10) - 0.1, sad=0.0, smile=0.65, lid=0.3, tilt=-4.0, brow=0.3)
    k("D", E(10) + 0.1, 0.2, look=(0.0, -1.15), lid=0.2, pose="knees"); k("D", E(10) + 0.85, 0.25, look=(-0.85, 0.0), lid=0.4)      # eye roll
    k("D", T(11) - 0.1, pose="self", anger=0.3)
    k("S", T(12) - 0.1, smile=0.85, lid=0.22, tilt=0.0)
    k("D", EV["silence12"][0], 0.2, lid=0.0, brow=1.0, gape=0.2, pose="knees")
    k("D", T(13) - 0.1, 0.25, gape=0.0, pose="wide", brow=0.6)
    k("S", T(14) - 0.1, smile=0.95, brow=0.6, tilt=5.0)
    k("D", T(15) - 0.1, lid=0.45, anger=0.3, brow=0.0, pose="knees")
    k("S", T(16) - 0.1, tilt=-5.0, smile=0.55)
    k("D", T(17) - 0.1, lid=0.5)
    k("S", T(18) - 0.1, smile=0.95, brow=0.6, tilt=0.0)
    k("D", EV["silence18"][0], 0.5, lid=0.58, anger=0.0)
    k("S", T(20) - 0.1, smile=0.7)
    k("D", E(20) + 0.35, 0.4, face=0.0, look=(0.0, 0.0), lid=0.5); k("D", E(21) + 0.3, 0.3, face=-0.45, look=(-0.85, 0.0))
    k("S", EV["buzzJ"], 0.2, look=(0.4, 0.7), face=0.3, smile=1.0, brow=0.7)
    k("D", EV["buzzJ"] + 0.15, 0.25, look=(-0.7, 0.6))
    k("D", EV["phoneJ"][1], 0.3, look=(-0.85, 0.0), lid=0.5, anger=0.3)
    k("S", EV["phoneJ"][1], 0.3, look=(0.85, 0.0), face=0.45)
    k("S", EV["flip"] - 0.2, 0.18, pose="phone", lid=0.0, smile=0.0, brow=0.9); k("S", EV["flip"] + 0.35, 0.3, pose="folder")
    k("S", T(23) + 0.6, 0.4, smile=0.5, lid=0.2, brow=0.4)
    k("D", T(24) - 0.1, pose="wide", anger=0.6, brow=0.8)
    k("S", T(25) - 0.1, sad=0.5, smile=0.2, tilt=5.0)
    k("D", T(26) - 0.1, lid=0.0, brow=0.9, anger=0.0, pose="knees", gape=0.0)
    k("S", T(27) - 0.1, smile=0.75, lid=0.08, sad=0.0, tilt=0.0, brow=0.2)
    k("D", E(27) + 0.25, 0.3, face=-0.8, look=(-1.0, -0.7), lid=0.35); k("D", EV["poster"][1], 0.3, face=-0.45, look=(-0.85, 0.0), lid=0.5)
    k("S", T(29) - 0.1, smile=0.4, lid=0.3)
    k("D", EV["stand"], 0.4, y=650.0, legs="stand", floor=1390.0, pose="rest", lid=0.4, brow=0.0)
    k("D", EV["d_walk"][0] - 0.2, 0.2, face=0.6, look=(0.9, 0.0), walk=1.0); k("D", EV["d_walk"][0], EV["d_walk"][1] - EV["d_walk"][0], x=965.0)
    k("D", EV["d_walk"][1] + 0.05, 0, visible=False)
    k("S", EV["d_walk"][0], 0.3, look=(1.0, 0.0), smile=0.6)
    k("M", EV["m_door"], 0, visible=True, walk=1.0); k("M", EV["m_walk"][0], EV["m_walk"][1] - EV["m_walk"][0], x=600.0); k("M", EV["m_walk"][1], 0.1, walk=0.0)
    k("S", EV["m_door"] + 0.2, 0.3, look=(0.9, -0.35), smile=1.0, lid=0.25, brow=0.5)
    k("M", T(32) - 0.1, smirk=0.7, lid=0.4)
    k("M", EV["kiss"], 0.45, lean=-12.0, look=(-0.9, 0.3), lid=0.8); k("S", EV["kiss"], 0.45, lean=7.0, lid=0.85, look=(0.6, -0.4))
    # ---------- scene 5: outside with the box
    out = EV["out"]
    k("D", out, 0, visible=True, x=540.0, y=880.0, q=1.05, legs="stand", floor=1650.0, face=0.15, look=(0.3, 0.2), lid=0.5, sad=0.4, walk=0.0, pose="box")
    k("D", EV["buzzD"] + 0.1, 0.25, look=(0.2, 0.9), lid=0.3)
    k("D", EV["email"][1], 0.35, face=0.0, look=(0.0, 0.0), lid=0.55, sad=0.2)
    return K

# ---------------------------------------------------------------- camera
SHOTS = {"o_wide": (1.0, 540, 960), "o_dan": (2.0, 330, 1080), "o_mark": (1.9, 770, 930), "o_cow": (1.85, 360, 840), "o_two": (1.3, 560, 1060),
         "h_wide": (1.22, 590, 930), "h_jes": (1.95, 345, 830), "h_dan": (1.95, 800, 870), "h_dancu": (2.7, 790, 820), "h_jescu": (2.7, 340, 790),
         "h_poster": (3.0, 185, 420), "h_two": (1.45, 570, 880), "h_kiss": (2.0, 430, 800), "x_wide": (1.0, 540, 960), "x_cu": (2.3, 545, 880)}

def cuts(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    L = [(0, "o_wide"), (T(0) - 0.15, "o_mark"), (T(1) - 0.15, "o_dan"), (T(2) - 0.1, "o_mark"), (T(3) - 0.1, "o_dan"), (E(3) + 0.2, "o_cow"),
         (E(3) + 1.0, "o_mark"), (T(5) - 0.1, "o_dan"), (T(6) - 0.05, "o_cow"), (T(7) - 0.12, "o_mark"),
         (EV["hr"], "h_wide"), (T(8) - 0.1, "h_jes"), (T(9) - 0.1, "h_dan"), (T(10) - 0.1, "h_jes"), (E(10) + 0.05, "h_dancu"), (T(11) - 0.1, "h_dan"),
         (T(12) - 0.1, "h_jes"), (EV["silence12"][0], "h_dancu"), (T(14) - 0.1, "h_jes"), (T(15) - 0.1, "h_two"), (T(16) - 0.1, "h_jes"),
         (T(17) - 0.1, "h_dan"), (T(18) - 0.1, "h_jescu"), (EV["silence18"][0], "h_wide"), (T(19) - 0.1, "h_dan"), (T(20) - 0.1, "h_jes"),
         (E(20) + 0.3, "h_dancu"), (EV["buzzJ"] - 0.05, "h_two"), (EV["phoneJ"][0], "phoneJ"), (EV["phoneJ"][1], "h_dan"), (EV["flip"] - 0.25, "h_jes"),
         (T(24) - 0.1, "h_dan"), (T(25) - 0.1, "h_jes"), (T(26) - 0.1, "h_dancu"), (T(27) - 0.1, "h_jes"), (E(27) + 0.2, "h_dan"),
         (EV["poster"][0], "h_poster"), (EV["poster"][1], "h_dan"), (T(29) - 0.1, "h_jes"), (EV["stand"] - 0.05, "h_wide"), (T(32) - 0.1, "h_two"),
         (T(33) - 0.1, "h_jescu"), (EV["kiss"] + 0.05, "h_kiss"), (EV["out"], "x_wide"), (EV["email"][0], "email"), (EV["email"][1], "x_cu"),
         (EV["end"], "black")]
    return sorted(L)

# ---------------------------------------------------------------- the episode
class Ep:
    def __init__(self):
        self.segs = build(); self.EV = ev(self.segs); self.dur = self.EV["dur"]
        self.K = acting(self.segs); self.cuts = cuts(self.segs)
        self.open = openplan(); self.hr = hr_office(); self.ext = exterior()
        self.acc = {w: [] for w in "DMSC"}
        for s in self.segs:
            env = np.convolve(np.abs(s["a"]), np.ones(1300) / 1300, "same"); e = env[::441]; thr = np.percentile(e, 70)
            self.acc[s["who"]] += [s["t0"] + i * 441 / SR for i in range(2, len(e) - 2) if e[i] > thr and e[i] == e[i - 2:i + 3].max()]
        rnd = random.Random(21); self.blink = {w: sorted(rnd.uniform(0.3, self.dur) for _ in range(int(self.dur / 3.0))) for w in ("D", "M", "S", "C1", "C2")}

    def scene_of(self, t):
        if t < self.EV["hr"]: return "open"
        if t < self.EV["out"]: return "hr"
        if t < self.EV["end"]: return "out"
        return "black"

    def state(self, who, t):
        st = {n: track_value(self.K[who], t, n, BASE[n]) for n in BASE}
        f = {n: st[n] for n in ("face", "look", "lid", "brow", "browR", "smile", "smirk", "sad", "anger", "rage", "flush", "squint")}
        f["blink"] = max([math.sin(math.pi * smooth((t - b) / 0.16)) if b <= t <= b + 0.16 else 0 for b in self.blink[who]] + [0])
        if f["lid"] >= 0.8: f["blink"] = 0
        voice = {"C2": "C"}.get(who, who); speaking = None
        for s in self.segs:
            if s["who"] == voice and s["t0"] - 0.05 <= t <= s["t1"] + 0.05:
                speaking = s
                if s["track"]: f.update(viseme_at(s["track"], t, s["t1"]))
        if who == "C2" and speaking: f["open"] = 0.0
        if st["gape"] > 0.02 and not speaking: f["open"] = st["gape"]; f["round"] = 0.5
        acc = impulse(t, self.acc[voice]) if speaking and voice in self.acc else 0.0
        tilt = st["tilt"] + 2.6 * acc * (1 if int(t * 1.5) % 2 else -1) + 0.6 * math.sin(t * 0.8 + hash(who) % 7)
        return st, f, tilt, 5 * acc

    def draw(self, c, who, t, extra=None):
        st, f, tilt, dy = self.state(who, t)
        if not st["visible"]: return st
        arms = [(st["armL"], st["kindL"]), (st["armR"], st["kindR"])]
        if st["typing"] > 0.5: arms = [((a[0], a[1] + 5 * math.sin(t * 17 + k * 1.7)), kd) for k, (a, kd) in enumerate(arms)]
        if st["wig"] > 0.5: arms = [((a[0] + 12 * math.sin(t * 9 + k), a[1] + 10 * math.sin(t * 7 + k)), kd) for k, (a, kd) in enumerate(arms)]
        q = st["q"]; x, y = st["x"], st["y"] + dy
        step = 0.6 * math.sin(t * 16) if st["walk"] > 0.5 else 0.0
        legs = None if st["legs"] == "desk" else (("sit", -1) if st["legs"] == "sit" else ((st["floor"] - y) / q, step))
        c.save()
        if st["lean"]:                                                       # lean the whole body from the feet / seat
            px, py = x, (st["floor"] if st["legs"] == "stand" else y + 380 * q)
            c.translate(px, py); c.rotate(math.radians(st["lean"])); c.translate(-px, -py)
        c.translate(x, y + (4 * abs(math.sin(t * 16)) if step else 0)); c.scale(q, q)
        figure(c, who, f, tilt, arms, legs, front=(1,) if st["front"] else ())
        if extra: extra(c)
        c.restore(); return st

    def camera(self, name, start, t):
        z, cx, cy = SHOTS[name]; z *= 1 + 0.05 * smooth((t - start) / 5)
        cw, ch = W / z, H / z; x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
        return z, x0, y0, np.array([[z, 0, -x0 * z], [0, z, -y0 * z]], np.float32)

    def layers(self, z, x0, y0):
        s, c = surf(); c.translate(-x0 * z, -y0 * z); c.scale(z, z); return s, c

    def comp(self, base, *pairs, M=None):
        img = cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_CUBIC).astype(np.float32)
        for lay, warp in pairs:
            L = cv2.warpAffine(lay, M, (W, H), flags=cv2.INTER_CUBIC) if warp else lay
            img = img * (1 - L[..., 3:4] / 255) + L[..., :3]
        return img

    def render_scene(self, t, name, start):
        sc = self.scene_of(t); z, x0, y0, M = self.camera(name, start, t)
        if sc == "open":
            bg, back, fg = self.open
            s1, c = self.layers(z, x0, y0); self.draw(c, "C1", t); self.draw(c, "C2", t); A = arr(s1)
            s2, c = self.layers(z, x0, y0); self.draw(c, "D", t); B = arr(s2)
            s3, c = self.layers(z, x0, y0); self.draw(c, "M", t); C = arr(s3)
            img = self.comp(bg, (A, False), (back, True), (B, False), (fg, True), (C, False), M=M)
        elif sc == "hr":
            bg, desk = self.hr; EV = self.EV
            s1, c = self.layers(z, x0, y0); clock_hands(c, t + 120)
            op = 0.0
            for a, b in ((EV["d_door"][0], EV["d_door"][1]), (EV["m_door"], EV["out"])):
                if a <= t < b: op = min(1.0, (t - a) / 0.15)
            draw_door(c, op); self.draw(c, "S", t); A = arr(s1)
            s2, c = self.layers(z, x0, y0)
            rect(c, 175, 1028, 300, 1046, (0.93, 0.8, 0.55), 3, 3); rect(c, 300, 1028, 425, 1046, (0.96, 0.84, 0.6), 3, 3)   # open folder
            for k in range(3): c.move_to(195, 1034 + k * 4); c.line_to(280, 1034 + k * 4); ink(c, 1.5)
            lit = EV["buzzJ"] <= t < EV["flip"]
            rect(c, 520, 1030, 580, 1046, (0.4, 0.85, 1.0) if lit else (0.12, 0.12, 0.14), 3, 4)                        # phone
            if lit and int(t * 8) % 2 == 0:
                for a in (-0.5, 0, 0.5): c.move_to(550 + 30 * math.sin(a), 1020 - 30 * math.cos(a)); c.line_to(550 + 48 * math.sin(a), 1020 - 48 * math.cos(a)); ink(c, 3)
            mug(c, 205, 1030, 0.95)
            stD = self.state("D", t)[0]
            if stD["visible"] and stD["legs"] == "sit":                      # visitor chair behind Daniel
                rect(c, 735, 820, 875, 1120, (0.2, 0.42, 0.45), 5, 30); rect(c, 700, 1085, 880, 1125, (0.22, 0.46, 0.5), 4, 10)
                c.move_to(720, 1125); c.line_to(710, 1260); ink(c, 6); c.move_to(860, 1125); c.line_to(870, 1260); ink(c, 6)
            self.draw(c, "D", t); self.draw(c, "M", t)
            if EV["heart"] <= t < EV["out"]:                                 # kiss heart
                u = smooth((t - EV["heart"]) / 0.3); hx, hy, r = 390, 640 - 60 * u, 30 * u
                c.move_to(hx, hy + r); c.curve_to(hx - 2.2 * r, hy - 0.6 * r, hx - 0.8 * r, hy - 2.0 * r, hx, hy - 0.8 * r)
                c.curve_to(hx + 0.8 * r, hy - 2.0 * r, hx + 2.2 * r, hy - 0.6 * r, hx, hy + r); c.set_source_rgb(0.92, 0.25, 0.35); c.fill_preserve(); ink(c, 3)
            B = arr(s2)
            img = self.comp(bg, (A, False), (desk, True), (B, False), M=M)
        else:
            s1, c = self.layers(z, x0, y0)
            def box(c):
                rect(c, -125, 215, 125, 360, (0.72, 0.53, 0.33), 5, 4)
                c.move_to(-125, 215); c.line_to(-160, 180); c.line_to(-60, 180); c.line_to(-40, 215); c.close_path(); c.set_source_rgb(0.78, 0.6, 0.38); c.fill_preserve(); ink(c, 4)
                c.move_to(125, 215); c.line_to(160, 180); c.line_to(60, 180); c.line_to(40, 215); c.close_path(); c.set_source_rgb(0.78, 0.6, 0.38); c.fill_preserve(); ink(c, 4)
                mug(c, -60, 195, 1.1)
                for a in (-30, 0, 30): c.move_to(50, 210); c.line_to(50 + 60 * math.sin(math.radians(a)), 120); c.set_source_rgb(0.33, 0.6, 0.36); c.set_line_width(12); c.stroke()
                rect(c, 0, 150, 30, 215, (0.95, 0.95, 0.95), 3)
            self.draw(c, "D", t, extra=box); A = arr(s1)
            img = self.comp(self.ext, (A, False), M=M)
        return cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)

    def phone_screen(self, t, start, kind):
        im = Image.new("RGB", (W, H), (24, 24, 28)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([170, 240, 910, 1720], 70, fill=(10, 10, 12)); d.rounded_rectangle([195, 265, 885, 1695], 55, fill=(60, 80, 130))
        for k in range(20): d.rectangle([195, 265 + k * 72, 885, 337 + k * 72], fill=(60 + k * 4, 80 + k * 3, 130 + k * 2)) if 265 + k * 72 < 1695 else None
        d.rounded_rectangle([195, 265, 885, 1695], 55, outline=(10, 10, 12), width=4)
        d.text((540, 430), "9:41" if kind == "J" else "17:32", font=F_TITLE, fill=(255, 255, 255), anchor="mm")
        u = smooth((t - start) / 0.3); y = 560 + (1 - u) * -60
        d.rounded_rectangle([230, y, 850, y + 250], 30, fill=(245, 245, 248))
        if kind == "J":
            d.text((270, y + 55), "Mark", font=F_UIB, fill=(20, 20, 30), anchor="lm")
            hx, hy = 400, y + 55                                             # little heart
            d.ellipse([hx - 16, hy - 14, hx, hy + 2], fill=(220, 40, 60)); d.ellipse([hx - 2, hy - 14, hx + 14, hy + 2], fill=(220, 40, 60))
            d.polygon([(hx - 16, hy - 4), (hx + 14, hy - 4), (hx - 1, hy + 16)], fill=(220, 40, 60))
            d.text((810, y + 55), "now", font=F_SMALL, fill=(130, 130, 140), anchor="rm")
            d.text((270, y + 140), "Dinner at mine tonight?", font=F_UI, fill=(40, 40, 50), anchor="lm")
        else:
            d.text((270, y + 50), "HR Team · Synergex Global", font=F_UIB, fill=(20, 20, 30), anchor="lm")
            d.text((810, y + 50), "now", font=F_SMALL, fill=(130, 130, 140), anchor="rm")
            d.text((270, y + 115), "Your wellbeing is our priority.", font=F_UI, fill=(40, 40, 50), anchor="lm")
            d.text((270, y + 170), "Please complete our employee", font=F_UI, fill=(40, 40, 50), anchor="lm")
            d.text((270, y + 215), "satisfaction survey.  ★★★★★", font=F_UI, fill=(40, 40, 50), anchor="lm")
        return np.array(im)

    def frame(self, t):
        cur, start = self.cuts[0][1], 0.0
        for tk, name in self.cuts:
            if t >= tk: cur, start = name, tk
        if cur == "black":
            im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
            if t - start > 0.5:
                d.text((540, 900), "HR CONFIDENTIAL", font=F_TITLE, fill=(255, 255, 255), anchor="mm")
                d.text((540, 1010), "Episode 2 · It's Not What You Know, It's Who You Date", font=F_SMALL, fill=(200, 200, 200), anchor="mm")
            return im
        a = self.phone_screen(t, start, "J") if cur == "phoneJ" else self.phone_screen(t, start, "D") if cur == "email" else self.render_scene(t, cur, start)
        im = Image.fromarray(a); d = ImageDraw.Draw(im)
        col = {"D": (255, 255, 255), "M": (170, 215, 255), "S": (255, 190, 215)}
        for s in self.segs:
            if s["text"] and s["t0"] <= t <= s["t1"] + 0.15:
                words = s["text"].split(); per = 4; n = math.ceil(len(words) / per)
                k = min(n - 1, int((t - s["t0"]) / max(0.01, s["t1"] - s["t0"]) * n))
                d.text((540, 1600), " ".join(words[k * per:(k + 1) * per]), font=F_SUB, fill=col[s["who"]], anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
        return im

    # ------------------------------------------------------------ sound
    def audio(self):
        EV = self.EV; n = int((self.dur + 1) * SR); mix = np.zeros(n, np.float32); rng = np.random.default_rng(7)
        def put(at, x, g=1.0):
            i = int(at * SR)
            if 0 <= i < n: mix[i:i + len(x)] += (np.asarray(x, np.float32) * g)[: n - i]
        def noise(m): return rng.standard_normal(m).astype(np.float32)
        def lp(x, k): return np.convolve(x, np.ones(k) / k, "same").astype(np.float32)
        def env(m, tau): return np.exp(-np.arange(m) / (tau * SR)).astype(np.float32)
        def thump(f, m, tau): tt = np.arange(m) / SR; return (np.sin(2 * np.pi * f * tt) * np.exp(-tt / tau)).astype(np.float32)
        def click(g=1.0): x = noise(400); return (x - lp(x, 3)) * env(400, 0.003) * g
        def step(): x = noise(400); return np.concatenate([thump(95, 3000, 0.025) * 0.5]) + np.pad((x - lp(x, 3)) * env(400, 0.003) * 0.35, (0, 2600))
        hr, out, end = EV["hr"], EV["out"], EV["end"]
        # room tones
        a, b = int(0), int(hr * SR); m = b - a; mix[a:b] += lp(noise(m), 40) * 0.05 + (lp(noise(m), 6) - lp(noise(m), 60)) * 0.015
        a, b = int(hr * SR), int(out * SR); mix[a:b] += lp(noise(b - a), 40) * 0.04
        a, b = int(out * SR), int(end * SR); m = b - a; tr = lp(noise(m), 120) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.1 * np.arange(m) / SR)).astype(np.float32)
        mix[a:b] += tr * 0.25
        for k in np.arange(out + 0.5, end, 1.7):                             # birds
            tt = np.arange(int(0.12 * SR)) / SR; put(k + rng.uniform(0, 0.6), np.sin(2 * np.pi * (3200 + 900 * np.sin(2 * np.pi * 18 * tt)) * tt) * np.hanning(len(tt)), 0.05)
        # open office: three people typing, stopping dead after Mark's first line
        for typ in range(3):
            t = rng.uniform(0, 0.3)
            while t < EV["typing_stop"]: put(t, click(rng.uniform(0.15, 0.3))); t += rng.uniform(0.07, 0.2)
        for k in np.arange(EV["mark_in"][0] + 0.05, EV["mark_in"][1], 0.36): put(k, step(), 0.6)
        # HR: folder, clock in the long silences, phone buzz, phone flip, doors, footsteps
        x = noise(int(0.35 * SR)); put(EV["folder"], (lp(x, 2) - lp(x, 12)) * np.hanning(len(x)), 0.4)
        for a_, b_ in (EV["silence12"], EV["silence18"]):
            for k in np.arange(math.ceil(a_ * 2) / 2, b_, 0.5): put(k, click(0.45))
        def buzz(at):
            for k in (0, 0.42):
                m = int(0.28 * SR); tt = np.arange(m) / SR; put(at + k, np.sign(np.sin(2 * np.pi * 170 * tt)) * np.hanning(m) * 0.25)
        buzz(EV["buzzJ"]); put(EV["flip"], thump(180, 2500, 0.02), 0.5)
        put(EV["d_door"][0], click(0.6)); put(EV["d_door"][1], thump(70, 6000, 0.06), 0.5)
        for k in np.arange(EV["d_walk"][0], EV["d_walk"][1], 0.33): put(k, step(), 0.55)
        put(EV["m_door"], click(0.6))
        for k in np.arange(EV["m_walk"][0], EV["m_walk"][1], 0.36): put(k, step(), 0.55)
        put(EV["heart"], thump(900, 2500, 0.02), 0.15)
        # outside: phone buzz + notification
        buzz(EV["buzzD"]); tt = np.arange(int(0.5 * SR)) / SR
        put(EV["email"][0] + 0.1, np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt / 0.18), 0.2); put(EV["email"][0] + 0.26, np.sin(2 * np.pi * 1760 * tt) * np.exp(-tt / 0.25), 0.2)
        for s in self.segs: put(s["t0"], s["a"])
        mix = mix[: int(self.dur * SR)]; mix[int(end * SR):] = 0                 # hard cut to silence
        return (mix / max(1.0, np.abs(mix).max() / 0.95)).astype(np.float32)

if __name__ == "__main__":
    if "--voices" in sys.argv: make_voices(); sys.exit()
    ep = Ep(); print("duration", round(ep.dur, 1))
    if "--sheet" in sys.argv:
        S_ = ep.segs; EV = ep.EV
        ts = [1.5, S_[0]["t0"] + 1.0, S_[3]["t1"] + 0.5, S_[6]["t0"] + 0.2, S_[7]["t0"] + 0.3, S_[8]["t0"] + 1, S_[10]["t1"] + 0.4,
              S_[12]["t1"] + 0.8, S_[21]["t0"] + 0.3, EV["phoneJ"][0] + 0.8, EV["flip"] + 0.05, EV["poster"][0] + 0.6, EV["d_walk"][0] + 0.5,
              S_[32]["t0"] + 0.3, EV["heart"] + 0.4, EV["out"] + 0.5, EV["email"][0] + 0.8, S_[34]["t0"] + 1]
        sheet = Image.new("RGB", (180 * 9, 320 * 2))
        for k, t in enumerate(ts): sheet.paste(ep.frame(t).resize((180, 320)), ((k % 9) * 180, (k // 9) * 320))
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
