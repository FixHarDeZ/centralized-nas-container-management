"""VO timing gates shared by gen_vo_natural.py and gen_vo_custom.py (stdlib only)."""
import struct


def gap_need(vo_end):
    """Gaps >0.25 s a take needs: 4 per 20 s, i.e. one per 5 s of speech, at least 1.

    A fixed 4 (the 20 s rule) cannot pass on a 10 s clip of 4 phrases (3 gaps at most):
    nikos-bath-toy 2026-11-18 lost 21 min asking Fix about that false WARN twice."""
    return max(1, round(vo_end / 5.0))


PHRASE_KEYS = {"say", "sub", "mood", "rate", "pitch", "gap_after"}
RENAME = {"show": "sub", "text": "sub", "caption": "sub", "gap": "gap_after", "pause": "gap_after", "pause_after": "gap_after"}
TOP_RENAME = {"lead_silence": "lead", "lead_in": "lead"}


def plan_problems(plan):
    """Keys gen_vo_natural never reads -> refusal lines. Review 12-23: `show` for `sub` in 4 clips burned the spoken spelling
    on screen («ยูเอสบี», «เอ็นห้าสอง») and skipped the say/sub number gate; `gap` for `gap_after` left 12 plans on the
    default pause. Nothing said so. A key starting with `_` is the writer's own note. Other top-level keys pass: a gameplay
    build plan carries its own."""
    out = [f"top level `{k}` is not read, write `{v}`" for k, v in TOP_RENAME.items() if k in plan]
    for i, ph in enumerate(plan.get("phrases") or []):
        for k in ph:
            if k not in PHRASE_KEYS and not k.startswith("_"):
                out.append(f"[{i}] `{k}` is not read" + (f", write `{RENAME[k]}`" if k in RENAME else ""))
        if "sub" not in ph:
            out.append(f"[{i}] no `sub`: the spoken spelling of `say` would be burned on screen")
    return out


def gemini_input(raw, mime):
    """ffmpeg input args for the audio Gemini sent. Since about 2026-12-17 it is a whole WAV file with a C2PA chunk after the sound;
    read as bare samples that chunk is a 0.17 s noise burst after the last word (lexar-nq780 12-24, 33 of 40 takes)."""
    if raw[:4] == b"RIFF":
        return []
    rate = mime.split("rate=")[1].split(";")[0] if "rate=" in mime else "24000"
    return ["-f", "s16le", "-ar", str(int(rate)), "-ac", "1"]


def unwrap_take(fr):
    """A take saved before that fix (48k stereo s16) holds the WAV header and the C2PA chunk as sound: cut both off, so a re-cut with
    --from-take is clean too. Every 2nd frame is one 24k sample at 1/sqrt(2). Any other take comes back as it is."""
    if len(fr) < 22 * 8:
        return fr
    head = [round(struct.unpack_from("<h", fr, 8 * i)[0] * 2 ** 0.5) for i in range(22)]
    if any(abs(head[i] - v) > 3 for i, v in ((0, 0x4952), (1, 0x4646), (4, 0x4157), (12, 24000))):
        return fr
    have = len(fr) // 8 * 2 - 44                       # bytes of 24k mono after the header
    for hi in (head[21] - 1, head[21], head[21] + 1):  # the high half of the data size is only known to +-1
        size = (hi << 16) + (head[20] & 0xFFFF)
        if 0 < have - size < 20000:                    # the chunk is about 7.7 kB; a take cut by hand has none left
            return fr[22 * 8:(22 + size // 2 - 48) * 8]    # 2 ms less: the resampler smeared the burst into the last samples
    return fr[22 * 8:]
