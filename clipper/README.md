# Clipper: long video in, viral vertical clips out

Free, private and automatic. Everything runs on your Mac: FFmpeg for video,
Whisper for subtitles, OpenCV for face tracking. No accounts, no API keys, no paid services.

Drop in a long video and get **5 finished TikTok/Reels/Shorts clips**:

- **The 5 most gripping moments, picked automatically.** It looks for revelations,
  confrontations, emotional reactions and twists.
- **A 60–90 s story for each clip.** Each one opens with a **cold-open hook**: the hottest
  line plays in the first 2 seconds under a bold title. Then it builds up and ends on a beat.
- **Tight pacing.** Pauses, "um"/"uh" and boring stretches are cut out.
- **Automatic 9:16 reframing.** The frame follows the speaker. When two people argue, it
  switches to a top/bottom **split-screen**.
- **Animated word-by-word subtitles**, with important words in **yellow**.
- **The original voices and audio**, just levelled to TikTok loudness.
- **1080 × 1920 MP4 files**, ready to upload.

---

## 1. Install (once, ~10 minutes)

Open **Terminal** (press ⌘-Space, type "Terminal", then press Enter) and paste:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"   # skip if you already have Homebrew
git clone -b claude/tiktok-clipping-account-0ni173 https://github.com/hibaadow/hibaadow.git ~/clipper-app
cd ~/clipper-app/clipper
./install.sh --autostart
```

This installs FFmpeg and Python and downloads the free speech model (~480 MB, once).
It also creates a **Clipper** folder in your home folder, and `--autostart` keeps
Clipper running in the background, even after a restart.

## 2. Provide the source video

1. Get your **authorised** source video as an MP4 file (MOV, M4V, MKV and WEBM also work).
2. Open Finder, press **⌘-Shift-H** (your home folder), then open **Clipper → Inbox**.
3. **Drag the video into `Inbox`.** That's it.

## 3. Collect your clips

When the clips are ready, you get a Mac notification and the folder opens by itself:

```
Clipper/Clips/<your video name>/
    01_<keywords>.mp4     ← best clip first
    02_<keywords>.mp4
    ...
    clips.txt             ← hook, source timestamps and a ready-to-paste post caption for each clip
    clips.json            ← the edit plan (optional tweaking, see below)
```

The source video moves to `Inbox/Done`. If something goes wrong, it moves to
`Inbox/Failed` with a `.log` file that explains why.

**How long does it take?** On an Apple Silicon Mac, a 1-hour video takes roughly
15–25 minutes in total: transcription first, then about 1–2 minutes per clip.

---

## Other ways to run it

- **Without auto-start:** double-click **`Start Clipper`** in the Clipper folder and leave
  that Terminal window open while it works.
- **One video, from Terminal:**
  ```bash
  cd ~/clipper-app/clipper
  ./clip ~/Downloads/my-video.mp4               # 5 clips
  ./clip ~/Downloads/my-video.mp4 --clips 3     # a different number of clips
  ```

## Tweaking a clip (optional)

Open `clips.json` in the clip folder in TextEdit. Change a `hook_title`, the `hook`
times or the `segments` times (in seconds of the source video), or add `keywords` to
highlight in yellow. Then re-render:

```bash
./clip ~/Clipper/Inbox/Done/my-video.mp4 --plan
```

The transcript is cached, so this goes straight to rendering.

## Settings

| Setting | How |
|---|---|
| More accurate subtitles (slower) | `CLIPPER_MODEL=medium ./clip video.mp4` |
| Force a language | `CLIPPER_LANG=en ./clip video.mp4` |
| Turn off auto-start | `launchctl unload ~/Library/LaunchAgents/com.clipper.watch.plist` |

## How it picks moments

`autoplan.py` splits the transcript into sentences and scores each one on these signals:

- emotional words
- revelations ("the truth is", "I found…")
- accusations and questions
- exclamations
- reactions ("what?!", "no way")
- loudness spikes (shouting, gasps, laughter)

Runs of 3 or more flat sentences count as boring and are cut out of clips. Every 60–90 s
stretch is then ranked by:

- how dense the tension is
- how strong the opening is
- whether it escalates
- whether it has a big payoff near the end

The best non-overlapping stretches become clips, and each clip's hottest 1.5–3 s line
becomes its cold-open hook.

## Files

| File | What it does |
|---|---|
| `install.sh` | one-time setup |
| `watch.py` | watches `~/Clipper/Inbox` |
| `clip.py` | runs the whole pipeline for one video |
| `transcribe.py` | local Whisper transcription with word timings |
| `autoplan.py` | automatic moment picking, hooks and titles |
| `render.py` | cutting, reframing, subtitles and export |
