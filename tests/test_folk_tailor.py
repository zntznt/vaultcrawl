"""The tailor: what he sews holds, he mends whoever is torn, and what he offers is what happens."""
from types import SimpleNamespace

from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401
from web.folk import mind
from web.marks import ACID, FIRE, ICE


def seams(g):
    return getattr(g.level, "sewn", ())


def things(w, *at):
    out = []
    for x, y, e in at:
        out.append((w.me[0] + x, w.me[1] + y))
        assert w.lay(out[-1], e)
    return out


def foe(g, w, x, y, **more):
    a = SimpleNamespace(**dict(dict(name="Bellows of Iron", x=w.me[0] + x, y=w.me[1] + y, hp=5, max_hp=18, awake=True, allegiance="monster", faction="iron", is_boss=False, open=0, wind=None, commit=0, tying=False), **more))
    g.actors.append(a)
    return a


def until(g, ok, most=60):
    for n in range(most):
        turn(g)
        if ok():
            return n
    raise AssertionError("never")


def test_he_sews_two_loose_things_together_and_what_goes_off_at_one_goes_off_at_the_other(scene):  # noqa: F811
    g, w, (f,) = scene(("tailor", 2, 1))
    a, b = things(w, (3, -3, FIRE), (3, 3, ICE))
    until(g, lambda: seams(g))
    assert set(seams(g)[0]) == {a, b} and g.law.sewn == seams(g) and f["reel"] == 1
    assert w.mark([a], ACID, 5, 1)
    assert g.ahead()[0][b][0] >= 5                 # and everybody can see it coming
    mind(g, "tailor")["you"] = 0
    g._tick()
    assert not seams(g)
    LIFE.tidings(w)
    assert mind(g, "tailor")["you"] == -1          # that was his work


def test_when_the_thing_at_one_end_is_gone_he_takes_the_thread_back_and_blames_the_man_with_the_map(scene):  # noqa: F811
    g, w, (f, c) = scene(("tailor", 2, 1), ("chart", -3, 3))
    a, b = things(w, (3, -3, FIRE), (3, 3, ICE))
    mind(g, "tailor")["chart"] = 0
    until(g, lambda: seams(g))
    had = f["reel"]
    w.lift(a)                                      # a rat would do
    until(g, lambda: not seams(g))
    assert f["reel"] == had + 1 and mind(g, "tailor")["chart"] == -1


def test_in_a_fight_he_goes_to_whoever_is_torn_people_first_and_does_not_ask_whose_side(scene):  # noqa: F811
    g, w, (f, cook) = scene(("tailor", 1, 1), ("cook", 4, 1))
    a = foe(g, w, 4, -2)
    cook["hurt"], f["reel"] = 1, 3
    until(g, lambda: "hurt" not in cook, 20)
    assert a.hp == 5
    until(g, lambda: a.hp == 9, 20)
    assert f["reel"] <= 1
    f["reel"], mind(g, "tailor")["iron"] = 3, -1   # they tore a seam of his
    for _ in range(12):
        turn(g)
    assert a.hp == 9


def test_what_he_thinks_of_you_decides_whom_he_sews(scene):  # noqa: F811
    for likes in (2, -1):
        g, w, (f,) = scene(("tailor", 2, 0))
        a = foe(g, w, 4, 0)
        g.player.hp, mind(g, "tailor")["you"] = 10, likes
        for _ in range(8):
            turn(g)
        assert (g.player.hp > 10, a.hp > 5) == (likes == 2, likes == -1)


def test_what_he_offers_is_what_happens(scene):  # noqa: F811
    g, w, (f,) = scene(("tailor", 1, 0))
    g.player.hp = g.player.max_hp - 3
    words, do = next((k, o[5]) for k, o in offers(g).items() if "sew you up" in k)
    assert "3 life, for 1 of his 2 threads" in words
    do()
    assert g.player.hp == g.player.max_hp and f["reel"] == 1
    w.bag.add({"scrap": 2})
    had = w.bag.total()
    next(o[5] for k, o in offers(g).items() if "Give the tailor 2 matter" in k)()
    assert w.bag.total() == had - 2 and f["reel"] == 2 and mind(g, "tailor")["you"] == 1
    f["hurt"] = 1
    next(o[5] for k, o in offers(g).items() if "his own back" in k)()
    assert "hurt" not in f and mind(g, "tailor")["you"] == 2
    a = foe(g, w, 3, 1, wind=[(0, 0)])
    next(o[5] for k, o in offers(g).items() if "tack Bellows to the floor" in k)()
    assert a.open == 3 and a.wind is None and f["reel"] == 0


def test_the_same_turns_end_the_same(scene):  # noqa: F811
    def go():
        g, w, folk = scene(("tailor", 2, 1), ("scarf", -2, 2), ("chart", 3, 2), ("rat", -3, -2))
        for o in folk:
            o.setdefault("far", o["home"])
        things(w, (3, -3, FIRE), (3, 3, ICE), (-3, 3, ACID))
        for _ in range(80):
            turn(g)
        return folk, seams(g)
    assert go() == go()


def test_a_seam_torn_out_of_his_sight_is_gone_from_the_law_and_your_own_stitch_is_not_his(scene):  # noqa: F811
    g, w, _ = scene()                              # he is not even here
    a, b = (w.me[0] + 3, w.me[1]), (w.me[0] + 3, w.me[1] + 2)
    g.level.sewn = ((a, b),)
    g._legislate()
    assert w.mark([a], FIRE, 5, 1)
    g._tick()
    g._legislate()
    assert not seams(g) and not g.law.sewn and LIFE.at(g).pop("news")
    g.level.toys["brews"] = {"stitch": [a, b, 3]}
    g.level.sewn = ((a, b),)
    g._legislate()
    assert w.mark([a], FIRE, 5, 1)
    g._tick()
    assert not LIFE.at(g).get("news")
