"""One follow-up per firm that hasn't replied: same subject (Re:), BCC the founder, logged.
python3 followup.py followup.json [--dry] [--skip "Firm A,Firm B"]"""
import json, sys, time, urllib.request, urllib.error
from datetime import datetime
from pathlib import Path

BODY = """{greet},

Just following up on my email last week about {topic}.

In short, ClearToWork does the compliance admin that a person in your office would normally do: we chase your workers for Safe Pass and CSCS photos, get insurance certs from your broker before they expire, and keep a ready-to-send pack for every main contractor. Your workers don't need an app.

You can try it free for 30 days, with no cost and no commitment. Reply YES with your crew list (phone photos of cards are fine) and within 48 hours you'll get a report showing anything missing or expiring.

See how it works in 60 seconds: https://cleartowork.ie

Kind regards,
Hiba
Founder, ClearToWork
hello@cleartowork.ie · https://cleartowork.ie

If now isn't the right time, just reply "no thanks" and I won't follow up again."""

def main():
    batch = json.loads(Path(sys.argv[1]).read_text()); dry = "--dry" in sys.argv
    skip = set(sys.argv[sys.argv.index("--skip") + 1].split(",")) if "--skip" in sys.argv else set()
    bcc = (Path(__file__).parent / ".bcc").read_text().strip()
    log = Path(__file__).parent.parent / "15_outreach_log.md"
    for f in batch:
        if f["firm"] in skip: continue
        text = BODY.format(**f)
        if dry:
            print(f"--- {f['firm']} <{f['to']}> | {f['subject']}\n{text}\n"); continue
        payload = {"from": "Hiba | ClearToWork <hello@cleartowork.ie>", "to": [f["to"]], "bcc": [bcc],
                   "reply_to": "hello@cleartowork.ie", "subject": f["subject"], "text": text}
        req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(payload).encode(), method="POST",
                                     headers={"Authorization": "Bearer proxy-injected", "Content-Type": "application/json", "User-Agent": "cleartowork-outreach/1"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r: status = "Follow-up sent (id " + json.load(r)["id"][:8] + ")"
        except urllib.error.HTTPError as e: status = f"Failed: {e.code} {e.read().decode()[:120]}"
        status = status.replace("\n", " "); print(f["firm"], "->", status)
        with log.open("a") as fh:
            fh.write(f"| {datetime.now():%d %b %Y %H:%M} | {f['firm']} | {f['to']} | Email from hello@cleartowork.ie (Resend) | "
                     f"Follow-up (one only) | {status} | none: stop if no reply |\n")
        time.sleep(1.5)

main()
