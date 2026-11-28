# NATALEE — the Natalee Holloway case. Facts from court records and major news (checked 28 Nov 2026). Non-graphic.
# SPOKEN fixes pronunciation only (numbers, names); captions keep the original text.
import re
RAW = [
    ("hook",    "In 2005, an eighteen-year-old girl went on a graduation trip to Aruba, and never came home.", {"2005,": "_", "graduation trip": "_", "never came home.": "*"}),
    ("who",     "Her name was Natalee Holloway, from Mountain Brook, Alabama. She'd just finished high school and was heading to college.", {"Natalee Holloway,": "*", "Alabama.": "_", "heading to college.": "_"}),
    ("trip",    "She flew to Aruba with over a hundred classmates for a five-day celebration.", {"Aruba": "_", "over a hundred classmates": "*"}),
    ("night",   "On her last night, May 30th, she left a nightclub called Carlos'n Charlie's and got into a car with three young men.", {"May 30th,": "_", "Carlos'n Charlie's": "_", "three young men.": "*"}),
    ("flight",  "The next morning, she didn't show up for her flight home. Her packed bags and passport were still in her hotel room.", {"didn't show up": "*", "passport": "_", "hotel room.": "_"}),
    ("joran",   "One of the young men was Joran van der Sloot, a seventeen-year-old Dutch student living on the island.", {"Joran van der Sloot,": "*", "seventeen-year-old": "_"}),
    ("story",   "He told police he'd left her on the beach, and then his story kept changing.", {"on the beach,": "_", "kept changing.": "*"}),
    ("arrests", "He was arrested more than once, but every time, he was released for lack of evidence.", {"arrested": "*", "released": "_", "lack of evidence.": "*"}),
    ("search",  "Volunteers and divers searched the island and the sea for months. Her mother, Beth, never stopped looking.", {"searched": "_", "Beth,": "*", "never stopped looking.": "_"}),
    ("extort",  "Then, in 2010, Joran contacted Beth and offered to reveal where Natalee was, for two hundred and fifty thousand dollars.", {"2010,": "_", "where Natalee was,": "*", "two hundred and fifty thousand dollars.": "*"}),
    ("sting",   "It was an FBI sting. He took twenty-five thousand dollars, and the location he gave turned out to be false.", {"FBI sting.": "*", "twenty-five thousand dollars,": "_", "false.": "*"}),
    ("lima",    "Weeks later, exactly five years to the day after Natalee disappeared, he killed a young woman named Stephany Flores in Peru.", {"five years to the day": "*", "Stephany Flores": "_", "Peru.": "_"}),
    ("peru",    "He was convicted of her murder and sentenced to twenty-eight years in prison.", {"convicted": "*", "twenty-eight years": "_"}),
    ("dead",    "In 2012, Natalee was declared legally dead.", {"legally dead.": "*"}),
    ("extradite", "Then in 2023, Joran was sent to Alabama to face charges for trying to extort Natalee's mother.", {"2023,": "_", "Alabama": "_", "extort": "*"}),
    ("confess", "And as part of a plea deal, he finally confessed. He admitted he killed Natalee on the beach that night, and put her body in the sea.", {"finally confessed.": "*", "killed Natalee": "*", "in the sea.": "_"}),
    ("sentence", "He got twenty years for the extortion, to be served alongside his sentence in Peru.", {"twenty years": "*", "Peru.": "_"}),
    ("never",   "But Natalee's remains have never been found, and he's never been charged with her murder.", {"never been found,": "*", "never been charged": "*"}),
    ("dutch",   "In April 2026, Beth filed a criminal complaint in the Netherlands, and Aruba handed the case file to prosecutors in Amsterdam.", {"April 2026,": "_", "criminal complaint": "*", "Amsterdam.": "_"}),
    ("end",     "Twenty-one years later, her family is still fighting for justice. Follow for more stories like this.", {"Twenty-one years later,": "_", "fighting for justice.": "*", "Follow": "_"}),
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
