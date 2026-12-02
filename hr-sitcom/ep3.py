"""HR CONFIDENTIAL, Episode 3: "We Promote Based on Merit" (stick-figure edition, vertical).
Script by the founder. ElevenLabs v3 voices, one directed line at a time; acting, cuts and sound placed from the
dialogue timing. Builds on ep2.py (sets, rendering, voices) and stickdraw.py (cast).
usage: SCR=<scratch with kokoro/> python ep3.py out.mp4 [--part k n] | --voices | --sheet png | --audio-only"""
import math, os, random, subprocess, sys
import numpy as np, cv2, cairo, soundfile as sf
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ep2, ep1
from ep2 import rect, surf, arr, text, POSE, BASE, SR, FPS, W, H, F_SMALL
from ep1 import track_value, draw_door, clock_hands, F_TITLE, F_SUB
from stickdraw import ink, ellipse, mug, INK
from layered import viseme_track, smooth

VOICE = {"E": "EXAVITQu4vr4xnSDxMaL", "M": "pNInz6obpgDQGcFmaJgB", "S": "cgSgspJ2msm6clMCkdW9", "T": "bIHbv24MWmeRgasZH58o"}   # Sarah, Adam, Jessica, Will

LINES = [
    ("M", "Emma! Have you met your new team leader?", "[cheerfully, fake-friendly] Emma! Have you met your new team leader?", 2.4),
    ("E", "Tyler? Didn't he start three weeks ago?", "[confused, slowly] Tyler? Didn't he start... three weeks ago?", 1.5),
    ("M", "Yes! He's demonstrated exceptional leadership potential.", "[beaming, overconfident] Yes! He's demonstrated EXCEPTIONAL leadership potential.", 0.4),
    ("E", "I've been training him.", "[flat, disbelieving] I've been training him.", 0.8),
    ("M", "And we really appreciate that.", "[patronising, waving it off] And we really appreciate that.", 0.3),
    ("E", "Yesterday he asked me how to attach a PDF to an email.", "[dry, deadpan] Yesterday, he asked me how to attach a PDF... to an email.", 0.7),
    ("T", "In my defence, it was a really big PDF.", "[nervous, earnestly defending himself] In my defence... it was a really big PDF.", 1.0),
    ("E", "I've been here for four years. I've covered your holidays, trained new employees and practically managed this department.",
     "[composed, frustration building] I've been here for four years. I've covered your holidays, trained new employees... and practically managed this department.", 2.6),
    ("M", "It's not just about experience, Emma. It's about leadership qualities.", "[condescendingly, leaning back] It's not just about experience, Emma. It's about... leadership qualities.", 0.5),
    ("E", "What leadership qualities does Tyler have?", "[pointed] What leadership qualities does Tyler have?", 0.5),
    ("M", "He's a great communicator.", "[confidently] He's a great communicator.", 0.4),
    ("E", "With who?", "[deadpan] With who?", 0.6),
    ("M", "Well, we play golf together every Saturday.", "[proudly, completely oblivious] Well... we play golf together every Saturday.", 0.6),
    ("E", "Oh. Silly me. I've been working instead of golfing.", "[mock realisation, sarcastic] Oh. Silly me. [dry] I've been working... instead of golfing.", 2.6),
    ("S", "I understand you're disappointed, but our recruitment process is completely fair and transparent.",
     "[artificially sympathetic, sickly sweet] I understand you're disappointed... but our recruitment process is completely fair and transparent.", 2.6),
    ("E", "Was the position advertised?", "[calm, methodical] Was the position advertised?", 0.6),
    ("S", "No.", "[brightly] No.", 0.4),
    ("E", "Were there interviews?", "[calm] Were there interviews?", 0.5),
    ("S", "No.", "[brightly, unbothered] No.", 0.4),
    ("E", "Were other employees considered?", "[a little sharper] Were other employees considered?", 0.5),
    ("S", "We didn't feel that was necessary.", "[smiling, corporate] We didn't feel that was necessary.", 0.4),
    ("E", "Which part was transparent?", "[slowly, quietly savage] Which part... was transparent?", 0.8),
    ("S", "I think we need to work on your attitude towards change.", "[patronising, recovering] I think we need to work on your attitude... towards change.", 2.6),
    ("E", "I think you need to work on your definition of recruitment.", "[sweetly savage] I think you need to work on your definition... of recruitment.", 0.6),
    ("M", "One more thing. We need you to train Tyler on his new responsibilities.", "[fake-friendly, casual] Oh, one more thing. We need you to train Tyler on his new responsibilities.", 2.2),
    ("E", "The responsibilities I apparently wasn't qualified for?", "[icy, slow] The responsibilities I apparently... wasn't qualified for?", 0.6),
    ("M", "Exactly!", "[cheerfully, without thinking] Exactly!", 0.3),
    ("M", "Well... not exactly.", "[suddenly nervous, backpedalling] Well... not exactly.", 1.3),
    ("T", "Also, could you show me how to approve your annual leave?", "[innocently, clueless] Also... could you show me how to approve your annual leave?", 0.6),
    ("E", "Absolutely. Right after you approve my resignation.", "[calm, effortlessly savage] Absolutely. Right after you approve my resignation.", 2.0),
    ("T", "MARK! HOW DO I OPEN THE PAYROLL FILE?!", "[panicking, shouting across the office] MARK! HOW do I open the PAYROLL file?!", 3.5),
    ("M", "Emma, we really need your help.", "[desperate, pleading] Emma... we really need your help.", 4.6),
    ("E", "Have you tried asking your exceptional leader?", "[sweetly, savouring every word] Have you tried asking... your exceptional leader?", 0.8),
]
PHONE = {31}                                                                  # Mark heard down the phone

def make_voices():
    import el
    out = os.path.join(HERE, "voices", "ep3"); os.makedirs(out, exist_ok=True)
    for i, (w, sub, perf, gap) in enumerate(LINES):
        a = el.tts(VOICE[w], perf); sf.write(os.path.join(out, f"{i:02d}.wav"), a, SR); print(i, w, round(len(a) / SR, 2))

def phone_filter(a):
    F = np.fft.rfft(a); f = np.fft.rfftfreq(len(a), 1 / SR); F[(f < 320) | (f > 3300)] = 0
    y = np.fft.irfft(F, len(a)); y = np.tanh(y / (np.abs(y).max() + 1e-9) * 1.6); return (y / np.abs(y).max()).astype(np.float32)

def build():
    from kokoro_onnx import Kokoro
    kk = Kokoro(f"{ep2.SCR}/kokoro/kokoro-v1.0.onnx", f"{ep2.SCR}/kokoro/voices-v1.0.bin")
    segs, t = [], 0.0
    for i, (w, sub, perf, gap) in enumerate(LINES):
        t += gap; a, _ = sf.read(os.path.join(HERE, "voices", "ep3", f"{i:02d}.wav"), dtype="float32")
        if i in PHONE: a = phone_filter(a) * 0.6
        else: a = a / (np.abs(a).max() + 1e-9) * 0.85
        segs.append(dict(i=i, who=w, text=sub, t0=t, t1=t + len(a) / SR, a=a, phone=i in PHONE,
                         track=[] if i in PHONE else viseme_track(kk.tokenizer.phonemize(sub, "en-us"), a, SR, t)))
        t += len(a) / SR
    return segs

def ev(segs):
    T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    s2 = E(6) + 2.6; s3 = E(13) + 1.3; s4 = E(23) + 1.4; s5 = E(29) + 1.6; s6 = E(30) + 2.0; end = E(32) + 1.7
    return dict(s2=s2, s3=s3, s4=s4, s5=s5, s6=s6, end=end, dur=end + 1.6, m_in=(0.5, 1.9), t_in=(E(0) + 0.15, E(0) + 1.35),
                look6=E(6) + 0.35, silence12=(E(12) + 0.2, T(13) - 0.1), sip=(E(21) + 0.3, E(21) + 2.2), realise=E(26) + 0.1,
                close=(E(28) + 0.45, E(28) + 1.55), card=(s5, s5 + 1.8), dial=(E(30) + 0.35, E(30) + 1.6), ring=(s6 + 0.3, T(31) - 0.9),
                answer=T(31) - 0.75, hang=E(32) + 0.35, smug=E(32) + 0.7)

# ---------------------------------------------------------------- sets
def mark_office():
    bg, desk = ep1.office()
    s = cairo.ImageSurface.create_for_data(np.ascontiguousarray(np.dstack([bg, np.full(bg.shape[:2], 255, np.uint8)])), cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
    rect(c, 30, 280, 340, 560, (0.55, 0.33, 0.2), 5, 4); rect(c, 48, 298, 322, 542, (0.62, 0.82, 0.95), 3)   # framed golf photo
    c.move_to(48, 470); c.curve_to(120, 430, 240, 440, 322, 455); c.line_to(322, 542); c.line_to(48, 542); c.close_path(); c.set_source_rgb(0.4, 0.72, 0.4); c.fill()
    c.move_to(230, 470); c.line_to(230, 370); ink(c, 4); c.move_to(230, 370); c.line_to(275, 385); c.line_to(230, 400); c.close_path(); c.set_source_rgb(0.9, 0.2, 0.2); c.fill_preserve(); ink(c, 3)
    text(c, 185, 515, "SATURDAY CLUB", 22, (1, 1, 1))
    bg = arr(s, True)
    d = cairo.ImageSurface.create_for_data(np.ascontiguousarray(desk.astype(np.uint8)), cairo.FORMAT_ARGB32, W, H); c = cairo.Context(d)
    c.move_to(612, 1050); c.line_to(668, 1050); c.line_to(660, 1035); c.line_to(620, 1035); c.close_path(); c.set_source_rgb(0.85, 0.65, 0.2); c.fill_preserve(); ink(c, 3)   # golf trophy
    c.move_to(630, 1035); c.line_to(650, 1035); c.line_to(645, 1005); c.line_to(635, 1005); c.close_path(); c.set_source_rgb(0.9, 0.72, 0.25); c.fill_preserve(); ink(c, 3)
    c.move_to(612, 960); c.curve_to(612, 1010, 668, 1010, 668, 960); c.close_path(); c.set_source_rgb(0.95, 0.78, 0.3); c.fill_preserve(); ink(c, 3.5)
    d.flush(); desk2 = np.ndarray((H, W, 4), np.uint8, d.get_data()).astype(np.float32).copy()
    return bg, desk2

def home():
    s, c = surf(True)
    g = cairo.LinearGradient(0, 0, 0, 1300); g.add_color_stop_rgb(0, 0.96, 0.9, 0.86); g.add_color_stop_rgb(1, 0.92, 0.84, 0.8)
    c.rectangle(0, 0, W, 1300); c.set_source(g); c.fill()
    rect(c, 620, 250, 1010, 820, (0.97, 0.97, 0.96), 6, 6)                                                  # window
    g = cairo.LinearGradient(0, 270, 0, 800); g.add_color_stop_rgb(0, 0.58, 0.8, 0.97); g.add_color_stop_rgb(1, 0.86, 0.94, 0.99)
    c.rectangle(642, 272, 346, 526); c.set_source(g); c.fill()
    c.arc(900, 380, 45, 0, 2 * math.pi); c.set_source_rgb(1, 0.92, 0.55); c.fill()
    for x, y in ((700, 600), (760, 560), (840, 610), (930, 570)): c.arc(x, y, 50, 0, 2 * math.pi); c.set_source_rgb(0.45, 0.72, 0.45); c.fill()
    c.set_source_rgb(0.97, 0.97, 0.96); c.rectangle(809, 272, 12, 526); c.fill()
    rect(c, 90, 330, 430, 560, (0.3, 0.3, 0.35), 5, 4); rect(c, 110, 350, 410, 540, (0.98, 0.85, 0.7), 3)      # art
    c.arc(220, 450, 60, 0, 2 * math.pi); c.set_source_rgb(0.95, 0.55, 0.45); c.fill(); c.arc(320, 420, 45, 0, 2 * math.pi); c.set_source_rgb(0.5, 0.7, 0.85); c.fill()
    c.move_to(60, 1300); c.line_to(60, 700); ink(c, 8); c.move_to(20, 700); c.line_to(100, 700); c.line_to(85, 640); c.line_to(35, 640); c.close_path()   # lamp
    c.set_source_rgb(0.98, 0.9, 0.7); c.fill_preserve(); ink(c, 4)
    g = cairo.LinearGradient(0, 1300, 0, H); g.add_color_stop_rgb(0, 0.72, 0.56, 0.42); g.add_color_stop_rgb(1, 0.78, 0.62, 0.48)
    c.rectangle(0, 1300, W, H - 1300); c.set_source(g); c.fill()
    ellipse(c, 540, 1600, 470, 150); c.set_source_rgb(0.85, 0.78, 0.7); c.fill_preserve(); ink(c, 3)           # rug
    rect(c, 140, 960, 940, 1240, (0.36, 0.5, 0.62), 6, 50)                                                     # sofa back
    bg = arr(s, True)
    s, c = surf()                                                                                             # sofa seat + arms + coffee table (in front)
    rect(c, 140, 1200, 940, 1330, (0.4, 0.55, 0.68), 6, 30); rect(c, 100, 1080, 210, 1340, (0.33, 0.47, 0.6), 6, 40); rect(c, 870, 1080, 980, 1340, (0.33, 0.47, 0.6), 6, 40)
    rect(c, 300, 1500, 780, 1540, (0.55, 0.38, 0.25), 5, 8); c.move_to(340, 1540); c.line_to(340, 1660); ink(c, 8); c.move_to(740, 1540); c.line_to(740, 1660); ink(c, 8)
    rect(c, 560, 1440, 640, 1500, (0.9, 0.55, 0.4), 4, 8)
    for a in (-35, 0, 35): c.move_to(600, 1445); c.line_to(600 + 60 * math.sin(math.radians(a)), 1370); c.set_source_rgb(0.33, 0.6, 0.36); c.set_line_width(14); c.stroke()
    front = arr(s)
    return bg, front

# ---------------------------------------------------------------- acting
POSE = dict(POSE)
POSE.update({"phoneEar": ((-20, 190), (55, -112)), "coffee": ((40, 30), (-20, 190)), "coffeePhone": ((40, 30), (55, -112)),
             "holdcup": ((-20, 190), (-10, 120)), "scratch": ((-20, 190), (25, -150)), "chill": ((75, -120), (-75, -120)),
             "close": ((110, 120), (70, 120)), "sip": ((60, 195), (-36, -60)), "golf": ((-150, 110), (-95, 140))})

def acting(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    K = {w: [] for w in ("E", "M", "S", "T", "C1", "C2")}
    def k(who, t, d=0.22, pose=None, **p):
        if pose:
            p["armL"], p["armR"] = tuple(map(float, POSE[pose][0])), tuple(map(float, POSE[pose][1]))
            p.setdefault("kindL", "mug" if pose in ("coffee", "coffeePhone") else None)
            p.setdefault("kindR", {"pointR": "point", "phoneEar": "phone", "coffeePhone": "phone", "holdcup": "mug", "sip": "mug"}.get(pose))
        K[who].append((t, d, p))
    # ---- scene 1: open office
    k("E", 0, 0, x=310.0, y=1060.0, q=0.95, legs="desk", face=0.15, look=(0.25, 0.55), lid=0.35, typing=1.0, pose="typing")
    k("M", 0, 0, visible=False, x=1250.0, y=930.0, q=1.0, floor=1760.0, face=-0.6, look=(-0.9, 0.35), lid=0.15, smile=0.65, brow=0.4, pose="rest")
    k("M", EV["m_in"][0], 0, visible=True, walk=1.0); k("M", EV["m_in"][0], EV["m_in"][1] - EV["m_in"][0], x=740.0); k("M", EV["m_in"][1] - 0.1, 0.1, walk=0.0)
    k("T", 0, 0, visible=False, x=1250.0, y=960.0, q=0.92, floor=1760.0, face=-0.55, look=(-0.9, 0.3), lid=0.08, smile=0.45, pose="holdcup")
    k("T", EV["t_in"][0], 0, visible=True, walk=1.0); k("T", EV["t_in"][0], EV["t_in"][1] - EV["t_in"][0], x=955.0); k("T", EV["t_in"][1] - 0.1, 0.1, walk=0.0)
    for who, x in (("C1", 140.0), ("C2", 575.0)): k(who, 0, 0, x=x, y=835.0, q=0.55, legs="desk", face=0.1, look=(0.0, 0.5), lid=0.3, typing=1.0, pose="typing")
    k("E", T(0) + 0.2, 0.25, typing=0.0, face=0.5, look=(0.9, -0.4), lid=0.25, pose="rest")
    k("M", T(0) - 0.1, pose="wide", smile=0.75)
    k("E", EV["t_in"][0] + 0.3, 0.3, look=(1.0, -0.35), lid=0.0, brow=0.7)
    k("M", T(2) - 0.1, pose="pointR", smile=0.8, brow=0.6); k("M", E(2) + 0.2, pose="rest")
    k("E", T(3) - 0.1, lid=0.4, brow=0.0)
    k("M", T(4) - 0.1, pose="wave", smile=0.6); k("M", E(4) + 0.2, pose="rest")
    k("E", E(4) + 0.05, 0.2, look=(0.0, -1.15), lid=0.2); k("E", E(4) + 0.75, 0.25, look=(0.9, -0.4), lid=0.45)          # eye roll
    k("T", E(5) + 0.1, 0.25, pose="scratch", sad=0.5, smile=0.15, lid=0.3, look=(-0.6, 0.6))
    k("T", E(6) + 0.3, 0.3, pose="holdcup", sad=0.0, smile=0.5, lid=0.05, look=(-0.9, 0.3))
    k("E", EV["look6"], 0.4, face=0.0, look=(0.0, 0.0), lid=0.55, smile=-0.2, browR=0.6)
    # ---- scene 2: Mark's office
    s2 = EV["s2"]
    k("M", s2, 0, x=335.0, y=752.0, q=0.92, legs="desk", face=0.45, look=(0.85, -0.1), lid=0.35, smile=0.3, smirk=0.4, brow=0.0, pose="chill", walk=0.0)
    k("E", s2, 0, x=800.0, y=650.0, q=0.9, legs="stand", floor=1390.0, face=-0.55, look=(-0.85, 0.05), lid=0.3, browR=0.0, smile=0.0, brow=0.3, pose="hips")
    k("T", s2, 0, visible=False)
    k("E", T(7) + 1.5, 0.3, pose="wide", brow=0.6); k("E", E(7) + 0.1, 0.3, pose="hips", brow=0.2)
    k("M", T(8) - 0.1, smirk=0.6, lid=0.45, tilt=-5.0)
    k("E", T(9) - 0.1, lid=0.35, anger=0.2)
    k("M", T(10) - 0.1, pose="folder", smile=0.6, tilt=0.0)
    k("E", T(11) - 0.1, lid=0.5, browR=0.7)
    k("M", T(12) - 0.1, pose="golf", wig=1.0, smile=0.8, lid=0.2)
    k("M", EV["silence12"][0], 0.25, wig=0.0, pose="chill", smile=0.5)
    k("E", EV["silence12"][0], 1.0, lid=0.62, browR=0.0, anger=0.0)
    k("E", T(13) - 0.1, 0.25, face=0.0, look=(0.0, 0.0), smile=0.25, lid=0.45); k("E", T(13) + 1.0, 0.3, face=-0.55, look=(-0.85, 0.05), smile=-0.1)
    # ---- scene 3: HR
    s3 = EV["s3"]
    k("M", s3, 0, visible=False)
    k("S", s3, 0, x=335.0, y=752.0, q=0.92, legs="desk", face=0.45, look=(0.85, 0.0), lid=0.2, smile=0.5, sad=0.4, brow=0.5, tilt=5.0, pose="folder")
    k("E", s3, 0, x=800.0, y=800.0, q=0.9, legs="sit", face=-0.45, look=(-0.85, 0.0), lid=0.35, brow=0.0, smile=0.0, pose="knees")
    for i in (16, 18): k("S", T(i) - 0.1, smile=0.9, sad=0.0, tilt=0.0, brow=0.6, lid=0.15)
    for i in (15, 17, 19): k("E", T(i) - 0.1, lid=0.38 + 0.05 * (i - 15), browR=0.3 + 0.15 * (i - 15))
    k("S", T(20) - 0.1, smile=0.7, brow=0.3)
    k("E", T(21) - 0.1, lid=0.5, browR=0.9, anger=0.15)
    k("S", EV["sip"][0], 0.35, pose="sip", front=True, look=(0.5, -0.6), lid=0.6, smile=0.0)
    k("S", EV["sip"][1] - 0.3, 0.3, pose="folder", front=False, look=(0.85, 0.0), lid=0.2, smile=0.5)
    k("E", EV["sip"][0] + 0.4, 0.4, face=0.0, look=(0.0, 0.0), lid=0.55, browR=0.0); k("E", EV["sip"][1] - 0.2, 0.3, face=-0.45, look=(-0.85, 0.0))
    k("S", T(22) - 0.1, tilt=-5.0, smile=0.6, lid=0.3)
    k("E", T(23) - 0.1, smile=0.45, smirk=0.3, lid=0.35)
    # ---- scene 4: back at the desk
    s4 = EV["s4"]
    k("S", s4, 0, visible=False)
    k("E", s4, 0, x=310.0, y=1060.0, q=0.95, legs="desk", face=0.45, look=(0.9, -0.4), lid=0.4, smile=0.0, smirk=0.0, pose="typing", typing=0.0)
    k("M", s4, 0, visible=True, x=740.0, y=930.0, q=1.0, legs="stand", floor=1760.0, face=-0.6, look=(-0.9, 0.35), lid=0.15, smile=0.65, smirk=0.0, tilt=0.0, pose="rest")
    k("T", s4, 0, visible=True, x=955.0, y=960.0, q=0.92, legs="stand", floor=1760.0, face=-0.55, look=(-0.9, 0.3), lid=0.05, smile=0.5, pose="holdcup")
    k("E", T(25) - 0.1, lid=0.5, anger=0.3, brow=0.0)
    k("M", T(26) - 0.1, smile=0.85, brow=0.5)
    k("M", EV["realise"], 0.15, lid=0.0, smile=0.0, brow=1.0, gape=0.3)
    k("M", T(27) - 0.1, 0.2, gape=0.0, sad=0.7, smile=-0.3, brow=0.8, pose="self")
    k("T", T(28) - 0.1, smile=0.6, lid=0.0, brow=0.4)
    k("E", E(28) + 0.2, 0.3, pose="close", look=(0.3, 0.6), lid=0.5, anger=0.0)
    k("E", EV["close"][1] + 0.1, 0.3, pose="rest", look=(0.9, -0.4), lid=0.35, smile=0.3, smirk=0.4)
    k("M", E(29) + 0.15, 0.15, lid=0.0, brow=1.0, gape=0.4, sad=0.4); k("T", E(29) + 0.15, 0.15, lid=0.0, brow=1.0, gape=0.5, smile=0.0)
    # ---- scene 5: two weeks later, chaos
    s5 = EV["s5"]
    k("E", s5, 0, visible=False)
    k("T", s5, 0, x=560.0, gape=0.0, pose="flail", wig=1.0, sad=1.0, brow=1.0, lid=0.0, face=0.4, look=(0.8, -0.2), kindR=None)
    k("M", s5, 0, x=860.0, gape=0.0, pose="wide", sad=0.8, brow=1.0, lid=0.0, smile=-0.4, face=-0.3, look=(-0.6, 0.0), flush=0.3)
    for who in ("C1", "C2"): k(who, s5, 0, typing=0.0, pose="flail", wig=1.0, lid=0.0, brow=1.0, sad=0.6)
    k("M", EV["dial"][0], 0.3, pose="phoneEar", front=True, look=(0.0, 0.3), sad=1.0)
    # ---- home
    s6 = EV["s6"]
    for who in ("M", "T", "C1", "C2"): k(who, s6, 0, visible=False)
    k("E", s6, 0, visible=True, x=480.0, y=880.0, q=1.0, legs="sit", face=0.1, look=(0.2, 0.0), lid=0.6, smile=0.35, smirk=0.0, pose="coffee", kindR=None)
    k("E", EV["ring"][0] + 0.2, 0.3, look=(0.4, 0.7), lid=0.4, smirk=0.5, smile=0.2)
    k("E", EV["answer"], 0.3, pose="coffeePhone", front=True, look=(0.3, 0.0), lid=0.5)
    k("E", T(32) - 0.1, smile=0.6, smirk=0.5, lid=0.45)
    k("E", EV["hang"], 0.25, pose="coffee", kindR=None, front=False)
    k("E", EV["smug"], 0.3, face=0.0, look=(0.0, 0.0), lid=0.5, smile=0.5, smirk=0.6)
    return K

SHOTS = {"o_wide": (1.0, 540, 960), "o_emma": (2.0, 330, 1080), "o_mark": (1.9, 750, 930), "o_ty": (2.0, 940, 960), "o_mt": (1.5, 840, 1000),
         "o_emcu": (2.7, 320, 1050), "m_wide": (1.22, 590, 930), "m_mark": (1.95, 345, 830), "m_emma": (1.95, 800, 760), "m_emcu": (2.6, 800, 690),
         "h_wide": (1.22, 590, 930), "h_jes": (1.95, 345, 830), "h_emma": (1.95, 800, 870), "h_emcu": (2.7, 790, 820), "c_wide": (1.0, 540, 960),
         "c_ty": (2.0, 560, 960), "c_mark": (2.0, 860, 930), "x_wide": (1.0, 540, 960), "x_cu": (2.1, 480, 860)}

ep2.SHOTS.update(SHOTS)                                                        # the shared camera reads ep2's table

def cuts(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    L = [(0, "o_wide"), (T(0) - 0.15, "o_mark"), (EV["t_in"][0] + 0.1, "o_wide"), (T(1) - 0.1, "o_emma"), (T(2) - 0.1, "o_mt"), (T(3) - 0.1, "o_emma"),
         (T(4) - 0.1, "o_mark"), (E(4) + 0.02, "o_emma"), (E(5) + 0.1, "o_ty"), (EV["look6"], "o_emcu"),
         (EV["s2"], "m_wide"), (T(7) - 0.1, "m_emma"), (T(8) - 0.1, "m_mark"), (T(9) - 0.1, "m_emma"), (T(10) - 0.1, "m_mark"), (T(11) - 0.1, "m_emcu"),
         (T(12) - 0.1, "m_mark"), (EV["silence12"][0] + 0.4, "m_wide"), (T(13) - 0.1, "m_emcu"),
         (EV["s3"], "h_wide"), (T(14) - 0.1, "h_jes"), (T(15) - 0.1, "h_emma"), (T(16) - 0.1, "h_jes"), (T(17) - 0.1, "h_emma"), (T(18) - 0.1, "h_jes"),
         (T(19) - 0.1, "h_emma"), (T(20) - 0.1, "h_jes"), (T(21) - 0.1, "h_emcu"), (EV["sip"][0], "h_jes"), (EV["sip"][0] + 1.0, "h_emcu"), (T(22) - 0.1, "h_jes"), (T(23) - 0.1, "h_emcu"),
         (EV["s4"], "o_wide"), (T(24) - 0.1, "o_mark"), (T(25) - 0.1, "o_emma"), (T(26) - 0.1, "o_mark"), (T(28) - 0.1, "o_ty"), (E(28) + 0.15, "o_emma"),
         (T(29) - 0.1, "o_emcu"), (E(29) + 0.25, "o_mt"),
         (EV["s5"], "c_wide"), (T(30) - 0.1, "c_ty"), (E(30) + 0.25, "c_mark"), (EV["s6"], "x_wide"), (EV["answer"] + 0.2, "x_cu"), (EV["end"], "black")]
    return sorted(L)

# ---------------------------------------------------------------- the episode
class Ep(ep2.Ep):
    def __init__(self):
        self.segs = build(); self.EV = ev(self.segs); self.dur = self.EV["dur"]
        self.K = acting(self.segs); self.cuts = cuts(self.segs)
        self.open = ep2.openplan(monitor=False); self.moff = mark_office(); self.hr = ep2.hr_office(); self.home = home()
        self.acc = {w: [] for w in "EMSTC"}
        for s in self.segs:
            env = np.convolve(np.abs(s["a"]), np.ones(1300) / 1300, "same"); e = env[::441]; thr = np.percentile(e, 70)
            if not s["phone"]: self.acc[s["who"]] += [s["t0"] + i * 441 / SR for i in range(2, len(e) - 2) if e[i] > thr and e[i] == e[i - 2:i + 3].max()]
        rnd = random.Random(33); self.blink = {w: sorted(rnd.uniform(0.3, self.dur) for _ in range(int(self.dur / 3.0))) for w in ("E", "M", "S", "T", "C1", "C2")}

    def scene_of(self, t):
        EV = self.EV
        for name, a in (("home", EV["s6"]), ("chaos", EV["s5"]), ("open", EV["s4"]), ("hr", EV["s3"]), ("moff", EV["s2"])):
            if t >= a: return "black" if t >= EV["end"] else name
        return "open"

    def state(self, who, t):
        st, f, tilt, dy = super().state(who, t)
        if who == "M":                                                       # no lip movement when he's only a voice on the phone
            for s in self.segs:
                if s["phone"] and s["t0"] - 0.05 <= t <= s["t1"] + 0.05: f["open"] = 0.0
        return st, f, tilt, dy

    def render_scene(self, t, name, start):
        sc = self.scene_of(t); z, x0, y0, M = self.camera(name, start, t); EV = self.EV
        if sc in ("open", "chaos"):
            bg, back, fg = self.open
            s1, c = self.layers(z, x0, y0); self.draw(c, "C1", t); self.draw(c, "C2", t); A = arr(s1)
            s2, c = self.layers(z, x0, y0); self.draw(c, "E", t); B = arr(s2)
            s3, c = self.layers(z, x0, y0)
            if sc == "open":                                                  # Emma's laptop (lid can close)
                lid = 1.0 - smooth((t - EV["close"][0]) / (EV["close"][1] - EV["close"][0])) if t >= EV["s4"] else 1.0
                rect(c, 330, 1366, 560, 1384, (0.78, 0.8, 0.84), 4, 4)
                if lid > 0.02:
                    top = 1366 - 165 * lid
                    c.move_to(345, 1368); c.line_to(545, 1368); c.line_to(540, top); c.line_to(350, top); c.close_path()
                    c.set_source_rgb(0.7, 0.72, 0.77); c.fill_preserve(); ink(c, 4)
                    c.arc(445, (1368 + top) / 2, 12 * lid, 0, 2 * math.pi); c.set_source_rgb(0.95, 0.95, 0.97); c.fill()
                else: rect(c, 330, 1356, 560, 1370, (0.7, 0.72, 0.77), 4, 4)
            else:                                                             # chaos: flying paper + ringing phones
                for k in range(14):
                    px = (k * 173 + t * (60 + k * 9)) % 1200 - 60; py = 300 + (k * 97) % 1000 + 40 * math.sin(t * 2 + k)
                    c.save(); c.translate(px, py); c.rotate(t * (1.5 + k * 0.2) + k); rect(c, -36, -46, 36, 46, (1, 1, 1), 3); c.restore()
                if int(t * 6) % 2 == 0:
                    for cx_, cy_ in ((300, 860), (720, 860), (480, 1330)):
                        for r_ in (22, 36, 50):
                            c.arc(cx_, cy_, r_, -0.9, 0.9); ink(c, 4); c.arc(cx_, cy_, r_, math.pi - 0.9, math.pi + 0.9); ink(c, 4)
            self.draw(c, "M", t); self.draw(c, "T", t); C = arr(s3)
            img = self.comp(bg, (A, False), (back, True), (B, False), (fg, True), (C, False), M=M)
        elif sc in ("moff", "hr"):
            bg, desk = self.moff if sc == "moff" else self.hr
            s1, c = self.layers(z, x0, y0); clock_hands(c, t + (60 if sc == "moff" else 300)); draw_door(c, 0.0)
            self.draw(c, "M" if sc == "moff" else "S", t); A = arr(s1)
            s2, c = self.layers(z, x0, y0)
            if sc == "hr":
                rect(c, 175, 1028, 300, 1046, (0.93, 0.8, 0.55), 3, 3); rect(c, 300, 1028, 425, 1046, (0.96, 0.84, 0.6), 3, 3)
                stE = self.state("E", t)[0]
                if stE["legs"] == "sit":
                    rect(c, 735, 820, 875, 1120, (0.2, 0.42, 0.45), 5, 30); rect(c, 700, 1085, 880, 1125, (0.22, 0.46, 0.5), 4, 10)
                    c.move_to(720, 1125); c.line_to(710, 1260); ink(c, 6); c.move_to(860, 1125); c.line_to(870, 1260); ink(c, 6)
            self.draw(c, "E", t); B = arr(s2)
            img = self.comp(bg, (A, False), (desk, True), (B, False), M=M)
        else:                                                                 # home
            bg, front = self.home
            s1, c = self.layers(z, x0, y0); self.draw(c, "E", t)
            if EV["ring"][0] <= t < EV["answer"] and int(t * 6) % 2 == 0:     # phone buzzing on the sofa arm
                for r_ in (20, 34): c.arc(905, 1040, r_, -1.0, 1.0); ink(c, 4); c.arc(905, 1040, r_, math.pi - 1.0, math.pi + 1.0); ink(c, 4)
            if t < EV["answer"]: rect(c, 885, 1060, 925, 1080, (0.13, 0.13, 0.15), 3, 4)
            A = arr(s1)
            img = self.comp(bg, (A, False), (front, True), M=M)
        return cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)

    def frame(self, t):
        cur, start = self.cuts[0][1], 0.0
        for tk, name in self.cuts:
            if t >= tk: cur, start = name, tk
        if cur == "black":
            im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
            if t - start > 0.5:
                d.text((540, 900), "HR CONFIDENTIAL", font=F_TITLE, fill=(255, 255, 255), anchor="mm")
                d.text((540, 1010), "Episode 3 · We Promote Based on Merit", font=F_SMALL, fill=(200, 200, 200), anchor="mm")
            return im
        im = Image.fromarray(self.render_scene(t, cur, start)); d = ImageDraw.Draw(im)
        if self.EV["card"][0] <= t < self.EV["card"][1]:
            d.text((540, 760), "TWO WEEKS LATER", font=F_TITLE, fill=(255, 255, 255), anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0))
        col = {"E": (255, 255, 255), "M": (170, 215, 255), "S": (255, 190, 215), "T": (190, 245, 190)}
        for s in self.segs:
            if s["text"] and s["t0"] <= t <= s["t1"] + 0.15:
                words = s["text"].split(); per = 4; n = math.ceil(len(words) / per)
                k = min(n - 1, int((t - s["t0"]) / max(0.01, s["t1"] - s["t0"]) * n))
                d.text((540, 1600), " ".join(words[k * per:(k + 1) * per]), font=F_SUB, fill=col[s["who"]], anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
        return im

    def audio(self):
        EV = self.EV; n = int((self.dur + 1) * SR); mix = np.zeros(n, np.float32); rng = np.random.default_rng(13)
        def put(at, x, g=1.0):
            i = int(at * SR)
            if 0 <= i < n: mix[i:i + len(x)] += (np.asarray(x, np.float32) * g)[: n - i]
        def noise(m): return rng.standard_normal(m).astype(np.float32)
        def lp(x, k): return np.convolve(x, np.ones(k) / k, "same").astype(np.float32)
        def env(m, tau): return np.exp(-np.arange(m) / (tau * SR)).astype(np.float32)
        def thump(f, m, tau): tt = np.arange(m) / SR; return (np.sin(2 * np.pi * f * tt) * np.exp(-tt / tau)).astype(np.float32)
        def click(g=1.0): x = noise(400); return (x - lp(x, 3)) * env(400, 0.003) * g
        def step(): x = noise(400); return thump(95, 3000, 0.025) * 0.5 + np.pad((x - lp(x, 3)) * env(400, 0.003) * 0.35, (0, 2600))
        def tone(fs, d, g=0.2): tt = np.arange(int(d * SR)) / SR; return (sum(np.sin(2 * np.pi * f * tt) for f in fs) / len(fs) * np.minimum(1, np.minimum(tt, d - tt) / 0.01) * g).astype(np.float32)
        def room(a, b, g):
            i, j = int(a * SR), int(b * SR); m = j - i; mix[i:j] += lp(noise(m), 40) * g
        room(0, EV["s2"], 0.05); room(EV["s2"], EV["s5"], 0.04); room(EV["s5"], EV["s6"], 0.06); room(EV["s6"], EV["end"], 0.03)
        for a_, b_, dens in ((0, EV["s2"], 3), (EV["s4"], EV["s5"], 2)):    # office keyboards
            for typ in range(dens):
                t = a_ + rng.uniform(0, 0.4)
                while t < b_: put(t, click(rng.uniform(0.08, 0.18))); t += rng.uniform(0.08, 0.3)
        t = 0.0
        while t < self.segs[0]["t0"] + 0.2: put(t, click(rng.uniform(0.2, 0.32))); t += rng.uniform(0.06, 0.14)   # Emma typing
        for a_, b_ in (EV["m_in"], EV["t_in"]):
            for k in np.arange(a_ + 0.05, b_, 0.36): put(k, step(), 0.55)
        for k in np.arange(math.ceil(EV["silence12"][0] * 2) / 2, EV["silence12"][1], 0.5): put(k, click(0.45))
        put(EV["close"][1], thump(220, 3000, 0.02) * 0.6 + np.pad(click(0.8), (0, 2600)))               # laptop snaps shut
        # chaos: phones ringing everywhere, paper rustle, Mark dialling
        for k, (off, f1) in enumerate(((0.0, 1.0), (0.55, 1.12), (1.1, 0.94))):
            t = EV["s5"] + off
            while t < EV["s6"] - 0.3:
                for b in (0, 0.55): put(t + b, tone((440 * f1, 480 * f1), 0.4, 0.09))
                t += 2.2
        for k in np.arange(EV["s5"], EV["s6"], 0.45): x = noise(int(0.25 * SR)); put(k + rng.uniform(0, 0.2), (lp(x, 2) - lp(x, 10)) * np.hanning(len(x)) * 0.12)
        digits = [(697, 1209), (770, 1336), (852, 1477), (697, 1336), (941, 1336), (770, 1209), (852, 1336)]
        for k, fs in enumerate(digits): put(EV["dial"][0] + 0.35 + k * 0.13, tone(fs, 0.09, 0.12))
        # home: birds, ringtone, answer click, hang-up beeps
        for k in np.arange(EV["s6"] + 0.3, EV["end"], 1.9):
            tt = np.arange(int(0.12 * SR)) / SR; put(k + rng.uniform(0, 0.5), np.sin(2 * np.pi * (3300 + 800 * np.sin(2 * np.pi * 17 * tt)) * tt) * np.hanning(len(tt)), 0.035)
        t = EV["ring"][0]
        while t < EV["ring"][1]:
            for k, f in enumerate((784, 988, 1175, 1568)): put(t + k * 0.12, tone((f, f * 2), 0.18, 0.12) * env(int(0.18 * SR), 0.08))
            t += 1.0
        put(EV["answer"], click(0.5))
        for k, f in enumerate((620, 520, 440)): put(EV["hang"] + k * 0.18, tone((f,), 0.14, 0.08))
        for s in self.segs: put(s["t0"], s["a"])
        mix = mix[: int(self.dur * SR)]; mix[int(EV["end"] * SR):] = 0
        return (mix / max(1.0, np.abs(mix).max() / 0.95)).astype(np.float32)

if __name__ == "__main__":
    if "--voices" in sys.argv: make_voices(); sys.exit()
    ep = Ep(); print("duration", round(ep.dur, 1))
    if "--sheet" in sys.argv:
        S_ = ep.segs; EV = ep.EV
        ts = [1.2, S_[0]["t0"] + 0.5, S_[1]["t0"] + 0.6, S_[5]["t0"] + 1, S_[6]["t0"] + 0.5, EV["look6"] + 0.6, S_[7]["t0"] + 2, S_[12]["t0"] + 0.8,
              S_[13]["t0"] + 0.5, S_[14]["t0"] + 1, S_[21]["t0"] + 0.4, EV["sip"][0] + 0.6, S_[24]["t0"] + 1, EV["realise"] + 0.3, EV["close"][0] + 0.6,
              S_[29]["t0"] + 0.5, EV["card"][0] + 0.8, S_[30]["t0"] + 0.5, EV["dial"][0] + 0.8, EV["ring"][0] + 0.5, S_[32]["t0"] + 0.5, EV["smug"] + 0.4]
        sheet = Image.new("RGB", (180 * 11, 320 * 2))
        for k, t in enumerate(ts): sheet.paste(ep.frame(t).resize((180, 320)), ((k % 11) * 180, (k // 11) * 320))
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
