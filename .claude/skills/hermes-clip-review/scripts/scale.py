"""Product size vs the presenter's face, per second of a raw Flow shot (the size-drift metric).
   scale.py <job>[:<shot file>] …   (default file: shot1_raw.mp4, else shot1_a1.mp4)
Product box = post_presenter.product_boxes (hue model, or ONE vision call when the ref has no hue);
face = largest Haar box. ratio_h = product height / face height. A Haar face box ≈ 15 cm on an adult, so
ratio_h × 15 ≈ the product height Flow drew, in cm — compare with the listing's real size. Same box every
second = vision returned one coarse box; a jump inside one shot = scale drift. ✋/📦: no face, read the H share."""
import sys, os
sys.path.insert(0, "/opt/data/skills/shopee-clip/scripts")
import post_presenter as pp
import cv2
W = "/opt/data/clips/work"
casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
for arg in sys.argv[1:]:
    j, _, f = arg.partition(":")
    if not f:
        f = next((x for x in ("shot1_raw.mp4", "shot1_a1.mp4") if os.path.exists(os.path.join(W, j, x))), "")
    v, ref = os.path.join(W, j, f), os.path.join(W, j, "ref1.jpg")
    if not f or not os.path.exists(v):
        print("==", j, "no raw shot"); continue
    cap = cv2.VideoCapture(v); rows = []
    dur = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 24)
    # one time past the end kills the whole vision read (yoobao 6 s, asus 6 s 2026-12-20): stay inside the shot
    times = [t / 2 for t in range(1, 40, 2) if t / 2 < dur - 0.3][:10]
    boxes, why = pp.product_boxes(v, ref, times)
    for i, t in enumerate(times):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, fr = cap.read()
        if not ok:
            continue
        fr = cv2.resize(fr, (720, 1280)); H = 1280      # the boxes are in this space; a raw 360p frame doubled every ratio
        fs = casc.detectMultiScale(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(60, 60))
        fh = max([h for x, y, w, h in fs], default=None)
        b = (boxes or [None] * len(times))[i]
        if not b:
            rows.append(f"t{t}: no product box"); continue
        bw, bh = b[2] - b[0], b[3] - b[1]
        rows.append(f"t{t}: {bw}x{bh}px ({bh / H:.2f}H)" + (f" face {fh} ratio_h {bh / fh:.2f} ≈{bh / fh * 15:.0f} cm" if fh else ""))
    print("==", j, f, why or "")
    for r in rows:
        print("  ", r)
