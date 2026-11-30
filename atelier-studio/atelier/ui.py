"""Local web UI (Gradio). Runs at http://127.0.0.1:7860 - nothing leaves your computer."""
from __future__ import annotations

import re
import traceback
from pathlib import Path

import gradio as gr
from PIL import Image, ImageDraw, ImageOps

from . import audio, tts
from .engines import builtin, external
from .hardware import check, format_report
from .pipeline import ASPECTS, TRANSITIONS, Project, render_project

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = ROOT / "projects"
ENGINES = {
    "builtin": "Built-in living painting (any computer)",
    "liveportrait": "LivePortrait - your webcam performance (GPU)",
    "sadtalker": "SadTalker - audio-driven talking head (GPU / slow CPU)",
    "wan_i2v": "Wan 2.2 TI2V-5B - prompt-driven motion (24 GB GPU)",
    "wan_s2v": "Wan 2.2 S2V-14B - speech-to-video (large GPU)",
}
SOUND_CHOICES = [(label, key) for key, (label, _) in audio.GENERATORS.items()]
VOICE_CHOICES = [(f"{k} - {v}", k) for k, v in tts.KOKORO_VOICES.items()]
MARKERS = {"Left eye": ("left_eye", (80, 200, 255)), "Right eye": ("right_eye", (80, 255, 140)),
           "Mouth": ("mouth", (255, 90, 120))}

SCRIPT_HELP = """One line per spoken line:  `voice: text`
• `af_heart: Good morning, little one.` - spoken by the character (lips move)
• `~bm_fable: Once upon a time...` - a leading `~` makes it narration (lips stay still)
• `[pause 1.5]` - adds silence
Lines without `voice:` use the default voice."""


# ----------------------------------------------------------------- helpers
def list_projects():
    PROJECTS.mkdir(exist_ok=True)
    return sorted(p.name for p in PROJECTS.iterdir() if (p / "project.json").exists())


def open_project(name: str) -> Project:
    name = re.sub(r"[^\w\- ]", "", name or "").strip() or "my_story"
    return Project(PROJECTS / name)


def scene_labels(proj: Project):
    return [f"{i + 1}. {Path(s['image']).name[9:] if s.get('image') else '(no image)'}"
            for i, s in enumerate(proj.data["scenes"])]


def parse_script(text: str, default_voice: str, speed: float):
    lines = []
    for raw in (text or "").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        m = re.match(r"\[pause\s+([\d.]+)\]", raw, re.I)
        if m:
            if lines:
                lines[-1]["pause_after"] = lines[-1].get("pause_after", 0.4) + float(m.group(1))
            continue
        narr = raw.startswith("~")
        raw = raw.lstrip("~").strip()
        voice = default_voice
        m = re.match(r"([a-z]{2}_[a-z]+)\s*:\s*(.+)", raw)
        if m and m.group(1) in tts.KOKORO_VOICES:
            voice, raw = m.group(1), m.group(2)
        lines.append({"text": raw, "voice": voice, "speed": speed, "lipsync": not narr, "pause_after": 0.4})
    return lines


def script_text(lines):
    out = []
    for ln in lines:
        prefix = "" if ln.get("lipsync", True) else "~"
        out.append(f"{prefix}{ln.get('voice', 'af_heart')}: {ln.get('text', '')}")
        extra = float(ln.get("pause_after", 0.4)) - 0.4
        if extra > 0.05:
            out.append(f"[pause {extra:.1f}]")
    return "\n".join(out)


def marked_image(proj: Project, scene: dict):
    if not scene.get("image"):
        return None
    img = ImageOps.exif_transpose(Image.open(proj.path(scene["image"]))).convert("RGB")
    img.thumbnail((900, 900))
    d = ImageDraw.Draw(img)
    r = max(4, img.width // 90)
    for label, (key, col) in MARKERS.items():
        pt = (scene.get("face") or {}).get(key)
        if pt:
            x, y = pt[0] * img.width, pt[1] * img.height
            d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=max(2, r // 2))
            d.line([x - 2 * r, y, x + 2 * r, y], fill=col, width=1)
            d.text((x + r + 3, y - r), label, fill=col)
    return img


# ------------------------------------------------------------------- app
def build():
    with gr.Blocks(title="Atelier Studio") as app:
        proj_state = gr.State("")
        idx_state = gr.State(0)
        gr.Markdown("# Atelier Studio\nFree, local animation for your paintings and 3D characters. "
                    "No accounts, credits or paid APIs - everything renders on this computer.")

        with gr.Tab("1 · Hardware check"):
            hw_btn = gr.Button("Check this computer", variant="primary")
            hw_out = gr.Code(label="Report", language=None)

        with gr.Tab("2 · Scenes"):
            with gr.Row():
                proj_pick = gr.Dropdown(list_projects(), label="Project", allow_custom_value=True,
                                        info="Pick one, or type a new name")
                proj_open = gr.Button("Open / create")
            with gr.Row():
                scene_pick = gr.Dropdown([], label="Scene", type="index")
                add_btn = gr.Button("+ New scene")
                dup_btn = gr.Button("Duplicate")
                up_btn = gr.Button("Move up")
                del_btn = gr.Button("Delete", variant="stop")
            with gr.Row():
                with gr.Column(scale=5):
                    upload = gr.Image(type="filepath", label="Upload artwork (PNG/JPG - original is kept untouched)",
                                      sources=["upload", "clipboard"], height=200)
                    mark_mode = gr.Radio(list(MARKERS), value="Left eye", label="Click the picture to place")
                    marker_view = gr.Image(label="Click to mark the eyes and mouth (needed for blinking & lip sync)",
                                           interactive=False, height=520)
                    no_face = gr.Button("Clear face marks (landscape / still life)")
                with gr.Column(scale=6):
                    engine = gr.Radio([(v, k) for k, v in ENGINES.items()], value="builtin", label="Animation engine")
                    with gr.Accordion("Voice & dialogue", open=True):
                        default_voice = gr.Dropdown(VOICE_CHOICES, value="af_heart", label="Default voice")
                        speed = gr.Slider(0.6, 1.4, 1.0, step=0.05, label="Speaking speed")
                        script = gr.Textbox(lines=5, label="Script", info=SCRIPT_HELP)
                        recording = gr.Audio(type="filepath", sources=["upload", "microphone"],
                                             label="Or use your own voice for this scene (optional)")
                        hear = gr.Button("Hear first line")
                        hear_out = gr.Audio(label="Voice preview", interactive=False)
                    with gr.Accordion("Motion & expression", open=True):
                        with gr.Row():
                            camera = gr.Dropdown(builtin.CAMERAS, value="slow_push", label="Camera")
                            fit = gr.Dropdown(["contain_blur", "cover", "contain"], value="contain_blur",
                                              label="Framing", info="contain_blur never crops your art")
                        with gr.Row():
                            head = gr.Slider(0, 2, 1, step=0.1, label="Head movement")
                            breathing = gr.Slider(0, 2, 1, step=0.1, label="Breathing")
                            smile = gr.Slider(-1, 1, 0, step=0.05, label="Frown ↔ smile")
                        with gr.Row():
                            jaw = gr.Slider(0, 1.5, 1, step=0.05, label="Lip-sync strength")
                            eye_scale = gr.Slider(0.5, 2, 1, step=0.05, label="Eye size adjust")
                            mouth_scale = gr.Slider(0.5, 2, 1, step=0.05, label="Mouth size adjust")
                        blink = gr.Checkbox(True, label="Natural blinking")
                        effects = gr.CheckboxGroup([(v, k) for k, v in builtin.EFFECTS.items()], value=["vignette"],
                                                   label="Atmosphere")
                    with gr.Accordion("Sound: ASMR & ambience", open=True):
                        sounds = gr.CheckboxGroup(SOUND_CHOICES, label="Generated sounds (made on your computer)")
                        amb_vol = gr.Slider(0, 1.5, 0.5, step=0.05, label="Ambience volume")
                        sound_file = gr.Audio(type="filepath", sources=["upload"],
                                              label="Add your own sound (e.g. CC0 from freesound.org)")
                        sound_file_vol = gr.Slider(0, 1.5, 0.6, step=0.05, label="Your sound volume")
                        hear_amb = gr.Button("Hear ambience (10 s)")
                        amb_out = gr.Audio(label="Ambience preview", interactive=False)
                    with gr.Accordion("Timing & AI-engine inputs", open=False):
                        duration = gr.Number(0, label="Scene length in seconds (0 = fit to dialogue)")
                        prompt = gr.Textbox(label="Motion prompt (Wan engines)",
                                            placeholder="she gently turns to the window, steam rising from the tea")
                        driving = gr.Video(label="Your performance video (LivePortrait) - record yourself acting the line",
                                           sources=["upload", "webcam"])
                        animals = gr.Checkbox(False, label="Character is an animal (LivePortrait animal model)")
                    with gr.Row():
                        save_btn = gr.Button("Save scene", variant="primary")
                        prev_btn = gr.Button("Preview this scene (fast 720p)")
                    status = gr.Markdown()
                    preview = gr.Video(label="Scene preview")

        with gr.Tab("3 · Export MP4"):
            with gr.Row():
                title = gr.Textbox(label="Video title")
                aspect = gr.Dropdown(list(ASPECTS), value=list(ASPECTS)[0], label="Format")
                fps = gr.Dropdown([24, 25, 30], value=24, label="FPS")
            with gr.Row():
                trans = gr.Dropdown(TRANSITIONS, value="fade", label="Transition between scenes")
                trans_d = gr.Slider(0.2, 2.0, 0.8, step=0.1, label="Transition length (s)")
            with gr.Row():
                music = gr.Audio(type="filepath", sources=["upload"], label="Background music (optional)")
                music_vol = gr.Slider(0, 1, 0.22, step=0.02, label="Music volume (auto-ducks under speech)")
            with gr.Row():
                burn = gr.Checkbox(False, label="Burn subtitles into the video")
                lufs = gr.Dropdown([-14, -16, -18, -23], value=-14, label="Loudness (LUFS) - -14 suits social media")
            render_btn = gr.Button("Render final video", variant="primary")
            log_box = gr.Textbox(label="Log", lines=8)
            final_video = gr.Video(label="Result")
            files = gr.File(label="Download MP4 / subtitles", file_count="multiple")

        scene_inputs = [engine, default_voice, speed, script, recording, camera, fit, head, breathing, smile, jaw,
                        eye_scale, mouth_scale, blink, effects, sounds, amb_vol, sound_file, sound_file_vol,
                        duration, prompt, driving, animals]

        # ------------------------------------------------------ callbacks
        def scene_values(proj: Project, i: int):
            if not proj.data["scenes"]:
                return [gr.update()] * (len(scene_inputs) + 1)
            s = proj.scenes[i]
            m = builtin.Motion.from_dict(s.get("motion"))
            gen = [a for a in s["ambience"] if a.get("sound")]
            own = next((a for a in s["ambience"] if a.get("file")), None)
            lines = s["lines"]
            return [marked_image(proj, s), s["engine"], lines[0]["voice"] if lines else "af_heart",
                    lines[0].get("speed", 1.0) if lines else 1.0, script_text(lines),
                    str(proj.path(s["voice_recording"])) if s.get("voice_recording") else None,
                    m.camera, s["fit"], m.head, m.breathing, m.smile, m.jaw, m.eye_scale, m.mouth_scale, m.blink,
                    s["effects"], [a["sound"] for a in gen], gen[0]["volume"] if gen else 0.5,
                    str(proj.path(own["file"])) if own else None, own["volume"] if own else 0.6,
                    s.get("duration") or 0, s.get("prompt", ""),
                    str(proj.path(s["driving_video"])) if s.get("driving_video") else None, s.get("animals", False)]

        def refresh(pdir, i):
            proj = Project(pdir)
            i = max(0, min(i, len(proj.data["scenes"]) - 1))
            labels = scene_labels(proj)
            return [i, gr.update(choices=labels, value=labels[i] if labels else None)] + scene_values(proj, i)

        refresh_outputs = [idx_state, scene_pick, marker_view] + scene_inputs

        def do_open(name):
            proj = open_project(name)
            if not proj.data["scenes"]:
                proj.new_scene()
                proj.save()
            d = proj.data
            aspect_val = next((k for k, v in ASPECTS.items() if v == (d["width"], d["height"])), list(ASPECTS)[0])
            return [str(proj.dir), gr.update(choices=list_projects(), value=proj.dir.name)] + refresh(str(proj.dir), 0) + [
                d["title"], aspect_val, d["fps"], d["transition"]["type"], d["transition"]["duration"],
                d["music"].get("volume", 0.22), d["subtitles"].get("burn", False), d.get("loudness_lufs", -14)]

        def need(pdir):
            if not pdir:
                raise gr.Error("Open or create a project first (top of this tab).")
            return Project(pdir)

        def save_scene(pdir, i, *vals):
            proj = need(pdir)
            (eng, voice, spd, scr, rec, cam, fit_, hd, br, sm, jw, es, ms, bl, fx, snd, av, sf, sfv, dur, pr, drv,
             anim) = vals
            s = proj.data["scenes"][i]
            s.update(engine=eng, fit=fit_, effects=fx or [], duration=float(dur) or None, prompt=pr or "",
                     animals=bool(anim), lines=parse_script(scr, voice, spd))
            s["motion"] = dict(camera=cam, head=hd, breathing=br, smile=sm, jaw=jw, eye_scale=es,
                               mouth_scale=ms, blink=bl, seed=7 + i)

            def keep(path, current):  # import new uploads, keep existing ones
                if not path:
                    return None
                if current and Path(path).resolve() == proj.path(current).resolve():
                    return current
                return proj.import_file(path)

            s["voice_recording"] = keep(rec, s.get("voice_recording"))
            s["driving_video"] = keep(drv, s.get("driving_video"))
            own = next((a for a in s.get("ambience", []) if a.get("file")), None)
            amb = [{"sound": k, "volume": av} for k in (snd or [])]
            f = keep(sf, own["file"] if own else None)
            if f:
                amb.append({"file": f, "volume": sfv})
            s["ambience"] = amb
            proj.save()
            warn = ""
            if eng == "builtin" and s["lines"] and not s.get("face") and any(l["lipsync"] for l in s["lines"]):
                warn = " - mark the eyes and mouth so the lips can move"
            st = external.status().get(eng)
            if st and not st["installed"]:
                warn += f" - **{eng} is not installed on this computer**; render it in the Kaggle notebook or see SETUP.md"
            return f"Saved scene {i + 1}{warn}"

        def on_upload(pdir, i, path):
            if not path:
                return gr.update()
            proj = need(pdir)
            s = proj.data["scenes"][i]
            s["image"] = proj.import_file(path)
            s["face"] = None
            proj.save()
            return marked_image(proj, {**s})

        def on_click(pdir, i, mode, evt: gr.SelectData):
            proj = need(pdir)
            s = proj.data["scenes"][i]
            if not s.get("image"):
                return gr.update(), mode
            img = ImageOps.exif_transpose(Image.open(proj.path(s["image"])))
            img.thumbnail((900, 900))
            x, y = evt.index
            face = s.get("face") or {}
            face[MARKERS[mode][0]] = [round(x / img.width, 4), round(y / img.height, 4)]
            s["face"] = face
            proj.save()
            nxt = list(MARKERS)[(list(MARKERS).index(mode) + 1) % 3]
            return marked_image(proj, s), nxt

        def clear_face(pdir, i):
            proj = need(pdir)
            proj.data["scenes"][i]["face"] = None
            proj.save()
            return marked_image(proj, proj.data["scenes"][i])

        def scene_op(pdir, i, op):
            proj = need(pdir)
            sc = proj.data["scenes"]
            if op == "add":
                proj.new_scene()
                i = len(sc) - 1
            elif op == "dup" and sc:
                import copy
                import uuid
                c = copy.deepcopy(sc[i])
                c["id"] = uuid.uuid4().hex[:6]
                sc.insert(i + 1, c)
                i += 1
            elif op == "up" and i > 0:
                sc[i - 1], sc[i] = sc[i], sc[i - 1]
                i -= 1
            elif op == "del" and len(sc) > 1:
                sc.pop(i)
                i = max(0, i - 1)
            proj.save()
            return refresh(pdir, i)

        def hear_line(pdir, scr, voice, spd):
            proj = need(pdir)
            lines = parse_script(scr, voice, spd)
            if not lines:
                raise gr.Error("Write a line in the script first")
            wav, eng = tts.synthesize(lines[0]["text"], lines[0]["voice"], spd, proj.dir / "cache")
            if eng != "kokoro":
                gr.Warning("Kokoro is not installed - this is the robotic eSpeak fallback. See SETUP.md.")
            return str(wav)

        def hear_ambience(pdir, snd, av, sf, sfv):
            proj = need(pdir)
            n = 10 * audio.SR
            mix = 0
            for k, name in enumerate(snd or []):
                mix = mix + audio.generate(name, 10, seed=k) * av
            if sf:
                mix = mix + audio.loop_to(audio.load_audio(sf), n) * sfv
            if isinstance(mix, int):
                raise gr.Error("Tick at least one sound")
            out = proj.dir / "cache" / "ambience_preview.wav"
            audio.save_wav(out, mix)
            return str(out)

        def preview_scene(pdir, i, *vals, progress=gr.Progress()):
            msg = save_scene(pdir, i, *vals)
            proj = need(pdir)
            try:
                res = render_project(proj, preview=True, only=[i],
                                     progress=lambda f: progress(f, desc="Rendering preview"))
            except Exception as e:  # show a readable error in the UI
                traceback.print_exc()
                raise gr.Error(str(e)[:600])
            return res["video"], msg + " · preview ready"

        def render_final(pdir, ttl, asp, fps_, tr, trd, mus, mv, burn_, lufs_, progress=gr.Progress()):
            proj = need(pdir)
            d = proj.data
            w, h = ASPECTS[asp]
            d.update(title=ttl or d["title"], width=w, height=h, fps=int(fps_), loudness_lufs=float(lufs_))
            d["transition"] = {"type": tr, "duration": trd}
            cur = d["music"].get("file")
            if mus and not (cur and Path(mus).resolve() == proj.path(cur).resolve()):
                cur = proj.import_file(mus)
            d["music"] = {"file": cur if mus else None, "volume": mv, "duck_db": -10}
            d["subtitles"] = {"burn": bool(burn_), "export_srt": True}
            proj.save()
            logs = []
            try:
                res = render_project(proj, log=logs.append, progress=lambda f: progress(f, desc="Rendering"))
            except Exception as e:
                traceback.print_exc()
                raise gr.Error(str(e)[:600])
            out_files = [res["video"]] + ([res["srt"]] if res.get("srt") else [])
            return "\n".join(logs), res["video"], out_files

        hw_btn.click(lambda: format_report(check()), outputs=hw_out)
        export_outputs = [title, aspect, fps, trans, trans_d, music_vol, burn, lufs]
        proj_open.click(do_open, proj_pick, [proj_state, proj_pick] + refresh_outputs + export_outputs)
        scene_pick.change(lambda p, i: refresh(p, i or 0) if p else [gr.update()] * len(refresh_outputs),
                          [proj_state, scene_pick], refresh_outputs)
        for btn, op in ((add_btn, "add"), (dup_btn, "dup"), (up_btn, "up"), (del_btn, "del")):
            btn.click(lambda p, i, op=op: scene_op(p, i, op), [proj_state, idx_state], refresh_outputs)
        upload.upload(on_upload, [proj_state, idx_state, upload], marker_view)
        marker_view.select(on_click, [proj_state, idx_state, mark_mode], [marker_view, mark_mode])
        no_face.click(clear_face, [proj_state, idx_state], marker_view)
        save_btn.click(save_scene, [proj_state, idx_state] + scene_inputs, status)
        prev_btn.click(preview_scene, [proj_state, idx_state] + scene_inputs, [preview, status])
        hear.click(hear_line, [proj_state, script, default_voice, speed], hear_out)
        hear_amb.click(hear_ambience, [proj_state, sounds, amb_vol, sound_file, sound_file_vol], amb_out)
        render_btn.click(render_final, [proj_state, title, aspect, fps, trans, trans_d, music, music_vol, burn, lufs],
                         [log_box, final_video, files])
    return app


def launch(port: int = 7860, share: bool = False):
    PROJECTS.mkdir(exist_ok=True)
    build().queue().launch(server_name="127.0.0.1", server_port=port, share=share, inbrowser=True,
                           allowed_paths=[str(PROJECTS)], theme=gr.themes.Soft())
