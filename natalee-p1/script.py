# NATALEE PART 1 (viral cut) — shock-first hook, ~55 s, cliffhanger + comment question. Facts from court records and major news (checked 28 Nov 2026). Non-graphic.
# SPOKEN fixes pronunciation only (numbers, names); captions keep the original text.
import re
RAW = [
    ("hookx",   "This man asked a grieving mother for two hundred and fifty thousand dollars, to tell her where her daughter was.", {"grieving mother": "_", "two hundred and fifty thousand dollars,": "*", "her daughter": "_"}),
    ("flash",   "And to understand why she said yes, you need to know how her daughter disappeared.", {"said yes,": "*", "disappeared.": "_"}),
    ("who",     "May 2005. Natalee Holloway, eighteen, is in Aruba on her graduation trip.", {"May 2005.": "_", "Natalee Holloway,": "*", "Aruba": "_"}),
    ("night",   "On her last night, she leaves a nightclub and gets into a car with three young men.", {"last night,": "_", "three young men.": "*"}),
    ("flight",  "The next morning, she misses her flight home. Her bags and passport are still in her room.", {"misses her flight": "*", "passport": "_"}),
    ("joran",   "One of those men is Joran van der Sloot. He's seventeen.", {"Joran van der Sloot.": "*", "seventeen.": "_"}),
    ("story",   "His story keeps changing.", {"keeps changing.": "*"}),
    ("arrests", "He's arrested, and released. Twice.", {"arrested,": "*", "released.": "_", "Twice.": "*"}),
    ("search",  "For five years, her mother Beth never stops searching.", {"five years,": "_", "Beth": "*", "never stops searching.": "_"}),
    ("extort",  "Then, in 2010, Joran reaches out. For two hundred and fifty thousand dollars, he'll tell her where Natalee is.", {"2010,": "_", "Joran reaches out.": "*", "where Natalee is.": "*"}),
    ("agree",   "She agrees. But she's not alone, because the FBI is listening.", {"She agrees.": "*", "not alone,": "_", "FBI is listening.": "*"}),
    ("cliff",   "What he did next shocked everyone. Part 2 tomorrow. Would you have paid? Tell me in the comments.", {"shocked everyone.": "*", "Part 2 tomorrow.": "_", "Would you have paid?": "*"}),
]
SAY = {"Natalee": "Natalie", "2005": "two thousand and five", "2010": "twenty ten", "2012": "twenty twelve", "2023": "twenty twenty-three", "2026": "twenty twenty-six", "Joran": "Yoran", "Sloot": "Sloat", "Carlos'n": "Carlos and", "30th": "thirtieth"}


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
