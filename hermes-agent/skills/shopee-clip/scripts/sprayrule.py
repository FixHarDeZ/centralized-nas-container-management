#!/usr/bin/env python3
"""A spray can in the presenter's hand: held closed, or sprayed at something that is not her. Pure rules, stdlib only.

saker-eucalyptus-spray 2026-12-24: the voice says «เขย่าแล้วฉีด», no action said what the can does, and at 7.0-7.8 s Flow drew a mist
out of it towards her own face. So `clipjob.py shots` adds HOLD to every shot whose actions do not spray, and refuses an action that
sprays without saying where. Machines that spray water or paint (a backpack sprayer, a bidet head) are another product.
"""
import re

OVERRIDE = "SPRAY_OK"
CAN_RE = re.compile(r"สเปรย์|\bspray\b|\baerosol\b", re.I)
MACHINE_RE = re.compile(r"เครื่องพ่น|กาพ่น|ปืน|ถัง|หัวฉีด|ฝักบัว|ก๊อก|\b(?:gun|sprayer|nozzle|shower|bidet)\b", re.I)
ACT_RE = re.compile(r"\bspray(?:s|ing)\b(?!\s+(?:can|bottle)s?\b)|\b(?:gives?|releases?|makes?)\s+(?:a|one|two)\s+(?:\w+\s+)?(?:spray|mist|puff|spritz)\b|"
                    r"\bspritz\w*|\bmist(?:s|ing)\b|\bpress(?:es|ing)?\s+the\s+(?:nozzle|spray|trigger)", re.I)
WHERE_RE = re.compile(r"\baway from her\b|\b(?:on|onto|into|over|across|toward|towards|at)\s+(?:the|a|an|her\s+(?:hair|arm|forearm|wrist|hand|palm|leg|"
                      r"neck|sleeve|clothes|shirt|shoes?|bag))\b", re.I)
HOLD = ("The can is only held up and shown in this shot: its top stays closed exactly as in the reference image, her finger rests on the "
        "body of the can, the air around it stays clear.")


def is_can(title):
    return bool(CAN_RE.search(title or "")) and not MACHINE_RE.search(title or "")


def spec_problems(spec, title):
    if not is_can(title):
        return []
    return [f"shot {k} action {i} sprays (`{m.group(0)}`) and does not say where: `… away from her face, onto the <bed / curtain / sofa>`, or let "
            f"her only hold the can (saker 12-24: Flow sprayed her own face). {OVERRIDE}=1 only when Fix wants it as written"
            for k, s in enumerate(spec.get("shots") or [], 1) for i, a in enumerate(s.get("actions") or [], 1)
            if (m := ACT_RE.search(str(a))) and not WHERE_RE.search(str(a)[m.end():])]


def hold(spec, title):
    """Adds HOLD to `extra` of every shot that does not spray. -> the shots it went into"""
    out = []
    for k, s in enumerate(spec.get("shots") or [], 1):
        if is_can(title) and not any(ACT_RE.search(str(a)) for a in s.get("actions") or []):
            s["extra"] = [*(s.get("extra") or []), HOLD]
            out.append(k)
    return out
