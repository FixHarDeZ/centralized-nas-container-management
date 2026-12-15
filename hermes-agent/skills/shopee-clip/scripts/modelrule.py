#!/usr/bin/env python3
"""What the Flow model draws wrong, known before a board or a shot goes out. Stdlib only.

Omni 1.2 at 360p gets small print wrong (A/B 2026-12-14), so `advice()` points such a product at 720p: a warning in the
board's question, never a stop. The contact-move gates of Veo 3.1 Lite left with it (Fix 2026-12-15, git history).
"""
import re

# rigid products with a screen or small parts
RIGID_DETAIL_RE = re.compile(
    r"หัวชาร์จ|ชาร์จเจอร์|พาวเวอร์แบงค์|อะแดปเตอร์|ไขควง|สว่าน|ประแจ|คีม|รีโมท|นาฬิกา|หูฟัง|คีย์บอร์ด|เมาส์|"
    r"กล้อง|มือถือ|แท็บเล็ต|เราเตอร์|จอย|มีจอ|หน้าจอ|ดิจิทัล|เครื่องชั่ง|เครื่องวัด|มัลติมิเตอร์|"
    r"\b(?:chargers?|gan|power\s?banks?|adapters?|screwdrivers?|drills?|wrench(?:es)?|pliers|remotes?|"
    r"(?:smart)?watch(?:es)?|earbuds?|headphones?|keyboards?|mouse|cameras?|smartphones?|tablet\s?pc|"
    r"routers?|controllers?|display|screen|digital)\b", re.I)
# 360p A/B 2026-12-14: the Acer lost its numpad and the bezel logo read "ANAS". Products sold on keys / a screen / a label.
SMALL_PRINT_RE = re.compile(
    r"โน[้๊]?ตบุ[๊ํ]?[กค]|แล็ปท็?อป|คอมพิวเตอร์|คอมประกอบ|จอคอม|มอนิเตอร์|ทีวี|โทรศัพท์|เครื่องคิดเลข|หนังสือ|"
    r"วิตามิน|อาหารเสริม|เซรั่ม|กันแดด|แชมพู|(?<!สี)ครีม|"
    r"\b(?:notebooks?|laptops?|macbooks?|computers?|monitors?|televisions?|phones?|iphones?|calculators?|books?|"
    r"vitamins?|serums?|sunscreens?|shampoos?)\b", re.I)
# Veo reads "NO power strip" as a power strip (Google's guide: never write no/don't, describe what is there)
NEG_RE = re.compile(r"\b(?:no|not|never|without|don't|doesn't|nothing)\b|ห้าม|ไม่มี", re.I)


def negations(text):
    return len(NEG_RE.findall(text or ""))


def advice(product):
    """-> {"recommend": "omni"|"omni360", "why": [...]}: "omni" (720p) = sold on keys / a screen / fine parts / a label."""
    m = SMALL_PRINT_RE.search(product or "") or RIGID_DETAIL_RE.search(product or "")
    return {"recommend": "omni" if m else "omni360",
            "why": [f"small print / fine parts ({m.group(0)}): 360p draws them wrong"] if m else []}
