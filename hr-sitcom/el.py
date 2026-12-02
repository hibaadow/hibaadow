"""ElevenLabs v3 voice acting for the HR series: every line is generated on its own with its own performance tags.
Files are cached by (voice, text) so re-runs cost nothing. The API key is injected by the session's network proxy.
usage: python el.py test <A|B> out.wav    (20-second audio-only casting test)"""
import hashlib, io, json, os, subprocess, sys, urllib.request
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, "voices", "cache"); os.makedirs(CACHE, exist_ok=True)
SR = 44100
CAST = {"A": {"J": "EXAVITQu4vr4xnSDxMaL", "K": "TX3LPaxmHKxFdv7VOQHJ"},        # Sarah / Liam
        "B": {"J": "FGY2WhTYpPnrIDTdsKH5", "K": "IKne3meq5aSn9XLyUdCD"}}        # Laura / Charlie

def tts(voice, text, stability=0.0):
    key = hashlib.sha1(f"{voice}|{text}|{stability}|v3".encode()).hexdigest()[:16]
    path = os.path.join(CACHE, key + ".mp3")
    if not os.path.exists(path):
        body = json.dumps({"text": text, "model_id": "eleven_v3", "voice_settings": {"stability": stability}}).encode()
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128", data=body, method="POST",
                                     headers={"xi-api-key": "proxy-injected", "Content-Type": "application/json", "User-Agent": "hr-sitcom/1"})
        with urllib.request.urlopen(req, timeout=120) as r: open(path, "wb").write(r.read())
    wav = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "wav", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    a, _ = sf.read(io.BytesIO(wav), dtype="float32")
    idx = np.where(np.abs(a) > 0.01)[0]
    return a[max(0, idx[0] - 600): idx[-1] + 2000] if len(idx) else a

# the opening exchange of episode 1, each line with its own direction; (who, tagged text, gap before in seconds)
TEST = [("K", "[bursting in, furious and out of breath] I need to file a FORMAL complaint!", 0.3),
        ("J", "[bored, barely looking up] Good morning, Kevin.", 0.45),
        ("K", "[personally offended] There's NOTHING good about this morning, Jade!", 0.2),
        ("J", "[sighs] Okay... [reluctantly] what happened?", 0.5),
        ("K", "[devastated, voice cracking] Sarah HUMILIATED me. In front of the ENTIRE department.", 0.3),
        ("J", "[flatly] What did she say?", 0.35),
        ("K", "[quietly, deeply wounded] She asked me... why I was late.", 0.3),
        ("J", "[deadpan] Were you late?", 1.6),
        ("K", "[defensive, speaking quickly] That's completely irrelevant!", 0.15),
        ("J", "[slowly, dripping with sarcasm] It's actually... incredibly relevant.", 0.4)]

if __name__ == "__main__" and sys.argv[1] == "test":
    cast = CAST[sys.argv[2]]; parts = []
    for who, text, gap in TEST:
        parts += [np.zeros(int(gap * SR), np.float32), tts(cast[who], text)]
    a = np.concatenate(parts + [np.zeros(int(0.6 * SR), np.float32)])
    n = len(a); room = np.convolve(np.random.default_rng(1).standard_normal(n), np.ones(40) / 40, "same").astype(np.float32) * 0.012
    a = a / np.abs(a).max() * 0.9 + room
    sf.write(sys.argv[3], a, SR); print(sys.argv[2], round(n / SR, 1), "s")
