"""What the ten people share: they remember you and each other, they see what happens, and one who falls is gone everywhere."""
from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401
from web.folk import PEOPLE, mind
from web.toys.life import SOULS


def test_there_are_ten_and_each_has_a_file():
    assert set(PEOPLE) == set(SOULS)


def test_who_sees_you_hurt_somebody_thinks_less_of_you_and_who_does_not_see_it_does_not(scene):  # noqa: F811
    g, w, (cook, post, far) = scene("cook", ("post", 0, 2), ("horn", 0, 40))
    mind(g, "post")["cook"], mind(g, "post")["you"], mind(g, "horn")["you"] = 1, 0, 0
    g.went = {}
    if not PEOPLE["cook"].caught(w, cook, None, True):
        LIFE.blown(g, {cook["at"]: (5, 1, 0, False)})
        turn(g)
        assert mind(g, "post")["you"] == -1 and mind(g, "horn")["you"] == 0


def test_one_who_hates_you_keeps_away_and_offers_nothing(scene):  # noqa: F811
    g, w, (f,) = scene(("cook", 1, 0))
    f["want"] = ["matter", 0]
    assert any(o.startswith("Give the cook") for o in offers(g))
    mind(g, "cook")["you"] = -2
    assert not offers(g)
    turn(g)
    assert w.gap(f["at"], w.me) > 1


def test_who_falls_in_one_world_is_gone_from_the_others(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    g.folk_gone = ["horn"]
    turn(g)
    assert not LIFE.at(g)["folk"]


def test_a_mark_of_theirs_never_shuts_you_in(scene):  # noqa: F811
    g, w, _ = scene("cook")
    every = sorted(LIFE.at(g)["floor"])
    assert not w.mark(every, 0, 5, 2) and not g.marks and not w.mark([w.me], 0, 5, 1)
    assert w.mark([(w.me[0] + 1, w.me[1])], 0, 5, 2) and g.marks


def test_only_what_you_brought_about_is_blamed_on_you(scene):  # noqa: F811
    from web.marks import CHARGE, FIRE, add
    g, w, _ = scene()
    x, y = w.me
    g.lain = {}
    add(g.marks, (x + 3, y), FIRE, 5, 1)                       # yours: laid while it was your turn
    w.lay((x + 3, y + 1), CHARGE)
    g.shown = g.ahead()
    g.enemies_act()
    assert g.last and not g.strays and g.yours                 # and so is what it set off
    g.marks.clear()
    g.yours, g.lain, g.sown = set(), {}, []
    assert w.mark([(x - 3, y)], FIRE, 5, 2)                    # somebody else's
    g.lain = dict(g.marks)
    w.lay((x - 3, y + 1), CHARGE)
    for _ in range(2):
        g.enemies_act()
    assert (x - 3, y) in g.strays and g.marks and not g.yours


def test_they_come_from_far_off_and_only_a_friend_comes_into_a_held_room(scene):  # noqa: F811
    g, w, _ = scene()
    s, far = LIFE.at(g), w.ways()
    c = max((c for c in far if c not in s["dark"] and w.gap(c, w.me) > 18), key=lambda c: (far[c][0], c))
    f = __import__("web.toys.life", fromlist=["add"]).add(s, "horn", c, want=None)
    was = far[c][0]
    for _ in range(30):
        turn(g)
    assert w.ways()[f["at"]][0] < was - 10
    # over a threshold, into a room somebody still holds
    room = {(w.me[0] + i, w.me[1] + j) for i in range(-2, 3) for j in range(-2, 3)}
    door, out = (w.me[0] + 2, w.me[1]), f["at"]
    p = next(n for n in w.about(out) if n in s["floor"] and abs(n[0] - out[0]) + abs(n[1] - out[1]) == 1)
    g.holders["x"] = __import__("types").SimpleNamespace(x=0, y=0)
    g._room, g.level.steps = lambda n: room, {p: door}
    if g.steps == {p: door}:
        for likes in (0, 1):
            mind(g, "horn")["you"], f["off"], f["at"] = likes, 99, out
            LIFE.roam(__import__("web.toys.life", fromlist=["Turn"]).Turn(g, s).begin(), f)
            assert (f["at"] in room) == bool(likes)


def test_leftover_charge_and_water_take_no_life_and_nobody_walks_on_without_one(scene):  # noqa: F811
    g, w, _ = scene()
    ground = g.system("reactions")
    for i in range(-1, 2):
        for prop in ("charged", "wet", "fire"):
            ground.add_prop(w.me[0] + i, w.me[1], prop)
    hp = g.player.hp
    for _ in range(4):
        g.wait()
    assert g.player.hp == hp and g.alive
    g.player.hp = 0
    g.wait()
    assert not g.alive
