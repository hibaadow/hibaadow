# clipper — long video → viral vertical clips

Turns one long, authorised source video into 60–90 s, 1080×1920 TikTok/Reels/Shorts
clips with a cold-open hook, jump-cut pacing, face-tracked 9:16 reframing and
animated word-by-word captions (key words in yellow). Original voices and audio
are kept: only loudness is normalised to −14 LUFS.

## Workflow

```bash
./setup.sh                                         # deps + models (once)
python3 transcribe.py source.mp4 work              # word-timed transcript + loudness
python3 candidates.py work                         # ranked high-tension windows
#  → read work/transcript.txt around the top windows, write clips.json
python3 render.py source.mp4 work clips.json out   # renders out/*.mp4
python3 render.py source.mp4 work clips.json out --only 03   # re-render one clip
```

## clips.json

```json
[{
  "name": "01_the_reveal",
  "hook_title": "SHE HAD NO IDEA\nHE WAS LISTENING…",
  "hook": [1234.2, 1236.4],
  "segments": [[1180.0, 1215.5], [1222.0, 1262.0]],
  "keywords": ["lied", "pregnant"]
}]
```

* `hook`: a 1.5–3 s cold open, usually the payoff line or the loudest reaction,
  played first, then a white flash cuts to the story.
* `segments`: the story in order (setup → escalation → payoff). Pauses longer than
  0.35 s and filler words (um, uh, …) are removed automatically.
* `hook_title`: on-screen text for the first ~3 s.
* `keywords`: extra words to highlight in yellow. Emotional words, numbers and
  strong content words are highlighted automatically.

## Reframing

Each shot is analysed with OpenCV's DNN face detector:

* **one speaker** → a smooth virtual camera follows the face (deadzone + easing)
* **two speakers too far apart for one crop** → stacked split-screen, captions on the divider
* **groups / wide shots** → full frame on a blurred background
* **no face** → centre crop

Layout changes are held for at least 1 s, so the layout doesn't flicker.

## Transcription engines

`transcribe.py` uses local faster-whisper (`models/whisper-small`) by default.
`--engine elevenlabs` uses ElevenLabs Scribe instead: it adds speaker labels, which
make `candidates.py` better at spotting back-and-forth arguments, but it uses
ElevenLabs credits.
