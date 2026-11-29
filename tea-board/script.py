# TEA TIME: the Call Her Daddy split, explained at the detective board. Real people: Sofia's memoir claims are framed as her account; Alex's side noted. Checked 29 Nov 2026 (Variety, TMZ, Yahoo). Facts from court records and major news (checked 28 Nov 2026). Non-graphic.
# SPOKEN fixes pronunciation only (numbers, names); captions keep the original text.
import re
RAW = [
    ("hook",     "Okay. Girl! Grab your tea, because the Call Her Daddy drama is back. And this time? There's a book.", {"Girl!": "*", "Grab your tea,": "_", "Call Her Daddy": "*", "There's a book.": "*"}),
    ("start",    "Let's go back to 2018. Two best friends, Alex Cooper and Sofia Franklyn, start a podcast called Call Her Daddy.", {"2018.": "_", "Alex Cooper": "*", "Sofia Franklyn,": "*"}),
    ("blow",     "It blows up. Barstool Sports picks it up, and suddenly they're two of the biggest names in podcasting.", {"blows up.": "*", "Barstool Sports": "_", "biggest names": "*"}),
    ("contract", "Then in 2020, it's time to renegotiate their contract. And that's where everything falls apart.", {"2020,": "_", "contract.": "*", "falls apart.": "*"}),
    ("secret",   "Sofia says Alex was quietly negotiating with Barstool's boss, Dave Portnoy, without her. Like, girl. Without her?", {"Sofia says": "_", "quietly negotiating": "*", "Like, girl.": "*", "Without her?": "*"}),
    ("split",    "The friendship ends. Alex keeps the show. Sofia walks away. Bitch, I can't.", {"friendship ends.": "*", "keeps the show.": "_", "Bitch, I can't.": "*"}),
    ("alexside", "Alex has told her side too, including in her 2024 Hulu documentary, Call Her Alex.", {"her side": "*", "Call Her Alex.": "_"}),
    ("money",    "And her career? A reported sixty million dollar deal with Spotify, and later SiriusXM, reportedly over a hundred and twenty-five million. Girl. The money.", {"sixty million dollar": "*", "Spotify,": "_", "Girl.": "*", "The money.": "_"}),
    ("sofia",    "Sofia started her own podcast, Sofia with an F.", {"her own podcast,": "_", "Sofia with an F.": "*"}),
    ("book",     "Now fast forward to November 2026. Sofia releases her memoir, Daddy Issues.", {"November 2026.": "_", "memoir,": "_", "Daddy Issues.": "*"}),
    ("paid",     "In it, she says Alex was being paid more, and she didn't know.", {"paid more,": "*", "didn't know.": "_"}),
    ("call",     "And she says when she first announced the book, her agent got an angry phone call from Alex's husband, Matt Kaplan. Like, what? Bitch, I can't believe this.", {"angry phone call": "*", "Matt Kaplan.": "_", "Like, what?": "*", "can't believe this.": "*"}),
    ("real",     "Now Sofia's asking: was the friendship ever real? She says they've never actually talked it out. Girl, that's sad.", {"ever real?": "*", "never actually talked it out.": "_"}),
    ("note",     "Remember, that's Sofia's version of events.", {"Sofia's version": "*"}),
    ("end",      "So, bestie! Team Alex or team Sofia? Tell me in the comments, and follow for more tea.", {"bestie!": "*", "Team Alex": "*", "team Sofia?": "*", "more tea.": "_"}),
]
SAY = {"2018": "twenty eighteen", "2020": "twenty twenty", "2024": "twenty twenty-four", "2026": "twenty twenty-six", "SiriusXM": "Sirius X M"}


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
