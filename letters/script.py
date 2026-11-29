# THE LETTERS IN THE WALL, Part 1 — original cosy story for a female audience (girl voice), aesthetic, chores-friendly. Facts from court records and major news (checked 28 Nov 2026). Non-graphic.
# SPOKEN fixes pronunciation only (numbers, names); captions keep the original text.
import re
RAW = [
    ("hook",    "I found forty-three love letters hidden inside the wall of my new flat. And the last one was never sent.", {"forty-three love letters": "*", "inside the wall": "_", "never sent.": "*"}),
    ("move",    "So, I'd just moved into this tiny flat in Dublin. Old building, creaky floors, the cutest arched window.", {"tiny flat in Dublin.": "_", "arched window.": "*"}),
    ("cosy",    "First weekend, I lit a candle, put the kettle on, and decided to paint my bedroom a soft sage green.", {"lit a candle,": "_", "soft sage green.": "*"}),
    ("tap",     "But behind the wardrobe, one part of the wall sounded hollow.", {"behind the wardrobe,": "_", "sounded hollow.": "*"}),
    ("panel",   "I pressed it, and a little wooden panel just came loose.", {"wooden panel": "*"}),
    ("tin",     "Inside was an old biscuit tin, wrapped in a ribbon that used to be blue.", {"biscuit tin,": "*", "used to be blue.": "_"}),
    ("open",    "And inside the tin? Letters. Dozens of them. All tied together.", {"Letters.": "*", "Dozens of them.": "_"}),
    ("first",   "The first one was dated the fourteenth of February, 1962. It started: My dearest Rose.", {"1962.": "_", "My dearest Rose.": "*"}),
    ("signed",  "Every single letter was signed the same way: Yours, until the sea runs dry. Tom.", {"until the sea runs dry.": "*", "Tom.": "_"}),
    ("read",    "I sat on the floor with my tea and read them all. Tom wrote about the harbour, about dancing, about saving up for a ring.", {"read them all.": "_", "saving up for a ring.": "*"}),
    ("stop",    "Then, in the summer of 1963, the letters just stop.", {"summer of 1963,": "_", "just stop.": "*"}),
    ("last",    "Except one. At the very bottom of the tin there was an envelope that had never been opened, with a stamp that was never posted.", {"never been opened,": "*", "never posted.": "_"}),
    ("name",    "It was addressed to Rose, in a different handwriting. Not Tom's.", {"different handwriting.": "*", "Not Tom's.": "*"}),
    ("decide",  "So I didn't open it. Instead, I decided I was going to find Rose.", {"didn't open it.": "_", "find Rose.": "*"}),
    ("clue",    "And the only clue I had was a little bakery stamp on the back of the envelope.", {"only clue": "_", "bakery stamp": "*"}),
    ("end",     "That bakery is still open. And tomorrow morning, I'm going there. Part two soon. Would you have opened it?", {"still open.": "*", "Part two soon.": "_", "Would you have opened it?": "*"}),
]
SAY = {"1962": "nineteen sixty-two", "1963": "nineteen sixty-three"}


def mark(cap, hl):
    for k, m in hl.items():
        cap = cap.replace(k, " ".join(m + w + m for w in k.split()), 1) if k in cap else cap
    return cap


def chunks(text, hl, n=5):
    words = text.split(); out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= n or (len(cur) >= 3 and re.search(r"[.,?!\"]$", w)):
            out.append(" ".join(cur)); cur = []
    if cur: out.append(" ".join(cur))
    res = []
    for c in out:
        sp = c
        for k, v in SAY.items():
            sp = re.sub(rf"\b{re.escape(k)}\b", v, sp)
        res.append((sp, c))
    # highlights on the caption side (phrase may span chunks: mark word by word)
    words_hl = {}
    for k, m in hl.items():
        for w in k.split(): words_hl[w] = m
    res2 = []
    for sp, c in res:
        cw = [(words_hl[w] + w + words_hl[w]) if w in words_hl else w for w in c.split()]
        res2.append((sp, " ".join(cw)))
    return res2


LINES = [(sc, chunks(txt, hl)) for sc, txt, hl in RAW]
