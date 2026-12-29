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
