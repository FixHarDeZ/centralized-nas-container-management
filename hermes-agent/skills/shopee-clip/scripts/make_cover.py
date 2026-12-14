#!/usr/bin/env python3
"""Retired 2026-12-13. Every clip's cover is the poster template (Fix 2026-11-17): make_poster_cover.py."""
import sys

sys.exit("make_cover.py is retired: every cover is the poster. Write <workdir>/cover_spec.json and run\n"
         "  uv run --with pillow python /opt/data/skills/shopee-clip/scripts/make_poster_cover.py "
         "<workdir>/cover_spec.json --out <workdir>/cover.jpg\n"
         "(references/poster-cover.md; hero frame = scripts/hero_pick.py). deliver refuses any other picture.")
