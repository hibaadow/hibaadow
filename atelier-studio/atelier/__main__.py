"""Command line:

    python -m atelier check                 # hardware compatibility report
    python -m atelier ui                    # open the studio in your browser
    python -m atelier render projects/my_story [--preview]
    python -m atelier demo                  # build + render a sample project
    python -m atelier sound rain 30 out.wav # export a generated ambience
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cmd_check(_):
    from .hardware import check, format_report
    from .engines import external
    from . import tts

    print(format_report(check()))
    print("\nVoices: Kokoro", "installed" if tts.kokoro_available() else
          "NOT installed (pip install 'kokoro>=0.9.4' soundfile) - eSpeak fallback will be used")
    print("\nOptional GPU engines found on disk:")
    for name, st in external.status().items():
        print(f"  [{'x' if st['installed'] else ' '}] {name:12s} {st['label']}")


def cmd_render(a):
    from .pipeline import Project, render_project

    res = render_project(Project(a.project), preview=a.preview)
    print(res["video"])


def cmd_demo(a):
    from .pipeline import Project, render_project

    folder = Path(a.folder)
    proj = Project(folder)
    proj.data["scenes"] = []
    proj.data["title"] = "Fireside demo"
    w, h = (720, 1280) if a.fast else (1080, 1920)
    proj.data.update(width=w, height=h)
    img = proj.import_file(ROOT / "examples" / "sample_portrait.png")
    face = {"left_eye": [0.42, 0.418], "right_eye": [0.586, 0.418], "mouth": [0.503, 0.564]}
    proj.new_scene(image=img, face=face, motion={"camera": "slow_push", "smile": 0.3},
                   effects=["dust", "candle_flicker", "vignette", "film_grain"],
                   lines=[{"text": "Come, sit by the fire. The rain won't stop tonight, so let me tell you a story.",
                           "voice": "bf_emma", "speed": 0.95}],
                   ambience=[{"sound": "fireplace", "volume": 0.7}, {"sound": "rain", "volume": 0.35}])
    proj.new_scene(image=img, face=face, motion={"camera": "drift", "head": 0.6},
                   effects=["rain", "vignette"], min_duration=5,
                   lines=[{"text": "It begins, as the best stories do, with a lighthouse.",
                           "voice": "bm_fable", "lipsync": False, "speed": 0.9}],
                   ambience=[{"sound": "storm", "volume": 0.6}, {"sound": "ocean", "volume": 0.4}])
    proj.save()
    res = render_project(proj, preview=False)
    print(res["video"])


def cmd_sound(a):
    from . import audio

    audio.save_wav(a.out, audio.generate(a.name, a.seconds, a.seed))
    print(a.out)


def cmd_ui(a):
    from .ui import launch

    launch(port=a.port, share=False)


def main(argv=None):
    p = argparse.ArgumentParser(prog="atelier", description="Free, local AI animation studio")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check").set_defaults(fn=cmd_check)
    r = sub.add_parser("render")
    r.add_argument("project")
    r.add_argument("--preview", action="store_true", help="fast 720p draft")
    r.set_defaults(fn=cmd_render)
    d = sub.add_parser("demo")
    d.add_argument("--folder", default=str(ROOT / "projects" / "demo"))
    d.add_argument("--fast", action="store_true")
    d.set_defaults(fn=cmd_demo)
    s = sub.add_parser("sound")
    s.add_argument("name")
    s.add_argument("seconds", type=float)
    s.add_argument("out")
    s.add_argument("--seed", type=int, default=0)
    s.set_defaults(fn=cmd_sound)
    u = sub.add_parser("ui")
    u.add_argument("--port", type=int, default=7860)
    u.set_defaults(fn=cmd_ui)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
