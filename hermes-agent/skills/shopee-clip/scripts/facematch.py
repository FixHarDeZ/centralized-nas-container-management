#!/usr/bin/env python3
"""Is it the same person? YuNet finds the faces, SFace measures them (cosine): the shot vs the character's portrait, and vs the
previous shot. No credits, no vision call, ~5 s a shot.

matikaili-wrench 2026-12-19 (Fix: "shot 1 กับ 2 ตัวละครเหมือนไม่ใช่คนเดียวกัน"): shot 1 was not น้องคิม (best frame 0.31) and shot 2 was a
third man; IU's vision said match twice. Measured on 67 past shots: the same person's best frame is 0.42-0.74; the two
shots under 0.363 (SFace's own same-person line) were both another man. Shot to shot, same clip: median 0.55-0.73,
the wrench pair 0.42.

  uv run --with 'opencv-python-headless<5' --with numpy python facematch.py shot.mp4 [--portrait p.jpg] [--prev prev.mp4]
-> {"portrait": {"best", "median", "ok"}, "prev": {"median", "ok"}, "frames": n}; a part that cannot be read is left out
(no model, < 3 frames with a face). Never `which character is it`: two portraits score up to 0.69 against each other.

Models (39 MB, not in git): /opt/data/clips/models, fetched once from opencv_zoo and pinned by sha256.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import urllib.request

MODELS = os.environ.get("CLIP_FACE_MODELS", "/opt/data/clips/models")
ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models/"
DETECT = ("face_detection_yunet_2023mar.onnx", "face_detection_yunet/",
          "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4")
EMBED = ("face_recognition_sface_2021dec.onnx", "face_recognition_sface/",
         "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79")
PORTRAIT_MIN = 0.363          # BEST frame: one good look at the right person is enough (a shirt print lowers the rest)
PREV_MIN = 0.48               # MEDIAN: five pairs measured, 0.42 (two men) against 0.55 and up
FRAMES, MIN_FRAMES = 8, 3


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def model(spec, folder=None, opener=urllib.request.urlopen):
    """-> the model's path; fetched when missing, refused when its hash is not the pinned one."""
    name, sub, want = spec
    folder = folder or MODELS
    path = os.path.join(folder, name)
    if os.path.exists(path) and sha256(path) == want:
        return path
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as f, opener(ZOO + sub + name, timeout=60) as r:
            while b := r.read(1 << 20):
                f.write(b)
        if sha256(tmp) != want:
            raise ValueError(f"{name}: the download's sha256 is not the pinned one")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return path


def judge(to_portrait, to_prev):
    """Scores per frame -> the verdict dict (pure)."""
    out = {}
    if len(to_portrait) >= MIN_FRAMES:
        best = max(to_portrait)
        out["portrait"] = {"best": round(best, 3), "median": round(_median(to_portrait), 3), "ok": best >= PORTRAIT_MIN}
    if len(to_prev) >= MIN_FRAMES:
        med = _median(to_prev)
        out["prev"] = {"median": round(med, 3), "ok": med >= PREV_MIN}
    return out


def _median(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


class Faces:
    def __init__(self):
        import cv2
        self.cv = cv2
        self.det = cv2.FaceDetectorYN.create(model(DETECT), "", (320, 320), 0.7)
        self.rec = cv2.FaceRecognizerSF.create(model(EMBED), "")

    def of(self, img):
        """-> [embedding] of every face in the image, the biggest first."""
        h, w = img.shape[:2]
        if max(h, w) > 1400:                  # a big portrait: YuNet misses a face that fills a 2k frame
            img = self.cv.resize(img, None, fx=720 / max(h, w), fy=720 / max(h, w))
            h, w = img.shape[:2]
        self.det.setInputSize((w, h))
        found = self.det.detect(img)[1]
        rows = sorted(found, key=lambda f: -f[2] * f[3]) if found is not None else []
        return [self.rec.feature(self.rec.alignCrop(img, f)).copy() for f in rows]

    def still(self, path):
        img = self.cv.imread(path)
        return self.of(img) if img is not None else []

    def video(self, path):
        cap = self.cv.VideoCapture(path)
        n, out = int(cap.get(self.cv.CAP_PROP_FRAME_COUNT)), []
        for i in range(FRAMES):
            cap.set(self.cv.CAP_PROP_POS_FRAMES, int(n * (i + 0.5) / FRAMES))
            ok, img = cap.read()
            if ok and (f := self.of(img)):
                out.append(f)
        cap.release()
        return out

    def like(self, a, b):
        return float(self.rec.match(a, b, self.cv.FaceRecognizerSF_FR_COSINE))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--portrait")
    ap.add_argument("--prev")
    a = ap.parse_args(argv)
    f = Faces()
    frames = f.video(a.video)
    portrait = f.still(a.portrait)[:1] if a.portrait else []
    # with a portrait the presenter is the face closest to it (a child, a print on the shirt); without one, the biggest
    def her(faces):
        return max(faces, key=lambda e: f.like(portrait[0], e)) if portrait else faces[0]
    to_portrait = [max(f.like(portrait[0], e) for e in faces) for faces in frames] if portrait else []
    to_prev = []
    if a.prev and len(prev := f.video(a.prev)) >= MIN_FRAMES:
        mine = [her(x) for x in prev]
        to_prev = [_median([f.like(her(faces), p) for p in mine]) for faces in frames]
    print(json.dumps({**judge(to_portrait, to_prev), "frames": len(frames)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
