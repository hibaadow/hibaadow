"""Project model + full render pipeline (scenes -> one MP4)."""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import uuid
from pathlib import Path

import numpy as np

from . import audio, tts
from .engines import builtin, external

SR = audio.SR

ASPECTS = {
    "9:16 vertical (Reels/TikTok/Shorts)": (1080, 1920),
    "16:9 landscape (YouTube)": (1920, 1080),
    "1:1 square": (1080, 1080),
    "4:5 portrait (Instagram feed)": (1080, 1350),
    "9:16 draft 720p (fast)": (720, 1280),
    "16:9 draft 720p (fast)": (1280, 720),
}
TRANSITIONS = ["fade", "fadeblack", "dissolve", "smoothleft", "smoothright", "circleopen", "wipeleft", "cut"]

DEFAULT_PROJECT = {
    "title": "Untitled story",
    "width": 1080, "height": 1920, "fps": 24,
    "transition": {"type": "fade", "duration": 0.8},
    "music": {"file": None, "volume": 0.22, "duck_db": -10},
    "subtitles": {"burn": False, "export_srt": True},
    "loudness_lufs": -14,
    "scenes": [],
}

DEFAULT_SCENE = {
    "image": None,
    "engine": "builtin",
    "duration": None,           # None = fit to dialogue
    "min_duration": 4.0,
    "lead_in": 0.6,
    "tail": 1.0,
    "fit": "contain_blur",
    "face": None,               # {"left_eye":[x,y],"right_eye":[x,y],"mouth":[x,y]} normalised
    "motion": {},
    "effects": ["vignette"],
    "lines": [],                # {"text","voice","speed","lipsync","pause_after","audio_file"}
    "ambience": [],             # {"sound": name, "volume"} or {"file": path, "volume"}
    "prompt": "",               # Wan engines
    "driving_video": None,      # LivePortrait
    "voice_recording": None,    # your own voice for this scene (replaces TTS)
    "animals": False,
}


# ---------------------------------------------------------------- project io
class Project:
    def __init__(self, folder: str | Path):
        self.dir = Path(folder).resolve()
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "assets").mkdir(exist_ok=True)
        (self.dir / "cache").mkdir(exist_ok=True)
        (self.dir / "renders").mkdir(exist_ok=True)
        self.file = self.dir / "project.json"
        if self.file.exists():
            self.data = json.loads(self.file.read_text(encoding="utf-8"))
        else:
            self.data = copy.deepcopy(DEFAULT_PROJECT)
            self.data["title"] = self.dir.name
            self.save()
        for k, v in DEFAULT_PROJECT.items():
            self.data.setdefault(k, copy.deepcopy(v))

    def save(self):
        self.file.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def path(self, rel: str | None) -> Path | None:
        if not rel:
            return None
        p = Path(rel)
        return p if p.is_absolute() else self.dir / p

    def import_file(self, src: str | Path) -> str:
        """Copy an uploaded file into the project; return its relative path.
        The original file is never modified."""
        src = Path(src)
        dest = self.dir / "assets" / f"{uuid.uuid4().hex[:8]}_{src.name}"
        shutil.copy2(src, dest)
        return str(dest.relative_to(self.dir))

    def new_scene(self, **kw) -> dict:
        s = copy.deepcopy(DEFAULT_SCENE)
        s["id"] = uuid.uuid4().hex[:6]
        s.update(kw)
        self.data["scenes"].append(s)
        return s

    @property
    def scenes(self) -> list[dict]:
        return [{**copy.deepcopy(DEFAULT_SCENE), **s} for s in self.data["scenes"]]


# ------------------------------------------------------------ scene building
def build_dialogue(proj: Project, scene: dict, log=print):
    """Returns (stereo dialogue, lipsync-only mono, subtitle cues [(start,end,text)])."""
    t = float(scene.get("lead_in", 0.6))
    pieces, cues = [], []
    lines = scene["lines"]
    if scene.get("voice_recording"):  # your own recorded performance replaces TTS
        lines = [{"audio_file": scene["voice_recording"], "lipsync": True,
                  "text": " ".join((l.get("text") or "") for l in lines).strip()}]
    for line in lines:
        text = (line.get("text") or "").strip()
        if line.get("audio_file"):
            clip = audio.load_audio(proj.path(line["audio_file"]))
            src = "recording"
        elif text:
            wav, src = tts.synthesize(text, line.get("voice", "af_heart"), float(line.get("speed", 1.0)),
                                      proj.dir / "cache")
            clip = audio.load_audio(wav)
        else:
            continue
        clip = clip * float(line.get("volume", 1.0))
        log(f"  voice ({src}): {text[:50]!r} {len(clip) / SR:.1f}s")
        pieces.append((t, clip, bool(line.get("lipsync", True))))
        if text:
            cues.append((t, t + len(clip) / SR, text))
        t += len(clip) / SR + float(line.get("pause_after", 0.4))
    n = int(t * SR) + 1
    dia = np.zeros((n, 2), np.float32)
    lip = np.zeros(n, np.float32)
    for start, clip, sync in pieces:
        s = int(start * SR)
        dia[s:s + len(clip)] += clip[: n - s]
        if sync:
            lip[s:s + len(clip)] += clip[: n - s].mean(axis=1)
    return dia, lip, cues, t


def scene_duration(scene: dict, speech_end: float) -> float:
    if scene.get("duration"):
        return float(scene["duration"])
    return max(float(scene.get("min_duration", 4.0)), speech_end + float(scene.get("tail", 1.0)))


def build_ambience(proj: Project, scene: dict, n: int, seed: int) -> np.ndarray:
    mix = np.zeros((n, 2), np.float32)
    for k, layer in enumerate(scene["ambience"]):
        vol = float(layer.get("volume", 0.5))
        if layer.get("file"):
            clip = audio.fade(audio.loop_to(audio.load_audio(proj.path(layer["file"])), n), 0.4, 0.4)
        elif layer.get("sound"):
            clip = audio.generate(layer["sound"], n / SR, seed=seed + k)
            clip = audio.loop_to(clip, n)
        else:
            continue
        mix[: len(clip)] += clip[:n] * vol
    return mix


def _conform(src: str, dst: str, W: int, H: int, fps: int, seconds: float):
    """Fit any clip to the project frame (blurred fill, no crop) at exact length."""
    vf = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
          f"boxblur=30:2,eq=brightness=-0.08[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
          f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={fps},tpad=stop_mode=clone:stop_duration={seconds},"
          f"trim=duration={seconds},setsar=1,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-filter_complex", vf, "-map", "[v]", "-an",
                    "-c:v", "libx264", "-crf", "16", "-preset", "medium", dst], check=True)


def render_scene(proj: Project, idx: int, scene: dict, log=print, progress=None, preview=False):
    """Render one scene. Returns dict(video, audio(np), dialogue(np), cues, duration)."""
    W, H, fps = proj.data["width"], proj.data["height"], proj.data["fps"]
    if preview:
        scale = 720 / max(W, H)
        W, H = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2
    if not scene.get("image"):
        raise ValueError(f"Scene {idx + 1} has no image")
    dia, lip, cues, speech_end = build_dialogue(proj, scene, log)
    dur = scene_duration(scene, speech_end)
    n = int(round(dur * SR))
    dia = np.pad(dia, ((0, max(0, n - len(dia))), (0, 0)))[:n]
    lip = np.pad(lip, (0, max(0, n - len(lip))))[:n]
    amb = build_ambience(proj, scene, n, seed=idx * 17)
    if np.any(dia):
        amb *= audio.duck_gain(dia, -7.0)[:, None]
    mix = dia + amb

    out = proj.dir / "cache" / f"scene_{idx:02d}_{scene.get('id', idx)}{'_preview' if preview else ''}.mp4"
    engine = scene.get("engine", "builtin")
    image = str(proj.path(scene["image"]))
    log(f"Scene {idx + 1}: {engine}, {dur:.1f}s")
    if engine == "builtin":
        mouth = audio.mouth_curve(lip, SR, fps)
        talk = (mouth > 0.12).astype(float)
        spec = builtin.RenderSpec(
            image=image, out_path=str(out), width=W, height=H, fps=fps, duration=dur, fit=scene["fit"],
            face=builtin.Face.from_dict(scene.get("face")), motion=builtin.Motion.from_dict(scene.get("motion")),
            effects=scene.get("effects", []), mouth_curve=mouth, talk_curve=talk)
        builtin.render(spec, progress)
    else:
        wav = proj.dir / "cache" / f"scene_{idx:02d}_voice.wav"
        audio.save_wav(wav, dia if np.any(dia) else mix)
        raw = str(out.with_suffix(".raw.mp4"))
        external.run(engine, image=image, out=raw, audio=str(wav),
                     driving=str(proj.path(scene.get("driving_video"))) if scene.get("driving_video") else None,
                     prompt=scene.get("prompt", ""), seconds=dur, animals=scene.get("animals", False), log=log)
        _conform(raw, str(out), W, H, fps, dur)
    return dict(video=str(out), audio=mix, dialogue=dia, cues=cues, duration=dur, size=(W, H))


# -------------------------------------------------------------- final export
def _srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(cues, path: Path):
    lines = []
    for i, (a, b, text) in enumerate(cues, 1):
        lines += [str(i), f"{_srt_time(a)} --> {_srt_time(b)}", text, ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def _loudnorm(wav: Path, lufs: float) -> str:
    """Two-pass EBU R128 normalisation filter (accurate to ~0.5 LU)."""
    base = f"loudnorm=I={lufs}:TP=-1.5:LRA=11"
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", base + ":print_format=json",
                           "-f", "null", "-"], capture_output=True, text=True)
    try:
        txt = proc.stderr[proc.stderr.rindex("{"):proc.stderr.rindex("}") + 1]
        m = json.loads(txt)
        if float(m["input_i"]) < -70:  # silence
            return "anull"
        return (f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
                f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except (ValueError, KeyError):
        return base


def render_project(proj: Project, log=print, progress=None, preview=False, only: list[int] | None = None) -> dict:
    scenes = proj.scenes
    order = [i for i in range(len(scenes)) if only is None or i in only]
    if not order:
        raise ValueError("Add at least one scene first")
    tr = proj.data["transition"]
    xf = 0.0 if tr["type"] == "cut" else float(tr["duration"])
    results = []
    for k, i in enumerate(order):
        def p(f, k=k):
            if progress:
                progress((k + f) / (len(order) + 0.5))
        results.append(render_scene(proj, i, scenes[i], log, p, preview))
    xf = min([xf] + [r["duration"] / 2 for r in results])

    # ---- global audio timeline (scenes overlap by the transition length)
    starts, t = [], 0.0
    for r in results:
        starts.append(t)
        t += r["duration"] - xf
    total = t + xf
    N = int(round(total * SR)) + 1
    mix = np.zeros((N, 2), np.float32)
    dia = np.zeros((N, 2), np.float32)
    cues = []
    for s, r in zip(starts, results):
        a = audio.fade(r["audio"], xf if s > 0 else 0.05, xf if xf else 0.05)
        i0 = int(round(s * SR))
        mix[i0:i0 + len(a)] += a[: N - i0]
        dia[i0:i0 + len(a)] += r["dialogue"][: N - i0]
        cues += [(s + c0, s + c1, txt) for c0, c1, txt in r["cues"]]
    music = proj.data.get("music") or {}
    if music.get("file") and proj.path(music["file"]).exists():
        m = audio.loop_to(audio.load_audio(proj.path(music["file"])), N, xfade=2.0)
        m = audio.fade(m, 1.5, 3.0) * float(music.get("volume", 0.22))
        if np.any(dia):
            m *= audio.duck_gain(dia, float(music.get("duck_db", -10)))[:, None]
        mix += m
    out_dir = proj.dir / "renders"
    stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in proj.data["title"]).strip("_") or "video"
    stem += "_preview" if preview else ""
    wav = proj.dir / "cache" / f"{stem}_mix.wav"
    audio.save_wav(wav, mix)
    srt = out_dir / f"{stem}.srt"
    if cues:
        write_srt(cues, srt)

    # ---- video: chain xfade transitions
    W, H = results[0]["size"]
    fps = proj.data["fps"]
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for r in results:
        cmd += ["-i", r["video"]]
    cmd += ["-i", str(wav)]
    graph, last = [], "[0:v]"
    if len(results) > 1:
        offset = 0.0
        for k in range(1, len(results)):
            offset += results[k - 1]["duration"] - xf
            label = f"[x{k}]"
            if xf > 0:
                graph.append(f"{last}[{k}:v]xfade=transition={tr['type']}:duration={xf:.3f}:offset={offset:.3f}{label}")
            else:
                graph.append(f"{last}[{k}:v]concat=n=2:v=1:a=0{label}")
            last = label
    vchain = f"{last}fps={fps},format=yuv420p"
    if cues and proj.data["subtitles"].get("burn"):
        # libass measures in a 288-line canvas, so these sizes scale with any resolution
        size = 9 if H >= W else 12
        style = f"FontName=DejaVu Sans,FontSize={size},Outline=0.8,Shadow=0,MarginV=28,MarginL=20,MarginR=20"
        esc = str(srt).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        vchain += f",subtitles='{esc}':force_style='{style}'"
    graph.append(vchain + "[vout]")
    graph.append(f"[{len(results)}:a]{_loudnorm(wav, proj.data.get('loudness_lufs', -14))},aresample=48000[aout]")
    final = out_dir / f"{stem}.mp4"
    cmd += ["-filter_complex", ";".join(graph), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "medium" if not preview else "veryfast", "-crf", "18" if not preview else "23",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(final)]
    log("Assembling final video...")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError("FFmpeg assembly failed:\n" + proc.stderr[-2000:])
    if progress:
        progress(1.0)
    log(f"Done: {final}")
    return dict(video=str(final), srt=str(srt) if cues else None, duration=total)
