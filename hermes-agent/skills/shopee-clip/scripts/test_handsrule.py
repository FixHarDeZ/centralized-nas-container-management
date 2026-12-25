"""handsrule.py: the per-beat hand ledger of a 🧑 / ✋ shot prompt (yuedpao-cardigan-2026, Fix 2026-12-01)."""
import handsrule

HEAD = ("HANDS AND LIMBS: exactly TWO arms and TWO hands in every frame, never a third arm or an extra hand; "
        "nothing floats in mid-air.\n")

# the rewrite Fix approved (yuedpao-cardigan-2026 shot1.txt after his note), with its ledger
GOOD = HEAD + """Sequence of actions:
1. (0-2 s) She lifts BOTH hangers up beside her shoulders, mint in her RIGHT hand, cream in her LEFT hand.
2. (2-5 s) She moves BOTH hangers into her LEFT hand; her free RIGHT hand points at the neckline.
3. (5-8 s) Still holding BOTH hangers in her LEFT hand she lifts them; her RIGHT hand points at each colour.
4. (8-10 s) Hangers lowered in her LEFT hand; her RIGHT hand points down, she winks.
Beat 1 hands: left = holds the cream cardigan hanger; right = holds the mint cardigan hanger; products = brown cardigan worn, mint cardigan in right, cream cardigan in left
Beat 2 hands: left = holds both hangers; right = free, points at the neckline and runs down the buttons; products = brown cardigan worn, mint cardigan in left, cream cardigan in left
Beat 3 hands: left = holds both hangers up at her shoulder; right = free, points at the mint then the cream one; products = brown cardigan worn, mint cardigan in left, cream cardigan in left
Beat 4 hands: left = holds both hangers lowered at her side; right = free, points straight down; products = brown cardigan worn, mint cardigan in left, cream cardigan in left
"""

# the board Fix sent back: one garment per hand, then a pointing hand that is still holding
BAD_THIRD_ARM = HEAD + """1. She lifts the mint and the cream cardigan, one in each hand.
2. She points at and strokes the buttons of the cardigan she wears.
Beat 1 hands: left = holds the cream cardigan hanger; right = holds the mint cardigan hanger; products = brown cardigan worn, mint cardigan in right, cream cardigan in left
Beat 2 hands: left = holds the cream cardigan hanger; right = holds the mint cardigan hanger and points at the buttons; products = brown cardigan worn, mint cardigan in right, cream cardigan in left
"""


def test_approved_rewrite_passes():
    assert handsrule.problems(GOOD) == []


def test_holding_hand_that_points_is_a_third_arm():
    why = handsrule.problems(BAD_THIRD_ARM)
    assert any("beat 2" in w and "right hand holds" in w for w in why), why


def test_end_point_with_the_product_left_in_that_hand_floats():
    text = GOOD.replace("Beat 4 hands: left = holds both hangers lowered at her side; right = free, points straight "
                        "down; products = brown cardigan worn, mint cardigan in left, cream cardigan in left",
                        "Beat 4 hands: left = free, rests at her side; right = free, points straight down; "
                        "products = brown cardigan worn, mint cardigan in left, cream cardigan in left")
    why = handsrule.problems(text)
    assert any("beat 4" in w and "mint cardigan" in w and "floats" in w for w in why), why


def test_product_that_vanishes_between_beats():
    text = GOOD.replace("products = brown cardigan worn, mint cardigan in left, cream cardigan in left\nBeat 4",
                        "products = brown cardigan worn, mint cardigan in left, cream cardigan in left\nBeat 4", 1)
    text = text.replace("points straight down; products = brown cardigan worn, mint cardigan in left, "
                        "cream cardigan in left", "points straight down; products = brown cardigan worn")
    why = handsrule.problems(text)
    assert any("beat 4" in w and "not here" in w for w in why), why


def test_set_down_on_a_surface_is_a_place():
    text = HEAD + """1. She sprays the foam on the car.
2. She sets the sprayer on the hood and points down.
Beat 1 hands: left = holds the foam sprayer tank; right = holds the sprayer and squeezes the trigger; products = foam sprayer in both hands
Beat 2 hands: left = free, rests at her side; right = free, points down; products = foam sprayer on the car hood
"""
    assert handsrule.problems(text) == []


def test_mid_air_is_not_a_place():
    text = HEAD + """1. The bottle hovers.
Beat 1 hands: left = free; right = free, points at it; products = bottle floating in mid-air
"""
    assert any("no place" in w for w in handsrule.problems(text))


def test_missing_block_and_rows():
    why = handsrule.problems("1. She holds it up.\n")
    assert any("HANDS AND LIMBS" in w for w in why) and any("Beat N hands" in w for w in why)


def test_row_count_must_match_the_actions():
    text = GOOD.replace("Beat 4 hands:", "Beat 5 hands:")
    assert any("one row per action" in w for w in handsrule.problems(text))


def test_hands_mode_beat_with_no_person():
    text = HEAD.replace("TWO arms and ", "") + """1. Establishing shot of the rack, no person.
2. Hands lift a towel off the top tier.
Beat 1 hands: left = none; right = none; products = rack on the bathroom floor
Beat 2 hands: left = holds the towel; right = free, points at the top tier; products = rack on the bathroom floor
"""
    assert handsrule.problems(text) == []


def test_product_in_an_absent_hand():
    text = HEAD + """1. Rack alone.
Beat 1 hands: left = none; right = none; products = rack in left
"""
    assert any("absent" in w for w in handsrule.problems(text))


def test_a_holding_hand_may_operate_what_it_holds():
    """anessa-brushon / deli-foam-2l: the product's own action, done by the hand that holds it."""
    text = HEAD + """1. She brushes the powder on her cheek.
2. She aims the foam sprayer at the car.
3. She sets the sprayer on the hood and points down.
Beat 1 hands: left = holds the compact; right = holds the brush and strokes it across her cheek; products = compact in left, brush in right
Beat 2 hands: left = holds the compact; right = holds the brush and touches the brush to her chin; products = compact in left, brush in right
Beat 3 hands: left = holds the compact and taps its lid; right = free, points down; products = compact in left, brush on the counter
"""
    assert handsrule.problems(text) == []
    spray = HEAD + """1. Spray.
Beat 1 hands: left = holds the tank; right = holds the sprayer gun and points it at the car; products = foam sprayer in both
"""
    assert handsrule.problems(spray) == []


def test_in_her_hand_without_a_side_is_unplaced():
    text = HEAD + """1. Shows it.
Beat 1 hands: left = holds the bottle; right = free, points at it; products = bottle in her hand
"""
    assert any("which one" in w for w in handsrule.problems(text))


def test_a_row_that_says_both_hands_makes_three():
    """hanze-uv35 shot 2, 2026-12-25: Flow drew three hands."""
    bad = HEAD + ("1. Both hands hold it.\nBeat 1 hands: left = holding the cabinet's left side with both hands already up at the first frame; "
                  "right = holding the cabinet's right side; products = UV cabinet in both hands\n")
    assert any("three hands" in w for w in handsrule.problems(bad))
    assert handsrule.problems(bad.replace(" with both hands already up at the first frame", "")) == []
