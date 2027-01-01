"""insert3d.py: the 5-6 s 3D look inside a CPU / power supply / power bank, cut into the review clip (Fix 2026-12-24)."""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import autogfx  # noqa: E402
import clipjob  # noqa: E402
import graphics_layer  # noqa: E402
import insert3d as i3  # noqa: E402
import product_build  # noqa: E402

X3D = "AMD CPU (ซีพียู) Ryzen 5 5500X3D 3.0 GHz 6C 12T AM4"
PSU = "POWER SUPPLY (พาวเวอร์ซัพพลาย) CORSAIR CX750 750W 80 PLUS BRONZE (สีดำ)"
UGREEN = "UGREEN 100W GaN Desktop Charger 6-Port 4 USB -C 2 USB-A Fast Charging สําหรับ MacBook Xiaomi Huawei iPhone 18Pro Max 17 Pro Max Samsung S26 Ultra"
STRIX = "ASUS ROG STRIX RTX5070TI OC 16GB GDDR7"
BANK = "Orsen by Eloop E29 แบตสำรอง 30000mAh Power Bank ชาร์จเร็ว PD 20W"


@pytest.mark.parametrize("title,scene", [
    (X3D, "chip"), (PSU, "psu"), (BANK, "powerbank"),
    ("CPU INTEL CORE I5-12400F 2.5 GHz", "chip"),
    ("COMPUTER SET คอมประกอบ Ryzen 5 5600 RTX 4060", "pcset"),             # a whole PC
    ("CPU COOLER ซิงค์ลม รองรับ Ryzen 5 5600", None),                       # a cooler names the CPUs it fits
    ("โน้ตบุ๊ค Ryzen 7 7700 แรม 16GB", "notebook"),
    ("AMD Ryzen 7 9800X3D", None), ("CPU Ryzen 5 5600 / 5600X", None),    # not in the table, two models
    ("เครื่องปั่น 5600 วัตต์", None), ("", None),
    ("CORSAIR POWER SUPPLY (CYBENETICS GOLD) 750W CX750 WHITE (CP-9020329-NA) - A0188032", "psu"),          # Fix's own listings
    ("Cooler Master MWE Gold V4 1000 FM BL W/EU cord (Power Supply)", "psu"),
    ("พาวเวอร์ซัพพลาย (Power Supply) รุ่น Cooler moster POWER SUPPLY MWE Gold V4 1000 FM BL W/EU cord", "psu"),       # the shop's spelling
    ("UGREEN Qi2 15W +PD20W 10000mAh แม่เหล็กไร้สายชาร์จเร็ว 2-in-1 15W ไร้สายชาร์จ 20w ชาร์จ Power Bank สําหรับ iPhone 17", "powerbank"),   # ไร้สาย + ชาร์จ is no cable
    ("สายชาร์จ Type-C สำหรับ Power Bank", None),
    ("LEXAR 1 TB SSD M.2 PCIe 4.0 NQ780 NVMe M.2 2280 - A0171452", "ssd"), ("KIOXIA 1 TB SSD M.2 PCIe 4.0 (LSF10Z001TG8) NVMe M.2 2280 - A0178222", "ssd"),
    ("SSDแท้ NVMe 500GB Gen4 สำหรับ Notebook และ PC", "ssd"), ("WD_BLACK SN850X 2TB NVMe SSD with Heatsink for PS5", "ssd"),
    ("SSD M.2 NVMe Gen4 ความเร็วสูง ประกัน 5 ปี", "ssd"),                                          # no size: the board asks
    ("HIKSEMI 2 TB SSD SATA CITY E100 - A0153459", "flash"), ("SSD SATA 2.5\" M.2 adapter 512GB", None),               # another object
    ("SSD M.2 SATA 512GB", "ssd"), ("WD 1 TB SSD M.2 SATA BLUE (S100T3B0B)", "ssd"),        # the same stick, another plug (wd-blue 12-25)
    ("WD HDD (ฮาร์ดดิสก์) WD PURPLE 1TB-8TB SATA 5400RPM CMR", "hdd"), ("Samsung T7 External SSD 1TB NVMe", None),
    ("กล่องใส่ SSD M.2 NVMe USB 3.2 Gen 2 10Gbps", None), ("M.2 SSD Heatsink ฮีทซิงค์ NVMe 2280", None), ("ฮีทซิงค์ SSD M.2 NVMe", None),
    ("ACER Notebook Aspire Lite 14 SSD 512GB PCIe NVMe", "notebook"), ("ASUS Vivobook 15 Core i5-13420H SSD 512GB NVMe", "notebook"),
    ("Lenovo IdeaPad RAM 16GB SSD 512GB NVMe", "notebook"), ("Adapter PCIe to M.2 NVMe SSD", None),
    ("[CCC] AUKEY PB-Y92 Swivel Mini พาวเวอร์แบงค์ 20000mAh 35W Powerbank ชาร์จเร็ว สาย USB-C ในตัว 2 เส้น Digital Display", "powerbank"),
    ("ประกัน1ปี (CCC)Yoobao PD12 PD22.5W 1/20000mah มีสายในตัว2สายC-L 3.0 Powerbank พาวเวอร์แบงค์ แบตสำรอง", "powerbank"),
    ("NEXT CPU AMD AM4 RYZEN 5 5500X3D (NEXT) - A0182468", "chip"),
    ("CUKTECH BP01 + BF02 พัดลม Jet Fan พัดลมพกพา พร้อมแบตสำรองแบบ Power-Pin 5000mAh ลมแรง 11 m/s", "handfan"),
    ("ไฟฉายแรงสูง 4000mAh ใช้เป็น Power Bank ได้", None), ("กระเป๋าใส่พาวเวอร์แบงค์ กันกระแทก", None),
    ("เคสคอมพิวเตอร์ ATX พร้อม Power Supply 550W", None), ("สายต่อ Power Supply 24PIN Extension Cable", None),
    ("Switching Power Supply 12V 10A 120W", None),
    ("ACER MONITOR 21.5'' EK221QG3BI (IPS, VGA, HDMI) 120Hz - A0179182", "monitor"), ("ASUS MONITOR 27'' TUF GAMING VG27AQ5F (IPS,DP,HDMI, SPK) 2K 220Hz", "monitor"),
    ('LENOVO MONITOR 34" LEGION 34W-2C 68F6GACBTH (VA, HDMI, DP) 240Hz', "monitor"), ('LG MONITOR 27" UltraGear 27G41WB-B (IPS, HDMI, DP) 155Hz OC', "monitor"),
    ("ACER MONITOR 21.5'' EK221QJ0BI (VA, VGA, HDMI) 120Hz", "monitor"), ("LENOVO จอคอมพิวเตอร์ MONITOR 27'' LOQ 27Q-10 (IPS, HDMI, DP) 180Hz", "monitor"),
    ("SAMSUNG จอคอมพิวเตอร์ MONITOR  27'' ESSENTIAL G3 G31H LS27HG310EEXXT (IPS, HDMI) 144Hz", "monitor"),
    ("DAHUA จอคอมพิวเตอร์ MONITOR 23.8 LM24-B221YS (IPS, ,VGA,HDMI, SPK) 144Hz", "monitor"), ("จอคอมพิวเตอร์ 24 นิ้ว พร้อมสาย HDMI ต่อ Notebook ได้", "monitor"),
    ("ขาตั้งจอคอมพิวเตอร์ 17-32 นิ้ว", None), ("Monitor Arm 27 inch", None), ("Monitor Light Bar โคมไฟแขวนจอคอม 24 นิ้ว", None), ("ฟิล์มกันรอยจอคอม 27 นิ้ว", None),
    ("สาย HDMI ต่อจอคอม 4K 120Hz", None), ("ลำโพงมอนิเตอร์ Studio Monitor 50Hz-20kHz", None), ("In-Ear Monitor 20Hz-20kHz", None), ("Baby Monitor 5 นิ้ว HDMI", None),
    ("Portable Monitor 15.6 นิ้ว IPS HDMI", None), ("จอคอม OLED 27 นิ้ว 240Hz", None), ("COMPUTER SET Ryzen 5 5600 พร้อมจอคอม 24 นิ้ว", "pcset"), ("โน้ตบุ๊ค + Monitor 24 นิ้ว", None),
    ("การ์ดจอ RTX 4060 ต่อ 4 Monitor HDMI DP", "gpu"), ("เครื่องวัดความดัน Blood Pressure Monitor จอ 24 นิ้ว", None), ("USB-C Hub Dual Monitor HDMI 4K 60Hz", None),
    ("CUKTECH AD653U GaN AVS 65W (สูงสุด100W) หัวชาร์จเร็ว มีจอแสดงผล for iPhone 18 PD 3.2 , QC 3.0, MiPP -24M", "charger"),
    ("CUKTECH AD1204U หัวชาร์จ 120W 4 พอร์ต เชื่อมต่อแอป Xiaomi Home รองรับ PD3.0 , PPS (รับประกัน 2 ปี)", "charger"),
    ("CUKTECH AD653 AVS 90W GaN หัวชาร์จเร็ว ชาร์จ 3 อุปกรณ์ PD 3.2 , PPS , UFCS , SCP สำหรับ iPhone 18 -24M", "charger"), ("CUKTECH TA1208 AVS Desktop Charger 120W Max PD3.2", "charger"),
    (UGREEN, "charger"), ("หัวชาร์จ GaN 65W สำหรับ Notebook MacBook", "charger"), ("Baseus Adapter GaN5 Pro 65W", "charger"), ("CUKTECH AD653U GaN AVS 65W", "charger"), ("GAN 356 Rubik Cube", None), ("GaN Power Supply 240W", "psu"),
    ("TP-Link USB WiFi Adapter for Desktop PC", None), ("DELL Desktop Monitor 24 นิ้ว IPS 100Hz with Adapter", "monitor"), ("ที่ชาร์จ USB ตั้งโต๊ะ 65W", "charger"),
    ("LG Monitor 27 นิ้ว IPS 144Hz + GaN Adapter 65W", "monitor"), ("USB Wall Adapter", None), ("Anker 65W GaN Wall Charger", "charger"),
    ("2026 3‑In‑1 TEC Cooling Magnetic Wireless Charger Stand for iPhone, Apple Watch SE 2‑8, Airpods", None), ("หัวชาร์จในรถ GaN 65W", None), ("Car Charger GaN 100W", None),
    ("สายชาร์จ Type-C 100W ใช้กับหัวชาร์จ GaN", None), ("พัดลมตั้งโต๊ะ ชาร์จ USB แถมหัวชาร์จ", None), ("สว่านไร้สาย 21V พร้อมหัวชาร์จ", "tool"), ("ปลั๊กพ่วง GaN 65W หัวชาร์จในตัว", None),
    ("โคมไฟ (ไม่รวมหัวชาร์จ)", None), ("แท่นชาร์จไร้สาย GaN 15W", None), ("แท่นชาร์จแบตสว่าน Makita", None), ("ที่ชาร์จถ่าน AA ตั้งโต๊ะ", None),
    ("Lenovo Notebook IPS 144Hz USB-C Adapter GaN 65W", None),
    (STRIX, "gpu"), ("VGA (การ์ดแสดงผล) ASUS DUAL GEFORCE RTX 5060 TI O8G - 8GB GDDR7", "gpu"), ("การ์ดจอ MSI RTX 4060 VENTUS 2X BLACK 8G OC", "gpu"),
    ("SAPPHIRE PULSE RADEON RX 9070 XT 16GB GDDR6", "gpu"), ("การ์ดจอ RTX 5060 / RTX 5070", None), ("Notebook Gaming RTX 4050 16GB", "notebook"),
    ("ASUS TUF Gaming A15 Ryzen 7 RTX 4050 6GB", None), ("Advice Computer Set AMD #A298 Ryzen 5 5600 RTX3060 12GB", "pcset"), ("ขาค้ำการ์ดจอ RTX 4090", None),
    ("สาย Riser PCIe 4.0 การ์ดจอ RTX 4080", None), ("พัดลมการ์ดจอ RTX 3060 อะไหล่", None), ("Power Supply 850W รองรับ RTX 5070", None), ("SONY RX100 VII กล้อง", None),
    ("COMPUTER SET Intel i7-14700 NO VGA", "pcset"), ("เคสคอม รองรับการ์ดจอ RTX 5090", None), ("RTX 4060 DDR5 32GB gaming", None)])
def test_scene_of_a_title(title, scene):
    assert i3.scene_of(title) == scene


def test_offer_reads_the_facts_and_writes_the_board_line():
    o = i3.offer(X3D, "hands")
    assert o["ready"] and "6 คอร์ 12 เธรด" in o["board_line"] and "96 MB" in o["board_line"] and i3.BOARD_RE.search(o["board_line"])
    assert "ความยาวคลิปเท่าเดิม" in i3.offer(X3D, "presenter")["board_line"]
    assert i3.offer(X3D, "gameplay") is None
    p = i3.offer(PSU, "product")["facts"]
    assert (p["watts"], p["eff"], p["colour"]) == (750, "80 PLUS Bronze", "black")
    assert i3.offer("UGREEN 10000mAh Power Bank", "hands")["facts"]["colour"] == ""                          # a brand is no colour
    two = i3.offer("Power Bank 10000mAh / 20000mAh", "product")
    assert not two["ready"] and two["missing"] == ["mah"] and "board_line" not in two
    assert "10,000 / 20,000 mAh" in two["ask_line"] and i3.ASK_RE.search(two["ask_line"]) and not i3.BOARD_RE.search(two["ask_line"])
    got = i3.offer("Power Bank 10000mAh / 20000mAh", "product", given={"mah": 20000})
    assert got["ready"] and "20,000 mAh" in got["board_line"]


@pytest.mark.parametrize("title,fact", [
    ("Yoobao PD12 PD22.5W 1/20000mah Powerbank", None), ("Power Bank 10000/20000mAh", None), ("Power Bank 10,000-30,000 mAh", None),
    ("Power Bank PD 22.5W/20000mAh", 20000), ("ORSEN E29-30000mAh Power Bank", 30000), ("Power Bank QC3.0/20000mAh", 20000),
    ("Power Bank 20000mAh แบตสำรอง 20,000 mAh", 20000), ("Power Supply 650/750/850W", None), ("Power Supply 650W-750W", None),
    ("Power Supply CX750-750W", 750), ("Power Bank QC 3.0 / 20000mAh", 20000), ("Power Bank PD 3 / QC 3 / 20000mAh", 20000),
    ("Power Bank iPhone 17 / 20000mAh", 20000), ("Power Bank 10/20000mAh", None), ("Power Supply ATX 3.1 / 750W", 750),
    ("Power Supply 120-240V 750W", 750)])
def test_two_sizes_name_none(title, fact):
    o = i3.offer(title, "product")
    assert (o["facts"].get("mah") or o["facts"].get("watts")) == fact and o["ready"] == bool(fact)
    assert fact or "ส่งเลขมา" in o["ask_line"]


def test_an_ssd_is_read_off_its_title():
    o = i3.offer("LEXAR 1 TB SSD M.2 PCIe 4.0 NQ780 NVMe M.2 2280 - A0171452", "hands", "LEXAR 1TB SSD NQ780")
    assert o["facts"] == {"gb": 1000, "pcie": "4.0", "read_mbs": None} and "1 TB" in o["board_line"] and "PCIe 4.0" in o["board_line"]
    f = lambda t: i3.facts_from("ssd", t)
    assert f("SSD NVMe 512GB Gen4x4 6Gb/s 600TBW")["gb"] == 512 and f("SSD NVMe Gen4x4")["pcie"] == "4.0"
    assert f("SSD NVMe PCIe 4.0 (PCIe 3.0)")["pcie"] == "" and f("SSD NVMe 1TB 5000MB/s")["gb"] == 1000
    for one in ("SSD NVMe PCIe 4.0 / 1TB", "SSD M.2 2280 | 1TB NVMe", "SSD NVMe Gen 4 - 1TB", "SSD M.2 / 1TB PCIe", "SSD NVMe PCIe 1TB", "SSD PCIe Gen4x4 2280/1TB"):
        assert f(one)["gb"] == 1000, one
    for many in ("SSD NVMe 1/2TB", "SSD NVMe 512GB/1TB/2TB", "SSD NVMe 1TB-4TB", "SSD NVMe 256/512GB PCIe 4.0"):
        assert f(many)["gb"] is None, many
    two = i3.offer("SSD M.2 NVMe 512GB/1TB", "hands")
    assert two["missing"] == ["gb"] and "512 GB / 1 TB" in two["ask_line"]
    assert "ไม่ชัด" in i3.offer("SSD M.2 NVMe Gen4", "hands")["ask_line"]


def test_an_ssd_speed_is_on_screen_only_when_the_listing_prints_it():
    title, facts = "LEXAR 1 TB SSD M.2 PCIe 4.0 NQ780 NVMe", {"gb": 1000, "pcie": "4.0", "read_mbs": 6000}
    with pytest.raises(i3.Stop, match="6000 MB/s"):
        i3.check_facts("ssd", facts, [title], ["img1.jpg"], lambda p: "NQ780 up to 5000MB/s 6000")
    i3.check_facts("ssd", facts, [title], ["img1.jpg"], lambda p: "up to 6,000 MB/s read")
    assert "อ่านข้อมูลสูงสุด 6,000 MB/s" in i3.texts_of("ssd", facts) and i3.texts_of("ssd", {"gb": 512}) == ["ความจุ 512 GB"]
    for bad in ({"gb": 1.5}, {"gb": 1000, "pcie": "4"}, {"gb": 1000, "read_mbs": 60000}, {"gb": 1000, "dram": 1}):
        assert i3.shape_problem("ssd", bad)
    assert i3.scene_steps("ssd", {"gb": 1000}) == ["fill"] and i3.scene_steps("ssd", facts) == ["fill", "read"]
    t0, t1, beats = i3.window("ssd", facts, {"fill": 2}, TALK)                    # the run to the contacts may be left out
    assert list(beats) == ["fill"] and i3.scene_spec("ssd", facts, beats, t0, t1 - t0, 30)["template"] == "ssd"


def test_a_monitor_is_read_off_its_title():
    f = lambda t: i3.facts_from("monitor", t)
    assert f("ACER MONITOR 21.5'' EK221QG3BI (IPS, VGA, HDMI) 120Hz") == {"hz": 120, "inch": 21.5, "panel": "IPS"}
    assert f('LENOVO MONITOR 34" LEGION 34W-2C (VA, HDMI, DP) 240Hz') == {"hz": 240, "inch": 34, "panel": "VA"}
    assert f("จอคอม 27 นิ้ว 1ms/180Hz ไฟ 220V 50/60Hz") == {"hz": 180, "inch": 27, "panel": ""}
    assert f("MONITOR 27'' IPS/VA 24'' 4K 160Hz")["panel"] == "" and f("MONITOR 27'' IPS 24''")["inch"] is None
    two = i3.offer("MONITOR 27'' (IPS) 4K 160Hz / FHD 320Hz", "presenter")                        # one screen, two modes
    assert two["missing"] == ["hz"] and "160 / 320 Hz" in two["ask_line"] and "ให้โชว์เลขไหน" in two["ask_line"]
    assert "ไม่ชัด" in i3.offer("จอคอม 27 นิ้ว IPS", "presenter")["ask_line"]
    facts = {"hz": 155, "inch": 27, "panel": "IPS"}
    assert 'จอ 27"' in i3.texts_of("monitor", facts) and "ภาพเปลี่ยนได้ 155 ครั้งต่อวินาที" in i3.texts_of("monitor", facts)
    with pytest.raises(i3.Stop, match="VA"):
        i3.check_facts("monitor", {"hz": 155, "panel": "VA"}, ["LG MONITOR 27 นิ้ว IPS 155Hz VGA"])
    for bad in ({"hz": "155"}, {"hz": 155, "panel": "OLED"}, {"hz": 155, "inch": "27"}, {"hz": 155, "res": "2K"}, {}):
        assert i3.shape_problem("monitor", bad), bad


@pytest.mark.parametrize("text,c,a", [
    (UGREEN, 4, 2), ("GaN 2C1A 65W", 2, 1), ("USB-C 2 USB-A", None, 2), ("USB-C x2 + USB-A x1", 2, 1), ("USB-C 2 ช่อง USB-A 1 ช่อง", 2, 1), ("4 USB C+2 USB A", 4, 2),
    ("USB-C1 USB-C2 USB-C3 USB-C4 USB-A1 USB-A2", 4, 2), ("USB-C1 USB-C4", None, None), ("PD 3 USB-C", None, None), ("PD3.0 2 USB-C", 2, None), ("หัวชาร์จ 120W 4 พอร์ต", None, None),
    ("หัวชาร์จ GaN 65W 3 พอร์ต USB-C USB-A", None, None), ("หัวชาร์จ 45W 2 พอร์ต USB-C", 2, None), ("2 พอร์ต USB-C + 1 พอร์ต USB-A", None, None), ("2 USB-C + 1 USB-A", 2, 1)])
def test_ports_a_charger_names(text, c, a):
    assert (i3.port_count(text, "c"), i3.port_count(text, "a")) == (c, a)


def test_a_charger_shows_only_what_the_listing_prints():
    o = i3.offer(UGREEN, "hands")
    assert o["ready"] and (o["facts"]["out_w"], o["facts"]["gan"], o["facts"]["desk"]) == (100, True, True) and "100W ด้วยชิป GaN → 4 USB-C + 2 USB-A" in o["board_line"]
    two = i3.offer("CUKTECH AD653U GaN AVS 65W (สูงสุด100W) หัวชาร์จเร็ว", "hands")
    assert two["missing"] == ["out_w"] and "65 / 100 วัตต์" in two["ask_line"] and "ให้โชว์เลขไหน" in two["ask_line"]
    assert i3.offer("หัวชาร์จ 65/100W", "hands")["facts"]["out_w"] is None and i3.offer("หัวชาร์จ PD 3.0 / 65W", "hands")["facts"]["out_w"] == 65
    assert i3.offer("CUKTECH TA1208 AVS แท่นชาร์จ Desktop Charger 120W Max PD3.2 พร้อมเต้ารับไฟ 2500W รองรับหน้าจอขนาด 2.8 นิ้ว- 2Y", "presenter")["facts"]["out_w"] == 120
    plain = i3.offer("CUKTECH AD1204U หัวชาร์จ 120W 4 พอร์ต", "hands")                       # not one word of GaN, no ports it cannot name
    assert plain["ready"] and "GaN" not in plain["board_line"] and i3.scene_steps("charger", plain["facts"]) == ["power"]
    title = "หัวชาร์จ 120W 4 พอร์ต"
    for facts, why in (({"out_w": 120, "gan": True}, "GaN"), ({"out_w": 120, "usb_c": 3}, "3 USB-C"), ({"out_w": 100}, "100W")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("charger", facts, [title])
    i3.check_facts("charger", {"out_w": 120, "usb_c": 3, "usb_a": 1}, [title], ["img1.jpg"], lambda p: "USB-C1 USB-C2 USB-C3 1 USB-A")
    for bad in ({"out_w": 65.5}, {"out_w": 900}, {"out_w": 65, "usb_c": 5, "usb_a": 3}, {"out_w": 65, "usb_c": "2"}, {"out_w": 65, "gan": "yes"}, {"out_w": 65, "ports": 4}):
        assert i3.shape_problem("charger", bad), bad


def test_a_graphics_card_is_read_off_its_title():
    f = lambda t: i3.facts_from("gpu", t)
    assert f(STRIX) == {"model": "RTX 5070 Ti", "vram_gb": 16, "mem": "GDDR7", "fans": None, "colour": ""}
    assert f("ASUS DUAL RTX 5060 TI O8G GDDR7 28Gbps PCIe 5.0")["vram_gb"] == 8 and f("GIGABYTE RTX5070-16G")["vram_gb"] == 16
    assert f("RTX 4070 Ti SUPER 16GB GDDR6X TRIPLE FAN WHITE") == {"model": "RTX 4070 Ti SUPER", "vram_gb": 16, "mem": "GDDR6X", "fans": 3, "colour": "white"}
    assert f("RADEON RX7900XTX 24GB")["model"] == "RX 7900 XTX" and f("Intel ARC B580 12GB")["model"] == "Arc B580"
    o = i3.offer(STRIX, "hands")
    assert o["ready"] and "RTX 5070 Ti" in o["board_line"] and "16 GB GDDR7" in o["board_line"]
    two = i3.offer("การ์ดจอ RTX 5060 Ti 8GB/16GB", "hands")
    assert two["missing"] == ["vram_gb"] and "8 / 16 GB" in two["ask_line"] and "แรมการ์ดจอ" in i3.offer("การ์ดจอ RTX 5060", "hands")["ask_line"]
    facts = {"model": "RTX 5070 Ti", "vram_gb": 16, "mem": "GDDR7", "fans": 3}
    i3.check_facts("gpu", facts, [STRIX])
    for bad, why in (({"model": "RTX 5070"}, "RTX 5070"), ({"vram_gb": 12}, "12 GB"), ({"mem": "GDDR6"}, "GDDR6"), ({"fans": None}, "count the big fans"), ({"fans": 4}, "count the big fans"),
                     ({"model": "RTX5070TI"}, "written like that"), ({"tdp": 300}, "not read")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("gpu", {**facts, **bad}, [STRIX])
    assert i3.scene_steps("gpu", facts) == ["memory", "cool"] and "ระบายความร้อน 3 พัดลม" in i3.texts_of("gpu", facts)
    for m, theme in (("RTX 5070 Ti", "green"), ("RX 9070 XT", "red"), ("Arc B580", "blue")):
        assert i3.scene_spec("gpu", {**facts, "model": m}, {}, 0, 5, 30)["theme"] == theme


PURPLE = "WD HDD (ฮาร์ดดิสก์) WD PURPLE 1TB-8TB SATA 5400RPM CMR Warranty 3 Years"
PASSPORT = "WD 2 TB EXT HDD 2.5\'\' MY PASSPORT BLACK (BG6U0020BBK - A0187777"


@pytest.mark.parametrize("title,scene", [
    (PASSPORT, "hdd"), ("Seagate One Touch External Hard Disk 1TB Portable USB 3.2", "hdd"),
    ("External HDD 2.5 นิ้ว 2TB พกพา ยี่ห้ออะไรก็ได้", "hdd"), ("ฮาร์ดดิสก์ภายนอก 500GB USB 3.0", "hdd"),
    ("MY PASSPORT 4TB BLACK", "hdd"),
    (PURPLE, "hdd"), ("WD HDD ฮาร์ดดิสก์ 3.5 นิ้ว 1TB/2TB/3TB/4TB", "hdd"),       # the bare drive: the same platter, no case
    ("Seagate SkyHawk 4TB HDD สำหรับกล้องวงจรปิด SATA 3.5\"", "hdd"), ("Seagate IronWolf 8TB NAS HDD 7200RPM SATA", "hdd"), ("Toshiba Internal Hard Drive 6TB แถมสาย SATA", "hdd"),
    ("ชุดกล้องวงจรปิด 4 ตัว พร้อม HDD 1TB SATA", None), ("Synology DS224+ 2 bay NAS รองรับ HDD SATA 3.5\"", None), ("เครื่องบันทึก NVR 8 ช่อง HDD 2TB SATA", None),
    ("HDD 1TB SATA ลงเกม PS2 175 games", None), ("ถาดใส่ HDD 3.5 นิ้ว SATA", None), ("HDD Docking Station SATA 3.5\"", None), ("สาย SATA HDD 3.5 นิ้ว", None),
    ("คอมประกอบ i5-12400F HDD 1TB SATA", "pcset"),
    ("External SSD T7 1TB NVMe", None), ("HDD enclosure 2.5 USB 3.0", None),   # a box, not the drive
    ("สายต่อ HDD SATA to USB 2.5", None), ("กระเป๋าใส่ HDD พกพา กันกระแทก", None),
    ("ตัวแปลง HDD to USB adapter", None), ("Duplicator หรือ cloner สำหรับ HDD", None),
    ("External HDD สำหรับต่อกล้อง CCTV", None), ("โน้ตบุ๊คพร้อม External HDD 1TB", None),
    ("PS2 External HDD 175/225/275 games (HDD เล่นผ่านคอมพิวเตอร์)", None),       # shipped before the scene existed: it must not change
    ("External HDD 500GB / 1TB", "hdd")])                                      # two sizes: the scene fits, the board asks
def test_an_external_drive_is_read_off_its_title(title, scene):
    assert i3.scene_of(title) == scene


def test_an_external_drive_shows_only_what_the_listing_prints():
    f = lambda t: i3.facts_from("hdd", t)
    assert f(PASSPORT) == {"gb": 2000, "usb": "", "colour": "black"}
    assert f("Seagate One Touch External Hard Disk 1TB Portable USB 3.2") == {"gb": 1000, "usb": "3.2", "colour": ""}
    o = i3.offer(PASSPORT, "hands")
    assert o["ready"] and "เปิดฝา External HDD" in o["board_line"] and "2 TB" in o["board_line"] and i3.BOARD_RE.search(o["board_line"])
    assert "USB" in o["board_line"] and "USB 3.2" not in o["board_line"]        # never printed, never promised
    two = i3.offer("External HDD 500GB / 1TB", "hands")
    assert two["missing"] == ["gb"] and "500 GB / 1 TB" in two["ask_line"] and i3.ASK_RE.search(two["ask_line"]) and not i3.BOARD_RE.search(two["ask_line"])
    assert i3.offer("External HDD 500GB / 1TB", "hands", given={"gb": 1000})["ready"]
    assert i3.scene_steps("hdd", {"gb": 2000}) == ["store", "seek"]
    assert i3.texts_of("hdd", {"gb": 2000}) == ["External HDD", "ความจุ 2 TB", "ส่งข้อมูลผ่าน USB"]
    assert i3.texts_of("hdd", {"gb": 500, "usb": "3.0"})[1] == "ความจุ 500 GB"
    assert i3.claims("hdd", {"gb": 2000})[0][1](PASSPORT) and not i3.claims("hdd", {"gb": 4000})[0][1](PASSPORT)
    for bad in ({"usb": "3.2"}, {"gb": 1.5}, {"gb": 1000, "usb": "4.0"}, {"gb": 50000}, {"gb": 1000, "rpm": 5400}, {}):
        assert i3.shape_problem("hdd", bad), bad
    assert i3.scene_spec("hdd", {"gb": 2000, "usb": "", "colour": "black"}, {"store": 1.0, "seek": 3.1}, 0, 5.4, 30)["theme"] == "blue"


def test_the_ring_finds_the_picture_one_folder_up(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(i3, "ring_point", lambda v, t, ref, d: seen.append(ref) or ((360, 600), ""))
    (tmp_path / "post").mkdir()
    plan = {"shots": ["a.mp4", "b.mp4"], "from_take": "vo_take.wav"}
    ins = {"after_shot": 1, "steps": STEPS}
    fake(tmp_path / "post", monkeypatch, plan, ins)
    (tmp_path / "ref1.jpg").write_bytes(b"x")                                  # imou-sd32 12-29: a plan in post/ got the middle of the frame
    fake(tmp_path / "post", monkeypatch, plan, ins)
    assert seen == [None, str(tmp_path / "ref1.jpg")]


def test_a_bare_hard_drive_is_the_same_scene_without_case_and_usb():
    o = i3.offer(PURPLE, "presenter")                                         # wd-purple-hdd 12-18: a range is no size
    assert o["missing"] == ["gb"] and "1 TB / 8 TB" in o["ask_line"]
    o = i3.offer(PURPLE, "presenter", given={"gb": 8000})
    assert o["ready"] and o["facts"]["internal"] and "ช่อง SATA" in o["board_line"] and "External" not in o["board_line"] and "USB" not in o["board_line"]
    i3.check_facts("hdd", o["facts"], [PURPLE])
    assert i3.texts_of("hdd", o["facts"]) == ["HDD", "ความจุ 8 TB", "ส่งข้อมูลผ่าน SATA"]
    assert i3.scene_spec("hdd", o["facts"], {}, 0, 5, 30)["facts"]["link"] == "SATA" and "link" not in i3.scene_spec("hdd", {"gb": 2000}, {}, 0, 5, 30)["facts"]
    assert i3.facts_from("hdd", "Seagate Exos 24TB HDD SATA 7200RPM")["gb"] == 24000
    for bad in ({"gb": 8000, "internal": True, "usb": "3.0"}, {"gb": 8000, "sata": True}, {"gb": 8000, "internal": "yes"}):
        assert i3.shape_problem("hdd", bad), bad
    with pytest.raises(i3.Stop, match="ใส่ในเครื่อง"):
        i3.check_facts("hdd", {"gb": 2000, "internal": True}, [PASSPORT])        # his drive has a case: it is drawn with one


E100, S560, IMOU = "ลองดู HIKSEMI 2 TB SSD SATA CITY E100 - A0153459", "ลองดู HIKSEMI DUAL USB 3.2 SSD DRIVE RAPIDS S560 1TB WARRANTY 5 YEARS", "ลองดู IMOU 32GB Micro SD Card S1 (85MB/s.) - A0152361"


@pytest.mark.parametrize("title,body", [
    (E100, "box"), ("Samsung 870 EVO 1TB SSD 2.5\" SATA 6Gb/s", "box"), ("SSD SATA 480GB สำหรับ Notebook แถมสาย SATA", "box"),
    (S560, ""), ("SanDisk Ultra Flash Drive 64GB USB 3.0", "stick"), ("แฟลชไดรฟ์พกพา Kingston 128GB Type-C", "stick"),
    (IMOU, "microsd"), ("SanDisk Ultra microSDXC 128GB พร้อม Adapter สำหรับกล้อง", "microsd"), ("SanDisk Extreme Pro SD Card 128GB 200MB/s", "sd"), ("เมมโมรี่การ์ด 64GB ของแท้", ""),
    # another product that has one, takes one or is made for one
    ("กล้องติดรถยนต์ 4K แถม microSD 32GB", None), ("กล้องวงจรปิด WiFi รองรับ microSD 256GB", None), ("โทรศัพท์ Infinix 256GB รองรับ microSD 1TB", None), ("Card Reader USB 3.0 SD Card", None),
    ("กล่องใส่ microSD Card 24 ช่อง", None), ("SSD Enclosure 2.5\" SATA USB 3.2", None), ("สายแปลง SSD SATA to USB 3.0", None), ("ถาดแปลง SSD 2.5 นิ้ว SATA", None),
    ("แฟลชไดรฟ์เพลง 32GB ลูกทุ่ง mp3", None), ("USB Flash Drive 64GB ลง Windows 11", None), ("Notebook Acer i5 RAM 8GB SSD 512GB SATA", None), ("Mini PC N100 SSD 512GB SATA", None),
    ("ลำโพงบลูทูธ รองรับ USB Flash Drive / TF Card", None), ("Android TV Box 4GB/64GB TF Card", None), ("Nintendo Switch 2 microSD Express 256GB game", None),
    # a drive of another shape
    ("Samsung T7 Portable SSD 1TB USB 3.2", None), ("External SSD 1TB USB 3.2", None), ("WD 1 TB SSD M.2 SATA BLUE (S100T3B0B)", None), ("LEXAR 1 TB SSD M.2 PCIe 4.0 NQ780 NVMe M.2 2280", None)])
def test_chip_storage_is_read_off_its_title(title, body):
    assert i3.flash_of(title) == body and (i3.scene_of(title) == "flash") == (body is not None)


def test_flash_shows_only_what_the_listing_prints():
    f = lambda t: {k: v for k, v in i3.facts_from("flash", t).items() if v}
    assert f(E100) == {"gb": 2000, "body": "box", "ssd": True, "sata": True}
    assert f(S560) == {"gb": 1000, "ssd": True, "usb": "3.2", "plugs": "ac"}      # an SSD in the shape of a stick: the picture says so
    assert f(IMOU) == {"gb": 32, "body": "microsd", "read_mbs": 85}
    assert i3.offer(IMOU, "hands")["ready"] and "32 GB" in i3.offer(IMOU, "hands")["board_line"] and "ทางหน้าสัมผัส" in i3.offer(IMOU, "hands")["board_line"]
    assert "USB SSD" in i3.offer(S560, "hands")["board_line"] and "ออกทาง USB 3.2" in i3.offer(S560, "hands")["board_line"]          # before anyone looked at the picture
    card = i3.offer("เมมโมรี่การ์ด 64GB ของแท้", "hands")["board_line"]
    assert "การ์ดความจำ" in card and "ออกทางหน้าสัมผัส" in card and "แฟลชไดรฟ์" not in card
    assert "ออกทางขั้วต่อ" in i3.offer("SSD 480GB 2.5 นิ้ว", "hands")["board_line"]
    two = i3.offer("SanDisk Ultra microSD Card 32GB/64GB/128GB", "hands")
    assert two["missing"] == ["gb"] and "32 GB / 64 GB / 128 GB" in two["ask_line"]
    assert i3.offer("SanDisk Ultra microSD Card 32GB/64GB", "hands", says=["SanDisk microSD 64GB"])["facts"]["gb"] == 64
    for title, look in ((E100, {}), (S560, {"body": "stick"}), (IMOU, {})):
        facts = {**i3.facts_from("flash", title), **look}
        i3.check_facts("flash", facts, [title])
        assert i3.scene_steps("flash", facts) == ["fill", "read"]
    assert i3.texts_of("flash", {"gb": 1000, "body": "stick", "ssd": True, "usb": "3.2"}) == ["USB SSD", "ความจุ 1 TB", "ส่งข้อมูลผ่าน USB 3.2"]
    assert i3.texts_of("flash", {"gb": 32, "body": "microsd", "read_mbs": 85})[1:] == ["ความจุ 32 GB", "ความเร็วสูงสุดตามสเปกร้าน 85 MB/s"]
    assert i3.scene_spec("flash", {"gb": 64, "body": "stick", "plugs": "a"}, {}, 0, 5, 30)["facts"]["name"] == "แฟลชไดรฟ์"
    for bad, why in (({"body": None}, "facts.body"), ({"body": "stick"}, "facts.plugs"), ({"body": "sd", "sata": True}, "sata to a box"), ({"body": "box", "usb": "3.2"}, "belong to a stick"),
                     ({"body": "box", "gb": 2}, "whole number"), ({"body": "box", "gb": 512}, "512 GB")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("flash", {"gb": 2000, **bad}, [E100])
    js = open(os.path.join(i3.ASSETS, "flash.js"), encoding="utf-8").read()
    assert all(f"    {b}: {{ L:" in js for b in i3.FLASH_BODIES)


MATI = "ลองดู 【รับประกัน10ปี】Matikaili บล็อกไฟฟ้า ประแจไฟฟ้าไร้สาย 21V/48V 4580N.m มอเตอร์ไร้แปรงถ่าน แบต2ก้อน บล็อกไฟฟ้าไร้สาย"
RATCHET = "ลองดู ประแจไฟฟ้าไร้สาย 3/8 นิ้ว มุมขวา 320N.M ชุด 12 ชิ้น พร้อมไฟLED มอเตอร์ทองแดง ประแจวงล้อไฟฟ้า"
DELI = "Deli ไขควงไฟฟ้า สว่านไขควงไร้สาย 3.6V มีไฟ LED ใช้งานเอนกประสงค์ Cordless Screwdriver"
DECKER = "ลองดู Decker สว่านไร้สาย สว่าน 2/3 ระบบ แบตเตอรี่ 2 ก้อน รองรับงานหนัก เจาะเหล็ก เจาะคอนกรีต"


@pytest.mark.parametrize("title,scene", [
    (MATI, "tool"), (RATCHET, "tool"), (DELI, "tool"), (DECKER, "tool"), ("AirNub ไขควงไฟฟ้าพกพา ไร้สาย 47pcs", "tool"),
    ("【ใช้ 5 ปีไม่เสีย】 ไขควงไฟ้ฟ้า แรงบิดใหญ่ สว่านไฟฟ้า ชุดไขควง 47PCS", "tool"), ("Makita Cordless Drill 12V", "tool"), ("Impact wrench 1/2 cordless 21V", "tool"),
    ("สว่านไร้สาย 20V แถมแบตสำรอง", "tool"),                                # a spare battery makes no power bank
    ("มอเตอร์ไร้แปรงถ่าน สว่านไร้สาย 21V แถมดอกสว่าน กล่อง", "tool"),
    ("1000 โวลต์ VDE 13 ชิ้น ฉนวนไขควงช่างไฟฟ้า (HP302)", None), ("ไขควงวัดไฟฟ้า", None), ("ชุดไขควง ซ่อมเครื่องใช้ไฟฟ้า", None),
    ("ประแจเลื่อน 6/8/10/12 นิ้ว ด้ามจับกันลื่น", None), ("ประแจปอนด์ 200N.m", None), ("12 ชิ้น ชุดบล็อกเครื่องมือช่าง ชุดประแจ ขนาด 1/2 นิ้ว", None),
    ("HYUNDAI ตลับเมตรเหล็ก ระบบล็อกอัตโนมัติ", None), ("บล็อกไฟฟ้า ฝังผนัง 2x4", None),
    ("ดอกสว่านไร้สาย 21V", None), ("ลูกบล็อกไฟฟ้า ไร้สาย", None), ("แบตเตอรี่สว่านไร้สาย 21V", None), ("แบตเตอรี่ 21V สำหรับสว่านไร้สาย", None),
    ("กล่องใส่สว่านไร้สาย", None), ("แปรงขัดพื้นติดสว่านไฟฟ้า", None), ("เครื่องพ่นยาไร้สาย 21V ใช้แบตสว่าน", None), ("เลื่อยไร้สาย 21V", None)])
def test_an_electric_tool_is_read_off_its_title(title, scene):
    assert i3.scene_of(title) == scene


def test_a_tool_shows_the_torque_or_the_volts_of_its_listing(tmp_path, monkeypatch, capsys):
    f = lambda t: {k: v for k, v in i3.facts_from("tool", t).items() if v}
    assert f(MATI) == {"nm": 4580, "brushless": True}                       # 21V/48V = two: not shown, and no question while the torque is there
    assert f(RATCHET) == {"nm": 320} and f(DELI) == {"volt": 3.6}            # ทองแดง / ไฟฟ้า are no colours
    assert f("ไขควงไฟฟ้า 4.5N.m สีดำ") == {"nm": 4.5, "colour": "black"} and f("สว่านไฟฟ้า 220V 13มม") == {}
    assert i3.facts_from("charger", "หัวชาร์จไฟฟ้า GaN 65W")["colour"] == ""
    o = i3.offer(MATI, "hands")
    assert o["ready"] and "4,580 N.m ตามสเปกร้าน" in o["board_line"] and "แบต" not in o["board_line"]
    assert "ไฟ 3.6V เข้ามอเตอร์" in i3.offer(DELI, "hands")["board_line"]
    ask = lambda t: i3.offer(t, "hands")["ask_line"]
    assert "แรงบิดหรือโวลต์ (N.m / V)" in ask(DECKER) and "(21 / 48 V)" in ask("สว่านไร้สาย 21V/48V") and "(280 / 320 N.m)" in ask("บล็อกกระแทกไร้สาย 280/320 N.m")
    assert "(3.6 / 4.2 V)" in ask("ไขควงไฟฟ้า 3.6V หรือ 4.2V") and "(48 / 88 V)" in ask("สว่านไร้สาย 48V 88V")
    good = {"nm": 320, "body": "ratchet", "tip": "socket"}
    assert not i3.shape_problem("tool", good) and not i3.shape_problem("tool", {"volt": 3.6, "body": "straight", "tip": "bit", "nm": None})
    for bad in ({"tip": None}, {"body": ""}, {"tip": "bit"}, {"nm": None}, {"nm": "320"}, {"volt": 220}, {"rpm": 1}):
        assert i3.shape_problem("tool", {**good, **bad}), bad
    with pytest.raises(i3.Stop, match="ไร้แปรงถ่าน"):
        i3.check_facts("tool", {**good, "brushless": True}, [RATCHET])
    with pytest.raises(i3.Stop, match="21V"):
        i3.check_facts("tool", {**good, "volt": 21}, [RATCHET])
    talk = [(0, 2), (2.2, 4), (4.3, 6.5), (7, 8)]
    with pytest.raises(i3.Stop, match="drive is missing"):                    # the torque counts up there
        i3.window("tool", good, {"motor": 1}, talk)
    assert i3.window("tool", {"volt": 21}, {"motor": 1}, talk)
    assert i3.texts_of("tool", {**good, "volt": 88})[2:4] == ["แรงดันไฟตามสเปกร้าน 88V", "แรงบิดตามสเปกร้าน 320 N.m"]
    j = {"job": "t", "mode": "hands", "workdir": str(tmp_path), "product": DECKER}
    monkeypatch.setattr(clipjob, "load", lambda n: j); monkeypatch.setattr(clipjob, "order_title", lambda j: j["product"])
    monkeypatch.setattr(i3, "sources", lambda j, wd: ([DECKER, "แรงดัน 3.6V"], []))
    assert i3.main(["offer", "t", "--fact", "volt=3.6"]) == 0 and "3.6V" in capsys.readouterr().out       # the shape is asked by make, not here
    assert i3.main(["offer", "t", "--fact", "volt=12"]) == 2 and i3.main(["offer", "t", "--fact", "gb=1"]) == 2
    j["product"] = "การ์ดจอ ASUS DUAL RTX 5060 GDDR7"                       # the same for the fans of a card
    monkeypatch.setattr(i3, "sources", lambda j, wd: ([j["product"], "8GB"], []))
    assert i3.main(["offer", "t", "--fact", "vram_gb=8"]) == 0


KAISER = "ลองดู พัดลมอุตสาหกรรม 18 นิ้ว พัดลมตั้งพื้น 3 ใบพัด ลมแรง เสียงเงียบ ทนทาน ส่ายซ้าย-ขวา ปรับก้ม-เงยได้ รุ่น GD-PF3YH 18"


@pytest.mark.parametrize("title,scene", [
    (KAISER, "fan"), ("CREATE GO พัดลมไฟฟ้า 16 นิ้ว ตั้งโต๊ะ ใบพัด 5 ใบ ปรับแรงลม 3 ระดับ ส่าย 120°", "fan"), ("Hatari พัดลมสไลด์ 14 นิ้ว S14M1 (สีขาว)", "fan"),
    ("พัดลมติดผนัง 16/18 นิ้ว", "fan"), ("Industrial Fan 24 inch", "fan"), ("พัดลมตั้งพื้น 16 นิ้ว พร้อมรีโมท", "fan"),
    ("Anitech พัดลมเทอร์โบ 8 นิ้ว 2-in-1 SMF7200 พร้อมโคมไฟ", None), ("CUKTECH BP01 + BF02 พัดลมพกพา Jet Fan", "handfan"), ("พัดลมตั้งโต๊ะ USB 6 นิ้ว", None),
    ("พัดลมไอเย็น ตั้งพื้น 20 ลิตร", None), ("พัดลมเพดาน 56 นิ้ว", None), ("พัดลมระบายอากาศ ติดผนัง 8 นิ้ว", None), ("ผ้าคลุมพัดลมตั้งพื้น 16 นิ้ว", None),
    ("ใบพัดพัดลมตั้งพื้น 16 นิ้ว", None), ("ตะแกรงพัดลม 18 นิ้ว อุตสาหกรรม", None), ("พัดลมเคส 120mm", None), ("รีโมทพัดลมตั้งพื้น", None)])
def test_a_fan_is_read_off_its_title(title, scene):
    assert i3.scene_of(title) == scene


def test_a_fan_shows_the_inches_of_its_listing_and_the_blades_of_its_picture():
    f = lambda t: i3.facts_from("fan", t)
    assert f(KAISER) == {"inch": 18, "blades": 3, "colour": ""} and f("พัดลมไฟฟ้า 16 นิ้ว ตั้งโต๊ะ ใบพัด 5 ใบ 3 ระดับ สีดำ") == {"inch": 16, "blades": 5, "colour": "black"}
    o = i3.offer(KAISER, "hands")
    assert o["ready"] and "18 นิ้ว" in o["board_line"] and "3 ใบพัด" in o["board_line"] and i3.BOARD_RE.search(o["board_line"])
    two = i3.offer("พัดลมติดผนัง 16/18 นิ้ว", "hands")
    assert two["missing"] == ["inch"] and "16 / 18 นิ้ว" in two["ask_line"]
    good = {"inch": 18, "blades": 3, "colour": "black"}
    i3.check_facts("fan", good, [KAISER])
    for bad, why in (({"blades": None}, "count the blades"), ({"blades": 9}, "count the blades"), ({"inch": 20}, "20 นิ้ว"), ({"inch": 80}, "6-36"), ({"rpm": 1300}, "not read")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("fan", {**good, **bad}, [KAISER])
    with pytest.raises(i3.Stop, match="blow is missing"):                     # the inches count up there
        i3.window("fan", good, {"spin": 1}, [(0, 2), (2.2, 4), (4.3, 6.5), (7, 8)])


BF02 = "ลองดู CUKTECH BF02 + BC01 พัดลม Jet Fan พัดลมพกพา พร้อมสายต่อพ่วงแม่เหล็ก Power-Pin ลมแรง 11 m/s จ่ายไฟสูงสุด 33W -1Y"


@pytest.mark.parametrize("title,facts", [
    (BF02, {"form": "jet", "ms": 11}), ("พัดลมพกพา เทอร์โบ 100 ระดับ", {"levels": 100}), ("พัดลมพกพา ปรับแรงลม 3 ระดับ", {"levels": 3}), ("พัดลมมือถือ 4 นิ้ว สีชมพู", {"inch": 4, "colour": "pink"}),
    ("พัดลมจิ๋ว ชาร์จ USB", {}), ("Portable Fan 5000mAh", {}), ("JISULIFE Handheld Fan Pro1", {}), ("พัดลมพกพา 3 ระดับ / 5 ระดับ", {}), ("พัดลมพกพา ลมแรง 8/11 m/s", {})])
def test_a_portable_fan_gets_its_scene_and_only_printed_numbers(title, facts):
    o = i3.offer(title, "hands")
    assert o["scene"] == "handfan" and o["ready"] and {k: v for k, v in o["facts"].items() if v} == facts
    assert i3.BOARD_RE.search(o["board_line"]) and (str(facts.get("ms") or facts.get("levels") or facts.get("inch") or "ด้านหน้า") in o["board_line"])


@pytest.mark.parametrize("title", [
    "พัดลมคล้องคอ พกพา ไร้ใบพัด", "Neck Fan พัดลมพกพา", "พัดลมระบายความร้อนมือถือ เล่นเกม", "เคสพัดลมพกพา", "ซองใส่ สำหรับ พัดลมพกพา", "โคมไฟแคมป์ปิ้ง พร้อมพัดลมพกพา", "พัดลมไอเย็น พกพา", "Mini PC Fan 40mm",
    "พัดลมเคสคอม mini 120mm", "อินเวอร์เตอร์พกพา 220V ใช้กับพัดลม ชาร์จมือถือ", "Power Bank 20000mAh แถมพัดลมพกพา", "แบตเตอรี่พัดลมพกพา", "หมวกติดพัดลม พกพา", "พัดลมไร้ใบพัด mini", "Cooling Fan Notebook portable"])
def test_what_only_names_a_portable_fan(title):
    assert i3.scene_of(title) != "handfan"


def test_a_portable_fan_needs_its_body_off_the_picture():
    good = {"form": "jet", "ms": 11, "colour": "white"}
    i3.check_facts("handfan", good, [BF02])
    for bad, why in (({"form": None}, "facts.form"), ({"form": "neck"}, "facts.form"), ({"ms": 12}, "12 m/s"), ({"levels": 5}, "5 ระดับ"), ({"mah": 5000}, "not read"), ({"inch": 16}, "facts: ms")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("handfan", {**good, **bad}, [BF02])
    with pytest.raises(i3.Stop, match="gust is missing"):
        i3.window("handfan", good, {"whirl": 1}, [(0, 2), (2.2, 4), (4.3, 6.5), (7, 8)])
    js = open(os.path.join(i3.ASSETS, "handfan.js"), encoding="utf-8").read()
    assert "f.form === 'jet'" in js
    for facts in (good, {"form": "round", "levels": 5}, {"form": "round", "inch": 4}, {"form": "round"}):             # one wording on screen and in report.json
        assert i3.handfan_text(facts).split(" ")[0] in js


def test_an_open_step_on_the_hook_is_named_as_the_cause():
    with pytest.raises(i3.Stop, match='take "open" out of steps'):               # asus-x870e-dark-hero 12-29: "open": 0 ate shot 1
        i3.lay_shots([6, 4], 0.04, 1, 0.0, 9.8)


PG = "ลองดู (ส่งด่วน) ASROCK Mainboard B760M PG Lightning DDR5 รับประกัน 3 ปี"


@pytest.mark.parametrize("title,scene", [
    (PG, "mainboard"), ("ASUS MAINBOARD (1851) ROG STRIX B860-A GAMING WIFI DDR5", "mainboard"), ("เมนบอร์ด GIGABYTE B550M K รองรับ Ryzen 5000 AM4", "mainboard"),
    ("MSI Motherboard Z790 LGA1700 DDR4/DDR5", "mainboard"), ("เมนบอร์ด B650M AM5 DDR5 รองรับ SSD M.2 NVMe", "mainboard"),
    ("เมนบอร์ดทีวี Samsung 55 นิ้ว", None), ("เมนบอร์ดเครื่องซักผ้า", None), ("Mainboard โน้ตบุ๊ค Acer DDR4", None),
    ("COMPUTER SET i5 Mainboard B760M DDR5", None), ("เมนบอร์ด B450 AM4 + CPU Ryzen 5 5600", None), ("Mainboard H610 LGA1700 พร้อมแรม 16GB", None),
    ("CPU COOLER สำหรับ Mainboard AM5", None), ("สาย SATA ต่อเมนบอร์ด B760", None), ("ถ่านเมนบอร์ด CR2032 socket", None), ("เคสคอม รองรับ Mainboard ATX B760", None),
    ("RAM DDR5 32GB สำหรับ Mainboard B760", None), ("CPU Ryzen 5 5600 AM4 ใช้กับเมนบอร์ด B550", None)])
def test_a_mainboard_is_read_off_its_title(title, scene):
    assert i3.scene_of(title) == scene


def test_a_mainboard_shows_the_memory_of_its_listing_and_the_slots_of_its_picture():
    assert i3.facts_from("mainboard", PG) == {"ddr": 5, "slots": None, "colour": ""}
    o = i3.offer(PG, "hands")
    assert o["ready"] and "DDR5" in o["board_line"] and i3.BOARD_RE.search(o["board_line"])
    two = i3.offer("MSI Motherboard Z790 LGA1700 DDR4/DDR5", "hands")
    assert two["missing"] == ["ddr"] and "DDR4 / DDR5" in two["ask_line"] and i3.offer("เมนบอร์ด B550M AM4", "hands")["missing"] == ["ddr"]
    good = {"ddr": 5, "slots": 4, "colour": "black"}
    i3.check_facts("mainboard", good, [PG])
    for bad, why in (({"ddr": 4}, "DDR4"), ({"slots": None}, "count the memory slots"), ({"slots": 3}, "count the memory slots"), ({"ddr": 3}, "4 | 5"), ({"pcie": "5.0"}, "not read")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("mainboard", {**good, **bad}, [PG])
    assert i3.scene_steps("mainboard", good) == ["seat", "link"] and "ช่องแรม 4 ช่อง" in i3.texts_of("mainboard", good)


SET = "ลองดู คอมประกอบ Advice : Computer Set intel #i439 i5 14400F RTX5060 8GB MSI VENTUS 2X V1 (OC/D7)"
BARE = "Computer Set AMD #A293 Ryzen 5 5500GT no VGA (Cold Cool Case M8 white)"


@pytest.mark.parametrize("title,cpu,gpu,gb", [
    (SET, "Core i5-14400F", "RTX 5060", 8), (BARE, "Ryzen 5 5500GT", "", None),
    ("คอมประกอบ Advice : Computer Set intel #i443 ULTRA 5 225 NO VGA - A0184387", "Core Ultra 5 225", "", None),
    ("คอมประกอบ Advice : Computer Set AMD #A294 RYZEN 5 5500 AMD RX 6500XT 4GB POWER COLOR FIGHTER V3 (D6)", "Ryzen 5 5500", "RX 6500 XT", 4),
    ("Advice Computer Set Intel i7-14700 NO VGA (เคสคอมเซต)", "Core i7-14700", "", None),
    ("คอมประกอบ R5 5600 RTX 3060 RAM 16GB SSD M.2 512GB", "Ryzen 5 5600", "RTX 3060", None),                  # 16 GB is the memory of the set, not of the card
    ("Gaming PC Ryzen 7 9800X3D / RTX 5070 Ti 16GB พร้อมจอ 27 นิ้ว IPS 180Hz", "Ryzen 7 9800X3D", "RTX 5070 Ti", 16),
    ("คอมประกอบ i5 12400F ไม่รวมการ์ดจอ รองรับ RTX 4060", "Core i5-12400F", "", None)])
def test_a_pc_set_is_its_cpu_and_the_card_only_when_the_title_sells_one(title, cpu, gpu, gb):
    assert i3.scene_of(title) == "pcset"
    f = i3.facts_from("pcset", title)
    assert (f["cpu"], f["gpu"], f["vram_gb"]) == (cpu, gpu, gb)
    o = i3.offer(title, "presenter")
    assert o["ready"] and cpu in o["board_line"] and ("การ์ดจอ" in o["board_line"]) == bool(gpu) == any("การ์ดจอ" in x for x in i3.texts_of("pcset", f))
    i3.check_facts("pcset", {k: v for k, v in f.items() if v}, [title])


@pytest.mark.parametrize("title", [
    "คอมประกอบ ราคาถูก สเปคตามสั่ง", "คอมประกอบ i5 12400F / i7 12700F เลือกได้", "Notebook Gaming PC i7-13620H RTX 4060", "ASUS Mini PC NUC i5-1240P desktop pc",
    "HANDHELD GAMING PC ASUS ROG XBOX ALLY Ryzen 7 7840", "โต๊ะคอมประกอบ i5 14400", "พัดลมเคส สำหรับ คอมประกอบ i5 14400F", "CPU Cooler for Gaming PC Ryzen 5 5600", "เคส คอมประกอบ รองรับ Ryzen 5 5600"])
def test_what_is_no_pc_set_or_names_no_single_cpu_gets_no_pc_scene(title):
    assert i3.scene_of(title) != "pcset"


def test_the_facts_of_a_pc_set_are_the_listings():
    good = {"cpu": "Core i5-14400F", "gpu": "RTX 5060", "vram_gb": 8, "colour": "white"}
    i3.check_facts("pcset", good, [SET])
    for bad, why in (({"cpu": "Core i7-14700"}, "i7-14700"), ({"cpu": "i5 14400F"}, "written like that"), ({"gpu": "RTX 5070"}, "RTX 5070"), ({"vram_gb": 16}, "16 GB"),
                     ({"gpu": ""}, "vram_gb"), ({"ram_gb": 16}, "not read")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("pcset", {**good, **bad}, [SET])
    with pytest.raises(i3.Stop, match="RTX 5060"):
        i3.check_facts("pcset", {"cpu": "Ryzen 5 5500GT", "gpu": "RTX 5060"}, [BARE + " RTX 5060"])
    spec = i3.scene_spec("pcset", good, {"parts": 3.0, "boot": 5.5}, 2.0, 5.6, 30)
    assert spec["theme"] == "blue" and spec["beats"] == {"parts": 1.0, "boot": 3.5} and i3.scene_spec("pcset", {"cpu": "Ryzen 5 5500GT"}, {}, 0, 5, 30)["theme"] == "red"
    assert i3.window("pcset", good, {"parts": 1}, [(0, 2), (2.2, 4.4), (4.8, 6)])[2] == {"parts": 2.2}                    # `boot` may be left out


# ---------------------------------------------------------------- air machines and smartwatches (Fix 2026-12-28 «ทำฉาก 3D watch และ turbine»)
YOOLE = "【New】Yoole SE High-speed Hair Dryer ไดร์เป่าผม ยูเลอร์ รุ่นเอสอี ดูแลเส้นผมด้วยไอออนลบ 200 ล้าน 1600W"
TIXX = "Tixx เครื่องทำความสะอาดผ้า 17000PA ทำความสะอาดพรมได้ ทำความสะอาดเชิงลึกเบาะผ้า/เฟอร์นิเจอร์ผ้า ถังน้ำคู่"
MARKURA = "Markura เครื่องเป่าลม พัดลมเทอร์โบเจ็ท 500W แบตเตอรี่ลิเธียมแท้ 21V รุนแรงพัดลม แบบพกพาฝุ่น พัดลม"
DELI_VAC = "[แถมฟรีถุงมือล้างรถ] Deli เครื่องดูดฝุ่นไร้สาย เครื่องดูดฝุ่นพกพา แรงดูด Portable vacuum cleaner"


@pytest.mark.parametrize("title, body, number", [
    (YOOLE, "dryer", ("watts", 1600)), (TIXX, "carpet", ("pa", 17000)), (MARKURA, "blower", ("watts", 500)), (DELI_VAC, None, None),
    ("เครื่องทำความสะอาดพรม สำหรับบ้านมีสัตว์เลี้ยง 17000Pa ซักโซฟา พรม เบาะรถ ถังน้ำคู่ ดูดคราบลึก H8", "carpet", ("pa", 17000)),
    ("เครื่องเป่าลมไร้สาย 21V แบตสำรอง 2 ก้อน", "blower", ("volt", 21)), ("เครื่องเป่าลมไร้สาย 48V เป่าคีย์บอร์ด โน้ตบุ๊ค เมนบอร์ด", "blower", ("volt", 48)),
    ("เครื่องดูดฝุ่นในรถ ไร้สาย 17kPa 120W พร้อมหัวแปรง 3 หัว", None, ("pa", 17000)), ("[แถมหัวดูด 5 หัว] เครื่องดูดฝุ่นไร้สาย 22,000 Pa", None, ("pa", 22000)),
    ("ส่งฟรี เครื่องดูดฝุ่นไร้สาย 12000Pa", None, ("pa", 12000)), ("【ส่งฟรี】เครื่องเป่าลมไร้สาย 21V", "blower", ("volt", 21)), ("พร้อมส่งเครื่องดูดฝุ่นไร้สาย 12000Pa", None, ("pa", 12000)),
    ("มีของแถม เครื่องดูดฝุ่นไร้สาย 120W", None, ("watts", 120)), ("เครื่องดูดฝุ่นในรถยนต์ 12V portable", None, None), ("Markura 21V เครื่องเป่าลมพกพา", "blower", ("volt", 21))])
def test_an_air_machine_has_its_scene(title, body, number):
    o = i3.offer("ลองดู " + title, "hands")
    assert o["scene"] == "turbine" and o["facts"]["body"] == body and o["ready"] == bool(number)
    if number:
        assert i3.air_number(o["facts"]) == number[0] and o["facts"][number[0]] == number[1] and "ตามสเปกร้าน" in o["board_line"]
    else:
        assert o["ask_line"].startswith("🧊❓") and "แรงดูด" in o["ask_line"]


@pytest.mark.parametrize("title", [
    "ที่นอนเป่าลม PVC ผิวกำมะหยี่ นุ่มสบาย พกพาสะดวก เตียงเป่าลมสำหรับบ้านและแคมป์ปิ้ง", "โซฟาเป่าลมเดี่ยวพร้อมแป้นเหยียบและปั๊มลมไฟฟ้าเก้าอี้พักผ่อน",
    "แฟลชไดร์ฟ 64GB USB 3.0", "ไดร์เวอร์ไขควง 21V", "ฮาร์ดไดร์ฟพกพา", "ที่วางไดร์เป่าผม ติดผนัง", "ไส้กรองเครื่องดูดฝุ่น Dyson V8", "ถุงเก็บฝุ่น สำหรับเครื่องดูดฝุ่น", "แบตเตอรี่เครื่องดูดฝุ่น 21V",
    "หุ่นยนต์ดูดฝุ่น 5000Pa", "เครื่องดูดฝุ่นที่นอน 12000Pa กำจัดไรฝุ่น", "ปืนเป่าลมร้อน 2000W", "เครื่องเป่าลมร้อน 1800W หดท่อ", "Deli เครื่องเป่าแอลกอฮอล์ Digital เครื่องวัดแอลกอฮอล์",
    "พัดลมพกพา เทอร์โบ 100 ระดับ", "น้ำยาซักพรม สำหรับเครื่องซักพรม", "หวีไดร์เป่าผม 3in1 1000W", "ฮันเซ่ 35ล ยูวี ตู้ฆ่าเชื้อเครื่องเป่าบนโต๊ะอาหาร"])
def test_what_only_sounds_like_an_air_machine(title):
    assert i3.scene_of(title) != "turbine"


def test_the_air_machine_shows_only_what_is_printed():
    good = {"body": "carpet", "pa": 17000, "colour": "white"}
    i3.check_facts("turbine", good, [TIXX])
    i3.check_facts("turbine", good, ["เครื่องทำความสะอาดพรม 17kPa"])                                     # the box prints kPa
    for bad, why in (({"pa": 20000}, "20000 Pa"), ({"body": None}, "facts.body"), ({"body": "robot"}, "facts.body"), ({"pa": 17}, "17kPa = 17000"), ({"rpm": 9}, "rpm"),
                     ({"pa": None}, "facts.pa is missing"), ({"intake": "rear"}, "dryer only")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("turbine", {**good, **bad}, [TIXX])
    dryer = {"body": "dryer", "watts": 1600}
    with pytest.raises(i3.Stop, match="intake"):
        i3.check_facts("turbine", dryer, [YOOLE])
    i3.check_facts("turbine", {**dryer, "intake": "grip"}, [YOOLE])
    assert "กำลังไฟตามสเปกร้าน 1600W" in i3.texts_of("turbine", dryer) and not any("ไอออน" in x or "มอเตอร์ 1600" in x for x in i3.texts_of("turbine", dryer))
    with pytest.raises(i3.Stop, match="ไร้สาย"):                                                               # a battery nobody promised
        i3.check_facts("turbine", {**good, "cordless": True}, [TIXX])
    assert i3.missing("turbine", {"body": "dryer", "volt": 21}) == ["watts"]                                  # a dryer is not sold by its volts
    assert "หลายเลข (12,000 / 20,000 Pa)" in i3.ask_line("pa", "เครื่องดูดฝุ่นไร้สาย 12000Pa / 20000Pa") and "1,600 / 1,800" in i3.ask_line("watts", "ไดร์เป่าผม 1600W/1800W")


def test_the_body_names_match_the_drawing():
    js = open(os.path.join(i3.ASSETS, "turbine.js"), encoding="utf-8").read()
    for body in i3.BODIES:
        assert re.search(rf"\b{body}: '", js), body
        name = i3.texts_of("turbine", {"body": body, "watts": 100})[0]
        assert f"{body}: '{name}'" in js


@pytest.mark.parametrize("title, days, atm, gps", [
    ("GARMIN FORERUNNER 965 นาฬิกา สมาร์วอทซ์ จอ AMOLED ไตรกีฬา GPS กันน้ำ ประกันศูนย์ไทย 2 ปี", None, None, True), ("HUAWEI Watch D3 (Mocha) - A0189249", None, None, False),
    ("[11.20 | ลดสูงสุด 10%] HONMA × HUAWEI WATCH GT 6 Pro | อุปกรณ์สวมใส่ | Masterful Craftmanship", None, None, False),
    ("[11.25 - 11.30 | ลดสูงสุด 25%] HUAWEI WATCH FIT 5 Series | สมาร์ทวอทช์ l ไทเทเนียมและกระจกแซฟไฟร์ 2.5D***", None, None, False),
    ("[ใหม่] OPPO Watch 5 | นาฬิกาสมาร์ทวอทช์ ดีไซน์บาง เบา จอ AMOLED ใช้นาน10วัน กันน้ำ IP69 เชื่อมต่อได้ทั้ง iOS, Android", 10, None, False),
    ("Amazfit GTR 4 สมาร์ทวอทช์ GPS แบตเตอรี่ใช้งานได้ 14 วัน กันน้ำ 5 ATM รับประกัน 365 วัน", 14, 5, True), ("Xiaomi Watch S4 แถมฟิล์ม พร้อมแท่นชาร์จ ส่งภายใน 2 วัน", None, None, False),
    ("ส่งฟรี Garmin Forerunner 965", None, None, False), ("สมาร์ทวอทช์ แบตอึด รับประกัน 30 วัน", None, None, False), ("HUAWEI WATCH D3 Smartwatch with Blood Pressure Monitoring, Gold with White Strap", None, None, False), ("สมาร์ทวอทช์ ประกัน 7 วัน แบต 14 วัน", 14, None, False)])
def test_a_smartwatch_has_its_scene_without_a_number(title, days, atm, gps):
    o = i3.offer(title, "presenter")
    f = o["facts"]
    assert (o["scene"], o["ready"], f["days"], f["atm"], f["gps"]) == ("watch", True, days, atm, gps)
    assert "ไม่โชว์ค่าวัดสุขภาพ" in o["board_line"] and ("GPS" in o["board_line"]) == gps and (f"{days} วัน" in o["board_line"]) == bool(days)
    shown = " ".join(i3.texts_of("watch", f))
    assert not re.search(r"ชีพจร|หัวใจ|ความดัน|ออกซิเจน|bpm|spo2|ecg|แม่นยำ", shown, re.I) and ("GPS" in shown) == gps
    i3.check_facts("watch", {**{k: v for k, v in f.items() if v}, "shape": "round"}, [title])


@pytest.mark.parametrize("title", [
    "Garmin HRM 200 สายคาดหน้าอกวัดชีพจรและ HRV แบบเรียลไทม์ กันน้ำ 3 ATM", "Garmin Cirqa สายรัดข้อมือ ตรวจสุขภาพ แบตสูงสุด 10วัน", "Amazfit Helio Ring แหวนอัจฉริยะ",
    "Deli ถ่านกระดุม ถ่านลิเธียม CR2032/CR2025 ถ่านรีโมทรถยนต์ 3V ถ่านนาฬิกา", "สาย Apple Watch ซิลิโคน", "ฟิล์มกันรอย HUAWEI WATCH FIT 5", "Apple Watch Band 44mm", "HUAWEI WATCH FIT 5 Case ซิลิโคน",
    "3-in-1 Magnetic Wireless Charger Stand for iPhone, Apple Watch SE", "imoo Watch Phone Z7 นาฬิกาเด็ก กันน้ำ", "นาฬิกาแขวนผนัง 12 นิ้ว", "นาฬิกาข้อมือ CASIO", "HONOR WATCHES"])
def test_what_only_goes_with_a_watch(title):
    assert i3.scene_of(title) != "watch"


def test_the_watch_shows_only_what_is_printed():
    good = {"shape": "square", "colour": "brown", "frame": "gold"}
    i3.check_facts("watch", good, ["HUAWEI Watch D3 (Mocha)"])
    for bad, why in (({"shape": None}, "facts.shape"), ({"days": 14}, "ใช้งาน 14 วัน"), ({"atm": 5}, "กันน้ำ 5 ATM"), ({"gps": True}, "GPS"), ({"bpm": 72}, "bpm"), ({"frame": "wood"}, "facts.frame")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("watch", {**good, **bad}, ["HUAWEI Watch D3 (Mocha) ประกัน 14 วัน"])
    assert i3.sizes_days("ประกัน 1 ปี แบตเตอรี่ 7 วัน") == {7} == i3.sizes_days("up to 7 days of battery life") and not i3.sizes_days("ประกัน 7 วัน แบตทน") and not i3.sizes_days("ส่งภายใน 2 วัน คืนสินค้าใน 15 วัน ใช้โค้ดได้ถึงวันที่ 31")
    with pytest.raises(i3.Stop, match="steps.cell is missing"):
        i3.window("watch", good, {"sense": 1}, [(0, 2), (2.2, 5)])


DUO = "[พร้อมส่ง] Retroid Pocket Duo 8/128GB เครื่องเกมพกพา 2 หน้าจอ Android Retro Handheld Console | ประกัน 1 ปี Gadgetdoor"
TRIMUI = "[พร้อมส่ง] Trimui Brick Pro เครื่องเกมพกพา จอ 3.95 นิ้ว IPS Hall Stick คู่| Linux Wi-Fi BT แบต 5000 mAh Gadgetdoor"


@pytest.mark.parametrize("title, scene, facts", [
    (DUO, "handheld", {"form": "duo", "ram_gb": 8, "rom_gb": 128}), (TRIMUI, "handheld", {"inch": 3.95, "mah": 5000}),
    ("ASUS ROG XBOX ALLY X RC73XA-NH015W/Ryzen AI Z2 Extreme/ประกัน2Years/BY NOTEBOOK STORE", "handheld", {"form": "wide", "fan": True}),
    ("HANDHELD GAMING PC ASUS ROG XBOX ALLY Ryzen 7 7840", "handheld", {"form": "wide", "fan": True}), ("ACER Predator Atlas PA08-I51-G5XU/T002 (Shale Black) - A0188842", "handheld", {"form": "wide", "fan": True, "colour": "black"}),
    ("พร้อมส่ง ONEXPLAYER 3, X2 Mini Intel Arc G3 Extreme จอแสดงผล AMOLED ขนาด 8.8 นิ้ว 144Hz", "handheld", {"form": "wide", "fan": True, "inch": 8.8, "hz": 144}),
    ("เครื่องเกม MSI Claw 8 EX AI+ Intel Arc G3 Extreme", "handheld", {"form": "wide", "fan": True}), ("Steam Deck OLED 512GB / 1TB", "handheld", {"form": "wide", "fan": True}),
    ("Retroid Pocket 5 CPU SD865 GPU Adreno 650 5.5 inch AMOLED 1080p 60fps Ready Stock express free screen protector and more", "handheld", {"inch": 5.5}),
    ("Miyoo Mini Plus เครื่องเกมพกพา แถม SD Card 64GB", "handheld", {}), ("ANBERNIC RG35XX เครื่องเกมพกพา 64GB/128GB", "handheld", {}),
    ("DELL Notebook DS14-DS14270C716L (Linen) - A0189107", "notebook", {}), ("MSI Notebook Crosshair A16 HX E8WFK-249TH (Core Black) - A0188468", "notebook", {"colour": "black"}),
    ("โน๊ตบุ๊ก Lenovo IdeaPad Slim 3 15.6 นิ้ว RAM 16GB SSD 512GB", "notebook", {"ram_gb": 16, "rom_gb": 512, "inch": 15.6}), ("Notebook Gaming RTX 4050 16GB", "notebook", {}),
    ("Notebook Gaming Acer RTX 4050 6GB RAM 16GB 1TB", "notebook", {"ram_gb": 16, "rom_gb": 1000}), ("Notebook HP แรม 8/16GB SSD 256GB/512GB", "notebook", {}),
    ("ASUS Notebook 16GB DDR5 RAM 512GB SSD 144Hz", "notebook", {"ram_gb": 16, "rom_gb": 512, "hz": 144}), ("[แถมฟรีกระเป๋า] MSI โน้ตบุ๊กเกมมิ่ง 16GB/512GB รองรับแรมสูงสุด 64GB", "notebook", {"ram_gb": 16, "rom_gb": 512}),
    ("Notebook Gaming PC i7-13620H RTX 4060", "notebook", {})])
def test_a_console_and_a_notebook_have_their_scene_without_a_number(title, scene, facts):
    o = i3.offer("ลองดู " + title, "presenter")
    assert (o["scene"], o["ready"]) == (scene, True) and {k: v for k, v in o["facts"].items() if v} == facts
    assert not re.search(r"fps|เฟรมต่อ|ชั่วโมง|เร็วกว่า|Ryzen|Intel|RTX", " ".join(i3.texts_of(scene, o["facts"])) + o["board_line"], re.I)
    assert ("พัดลม" in o["board_line"]) == (scene == "notebook" or bool(facts.get("fan")))
    i3.check_facts(scene, {"form": "wide", **{k: v for k, v in o["facts"].items() if v}} if scene == "handheld" else {k: v for k, v in o["facts"].items() if v}, [title])


@pytest.mark.parametrize("title", [
    "SSD 2230 1TB Steam Deck ROG Ally", "Steam Deck SSD 1TB NVMe 2230", "เคส ROG Ally X ซิลิโคน", "เคส Retroid Pocket Duo", "ฟิล์มกระจก Steam Deck", "Dock สำหรับ Steam Deck ROG Ally", "กระเป๋า Legion Go",
    "สายชาร์จ 100W ส\u0e4d\u0e32หรับ ROG Ally", "Power bank 20000mAh 65W for ROG Ally Steam Deck", "หัวชาร์จ GaN 65W ใช้กับ ROG Ally", "แบตเตอรี่ Steam Deck", "พัดลมระบายความร้อน ROG Ally", "จอย GameSir สำหรับมือถือ",
    "Handheld Gimbal Camera 4K M105 Action Camera | Joyllon", "DATA FROG Savage Raven by Skull & Co. JoyGrip Pro: Joy-Con Back-Button Charging Grip for Nintendo SWITCH2",
    "Mainboard โน้ตบุ๊ค Acer DDR4", "โน้ตบุ๊ค + Monitor 24 นิ้ว", "โน้ตบุ๊คพร้อม External HDD 1TB", "ASUS Mini PC NUC i5-1240P desktop pc", "แรม โน้ตบุ๊ก DDR4 16GB", "RAM Notebook Kingston DDR5 16GB", "กระเป๋าโน้ตบุ๊ค 15.6 นิ้ว Asus",
    "ขาตั้งโน้ตบุ๊ก อลูมิเนียม", "Notebook Stand MSI", "Adapter Notebook Acer 65W", "แบตเตอรี่ Notebook Dell", "คีย์บอร์ด Notebook Asus", "สมุดโน้ต Notebook A5 ปกแข็ง", "Notebook ลายน่ารัก", "Cooling Pad Notebook MSI", "โต๊ะวางโน้ตบุ๊ค พับได้ Dell",
    "MICROSOFT Notebook Surface Pro 12 X2 Plus/16/256 (EP2-76050) Platinum - A0187932", "Apple MacBook Air M4 13 นิ้ว", "ฟิล์มกันรอย MacBook Pro 14 นิ้ว", "SSD ส\u0e4d\u0e32หรับ Notebook NVMe 1TB", "จอ Notebook 15.6 นิ้ว 144Hz Asus", "พัดลม USB โน๊ตบุ๊ก", "Notebook RAM 8GB Samsung DDR4", "Kingston Notebook DDR4 8GB 3200", "Notebook SSD Samsung 1TB",
    "Asus notebook keyboard K40", "ฝาหลัง Notebook Acer", "น็อต Notebook Asus", "Notebook B5 Deli intel", "(GAME) Nintendo Switch เกมพกพา"])
def test_what_only_goes_with_a_console_or_a_notebook(title):
    assert i3.scene_of(title) not in ("handheld", "notebook")


@pytest.mark.parametrize("title, scene, facts", [
    ("Lenovo Legion Go 2 จอ 8.8 นิ้ว OLED", "handheld", {"form": "wide", "fan": True, "inch": 8.8}),
    ("Nintendo Switch 2 จอ 7.9 นิ้ว เครื่องเล่นเกมพกพา", "handheld", {"inch": 7.9}),
    ("Miyoo Mini V2 จอ 2.8 นิ้ว", "handheld", {"inch": 2.8}),
    ("เครื่องเกมพกพา 2 จอ IPS", "handheld", {"form": "duo"}),
    ("Retroid Pocket Duo เครื่องเกมพกพา 2 หน้าจอ", "handheld", {"form": "duo"}),
    ("AYANEO Flip DS dual screen handheld console", "handheld", {"form": "duo"}),
    ("GPD Win 4 เครื่องเกมพกพา", "handheld", {"fan": True}),
    ("โน๊ตบุ๊ค Acer Nitro RTX 4050 6GB", "notebook", {}),
    ("โน๊ตบุ๊ค Asus SSD 512GB NVMe", "notebook", {"rom_gb": 512}),
    ("โน๊ตบุ๊ค Gaming PC i7-13620H", "notebook", {}),
    ("โน๊ตบุ๊ก Mainboard Acer DDR4", None, {}),
    ("SSD สำหรับ โน๊ตบุ๊ค NVMe 1TB M.2", "ssd", None),
    ("Lenovo Notebook RAM 16GB SSD 512GB", "notebook", {"ram_gb": 16, "rom_gb": 512}),
    ("HP Laptop SSD 512GB RAM 8GB", "notebook", {"ram_gb": 8, "rom_gb": 512}),
    ("โน้ตบุ๊กแบตอึด Asus Vivobook", "notebook", {}),
    ("Notebook RAM 8GB Samsung DDR4", None, None),
    ("Notebook SSD Samsung 1TB", None, None),
    ("Notebook Acer 512 SSD RAM 16GB", "notebook", {"ram_gb": 16}),
    ("Steam Deck แถมพาวเวอร์แบงค์ 10000mAh", "handheld", {"form": "wide", "fan": True}),
    ("Miyoo Mini Plus เครื่องเกมพกพา แถม SD Card 64GB", "handheld", {}),
    ("[แถมฟรีจอ 24 นิ้ว] Notebook Acer 16GB/512GB", "notebook", {"ram_gb": 16, "rom_gb": 512}),
])
def test_console_and_notebook_titles_that_were_misread_once(title, scene, facts):
    """A model number before «จอ» is no second screen, every spelling of โน้ตบุ๊ก is one word, memory AND storage make the machine, a gift's number is not its own."""
    assert i3.scene_of(title) == scene
    if scene in ("handheld", "notebook"):
        assert {k: v for k, v in i3.facts_from(scene, title).items() if v} == facts


def test_console_and_notebook_show_only_what_is_printed():
    for scene, good, title in (("handheld", {"form": "tall", "fan": False, "inch": 3.95, "mah": 5000}, TRIMUI), ("notebook", {"ram_gb": 16, "rom_gb": 512}, "Notebook Acer 16GB+512GB")):
        i3.check_facts(scene, good, [title])
        for bad, why in (({"ram_gb": 32}, "แรม 32 GB"), ({"rom_gb": 2000}, "ความจุ 2000 GB"), ({"hz": 240}, "240Hz"), ({"inch": 11}, "จอ 11 นิ้ว"), ({"ram_gb": 7}, "whole GB"), ({"inch": 30}, "its screen"), ({"fps": 60}, "fps")):
            with pytest.raises(i3.Stop, match=why):
                i3.check_facts(scene, {**good, **bad}, [title])
    for bad, why in (({"form": None}, "facts.form"), ({"form": "round"}, "facts.form"), ({"fan": 2}, "facts.fan"), ({"mah": 6000}, "6000 mAh")):
        with pytest.raises(i3.Stop, match=why):
            i3.check_facts("handheld", {"form": "tall", **bad}, [TRIMUI])
    i3.check_facts("notebook", {"ram_gb": 16, "rom_gb": 1000, "hz": 165}, ["Notebook Acer"], ["img1.jpg"], lambda p: "16GB DDR5  1TB PCIe SSD  165Hz")            # the listing photo prints them
    js = open(os.path.join(i3.ASSETS, "handheld.js"), encoding="utf-8").read()
    assert all(f"form === '{x}'" in js for x in i3.HAND_FORMS)
    with pytest.raises(i3.Stop, match="steps.vent is missing"):
        i3.window("notebook", {}, {"logic": 1}, [(0, 2), (2.2, 5)])


def test_every_scene_is_wired():
    facts = {"chip": {"model": "5500X3D"}, "psu": {"watts": 750}, "powerbank": {"mah": 20000}, "ssd": {"gb": 1000}, "monitor": {"hz": 144}, "charger": {"out_w": 65},
             "gpu": {"model": "RTX 5070 Ti", "vram_gb": 16, "fans": 3}, "hdd": {"gb": 2000, "usb": "3.2", "colour": "black"},
             "flash": {"gb": 64, "body": "stick", "plugs": "a", "usb": "3.2"},
             "tool": {"nm": 320, "body": "ratchet", "tip": "socket"}, "fan": {"inch": 18, "blades": 3}, "handfan": {"form": "jet", "ms": 11}, "mainboard": {"ddr": 5, "slots": 4},
             "pcset": {"cpu": "Core i5-14400F", "gpu": "RTX 5060", "vram_gb": 8}, "turbine": {"body": "carpet", "pa": 17000},
             "watch": {"shape": "round", "days": 10, "atm": 5, "gps": True}, "handheld": {"form": "wide", "fan": True, "ram_gb": 32, "rom_gb": 1000, "inch": 8.8, "hz": 144, "mah": 8000},
             "notebook": {"ram_gb": 16, "rom_gb": 512, "inch": 15.6, "hz": 165}}
    assert set(facts) == set(i3.SCENES)
    for scene, f in facts.items():
        assert not i3.shape_problem(scene, f) and i3.texts_of(scene, f) and i3.board_line(scene, f, "hands") and i3.scene_steps(scene, f)
        assert i3.scene_spec(scene, f, {}, 0, 5, 30)["theme"] in ("red", "blue", "green")
        assert scene == "chip" or i3.claims(scene, f)                      # without a claim any number IU types is on screen
        assert os.path.exists(os.path.join(i3.ASSETS, f"{scene}.js"))
        for need in i3.SCENES[scene]["need"]:
            assert scene in ("chip", "pcset") or i3.ask_line(need, "")          # these two have no scene at all without their CPU


def test_offer_takes_the_number_iu_found_or_fix_gave(tmp_path, monkeypatch, capsys):
    j = {"job": "bank", "mode": "product", "workdir": str(tmp_path), "product": "Power Bank 10000mAh / 20000mAh"}
    monkeypatch.setattr(clipjob, "load", lambda n: j)
    monkeypatch.setattr(clipjob, "order_title", lambda j: j["product"])
    monkeypatch.setattr(i3, "sources", lambda j, wd: ([j["product"]], []))
    assert i3.main(["offer", "bank", "--fact", "mah=20,000", "--write"]) == 0
    assert json.loads((tmp_path / "insert.json").read_text())["facts"]["mah"] == 20000 and "20,000 mAh" in capsys.readouterr().out
    assert i3.main(["offer", "bank", "--fact", "mah=30000"]) == 2 and "30000 mAh" in capsys.readouterr().err                # printed nowhere
    assert i3.main(["offer", "bank", "--fact", "ports=2"]) == 2 and i3.main(["offer", "bank", "--fact", "mah=เยอะ"]) == 2
    monkeypatch.setenv("INSERT_FACTS_OK", "1")                                       # Fix's bare «30000»: no link in it, sources() cannot see it
    assert i3.main(["offer", "bank", "--fact", "mah=30000"]) == 0


def test_a_typed_fact_must_be_printed_somewhere():
    facts = {"mah": 30000, "ports": [["USB-C", 20], ["USB-A", 0]]}
    with pytest.raises(i3.Stop, match="USB-C"):
        i3.check_facts("powerbank", facts, [BANK])
    asked = []
    i3.check_facts("powerbank", facts, [BANK], ["img1.jpg", "img2.jpg"], lambda p: asked.append(p) or "USB-C / USB-A output")
    assert asked == ["img1.jpg"]                                             # stops reading when nothing is open
    with pytest.raises(i3.Stop, match="850W"):
        i3.check_facts("psu", {"watts": 850}, [PSU])
    for scene, bad in (("psu", {"watts": 750, "rpm": 1}), ("chip", {"model": "9800X3D"}), ("powerbank", {}),
                       ("powerbank", {"mah": 1, "ports": [["HDMI", 0]]})):
        with pytest.raises(i3.Stop):
            i3.check_facts(scene, bad, [PSU, BANK])


CHIP = {"model": "5500X3D"}
TALK = [(0.1, 2.3), (2.65, 5.35), (5.7, 7.25), (7.6, 9.65), (10.05, 11.9)]


def test_window_follows_the_voice():
    t0, t1, beats = i3.window("chip", CHIP, {"core": 2, "stack": 3, "cache": [3, 1.1]}, TALK)
    assert t0 == pytest.approx(4.7) and t1 == pytest.approx(10.0) and beats == {"core": 5.7, "stack": 7.6, "cache": pytest.approx(8.7)}
    assert t1 < TALK[4][0]                                                   # the cut never lands in the next phrase
    for steps, why in (({"core": 2, "cache": 3}, "stack is missing"), ({"core": 2, "stack": 3, "cache": [3, 0.3]}, "gets 0.3 s"),
                       ({"core": 9, "stack": 3, "cache": 3}, "phrases 0-4"), ({"core": 2, "stack": 3, "cache": [3, 1.9]}, "before the end"),
                       ({"core": 2, "stack": 3, "cache": [3, 1.1], "ports": 4}, "no such step")):
        with pytest.raises(i3.Stop, match=why):
            i3.window("chip", CHIP, steps, TALK)
    assert i3.scene_steps("chip", {"model": "5600"}) == ["core", "cache"]    # no slab on a part without one
    assert i3.scene_steps("psu", {"watts": 750}) == ["power"]
    with pytest.raises(i3.Stop, match="fewer"):
        i3.check_secs(7.4)


def test_lay_shots():
    a = i3.lay_shots([8, 8], 0.04, 1, 4.7, 10.0)                              # the long first shot is trimmed to the seam
    assert a == {"cut": pytest.approx(4.74), "start": 4.7, "resume": None, "rest": None}
    b = i3.lay_shots([4, 8], 0.04, 1, 4.7, 10.0)                              # a little short: the insert opens earlier
    assert b["cut"] == 4 and b["start"] == pytest.approx(3.96)
    c = i3.lay_shots([8], 0.04, 1, 4.7, 10.0)                                 # one shot: split, and it goes on where it stopped
    assert c["resume"] == c["cut"]
    for durs, after, t0, why in (([3, 8], 1, 4.7, "end at"), ([8, 8], 1, 0.5, "would keep"), ([5], 1, 4.7, "never last"), ([8], 2, 3, "1 shot")):
        with pytest.raises(i3.Stop, match=why):
            i3.lay_shots(durs, 0.04, after, t0, 10.0)


def test_every_table_cpu_has_a_scene():
    for m, c in i3.CPUS.items():
        assert i3.cpu_of(c["name"]) == m and c["threads"] >= c["cores"] and c["l3"] > c["base_l3"]
        assert (c["base_l3"] > 0) == m.endswith("X3D") and (not c.get("p") or c["p"] + c["e"] == c["cores"])
        beats = {s: 6.0 for s in i3.scene_steps("chip", {"model": m})}
        s = i3.scene_spec("chip", {"model": m}, beats, 5.0, 5.5, 30)
        assert s["facts"]["name"] == c["name"] and s["theme"] in ("red", "blue")
    for f in ("index.html", "three.min.js", "LICENSE-three.txt", "LICENSE-cinetic.txt", "lib.js", "kit.js", "chip.js", "psu.js", "powerbank.js", "ssd.js", "monitor.js", "charger.js", "gpu.js", "hdd.js", "flash.js", "tool.js", "fan.js", "handfan.js", "mainboard.js", "pcset.js", "turbine.js", "watch.js", "handheld.js", "notebook.js"):
        assert os.path.getsize(os.path.join(i3.ASSETS, f)) > 100, f


# ---------------------------------------------------------------- make, without a renderer
RING = i3.ring_point, i3.ring_in


def fake(tmp_path, monkeypatch, plan, ins, title=X3D):
    (tmp_path / "plan.json").write_text(json.dumps(plan)); (tmp_path / "insert.json").write_text(json.dumps(ins))
    (tmp_path / "subs.timeline.json").write_text(json.dumps([{"start": a, "end": b} for a, b in TALK]))
    monkeypatch.setattr(i3, "job_of", lambda wd: None)
    monkeypatch.setattr(i3, "sources", lambda j, wd: ([title, title], []))
    monkeypatch.setattr(i3, "ffdur", lambda p: 8.0)
    cuts = []
    monkeypatch.setattr(i3, "cut_file", lambda *a: cuts.append(a))
    monkeypatch.setattr(i3, "render", lambda d, spec, w: {"state": "done", "file": os.path.join(d, "insert3d.mp4")})
    monkeypatch.setattr(product_build, "job_recipe", lambda wd: None)
    if i3.ring_point is RING[0]:
        monkeypatch.setattr(i3, "ring_point", lambda *a: ((360, 600), ""))
    if i3.ring_in is RING[1]:
        monkeypatch.setattr(i3, "ring_in", lambda d, *a: os.path.join(d, "insert3d_ring.mp4"))
    return i3.make(str(tmp_path / "plan.json"), str(tmp_path / "insert.json")), cuts


STEPS = {"core": 2, "stack": 3, "cache": [3, 1.1]}


def test_make_writes_a_plan_product_build_takes(tmp_path, monkeypatch):
    plan = {"shots": ["a.mp4", "b.mp4"], "from_take": "t.wav", "xfade": 0.04}
    got, cuts = fake(tmp_path, monkeypatch, plan, {"after_shot": 1, "steps": STEPS})
    out = json.load(open(got["plan"]))
    ins3 = out["insert3d"]
    assert [os.path.basename(s) for s in out["shots"]] == ["shot1_a.mp4", "insert3d_ring.mp4", "b.mp4"] and ins3["index"] == 1 and len(cuts) == 1
    durs = [cuts[0][3], ins3["dur"], 8.0]
    tl = json.load(open(tmp_path / "subs.timeline.json"))
    assert product_build.insert_problem(ins3, out["shots"], durs, 0.04, tl, []) == ""
    assert "pill" in product_build.insert_problem(ins3, out["shots"], durs, 0.04, tl, [{"text": "AM4", "start": 5, "end": 6}])
    assert "again" in product_build.insert_problem(ins3, out["shots"], durs, 0.04, [*tl[:-1], {"start": 10, "end": 13.0}], [])
    assert "again" in product_build.insert_problem(ins3, out["shots"], [3.0, *durs[1:]], 0.04, tl, [])
    assert "first or the last" in product_build.insert_problem(ins3, out["shots"][:2], durs[:2], 0.04, tl, [])


@pytest.mark.parametrize("title, steps, facts, said", [
    (TIXX, {"rotor": 2, "flow": 3}, {"body": "carpet", "colour": "gray"}, "17,000 Pa"), ("HUAWEI Watch D3 (Mocha) - A0189249", {"sense": 2, "cell": 3}, {"shape": "square", "frame": "gold"}, "แบตเตอรี่"),
    (YOOLE, {"rotor": 2, "flow": 3}, {"intake": "grip"}, "1600W"), (DUO, {"logic": 2, "supply": 3}, {"colour": "beige"}, "แรม 8 GB ที่เก็บข้อมูล 128 GB"),
    ("ACER Notebook Aspire Lite 15 AL15-44P-R4S1/T001 (Lunar Grey) - A0188839", {"logic": 2, "vent": 3}, {"colour": "gray"}, "พัดลม"),
    (TRIMUI, {"logic": 2, "supply": 3}, {"form": "tall", "fan": False}, "5,000 mAh")])
def test_make_takes_the_scenes_of_1228(tmp_path, monkeypatch, title, steps, facts, said):
    plan = {"shots": ["a.mp4", "b.mp4"], "from_take": "t.wav", "xfade": 0.04}
    got, _ = fake(tmp_path, monkeypatch, plan, {"after_shot": 1, "steps": steps, "facts": facts}, title=title)
    ins3 = json.load(open(got["plan"]))["insert3d"]
    assert said in " ".join(ins3["texts"])
    if title in (TIXX, DUO) or "ACER" in title:                                                               # the title says it all
        return
    with pytest.raises(i3.Stop, match="look at ref1.jpg|on ref1.jpg"):                                        # what only the picture tells
        fake(tmp_path, monkeypatch, plan, {"after_shot": 1, "steps": steps}, title=title)


def test_make_splits_a_one_shot_clip_and_needs_the_voice_first(tmp_path, monkeypatch):
    got, cuts = fake(tmp_path, monkeypatch, {"shots": ["a.mp4"], "from_take": "t.wav", "xfade": 0.04}, {"after_shot": 1, "steps": STEPS})
    assert [os.path.basename(s) for s in json.load(open(got["plan"]))["shots"]] == ["shot1_a.mp4", "insert3d_ring.mp4", "shot1_b.mp4"]
    assert cuts[0][3] == cuts[1][2]                                           # no footage lost or shown twice
    for plan, ins, why in (({"shots": ["a.mp4"]}, {"after_shot": 1, "steps": STEPS}, "voice comes first"),
                           ({"shots": ["a.mp4"], "from_take": "t"}, {"after": 1}, "not read"),
                           ({"shots": ["a.mp4"], "insert3d": {}}, {"after_shot": 1}, "without the insert")):
        with pytest.raises(i3.Stop, match=why):
            fake(tmp_path, monkeypatch, plan, ins)
    with pytest.raises(i3.Stop, match="no 3D scene"):
        fake(tmp_path, monkeypatch, {"shots": ["a.mp4"], "from_take": "t"}, {"after_shot": 1}, title="หมอนยางพารา")


def test_make_for_a_presenter_lies_over_her_voice(tmp_path, monkeypatch):
    rep = {"scenes": [{"dur_s": 12.0, "phrases": [{"t0": a, "t1": b} for a, b in TALK]}]}
    (tmp_path / "report.json").write_text(json.dumps(rep))
    plan = {"scenes": [{"video": "s1.mp4"}]}
    got, cuts = fake(tmp_path, monkeypatch, plan, {"scene": 1, "steps": STEPS})
    out = json.load(open(got["plan"]))
    assert out["scenes"] == plan["scenes"] and out["insert3d"]["scene"] == 1 and out["insert3d"]["start"] == pytest.approx(113 / 24, abs=1e-3) and cuts == []
    rep["scenes"][0]["dur_s"] = 10.2                                          # it would run into her last second
    (tmp_path / "report.json").write_text(json.dumps(rep))
    with pytest.raises(i3.Stop, match="opens and closes"):
        fake(tmp_path, monkeypatch, plan, {"scene": 1, "steps": STEPS})


def test_make_builds_the_scene_the_board_promised(tmp_path, monkeypatch):
    """comset-mkt-0388 12-28: IU's short name («คอม … i5-12400F») made the PC set a bare CPU in `make`; `offer` had promised the PC set. Its steps were refused for 35 minutes."""
    listing = "COMPUTER SET MKT- 0388 คอมประกอบ I5-12400F / RTX5060 TI 16GB / A520 / 32GB DDR4 / M.2 500GB"
    j = {"job": "comset", "mode": "presenter", "product": "COMSET MKT-0388 คอม i5-12400F RTX5060Ti", "workdir": str(tmp_path)}
    assert i3.scene_of(j["product"]) == "chip" and i3.scene_of(listing) == "pcset"
    monkeypatch.setattr(clipjob, "order_title", lambda j: listing); monkeypatch.setattr(clipjob, "job_start", lambda j: 0)
    monkeypatch.setattr(clipjob, "fix_texts", lambda t: []); monkeypatch.setattr(clipjob, "load", lambda n: j)
    monkeypatch.setattr(clipjob, "insert_says", lambda j: ()); monkeypatch.setattr(clipjob, "spec_banned", lambda j: [])
    assert i3.main(["offer", "comset", "--write"]) == 0
    wrote = json.load(open(tmp_path / "insert.json"))
    assert wrote["scene_name"] == "pcset" and set(wrote["steps"]) == {"parts", "boot"}
    real = i3.sources
    (tmp_path / "report.json").write_text(json.dumps({"scenes": [{"dur_s": 14.0, "phrases": [{"t0": a, "t1": b} for a, b in TALK]}]}))
    fake(tmp_path, monkeypatch, {"scenes": [{"video": "s.mp4"}]}, {"scene": 1, "steps": STEPS})                     # the stand-ins, then the job's real texts
    monkeypatch.setattr(i3, "sources", real); monkeypatch.setattr(i3, "job_of", lambda wd: j)
    for name in ({"scene_name": "pcset"}, {}):
        (tmp_path / "insert.json").write_text(json.dumps({**name, "scene": 1, "steps": {"parts": 2, "boot": 3}, "facts": wrote["facts"]}))
        got = i3.make(str(tmp_path / "plan.json"), str(tmp_path / "insert.json"))
        assert "คอมประกอบ" in json.load(open(got["plan"]))["insert3d"]["texts"]
    (tmp_path / "insert.json").write_text(json.dumps({"scene": 1, "steps": {"parts": "ประกอบเข้าที่ทีละชิ้น"}, "facts": wrote["facts"]}))
    with pytest.raises(i3.Stop, match="number of the phrase"):
        i3.make(str(tmp_path / "plan.json"), str(tmp_path / "insert.json"))


def test_a_plan_in_the_post_folder_finds_its_job(tmp_path, monkeypatch):
    """corsair-cx750-white: 🧑 plans sit in <workdir>/post, the listing photo that prints the number in <workdir>."""
    monkeypatch.setattr(clipjob, "load", lambda n: {"job": "cx"} if n == "cx" else (_ for _ in ()).throw(clipjob.Refused("no job")))
    post = tmp_path / "cx" / "post"
    post.mkdir(parents=True); (post / "ref1.jpg").touch(); (post / "cover.jpg").touch(); (tmp_path / "cx" / "img1.jpg").touch()
    j = i3.job_of(str(post))
    assert j == {"job": "cx"} == i3.job_of(str(tmp_path / "cx")) and i3.job_of(str(tmp_path)) is None
    monkeypatch.setattr(clipjob, "order_title", lambda j: ""); monkeypatch.setattr(clipjob, "job_start", lambda j: 0)
    monkeypatch.setattr(clipjob, "fix_texts", lambda t: ["อินเวอร์เตอร์ Type-C https://s.shopee.co.th/OTHER1234", "ลองดู ORSEN https://s.shopee.co.th/ABC12345x"])
    j["link"] = "https://s.shopee.co.th/ABC12345x"
    assert [t for t in i3.sources(j, str(post))[0] if t] == ["ลองดู ORSEN https://s.shopee.co.th/ABC12345x"]       # not the other order
    assert [os.path.basename(p) for p in i3.sources(j, str(post))[1]] == ["ref1.jpg", "img1.jpg"]
    assert [os.path.basename(p) for p in i3.sources(j, str(tmp_path / "cx"))[1]] == ["img1.jpg"]


def test_render_keeps_its_frames_for_the_same_spec_only(tmp_path):
    spec = i3.scene_spec("psu", {"watts": 750}, {"power": 6.0}, 5.0, 5.0, 30)
    d = str(tmp_path / "insert3d")
    i3.start(d, spec)
    os.makedirs(os.path.join(d, "frames")); open(os.path.join(d, "insert3d.mp4"), "w").close()
    i3.start(d, spec)
    assert os.path.exists(os.path.join(d, "insert3d.mp4")) and os.path.isdir(os.path.join(d, "frames"))
    i3.start(d, {**spec, "dur": 5.2})
    assert not os.path.exists(os.path.join(d, "insert3d.mp4")) and not os.path.isdir(os.path.join(d, "frames"))


# ---------------------------------------------------------------- the gates around it
def test_the_board_promises_it_and_deliver_wants_it(tmp_path, monkeypatch):
    j = {"mode": "hands", "workdir": str(tmp_path), "product": X3D, "created": clipjob.iso()}
    monkeypatch.setattr(clipjob, "order_title", lambda j: j["product"])
    his = []
    monkeypatch.setattr(clipjob, "job_words", lambda j, since, rows=None: list(his))
    board = tmp_path / "board.txt"
    board.write_text("🎬 Storyboard: X\n", encoding="utf-8")
    with pytest.raises(clipjob.Refused, match="🧊"):
        clipjob.insert_board_check(j)
    with monkeypatch.context() as m, pytest.raises(clipjob.Refused, match="INSERT_OK no longer opens this"):
        m.setenv("INSERT_OK", "1")                                                 # IU's word for it, not Fix's (dark-hero 12-29)
        clipjob.insert_board_check(j)
    his[:] = [(1.0, "ไม่ต้องใส่ 3D นะ")]
    clipjob.insert_board_check(j)
    his.clear()
    line = i3.offer(X3D, "hands")["board_line"]
    board.write_text("🎬 Storyboard: X\n" + line + "\n", encoding="utf-8")
    assert clipjob.insert_board_check(j)["scene"] == "chip"
    with pytest.raises(clipjob.Refused, match="no scene fits"):
        clipjob.insert_board_check({**j, "product": "หมอนยางพารา"})
    assert clipjob.insert_problems(j, {}) and clipjob.insert_problems(j, {"insert3d": {"start": 5}}) == []

    # a number is missing: he hears of it on the board, and nothing is promised
    two = {**j, "product": "Power Bank 10000mAh / 20000mAh"}
    ask = i3.offer(two["product"], "hands")["ask_line"]
    board.write_text("🎬 Storyboard: X\n", encoding="utf-8")
    with pytest.raises(clipjob.Refused, match="🧊❓"):
        clipjob.insert_board_check(two)
    board.write_text("🎬 Storyboard: X\n" + ask + "\n", encoding="utf-8")
    assert clipjob.insert_board_check(two)["ready"] is False and clipjob.insert_problems(two, {}) == []
    with pytest.raises(clipjob.Refused, match="add this line"):                    # the title has the number: no question
        clipjob.insert_board_check(j)
    with pytest.raises(clipjob.Refused, match="no scene fits"):
        clipjob.insert_board_check({**j, "product": "หมอนยางพารา"})
    promise = i3.offer(two["product"], "hands", given={"mah": 20000})["board_line"]
    board.write_text("🎬 Storyboard: X\n" + promise + "\n", encoding="utf-8")                  # read off a photo
    assert clipjob.insert_board_check(two) and clipjob.insert_problems(two, {})
    board.write_text("🎬 Storyboard: X\n" + promise + "\n" + ask + "\n", encoding="utf-8")
    with pytest.raises(clipjob.Refused, match="both"):
        clipjob.insert_board_check(two)
    monkeypatch.setenv("INSERT_OK", "1")
    assert "«ตัดท่อน 3D ออก ส่งเลย»" in clipjob.insert_problems(j, {})[0]
    his[:] = [(1.0, "clarify: ใส่พากย์ไทย + ซับ + แทรก 3D")]
    assert clipjob.insert_problems(j, {})
    his.append((2.0, "clarify: ตัดท่อน 3D ออก ส่งเลย"))
    assert clipjob.insert_problems(j, {}) == []
    his.append((3.0, "เปลี่ยนใจ ทำแทรก 3D ด้วย"))                                       # his last word counts
    assert clipjob.insert_problems(j, {})
    board.write_text("🎬 Storyboard: X\n" + ask + "\n", encoding="utf-8")               # a yes to the 🧊❓ is a promise too
    assert clipjob.insert_problems(two, {}) and clipjob.insert_problems(two, {"insert3d": {"start": 5}}) == []
    his.clear()
    assert clipjob.insert_problems(two, {}) == []


WIN = {"start": 4.7, "end": 10.0}


def test_a_moved_subtitle_goes_back_to_its_band_at_the_cut():
    """ryzen-5500x3d test build: «Ryzen 5 5500X3D», moved up off the box, stayed there over the insert's own title."""
    row = "Dialogue: 0,0:00:0{},0:00:0{},Sub,,{},,{}"
    before, cross, late = (row.format("0.10", "2.54", "95,173,738", "ก"), row.format("2.77", "5.67", "155,239,908", "{\\fscx75\\fscy75}Ryzen 5, ข"),
                           row.format("4.60", "6.00", "155,239,908", "ค"))
    inside = row.format("5.90", "7.73", "0,0,0", "ง")
    got = i3.band_subs("\n".join(["Style: x", before, cross, inside]) + "\n", 4.91, 10.0).splitlines()
    assert got == ["Style: x", before, row.format("2.77", "4.91", "155,239,908", "{\\fscx75\\fscy75}Ryzen 5, ข"),
                   row.format("4.91", "5.67", "0,0,0", "Ryzen 5, ข"), inside]
    assert i3.band_subs(late, 4.8, 10.0) == row.format("4.60", "6.00", "0,0,0", "ค") + "\n"      # no 0.2 s flash off its band
    assert i3.band_subs(cross, 5.55, 10.0).count("Dialogue") == 1                              # nor on it


def test_no_graphics_inside_the_insert():
    wins = autogfx.scene_windows({"v_dur": 16.0, "scenes": [{"global_start": 0.0}], "insert3d": WIN})
    assert wins and all(b <= 4.5 or a >= 10.2 for _, a, b in wins)
    plan = {"headlines": [{"text": "AM4", "start": 1, "end": 3}, {"text": "Big Cache", "start": 9, "end": 11}],
            "stickers": [{"kind": "spark", "start": 5, "end": 6}], "endcard": {"start": 9.5}}
    assert len(list(graphics_layer.insert_problems(plan, {"insert3d": WIN}))) == 3
    assert list(graphics_layer.insert_problems(plan, {})) == [] and list(graphics_layer.insert_problems(plan, None)) == []


# ---------------------------------------------------------------- the ring that opens it
def test_ring_masks_go_from_footage_to_insert():
    m = i3.ring.masks((360, 600), 16)
    assert m[0] == (bytes(3600), bytes(3600)) and m[-1] == (b"\xff" * 3600, bytes(3600)) and all(len(x) == 3600 for f in m for x in f)
    share = [sum(c) / 255 / 3600 for c, _ in m]
    assert share == sorted(share) and 0.05 < share[5] < 0.6 < share[13]
    cover, rim = m[3]
    here, corner = 600 // 16 * 45 + 360 // 16, 0
    assert cover[here] == 255 and cover[corner] == 0 and any(rim) and i3.ring.masks((360, 600), 16) == m


def clip(path, colour, secs, fps, size="720x1280"):
    i3.sh(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={colour}:s={size}:r={fps}:d={secs}", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)])


def pixel(path, frame, x, y):
    import subprocess
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"select=eq(n\\,{frame}),crop=2:2:{x}:{y}", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt",
                        "rgb24", "-"], capture_output=True, stdin=subprocess.DEVNULL)
    return tuple(r.stdout[:3])


@pytest.mark.parametrize("lead,fps,secs,at", [(0.04, 30, 4, 2.0), (0.25, 30, 4, 2.0), (0.0, 24, 4, 2.0), (0.04, 30, 2, 1.96)])     # the last: no footage left
def test_ring_keeps_the_length_and_opens_on_the_footage(tmp_path, lead, fps, secs, at):
    clip(tmp_path / "shot.mp4", "red", secs, 24, "360x640"); clip(tmp_path / "insert3d.mp4", "blue", 2, fps)
    spec = {"fps": fps, "dur": 2.0}
    out = i3.ring_in(str(tmp_path), spec, str(tmp_path / "shot.mp4"), at, (360, 600), lead)
    first, hold = pixel(out, 0, 360, 600), int(lead * fps)
    assert first[0] > 200 and first[2] < 60 and pixel(out, hold, 360, 600)[0] > 200                # the dissolve sees footage only
    mid = hold + 6
    assert pixel(out, mid, 360, 600)[2] > 200 and pixel(out, mid, 4, 4)[0] > 200                    # inside / outside the ring
    assert pixel(out, hold + round(i3.ring.SECS * fps) - 1, 4, 4)[2] > 200 and os.path.getsize(tmp_path / "ring.jpg") > 1000
    assert pixel(tmp_path / "insert3d.mp4", 0, 4, 4)[2] > 200                                       # the render itself is not touched


def test_make_opens_with_the_ring_or_says_why_not(tmp_path, monkeypatch):
    plan = {"shots": ["a.mp4", "b.mp4"], "from_take": "t.wav", "xfade": 0.25}
    asked = []
    monkeypatch.setattr(i3, "ring_point", lambda *a: asked.append(a) or ((300, 500), ""))
    monkeypatch.setattr(i3, "ring_in", lambda d, spec, *a: asked.append(a) or os.path.join(d, "insert3d_ring.mp4"))
    ins = {"after_shot": 1, "steps": STEPS}
    got, cuts = fake(tmp_path, monkeypatch, plan, ins)
    out = json.load(open(got["plan"]))
    assert out["shots"][1].endswith("insert3d_ring.mp4") and out["insert3d"]["ring"] and got["ring_at"] == [300, 500]
    assert out["insert3d"]["sub_wait"] == 0.45                               # dissolve + the ring reaching the subtitle band
    video, t, at, lead = asked[1]
    assert video.endswith("a.mp4") and t == pytest.approx(cuts[0][3] - 0.25) and lead == 0.25                # goes on where the dissolve starts
    asked.clear()
    got, _ = fake(tmp_path, monkeypatch, plan, {**ins, "ring_at": [100, 200]})
    assert len(asked) == 1 and asked[0][2] == [100, 200]
    got, _ = fake(tmp_path, monkeypatch, plan, {**ins, "ring_at": False})
    assert json.load(open(got["plan"]))["insert3d"]["ring"] is False and "ring" not in got
    assert json.load(open(got["plan"]))["insert3d"]["sub_wait"] == 0
    for bad in ([1], [900, 10], "mid", True):
        with pytest.raises(i3.Stop, match="ring_at"):
            fake(tmp_path, monkeypatch, plan, {**ins, "ring_at": bad})

    def broken(*a):
        raise i3.Stop("ffmpeg failed")
    monkeypatch.setattr(i3, "ring_in", broken)
    got, _ = fake(tmp_path, monkeypatch, plan, ins)
    assert json.load(open(got["plan"]))["shots"][1].endswith("insert3d.mp4") and "plain cut" in got["ring_note"]


def test_ring_point_is_the_middle_of_the_product_and_cached(tmp_path, monkeypatch):
    import post_presenter
    v, ref = tmp_path / "v.mp4", tmp_path / "ref1.jpg"
    v.write_bytes(b"x"); ref.write_bytes(b"x")
    calls, box = [], [[[200, 400, 500, 900]]]
    monkeypatch.setattr(post_presenter, "product_boxes", lambda *a: calls.append(a) or (box[0], None if box[0] else "no hue"))
    assert i3.ring_point(str(v), 2.0, str(ref), str(tmp_path)) == ((350, 650), "") == i3.ring_point(str(v), 2.0, str(ref), str(tmp_path))
    assert len(calls) == 1
    box[0] = None
    at, note = i3.ring_point(str(v), 3.0, str(ref), str(tmp_path))
    assert at == i3.RING_MID and "no hue" in note
    box[0] = [None]
    assert i3.ring_point(str(v), 3.0, str(ref), str(tmp_path)) == (i3.RING_MID, "product not located")
    box[0] = [[0, 0, 60, 60]]
    assert i3.ring_point(str(v), 4.0, str(ref), str(tmp_path))[0] == (120, 200)                      # never in a corner


def test_fresh_clears_its_own_frames_only(tmp_path):
    """wd-passport-2tb 2026-12-25: a test render came with `rm -rf <frames>`, that asks Fix for a button, 5 hours passed."""
    node = shutil.which("node")
    if not node:
        pytest.skip("no node")
    (tmp_path / "spec.json").write_text('{"dur": 1, "fps": 2}', encoding="utf-8")
    d = tmp_path / "frames"; d.mkdir()
    mine, other = ("f00000.jpg", "f00012.jpg.tmp", "t1.60.jpg"), ("ref1.jpg", "t1.60_look.jpg", "final.mp4")
    for n in (*mine, *other):
        (d / n).write_text("x")
    cmd = [node, os.path.join(os.path.dirname(os.path.abspath(__file__)), "insert3d_render.mjs"), "/nowhere/chrome", str(tmp_path), str(tmp_path),
           str(tmp_path / "spec.json"), str(d)]
    subprocess.run(cmd, capture_output=True, timeout=60)
    assert sorted(os.listdir(d)) == sorted((*mine, *other))                  # without the flag a stopped run goes on
    subprocess.run([*cmd[:2], "--fresh", *cmd[2:], "0.1"], capture_output=True, timeout=60)
    assert sorted(os.listdir(d)) == sorted(other)
