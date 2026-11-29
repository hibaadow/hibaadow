# D.B. COOPER — the unsolved 1971 hijacking. Public record (FBI case NORJAK). Viral format: hook first, punch-ins, comment question. Facts from court records and major news (checked 28 Nov 2026). Non-graphic.
# SPOKEN fixes pronunciation only (numbers, names); captions keep the original text.
import re
RAW = [
    ("hook",    "In 1971, a man hijacked a plane, got two hundred thousand dollars, and jumped out into the night. And nobody knows who he was.", {"hijacked a plane,": "*", "jumped out": "_", "nobody knows": "*"}),
    ("ticket",  "It's the night before Thanksgiving. A man in a dark suit and sunglasses buys a one-way ticket from Portland to Seattle.", {"Thanksgiving.": "_", "sunglasses": "*", "one-way ticket": "_"}),
    ("name",    "He calls himself Dan Cooper. The newspapers will call him D.B. Cooper.", {"Dan Cooper.": "*", "D.B. Cooper.": "*"}),
    ("note",    "After takeoff, he hands a flight attendant a note. It says he has a bomb.", {"a note.": "_", "a bomb.": "*"}),
    ("case",    "He opens his briefcase. Inside: red sticks and wires.", {"briefcase.": "_", "red sticks and wires.": "*"}),
    ("demands", "His demands: two hundred thousand dollars in cash, four parachutes, and a fuel truck waiting in Seattle.", {"two hundred thousand dollars": "*", "four parachutes,": "*", "fuel truck": "_"}),
    ("swap",    "In Seattle, he lets the passengers go in exchange for the money and parachutes.", {"lets the passengers go": "_", "money and parachutes.": "*"}),
    ("takeoff", "Then he orders the plane back into the sky, towards Mexico.", {"back into the sky,": "_", "Mexico.": "*"}),
    ("jump",    "Somewhere over the forests of Washington, in the freezing rain, he lowers the rear stairs, and jumps.", {"freezing rain,": "_", "rear stairs,": "_", "and jumps.": "*"}),
    ("gone",    "He's never seen again.", {"never seen again.": "*"}),
    ("hunt",    "The FBI launches one of its biggest manhunts ever. Hundreds of suspects. Decades of searching.", {"biggest manhunts": "*", "Hundreds of suspects.": "_", "Decades": "_"}),
    ("money",   "Then in 1980, an eight-year-old boy by the Columbia River digs up five thousand eight hundred dollars in rotting twenty-dollar bills. The serial numbers match the ransom.", {"eight-year-old boy": "_", "five thousand eight hundred dollars": "*", "match the ransom.": "*"}),
    ("rest",    "The rest of the money? Never found.", {"Never found.": "*"}),
    ("closed",  "In 2016, the FBI stopped actively investigating.", {"2016,": "_", "stopped": "*"}),
    ("only",    "It's still the only unsolved commercial plane hijacking in American history.", {"only unsolved": "*", "American history.": "_"}),
    ("end",     "So who was Dan Cooper? And did he survive the jump? Tell me what you think in the comments.", {"who was Dan Cooper?": "*", "survive the jump?": "*", "comments.": "_"}),
]
SAY = {"1971": "nineteen seventy-one", "1980": "nineteen eighty", "2016": "twenty sixteen", "D.B.": "D. B."}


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
