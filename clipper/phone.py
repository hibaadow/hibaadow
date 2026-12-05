"""Phone mode: use Clipper from a phone on the same Wi-Fi, protected by a PIN.

Off by default. When it's on, the server also listens on the Wi-Fi network. Every request
that doesn't come from this Mac itself must carry a session cookie, which is only given
out after the right PIN. Wrong PINs are rate-limited.
"""
import hmac
import ipaddress
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time

from clip import CLIPPER_HOME

SETTINGS = os.path.join(CLIPPER_HOME, "settings.json")
COOKIE = "clipper_session"
_lock = threading.Lock()
_fails = {}            # ip -> [timestamps of wrong PINs]
_all_fails = []        # every wrong PIN, from anywhere
PER_IP, PER_IP_WINDOW, LOCK_SECONDS = 5, 300, 300
GLOBAL, GLOBAL_WINDOW = 20, 600


def _load():
    try:
        with open(SETTINGS) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save(s):
    os.makedirs(CLIPPER_HOME, exist_ok=True)
    tmp = SETTINGS + ".tmp"
    with open(tmp, "w") as f:
        json.dump(s, f)
    os.chmod(tmp, 0o600)
    os.replace(tmp, SETTINGS)


def enabled():
    return bool(_load().get("phone"))


def _new_pin():
    return f"{secrets.randbelow(10 ** 6):06d}"


def settings():
    s = _load()
    if not s.get("pin") or not s.get("token"):
        s.setdefault("pin", _new_pin())
        s.setdefault("token", secrets.token_urlsafe(32))
        _save(s)
    return s


def set_enabled(on):
    with _lock:
        s = settings()
        s["phone"] = bool(on)
        _save(s)


def new_pin():
    """A fresh PIN also signs every phone out."""
    with _lock:
        s = settings()
        s["pin"] = _new_pin()
        s["token"] = secrets.token_urlsafe(32)
        _save(s)
        return s["pin"]


def _addr(ip):
    a = ipaddress.ip_address(ip.split("%")[0])
    return a.ipv4_mapped if a.version == 6 and a.ipv4_mapped else a


def is_loopback(ip):
    try:
        return _addr(ip).is_loopback
    except ValueError:
        return False


def is_private(ip):
    """Only devices on the home network may connect, never the open internet."""
    try:
        a = _addr(ip)
    except ValueError:
        return False
    return a.is_private or a.is_link_local or a.is_loopback


def session_ok(cookie_header):
    token = settings()["token"]
    for part in (cookie_header or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == COOKIE and hmac.compare_digest(v.encode(), token.encode()):
            return True
    return False


def locked_for(ip):
    """Seconds this address must wait before trying another PIN (0 = may try)."""
    now = time.time()
    with _lock:
        recent = [t for t in _fails.get(ip, []) if now - t < PER_IP_WINDOW]
        _fails[ip] = recent
        _all_fails[:] = [t for t in _all_fails if now - t < GLOBAL_WINDOW]
        wait = 0
        if len(recent) >= PER_IP:
            wait = max(wait, recent[-1] + LOCK_SECONDS - now)
        if len(_all_fails) >= GLOBAL:
            wait = max(wait, _all_fails[-1] + LOCK_SECONDS - now)
        return int(wait) + 1 if wait > 0 else 0


def check_pin(ip, pin):
    """Return the session token for a right PIN, else None (and count the failure)."""
    if locked_for(ip):
        return None
    s = settings()
    if hmac.compare_digest(str(pin).strip().encode(), s["pin"].encode()):
        with _lock:
            _fails.pop(ip, None)
        return s["token"]
    with _lock:
        _fails.setdefault(ip, []).append(time.time())
        _all_fails.append(time.time())
    return None


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))      # picks the Wi-Fi interface; nothing is sent
        ip = s.getsockname()[0]
    except OSError:
        ip = None
    finally:
        s.close()
    return ip if ip and not ip.startswith("127.") else None


def local_name():
    if sys.platform == "darwin":
        try:
            r = subprocess.run(["scutil", "--get", "LocalHostName"],
                               capture_output=True, text=True, timeout=3)
            if r.returncode == 0 and r.stdout.strip():
                return r.stdout.strip() + ".local"
        except (OSError, subprocess.SubprocessError):
            pass
    name = socket.gethostname().split(".")[0]
    return f"{name}.local" if name else None


def addresses(port):
    ip, name = lan_ip(), local_name()
    return {
        "ip_url": f"http://{ip}:{port}" if ip else None,
        "name_url": f"http://{name}:{port}" if name else None,
    }


def qr_svg(text):
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(text, image_factory=qrcode.image.svg.SvgPathFillImage, box_size=10, border=2)
    return img.to_string()
