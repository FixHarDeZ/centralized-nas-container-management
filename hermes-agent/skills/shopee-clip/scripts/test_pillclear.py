import pillclear as pc

# venita-sunscreen shot 2 as measured (0.5 s apart there; doubled here to the module's 0.25 s step)
VENITA2 = [v / 100 for v in (38, 32, 22, 92, 93, 93, 93, 93, 83, 90, 69, 74, 80, 81, 55, 46, 57, 47, 44, 47) for _ in (0, 1)]
DETTOL1 = [v / 100 for v in (49, 50, 48, 42, 24, 14, 33, 51, 48, 49, 40, 50, 49, 49, 44, 51, 50, 51, 48, 47) for _ in (0, 1)]


def test_pill_over_hair_stays():
    assert pc.place(DETTOL1, 1.0, 3.5, 0.1, 9.5) == (1.0, 3.5)


def test_close_up_moves_the_pill_to_the_nearest_clear_window():
    assert pc.on_face(VENITA2, 1.0, 3.5)
    t0, t1 = pc.place(VENITA2, 1.0, 3.5, 0.1, 9.7)
    assert not pc.on_face(VENITA2, t0, t1)
    assert t1 - t0 >= pc.MIN_DUR


def test_close_up_that_lasts_until_the_cta_drops_the_pill():
    # the only clear stretch after the close-up is the CTA's own span, and 1.4 s before it is too short
    assert pc.place(VENITA2, 1.0, 3.5, 0.1, 9.7, taken=[(7.3, 9.5)]) is None


def test_moved_pill_keeps_its_gap_to_another_pill():
    t0, t1 = pc.place(VENITA2, 1.0, 3.5, 0.1, 9.7, taken=[(9.2, 9.7)])
    assert t1 + pc.GAP <= 9.2 and not pc.on_face(VENITA2, t0, t1)


def test_no_clear_window_drops_the_pill():
    assert pc.place([0.9] * 40, 1.0, 3.5, 0.1, 9.7) is None


def test_pill_width_tracks_the_text():
    assert pc.pill_width("NEW") < pc.pill_width("GEL TEXTURE") <= 560


# ---- sideways slot (yuedpao-rushbag 2026-11-25: full-body, ~140 px face, pills on her forehead)
# Fredoka-SemiBold box widths measured with PIL (advance + 34)
LINK = {40: 236, 38: 226, 36: 215, 34: 203, 32: 190, 30: 183}
YUED = [301, 202, 441, 342]          # Haar face box at 9.5 s


def test_head_box_pads_for_hair_and_drops_a_stray_box():
    head = pc.head_box([YUED, None, [305, 198, 444, 337], [320, 382, 451, 513]])   # last = her neck/shirt
    assert head[1] < 202 - 0.4 * 140 and head[0] < 301 - 20 and head[2] > 444 + 20
    assert head[3] < 382                     # the stray low box is not part of her head
    assert pc.head_box([None, None]) is None


def test_no_face_or_a_low_face_keeps_the_centred_pill():
    assert pc.slot(None, LINK.get) == (None, 40)
    assert pc.slot([280, 300, 440, 520], LINK.get) == (None, 40)    # head starts under the band


def test_full_body_face_moves_the_pill_beside_her_head():
    head = pc.head_box([YUED] * 8)
    x, font = pc.slot(head, LINK.get)
    assert font >= 30 and pc.X_MIN <= x and x + LINK[font] <= head[0] - pc.SLOT_GAP


def test_the_side_with_more_room_wins():
    x, font = pc.slot([60, 150, 380, 400], LINK.get)       # head pushed left: only the right side has room
    assert x >= 390 and x + LINK[font] <= pc.X_MAX


def test_close_up_has_no_side_room():
    assert pc.slot([90, 120, 640, 760], LINK.get) is None


def test_relocate_moves_to_the_nearest_window_with_a_slot():
    fit = lambda a, b: (100, 36) if a >= 5.0 else None
    assert pc.relocate(fit, 1.0, 3.0, 0.1, 9.5) == (5.1, 7.1, (100, 36))    # grid from lo = 0.1 in 0.25 s steps
    assert pc.relocate(lambda a, b: None, 1.0, 3.0, 0.1, 9.5) is None


def test_window_indexes_like_on_face():
    s = list(range(40))
    assert pc.window(s, 1.0, 2.0) == s[4:9]


def test_width_fn_falls_back_without_the_font():
    w = pc.width_fn("/nonexistent/font.ttf")
    assert w("NEW", 32) < w("NEW", 40) == pc.pill_width("NEW")



# ---- apothecary-sw2 2026-12-02: face_boxes over the first sub's window (0.14-2.95 s, 0.25 s steps). Her face
# (eyes found, verified = 1) in 4 samples, her cream cable-knit sweater / hand (no eye) in 5: the median of all
# took the sweater for her head and subclear moved the sub onto her real face.
APOTH_FIRST_SUB = [[288, 337, 556, 605, 1], [268, 323, 559, 614, 1], [374, 700, 512, 838, 0],
                   [160, 977, 233, 1050, 0], [370, 774, 466, 870, 0], [379, 709, 510, 840, 0],
                   [282, 344, 569, 631, 1], None, None, [379, 783, 458, 862, 0], [318, 345, 571, 598, 1]]


def test_head_box_trusts_verified_faces_over_the_majority():
    head = pc.head_box(APOTH_FIRST_SUB)
    assert head[1] < 323 and 631 <= head[3] < 700 and head[0] < 268 and head[2] > 571
    # unverified-only windows keep the old median rule (4-value boxes = an old measure)
    assert pc.head_box([b[:4] if b else b for b in APOTH_FIRST_SUB])[1] > 600


# Haar hits of one frame as measured (x, y, w, h, skin, eyes)
def test_pick_face_prefers_the_verified_face_to_a_bigger_hit():
    # yuedpao-sweatpant 0.50 s: the beige trousers she holds (283 px, skin 0.91, no eye) vs her face (136 px)
    assert pc.pick_face([(224, 519, 283, 283, 0.91, 0), (279, 225, 136, 136, 0.86, 2)]) == [279, 225, 415, 361, 1]
    # 3.00 s: folded trousers with a stray eye hit but little skin vs her face
    assert pc.pick_face([(30, 290, 297, 297, 0.38, 1), (315, 259, 165, 165, 0.78, 1)])[4] == 1
    assert pc.pick_face([(30, 290, 297, 297, 0.38, 1), (315, 259, 165, 165, 0.78, 1)])[0] == 315


def test_pick_face_without_an_eye_falls_back_to_the_biggest_skin_hit():
    # apothecary 0.75 s: she is behind the case, only sweater / hand hits -> biggest, unverified
    assert pc.pick_face([(374, 700, 138, 138, 0.76, 0), (155, 978, 74, 74, 0.93, 0)]) == [374, 700, 512, 838, 0]
    assert pc.pick_face([(10, 10, 100, 100, 0.1, 2)]) is None


# yuedpao-sleep-3 2026-12-07 `Sleep Mode` 1.10-3.96: verified samples split 3 wide (her at the right) / 3 close-up
# (her face at the left) across Flow's cut at 2.0 s; the median took the wide box and the pill slid onto the close-up.
YUEDPAO_SPAN = [[389, 205, 548, 364, 1], [395, 210, 552, 368, 1], [402, 208, 560, 366, 1],
                [67, -30, 400, 303, 1], [70, -28, 404, 306, 1], [68, -32, 401, 302, 1]]


def test_a_window_across_a_cut_keeps_one_head_per_shot_and_no_slot_clears_both():
    hs = pc.head_boxes(YUEDPAO_SPAN)
    assert len(hs) == 2 and hs[0][0] > 300 and hs[1][0] < 100
    width = lambda f: int(pc.pill_width("Sleep Mode") * f / 40)
    old = pc.slot(pc.head_box(YUEDPAO_SPAN), width)
    assert old is not None and old[0] is not None and old[0] < 400   # the old slot: beside the wide head = on her face
    assert pc.slot_all(hs, width) is None                            # now: move it in time instead


def test_slot_all_matches_slot_for_one_head_and_drops_a_lone_stray():
    width = lambda f: int(pc.pill_width("Sleep Mode") * f / 40)
    head = [300, 150, 460, 380]
    assert pc.slot_all([head], width) == pc.slot(head, width)
    assert pc.slot_all([], width) == (None, 40)
    hs = pc.head_boxes([[300, 150, 460, 380, 1], [302, 152, 462, 382, 1], [40, 600, 120, 680, 0]])
    assert len(hs) == 1


def test_a_face_cut_by_the_frame_top_blocks_the_pill_where_haar_sees_none():
    # clip-coppexton-disc 2026-12-07: no face 2.25-5.0 s, skin above the band 0.68-0.77 (his lean-in chin)
    boxes = [[260, 200, 460, 400, 1]] * 9 + [None] * 12 + [[260, 200, 460, 400, 1]] * 4
    above = [0.05] * 9 + [0.7] * 12 + [0.05] * 4
    assert pc.cut_face(above, boxes, 3.0, 4.5)
    wall = [0.05] * 9 + [0.08] * 12 + [0.05] * 4                      # no face, no skin above: an empty shot
    assert not pc.cut_face(wall, boxes, 3.0, 4.5)
    assert not pc.cut_face(above, boxes, 0.25, 1.75)                   # a found face: head boxes rule there
    assert not pc.cut_face(above, [None] * 25, 3.0, 4.5)               # never measured a face anywhere


def test_overlay_hits_names_an_element_on_a_face():
    boxes = [None] * 8 + [[260, 200, 460, 400, 1]] * 8
    on = ("headline 'x'", 2.0, 3.5, (240, 300, 480, 380))
    below = ("headline 'y'", 2.0, 3.5, (240, 431, 480, 503))   # coppexton-sprayer `Cordless`: on his collar
    early = ("badge 1", 0.0, 1.5, (240, 300, 480, 380))
    hits = pc.overlay_hits(boxes, [on, below, early])
    assert [h[0] for h in hits] == ["headline 'x'"] and hits[0][1] == 2.0


# ---- mother + child cast (references/kids-mode.md): her face high, a toddler's face low in the frame
MOM = [250, 180, 400, 330, 1]
KID = [300, 820, 400, 920, 1]


def test_pick_faces_keeps_the_childs_verified_face_and_drops_an_eyeless_hand():
    cands = [(250, 180, 150, 150, 0.85, 2), (300, 820, 100, 100, 0.8, 1), (100, 600, 120, 120, 0.95, 0)]
    assert pc.pick_faces(cands) == [MOM, KID]
    assert pc.pick_faces([(250, 180, 150, 150, 0.85, 2), (255, 185, 140, 140, 0.8, 1)]) == [MOM]  # same face twice
    assert pc.pick_faces([(10, 10, 100, 100, 0.1, 2)]) == []
    assert pc.primary([[MOM, KID], [], None]) == [MOM, None, None]


def test_heads_all_adds_the_child_head_beside_hers():
    sets = [[MOM, KID]] * 6 + [[MOM]] * 2
    hs = pc.heads_all(sets)
    assert len(hs) == 2 and hs[1][1] > 700                             # the child's head, low in the frame
    assert len(pc.heads_all([[MOM, KID]] + [[MOM]] * 7)) == 1          # one stray sample is not a head


def test_pill_band_child_head_blocks_the_slot_a_solo_head_left_free():
    width = lambda f: 200
    kid_in_band = [210, 150, 330, 270, 1]                              # child held up beside her face
    sets = [[[420, 150, 560, 290, 1], kid_in_band]] * 6
    solo = pc.slot_all(pc.head_boxes(pc.primary(sets)), width)
    both = pc.slot_all(pc.heads_all(sets), width)
    assert solo != both
    if both is not None and both[0] is not None:
        assert both[0] + 200 <= pc.heads_all(sets)[1][0] or both[0] >= pc.heads_all(sets)[1][2]


def test_overlay_hits_reads_every_face_of_a_sample():
    sets = [[MOM, KID]] * 8
    sub = ("sub 'x'", 0.0, 1.5, (240, 830, 480, 900))
    assert [h[0] for h in pc.overlay_hits(sets, [sub])] == ["sub 'x'"]
    assert pc.overlay_hits(pc.primary(sets), [sub]) == []              # the single-face series misses the child
