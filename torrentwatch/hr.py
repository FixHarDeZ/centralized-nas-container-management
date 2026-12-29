"""bearbit.org Hit & Run monitor.

Site rules (myhr.php): every downloaded file must seed 48.0 hours. Timeline per
file is download-done → 24h ผ่อนผัน (pause) → เตือน (warn) → ผิด (hit) at 168h.
22 pending violations lock downloading (class base 18 + 4 long-standing member bonus).

Only the parser lives here — fetching is scraper.fetch_hr_html() (myhr.php is
served as windows-874, which is Python's cp874).
"""

import hashlib
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import config
from bs4 import BeautifulSoup

_TZ = ZoneInfo(config.TZ)

HR_WINDOW_H = 168.0  # total hours from download-done to violation
HR_CAP = 22  # pending violations that lock downloading — per account, shown on myhr.php

# Badge class → meaning. Unknown classes fall through as-is (site may add more).
STATE_LABELS = {
    "hit": "ผิด (H&R)",
    "warn": "เตือน",
    "ok": "กำลัง seed",
    "pause": "ผ่อนผัน",
}

_NUM = re.compile(r"-?[\d.]+")


def _num(text: str) -> float | None:
    m = _NUM.search((text or "").replace(",", ""))
    return float(m.group(0)) if m else None


# "t gd" is the File Guardian game table printed above the H&R one (since 2026-12-29).
_HR_TABLE = "table.t:not(.gd)"


def parse_hr(html: str) -> list[dict]:
    """Parse myhr.php into row dicts. Columns (verified 2026-07-26):
    0 title (+details.php?id=) · 1 finished · 2 "3.0 ชม. / 48.0 ชม." ·
    3 remaining · 4 "180.4 ชม. ที่แล้ว" · 5 status badge span.bd.<state>
    """
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one(_HR_TABLE)
    if not table:
        return []

    now = datetime.now(_TZ)
    rows: list[dict] = []
    for tr in table.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) < 6:
            continue  # header row

        badge = tds[5].find("span", class_="bd")
        classes = badge.get("class", []) if badge else []
        state = next((c for c in classes if c != "bd"), "")

        a = tds[0].find("a", href=True)
        site_id = ""
        if a:
            m = re.search(r"[?&]id=(\d+)", a["href"])
            site_id = m.group(1) if m else ""

        finished_at = tds[1].get_text(" ", strip=True)
        finished_dt = None
        try:
            finished_dt = datetime.strptime(
                finished_at[:16],
                "%Y-%m-%d %H:%M",
            ).replace(tzinfo=_TZ)
        except ValueError:
            pass

        last_seen_txt = tds[4].get_text(strip=True)
        progress = tds[2].get_text(" ", strip=True)
        seeded_h, _, target_h = progress.partition("/")
        remaining_h = _num(tds[3].get_text(strip=True))

        # slack = hours of leeway left after seeding out the remaining requirement.
        # Negative = deadline can no longer be met even if seeding starts now.
        slack_h = None
        deadline = None
        if finished_dt and remaining_h is not None:
            deadline = finished_dt + timedelta(hours=HR_WINDOW_H)
            slack_h = (deadline - now).total_seconds() / 3600 - remaining_h

        rows.append(
            {
                "site_id": site_id,
                "title": (a.get_text(strip=True) if a else tds[0].get_text(strip=True)),
                "finished_at": finished_at,
                "seeded_h": _num(seeded_h),
                "target_h": _num(target_h),
                "remaining_h": remaining_h,
                "last_seen_h": _num(last_seen_txt),
                # "กำลังนับอยู่" = client is announcing right now. Distinct from an
                # unparseable cell, which also yields last_seen_h=None.
                "seeding_now": "กำลังนับ" in last_seen_txt,
                "state": state,
                "state_label": STATE_LABELS.get(state, state),
                "deadline": deadline.strftime("%d/%m %H:%M") if deadline else "",
                "slack_h": slack_h,
            },
        )
    return rows


_PAGE_HEAD = re.compile(r"สถานะ\s*Hit\s*&\s*Run\s*ของฉัน")
_PAGE_TAIL = re.compile(r"Hit\s*&\s*Run\s*คืออะไร")  # printed below the file table
_TORRENT_LINK = re.compile(r"(?<!user)details\.php\?(?:[^#]*&)?id=\d")


def is_empty_page(html: str) -> bool:
    """True when this really is myhr.php with nothing left to seed.

    parse_hr returns [] for that and equally for an error page, a cut-off body or a
    changed layout, and the two must not be confused: one means every file cleared,
    the other means nothing. So the page has to prove itself — heading above the
    table and section below it both present — and hold no torrent link at all, which
    is what a table we merely failed to parse would still have. File Guardian links do not count:
    that table lists files the user helps seed, whether or not they owe anything.

    Matched on extracted text: the site sends its Thai as numeric entities. Its
    "ไม่มี H&R ค้าง" banner is no use here, it shows while files are still listed.
    """
    soup = BeautifulSoup(html or "", "html.parser")
    links = (a for a in soup.find_all("a", href=True) if not a.find_parent("table", class_="gd"))
    if any(_TORRENT_LINK.search(a["href"]) for a in links):
        return False
    text = soup.get_text(" ")
    return bool(_PAGE_HEAD.search(text) and _PAGE_TAIL.search(text)) and not parse_hr(html)


UNREADABLE = "อ่านหน้า myhr.php ไม่ออก (หน้าเว็บอาจเปลี่ยน)"


def summarize(rows: list[dict], slack_threshold_h: float = 24.0) -> dict:
    """Split rows into what needs a push and what is merely informational.

    `ok` = still seeding, never alerted. `pause`/`warn` alert only once slack drops
    under the threshold, otherwise 7 rows sit in `warn` for five days and the push
    becomes noise.
    """
    hits = [r for r in rows if r["state"] == "hit"]
    risky = [
        r
        for r in rows
        if r["state"] in ("warn", "pause")
        and r["slack_h"] is not None
        and r["slack_h"] < slack_threshold_h
    ]
    risky.sort(key=lambda r: r["slack_h"])
    return {
        "rows": rows,
        "hits": hits,
        "risky": risky,
        "hit_count": len(hits),
        "seeding_count": sum(1 for r in rows if r["state"] == "ok"),
        "cap": HR_CAP,
    }


def _fmt_h(v: float | None) -> str:
    return "?" if v is None else f"{v:.1f}"


def format_message(summary: dict) -> str:
    """Plain-text push body shared by LINE and Telegram."""
    risky, hits = summary["risky"], summary["hits"]
    lines = [
        f"⚠️ bearbit H&R — เสี่ยงหลุด {len(risky)} รายการ"
        f" (ผิดแล้ว {summary['hit_count']}/{summary['cap']}, กำลัง seed {summary['seeding_count']})\n",
    ]
    for r in risky[:10]:
        # badges is filled by db.attach_badges — absent when the file predates the
        # listing scrape, so the line is dropped rather than left blank.
        badge_line = f"   {r['badges']}\n" if r.get("badges") else ""
        lines.append(
            f"🎬 {r['title'][:70]}\n"
            f"{badge_line}"
            f"   ⏳ seed {_fmt_h(r['seeded_h'])}/{_fmt_h(r['target_h'])} ชม."
            f" · ขาดอีก {_fmt_h(r['remaining_h'])} ชม.\n"
            f"   ⌛ เหลือเวลา {_fmt_h(r['slack_h'])} ชม. (ครบกำหนด {r['deadline']})\n"
            f"   📡 ระบบเห็นล่าสุด {_fmt_h(r['last_seen_h'])} ชม. ที่แล้ว",
        )
    if len(risky) > 10:
        lines.append(f"...และอีก {len(risky) - 10} รายการ")
    if hits:
        lines.append(
            f"\n🔴 ผิดแล้ว {len(hits)} ไฟล์ — ปลดล็อกด้วย seed bonus ที่ /myhr.php",
        )
    return "\n".join(lines)


def format_report(summary: dict) -> str:
    """Daily status report — every file on myhr.php, not only the at-risk ones.

    format_message() is the alert: risky rows only, de-duped, silent when nothing is
    wrong. This one is the opposite — it always says something, so "no message today"
    reads as a broken reader rather than as good news. Capped at 25 rows to stay under
    Telegram's 4096-char limit.
    """
    rows = sorted(
        summary["rows"],
        # worst first: hits, then the least slack. None slack sorts last, not first.
        key=lambda r: (r["state"] != "hit", r["slack_h"] if r["slack_h"] is not None else 1e9),
    )
    lines = [
        f"📋 รายงาน H&R ประจำวัน — {len(rows)} รายการ"
        f" (เสี่ยง {len(summary['risky'])}, ผิดแล้ว {summary['hit_count']}/{summary['cap']},"
        f" seed ครบ {summary['seeding_count']})\n",
    ]
    for r in rows[:25]:
        lines.append(
            f"[{r['state_label']}] {r['title'][:60]}\n"
            f"   seed {_fmt_h(r['seeded_h'])}/{_fmt_h(r['target_h'])} ชม."
            f" · ขาดอีก {_fmt_h(r['remaining_h'])} ชม."
            f" · เหลือเวลา {_fmt_h(r['slack_h'])} ชม.",
        )
    if len(rows) > 25:
        lines.append(f"...และอีก {len(rows) - 25} รายการ")
    if not rows:
        lines.append("ไม่มีไฟล์ที่ติด H&R — ว่างทั้งหมด")
    return "\n".join(lines)


def fix_candidates(rows: list[dict], stale_h: float = 24.0, limit: int = 5) -> list[dict]:
    """Rows worth re-adding to Download Station: warned, still savable, and the
    tracker has not seen our client for `stale_h` hours (= the DS task is gone).

    seeding_now rows are announcing right now — re-adding them would duplicate a
    live task. A None last_seen_h with seeding_now=False means the cell did not
    parse, which is not proof of staleness, so it never qualifies either.
    """
    out = [
        r
        for r in rows
        if r["state"] == "warn"
        and not r.get("seeding_now")
        and r["last_seen_h"] is not None
        and r["last_seen_h"] > stale_h
        and (r["remaining_h"] or 0) > 0
        and r["site_id"]
    ]
    # inf, not the raw value: two None slacks would compare None < None -> TypeError
    out.sort(key=lambda r: r["slack_h"] if r["slack_h"] is not None else float("inf"))
    return out[:limit]


def is_cleared(row: dict) -> bool:
    """True once the file has seeded its full requirement."""
    if row["seeded_h"] is None or row["target_h"] is None:
        return False
    # an unparsed remaining_h must not read as 0 — this gates the "cleared" push
    return row["seeded_h"] >= row["target_h"] or (
        row["remaining_h"] is not None and row["remaining_h"] <= 0
    )


def was_cleared(snap: dict, tolerance_h: float = 2.0, now: datetime | None = None) -> bool:
    """True when a row that dropped off myhr.php had finished its obligation.

    bearbit removes a row once the 48h is served, but the page is read twice a day,
    so the final "48.0/48.0" sighting is usually missed. The file keeps seeding after
    that sighting, so the hours elapsed since count against what it still owed — a
    flat tolerance cannot, and silently wrote off everything between 2 and 12 hours
    short. `tolerance_h` remains on top of that for parse skew. A `hit` row has
    already violated, so its disappearance means something else entirely, and a row
    that is still behind after the credit is abandoned, not cleared — it must never
    reach the (permanent) delete prompt.
    """
    if snap.get("state") == "hit":
        return False
    if is_cleared(snap):
        return True
    if snap.get("remaining_h") is None:
        return False
    credit = min(_hours_since(snap.get("seen_at"), now), _MAX_CREDIT_H)
    return snap["remaining_h"] - credit <= tolerance_h


# One 12h round plus jitter. A snapshot older than that means the reader was broken
# (failed fetch skips the re-snapshot entirely), not that the file kept seeding — and
# an uncapped credit would clear every vanished row, `state` included: a row that went
# `hit` during the outage still reads `warn` in the stale snapshot.
_MAX_CREDIT_H = 13.0


def _hours_since(ts: str | None, now: datetime | None = None) -> float:
    """Hours between an ISO timestamp and now — 0 when it is missing or unreadable."""
    if not ts:
        return 0.0
    try:
        seen = datetime.fromisoformat(ts)
    except ValueError:
        return 0.0
    if seen.tzinfo is None:
        seen = seen.replace(tzinfo=_TZ)
    return max(0.0, ((now or datetime.now(_TZ)) - seen).total_seconds() / 3600)


def digest(summary: dict) -> str:
    """Stable fingerprint of the actionable set — used to skip identical daily pushes."""
    key = "|".join(
        sorted(f"{r['site_id']}:{r['state']}" for r in summary["risky"] + summary["hits"])
    )
    return hashlib.sha1(key.encode()).hexdigest()[:16]


if __name__ == "__main__":
    # Synthetic page in the real myhr.php shape, encoded/decoded as cp874 to pin
    # the encoding contract (bearbit sends windows-874; httpx claims utf-8).
    _now = datetime.now(_TZ)

    def _ago(h: float) -> str:
        return (_now - timedelta(hours=h)).strftime("%Y-%m-%d %H:%M")

    # finished-hours-ago chosen so slack is unambiguous: warn is past saving,
    # pause has a whole fresh window left.
    _rows = [
        (_ago(200), "3.0 ชม. / 48.0 ชม.", "45.0 ชม.", "180.4 ชม. ที่แล้ว", "hit"),
        (_ago(160), "23.5 ชม. / 48.0 ชม.", "24.5 ชม.", "0.3 ชม. ที่แล้ว", "warn"),
        (_ago(100), "10.0 ชม. / 48.0 ชม.", "38.0 ชม.", "0.2 ชม. ที่แล้ว", "ok"),
        (_ago(2), "1.0 ชม. / 48.0 ชม.", "47.0 ชม.", "0.1 ชม. ที่แล้ว", "pause"),
        # stale warn = DS task gone, the auto-fix target
        (_ago(160), "23.5 ชม. / 48.0 ชม.", "24.5 ชม.", "30.0 ชม. ที่แล้ว", "warn"),
        # same numbers but the client is announcing — must never be re-added
        (_ago(160), "23.5 ชม. / 48.0 ชม.", "24.5 ชม.", "กำลังนับอยู่", "warn"),
        # fully seeded, waiting to drop off the page
        (_ago(60), "48.0 ชม. / 48.0 ชม.", "0.0 ชม.", "0.1 ชม. ที่แล้ว", "ok"),
        # two stale warns with an unreadable "finished" cell: slack_h is None for
        # both, which used to make the candidate sort compare None < None
        ("-", "23.5 ชม. / 48.0 ชม.", "24.5 ชม.", "30.0 ชม. ที่แล้ว", "warn"),
        ("-", "23.5 ชม. / 48.0 ชม.", "24.5 ชม.", "31.0 ชม. ที่แล้ว", "warn"),
        # unreadable "remaining": must not read as 0 and look cleared
        (_ago(160), "23.5 ชม. / 48.0 ชม.", "-", "0.3 ชม. ที่แล้ว", "ok"),
    ]
    _rows = [(f"200000{i + 1}", *r) for i, r in enumerate(_rows)]
    _html = '<table class="t"><tr><th>ชื่อ</th><th>เสร็จ</th><th>seed</th><th>ขาด</th><th>เห็นล่าสุด</th><th>สถานะ</th></tr>'
    for _id, _fin, _prog, _rem, _seen, _st in _rows:
        _html += (
            f'<tr><td><a href="details.php?id={_id}">เรื่องทดสอบ {_id}</a></td>'
            f'<td class="muted">{_fin}</td><td>{_prog}</td><td>{_rem}</td>'
            f'<td>{_seen}</td><td><span class="bd {_st}">x</span></td></tr>'
        )
    _html += "</table>"
    _parsed = parse_hr(_html.encode("cp874").decode("cp874"))

    assert len(_parsed) == 10, _parsed
    assert [r["state"] for r in _parsed[:4]] == ["hit", "warn", "ok", "pause"]
    assert _parsed[0]["site_id"] == "2000001"
    assert "เรื่องทดสอบ" in _parsed[0]["title"], _parsed[0]["title"]
    # Column sanity: remaining == target - seeded, catches column reordering
    for r in _parsed:
        if r["remaining_h"] is None:
            continue
        assert abs(r["target_h"] - r["seeded_h"] - r["remaining_h"]) < 0.05, r

    _s = summarize(_parsed, slack_threshold_h=24.0)
    assert _s["hit_count"] == 1
    assert _s["seeding_count"] == 3
    # ok is never risky; pause with 47h to seed and a fresh 168h window has slack
    assert {r["site_id"] for r in _s["risky"]} == {"2000002", "2000005", "2000006"}, _s["risky"]

    _c = fix_candidates(_parsed, stale_h=24.0)
    # only the stale warn row: 2000002 was seen 0.3h ago, 2000006 is announcing,
    # 2000001 already violated, 2000004 is still in the grace window
    # 2000008/2000009 have no slack at all, so they sort last instead of raising
    assert [r["site_id"] for r in _c] == ["2000005", "2000008", "2000009"], _c
    # unreadable remaining_h is not "0 left"
    assert _parsed[9]["remaining_h"] is None and not is_cleared(_parsed[9])
    assert _parsed[5]["seeding_now"] is True and _parsed[5]["last_seen_h"] is None
    assert _parsed[4]["seeding_now"] is False
    assert is_cleared(_parsed[6]) and not is_cleared(_parsed[1])
    # vanishing: fully seeded and "2h short at last sighting" both count as done,
    # a warn row still owing 24.5h does not, and a hit row never does
    assert was_cleared(_parsed[6])
    assert was_cleared({"state": "ok", "seeded_h": 46.0, "target_h": 48.0, "remaining_h": 2.0})
    assert not was_cleared(_parsed[1])
    assert not was_cleared({**_parsed[6], "state": "hit"})
    assert not was_cleared({"state": "ok", "seeded_h": 40.0, "target_h": 48.0, "remaining_h": None})
    # elapsed time since the last sighting pays down what was still owed: rounds are
    # 12h apart, so 5h short half a day ago is done — 20h short is not
    _now = datetime.now(_TZ)
    _seen = (_now - timedelta(hours=12)).isoformat(timespec="seconds")
    assert was_cleared(
        {"state": "warn", "seeded_h": 43.0, "target_h": 48.0, "remaining_h": 5.0, "seen_at": _seen},
        now=_now,
    )
    assert not was_cleared(
        {"state": "warn", "seeded_h": 28.0, "target_h": 48.0, "remaining_h": 20.0, "seen_at": _seen},
        now=_now,
    )
    # a missing/unreadable seen_at falls back to the old flat-tolerance behaviour
    assert not was_cleared(
        {"state": "ok", "seeded_h": 43.0, "target_h": 48.0, "remaining_h": 5.0, "seen_at": "junk"}
    )
    # credit is capped at one round: a stale snapshot from a broken reader must not
    # clear a row that owed 20h, however old it is
    assert not was_cleared(
        {
            "state": "warn",
            "seeded_h": 28.0,
            "target_h": 48.0,
            "remaining_h": 20.0,
            "seen_at": (_now - timedelta(hours=60)).isoformat(timespec="seconds"),
        },
        now=_now,
    )
    assert digest(_s) == digest(summarize(parse_hr(_html)))

    # empty page: real only with both headings and no torrent link. Entity-encoded
    # like the site sends it, with the profile link every page carries.
    def _page(body: str, tail: str = "<h2>📖 Hit &amp; Run คืออะไร?</h2>") -> str:
        raw = f'<a href=userdetails.php?id=5>x</a><h1>🚂 สถานะ Hit & Run ของฉัน</h1>{body}{tail}'
        return raw.encode("ascii", "xmlcharrefreplace").decode()

    assert is_empty_page(_page(""))
    assert is_empty_page(_page('<table class="t"><tr><th>ไฟล์</th></tr></table>'))
    assert not is_empty_page(_page(_html))
    assert not is_empty_page(_page(_html.replace('class="t"', 'class="new"')))  # layout changed
    assert not is_empty_page(_page("", tail=""))  # body cut off
    assert not is_empty_page("<html>502 Bad Gateway</html>") and not is_empty_page("")
    # 2026-12-29: a File Guardian table (class "t gd") now sits above the real one and
    # links torrents that carry no H&R debt. It must be neither parsed nor counted.
    _gd = (
        '<table class="t gd"><tr><th>ไฟล์</th></tr><tr><td><a href="details.php?id=9">g</a></td>'
        "<td>388</td><td>6</td><td>7 / 24 ชม.</td><td>อีก 17 ชม.</td></tr></table>"
    )
    assert [r["site_id"] for r in parse_hr(_page(_gd + _html))] == [r["site_id"] for r in _parsed]
    assert is_empty_page(_page(_gd))
    assert not is_empty_page(_page(_gd + _html))
    assert not is_empty_page(_page(_gd + _html.replace('class="t"', 'class="new"')))
    assert "H&R" in format_message(_s)
    # badges are injected by db.attach_badges; the risky lines must carry them
    # through without disturbing the rest of the block
    _s["risky"][0]["badges"] = "👤 u  ·  🆓 FREE 100%"
    assert "\n   👤 u  ·  🆓 FREE 100%\n" in format_message(_s), format_message(_s)
    # the daily report lists every row, worst first — not only the risky subset
    _rep = format_report(_s)
    assert f"{len(_s['rows'])} รายการ" in _rep, _rep
    for _r in _s["rows"]:
        assert _r["title"][:60] in _rep, (_r["title"], _rep)
    if _s["hits"]:
        _first = _rep.split("\n")[2]  # header + blank line, then the first row
        assert _s["hits"][0]["title"][:60] in _first, _rep
    assert "รายการ" in format_report({**_s, "rows": [], "risky": [], "hits": []})

    print("hr self-check OK:", {k: _s[k] for k in ("hit_count", "seeding_count")})
