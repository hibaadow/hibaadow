"""Character voices.

Order of preference:
  1. Your own recording for the line (`audio_file`) - always the most natural.
  2. Kokoro-82M (Apache-2.0, runs on CPU). `pip install "kokoro>=0.9.4"`; weights
     download once from Hugging Face on first use, then work offline.
  3. eSpeak-NG - robotic, but always available offline as a last resort.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
from pathlib import Path

import numpy as np

from . import audio

# Kokoro v1.0 voices. The first letter picks the language pipeline.
KOKORO_VOICES = {
    "af_heart": "US female - warm (recommended)",
    "af_bella": "US female - bright",
    "af_nicole": "US female - whispery / ASMR",
    "af_sarah": "US female - calm",
    "af_sky": "US female - young",
    "am_michael": "US male - warm",
    "am_adam": "US male - deep",
    "am_fenrir": "US male - storyteller",
    "am_puck": "US male - playful",
    "bf_emma": "UK female - gentle",
    "bf_isabella": "UK female - clear",
    "bm_george": "UK male - mature narrator",
    "bm_fable": "UK male - fairy-tale narrator",
    "bm_lewis": "UK male - soft",
    "ef_dora": "Spanish female",
    "ff_siwis": "French female",
    "if_sara": "Italian female",
    "pf_dora": "Portuguese female",
    "jf_alpha": "Japanese female",
    "zf_xiaobei": "Mandarin female",
    "hf_alpha": "Hindi female",
}
KOKORO_SR = 24_000
_ESPEAK_LANG = {"a": "en-us", "b": "en-gb", "e": "es", "f": "fr", "i": "it", "p": "pt-br",
                "j": "ja", "z": "cmn", "h": "hi"}

_pipelines: dict = {}


def kokoro_available() -> bool:
    try:
        import kokoro  # noqa: F401

        return True
    except Exception:
        return False


def _kokoro(text: str, voice: str, speed: float) -> np.ndarray:
    from kokoro import KPipeline  # type: ignore

    lang = voice[0]
    if lang not in _pipelines:
        _pipelines[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    chunks = [np.asarray(a, dtype=np.float32) for _, _, a in _pipelines[lang](text, voice=voice, speed=speed)
              if a is not None]
    if not chunks:
        raise RuntimeError("Kokoro returned no audio")
    return np.concatenate(chunks)


def _espeak(text: str, voice: str, speed: float, out: Path) -> None:
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise RuntimeError("No TTS engine found. Install Kokoro (pip install kokoro) or espeak-ng.")
    variant = "+f3" if len(voice) > 1 and voice[1] == "f" else "+m3"
    lang = _ESPEAK_LANG.get(voice[0], "en-us")
    subprocess.run([exe, "-v", lang + variant, "-s", str(int(165 * speed)), "-w", str(out), text],
                   check=True, capture_output=True)


def synthesize(text: str, voice: str, speed: float, cache_dir: Path, engine: str = "auto") -> tuple[Path, str]:
    """Render one line to a 48 kHz stereo WAV. Returns (path, engine_used)."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    use_kokoro = engine in ("auto", "kokoro") and kokoro_available()
    if engine == "kokoro" and not use_kokoro:
        raise RuntimeError("Kokoro is not installed: pip install 'kokoro>=0.9.4' soundfile")
    name = "kokoro" if use_kokoro else "espeak"
    key = hashlib.sha1(f"{name}|{voice}|{speed}|{text}".encode()).hexdigest()[:16]
    out = cache_dir / f"tts_{key}.wav"
    if out.exists():
        return out, name
    if use_kokoro:
        mono = _kokoro(text, voice, speed)
        tmp = cache_dir / f"tts_{key}_raw.wav"
        audio.save_wav(tmp, mono, KOKORO_SR)
    else:
        tmp = cache_dir / f"tts_{key}_raw.wav"
        _espeak(text, voice, speed, tmp)
    # resample to project rate, stereo, trim silence padding
    stereo = audio.load_audio(tmp)
    audio.save_wav(out, stereo)
    tmp.unlink(missing_ok=True)
    return out, name
