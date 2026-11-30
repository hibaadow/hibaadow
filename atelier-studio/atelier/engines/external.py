"""Adapters for local open-source AI engines (LivePortrait, SadTalker, Wan 2.2).

Each engine is run from its own cloned repository as a subprocess, using the
command template in config/engines.json. Upstream CLIs occasionally change
flags; when that happens, edit the template rather than this code.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[2] / "config" / "engines.json"
ROOT = CONFIG.parent.parent


def load_config() -> dict:
    with open(CONFIG, encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if not k.startswith("_")}


def repo_dir(cfg: dict) -> Path:
    p = os.environ.get(cfg.get("repo_env", ""), "") or cfg["repo_dir"]
    path = Path(p).expanduser()
    return path if path.is_absolute() else (ROOT / path).resolve()


def status() -> dict[str, dict]:
    out = {}
    for name, cfg in load_config().items():
        d = repo_dir(cfg)
        script = next((c for c in cfg["command"] if str(c).endswith(".py")), None)
        ok = d.is_dir() and (script is None or (d / script).exists())
        out[name] = dict(label=cfg["label"], installed=ok, repo_dir=str(d), needs=cfg["needs"])
    return out


def _newest_video(folder: Path, since: float, exclude: str | None) -> Path | None:
    vids = [p for p in folder.rglob("*.mp4") if p.stat().st_mtime >= since - 1
            and not (exclude and p.name.endswith(exclude))]
    return max(vids, key=lambda p: p.stat().st_mtime) if vids else None


def run(engine: str, *, image: str, out: str, audio: str | None = None, driving: str | None = None,
        prompt: str = "", seconds: float = 5.0, animals: bool = False, log=print) -> str:
    cfgs = load_config()
    if engine not in cfgs:
        raise ValueError(f"Unknown engine {engine}")
    cfg = cfgs[engine]
    cwd = repo_dir(cfg)
    if not cwd.is_dir():
        raise RuntimeError(
            f"{engine} is not installed. Clone it to {cwd} (or set {cfg.get('repo_env')}) - see SETUP.md, "
            "or render this scene in the free Kaggle notebook.")
    missing = [n for n in cfg["needs"] if not {"image": image, "audio": audio, "driving": driving,
                                                  "prompt": prompt}.get(n)]
    if missing:
        raise RuntimeError(f"{engine} needs: {', '.join(missing)}")
    out_path = Path(out).resolve()
    out_dir = out_path.parent / (out_path.stem + "_work")
    out_dir.mkdir(parents=True, exist_ok=True)
    values = dict(python=cfg.get("python", "python"), image=str(Path(image).resolve()),
                  audio=str(Path(audio).resolve()) if audio else "", driving=str(Path(driving).resolve()) if driving else "",
                  prompt=prompt, out=str(out_path), out_dir=str(out_dir), seconds=f"{seconds:.2f}")
    template = cfg.get("animals_command") if (animals and cfg.get("animals_command")) else cfg["command"]
    cmd = [str(part).format(**values) for part in template]
    log(f"[{engine}] {' '.join(cmd)}")
    start = time.time()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or proc.stdout).splitlines()[-25:])
        raise RuntimeError(f"{engine} failed:\n{tail}")
    spec = cfg.get("output", "{out}")
    if spec.startswith("newest:"):
        found = _newest_video(Path(spec[7:].format(**values)), start, cfg.get("exclude_suffix"))
    else:
        p = Path(spec.format(**values))
        found = p if p.exists() else _newest_video(cwd, start, None)
    if not found:
        raise RuntimeError(f"{engine} finished but no video was found")
    if found.resolve() != out_path:
        found.replace(out_path)
    return str(out_path)
