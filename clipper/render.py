#!/usr/bin/env python3
"""Render vertical 1080x1920 clips from a source video + clip plan.

Usage: python3 render.py SOURCE.mp4 WORKDIR clips.json OUTDIR [--only NAME]

clips.json (written by autoplan.py, hand-editable):
[{
  "name": "01_the_reveal",
  "hook_title": "THE TRUTH\\nFINALLY CAME OUT…",
  "hook": [1234.2, 1236.6],          # 1.5–3 s flash-forward of a line from this same clip
  "segments": [[1180.0, 1262.0]],    # ONE continuous stretch of the source (keeps context)
  "emphasis": [[1240.1, 1244.9]],    # dramatic beats → subtle push-in
  "keywords": ["lied"]               # extra words to highlight yellow
}]

Steps: tighten pauses/fillers inside the stretch → cut → speaker-aware 9:16
reframing (reframe.py) → word-by-word captions inside TikTok's safe zone →
-14 LUFS loudness → H.264/AAC MP4.
"""
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reframe  # noqa: E402

W, H, FPS = 1080, 1920, 30
MAX_GAP = 0.6         # pauses up to this long are kept as-is (natural rhythm)
KEEP_GAP = 0.3        # longer dead air is shortened to this, never removed entirely
PAD = 0.06            # padding around words at interval edges (s)
FILLERS = {"um", "uh", "uhm", "erm", "er", "ah", "hmm", "mm", "umm", "uhh"}
FONT = "Montserrat Black"
FONT_FILE = os.path.join(HERE, "fonts", "Montserrat-Black.ttf")

# TikTok safe zone on a 1080x1920 canvas: top status/tabs, right action
# buttons, bottom caption/music bar are covered by the app UI.
SAFE_L, SAFE_R, SAFE_T, SAFE_B = 60, W - 140, 210, H - 480
SAFE_CX = (SAFE_L + SAFE_R) // 2
SAFE_W = SAFE_R - SAFE_L - 40          # leave room for outline + pop scale
CAP_SIZE, TITLE_SIZE = 96, 80
CAP_Y_CROP, CAP_Y_SPLIT, TITLE_Y = 1150, 960, SAFE_T + 20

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


SOUND_TAGS = {"laughter", "laughs", "laughing", "applause", "cheering", "cheers", "clapping",
              "gasps", "gasp", "booing", "music", "crowd", "audience", "inaudible", "crosstalk"}


def is_sound_tag(text):
    """Whisper's audio-event tags ('LAUGHTER', '(applause)'): kept in the audio, not captioned."""
    t = text.strip()
    if re.fullmatch(r"[\[(].*[\])]", t):
        return True
    return clean(t) in SOUND_TAGS and (t.isupper() or t[:1] in "[(")


# ───────────────────── 1. keep-intervals ─────────────────────

def tighten(seg, words):
    """Inside [a,b] keep every spoken word in order; only collapse long pauses
    and drop filler sounds. Never reorders or removes real words."""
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
    ivs, story_idx = [], 0
    if clip.get("hook"):
        ivs += tighten(clip["hook"], words)
        story_idx = len(ivs)
    for seg in clip["segments"]:
        ivs += tighten(seg, words)
    return ivs, story_idx


def to_edit_time(ivs, ranges):
    """Map source-time ranges onto the edited timeline."""
    out, t0 = [], 0.0
    for a, b in ivs:
        for ea, eb in ranges:
            lo, hi = max(a, ea), min(b, eb)
            if hi > lo:
                out.append((t0 + lo - a, t0 + hi - a))
        t0 += b - a
    return out


def remap_words(ivs, words):
    out, t0 = [], 0.0
    for a, b in ivs:
        for w in words:
            if (w["start"] >= a - 0.02 and w["end"] <= b + 0.05 and clean(w["text"]) not in FILLERS
                    and not is_sound_tag(w["text"])):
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


def read_frames(path, w, h):
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", path, "-f", "rawvideo",
                          "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    p.wait()


# ───────────────────── 3. captions ─────────────────────

_FONTS = {}


def text_width(text, size):
    """Pixel width of text in Montserrat Black (slightly conservative vs libass)."""
    from PIL import ImageFont
    f = _FONTS.get(size) or _FONTS.setdefault(size, ImageFont.truetype(FONT_FILE, size))
    return f.getlength(text)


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
    return len(c) >= 7


def ass_time(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def wrap(text, size, maxw):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if cur and text_width(trial, size) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def caption_chunks(words, story_start):
    """1–3 word chunks that always fit inside the safe zone (active word pops 112%)."""
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if nxt is None:
            chunks.append(cur)
            break
        trial = " ".join(x["text"].upper() for x in cur + [nxt])
        if (len(cur) >= 3 or re.search(r"[.?!,]$", w["text"])
                or nxt["start"] - w["end"] > 0.3
                or text_width(trial, CAP_SIZE) * 1.12 > SAFE_W
                or (story_start and w["start"] < story_start <= nxt["start"])):
            chunks.append(cur)
            cur = []
    return chunks


def build_ass(words, dur, hook_title, keywords, path, story_start, ypos):
    extra = {clean(k) for k in keywords}
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},{CAP_SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,0,0,1,8,5,5,0,0,0,1
Style: Hook,{FONT},{TITLE_SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,3,20,0,8,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    chunks = caption_chunks(words, story_start)
    for ci, ch in enumerate(chunks):
        st = ch[0]["start"]
        en = chunks[ci + 1][0]["start"] if ci + 1 < len(chunks) else min(dur, ch[-1]["end"] + 0.4)
        en = min(en, ch[-1]["end"] + 0.6)
        pos = f"{{\\an5\\pos({SAFE_CX},{ypos(st)})}}"
        for wi, w in enumerate(ch):
            ws = w["start"] if wi else st
            we = ch[wi + 1]["start"] if wi + 1 < len(ch) else en
            if we - ws < 0.02:
                continue
            parts = []
            for j, x in enumerate(ch):
                txt = re.sub(r"[{}\\]", "", x["text"]).upper()
                col = "&H00FFFF&" if is_key(x["text"], extra) else "&HFFFFFF&"
                if j == wi:
                    parts.append(f"{{\\c{col}\\fscx112\\fscy112}}{txt}{{\\fscx100\\fscy100}}")
                elif j < wi:
                    parts.append(f"{{\\c{col}}}{txt}")
                else:
                    parts.append(f"{{\\c{col}\\alpha&H60&}}{txt}{{\\alpha&H00&}}")
            pop = r"{\fscx70\fscy70\t(0,90,\fscx100\fscy100)}" if wi == 0 else ""
            ev.append(f"Dialogue: 1,{ass_time(ws)},{ass_time(we)},Cap,,0,0,0,,{pos}{pop}{' '.join(parts)}")
    if hook_title:
        t_end = max(2.8, min(story_start + 0.8, 4.0)) if story_start else 3.0
        lines = []
        for para in hook_title.upper().split("\n"):
            lines += wrap(para, TITLE_SIZE, SAFE_W - 40)
        ev.append(f"Dialogue: 2,{ass_time(0)},{ass_time(t_end)},Hook,,0,0,0,,"
                  f"{{\\an8\\pos({SAFE_CX},{TITLE_Y})\\fad(0,200)"
                  r"\fscx60\fscy60\t(0,140,\fscx106\fscy106)\t(140,220,\fscx100\fscy100)}"
                  + "\\N".join(lines))
    with open(path, "w") as f:
        f.write(head + "\n".join(ev) + "\n")


# ───────────────────── main ─────────────────────

def render_clip(src, clip, words, work, outdir, log=print):
    name = clip["name"]
    tmp = os.path.join(work, name)
    os.makedirs(tmp, exist_ok=True)
    ivs, story_idx = build_intervals(clip, words)
    cap_words, dur = remap_words(ivs, words)
    story_start = sum(b - a for a, b in ivs[:story_idx])
    log(f"  [{name}] {dur:.0f}s after removing pauses/fillers")

    edit = os.path.join(tmp, "edit.mkv")
    cut_concat(src, ivs, edit)
    sw, sh, _ = probe(edit)

    n_est = int(dur * FPS) + 2
    speech = np.zeros(n_est, bool)
    for w in cap_words:
        speech[int(w["start"] * FPS):int(w["end"] * FPS) + 1] = True
    emph = np.zeros(n_est, bool)
    for a, b in to_edit_time(ivs, clip.get("emphasis", [])):
        emph[int(a * FPS):int(b * FPS) + 1] = True
    jumps, t0 = set(), 0.0
    for a, b in ivs:
        jumps.add(int(round(t0 * FPS)))
        t0 += b - a
    plan = reframe.analyse(edit, sw, sh, FPS, speech, jumps, emph, log)
    st = plan["stats"]
    log(f"  [{name}] reframed: {st['shots']} shot(s), "
        f"{100 * st['split'] / max(1, st['frames']):.0f}% split-screen, rest full-screen")

    def ypos(t):
        j = min(int(t * FPS), len(plan["mode"]) - 1)
        return CAP_Y_SPLIT if plan["mode"][j] == "split" else CAP_Y_CROP
    build_ass(cap_words, dur, clip.get("hook_title"), clip.get("keywords", []),
              os.path.join(tmp, "subs.ass"), story_start, ypos)

    os.makedirs(outdir, exist_ok=True)
    out = os.path.abspath(os.path.join(outdir, f"{name}.mp4"))
    # ffmpeg filter args break on spaces/colons in paths: run inside tmp with relative names
    shutil.copytree(os.path.join(HERE, "fonts"), os.path.join(tmp, "fonts"), dirs_exist_ok=True)
    vf = "ass=subs.ass:fontsdir=fonts"
    if sh < 900:        # low-res source enlarged a lot: light sharpening before subtitles
        vf = "unsharp=5:5:0.6:5:5:0.0," + vf
    if story_start:     # quick white flash marks the jump from teaser to the story
        vf += (f",drawbox=enable='between(t,{story_start - 0.04:.3f},{story_start + 0.08:.3f})'"
               ":x=0:y=0:w=iw:h=ih:color=white@0.85:t=fill")
    if os.environ.get("CLIPPER_SAFEZONE_DEBUG"):
        vf += (f",drawbox=x={SAFE_L}:y={SAFE_T}:w={SAFE_R - SAFE_L}:h={SAFE_B - SAFE_T}"
               ":color=red@0.9:t=4")
    vf += ",format=yuv420p"
    enc = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y",
         "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-i", os.path.abspath(edit), "-map", "0:v", "-map", "1:a",
         "-vf", vf, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-profile:v", "high",
         "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-movflags", "+faststart", "-shortest", out],
        stdin=subprocess.PIPE, cwd=tmp)
    n = len(plan["mode"])
    for i, fr in enumerate(read_frames(edit, sw, sh)):
        enc.stdin.write(reframe.frame_at(fr, plan, min(i, n - 1), sw, sh).tobytes())
    enc.stdin.close()
    enc.wait()
    if enc.returncode:
        raise RuntimeError(f"encode failed for {name}")
    if not os.environ.get("CLIPPER_KEEP_TEMP"):
        shutil.rmtree(tmp, ignore_errors=True)
    log(f"  [{name}] ✓ {os.path.basename(out)}")
    return out


def main():
    src, work, plan, outdir = sys.argv[1:5]
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    words = load_words(work)
    with open(plan) as f:
        clips = json.load(f)
    for c in clips:
        if not only or only in c["name"]:
            render_clip(src, c, words, work, outdir)


if __name__ == "__main__":
    main()
