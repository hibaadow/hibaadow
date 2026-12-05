#!/usr/bin/env python3
"""Automatically pick the most gripping moments and write a clip plan.

Runs entirely offline from transcript.json + energy.json (see transcribe.py).

How a moment is chosen:
  * the transcript is split into sentences, and each sentence is scored for
    emotionally loaded words, revelations ("the truth is…", "I found…"),
    questions/accusations, exclamations, reactions ("what?!", "no way") and
    loudness spikes (shouting, gasps, laughter)
  * every run of whole sentences that edits down to 60–90 s is a candidate.
    Candidates are ranked on density of tension, a strong opening, escalation
    (second half hotter than the first) and a big payoff near the end
  * the best non-overlapping windows win. Each gets a 1.5–3 s cold-open hook
    cut from its hottest line, plus an on-screen hook title

Usage: python3 autoplan.py WORKDIR OUT_clips.json [--clips 5]
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import EMOTION, FILLERS, KEEP_GAP, MAX_GAP, clean, is_key, tighten  # noqa: E402

REVEAL = set("""truth honestly secret secretly found admit admitted confess confessed
realize realized realised apparently actually lied lie lying caught exposed reveal revealed
truthfully swear knew""".split())
CONFRONT = set("""you why how dare stop listen excuse seriously ridiculous unbelievable
wrong fault blame shut leave""".split())
REACT = {"what", "no", "oh", "wow", "wait", "omg", "god", "seriously", "really", "whoa"}
WEAK_START = {"and", "but", "because", "or", "also", "then", "which"}

STORY_MIN, STORY_MAX = 56.0, 80.0     # story length; the hook adds ~2–3 s on top
MAX_SPAN = 150.0                       # a clip never spans more than 2.5 min of source

TITLES = {
    "confront": ["THIS GOT HEATED FAST…", "THINGS ESCALATED QUICKLY…",
                 "THE MOMENT IT ALL BLEW UP…"],
    "reveal": ["THE TRUTH FINALLY CAME OUT…", "NOBODY EXPECTED THIS ANSWER…",
               "THEN THE SECRET CAME OUT…"],
    "emotion": ["THIS PART BROKE EVERYONE…", "THE MOMENT IT GOT REAL…",
                "YOU CAN HEAR THE PAIN…"],
    "shock": ["NOBODY SAW THIS COMING…", "WAIT FOR IT…", "THE ROOM WENT SILENT…"],
    "default": ["WAIT FOR THE ENDING…", "WATCH TILL THE END…", "THIS CHANGED EVERYTHING…"],
}
SAD = {"cry", "crying", "sorry", "hurt", "love", "miss", "lost", "died", "death", "pain",
       "forgive", "scared", "afraid", "alone"}


def sentences(words):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if (nxt is None or re.search(r"[.?!]$", w["text"]) or nxt["start"] - w["end"] > 0.8
                or len(cur) >= 35):
            out.append(cur)
            cur = []
    return out


def sentence_features(ws, energy, base):
    c = [clean(w["text"]) for w in ws]
    f = {
        "emo": sum(x in EMOTION for x in c),
        "rev": sum(x in REVEAL for x in c),
        "con": sum(x in CONFRONT for x in c),
        "react": sum(x in REACT for x in c[:3]),
        "q": int(ws[-1]["text"].endswith("?")),
        "ex": int(ws[-1]["text"].endswith("!")),
        "sad": sum(x in SAD for x in c),
    }
    peak = max([energy.get(s, -70) for s in range(int(ws[0]["start"]), int(ws[-1]["end"]) + 1)])
    f["loud"] = min(3.0, max(0.0, (peak - base - 4) / 3))
    dur = max(0.3, ws[-1]["end"] - ws[0]["start"])
    f["fast"] = 1 if len(ws) / dur > 3.3 else 0
    f["score"] = (2 * f["emo"] + 2 * f["rev"] + 0.7 * f["con"] + 1.5 * f["react"]
                  + 1.5 * f["q"] + 1.2 * f["ex"] + 1.5 * f["loud"] + 0.5 * f["fast"])
    return f


def best_hook(sents, feats, words):
    """Hottest 1.2–3.2 s phrase, preferring the later (payoff) part of the clip."""
    best, n = None, len(sents)
    for k in range(min(2, n - 1), n):
        ws = sents[k]
        late = 1.0 + 0.6 * (k / max(1, n - 1))
        for a in range(len(ws)):
            if clean(ws[a]["text"]) in FILLERS or clean(ws[a]["text"]) in WEAK_START:
                continue
            for b in range(a, len(ws)):
                d = ws[b]["end"] - ws[a]["start"]
                if d > 3.2:
                    break
                if d < 1.2:
                    continue
                keys = sum(is_key(w["text"], set()) for w in ws[a:b + 1])
                punct = 1.5 if re.search(r"[.?!]$", ws[b]["text"]) else 0
                s = (feats[k]["score"] + 1.5 * keys + punct) * late
                if best is None or s > best[0]:
                    best = (s, ws[a]["start"] - 0.05, ws[b]["end"] + 0.12, k)
    if best is None:     # fall back: first 2.5 s of the highest-scoring sentence
        k = max(range(n), key=lambda i: feats[i]["score"])
        best = (0, sents[k][0]["start"], min(sents[k][-1]["end"], sents[k][0]["start"] + 2.5), k)
    return [round(best[1], 3), round(best[2], 3)]


def title_for(feats, used):
    tot = {k: sum(f[k] for f in feats) for k in ("con", "q", "rev", "sad", "emo", "loud")}
    cats = []
    if tot["con"] + tot["q"] >= 8 or tot["loud"] >= 6:
        cats.append("confront")
    if tot["rev"] >= 2:
        cats.append("reveal")
    if tot["sad"] >= 2:
        cats.append("emotion")
    if tot["emo"] >= 4:
        cats.append("shock")
    cats.append("default")
    for c in cats + list(TITLES):
        for t in TITLES[c]:
            if t not in used:
                used.add(t)
                return two_lines(t)
    return two_lines("WAIT FOR THE ENDING…")


def two_lines(t):
    """Balance a title over two lines (captions don't auto-wrap)."""
    w = t.split()
    if len(t) <= 14 or len(w) < 2:
        return t
    best = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))))
    return " ".join(w[:best]) + "\n" + " ".join(w[best:])


def slug(words, n=3):
    c = [clean(w["text"]) for w in words]
    keys = [x for x in c if x in EMOTION or x in REVEAL] + \
           [x for x, w in zip(c, words) if is_key(w["text"], set()) and not x.isdigit()]
    seen = []
    for k in keys:
        if k not in seen:
            seen.append(k)
    return "_".join(seen[:n]) or "moment"


def plan(work, n_clips=5):
    words = [w for w in json.load(open(os.path.join(work, "transcript.json")))["words"]
             if w.get("type") == "word"]
    if not words:
        raise SystemExit("No speech found in the video.")
    energy = {int(k): v for k, v in json.load(open(os.path.join(work, "energy.json"))).items()}
    vals = sorted(energy.values())
    base = vals[len(vals) // 2] if vals else -30
    sents = sentences(words)
    feats = [sentence_features(s, energy, base) for s in sents]
    # edited length of each sentence once pauses/fillers are trimmed
    tdur = []
    for s in sents:
        ivs = tighten([s[0]["start"], s[-1]["end"]], s)
        tdur.append(sum(b - a for a, b in ivs))
    gaps = []      # silence kept between consecutive sentences after trimming
    for i in range(len(sents) - 1):
        g = sents[i + 1][0]["start"] - sents[i][-1]["end"]
        gaps.append(g if g <= MAX_GAP else KEEP_GAP)

    total_speech = sum(tdur)
    lo, hi = STORY_MIN, STORY_MAX
    if total_speech < lo * 1.2:                    # short source: one clip of everything
        lo, hi = min(20.0, total_speech * 0.6), total_speech + 1

    # runs of 3+ consecutive flat sentences are "boring sections": skipped inside a clip
    flat = [f["score"] < 0.5 for f in feats]
    dull = [False] * len(sents)
    k = 0
    while k < len(sents):
        if flat[k]:
            e = k
            while e < len(sents) and flat[e]:
                e += 1
            if e - k >= 3:
                dull[k:e] = [True] * (e - k)
            k = e
        else:
            k += 1

    def candidates(strict):
        cands = []
        for i in range(len(sents)):
            if dull[i] or (strict and feats[i]["score"] < 1):   # open on something gripping
                continue
            dur, best, keep = 0.0, None, []
            for j in range(i, len(sents)):
                if sents[j][-1]["end"] - sents[i][0]["start"] > MAX_SPAN:
                    break
                if dull[j]:
                    continue
                dur += tdur[j] + ((gaps[j - 1] if keep[-1] == j - 1 else KEEP_GAP) if keep else 0)
                keep.append(j)
                if dur > hi:
                    break
                if dur < lo or (strict and feats[j]["score"] < 0.5):   # end on a beat
                    continue
                sc = [feats[x]["score"] for x in keep]
                m = len(sc)
                density = sum(sc) / dur * 60
                payoff = max(sc[int(m * 0.7):] or sc[-1:])
                opening = sum(sc[:2])
                half = m // 2 or 1
                esc = sum(sc[half:]) / max(1, m - half) - sum(sc[:half]) / half
                score = density + 0.8 * payoff + 0.4 * opening + 0.5 * max(0, esc)
                if clean(sents[i][0]["text"]) in WEAK_START:
                    score -= 3
                score += 1 if re.search(r"[.?!]$", sents[j][-1]["text"]) else -1
                if best is None or score > best[0]:
                    best = (score, i, j, dur, list(keep))
            if best:
                cands.append(best)
        return sorted(cands, key=lambda c: c[0], reverse=True)

    picked = []
    for strict in (True, False):         # relaxed pass only fills any missing clips
        for c in candidates(strict):
            if len(picked) == n_clips:
                break
            a, b = sents[c[1]][0]["start"], sents[c[2]][-1]["end"]
            if all(b + 3 < sents[p[1]][0]["start"] or a > sents[p[2]][-1]["end"] + 3
                   for p in picked):
                picked.append(c)

    clips, used = [], set()
    for k, (score, i, j, dur, keep) in enumerate(picked, 1):
        ss, ff = [sents[x] for x in keep], [feats[x] for x in keep]
        ws = [w for s in ss for w in s]
        hook = best_hook(ss, ff, ws)
        emo = []
        for w in ws:
            c = clean(w["text"])
            if (c in EMOTION or c in REVEAL) and c not in emo:
                emo.append(c)
        segs = []
        for x in keep:      # merge consecutive kept sentences into segments
            st = sents[x][0]["start"] - 0.1
            nxt = sents[x + 1][0]["start"] - 0.02 if x + 1 < len(sents) else 1e9
            en = min(sents[x][-1]["end"] + 0.3, nxt)
            if segs and segs[-1][2] == x - 1:
                segs[-1][1], segs[-1][2] = en, x
            else:
                segs.append([st, en, x])
        clips.append({
            "name": f"{k:02d}_{slug(ws)}",
            "hook_title": title_for(ff, used),
            "hook": hook,
            "segments": [[round(max(0, x), 3), round(y, 3)] for x, y, _ in segs],
            "keywords": emo[:8],
            "score": round(score, 1),
            "est_seconds": round(dur + hook[1] - hook[0], 1),
            "hook_text": " ".join(w["text"] for w in ws if hook[0] <= w["start"] and w["end"] <= hook[1]),
        })
    return clips


def main():
    work, out = sys.argv[1], sys.argv[2]
    n = int(sys.argv[sys.argv.index("--clips") + 1]) if "--clips" in sys.argv else 5
    clips = plan(work, n)
    with open(out, "w") as f:
        json.dump(clips, f, indent=2)
    for c in clips:
        print(f"  {c['name']}: {c['segments'][0][0]:.0f}s–{c['segments'][-1][1]:.0f}s "
              f"(~{c['est_seconds']:.0f}s)  hook: \"{c['hook_text']}\"")


if __name__ == "__main__":
    main()
