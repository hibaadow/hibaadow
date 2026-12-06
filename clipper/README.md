# Clipper: long video in, viral vertical clips out

Free, private and automatic. Everything runs on your Mac: yt-dlp to fetch links, FFmpeg for video,
Whisper for subtitles, OpenCV for face tracking, and optionally a local AI model
through Ollama. No accounts, no API keys, no paid services.

**Paste a YouTube link (or upload a video), choose a clip length, download finished clips.**

![Clipper app](docs/app.png)

## What you get

- **Real stories, not keyword soup.** Clips are judged on story shape:
  - a strong opening
  - rising tension
  - a payoff near the end
  - genuine back-and-forth
  - shouting, gasps and reactions

  It also listens for **audience reactions**: laughter or applause after a line marks a
  payoff. Emotional intensity is measured with VADER, a free offline sentiment model, so
  plain-but-powerful lines like "I think it's wonderful" count. Small talk is penalised.
  A clip must clearly stand out from the rest of its video. If only two moments are good,
  you get two clips, never padding.
- **Original context preserved.** Each clip is one continuous stretch of the source.
  Sentences are never reordered or stitched together from different places; only
  pauses and "um/uh" are trimmed.
- **A cold-open hook in the first 2 seconds.** The strongest line from later in the clip
  plays first under a bold title, then a white flash takes you to the start of the story.
  The hook line plays again in its real place.
- **Full-screen vertical by default.** The frame follows **whoever is talking**: it watches
  each face's mouth movement and cuts on the speaker's first word, like a human editor.
- **Split-screen only when it's needed:** during rapid back-and-forth between two
  *different* people who can't share one frame. Each panel shows a different person,
  never the same footage twice.
- **Subtle zooms:** a slow push-in on dramatic beats, plus small punch-ins that hide jump cuts.
- **Animated word-by-word subtitles** with important words in **yellow**, kept inside
  TikTok's safe zone, clear of the buttons, caption bar and top tabs.
- **The original voices and audio**, just levelled to TikTok loudness (−14 LUFS).
- **1080 × 1920 MP4 files**, ready to upload.

---

## 1. Install (once, ~10 minutes)

Open **Terminal** (press ⌘-Space, type "Terminal", press Enter) and paste these lines:

```bash
cd ~/Downloads
curl -fsSL -o clipper.zip https://github.com/hibaadow/hibaadow/archive/refs/heads/claude/tiktok-clipping-account-0ni173.zip
unzip -oq clipper.zip && cd hibaadow-claude-tiktok-clipping-account-0ni173/clipper
bash install.sh --autostart
```

You don't need Homebrew. If you have it, Clipper uses it; otherwise it downloads Python, ffmpeg
and Deno from [conda-forge](https://conda-forge.org) (free and open source) into its own
folder, which needs no password. That's also how it works on **Intel Macs**, which Homebrew no
longer supports. It needs macOS 11 or newer. To update later, run the same lines again.

Clipper then opens in your browser at **http://localhost:8765**. Bookmark it. With
`--autostart`, it is always running, even after a restart.

**Optional: smarter story picking with a free local AI** (needs ~5 GB of disk and works
best on an Apple Silicon Mac with 16 GB of memory):

```bash
./install.sh --autostart --with-ai
```

This installs [Ollama](https://ollama.com) and the free `qwen2.5:7b` model. The AI reads
each candidate clip like a story editor and rates it. It drops clips that don't stand on
their own and writes a hook title that only says what's actually in the clip. Everything
stays on your Mac.

## 2. Make clips

1. Open **http://localhost:8765** (or double-click **Open Clipper** in your
   home folder → `Clipper`).
2. **Paste a YouTube link** into the box at the top. Links from most other video sites work
   too. Or **drop a video file** onto the page (MP4, MOV, M4V, MKV, WEBM). Please only use
   footage you have the rights to.
3. Pick a **clip duration** (60–90 s is recommended). The clip count defaults to
   **Every great moment**: Clipper makes a clip of every moment that clears its quality bar,
   up to 20, and never pads with weak ones.
4. Click **Create clips** and watch the progress steps (Get video → Transcribe → Find
   stories → Edit clips).
5. Preview each clip on the page, then click **Download**, or **Download all (.zip)**.

**If a link won't download:** Clipper updates its downloader automatically and tries again.
Some YouTube videos (age-restricted, members-only or private) need a signed-in account; for
those, download the video yourself and upload the file. Links are downloaded at up to 1080p,
the clips' own resolution.

**How long does it take?** On an Apple Silicon Mac, a 1-hour video takes roughly
15–25 minutes: transcription first, then 1–2 minutes per clip. That's an estimate,
not yet timed on a Mac.

## 3. Use it from your phone (optional)

Your phone sends links and videos to your Mac, and the Mac does the editing.

1. On your **Mac**, open http://localhost:8765, scroll down to **Use Clipper from your phone**
   and switch it **On**. The first time, your Mac may ask whether Python may accept
   incoming connections: click **Allow**.
2. Connect your phone to the **same Wi-Fi** as your Mac.
3. Point the phone's camera at the QR code (or type the address shown), then enter the
   6-digit **PIN** shown on the Mac.
4. Paste a YouTube link (YouTube app → Share → Copy link), or choose a video from Photos.
5. When the clips are ready, tap **Save clip**, then **Share → Save Video** to put it
   in Photos, ready for TikTok.

Tips:
- In Safari, tap **Share → Add to Home Screen** for a Clipper icon.
- Keep the page open while a video uploads from your phone. After that the Mac works on its
  own; find the results later under **Recent videos**.
- Your Mac must be awake. To stop it sleeping while plugged in: System Settings → Battery →
  Options → "Prevent automatic sleeping when the display is off".
- Only devices on your own network, with the PIN, can get in. **Change PIN** signs every
  phone out. Switch phone mode off and Clipper only accepts connections from the Mac again.
- It works on your home Wi-Fi, not over mobile data.

---

## Other ways to run it

- **From Terminal:**
  ```bash
  cd ~/clipper-app/clipper
  ./clip ~/Downloads/my-video.mp4 --min 60 --max 90 --clips 5
  ./clip "https://www.youtube.com/watch?v=…" --clips 20
  ```
  Clips land in `~/Clipper/Clips/<video name>/`, next to a `clips.txt` with each clip's
  hook, its source timestamps and a ready-to-paste post caption.
- **Drop folder:** run `.venv/bin/python watch.py`, then drag videos into `~/Clipper/Inbox`.

## Tweaking a clip (optional)

Open `clips.json` in the output folder. You can change:

- `hook_title`
- the `hook` times
- the `segments` times (seconds in the source video)
- `emphasis`: where the slow push-ins happen
- `keywords`: extra words shown in yellow

Then re-render without re-picking:

```bash
./clip ~/path/to/my-video.mp4 --plan
```

## Settings

| Setting | How |
|---|---|
| More accurate subtitles (slower) | `CLIPPER_MODEL=medium` before the command |
| Force a language | `CLIPPER_LANG=en` |
| Turn off the local AI | `CLIPPER_LLM=off` |
| Use a different local AI model | `CLIPPER_LLM=llama3.1:8b` (after `ollama pull llama3.1:8b`) |
| Stop auto-start | `launchctl unload ~/Library/LaunchAgents/com.clipper.app.plist` |

## Files

| File | What it does |
|---|---|
| `install.sh` | one-time setup |
| `server.py` + `ui.html` | the web app (runs only on your computer) |
| `clip.py` | the whole pipeline for one video |
| `fetch.py` | downloads a pasted link (yt-dlp) |
| `transcribe.py` | local Whisper transcription with word timings |
| `autoplan.py` | picks stories, hooks and titles (`llm.py` adds the optional AI review) |
| `reframe.py` | speaker tracking, split-screen, zooms |
| `render.py` | cutting, safe-zone subtitles, export |
| `phone.py` + `login.html` | phone mode: Wi-Fi access, PIN and sign-in |
| `watch.py` | optional drop-folder mode |
