#!/usr/bin/env python3
"""The words over the 3D insert: written before Fix sees the board, spoken in the clip, or the insert has nowhere to go. Stdlib only.

Fix 2026-12-30: «เวลาทำสินค้าแล้วต้องมีทำ 3d ทุกที เจอว่า script พูดไม่ได้รวมเรื่อง 3d ไปแต่แรกทำให้ใส่เข้าไปไม่ได้». insert3d.py times the scene to
phrases about the inside. 🧑 says her lines inside the Flow clip, so a line that is missing on the board costs new gens afterwards: dewalit-impact-wrench
12-30 promised the insert (🧊), nobody said a word about the motor, and the choice left was 20 credits or a clip without it. storyboard.md asked for
the phrases, `board --check` only looked for the 🧊 line.

  phrases(scene, facts)          the two lines ready to say; insert3d.board_line prints them on the 🧊 line
  of_board(text)                 the lines a board has on its 🧊 line (or on a `พากย์ช่วง 3D:` line of its own)
  board_problems(text, ...)      `clipjob.py board`: they are there, their length fits, 🧑 says them inside ONE shot with words before and after
  spec_problems(text, spec)      `clipjob.py shots`: the prompt that costs credits still says them
"""
import re

import boardread
import thainum

TOTAL = (26, 66)          # letters of all its phrases: 24 letters = about 2 s; 10 real inserts of December ran 26-64 for their 3.5-7.0 s window
FACE_S = 1.0              # insert3d.EDGE_S: the clip opens and closes on her face for this long
RATE = 10.5               # letters a second of a 🧑 line (clipjob.VO_RATE_MIN .. MAX)
BETWEEN = 12              # letters allowed between the two phrases («แล้วก็», «นะคะ»)
EFF_TH = {"white": "", "bronze": "บรอนซ์", "silver": "ซิลเวอร์", "gold": "โกลด์", "platinum": "แพลทินัม", "titanium": "ไทเทเนียม"}


def _n(x):
    return thainum.read_number(str(int(float(x))) if float(x).is_integer() else f"{float(x):g}")


def _size(gb):
    return _n(gb // 1000) + "เทราไบต์" if gb >= 1000 and gb % 1000 == 0 else _n(gb) + "กิกะไบต์"


def phrases(scene, facts):
    """Two short lines about the inside, one per step (one longer line for a scene with a single step). Only facts the insert itself shows; a number the
    shop claims is «ร้านระบุ»."""
    import insert3d as i3
    f = facts
    if scene == "chip":
        c = i3.CPUS[f["model"]]
        return [f"ข้างใน{_n(c['cores'])}คอร์ {_n(c['threads'])}เธรด", (f"ซ้อนแคชเพิ่ม รวม{_n(c['l3'])}เม็ก" if c["base_l3"] else f"แคชแอลสาม รวม{_n(c['l3'])}เม็ก")]
    if scene == "psu":
        grade = next((th for en, th in EFF_TH.items() if en in str(f.get("eff") or "").lower()), "")
        return [f"เปิดดูข้างใน จ่ายไฟ{_n(f['watts'])}วัตต์", f"ได้ป้ายเอทตี้พลัส{grade}"] if f.get("eff") else [f"เปิดดูข้างใน จ่ายไฟได้{_n(f['watts'])}วัตต์"]
    if scene == "powerbank":
        a = f"เปิดดูข้างใน เก็บไฟ{_n(f['mah'])}มิลลิแอมป์"
        return [a, "แล้วจ่ายไฟออกช่องชาร์จ"] if f.get("ports") or f.get("wireless_w") else [a]
    if scene == "ssd":
        a = f"ชิปเก็บข้อมูลเต็ม{_size(f['gb'])}"
        return [a, f"ส่งข้อมูลผ่านพีซีไออี{_n(f['pcie'])}" if f.get("pcie") else "ส่งข้อมูลผ่านขั้วทอง"] if f.get("pcie") or f.get("read_mbs") else [f"เปิดดูข้างใน {a}"]
    if scene == "monitor":
        return ["แสงวิ่งผ่านผลึกเหลว" + {"IPS": "แบบไอพีเอส", "VA": "แบบวีเอ"}.get(f.get("panel"), "ข้างใน"), f"ภาพลื่น {_n(f['hz'])}เฮิรตซ์"]
    if scene == "charger":
        plugs = i3.usb_ports(f)
        a = f"ข้างใน{'ชิปแกน ' if f.get('gan') else ''}จ่ายไฟ{_n(f['out_w'])}วัตต์"
        return [a, " ".join(f"{'ยูเอสบีซี' if n == 'USB-C' else 'ยูเอสบีเอ'}{_n(k)}ช่อง" for n, k in plugs)] if plugs else [f"เปิดฝาดู{a}"]
    if scene == "gpu":
        return [f"ข้างในมีแรมการ์ดจอ{_n(f['vram_gb'])}กิ๊ก", "พัดลมช่วยเป่าระบายความร้อน"]
    if scene == "hdd":
        return [f"จานหมุนเก็บข้อมูล{_size(f['gb'])}", "หัวอ่านวิ่งหา ส่งผ่าน" + (("ซาต้า" if f.get("sata") else "ขั้วต่อ") if f.get("internal") else "ยูเอสบี")]
    if scene == "flash":
        way = i3.drive_link(f)
        out = "ซาต้า" if way == "SATA" else "หัวยูเอสบี" if way.startswith("USB") else "หน้าสัมผัสทอง" if way == "หน้าสัมผัส" else "ขั้วต่อ"
        return [f"ชิปเก็บข้อมูลเต็ม{_size(f['gb'])}", f"ส่งข้อมูลออกทาง{out}"]
    if scene == "tool":
        b = f"ร้านระบุแรงบิด{_n(f['nm'])}นิวตันเมตร" if f.get("nm") else "ส่งแรงผ่านเฟืองถึงหัวจับ"
        a = "ไฟวิ่งเข้ามอเตอร์" + ("ไร้แปรงถ่าน" if f.get("brushless") else "ข้างใน")
        return [a if len(letters(a + b)) <= TOTAL[1] else "ไฟวิ่งเข้ามอเตอร์", b]
    if scene == "fan":
        return ["เปิดดูข้างใน มอเตอร์หมุนใบพัด", "ดันลมพุ่งผ่านตะแกรงออกมา"]
    if scene == "handfan":
        return ["เปิดดูข้างใน มอเตอร์หมุนใบพัด", f"ร้านระบุลมแรง{_n(f['ms'])}เมตรต่อวิ" if f.get("ms") else "ดันลมพุ่งออกด้านหน้า"]
    if scene == "mainboard":
        return [f"เสียบแรมดีดีอาร์{_n(f['ddr'])}ลงช่องบนบอร์ด", "เชื่อมซีพียู การ์ดจอ ครบในบอร์ด"]
    if scene == "pcset":
        return ["ข้างในซีพียู แรม" + (" การ์ดจอ" if f.get("gpu") else "") + " เข้าที่ครบ", "เปิดเครื่อง ลมผ่านทั้งเคส"]
    if scene == "turbine":
        body = f.get("body")
        return {"dryer": ["มอเตอร์ข้างในหมุนใบพัด", "ลมผ่านขดลวดร้อนพุ่งออกมา"], "blower": ["มอเตอร์ข้างในหมุนใบพัด", "ดันลมพุ่งออกปากเป่า"],
                "carpet": ["มอเตอร์หมุนสร้างแรงดูด", "น้ำสกปรกแยกลงถังน้ำเสีย"]}.get(body, ["มอเตอร์หมุนใบพัดดูดลม", "ฝุ่นตกในกล่อง ลมออกด้านหลัง"])
    if scene == "watch":
        return ["ใต้ตัวเรือนมีเซนเซอร์แสง", f"แบตเตอรี่ ร้านระบุใช้ได้{_n(f['days'])}วัน" if f.get("days") else "แบตเตอรี่จ่ายไฟทั้งเรือน"]
    if scene == "handheld":
        return ["ข้างในมีชิป แรม ที่เก็บข้อมูล", "แบตเตอรี่จ่ายไฟทั้งเครื่อง"]
    if scene == "notebook":
        return [f"ข้างในมีชิป แรม{_n(f['ram_gb'])}กิ๊ก" if f.get("ram_gb") else "ชิปกับแรมทำงานด้วยกัน", "พัดลมเป่าลมร้อนออก"]
    raise KeyError(scene)


def field(scene, facts):
    return "พากย์ 3D: " + " / ".join(f'"{p}"' for p in phrases(scene, facts))


def of_board(text):
    return boardread.insert(text)


def letters(text):
    """Numbers read out, so «950» on the 🧊 line and «เก้าร้อยห้าสิบ» in her line are the same words."""
    return "".join(re.findall(r"[ก-๙a-z0-9]", thainum.digits_to_thai(str(text or "")).lower()))


def _place(line, said):
    """(letters before the first phrase, letters after the last) when `line` says them in order and close together, else None."""
    hay, at, start = letters(line), 0, None
    for i, p in enumerate(map(letters, said)):
        k = hay.find(p, at)
        if k < 0 or (i and k - at > BETWEEN):
            return None
        start, at = k if start is None else start, k + len(p)
    return start, len(hay) - at


def her_line_problem(lines, said):
    """`lines` = what 🧑 says, shot by shot ("" = silent). The insert covers the picture while she says the phrases: all of them in ONE shot, and her face
    opens and closes the clip."""
    quoted = " / ".join(f"«{p}»" for p in said)
    found = [(k, at) for k, ln in enumerate(lines, 1) if (at := _place(ln, said))]
    if not found:
        return (f"she never says the 3D insert's lines {quoted} (all of them in one shot, one after the other): the insert is laid over her own voice, "
                "after the gen it cannot be added without new credits")
    why = []
    for k, (before, after) in found:
        need = round(RATE * ((FACE_S if k == 1 else 0.3) + 0.6)), round(RATE * FACE_S) if k == len(lines) else 0
        if before >= need[0] and after >= need[1]:
            return ""
        why.append(f"shot {k} has {before} letters before them (needs {need[0]}) and {after} after (needs {need[1]})")
    return f"the 3D insert's lines {quoted} stand too near the start or the end: {'; '.join(why)}. Her face opens and closes the clip"


def board_problems(text, scene, facts, mode):
    """`facts` None = the number came off a photo (offer --fact) and is not known here."""
    said, ready = of_board(text), f" (… — {field(scene, facts)})" if facts else " (with the same --fact)"
    how = (f"paste the 🧊 line as `insert3d.py offer` prints it{ready}" + (", and write the same words into the พากย์ of one shot, in the middle of what she says"
           if mode == "presenter" else ""))
    if not said:
        return [f"the 🧊 line promises the 3D insert and nobody speaks about the inside: {how}. Fix reads the words on the board, before any gen"]
    n = sum(len(letters(p)) for p in said)
    if not TOTAL[0] <= n <= TOTAL[1]:
        return [f"the 3D insert's lines have {n} letters, its 3.5-7 s take {TOTAL[0]}-{TOTAL[1]}: {how}"]
    shots = boardread.shots(text)
    lines = [" ".join(boardread.voice(ln)) for ln in shots]
    if mode == "presenter":
        return [f"{p}. Or: {how}"] if (p := her_line_problem(lines, said)) else []
    if any(lines) and not (lines[0] and (len(lines) == 1 or any(lines[1:]))):
        return ["the 3D insert stands between two pieces of voice, it is never the first or the last thing said: shot 1 and a later shot need a พากย์ of their own"]
    return []


def spec_problems(text, spec):
    """🧑 only: shots.json is what Flow makes her say."""
    said = of_board(text)
    if not said:
        return ["the approved board has the 🧊 line without the words over it: correct the board first (`board --check` prints them), Fix taps it again, then `shots`"]
    p = her_line_problem([str(x.get("vo") or "") for x in spec.get("shots") or [] if isinstance(x, dict)], said)
    return [f"{p}: copy the board's พากย์ into `vo` as it is"] if p else []
