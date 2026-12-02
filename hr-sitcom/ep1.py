"""HR CONFIDENTIAL, Episode 1: "A Hostile Work Environment" (stick-figure edition, ~100 s, vertical).
Script by the founder. Everything is driven from the dialogue audio: lip-sync, blinks, acting keyframes, camera cuts
and sound effects are placed relative to the lines, so new voices (e.g. ElevenLabs files in voices/ep1/NN.wav) re-time
the whole episode automatically.
usage: SCR=<scratch with kokoro/> python ep1.py out.mp4 [--part k n] | --sheet png | --still t png | --audio-only"""
import math, os, random, subprocess, sys
import numpy as np, cv2, cairo, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "animator"))
from layered import viseme_track, viseme_at, smooth
from stickdraw import head, figure, ink, ellipse, mug, INK

SCR = os.environ.get("SCR", "/tmp"); SR = 24000; FPS = 30; W, H = 1080, 1920
FONT = "/usr/share/fonts/opentype/inter/"
F_CAP = ImageFont.truetype(FONT + "Inter-Medium.otf", 40); F_SUB = ImageFont.truetype(FONT + "Inter-ExtraBold.otf", 58)
F_SUBI = ImageFont.truetype(FONT + "Inter-BoldItalic.otf", 54) if os.path.exists(FONT + "Inter-BoldItalic.otf") else F_SUB
F_UI = ImageFont.truetype(FONT + "Inter-Medium.otf", 34); F_UIB = ImageFont.truetype(FONT + "Inter-Bold.otf", 38)
F_TITLE = ImageFont.truetype(FONT + "Inter-ExtraBold.otf", 96)

# ---------------------------------------------------------------- script: (who, text, silence before, style)
# who: J Jade, K Kevin, N Jade's internal narration (mouth closed)
SCRIPT = [
    ("N", "Monday. Eight oh three in the morning. I've been at work for three minutes, and nobody has ruined my day yet.", 2.6, "narr"),
    ("N", "And there it is.", 3.0, "narr"),
    ("K", "I need to file a formal complaint.", 1.25, "whine"),
    ("J", "Good morning, Kevin.", 0.6, "flat"),
    ("K", "There's nothing good about this morning, Jade.", 0.35, "whine"),
    ("J", "Okay... what happened?", 1.9, "flat"),
    ("K", "Sarah humiliated me in front of the entire department.", 0.35, "whine"),
    ("J", "What did she say?", 0.45, "flat"),
    ("K", "She asked me why I was late.", 0.4, "whine"),
    ("J", "Were you late?", 2.3, "flat"),
    ("K", "That's completely irrelevant!", 0.3, ""),
    ("J", "It's actually incredibly relevant.", 0.45, "flat"),
    ("K", "I was only forty five minutes late!", 0.35, "whine"),
    ("J", "Only.", 1.6, "whisper"),
    ("K", "And this isn't the first time! She's been targeting me. For weeks.", 1.1, "whine"),
    ("J", "How exactly?", 0.4, "flat"),
    ("K", "Last Thursday... she asked me to finish a spreadsheet.", 0.35, "whine"),
    ("J", "Isn't that... your job?", 0.5, "flat"),
    ("K", "It's the way she asked!", 0.3, "whine"),
    ("J", "How did she ask?", 0.45, "flat"),
    ("K", "She said, Kevin, could you please finish the spreadsheet?", 0.35, "whine"),
    ("J", "That monster.", 2.4, "flat"),
    ("K", "Exactly!", 0.3, "yell"),
    ("K", "I think I deserve compensation... for emotional distress.", 2.4, "whine"),
    ("J", "Kevin. You were asked to arrive on time... and do your job.", 0.5, "flat"),
    ("K", "So you're taking management's side?!", 0.35, "yell"),
    ("J", "I'm taking the side of reality.", 0.45, "flat"),
    ("K", "I'd like to speak to someone above you.", 0.35, ""),
    ("J", "Of course.", 0.55, "flat"),
    ("J", "Try God.", 0.8, "flat"),
    ("J", "I should've become a florist.", 11.2, "tired"),
]
SUB = {20: "She said, \"Kevin, could you please finish the spreadsheet?\"", 0: "Monday. 8:03 in the morning. I've been at work for three minutes, and nobody has ruined my day yet.",
       12: "I was only 45 minutes late!", 22: "EXACTLY!"}
VOICE = {"J": ("af_heart", 0.9, 1.0), "N": ("af_heart", 0.93, 1.0), "K": ("am_puck", 1.1, 1.1)}
OUTRO = 4.0

# ---------------------------------------------------------------- audio
def kokoro_line(kk, who, text, style):
    v, sp, pitch = VOICE[who]
    if style == "flat": sp *= 0.94
    if style == "tired": sp *= 0.85
    a, _ = kk.create(text, voice=v, speed=sp, lang="en-us")
    a = np.asarray(a, np.float32); idx = np.where(np.abs(a) > 0.008)[0]; a = a[max(0, idx[0] - 240): idx[-1] + 1200]
    if pitch != 1: a = np.interp(np.linspace(0, len(a) - 1, int(len(a) / pitch)), np.arange(len(a)), a).astype(np.float32)
    a = a / np.abs(a).max() * 0.8
    if style in ("yell", "whine"):
        a = np.tanh(a * (2.6 if style == "yell" else 1.8)) / np.tanh(2.6 if style == "yell" else 1.8)
        if style == "whine":
            tt = np.arange(len(a)) / SR; idx = np.clip(np.arange(len(a)) + 0.0011 * SR * np.sin(2 * np.pi * 5.5 * tt), 0, len(a) - 1)
            a = np.interp(idx, np.arange(len(a)), a).astype(np.float32)
        a = a / np.abs(a).max() * 0.88
    if style == "whisper":
        env = np.convolve(np.abs(a), np.ones(240) / 240, "same")
        n = np.random.default_rng(1).standard_normal(len(a)).astype(np.float32); n = n - np.convolve(n, np.ones(6) / 6, "same")
        a = 0.8 * (a - np.convolve(a, np.ones(9) / 9, "same")) + 0.35 * a + n * env * 2.2; a = a / np.abs(a).max() * 0.55
    if style == "narr": a = a * 0.82
    return a.astype(np.float32)

def thought_echo(a):
    """inner-monologue treatment: softened, with a short echo and a small diffuse tail"""
    ir = np.zeros(int(0.9 * SR), np.float32); ir[0] = 1.0
    for d, g in ((0.075, 0.42), (0.15, 0.3), (0.24, 0.2), (0.36, 0.12), (0.52, 0.07)): ir[int(d * SR)] += g
    tail = np.random.default_rng(4).standard_normal(len(ir)).astype(np.float32) * np.exp(-np.arange(len(ir)) / (0.22 * SR)) * 0.02
    ir += tail; y = np.convolve(a, ir)[: len(a) + len(ir) // 2]
    y = np.convolve(y, np.ones(3) / 3, "same")                                   # a touch softer
    return (y / np.abs(y).max() * 0.75).astype(np.float32)

def load_line(i, who, text, style, kk):
    f = os.path.join(HERE, "voices", "ep1", f"{i:02d}.wav")                      # drop-in recorded/ElevenLabs lines
    if os.path.exists(f):
        a, sr = sf.read(f, dtype="float32")
        if a.ndim > 1: a = a.mean(1)
        if sr != SR: a = np.interp(np.linspace(0, len(a) - 1, int(len(a) * SR / sr)), np.arange(len(a)), a).astype(np.float32)
        a = a / (np.abs(a).max() + 1e-9) * 0.85
        return thought_echo(a) if who == "N" else a
    return kokoro_line(kk, who, text, style)

def build():
    from kokoro_onnx import Kokoro
    kk = Kokoro(f"{SCR}/kokoro/kokoro-v1.0.onnx", f"{SCR}/kokoro/voices-v1.0.bin")
    segs, t = [], 0.0
    for i, (who, text, gap, style) in enumerate(SCRIPT):
        t += gap; a = load_line(i, who, text, style, kk)
        ph = kk.tokenizer.phonemize(text, "en-us")
        segs.append(dict(i=i, who=who, text=SUB.get(i, text), style=style, t0=t, t1=t + len(a) / SR, a=a,
                         track=viseme_track(ph, a, SR, t) if who != "N" else []))
        t += len(a) / SR
    dur = t + 0.9 + OUTRO
    return segs, dur

def ev(segs):
    """named moments (seconds), all derived from the dialogue timing"""
    T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    return dict(sip1=0.9, sip2=E(0) + 0.15, steps=E(0) + 0.45, bang=E(0) + 2.4, walk_in=(E(0) + 2.55, E(0) + 3.95),
                mug_down=E(4) + 0.3, clink=E(4) + 1.05, turn13=E(12) + 0.25, look22=E(22) + 0.35, back23=T(23) - 0.3,
                point=T(29) - 0.35, gasp=E(29) + 1.1, walk_out=(E(29) + 2.3, E(29) + 3.5), slam=E(29) + 3.75,
                sip3=E(29) + 4.4, ding=E(29) + 6.3, screen=(E(29) + 6.65, E(29) + 9.25), breath=E(29) + 9.4,
                open_eyes=E(29) + 10.9, end=E(30) + 0.9, silence9=(E(8) + 0.2, T(9) - 0.1), silence21=(E(20) + 0.2, T(21) - 0.1))

def sfx(segs, dur):
    EV = ev(segs); mix = np.zeros(int((dur + 1) * SR), np.float32); rng = np.random.default_rng(11)
    def put(at, x, g=1.0):
        i = int(at * SR)
        if 0 <= i < len(mix): mix[i:i + len(x)] += (x * g)[: len(mix) - i]
    def noise(n): return rng.standard_normal(n).astype(np.float32)
    def lp(x, k): return np.convolve(x, np.ones(k) / k, "same").astype(np.float32)
    def env_exp(n, tau): return np.exp(-np.arange(n) / (tau * SR)).astype(np.float32)
    def thump(f, n, tau): tt = np.arange(n) / SR; return (np.sin(2 * np.pi * f * tt) * np.exp(-tt / tau)).astype(np.float32)
    def plus(*xs):
        out = np.zeros(max(len(x) for x in xs), np.float32)
        for x in xs: out[:len(x)] += x
        return out
    # office ambience: soft room tone + air-con hum + distant murmur
    n = len(mix); amb = lp(noise(n), 40) * 0.05 + np.sin(2 * np.pi * 110 * np.arange(n) / SR).astype(np.float32) * 0.004
    mur = lp(noise(n), 6) - lp(noise(n), 60); slow = 0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * np.arange(n) / SR)
    mix += amb + (mur * slow * 0.012).astype(np.float32)
    # keyboard (opening)
    t = 0.05
    while t < 0.75:
        x = noise(int(0.008 * SR)); x = x - lp(x, 3); put(t, x * env_exp(len(x), 0.002), 0.25 * rng.uniform(0.6, 1)); t += rng.uniform(0.06, 0.14)
    # sips + mug clinks
    def sip(at):
        m = int(0.5 * SR); x = noise(m); x = lp(x, 3) - lp(x, 12); tt = np.arange(m) / SR
        put(at, x * np.sin(np.pi * tt / 0.5) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 28 * tt)), 0.5)
    clink = (np.sin(2 * np.pi * 2300 * np.arange(3600) / SR) + 0.6 * np.sin(2 * np.pi * 3170 * np.arange(3600) / SR)).astype(np.float32) * env_exp(3600, 0.03)
    put(EV["clink"], clink * 0.12 + thump(140, 3600, 0.03) * 0.3)
    # footsteps approaching, door bang open, steps inside
    for k in range(5): put(EV["steps"] + k * 0.38, plus(thump(85, 2400, 0.03) * 0.5, (lambda x: x - lp(x, 3))(noise(300)) * env_exp(300, 0.003) * 0.3), 0.25 + 0.12 * k)
    put(EV["bang"] - 0.05, (lambda x: x - lp(x, 2))(noise(240)) * env_exp(240, 0.002), 0.3)                       # latch
    put(EV["bang"], thump(62, 9000, 0.09) * 0.9 + lp(noise(9000), 25) * env_exp(9000, 0.08) * 1.4, 0.9)
    a, b = EV["walk_in"]
    for k in np.arange(a + 0.1, b, 0.35): put(k, plus(thump(95, 2000, 0.025) * 0.5, (lambda x: x - lp(x, 3))(noise(250)) * env_exp(250, 0.003) * 0.35), 0.5)
    a, b = EV["walk_out"]
    for k in np.arange(a + 0.05, b, 0.3): put(k, plus(thump(95, 2000, 0.025) * 0.6, (lambda x: x - lp(x, 3))(noise(250)) * env_exp(250, 0.003) * 0.4), 0.6)
    put(EV["slam"], thump(55, 12000, 0.12) * 1.0 + lp(noise(12000), 20) * env_exp(12000, 0.1) * 1.6, 1.0)
    put(EV["slam"] + 0.12, lp(noise(6000), 4) * env_exp(6000, 0.05) * np.sin(2 * np.pi * 18 * np.arange(6000) / SR).astype(np.float32), 0.25)   # frame rattle
    # loud clock in the awkward silences
    for a, b in (EV["silence9"], EV["silence21"]):
        for k in np.arange(math.ceil(a * 2) / 2, b, 0.5):
            x = noise(300); put(k, plus((x - lp(x, 2)) * env_exp(300, 0.002), thump(1800, 600, 0.004) * 0.4), 0.5)
    # Kevin's offended gasp, email ding, Jade's deep breath
    m = int(0.35 * SR); x = noise(m); x = lp(x, 4) - lp(x, 30); put(EV["gasp"], x * np.sin(np.pi * np.arange(m) / m) ** 0.6, 0.9)
    tt = np.arange(int(0.5 * SR)) / SR
    put(EV["ding"], (np.sin(2 * np.pi * 1318.5 * tt) * np.exp(-tt / 0.18)).astype(np.float32), 0.25)
    put(EV["ding"] + 0.16, (np.sin(2 * np.pi * 1760 * tt) * np.exp(-tt / 0.25)).astype(np.float32), 0.25)
    for at, d, up in ((EV["breath"], 0.95, True), (EV["breath"] + 1.0, 1.1, False)):
        m = int(d * SR); x = lp(noise(m), 5) - lp(noise(m), 40); e = np.linspace(0, 1, m) if up else np.linspace(1, 0, m)
        put(at, x * np.sin(np.pi * np.linspace(0, 1, m)) ** 0.5 * (0.4 + 0.6 * e), 0.8)
    return mix

def theme(dur, rng):
    n = int(dur * SR); out = np.zeros(n + SR, np.float32); beat = 0.5
    def note(f, at, d, kind, g):
        m = int(d * SR); tt = np.arange(m) / SR; i = int(at * SR)
        if i >= n: return
        if kind == "bass": w = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(4 * np.pi * f * tt) * np.exp(-tt / 0.05)) * np.exp(-tt / 0.18)
        elif kind == "keys": w = sum(np.sin(2 * np.pi * f * h * tt) / h ** 1.5 for h in (1, 2, 3, 4)) * np.exp(-tt / 0.22)
        else: w = sum(np.sin(2 * np.pi * f * h * tt + 0.3 * h) / h for h in range(1, 7)) * np.minimum(1, tt / 0.03) * np.exp(-tt / 0.6)
        out[i:i + m] += (w * g).astype(np.float32)[: len(out) - i]
    bassline = [(65.4, 0), (65.4, 0.75), (98, 1.5), (110, 2), (98, 2.75), (82.4, 3.5)]
    chords = [(261.6, 329.6, 392), (220, 261.6, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7)]
    for bar in range(int(dur / 2) + 1):
        b0 = bar * 2.0
        for f, off in bassline: note(f * (1.0 if bar % 2 == 0 else 0.89), b0 + off * beat, 0.4, "bass", 0.55)
        for k in range(4):
            kk = int(0.15 * SR); tt = np.arange(kk) / SR; i = int((b0 + k * beat) * SR)
            if i + kk < n:
                out[i:i + kk] += ((np.sin(2 * np.pi * 55 * tt * np.exp(-tt / 0.05)) * np.exp(-tt / 0.08) * 0.7) if k % 2 == 0 else rng.standard_normal(kk) * np.exp(-tt / 0.05) * 0.35).astype(np.float32)
        for off in (0.5, 1.5, 2.5, 3.25):
            for f in chords[bar % 4]: note(f, b0 + off * beat, 0.3, "keys", 0.09)
    for f in (261.6, 329.6, 392, 523.2): note(f, dur - 1.1, 1.0, "brass", 0.11)
    out = out[:n]; out[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR)); return (out / (np.abs(out).max() + 1e-9) * 0.5).astype(np.float32)

# ---------------------------------------------------------------- set: flat cartoon office with a door
def office():
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
    def rect(x0, y0, x1, y1, col, w=0, r=0):
        if r:
            c.new_sub_path(); c.arc(x1 - r, y0 + r, r, -math.pi / 2, 0); c.arc(x1 - r, y1 - r, r, 0, math.pi / 2)
            c.arc(x0 + r, y1 - r, r, math.pi / 2, math.pi); c.arc(x0 + r, y0 + r, r, math.pi, 1.5 * math.pi); c.close_path()
        else: c.rectangle(x0, y0, x1 - x0, y1 - y0)
        c.set_source_rgb(*col); c.fill_preserve()
        if w: ink(c, w)
        else: c.new_path()
    g = cairo.LinearGradient(0, 0, 0, 1180); g.add_color_stop_rgb(0, 0.97, 0.9, 0.76); g.add_color_stop_rgb(1, 0.93, 0.84, 0.68)
    c.rectangle(0, 0, W, 1180); c.set_source(g); c.fill()
    rect(0, 0, W, 70, (0.99, 0.95, 0.86)); c.move_to(0, 70); c.line_to(W, 70); c.set_source_rgb(0.8, 0.7, 0.55); c.set_line_width(4); c.stroke()
    g = cairo.LinearGradient(0, 1180, 0, H); g.add_color_stop_rgb(0, 0.9, 0.86, 0.79); g.add_color_stop_rgb(1, 0.95, 0.92, 0.86)
    c.rectangle(0, 1180, W, H - 1180); c.set_source(g); c.fill()
    c.set_source_rgba(0.75, 0.7, 0.62, 0.7); c.set_line_width(3)
    for y in (1250, 1350, 1480, 1650, 1870): c.move_to(0, y); c.line_to(W, y); c.stroke()
    for k in range(-6, 9): c.move_to(540 + k * 90, 1180); c.line_to(540 + k * 260, H); c.stroke()
    rect(0, 1160, W, 1192, (0.82, 0.72, 0.58), 3)
    # window (centre) with city
    rect(500, 290, 810, 860, (0.88, 0.9, 0.93), 5, 6)
    g = cairo.LinearGradient(0, 310, 0, 840); g.add_color_stop_rgb(0, 0.62, 0.8, 0.95); g.add_color_stop_rgb(1, 0.82, 0.91, 0.98)
    c.rectangle(520, 310, 270, 530); c.set_source(g); c.fill()
    for x, w, h in ((525, 50, 240), (580, 44, 370), (628, 64, 210), (696, 48, 320), (748, 40, 250)):
        c.rectangle(x, 840 - h, w, h); c.set_source_rgb(0.56, 0.69, 0.83); c.fill()
    c.set_source_rgb(0.88, 0.9, 0.93); c.rectangle(649, 310, 12, 530); c.fill(); c.rectangle(520, 560, 270, 12); c.fill()
    rect(485, 852, 825, 880, (0.92, 0.93, 0.95), 4, 4)
    # framed picture
    rect(40, 300, 330, 520, (0.55, 0.33, 0.2), 5, 4); rect(60, 320, 310, 500, (0.93, 0.85, 0.72), 3)
    c.move_to(76, 482); c.curve_to(140, 372, 200, 452, 296, 352); c.line_to(296, 482); c.close_path(); c.set_source_rgb(0.82, 0.68, 0.52); c.fill()
    rect(100, 350, 170, 412, (0.86, 0.75, 0.6))
    # clock
    c.arc(410, 330, 60, 0, 2 * math.pi); c.set_source_rgb(0.58, 0.36, 0.22); c.fill_preserve(); ink(c, 5)
    c.arc(410, 330, 48, 0, 2 * math.pi); c.set_source_rgb(0.99, 0.97, 0.93); c.fill_preserve(); ink(c, 3)
    for k in range(12):
        a = k * math.pi / 6; c.move_to(410 + 40 * math.cos(a), 330 + 40 * math.sin(a)); c.line_to(410 + 45 * math.cos(a), 330 + 45 * math.sin(a)); ink(c, 3)
    # door frame + dark doorway (the door itself is drawn per frame)
    rect(845, 455, 1065, 1185, (0.74, 0.6, 0.46), 5); rect(865, 475, 1045, 1180, (0.22, 0.2, 0.22), 0)
    c.set_source_rgb(0.32, 0.3, 0.3); c.rectangle(865, 1060, 180, 120); c.fill()
    # plant + chair
    rect(30, 1060, 130, 1190, (0.85, 0.55, 0.38), 4, 8)
    for a in (-55, -25, 5, 35, 60):
        aa = math.radians(a); c.move_to(80, 1065); c.curve_to(80 + 40 * math.sin(aa), 980, 80 + 120 * math.sin(aa), 950 - 60 * math.cos(aa), 80 + 140 * math.sin(aa), 930 - 90 * math.cos(aa))
        c.set_source_rgb(0.33, 0.6, 0.36); c.set_line_width(22); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    rect(200, 760, 470, 1090, (0.55, 0.17, 0.16), 5, 60); rect(230, 790, 440, 1050, (0.62, 0.21, 0.19), 0, 45)
    s.flush(); bg = np.ndarray((H, W, 4), np.uint8, s.get_data())[..., :3].copy()
    d = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(d)
    rect(440, 880, 620, 1010, (0.17, 0.18, 0.22), 5, 10); rect(510, 1005, 550, 1055, (0.2, 0.2, 0.24), 4); rect(465, 1048, 595, 1062, (0.2, 0.2, 0.24), 3, 4)
    rect(250, 1045, 430, 1060, (0.15, 0.15, 0.18), 3, 4)
    rect(20, 1052, 680, 1100, (0.66, 0.3, 0.2), 5, 8); rect(40, 1098, 660, 1470, (0.52, 0.2, 0.14), 5, 4)
    for x0, x1 in ((70, 340), (360, 630)):
        rect(x0, 1130, x1, 1440, (0.6, 0.26, 0.18), 4, 4); rect(x0 + 24, 1160, x1 - 24, 1410, (0.7, 0.4, 0.22), 3, 3)
    c.new_path(); c.move_to(470, 1022); c.line_to(588, 1022)                      # tiny screen glow on the monitor edge
    d.flush(); desk = np.ndarray((H, W, 4), np.uint8, d.get_data()).astype(np.float32).copy()
    return bg, desk

def draw_door(c, openu):
    if openu < 0.02:
        c.rectangle(865, 475, 180, 705); c.set_source_rgb(0.6, 0.38, 0.24); c.fill_preserve(); ink(c, 4)
        for y0, y1 in ((510, 800), (850, 1140)):
            c.rectangle(890, y0, 130, y1 - y0); c.set_source_rgb(0.66, 0.43, 0.27); c.fill_preserve(); ink(c, 3)
        c.arc(888, 830, 10, 0, 2 * math.pi); c.set_source_rgb(0.9, 0.75, 0.3); c.fill_preserve(); ink(c, 3)
    else:
        wx = 1045 - 180 * (1 - openu) - 30 * openu                                # door swung into the room, hinged right
        c.move_to(1045, 475); c.line_to(wx, 440); c.line_to(wx, 1215); c.line_to(1045, 1180); c.close_path()
        c.set_source_rgb(0.6, 0.38, 0.24); c.fill_preserve(); ink(c, 4)

def clock_hands(c, t):
    mins = 3 + t / 60
    for a, L, wdt, col in (((8 + mins / 60) / 12 * 2 * math.pi, 25, 6, INK), (mins / 60 * 2 * math.pi, 36, 4, INK),
                           (math.floor(t) / 60 * 2 * math.pi, 40, 2.5, (0.75, 0.2, 0.2))):
        c.move_to(410, 330); c.line_to(410 + L * math.sin(a), 330 - L * math.cos(a)); c.set_source_rgb(*col); c.set_line_width(wdt); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()

# ---------------------------------------------------------------- acting: keyframe tracks
def track_value(keys, t, name, default):
    cur = default
    for tk, d, p in keys:
        if name not in p: continue
        if t < tk: break
        v = p[name]
        if isinstance(v, (str, type(None), bool)): cur = v; continue
        u = smooth((t - tk) / d) if d > 0 else 1.0
        cur = tuple(a + (b - a) * u for a, b in zip(cur, v)) if isinstance(v, tuple) else cur + (v - cur) * u
    return cur

JD = dict(face=0.45, look=(0.85, 0.0), lid=0.48, brow=0.0, browR=0.0, smile=-0.1, smirk=0.0, sad=0.0, anger=0.0, tilt=0.0,
          armL=(60.0, 190.0), armR=(0.0, 40.0), kindL=None, kindR="mug", front=False, typing=0.0, mugdesk=False, gape=0.0)
KD = dict(x=950.0, face=-0.6, look=(-0.85, 0.0), lid=0.15, brow=0.3, browR=0.0, smile=0.0, smirk=0.0, sad=0.6, anger=0.2, tilt=0.0,
          armL=(-20.0, 190.0), armR=(20.0, 190.0), kindL=None, kindR=None, walk=0.0, visible=False, gape=0.0, wig=0.0, front=False)
POSE = {"rest": ((-20, 190), (20, 190)), "chest": ((-20, 190), (-62, 28)), "crossed": ((72, 92), (-72, 100)), "wide": ((-150, 10), (150, 10)),
        "wave": ((-20, 190), (120, 10)), "shrug": ((-95, -25), (95, -25)), "pointJ": ((-205, -15), (20, 190)), "mock": ((-55, -85), (55, -85)),
        "up": ((-90, -175), (90, -175)), "hips": ((-58, 118), (58, 118)), "gasp": ((-20, 190), (-58, -58)), "flail": ((-80, -125), (80, -125))}

def acting(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    J, K = [], []
    def j(t, d=0.25, **p): J.append((t, d, p))
    def k(t, d=0.22, pose=None, **p):
        if pose:
            p["armL"], p["armR"] = tuple(map(float, POSE[pose][0])), tuple(map(float, POSE[pose][1]))
            p.setdefault("kindL", "point" if pose == "pointJ" else None); p.setdefault("kindR", None)
        K.append((t, d, p))
    # ---- scene 1: Monday morning
    j(0, 0, face=0.1, look=(0.25, 0.55), lid=0.55, armL=(120.0, 184.0), typing=1.0, smile=0.15)
    j(EV["sip1"], 0.35, front=True, armR=(-36.0, -60.0), typing=0.0, armL=(60.0, 190.0), lid=0.85, smile=0.3)
    j(EV["sip1"] + 0.9, 0.4, front=False, armR=(0.0, 40.0), lid=0.62, look=(0.0, 0.1), face=0.05)
    j(T(0) + 0.5, 0.6, smile=0.35, lid=0.6)
    j(EV["sip2"], 0.35, front=True, armR=(-36.0, -60.0), lid=0.85)
    j(EV["bang"], 0.08, lid=0.0, look=(1.0, -0.05), face=0.5, brow=0.5, smile=0.0)
    j(EV["bang"] + 0.6, 0.5, front=False, armR=(0.0, 40.0), brow=0.0, lid=0.35)
    j(T(1) - 0.2, 0.45, face=0.15, look=(0.0, 0.0), lid=0.55, smile=-0.15)
    k(EV["bang"] - 0.02, 0, visible=True, x=950.0, walk=1.0, pose="rest")
    k(EV["walk_in"][0], EV["walk_in"][1] - EV["walk_in"][0], x=790.0)
    k(EV["walk_in"][1] - 0.15, 0.15, walk=0.0)
    # ---- scene 2: the complaint
    j(E(1) + 0.4, 0.4, face=0.45, look=(0.85, 0.0), lid=0.48)
    k(T(2) - 0.2, pose="chest", sad=0.8, brow=0.6, tilt=-3.0)
    j(T(3), 0.3, smile=0.1, lid=0.5)
    k(T(4) - 0.15, pose="crossed", anger=0.5, sad=0.3, lid=0.3, tilt=0.0)
    j(EV["mug_down"], 0.6, armR=(72.0, 205.0)); j(EV["clink"], 0, kindR=None, mugdesk=True); j(EV["clink"] + 0.05, 0.4, armR=(80.0, 180.0))
    j(T(5) - 0.1, 0.3, brow=0.25, smile=-0.1)
    k(T(6) - 0.15, pose="chest", sad=1.0, anger=0.0, brow=0.7, lid=0.1)
    j(T(7) - 0.1, 0.3, brow=0.0)
    k(T(8) - 0.15, pose="wide", brow=0.9)
    j(EV["silence9"][0], 1.2, lid=0.58, look=(0.9, 0.0)); k(EV["silence9"][0] + 0.3, 0.4, pose="hips", brow=0.4)
    j(T(9) - 0.2, 0.3, browR=0.9)
    k(T(10) - 0.15, pose="wave", anger=0.45, sad=0.2, lid=0.4, brow=0.0)
    j(T(11) - 0.15, 0.3, browR=0.0, brow=0.35, tilt=-4.0)
    k(T(12) - 0.15, pose="shrug", lid=0.15, sad=0.6, anger=0.0, brow=0.8)
    j(E(11) + 0.2, 0.3, brow=0.0, tilt=0.0)
    j(EV["turn13"], 0.5, face=0.0, look=(0.0, 0.0), lid=0.52)
    j(T(13) - 0.35, 0.25, armR=(-55.0, -62.0), front=True)
    j(E(13) + 0.6, 0.35, armR=(80.0, 180.0), front=False)
    k(E(12) + 0.3, 0.4, pose="hips", brow=0.4)
    # ---- scene 3: the evidence
    j(E(13) + 0.9, 0.4, face=0.45, look=(0.85, 0.0), lid=0.48)
    k(T(14) - 0.15, pose="chest", sad=0.9, brow=0.6); k(T(14) + 1.4, 0.3, pose="wide")
    j(T(15) - 0.1, 0.3, brow=0.2)
    k(T(16) - 0.15, pose="shrug", brow=0.7)
    j(T(17) - 0.15, 0.3, browR=0.8, brow=0.0)
    k(T(18) - 0.15, pose="chest", sad=1.0, lid=0.35, tilt=-4.0)
    j(T(19) - 0.1, 0.3, browR=0.0, brow=0.2)
    k(T(20) - 0.15, pose="mock", wig=1.0, sad=0.3, brow=1.0, lid=0.0, tilt=0.0)
    k(E(20) + 0.1, 0.3, wig=0.0, pose="hips", sad=0.8, brow=0.7)
    j(EV["silence21"][0], 1.5, lid=0.62, brow=0.0, look=(0.9, 0.02))
    j(T(21) - 0.1, 0.2, smile=-0.2)
    k(T(22) - 0.12, 0.12, pose="up", brow=1.0, sad=0.2, anger=0.3, lid=0.0)
    j(EV["look22"], 0.45, face=0.0, look=(0.0, 0.0), lid=0.62, sad=0.45, smile=-0.25)
    k(E(22) + 0.6, 0.4, pose="hips", brow=0.6, sad=0.6, anger=0.2)
    # ---- scene 4: the escalation
    j(EV["back23"], 0.4, face=0.45, look=(0.85, 0.0), lid=0.5, sad=0.0, smile=-0.1)
    k(T(23) - 0.15, pose="chest", tilt=-6.0, lid=0.35, sad=0.5, anger=0.0, brow=0.5)
    j(T(24) - 0.1, 0.3, brow=0.15)
    k(T(25) - 0.15, pose="pointJ", anger=0.85, sad=0.1, tilt=0.0, lid=0.2, brow=0.0)
    j(T(26) - 0.1, 0.3, smirk=0.35, brow=0.0)
    k(T(27) - 0.15, pose="crossed", anger=0.5, lid=0.38, tilt=-3.0)
    j(T(28) - 0.1, 0.3, smile=0.25, smirk=0.0)
    j(EV["point"], 0.3, front=True, armR=(115.0, -205.0), kindR="point", look=(0.6, -0.6), face=0.35)
    j(E(29) + 1.4, 0.4, front=False, armR=(80.0, 180.0), kindR=None, look=(0.85, 0.0), smile=-0.1)
    # ---- scene 5: the ending
    k(EV["gasp"], 0.15, pose="gasp", front=True, gape=0.55, sad=0.5, brow=1.0, anger=0.0, lid=0.0, tilt=3.0)
    k(EV["walk_out"][0] - 0.25, 0.2, front=False, gape=0.0, face=0.6, look=(0.85, 0.0), pose="rest", anger=0.8, sad=0.0, brow=0.0, walk=1.0)
    k(EV["walk_out"][0], EV["walk_out"][1] - EV["walk_out"][0], x=965.0)
    k(EV["slam"] - 0.08, 0, visible=False)
    j(EV["walk_out"][0], 0.3, look=(1.0, 0.0), face=0.55)
    j(EV["slam"], 0.06, lid=0.2); j(EV["slam"] + 0.3, 0.3, lid=0.5)
    j(EV["sip3"], 0.35, armR=(72.0, 205.0)); j(EV["sip3"] + 0.35, 0, kindR="mug", mugdesk=False)
    j(EV["sip3"] + 0.4, 0.4, front=True, armR=(-36.0, -60.0), lid=0.8, face=0.1, look=(0.0, 0.2))
    j(EV["sip3"] + 1.4, 0.4, front=False, armR=(0.0, 40.0), lid=0.5)
    j(EV["ding"] + 0.05, 0.25, look=(0.25, 0.6), face=0.15, brow=0.3)
    j(EV["breath"] - 0.1, 0.9, lid=1.0, face=0.0, look=(0.0, 0.0), brow=0.0, smile=-0.25)
    j(EV["open_eyes"], 0.35, lid=0.56, sad=0.3)
    return J, K

def dialog_face(segs, who, t):
    for s in segs:
        if s["who"] == who and s["t0"] - 0.05 <= t <= s["t1"] + 0.05 and s["track"]:
            c = viseme_at(s["track"], t, s["t1"]); return c, s
    return {}, None

def impulse(t, cues, decay=0.25):
    return sum(math.exp(-(t - c) / decay) * math.sin(min(t - c, 0.5) / 0.5 * math.pi * 1.25) for c in cues if 0 <= t - c < 1)

# ---------------------------------------------------------------- camera: cuts between set-ups, slow push inside each shot
SHOTS = {"wide": (1.22, 590, 930), "jade": (1.95, 345, 830), "jadecu": (2.75, 340, 790), "kevin": (1.95, 790, 810),
         "kevincu": (2.6, 790, 700), "two": (1.45, 560, 880)}

def cuts(segs):
    EV = ev(segs); T = lambda i: segs[i]["t0"]; E = lambda i: segs[i]["t1"]
    L = [(0, "jade"), (EV["bang"] - 0.02, "wide"), (T(1) - 0.3, "jade"), (EV["walk_in"][0] + 0.2, "wide"), (T(2) - 0.1, "kevin"),
         (T(3) - 0.1, "jade"), (T(4) - 0.1, "kevin"), (EV["mug_down"], "jade"), (T(6) - 0.1, "two"), (T(7) - 0.1, "jade"),
         (T(8) - 0.1, "kevin"), (EV["silence9"][0], "jade"), (T(10) - 0.1, "kevin"), (T(11) - 0.1, "jade"), (T(12) - 0.1, "two"),
         (EV["turn13"] + 0.1, "jadecu"), (E(13) + 0.8, "wide"), (T(15) - 0.1, "jade"), (T(16) - 0.1, "kevin"), (T(17) - 0.1, "jade"),
         (T(18) - 0.1, "kevin"), (T(19) - 0.1, "jade"), (T(20) - 0.1, "kevincu"), (EV["silence21"][0], "jade"), (T(22) - 0.08, "kevincu"),
         (EV["look22"] + 0.2, "jadecu"), (T(23) - 0.1, "wide"), (T(24) - 0.1, "jade"), (T(25) - 0.1, "kevin"), (T(26) - 0.1, "jade"),
         (T(27) - 0.1, "kevin"), (T(28) - 0.1, "jade"), (EV["point"] - 0.05, "wide"), (EV["gasp"], "kevincu"), (EV["walk_out"][0] - 0.2, "wide"),
         (EV["slam"] + 0.4, "jade"), (EV["screen"][0], "screen"), (EV["screen"][1], "jadecu"), (EV["end"], "black")]
    return L

# ---------------------------------------------------------------- frame
class Ep:
    def __init__(self):
        self.segs, self.dur = build()
        self.J, self.K = acting(self.segs); self.cuts = cuts(self.segs); self.EV = ev(self.segs)
        self.bg, self.desk = office()
        self.acc = {w: [] for w in "JK"}
        for s in self.segs:
            if s["who"] in "JK":
                env = np.convolve(np.abs(s["a"]), np.ones(720) / 720, "same"); e = env[::240]; thr = np.percentile(e, 70)
                self.acc[s["who"]] += [s["t0"] + i * 240 / SR for i in range(2, len(e) - 2) if e[i] > thr and e[i] == e[i - 2:i + 3].max()]
        rnd = random.Random(9); self.blink = {w: sorted(rnd.uniform(0.5, self.dur) for _ in range(int(self.dur / 3.2))) for w in "JK"}

    def audio(self):
        mix = sfx(self.segs, self.dur)
        for s in self.segs: i = int(s["t0"] * SR); mix[i:i + len(s["a"])] += s["a"]
        th = theme(OUTRO + 0.2, np.random.default_rng(5)); i = int(self.EV["end"] * SR); mix[i:i + len(th)] += th[: len(mix) - i]
        mix = mix[: int(self.dur * SR)]; return (mix / max(1.0, np.abs(mix).max() / 0.95)).astype(np.float32)

    def shot(self, t):
        cur, start = self.cuts[0][1], 0.0
        for tk, name in self.cuts:
            if t >= tk: cur, start = name, tk
        return cur, start

    def state(self, who, t):
        keys, D = (self.J, JD) if who == "J" else (self.K, KD)
        st = {n: track_value(keys, t, n, D[n]) for n in D}
        f = {n: st[n] for n in ("face", "look", "lid", "brow", "browR", "smile", "smirk", "sad", "anger")}
        f["blink"] = max([math.sin(math.pi * smooth((t - b) / 0.16)) if b <= t <= b + 0.16 else 0 for b in self.blink[who]] + [0])
        if f["lid"] >= 0.95: f["blink"] = 0
        m, s = dialog_face(self.segs, who, t); f.update(m)
        if st["gape"] > 0.02 and not s: f["open"] = st["gape"]; f["round"] = 0.6
        acc = impulse(t, self.acc[who]) if s else 0.0
        if who == "K" and st["gape"] < 0.02:
            f["anger"] = max(f["anger"], 0.9); f["sad"] = min(f["sad"], 0.15); f["smile"] = -0.8; f["brow"] = min(f["brow"], 0.2)
            f["lid"] = max(f["lid"], 0.24); f["rage"] = 1.0; f["flush"] = 0.75 if s else 0.35
            acc *= 1.7
        tilt = st["tilt"] + 2.6 * acc * (1 if int(t * 1.5) % 2 else -1) + 0.7 * math.sin(t * 0.8 + (0 if who == "J" else 2))
        return st, f, tilt, 5 * acc

    def scene(self, t, name, start):
        z, cx, cy = SHOTS[name]; z *= 1 + 0.05 * smooth((t - start) / 5)          # slow push inside every shot
        cw, ch = W / z, H / z; x0 = min(max(0, cx - cw / 2), W - cw); y0 = min(max(0, cy - ch / 2), H - ch)
        M = np.array([[z, 0, -x0 * z], [0, z, -y0 * z]], np.float32)
        def surf():
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST)
            c.translate(-x0 * z, -y0 * z); c.scale(z, z); return s, c
        def arr(s): s.flush(); return np.ndarray((H, W, 4), np.uint8, s.get_data()).astype(np.float32)
        # layer 1: clock, door, Jade
        s1, c = surf(); clock_hands(c, t)
        opened = self.EV["bang"] <= t < self.EV["slam"]
        draw_door(c, 0.0 if not opened else min(1.0, (t - self.EV["bang"]) / 0.12))
        st, f, tilt, dy = self.state("J", t)
        arms = [(st["armL"], st["kindL"]), (st["armR"], st["kindR"])]
        if st["typing"] > 0.5: arms[0] = ((st["armL"][0], st["armL"][1] + 5 * math.sin(t * 17)), None)
        c.save(); c.translate(335, 752 + dy); c.scale(0.92, 0.92); figure(c, "J", f, tilt, arms, None, front=(1,) if st["front"] else ()); c.restore()
        L1 = arr(s1)
        # layer 2: props on the desk + Kevin
        s2, c = surf()
        if st["mugdesk"]: mug(c, 205, 1030, 0.95)
        stK, fK, tiltK, dyK = self.state("K", t)
        if stK["visible"]:
            armsK = [(stK["armL"], stK["kindL"]), (stK["armR"], stK["kindR"])]
            if stK["wig"] > 0.5: armsK = [((a[0] + 10 * math.sin(t * 14 + k), a[1] + 8 * math.sin(t * 11 + k)), kd) for k, (a, kd) in enumerate(armsK)]
            step = 0.6 * math.sin(t * 17) if stK["walk"] > 0.5 else 0.0
            c.save(); c.translate(stK["x"], 650 + dyK + (4 * abs(math.sin(t * 17)) if step else 0)); c.scale(0.9, 0.9)
            figure(c, "K", fK, tiltK, armsK, ((1390 - 650 - dyK) / 0.9, step), front=(1,) if stK["front"] else ()); c.restore()
        L2 = arr(s2)
        bg = cv2.warpAffine(self.bg, M, (W, H), flags=cv2.INTER_CUBIC).astype(np.float32)
        desk = cv2.warpAffine(self.desk, M, (W, H), flags=cv2.INTER_CUBIC)
        img = bg * (1 - L1[..., 3:4] / 255) + L1[..., :3]
        img = img * (1 - desk[..., 3:4] / 255) + desk[..., :3]
        img = img * (1 - L2[..., 3:4] / 255) + L2[..., :3]
        return cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)

    def screen(self, t, start):
        im = Image.new("RGB", (W, H), (30, 30, 36)); d = ImageDraw.Draw(im)
        z = 1 + 0.06 * smooth((t - start) / 2.6)
        d.rounded_rectangle([40, 360, 1040, 1500], 28, fill=(20, 20, 24))
        d.rectangle([70, 390, 1010, 1470], fill=(246, 247, 250))
        d.rectangle([70, 390, 1010, 470], fill=(60, 92, 160)); d.text((100, 430), "Inbox", font=F_UIB, fill=(255, 255, 255), anchor="lm")
        d.text((980, 430), "1 new", font=F_UI, fill=(220, 230, 255), anchor="rm")
        rows = [("Kevin (Accounts)", "FORMAL COMPLAINT AGAINST HR — KEVIN", "To whom it may concern, I am writing to report..."),
                ("Facilities", "Kitchen fridge clear-out Friday", "Anything left after 5pm will be..."),
                ("Gary (Management)", "Re: Christmas party?", "Can HR sort this one? Thanks!!"),
                ("IT Support", "Password expires in 2 days", "Please update your password...")]
        for k, (frm, sub, prev) in enumerate(rows):
            y = 500 + k * 180; new = k == 0
            if new:
                u = smooth((t - start) / 0.25); d.rectangle([70, y - 10, 1010, y + 160], fill=(int(246 - 26 * u), int(247 - 14 * u), 255))
                d.rectangle([70, y - 10, 82, y + 160], fill=(60, 92, 160))
            d.text((110, y + 25), frm, font=F_UIB if new else F_UI, fill=(20, 20, 30), anchor="lm")
            d.text((110, y + 75), sub, font=F_UIB if new else F_UI, fill=(190, 30, 30) if new else (40, 40, 50), anchor="lm")
            d.text((110, y + 122), prev, font=F_UI, fill=(120, 120, 130), anchor="lm")
            d.line([70, y + 165, 1010, y + 165], fill=(220, 222, 228), width=2)
        if z != 1:
            arr_ = np.array(im); M = cv2.getRotationMatrix2D((W / 2, 640), 0, z); arr_ = cv2.warpAffine(arr_, M, (W, H)); return arr_
        return np.array(im)

    def frame(self, t):
        name, start = self.shot(t)
        if name == "black":
            im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
            if t - start > 0.6:
                d.text((540, 900), "HR CONFIDENTIAL", font=F_TITLE, fill=(255, 255, 255), anchor="mm")
                d.text((540, 1010), "Episode 1 · A Hostile Work Environment", font=F_CAP, fill=(200, 200, 200), anchor="mm")
            return im
        arr_ = self.screen(t, start) if name == "screen" else self.scene(t, name, start)
        im = Image.fromarray(arr_); d = ImageDraw.Draw(im)
        for s in self.segs:                                                          # subtitles, a few words at a time
            if s["t0"] <= t <= s["t1"] + 0.15:
                words = s["text"].split(); per = 4; n = math.ceil(len(words) / per)
                k = min(n - 1, int((t - s["t0"]) / max(0.01, s["t1"] - s["t0"]) * n)); txt = " ".join(words[k * per:(k + 1) * per])
                narr = s["who"] == "N"; font = F_SUBI if narr else F_SUB
                col = (200, 230, 255) if narr else ((255, 222, 120) if s["who"] == "J" else (255, 255, 255))
                d.text((540, 1600), txt, font=font, fill=col, anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0))
        return im

if __name__ == "__main__":
    ep = Ep(); print("duration", round(ep.dur, 1))
    if "--sheet" in sys.argv:
        EV = ep.EV; S_ = ep.segs
        ts = [1.2, EV["bang"] + 0.3, S_[2]["t0"] + 0.5, S_[9]["t0"] + 0.2, S_[13]["t0"] + 0.2, S_[20]["t0"] + 1.0, S_[22]["t0"] + 0.2,
              EV["look22"] + 0.9, S_[25]["t0"] + 0.4, S_[29]["t0"] + 0.3, EV["gasp"] + 0.4, EV["walk_out"][0] + 0.6, EV["screen"][0] + 1, S_[30]["t0"] + 0.5]
        sheet = Image.new("RGB", (216 * 7, 384 * 2))
        for k, t in enumerate(ts): sheet.paste(ep.frame(t).resize((216, 384)), ((k % 7) * 216, (k // 7) * 384))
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
