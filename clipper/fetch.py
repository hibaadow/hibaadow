"""Download a video from a link (YouTube and ~1,800 other sites) with yt-dlp. Free and local.

Only the download happens here; the original picture and sound are kept as they are.
"""
import os
import re
import subprocess
import sys
import time

URL_RE = re.compile(r"^https?://\S+$", re.I)
MAX_HEIGHT = int(os.environ.get("CLIPPER_MAX_HEIGHT", "1080"))   # clips are 1080 wide; more is wasted


def is_url(s):
    return bool(URL_RE.match((s or "").strip()))


def _yt_dlp(args, log):
    cmd = [sys.executable, "-m", "yt_dlp", *args]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    tail, last = [], -10
    for line in p.stdout:
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^progress\s+(\d+(?:\.\d+)?)%", line)
        if m:
            pct = int(float(m.group(1)))
            if pct < last:                       # video done, now the audio track
                last = -10
            if pct >= last + 5:                  # log every 5%, like transcription
                log(f"  downloading… {pct}%")
                last = pct
            continue
        if line.startswith(("ERROR", "WARNING")) or "Merging" in line:
            tail.append(line)
    p.wait()
    return p.returncode, tail


def _update(log):
    """YouTube changes often; a fresh yt-dlp usually fixes failed downloads."""
    log("  Download failed, updating the downloader and trying again…")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U", "yt-dlp[default]"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def explain(err):
    """Turn a yt-dlp error into one plain sentence."""
    e = err.lower()
    if re.search(r"sign in to confirm|not a bot|age.restrict|inappropriate|private video|members.only|join this channel", e):
        return ("YouTube only shows this video to signed-in accounts. Download it yourself, "
                "then upload the file instead.")
    if "429" in e or "too many requests" in e:
        return "The site is limiting downloads right now. Wait a few minutes and try again."
    if re.search(r"unsupported url|is not a valid url", e):
        return "Clipper can't read videos from that site. Download the video, then upload the file."
    if re.search(r"video unavailable|removed|does not exist|404", e):
        return "That video is unavailable: it may have been removed or made private."
    if re.search(r"live event|premiere|is_live|live stream", e):
        return "That's a live stream or premiere. Try again once it has finished."
    if re.search(r"unable to connect|timed out|name or service|network|proxy|ssl", e):
        return "Clipper couldn't reach the site. Check your internet connection and try again."
    msg = re.sub(r"^error:\s*(\[[^\]]+\]\s*)?(\S+:\s*)?", "", err, flags=re.I)
    return re.sub(r"\s*\(caused by.*$", "", msg)[:200]


def download(url, dest, log=print):
    """Download `url` into folder `dest`; return the MP4's path."""
    url = url.strip()
    if not is_url(url):
        raise SystemExit("That doesn't look like a link. Copy the full address, starting with https://")
    os.makedirs(dest, exist_ok=True)
    t0 = time.time()
    # Prefer H.264 ("avc1"): it plays everywhere, including QuickTime on Intel Macs, and is
    # fast to decode. YouTube's AV1/VP9 versions are only used when there's no H.264.
    fmt = (f"bv*[height<={MAX_HEIGHT}][vcodec^=avc1]+ba[ext=m4a]/"
           f"bv*[height<={MAX_HEIGHT}][ext=mp4]+ba[ext=m4a]/"
           f"bv*[height<={MAX_HEIGHT}]+ba/b[height<={MAX_HEIGHT}]/b")
    args = [
        "--no-playlist", "--no-part", "--no-mtime", "--restrict-filenames",
        "-f", fmt, "--merge-output-format", "mp4",
        "--newline", "--no-color", "--progress-template", "download:progress %(progress._percent_str)s",
        "-o", os.path.join(dest, "%(title).80s [%(id)s].%(ext)s"),
        url,
    ]
    site = re.sub(r"^https?://(www\.)?", "", url)[:60]
    log(f"Downloading the video from {site}…")
    code, tail = _yt_dlp(args, log)
    if code != 0:
        _update(log)
        code, tail = _yt_dlp(args, log)
    files = [os.path.join(dest, f) for f in os.listdir(dest)
             if f.lower().endswith((".mp4", ".mkv", ".webm", ".mov", ".m4v", ".ogv"))]
    if code != 0 or not files:
        why = next((t for t in reversed(tail) if t.startswith("ERROR")), "unknown error")
        raise SystemExit("Couldn't download that link. " + explain(why))
    path = max(files, key=os.path.getsize)
    log(f"  downloaded ✓ ({os.path.getsize(path) / 1e6:.0f} MB in {time.time() - t0:.0f}s)")
    return path
