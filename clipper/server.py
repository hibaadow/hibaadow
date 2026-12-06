#!/usr/bin/env python3
"""Clipper web app: upload a video or paste a YouTube link, pick a clip length, download finished clips.

  python3 server.py            → opens http://localhost:8765 in your browser
  python3 server.py --no-open  → don't open a browser (used by auto-start)

Runs only on this computer (127.0.0.1); nothing is uploaded to the internet.
Phone mode (switched on from the page, off by default) also lets phones on the same Wi-Fi
use it, after entering a PIN.
"""
import json
import os
import re
import shutil
import socket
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
import phone  # noqa: E402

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


def progress_of(job):
    """Which step a job is on (0 get video … 3 edit clips) and how far through it, from the
    whole log, so the page stays right however long the log gets."""
    stage, pct = 0, 2
    for line in job["log"]:
        if "Step 3/3" in line:
            stage, pct = 3, 3
        elif "Step 2/3" in line:
            stage, pct = 2, 50
        elif "Step 1/3" in line:
            stage, pct = 1, 2
        m = re.search(r"(?:downloading|transcribing)… *(\d+)%", line)
        if m and stage <= 1:
            pct = int(m.group(1))
        m = re.match(r"\s*Clip (\d+)/(\d+)", line)
        if m and stage == 3:
            pct = (int(m.group(1)) - 1) / int(m.group(2)) * 100 + 3
    ready = [m.group(1) for m in (re.search(r"✓ (\S+\.mp4)$", l) for l in job["log"]) if m]
    return {"stage": stage, "pct": round(pct), "ready": ready}


def busy():
    return any(j.get("state") in ("queued", "working") for j in JOBS.values())


def restart():
    """Re-launch the server so it listens on the new address (phone mode on/off)."""
    time.sleep(0.6)
    os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), "--no-open"])


LOCAL_HOSTS = ("localhost", "127.0.0.1", "[::1]")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    # ---- who is asking -------------------------------------------------
    def ip(self):
        return self.client_address[0]

    def from_mac(self):
        """A request from this Mac's own browser (never a web page pretending to be one)."""
        if not phone.is_loopback(self.ip()):
            return False
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].lower()
        return host in LOCAL_HOSTS          # blocks DNS-rebinding tricks

    def from_phone(self):
        return (phone.enabled() and not phone.is_loopback(self.ip())
                and phone.is_private(self.ip()))

    def authorised(self):
        if self.from_mac():
            return True
        return self.from_phone() and phone.session_ok(self.headers.get("Cookie"))

    def send_page(self, name, code=200):
        body = open(os.path.join(HERE, name), "rb").read()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def redirect(self, where):
        self.send_response(303)
        self.send_header("Location", where)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def gate(self, path):
        """Return True when the request may go on; otherwise answer it here."""
        if self.authorised():
            return True
        if not (self.from_mac() or self.from_phone()):
            self.send_error(403)
        elif path in ("", "/"):
            self.redirect("/login")
        else:
            self.send_json({"error": "Enter your PIN first.", "login": True}, 401)
        return False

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
        if parts == ["login"]:
            if self.authorised():
                return self.redirect("/")
            if not self.from_phone():
                return self.send_error(403)
            return self.send_page("login.html")
        if not self.gate(u.path):
            return
        if not parts:
            self.send_page("ui.html")
        elif parts == ["api", "phone"] and self.from_mac():
            st = phone.settings()
            self.send_json({"enabled": phone.enabled(), "pin": st["pin"], "busy": busy()}
                           | phone.addresses(PORT))
        elif parts == ["api", "phone", "qr.svg"] and self.from_mac():
            url = phone.addresses(PORT)["ip_url"] or phone.addresses(PORT)["name_url"] or ""
            svg = phone.qr_svg(url)
            body = svg.encode() if isinstance(svg, str) else svg
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif parts[0] == "api" and len(parts) == 3 and parts[1] == "job":
            job = JOBS.get(parts[2])
            if not job:
                return self.send_json({"error": "not found"}, 404)
            self.send_json({k: job.get(k) for k in
                            ("id", "name", "state", "clips", "error", "note", "range")}
                           | {"log": job["log"][-12:]} | progress_of(job))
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

    def read_json(self, limit=1 << 16):
        n = int(self.headers.get("Content-Length", 0) or 0)
        if n > limit:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return {}

    def do_POST(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        # Every real request from Clipper's page carries this header. Other websites can't
        # add it without the browser asking first (and Clipper never says yes).
        if self.headers.get("X-Clipper") != "1":
            return self.send_error(403)
        if u.path == "/api/login":
            if not self.from_phone():
                return self.send_error(403)
            wait = phone.locked_for(self.ip())
            if wait:
                return self.send_json({"error": f"Too many wrong PINs. Try again in {(wait + 59) // 60} min."}, 429)
            token = phone.check_pin(self.ip(), self.read_json().get("pin", ""))
            if not token:
                return self.send_json({"error": "Wrong PIN. Check the Clipper page on your Mac."}, 401)
            body = b'{"ok": true}'
            self.send_response(200)
            self.send_header("Set-Cookie", f"{phone.COOKIE}={token}; Path=/; Max-Age=31536000; "
                                           "HttpOnly; SameSite=Strict")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if u.path == "/api/phone":
            if not self.from_mac():
                return self.send_error(403)
            body = self.read_json()
            if body.get("new_pin"):
                return self.send_json({"pin": phone.new_pin()})
            on = bool(body.get("enabled"))
            if on == phone.enabled():
                return self.send_json({"enabled": on})
            if busy():
                return self.send_json({"error": "Wait until the current video has finished."}, 409)
            phone.set_enabled(on)
            self.send_json({"enabled": on, "restarting": True})
            threading.Thread(target=restart, daemon=True).start()
            return
        if not self.gate(u.path):
            return
        if u.path == "/api/link":
            import fetch
            body = self.read_json()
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


class DualStackServer(ThreadingHTTPServer):
    address_family = socket.AF_INET6
    daemon_threads = True

    def server_bind(self):
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True


def make_server(on_wifi):
    if not on_wifi:
        return LocalServer(("127.0.0.1", PORT), Handler)
    try:
        return DualStackServer(("::", PORT), Handler)   # Wi-Fi + this Mac, IPv4 and IPv6
    except OSError:
        return LocalServer(("0.0.0.0", PORT), Handler)


def main():
    os.makedirs(UPLOADS, exist_ok=True)
    load_jobs()
    srv = make_server(phone.enabled())
    url = f"http://localhost:{PORT}"
    print(f"Clipper is running at {url}  (Ctrl+C to stop)", flush=True)
    if phone.enabled():
        a = phone.addresses(PORT)
        print(f"Phone mode is on: open {a['name_url'] or a['ip_url']} on your phone "
              f"(same Wi-Fi), PIN {phone.settings()['pin']}", flush=True)
    if "--no-open" not in sys.argv:
        import webbrowser
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
