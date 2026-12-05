#!/usr/bin/env python3
"""Pick the most gripping *stories* in a transcript and write a clip plan.

Rules this follows:
  * every clip is ONE continuous stretch of the source. Sentences are never
    reordered or stitched together from different places, so the original
    context is preserved. Inside the stretch, only pauses and "um/uh" are trimmed.
  * the stretch starts at the beginning of a thought (never on an answer whose
    question was cut off) and ends on a completed beat
  * a stretch is judged as a story, not by its keywords:
      - opening: does an early line grab you (question, accusation, reveal)?
      - escalation: does tension rise through the clip?
      - payoff: is there a big moment in the final 40%?
      - exchange: real back-and-forth (question → answer, reactions)?
      - delivery: loudness spikes and fast speech (shouting, arguing, laughing)
      - boring stretches (3+ flat sentences in a row) are penalised hard
    Emotional keywords count, but are capped per sentence, so a keyword-stuffed
    monologue can't win on vocabulary alone.
  * quality bar: clips must clear an absolute tension level AND be close to the
    best moment in the video. If only 2 moments are good, you get 2 clips.
  * optional: if Ollama (a free, local AI) is running, it re-ranks the shortlist
    as a story editor would, and writes a faithful hook title (see llm.py)

Usage: python3 autoplan.py WORKDIR OUT_clips.json [--clips 5] [--min 60 --max 90]
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import EMOTION, FILLERS, KEEP_GAP, MAX_GAP, clean, is_key, tighten  # noqa: E402

REVEAL = set("""truth honestly secret secretly found admit admitted confess confessed
realize realized realised apparently lied lie lying caught exposed reveal revealed
truthfully swear knew pregnant""".split())
NARRATIVE = ["and then", "that's when", "turns out", "found out", "all of a sudden",
             "suddenly", "the next day", "i said", "he said", "she said", "they said", "told me",
             "i asked", "she asked", "he asked", "i realized", "out of nowhere", "guess what",
             "you know what", "the moment", "until", "finally"]
OPENERS = ["have to tell you", "let me tell you", "can't believe", "cannot believe",
           "won't believe", "listen to this", "guess what", "something happened",
           "you know what happened", "the craziest thing", "never told anyone", "i need to tell you"]
CONFRONT_WORDS = set("""ridiculous unbelievable liar lying blame fault disgusting
pathetic selfish""".split())
CONFRONT_PHRASES = ["how dare", "shut up", "excuse me", "are you serious", "you lied", "stop it",
                    "listen to me", "get out", "don't you dare", "what is wrong with you",
                    "what's wrong with you", "you never", "you always", "leave me alone"]
REACT = {"what", "no", "oh", "wow", "wait", "omg", "god", "seriously", "really", "whoa", "huh"}
WEAK_START = {"and", "but", "because", "or", "also", "then", "which", "so"}

MIN_DENSITY = 3.0        # absolute floor of tension points per minute
RELATIVE_BAR = 0.5       # …and at least this fraction of the best clip's score
MAX_STORY_SPAN = 150.0   # safety cap on source length of one clip (s)

TITLES = {
    "confront": ["THIS GOT HEATED FAST…", "THINGS ESCALATED QUICKLY…", "THE MOMENT IT ALL BLEW UP…"],
    "reveal": ["THE TRUTH FINALLY CAME OUT…", "NOBODY EXPECTED THIS ANSWER…", "THEN THE SECRET CAME OUT…"],
    "emotion": ["THE MOMENT IT GOT REAL…", "THIS PART HITS HARD…", "YOU CAN HEAR THE PAIN…"],
    "story": ["WAIT FOR THE TWIST…", "THIS STORY TAKES A TURN…", "YOU WON'T SEE THE ENDING COMING…"],
    "crowd": ["WAIT FOR THE ROOM'S REACTION…", "NOBODY EXPECTED THIS RESPONSE…",
              "THE WHOLE ROOM REACTED…"],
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


EVENT_WORDS = {"laughter", "laughs", "laughing", "applause", "cheering", "cheers", "clapping",
               "gasps", "gasp", "booing", "crowd", "audience"}


def is_event(text):
    """Whisper tags audience sounds like 'LAUGHTER', '(applause)' or '[Laughter]'."""
    t = text.strip()
    if re.fullmatch(r"[\[(].*[\])]", t):
        return True
    c = clean(t)
    return c in EVENT_WORDS and (t.isupper() or t[:1] in "[(")


_vader = None


def intensity(text):
    """Emotional intensity 0..1 from VADER (free, offline). 0 if not installed."""
    global _vader
    try:
        if _vader is None:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
            _vader = SentimentIntensityAnalyzer()
        return abs(_vader.polarity_scores(text)["compound"])
    except Exception:
        return 0.0


def sentence_features(ws, energy, base):
    c = [clean(w["text"]) for w in ws]
    low = " " + " ".join(c) + " "
    f = {
        "emo": min(2, sum(x in EMOTION for x in c)),
        "rev": min(2, sum(x in REVEAL for x in c)),
        "con": min(2, sum(x in CONFRONT_WORDS for x in c)
                   + sum(f" {m} " in low for m in CONFRONT_PHRASES)),
        "narr": min(2, sum(f" {m} " in low for m in NARRATIVE)),
        "react": int(any(x in REACT for x in c[:2])),
        "open": int(any(f" {m} " in low for m in OPENERS)),
        "q": int(ws[-1]["text"].endswith("?")),
        "ex": int(ws[-1]["text"].endswith("!")),
        "sad": sum(x in SAD for x in c),
        "event": int(any(is_event(w["text"]) for w in ws)),
        "feel": max(0.0, intensity(" ".join(w["text"] for w in ws)) - 0.3),
        "crowd": 0.0,
    }
    span = range(int(ws[0]["start"]), int(ws[-1]["end"]) + 1)
    peak = max(energy.get(s, -70) for s in span)
    f["loud"] = min(3.0, max(0.0, (peak - base - 4) / 3))
    dur = max(0.3, ws[-1]["end"] - ws[0]["start"])
    f["fast"] = 1 if len(ws) / dur > 3.3 else 0
    f["score"] = (1.2 * f["emo"] + 1.8 * f["rev"] + 1.0 * f["con"] + 1.0 * f["narr"]
                  + 1.4 * f["react"] + 1.2 * f["q"] + 1.0 * f["ex"]
                  + 1.8 * f["loud"] + 0.4 * f["fast"] + 2.0 * f["open"]
                  + 4.0 * f["feel"] + 2.0 * f["event"])
    return f


def add_audience_reactions(sents, feats, energy, base):
    """Laughter/applause right after a line means that line landed: a payoff.
    Uses Whisper's event tags plus loud stretches with no speech in them."""
    spoken = set()
    for s in sents:
        for w in s:
            if not is_event(w["text"]):
                spoken.update(range(int(w["start"]), int(w["end"]) + 1))
    crowd = {t for t, v in energy.items() if v > base + 6 and t not in spoken}
    for k, s in enumerate(sents):
        end = s[-1]["end"]
        nxt_event = any(feats[x]["event"] and sents[x][0]["start"] - end < 3.0
                        for x in range(k + 1, min(k + 4, len(sents))))
        loud_after = sum(1 for t in range(int(end), int(end) + 4) if t in crowd)
        if not feats[k]["event"] and (nxt_event or loud_after >= 2):
            feats[k]["crowd"] = 1.0
            feats[k]["score"] += 3.5


def best_hook(sents, feats):
    """Hottest 1.2–3.2 s phrase from the later part of the clip. It's a flash-forward:
    it plays again, in context, when the story reaches it."""
    best, n = None, len(sents)
    for k in range(min(2, n - 1), n):
        ws = sents[k]
        late = 1.0 + 0.6 * (k / max(1, n - 1))
        for a in range(len(ws)):
            if (clean(ws[a]["text"]) in FILLERS or clean(ws[a]["text"]) in WEAK_START
                    or is_event(ws[a]["text"])):
                continue
            for b in range(a, len(ws)):
                if is_event(ws[b]["text"]):
                    break
                d = ws[b]["end"] - ws[a]["start"]
                if d > 3.2:
                    break
                if d < 1.2:
                    continue
                keys = sum(is_key(w["text"], set()) for w in ws[a:b + 1])
                whole = 2.0 if (a == 0 or re.search(r"[.?!,]$", ws[a - 1]["text"])) else 0
                punct = 1.5 if re.search(r"[.?!]$", ws[b]["text"]) else 0
                s = (feats[k]["score"] + 1.0 * keys + punct + whole) * late
                if best is None or s > best[0]:
                    best = (s, ws[a]["start"] - 0.05, ws[b]["end"] + 0.12)
    if best is None:
        k = max(range(n), key=lambda i: feats[i]["score"])
        best = (0, sents[k][0]["start"], min(sents[k][-1]["end"], sents[k][0]["start"] + 2.5))
    return [round(best[1], 3), round(best[2], 3)]


def two_lines(t):
    w = t.split()
    if len(t) <= 14 or len(w) < 2:
        return t
    best = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))))
    return " ".join(w[:best]) + "\n" + " ".join(w[best:])


def title_for(feats, used):
    tot = {k: sum(f[k] for f in feats) for k in ("con", "q", "rev", "sad", "narr", "loud", "crowd")}
    cats = ["crowd"] if tot["crowd"] else []
    if tot["rev"] >= 2:
        cats.append("reveal")
    if tot["narr"] >= 3:
        cats.append("story")
    if tot["con"] + tot["q"] >= 6 or tot["loud"] >= 6:
        cats.append("confront")
    if tot["sad"] >= 2:
        cats.append("emotion")
    cats.append("default")
    for c in cats + list(TITLES):
        for t in TITLES[c]:
            if t not in used:
                used.add(t)
                return two_lines(t)
    return two_lines("WAIT FOR THE ENDING…")


def slug(words, n=3):
    c = [clean(w["text"]) for w in words]
    keys = [x for x in c if x in EMOTION or x in REVEAL] + \
           [x for x, w in zip(c, words) if is_key(w["text"], set()) and not x.isdigit()]
    seen = []
    for k in keys:
        if k not in seen:
            seen.append(k)
    return "_".join(seen[:n]) or "moment"


def plan(work, n_clips=5, dur_range=(60, 90), log=print, use_llm=True):
    words = [w for w in json.load(open(os.path.join(work, "transcript.json")))["words"]
             if w.get("type") == "word"]
    if not words:
        raise SystemExit("No speech found in the video.")
    energy = {int(k): v for k, v in json.load(open(os.path.join(work, "energy.json"))).items()}
    vals = sorted(energy.values())
    base = vals[len(vals) // 2] if vals else -30
    sents = sentences(words)
    feats = [sentence_features(s, energy, base) for s in sents]
    add_audience_reactions(sents, feats, energy, base)
    for k in range(len(sents) - 1):   # a question met with a charged answer = real exchange
        if (feats[k]["q"] and sents[k + 1][0]["start"] - sents[k][-1]["end"] < 1.5
                and feats[k + 1]["score"] >= 1.5):
            feats[k]["score"] += 0.8
            feats[k + 1]["score"] += 0.8
    flat = [f["score"] < 1.5 for f in feats]      # small talk, filler, "yes", "okay"

    tdur = [sum(b - a for a, b in tighten([s[0]["start"], s[-1]["end"]], s)) for s in sents]
    gap_after = [sents[k + 1][0]["start"] - sents[k][-1]["end"] for k in range(len(sents) - 1)] + [9.9]
    kept_gap = [g if g <= MAX_GAP else KEEP_GAP for g in gap_after]

    # story length budget: total = hook (~2.5 s) + story, plus ~3% padding from cuts
    lo = (dur_range[0] - 3.5) / 1.03
    hi = (dur_range[1] - 4.5) / 1.03

    cands = []
    for i in range(len(sents)):
        if flat[i]:                      # never open on small talk
            continue
        # only start at a real sentence boundary (never mid-sentence)
        if i and not re.search(r"[.?!]$", sents[i - 1][-1]["text"]) and gap_after[i - 1] < 0.6:
            continue
        prev_gap = gap_after[i - 1] if i else 9.9
        # a story that begins right after a lull (flat talk) is a natural cold open
        natural_start = prev_gap >= 0.6 or (i >= 2 and flat[i - 1] and flat[i - 2])
        # starting on an answer whose question is cut off loses context
        orphan_answer = i > 0 and sents[i - 1][-1]["text"].endswith("?") and prev_gap < 1.5
        dur, best = 0.0, None
        for j in range(i, len(sents)):
            dur += tdur[j] + (kept_gap[j - 1] if j > i else 0)
            if dur > hi or sents[j][-1]["end"] - sents[i][0]["start"] > MAX_STORY_SPAN:
                break
            if dur < lo:
                continue
            sc = [f["score"] for f in feats[i:j + 1]]
            m = len(sc)
            density = sum(sc) / dur * 60
            # tension per minute, softened so a complete story isn't beaten by
            # a shorter, denser window that leaves out its setup or payoff
            tension = sum(sc) * 60 / (dur * lo) ** 0.5
            opening = max(sc[:3])
            payoff = max(sc[int(m * 0.6):] or sc[-1:])
            half = m // 2 or 1
            esc = sum(sc[half:]) / max(1, m - half) - sum(sc[:half]) / half
            runs, r = 0, 0
            for fl in flat[i:j + 1]:
                r = r + 1 if fl else 0
                runs += r == 3
            # low-tension sentences before the story gets going / after it's over
            lead = next((x for x, v in enumerate(sc) if v >= 2), m)
            tail = next((x for x, v in enumerate(reversed(sc)) if v >= 2), m)
            lead_s = sum(tdur[i:i + lead])
            tail_s = sum(tdur[j - tail + 1:j + 1]) if tail else 0
            if tail_s > max(12, 0.15 * dur):   # trails off after the payoff: not a clean ending
                continue
            # the story is complete when small talk resumes right after it
            complete = j + 2 >= len(sents) or (flat[j + 1] and flat[j + 2])
            natural_end = bool(re.search(r"[.?!]$", sents[j][-1]["text"])) and gap_after[j] >= 0.5
            score = (tension + 0.6 * opening + 0.8 * payoff + 0.6 * max(0, esc)
                     - 2.5 * runs - 0.1 * lead_s - 0.1 * max(0, tail_s - 6)
                     + (1.5 if natural_end else -1.5) + (2.5 if complete else 0)
                     + (1.0 if natural_start else 0) - (3 if orphan_answer else 0)
                     - (3 if clean(sents[i][0]["text"]) in WEAK_START else 0))
            if best is None or score > best["score"]:
                best = {"score": score, "i": i, "j": j, "dur": dur, "density": density}
        if best:
            cands.append(best)
    cands.sort(key=lambda c: -c["score"])

    # shortlist of non-overlapping candidates
    short = []
    for c in cands:
        a, b = sents[c["i"]][0]["start"], sents[c["j"]][-1]["end"]
        if all(b + 2 < sents[p["i"]][0]["start"] or a > sents[p["j"]][-1]["end"] + 2 for p in short):
            short.append(c)
        if len(short) >= max(n_clips * 2, 8):
            break
    if not short:
        log("  No stretch of the right length was found. Try a shorter clip duration.")
        return []

    if use_llm:
        try:
            import llm
            if llm.available():
                log(f"  Local AI ({llm.model()}) is reviewing {len(short)} candidates…")
                for c in short:
                    text = " ".join(w["text"] for s in sents[c["i"]:c["j"] + 1] for w in s)
                    r = llm.review(text)
                    if r:
                        c["llm"] = r
                        c["score"] = r["score"] * 4 + c["score"] * 0.3   # AI rating dominates
        except Exception as e:  # never let the optional AI break the pipeline
            log(f"  (local AI skipped: {e})")

    short.sort(key=lambda c: -c["score"])
    top = short[0]["score"]
    # a clip must clearly stand out from this video's typical tension
    video_density = sum(f["score"] for f in feats) / max(1.0, sum(tdur)) * 60
    bar = max(MIN_DENSITY, 1.3 * video_density)
    picked = []
    for c in short:
        ok = c["density"] >= bar and c["score"] >= RELATIVE_BAR * top
        if "llm" in c:
            ok = ok and c["llm"]["score"] >= 6 and c["llm"].get("standalone", True)
        if ok and len(picked) < n_clips:
            picked.append(c)
    if len(picked) < n_clips:
        log(f"  Only {len(picked)} moment(s) were strong enough. Skipping weaker ones "
            f"rather than making boring clips.")

    clips, used = [], set()
    for k, c in enumerate(picked, 1):
        ss, ff = sents[c["i"]:c["j"] + 1], feats[c["i"]:c["j"] + 1]
        ws = [w for s in ss for w in s]
        hook = best_hook(ss, ff)
        sc = sorted(f["score"] for f in ff)
        thr = max(3.0, sc[int(len(sc) * 0.7)])
        emphasis = [[s[0]["start"], s[-1]["end"]] for s, f in zip(ss, ff) if f["score"] >= thr]
        kw = []
        for w in ws:
            x = clean(w["text"])
            if (x in EMOTION or x in REVEAL) and x not in kw:
                kw.append(x)
        title = c.get("llm", {}).get("title") or title_for(ff, used)
        nxt_start = sents[c["j"] + 1][0]["start"] - 0.02 if c["j"] + 1 < len(sents) else 1e9
        clips.append({
            "name": f"{k:02d}_{slug(ws)}",
            "hook_title": title if "\n" in title else two_lines(title.upper()),
            "hook": hook,
            "segments": [[round(max(0, ss[0][0]["start"] - 0.1), 3),
                          round(min(ss[-1][-1]["end"] + 0.3, nxt_start), 3)]],
            "emphasis": [[round(a, 3), round(b, 3)] for a, b in emphasis],
            "keywords": kw[:8],
            "score": round(c["score"], 1),
            "est_seconds": round(c["dur"] * 1.03 + hook[1] - hook[0] + 0.5, 1),
            "hook_text": " ".join(w["text"] for w in ws if hook[0] <= w["start"] and w["end"] <= hook[1]
                                  and not is_event(w["text"])),
            "why": c.get("llm", {}).get("reason", ""),
        })
    return clips


def main():
    work, out = sys.argv[1], sys.argv[2]

    def arg(k, d):
        return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    clips = plan(work, arg("--clips", 5), (arg("--min", 60), arg("--max", 90)))
    with open(out, "w") as f:
        json.dump(clips, f, indent=2)
    for c in clips:
        print(f"  {c['name']}: {c['segments'][0][0]:.0f}s–{c['segments'][0][1]:.0f}s "
              f"(~{c['est_seconds']:.0f}s)  hook: \"{c['hook_text']}\"")


if __name__ == "__main__":
    main()
