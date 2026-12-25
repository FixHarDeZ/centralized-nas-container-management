"""subclear.py: where a burned subtitle goes when the product she holds sits in the sub band."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import subclear as sc

W2, H2 = sc.size([288, 200])                     # a 2-line sub: 300 x 108


def test_no_product_or_a_product_clear_of_the_band_keeps_the_sub():
    assert sc.choose(W2, H2, None, None)["how"] == "kept"
    assert sc.choose(W2, H2, [60, 300, 300, 600], [250, 100, 470, 450])["how"] == "kept"      # held at the cheek
    assert sc.size([288, 200]) == (300, 108)


def test_a_drill_at_chest_height_pushes_the_sub_aside():
    """decker-cordless-drill 2026-11-27 7.2 s: the drill and its battery at x 13-398, y 521-989."""
    prod, face = [13, 521, 398, 989], [250, 100, 470, 450]
    ch = sc.choose(W2, H2, prod, face)
    assert ch["how"] == "moved" and ch["cover0"] > sc.COVER_MAX and ch["cover"] <= ch["cover0"] / 2
    r = ch["rect"]
    assert r[0] >= sc.X_LO and r[2] <= sc.X_HI and r[3] <= sc.Y_BOT and sc.inter(r, face) == 0
    ml, mr, mv = sc.margins(ch, W2)
    assert abs((ml + (sc.W - mr)) / 2 - ch["cx"]) <= 1 and mv == sc.H - ch["yb"]


def test_a_product_filling_the_chest_with_the_face_above_is_stuck():
    ch = sc.choose(W2, H2, [60, 450, 660, 900], [200, 100, 520, 440])
    assert ch["how"] == "stuck" and ch["rect"] == sc.rect(320, 815, W2, H2)


def test_a_one_line_sub_on_a_big_product_box_moves_and_the_worst_moment_counts():
    """decker 5.0-5.7 'แบตสองก้อน' sat on the battery: 7 % of the padded box, 77 % of the sub."""
    w, h = sc.size([250])
    face = [167, 49, 563, 471]
    ch = sc.choose(w, h, [[0, 442, 391, 951], None], face)
    assert ch["cover0"] > 0.7 and ch["how"] == "moved" and ch["cover"] <= ch["cover0"] / 2
    assert sc.choose(w, h, [[400, 300, 700, 500], [0, 600, 400, 900]], face)["cover0"] > 0.5     # 2nd moment counts


def test_an_insert_close_up_moment_is_left_out():
    """decker 2.15 s: the drill fills the frame (box 17-464 x 159-1147); no spot can miss it, the other moments decide."""
    w, h = sc.size([300, 180])
    face = [193, 44, 540, 440]
    ch = sc.choose(w, h, [[41, 397, 297, 800], [17, 159, 464, 1147]], face)
    assert ch["how"] == "moved" and ch["cover"] <= sc.COVER_MAX and ch["rect"][0] >= 260
    assert sc.choose(w, h, [[17, 159, 464, 1147]], None)["how"] == "kept"


def test_a_big_held_product_under_her_face_counts_but_a_worn_one_does_not():
    """zentor-toolbag 2026-12-12: the bag (vision box 72-547 x 473-1062, 0.30 of the frame) sat under the sub in
    every frame and was left out as an insert close-up; her face was in frame above it the whole time."""
    w, h = sc.size([458])                                       # 'จุของได้เยอะมาก กันน้ำ' (one line)
    face = [304, 49, 565, 327]
    bag = [72, 473, 547, 1062]
    ch = sc.choose(w, h, [bag] * 3, face)
    assert ch["how"] == "moved" and ch["cover0"] > 0.9 and ch["cover"] <= sc.COVER_MAX
    assert ch["rect"][3] <= bag[1] and sc.inter(ch["rect"], sc.pad(face)) == 0
    assert sc.choose(w, h, [bag] * 3, None)["how"] == "kept"                         # no face seen: as before
    pouch = [63, 609, 633, 1270]                                                     # worn: reaches the bottom
    assert sc.choose(w, h, [pouch] * 3, face)["how"] == "kept"
    assert sc.choose(w, h, [[0, 400, 720, 1200]] * 3, face)["how"] == "kept"         # over HELD_MAX
    hoodie = [90, 330, 630, 1180]          # worn, 0.40 of the frame: a move that stays on it is no move (12-12)
    ch = sc.choose(w, h, [hoodie] * 3, [250, 40, 470, 290])
    assert ch["how"] == "stuck" and ch["rect"] == sc.rect(320, 815, w, h)


def test_with_no_head_measured_the_sub_never_climbs():
    prod = [60, 600, 660, 840]                                   # only clear spot is higher up
    assert sc.choose(W2, H2, prod, None)["how"] == "stuck"
    ch = sc.choose(W2, H2, prod, [250, 60, 470, 300])
    assert ch["how"] == "moved" and ch["cover"] <= sc.COVER_MAX and ch["yb"] <= 610 and ch["rect"][1] >= 312


def test_moments_where_the_product_was_not_found_never_crash():
    """adjwrench-tap 2026-11-28 / deli-trekking-pole 2026-11-30: product_boxes gave [None, None, None] for an event
    (and [None, box, box] when only the first moment missed it) -> choose() took the list for ONE box and
    area() raised TypeError; Hermes then ran post with NO_SUB_CLEAR=1."""
    face = [250, 100, 470, 450]
    assert sc.choose(W2, H2, [None, None, None], face)["how"] == "kept"
    drill = [13, 521, 398, 989]
    late = sc.choose(W2, H2, [None, drill, drill], face)
    assert late["how"] == "moved" and late == sc.choose(W2, H2, drill, face)
    assert sc.choose(W2, H2, [None, None, drill], face)["how"] == "moved"


def test_apothecary_first_sub_moves_off_the_case_but_not_onto_her_face():
    # apothecary-sw2 2026-12-02 (Fix: "ซับตอนเริ่มทับหน้าตัวละครเราเต็มๆ"): the case at chest height covered 50 %
    # of the band; with the sweater taken for her head the sub was moved up to y 484-612, across her eyes.
    # Her real head leaves no clear spot above the case -> the sub stays in its band (the revision Fix took).
    import pillclear
    from test_pillclear import APOTH_FIRST_SUB
    face = pillclear.head_box(APOTH_FIRST_SUB)
    ch = sc.choose(460, 128, [None, [171, 616, 255, 750], None], face)
    assert ch["how"] == "stuck"                                      # = where Fix's revision put it (the band)
    assert sc.inter(ch["rect"], (268, 323, 571, 631)) == 0          # her measured face (Haar boxes' extent)


# saker-stroller 2026-12-08 shot 1 at 4.0 s: her head, the toddler's face in the stroller (pillclear pick_faces)
MOM, KID = [140, 205, 300, 375], [365, 689, 448, 772]


def test_a_sub_on_the_childs_face_moves_off_every_face():
    w, h = sc.size([222])                           # 'ดูตัวนี้ก่อน' 3.57-4.73
    assert sc.choose(w, h, None, MOM)["how"] == "kept"           # a solo presenter: the band stays put
    ch = sc.choose(w, h, None, MOM, faces=[MOM, KID])
    assert ch["how"] == "moved" and not ch["on_face"]
    r = ch["rect"]
    assert all(sc.inter(r, sc.pad(f)) == 0 for f in (MOM, KID))
    assert r[0] >= sc.X_LO and r[2] <= sc.X_HI and sc.Y_TOP <= r[1] and r[3] <= sc.Y_BOT


def test_a_two_line_sub_on_the_child_finds_the_gap_between_the_faces():
    w, h = sc.size([450, 380])                      # 'เข็นลื่นนุ่มสบาย / แถมเข็นได้สองทิศทาง' 6.87-9.78
    kid, stroller = [302, 643, 373, 714], [90, 512, 639, 1194]   # the stroller fills 42 % = a close-up, ignored
    ch = sc.choose(w, h, [stroller] * 3, MOM, faces=[MOM, kid])
    assert ch["how"] == "moved" and ch["cover"] == 0
    assert sc.inter(ch["rect"], sc.pad(kid)) == 0 and sc.inter(ch["rect"], sc.pad(MOM)) == 0


def test_a_face_move_never_trades_the_face_for_the_product():
    w, h = sc.size([450, 380])
    kid, prod = [302, 643, 373, 714], [380, 420, 640, 640]          # a held product right in the gap
    ch = sc.choose(w, h, [prod] * 3, MOM, faces=[MOM, kid])
    assert ch["how"] == "stuck" and ch["on_face"]


def test_a_face_clear_of_the_band_changes_nothing():
    w, h = sc.size([300])
    ch = sc.choose(w, h, None, MOM, faces=[MOM, [420, 420, 500, 500]])
    assert ch["how"] == "kept" and not ch["on_face"]


def test_no_spot_off_every_face_is_stuck_and_says_so():
    w, h = sc.size([500, 500])
    wall = [[60, 270, 580, 520], [60, 560, 580, 832]]   # faces fill the whole safe box but a sliver
    ch = sc.choose(w, h, None, [300, 100, 400, 200], faces=wall)
    assert ch["how"] == "stuck" and ch["on_face"]


def test_a_stuck_sub_is_tried_smaller_before_it_stays_on_the_product():
    """Review 12-22: subs left on a product held at chest height (surface 4/4, mali 3/3, dodo 2/4)."""
    face, prod, widths = [260, 300, 460, 540], [60, 520, 460, 770], [440, 440]
    w, h = sc.size(widths)
    stuck = sc.choose(w, h, [prod] * 3, face, mv=465)
    assert stuck["how"] == "stuck" and stuck["cover0"] > 0.4
    ch = sc.shrink(widths, [prod] * 3, face, stuck, mv=465)
    assert ch["how"] == "moved" and ch["scale"] == sc.SMALL and ch["cover"] <= sc.COVER_MAX
    assert ch["w"] == sc.size(widths, sc.SMALL)[0] < w
    wall = [60, 400, 580, 832]                                       # under the face, the whole width: no spot at 75% either
    st2 = sc.choose(w, h, [wall] * 3, face, mv=465)
    assert st2["how"] == "stuck" and sc.shrink(widths, [wall] * 3, face, st2, mv=465) is st2


def test_a_small_sub_that_fits_the_band_is_taken():
    """shrink: a 75% sub with no move needed (kept at the small size) is still written small (tag + margins)."""
    stuck = {"how": "stuck", "cover0": 0.5, "cover": 0.5, "rect": (0, 0, 1, 1), "cx": 330, "yb": 815}
    ch = sc.shrink([300], [None, None, None], None, stuck, mv=465, faceless=True)
    assert ch["how"] == "moved" and ch["scale"] == sc.SMALL and ch["cover"] == 0.0


def test_a_long_line_is_folded_at_spaces_into_even_rows():
    """ugreen-n52-mount 12-23: one line of 805 px in a 620 px band, boxed as one row reaching x -193..833."""
    wide = lambda s: 10 * len(s)
    assert sc.fold("aaaa bbbb", 100, wide) == ["aaaa bbbb"]
    assert sc.fold("aaaa bbbb cccc dddd", 100, wide) == ["aaaa bbbb", "cccc dddd"]
    assert sc.fold("aaaa bb cc dddddddd", 120, wide) == ["aaaa bb cc", "dddddddd"]
    assert sc.fold("กล้องบ้าน 4G 2 เลนส์คู่", 160, wide) == ["กล้องบ้าน 4G", "2 เลนส์คู่"]          # akam 12-24: "4G 2 / เลนส์"
    assert sc.fold("a" * 30, 100, wide) == ["a" * 30]                         # Thai with no space: libass cannot break it either


def test_a_model_number_keeps_its_ti():
    """msi-rtx5070ti-ventus-hands 2026-12-25: libass had one line, the burner's fold wrote "MSI RTX 5070 / Ti สามพัดลมครบ"."""
    def width(t):
        return 12 * len(t)
    assert sc.fold("MSI RTX 5070 Ti สามพัดลมครบ", 280, width) == ["MSI RTX 5070 Ti", "สามพัดลมครบ"]


def test_libass_size_is_the_font_cell_not_the_em():
    """Measured on rendered frames 12-23: Itim 48 = 412 px ink 413; the em-based box said 524."""
    import os
    import asssize
    import post_presenter as pp
    path = os.path.join(pp.FONTS, "Itim-Regular.ttf")
    assert round(asssize.em_scale(path), 4) == 0.8333
    assert abs(pp.drawn_w("ใครที่ต้องคอยเช็กความดัน") - 412) < 4 and sc.size([1, 1], 1)[1] == 2 * 48 + 12
    assert pp.text_w("ใครที่ต้องคอยเช็กความดัน") > 480                             # the splitting measure did not move
