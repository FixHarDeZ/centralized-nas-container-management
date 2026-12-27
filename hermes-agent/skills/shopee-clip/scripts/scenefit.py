#!/usr/bin/env python3
"""Which products are worth a 3D insert, and which scene to prepare next (Fix 2026-12-25 «อยากให้มีระบบช่วย analyze ให้ว่างานไหนเหมาะที่จะทำ 3d
ไว้สำหรับให้ใช้กับงานอื่นๆต่อไปด้วย»). insert3d.py knows the kinds that HAVE a scene; this knows the ones that could.

  python3 scenefit.py job JOB          this product: has a scene / fits, no scene yet / not for 3D / unknown, and why
  python3 scenefit.py survey [--days N] every clip so far, the kinds without a scene ranked; `text` goes to Fix as it is
  python3 scenefit.py title "<title>"  the same verdict for a bare title

A kind fits when (1) what sells it works where no camera sees it, (2) it can be drawn neutral from what listings say, and (3) listings of the
kind print a number to count up. Points = different products + different days they came on (eight PC sets in two days are one batch) +
titles that print the number: "drawable, and it comes back", NOT that a 3D insert sells more, nobody has measured that. A title no rule knows is `unknown` and listed, never counted as unfit: the
review adds a row for it. 0 AI calls. It advises only: `clipjob` puts its
verdict under the 🏁 ปิดงาน message of every clip (close_advice), a new scene is built on Fix's word (references/insert3d-new-scene.md).
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import insert3d  # noqa: E402

RECENT_DAYS = 14
WORTH_FROM = 3                        # different products of a kind before a scene is worth building: a one-off is not


def R(p):
    return re.compile(p, re.I)


# key, Thai name, title, (what else the title may not say), what the scene shows, the number that counts up, how titles print it, nearest scene, care
KINDS = [dict(zip(("key", "th", "want", "never", "inside", "number", "num_re", "near", "care"), row)) for row in (
    ("wireless", "แท่นชาร์จไร้สาย", R(r"wireless\s*charger|(?:แท่น|ที่)ชาร์จ(?:แม่เหล็ก)?ไร้สาย"), R(r"power\s*bank|พาวเวอร์"),
     "ขดลวดส่งไฟผ่านอากาศเข้าเครื่อง", "วัตต์", R(r"\d+\s*w(?![a-z])|วัตต์"), "charger", ""),
    ("cell", "ถ่าน / แบตเตอรี่", R(r"ถ่านกระดุม|ถ่านไฟฉาย|ถ่านชาร์จ|cr20\d\d"), R(r"ใช้ถ่าน"), "ชั้นลิเธียมปล่อยไฟออกขั้ว", "โวลต์ / mAh", R(r"\d+\s*(?:v(?![a-z])|mah)"), "powerbank", ""),
    ("inverter", "อินเวอร์เตอร์แปลงไฟ", R(r"inverter|อินเวอร์เตอร์|เครื่องแปลงไฟ"), R(r"แอร์บ้าน|เครื่องปรับอากาศ|เครื่องเชื่อม|ตู้เย็น"),
     "ไฟแบตเข้า แปลงเป็นไฟบ้าน 220V ออกเต้า", "วัตต์", R(r"\d+\s*w(?![a-z])|วัตต์"), "psu", ""),
    ("camera", "กล้องวงจรปิด", R(r"กล้องวงจรปิด|ip\s*cam|cctv"), R(r"surveillance\s*hdd"), "เลนส์ เซนเซอร์ แผงโซลาร์ชาร์จแบต", "ล้านพิกเซล", R(r"\d+\s*(?:mp|ล้าน)"), "powerbank", ""),
    ("heater", "เครื่องอุ่นนม / ตีฟอง", R(r"อุ่นนม|ตีฟองนม"), None, "ขดความร้อนหรือมอเตอร์ในด้าม", "องศา / ระดับ", R(r"\d+\s*(?:°|องศา|ระดับ)"), "powerbank", ""),
    ("ultrasonic", "เครื่องล้างอัลตราโซนิก", R(r"อัลตร้?าซาวนด์|อัลตร้?าโซนิ[กค]|ultrasonic"), R(r"ไล่หนู|ไล่ยุง|แปรงสีฟัน"), "คลื่นสั่นน้ำเป็นฟองเล็กหลุดคราบ", "kHz", R(r"\d+\s*khz"), "powerbank", ""),
    ("uv", "ตู้ / เครื่องอบ UV", R(r"(?=.*(?:steriliz|ฆ่าเชื้อ|อบแห้ง))(?=.*(?:\buv|ยูวี|uvc))"), R(r"สเปรย์|น้ำยา"), "หลอด UV ส่องทั่วตู้ ลมร้อนเป่าแห้ง", "ลิตร / นาที",
     R(r"\d+\s*(?:l(?![a-z])|ลิตร|นาที)"), "monitor", "ห้ามอ้างเปอร์เซ็นต์ฆ่าเชื้อที่ประกาศไม่มี"),
    ("pump", "เครื่องพ่น / ปั๊ม", R(r"เครื่องพ่นยา|ฉีดโฟม|breast\s*pump|ปั๊มนม"), None, "ปั๊มดูดของเหลวผ่านวาล์วทางเดียว", "ลิตร / ระดับแรงดูด", R(r"\d+\s*(?:l(?![a-z])|ลิตร|ระดับ)"), "powerbank",
     "ปั๊มนม: วาดแค่ตัวเครื่อง ไม่วาดร่างกาย"),
    ("turbine", "เครื่องเป่า / ดูด (ไดร์ เป่าลม ดูดฝุ่น)", R(r"hair\s*dryer|ไดร์|เป่าผม|เป่าลม|blower|เครื่องดูดฝุ่น|ดูดฝุ่นพกพา|vacuum\s*cleaner|เครื่อง(?:ทำความสะอาดผ้า|ซัก(?:พรม|โซฟา|เบาะ))|carpet\s*cleaner"),
     R(r"(?:ที่นอน|เตียง|หมอน|โซฟา|เบาะ|แพ|สระ(?:น้ำ)?|ห่วงยาง|เต็นท์)\s*เป่าลม|air\s*(?:bed|mattress)|inflatable"),
     "ใบพัดเทอร์ไบน์ดึงลมผ่านตัวเครื่อง", "รอบ/นาที หรือวัตต์", R(r"\d[\d,]*\s*(?:rpm|รอบ|w(?![a-z])|วัตต์|v(?![a-z])|pa(?![a-z]))"), "gpu", ""),
    ("cutter", "เครื่องเจียร / เลื่อยไฟฟ้า", R(r"(?:เจียร|เลื่อย)[^|]{0,25}?(?:ไฟฟ้า|ไร้สาย|แบต)|cordless\s*(?:saw|grinder)|angle\s*grinder"), R(r"ใบเลื่อย|ใบเจียร|ใบตัด"),
     "มอเตอร์หมุน ส่งแรงผ่านเฟืองไปใบตัด", "โวลต์ / รอบต่อนาที", R(r"\d+(?:\.\d+)?\s*v(?![a-z])|โวลต์|\d[\d,]*\s*(?:rpm|รอบ)"), "tool", ""),
    ("pcset", "คอมประกอบทั้งเครื่อง", R(r"computer\s*set|คอมประกอบ|คอมเซ็?ต|เซ็ตคอม"), None,
     "ฝาข้างเปิด ซีพียู การ์ดจอ แรม ติดไฟทีละชิ้น", "รุ่นชิป / แรม GB", R(r"\d+\s*gb|ryzen|(?<![a-z])i[3579][\s-]|ultra\s*[579]"), "gpu", ""),
    ("notebook", "โน้ตบุ๊ก / มินิพีซี", R(r"notebook|โน้?ตบุ๊?[คก]|laptop|แล็?ปท็?อป|mini\s*pc|มินิพีซี"), R(r"กระเป๋า|ขาตั้ง|แท่นวาง|cooler\s*pad"),
     "ฝาล่างเปิด ชิป แรม พัดลมระบายความร้อน", "แรม / ความจุ GB", R(r"\d+\s*(?:gb|tb)|/\d+/\d+"), "gpu", ""),
    ("handheld", "เครื่องเกมพกพา", R(r"handheld\s*gaming|เกมพกพา|retroid|rog\s*(?:xbox\s*)?ally|predator\s*atlas|steam\s*deck|msi\s*claw|onexplayer"), R(r"เคส|ฟิล์ม|กระเป๋า|แท่นวาง|dock"),
     "ฝาหลังเปิด ชิป พัดลม แบต ใต้จอ", "แรม / ความจุ GB", R(r"\d+\s*(?:gb|tb)|/\d+\s*gb"), "gpu", ""),
    ("handfan", "พัดลมพกพา / เทอร์โบ", R(r"พัดลม|jet\s*fan"), R(r"เคสคอม|ซีพียู|การ์ดจอ|power\s*supply"),
     "มอเตอร์หมุนใบพัด เห็นลมเป็นเส้น", "ระดับลม / นิ้ว", R(r"\d+\s*(?:นิ้ว|ระดับ|ใบ|rpm|\")"), "gpu", ""),
    ("earbuds", "หูฟังไร้สาย", R(r"earbuds?|free\s*buds|หูฟัง"), R(r"เคสหูฟัง|ที่แขวนหูฟัง"),
     "ไดรเวอร์สั่น ไมค์รับเสียงรอบตัว แบตในเคส", "ขนาดไดรเวอร์ มม. / ชั่วโมง", R(r"\d+\s*(?:มม|mm|ชม|ชั่วโมง|h(?![a-z])|db)"), "powerbank", ""),
    ("watch", "สมาร์ทวอทช์ / สายวัดชีพจร", R(r"smart\s*watch|สมาร์?ท?ว[อ]?[ทต]?[ชซ]|นาฬิกา|huawei\s*watch|garmin|hrm\s*\d+"), R(r"สายนาฬิกา|ฟิล์ม|แท่นชาร์จ|charger"),
     "เซนเซอร์แสงใต้ตัวเรือน แบต เสาสัญญาณ GPS", "กันน้ำ ATM / วันใช้งาน", R(r"\d+\s*(?:atm|วัน|mm|มม)"), "powerbank",
     "ห้ามโชว์ค่าวัดสุขภาพหรือความแม่นยำ"),
    ("phone", "มือถือ / แท็บเล็ต", R(r"มือถือ|smart\s*phone|สมาร์ทโฟน|แท็บเล็ต|\btablet\b|oppo\s*pad|infinix|pura\s*x"), R(r"ที่วาง|ที่ยึด|ขาตั้ง|สำหรับมือถือ"),
     "ชั้นจอ แบต ชุดเลนส์กล้อง", "mAh / ล้านพิกเซล", R(r"\d+\s*(?:mah|mp|ล้าน)"), "monitor", ""),
    ("shaver", "เครื่องโกนหนวดไฟฟ้า", R(r"shaver|โกนหนวด"), R(r"ด้ามมีดโกน"), "มอเตอร์หมุนใบมีดใต้ตะแกรง", "รอบ/นาที", R(r"\d[\d,]*\s*(?:rpm|รอบ)"), "powerbank", ""),
    ("cable", "สายชาร์จ", R(r"สายชาร์จ"), R(r"มีสายในตัว|power\s*bank|พาวเวอร์"), "ชั้นในสาย เส้นทองแดงกับชิปคุมไฟที่หัว", "วัตต์", R(r"\d+\s*w(?![a-z])"), "charger", ""),
    ("pad", "จอยเกม", R(r"dualsense|gamesir|wireless\s*controller|จอย(?!คอน)|revolution\s*x"), R(r"เคสจอย|ที่วาง"), "แกนอนาล็อกกับมอเตอร์สั่นในด้ามจับ", "ชั่วโมงแบต",
     R(r"\d+\s*(?:ชม|ชั่วโมง|h(?![a-z]))"), "powerbank", ""),
    ("drive", "ฮาร์ดดิสก์ / SSD แบบอื่น", R(r"(?<![a-z])(?:hdd|ssd)(?![a-z])|ฮาร์ดดิส[กค]์?"), R(r"games?\b|เกม"),
     "จานหมุนหรือชิปความจำเต็มตามความจุ", "TB / GB", R(r"\d+\s*(?:tb|gb)"), "hdd", ""),
    ("bug", "เครื่องดักยุง / ไม้ตียุง", R(r"ดักยุง|ไม้ตียุง|mosquito\s*(?:swatter|killer|lamp)"), None, "แสงล่อแมลงเข้าตะแกรงไฟแรงสูง", "โวลต์", R(r"\d+\s*(?:v(?![a-z])|โวลต์)"), "charger", ""),
    ("nailer", "ปืนยิงตะปู", R(r"ยิงตะปู|nail\s*gun|nailer"), R(r"ลูกตะปู|ตะปูสำหรับ"), "ลูกสูบดันเข็มตอกตะปูออกปากกระบอก", "ความยาวตะปู มม.", R(r"\d+\s*(?:mm|มม)"), "tool", ""),
    ("recorder", "เครื่องบันทึกเสียง", R(r"บันทึกเสียง|voice\s*recorder"), R(r"หูฟัง|กล้อง"), "ไมค์หลายตัวรับเสียงรอบห้อง ลงหน่วยความจำ", "ชั่วโมง / GB", R(r"\d+\s*(?:ชม|ชั่วโมง|h(?![a-z])|gb)"), "powerbank", ""),
    ("xr", "แว่น XR / AR", R(r"xr\s*glasses|ar\s*glasses|แว่นตาอัจฉริยะ"), R(r"เคส|เลนส์สายตา"), "จอจิ๋วในกรอบส่งภาพผ่านเลนส์เข้าตา", "ขนาดจอเสมือน นิ้ว / Hz", R(r"\d+\s*(?:นิ้ว|hz|\")"), "monitor", ""),
    ("cooler", "ชุดน้ำระบายความร้อนซีพียู", R(r"masterliquid|liquid\s*cool|ชุดน้ำ"), None, "ปั๊มดันน้ำวนพาความร้อนไปหม้อน้ำ", "ขนาดหม้อน้ำ มม.", R(r"\d{3}\s*(?:mm|มม)?"), "gpu", ""),
    ("router", "เราเตอร์ WiFi", R(r"router|เราเตอร์|mesh\s*system|wi-?fi\s*[67]"), R(r"mainboard|เมนบอร์ด|lga|กล้อง|notebook|b\d{3}"),
     "เสาในตัวกระจายคลื่นหลายย่าน", "ความเร็ว Mbps", R(r"be\d{4,}|ax\d{4}|\d+\s*[mg]bps"), "charger", ""),
)]

# Not for 3D, with the reason. FIRST: a noun that turns the machine in the title into an accessory. LAST: what is left when no kind fits.
SKIN = "จุดขายอยู่ข้างนอก กล้องถ่ายเห็นหมดแล้ว"
NOT_FIRST = [
    (R(r"\((?:GAME|R[123][/)]|ASIA)|nintendo\s*switch\s+(?!2\s*pro)|switch-2|sw-?2:|(?:sw-?2|switch|ps5|ps4)\b.*(?:game|edition|r[123]/|pre-?order)|^(?:ลองดู\s*)?(?:ps5|switch)\b.*(?:asia|eng)"),
     "เกม: มีคลิปเกมเพลย์แล้ว"),
    (R(r"เคส(?!คอม)(?:\s|สำหรับ|กัน|&|หนัง|ขา)|casing|slim\s*case|ฟิล์ม|phone\s*case"), SKIN),
    (R(r"กระเป๋า|เป้(?:สะพาย|วิ่ง)|backpack|tool\s*bag|กล่องเครื่องมือ|กล่องใส่|กล่องเก็บ|tool\s*box"), SKIN),
    (R(r"ที่วางโทรศัพท์|ที่ยึดโทรศัพท์|phone\s*(?:holder|mount)"), SKIN),
]
NOT_LAST = [
    (R(r"main\s*board|เมนบอร์ด|riser|คีย์บอร์ด|keyboard|เมาส์|รีโมทพรีเซนต์"), "ชิ้นส่วนอยู่ผิวนอก กล้องถ่ายเห็นหมดแล้ว"),
    (R(r"เสื้อ|แจ็กเก็ต|ฮู้ด|กางเกง|ชุดนอน|เดรส|hoodie|\btee\b|shirt|jacket|cardigan|polo|หมวก|เข็มขัด|กรอบแว่น|glasses\s*frame|รองเท้า|ถุงเท้า|\bbra\b|pajama|pants|vest"), SKIN),
    (R(r"เซรั่ม|serum|ครีม|cream|โฟมล้างหน้า|โลชั่น|กันแดด|spf|แชมพู|shampoo|mask|ลิป|toner|essence|cleansing|mist|น้ำหอม|ยาสีฟัน|สบู่|อาบน้ำ(?!เด็ก)|cushion|บรัช|พาวเดอร์"),
     "ผลอยู่บนผิว วาดข้างในต้องอ้างสรรพคุณ"),
    (R(r"แคปซูล|protein|โปรตีน|วิตามิน|อาหารเสริม|ซอง/กล่อง|cal-d|blackmores"), "ของกิน: วาดข้างในต้องอ้างสรรพคุณ"),
    (R(r"น้ำยา|ปรับผ้านุ่ม|softener|สเปรย์|ทิชชู่|wipes|ถุงขยะ|ผ้าอ้อม|ฆ่าเชื้อโรค"), "ของใช้หมดไป ไม่มีกลไกข้างใน"),
    (R(r"ชั้นวาง|ชั้นเก็บ|ชั้นไม้|ราวแขวน|ตู้|ตะกร้า|กล่อง|bookcase|shelf|rack|ที่วาง|ที่แขวน|ที่จับ|หิ้ง|ถังขยะ|บ้านน็อคดาวน์|ตะขอ"), SKIN),
    (R(r"คีม|ประแจ|ไขควง|สว่าน|ค้อน|เลื่อย|เคียว|ตลับเมตร|ระดับน้ำ|บานพับ|กลอน|คัตเตอร์|มีด|กรรไกร|ใบตัด|สกรู|socket|บล็อก|tool\s*set|เครื่องมือช่าง|ไม้เดินป่า|แปรง|ม็อบ|ถังถู|ก๊อก|หัวฉีดชำระ|multitool"),
     "เครื่องมือ/ของใช้ชิ้นเดียว ไม่มีอะไรทำงานข้างใน"),
    (R(r"โต๊ะ(?:พับ|แคมป์|สนาม|ปิ[กค]นิ[กค]|กลาง|กาแฟ|ข้าง|อาหาร|ญี่ปุ่น)|เก้าอี้(?!นวด)|ที่นอน|เตียง(?!ไฟฟ้า)|เต็นท์|เปลญวน|folding\s*(?:table|chair)|camp(?:ing)?\s*(?:table|chair)|"
       r"air\s*(?:bed|mattress)"), SKIN),
    (R(r"ผ้าห่ม|ผ้านวม|หมอน|ผ้าห่อ|ตุ๊กตา|ของเล่น|จักรยาน|รถเข็น|แผ่นรอง|จุกนม|ขวดนม|เปียโน|กีตาร์|พวงกุญแจ|กล่อมนอน|joy-?grip"), SKIN),
    (R(r"แผ่นแปะ|แก้ปวด|แคะหู"), "ใช้กับร่างกาย วาดข้างในต้องวาดร่างกายหรืออ้างสรรพคุณ"),
    (R(r"เครื่องวัด"), "ขายค่าที่วัดได้ วาดข้างในต้องอ้างความแม่นยำ"),
    (R(r"(?:hdd|ฮาร์ดดิส[กค]์?).*เกม"), "เกม: จุดขายคือเกมในเครื่อง ไม่ใช่ตัวจาน"),
]


def verdict(title, product=""):
    """-> {"fit": "scene" | "fits" | "no" | "unknown", ...}. The scene that exists comes first: a kind leaves the list the day it is built.
    `product` (IU's short name) answers only when the listing title says nothing: his message was a picture (`This image shows ...`)."""
    t = " ".join((title or "").split())
    if t.startswith("This image") and product:
        t = product
    if scene := insert3d.scene_of(t):
        return {"fit": "scene", "scene": scene}
    for pat, why in NOT_FIRST:
        if pat.search(t):
            return {"fit": "no", "why": why}
    for k in KINDS:
        if k["want"].search(t) and not (k["never"] and k["never"].search(t)):
            return {"fit": "fits", "kind": k["key"], "th": k["th"], "inside": k["inside"], "number": k["number"], "printed": bool(k["num_re"].search(t)),
                    "near": k["near"], **({"care": k["care"]} if k["care"] else {})}
    for pat, why in NOT_LAST:
        if pat.search(t):
            return {"fit": "no", "why": why}
    return {"fit": "unknown"}


# ---------------------------------------------------------------- the clips made so far
def titles(jobs, db=None):
    """{job: the listing title as Fix sent it}, what clipjob.order_title says of each, in ONE pass over his messages (one pass per job = 150 s)."""
    import clipjob as cj
    keys = {j["job"]: cj.link_key(j.get("link")) for j in jobs}
    since = {j["job"]: cj.job_start(j) - 2 * 86400 for j in jobs if keys[j["job"]]}
    rows = [(ts, t) for ts, t in (cj.board_replies(min(since.values()), db=db, cut=4000) or []) if "http" in t and not t.startswith("clarify: ")] if since else []
    out = {}
    for j in jobs:
        name = j["job"]
        hit = next((t for ts, t in reversed(rows) if ts > since[name] and keys[name] in t), None) if keys[name] else None
        out[name] = cj.title_in(hit, keys[name]) if hit else ""
        out[name] = out[name] or j.get("product") or ""
    return out


def jobs_so_far():
    """Every product clip on record (🎬 gameplay clips show a game: no insert there), oldest first."""
    import clipjob as cj
    out = []
    for f in glob.glob(os.path.join(cj.DIR, "*.json")):
        try:
            with open(f, encoding="utf-8") as h:
                j = json.load(h)
        except (OSError, ValueError):
            continue
        if isinstance(j, dict) and j.get("job") and j.get("created") and j.get("mode") in cj.FLOW_MODES:
            out.append(j)
    return sorted(out, key=lambda j: j["created"])


STEM_RE = re.compile(r"(?:-(?:20\d{6}|[2-4]|\d{4}|\d+s|p|p1|gp|pres|hands|graphic|presenter))+$")


def products(jobs, names):
    """The jobs grouped by product: one link, one title or one job name with another ending (airnub-screwdriver, airnub-screwdriver-2) is one."""
    import clipjob as cj
    groups, seen = [], {}
    for j in jobs:
        marks = [m for m in (cj.link_key(j.get("link")), "t:" + names[j["job"]].lower(), "n:" + STEM_RE.sub("", j["job"])) if m]
        g = next((seen[m] for m in marks if m in seen), None)
        if g is None:
            g = []
            groups.append(g)
        g.append(j)
        for m in marks:
            seen.setdefault(m, g)
    return groups


def survey(jobs, names, now=None, days=RECENT_DAYS):
    """-> {"clips", "scenes": {scene: clips}, "no", "unknown": [title], "kinds": [ranked rows]}"""
    now = now or datetime.datetime.now().astimezone()
    since = (now - datetime.timedelta(days=days)).isoformat()
    res = {"clips": len(jobs), "scenes": {}, "no": 0, "unknown": [], "kinds": []}
    rows = {}
    for g in products(jobs, names):
        j = g[-1]
        v = verdict(names[j["job"]], j.get("product") or "")
        if v["fit"] == "scene":
            res["scenes"][v["scene"]] = res["scenes"].get(v["scene"], 0) + len(g)
        elif v["fit"] == "no":
            res["no"] += len(g)
        elif v["fit"] == "unknown":
            res["unknown"].append(f"{j['job']}: {names[j['job']][:80]}")
        else:
            r = rows.setdefault(v["kind"], {"kind": v["kind"], "th": v["th"], "products": 0, "days": set(), "recent": 0, "printed": 0, "clips": 0, "inside": v["inside"],
                                            "number": v["number"], "near": v["near"], "care": v.get("care", ""), "jobs": []})
            r["products"] += 1
            r["days"] |= {x["created"][:10] for x in g}
            r["recent"] += j["created"] >= since
            r["printed"] += v["printed"]
            r["clips"] += len(g)
            r["jobs"].append(j["job"])
    for r in rows.values():
        r["last"], r["days"] = max(r["days"]), len(r["days"])
        r["points"] = r["products"] + r["days"] + r["printed"]
    res["kinds"] = sorted(rows.values(), key=lambda r: (-r["points"], -r["products"], r["kind"]))
    return res


def text(res, days=RECENT_DAYS, top=5):
    """The survey for Fix's phone."""
    out = [f"🧊 ฉาก 3D ที่ควรเตรียมต่อ (ดูจาก {res['clips']} คลิปสินค้า)", f"มีฉากใช้ได้แล้ว {sum(res['scenes'].values())} คลิป · ไม่เหมาะ {res['no']} · ยังไม่รู้จัก {len(res['unknown'])}"]
    for i, r in enumerate([r for r in res["kinds"] if r["products"] >= 2][:top], 1):
        few = " (ต้องถามฟิกบ่อย)" if r["printed"] * 2 < r["products"] else ""
        out += [f"{i}. {r['th']}: {r['products']} ตัว ใน {r['days']} วัน · {days} วันล่าสุด {r['recent']} ตัว",
                f"   ข้างใน: {r['inside']}", f"   เลขที่นับขึ้น: {r['number']} · มีในชื่อ {r['printed']}/{r['products']}{few}" + (f" · ⚠️ {r['care']}" if r["care"] else "")]
    return "\n".join([*out, "ทำฉากครั้งเดียว ใช้ได้กับทุกคลิปชนิดนั้น · อันดับ = เจอบ่อยและวาดได้ ยังไม่มีตัวเลขว่าช่วยยอดขาย"])


# ---------------------------------------------------------------- the last word of every clip
def close_advice(j, now=None):
    """Fix 2026-12-25 «ช่วยเช็คให้หลังจบงานแต่ละคลิป แบบแนะนำทิ้งท้ายว่าควรทำ 3d ไหม»: the line under 🏁 ปิดงาน. "" for a 🎬 clip whose product has
    nothing to do with 3D (games)."""
    import clipjob as cj
    v = verdict(cj.order_title(j), j.get("product") or "")
    flow = j.get("mode") in cj.FLOW_MODES
    if v["fit"] == "scene":
        used = bool((cj.read_dict(os.path.join(j.get("workdir") or "", "report.json")) or {}).get("insert3d"))
        return "🧊 3D: คลิปนี้ใส่แล้ว" if used else "🧊 3D: สินค้าชนิดนี้มีฉากพร้อมใช้ แต่คลิปนี้ไม่ได้ใส่" + (" · ทำสินค้านี้อีกใส่ได้เลย" if flow else "")
    if v["fit"] == "fits":
        jobs = jobs_so_far()
        n = max(1, next((r["products"] for r in survey(jobs, titles(jobs), now)["kinds"] if r["kind"] == v["kind"]), 0))
        if n < WORTH_FROM:
            return f"🧊 3D: เหมาะ แต่ยังไม่ต้องทำฉาก · {v['th']} เพิ่งเคยทำ {n} ตัว"
        return (f"🧊 3D: ควรทำฉากเก็บไว้ · {v['th']} ทำมาแล้ว {n} ตัว ยังไม่มีฉาก\nจะเห็น: {v['inside']}"
                + (f"\n⚠️ {v['care']}" if v.get("care") else "") + f"\nอยากได้ พิมพ์ว่า \"ทำฉาก 3D {re.split(r' [(/]', v['th'])[0]}\"")
    if not flow:
        return ""
    return f"🧊 3D: ไม่ต้องทำ · {v['why']}" if v["fit"] == "no" else "🧊 3D: ระบบยังไม่รู้จักสินค้าชนิดนี้ จะดูให้ตอนตรวจงาน"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("job").add_argument("job")
    sub.add_parser("title").add_argument("title")
    sub.add_parser("survey").add_argument("--days", type=int, default=RECENT_DAYS)
    a = ap.parse_args(argv)
    if a.cmd == "title":
        res = verdict(a.title)
    elif a.cmd == "job":
        import clipjob as cj
        j = cj.load(a.job)
        res = {"job": a.job, "title": cj.order_title(j), **verdict(cj.order_title(j), j.get("product") or "")}
    else:
        jobs = jobs_so_far()
        res = survey(jobs, titles(jobs), days=a.days)
        res["text"] = text(res, a.days)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
