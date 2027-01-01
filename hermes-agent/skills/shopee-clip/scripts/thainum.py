"""Numbers as they are SPOKEN in Thai, for lining up a script with a Whisper transcript.

ps2-hdd-175 (2026-11-24): the line "เลือกได้ 175 225 275 เกม" broke the subtitles twice.
- post_presenter.norm() mapped only the whole tokens 0..10 to words and then kept letters only, so "175,225,275"
  normalised to "" — the phrase had no characters to align, its subtitle got a zero-width slot after the speech,
  and "เลือกได้" stayed on screen for 4 s while she read the numbers.
- gen_vo_natural.align_bounds() weighed each phrase by its `say` length (Thai words: "หนึ่งร้อยเจ็ดสิบห้า" =
  19 chars) against Whisper's text ("175" = 3 chars), so every boundary estimate after the numbers slid early
  (sub 1 ended at 1.38 s; she spoke it until 3.55 s).
Whisper also splits a number across word tokens (" 22" + "5", " 27" + "5"): `merge_digit_tokens` joins them.

Both sides of an alignment go through `digits_to_thai`, so it only has to be consistent, not perfect Thai
grammar. Comma rule: one comma, or a 1-2 digit first group = thousands (1,290 / 12,000 / 2,500,000); two or more
commas after a 3-digit group = a LIST read number by number (175,225,275). Thai digits (U+0E50-0E59) count.
"""
import re
import unicodedata

DIG = ["ศูนย์", "หนึ่ง", "สอง", "สาม", "สี่", "ห้า", "หก", "เจ็ด", "แปด", "เก้า"]
POS = ["", "สิบ", "ร้อย", "พัน", "หมื่น", "แสน"]
THAI_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")
NUM = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?%?")
DIGITISH = re.compile(r"^[\d,.]+%?$")


def _below_million(n):
    s, out = str(n), []
    for i, ch in enumerate(s):
        d, p = int(ch), len(s) - i - 1
        if d == 0:
            continue
        if p == 1:
            out.append({1: "สิบ", 2: "ยี่สิบ"}.get(d, DIG[d] + "สิบ"))
        elif p == 0 and d == 1 and n > 10:
            out.append("เอ็ด")
        else:
            out.append(DIG[d] + POS[p])
    return "".join(out)


def int_to_thai(n):
    """175 -> หนึ่งร้อยเจ็ดสิบห้า, 21 -> ยี่สิบเอ็ด, 2_500_000 -> สองล้านห้าแสน."""
    if n == 0:
        return DIG[0]
    if n >= 1_000_000:
        hi, lo = divmod(n, 1_000_000)
        return int_to_thai(hi) + "ล้าน" + (_below_million(lo) if lo else "")
    return _below_million(n)


def read_number(tok):
    """One numeric token as spoken: '1,290' / '2.5' / '97%' / '175,225,275' (a list)."""
    pct = tok.endswith("%")
    tok = tok.rstrip("%")
    groups = tok.split(".")[0].split(",")
    if len(groups) > 2 and len(groups[0]) == 3:               # 175,225,275 = three numbers
        words = "".join(int_to_thai(int(g)) for g in groups)
    else:
        whole, _, frac = tok.replace(",", "").partition(".")
        words = int_to_thai(int(whole)) + ("จุด" + "".join(DIG[int(c)] for c in frac) if frac else "")
    return words + ("เปอร์เซ็นต์" if pct else "")


def digits_to_thai(text):
    """Every number in `text` replaced by its spoken Thai words (the rest unchanged)."""
    return NUM.sub(lambda m: read_number(m.group()), text.translate(THAI_DIGITS))


def spoken_len(text):
    """Letters a line is spoken with: numbers read out, spaces / punctuation / digits gone."""
    return sum(1 for c in digits_to_thai(text) if unicodedata.category(c)[0] in "LM")


def merge_digit_tokens(words):
    """[(text, t0, t1)] -> the same with a number Whisper split over tokens (' 22', '5') joined into one.
    A token that starts with a space starts a new word; a digit token glued to a digit token is one number."""
    out = []
    for text, t0, t1 in words:
        tok = text.translate(THAI_DIGITS)
        if out and DIGITISH.match(tok.strip() or "x") and not tok[:1].isspace() \
                and DIGITISH.match(out[-1][0].strip() or "x"):
            prev = out.pop()
            out.append((prev[0] + tok, prev[1], t1))
            continue
        out.append((tok, t0, t1))
    return out


# ---------------------------------------------------------------- display (subtitles show digits)
UNITS = sorted("""ปี เดือน วัน สัปดาห์ อาทิตย์ ชั่วโมง นาที วินาที วิ กรัม กิโลกรัม กิโล มิลลิกรัม มก มิลลิลิตร มล ลิตร ซอง
ชิ้น ขวด กล่อง หลอด แพ็ค แพ็ก ชุด คู่ อัน ตัว คน ครั้ง เท่า สี รส แบบ ช่อง ด้าน ขนาด ระดับ โหมด เกม นิ้ว เซนติเมตร
ซม เมตร วัตต์ องศา ปุ่ม ข้อ ใบ แผ่น ม้วน เม็ด แคปซูล ลูก ช่อ ห้อง ชั้น เครื่อง มิติ ก้อน""".split(), key=len, reverse=True)
NUM_WORDS = re.compile("((?:หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|ยี่|สิบ|เอ็ด|ร้อย|พัน|หมื่น)+)(?=(?:"
                       + "|".join(UNITS) + "))")
# a subtitle break here cuts one thing in two. akam-4g-solar-cam 2026-12-24: "4G 2 / เลนส์ 3 จอ" and "แต่ไม่ / อยากเดินสายไฟ";
# wireless-mic-amp: "บลูทูธ / 5.4 เสียงดังใส"
COUNTED = (*UNITS, "เลนส์", "จอ", "ล้าน", "แสน", "หมื่น", "พัน", "ร้อย", "พอร์ต", "โวลต์", "แอมป์", "เปอร์เซ็นต์", "บาท", "กิกะ", "เมกะ", "หัว",
           "ใบพัด", "แกน", "ไมค์", "เฟรม", "มม")
COUNTED_RE = re.compile("(?:" + "|".join(sorted(map(re.escape, COUNTED), key=len, reverse=True)) + r")(?!\s*(?:นี้|นั้น|ไหน))")   # LGA 1700 / กล่องนี้
NOT_RE = re.compile(r"(?:^|[^\u0e40-\u0e44])(?:(?<!หรือ)ไม่|อย่า|ห้าม)$")
VERSION_RE = re.compile(r"(?:บลูทูธ|เวอร์ชัน|เวอร์ชั่น|รุ่น|ไวไฟ|เจน)$")
# msi-rtx5070ti-ventus-hands 2026-12-25: "MSI RTX 5070 / Ti สามพัดลมครบ"; advice-pc-i439: "… i5 / 14400F". Thai letters count as \w, so no \b
MODEL_TAIL_RE = re.compile(r"(?:Ti|SUPER|Pro|Max|Plus|Ultra|XTX?|Lite)(?![A-Za-z0-9])(?!\s+(?:PC|Controller)(?![A-Za-z]))", re.I)
SERIES_RE = re.compile(r"(?:^|[^A-Za-z])(?:RTX|GTX|RX|Ryzen(?:\s?[3579])?|i[3579])$", re.I)


# «…ฟันศัตรูเป็นร้อยๆ / ตัวต้องมาดูเกมนี้ค่ะ» (hwaoc-1226 2026-12-26): the count ends in ๆ, not in a digit. «เล็กๆ ตัวนี้» is no count
MANY_RE = re.compile(r"(?:สิบ|ร้อย|พัน|หมื่น|แสน|ล้าน|หลาย)\s*ๆ$")
DAY_MONTH_RE = re.compile(r"(?:มกรา|กุมภา|มีนา|เมษา|พฤษภา|มิถุนา|กรกฎา|สิงหา|กันยา|ตุลา|พฤศจิกา|ธันวา)")
YEAR_RE = re.compile(r"(?:20|25)\d\d(?!\d)")
MONTH_END_RE = re.compile(r"(?:มกราคม|กุมภาพันธ์|มีนาคม|เมษายน|พฤษภาคม|มิถุนายน|กรกฎาคม|สิงหาคม|กันยายน|ตุลาคม|พฤศจิกายน|ธันวาคม|ม\.ค\.|ก\.พ\.|มี\.ค\.|เม\.ย\.|"
                          r"พ\.ค\.|มิ\.ย\.|ก\.ค\.|ส\.ค\.|ก\.ย\.|ต\.ค\.|พ\.ย\.|ธ\.ค\.)$")


def month_year(left, right):
    """«4 มีนาคม» + «2027 …»: one date (kirby-switch2-2 2026-12-26: «4 มีนาคม / 2027 รีบจอง»)."""
    return bool(MONTH_END_RE.search((left or "").rstrip()) and YEAR_RE.match((right or "").lstrip()))


def many_unit(left, right):
    """«…เป็นร้อยๆ» + «ตัวต้องมาดู…» -> «ตัว», the word that belongs to the left side, else ''."""
    m = MANY_RE.search((left or "").rstrip()) and COUNTED_RE.match((right or "").lstrip())
    return m.group(0) if m else ""


# «…สติ๊กเกอร์มี 2 ขนาด 900 กับ / 1200 มล.» (tumbler-premium-1), «ชุดบล็อกกระแทก 8 / 22 มม.» (dewalit: the board's 8-22 lost its dash), review 2027-01-01
# «ค่าขึ้นใน | 1 วินาที» (deli-ir-thermo), «พรีออเดอร์แล้ว ส่ง | 4 กุมภาพันธ์» (rs3): the word before a number belongs to it
LINKED_RE = re.compile(r"(?:\d\s*(?:กับ|ถึง|และ|หรือ)|ใน|ส่ง|แค่|เพียง|ตั้งแต่|ราคา)$")
RANGE_L, RANGE_R = re.compile(r"(?:^|\s)\d[\d.,]*$"), re.compile(r"\d[\d.,]*\s*(?:" + "|".join(map(re.escape, COUNTED)) + ")")
# «แก้วหัดดื่มหลอดเอียงใบ / นี้มีหูจับ» (ivorybaby-sippy-cup): the line may not open on the word that points back
POINT_RE = re.compile(r"(?:นี้|นั้น|โน้น|ๆ)")


def keep_together(left, right):
    """True when a line (or subtitle) must not end with `left` and go on with `right`: a count and what it counts, a negation and its
    verb, a version number and its name, a model number and its Ti / Pro / Max."""
    a, b = (left or "").rstrip(), (right or "").lstrip()
    if not a or not b:
        return False
    if month_year(a, b) or many_unit(a, b):
        return True
    if a[-1].isdigit() and (COUNTED_RE.match(b) or DAY_MONTH_RE.match(b)) or b[0].isdigit() and (VERSION_RE.search(a) or SERIES_RE.search(a)):
        return True
    if a[-1].isascii() and a[-1].isalnum() and MODEL_TAIL_RE.match(b):
        return True
    if POINT_RE.match(b) or b[0].isdigit() and LINKED_RE.search(a) or RANGE_L.search(a) and RANGE_R.match(b):
        return True
    return bool(NOT_RE.search(a)) and not b[0].isascii()


MONTHS = ("มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน",
          "ตุลาคม", "พฤศจิกายน", "ธันวาคม")
# a spelled day before a month name: aot3 2026-12-02 shipped "วางขายสิบธันวาคม" (Fix: digits read faster)
DAY_WORDS = re.compile("((?:หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|ยี่|สิบ|เอ็ด)+)(?=(?:" + "|".join(MONTHS) + "))")
_WORD_INT = {}


def word_to_int(words):
    """'ยี่สิบ' -> 20; None unless int_to_thai gives the same words back (ร้อยแปด, สองสาม stay words)."""
    if not _WORD_INT:
        _WORD_INT.update({int_to_thai(n): n for n in range(1, 20001)})
    return _WORD_INT.get(words)


def token_spans(text):
    """Character spans of `text`'s Thai word tokens (newmm), or None when pythainlp is unavailable.
    Rebuilt by scanning, because a tokenizer may return tokens the raw string does not hold verbatim."""
    try:
        from pythainlp.tokenize import word_tokenize
    except Exception:
        return None
    spans, i = [], 0
    for w in word_tokenize(text, engine="newmm"):
        j = text.find(w, i)
        if j < 0:
            continue
        spans.append((j, j + len(w)))
        i = j + len(w)
    return spans


def _is_own_word(spans, text, s, e):
    """True when [s, e) IS a whole token (or a run of whole tokens) — never the middle of one.
    bwb-mist 2026-12-05: ห้ามลืม burned as "5 มลืม" because ห้า matched with the มล unit lookahead sitting
    inside the word ห้าม. Without pythainlp every reading converts, as before the fix — the sub pipeline
    refuses to run without pythainlp, so that path can never burn a subtitle."""
    if spans is None:
        return True                      # no tokenizer: keep the pre-fix behaviour (nothing here burns subs)
    return any(a == s for a, b in spans) and any(b == e for a, b in spans)


# camel-mite-vacuum 2026-12-30: «แรงดูดหมื่นสี่» (14,000) stayed in words, twice. The digit after a bare หมื่น / แสน / พัน counts the next
# place down: หมื่นสี่ = 14,000, พันห้า = 1,500. With a digit in front (สองพันห้า) it is 2,005 as well as 2,500: left alone
SHORT = {"พัน": 1000, "หมื่น": 10000, "แสน": 100000}
_ONE = "|".join(DIG[2:])
SHORT_RE = re.compile("".join(f"(?<!{d})" for d in DIG[1:]) + rf"(พัน|หมื่น|แสน)({_ONE})(?!สิบ|ร้อย|พัน|หมื่น|แสน|ล้าน)")
HEPA_RE = re.compile(r"เฮป้?า\s*(?:เอช\s*)?((?:หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|ยี่|สิบ|เอ็ด)+|\d+)")      # camel-air-purifier: «กรองเฮป้าสิบสาม»


def short_value(m):
    return SHORT[m.group(1)] + DIG.index(m.group(2)) * SHORT[m.group(1)] // 10


def display_short(text, known=()):
    """«แรงดูดหมื่นสี่» -> «แรงดูด 14,000», «กรองเฮป้าสิบสาม» -> «กรอง HEPA 13». พัน is also the verb (พันสองรอบ): only when `known` (the numbers of
    the listing title) has the value."""
    def spaced(m, out, s):
        a = " " if m.start() and not s[m.start() - 1].isspace() else ""
        return a + out + (" " if m.end() < len(s) and not s[m.end()].isspace() else "")

    def hepa(m):
        n = m.group(1) if m.group(1).isdigit() else word_to_int(m.group(1))
        return spaced(m, f"HEPA {n}", text) if n else m.group(0)
    text = HEPA_RE.sub(hepa, text)
    spans = token_spans(text)

    def short(m):
        n = short_value(m)
        if (m.group(1) == "พัน" and n not in known) or not _is_own_word(spans, text, m.start(), m.end()):
            return m.group(0)
        return spaced(m, f"{n:,}", text)
    return SHORT_RE.sub(short, text)


def display_numbers(text, known=()):
    """A spelled count before a unit shows as digits on screen: หนึ่งปีขึ้นไป -> 1 ปีขึ้นไป, สามพันมิลลิกรัม ->
    3,000 มิลลิกรัม (promom-cal-d-kiiz 2026-11-25: the sub read หนึ่งปีขึ้นไป under a 1 ปีขึ้นไป label). Only an
    exact Thai reading followed by a unit word changes, or a day 1-31 before a month name (สิบธันวาคม -> 10 ธันวาคม);
    the VO line itself is not touched. A reading glued INSIDE a word never changes (ห้ามลืม stays ห้ามลืม).
    `known`: the numbers of the listing title (display_short)."""
    text = display_short(text, known)
    spans = token_spans(text)

    def sub(m):
        n = word_to_int(m.group(1))
        if n is None or not _is_own_word(spans, text, m.start(), m.end()):
            return m.group(0)
        lead = " " if m.start() and unicodedata.category(text[m.start() - 1])[0] in "LM" else ""
        return f"{lead}{n:,} "

    def day(m):
        n = word_to_int(m.group(1))
        if n is None or not 1 <= n <= 31 or not _is_own_word(spans, text, m.start(), m.end()):
            return m.group(0)
        lead = " " if m.start() and unicodedata.category(text[m.start() - 1])[0] in "LM" else ""
        return f"{lead}{n} "
    return DAY_WORDS.sub(day, NUM_WORDS.sub(sub, text))


def is_number(text):
    """A phrase that is only a count: '20', '3,000', '97%', 'ยี่สิบ'."""
    t = text.strip().translate(THAI_DIGITS)
    return bool(t) and (bool(DIGITISH.match(t)) or word_to_int(t) is not None)


# ---------------------------------------------------------------- number gate (review 12-22)
# surface-pro-12 (12-22): title «…/16/256», IU's VO said «ความจุสองร้อยหกสิบหก» (266) in the 🧑 clip AND in the 🎬 twin,
# where the sub beside it read «ความจุ 256». Nothing compared the numbers.
NUM_RUN = re.compile("(?:หนึ่ง|สอง|สาม|สี่|ห้า|หก|เจ็ด|แปด|เก้า|ยี่|สิบ|เอ็ด|ร้อย|พัน|หมื่น)+")
_MAGNITUDE = ("สิบ", "ร้อย", "พัน", "หมื่น")


def values(text, least=10):
    """Whole numbers >= `least` a line holds: digit groups (16/256 -> 16, 256; 4,585 -> 4585; 175,225,275 -> three) and
    exact Thai readings (สองร้อยหกสิบหก -> 266, ร้อยยี่สิบ -> 120). A bare ร้อย / พัน / หมื่น (ร้อยสาย, พันธุ์) and a
    run that is no exact reading (สองสาม) give nothing. (The idiom ร้อยแปด reads 108: only near_misses / a sub use it.)"""
    t = (text or "").translate(THAI_DIGITS)
    out = set()
    for m in re.finditer(r"\d+(?:,\d{3})*", t):
        groups = m.group().split(",")
        nums = [int(g) for g in groups] if len(groups) > 2 and len(groups[0]) == 3 else [int("".join(groups))]
        out |= {n for n in nums if n >= least}
    for m in NUM_RUN.finditer(t):
        w = m.group()
        if w in _MAGNITUDE[1:]:
            continue
        short = SHORT_RE.fullmatch(w)
        n = short_value(short) if short else word_to_int("หนึ่ง" + w if w.startswith(_MAGNITUDE[1:]) else w)
        if n is not None and n >= least:
            out.add(n)
    return out


def near_misses(said, known):
    """[(said, known)] for a number in `said` that is not in `known` but one digit off a known one of the same length
    (266 vs 256): a slip, not another fact. A number far from every known one is left alone (a VO may quote the
    listing's own figures that the title does not carry). Three digits and up: two-digit numbers sit one digit apart
    all the time (a 13-inch screen on a "Pro 12")."""
    out = []
    for v in sorted(said - known):
        s = str(v)
        if len(s) < 3:
            continue
        hit = next((k for k in sorted(known) if len(str(k)) == len(s) and sum(a != b for a, b in zip(str(k), s)) == 1), None)
        if hit is not None:
            out.append((v, hit))
    return out


def say_sub_mismatch(say, sub):
    """A VO phrase against its own subtitle -> (said, shown) number sets when the VO says a number the sub does not show,
    else None. Only when both carry a number: a sub without one, or a say read digit by digit, is no disagreement; a sub
    that shows MORE (viture-luma 1200p + 120Hz, only 1200 spoken) is fine."""
    a, b = values(say), values(sub)
    return (a, b) if a and b and a - b else None
