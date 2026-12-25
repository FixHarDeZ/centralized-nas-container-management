"""shotbuild.py: what must not reach the prompt."""
import shotbuild as sb


def test_hard_cut_is_not_told_to_flow():
    """The cut is made in post; the prompt starts from the previous shot's last frame."""
    assert sb.no_cut("(0-4 s) Hard cut: same kitchen, both hands hold it") == "(0-4 s) same kitchen, both hands hold it"
    assert sb.no_cut("Hard cut to a new angle") == "a new angle" and sb.no_cut("A shortcut key") == "A shortcut key"


def test_the_header_does_not_ask_for_a_hand_that_is_out_of_the_frame():
    import handsrule
    spec = {"set": "a kitchen", "pitch": "x", "product": ["a cabinet"], "shots": [
        {"actions": ["a"], "hands": ["left = holds it; right = free; products = cabinet in left"]},
        {"actions": ["b"], "hands": ["left = none; right = none; products = cabinet on the counter"]}]}
    one, two = sb.build(spec, 1, 2, "hands"), sb.build(spec, 2, 2, "hands")
    assert "exactly TWO arms" in one and "exactly TWO" not in two and "never more than TWO arms and TWO hands" in two
    assert handsrule.problems(two) == []
