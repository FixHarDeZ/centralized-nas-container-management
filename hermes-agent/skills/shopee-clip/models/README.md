# models
`realesr-general-x4v3.onnx`: Real-ESRGAN (xinntao, BSD-3-Clause), release v0.2.5.0 `realesr-general-x4v3.pth`, exported to ONNX (input
fixed at 1x3x640x360) with spandrel + torch on 2026-12-14. Used by `scripts/ai_upscale.py` only.

The two face models of `scripts/facematch.py` (OpenCV Zoo: YuNet MIT, SFace Apache-2.0, 39 MB) are not in git: they live in
`/opt/data/clips/models/`, fetched on first use and pinned by sha256 in the script.
