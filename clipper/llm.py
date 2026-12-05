"""Optional free local AI reviewer via Ollama (https://ollama.com). No API keys, no cost.

If Ollama is running on this computer, each candidate clip's transcript gets
rated like a short-form story editor would rate it. The reviewer also writes a hook title
that must stay faithful to what is actually said. If Ollama isn't installed,
Clipper silently uses its built-in heuristics instead.

  CLIPPER_LLM=qwen2.5:7b   model to use (default: first one installed, preferring qwen2.5/llama3)
  CLIPPER_LLM=off          disable
"""
import json
import os
import re
import urllib.request

HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
if not HOST.startswith("http"):
    HOST = "http://" + HOST
PREFERRED = ["qwen2.5:7b", "llama3.1:8b", "llama3.2:3b", "qwen2.5:3b", "gemma2:9b", "mistral:7b"]
_model = None

PROMPT = """You are a senior short-form video editor choosing clips for TikTok.
Below is the exact transcript of one continuous stretch of a longer video.

Rate how gripping it is as a STANDALONE vertical clip, from 1 to 10:
- 9-10: a real story with a strong opening, rising tension and a clear payoff
  (shocking revelation, confrontation, emotional breakthrough or twist)
- 6-8: genuinely interesting, holds attention, has a moment
- 1-5: small talk, setup without payoff, confusing without outside context,
  or only emotional words without an actual story

Also write a hook title of 3 to 7 words, all caps, ending with "…". It must
create curiosity WITHOUT spoiling the payoff and must NOT claim anything the
transcript does not support (no invented names, events or outcomes). No emoji.

Reply with JSON only:
{{"score": <1-10>, "standalone": <true|false>, "title": "<TITLE…>", "reason": "<one short sentence>"}}

TRANSCRIPT:
\"\"\"{text}\"\"\"
"""


def _get(path, timeout=2):
    with urllib.request.urlopen(HOST + path, timeout=timeout) as r:
        return json.loads(r.read())


def model():
    global _model
    if _model:
        return _model
    want = os.environ.get("CLIPPER_LLM", "")
    names = [m["name"] for m in _get("/api/tags").get("models", [])]
    if want and want in names:
        _model = want
    else:
        _model = next((p for p in PREFERRED if p in names), names[0] if names else None)
    return _model


def available():
    if os.environ.get("CLIPPER_LLM", "").lower() in ("off", "0", "no", "false"):
        return False
    try:
        return model() is not None
    except Exception:
        return False


def review(text):
    body = json.dumps({"model": model(), "prompt": PROMPT.format(text=text[:6000]),
                       "stream": False, "format": "json",
                       "options": {"temperature": 0.2, "num_ctx": 4096}}).encode()
    req = urllib.request.Request(HOST + "/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            raw = json.loads(r.read()).get("response", "")
        m = re.search(r"\{.*\}", raw, re.S)
        d = json.loads(m.group(0) if m else raw)
        score = float(d.get("score", 0))
        if not 1 <= score <= 10:
            return None
        title = re.sub(r"[^\w\s'’…?!.,-]", "", str(d.get("title", ""))).strip().upper()
        if title and not title.endswith("…"):
            title = title.rstrip(".!") + "…"
        return {"score": score, "standalone": bool(d.get("standalone", True)),
                "title": title[:48] if 2 <= len(title.split()) <= 9 else "",
                "reason": str(d.get("reason", ""))[:200]}
    except Exception:
        return None
