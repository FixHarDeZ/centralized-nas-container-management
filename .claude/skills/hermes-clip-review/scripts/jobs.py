"""Clip jobs touched since the last review: mode, model, shots, gates, attempts, key events.
   python3 jobs.py [--since 2026-12-10T12:00]   (default: the marker mark.py wrote, else 36 h ago)"""
import json, glob, os, sys, datetime
MARK = "/opt/data/cache/scratch/.last-clip-review"
since = None
if "--since" in sys.argv:
    since = sys.argv[sys.argv.index("--since") + 1]
elif os.path.exists(MARK):
    since = open(MARK).read().strip()
if not since:
    since = (datetime.datetime.now() - datetime.timedelta(hours=36)).strftime("%Y-%m-%dT%H:%M")
print(f"since {since}")
KEYS = ("note", "decide", "regen", "FLAG", "drift", "refus", "fallback", "FALLBACK", "ingest", "board approved",
        "cancel", "reopen", "gates failed", "model")
opened = []
for f in sorted(glob.glob("/opt/data/clips/jobs/*.json"), key=os.path.getmtime):
    try:
        j = json.load(open(f))
    except Exception:
        continue
    if not isinstance(j, dict) or "job" not in j:
        continue
    if j.get("status") not in ("delivered", "cancelled", "closed"):  # every open job, also one last touched before `since`
        opened.append(j["job"])
    if (j.get("updated") or "") < since:
        continue
    print(f"== {j['job']} · {j.get('mode')} · {j.get('status')} · {j.get('production')} · model {j.get('model')} · "
          f"char {j.get('character')}")
    print(f"   product: {(j.get('product') or '')[:100]}")
    print(f"   {j.get('created','')[5:16]} → {j.get('updated','')[5:16]}")
    for s in j.get("shots") or []:
        g = s.get("gates") or {}
        bad = {k: (v.get("note") or "")[:90] for k, v in g.items() if not v.get("ok") or v.get("note")}
        pix = (s.get("idcheck") or {}).get("pixel", {}).get("verdict")
        print(f"   shot {s['k']} {s.get('model')} {s.get('seconds')}s {s.get('state')} attempts "
              f"{len(s.get('attempts') or [])} tries {s.get('tries')} pixel {pix} gates-noted {bad}")
    for e in j.get("events", []):
        if any(k in e["msg"] for k in KEYS):
            print(f"    {e['ts'][5:16]} {e['msg'][:260]}")
print("\nOPEN JOBS (no sync / restart while any is open):", ", ".join(opened) or "none")
