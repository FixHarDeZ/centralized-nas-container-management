#!/usr/bin/env python3
"""Gather EVERY image Fix sent with a clip order and build ONE labelled contact sheet.

Which pictures: the ones named in Fix's own order message (clipjob.order_pictures: by the job's Shopee link, else by the
anchor), copied into the work dir as img1.jpg, img2.jpg, ... and tiled into intake_sheet.jpg, so ONE vision call analyses the
whole set before any storyboard is written. Orders come a minute apart: until 2027-01-01 every file within 90 s was taken, the
tumbler became img1.jpg of the Nintendo order after it, and Fix was asked for that box for an hour (12-30).
Only when the message cannot be found (no state.db row) the old sweep runs, with the anchor as img1.jpg.

Usage:
  uv run --with pillow python intake_images.py <anchor_image> <workdir> [--window 90] [--wait 20]

--wait / --window: for the sweep only (seconds to sleep first, so photos still uploading land; seconds around the anchor).
Prints one JSON line: {"anchor":..., "images":[{"n":1,"src":...,"dst":...,"mtime":...,"wh":[w,h]}], "sheet":...}

Spec numbers (keem-herm-loud-800a 2026-11-27: listing "800A", photo printed "300A"): when the job's product title
(clipjob intake --product) names a number + unit, the copied photos are OCR'd by speccheck.py (~2 s a photo) and a
conflict is printed as "spec_conflict" + `next` right here, BEFORE the photo gate and the board. The result is
cached in <workdir>/spec.json for clipjob.py (board / pack / reserve / deliver gate on it).
"""
import argparse, glob, json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
JOBS = os.environ.get("CLIPJOB_DIR", "/opt/data/clips/jobs")

ROOT = "/opt/data/cache/documents/native-inputs"
EXTS = (".jpg", ".jpeg", ".png", ".webp")


def job_of(workdir):
    try:
        with open(os.path.join(JOBS, os.path.basename(os.path.normpath(workdir)) + ".json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def native(anchor):
    """The native-inputs name of the anchor: the turn shows Hermes' hard link (documents/files/wise-scale-tea.jpg), his message the other one."""
    try:
        ino = os.stat(anchor)
    except OSError:
        return anchor
    for f in glob.glob(os.path.join(ROOT, "*", "*")):
        st = os.stat(f)
        if (st.st_ino, st.st_dev) == (ino.st_ino, ino.st_dev):
            return f
    return anchor


def ordered(anchor, workdir):
    """The files of this job's own order message, in his order, or None when no message names them."""
    sys.path.insert(0, HERE)
    import clipjob
    link, real = job_of(workdir).get("link"), native(anchor)
    mine = clipjob.order_pictures(link) if clipjob.link_key(link) else None
    whose = clipjob.order_pictures(path=real)
    other = bool(whose) and bool(clipjob.BASKET_RE.search(clipjob.message_with(real)))
    if mine is None:
        mine = whose
    elif real not in mine and whose and not other:
        mine = [*whose, *mine]                       # he sent this one later, on its own: the newest picture first
    elif not mine and other:
        sys.exit(f"REFUSED: {os.path.basename(anchor)} came with another order, and this order came with no picture: "
                 f"clipjob.py photo {os.path.basename(os.path.normpath(workdir))} --none \"<why>\", then references/no-photo-sourcing.md")
    got = [p for p in mine or [] if p.lower().endswith(EXTS) and os.path.exists(p)]
    return got or None


def sweep(anchor, window):
    t0, files = os.path.getmtime(anchor), []
    for f in glob.glob(os.path.join(ROOT, "*", "*")):
        if f.lower().endswith(EXTS) and abs(os.path.getmtime(f) - t0) <= window:
            files.append((not os.path.samefile(f, anchor), os.path.getmtime(f), f))
    return [f for _, _, f in sorted(files)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("anchor")
    ap.add_argument("workdir")
    ap.add_argument("--window", type=float, default=90.0)
    ap.add_argument("--wait", type=float, default=20.0)
    a = ap.parse_args()
    files = ordered(a.anchor, a.workdir)
    by_message = files is not None
    if not by_message:
        if a.wait > 0:
            time.sleep(a.wait)
        files = sweep(a.anchor, a.window)
    os.makedirs(a.workdir, exist_ok=True)
    from PIL import Image, ImageDraw
    out, tiles = [], []
    for i, f in enumerate(files, 1):
        ext = os.path.splitext(f)[1].lower()
        dst = os.path.join(a.workdir, f"img{i}{ext}")
        shutil.copy2(f, dst)
        im = Image.open(f).convert("RGB")
        out.append({"n": i, "src": f, "dst": dst, "mtime": time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(f))),
                    "wh": list(im.size), "anchor": os.path.samefile(f, a.anchor)})
        im.thumbnail((480, 480))
        tile = Image.new("RGB", (480, 520), "white")
        tile.paste(im, ((480 - im.width) // 2, 40))
        ImageDraw.Draw(tile).text((10, 10), f"IMAGE {i}", fill=(220, 0, 0))
        tiles.append(tile)
    sheet = None
    sys.path.insert(0, HERE)
    if tiles:
        cols = min(3, len(tiles))
        rows = (len(tiles) + cols - 1) // cols
        S = Image.new("RGB", (cols * 480, rows * 520), (230, 230, 230))
        for k, t in enumerate(tiles):
            S.paste(t, ((k % cols) * 480, (k // cols) * 520))
        sheet = os.path.join(a.workdir, "intake_sheet.jpg")
        S.save(sheet, quality=90)
    import askgate
    res = {"anchor": a.anchor, "count": len(out), "images": out, "sheet": sheet,
           "rule": (f"these {len(out)} came with THIS order: they show the product he sells. {askgate.HIS_PICTURE}" if by_message else
                    "no message names these files: they are what arrived around the same time, so one can belong to another order. img1 is the "
                    "one you passed")}
    res.update(spec(a.workdir, [o["dst"] for o in out]))
    print(json.dumps(res, ensure_ascii=False))


def spec(workdir, imgs):
    """speccheck over the copied photos when the job's title names a spec number -> {} or {"spec_conflict", "next"}."""
    sys.path.insert(0, HERE)
    import speccheck
    job = job_of(workdir)
    title = job.get("product") or ""
    if not imgs or not speccheck.spec_tokens(title):
        return {}
    r = subprocess.run(["uv", "run", "-q", "--with", "rapidocr-onnxruntime", "--with", "numpy", "--with", "pillow",
                        "python", os.path.join(HERE, "speccheck.py"), "scan", "--title", title, *imgs],
                       capture_output=True, text=True)
    try:
        got = json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"spec_scan": f"failed (rc {r.returncode}): {(r.stdout + r.stderr)[-200:]}"}
    got["title_text"] = title
    import clipjob
    got["conflicts"] = clipjob.two_parts(job, got.get("conflicts") or {})
    with open(os.path.join(workdir, "spec.json"), "w", encoding="utf-8") as f:
        json.dump(got, f, ensure_ascii=False, indent=1)
    if not got.get("conflicts"):
        return {}
    ban = speccheck.banned(got["conflicts"])
    return {"spec_conflict": got["conflicts"],
            "next": (f"SPEC CONFLICT — {speccheck.describe(got['conflicts'])}. Write the board WITHOUT "
                     f"{', '.join(ban)} (VO, pills, cover) and put the question to Fix as one button per number in "
                     "the approval clarify; his pick = clipjob.py spec <job> --ok <token>. pack / reserve / deliver "
                     "refuse those numbers until then")}


if __name__ == "__main__":
    main()
