"""Speaker-aware 9:16 reframing.

The plan for each frame of the edited clip:
  * "crop"  (default): full-screen vertical crop. It follows the active speaker,
    or frames both people when they fit in one crop. With no faces, it holds a centre crop.
  * "split": top/bottom split-screen. Used only during rapid back-and-forth
    between two *different* people who can't share one crop. The two panels
    never overlap in the source frame, so the same footage can't appear twice.

Active speaker = the tracked face whose mouth region moves most while speech
is present. Head and camera motion are cancelled using the upper face as a reference. Switching
has hysteresis, so the frame doesn't flicker. A switch to a far-away face is a hard
cut (like a human editor), and small moves ease smoothly.

Framing: the speaker's face is sized to ~20% of frame height (max 1.3x zoom).
Zoom: a subtle push-in (up to +7%) during dramatic beats, and a 4% punch-in
alternating at jump cuts, which hides the cut and keeps the eye engaged.
"""
import math
import os

import cv2
import numpy as np

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))


def _read(path, size):
    import subprocess
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", path, "-vf",
                          f"scale={size[0]}:{size[1]}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                         stdout=subprocess.PIPE)
    n = size[0] * size[1] * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(size[1], size[0], 3)
    p.wait()


def _smooth(a, k):
    if len(a) < 2 or k < 2:
        return a
    return np.convolve(np.pad(a, (k // 2, k - 1 - k // 2), mode="edge"), np.ones(k) / k, "valid")


def _runs(mask):
    out, s = [], 0
    for j in range(1, len(mask) + 1):
        if j == len(mask) or mask[j] != mask[s]:
            out.append([s, j, bool(mask[s])])
            s = j
    return out


def _clean_runs(mask, min_on, max_gap):
    """Drop short True runs and fill short False gaps between True runs."""
    mask = mask.copy()
    for s, e, v in _runs(mask):
        if not v and 0 < s and e < len(mask) and e - s < max_gap:
            mask[s:e] = True
    for s, e, v in _runs(mask):
        if v and e - s < min_on:
            mask[s:e] = False
    return mask


def analyse(path, sw, sh, fps, speech, jumps, emph, log=print):
    """speech/emph: bool arrays per edited frame; jumps: set of jump-cut frames."""
    aw = 640
    ah = int(round(sh * aw / sw / 2) * 2)
    k = sw / aw
    net = cv2.dnn.readNetFromCaffe(os.path.join(HERE, "models", "face_deploy.prototxt"),
                                   os.path.join(HERE, "models", "face_res10.caffemodel"))

    def detect(img):
        net.setInput(cv2.dnn.blobFromImage(img, 1.0, (aw, ah), (104, 177, 123)))
        res = []
        for d in sorted(net.forward()[0, 0], key=lambda d: -d[2]):   # most confident first
            if d[2] < 0.55:
                continue
            x1, y1, x2, y2 = d[3] * aw, d[4] * ah, d[5] * aw, d[6] * ah
            if x2 - x1 < 12 or y2 - y1 < 12:
                continue
            # one face often yields several overlapping boxes: keep only the best one
            dup = False
            for (rx, ry, rw, rh) in res:
                ix = max(0, min(x2, rx + rw) - max(x1, rx))
                iy = max(0, min(y2, ry + rh) - max(y1, ry))
                if ix * iy > 0.25 * min((x2 - x1) * (y2 - y1), rw * rh):
                    dup = True
                    break
            if not dup:
                res.append((x1, y1, x2 - x1, y2 - y1))
        return res

    cuts, tracks, next_id = [0], [], 0
    boxes, acts, shot_of = {}, {}, {}
    prev = prev_hist = prev_thumb = None
    i = -1
    for i, fr in enumerate(_read(path, (aw, ah))):
        gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [32, 32], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        thumb = cv2.resize(gray, (64, 36)).astype(np.int16)
        cut = False
        if prev_hist is not None and i - cuts[-1] > 5 and (
                cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA) > 0.45
                or np.abs(thumb - prev_thumb).mean() > 35):
            cuts.append(i)
            tracks, cut = [], True
        prev_hist, prev_thumb = hist, thumb

        if i % 3 == 0 or cut:
            used = set()
            for (x, y, w, h) in sorted(detect(fr), key=lambda r: -r[2]):
                cx, cy, best = x + w / 2, y + h / 2, None
                for t in tracks:
                    if t["id"] in used:
                        continue
                    tx, ty, tw, th = t["box"]
                    d = math.hypot(cx - tx - tw / 2, cy - ty - th / 2)
                    if d < 0.6 * max(w, tw) and (best is None or d < best[0]):
                        best = (d, t)
                if best:
                    t = best[1]
                    t["box"], t["last"] = (x, y, w, h), i
                else:
                    t = {"id": next_id, "box": (x, y, w, h), "last": i}
                    shot_of[next_id] = len(cuts) - 1
                    next_id += 1
                    tracks.append(t)
                used.add(t["id"])
                boxes.setdefault(t["id"], []).append((i, (x, y, w, h)))
            tracks = [t for t in tracks if i - t["last"] <= 15]

        if prev is not None and not cut:
            for t in tracks:
                if i - t["last"] > 6:
                    continue
                x, y, w, h = t["box"]

                def region(fy0, fy1):
                    x0, x1 = int(max(0, x + 0.22 * w)), int(min(aw, x + 0.78 * w))
                    y0, y1 = int(max(0, y + fy0 * h)), int(min(ah, y + fy1 * h))
                    if x1 - x0 < 3 or y1 - y0 < 3:
                        return None
                    return np.abs(gray[y0:y1, x0:x1].astype(np.int16)
                                  - prev[y0:y1, x0:x1].astype(np.int16)).mean()
                mouth, ref = region(0.62, 0.98), region(0.15, 0.50)
                if mouth is not None and ref is not None:
                    acts.setdefault(t["id"], {})[i] = max(0.0, mouth - ref)
        prev = gray

    n = i + 1
    cuts.append(n)
    speech = np.resize(np.asarray(speech, bool), n) if len(speech) else np.zeros(n, bool)
    emph = np.resize(np.asarray(emph, bool), n) if len(emph) else np.zeros(n, bool)

    crop_w = sh * 9 / 16
    # never enlarge more than ~2.6x overall: low-res sources get no extra face zoom
    zmax = float(np.clip(2.6 * sh / H, 1.0, 1.3))
    mode = ["crop"] * n
    cx = np.full(n, sw / 2.0)
    cy = np.full(n, sh / 2.0)
    has_face = np.zeros(n, bool)
    base_zoom = np.ones(n)
    faces2 = np.zeros((2, n, 3))
    hard = set(cuts)

    for si, (s, e) in enumerate(zip(cuts[:-1], cuts[1:])):
        L = e - s
        if L <= 0:
            continue
        nd = max(1, L / 3)
        ids = [t for t in boxes if shot_of[t] == si and len(boxes[t]) >= max(2, 0.25 * nd)]
        if ids:
            maxw = max(np.median([b[1][2] for b in boxes[t]]) for t in ids)
            ids = [t for t in ids if np.median([b[1][2] for b in boxes[t]]) >= 0.4 * maxw]
        if not ids:
            continue
        fr_idx = np.arange(s, e)
        P = {}
        for t in ids:
            bi = np.array([b[0] for b in boxes[t]])
            bb = np.array([b[1] for b in boxes[t]]) * k
            a = np.zeros(L)
            for f, v in acts.get(t, {}).items():
                if s <= f < e:
                    a[f - s] = v
            P[t] = {
                "cx": np.interp(fr_idx, bi, bb[:, 0] + bb[:, 2] / 2),
                "cy": np.interp(fr_idx, bi, bb[:, 1] + bb[:, 3] / 2),
                "fw": np.interp(fr_idx, bi, bb[:, 2]),
                "fh": np.interp(fr_idx, bi, bb[:, 3]),
                "act": _smooth(a, 9),
            }
        # who actually talks in this shot
        order = sorted(ids, key=lambda t: -P[t]["act"].sum())
        talkers = [t for t in order if P[t]["act"].sum() >= 0.25 * max(1e-6, P[order[0]]["act"].sum())]

        # active speaker per frame with hysteresis
        spk = np.empty(L, int)
        cur = order[0]
        cnt, last_sw, switches = 0, -999, []
        for j in range(L):
            if len(talkers) > 1 and speech[s + j]:
                best = max(talkers, key=lambda t: P[t]["act"][j])
                if best != cur and P[best]["act"][j] > P[cur]["act"][j] * 1.35 + 0.3:
                    cnt += 1
                else:
                    cnt = 0
                if cnt >= 10 and j - last_sw >= 24:
                    cur, last_sw, cnt = best, j, 0
                    switches.append(j)
            spk[j] = cur

        # we edit offline, so cut on the speaker's first word, not after the
        # detection delay (hysteresis + smoothing ≈ 0.45 s)
        lead = int(0.45 * fps)
        if switches:
            spk = np.concatenate([spk[lead:], np.full(lead, spk[-1])])[:L]
            switches = [max(0, x - lead) for x in switches]

        # two different people: do they fit one crop? would split panels overlap?
        both_fit, can_split, pair = True, False, None
        if len(talkers) >= 2:
            a_, b_ = sorted(talkers[:2], key=lambda t: np.median(P[t]["cx"]))
            pair = (a_, b_)
            lo = min(np.median(P[t]["cx"] - P[t]["fw"] / 2) for t in pair)
            hi = max(np.median(P[t]["cx"] + P[t]["fw"] / 2) for t in pair)
            both_fit = hi - lo <= crop_w * 0.85

            def panel(t):
                ch = np.clip(np.median(P[t]["fh"]) * 3.4, sh * 0.35, sh)
                cw = min(sw, ch * W / (H / 2))
                c = np.clip(np.median(P[t]["cx"]), cw / 2, sw - cw / 2)
                return c - cw / 2, c + cw / 2
            pa, pb = panel(a_), panel(b_)
            can_split = not both_fit and pa[1] <= pb[0]      # panels strictly disjoint

        split = np.zeros(L, bool)
        if can_split and len(switches) >= 3:
            sw_arr = np.array(switches)
            for j in range(L):     # sustained rapid exchange: ≥3 speaker changes within ±3 s
                split[j] = np.sum(np.abs(sw_arr - j) <= 3.0 * fps) >= 3
            split = _clean_runs(split, min_on=int(2.0 * fps), max_gap=int(1.0 * fps))

        # crop target per frame
        tx = np.empty(L)
        ty = np.empty(L)
        for j in range(L):
            if pair and both_fit:
                tx[j] = (P[pair[0]]["cx"][j] + P[pair[1]]["cx"][j]) / 2
                ty[j] = min(P[pair[0]]["cy"][j], P[pair[1]]["cy"][j])
            else:
                tx[j], ty[j] = P[spk[j]]["cx"][j], P[spk[j]]["cy"][j]
        # how tight to frame: the speaker's face ≈ 20% of frame height (max 1.3x,
        # so upscaling stays sharp). When framing two people, keep both in.
        tz = np.empty(L)
        for j in range(L):
            if pair and both_fit:
                fh = max(P[pair[0]]["fh"][j], P[pair[1]]["fh"][j])
                span = (max(P[t]["cx"][j] + P[t]["fw"][j] for t in pair)
                        - min(P[t]["cx"][j] - P[t]["fw"][j] for t in pair))
                tz[j] = min(np.clip(0.20 * sh / fh, 1.0, zmax), max(1.0, crop_w / max(span, 1)))
            else:
                tz[j] = np.clip(0.20 * sh / P[spk[j]]["fh"][j], 1.0, zmax)
        # virtual camera: hard cut for big jumps, eased deadzone otherwise
        curx, cury, curz = tx[0], ty[0], tz[0]
        for j in range(L):
            if abs(tx[j] - curx) > crop_w * 0.4:
                curx, cury, curz = tx[j], ty[j], tz[j]
                hard.add(s + j)
            elif abs(tx[j] - curx) > crop_w * 0.05:
                curx += 0.1 * (tx[j] - curx)
            cury += 0.1 * (ty[j] - cury)
            curz += 0.05 * (tz[j] - curz)
            base_zoom[s + j] = curz
            cx[s + j], cy[s + j] = curx, cury
            has_face[s + j] = True
            if split[j]:
                mode[s + j] = "split"
                for side, t in enumerate(pair):
                    faces2[side, s + j] = (P[t]["cx"][j], P[t]["cy"][j], np.median(P[t]["fh"]))
        # smooth split panel motion
        for side in (0, 1):
            for c in (0, 1):
                v = faces2[side, s:e, c]
                for j in range(1, L):
                    if v[j] and v[j - 1]:
                        v[j] = v[j - 1] + 0.12 * (v[j] - v[j - 1])

    # zoom: alternating punch-in at jump cuts + slow push-in on dramatic beats
    zoom = np.ones(n)
    punch, ez = False, 0.0
    jumps = set(jumps)
    last_jump = -999
    for i in range(n):
        if i in hard:
            punch, ez = False, 0.0
        elif i in jumps and i - last_jump >= int(0.6 * fps):
            punch = not punch
            last_jump = i
        ez += ((0.07 - ez) * 0.02) if emph[i] else ((0.0 - ez) * 0.08)
        zoom[i] = base_zoom[i] * (1.0 + (0.04 if punch else 0.0) + ez)
    stats = {"shots": len(cuts) - 1, "split": mode.count("split"), "frames": n}
    return {"mode": mode, "cx": cx, "cy": cy, "zoom": zoom, "face": has_face,
            "faces2": faces2, "stats": stats}


def crop_frame(fr, cx, cy, zoom, has_face, sw, sh):
    ch = sh / zoom
    cw = ch * 9 / 16
    if cw > sw:                      # source narrower than 9:16: use full width
        cw = sw / zoom
        ch = min(sh, cw * 16 / 9)
    x0 = int(np.clip(cx - cw / 2, 0, sw - cw))
    y0 = int(np.clip(cy - ch * 0.40, 0, sh - ch)) if has_face else int((sh - ch) / 2)
    img = fr[y0:y0 + int(ch), x0:x0 + int(cw)]
    return cv2.resize(img, (W, H), interpolation=cv2.INTER_LANCZOS4)


def split_frame(fr, faces, sw, sh):
    out = np.empty((H, W, 3), np.uint8)
    for k, (cx, cy, fh) in enumerate(faces):
        ch = int(np.clip(fh * 3.4, sh * 0.35, sh))
        cw = int(min(sw, ch * W / (H / 2)))
        ch = int(cw * (H / 2) / W)
        x0 = int(np.clip(cx - cw / 2, 0, sw - cw))
        y0 = int(np.clip(cy - ch * 0.55, 0, sh - ch))   # face sits a little low: clears the title
        out[k * H // 2:(k + 1) * H // 2] = cv2.resize(fr[y0:y0 + ch, x0:x0 + cw], (W, H // 2),
                                                     interpolation=cv2.INTER_LANCZOS4)
    out[H // 2 - 3:H // 2 + 3] = 0
    return out


def frame_at(fr, plan, j, sw, sh):
    if plan["mode"][j] == "split":
        return split_frame(fr, plan["faces2"][:, j], sw, sh)
    return crop_frame(fr, plan["cx"][j], plan["cy"][j], plan["zoom"][j], plan["face"][j], sw, sh)
