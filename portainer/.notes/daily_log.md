# Daily Log — portainer

## 2026-12-26 — ปิดพอร์ต 19000 ที่ router ใช้ Tailscale แทน

- ลบ rule เดียวจาก `vts_rulelist` (23 → 22) แล้ว `nvram commit`; สำรองเดิมที่ `/jffs/vts_rulelist.bak-20261226` บน router
- เช็คจากนอกบ้าน: 19000 ปิด อีก 17 พอร์ตที่ลองยังเปิด
- homepage: เปลี่ยนลิงก์การ์ด Portainer (ส่งเฉพาะ `config/services.yaml` ขึ้น NAS ไม่ได้ restart)
- ยังไม่ commit

**Gotcha ของ router (ASUS XT8):**
- `sh` บน router คือเครื่องมือเขียน memory ของ ASUS ไม่ใช่ shell ต้องเรียก `/bin/sh`
- `service restart_firewall` ล้าง UPnP mapping ออกจาก iptables และ `service restart_upnp` ล้าง lease file ด้วย → เพิ่ม mapping ของ Plex (11027) กับ Synology Drive (51710) กลับเองผ่าน SOAP `AddPortMapping` จาก NAS
