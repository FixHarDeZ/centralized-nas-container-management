#!/usr/bin/env python3
"""Flow-credit line at 21:20, the credit day turns with the daily free credits (~21:16 Bangkok).

Fix 2026-12-18: "มีแจ้งเตือนให้ด้วยว่าวันนี้ใช้เกินไปแล้วกี่ credit หรือเหลือที่ต้องใช้อีก
กี่ credit ในแต่ละวัน"). Hermes no-agent cron, stdout goes to Fix as is (nothing printed = nothing sent):

  hermes cron create "20 21 * * *" --name "flow credit daily" --no-agent --script credit_daily.py \
      --deliver telegram:<chat> --failure-deliver local --timezone Asia/Bangkok

The numbers are clipjob's (`daily_credit_text`, the same as `clipjob.py credits --daily`): the main account's estimate, today's share up to the reset
(6th, 21:16), the day that ended against its share. Always exits 0.
"""
import os
import sys

SKILL = os.environ.get("CLIPJOB_SCRIPTS", "/opt/data/skills/shopee-clip/scripts")


def main():
    sys.path.insert(0, SKILL)
    try:
        import clipjob  # the function, not main(): no close sweep from a cron line
        text = clipjob.daily_credit_text()
    except Exception as e:                # a cron line, never a traceback to Fix
        text = f"💳 เครดิต Flow: คำนวณไม่สำเร็จ ({type(e).__name__}: {e})"[:300]
    if text:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
