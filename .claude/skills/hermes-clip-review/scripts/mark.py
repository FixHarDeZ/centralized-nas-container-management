"""Record that a review covered everything up to now (jobs.py starts here next time). python3 mark.py"""
import datetime, os
p = "/opt/data/cache/scratch/.last-clip-review"
os.makedirs(os.path.dirname(p), exist_ok=True)
open(p, "w").write(datetime.datetime.now().strftime("%Y-%m-%dT%H:%M"))
print("marked", open(p).read())
