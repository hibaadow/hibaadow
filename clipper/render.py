#!/usr/bin/env python3
"""Render vertical 1080x1920 TikTok clips from a source video + clip plan.

Usage: python3 render.py SOURCE.mp4 WORKDIR clips.json OUTDIR [--only N]

clips.json:
[
  {
    "name": "01_the_reveal",
    "hook_title": "SHE HAD NO IDEA…",        # big caption for the first ~3 s
    "hook": [1234.2, 1237.0],               # 1–3 s cold-open teaser (the payoff line)
    "segments": [[1180.0, 1215.5], [1222.0, 1262.0]],   # the story, in order
    "keywords": ["lied", "pregnant"]        # extra words to highlight yellow
  }, ...
]

Pipeline per clip:
  1. Build keep-intervals from hook + segments, tightening dead air between
     words (gaps > MAX_GAP collapsed) and dropping filler words (um/uh/…).
  2. Cut + concat at source resolution with tiny audio fades at every join.
  3. Track faces per shot (OpenCV), smooth the crop path, reframe to 9:16.
     Shots where speakers are too far apart for one crop use a "fit on
     blurred background" layout instead, so nobody gets cut out.
  4. Burn animated word-by-word captions (pop-in, important words yellow)
     and a hook title; loudness-normalise to -14 LUFS; export H.264 MP4.
"""
import json
import os
import re
import subprocess
import sys

import cv2
import numpy as np

W, H, FPS = 1080, 1920, 30
MAX_GAP = 0.35        # longest silence allowed between words (s)
KEEP_GAP = 0.12       # silence kept where a longer one was cut (s)
PAD = 0.06            # padding around words at interval edges (s)
FILLERS = {"um", "uh", "uhm", "erm", "er", "ah", "hmm", "mm", "umm", "uhh"}
FONT = "Montserrat Black"

STOP = set("""a an the and or but so of to in on at for with from by is are was were be been
being am i you he she it we they me him her us them my your his its our their this that these
those there here what which who whom whose when where why how not no yes do does did have has
had just like really very can could would should will shall may might must if then than as
about into out up down over again all any some more most such only own same too s t don ok
okay oh yeah gonna wanna got get go going know think mean thing things right well now one""".split())
EMOTION = set("""never always lie lied lying liar truth cheat cheated cheating kill killed dead die
died death love hate hated pregnant divorce fired money million millions secret secrets shocked
crazy insane worst best wrong caught steal stole stolen betrayed betrayal police arrested
prison jail cry crying scared afraid angry hurt sorry nobody everything nothing everyone
disgusting unbelievable impossible blood fight attacked attack hit baby married wife husband
mother father mom dad son daughter brother sister boyfriend girlfriend affair stop""".split())


# ───────────────────────── helpers ─────────────────────────

def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def probe(src):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate", "-of", "json", src],
        capture_output=True, text=True, check=True).stdout
    s = json.loads(out)["streams"][0]
    n, d = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(n) / float(d)


def load_words(work):
    with open(os.path.join(work, "transcript.json")) as f:
        res = json.load(f)
    return [w for w in res["words"] if w.get("type") == "word"]


def clean(t):
    return re.sub(r"[^\w']", "", t.lower())


# ───────────────────── 1. keep-intervals ─────────────────────

def tighten(seg, words):
    """Inside [a,b] keep speech, collapse long pauses, drop filler words."""
    a, b = seg
    ws = [w for w in words if w["end"] > a and w["start"] < b and clean(w["text"]) not in FILLERS]
    if not ws:
        return [[a, b]]
    out = [[max(a, ws[0]["start"] - PAD), min(b, ws[0]["end"] + PAD)]]
    for w in ws[1:]:
        s, e = max(a, w["start"] - PAD), min(b, w["end"] + PAD)
        if s - out[-1][1] > MAX_GAP:
            out[-1][1] += KEEP_GAP / 2
            out.append([s - KEEP_GAP / 2, e])
        else:
            out[-1][1] = max(out[-1][1], e)
    out[-1][1] = min(b, out[-1][1] + 0.15)   # let the last word ring out
    return [iv for iv in out if iv[1] - iv[0] > 0.08]


def build_intervals(clip, words):
    ivs, marks = [], []
    if clip.get("hook"):
        ivs += tighten(clip["hook"], words)
        marks.append(len(ivs))            # index where the story begins
    for seg in clip["segments"]:
        ivs += tighten(seg, words)
    return ivs, marks


def remap_words(ivs, words):
    """Map source-time words to edited timeline."""
    out, t0 = [], 0.0
    for a, b in ivs:
        for w in words:
            if w["start"] >= a - 0.02 and w["end"] <= b + 0.05 and clean(w["text"]) not in FILLERS:
                out.append({"text": w["text"], "start": t0 + max(0, w["start"] - a),
                            "end": t0 + min(b, w["end"]) - a})
        t0 += b - a
    return out, t0


# ───────────────────── 2. cut + concat ─────────────────────

def cut_concat(src, ivs, out):
    fade = 0.012
    parts, fc = [], []
    for i, (a, b) in enumerate(ivs):
        d = b - a
        fc.append(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS,fps={FPS}[v{i}]")
        fc.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,"
                  f"afade=t=in:d={fade},afade=t=out:st={max(0, d - fade):.3f}:d={fade}[a{i}]")
        parts.append(f"[v{i}][a{i}]")
    fc.append("".join(parts) + f"concat=n={len(ivs)}:v=1:a=1[v][a]")
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-filter_complex", ";".join(fc),
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
         "-c:a", "pcm_s16le", out])


# ───────────────────── 3. reframe ─────────────────────

def read_frames(path, w, h, scale=None):
    vf = ["-vf", f"scale={scale[0]}:{scale[1]}"] if scale else []
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", path, *vf, "-f", "rawvideo",
                          "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    fw, fh = scale if scale else (w, h)
    n = fw * fh * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(fh, fw, 3)
    p.wait()


def analyse(path, sw, sh):
    """Return per-frame (center_x in source px, layout) plus shot boundaries."""
    aw = 640
    ah = int(round(sh * aw / sw / 2) * 2)
    k = sw / aw
    mdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
    net = cv2.dnn.readNetFromCaffe(os.path.join(mdir, "face_deploy.prototxt"),
                                   os.path.join(mdir, "face_res10.caffemodel"))

    def detect(img):
        net.setInput(cv2.dnn.blobFromImage(img, 1.0, (aw, ah), (104, 177, 123)))
        out = net.forward()[0, 0]
        res = []
        for d in out:
            if d[2] < 0.55:
                continue
            x1, y1, x2, y2 = d[3] * aw, d[4] * ah, d[5] * aw, d[6] * ah
            if x2 - x1 < 12:
                continue
            res.append((x1, y1, x2 - x1, y2 - y1))
        return res

    crop_w = sh * 9 / 16
    dets, cuts, prev_hist, prev_thumb = [], [0], None, None
    for i, fr in enumerate(read_frames(path, sw, sh, (aw, ah))):
        hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [32, 32], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        thumb = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (64, 36)).astype(np.int16)
        if prev_hist is not None and (
                cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA) > 0.45
                or np.abs(thumb - prev_thumb).mean() > 35):
            if i - cuts[-1] > 5:
                cuts.append(i)
        prev_hist, prev_thumb = hist, thumb
        faces = []
        if i % 3 == 0:
            faces = detect(fr)
            dets.append((i, [(x * k, y * k, w * k, h * k) for x, y, w, h in faces]))
    n = i + 1
    cuts.append(n)

    centers = np.full(n, sw / 2.0)
    layout = ["crop"] * n
    faces2 = np.zeros((2, n, 3))          # (left, right) × frame × (cx, cy, face_h)
    for s, e in zip(cuts[:-1], cuts[1:]):
        shot = [(i, f) for i, f in dets if s <= i < e]
        if not any(f for _, f in shot):
            continue
        big = max(w for _, f in shot for (_, _, w, _) in f)
        ti, tx, wide = [], [], []
        pi, pl, pr, npairs = [], [], [], 0
        for i, f in shot:
            f = [r for r in f if r[2] > 0.45 * big]     # ignore tiny background faces
            if not f:
                wide.append(None)
                continue
            lo = min(x for x, _, _, _ in f)
            hi = max(x + w for x, _, w, _ in f)
            if hi - lo > crop_w * 0.92:                   # speakers don't fit one crop
                wide.append(True)
                if len(f) == 2:
                    a, b = sorted(f, key=lambda r: r[0])
                    pi.append(i); pl.append(a); pr.append(b); npairs += 1
                main = max(f, key=lambda r: r[2])
                ti.append(i); tx.append(main[0] + main[2] / 2)
            else:
                wide.append(False)
                ti.append(i); tx.append((lo + hi) / 2)
        # rolling majority (~1.5 s) so the layout doesn't flicker
        flags = np.array([np.nan if v is None else float(v) for v in wide])
        idx = [i for i, _ in shot]
        sm = []
        for j in range(len(flags)):
            win = flags[max(0, j - 7): j + 8]
            win = win[~np.isnan(win)]
            sm.append(bool(win.size) and win.mean() > 0.5)
        frame_fit = np.zeros(e - s, bool)
        for j, i in enumerate(idx):
            frame_fit[i - s: i - s + 3] = sm[j]
        # enforce minimum 1 s runs
        runs, start = [], 0
        for j in range(1, len(frame_fit) + 1):
            if j == len(frame_fit) or frame_fit[j] != frame_fit[start]:
                runs.append([start, j, frame_fit[start]])
                start = j
        for r in range(len(runs)):
            if runs[r][1] - runs[r][0] < FPS and len(runs) > 1:
                nb = runs[r - 1] if r > 0 else runs[r + 1]
                frame_fit[runs[r][0]:runs[r][1]] = nb[2]
        # two people far apart → stacked split-screen; crowds → fit
        mode = "split" if npairs >= 0.6 * max(1, sum(1 for v in wide if v)) else "fit"
        for j in range(e - s):
            if frame_fit[j]:
                layout[s + j] = mode
        if pi:
            fr_idx = np.arange(s, e)
            for side, boxes in ((0, pl), (1, pr)):
                arr = np.array(boxes)
                cx = np.interp(fr_idx, pi, arr[:, 0] + arr[:, 2] / 2)
                cy = np.interp(fr_idx, pi, arr[:, 1] + arr[:, 3] / 2)
                fh = np.full(e - s, np.median(arr[:, 3]))
                # EMA smoothing
                for v in (cx, cy):
                    for j in range(1, len(v)):
                        v[j] = v[j - 1] + 0.12 * (v[j] - v[j - 1])
                faces2[side][s:e] = np.stack([cx, cy, fh], 1)
        if not ti:
            continue
        track = np.interp(np.arange(s, e), ti, tx)
        # deadzone + easing so the virtual camera moves smoothly, never jitters
        alpha, cur, out = 0.1, track[0], []
        for x in track:
            if abs(x - cur) > crop_w * 0.05:
                cur += alpha * (x - cur)
            out.append(cur)
        centers[s:e] = out
    return centers, layout, cuts, faces2


def split_frame(fr, faces, sw, sh):
    """Stack the two speakers: left person on top, right person below."""
    out = np.empty((H, W, 3), np.uint8)
    for k, (cx, cy, fh) in enumerate(faces):
        ch = int(np.clip(fh * 3.4, sh * 0.35, sh))       # face ≈ 30% of panel height
        cw = int(ch * W / (H / 2))
        if cw > sw:
            cw = sw; ch = int(cw * (H / 2) / W)
        x0 = int(np.clip(cx - cw / 2, 0, sw - cw))
        y0 = int(np.clip(cy - ch * 0.55, 0, sh - ch))   # face low enough to clear the title
        out[k * H // 2:(k + 1) * H // 2] = cv2.resize(fr[y0:y0 + ch, x0:x0 + cw], (W, H // 2),
                                                     interpolation=cv2.INTER_LANCZOS4)
    out[H // 2 - 3:H // 2 + 3] = 0                       # thin divider
    return out


def reframe_frame(fr, cx, mode, sw, sh, faces=None):
    if mode == "split" and faces is not None and faces[0][2] > 0:
        return split_frame(fr, faces, sw, sh)
    if mode == "crop":
        cw = int(round(sh * 9 / 16))
        x0 = int(np.clip(cx - cw / 2, 0, sw - cw))
        return cv2.resize(fr[:, x0:x0 + cw], (W, H), interpolation=cv2.INTER_LANCZOS4)
    # fit: blurred zoomed background + full frame centered
    cw = int(round(sh * 9 / 16))
    x0 = (sw - cw) // 2
    bg = cv2.resize(fr[:, x0:x0 + cw], (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    bg = cv2.GaussianBlur(bg, (0, 0), 6)
    bg = cv2.resize(bg, (W, H), interpolation=cv2.INTER_LINEAR)
    bg = (bg * 0.55).astype(np.uint8)
    fh = int(round(sh * W / sw / 2) * 2)
    fg = cv2.resize(fr, (W, fh), interpolation=cv2.INTER_LANCZOS4)
    y = (H - fh) // 2 - 120   # sit slightly above centre, leaves room for captions
    bg[y:y + fh] = fg
    return bg


# ───────────────────── 4. captions ─────────────────────

def is_key(word, extra):
    c = clean(word)
    if not c:
        return False
    if c in extra or c in EMOTION or re.search(r"\d", c):
        return True
    if c in STOP:
        return False
    if word.isupper() and len(c) > 1:
        return True
    return len(c) >= 7 and c not in STOP


def ass_time(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def build_ass(words, dur, hook_title, keywords, path, story_start, ypos=lambda t: 1300):
    extra = {clean(k) for k in keywords}
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},112,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,8,5,2,70,70,560,1
Style: Hook,{FONT},100,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,3,22,0,8,90,90,170,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    # group into short punchy chunks (max 3 words, break on punctuation / pauses)
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        brk = (len(cur) >= 3 or re.search(r"[.?!,]$", w["text"]) or nxt is None
               or nxt["start"] - w["end"] > 0.3
               or len(" ".join(x["text"] for x in cur + [nxt])) > 15
               or (story_start and w["start"] < story_start <= nxt["start"]))
        if brk:
            chunks.append(cur)
            cur = []
    for ci, ch in enumerate(chunks):
        st = ch[0]["start"]
        en = chunks[ci + 1][0]["start"] if ci + 1 < len(chunks) else min(dur, ch[-1]["end"] + 0.4)
        en = min(en, ch[-1]["end"] + 0.6)
        # active word scales up; key words always yellow
        for wi, w in enumerate(ch):
            ws = w["start"]
            we = ch[wi + 1]["start"] if wi + 1 < len(ch) else en
            if we - ws < 0.02:
                continue
            parts = []
            for j, x in enumerate(ch):
                txt = re.sub(r"[{}\\]", "", x["text"]).upper()
                key = is_key(x["text"], extra)
                col = "&H00FFFF&" if key else "&HFFFFFF&"
                if j == wi:
                    parts.append(f"{{\\c{col}\\fscx112\\fscy112}}{txt}{{\\fscx100\\fscy100}}")
                elif j < wi:
                    parts.append(f"{{\\c{col}}}{txt}")
                else:
                    parts.append(f"{{\\c{col}\\alpha&H60&}}{txt}{{\\alpha&H00&}}")
            pop = r"{\fscx70\fscy70\t(0,90,\fscx100\fscy100)}" if wi == 0 else ""
            pop = f"{{\\an5\\pos({W // 2},{ypos(st)})}}" + pop
            ev.append(f"Dialogue: 1,{ass_time(ws)},{ass_time(we)},Cap,,0,0,0,,{pop}{' '.join(parts)}")
    if hook_title:
        t_end = max(2.8, min(story_start + 0.8, 4.0)) if story_start else 3.0
        txt = hook_title.upper().replace("\n", "\\N")
        ev.append(f"Dialogue: 2,{ass_time(0)},{ass_time(t_end)},Hook,,0,0,0,,"
                  r"{\fad(0,200)\fscx60\fscy60\t(0,140,\fscx106\fscy106)\t(140,220,\fscx100\fscy100)\3c&H000000&}"
                  + txt)
    with open(path, "w") as f:
        f.write(head + "\n".join(ev) + "\n")


# ───────────────────── main ─────────────────────

def render_clip(src, clip, words, work, outdir):
    name = clip["name"]
    tmp = os.path.join(work, name)
    os.makedirs(tmp, exist_ok=True)
    ivs, marks = build_intervals(clip, words)
    cap_words, dur = remap_words(ivs, words)
    story_start = sum(b - a for a, b in ivs[:marks[0]]) if marks else 0
    print(f"[{name}] {len(ivs)} intervals → {dur:.1f}s edited")
    if not 55 <= dur <= 92:
        print(f"[{name}] WARNING: edited length {dur:.1f}s outside 60–90 s target")

    edit = os.path.join(tmp, "edit.mkv")
    cut_concat(src, ivs, edit)
    sw, sh, _ = probe(edit)
    centers, layout, cuts, faces2 = analyse(edit, sw, sh)
    print(f"[{name}] {len(cuts) - 2} shot changes, {layout.count('split')} split-frames, "
          f"{layout.count('fit')} fit-frames")

    ass = os.path.join(tmp, "subs.ass")
    def ypos(t):   # captions on the divider in split-screen, lower-middle otherwise
        return 960 if layout[min(int(t * FPS), len(layout) - 1)] == "split" else 1300
    build_ass(cap_words, dur, clip.get("hook_title"), clip.get("keywords", []), ass,
              story_start, ypos)

    out = os.path.abspath(os.path.join(outdir, f"{name}.mp4"))
    # ffmpeg filter args break on spaces/colons in paths: run inside tmp with relative names
    import shutil
    shutil.copytree(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts"),
                    os.path.join(tmp, "fonts"), dirs_exist_ok=True)
    # quick white flash at the hook→story join
    vf = ("ass=subs.ass:fontsdir=fonts"
          + (f",drawbox=enable='between(t,{story_start - 0.04:.3f},{story_start + 0.08:.3f})'"
             ":x=0:y=0:w=iw:h=ih:color=white@0.85:t=fill" if story_start else "")
          + ",format=yuv420p")
    enc = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-i", os.path.abspath(edit), "-map", "0:v", "-map", "1:a",
         "-vf", vf,
         "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-profile:v", "high",
         "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", "-shortest", out],
        stdin=subprocess.PIPE, cwd=tmp)
    for i, fr in enumerate(read_frames(edit, sw, sh)):
        j = min(i, len(centers) - 1)
        enc.stdin.write(reframe_frame(fr, centers[j], layout[j], sw, sh, faces2[:, j]).tobytes())
    enc.stdin.close()
    enc.wait()
    if enc.returncode:
        raise RuntimeError(f"encode failed for {name}")
    if not os.environ.get("CLIPPER_KEEP_TEMP"):
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"[{name}] → {out}")
    return out


def main():
    src, work, plan, outdir = sys.argv[1:5]
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    os.makedirs(outdir, exist_ok=True)
    words = load_words(work)
    with open(plan) as f:
        clips = json.load(f)
    for c in clips:
        if only and only not in c["name"]:
            continue
        render_clip(src, c, words, work, outdir)


if __name__ == "__main__":
    main()
