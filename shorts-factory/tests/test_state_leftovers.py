"""A state file from before /shop was removed (2026-11-30) must not hold the bot."""
from app import state as st


def test_a_leftover_brief_goes_back_to_idle():
    state = {"mode": "shop", "shop": {"id": "p261020150000", "phase": "review"}}
    assert st.drop_shop_leftovers(state) is True
    assert state["mode"] == "idle" and "shop" not in state


def test_a_product_studio_wait_is_dropped_and_a_topic_one_kept():
    product = {"mode": "idle", "clip_wait": {"kind": "studio", "clip_id": "p261020150000",
                                             "product": {"text": "x"}}}
    assert st.drop_shop_leftovers(product) is True and "clip_wait" not in product
    topic = {"mode": "review", "clip_wait": {"kind": "studio", "clip_id": "20261015-170226-065"}}
    assert st.drop_shop_leftovers(topic) is False and topic["clip_wait"]["kind"] == "studio"
    assert topic["mode"] == "review"
