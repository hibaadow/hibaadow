"""MY STORY cast + script: who says what, and with which emotion. Original fiction."""
VOICES = {  # who: (kokoro voice, base speed, pitch factor)
    "M":  ("af_bella", 1.0, 1.0),     # Mia, narrator (voice A)
    "J":  ("af_nova", 1.02, 1.03),    # Jade, adult woman
    "T":  ("am_michael", 1.0, 1.0),   # Tom, man
    "R":  ("am_fenrir", 1.04, 1.0),   # Ryan, man (different voice)
    "LM": ("af_sky", 1.05, 1.24),     # little Mia, age 6
    "LJ": ("af_nicole", 1.05, 1.26),  # little Jade, age 6
    "N":  ("bf_emma", 0.9, 0.9),      # Nan, older woman
}
EMO = {  # emotion: (speed, pitch, gain, tremble)
    "calm": (1.0, 1.0, 0.95, 0), "happy": (1.06, 1.03, 1.0, 0), "excited": (1.12, 1.07, 1.1, 0), "sad": (0.87, 0.96, 0.85, 0),
    "crying": (0.8, 0.95, 0.85, 1), "angry": (1.06, 1.02, 1.15, 0), "yelling": (1.0, 1.09, 1.35, 0), "shocked": (0.9, 1.09, 1.1, 0),
}
STORY = [
    ("intro", [("M", "excited", "Hi! I'm Mia. I'm twenty-six, and my best friend brought my ex to my wedding."), ("M", "yelling", "As her DATE!"), ("M", "happy", "This is my story.")]),
    ("kids", [("M", "happy", "Jade and I met when we were six."), ("LM", "happy", "Do you want to be best friends?"), ("LJ", "excited", "Forever and ever!"), ("M", "happy", "We did everything together. She was more like a sister.")]),
    ("ryan", [("M", "happy", "In college, I dated a guy called Ryan for two years."), ("M", "sad", "It ended badly. He cheated."), ("M", "crying", "And Jade was the one who helped me through it.")]),
    ("tom", [("M", "happy", "A few years later, I met Tom. He was kind, funny, and he actually listened."), ("T", "happy", "Mia, will you marry me?"), ("M", "excited", "YES! And Jade was the first person I called.")]),
    ("plan", [("M", "excited", "I planned everything: the venue, the fairy lights, and a three-tier cake I'd dreamed about for a whole year.")]),
    ("rsvp", [("M", "calm", "The week before the wedding, Jade texted me."), ("J", "happy", "Can I bring a plus one?"), ("M", "happy", "Of course! I was just happy she'd met someone.")]),
    ("aisle", [("M", "happy", "On the day, I walked down the aisle, and everything was perfect.")]),
    ("row", [("M", "calm", "Then I looked at row three."), ("M", "shocked", "Girl.")]),
    ("ex", [("M", "shocked", "Sitting next to Jade, in a matching outfit, was Ryan. My EX."), ("M", "yelling", "Like, WHAT?!")]),
    ("groom", [("M", "sad", "Tom saw him too. His face dropped.")]),
    ("vows", [("M", "sad", "Somehow I got through the vows, but my hands were shaking, and I could hear people whispering.")]),
    ("speech", [("M", "angry", "At the reception, Jade stood up to give her speech, holding Ryan's hand.")]),
    ("thanks", [("J", "happy", "I want to thank the bride! If she hadn't dumped Ryan, I'd never have found my soulmate!"), ("M", "angry", "Are you KIDDING me?!")]),
    ("cake", [("M", "shocked", "Then Ryan went to hug her, and tripped over the cake table."), ("R", "yelling", "Whoa, whoa, WHOA!"), ("M", "yelling", "My cake went EVERYWHERE!")]),
    ("chaos", [("M", "yelling", "Cake on the floor! Cake on my nan!"), ("N", "yelling", "My HAIR!"), ("M", "angry", "And the DJ just turned the music up.")]),
    ("cry", [("M", "crying", "I ran to the bathroom and cried. On my wedding day.")]),
    ("twist", [("M", "sad", "Tom found me there. He held my hands."), ("T", "calm", "Mia, I need to tell you something about Jade.")]),
    ("cliff", [("M", "shocked", "What he told me changed everything."), ("M", "calm", "Part two is coming soon.")]),
    ("lesson", [("M", "calm", "But here's what I learned that day: the people who really love you won't make your big moments about them.")]),
    ("end", [("M", "happy", "Would you still be friends with her? Tell me in the comments, and follow for part two!")]),
]
SAY = {"EX.": "ex!", "DATE!": "date!", "WHAT?!": "what?!", "KIDDING": "kidding", "EVERYWHERE!": "everywhere!", "WHOA!": "whoa!", "HAIR!": "hair!", "YES!": "Yes!"}
