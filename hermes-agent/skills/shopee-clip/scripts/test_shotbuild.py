"""shotbuild.py: what must not reach the prompt."""
import shotbuild as sb


def test_hard_cut_is_not_told_to_flow():
    """The cut is made in post; the prompt starts from the previous shot's last frame."""
    assert sb.no_cut("(0-4 s) Hard cut: same kitchen, both hands hold it") == "(0-4 s) same kitchen, both hands hold it"
    assert sb.no_cut("Hard cut to a new angle") == "a new angle" and sb.no_cut("A shortcut key") == "A shortcut key"
