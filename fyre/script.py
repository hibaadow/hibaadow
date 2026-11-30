# FYRE FESTIVAL (hyped/chaotic read). Settled public record: guilty plea 2018, 6 years; brand sold 2025. Real people: Sofia's memoir claims are framed as her account; Alex's side noted. Checked 29 Nov 2026 (Variety, TMZ, Yahoo). Facts from court records and major news (checked 28 Nov 2026). Non-graphic.
# SPOKEN fixes pronunciation only (numbers, names); captions keep the original text.
import re
RAW = [
    ("hook",    "Okay WAIT. Imagine paying thousands of dollars for a luxury festival, and getting a cheese sandwich. GIRL!", {"WAIT.": "*", "luxury festival,": "_", "cheese sandwich.": "*", "GIRL!": "*"}),
    ("promo",   "2017. A guy called Billy McFarland launches Fyre Festival. Private island in the Bahamas. Supermodels on yachts. The most famous promo video ever.", {"Fyre Festival.": "*", "Bahamas.": "_", "Supermodels on yachts.": "*"}),
    ("tickets", "Tickets cost from hundreds to thousands of dollars. Luxury villas! Gourmet food! Huge headliners! People went crazy.", {"thousands of dollars.": "*", "Luxury villas!": "_", "People went crazy.": "*"}),
    ("problem", "But behind the scenes? Bestie. There was no plan. Like, at all.", {"behind the scenes?": "_", "Bestie.": "*", "no plan.": "*"}),
    ("arrive",  "So the guests land, they get off the plane, and the luxury villas are disaster relief tents.", {"land,": "_", "disaster relief tents.": "*"}),
    ("tents",   "Tents! Wet mattresses! In the rain!", {"Tents!": "*", "Wet mattresses!": "_", "In the rain!": "*"}),
    ("sandwich","And the gourmet food? Two slices of bread, a slice of cheese, and a sad little salad in a foam box. Bitch, I can't.", {"gourmet food?": "_", "slice of cheese,": "*", "foam box.": "_", "Bitch, I can't.": "*"}),
    ("luggage", "The luggage gets dumped out of a shipping container in the dark. People are running around with flashlights trying to find their bags.", {"shipping container": "*", "in the dark.": "_", "flashlights": "*"}),
    ("music",   "And the music? The headline band had already pulled out. There's no festival.", {"already pulled out.": "*", "no festival.": "*"}),
    ("cancel",  "The festival gets cancelled. On the first day.", {"cancelled.": "*", "first day.": "_"}),
    ("stranded","Now everyone's trying to get off the island, and they're stuck at the airport for hours. Like, what?", {"get off the island,": "_", "stuck at the airport": "*", "Like, what?": "*"}),
    ("guilty",  "And Billy? In 2018 he pleaded guilty to wire fraud, and got six years in prison.", {"pleaded guilty": "*", "wire fraud,": "_", "six years": "*"}),
    ("again",   "He got out early in 2022. And then, girl, he tried to do it again. Fyre Festival two.", {"got out early": "_", "girl,": "*", "do it again.": "*"}),
    ("ebay",    "It didn't happen. So in 2025, he put the whole Fyre brand up for sale. On eBay.", {"didn't happen.": "_", "up for sale.": "*", "On eBay.": "*"}),
    ("end",     "Would you have bought a ticket? Be honest. Tell me in the comments, and follow for more chaos.", {"bought a ticket?": "*", "Be honest.": "_", "more chaos.": "*"}),
]
SAY = {"2017.": "twenty seventeen.", "2018": "twenty eighteen", "2022.": "twenty twenty-two.", "2025,": "twenty twenty-five,", "Fyre": "Fire", "eBay.": "ee-bay."}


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
