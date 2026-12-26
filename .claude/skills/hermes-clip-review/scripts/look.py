"""look.py <job>... : Claude Opus 5.6 compares every shot with the listing picture, blind (no job notes, no verdict in the question).
Uses the shot's identity sheet, or makes one from its file (a 📝 shot has none). A closed job has no workdir: then the kept final (its -rev first)
against finals/<job>_ref.*, else the picture of Fix's own order message. Two at a time, ~5-10 s per shot. Read only on the jobs."""
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

SK = "/opt/data/skills"
sys.path.insert(0, f"{SK}/shopee-clip/scripts")
import clipjob as cj  # noqa: E402

OUT = f"/opt/data/cache/scratch/look/{os.getpid()}"          # id_sheet leaves its frames here: two runs at once would delete each other's
FINALS = "/opt/data/clips/finals"


def order_picture(j):
    """The first picture in Fix's message with this job's basket link."""
    key = cj.link_key(j.get("link"))
    with sqlite3.connect(f"file:{cj.HERMES_DB}?mode=ro", uri=True) as c:
        for (text,) in c.execute("SELECT content FROM messages WHERE role='user' AND content LIKE ? ORDER BY id", (f"%{key}%",)) if key else ():
            own = re.split(r"https?://", (text or "").split(key, 1)[1])[0]         # up to the next order's link: rows can hold several
            for f in re.findall(r"@image:(\S+)", own):
                if os.path.exists(f):
                    return f
    return None


def kept(j):
    """(clip, picture) of a closed job, None for what is gone."""
    clip = next((f for f in (f"{FINALS}/{j['job']}-rev.mp4", f"{FINALS}/{j['job']}.mp4") if os.path.exists(f)), None)
    return clip, next(iter(glob.glob(f"{FINALS}/{glob.escape(j['job'])}_ref.*")), None) or order_picture(j)


def one(arg):
    job, k, sheet, n = arg
    p = subprocess.run([sys.executable, f"{SK}/gameplay-clips/scripts/opusread.py", "product", sheet, "--refs", str(n)],
                       capture_output=True, text=True, check=False)
    return f"{job} #{k} {p.stdout.strip() or p.stderr[-200:]}"


todo = []
os.makedirs(OUT, exist_ok=True)
for job in sys.argv[1:]:
    with open(f"/opt/data/clips/jobs/{job}.json", encoding="utf-8") as f:
        j = json.load(f)
    refs = [r for r in j.get("refs") or [] if os.path.exists(r)][:2]
    shots = j.get("shots") or []
    if not refs or not any(os.path.exists(s.get("file") or "") for s in shots):
        clip, ref = kept(j)
        refs, shots = [ref] if ref else [], [{"k": "final", "file": clip}]
    for s in shots:
        raw = s.get("file") or ""
        if not refs or not os.path.exists(raw):
            print(f"{job} #{s['k']} skipped: no listing picture or no shot file")
            continue
        sheet, _ = cj.id_sheet(raw, refs, f"{OUT}/{job}_{s['k']}.jpg", cj.ffprobe(raw)["dur"])
        todo.append((job, s["k"], sheet, len(refs)))
with ThreadPoolExecutor(2) as ex:
    for line in ex.map(one, [t for t in todo if t[2]]):
        print(line)
