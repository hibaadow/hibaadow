# THE WEDDING (original story, hyped/chaotic read). Fiction; all names and characters invented. Real people: Sofia's memoir claims are framed as her account; Alex's side noted. Checked 29 Nov 2026 (Variety, TMZ, Yahoo). Facts from court records and major news (checked 28 Nov 2026). Non-graphic.
# SPOKEN fixes pronunciation only (numbers, names); captions keep the original text.
import re
RAW = [
    ("hook",     "Okay WAIT. My best friend brought my ex to my wedding. As her date. GIRL!", {"WAIT.": "*", "my ex": "*", "As her date.": "_", "GIRL!": "*"}),
    ("setup",    "So I'm getting married. Dream venue, fairy lights everywhere, and a three-tier cake I'd been planning for a whole year.", {"Dream venue,": "_", "fairy lights": "_", "three-tier cake": "*"}),
    ("jade",     "My maid of honour is my best friend since we were six. Jade.", {"best friend": "_", "Jade.": "*"}),
    ("rsvp",     "The week before, she texts me: can I bring a plus one? And I'm like, of course babe!", {"plus one?": "*", "of course babe!": "_"}),
    ("aisle",    "Wedding day. I'm walking down the aisle, everyone's crying, it's perfect.", {"walking down the aisle,": "_", "it's perfect.": "*"}),
    ("row",      "And then I look at row three. Bestie.", {"row three.": "*", "Bestie.": "*"}),
    ("ex",       "Sitting next to Jade, in a matching outfit, is my ex. Ryan. Like, what?", {"matching outfit,": "_", "my ex.": "*", "Ryan.": "*", "Like, what?": "*"}),
    ("groom",    "My fiance sees him. His face just drops.", {"face just drops.": "*"}),
    ("vows",     "I get through the vows somehow. I'm shaking. Everyone's whispering.", {"shaking.": "_", "whispering.": "*"}),
    ("speech",   "Then at the reception, Jade stands up for her speech, holding Ryan's hand.", {"her speech,": "*", "Ryan's hand.": "_"}),
    ("thanks",   "And she says: I want to thank the bride, because if she hadn't dumped Ryan, I'd never have found my soulmate. Bitch, I can't.", {"thank the bride,": "_", "my soulmate.": "*", "Bitch, I can't.": "*"}),
    ("cake",     "Ryan goes to hug her, trips over the cake table, and my three-tier cake goes everywhere.", {"trips": "*", "cake table,": "_", "goes everywhere.": "*"}),
    ("chaos",    "Cake on the floor! Cake on my nan! The DJ just turns the music up!", {"Cake on the floor!": "*", "Cake on my nan!": "*", "music up!": "_"}),
    ("twist",    "But here's the twist. While everyone's scraping frosting off the walls, my new husband pulls me aside.", {"the twist.": "*", "frosting": "_", "pulls me aside.": "*"}),
    ("reveal",   "And he goes: babe, I need to tell you something about Jade. Part two tomorrow!", {"tell you something": "_", "about Jade.": "*", "Part two tomorrow!": "*"}),
    ("end",      "Would you still be friends with her? Be honest. Tell me in the comments!", {"still be friends": "*", "Be honest.": "_", "comments!": "_"}),
]
SAY = {"fiance": "fiancé"}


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
