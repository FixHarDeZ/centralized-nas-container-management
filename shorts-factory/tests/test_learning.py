"""The self-learning loop: what massed feeds the picker and the writer (docs/adr/0019)."""
import asyncio
import os

os.environ.setdefault("MIMO_API_KEY", "test")
os.environ.setdefault("MIMO_BASE_URL", "https://example.invalid/v1")

import pytest
from app import learning, manifest
from app import script as script_gen


@pytest.fixture
def clips(tmp_path, monkeypatch):
    monkeypatch.setattr(manifest, "DIR", tmp_path / "clips")

    def make(title, category, views, percent=70.0, locale="th", day=7, video=True):
        clip = manifest.start(title, locale)
        manifest.add_script(clip, {"title": title, "category": category, "cards": [
            {"narration": f"hook ของ {title}"}]})
        if video:
            manifest.update(clip, video_id=f"v-{clip}", published=True)
        manifest.add_snapshot(clip, {"date": "2026-11-01", "age_days": day, "views": views, "percent": percent})
        return clip
    return make


def channel(make, extra=()):
    """30 ordinary clips: median views 1,000, median view percentage 70."""
    for i in range(15):
        make(f"เทค {i}", "เทค", 300)
    for i in range(15):
        make(f"ความรู้ {i}", "ความรู้รอบตัว", 1500)
    for args in extra:
        make(*args)


def test_nothing_before_the_gate(clips):
    for i in range(29):
        clips(f"คลิป {i}", "เทค", 5000)
    assert learning.lessons() is None
    assert learning.picker_note() == "" and learning.winning_lines() == []
    assert "29/30" in learning.report()


def test_hits_are_measured_against_the_channel_median(clips):
    channel(clips, [("วอลเลย์บอลไทย", "กีฬา", 90000), ("ธรรมดา", "กีฬา", 1500)])
    found = learning.lessons()
    assert found.clips == 32
    assert [c.title for c, _ in found.hits] == ["วอลเลย์บอลไทย"]
    assert found.hits[0][1] > 2


def test_one_category_cannot_fill_the_list(clips):
    channel(clips, [(f"วอลเลย์ {i}", "กีฬา", 90000 - i) for i in range(5)]
            + [("ลิซ่า", "บันเทิง", 5000)])
    titles = [c.title for c, _ in learning.lessons().hits]
    assert titles == ["วอลเลย์ 0", "วอลเลย์ 1", "วอลเลย์ 2", "ลิซ่า"]


def test_bait_with_no_retention_is_not_a_hit(clips):
    channel(clips, [("คลิกเบต", "เทค", 50000, 20.0)])
    assert learning.lessons().hits == []


def test_only_day7_published_clips_of_the_channel_count(clips):
    channel(clips, [("ยังไม่ครบ 7 วัน", "กีฬา", 90000, 70.0, "th", 3),
                    ("ไม่ได้อัป", "กีฬา", 90000, 70.0, "th", 7, False),
                    ("english hit", "tech", 90000, 70.0, "en")])
    assert learning.lessons().hits == []
    assert learning.lessons("en") is None


def test_categories_are_rated_by_median_lift(clips):
    channel(clips)
    found = learning.lessons()
    assert [row[0] for row in found.strong] == ["ความรู้รอบตัว"]
    assert [row[0] for row in found.weak] == ["เทค"]


def test_the_picker_sees_the_lessons(clips, monkeypatch):
    channel(clips, [("วอลเลย์บอลไทย", "กีฬา", 90000)])
    note = learning.picker_note()
    assert "วอลเลย์บอลไทย" in note and "หมวดที่คนดูน้อย: เทค" in note
    asked = []

    async def fake_say(client, messages, temperature, budget, model=None):
        asked.append(messages)
        return '{"topics": [{"topic": "โดรนส่งของ"}]}'

    monkeypatch.setattr(script_gen, "_client", lambda: None)
    monkeypatch.setattr(script_gen, "_say", fake_say)
    asyncio.run(script_gen.suggest_topics(
        [{"source": "yt", "term": "โดรน", "traffic": 1}], "th", covered=["เก่า"], learned=note))
    content = asked[0][-1]["content"]
    assert "โดรน" in content and "วอลเลย์บอลไทย" in content and "เก่า" in content


def test_the_writer_gets_titles_not_hooks(clips):
    """The hook is the Experiment's factor: both arms must not see winning hooks."""
    channel(clips, [("วอลเลย์บอลไทย", "กีฬา", 90000)])
    lines = learning.winning_lines()
    assert len(lines) == 1 and lines[0].startswith("วอลเลย์บอลไทย [กีฬา")
    assert "hook ของ" not in learning.picker_note() + "".join(lines)
    note = script_gen._context_note([], lines)
    assert "วอลเลย์บอลไทย" in note and "ไม่ใช่ลอกเนื้อหา" in note


def test_report_reads_plainly(clips):
    channel(clips, [("วอลเลย์บอลไทย", "กีฬา", 90000)])
    text = learning.report()
    assert "เรียนจาก 31 คลิป" in text and "1. วอลเลย์บอลไทย" in text
