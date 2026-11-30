# MY BEST FRIEND BROUGHT MY EX TO MY WEDDING: first-person animated story format. Original fiction. Real people: Sofia's memoir claims are framed as her account; Alex's side noted. Checked 29 Nov 2026 (Variety, TMZ, Yahoo). Facts from court records and major news (checked 28 Nov 2026). Non-graphic.
# SPOKEN fixes pronunciation only (numbers, names); captions keep the original text.
import re
RAW = [
    ("intro",   "Hi, I'm Mia. I'm twenty-six, and my best friend brought my ex to my wedding. As her date. This is my story.", {"Mia.": "*", "my ex": "*", "As her date.": "_", "my story.": "_"}),
    ("kids",    "Jade and I met when we were six. We did everything together: school, holidays, heartbreaks. She was more like a sister.", {"were six.": "_", "everything together:": "*", "a sister.": "*"}),
    ("ryan",    "In college, I dated a guy called Ryan for two years. It ended badly. He cheated, and Jade was the one who helped me through it.", {"Ryan": "*", "He cheated,": "*", "helped me through it.": "_"}),
    ("tom",     "A few years later, I met Tom. He was kind, funny, and he actually listened. When he proposed, Jade was the first person I called.", {"Tom.": "*", "actually listened.": "_", "first person I called.": "*"}),
    ("plan",    "I planned everything: the venue, the fairy lights, and a three-tier cake I'd dreamed about for a whole year.", {"fairy lights,": "_", "three-tier cake": "*"}),
    ("rsvp",    "The week before the wedding, Jade texted me: can I bring a plus one? I said, of course! I was just happy she'd met someone.", {"plus one?": "*", "of course!": "_", "met someone.": "_"}),
    ("aisle",   "On the day, I walked down the aisle, and everything was perfect.", {"walked down the aisle,": "_", "perfect.": "*"}),
    ("row",     "Then I looked at row three. Girl.", {"row three.": "*", "Girl.": "*"}),
    ("ex",      "Sitting next to Jade, in a matching outfit, was Ryan. My ex. Like, what?", {"matching outfit,": "_", "Ryan.": "*", "My ex.": "*", "Like, what?": "*"}),
    ("groom",   "Tom saw him too. His face dropped.", {"His face dropped.": "*"}),
    ("vows",    "Somehow I got through the vows, but my hands were shaking, and I could hear people whispering.", {"hands were shaking,": "_", "whispering.": "*"}),
    ("speech",  "At the reception, Jade stood up to give her speech, holding Ryan's hand.", {"her speech,": "*", "Ryan's hand.": "_"}),
    ("thanks",  "She said: I want to thank the bride. If she hadn't dumped Ryan, I'd never have found my soulmate. Bitch, I can't.", {"thank the bride.": "_", "my soulmate.": "*", "Bitch, I can't.": "*"}),
    ("cake",    "Then Ryan went to hug her, tripped over the cake table, and my three-tier cake went everywhere.", {"tripped": "*", "cake table,": "_", "went everywhere.": "*"}),
    ("chaos",   "Cake on the floor. Cake on my nan. And the DJ just turned the music up.", {"Cake on the floor.": "*", "Cake on my nan.": "*", "music up.": "_"}),
    ("cry",     "I ran to the bathroom and cried. On my wedding day.", {"cried.": "*", "On my wedding day.": "_"}),
    ("twist",   "Tom found me there. He held my hands and said: Mia, I need to tell you something about Jade.", {"held my hands": "_", "something about Jade.": "*"}),
    ("cliff",   "What he told me changed everything. Part two is coming soon.", {"changed everything.": "*", "Part two": "_"}),
    ("lesson",  "But here's what I learned that day: the people who really love you won't make your big moments about them.", {"what I learned": "_", "really love you": "*", "about them.": "*"}),
    ("end",     "Would you still be friends with her? Tell me in the comments, and follow for part two.", {"still be friends": "*", "comments,": "_", "part two.": "_"}),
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
