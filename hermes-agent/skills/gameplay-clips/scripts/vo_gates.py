"""VO timing gates shared by gen_vo_natural.py and gen_vo_custom.py (stdlib only)."""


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
