#!/usr/bin/env python3
"""A 5-6 s 3D look inside the product, cut into the finished review clip (Fix 2026-12-24 «ทำเป็นท่อนแทรก 5-6 วิในคลิปรีวิวได้เลย»).

Eighteen fixed scenes (assets/insert3d): `chip` (CPU), `psu` (power supply), `powerbank`, `ssd` (M.2 NVMe), `monitor` (LCD), `charger` (USB wall /
desktop charger), `gpu` (graphics card), `hdd` (hard drive, external or bare), `flash` (2.5" SATA SSD, USB stick, memory card), `tool` (cordless drill, screwdriver, wrench), `fan` (floor / desk / wall fan), `handfan` (portable fan), `mainboard` (desktop mainboard), `pcset` (a desktop PC built to order),
`turbine` (hair dryer, blower, vacuum, carpet washer), `watch` (smartwatch), `handheld` (hand-held game console), `notebook`. 0 credits: headless Chrome in this container draws it, about 4 minutes in the background. IU never writes 3D code, only insert.json:

  python3 insert3d.py offer JOB                  the scene that fits the product, its facts and the 🧊 board line (🧊❓ = a number is
                                                 missing). --fact mah=20000 = that number, off a listing photo or from Fix;
                                                 --write = also <workdir>/insert.json, steps left to fill in
  python3 insert3d.py make plan.json insert.json check the facts, time the scene to the voice, render; rerun until "done"

insert.json:
{ "after_shot": 1,                    ✋ / 📦: the insert comes after this shot of plan.json (never first or last; a clip with one
                                      shot is split there and goes on after it). 🧑: "scene": 1 instead = the picture is laid over
                                      her own voice in that scene
  "steps": {"open": 2, "core": 3, "cache": 4},   which phrase starts each step (0-based: vo_plan.json phrases, 🧑: the phrases of
                                      that scene in report.json). [3, 0.9] = 0.9 s into phrase 3. "open" may be left out
  "facts": {...},                     only what `offer` could not read from the title
  "ring_at": [360, 600] }             leave it out: the ring that opens the insert starts at the middle of the product. [x, y] on the
                                      720x1280 frame moves it (the finger, the port), false = a plain cut

✋ / 📦: voice take first (subs.timeline.json in the workdir, "from_take" in plan.json), then make, then product_build.py on the
plan_3d.json it writes. 🧑: post_presenter.py once without it (report.json has the phrase times), then make, then post_presenter.py
on plan_3d.json. The insert's window goes to report.json `insert3d`; pills, headlines and stickers stay out of it.
Every number on screen is in the title, Fix's order, or read off a listing photo; a CPU comes from the CPUS table below.
"""
import argparse
import fcntl
import glob
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import insertvoice  # noqa: E402
import ring  # noqa: E402
import speccheck  # noqa: E402

ASSETS = os.path.join(HERE, "..", "assets", "insert3d")
GP = os.path.join(HERE, "..", "..", "gameplay-clips")
SECS = (3.5, 7.0)                    # what a window may measure; aim 5-6
OPEN_S = 1.0                         # the shell needs this long to come off before the first step
STEP_MIN, LAST_MIN = 0.7, 0.9        # seconds a step stays on screen; the last one
EDGE_S = 1.0                         # her face / the product opens and closes the clip for at least this long
CHROMES = ("/opt/hermes/.playwright/chromium_headless_shell-*/*/chrome-headless-shell", "/opt/hermes/.playwright/chromium-*/*/chrome",
           "/opt/data/tools/chromium-*/*/chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# ---------------------------------------------------------------- what the product is
# cores, threads, L3 MB, socket, layout; base_l3 = the die's own part under an X3D slab. Read 2026-12-24 off Wikipedia's Ryzen list,
# Alder Lake and Raptor Lake tables. A model that is not here gets no insert: add it with a source, never from memory.
CPUS = {}


def _cpu(models, series, cores, threads, l3, socket, layout, **more):
    for m in models.split():
        CPUS[m] = {"brand": "Intel" if series.startswith("Core") else "AMD", "series": series, "model": m,
                   "name": series + ("-" if series.startswith("Core") else " ") + m, "cores": cores, "threads": threads,
                   "l3": l3, "base_l3": 0, "socket": socket, "layout": layout, **more}


_cpu("5500 5600G 5600GT 5500GT", "Ryzen 5", 6, 12, 16, "AM4", "mono")
_cpu("5600 5600X 5600XT", "Ryzen 5", 6, 12, 32, "AM4", "chiplet")
_cpu("5700X 5800X", "Ryzen 7", 8, 16, 32, "AM4", "chiplet")
_cpu("5500X3D", "Ryzen 5", 6, 12, 96, "AM4", "chiplet", base_l3=32)
_cpu("5700X3D 5800X3D", "Ryzen 7", 8, 16, 96, "AM4", "chiplet", base_l3=32)
_cpu("7500F 7600 7600X 9600X", "Ryzen 5", 6, 12, 32, "AM5", "chiplet")
_cpu("7700 7700X 9700X", "Ryzen 7", 8, 16, 32, "AM5", "chiplet")
_cpu("7800X3D", "Ryzen 7", 8, 16, 96, "AM5", "chiplet", base_l3=32)
# not 9800X3D: its extra cache lies UNDER the cores (Zen 5), the scene drops it on top
_cpu("12100 12100F 13100 13100F 14100 14100F", "Core i3", 4, 8, 12, "LGA1700", "mono")
_cpu("12400 12400F", "Core i5", 6, 12, 18, "LGA1700", "mono")
_cpu("13400 13400F 14400 14400F", "Core i5", 10, 16, 20, "LGA1700", "mono", p=6, e=4)
_cpu("13500 14500 13600K 13600KF 14600K 14600KF", "Core i5", 14, 20, 24, "LGA1700", "mono", p=6, e=8)
_cpu("14700K 14700KF", "Core i7", 20, 28, 33, "LGA1700", "mono", p=8, e=12)

PC_RE = re.compile(r"computer\s*set|คอมประกอบ|คอมเซ็ต|เซ็ตคอม|โน้?ตบุ๊?ค|notebook|laptop|mini\s*pc|all[- ]in[- ]one|main\s?board|motherboard|เมนบอร์ด|"
                   r"cooler\b(?!\s*m[ao]ster)|ซิงค์|heat\s*sink|liquid|graphic|การ์ดจอ|\bRTX\b|\bGTX\b|\bddr[345]\b|\bram\b|แรม", re.I)
CPU_RE = re.compile(r"(?<![A-Za-z0-9])(?:i[3579][\s-]*)?(\d{4,5}(?:X3D|KF|XT|GT|[XGFK])?)(?![A-Za-z0-9])", re.I)
CPU_WORD = re.compile(r"\bcpu\b|ซีพียู|processor|ryzen|core\s*i[3579]|\bi[3579]-\d", re.I)
# the bank / supply is a feature or the accessory: a fan "พร้อมแบตสำรอง" (cuktech-bp01), a pouch, a cable, a PC case sold with its PSU
NOT_BANK = re.compile(r"พัดลม|\bfan\b|ไฟฉาย|โคม|หลอดไฟ|flash\s*light|torch|\blamp\b|lantern|ลำโพง|speaker|กระเป๋า|ซองใส่|ซองกันน้ำ|pouch|\bbag\b|เคสใส่|\bcase\b|"
                      r"(?<!ไร้)สายชาร์จ(?!.*ในตัว)|jump\s*start|จั๊?มป?์?\s*สตาร์ท|power\s*station|หัวชาร์จ|adapter|อะแดปเตอร์", re.I)
NOT_PSU = re.compile(r"เคสคอม|\bcase\b|tester|เครื่องทดสอบ|สายต่อ|extension|\bcables?\b|sleeve|สายถัก|สายไฟ|พัดลมเคส|\bcctv\b|กล้องวงจร|\bled\s*strip|ไฟเส้น|"
                     r"switching|สวิตชิ่ง|\b(?:12|24|5)\s*v\b", re.I)
PSU_RE = re.compile(r"power\s*supply|พาวเวอร์\s*ซัพ?พลาย|เพาเวอร์\s*ซัพ?พลาย|\bpsu\b", re.I)
PB_RE = re.compile(r"power\s*bank|(?:พา|เพา)วเวอร์\s*แบงค?์?ก?์?|แบต(?:เตอรี่)?\s*สำรอง", re.I)
# M.2 NVMe drives only: a 2.5" SATA drive is another object. The noun that comes first is the product: "Notebook … SSD 512GB" is a notebook,
# "SSD 1TB สำหรับ Notebook / with Heatsink" is a drive. No \b: Thai glued to the word counts as a letter in Python
SSD_RE = re.compile(r"(?<![A-Za-z0-9])SSD(?![A-Za-z])|เอสเอสดี|solid\s*state", re.I)
NVME_RE = re.compile(r"nvme|pci[\s-]*e|gen\s*[345](?!\d)", re.I)
NOT_SSD = re.compile(r"enclosure|กล่อง|ถาด|caddy|bracket|adapt[eo]r|อะแด๊?ปเตอร์|ตัวแปลง|การ์ดแปลง|convert|\bdock|ด็อก|\bhub\b|ฮับ|external|ภายนอก|พกพา|portable|"
                     r"duplicat|cloner|เครื่องโคลน|เครื่องอ่าน|reader|steam\s*deck|handheld|เครื่องเกม|tablet|แท็บเล็ต|(?<![A-Za-z])sata(?![A-Za-z])|\brams?\b|(?<!ดี)แรม", re.I)
HEATSINK = re.compile(r"heat\s*sink|ซิง[คก]์", re.I)
PCIE_RE = re.compile(r"(?:pci[\s-]*e?(?:xpress)?\s*(?:gen\s*)?|gen\s*)([345])(?:\.0)?(?![\d.])", re.I)
# USB chargers: หัวชาร์จ, anything with GaN and watts, or a wall / desktop charger with watts ("WiFi Adapter for Desktop" is none). The noun that comes first is the product, and
# "แถมหัวชาร์จ" / "ไม่รวมหัวชาร์จ" is something else's box
GAN_RE = re.compile(r"(?<![A-Za-z])gan(?![A-Za-z])", re.I)
CHG_RE = re.compile(r"หัวชาร์จ|(?:ที่|ตัว|แท่น)ชาร์จ|(?<![A-Za-z])chargers?(?![A-Za-z])|(?<![A-Za-z])adapt[eo]r|อะแด๊?ปเตอร์", re.I)
CHG_WORD = re.compile(r"(?:ที่|ตัว|แท่น)ชาร์จ|(?<![A-Za-z])chargers?(?![A-Za-z])", re.I)
CHG_KIND = re.compile(r"(?<![A-Za-z])(?:wall|desktop)(?![A-Za-z])|ตั้งโต๊ะ", re.I)
CHG_EXTRA = re.compile(r"(?:แถม|พร้อม|ฟรี|ไม่รวม|ไม่มี|ไม่แถม|ใช้กับ|รองรับ|สำหรับ|กับ|\+|&)\s*หัวชาร์จ", re.I)
NOT_CHG = re.compile(r"wireless|ไร้สาย|(?<![A-Za-z])qi2?(?![A-Za-z])|magsafe|magnetic|แม่เหล็ก|(?<![A-Za-z])car(?![A-Za-z])|ในรถ|รถยนต์|หัวชาร์จรถ|จุดบุหรี่|(?<![A-Za-z])ev(?![A-Za-z])|"
                     r"battery\s*charger|(?:ชาร์จ|ใส่)\s*(?:แบต|ถ่าน)|สว่าน|ไขควง|makita|dewalt|ปลั๊กพ่วง|ปลั๊กราง|รางปลั๊ก|ปลั๊กไฟ|power\s*strip|(?<!\d)19(?:\.\d+)?\s*v(?![A-Za-z])", re.I)
CHG_BEFORE = re.compile(r"สายชาร์จ|(?<![A-Za-z])cables?(?![A-Za-z])|พัดลม|(?<![A-Za-z])fan(?![A-Za-z])|โคม|lamp|ไฟฉาย|นาฬิกา|watch|เคส|(?<![A-Za-z])case(?![A-Za-z])|กระเป๋า|pouch|ลำโพง|speaker|"
                        r"หูฟัง|กล้อง|โดรน|เครื่อง|(?<![A-Za-z])stand(?![A-Za-z])|ขาตั้ง|ที่วาง|hub|dock|ฮับ|ด็อก", re.I)
# LCD computer screens. Never a bare จอ (มีจอแสดงผล, การ์ดจอ); "monitor" alone needs a sign that it is a screen
MON_RE = re.compile(r"จอคอม|จอเกมมิ่ง|จอ\s*มอนิเตอร์|มอนิเตอร์|(?<![A-Za-z])monitor(?![A-Za-z])", re.I)
MON_CUE = re.compile(r"(?<![A-Za-z])(?:IPS|VA|HDMI|DP|VGA|display\s*port)(?![A-Za-z])", re.I)
NOT_MON = re.compile(r"monitor\s*(?:arm|stand|mount|riser|light|lamp|bar|cable|holder)|(?:ขาตั้ง|แขนจับ|แขน|ขาแขวน|ขายึด|ที่วาง|ชั้นวาง|แท่นวาง)(?:จอ|มอนิเตอร์)|โคมไฟ|light\s*bar|"
                     r"screen\s*bar|ฟิล์ม|(?<![A-Za-z])film(?![A-Za-z])|protector|กันรอย|studio|สตูดิโอ|in[\s-]*ear|หูฟัง|headphone|baby|เด็ก|cctv|กล้อง|heart|หัวใจ|ความดัน|blood|portable|พกพา|oled|"
                     r"(?<![A-Za-z])tv(?![A-Za-z])|ทีวี|computer\s*set|คอมประกอบ|คอมเซ็ต|เซ็ตคอม|mini\s*pc|all[- ]in[- ]one|ทำความสะอาด|clean|อะไหล่", re.I)
MON_BEFORE = re.compile(r"สาย|(?<![A-Za-z])cables?(?![A-Za-z])|hub|dock|ฮับ|ด็อก|splitter|switch|kvm|convert|แปลง|adapt[eo]r|capture|project|โปรเจ|ลำโพง|speaker|โต๊ะ", re.I)
PANEL_RE = re.compile(r"(?<![A-Za-z])(IPS|VA)(?![A-Za-z])")
INCH_RE = re.compile(r"(?<![\d.])(\d{2}(?:\.\d{1,2})?)\s*-?\s*(?:''|’’|[\"”″]|นิ้ว|inch|in(?![A-Za-z]))", re.I)
# graphics cards: the card itself, not a PC / notebook that has one, nor what is made for one (bracket, riser, water block)
GPU_RE = re.compile(r"(?<![A-Za-z])(RTX|GTX|GT|RX|ARC)[\s™®-]*([AB]?\d{3,4})[\s-]*(TI[\s-]*SUPER|TI|SUPER|XTX|XT|GRE)?(?![A-Za-z0-9])", re.I)
GPU_WORD = re.compile(r"การ์ดจอ|การ์ดแสดงผล|graphics?\s*card|geforce|radeon|gddr|(?<![A-Za-z])(?:RTX|GTX)", re.I)
NOT_GPU = re.compile(r"computer\s*set|คอมประกอบ|คอมเซ็?ต|เซ็?ตคอม|โน้?ตบุ๊?[คก]|notebook|laptop|mini\s*pc|gaming\s*pc|all[- ]in[- ]one|เมนบอร์ด|main\s?board|motherboard|(?<![A-Za-z])cpu|ซีพียู|ryzen|"
                     r"core\s*(?:i\d|ultra)|(?<![A-Za-z])i[3579]-\d|(?<![A-Za-z])ssd(?![A-Za-z])|(?<![Gg])ddr[345]|\d\s*hz|นิ้ว|power\s*supply|(?<![A-Za-z])psu(?![A-Za-z])|ซัพ?พลาย|เคส|(?<![A-Za-z])case(?![A-Za-z])|"
                     r"bracket|holder|support\s*(?:stand|bar)|ค้ำ|ขาตั้ง|ขายึด|riser|ไรเซอร์|สาย|(?<![A-Za-z])cables?(?![A-Za-z])|back\s*plate|water\s*block|ซิงค?์|heat\s*sink|thermal|ซิลิโคน|"
                     r"e-?gpu|dock|enclosure|พัดลม\s*(?:การ์ดจอ|สำหรับ)|(?:replacement|อะไหล่)|(?:รองรับ|สำหรับ|ใช้กับ|(?<![A-Za-z])for)\s*(?:nvidia\s*|amd\s*|การ์ดจอ\s*)?(?:geforce\s*|radeon\s*)?(?:RTX|GTX|RX)", re.I)
GDDR_RE = re.compile(r"(?<![A-Za-z])GDDR\s*(\d)\s*(X)?(?![A-Za-z0-9])", re.I)
FANS_RE = ((3, re.compile(r"(?<!\d)3\s*(?:พัดลม|fans?(?![A-Za-z]))|triple[\s-]*fan", re.I)), (2, re.compile(r"(?<!\d)2\s*(?:พัดลม|fans?(?![A-Za-z]))|dual[\s-]*fan", re.I)))
VRAMS = {1, 2, 3, 4, 5, 6, 8, 10, 11, 12, 16, 20, 24, 32, 48}
# external hard drives: the drive itself, not a box, dock, cable or bag for one, nor (here) an internal drive, see bare_hdd. What comes with it («แถมกระเป๋า») is taken out first
HDD_RE = re.compile(r"(?<![A-Za-z])HDD(?![A-Za-z])|hard\s*(?:disk|drive)|ฮาร์ดดิ[สก][กค]?์?|ฮาร์ดไดร[ฟว]์?|my\s*passport", re.I)
HDD_EXT = re.compile(r"external|(?<![A-Za-z])ext(?![A-Za-z])|portable|ภายนอก|พกพา|my\s*passport", re.I)
HDD_GIFT = re.compile(r"(?:แถม|ฟรี|พร้อม|(?<![A-Za-z])free|(?<![A-Za-z])with|\+)\s*(?:hdd\s*)?(?:กระเป๋า|ซอง|เคส|สาย|กล่อง|case|bag|pouch|(?:usb\s*)?cable)[^\s,/|()]*", re.I)
NOT_HDD = re.compile(r"(?<![A-Za-z])ssd(?![A-Za-z])|nvme|enclosure|(?<![A-Za-z])box(?![A-Za-z])|กล่อง|เคส|(?<![A-Za-z])case(?![A-Za-z])|กระเป๋า|ซอง|pouch|(?<![A-Za-z])bag(?![A-Za-z])|dock|ด็อก|"
                     r"adapt[eo]r|อะแด๊?ปเตอร์|ตัวแปลง|convert|สาย|(?<![A-Za-z])cables?(?![A-Za-z])|caddy|ถาด|bracket|(?<![A-Za-z])hub(?![A-Za-z])|ฮับ|เครื่องอ่าน|reader|duplicat|cloner|อะไหล่|"
                     r"(?<![A-Za-z])(?:nas|dvr|nvr|cctv)(?![A-Za-z])|กล้อง|flash\s*drive|แฟลชไดร|(?:รองรับ|สำหรับ|ใช้กับ|ต่อ|(?<![A-Za-z])for)\s*(?:external\s*)?(?:HDD|hard|ฮาร์ด)", re.I)
# Seagate FireCuda Forge 2026-12: a spinning drive with an empty slot for a cache SSD (seagate.com, STNS8000400). The clause is about the slot, so it
# goes, but only behind a drive that prints its own capacity: an enclosure prints none before it
HDD_SLOT = re.compile(r"(?<=[|,(])\s*รองรับ\s*(?:M\.?2\s*)?NVMe(?:\s*SSD)?(?=\s*(?:[|,)]|$))", re.I)
HDD_SIZED = re.compile(r"\d+\s*TB\s+External\s+(?:HDD|hard\s*(?:disk|drive))", re.I)
HDD_BEFORE = re.compile(r"โน้?ตบุ๊?[คก]|notebook|laptop|computer|คอมพิวเตอร์|คอมประกอบ|mini\s*pc|(?<![A-Za-z])tv(?![A-Za-z])|ทีวี|playstation|(?<![A-Za-z])ps\s*\d(?![A-Za-z])|เพลย์สเตชัน|xbox|เครื่องเกม|เราเตอร์|router", re.I)
# the same drive without its plastic case: the bare 3.5" one that goes into a PC, a NAS or a camera recorder (wd-purple-hdd 12-18). What it is for («สำหรับกล้องวงจรปิด», "NAS HDD")
# is no other product; a drive sold for the games on it is
HDD_INT = re.compile(r"(?<![A-Za-z])sata(?![A-Za-z])|3\.5\s*(?:''|’’|[\"”″]|-?\s*(?:inch|in(?![A-Za-z])|นิ้ว))|internal|ภายใน|\d\s*rpm|surveillance", re.I)
HDD_USE = re.compile(r"(?:(?:สำหรับ|ใช้กับ|รองรับ|เหมาะกับ|(?<![A-Za-z])for)\s*)?(?:ระบบ\s*)?(?:กล้องวงจรปิด|กล้อง\s*(?:cctv|ip)|(?<![A-Za-z])(?:cctv|nas|dvr|nvr)(?![A-Za-z]))", re.I)
HDD_BOX = re.compile(r"(?<![A-Za-z])(?:synology|qnap|asustor|terramaster|bays?|server|เซิร์ฟเวอร์)(?![A-Za-z])|\d\s*(?:ช่อง|bay)|เครื่องบันทึก|games?(?![A-Za-z])|เกม|ชุดกล้อง", re.I)
# storage on chips that is no M.2 stick: a 2.5" SATA drive, a USB stick, a memory card. The noun that comes first is the product: a camera «แถม microSD 32GB», a phone «รองรับ microSD
# 1TB» and a card reader are none. A portable SSD in its own box (Samsung T7) looks like none of the bodies this scene draws
CARD_RE = re.compile(r"micro[\s-]*sd(?:hc|xc)?(?![A-Za-z])|(?<![A-Za-z])(?:tf|sd(?:hc|xc)?)\s*card|เมม(?:โม)?รี่?\s*การ์ด|memory\s*card|การ์ดหน่วยความจำ|การ์ดความจำ", re.I)
MICRO_RE = re.compile(r"micro[\s-]*sd|(?<![A-Za-z])tf\s*card", re.I)
SDCARD_RE = re.compile(r"(?<![A-Za-z])sd(?:hc|xc)?\s*card", re.I)
STICK_RE = re.compile(r"flash\s*drive|(?:thumb|pen)\s*drive|แฟลช?ช?\s*ไดร[ฟว]์?|handy\s*drive|แฮนดี้\s*ไดร[ฟว]์?", re.I)
USB_WORD = re.compile(r"(?<![A-Za-z])usb(?![A-Za-z])|type[\s-]*c(?![A-Za-z])", re.I)
DUAL_RE = re.compile(r"(?<![A-Za-z])dual(?![A-Za-z])|(?<![A-Za-z])otg(?![A-Za-z])|(?:2|สอง)\s*หัว|2\s*in\s*1", re.I)
NOT_FLASH = re.compile(r"enclosure|(?<![A-Za-z])box(?![A-Za-z])|กล่อง|เคส|(?<![A-Za-z])case(?![A-Za-z])|กระเป๋า|ซอง|pouch|(?<![A-Za-z])bag(?![A-Za-z])|ถาด|caddy|bracket|ขายึด|adapt[eo]r|อะแด๊?ปเตอร์|ตัวแปลง|"
                       r"การ์ดแปลง|convert|dock|ด็อก|(?<![A-Za-z])hub(?![A-Za-z])|ฮับ|สาย|(?<![A-Za-z])cables?(?![A-Za-z])|reader|รีดเดอร์|เครื่องอ่าน|ตัวอ่าน|duplicat|cloner|เครื่องโคลน|อะไหล่|กู้ข้อมูล|"
                       r"games?(?![A-Za-z])|เกม|เพลง|mp3|karaoke|คาราโอเกะ|windows|วินโดว์|ลงโปรแกรม|บูต|พวงกุญแจเปล่า", re.I)
NOT_BOXED = re.compile(r"external|ภายนอก|พกพา|portable", re.I)                   # only for a drive that is called SSD: «แฟลชไดรฟ์พกพา» is a stick
FLASH_BEFORE = re.compile(r"กล้อง|camera|(?<![A-Za-z])cam(?![A-Za-z])|cctv|dash|โดรน|drone|gopro|insta360|โทรศัพท์|มือถือ|phone|แท็บเล็ต|tablet|(?<![A-Za-z])pad(?![A-Za-z])|เครื่อง|ลำโพง|speaker|วิทยุ|radio|หูฟัง|"
                          r"player|printer|ปริ้น|(?<![A-Za-z])tv(?![A-Za-z])|ทีวี|router|เราเตอร์|(?<![A-Za-z])nas(?![A-Za-z])|synology|qnap|switch|steam\s*deck|playstation|(?<![A-Za-z])ps\s*\d|xbox|handheld|จอ|monitor|"
                          r"keyboard|คีย์บอร์ด|นาฬิกา|watch|(?<![A-Za-z])pi(?![A-Za-z])|ช่อง|slot|รองรับ|สำหรับ|ใช้กับ|ใส่|แถม|พร้อม|ฟรี|(?<![A-Za-z])(?:with|for|free|support)(?![A-Za-z])|\+", re.I)
FLASH_BODIES = ("box", "stick", "microsd", "sd")
# electric drills, screwdrivers and wrenches: the machine, not a hand tool, a bit, a socket, a battery or a bag for one. No grinder, saw or nail gun: the
# scene ends in a chuck. "ไฟฟ้า" counts only right behind the noun (ไขควงช่างไฟฟ้า / ไขควงวัดไฟ are hand tools), "บล็อกไฟฟ้า" alone is a wall box
TOOL_RE = re.compile(r"สว่าน|ไขควง|ประแจ|บล็อก\s*(?=กระแทก|ไฟ้?ฟ้า|ไร้สาย)|(?<![A-Za-z])(?:drill(?!\s*bit)|screw\s*driver|impact\s*(?:wrench|driver)|(?:electric|cordless)\s*(?:ratchet\s*)?wrench)(?![A-Za-z])", re.I)
TOOL_NEAR = re.compile(r"^[^\s,/|]{0,12}\s?ไฟ้?ฟ้า")
TOOL_SIGN = re.compile(r"ไร้สาย|ไร้แปรง|แบต|ชาร์จ|cordless|brushless|rechargeable|(?<![A-Za-z])electric\s*(?:drill|screw|wrench|impact)", re.I)
NOT_TOOL = re.compile(r"vde|ฉนวน|1000\s*(?:v|โวล)|ช่างไฟ|(?:วัด|เช็[คก]|ลอง|เทส)ไฟ|tester|ปอนด์|มือหมุน|แท่นสว่าน|สว่านแท่น|ปืนยิง|ยิงตะปู|nail\s*gun|ของเล่น|(?<![A-Za-z])toy|อะไหล่|"
                      r"(?:เฉพาะ|ขายแค่)\s*(?:แบต|หัว|ดอก|กล่อง|แท่นชาร์จ)", re.I)
TOOL_BEFORE = re.compile(r"ดอก|หัว|ลูก(?!ค้า)|(?<!ไร้)แปรง|กระเป๋า|กล่อง|ซอง|ชั้น|ที่แขวน|ที่วาง|แท่น|(?:ที่|เครื่อง|สาย)ชาร์จ|charger|(?<![A-Za-z])(?:bits?|sockets?|bag|box|holder|rack|vacuum|blower|fan)(?![A-Za-z])|ถุงมือ|เลื่อย|เจียร|"
                         r"พ่น|ปั๊ม|ดูดฝุ่น|เป่าลม|ฉีดน้ำ|พัดลม|ไฟฉาย|ข้อต่อ|แปลง|adapt|แบต(?:เตอรี่)?\s*$|(?:สำหรับ|ใช้กับ|รองรับ|ติด|ต่อ|(?<![A-Za-z])for)\s*(?:เครื่อง(?:มือ)?)?\s*$", re.I)
# electric fans with a grille and a motor behind it: floor, desk, wall, industrial. Not a hand-held, rechargeable, turbo, tower, ceiling, mist or PC fan (another
# object inside), nor a part or a cover for one
STAND_FAN = re.compile(r"พัดลม(?=.{0,80}?(?:ตั้งพื้น|ตั้งโต๊ะ|อุตสาหกรรม|สไลด์|ติดผนัง|โคจร))|(?<![A-Za-z])(?:stand|pedestal|desk|floor|wall|industrial)\s*fan(?![A-Za-z])", re.I)
NOT_STAND_FAN = re.compile(r"พกพา|มือถือ|คล้องคอ|usb|ชาร์จ|ไร้สาย|แบต|โซล่า|โซลาร์|solar|ไอเย็น|ไอน้ำ|พ่นหมอก|เพดาน|ระบายอากาศ|ดูดอากาศ|ทาวเวอร์|tower|ไร้ใบ|bladeless|เทอร์โบ|turbo|"
                           r"(?<![A-Za-z])jet|เป่าลม|blower|หมุนเวียน|circulat|โคมไฟ|เคส|การ์ดจอ|ซีพียู|(?<![A-Za-z])cpu|อะไหล่|คลุม|cover|(?:ใบ|รีโมท|ขาตั้ง|มอเตอร์|ฐาน|ปุ่ม|สวิตช์|หน้ากาก|ตะแกรง)พัดลม", re.I)
# a fan one carries: the words say so. A neck fan, a phone's cooler and a turbo fan for the desk look like neither body of this scene
HANDFAN_RE = re.compile(r"พัดลม(?=[^|]{0,60}?(?:พกพา|มือถือ|มินิ|จิ๋ว|mini|portable|handheld))|พัดลม\s*jet|(?<![A-Za-z])(?:portable|hand\s?held|hand|mini|jet)\s*fan(?![A-Za-z])", re.I)
NOT_HANDFAN = re.compile(r"คล้องคอ|ห้อยคอ|(?<![A-Za-z])neck|ไอเย็น|ไอน้ำ|พ่นหมอก|(?<![A-Za-z])mist|เพดาน|ตั้งพื้น|อุตสาหกรรม|สไลด์|ติดผนัง|ทาวเวอร์|tower|ไร้ใบ|bladeless|ระบายความร้อน|ระบายอากาศ|cool(?:er|ing)\s*(?:pad|fan)|เคสคอม|การ์ดจอ|ซีพียู|"
                         r"(?<![A-Za-z])cpu|notebook|laptop|โน้ตบุ๊?ค|เป่าลม|เป่าฝุ่น|blower|duster|แอร์|เต็นท์|หมวก|อะไหล่|ของเล่น|(?:ใบ|เคส|ซอง|กระเป๋า|สาย|ฐาน|ขาตั้ง|แบต|มอเตอร์|ตะแกรง|ที่วาง|ที่แขวน)พัดลม", re.I)
HANDFAN_BEFORE = re.compile(r"ส(?:ำ|ํา)หรับ|ใช้กับ|รองรับ|อินเวอร์เตอร์|โคม|ไฟฉาย|ลำโพง|เครื่อง|พาวเวอร์|แบต|กระเป๋า|เคส|ซอง|ร่ม|(?<![A-Za-z])(?:for|with|power\s*bank|lamp|light)(?![A-Za-z])", re.I)
MS_UNIT, LEVEL_UNIT = r"(?:m\s*/\s*s(?:ec)?|เมตร\s*(?:/|ต่อ)\s*วินาที)", r"(?:ระดับ|สปีด|speeds?|gears?|เกียร์)"
FAN_FORMS = ("jet", "round")
FAN_BEFORE = re.compile(r"สำหรับ|ใช้กับ|ใบพัด|ตะแกรง|มอเตอร์|คาปาซิเตอร์|ปลั๊ก|(?<![A-Za-z])for(?![A-Za-z])", re.I)
BLADES_RE = re.compile(r"(?<!\d)([3-7])\s*ใบพัด|ใบพัด\s*([3-7])\s*ใบ|(?<!\d)([3-7])\s*(?:blades?|ใบ)(?![A-Za-zก-๙])", re.I)
BRUSHLESS = re.compile(r"ไร้แปรง(?:ถ่าน)?|brushless", re.I)
NOT_COLOUR = re.compile(r"ไฟ้?ฟ้า|ทองแดง|ทองเหลือง")           # สว่านไฟฟ้า is not light blue, a copper motor is not red
# desktop mainboards: the board itself. A bare «เมนบอร์ด» is also a TV's, a phone's or a washing machine's, so a sign of a PC board is needed (DDR, socket,
# chipset); never a bundle with a CPU / memory, nor what is made for one. What it supports («รองรับ Ryzen 9000», "for Intel 14th") is no bundle
MB_RE = re.compile(r"main\s?board|mother\s?board|เมนบอร์ด", re.I)
MB_CUE = re.compile(r"(?<![A-Za-z])ddr\s*[45](?!\d)|(?<![A-Za-z])(?:LGA|AM[45](?![0-9])|socket)|(?<![A-Za-z0-9])[ABHXZ]\d{3}[A-Z]{0,2}(?![A-Za-z0-9])", re.I)
NOT_MB = re.compile(r"โน้?ตบุ๊?[คก]|notebook|laptop|computer\s*set|คอมประกอบ|คอมเซ็?ต|เซ็?ตคอม|mini\s*pc|all[- ]in[- ]one|bundle|combo|มัดรวม|อะไหล่|tester|(?<![A-Za-z])tv(?![A-Za-z])|ทีวี|"
                    r"(?:\+|&|พร้อม|แถม|with)\s*(?:intel\s*|amd\s*)?(?:cpu|ซีพียู|ryzen|core\s*(?:i\d|ultra)|i[3579]-\d|ram|แรม)", re.I)
MB_BEFORE = re.compile(r"สาย|(?<![A-Za-z])(?:cables?|case|cooler|fan|ram|cpu|ssd|screws?|stand|bracket|for)(?![A-Za-z])|เคส|พัดลม|ซิงค?์|แรม|ซีพียู|การ์ด|น็อต|สกรู|ถ่าน|แบต|แผ่น|ถาด|กล่อง|แปลง|adapt|"
                       r"สำหรับ|ใช้กับ|รองรับ|ติด|ต่อ", re.I)
# a desktop PC sold as a set («คอมประกอบ», "Computer Set"): the CPU is what every such title prints, so a title without one CPU has no scene. "case" in the
# title is no reason against it (amd-5500gt: "Cold Cool Case M8 white"); what is made for a set is told by the words before it
SET_RE = re.compile(r"computer\s*set|คอมประกอบ|คอมเซ็?ต|เซ็?ตคอม|คอมพิวเตอร์ตั้งโต๊ะ|(?<![A-Za-z])gaming\s*pc(?![A-Za-z])|desktop\s*pc(?![A-Za-z])", re.I)
NOT_SET = re.compile(r"โน้?ตบุ๊?[คก]|notebook|laptop|mini\s*pc|มินิพีซี|all[- ]in[- ]one|handheld|เกมพกพา|อะไหล่|(?<![A-Za-z])nuc(?![A-Za-z])", re.I)
SET_BEFORE = re.compile(r"สำหรับ|ใช้กับ|รองรับ|โต๊ะ|เก้าอี้|เคส\s*$|ชั้นวาง|สาย|พัดลม|จอ\s*$|(?<![A-Za-z])(?:for|cooler|fan|desk|chair|cables?|stand|case)(?![A-Za-z])", re.I)
SET_CPU = re.compile(r"(?<![A-Za-z0-9])i([3579])[\s-]*(\d{4,5}(?:KF|KS|[KFTS])?)(?![A-Za-z0-9])|(?<![A-Za-z])ultra\s*([3579])[\s-]*(\d{3}(?:KF|[KFT])?)(?![A-Za-z0-9])|"
                     r"(?<![A-Za-z])(?:ryzen|R(?=[3579][\s-]))\s*([3579])[\s-]*(\d{4}(?:X3D|XT|GT|GE|[XGFE])?)(?![A-Za-z0-9])", re.I)
NO_VGA = re.compile(r"(?:no|without)\s*(?:vga|gpu)(?![A-Za-z])|ไม่(?:มี|รวม)\s*การ์ดจอ", re.I)
DDR_RE = re.compile(r"(?<![A-Za-z])DDR\s*([345])(?!\d)", re.I)
USB_RE = re.compile(r"usb[\s-]*(3\.[0-2]|2\.0)(?!\d)", re.I)
EFF_RE = re.compile(r"80\s*(?:\+|plus)\s*(titanium|platinum|gold|silver|bronze|white)?|(cybenetics)\s+(titanium|platinum|gold|silver|bronze)", re.I)
MODULAR = ((re.compile(r"(?:fully?|100\s*%)[\s-]*modular|ถอดสายได้(?:ทุกเส้น|ทั้งหมด)|\bFM\b", re.I), "full"),
           (re.compile(r"semi[\s-]*modular|กึ่งโมดูลาร์|ถอดสายได้บางเส้น", re.I), "semi"))
FAN_RE = re.compile(r"(?<!\d)(80|92|120|135|140)\s*(?:mm|มม|มิล)", re.I)
COLOURS = ((r"\bwhite\b|ขาว", "white"), (r"\bblack\b|ดำ", "black"), (r"\bblue\b|น้ำเงิน|ฟ้า", "blue"), (r"\bpink\b|ชมพู", "pink"),
           (r"\bgreen\b|เขียว", "green"), (r"\bpurple\b|ม่วง", "purple"), (r"\bgr[ae]y\b|เทา", "gray"), (r"\bbeige\b|เบจ|ครีม", "beige"), (r"\borange\b|ส้ม", "orange"), (r"\bred\b|แดง", "red"),
           (r"\byellow\b|เหลือง", "yellow"))

# machines that move air with one motor and one impeller. The body follows from the noun; "" = a vacuum, whose picture says hand-held or stick. Not a robot, a
# canister, a wet-and-dry or a mite vacuum (another shape inside), nor a heat gun, an air pump, a styler. ไดร์ alone is also in แฟลชไดร์ฟ and ไดร์เวอร์
AIR_KINDS = ((re.compile(r"hair\s*dryer|blow\s*dryer|ไดร์\s*เป่า|(?:เครื่อง|ที่)เป่าผม", re.I), "dryer"),
             (re.compile(r"เครื่อง\s*(?:ทำความสะอาด(?:ผ้า|พรม|โซฟา|เบาะ)|ซัก(?:พรม|โซฟา|เบาะ))|(?:carpet|spot|upholstery|fabric)\s*(?:cleaner|washer)", re.I), "carpet"),
             (re.compile(r"เครื่องเป่า(?:ลม|ฝุ่น|ใบไม้)|(?:leaf|air|dust|jet|cordless)\s*blower", re.I), "blower"),
             (re.compile(r"(?:เครื่อง|ที่)ดูดฝุ่น|ดูดฝุ่น(?:ไร้สาย|พกพา|ในรถ|มือถือ)|vacuum\s*cleaner|(?:cordless|handheld|stick)\s*vacuum", re.I), ""))
NOT_AIR = re.compile(r"หุ่นยนต์|robot|ไรฝุ่น|(?:ดูดฝุ่น|vacuum)[^|]{0,8}(?:ที่นอน|แบบถัง|อุตสาหกรรม)|(?<![A-Za-z])mites?(?![A-Za-z])|canister|wet\s*(?:&|and|/)\s*dry|ดูดน้ำ|ถังเก็บฝุ่นขนาด|ลมร้อน|heat\s*gun|ลมเย็น|ไอเย็น|ไอน้ำ|steam|"
                     r"ปั๊มลม|สูบลม|inflat|(?:ที่นอน|เตียง|หมอน|โซฟา|เบาะ|แพ|สระ(?:น้ำ)?|ห่วงยาง|เต็นท์)\s*เป่าลม|air\s*(?:bed|mattress|pump)|แปรงไดร์|หวีไดร์|ม้วนผม|หนีบผม|styler|airwrap|"
                     r"ลูกโป่ง|หอยโข่ง|บ่อปลา|แอลกอฮอล์|ถ้วยชาม|ขวดนม|ของเล่น|(?<![A-Za-z])toy|อะไหล่|(?:เฉพาะ|ขายแค่)\s*(?:แบต|หัว|เครื่องเปล่า)", re.I)
AIR_BEFORE = re.compile(r"สำหรับ|ใช้กับ|รองรับ|(?<!ไร้)สาย|ถุง(?!มือ)|ปลอก|ไส้|กรอง|ฟิลเตอร์|แปรง|หัว|ท่อ|ที่(?:วาง|แขวน|เก็บ)|ชั้น|แท่น|ขาตั้ง|กล่อง|กระเป๋า|น้ำยา|แบต(?:เตอรี่)?\s*$|มอเตอร์|ชาร์จ|พัดลม|"
                        r"(?<![A-Za-z])(?:for|filters?|bags?|hose|brush|holder|stand|rack|battery|motor|parts?)(?![A-Za-z])", re.I)
AIR_NUMBERS = ("pa", "watts", "volt")            # either one is enough, see missing(); the scene shows the first its body has a use for
BODIES = ("dryer", "blower", "vacuum", "stick", "carpet")
CORDLESS = re.compile(r"ไร้สาย|แบต|ชาร์จ|cordless|rechargeable", re.I)
SHIPPING = re.compile(r"(?:จัด)?ส่งฟรี|ฟรี\s*(?:ค่า)?(?:จัด)?ส่ง|พร้อม(?:จัด)?ส่ง|พร้อมใช้(?:งาน)?|(?:มี)?ของแถม|free\s*shipping|ready\s*to\s*ship", re.I)
# a smartwatch with a screen. นาฬิกา alone is a wall clock, a plain watch or ถ่านนาฬิกา; a chest strap, a band without a screen and a ring look different; a child's watch
# often has no light sensor, which is what the scene shows
WATCH_RE = re.compile(r"smart\s*watch|สมา(?:ร์)?[ทต]?\s?วอ[ทต]?[ชซ]|(?<![A-Za-z])(?:huawei|honor|galaxy|samsung|apple|oppo|xiaomi|redmi|oneplus|realme|pixel|mi)\s+watch(?!es)(?![A-Za-z])|"
                      r"garmin\s+(?:forerunner|f[eē]nix|venu|instinct|epix|vivoactive|lily|enduro|descent|approach|tactix|marq|fr\s?\d)|amazfit\s+(?:gt[rs]|t-?rex|bip|balance|cheetah|active|falcon)", re.I)
NOT_WATCH = re.compile(r"ถ่าน|(?<![A-Za-z])(?:hrm|ring|kids?)(?![A-Za-z])|คาดหน้าอก|แหวน|นาฬิกาเด็ก|เด็ก|imoo|watch\s*phone|อะไหล่|ของเล่น|ฟิล์ม|เคส(?!\s*(?:ไทเท|เซรามิ|สแตน|อะลู|อลู))|แท่นชาร์จ|ที่ชาร์จ|สายชาร์จ|สายนาฬิกา|สายสำหรับ|"
                       r"watch(?:\s+(?!with)\S+){0,3}?\s+(?:straps?|bands?|bracelets?|cases?|chargers?|charging|films?|protectors?|docks?|stands?)(?![A-Za-z])", re.I)
WATCH_BEFORE = re.compile(r"สำหรับ|ใช้กับ|รองรับ|สาย|ฟิล์ม|เคส|แท่น|ที่วาง|ที่ชาร์จ|ชาร์จ|กล่อง|กระจก|หูฟัง|มือถือ|เครื่องชั่ง|พาวเวอร์|(?<![A-Za-z])(?:for|straps?|bands?|cases?|chargers?|films?|stands?|docks?|iphone|phone|with|bank)(?![A-Za-z])", re.I)
DAYS_RE = re.compile(r"(?:แบต\S{0,14}|battery|ใช้(?:งาน)?(?:ได้)?(?:นาน|ต่อเนื่อง|สูงสุด)|ชาร์จครั้งเดียว\S{0,14})[^\d|]{0,24}?(\d{1,3})\s*(?:วัน|days?)(?![A-Za-z])|(\d{1,3})[\s-]*(?:วัน|days?)(?=\s*(?:of\s*)?(?:battery|แบต))", re.I)
OTHER_DAYS = re.compile(r"ประกัน|คืน|เปลี่ยน|ส่ง|ภายใน|warranty|return|deliver|ship", re.I)
ATM_RE = re.compile(r"(?<![\d.])(\d{1,2})\s*atm(?![A-Za-z])", re.I)
GPS_RE = re.compile(r"(?<![A-Za-z])gps(?![A-Za-z])|จีพีเอส", re.I)
# a hand-held game console: a line that is one, or the plain words. Not a game for one, a case, a grip or a controller, a dock or a drive for one.
# «สำหรับ» is typed with one sign or with two on Shopee
FOR_TH = r"ส(?:ำ|ํา)หรับ|ใช้กับ|ใช้ร่วม|รองรับ|(?<![A-Za-z])(?:for|fits?|compatible)(?![A-Za-z])"
HAND_RE = re.compile(r"handheld\s*(?:gaming\s*pc|game\s*console|gaming\s*console)|(?:retro\s*)?handheld\s*console|เครื่อง(?:เล่น)?เกม\s*(?:คอนโซล\s*)?(?:พกพา|มือถือ)|เกมพกพา|retroid\s*pocket|(?<![A-Za-z])rog\s*(?:xbox\s*)?ally(?![A-Za-z])|"
                     r"predator\s*atlas(?![A-Za-z])|steam\s*deck|(?<![A-Za-z])msi\s*claw(?![A-Za-z])|(?<![A-Za-z])claw\s*[78](?![A-Za-z0-9])|onexplayer|legion\s*go(?![A-Za-z])|ayaneo|anbernic|trimui|miyoo|powkiddy|(?<![A-Za-z])gpd\s*win(?![A-Za-z])", re.I)
NOT_HAND = re.compile(r"\(game\)|(?<![A-Za-z])(?:joy-?\s?con|joy\s*grip|grips?|gimbal|camera|cases?|casing|pouch|bags?|docks?|docking|skins?|decals?|stickers?|holders?|stands?|thumb\s*sticks?\s*caps?|"
                      r"power\s*bank|charger|adapter|cables?|nvme|games?\s*(?:cards?|only))(?![A-Za-z])|(?<!\d)2230(?!\d)|เคส|กระเป๋า|ซอง|ฟิล์ม|กระจกนิรภัย|แท่น|(?<!มี)ขาตั้ง|ที่(?:วาง|ชาร์จ)|สายชาร์จ|สายต่อ|อะไหล่|แผ่นเกม|ตลับเกม|การ์ดเกม|รหัสเกม|ของเล่น|สติ[กค]เกอร์", re.I)
HAND_BEFORE = re.compile(FOR_TH + r"|จอย|(?<![A-Za-z])(?:controller|ssd|ram|battery|screen|protector|charging|hub|games?\s+on)(?![A-Za-z])|แบต|สาย|หน้าจอ|การ์ด|เม็มโมรี่|เมมโมรี่|เกม(?!\s*พกพา)[^|]{0,6}(?:บน|ลง)|หูฟัง|เมาส์|คีย์บอร์ด|พัดลม", re.I)
# one that runs Windows has a fan (its maker sells it as a PC); a small Android or Linux one often has none: then the picture says so
HAND_PC = re.compile(r"gaming\s*pc|(?<![A-Za-z])rog\s*(?:xbox\s*)?ally|predator\s*atlas|steam\s*deck|msi\s*claw|(?<![A-Za-z])claw\s*[78]|onexplayer|legion\s*go|(?<![A-Za-z])gpd\s*win", re.I)
HAND_FORMS = ("wide", "tall", "duo")
HAND_WIDE = re.compile(r"(?<![A-Za-z])rog\s*(?:xbox\s*)?ally|predator\s*atlas|steam\s*deck|msi\s*claw|(?<![A-Za-z])claw\s*[78]|onexplayer|legion\s*go", re.I)     # a GPD Win also comes as a clamshell: the picture says
HAND_DUO = re.compile(r"(?:(?<![A-Za-z0-9.])(?<![A-Za-z0-9.]\s)2|สอง|dual)\s*(?:หน้า)?\s*(?:จอ|screens?|displays?)(?!\s*(?:แสดงผล\s*)?(?:ขนาด\s*)?\d)", re.I)          # «Legion Go 2 จอ 8.8 นิ้ว» has one screen
# a notebook: the noun, or a line that is nothing else. «Notebook» is also a paper one, so the bare English word wants a maker or a part beside it; a tablet with a
# keyboard has its board behind the screen, a mini PC is a box, and a fanless one has no fan to show
NOTE_RE = re.compile(r"โน[้๊็]?[ตท]\s*บุ[๊้]?[คก]|แล็?[ปบ]\s*ท็?[อ]?ป|notebook|laptop|vivobook|zenbook|expertbook|ideapad|thinkpad|thinkbook|macbook\s*pro|chromebook", re.I)
NOTE_CUE = re.compile(r"(?<![A-Za-z])(?:acer|asus|msi|dell|hp|lenovo|microsoft|huawei|honor|samsung|gigabyte|infinix|lg|razer|alienware|apple|gaming|intel|amd|ryzen|core\s*(?:i\d|ultra)|i[3579]-?\d|(?:RTX|GTX)\s*\d|windows|win\s?1[01]|snapdragon|ssd|ddr[45])(?![A-Za-z])|"
                      r"โน[้๊็]?[ตท]\s*บุ[๊้]?[คก]|แล็?[ปบ]\s*ท็?[อ]?ป|ryzen|vivobook|zenbook|ideapad|thinkpad|macbook", re.I)
# what goes with one or is a part of one, on either side of the noun, and bundles. Asked of the title as it is: no_gifts() would turn «พร้อม External HDD 1TB» into a size
NOT_NOTE = re.compile(r"(?:notebook|laptop|บุ๊ค)\s*(?:(?:keyboard|battery|screen|lcd|webcam)(?![A-Za-z])|แบต(?!\S{0,6}(?:อึด|ทน|นาน))|คีย์บอร์ด)|(?<![A-Za-z])(?:deli|kingston|crucial|hynix|adata|corsair)(?![A-Za-z])|mini\s*pc|มินิพีซี|(?<![A-Za-z])nuc(?![A-Za-z])|surface\s*(?:pro|go)|2\s*[- ]?in[- ]?1|detachable|tablet|แท็บเล็ต|แท็ปเล็ต|(?<![A-Za-z])duo(?![A-Za-z])|macbook\s*air|chromebook|fanless|ไร้พัดลม|ไม่มีพัดลม|"
                      r"สมุด|กระดาษ|ปกแข็ง|ปากกา|planner|(?<![A-Za-z])a[456](?![A-Za-z0-9])|ของเล่น|เด็กเล่น|อะไหล่|main\s?board|mother\s?board|เมนบอร์ด|computer\s*set|คอมประกอบ|all[- ]in[- ]one|external|monitor|มอนิเตอร์|power\s*bank|พาวเวอร์|"
                      r"(?<![A-Za-z])(?:stands?|holders?|bags?|backpack|sleeves?|cases?|casing|pouch|cool(?:er|ing)\s*(?:pads?|stands?|fans?)|(?:notebook|laptop)\s*cooler|docks?|docking|hub|chargers?|adap[tr][eo]r|cables?|locks?|skins?|stickers?|films?|protectors?|tables?|desks?|trays?|hinges?|sodimm|so-?dimm|replacement)(?![A-Za-z])|"
                      r"กระเป๋า|เป้|ซอง|เคส|ขาตั้ง|แท่น|ที่วาง|ที่ชาร์จ|หัวชาร์จ|สายชาร์จ|อะแดปเตอร์|อแดปเตอร์|ฟิล์ม|สติ[กค]เกอร์|โต๊ะ|พัดลมระบาย|แผ่นรอง|ซิลิโคนคีย์|บานพับ|แบตเตอรี่\s*(?:โน|notebook|laptop)", re.I)
NOTE_PART = re.compile(r"(?:notebook|laptop|บุ๊ค)\s*(?:(?:ram|ssd|hdd|ddr\d)(?![A-Za-z])|แรม)", re.I)       # a stick or a drive for one, unless the title gives both: then it is the machine
NOTE_BEFORE = re.compile(FOR_TH + r"|(?<![A-Za-z])(?:ram|ssd|hdd|ddr[345]|battery|keyboard|mouse|fan|screen|lcd|webcam|with|by)(?![A-Za-z])|แรม|แบต|คีย์บอร์ด|แป้นพิมพ์|เมาส์|พัดลม|จอ|สาย|ปลั๊ก|กล้อง|ลำโพง|หูฟัง|ไม้|ฮาร์ดดิส|ซ่อม|ฝา|น็อต|สกรู|กล่อง|ชั้น", re.I)
BROWN = re.compile(r"mocha|(?<![A-Za-z])brown|มอ[คก]ค่า|น้ำตาล", re.I)

# step order of each scene; "need" = facts without which there is no insert
SCENES = {"chip": {"need": ("model",), "steps": ("core", "stack", "cache")},
          "psu": {"need": ("watts",), "steps": ("power", "badge")},
          "powerbank": {"need": ("mah",), "steps": ("power", "ports")},
          "ssd": {"need": ("gb",), "steps": ("fill", "read")},
          "monitor": {"need": ("hz",), "steps": ("layers", "refresh")},
          "charger": {"need": ("out_w",), "steps": ("power", "ports")},
          "gpu": {"need": ("vram_gb",), "steps": ("memory", "cool")},
          "hdd": {"need": ("gb",), "steps": ("store", "seek")},
          "flash": {"need": ("gb",), "steps": ("fill", "read")},
          "tool": {"need": ("nm",), "steps": ("motor", "drive")},             # nm or volt: either one is enough, see missing()
          "fan": {"need": ("inch",), "steps": ("spin", "blow")},
          "handfan": {"need": (), "steps": ("whirl", "gust")},               # 1 title of 3 prints a number
          "mainboard": {"need": ("ddr",), "steps": ("seat", "link")},
          "pcset": {"need": ("cpu",), "steps": ("parts", "boot")},
          "turbine": {"need": ("pa",), "steps": ("rotor", "flow")},          # pa, watts or volt: see AIR_NUMBERS
          "watch": {"need": (), "steps": ("sense", "cell")},                  # titles print no number (1 of 6): the scene stands without one
          "handheld": {"need": (), "steps": ("logic", "supply")},             # the same: memory, inches, Hz and mAh are shown when printed
          "notebook": {"need": (), "steps": ("logic", "vent")}}
THEME = {"AMD": "red", "Intel": "blue", "psu": "green", "powerbank": "blue", "ssd": "blue", "monitor": "blue", "charger": "green", "hdd": "blue", "flash": "blue", "tool": "red", "fan": "blue", "handfan": "blue", "mainboard": "blue", "pcset": "blue", "turbine": "blue", "watch": "blue", "handheld": "blue", "notebook": "blue", "RTX": "green", "GTX": "green", "GT": "green", "RX": "red", "Arc": "blue"}
FITS = "a CPU of insert3d.py's table, a power supply, a power bank, an M.2 NVMe SSD, an LCD monitor, a USB charger, a graphics card, a hard drive (external or bare), a 2.5\" SATA SSD / USB stick / memory card, an electric drill / screwdriver / wrench, a floor / desk / wall fan, a portable fan, a desktop mainboard, a desktop PC set, a hair dryer / blower / vacuum / carpet washer, a smartwatch, a hand-held game console, a notebook"


class Stop(Exception):
    """A refusal: one line that says what to change."""


# an M.2 stick with a SATA plug is the same board under the same sticker (wd-blue-sa510 12-25: «เราเคยทำ ssd m.2 ที่เคยเป็น 3d อยู่แล้วไม่ใช่หรอ»); a
# 2.5" SATA drive is a metal box. The scene names PCIe only when the title does, so nothing false is on screen
M2_RE = re.compile(r"(?<![A-Za-z0-9])M\.?2(?![0-9])|(?<!\d)22(?:30|42|60|80|110)(?!\d)", re.I)
SATA_RE = re.compile(r"(?<![A-Za-z])sata(?![A-Za-z])", re.I)
BOX_SSD = re.compile(r"2\.5\s*(?:''|’’|[\"”″]|-?\s*(?:inch|in(?![A-Za-z])|นิ้ว))", re.I)


def ssd_words(t):
    """The title as scene_of's SSD test reads it: SATA is no reason against a drive that is plainly an M.2 stick."""
    return SATA_RE.sub(" ", t) if M2_RE.search(t) and not BOX_SSD.search(t) else t


NOTE_TH = re.compile(r"โน[้๊็]?[ตท]\s*บุ[๊้]?[คก]")


def one_spelling(title):
    """«โน๊ตบุ๊ก», «โน็ตบุค» … and «สําหรับ» typed with two signs, as every rule here writes them."""
    return NOTE_TH.sub("โน้ตบุ๊ค", (title or "").replace("\u0e4d\u0e32", "ำ"))


def scene_of(title):
    t = one_spelling(title)
    if tool_of(t):                               # before the power bank: a drill comes with a แบตสำรอง
        return "tool"
    if air_of(t) is not None:                    # before the power bank and the PC words: «แบตสำรอง 2 ก้อน», «เป่าคีย์บอร์ด โน้ตบุ๊ค»
        return "turbine"
    if watch_of(t):
        return "watch"
    if handheld_of(t):                           # before every PC part: its titles print Hz, inches, a CPU, even «BY NOTEBOOK STORE»
        return "handheld"
    if handfan_of(t):                            # before the power bank: «พัดลมพกพา พร้อมแบตสำรอง»
        return "handfan"
    if PB_RE.search(t):
        return None if NOT_BANK.search(t) else "powerbank"
    if GPU_WORD.search(t) and not NOT_GPU.search(t) and gpu_of(t):
        return "gpu"
    if hdd_of(t):
        return "hdd"
    if (m := SSD_RE.search(t)) and (NVME_RE.search(t) or M2_RE.search(t) and not BOX_SSD.search(t)) and not (NOT_SSD.search(ssd_words(t)) or CPU_WORD.search(t) or PC_RE.search(t[:m.start()])
                                                              or HEATSINK.search(t) and not sizes_gb(t)):
        return "ssd"
    if flash_of(t) is not None:
        return "flash"
    if (m := CHG_RE.search(t) or GAN_RE.search(t)) and ("หัวชาร์จ" in t or sizes_out(t) and (GAN_RE.search(t) or CHG_WORD.search(t) and CHG_KIND.search(t))):
        ok = not (PSU_RE.search(t) or MON_RE.search(t[:m.start()]) or NOT_CHG.search(t) or CHG_EXTRA.search(t) or CHG_BEFORE.search(t[:m.start()]) or PC_RE.search(t[:m.start()]))
        if ok or "หัวชาร์จ" in t[:m.end()]:
            return "charger" if ok else None
    if (m := MON_RE.search(t)) and (MON_CUE.search(t) or inches(t) or sizes_hz(t)):
        if not (NOT_MON.search(t) or MON_BEFORE.search(t[:m.start()]) or PC_RE.search(t[:m.start()])):
            return "monitor"
    if fan_of(t):
        return "fan"
    if mainboard_of(t):
        return "mainboard"
    if pcset_of(t):
        return "pcset"
    if notebook_of(t):                           # last before the PC words: every part and every accessory that has a scene comes first
        return "notebook"
    if PC_RE.search(t) or NOTE_RE.search(t):
        return None
    if PSU_RE.search(t):
        return None if NOT_PSU.search(t) else "psu"
    return "chip" if CPU_WORD.search(t) and cpu_of(t) else None


def tool_of(title):
    m = TOOL_RE.search(title)
    if not m or NOT_TOOL.search(title) or TOOL_BEFORE.search(title[:m.start()]):
        return False
    if m.group().startswith("บล็อก"):
        return bool(re.search(r"ไร้สาย|แบต|ไร้แปรง|ประแจ|cordless", title, re.I) or sizes_nm(title))
    return bool(TOOL_SIGN.search(title) or TOOL_NEAR.search(title[m.end():]))


def no_gifts(title):
    """The title without what comes with the product: «[แถมฟรีถุงมือล้างรถ] Deli เครื่องดูดฝุ่น», «พร้อมแท่นชาร์จ», "with White Strap"."""
    title = SHIPPING.sub(" ", title or "")      # first: «ส่งฟรี เครื่องดูดฝุ่น …» gives nothing away
    return re.sub(r"\[[^\]]*แถม[^\]]*\]|(?:แถม(?:ฟรี)?|ฟรี|พร้อม|(?<![A-Za-z])(?:with|free)(?![A-Za-z]))\s*[^\s|,\]]{1,30}(?:\s+(?:straps?|bands?|cases?|films?|chargers?)(?![A-Za-z]))?", " ", title, flags=re.I)


def cordless_of(text):
    """Runs on a battery: the words say so, or the volts do. 12V and 24V are a car's socket."""
    return bool(CORDLESS.search(text or "")) or any(v >= 14 and v != 24 for v in sizes_v(text))


def air_of(title):
    """-> "dryer" | "blower" | "carpet" | "" (a vacuum: hand-held or stick is on the picture) of a machine this scene can draw, else None. The noun that
    comes first is the product: "Deli เครื่องดูดฝุ่น … blower" is a vacuum."""
    title = no_gifts(title)
    if NOT_AIR.search(title):
        return None
    hits = sorted((m.start(), body) for pat, body in AIR_KINDS if (m := pat.search(title)))
    return hits[0][1] if hits and not AIR_BEFORE.search(title[:hits[0][0]]) else None


def watch_of(title):
    title = no_gifts(title)
    m = WATCH_RE.search(title)
    return bool(m and not NOT_WATCH.search(title) and not WATCH_BEFORE.search(title[:m.start()]))


def own_words(text):
    """The text without its gifts and their numbers: «แถมพาวเวอร์แบงค์ 10000mAh» is not the console's battery. A bundle («พร้อม External HDD 1TB») stays in: it is no plain notebook."""
    text = re.sub(r"\[[^\]]*แถม[^\]]*\]|(?:แถม|(?<![A-Za-z])free(?![A-Za-z]))[^|\]\n]*(?=$|\n)|แถม(?:ฟรี)?\s*\S{1,30}", " ", SHIPPING.sub(" ", text or ""), flags=re.I)
    return re.sub(r"(?:พาวเวอร์\s*แบงค?์?|power\s*bank|แบตสำรอง)[^|,\]\n]{0,20}?\d[\d,]*\s*mah", " ", text, flags=re.I)


def handheld_of(title):
    title = no_gifts(title)
    m = HAND_RE.search(title)
    return bool(m and not NOT_HAND.search(title) and not HAND_BEFORE.search(title[:m.start()]))


def notebook_of(title):
    raw = own_words(one_spelling(title))
    m = NOTE_RE.search(raw)
    if NOTE_PART.search(raw) and not (sizes_ram(raw) and sizes_rom(raw)):
        return False
    return bool(m and NOTE_CUE.search(raw) and not NOT_NOTE.search(raw) and not NOTE_BEFORE.search(raw[:m.start()]))


def air_number(facts):
    """-> the one number the turbine scene counts up: suction for what sucks, then watts, then the battery. A dryer has its watts only."""
    body = facts.get("body")
    use = ("watts",) if body == "dryer" else ("watts", "volt") if body == "blower" else ("pa", "watts") if body == "carpet" else AIR_NUMBERS
    return next((k for k in use if facts.get(k) and (k != "volt" or facts.get("cordless"))), None)


def fan_of(title):
    m = STAND_FAN.search(title)
    return bool(m and not NOT_STAND_FAN.search(title) and not FAN_BEFORE.search(title[:m.start()]))


def handfan_of(title):
    title = no_gifts(title)
    m = HANDFAN_RE.search(title)
    return bool(m and not NOT_HANDFAN.search(title) and not HANDFAN_BEFORE.search(title[:m.start()]))


def sizes_ms(text):
    """Wind speed in m/s, as a portable fan's listing prints it."""
    return {n for n in sizes(text, MS_UNIT, lambda n: n >= 2) if 1 <= n <= 60}


def sizes_levels(text):
    """Speed steps: «5 ระดับ», «100 speed»."""
    return {n for n in sizes(text, LEVEL_UNIT, lambda n: n >= 2) if 2 <= n <= 200 and n == int(n)}


def mainboard_of(title):
    m = MB_RE.search(title)
    return bool(m and MB_CUE.search(title) and not NOT_MB.search(title) and not MB_BEFORE.search(title[:m.start()]))


def pcset_of(title):
    m = SET_RE.search(title)
    return bool(m and set_cpu(title) and not NOT_SET.search(title) and not SET_BEFORE.search(title[:m.start()]))


def set_cpus(text):
    """Every CPU a text names, one spelling each: "i7 14700" = "Core i7-14700", "ULTRA 5 225" = "Core Ultra 5 225", "R5 5600" = "Ryzen 5 5600"."""
    return {f"Core i{a}-{b.upper()}" if a else f"Core Ultra {c} {d.upper()}" if c else f"Ryzen {e} {f.upper()}" for a, b, c, d, e, f in SET_CPU.findall(text or "")}


def set_cpu(text):
    hit = set_cpus(text)
    return hit.pop() if len(hit) == 1 else None


def set_card(text):
    """-> (graphics card, its GB) of a PC set. NO VGA = none, whatever else the title names; the GB count only right behind the card's name, for a
    set's "RAM 16GB" is no graphics memory."""
    gpu = None if NO_VGA.search(text or "") else gpu_of(text)
    if not gpu:
        return "", None
    near = (re.match(r"[\s,/()-]*(\d{1,2})\s*GB?(?![A-Za-z0-9])", text[x.end():], re.I) for x in GPU_RE.finditer(text))
    gb = {int(m.group(1)) for m in near if m} & VRAMS
    return gpu, gb.pop() if len(gb) == 1 else None


def sizes_ddr(text):
    """Memory generation. "DDR4/DDR5" is two boards; the GDDR of a graphics card is none."""
    return {int(n) for n in DDR_RE.findall(text or "")}


def blades_in(text):
    hit = {int(next(x for x in m if x)) for m in BLADES_RE.findall(text or "")}
    return hit.pop() if len(hit) == 1 else None


def hdd_of(title):
    t = HDD_GIFT.sub(" ", title)
    if HDD_SIZED.search(t):
        t = HDD_SLOT.sub(" ", t)
    m = HDD_RE.search(t)
    return bool(m and HDD_EXT.search(t) and not NOT_HDD.search(t) and not HDD_BEFORE.search(t[:m.start()])) or bare_hdd(title)


def bare_hdd(title):
    """An internal hard drive: the same platter and head, no plastic case round it and no USB."""
    t = HDD_USE.sub(" ", no_gifts(HDD_GIFT.sub(" ", title or "")))
    m = HDD_RE.search(t)
    return bool(m and HDD_INT.search(t) and not (HDD_EXT.search(t) or USB_WORD.search(t) or NOT_HDD.search(t) or HDD_BOX.search(t) or HDD_BEFORE.search(t[:m.start()])))


def flash_of(title):
    """-> the body the title gives away: "box" (2.5" SATA) | "stick" | "microsd" | "sd", "" = one of them, ref1.jpg says which; None = not this scene."""
    t = no_gifts(title)
    if NOT_FLASH.search(t):
        return None
    hits = sorted((m.start(), kind) for kind, pat in (("card", CARD_RE), ("stick", STICK_RE), ("ssd", SSD_RE)) if (m := pat.search(t)))
    if not hits or (w := t[:hits[0][0]]) and (FLASH_BEFORE.search(w) or PC_RE.search(w) or NOTE_RE.search(w) or CPU_WORD.search(w)):
        return None
    kind = "stick" if any(k == "stick" for _, k in hits) else hits[0][1]
    if kind == "card":
        return "microsd" if MICRO_RE.search(t) else "sd" if SDCARD_RE.search(t) else ""
    if kind == "stick":
        return "stick"
    if NOT_BOXED.search(t) or M2_RE.search(t) or NVME_RE.search(t) or HEATSINK.search(t):
        return None
    if SATA_RE.search(t) or BOX_SSD.search(t):
        return None if USB_WORD.search(t) else "box"
    return "" if USB_WORD.search(t) and sizes_flash(t) else None


def flash_name(facts):
    return {"box": "SSD", "microsd": "microSD", "sd": "SD Card"}.get(facts.get("body")) or ("USB SSD" if facts.get("ssd") else "แฟลชไดรฟ์" if facts.get("body") else "การ์ดความจำ")


def drive_link(facts):
    """What the data runs out through, as far as the listing names it."""
    if facts.get("sata"):
        return "SATA"
    if facts.get("body") == "stick" or facts.get("ssd") and not facts.get("body"):          # the board line is written before `body` is read off the picture
        return f"USB {facts.get('usb') or ''}".strip()
    return "ขั้วต่อ" if facts.get("internal") or facts.get("body") == "box" else "หน้าสัมผัส"


def cpu_of(text):
    hit = {m.upper() for m in CPU_RE.findall(text or "")} & set(CPUS)
    return hit.pop() if len(hit) == 1 else None


def gpus_in(text):
    """Every graphics chip a text names: "RTX5070TI" and "RTX 5070 Ti" are one."""
    out = set()
    for a, n, more in GPU_RE.findall(text or ""):
        more = re.sub(r"[\s-]+", "", more).upper()
        tail = {"TISUPER": " Ti SUPER", "TI": " Ti", "": ""}.get(more, f" {more}")
        out.add(f"{'Arc' if a.upper() == 'ARC' else a.upper()} {n.upper()}{tail}")
    return out


def gpu_of(text):
    hit = gpus_in(text)
    return hit.pop() if len(hit) == 1 else None


def sizes_vram(text):
    """Memory of a card: "16GB", "O16G", "8/16GB" (two). "28Gbps" is a speed."""
    out = set()
    for a, b in re.findall(r"(?:(?<![\d.])(\d{1,2})\s*(?:GB?)?\s*/\s*)?(?<![\d.])(\d{1,2})\s*GB?(?![A-Za-z0-9])", NOT_SIZE.sub(" ", text or ""), re.I):
        out |= {int(x) for x in (a, b) if x}
    return out & VRAMS


def gddr_of(text):
    hit = {f"GDDR{n}{x.upper()}" for n, x in GDDR_RE.findall(text or "")}
    return hit.pop() if len(hit) == 1 else ""


def eff_of(text):
    m = EFF_RE.search(text or "")
    if not m:
        return ""
    return f"Cybenetics {m.group(3).title()}" if m.group(2) else f"80 PLUS {(m.group(1) or '').title()}".strip()


NOT_SIZE = re.compile(r"(?:(?:pci[\s-]*e(?:xpress)?|gen)\s*(?:gen\s*)?[345]|(?:usb|pd|qc|iphone|m\.)\s*\d+)(?:\.\d+)?(?=\s*[/|–-])|(?<!\d)22(?:30|42|60|80|110)(?=\s*[/|–-])", re.I)


def sizes(text, unit, lead=lambda n: True):
    """Every size the text offers in `unit`. "1/20000mah" and "650/750W" are two sizes: speccheck reads the last one only, and the clip would
    promise the big one (yoobao-pd12). A number before the slash counts when `lead` says it can be a size: "PCIe 4.0 / 1TB" is one."""
    out = set()
    for m in re.finditer(rf"(?<![A-Za-z0-9_.,])((?:\d[\d,]*\s*(?:/|-|–|\|)\s*)*)(\d[\d,]*(?:\.\d+)?)\s*{unit}(?![A-Za-z0-9])", NOT_SIZE.sub(" ", text or ""), re.I):
        out |= {n for n in (float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", m.group(1))) if lead(n)} | {float(m.group(2).replace(",", ""))}
    return out


def sizes_mah(text):
    return sizes(text, "mah", lambda n: n >= 1000 or n in (1, 2, 3, 5, 10, 20, 30))        # 1/20000 and 10/20000 = ten thousand


def sizes_w(text):
    return sizes(text, "w(?:atts?)?", lambda n: n >= 200)


def sizes_gb(text):
    """Drive sizes in GB, 1 TB = 1000: "512GB/1TB" is two. "6Gb/s" is a speed."""
    end = r"(?!\s*(?:/\s*s|ps)(?![A-Za-z]))"
    return sizes(text, "gb" + end, lambda n: n >= 100) | {1000 * n for n in sizes(text, "tb(?!w)" + end, lambda n: n <= 30)}


def sizes_flash(text):
    """Sizes of a card or a stick in GB: they start far below a drive's."""
    return sizes(text, r"gb(?!\s*(?:/\s*s|ps)(?![A-Za-z]))", lambda n: n in (4, 8, 16, 32, 64)) | sizes_gb(text)


def sizes_hz(text):
    """Refresh rates. "50/60Hz" is the mains, "20Hz-20kHz" a loudspeaker."""
    return {n for n in sizes(re.sub(r"50\s*[/~–-]\s*60\s*hz", " ", text or "", flags=re.I), "hz", lambda n: n >= 50) if n >= 50}


def sizes_out(text):
    """Watts of a charger: "65/100W" and "65W (สูงสุด100W)" are two. The 2500W beside them is the wall socket of a desktop one (cuktech-ta1208)."""
    return {n for n in sizes(text, r"(?:w(?:atts?)?|วัตต์)", lambda n: n >= 15) if 10 <= n <= 500}


def sizes_nm(text):
    """Torque, "4580N.m" / "320 N.M" / "45Nm"."""
    return {n for n in sizes(text, r"(?:n\s*[.·-]?\s*m|นิวตัน\s*-?\s*เมตร)\.?", lambda n: n >= 5) if 0.5 <= n <= 10000}


def sizes_v(text):
    """Volts of a cordless tool ("48V", but also the "88V" some shops print). 220V is the wall charger's, a sleeve's 1000V is no supply."""
    return {n for n in sizes(text, r"(?:v(?:olts?)?|โวลต์|โวลท์)", lambda n: n >= 3) if 3 <= n < 200 and n not in (110, 120, 127)}


def sizes_pa(text):
    """Suction in Pa. The box of one machine prints 17kPa where its title has 17000Pa."""
    return {n for n in sizes(text, "pa", lambda n: n >= 1000) | {1000 * n for n in sizes(text, "kpa", lambda n: n >= 2)} if 1000 <= n <= 200000}


def sizes_power(text):
    """Watts of a machine, 20 W to 3 kW."""
    return {n for n in sizes(text, r"(?:w(?:atts?)?|วัตต์)", lambda n: n >= 20) if 20 <= n <= 3000}


def sizes_days(text):
    """Days a watch runs: only where the words speak of the battery or of use. A warranty, a sale and a delivery are days too."""
    out = set()
    for m in DAYS_RE.finditer(text or ""):
        k = 1 if m.group(1) else 2
        if not OTHER_DAYS.search(re.split(r"[\d|]", text[:m.start(k)])[-1]) and 1 <= int(m.group(k)) <= 60:       # «แบตอึด รับประกัน 30 วัน» is a warranty
            out.add(int(m.group(k)))
    return out


def sizes_atm(text):
    return {int(n) for n in ATM_RE.findall(text or "") if 1 <= int(n) <= 30}


RAMS, ROMS = {1, 2, 3, 4, 6, 8, 12, 16, 18, 24, 32, 48, 64, 96, 128}, {16, 32, 64, 128, 256, 512, 1000, 1024, 2000, 2048, 4000, 4096}
RAM_WORD, ROM_WORD = r"(?:แรม|(?<![A-Za-z])ram)", r"(?:(?<![A-Za-z])(?:ssd|rom|emmc|ufs|storage)(?![A-Za-z])|รอม|ความจุ)"
MORE_MEM = re.compile(r"(?:micro\s*sd|(?<![A-Za-z])(?:tf|sd)(?:\s*card)?(?![A-Za-z])|เม็?ม(?:โม)?|การ์ด(?!จอ)|เพิ่ม|อั[พป]|รองรับ|สูงสุด|up\s*to|upgrad\w*|expand\w*|แถม)[^|,\]]{0,24}?\d+\s*[gt]b", re.I)   # a card or an upgrade is not in the box
MEM_PAIR = re.compile(r"(?<![\w./-])(\d{1,2})\s*(?:gb?)?\s*[/+]\s*(\d{1,4})\s*(gb?|tb?)?(?![\w./])", re.I)          # "8/128GB", "16/256", "16GB+1TB"


def mem_pairs(text):
    out = set()
    for a, b, unit in MEM_PAIR.findall(MORE_MEM.sub(" ", text or "")):
        rom = int(b) * (1000 if unit.lower().startswith("t") else 1)
        if int(a) in RAMS and rom in ROMS and rom >= max(64, 4 * int(a)):                                         # "8/16GB", "64GB/128GB" = two sizes of one thing
            out.add((int(a), rom))
    return out


def sizes_ram(text):
    """Memory of a notebook or a console: beside the word, or the first of a pair. «RTX 4050 6GB» is the graphics card's."""
    t = MORE_MEM.sub(" ", text or "")
    near = [n for run in re.findall(RAM_WORD + r"\s*:?\s*(?:lp)?(?:ddr\w*\s*)?((?:\d{1,3}\s*(?:gb)?\s*/\s*)*\d{1,3})\s*gb", t, re.I) for n in map(int, re.findall(r"\d+", run)) if n in RAMS]
    near = near or [n for n in map(int, re.findall(r"(?<![\w./])(\d{1,3})\s*gb\s*(?:" + RAM_WORD + r"|(?:lp)?ddr[345])", t, re.I)) if n in RAMS]
    return {*near, *(a for a, _ in mem_pairs(text))}


def sizes_rom(text):
    """Storage in GB, 1 TB = 1000."""
    t = MORE_MEM.sub(" ", text or "")
    near = re.findall(ROM_WORD + r"(?:(?!แรม|ram|ddr)[^\d|]){0,12}(\d{1,4})\s*(gb|tb)", t, re.I) or re.findall(r"(?<![\w./])(\d{1,4})\s*(gb|tb)\s*" + ROM_WORD, t, re.I)
    near += [(n, "gb") for a, b in re.findall(r"(?<![\w./])(\d{2,3})\s*(?:gb)?\s*/\s*(\d{2,3})\s*gb", t, re.I) if 32 <= int(a) and int(b) < 4 * int(a) for n in (a, b)]     # "64GB/128GB"
    near = [int(n) * (1000 if u.lower() == "tb" else 1) for n, u in near]
    return {n for n in (*near, *(int(x) for x in sizes_gb(t) if x >= 100)) if n in ROMS} | {b for _, b in mem_pairs(text)}


def sizes_screen(text, lo, hi):
    """Inches of the thing's own screen. «Claw 8» and «AL14» are names, no inches."""
    return {float(x) for x in re.findall(r"(?<![\d.])(\d{1,2}(?:\.\d{1,2})?)\s*-?\s*(?:''|’’|[\"”″]|นิ้ว|inch|in(?![A-Za-z]))", text or "", re.I) if lo <= float(x) <= hi}


SCREENS = {"handheld": (2, 12), "notebook": (10, 18.5)}


def device_facts(scene, text):
    """Memory, storage and screen of a console / notebook, each only when the text prints one of it."""
    text = own_words(text)
    one = {"ram_gb": sizes_ram(text), "rom_gb": sizes_rom(text), "inch": sizes_screen(text, *SCREENS[scene]), "hz": {n for n in sizes_hz(text) if n <= 500},
           **({"mah": sizes_mah(text)} if scene == "handheld" else {})}
    return {k: whole(min(v)) if len(v) == 1 else None for k, v in one.items()}


def screen_text(facts):
    return " ".join([*([f"{facts['inch']} นิ้ว"] if facts.get("inch") else []), *([f"{facts['hz']}Hz"] if facts.get("hz") else [])])


def inches(text):
    return {float(x) for x in INCH_RE.findall(text or "") if 15 <= float(x) <= 65}


def sizes_fan(text):
    """Blade size of a fan: "16/18 นิ้ว" is two."""
    return {n for n in sizes(text, r"(?:นิ้ว|inch(?:es)?|''|[\"”″])", lambda n: n >= 6) if 6 <= n <= 36}


def port_counts(text, kind):
    """How many USB-C / USB-A ports a text names: "4 USB -C 2 USB-A", "2C1A", "USB-C x2", "USB-C 2 ช่อง", or the numbered sockets of a photo
    ("USB-C1 … USB-C4"). A bare number behind the name is the next port's: "USB-C 2 USB-A" has two USB-A. "3 พอร์ต USB-C USB-A" = all of them."""
    t = re.sub(r"(?<![A-Za-z])(?:usb|pd|qc|ufcs|iphone|gen)\s*\d+(?:\.\d+)?", " ", text or "", flags=re.I)
    name, unit = rf"(?:usb|type)[\s-]*{kind}", r"(?:ports?|พอร์ต|ช่อง)"
    after = rf"(?:usb|type)[\s-]*([ca])\s*(?:[x×*]\s*([1-6])(?!\d)|\s([1-6])\s*{unit})"
    hits = [a or b for x, a, b in re.findall(after, t, re.I) if x.lower() == kind]
    link = r"(?:x|×|\*|-)" if re.search(rf"(?:usb|type)[\s-]*{'a' if kind == 'c' else 'c'}(?![A-Za-z])", t, re.I) else rf"(?:x|×|\*|-|{unit})"
    hits += re.findall(rf"(?<![A-Za-z0-9.])([1-6])\s*{link}?\s*{name}(?![A-Za-z0-9])", re.sub(after, " ", t, flags=re.I), re.I)
    got = {int(n) for n in hits}
    if m := re.search(r"(?<![A-Za-z0-9.])([1-6])\s*C\s*\+?\s*([1-6])\s*A(?![A-Za-z0-9])", t):
        got.add(int(m.group("ca".index(kind) + 1)))
    nums = {int(x) for x in re.findall(rf"{name}([1-6])(?!\d)", t, re.I)}
    return got or ({max(nums)} if nums and len(nums) == max(nums) else set())


def port_count(text, kind):
    got = port_counts(text, kind)
    return got.pop() if len(got) == 1 else None


def size_text(gb):
    return f"{gb // 1000} TB" if gb >= 1000 and gb % 1000 == 0 else f"{gb} GB"


def whole(n):
    return int(n) if float(n).is_integer() else float(n)


def usb_ports(facts):
    return [(name, facts[k]) for name, k in (("USB-C", "usb_c"), ("USB-A", "usb_a")) if facts.get(k)]


def facts_from(scene, text):
    """What the title says outright. A listing with two sizes (10000 / 20000 mAh) names none: IU writes the one that is sold."""
    colour = next((c for pat, c in COLOURS if re.search(pat, NOT_COLOUR.sub(" ", text), re.I)), "")
    if scene == "chip":
        return {"model": cpu_of(text)}
    if scene == "psu":
        w = sizes_w(text) or {n for n in re.findall(r"(?<![\w.])(\d{3,4})(?![\w.])", text) if 300 <= int(n) <= 2000 and int(n) % 50 == 0}
        out = {"watts": int(float(min(w))) if len(w) == 1 else None, "eff": eff_of(text), "fan_mm": None, "colour": colour,
               "modular": next((v for pat, v in MODULAR if pat.search(text)), "")}
        fan = set(FAN_RE.findall(text))
        return {**out, "fan_mm": int(fan.pop()) if len(fan) == 1 else None}
    if scene == "ssd":
        gb, gen = sizes_gb(text), set(PCIE_RE.findall(text))
        return {"gb": int(min(gb)) if len(gb) == 1 else None, "pcie": f"{gen.pop()}.0" if len(gen) == 1 else "", "read_mbs": None}
    if scene == "monitor":
        hz, inch, panel = sizes_hz(text), inches(text), set(PANEL_RE.findall(text))
        return {"hz": int(min(hz)) if len(hz) == 1 else None, "inch": whole(min(inch)) if len(inch) == 1 else None, "panel": panel.pop() if len(panel) == 1 else ""}
    if scene == "charger":
        w = sizes_out(text)
        return {"out_w": int(min(w)) if len(w) == 1 else None, "gan": bool(GAN_RE.search(text)), "usb_c": port_count(text, "c"), "usb_a": port_count(text, "a"),
                "desk": bool(re.search(r"desktop|ตั้งโต๊ะ", text, re.I)), "colour": colour}
    if scene == "gpu":
        gb = sizes_vram(text)
        return {"model": gpu_of(text), "vram_gb": min(gb) if len(gb) == 1 else None, "mem": gddr_of(text),
                "fans": next((n for n, p in FANS_RE if p.search(text)), None), "colour": colour}
    if scene == "hdd":
        gb, usb = sizes_gb(text), set(USB_RE.findall(text))
        out = {"gb": int(min(gb)) if len(gb) == 1 else None, "usb": usb.pop() if len(usb) == 1 else "", "colour": colour}
        return {**out, "usb": "", "colour": "", "internal": True, "sata": bool(SATA_RE.search(text))} if bare_hdd(text.split("\n")[0]) else out
    if scene == "flash":
        gb, usb, speed = sizes_flash(text), set(USB_RE.findall(text)), sizes(text, r"mb\s*(?:/|p)\s*s")
        body = next((b for ln in text.splitlines() if (b := flash_of(ln)) is not None), None) or None
        return {"gb": int(min(gb)) if len(gb) == 1 else None, "body": body, "ssd": bool(SSD_RE.search(text)), "sata": body == "box" and bool(SATA_RE.search(text)),
                "usb": usb.pop() if len(usb) == 1 else "", "plugs": "ac" if body in (None, "stick") and DUAL_RE.search(text) else None, "read_mbs": int(min(speed)) if len(speed) == 1 else None, "colour": colour}
    if scene == "tool":
        nm, v = sizes_nm(text), sizes_v(text)
        return {"nm": whole(min(nm)) if len(nm) == 1 else None, "volt": whole(min(v)) if len(v) == 1 else None, "brushless": bool(BRUSHLESS.search(text)),
                "body": None, "tip": None, "colour": colour}
    if scene == "fan":
        inch = sizes_fan(text)
        return {"inch": whole(min(inch)) if len(inch) == 1 else None, "blades": blades_in(text), "colour": colour}
    if scene == "handfan":
        one = {"ms": sizes_ms(text), "levels": sizes_levels(text), "inch": sizes_screen(text, 2, 10)}
        return {"form": "jet" if re.search(r"(?<![A-Za-z])jet\s*fan|พัดลม\s*jet", text, re.I) else None, **{k: whole(min(n)) if len(n) == 1 else None for k, n in one.items()}, "colour": colour}
    if scene == "mainboard":
        ddr = sizes_ddr(text)
        return {"ddr": min(ddr) if len(ddr) == 1 else None, "slots": None, "colour": colour}
    if scene == "pcset":
        gpu, gb = set_card(text)
        return {"cpu": set_cpu(text), "gpu": gpu, "vram_gb": gb, "colour": colour}
    if scene == "turbine":
        one = {k: whole(min(n)) if len(n) == 1 else None for k, n in (("pa", sizes_pa(text)), ("watts", sizes_power(text)), ("volt", sizes_v(text)))}
        body = air_of(text) or None
        return {"body": body, **({"intake": None} if body == "dryer" else {}), **one, "cordless": cordless_of(text), "colour": colour}
    if scene == "watch":
        days, atm = sizes_days(text), sizes_atm(text)
        return {"shape": None, "days": days.pop() if len(days) == 1 else None, "atm": atm.pop() if len(atm) == 1 else None, "gps": bool(GPS_RE.search(text)),
                "colour": colour or ("brown" if BROWN.search(text) else ""), "frame": ""}
    if scene == "handheld":
        pc = bool(HAND_PC.search(text))
        return {"form": "wide" if HAND_WIDE.search(text) else "duo" if HAND_DUO.search(text) else None, "fan": True if pc else None, **device_facts(scene, text), "colour": colour}
    if scene == "notebook":
        return {**device_facts(scene, text), "colour": colour}
    mah = sizes_mah(text)
    return {"mah": int(float(min(mah))) if len(mah) == 1 else None, "ports": [], "wireless_w": None, "colour": colour}


def missing(scene, facts):
    if scene == "tool" and facts.get("volt"):
        return []
    if scene == "turbine":
        return [] if air_number(facts) else ["watts" if facts.get("body") in ("dryer", "blower") else "pa"]
    return [k for k in SCENES[scene]["need"] if not facts.get(k)]


def card_text(facts):
    return facts["gpu"] + (f" {facts['vram_gb']} GB" if facts.get("vram_gb") else "")


def air_text(facts):
    key = air_number(facts)
    return {"pa": "แรงดูดตามสเปกร้าน {:,} Pa", "watts": "กำลังไฟตามสเปกร้าน {}W", "volt": "แบตเตอรี่ตามสเปกร้าน {}V"}[key].format(facts[key])


def handfan_text(facts):
    """The one line its last step shows: wind speed, else the speed steps, else the size, else no number."""
    return next((t.format(facts[k]) for k, t in (("ms", "ความเร็วลมตามสเปกร้าน {} m/s"), ("levels", "ปรับแรงลมได้ {} ระดับ"), ("inch", "พัดลมขนาด {} นิ้ว")) if facts.get(k)), "เป่าลมออก ด้านหน้า")


def board_line(scene, facts, mode):
    if scene == "chip":
        c = CPUS[facts["model"]]
        what = f"เปิดฝา {c['name']} ดูข้างใน {c['cores']} คอร์ {c['threads']} เธรด"
        what += f" → แคชซ้อนเพิ่มอีกชั้น รวม {c['l3']} MB" if c["base_l3"] else f" → แคช L3 {c['l3']} MB"
    elif scene == "psu":
        what = f"เปิดฝาพาวเวอร์ซัพพลายดูข้างใน → จ่ายไฟ {facts['watts']}W" + (f" → {facts['eff']}" if facts.get("eff") else "")
    elif scene == "ssd":
        what = f"ลอกสติกเกอร์ SSD ดูข้างใน → ชิปเก็บข้อมูลติดไฟจนเต็ม {size_text(facts['gb'])}" + (f" → ส่งข้อมูลผ่าน PCIe {facts['pcie']}" if facts.get("pcie") else "")
    elif scene == "monitor":
        what = f"แยกชั้นจอดูข้างใน → ไฟส่องหลัง ผลึกเหลว{' ' + facts['panel'] if facts.get('panel') else ''} แผ่นสี RGB → ภาพขยับ {facts['hz']}Hz"
    elif scene == "charger":
        what = f"เปิดฝาหัวชาร์จดูข้างใน → จ่ายไฟ {facts['out_w']}W" + (" ด้วยชิป GaN" if facts.get("gan") else "")
        what += " → " + " + ".join(f"{n} {name}" for name, n in usb_ports(facts)) if usb_ports(facts) else ""
    elif scene == "gpu":
        what = f"ยกชุดพัดลม {facts['model']} ดูข้างใน → แรมการ์ดจอติดไฟจนครบ {facts['vram_gb']} GB{' ' + facts['mem'] if facts.get('mem') else ''} → พัดลมเป่าระบายความร้อน"
    elif scene == "hdd" and facts.get("internal"):
        what = f"เปิดฝา HDD ดูข้างใน → จานหมุน ข้อมูลเติมจนเต็ม {size_text(facts['gb'])} → หัวอ่านวิ่งหาข้อมูล ส่งออกทาง{'ช่อง SATA' if facts.get('sata') else 'ขั้วต่อ'}"
    elif scene == "flash":
        what = f"เปิดฝา {flash_name(facts)} ดูข้างใน → ชิปเก็บข้อมูลติดไฟจนเต็ม {size_text(facts['gb'])} → ส่งข้อมูลออกทาง{' ' if drive_link(facts).isascii() else ''}{drive_link(facts)}" \
            + (f" สูงสุด {facts['read_mbs']} MB/s ตามสเปกร้าน" if facts.get("read_mbs") else "")
    elif scene == "hdd":
        what = f"เปิดฝา External HDD ดูข้างใน → จานหมุน ข้อมูลเติมจนเต็ม {size_text(facts['gb'])} → หัวอ่านวิ่งหาข้อมูล ส่งออกทาง USB{' ' + facts['usb'] if facts.get('usb') else ''}"
    elif scene == "tool":
        volt, force = f" {facts['volt']}V " if facts.get("volt") else "", f" แรงบิด {facts['nm']:,} N.m ตามสเปกร้าน" if facts.get("nm") else "ถึงหัวจับ"
        what = f"เปิดฝาเครื่องดูข้างใน → ไฟ{volt}เข้ามอเตอร์ → ส่งแรงผ่านชุดเฟือง{force}"
    elif scene == "fan":
        what = f"เปิดฝาหลังพัดลมดูข้างใน → มอเตอร์หมุน{' ' + str(facts['blades']) + ' ' if facts.get('blades') else ''}ใบพัด → ลมพุ่งผ่านตะแกรง ขนาด {facts['inch']} นิ้ว"
    elif scene == "handfan":
        what = "เปิดฝาพัดลมพกพาดูข้างใน → มอเตอร์หมุนใบพัด → " + (handfan_text(facts) if facts.get("ms") or facts.get("levels") or facts.get("inch") else "ลมพุ่งออกด้านหน้า")
    elif scene == "mainboard":
        what = f"เปิดฝาซ็อกเก็ตเมนบอร์ด → แรมตัวอย่างเสียบลงช่อง DDR{facts['ddr']} → เส้นไฟวิ่งเชื่อมซีพียู แรม SSD การ์ดจอ"
    elif scene == "pcset":
        what = f"เปิดฝาข้างคอมดูข้างใน → ซีพียู {facts['cpu']} แรม{' การ์ดจอ ' + card_text(facts) if facts.get('gpu') else ''} ประกอบเข้าที่ทีละชิ้น → เปิดเครื่อง ลมไหลผ่านเคส"
    elif scene == "turbine":
        name = {"dryer": "ไดร์", "blower": "เครื่องเป่าลม", "carpet": "เครื่องซักพรม"}.get(facts.get("body"), "เครื่องดูดฝุ่น")
        way = {"ไดร์": "ลมวิ่งผ่านขดลวดความร้อน", "เครื่องเป่าลม": "ลมพุ่งออกปากเป่า", "เครื่องซักพรม": "น้ำสกปรกถูกดูดลงถังน้ำเสีย"}.get(name, "ฝุ่นตกในกล่องเก็บ ลมออกด้านหลัง")
        what = f"เปิดฝา{name}ดูข้างใน → มอเตอร์หมุนใบพัด → {way} {air_text(facts)}"
    elif scene == "watch":
        what = "พลิกนาฬิกา เปิดฝาหลังดูข้างใน → เซนเซอร์แสงกะพริบ → แบตเตอรี่เติมไฟ" + (f" ใช้งานนานสุด {facts['days']} วัน ตามสเปกร้าน" if facts.get("days") else "") \
            + (" รับสัญญาณ GPS" if facts.get("gps") else "") + " (ไม่โชว์ค่าวัดสุขภาพ)"
    elif scene in ("handheld", "notebook"):
        mem = [*([f"แรม {facts['ram_gb']} GB"] if facts.get("ram_gb") else []), *([f"ความจุ {size_text(facts['rom_gb'])}"] if facts.get("rom_gb") else [])]
        what = ("แยกหน้าเครื่องเกมดูข้างใน" if scene == "handheld" else "ยกแผงคีย์บอร์ดดูข้างใน") + " → ชิป แรม ที่เก็บข้อมูลติดไฟ" + (f" {' '.join(mem)} ตามสเปกร้าน" if mem else "")
        if scene == "notebook":
            what += " → พัดลมเป่าลมร้อนออก"
        else:
            what += " → แบตเตอรี่จ่ายไฟทั้งเครื่อง" + (f" {facts['mah']:,} mAh" if facts.get("mah") else "") + (" พัดลมเป่าลมร้อนออก" if facts.get("fan") else "")
    else:
        what = f"เปิดฝาพาวเวอร์แบงค์ดูข้างใน → ไฟเติมจนเต็ม {facts['mah']:,} mAh" + (" → ช่องจ่ายไฟ" if facts.get("ports") else "")
    how = "ทับภาพช่วงที่พูดเรื่องข้างใน ความยาวคลิปเท่าเดิม" if mode == "presenter" else "คลิปยาวขึ้นจากช็อตรวม ~6 วิ"
    return f"🧊 แทรก 3D 5-6 วิ: {what} (ภาพจำลอง 0 เครดิต, {how}) — {insertvoice.field(scene, facts)}"


BOARD_RE = re.compile(r"^\s*🧊(?!\s*❓)\s*(.+)$", re.M)         # the clip gets an insert: a promise deliver holds it to
_THING = r"(?:(?<![A-Za-z0-9])3\s*d(?![A-Za-z0-9])|🧊|ท่อนแทรก|อินเสิร์ต|\binsert\b)"
NO_WORD_RE = re.compile(rf"(?:ไม่(?:ต้อง|เอา|ใส่|ทำ|อยาก)|อย่า|ตัด|เอา|ข้าม|ลบ|งด|ทิ้ง)[^\n,/·+]{{0,16}}{_THING}[^\n]{{0,8}}(?:ออก|ทิ้ง)|(?:ไม่(?:ต้อง|เอา|ใส่|ทำ|อยาก)|อย่า|ตัด|ข้าม|ลบ|งด|ทิ้ง)[^\n,/·+]{{0,16}}{_THING}|"
                        rf"{_THING}\s*(?:ไม่ต้อง|ไม่เอา|เอาออก)", re.I)
YES_WORD_RE = re.compile(rf"(?:\+|ใส่|เพิ่ม|แทรก|ทำ|เอา|มี|รอ|ต้อง|ขอ|อยาก)[^\n]{{0,24}}{_THING}", re.I)


def his_word(texts):
    """Fix's texts, oldest first -> "no" / "yes" / None: his LAST word about the 3D insert. A question is neither."""
    import kit
    out = None
    for t in texts:
        if kit.QUESTION_RE.search(t):
            continue
        out = "no" if NO_WORD_RE.search(t) else "yes" if YES_WORD_RE.search(t) else out
    return out


ASK_RE = re.compile(r"^\s*🧊\s*❓", re.M)                        # it could get one, a number is missing: Fix decides, nothing is promised
ASKS = {"gb": (sizes_gb, "ความจุ", "GB / TB", 100), "mah": (sizes_mah, "ความจุ", "mAh", 1000), "watts": (sizes_w, "กำลังไฟ", "วัตต์", 200),
        "hz": (sizes_hz, "รีเฟรชเรต", "Hz", 50), "out_w": (sizes_out, "กำลังไฟ", "วัตต์", 10),
        "vram_gb": (sizes_vram, "แรมการ์ดจอ", "GB", 1), "nm": (sizes_nm, "แรงบิดหรือโวลต์", "N.m / V", 1),
        "inch": (sizes_fan, "ขนาดพัดลม", "นิ้ว", 6), "ddr": (sizes_ddr, "รุ่นแรม", "DDR", 3), "pa": (sizes_pa, "แรงดูดหรือกำลังไฟ", "Pa / W", 1000)}


def ask_line(lack, text):
    """What Fix reads when the scene fits and its number is not on the listing (Fix 2026-12-24 «ทำ 1,2»: he hears of it every time)."""
    find, what, name, least = ASKS[lack]
    if lack == "nm":                             # a tool: either number will do, two of one kind are the question
        find, name = (sizes_nm, "N.m") if len(sizes_nm(text)) > 1 else (sizes_v, "V") if len(sizes_v(text)) > 1 else (find, name)
    if lack == "watts" and air_of(text) is not None:
        find, least = sizes_power, 20
    if lack == "gb" and flash_of(text) is not None:
        find, least = sizes_flash, 4
    if lack == "pa":
        find, name = next(((g, n) for g, n in ((sizes_pa, "Pa"), (sizes_power, "W"), (sizes_v, "V")) if len(g(text)) > 1), (find, name))
        least = min(find(text), default=least)
    seen = sorted(find(text))
    if len(seen) > 1 and seen[0] >= least:
        many = " / ".join(f"{whole(n):,}" for n in seen) + f" {name}" if lack != "gb" else " / ".join(size_text(int(n)) for n in seen)
        if lack == "ddr":
            many = " / ".join(f"DDR{n}" for n in seen)
        # one screen / charger can print two numbers (AD653U: 65W, 100W at most), a power bank with two is two products
        why = f"ลิสติ้งมีหลายเลข ({many}) ให้โชว์เลขไหน" if lack in ("hz", "out_w", "nm", "pa") else f"ลิสติ้งมีหลายขนาด ({many}) คลิปนี้ขายรุ่นไหน"
    else:
        why = f"ลิสติ้งบอก{what} ({name}) ไม่ชัด รุ่นที่ขายเท่าไหร่"
    return f"🧊❓ ใส่ท่อน 3D ดูข้างในได้ (ภาพจำลอง 0 เครดิต) แต่{why}: ส่งเลขมา = ใส่ให้ · ไม่ส่ง = ทำคลิปแบบไม่มี 3D"


def named_size(lack, title, says):
    """The one number of a listing with several that this clip already names (product name, then the board Fix reads). gan-ai-charger-67w 12-26: the title
    has 67W and 45W, the job is called «หัวชาร์จ 67W …», and the clip lost its insert to a question nobody answered."""
    find = ASKS[lack][0] if lack in ASKS and lack != "nm" else None
    find = sizes_flash if lack == "gb" and flash_of(title) is not None else find
    listed = find(title) if find else set()
    for t in says:
        hit = find(t or "") & listed if len(listed) > 1 else set()
        if len(hit) == 1:
            return whole(hit.pop())
    return None


def offer(title, mode, text="", given=None, says=()):
    """The insert this product can carry, or None. `says` = the clip's own name and board, which settle a listing with two numbers. `ready` = every needed fact stands in the title, Fix's order text or `given`
    (offer --fact: read off a listing photo, or his answer)."""
    scene = scene_of(title)
    if not scene or mode not in ("presenter", "product", "hands"):
        return None
    facts = {**facts_from(scene, f"{title}\n{text}"), **(given or {})}
    lack = missing(scene, facts)
    if lack and (n := named_size(lack[0], title, says)) is not None:
        facts[lack[0]], lack = n, []
    return {"scene": scene, "facts": facts, "ready": not lack, "missing": lack,
            **({"ask_line": ask_line(lack[0], f"{title} {text}")} if lack else {"board_line": board_line(scene, facts, mode)})}


# ---------------------------------------------------------------- facts: on the listing, or not on screen
def claims(scene, facts):
    """[(what is shown, test(text) -> bool)] of every fact IU typed."""
    def spec(unit, v):
        return lambda t: speccheck._num(str(v)) in (speccheck.spec_tokens(t).get(unit) or set())
    out = []
    if scene == "psu":
        n = str(facts["watts"])
        out.append((f"{n}W", lambda t: spec("W", n)(t) or bool(PSU_RE.search(t) and re.search(rf"(?<![\w.]){n}(?![\w.])", t))))
        if facts.get("eff"):
            out.append((facts["eff"], lambda t: eff_of(t) == facts["eff"]))
        if facts.get("modular"):
            out.append((f"{facts['modular']} modular", lambda t: any(v == facts["modular"] and p.search(t) for p, v in MODULAR)))
        if facts.get("fan_mm"):
            out.append((f"พัดลม {facts['fan_mm']} มม.", lambda t: str(facts["fan_mm"]) in FAN_RE.findall(t)))
    if scene == "ssd":
        out.append((size_text(facts["gb"]), lambda t: facts["gb"] in sizes_gb(t)))
        if facts.get("pcie"):
            out.append((f"PCIe {facts['pcie']}", lambda t: facts["pcie"][0] in PCIE_RE.findall(t)))
        if facts.get("read_mbs"):
            out.append((f"{facts['read_mbs']} MB/s", lambda t: facts["read_mbs"] in sizes(t, r"mb\s*(?:/|p)\s*s")))
    if scene == "monitor":
        out.append((f"{facts['hz']}Hz", lambda t: facts["hz"] in sizes_hz(t)))
        if facts.get("inch"):
            out.append((f"{facts['inch']} นิ้ว", lambda t: float(facts["inch"]) in inches(t)))
        if facts.get("panel"):
            out.append((facts["panel"], lambda t: facts["panel"] in PANEL_RE.findall(t)))
    if scene == "charger":
        out.append((f"{facts['out_w']}W", lambda t: facts["out_w"] in sizes_out(t)))
        if facts.get("gan"):
            out.append(("GaN", lambda t: bool(GAN_RE.search(t))))
        for name, n in usb_ports(facts):
            out.append((f"{n} {name}", lambda t, k=name[-1].lower(), n=n: n in port_counts(t, k)))
    if scene == "gpu":                           # `fans` is counted on the product picture: no text prints it
        out.append((facts["model"], lambda t: facts["model"] in gpus_in(t)))
        out.append((f"แรมการ์ดจอ {facts['vram_gb']} GB", lambda t: facts["vram_gb"] in sizes_vram(t)))
        if facts.get("mem"):
            out.append((facts["mem"], lambda t: gddr_of(t) == facts["mem"]))
    if scene == "hdd":
        out.append((size_text(facts["gb"]), lambda t: facts["gb"] in sizes_gb(t)))
        if facts.get("usb"):
            out.append((f"USB {facts['usb']}", lambda t: facts["usb"] in USB_RE.findall(t)))
        if facts.get("internal"):
            out.append(("HDD แบบใส่ในเครื่อง", lambda t: any(map(bare_hdd, t.splitlines()))))
        if facts.get("sata"):
            out.append(("SATA", lambda t: bool(SATA_RE.search(t))))
    if scene == "flash":                         # `body`, `plugs` and `colour` are read off the product picture
        out.append((size_text(facts["gb"]), lambda t: facts["gb"] in sizes_flash(t)))
        for key, what, test in (("usb", f"USB {facts.get('usb')}", lambda t: facts["usb"] in USB_RE.findall(t)), ("sata", "SATA", SATA_RE.search), ("ssd", "SSD", SSD_RE.search),
                                ("read_mbs", f"{facts.get('read_mbs')} MB/s", lambda t: facts["read_mbs"] in sizes(t, r"mb\s*(?:/|p)\s*s"))):
            if facts.get(key):
                out.append((what, lambda t, f=test: bool(f(t))))
    if scene == "tool":                          # `body`, `tip` and `colour` are read off the product picture
        if facts.get("nm"):
            out.append((f"{facts['nm']} N.m", lambda t: facts["nm"] in sizes_nm(t)))
        if facts.get("volt"):
            out.append((f"{facts['volt']}V", lambda t: facts["volt"] in sizes_v(t)))
        if facts.get("brushless"):
            out.append(("มอเตอร์ไร้แปรงถ่าน", lambda t: bool(BRUSHLESS.search(t))))
    if scene == "fan":                           # `blades` and `colour` are read off the product picture
        out.append((f"{facts['inch']} นิ้ว", lambda t: facts["inch"] in sizes_fan(t)))
    if scene == "handfan":                       # `form` and `colour` are read off the product picture
        for key, what, find in (("ms", "{} m/s", sizes_ms), ("levels", "{} ระดับ", sizes_levels), ("inch", "{} นิ้ว", lambda t: sizes_screen(t, 2, 10))):
            if facts.get(key):
                out.append((what.format(facts[key]), lambda t, k=key, g=find: facts[k] in g(t)))
    if scene == "mainboard":                     # `slots` and `colour` are read off the product picture
        out.append((f"DDR{facts['ddr']}", lambda t: facts["ddr"] in sizes_ddr(t)))
    if scene == "pcset":                         # `colour` is the case on the product picture
        out.append((facts["cpu"], lambda t: facts["cpu"] in set_cpus(t)))
        if facts.get("gpu"):
            out.append((f"การ์ดจอ {facts['gpu']}", lambda t: facts["gpu"] in gpus_in(t) and not NO_VGA.search(t)))
        if facts.get("vram_gb"):
            out.append((f"การ์ดจอ {facts['vram_gb']} GB", lambda t: set_card(t)[1] == facts["vram_gb"]))
    if scene == "turbine":                       # `body`, `intake` and `colour` are read off the product picture
        for key, unit, find in (("pa", " Pa", sizes_pa), ("watts", "W", sizes_power), ("volt", "V", sizes_v)):
            if facts.get(key):
                out.append((f"{facts[key]}{unit}", lambda t, k=key, g=find: facts[k] in g(t)))
        if facts.get("cordless"):                # a battery is drawn
            out.append(("ไร้สาย", cordless_of))
    if scene == "watch":                         # `shape`, `colour` and `frame` are read off the product picture
        for key, what, find in (("days", "ใช้งาน {} วัน", sizes_days), ("atm", "กันน้ำ {} ATM", sizes_atm)):
            if facts.get(key):
                out.append((what.format(facts[key]), lambda t, k=key, g=find: facts[k] in g(t)))
        if facts.get("gps"):
            out.append(("GPS", lambda t: bool(GPS_RE.search(t))))
    if scene in SCREENS:                         # `form`, `fan` and `colour` are read off the product picture
        for key, what, find in (("ram_gb", "แรม {} GB", sizes_ram), ("rom_gb", "ความจุ {} GB", sizes_rom), ("inch", "จอ {} นิ้ว", lambda t: sizes_screen(t, *SCREENS[scene])),
                                ("hz", "{}Hz", sizes_hz), ("mah", "{} mAh", sizes_mah)):
            if facts.get(key):
                out.append((what.format(facts[key]), lambda t, k=key, g=find: facts[k] in g(own_words(t))))
    if scene == "powerbank":
        out.append((f"{facts['mah']} mAh", spec("MAH", facts["mah"])))
        for name, w in facts.get("ports") or []:
            pat = {"USB-C": r"usb[\s-]*c|type[\s-]*c", "USB-A": r"usb[\s-]*a\b|\busb\b", "Lightning": r"lightning|\bL\b"}[name]
            out.append((name, lambda t, p=pat: bool(re.search(p, t, re.I))))
            if w:
                out.append((f"{w}W", spec("W", w)))
        if facts.get("wireless_w"):
            out.append((f"ไร้สาย {facts['wireless_w']}W", spec("W", facts["wireless_w"])))
    return out


def shape_problem(scene, facts):
    known = {"chip": {"model"}, "psu": {"watts", "eff", "modular", "fan_mm", "colour"}, "powerbank": {"mah", "ports", "wireless_w", "colour"},
             "ssd": {"gb", "pcie", "read_mbs"}, "monitor": {"hz", "inch", "panel"},
             "charger": {"out_w", "gan", "usb_c", "usb_a", "desk", "colour"},
             "gpu": {"model", "vram_gb", "mem", "fans", "colour"}, "hdd": {"gb", "usb", "colour", "internal", "sata"},
             "flash": {"gb", "body", "ssd", "sata", "usb", "plugs", "read_mbs", "colour"},
             "tool": {"nm", "volt", "brushless", "body", "tip", "colour"}, "fan": {"inch", "blades", "colour"}, "handfan": {"form", "ms", "levels", "inch", "colour"},
             "mainboard": {"ddr", "slots", "colour"}, "pcset": {"cpu", "gpu", "vram_gb", "colour"},
             "turbine": {"body", "intake", *AIR_NUMBERS, "cordless", "colour"}, "watch": {"shape", "days", "atm", "gps", "colour", "frame"},
             "handheld": {"form", "fan", "ram_gb", "rom_gb", "inch", "hz", "mah", "colour"}, "notebook": {"ram_gb", "rom_gb", "inch", "hz", "colour"}}[scene]
    if odd := set(facts) - known:
        return f"facts {', '.join(sorted(odd))} are not read by the {scene} scene (it knows {', '.join(sorted(known))})"
    if lack := missing(scene, facts):
        return f"facts.{lack[0]} is missing: read it off a listing photo, or leave the insert out"
    if scene == "chip" and facts["model"] not in CPUS:
        return f"{facts['model']} is not in insert3d.py CPUS: no insert for it (its layout and cache are not known here)"
    if scene == "psu" and facts.get("modular") not in (None, "", "full", "semi"):
        return "facts.modular is \"full\", \"semi\" or \"\""
    if scene == "ssd" and (not isinstance(facts["gb"], int) or not 100 <= facts["gb"] <= 16000 or facts.get("pcie") not in (None, "", "3.0", "4.0", "5.0")
                           or facts.get("read_mbs") and not (isinstance(facts["read_mbs"], int) and 500 <= facts["read_mbs"] <= 16000)):
        return "facts: gb = a whole number (1 TB = 1000), pcie = \"3.0\" | \"4.0\" | \"5.0\", read_mbs = the read speed the listing prints (MB/s)"
    if scene == "monitor" and (not isinstance(facts["hz"], int) or not 50 <= facts["hz"] <= 1000 or facts.get("panel") not in (None, "", "IPS", "VA")
                               or facts.get("inch") and not (isinstance(facts["inch"], (int, float)) and 15 <= facts["inch"] <= 65)):
        return "facts: hz = a whole number, panel = \"IPS\" | \"VA\" (left out otherwise), inch = the screen size"
    if scene == "charger" and (not isinstance(facts["out_w"], int) or not 10 <= facts["out_w"] <= 500 or facts.get("gan") not in (None, True, False)
                               or any(type(facts.get(k) or 0) is not int or not 0 <= (facts.get(k) or 0) <= 6 for k in ("usb_c", "usb_a"))
                               or sum(n for _, n in usb_ports(facts)) > 6):
        return "facts: out_w = whole watts, gan = true | false, usb_c / usb_a = how many of each (6 in all at most)"
    if scene == "gpu":
        if gpu_of(facts.get("model") or "") != facts.get("model") or type(facts["vram_gb"]) is not int or facts["vram_gb"] not in VRAMS or not re.fullmatch(r"(?:GDDR\dX?)?", facts.get("mem") or ""):
            return "facts: model = \"RTX 5070 Ti\" (written like that), vram_gb = whole GB, mem = \"GDDR7\" | \"\""
        if type(facts.get("fans")) is not int or not 1 <= facts["fans"] <= 3:
            return "facts.fans is missing: count the big fans on ref1.jpg (1, 2 or 3), the card is drawn with that many"
    if scene == "hdd" and (type(facts["gb"]) is not int or not 100 <= facts["gb"] <= 30000 or not re.fullmatch(r"(?:3\.[0-2]|2\.0)?", facts.get("usb") or "")):
        return "facts: gb = a whole number (1 TB = 1000), usb = \"3.0\" | \"3.2\" as the listing prints it, or left out"
    if scene == "hdd" and (any(facts.get(k) not in (None, True, False) for k in ("internal", "sata")) or facts.get("internal") and facts.get("usb") or facts.get("sata") and not facts.get("internal")):
        return "facts: internal = true for a bare drive that goes into the machine (no usb), sata = true only when the listing says SATA"
    if scene == "flash":
        if type(facts["gb"]) is not int or not 4 <= facts["gb"] <= 16000 or not re.fullmatch(r"(?:3\.[0-2]|2\.0)?", facts.get("usb") or "") or any(facts.get(k) not in (None, True, False) for k in ("ssd", "sata")) \
                or facts.get("read_mbs") and not (type(facts["read_mbs"]) is int and 10 <= facts["read_mbs"] <= 4000):
            return "facts: gb = a whole number (1 TB = 1000), usb = \"3.2\" and read_mbs = the speed in MB/s as the listing prints them, ssd / sata = true only when it says so"
        if facts.get("body") not in FLASH_BODIES:
            return ("facts.body is missing: look at ref1.jpg. \"box\" (a flat 2.5\" drive) | \"stick\" (a USB stick) | \"microsd\" | \"sd\" (the big card with one cut corner). "
                    "None of them looks like it (a portable SSD in its own box) = leave the insert out and say so to Fix. colour = the shell on that picture")
        if facts["body"] == "stick" and facts.get("plugs") not in ("a", "c", "ac"):
            return "facts.plugs is missing: which USB plugs show on the listing photos? \"a\" (the wide one) | \"c\" (the small oval one) | \"ac\" (one at each end)"
        if facts["body"] != "stick" and (facts.get("plugs") or facts.get("usb")) or facts["body"] != "box" and facts.get("sata"):
            return "facts: usb and plugs belong to a stick, sata to a box"
    if scene == "tool":
        num = lambda v, a, b: v in (None, "") or type(v) in (int, float) and a <= v <= b
        if not num(facts.get("nm"), 0.5, 10000) or not num(facts.get("volt"), 3, 199) or facts.get("brushless") not in (None, True, False):
            return "facts: nm = the torque and volt = the battery voltage the listing prints (one of them is enough), brushless = true only when it says so"
        if facts.get("body") not in ("pistol", "straight", "ratchet") or facts.get("tip") not in ("chuck", "bit", "socket"):
            return ("facts.body / facts.tip are missing: look at ref1.jpg. body = \"pistol\" (grip at an angle) | \"straight\" (a stick) | \"ratchet\" (a stick with a "
                    "round head across it), tip = \"chuck\" (three jaws, a drill) | \"bit\" (hex holder) | \"socket\" (square drive, a wrench); colour = the body on that picture")
        if facts["body"] == "ratchet" and facts["tip"] != "socket":
            return "facts: a \"ratchet\" body carries a \"socket\""
    if scene == "fan":
        if type(facts["inch"]) not in (int, float) or not 6 <= facts["inch"] <= 36:
            return "facts: inch = the blade size the listing prints (6-36)"
        if type(facts.get("blades")) is not int or not 3 <= facts["blades"] <= 7:
            return "facts.blades is missing: count the blades on ref1.jpg (3-7), the fan is drawn with that many; colour = the body on that picture"
    if scene == "mainboard":
        if type(facts["ddr"]) is not int or facts["ddr"] not in (4, 5):
            return "facts: ddr = 4 | 5, the memory generation the listing prints"
        if type(facts.get("slots")) is not int or facts["slots"] not in (2, 4):
            return "facts.slots is missing: count the memory slots on ref1.jpg (2 or 4), the board is drawn with that many; colour = the heatsinks on that picture"
    if scene == "pcset":
        if set_cpu(facts["cpu"]) != facts["cpu"]:
            return "facts.cpu = \"Core i5-14400F\" | \"Core Ultra 5 225\" | \"Ryzen 5 5500GT\" (written like that)"
        if facts.get("gpu") and gpu_of(facts["gpu"]) != facts["gpu"] or facts.get("vram_gb") and (not facts.get("gpu") or type(facts["vram_gb"]) is not int or facts["vram_gb"] not in VRAMS):
            return "facts: gpu = \"RTX 5060 Ti\" (written like that; left out = the set has no card), vram_gb = whole GB of that card"
    if scene == "turbine":
        if any(facts.get(k) not in (None, "") and not (type(facts[k]) in (int, float) and a <= facts[k] <= b) for k, a, b in (("pa", 1000, 200000), ("watts", 20, 3000), ("volt", 3, 199))) \
                or facts.get("cordless") not in (None, True, False):
            return "facts: pa = suction (17kPa = 17000), watts, volt = the battery, as the listing prints them (one is enough), cordless = true | false"
        if facts.get("body") not in BODIES:
            return ("facts.body is missing: look at ref1.jpg. \"vacuum\" (hand-held, the mouth on the cup) | \"stick\" (a long tube) | \"dryer\" | \"blower\" (a barrel on a grip) | \"carpet\" "
                    "(a box with two water tanks and a hose). None of them looks like it = leave the insert out and say so to Fix. colour = the body on that picture")
        if facts["body"] == "dryer" and facts.get("intake") not in ("grip", "rear"):
            return "facts.intake is missing: where are the air holes on ref1.jpg? \"grip\" = round the foot of the handle, \"rear\" = the back of the barrel (the motor is drawn there). No photo shows them = leave the insert out"
        if facts["body"] != "dryer" and facts.get("intake"):
            return "facts.intake belongs to a dryer only"
    if scene == "handfan":
        if any(facts.get(k) and not (type(facts[k]) in (int, float) and a <= facts[k] <= b) for k, a, b in (("ms", 1, 60), ("levels", 2, 200), ("inch", 2, 10))):
            return "facts: ms = the wind speed in m/s, levels = how many speed steps, inch = its size, as the listing prints them (all may be left out)"
        if facts.get("form") not in FAN_FORMS:
            return ("facts.form is missing: look at ref1.jpg. \"jet\" (a barrel, longer than a plate, the air comes out of its end) | \"round\" (a flat round grille on a handle). "
                    "None of them looks like it (round the neck, a box without a grille) = leave the insert out and say so to Fix. colour = the body on that picture")
    if scene == "watch":
        if any(facts.get(k) and not (type(facts[k]) is int and 1 <= facts[k] <= b) for k, b in (("days", 60), ("atm", 30))) or facts.get("gps") not in (None, True, False):
            return "facts: days = the longest use the listing prints, atm = its water rating, gps = true only when it says GPS (all three may be left out)"
        if facts.get("shape") not in ("round", "square"):
            return "facts.shape is missing: look at ref1.jpg, \"round\" | \"square\" (the case); colour = the strap, frame = \"gold\" | \"silver\" | \"black\" | \"gray\" = the metal of the case on that picture"
        if facts.get("frame") not in (None, "", "gold", "silver", "black", "gray"):
            return "facts.frame = \"gold\" | \"silver\" | \"black\" | \"gray\""
    if scene in SCREENS:
        lo, hi = SCREENS[scene]
        whole_in = lambda k, ok: not facts.get(k) or type(facts[k]) is int and facts[k] in ok
        if not whole_in("ram_gb", RAMS) or not whole_in("rom_gb", ROMS) or not whole_in("hz", range(50, 501)) or not whole_in("mah", range(1000, 40001)) \
                or facts.get("inch") and not (type(facts["inch"]) in (int, float) and lo <= facts["inch"] <= hi):
            return f"facts: ram_gb, rom_gb = whole GB (1 TB = 1000), inch = its screen ({lo}-{hi}), hz" + (", mah = its battery" if scene == "handheld" else "") + ", as the listing prints them (all may be left out)"
    if scene == "handheld":
        if facts.get("form") not in HAND_FORMS:
            return ("facts.form is missing: look at ref1.jpg. \"wide\" (the screen between two grips) | \"tall\" (the screen above the buttons) | \"duo\" (it folds, one screen on each half). "
                    "None of them looks like it = leave the insert out and say so to Fix. colour = the body on that picture")
        if facts.get("fan") not in (None, True, False):
            return "facts.fan = true only when air slots or a fan show on a listing photo, else false"
    if scene == "powerbank":
        ports = facts.get("ports") or []
        if len(ports) > 3 or any(len(p) != 2 or p[0] not in ("USB-C", "USB-A", "Lightning") for p in ports):
            return "facts.ports = up to 3 of [\"USB-C\" | \"USB-A\" | \"Lightning\", watts or 0]"
    return None


def check_facts(scene, facts, texts, photos=(), read=None):
    """Refuse a typed fact that is in no text of the order; `read(photo)` = its OCR, asked only while something is open."""
    if why := shape_problem(scene, facts):
        raise Stop(why)
    todo = [(w, t) for w, t in claims(scene, facts) if not any(t(x) for x in texts)]
    seen = []
    for p in photos:
        if not todo:
            break
        txt = read(p)
        seen.append(os.path.basename(p))
        todo = [(w, t) for w, t in todo if not t(txt)]
    if todo:
        raise Stop(f"{', '.join(w for w, _ in todo)}: not in the title, Fix's order or the listing photos ({', '.join(seen) or 'none here'}). "
                   "Take it out of facts, or save the listing photo that prints it as img<N>.jpg in the workdir. "
                   "INSERT_FACTS_OK=1 only when Fix gave the number himself")


# ---------------------------------------------------------------- timing: the scene follows the voice
def step_times(steps, phrases):
    out = {}
    for name, at in steps.items():
        i, off = at if isinstance(at, (list, tuple)) and len(at) == 2 else (at, 0.0)
        if isinstance(at, str) or at is None:
            raise Stop(f"steps.{name} = {at!r}: give the number of the phrase it starts on (0-{len(phrases) - 1}) or [number, seconds], not words")
        if not isinstance(i, int) or not 0 <= i < len(phrases):
            raise Stop(f"steps.{name} = {at}: the voice has phrases 0-{len(phrases) - 1}")
        out[name] = (float(phrases[i][0]) + float(off), i)
    return out


def scene_steps(scene, facts):
    """The steps this product's scene has: only an X3D part has a slab to stack, a badge needs a rating, ports need ports."""
    c = CPUS.get(facts.get("model") or "", {})
    have = {"core": 1, "cache": 1, "stack": c.get("base_l3"), "power": 1, "badge": facts.get("eff"), "ports": facts.get("ports") or facts.get("wireless_w") or usb_ports(facts),
            "fill": 1, "read": scene == "flash" or facts.get("pcie") or facts.get("read_mbs"), "layers": 1, "refresh": 1, "memory": 1, "cool": 1, "store": 1, "seek": 1, "motor": 1, "drive": 1, "spin": 1, "blow": 1, "whirl": 1, "gust": 1, "seat": 1, "link": 1, "parts": 1, "boot": 1, "rotor": 1, "flow": 1, "sense": 1, "cell": 1, "logic": 1, "supply": 1, "vent": 1}
    return [s for s in SCENES[scene]["steps"] if have[s]]


def window(scene, facts, steps, phrases):
    """-> (t0, t1, beats) on the clock of `phrases` [(start, end)]; the insert opens before its first step and ends after its last
    phrase, so a cut never lands in a word."""
    want = scene_steps(scene, facts)
    optional = {"badge", "ports", "read", "cool", "seek", "link", "boot"} | (set() if facts.get("nm") else {"drive"})        # the torque counts up in `drive`
    got = [s for s in want if s in steps]
    if lack := [s for s in want if s not in steps and s not in optional]:
        raise Stop(f"steps.{lack[0]} is missing: the {scene} scene of this product has {', '.join(want)}")
    if odd := [s for s in steps if s != "open" and s not in want]:
        raise Stop(f"steps.{odd[0]}: this product has no such step (it has open, {', '.join(want)})")
    at = step_times(steps, phrases)
    first = at[got[0]][0]
    t0 = min(at["open"][0] - 0.25, first - OPEN_S) if "open" in at else first - OPEN_S
    last = max(i for _, i in at.values())
    t1 = phrases[last][1] + 0.35
    if last + 1 < len(phrases):
        t1 = min(t1, max(phrases[last][1] + 0.05, phrases[last + 1][0] - 0.05))
    order = [(s, at[s][0]) for s in got]
    for (a, x), (b, y) in zip(order, order[1:] + [("the end", t1)]):
        need = LAST_MIN if b == "the end" else STEP_MIN
        if y - x < need:
            raise Stop(f"step {a} gets {y - x:.1f} s before {b} (needs {need}): move a step ([phrase, seconds]) or give that phrase more words")
    return max(0.0, t0), t1, {s: x for s, x in order}


def check_secs(d):
    if not SECS[0] <= d <= SECS[1]:
        raise Stop(f"the insert would run {d:.1f} s (allowed {SECS[0]}-{SECS[1]}, aim 5-6): {'fewer or shorter' if d > SECS[1] else 'more'} "
                   "phrases over it (2 phrases, about 40-45 Thai characters in all)")


REST_MIN = 1.0           # s of still picture at the end worth a cut back to the shot


def lay_shots(durs, xf, after, t0, t1, end=None):
    """Where the insert goes between b-roll shots. -> {"cut": seconds kept of shot `after`, "start", "resume": the same shot goes on
    from here (one-shot clip) or None, "rest": (from, to) of shot `after` that closes the clip when the shots after the insert end before `end`, or None}.
    gigabyte-x870e 2026-12-31: 3.5 s of shot 1 were thrown away and the last frame stood still for 4 s. At the end and not right after the insert: there
    it would push shot 2 behind the line that is said over it.
    The footage before it ends at its seam: longer is trimmed, a little shorter opens it earlier."""
    if not 1 <= after <= len(durs):
        raise Stop(f"after_shot {after}: plan.json has {len(durs)} shot(s)")
    seam = sum(durs[:after]) - xf * after                 # the insert may start here at the latest
    cut = durs[after - 1]
    if seam < t0:
        if t0 - seam > 1.2:
            raise Stop(f"the shots before the insert end at {seam:.1f} s and its voice starts at {t0:.1f} s: shorten the gaps / phrases before it, "
                       "or start it one phrase earlier")
        t0 = seam
    else:
        cut -= seam - t0
    if cut < 1.2:
        raise Stop(f"shot {after} would keep {cut:.1f} s before the insert: put it after a later phrase, or take \"open\" out of steps (it is no phrase: the insert opens {OPEN_S:g} s before its first step by itself)")
    resume = None
    if after == len(durs):
        resume = cut
        if durs[-1] - cut < 1.2:
            raise Stop(f"nothing is left of shot {after} to close the clip after the insert ({durs[-1] - cut:.1f} s): the insert is never last. "
                       "Start it earlier")
    rest = None
    if resume is None and end is not None:
        short = end - (t1 + sum(durs[after:]) - xf * (len(durs) - after - 1))
        left = durs[after - 1] - cut
        if short >= REST_MIN and left >= 1.2:
            rest = (round(cut, 3), round(cut + min(left, short + xf), 3))
    return {"cut": round(cut, 3), "start": round(t0, 3), "resume": resume and round(resume, 3), "rest": rest}


def band_subs(ass_text, start, end):
    """A subtitle moved off the product in the shot before runs on over the cut and lands on the insert's title (ryzen-5500x3d test:
    «Ryzen 5 5500X3D» twice). It goes back to its band at the cut: two rows, the moved one and the plain one."""
    def sec(t):
        h, m, x = t.split(":")
        return int(h) * 3600 + int(m) * 60 + float(x)

    def ts(t):
        return f"{int(t // 3600)}:{int(t // 60) % 60:02d}:{t % 60:05.2f}"
    out = []
    for line in ass_text.splitlines():
        f = line.split(",", 9) if line.startswith("Dialogue: ") else []
        if len(f) < 10 or not any(int(x) for x in f[5:8]) or not (sec(f[1]) < end and start < sec(f[2])):
            out.append(line)
            continue
        plain = [*f[:5], "0", "0", "0", f[8], re.sub(r"^\{[^}]*\}", "", f[9])]
        if sec(f[1]) < start - 0.3:
            out.append(",".join([f[0], f[1], ts(start), *f[3:]]))
            plain[1] = ts(start)
        if sec(f[2]) - sec(plain[1]) >= 0.2:
            out.append(",".join(plain))
    return "\n".join(out) + "\n"


def texts_of(scene, facts):
    """Everything the scene writes on screen (report.json, for the number and link gates of deliver)."""
    if scene == "chip":
        c = CPUS[facts["model"]]
        out = [c["name"], f"{c['cores']} คอร์ {c['threads']} เธรด", f"แคช L3 รวม {c['l3']} MB"]
        return out + ([f"แคชเดิม {c['base_l3']} MB", f"3D V-Cache +{c['l3'] - c['base_l3']} MB"] if c["base_l3"] else [])
    if scene == "psu":
        return [f"จ่ายไฟรวม {facts['watts']}W"] + ([facts["eff"]] if facts.get("eff") else []) + \
            ([f"พัดลม {facts['fan_mm']} มม."] if facts.get("fan_mm") else []) + \
            ({"full": ["ถอดสายได้ทุกเส้น"], "semi": ["ถอดสายได้บางเส้น"]}.get(facts.get("modular"), []))
    if scene == "ssd":
        return [f"ความจุ {size_text(facts['gb'])}"] + ([f"PCIe {facts['pcie']}"] if facts.get("pcie") else []) + \
            ([f"อ่านข้อมูลสูงสุด {facts['read_mbs']:,} MB/s"] if facts.get("read_mbs") else [])
    if scene == "monitor":
        return [*([f"จอ {facts['inch']}\""] if facts.get("inch") else []), "ไฟส่องหลัง", f"ผลึกเหลว {facts.get('panel') or ''}".strip(), "แผ่นสี RGB",
                f"รีเฟรชเรตสูงสุด {facts['hz']}Hz", f"ภาพเปลี่ยนได้ {facts['hz']} ครั้งต่อวินาที"]
    if scene == "charger":
        return [f"กำลังไฟ {facts['out_w']}W", *(["ชิป GaN"] if facts.get("gan") else []), *(f"{name} {n} ช่อง" for name, n in usb_ports(facts))]
    if scene == "gpu":
        return [facts["model"], f"แรมการ์ดจอ {facts['vram_gb']} GB", *([facts["mem"]] if facts.get("mem") else []), *([f"ระบายความร้อน {facts['fans']} พัดลม"] if facts.get("fans") else [])]
    if scene == "hdd" and facts.get("internal"):
        return ["HDD", f"ความจุ {size_text(facts['gb'])}", f"ส่งข้อมูลผ่าน {drive_link(facts)}"]
    if scene == "flash":
        return [flash_name(facts), f"ความจุ {size_text(facts['gb'])}", f"ความเร็วสูงสุดตามสเปกร้าน {facts['read_mbs']:,} MB/s" if facts.get("read_mbs") else f"ส่งข้อมูลผ่าน {drive_link(facts)}"]
    if scene == "hdd":
        return ["External HDD", f"ความจุ {size_text(facts['gb'])}", f"ส่งข้อมูลผ่าน USB {facts.get('usb') or ''}".strip()]
    if scene == "tool":
        return [{"chuck": "สว่านไฟฟ้า", "bit": "ไขควงไฟฟ้า", "socket": "ประแจไฟฟ้า"}[facts["tip"]], "มอเตอร์ไร้แปรงถ่าน" if facts.get("brushless") else "มอเตอร์",
                *([f"แรงดันไฟ{'ตามสเปกร้าน' if facts['volt'] > 60 else ''} {facts['volt']}V"] if facts.get("volt") else []), *([f"แรงบิดตามสเปกร้าน {facts['nm']:,} N.m"] if facts.get("nm") else []), "ชุดเฟือง"]
    if scene == "fan":
        return ["พัดลม", f"มอเตอร์หมุน {facts['blades']} ใบพัด", f"พัดลมขนาด {facts['inch']} นิ้ว", "ลมพุ่งผ่านตะแกรง"]
    if scene == "handfan":
        return ["พัดลมพกพา", "มอเตอร์หมุน ใบพัด", handfan_text(facts), *(["ลมเข้า"] if facts.get("form") == "jet" else []), "ลมออก"]
    if scene == "mainboard":
        return ["เมนบอร์ด", f"รองรับแรม DDR{facts['ddr']}", *([f"ช่องแรม {facts['slots']} ช่อง"] if facts.get("slots") else []), "ช่องซีพียู", "ช่องการ์ดจอ", "SSD M.2", "เชื่อมทุกชิ้น"]
    if scene == "pcset":
        return ["คอมประกอบ", f"ซีพียู {facts['cpu']}", "แรม", *([f"การ์ดจอ {card_text(facts)}"] if facts.get("gpu") else []), "เปิดเครื่อง", "ลมไหลผ่านเคส"]
    if scene == "turbine":
        name = {"dryer": "ไดร์เป่าผม", "blower": "เครื่องเป่าลม", "carpet": "เครื่องซักพรม"}.get(facts["body"], "เครื่องดูดฝุ่น")
        tags = {"dryer": ["ขดลวดความร้อน", "ลมเข้า", "ลมออก"], "carpet": ["ถังน้ำดี", "ถังน้ำเสีย"],
                "blower": ["ลมเข้า", "ลมออก", *([f"แบตเตอรี่ {facts['volt']}V"] if facts.get("volt") and facts.get("watts") and facts.get("cordless") else [])]}.get(facts["body"], ["ฝุ่นตกในกล่องเก็บ", "ลมออก"])
        return [name, "มอเตอร์หมุนใบพัด", air_text(facts), *tags]
    if scene == "watch":
        return ["สมาร์ทวอทช์", "เซนเซอร์แสง ใต้ตัวเรือน", "ไฟเซนเซอร์", "ตัวรับแสง", f"ใช้งานนานสุดตามสเปกร้าน {facts['days']} วัน" if facts.get("days") else "จ่ายไฟทุกส่วน แบตเตอรี่",
                *([f"กันน้ำ {facts['atm']} ATM ตามสเปกร้าน"] if facts.get("atm") else [] if facts.get("days") else ["แผงวงจร"]), *(["รับสัญญาณ GPS"] if facts.get("gps") else [])]
    if scene in SCREENS:
        top = ["เครื่องเกมพกพา" if scene == "handheld" else "โน้ตบุ๊ก", *([f"จอ {screen_text(facts)}"] if screen_text(facts) else []), "ชิปประมวลผล",
               f"แรม {facts['ram_gb']} GB" if facts.get("ram_gb") else "แรม", f"ที่เก็บข้อมูล {size_text(facts['rom_gb'])}" if facts.get("rom_gb") else "ที่เก็บข้อมูล"]
        if scene == "notebook":
            return [*top, "ระบายความร้อน", "ท่อนำความร้อน", "พัดลม", "แบตเตอรี่"]
        return [*top, f"ความจุแบตเตอรี่ {facts['mah']:,} mAh" if facts.get("mah") else "แบตเตอรี่ จ่ายไฟทั้งเครื่อง", *(["พัดลม", "ลมร้อนออก"] if facts.get("fan") else [])]
    return [f"ความจุ {facts['mah']:,} mAh"] + [f"{n} {w}W" if w else n for n, w in facts.get("ports") or []] + \
        ([f"ไร้สาย {facts['wireless_w']}W"] if facts.get("wireless_w") else [])


def scene_spec(scene, facts, beats, t0, dur, fps):
    f = dict(CPUS[facts["model"]]) if scene == "chip" else {"ports": [], **facts}
    if scene == "flash" or facts.get("internal"):                             # one wording for the scene and for texts_of
        f |= {"link": drive_link(facts), **({"name": flash_name(facts)} if scene == "flash" else {})}
    return {"template": scene, "theme": THEME.get(f["model"].split()[0] if scene == "gpu" else "AMD" if scene == "pcset" and f["cpu"].startswith("Ryzen") else f.get("brand") or scene), "fps": fps, "dur": round(dur, 4),
            "beats": {k: round(v - t0, 3) for k, v in beats.items()}, "facts": f}


# ---------------------------------------------------------------- render
def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, **kw)      # ffmpeg takes a "q" on stdin as quit
    if r.returncode:
        raise Stop(f"{os.path.basename(cmd[0])} failed ({r.returncode}): {r.stderr.strip()[-400:]}")
    return r.stdout


def ffdur(p):
    return float(sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0", p]).strip())


def chrome():
    if p := os.environ.get("INSERT3D_CHROME"):
        return p
    for pat in CHROMES:
        if hit := sorted(glob.glob(pat)):
            return hit[-1]
    raise Stop("no Chrome in this container (looked in /opt/hermes/.playwright and /opt/data/tools): build the clip without the insert and tell Fix")


def frames_of(spec):
    return round(spec["dur"] * spec["fps"])


def digest(spec):
    h = hashlib.sha256(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode())
    for f in sorted(os.listdir(ASSETS)):
        with open(os.path.join(ASSETS, f), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:16]


def start(d, spec):
    """New spec = new frames; the same spec goes on where a killed run stopped."""
    os.makedirs(d, exist_ok=True)
    key, mark = digest(spec), os.path.join(d, "key")
    old = open(mark).read() if os.path.exists(mark) else ""
    if old != key:
        if running(d):
            raise Stop("an older version of this insert is still rendering: wait for it (rerun in 2 minutes), then make again")
        shutil.rmtree(os.path.join(d, "frames"), ignore_errors=True)
        for f in ("insert3d.mp4", "error"):
            if os.path.exists(os.path.join(d, f)):
                os.remove(os.path.join(d, f))
        with open(os.path.join(d, "spec.json"), "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=1)
        with open(mark, "w") as f:
            f.write(key)


def running(d):
    try:
        with open(os.path.join(d, "lock"), "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return False
    except BlockingIOError:
        return True


def worker(d):
    """Detached: one at a time per insert, behind the container's one-heavy-job lock."""
    lock = open(os.path.join(d, "lock"), "a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    import heavylock
    heavylock.acquire("insert3d", wait_s=1500)
    err = os.path.join(d, "error")
    try:
        os.nice(10)
        with open(os.path.join(d, "spec.json"), encoding="utf-8") as f:
            spec = json.load(f)
        r = subprocess.run(["node", os.path.join(HERE, "insert3d_render.mjs"), chrome(), ASSETS, os.path.join(GP, "fonts"),
                            os.path.join(d, "spec.json"), os.path.join(d, "frames")], capture_output=True, text=True, timeout=1500)
        if r.returncode:
            raise Stop(r.stderr.strip()[-600:] or f"renderer ended with {r.returncode}")
        mux(d, spec)
    except (Stop, OSError, subprocess.SubprocessError) as e:
        with open(err, "w", encoding="utf-8") as f:
            f.write(str(e))


def mux(d, spec):
    tmp = os.path.join(d, "tmp.mp4")          # jpeg = full-range bt601, the clip = tv-range bt709
    sh(["ffmpeg", "-y", "-v", "error", "-framerate", str(spec["fps"]), "-i", os.path.join(d, "frames", "f%05d.jpg"), "-vf",
        "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p,"
        "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv", "-c:v", "libx264", "-preset", "fast", "-crf", "13", "-threads", "3", tmp])
    beats, dur = spec["beats"], spec["dur"]
    hit = beats["stack"] + 0.5 if "stack" in beats else next((beats[b] for b in ("cache", "power", "fill", "refresh", "memory", "store", "blow", "gust", "seat", "parts", "flow", "cell", "supply", "vent", *(("drive", "motor") if spec["facts"].get("nm") else ("motor",))) if b in beats), 1.0)
    fx = os.path.join(GP, "assets", "sfx")
    sh(["ffmpeg", "-y", "-v", "error", "-i", os.path.join(fx, "whoosh.wav"), "-i", os.path.join(fx, "impact.wav"), "-filter_complex",
        f"[0:a]aformat=channel_layouts=stereo,volume=0.5,adelay=150:all=1[a];[1:a]aformat=channel_layouts=stereo,volume=0.55,adelay={int(hit * 1000)}:all=1[b];"
        f"[a][b]amix=inputs=2:normalize=0,apad=whole_dur={dur},atrim=0:{dur}[o]", "-map", "[o]", "-ar", "48000", os.path.join(d, "insert3d.wav")])
    pts = sorted({0.3, *(min(dur - 0.1, b + 0.6) for b in beats.values()), dur - 0.15})
    pick = "+".join(f"eq(n,{min(frames_of(spec) - 1, int(p * spec['fps']))})" for p in pts)
    sh(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-vf", f"select='{pick}',scale=360:-2,tile={len(pts)}x1", "-frames:v", "1", "-fps_mode", "vfr",
        os.path.join(d, "sheet.jpg")])
    os.replace(tmp, os.path.join(d, "insert3d.mp4"))


def render(d, spec, wait_s):
    """-> {"state": "done" | "rendering" | "failed", ...}; at most `wait_s` seconds, the terminal kills a call at 180."""
    start(d, spec)
    out, err, n = os.path.join(d, "insert3d.mp4"), os.path.join(d, "error"), frames_of(spec)
    if os.path.exists(err):                      # an explicit rerun tries again
        os.remove(err)
    if not os.path.exists(out) and not running(d):
        with open(os.path.join(d, "worker.log"), "a") as lf:
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "_worker", d], stdout=lf, stderr=lf, stdin=subprocess.DEVNULL,
                             start_new_session=True)
        time.sleep(1.5)
    end = time.time() + wait_s
    while time.time() < end and not os.path.exists(out) and not os.path.exists(err) and running(d):
        time.sleep(2)
    if os.path.exists(out):
        return {"state": "done", "file": out}
    if os.path.exists(err):
        with open(err, encoding="utf-8") as f:
            return {"state": "failed", "why": f.read().strip()}
    done = len(glob.glob(os.path.join(d, "frames", "f*.jpg")))
    if not running(d):
        return {"state": "failed", "why": f"the renderer stopped at frame {done}/{n} without a message (killed?): run make again, it goes on from there"}
    return {"state": "rendering", "frames": f"{done}/{n}", "left_s": round((n - done) * 1.4 + 20)}


# ---------------------------------------------------------------- the ring that opens the insert (ring.py)
SUB_WAIT = 0.2                       # by then the ring is over the subtitle band: a moved subtitle goes back to it now, not on the product
W, H = ring.W, ring.H
RING_MID = (360, 600)                # no product found: the middle of the safe box


def ring_point(video, t, ref, d):
    """-> ((x, y), note): the middle of the product at second t of `video`, cached: the locator may be a vision call."""
    path, key = os.path.join(d, "ring_at.json"), f"{os.path.basename(video)}:{os.path.getsize(video)}:{t:.2f}"
    seen = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            seen = json.load(f)
    if key not in seen:
        import post_presenter
        box, why = post_presenter.product_boxes(video, ref, [t]) if ref and os.path.exists(ref) else (None, "no ref photo")
        seen = {key: box and box[0]}
        if box is None:
            return RING_MID, f"product not located ({why})"      # not cached: the next make tries again
        with open(path, "w", encoding="utf-8") as f:
            json.dump(seen, f)
    if not (b := seen[key]):
        return RING_MID, "product not located"
    return (round(min(W - 120, max(120, (b[0] + b[2]) / 2))), round(min(1000, max(200, (b[1] + b[3]) / 2)))), ""


def ring_in(d, spec, video, t, at, lead):
    """insert3d_ring.mp4 = the insert, its first frames opened as a ring over the footage it interrupts (`video` from second t on).
    Same length, same frame count: nothing in the builders' timing moves. `lead` = seconds of plain footage first (the dissolve)."""
    fps, src, out = spec["fps"], os.path.join(d, "insert3d.mp4"), os.path.join(d, "insert3d_ring.mp4")
    hold, n = int(lead * fps), round(ring.SECS * fps)
    frames = ring.masks(at, n)
    frames = [frames[0]] * hold + frames
    m, tmp = len(frames), os.path.join(d, "tmp_ring.mp4")
    sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{max(0.0, min(t, ffdur(video) - 0.1)):.3f}", "-i", video, "-i", src,
        *ring.mask_files(d, frames, fps), "-filter_complex",
        f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={fps},format=yuv420p,"
        f"tpad=stop_mode=clone:stop_duration=2,trim=end_frame={m},setpts=N/{fps}/TB[foot];"
        f"[1:v]setsar=1,split[i0][i1];[i0]trim=end_frame={m},setpts=N/{fps}/TB[head];[i1]trim=start_frame={m},setpts=N/{fps}/TB[rest];"
        + ring.graph("foot", "head", "2:v", "3:v", "b", m, fps) + ";[b][rest]concat=n=2:v=1:a=0,"
        "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[v]",
        "-map", "[v]", "-r", str(fps), "-c:v", "libx264", "-preset", "fast", "-crf", "13", "-threads", "3", tmp], timeout=60)
    got = ring.frames_in(tmp)
    if got != frames_of(spec):
        raise Stop(f"the ring came out {got} frames, the insert has {frames_of(spec)}")
    ring.sheet(tmp, hold, n, os.path.join(d, "ring.jpg"))
    os.replace(tmp, out)
    return out


# ---------------------------------------------------------------- make
def cut_file(src, dst, a, b):
    sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-i", src, *(["-t", f"{b - a:.3f}"] if b else []), "-c:v", "libx264", "-preset", "fast",
        "-crf", "13", "-threads", "3", "-c:a", "aac", "-b:a", "256k", dst])


def job_of(wd):
    """The job this folder belongs to: its workdir, or a folder in it (🧑 plans sit in <workdir>/post)."""
    import clipjob
    for name in (os.path.basename(wd), os.path.basename(os.path.dirname(wd))):
        try:
            return clipjob.load(name)
        except (clipjob.Refused, OSError, ValueError):
            continue
    return None


def sources(j, wd):
    """(texts, photos): the title, Fix's messages with this job's link or name, his photos, the ref. Never every message since the
    job began: another order's «USB-C» passed for a power bank whose listing does not say it (orsen-e29 test)."""
    import clipjob
    # the listing title first, like `offer`: IU shortens the name on the job («คอม … i5-12400F» = a bare CPU: comset-mkt-0388 12-28 got the chip scene)
    texts = [clipjob.order_title(j), j.get("product") or ""] if j else []
    if j:
        key = clipjob.link_key(j.get("link"))
        texts += [t for t in clipjob.fix_texts(clipjob.job_start(j) - 2 * 86400) if (key and key in t) or clipjob.names_job(t, j)]
    dirs = [wd, *([os.path.dirname(wd)] if j and os.path.basename(wd) != j.get("job") else [])]
    photos = [os.path.join(d, f) for d in dirs for f in sorted(os.listdir(d)) if re.match(r"(?:img|off|ref|listing)\d*\.(?:jpe?g|png|webp)$", f, re.I)]
    return texts, photos


def ocr_cached(wd):
    import clipjob
    path = os.path.join(wd, "insert3d", "ocr.json")

    def read(p):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        seen = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
        key = f"{os.path.basename(p)}:{os.path.getsize(p)}"
        if key not in seen:
            _, out, _ = clipjob.run([*clipjob.SPEC_CMD, "ocr", p])
            try:
                seen[key] = json.loads(out.strip().splitlines()[-1])["text"]
            except (ValueError, IndexError, KeyError):
                return ""
            with open(path, "w", encoding="utf-8") as f:
                json.dump(seen, f, ensure_ascii=False, indent=1)
        return seen[key]
    return read


def make(plan_path, ins_path, wait_s=150):
    began = time.time()
    base = os.path.dirname(os.path.abspath(plan_path))
    with open(plan_path, encoding="utf-8") as f:
        plan = json.load(f)
    with open(ins_path, encoding="utf-8") as f:
        ins = json.load(f)
    if odd := set(ins) - {"scene_name", "after_shot", "scene", "steps", "facts", "ring_at"}:
        raise Stop(f"insert.json: {', '.join(sorted(odd))} is not read (after_shot | scene, steps, facts, ring_at)")
    at = ins.get("ring_at")
    if at not in (None, False) and not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) for v in at)
                                        and 0 <= at[0] <= W and 0 <= at[1] <= H):
        raise Stop("insert.json ring_at = [x, y] on the 720x1280 frame, false (a plain cut), or leave it out (the middle of the product)")
    if "insert3d" in plan:
        raise Stop(f"{plan_path} is the plan make wrote: give it the plan.json without the insert")
    j = job_of(base)
    texts, photos = sources(j, base)
    kind = ins.get("scene_name") or next((s for t in texts if (s := scene_of(t))), None)
    if kind not in SCENES:
        raise Stop(f"no 3D scene fits this product ({FITS})")
    facts = {k: v for k, v in {**facts_from(kind, "\n".join(texts[:2])), **(ins.get("facts") or {})}.items() if v not in (None, "", [])}
    if not os.environ.get("INSERT_FACTS_OK"):
        check_facts(kind, facts, texts, photos, ocr_cached(base))
    elif why := shape_problem(kind, facts):
        raise Stop(why)
    if j:
        import clipjob
        if hit := speccheck.hits(" ".join(texts_of(kind, facts)), clipjob.spec_banned(j)):
            raise Stop(f"{', '.join(hit)}: {clipjob.spec_why(j)}")
    d = os.path.join(base, "insert3d")
    os.makedirs(d, exist_ok=True)
    P = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    steps = ins.get("steps") or {}
    presenter = "scenes" in plan
    if presenter:
        k = int(ins.get("scene") or 0)
        if not 1 <= k <= len(plan["scenes"]):
            raise Stop(f"insert.json needs \"scene\": 1-{len(plan['scenes'])} (whose voice it plays over)")
        try:
            with open(os.path.join(base, "report.json"), encoding="utf-8") as f:
                sc = json.load(f)["scenes"][k - 1]
        except (OSError, ValueError, KeyError, IndexError):
            raise Stop("run post_presenter.py on plan.json first: its report.json has the times she says each phrase") from None
        if sc.get("silent"):
            raise Stop(f"scene {k} has no voice: the insert goes over the scene where she talks about the inside")
        t0, t1, beats = window(kind, facts, steps, [(p["t0"], p["t1"]) for p in sc["phrases"]])
        lo, hi = (EDGE_S if k == 1 else 0.3), sc["dur_s"] - (EDGE_S if k == len(plan["scenes"]) else 0.3)
        t0, fps = math.ceil(max(t0, lo) * 24) / 24, 24            # on her frame grid: the footage under the ring does not stutter
        first = min(beats.values())
        if first - t0 < 0.6 or t1 > hi:
            raise Stop(f"scene {k}: her face opens and closes the clip, so the insert fits {lo:.1f}-{hi:.1f} s of it and this one wants "
                       f"{first - OPEN_S:.1f}-{t1:.1f} s: move the steps to phrases nearer the middle")
        under, lead = (P(sc.get("video") or plan["scenes"][k - 1]["video"]), (sc.get("trim_s") or 0) + t0 - 0.01), 0.0
    else:
        tl_path = os.path.join(base, "subs.timeline.json")
        if not (plan.get("from_take") or plan.get("vo_mp3")) or not os.path.exists(tl_path):
            raise Stop("the voice comes first: run gen_vo_natural.py (--take-out vo_take.wav --out-ass subs.ass) with the insert's phrases in vo_plan.json, "
                       "and put \"from_take\": \"vo_take.wav\" in plan.json: the scene is timed to that take")
        with open(tl_path, encoding="utf-8") as f:
            tl = json.load(f)
        t0, t1, beats = window(kind, facts, steps, [(p["start"], p["end"]) for p in tl])
        import product_build
        xf, why = product_build.seam(plan, product_build.job_recipe(base))
        if why:
            raise Stop(why)
        shots, fps = [P(s) for s in plan["shots"]], 30
        lay = lay_shots([ffdur(s) for s in shots], xf, int(ins.get("after_shot") or 0), t0, t1,
                        tl[-1]["end"] + float(plan.get("tail", product_build.TAIL_S)))
        t0 = lay["start"]
        t1 += xf
        under, lead = (shots[int(ins["after_shot"]) - 1], lay["cut"] - xf), xf      # the insert starts xf before the shot's cut
    check_secs(t1 - t0)
    dur = round((t1 - t0) * fps) / fps
    spec = scene_spec(kind, facts, beats, t0, dur, fps)
    note = ""
    if at is None:                                   # before the render: the terminal kills a call at 180 s
        at, note = ring_point(*under, P(plan["product"]) if plan.get("product") else next((p for x in (base, os.path.dirname(base)) if os.path.exists(p := os.path.join(x, "ref1.jpg"))), None), d)
    got = render(d, spec, max(5, wait_s - (time.time() - began)))
    if got["state"] != "done":
        return {**got, "next": ("rerun the same make command (the render goes on by itself; other heavy jobs wait for it)" if got["state"] == "rendering" else
                                "read `why`; the second failure = build plan.json without the insert's phrases, tell Fix the insert was left out")}
    ringed = False
    if at:
        try:
            got["file"], ringed = ring_in(d, spec, *under, at, lead), True
        except (Stop, ring.Stop, OSError, ValueError, subprocess.SubprocessError) as e:      # the insert is the point, never lose it to its opening
            note = f"no ring, a plain cut: {str(e)[-200:]}"
    out = {**plan, "insert3d": {"file": got["file"], "ring": ringed,
                                "sub_wait": round(lead + SUB_WAIT, 3) if ringed else 0, "sfx": os.path.join(d, "insert3d.wav"), "start": round(t0, 3), "dur": dur, "scene_name": kind,
                                "texts": texts_of(kind, facts)}}
    if presenter:
        out["insert3d"].update(scene=k)
    else:
        n = ins["after_shot"]
        a = os.path.join(d, f"shot{n}_a.mp4")
        cut_file(shots[n - 1], a, 0, lay["cut"])
        tail = shots[n:]
        if lay["resume"]:
            b = os.path.join(d, f"shot{n}_b.mp4")
            cut_file(shots[n - 1], b, lay["resume"], None)
            tail = [b]
        elif lay["rest"]:
            b = os.path.join(d, f"shot{n}_b.mp4")
            cut_file(shots[n - 1], b, *lay["rest"])
            tail = [*tail, b]
            out["insert3d"]["rest"] = n + len(tail)          # its place in `shots`: product_build does not take it for a shot of the board
        out["shots"] = [*shots[:n - 1], a, got["file"], *tail]
        out["insert3d"].update(index=n, voice=[tl[0]["start"], tl[-1]["end"]])
    dst = os.path.join(base, "plan_3d.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return {**got, "plan": dst, "window": [round(t0, 2), round(t0 + dur, 2)], "texts": texts_of(kind, facts), "sheet": os.path.join(d, "sheet.jpg"),
            **({"ring": os.path.join(d, "ring.jpg"), "ring_at": list(at)} if ringed else {}), **({"ring_note": note} if note else {}),
            "next": f"look at {d}/sheet.jpg {'and ring.jpg ' if ringed else ''}once, then {'post_presenter.py' if presenter else 'product_build.py'} plan_3d.json (pills outside the window), "
                    "then autogfx / graphics_layer as always"}


def given_facts(pairs):
    out = {}
    for p in pairs:
        k, _, v = p.partition("=")
        if not re.fullmatch(r"\d[\d,]*(?:\.\d+)?", v.strip()):
            raise Stop(f"--fact {p}: KEY=NUMBER, e.g. mah=20000")
        out[k.strip()] = whole(v.strip().replace(",", ""))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("offer"); s.add_argument("job"); s.add_argument("--write", action="store_true")
    s.add_argument("--fact", action="append", default=[], metavar="KEY=VALUE", help="a number the title does not say, e.g. mah=20000")
    s = sub.add_parser("make"); s.add_argument("plan"); s.add_argument("insert"); s.add_argument("--wait", type=float, default=150)
    s = sub.add_parser("_worker"); s.add_argument("dir")
    a = ap.parse_args(argv)
    if a.cmd == "_worker":
        worker(a.dir)
        return 0
    try:
        if a.cmd == "make":
            res = make(a.plan, a.insert, a.wait)
        else:
            import clipjob
            j = clipjob.load(a.job)
            title, given = clipjob.order_title(j), given_facts(a.fact)
            if given and (kind := scene_of(title)):
                asked = (*SCENES[kind]["need"], *(("volt",) if kind == "tool" else AIR_NUMBERS[1:] if kind == "turbine" else ("days", "atm") if kind == "watch" else ("ms", "levels", "inch") if kind == "handfan" else tuple(device_facts(kind, "")) if kind in SCREENS else ()))
                if odd := set(given) - set(asked):
                    raise Stop(f"--fact {', '.join(sorted(odd))}: only {', '.join(asked)} is asked for here, the rest goes in insert.json facts")
                if not os.environ.get("INSERT_FACTS_OK"):
                    texts, photos = sources(j, j["workdir"])
                    # with what the title says; what is counted on the picture (fans, the shape of a tool) is asked for by `make`, not here
                    look = {"gpu": {"fans": 1}, "tool": {"body": "pistol", "tip": "chuck"}, "fan": {"blades": 3}, "mainboard": {"slots": 4}, "watch": {"shape": "round"}, "handheld": {"form": "wide"}, "handfan": {"form": "jet"},
                            "flash": {"body": (fb := flash_of(title) or "stick"), **({"plugs": "a"} if fb == "stick" else {"plugs": None})},
                            "turbine": {"body": (b := air_of(title) or "vacuum"), **({"intake": "rear"} if b == "dryer" else {})}}.get(kind, {})
                    check_facts(kind, {**facts_from(kind, title), **given, **look}, texts, photos, ocr_cached(j["workdir"]))
            res = offer(title, j.get("mode"), j.get("product") or "", given, clipjob.insert_says(j)) or {"scene": None, "why": "no 3D scene fits this product"}
            if a.write and res["scene"]:
                where = {"scene": 1} if j.get("mode") == "presenter" else {"after_shot": 1}
                dst = os.path.join(j["workdir"], "insert.json")
                with open(dst, "w", encoding="utf-8") as f:
                    json.dump({"scene_name": res["scene"], **where, "steps": {s: None for s in scene_steps(res["scene"], res["facts"])},
                               "facts": {k: v for k, v in res["facts"].items() if v}}, f, ensure_ascii=False, indent=1)
                res["wrote"] = dst
    except Stop as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 1 if res.get("state") == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
