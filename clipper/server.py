#!/usr/bin/env python3
"""Clipper web app: upload a video or paste a YouTube link, pick a clip length, download finished clips.

  python3 server.py            → opens http://localhost:8765 in your browser
  python3 server.py --no-open  → don't open a browser (used by auto-start)

Runs only on this computer (127.0.0.1); nothing is uploaded to the internet.
"""
import json
import os
import re
import shutil
import sys
import threading
import time
import traceback
import uuid
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from clip import CLIPPER_HOME, process  # noqa: E402

PORT = int(os.environ.get("CLIPPER_PORT", "8765"))
UPLOADS = os.path.join(CLIPPER_HOME, "Uploads")
JOBS = {}
RUN_LOCK = threading.Lock()          # one video at a time keeps the Mac responsive
MAX_CLIPS = 20
DURATIONS = {"30-45": (30, 45), "45-60": (45, 60), "60-90": (60, 90), "90-120": (90, 120)}


def job_dir(jid):
    return os.path.join(UPLOADS, jid)


def save_job(job):
    with open(os.path.join(job_dir(job["id"]), "job.json"), "w") as f:
        json.dump({k: v for k, v in job.items() if k != "log"} | {"log": job["log"][-400:]}, f)


def load_jobs():
    if not os.path.isdir(UPLOADS):
        return
    for jid in os.listdir(UPLOADS):
        p = os.path.join(UPLOADS, jid, "job.json")
        if os.path.isfile(p):
            try:
                j = json.load(open(p))
                if j.get("state") in ("queued", "working"):
                    j["state"] = "failed"
                    j["error"] = "Clipper was closed while this video was processing. Upload it again."
                JOBS[jid] = j
            except Exception:
                pass


def run_job(job):
    def log(msg):
        job["log"].append(str(msg))
    with RUN_LOCK:
        job["state"] = "working"
        try:
            if job.get("url") and not job.get("source"):
                import fetch
                job["source"] = fetch.download(job["url"], os.path.join(job_dir(job["id"]), "video"), log)
                job["name"] = os.path.splitext(os.path.basename(job["source"]))[0]
                job["name"] = re.sub(r"[_ ]*\[[\w-]+\]$", "", job["name"]).replace("_", " ")
                save_job(job)
            out = os.path.join(job_dir(job["id"]), "clips")
            _, done = process(job["source"], out, job["max_clips"], False, tuple(job["range"]), log)
            plan = json.load(open(os.path.join(out, "clips.json")))
            job["clips"] = [{
                "file": os.path.basename(p),
                "title": c.get("hook_title", "").replace("\n", " "),
                "hook": c.get("hook_text", ""),
                "why": c.get("why", ""),
            } for p, c in zip(done, plan)]
            job["state"] = "done"
            if not done:
                job["note"] = ("No moment in this video was gripping enough at this length. "
                               "Try a shorter clip duration.")
        except BaseException as e:   # SystemExit included: surface every failure to the UI
            job["state"] = "failed"
            job["error"] = str(e) or e.__class__.__name__
            job["log"].append(traceback.format_exc())
        job["finished"] = time.time()
        save_job(job)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        parts = [unquote(p) for p in u.path.strip("/").split("/") if p]
        if not parts:
            body = open(os.path.join(HERE, "ui.html"), "rb").read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif parts[0] == "api" and len(parts) == 3 and parts[1] == "job":
            job = JOBS.get(parts[2])
            if not job:
                return self.send_json({"error": "not found"}, 404)
            self.send_json({k: job.get(k) for k in
                            ("id", "name", "state", "clips", "error", "note", "range")}
                           | {"log": job["log"][-12:]})
        elif parts[0] == "api" and parts[1:] == ["jobs"]:
            self.send_json(sorted(({"id": j["id"], "name": j["name"], "state": j["state"],
                                    "created": j.get("created", 0)} for j in JOBS.values()),
                                  key=lambda x: -x["created"])[:20])
        elif parts[0] == "clip" and len(parts) == 3 and parts[1] in JOBS:
            self.send_file(os.path.join(job_dir(parts[1]), "clips", os.path.basename(parts[2])),
                           "download" in parse_qs(u.query))
        elif parts[0] == "zip" and len(parts) == 2 and parts[1] in JOBS:
            job = JOBS[parts[1]]
            zp = os.path.join(job_dir(job["id"]), "clips.zip")
            if not os.path.isfile(zp):
                with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:
                    for c in job.get("clips") or []:
                        z.write(os.path.join(job_dir(job["id"]), "clips", c["file"]), c["file"])
                    txt = os.path.join(job_dir(job["id"]), "clips", "clips.txt")
                    if os.path.isfile(txt):
                        z.write(txt, "clips.txt")
            self.send_file(zp, True, f"{job['name']} clips.zip")
        else:
            self.send_error(404)

    def send_file(self, path, download, name=None):
        if not os.path.isfile(path):
            return self.send_error(404)
        size = os.path.getsize(path)
        start, end = 0, size - 1
        rng = self.headers.get("Range")
        m = re.match(r"bytes=(\d*)-(\d*)", rng or "")
        if m and (m.group(1) or m.group(2)):          # Safari needs ranges for <video>
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
            else:
                start = size - int(m.group(2))
            end = min(end, size - 1)
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        ctype = "video/mp4" if path.endswith(".mp4") else "application/zip"
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if download:
            fn = name or os.path.basename(path)
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(fn)}")
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    chunk = f.read(min(1 << 20, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def start_job(self, jid, q, name, source=None, url=None):
        rng = DURATIONS.get(q.get("duration", ["60-90"])[0], (60, 90))
        try:
            n = max(1, min(MAX_CLIPS, int(q.get("clips", ["5"])[0])))
        except ValueError:
            n = 5
        job = {"id": jid, "name": name, "source": source, "url": url, "range": list(rng),
               "max_clips": n, "state": "queued",
               "log": ["Link received. Waiting to start…" if url else "Upload complete. Waiting to start…"],
               "clips": None, "created": time.time()}
        JOBS[jid] = job
        save_job(job)
        threading.Thread(target=run_job, args=(job,), daemon=True).start()
        self.send_json({"id": jid})

    def do_POST(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/api/link":
            import fetch
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            except ValueError:
                body = {}
            url = str(body.get("url", "")).strip()
            if not fetch.is_url(url):
                return self.send_json({"error": "Paste a full link, starting with https://"}, 400)
            jid = uuid.uuid4().hex[:10]
            os.makedirs(job_dir(jid), exist_ok=True)
            return self.start_job(jid, q, "Video from link", url=url)
        if u.path != "/api/upload":
            return self.send_error(404)
        name = os.path.basename(unquote(self.headers.get("X-Filename", "video.mp4")))
        if not name.lower().endswith((".mp4", ".mov", ".m4v", ".mkv", ".webm")):
            return self.send_json({"error": "Please upload an MP4, MOV, M4V, MKV or WEBM video."}, 400)
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return self.send_json({"error": "Empty upload."}, 400)
        jid = uuid.uuid4().hex[:10]
        os.makedirs(job_dir(jid), exist_ok=True)
        src = os.path.join(job_dir(jid), re.sub(r"[^\w\-. ]+", "_", name))
        with open(src, "wb") as f:
            left = length
            while left > 0:
                chunk = self.rfile.read(min(1 << 20, left))
                if not chunk:
                    break
                f.write(chunk)
                left -= len(chunk)
        if left:
            shutil.rmtree(job_dir(jid), ignore_errors=True)
            return self.send_json({"error": "Upload was interrupted."}, 400)
        self.start_job(jid, q, os.path.splitext(name)[0], source=src)


def main():
    os.makedirs(UPLOADS, exist_ok=True)
    load_jobs()
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://localhost:{PORT}"
    print(f"Clipper is running at {url}  (Ctrl+C to stop)", flush=True)
    if "--no-open" not in sys.argv:
        import webbrowser
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
