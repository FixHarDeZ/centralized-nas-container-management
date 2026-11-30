"""What this channel has learned from its own clips (docs/adr/0019).

Read from the Manifests alone: every published Clip's day-7 snapshot
(`manifest.day7`, written by app/snapshots.py) already holds its views and
average view percentage, so nothing here calls YouTube. That matters twice:
the old loop (`analytics.performance`, top 3 by retention) only ever saw the
last 50 uploads, which on 2026-11-30 started at 11-13 and held none of the
channel's ten biggest clips; and a Reports call per Topic would cost quota the
uploads need.

"Massed" means views against the channel's own median, not raw views, so a
quiet month does not read as failure. The retention guardrail of ADR 0004 is
kept the other way round: a clip that pulled views but lost its viewers early
(bait) is not held up as an example.

Two consumers, one table:
- the Topic picker (`script.suggest_topics(learned=)`) is told which
  categories and formats pull views here, to rank this round's trends;
- the writer (`script.generate(winners=)`) gets the hits' titles as a model
  of angle and framing. Hook text is left out on purpose: the hook is the
  running Experiment's factor (app/experiment.py), and showing both arms the
  same winning hooks would pull them together.

Before the Gate (ADR 0004: 30 measured clips per channel) every function
returns nothing, exactly as before.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass

from app import analytics, locales, manifest

# Clips at or above this multiple of the channel's median views are hits.
HIT_LIFT = 2.0
# A hit must keep at least this share of the channel's median view percentage:
# below it, the views came from a title people did not watch (ADR 0004).
RETENTION_FLOOR = 0.8
# How many hits the prompts see, and at most how many from one category:
# on 2026-11-30 six of the Thai top eight were women's volleyball, and a list
# that is one subject teaches the picker that subject, not what made it work.
TOP_HITS = 8
PER_CATEGORY = 3
# A category is only judged with this many measured clips behind it.
MIN_CATEGORY = 5
STRONG, WEAK = 1.3, 0.6


@dataclass(frozen=True)
class Clip:
    title: str
    category: str
    views: int
    percent: float
    created: str


@dataclass(frozen=True)
class Lessons:
    clips: int
    median_views: float
    median_percent: float
    hits: list[tuple[Clip, float]]          # (clip, lift), best first
    strong: list[tuple[str, float, int]]    # (category, lift, clips)
    weak: list[tuple[str, float, int]]


def measured(locale: str = locales.DEFAULT) -> list[Clip]:
    """Every published Clip of this channel with a day-7 snapshot and a Script."""
    out = []
    for record in manifest.load_all():
        if (record.get("locale") or locales.DEFAULT) != locale or not record.get("video_id"):
            continue
        snapshot = manifest.day7(record)
        scripts = record.get("scripts") or []
        script = (scripts[-1].get("script") or {}) if scripts else {}
        title = script.get("title") or record.get("topic") or ""
        if not snapshot or not title:
            continue
        out.append(Clip(title=title[:80], category=str(script.get("category") or "").strip(),
                        views=int(snapshot.get("views") or 0),
                        percent=float(snapshot.get("percent") or 0),
                        created=str(record.get("created_at") or "")[:10]))
    return out


def lessons(locale: str = locales.DEFAULT) -> Lessons | None:
    """The table both prompts are written from, or None before the Gate."""
    clips = measured(locale)
    if len(clips) < analytics.GATE_CLIPS:
        return None
    median_views = statistics.median(c.views for c in clips) or 1
    median_percent = statistics.median(c.percent for c in clips)
    ranked = sorted(((c, c.views / median_views) for c in clips
                     if c.views >= HIT_LIFT * median_views
                     and c.percent >= RETENTION_FLOOR * median_percent),
                    key=lambda pair: pair[0].views, reverse=True)
    hits, taken = [], {}
    for clip, lift in ranked:
        if taken.get(clip.category, 0) >= PER_CATEGORY:
            continue
        taken[clip.category] = taken.get(clip.category, 0) + 1
        hits.append((clip, lift))
        if len(hits) == TOP_HITS:
            break
    groups: dict[str, list[int]] = {}
    for c in clips:
        if c.category:
            groups.setdefault(c.category, []).append(c.views)
    rated = sorted(((name, statistics.median(views) / median_views, len(views))
                    for name, views in groups.items() if len(views) >= MIN_CATEGORY),
                   key=lambda row: row[1], reverse=True)
    return Lessons(clips=len(clips), median_views=median_views, median_percent=median_percent,
                   hits=hits,
                   strong=[row for row in rated if row[1] >= STRONG],
                   weak=[row for row in rated if row[1] <= WEAK])


def _categories(rows: list[tuple[str, float, int]]) -> str:
    return ", ".join(f"{name} (×{lift:.1f}, {n} คลิป)" for name, lift, n in rows)


PICKER_NOTE = {
    "th": ("สิ่งที่ช่องนี้เรียนจากยอดวิววันที่ 7 ของคลิปตัวเอง {clips} คลิป "
           "(ค่ากลาง {median:,.0f} วิว):\n{body}\n"
           "ใช้ข้อมูลนี้จัดลำดับกระแสรอบนี้: กระแสที่เข้าหมวดหรือมุมเล่าแบบที่คนดูมาก ให้เสนอก่อน "
           "และเขียนหัวข้อในโครงแบบคลิปที่แมส (ไม่ใช่เรื่องเดิม — กติกาห้ามซ้ำคลิปที่ทำแล้วยังใช้เหมือนเดิม) "
           "หมวดที่คนดูน้อยยังเสนอได้ถ้ากระแสแรงจริง และทุกหัวข้อยังต้องเป็นเรื่องที่เพิ่งเกิด"),
    "en": ("What this channel learned from the day-7 views of its own {clips} clips "
           "(median {median:,.0f} views):\n{body}\n"
           "Use it to rank this round's trends: put trends that fit the categories or angles "
           "people watch here first, and frame topics the way the hits are framed (not the same "
           "subject — the do-not-repeat rule still applies). A weak category is still fine when "
           "the trend is genuinely big, and every topic must still be about something new."),
}
PICKER_LINES = {
    "th": ("หมวดที่คนดูมากกว่าค่ากลาง: {}", "หมวดที่คนดูน้อย: {}",
           "คลิปที่แมสที่สุด (ดูมุมเล่าและโครงหัวข้อ):"),
    "en": ("Categories above the median: {}", "Categories well below it: {}",
           "The biggest hits (look at the angle and framing):"),
}


def picker_note(locale: str = locales.DEFAULT) -> str:
    """The block the Topic picker reads after the trend listing; "" before the Gate."""
    found = lessons(locale)
    if not found or not (found.hits or found.strong or found.weak):
        return ""
    strong, weak, hits = PICKER_LINES.get(locale, PICKER_LINES["en"])
    body = []
    if found.strong:
        body.append(strong.format(_categories(found.strong)))
    if found.weak:
        body.append(weak.format(_categories(found.weak)))
    if found.hits:
        body.append(hits)
        unit = "วิว" if locale == "th" else "views"
        body += [f"- {c.title} [{c.category or '-'}] {c.views:,} {unit} (×{lift:.1f})"
                 for c, lift in found.hits]
    template = PICKER_NOTE.get(locale, PICKER_NOTE["en"])
    return template.format(clips=found.clips, median=found.median_views, body="\n".join(body))


def winning_lines(locale: str = locales.DEFAULT) -> list[str]:
    """The hits as the writer sees them: title, category and how far above median."""
    found = lessons(locale)
    if not found:
        return []
    return [f"{c.title} [{c.category or '-'} · {c.views:,} วิว ×{lift:.1f}]" for c, lift in found.hits]


def report(locale: str = locales.DEFAULT) -> str:
    """`/learn`: what the bot is feeding its own prompts, in plain words."""
    found = lessons(locale)
    label = locales.get(locale)["label"]
    if not found:
        have = len(measured(locale))
        return (f"🧠 {label}: ยังไม่เรียน — มีคลิปที่วัดวันที่ 7 แล้ว {have}/{analytics.GATE_CLIPS} "
                "(docs/adr/0004)")
    lines = [f"🧠 {label}: เรียนจาก {found.clips} คลิป · ค่ากลาง {found.median_views:,.0f} วิว "
             f"· ดูจบเฉลี่ย {found.median_percent:.0f}%",
             f"คลิปแมส = วิว ≥{HIT_LIFT:g}× ค่ากลาง และดูจบ ≥{RETENTION_FLOOR:.0%} ของค่ากลาง"]
    if found.strong:
        lines.append("✅ หมวดที่ได้ผล: " + _categories(found.strong))
    if found.weak:
        lines.append("⚠️ หมวดที่คนดูน้อย: " + _categories(found.weak))
    if found.hits:
        lines.append("🔥 คลิปแมส (ป้อนเข้าตัวเลือกหัวข้อ + ตอนเขียนสคริปต์):")
        lines += [f"{i}. {c.title} — {c.views:,} วิว ×{lift:.1f} · {c.percent:.0f}% · {c.created}"
                  for i, (c, lift) in enumerate(found.hits, 1)]
    else:
        lines.append("ยังไม่มีคลิปที่ผ่านเกณฑ์แมส")
    return "\n".join(lines)
