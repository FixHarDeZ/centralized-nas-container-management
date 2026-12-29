# homepage Stack — Index

**Port:** 3000 (HTTP) / 443 (ผ่าน Synology reverse proxy)  
**Status:** Running — basic auth ✅

---

## Architecture

- **homepage** container (ghcr.io/gethomepage/homepage:latest) — dashboard UI, expose 3000
- **nginx** sidecar (nginx:alpine) — reverse proxy + basic auth, port 3000:80

Basic auth ใช้ `.htpasswd` file mount (APR1 hash) — ไม่ใช้ Authelia อีกต่อไป

---

## File Map

| File | Responsibility |
|------|---------------|
| `docker-compose.yml` | 2 services (homepage + nginx), network bridge เดียว — glances ลบออกแล้ว |
| `nginx/nginx.conf` | basic auth + proxy_pass ไปที่ homepage:3000 |
| `nginx/.htpasswd` | APR1 password hash (ไม่ commit, ต้องสร้างก่อน deploy) |
| `config/` | homepage configuration YAML files |
| `config/custom.css` | CSS อ่านง่ายบน background: การ์ดทึบ slate 72%, title ขาว+เงา, description slate-300 — ใช้ class `service-card`/`service-block`/`information-widget`/`service-description` |
| `images/` | รูป background (`background.jpg`) — mount เป็น `/app/public/images` อ้างใน settings ว่า `/images/background.jpg` |

---

## .env Variables

| Variable | Purpose |
|----------|---------|
| NAS_VOLUME_ROOT | Path ที่ mount เข้า container (เช่น `/volume2`) |
| HOMEPAGE_ALLOWED_HOSTS | CSRF protection — list host:port ที่อนุญาต |
| HOMEPAGE_VAR_* | URL/credential สำหรับ widgets ต่างๆ |

---

## Auth Setup

Basic auth ผ่าน nginx:
1. Generate hash: `openssl passwd -apr1 'YOUR_PASSWORD'`
2. สร้างไฟล์ `homepage/nginx/.htpasswd` รูปแบบ: `username:hash`
3. Deploy (ไฟล์จะถูก upload ผ่าน tar+ssh)

---

## Widget Gotchas

- **DSM widget:** ใช้ `http://<LAN_IP>:5000` (ไม่ใช้ HTTPS/domain) — เลี่ยง cert mismatch
- **Jellyfin 12:** ไม่มี `/emby` prefix และไม่รับ `?api_key=` แล้ว → widget `type: jellyfin` ของ homepage 2.3.0 ใช้ไม่ได้ (404) ต้องใช้ `customapi` + `headers: Authorization: MediaBrowser Token=<key>` (`X-Emby-Token` ก็ 401)
- **`{{HOMEPAGE_VAR_*}}` ใช้ได้ใน `headers:` ของ customapi** ไม่ใช่เฉพาะ `url:`
- **Verify widget แบบไม่เปิด browser:** ยิง `http://<container_ip>:3000/api/services/proxy?group=..&service=..` พร้อม `Host:` ที่อยู่ใน `HOMEPAGE_ALLOWED_HOSTS` (ไม่งั้น 403) และ **ห้ามใส่ `&endpoint=`** กับ customapi — วิธีนี้ใช้ verify ได้เฉพาะ customapi, widget ที่มี type เฉพาะ (เช่น `diskstation`) ตอบ 403 ทุกทางต้องดูด้วยตา
- **Auto-block:** ถ้า widget login fail ซ้ำๆ → DSM auto-block Docker IP; fix: ใส่ private subnets ใน Security → Protection → Allow List

---

## Change Log

- **2026-12-26** — การ์ด Portainer ลิงก์ไป `HOMEPAGE_VAR_PORTAINER_URL` (LAN / Tailscale) เพราะปิดพอร์ต 19000 ที่ router แล้ว — ขึ้น NAS แล้ว ยังไม่ commit
- **2026-10-16** — เพิ่ม tile Lotto Picker (Tools & Notes, `:15073`) ไม่ใส่ ping/widget เพราะ basic auth ทุก path — deploy แล้ว
- **2026-09-29** — เพิ่ม background รูปวิวภูเขา/ทะเลหมอก (`settings.yaml` `background` + `cardBlur`, volume `./images`) — ยังไม่ deploy
- **2026-09-15** — เพิ่มการ์ด Public IP (customapi → `ipinfo.io/json`, ยิงฝั่ง server = IP ของ NAS) + ซ่อม Jellyfin widget ที่พังเพราะ Jellyfin 12 ตัด `/emby` และเลิกรับ `api_key=` query → เปลี่ยนเป็น customapi + header `Authorization: MediaBrowser Token=...`
- **2026-07-26** — เพิ่ม tile ops-bot (AI Incident Response Bot, port 5070/15070) — href ต้องมี `/dashboard` (app ไม่มี route ที่ `/`), ไม่ใส่ ping/widget เพราะอยู่หลัง basic auth (401 = ขึ้นเป็น down)
- **2026-07-07** — เพิ่ม ink-reader widget (Doujin Library, port 5068/15068)
- **2026-06-07** — ลบ glances sidecar ออกจาก stack + widgets.yaml ทั้งหมด
- **2026-05-24** — ย้ายกลับ basic auth; ลบ Authelia forward-auth + auth_net dependency ทั้งหมด
- **2026-05-23** — migrate ไป Authelia forward-auth (auth stack session)
- **2026-09-29** — readability: bg blur md/brightness 45/saturate 80, cardBlur xl + `config/custom.css` — deploy + commit + push แล้ว
