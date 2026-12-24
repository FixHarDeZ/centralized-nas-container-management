"""look.py <job>... : Claude Opus 5.6 compares every shot with the listing picture, blind (no job notes, no verdict in the question).
Uses the shot's identity sheet, or makes one from its file (a 📝 shot has none). Two at a time, ~5-10 s per shot. Read only on the jobs."""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

SK = "/opt/data/skills"
sys.path.insert(0, f"{SK}/shopee-clip/scripts")
import clipjob as cj  # noqa: E402

OUT = "/opt/data/cache/scratch/look"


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
    for s in j.get("shots") or []:
        raw = s.get("file") or ""
        if not refs or not os.path.exists(raw):
            print(f"{job} #{s['k']} skipped: no listing picture or no shot file")
            continue
        sheet, _ = cj.id_sheet(raw, refs, f"{OUT}/{job}_{s['k']}.jpg", cj.ffprobe(raw)["dur"])
        todo.append((job, s["k"], sheet, len(refs)))
with ThreadPoolExecutor(2) as ex:
    for line in ex.map(one, [t for t in todo if t[2]]):
        print(line)
