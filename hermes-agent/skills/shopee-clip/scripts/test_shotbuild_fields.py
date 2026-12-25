"""shots.json fields written the wrong way: a string for a list, one row for a list of rows (review 2026-12-25)."""
import json

import pytest
import shotbuild
import test_clipjob

cj = test_clipjob.cj
SPEC = test_clipjob.SPEC


def written(tmp_path, **over):
    p = tmp_path / "shots.json"
    p.write_text(json.dumps({**SPEC, **over}, ensure_ascii=False), encoding="utf-8")
    return shotbuild.load_spec(str(p))


def test_product_as_one_string_is_one_line(tmp_path):
    """saker-eucalyptus-spray, kids-piano-2in1 and 3 more: `product` as a string put 67-175 one-letter lines into the prompt."""
    line = "cream-colored cylindrical aerosol spray can with a rounded caramel-brown cap"
    spec = written(tmp_path, product=line, must_show={"shot": 1, "words": "x"})
    assert spec["product"] == [line] and spec["must_show"] == [{"shot": 1, "words": "x"}]
    text = shotbuild.build(spec, 1, 2, "presenter", blocks=shotbuild.fixed_blocks())
    assert line in text and not shotbuild.letter_wall(text)
    raw = shotbuild.build({**SPEC, "product": line}, 1, 2, "presenter", blocks=shotbuild.fixed_blocks())
    assert "single character" in shotbuild.letter_wall(raw)                 # what Flow got


def test_a_letter_wall_never_reaches_flow(tmp_path):
    j = {"job": "x", "workdir": str(tmp_path)}
    cj.letter_wall_check(j, 1)                                               # no file yet: another gate says so
    (tmp_path / "shot1.txt").write_text("A prompt.\n1.\n\n-\nx\n", encoding="utf-8")
    cj.letter_wall_check(j, 1)
    (tmp_path / "shot1.txt").write_text("A prompt.\n" + "\n".join("Camera") + "\n", encoding="utf-8")
    with pytest.raises(cj.Refused, match="6 lines hold a single character"):
        cj.letter_wall_check(j, 1)
