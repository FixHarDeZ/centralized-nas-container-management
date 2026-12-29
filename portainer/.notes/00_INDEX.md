# portainer — index

- Port `9000` (plain HTTP). **ไม่เปิดออกเน็ตแล้วตั้งแต่ 2026-12-26** ลบ rule `NAS_Portainer` (19000) ที่ router
- เข้าใช้งาน: `http://<NAS_IP>:9000` ทั้งในบ้านและนอกบ้าน (นอกบ้านต้องเปิด Tailscale; NAS เป็น subnet router ของวง LAN)
- ลิงก์บน homepage ใช้ `HOMEPAGE_VAR_PORTAINER_URL` (LAN address ตัวเดียวกับ widget)
- DSM Reverse Proxy entry `19000 → 9000` ยังอยู่ ใช้ได้เฉพาะใน LAN

## ค้างอยู่
- ยังไม่ได้ทดสอบจากมือถือผ่าน Tailscale จริง (มือถือ offline ตั้งแต่ 2026-10-18)
- Tailscale key หมดอายุ 2027-04-03 ทั้ง NAS และมือถือ ปิด key expiry ของ NAS ใน admin console
