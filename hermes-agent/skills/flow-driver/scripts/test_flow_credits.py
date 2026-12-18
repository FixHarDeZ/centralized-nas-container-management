"""flow_credits.parse on the menu text read live 2026-12-18 (no Chrome)."""
import datetime as dt
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("flow_credits", os.path.join(HERE, "flow_credits.py"))
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)

LIVE = ("1 / 3\n\nWelcome to the new Flow homepage.\nNext\nSkip\nclose\nPeerawat Ujaiyen\nPRO\nSwitch account\n"
        "movie_filter_auto\n721 Google Flow credits\nResets Jan 6 at 9:16 PM\nUpgrade\nManage subscription")


def test_the_live_menu_reads_balance_date_and_time():
    assert fc.parse(LIVE, dt.date(2026, 12, 18)) == (721, "2027-01-06", "21:16")


def test_thousands_a_year_and_a_missing_line():
    assert fc.parse("1,020 Google Flow credits\nResets on December 6, 2026 at 9:16 AM", dt.date(2026, 11, 20)) == \
        (1020, "2026-12-06", "09:16")
    assert fc.parse("Resets Jan 6", dt.date(2026, 12, 18)) == (None, "2027-01-06", None)
    assert fc.parse("", dt.date(2026, 12, 18)) == (None, None, None)
