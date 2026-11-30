# Atelier Studio

A personal animation studio for your oil paintings and 3D cartoon characters. It runs on your own computer, with an optional free cloud GPU for the heavy AI models. You don't need a subscription, credits or a paid API.

**What it does**

- **Animates your character:** you upload artwork (your original file is copied into the project and never altered), and the character breathes, blinks, sways and smiles.
- **Gives the character a voice:** dialogue is spoken by Kokoro TTS (21 preset voices), or you can record your own voice. The mouth moves in sync with the speech.
- **Adds sound:** 13 ASMR and ambience sounds are generated on your computer (rain, storm, fireplace, ocean, wind, brook, birds, clock, keyboard typing, pencil on paper, page turning, brown noise and pink noise). You can layer your own sounds on top, and add background music that automatically ducks under speech.
- **Adds atmosphere:** dust motes, fireflies, snow, rain, candle flicker, film grain and vignette.
- **Builds the video:** scenes are joined with transitions. Subtitles are exported as `.srt` (and can optionally be burned into the picture), loudness is normalised for social media, and the result is exported as an **MP4** (H.264/AAC) in 9:16, 16:9, 1:1 or 4:5.
- **Uses bigger AI engines when you have the GPU for them:** LivePortrait (copies your webcam performance onto the character), SadTalker, and Wan 2.2 image-to-video and speech-to-video.

---

## 1. Check your hardware first

```bash
./install.sh            # Windows: install.bat
python -m atelier check
```

Example output (from the CPU-only machine this was built on):

```
GPU         : none detected (CPU-only)
  [OK   ] Built-in 'living painting' animator + lip flap
  [OK   ] Kokoro-82M voices (TTS)
  [CLOUD] LivePortrait (expressions from your own webcam performance)
  [SLOW ] SadTalker (audio -> talking head)
  [CLOUD] Wan 2.2 TI2V-5B (prompt-driven image-to-video)
  [CLOUD] Wan 2.2 I2V/S2V/Animate-14B (highest quality, speech-to-video)
```

### What each engine needs

| Engine | What it gives you | Minimum to run it | Licence |
|---|---|---|---|
| **Built-in animator** (this repo) | Subtle "living painting" motion with every original pixel kept | Any computer. On 4 CPU threads it renders about 0.2 s per frame at 720p, so a 10 s clip takes about 1 minute | Yours |
| **Kokoro-82M** | Natural voices | CPU is fine | Apache-2.0 weights |
| **LivePortrait** | Rich facial expressions copied from a video of you acting the line | NVIDIA GPU (~4 GB+) or Apple Silicon | MIT code. Its default face detector, InsightFace, is **non-commercial only** |
| **SadTalker** | Talking head driven by the audio | 6 GB+ GPU, or very slow on CPU | Check the repo licence before commercial use |
| **Wan 2.2 TI2V-5B** | Prompt-driven motion (hair, cloth, camera, hands) | **24 GB** VRAM officially (RTX 3090 or 4090) | Check the model card |
| **Wan 2.2 14B family** (I2V, S2V, Animate) | Best quality, full-body speech-to-video | **80 GB** officially. Community low-VRAM builds (ComfyUI GGUF, Wan2GP) can run on 12–24 GB, slowly | Check the model card |
| **FFmpeg** | Encoding and assembly | Required on every machine | LGPL/GPL |

### The genuinely free ways to run all this

1. **Your own computer:** the built-in animator, Kokoro and FFmpeg run anywhere. An NVIDIA card with 8 GB or more adds LivePortrait, and 24 GB adds Wan 5B.
2. **Kaggle notebooks:** a free account (phone-verified) gets about **30 GPU hours a week** on a T4 ×2 or a P100 (16 GB). Open `notebooks/atelier_kaggle.ipynb` there, upload your project as a private dataset, run it, and download the MP4. LivePortrait runs well there. Wan 5B is **experimental** on Kaggle: it is split across both T4s and may still run out of memory.
3. **Google Colab (free tier):** this also works for the notebook steps, but the GPU time is shorter and not guaranteed.

Nothing in this app calls a paid API. Kokoro and the GPU engines download their model weights from Hugging Face **once** and then run offline.

---

## 2. Use the studio

```bash
./start.sh              # Windows: start.bat → opens http://127.0.0.1:7860
```

1. **Hardware check:** this tab shows what your machine can run.
2. **Scenes:**
   - Upload a picture. Click to mark the **left eye, right eye and mouth**. Clicking works on paintings and stylised 3D faces where automatic face detectors often fail.
   - Write the script, one line per spoken line:
     ```
     af_heart: Good morning, little one.
     ~bm_fable: Once upon a time, by the sea...      (~ = narrator, lips stay still)
     [pause 1.5]
     ```
     You can also record or upload your own voice for the scene.
   - Choose the camera move, expression and atmosphere, then tick the ASMR and ambience sounds you want.
   - Click **Preview this scene** to get a fast 720p draft.
3. **Export MP4:** pick the format, transition, music and subtitles, then click **Render final video**. The files are saved in `projects/<name>/renders/`.

To render from the command line, run `python -m atelier render projects/<name>`. To build and render a sample film, run `python -m atelier demo --fast`.

### Tips for the built-in animator

- If a blink looks too small or too big, adjust **Eye size**. Eyes are measured automatically, but heavy outlines can confuse the measurement.
- Big cartoon mouths look better with **Mouth size** set to 1.3–1.6.
- **contain_blur** framing never crops your art. When the shape of your picture doesn't match the video format, it fills the gaps with a soft blurred copy of the picture.
- Faces should be roughly front-facing. Profile views animate the camera, breathing and atmosphere, but the lip sync will look weaker.

---

## 3. Installing the GPU engines locally (optional)

Clone each one into `atelier-studio/engines/` (the default paths), or set `LIVEPORTRAIT_DIR`, `SADTALKER_DIR` or `WAN_DIR`. Then follow each repo's own install steps:

```bash
mkdir -p engines && cd engines
git clone https://github.com/KwaiVGI/LivePortrait      # then: pip install -r requirements.txt + download weights per its README
git clone https://github.com/OpenTalker/SadTalker      # then: bash scripts/download_models.sh
git clone https://github.com/Wan-Video/Wan2.2          # then: huggingface-cli download Wan-AI/Wan2.2-TI2V-5B --local-dir Wan2.2/Wan2.2-TI2V-5B
```

These engines often need their own Python environment. Set `"python"` in `config/engines.json` to that environment's interpreter. If an upstream command-line flag changes, edit the command template in that same file.

**Picking an engine per scene**

- **Preserve the exact artwork:** use the built-in animator or LivePortrait. Both warp your real pixels.
- **Big motion** (turning, walking, hair in the wind): use Wan. Wan generates new pixels, so the character can drift from your original style. Keep the clips short and describe the existing style in the prompt.
- **Several characters or full bodies talking:** use Wan S2V. It needs a big GPU.

## Honest limitations

- The built-in animator is deliberately subtle: idle motion, breathing, blinks, a smile and jaw-driven lip sync. It does not produce mouth shapes for each phoneme, and it does not turn the head in 3D. Use LivePortrait for expressive acting.
- The procedural sounds are convincing as background beds. For hero sounds in close-up ASMR, a real recording (yours, or CC0 from freesound.org) will always be better. The studio layers both.
- Kokoro uses preset voices; it does not clone a voice. For a voice that is truly your own, record the line yourself.
- Licences: check each model's licence before **selling** videos. This applies especially to the InsightFace models used by LivePortrait, which are non-commercial.
