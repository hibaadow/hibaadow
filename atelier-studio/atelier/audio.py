"""Audio: procedural ASMR / ambience, file loading, mixing and lip-sync envelopes.

Everything is generated locally with NumPy/SciPy, so no sound library or API is
needed. For extra realism, add your own recordings (or CC0 sounds from
freesound.org filtered to "Creative Commons 0") per scene in the UI; they are
layered with the generated ones.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
from scipy import signal

SR = 48_000


# --------------------------------------------------------------------------- io
def load_audio(path: str | Path, sr: int = SR, channels: int = 2) -> np.ndarray:
    """Decode any audio/video file with FFmpeg -> float32 array (n, channels)."""
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-f", "f32le",
           "-ac", str(channels), "-ar", str(sr), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, channels).copy()


def save_wav(path: str | Path, audio: np.ndarray, sr: int = SR) -> None:
    import soundfile as sf

    sf.write(str(path), np.clip(audio, -1, 1), sr, subtype="PCM_16")


def duration_of(path: str | Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


# ---------------------------------------------------------------- dsp helpers
def _sos(kind: str, freq, order: int = 4):
    return signal.butter(order, freq, btype=kind, fs=SR, output="sos")


def _filt(x, kind, freq, order=4):
    return signal.sosfilt(_sos(kind, freq, order), x, axis=0)


def _colored(n: int, exponent: float, rng) -> np.ndarray:
    """1/f^exponent noise (0 white, 1 pink, 2 brown)."""
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = f[1]
    spec /= f ** (exponent / 2)
    x = np.fft.irfft(spec, n)
    return x / (np.std(x) + 1e-9)


def _stereo(rng, n, make):
    """Two partly decorrelated channels for width."""
    a, b = make(n, rng), make(n, rng)
    return np.stack([0.8 * a + 0.2 * b, 0.2 * a + 0.8 * b], axis=1)


def _smooth_random(n, rate_hz, rng, lo=0.0, hi=1.0):
    """Slowly wandering control signal in [lo, hi]."""
    k = max(2, int(n / SR * rate_hz) + 2)
    pts = rng.uniform(lo, hi, k)
    x = np.linspace(0, k - 1, n)
    return np.interp(x, np.arange(k), pts)


def _place(buf, grain, pos, pan=0.5, gain=1.0):
    n = len(buf)
    if pos >= n:
        return
    g = grain[: n - pos]
    buf[pos:pos + len(g), 0] += g * gain * np.cos(pan * np.pi / 2)
    buf[pos:pos + len(g), 1] += g * gain * np.sin(pan * np.pi / 2)


def _decay(n_samples, tau_s):
    return np.exp(-np.arange(n_samples) / (tau_s * SR))


def _damped_sine(freq, tau, length, rng=None, sweep=0.0):
    t = np.arange(int(length * SR)) / SR
    f = freq * (1 + sweep * t / max(length, 1e-3))
    phase = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(phase) * np.exp(-t / tau)


def _room(x, rt=0.35, mix=0.18, seed=0):
    """Tiny synthetic room reverb so dry clicks don't sound 'digital'."""
    rng = np.random.default_rng(seed)
    n = int(rt * SR)
    ir = rng.standard_normal((n, 2)) * _decay(n, rt / 6.9)[:, None]
    ir = _filt(ir, "lowpass", 6000, 2)
    wet = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], axis=1)
    wet /= (np.max(np.abs(wet)) + 1e-9) / (np.max(np.abs(x)) + 1e-9)
    return (1 - mix) * x + mix * wet


def _norm(x, rms_db=-22.0):
    x = _filt(x, "highpass", 25, 2)  # strip inaudible sub-bass that only eats headroom
    rms = np.sqrt(np.mean(x ** 2)) + 1e-9
    y = x * (10 ** (rms_db / 20) / rms)
    peak = np.max(np.abs(y))
    return y / peak * 0.95 if peak > 0.95 else y


def _poisson_times(seconds, rate, rng):
    count = rng.poisson(rate * seconds)
    return np.sort(rng.uniform(0, seconds, count))


# ------------------------------------------------------------- generators
def gen_rain(sec, rng, heavy=False):
    n = int(sec * SR)
    bed = _stereo(rng, n, lambda n, r: _colored(n, 1, r))
    bed = _filt(bed, "bandpass", (300, 9000), 2) * (0.55 if heavy else 0.4)
    swell = _smooth_random(n, 0.15, rng, 0.75, 1.0)[:, None]
    out = bed * swell
    drops = np.zeros((n, 2))
    templates = []
    for _ in range(24):
        L = int(rng.uniform(0.002, 0.012) * SR)
        g = rng.standard_normal(L) * _decay(L, rng.uniform(0.001, 0.004))
        f = rng.uniform(1500, 6500)
        g = _filt(g, "bandpass", (f * 0.7, min(f * 1.4, 20000)), 2)
        templates.append(g / (np.max(np.abs(g)) + 1e-9))
    for t in _poisson_times(sec, 140 if heavy else 70, rng):
        _place(drops, templates[rng.integers(len(templates))], int(t * SR),
               rng.uniform(0.1, 0.9), rng.lognormal(-2.3, 0.6))
    # Occasional fat drips on a surface (window sill / leaves)
    for t in _poisson_times(sec, 3.0, rng):
        d = _damped_sine(rng.uniform(900, 2800), 0.012, 0.06, sweep=0.25)
        _place(drops, d, int(t * SR), rng.uniform(0.2, 0.8), rng.uniform(0.05, 0.15))
    return _norm(out + drops)


def gen_thunder(sec, rng):
    n = int(sec * SR)
    out = np.zeros((n, 2))
    for t in _poisson_times(sec, 1 / 14, rng):
        L = int(rng.uniform(3, 7) * SR)
        env = np.minimum(np.arange(L) / (0.25 * SR), 1) * _decay(L, rng.uniform(0.8, 1.8))
        rumble = _filt(_colored(L, 2, rng), "lowpass", rng.uniform(90, 180), 2) * env
        crack = _filt(rng.standard_normal(L), "bandpass", (200, 1200), 2) * _decay(L, 0.15) * 0.3
        _place(out, rumble + crack, int(t * SR), rng.uniform(0.3, 0.7), rng.uniform(0.5, 1.0))
    return out


def gen_storm(sec, rng):
    return _norm(gen_rain(sec, rng, heavy=True) + 0.9 * gen_thunder(sec, rng))


def gen_fireplace(sec, rng):
    n = int(sec * SR)
    rumble = _filt(_stereo(rng, n, lambda n, r: _colored(n, 2, r)), "lowpass", 220, 2) * 0.5
    hiss = _filt(_stereo(rng, n, lambda n, r: _colored(n, 0, r)), "bandpass", (2000, 7000), 2)
    hiss *= 0.04 * _smooth_random(n, 2.0, rng, 0.4, 1.0)[:, None]
    crackle = np.zeros((n, 2))
    for t in _poisson_times(sec, 5.0, rng):  # clustered crackles
        base = int(t * SR)
        pan = rng.uniform(0.25, 0.75)
        for _ in range(rng.integers(1, 7)):
            L = int(rng.uniform(0.0004, 0.004) * SR) + 8
            g = rng.standard_normal(L) * _decay(L, rng.uniform(0.0003, 0.0015))
            g = _filt(g, "highpass", rng.uniform(800, 2500), 2)
            _place(crackle, g, base + int(rng.uniform(0, 0.04) * SR), pan, rng.lognormal(-1.2, 0.7))
    for t in _poisson_times(sec, 0.35, rng):  # bigger pops
        L = int(0.02 * SR)
        g = _filt(rng.standard_normal(L) * _decay(L, 0.004), "bandpass", (400, 3000), 2)
        _place(crackle, g, int(t * SR), rng.uniform(0.3, 0.7), rng.uniform(1.0, 2.0))
    return _norm(_room(rumble + hiss + crackle * 0.6, 0.3, 0.12))


def gen_ocean(sec, rng):
    n = int(sec * SR)
    noise = _stereo(rng, n, lambda n, r: _colored(n, 1, r))
    low = _filt(noise, "lowpass", 450, 2)
    high = _filt(noise, "bandpass", (600, 7000), 2)
    env = np.zeros(n)
    t = 0.0
    while t < sec:
        period = rng.uniform(6.5, 11)
        L = int(period * SR)
        x = np.linspace(0, 1, L)
        shape = np.where(x < 0.35, (x / 0.35) ** 2, np.exp(-(x - 0.35) * 4.5))
        s = int(t * SR)
        seg = shape[: max(0, min(L, n - s))]
        env[s:s + len(seg)] = np.maximum(env[s:s + len(seg)], seg * rng.uniform(0.6, 1.0))
        t += period * rng.uniform(0.75, 1.0)
    env = env[:, None]
    return _norm(low * (0.35 + 0.65 * env) + high * env ** 1.6 * 0.7)


def gen_wind(sec, rng):
    n = int(sec * SR)
    noise = _stereo(rng, n, lambda n, r: _colored(n, 1, r))
    gust = _smooth_random(n, 0.25, rng, 0.2, 1.0)[:, None]
    body = _filt(noise, "lowpass", 350, 2) * (0.4 + gust)
    whoosh = _filt(noise, "bandpass", (500, 1600), 2) * gust ** 2
    whistle = _filt(_colored(n, 0, rng), "bandpass", (760, 800), 3)[:, None]
    whistle = whistle * _smooth_random(n, 0.1, rng, 0.0, 0.25)[:, None] ** 2
    return _norm(body + whoosh + whistle * 3)


def gen_stream(sec, rng):
    n = int(sec * SR)
    bed = _filt(_stereo(rng, n, lambda n, r: _colored(n, 1, r)), "bandpass", (300, 4000), 2) * 0.35
    bubbles = np.zeros((n, 2))
    for t in _poisson_times(sec, 45, rng):
        f = rng.uniform(350, 2200)
        b = _damped_sine(f, rng.uniform(0.006, 0.02), 0.06, sweep=rng.uniform(0.2, 0.9))
        _place(bubbles, b, int(t * SR), rng.uniform(0.1, 0.9), rng.lognormal(-2.0, 0.5))
    return _norm(bed + bubbles)


def gen_birds(sec, rng):
    n = int(sec * SR)
    out = np.zeros((n, 2))
    for t in _poisson_times(sec, 0.3, rng):
        pan = rng.uniform(0.1, 0.9)
        base_f = rng.uniform(2500, 5000)
        pos = t
        for _ in range(rng.integers(2, 7)):
            L = rng.uniform(0.04, 0.13)
            tt = np.arange(int(L * SR)) / SR
            f = base_f * (1 + rng.uniform(-0.3, 0.4) * tt / L) + 300 * np.sin(2 * np.pi * rng.uniform(20, 60) * tt)
            chirp = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / L) ** 2
            _place(out, chirp, int(pos * SR), pan, rng.uniform(0.2, 0.5))
            pos += L + rng.uniform(0.03, 0.15)
    out += _filt(_stereo(rng, n, lambda n, r: _colored(n, 1, r)), "bandpass", (200, 3000), 2) * 0.03
    return _norm(_room(out, 0.6, 0.25), -26)


def gen_clock(sec, rng):
    n = int(sec * SR)
    out = np.zeros((n, 2))
    for i in range(int(sec) + 1):
        f = 3200 if i % 2 == 0 else 2600
        click = _damped_sine(f, 0.003, 0.03) + 0.5 * _damped_sine(f * 1.6, 0.002, 0.03)
        _place(out, click, int((i + rng.normal(0, 0.003)) * SR), 0.55, 0.6)
    return _norm(_room(out, 0.4, 0.2), -26)


def gen_typing(sec, rng):
    n = int(sec * SR)
    out = np.zeros((n, 2))
    t = 0.2
    while t < sec:
        burst = rng.integers(3, 14)
        for _ in range(burst):
            space = rng.random() < 0.15
            thock = _damped_sine(rng.uniform(140, 260) * (0.7 if space else 1), 0.012, 0.05)
            L = int(0.006 * SR)
            click = _filt(rng.standard_normal(L) * _decay(L, 0.0012), "highpass", 2000, 2)
            key = thock * 0.6
            key[:L] += click * rng.uniform(0.4, 0.9)
            _place(out, key, int(t * SR), rng.uniform(0.35, 0.65), rng.uniform(0.5, 1.0) * (1.3 if space else 1))
            # key release
            _place(out, click * 0.3, int((t + rng.uniform(0.05, 0.09)) * SR), 0.5, 0.4)
            t += rng.uniform(0.08, 0.22)
        t += rng.uniform(0.3, 1.6)
    return _norm(_room(out, 0.3, 0.15), -24)


def gen_pencil(sec, rng):
    n = int(sec * SR)
    noise = _filt(_stereo(rng, n, lambda n, r: _colored(n, 0, r)), "bandpass", (1800, 9000), 2)
    env = np.zeros(n)
    t = 0.1
    while t < sec:
        L = rng.uniform(0.08, 0.45)
        s, e = int(t * SR), min(n, int((t + L) * SR))
        x = np.linspace(0, np.pi, e - s)
        env[s:e] = np.sin(x) ** 0.6 * rng.uniform(0.5, 1.0) * (1 + 0.3 * np.sin(x * rng.uniform(4, 12)))
        t += L + rng.uniform(0.02, 0.25) + (rng.uniform(0.5, 1.5) if rng.random() < 0.12 else 0)
    grain = 0.75 + 0.25 * _smooth_random(n, 300, rng)  # paper tooth
    return _norm(_room(noise * (env * grain)[:, None], 0.25, 0.1), -26)


def gen_pages(sec, rng):
    n = int(sec * SR)
    out = np.zeros((n, 2))
    for t in _poisson_times(sec, 1 / 7, rng):
        L = int(rng.uniform(0.6, 1.1) * SR)
        x = np.linspace(0, 1, L)
        env = np.sin(np.pi * x ** 0.7) ** 2
        crinkle = 0.6 + 0.4 * np.abs(_filt(rng.standard_normal(L), "lowpass", 60, 2)) * 5
        g = _filt(rng.standard_normal(L), "bandpass", (700, 7000), 2) * env * np.clip(crinkle, 0, 2)
        _place(out, g, int(t * SR), rng.uniform(0.3, 0.7), 1.0)
    return _norm(_room(out, 0.3, 0.15), -26)


def gen_brown(sec, rng):
    return _norm(_filt(_stereo(rng, int(sec * SR), lambda n, r: _colored(n, 2, r)), "highpass", 25, 2), -24)


def gen_pink(sec, rng):
    return _norm(_stereo(rng, int(sec * SR), lambda n, r: _colored(n, 1, r)), -26)


GENERATORS = {
    "rain": ("Rain on a window", gen_rain),
    "storm": ("Rainstorm with distant thunder", gen_storm),
    "fireplace": ("Crackling fireplace", gen_fireplace),
    "ocean": ("Ocean waves", gen_ocean),
    "wind": ("Wind", gen_wind),
    "stream": ("Babbling brook", gen_stream),
    "birds": ("Morning birdsong", gen_birds),
    "clock": ("Ticking clock", gen_clock),
    "typing": ("ASMR keyboard typing", gen_typing),
    "pencil": ("ASMR pencil on paper", gen_pencil),
    "pages": ("ASMR page turning", gen_pages),
    "brown_noise": ("Brown noise (deep)", gen_brown),
    "pink_noise": ("Pink noise (soft)", gen_pink),
}


def generate(name: str, seconds: float, seed: int = 0) -> np.ndarray:
    if name not in GENERATORS:
        raise ValueError(f"Unknown sound '{name}'. Options: {', '.join(GENERATORS)}")
    rng = np.random.default_rng(seed)
    x = GENERATORS[name][1](max(seconds, 0.5), rng).astype(np.float32)
    return fade(x, 0.5, 0.5)


# ----------------------------------------------------------------- mixing
def fade(x: np.ndarray, fade_in: float, fade_out: float) -> np.ndarray:
    x = x.copy()
    a, b = min(len(x), int(fade_in * SR)), min(len(x), int(fade_out * SR))
    if a:
        x[:a] *= np.linspace(0, 1, a)[:, None]
    if b:
        x[-b:] *= np.linspace(1, 0, b)[:, None]
    return x


def loop_to(x: np.ndarray, n: int, xfade: float = 1.0) -> np.ndarray:
    """Loop a clip to n samples with crossfaded seams."""
    if len(x) >= n:
        return x[:n]
    xf = min(int(xfade * SR), len(x) // 3)
    out = x.copy()
    while len(out) < n:
        if xf:
            ramp = np.linspace(0, 1, xf)[:, None]
            seam = out[-xf:] * (1 - ramp) + x[:xf] * ramp
            out = np.concatenate([out[:-xf], seam, x[xf:]])
        else:
            out = np.concatenate([out, x])
    return out[:n]


def envelope(mono: np.ndarray, sr: int, rate: float) -> np.ndarray:
    """RMS envelope sampled at `rate` Hz."""
    hop = sr / rate
    count = int(np.ceil(len(mono) / hop))
    win = int(hop * 1.5)
    out = np.zeros(count)
    for i in range(count):
        c = int(i * hop + hop / 2)
        seg = mono[max(0, c - win // 2): c + win // 2]
        out[i] = np.sqrt(np.mean(seg ** 2)) if len(seg) else 0
    return out


def duck_gain(dialogue: np.ndarray, depth_db: float = -8.0) -> np.ndarray:
    """Per-sample gain that dips ambience while someone is speaking."""
    mono = np.abs(dialogue).mean(axis=1)
    env = envelope(mono, SR, 50)
    active = (env > max(1e-4, env.max() * 0.05)).astype(float)
    active = np.convolve(active, np.ones(15) / 15, mode="same")  # ~300ms smoothing
    active = np.clip(active * 2, 0, 1)
    g = np.interp(np.arange(len(dialogue)), np.arange(len(env)) * SR / 50, active)
    return 10 ** (depth_db * g / 20)


def mouth_curve(mono: np.ndarray, sr: int, fps: float) -> np.ndarray:
    """Mouth openness 0..1 per video frame, from speech audio.

    RMS gives the jaw drop; very bright frames (s, f, sh) are kept narrower,
    which reads much more naturally than plain amplitude 'flapping'.
    """
    if len(mono) == 0:
        return np.zeros(0)
    hop = sr / fps
    count = int(np.ceil(len(mono) / hop))
    win = int(hop)
    openness = np.zeros(count)
    bright = np.zeros(count)
    hp = signal.butter(2, 3500, "highpass", fs=sr, output="sos")
    high = signal.sosfilt(hp, mono)
    for i in range(count):
        s = int(i * hop)
        seg, hseg = mono[s:s + win], high[s:s + win]
        if len(seg) == 0:
            continue
        rms = np.sqrt(np.mean(seg ** 2))
        openness[i] = rms
        bright[i] = np.sqrt(np.mean(hseg ** 2)) / (rms + 1e-9)
    peak = np.percentile(openness[openness > 0], 95) if np.any(openness > 0) else 1
    db = 20 * np.log10(openness / (peak + 1e-9) + 1e-6)
    o = np.clip((db + 32) / 30, 0, 1)
    o *= np.clip(1.25 - bright, 0.35, 1.0)
    # attack fast, release slower = lips don't snap shut between syllables
    out = np.zeros_like(o)
    v = 0.0
    for i, target in enumerate(o):
        v += (target - v) * (0.75 if target > v else 0.45)
        out[i] = v
    return out
