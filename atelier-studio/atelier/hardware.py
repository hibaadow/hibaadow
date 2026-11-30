"""Hardware compatibility check.

Run on the machine that will do the rendering:

    python -m atelier check

It reports CPU / RAM / disk / GPU / FFmpeg and says which animation engines
that machine can realistically run. Nothing here calls the network.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
from dataclasses import asdict, dataclass, field


@dataclass
class GPU:
    name: str
    vram_gb: float
    kind: str  # "cuda" | "mps" | "rocm"


@dataclass
class HardwareReport:
    os: str
    cpu: str
    cpu_cores: int
    ram_gb: float
    free_disk_gb: float
    ffmpeg: str | None
    gpus: list[GPU] = field(default_factory=list)
    torch: str | None = None
    engines: dict[str, dict] = field(default_factory=dict)

    @property
    def best_vram(self) -> float:
        return max((g.vram_gb for g in self.gpus), default=0.0)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["best_vram_gb"] = self.best_vram
        return d


def _run(cmd: list[str], timeout: float = 10) -> str | None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _ram_gb() -> float:
    try:
        import psutil  # type: ignore

        return psutil.virtual_memory().total / 1024**3
    except Exception:
        pass
    if hasattr(os, "sysconf"):
        try:
            return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024**3
        except (ValueError, OSError):
            pass
    if platform.system() == "Darwin":
        out = _run(["sysctl", "-n", "hw.memsize"])
        if out:
            return int(out) / 1024**3
    if platform.system() == "Windows":
        out = _run(["powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"])
        if out:
            return int(out) / 1024**3
    return 0.0


def _cpu_name() -> str:
    if platform.system() == "Darwin":
        out = _run(["sysctl", "-n", "machdep.cpu.brand_string"])
        if out:
            return out
    if os.path.exists("/proc/cpuinfo"):
        with open("/proc/cpuinfo", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    return platform.processor() or platform.machine()


def _detect_gpus() -> tuple[list[GPU], str | None]:
    gpus: list[GPU] = []
    torch_ver = None
    # 1) nvidia-smi works without PyTorch installed
    out = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"])
    if out:
        for line in out.splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) == 2:
                try:
                    gpus.append(GPU(parts[0], round(float(parts[1]) / 1024, 1), "cuda"))
                except ValueError:
                    pass
    # 2) PyTorch (also catches ROCm and Apple Silicon)
    try:
        import torch  # type: ignore

        torch_ver = torch.__version__
        if not gpus and torch.cuda.is_available():
            kind = "rocm" if getattr(torch.version, "hip", None) else "cuda"
            for i in range(torch.cuda.device_count()):
                p = torch.cuda.get_device_properties(i)
                gpus.append(GPU(p.name, round(p.total_memory / 1024**3, 1), kind))
        if not gpus and getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            # Apple Silicon shares system RAM; ~70% is usable by the GPU.
            gpus.append(GPU("Apple Silicon (MPS)", round(_ram_gb() * 0.7, 1), "mps"))
    except Exception:
        pass
    if not gpus and platform.system() == "Darwin" and platform.machine() == "arm64":
        gpus.append(GPU("Apple Silicon (MPS, PyTorch not installed yet)", round(_ram_gb() * 0.7, 1), "mps"))
    return gpus, torch_ver


def _ffmpeg_version() -> str | None:
    if not shutil.which("ffmpeg"):
        return None
    out = _run(["ffmpeg", "-version"])
    return out.splitlines()[0] if out else "ffmpeg (unknown version)"


# Minimum VRAM figures are the publishers' own figures where they exist.
# "Community low-VRAM" builds (ComfyUI GGUF, Wan2GP) can go lower but are slower
# and are listed separately so the report never over-promises.
ENGINE_REQUIREMENTS = {
    "builtin": dict(label="Built-in 'living painting' animator + lip flap", min_vram=0, cpu_ok=True,
                    note="Runs on any computer. Keeps every original pixel; subtle motion only."),
    "kokoro": dict(label="Kokoro-82M voices (TTS)", min_vram=0, cpu_ok=True,
                   note="Fast enough on CPU. Apache-2.0 weights."),
    "liveportrait": dict(label="LivePortrait (expressions from your own webcam performance)", min_vram=4,
                         cpu_ok=False, mps_ok=True,
                         note="Best for keeping the artwork intact. NVIDIA or Apple Silicon."),
    "sadtalker": dict(label="SadTalker (audio -> talking head)", min_vram=6, cpu_ok=True,
                      note="CPU works but is slow (minutes per second of video)."),
    "wan_ti2v_5b": dict(label="Wan 2.2 TI2V-5B (prompt-driven image-to-video)", min_vram=24,
                        community_min_vram=8, cpu_ok=False,
                        note="Official figure 24 GB; low-VRAM community builds exist but are much slower."),
    "wan_14b": dict(label="Wan 2.2 I2V/S2V/Animate-14B (highest quality, speech-to-video)", min_vram=80,
                    community_min_vram=12, cpu_ok=False,
                    note="Official figure 80 GB; offloaded/quantised builds can run on 12-24 GB, slowly."),
}


def _grade(report: HardwareReport) -> dict[str, dict]:
    vram = report.best_vram
    kinds = {g.kind for g in report.gpus}
    result = {}
    for key, req in ENGINE_REQUIREMENTS.items():
        status, why = "no", ""
        if req["min_vram"] == 0:
            status = "yes"
        elif "mps" in kinds and not req.get("mps_ok") and "cuda" not in kinds:
            status, why = "cloud", "Needs an NVIDIA GPU; use the free Kaggle notebook."
        elif vram >= req["min_vram"]:
            status = "yes"
        elif req.get("community_min_vram") and vram >= req["community_min_vram"]:
            status, why = "slow", "Only via a low-VRAM community build (expect long renders)."
        elif req.get("cpu_ok"):
            status, why = "slow", "No suitable GPU: will run on CPU, slowly."
        else:
            status, why = "cloud", "Not enough GPU memory here; use the free Kaggle notebook."
        result[key] = dict(label=req["label"], status=status, why=why, note=req["note"])
    return result


def check() -> HardwareReport:
    gpus, torch_ver = _detect_gpus()
    try:
        free_disk = shutil.disk_usage(os.getcwd()).free / 1024**3
    except OSError:
        free_disk = 0.0
    r = HardwareReport(
        os=f"{platform.system()} {platform.release()} ({platform.machine()})",
        cpu=_cpu_name(),
        cpu_cores=os.cpu_count() or 1,
        ram_gb=round(_ram_gb(), 1),
        free_disk_gb=round(free_disk, 1),
        ffmpeg=_ffmpeg_version(),
        gpus=gpus,
        torch=torch_ver,
    )
    r.engines = _grade(r)
    return r


ICON = {"yes": "OK   ", "slow": "SLOW ", "cloud": "CLOUD", "no": "NO   "}


def format_report(r: HardwareReport) -> str:
    lines = [
        "Atelier Studio - hardware check",
        "=" * 34,
        f"OS          : {r.os}",
        f"CPU         : {r.cpu} ({r.cpu_cores} threads)",
        f"RAM         : {r.ram_gb} GB",
        f"Free disk   : {r.free_disk_gb} GB",
        f"FFmpeg      : {r.ffmpeg or 'NOT FOUND - install it first (required)'}",
        f"PyTorch     : {r.torch or 'not installed (only needed for AI engines)'}",
    ]
    if r.gpus:
        for g in r.gpus:
            lines.append(f"GPU         : {g.name} - {g.vram_gb} GB ({g.kind})")
    else:
        lines.append("GPU         : none detected (CPU-only)")
    lines += ["", "What this machine can run:"]
    for e in r.engines.values():
        lines.append(f"  [{ICON[e['status']]}] {e['label']}")
        if e["why"]:
            lines.append(f"          {e['why']}")
    warnings = []
    if r.ram_gb and r.ram_gb < 8:
        warnings.append("Less than 8 GB RAM: keep videos at 720p.")
    if r.free_disk_gb < 30:
        warnings.append("Under 30 GB free disk: the Wan models alone need 20-80 GB.")
    if warnings:
        lines += ["", "Warnings:"] + [f"  - {w}" for w in warnings]
    lines += ["", "OK = runs here   SLOW = runs, but slowly   CLOUD = use notebooks/atelier_kaggle.ipynb (free GPU)"]
    return "\n".join(lines)


if __name__ == "__main__":
    rep = check()
    print(format_report(rep))
    print(json.dumps(rep.to_dict(), indent=2))
