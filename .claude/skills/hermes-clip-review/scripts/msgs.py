"""Fix's own messages (role=user) since a time, gateway prefix stripped; --assistant adds IU's replies.
   GATE = the turn gate pushed IU on (its text is stored as role=user too).
   python3 msgs.py 2026-12-10T12:00 [--until …] [--assistant]"""
import sqlite3, datetime, re, sys
a = datetime.datetime.fromisoformat(sys.argv[1]).timestamp()
b = datetime.datetime.fromisoformat(sys.argv[sys.argv.index("--until") + 1]).timestamp() if "--until" in sys.argv else 4e9
roles = ("user", "assistant") if "--assistant" in sys.argv else ("user",)
db = sqlite3.connect("file:/opt/data/state.db?mode=ro", uri=True)
q = (f"select timestamp, role, content from messages where role in ({','.join('?' * len(roles))}) "
     "and timestamp between ? and ? and content != '' order by timestamp")
for ts, role, c in db.execute(q, (*roles, a, b)):
    c = re.sub(r"^Gateway message origin.*?insufficient\.\s*", "", c or "", flags=re.S)
    if c.startswith("[IMPORTANT: Background process"):
        continue
    c = re.sub(r"\[If you need a closer look.*?\]", "", c, flags=re.S).replace("\n", " ")
    who = "GATE" if c.startswith("[SYSTEM") else "FIX" if role == "user" else "IU "
    print(datetime.datetime.fromtimestamp(ts).strftime("%m-%d %H:%M"), who, c[:500])
