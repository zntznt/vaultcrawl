"""The woman with the cage: whom she takes in, what she shuts away, and what comes of opening it."""
from types import SimpleNamespace as N

from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401
from web.folk import mind
from web.marks import CHARGE, FIRE, ICE
from web.toys import life


def small(g, k, at, **more):
    s = LIFE.at(g)
    s["folk"].insert(0, life.add(s, k, at, **more))
    s["folk"].pop()
    return s["folk"][0]


def by(w, x, y):
    return w.me[0] + x, w.me[1] + y


def shut_in(f, *kind):
    f["in"] = list(kind)


def test_she_carries_a_small_one_home_and_a_crystal_away_from_it(scene):  # noqa: F811
    g, w, (f,) = scene(("cage", -3, 0))
    a = small(g, "owl", by(w, 3, 0))
    turn(g)
    fold = f["fold"]
    w.lay((a["at"][0], a["at"][1] + 1), CHARGE)
    for _ in range(60):
        turn(g)
        if a.get("kept") and not w.shards.keys() & {c for c in w.shards if w.gap(c, fold) <= 2} and not f["in"]:
            break
    assert a in w.folk and a.get("kept") and w.gap(a["at"], fold) <= 5
    assert not any(w.gap(c, fold) <= 1 for c in w.shards)


def test_with_nobody_to_keep_she_sits_by_a_crystal_and_then_gives_it_up(scene):  # noqa: F811
    g, w, (f,) = scene(("cage", -3, 0))
    turn(g)
    w.lay(by(w, 1, 1), ICE)
    seen = set()
    for _ in range(70):
        turn(g)
        seen.add(f["in"][0] if f.get("in") else "egg on the straw" if f.get("egg") in w.shards else "")
    assert {"egg", "egg on the straw", "crystal"} <= seen and ICE in {*g.level.bodies.values(), *(f.get("in") or ())[1:]}


def test_she_shuts_in_the_mark_under_a_small_one_and_only_one(scene):  # noqa: F811
    g, w, (f,) = scene(("cage", 1, 1))
    small(g, "hen", by(w, 2, 1))
    w.mark([by(w, 2, 1), by(w, -3, -3)], FIRE, 5, 2)
    turn(g)
    assert by(w, 2, 1) not in g.marks and by(w, -3, -3) in g.marks and f["in"] == ["mark", [5, 0, 0, 0, 0, 0]]
    w.mark([by(w, 2, 1)], FIRE, 5, 2)
    turn(g)
    assert by(w, 2, 1) in g.marks


def test_whom_she_likes_most_comes_before_what_is_in_the_cage(scene):  # noqa: F811
    for much, left in ((0, True), (2, False)):
        g, w, (f,) = scene(("cage", 1, 0))
        mind(g, "cage")["you"] = much
        shut_in(f, "animal", dict(id=90, k="hen", at=(0, 0), home=(0, 0), pose=""))
        g.marks = {w.me: ((4, 0, 0, 0, 0, 0), 2, 0)}
        turn(g)
        assert (w.me in g.marks) is left and any(a["k"] == "hen" for a in w.folk) is not left


def test_she_saves_the_cook_who_thinks_better_of_her_but_not_the_postman(scene):  # noqa: F811
    for k, helped in (("cook", 1), ("post", 0)):
        g, w, (f, o) = scene(("cage", 1, 0), (k, 2, 0))
        mind(g, k)["cage"] = 0
        g.marks = {o["at"]: ((4, 0, 0, 0, 0, 0), 2, 0)}
        LIFE.panic(w)
        assert (f.get("in") is not None) == bool(helped)
        LIFE.tidings(w)
        assert (mind(g, k)["cage"] > 0) == bool(helped)


def test_fire_goes_to_the_cook_and_not_on_the_heap(scene):  # noqa: F811
    g, w, (f, cook) = scene(("cage", -2, 0), ("cook", 3, 0), only="cage")
    shut_in(f, "crystal", FIRE)
    for _ in range(12):
        if f.get("in"):
            turn(g)
    assert any(w.gap(c, cook["at"]) <= 4 and g.level.bodies[c] == FIRE for c in w.shards)


def test_opened_where_you_stand_it_goes_off_there_with_what_it_had_and_when_it_said(scene):  # noqa: F811
    g, w, (f,) = scene(("cage", 1, 0))
    shut_in(f, "mark", [5, 0, 3, 0, 0, 0])
    words = next(iter(offers(g)))
    assert words == "Ask her to open the cage: 5 fire and 3 charge go off where you stand, 3 turns after this one" and not g.marks
    at = w.me
    LIFE.act(g)
    g.player.x -= 4
    assert g.marks == {at: ((5, 0, 3, 0, 0, 0), 3, 0)} and not f["in"]
    for left in (1, 1, 0):
        g.wait()
        assert (at in g.marks) == bool(left)


def test_what_she_lets_out_by_herself_is_her_doing_and_not_yours(scene):  # noqa: F811
    g, w, (f, cook) = scene(("cage", -4, 0), ("cook", 4, 4))
    turn(g)
    shut_in(f, "mark", [5, 0, 0, 0, 0, 0])
    assert life.PEOPLE["cage"].let_out(w, f, by(w, -3, 3))
    cook["at"], g.went = by(w, -3, 3), {by(w, -3, 3): g.signed[by(w, -3, 3)]}
    LIFE.blown(g, {cook["at"]: (5, 1, 0, False)})
    mind(g, "cook")["you"] = mind(g, "cook")["cage"] = 0
    LIFE.tidings(w)
    assert mind(g, "cook")["cage"] < 0 and mind(g, "cook")["you"] == 0


def test_a_friend_brings_it_to_a_creature(scene):  # noqa: F811
    g, w, (f,) = scene(("cage", 1, 0))
    mind(g, "cage")["you"] = 2
    shut_in(f, "mark", [0, 0, 6, 0, 0, 0])
    assert "first creature within 3 steps of her, and 6 charge goes off there in 3 turns" in next(iter(offers(g)))
    LIFE.deeds(g)[0][5]()
    foe = N(x=w.me[0] + 3, y=w.me[1], awake=True, allegiance="monster")
    LIFE.panic(w) if g.actors.append(foe) else [life.PEOPLE["cage"].danger(w, f, [foe])]
    assert g.marks == {(foe.x, foe.y): ((0, 0, 6, 0, 0, 0), 3, 0)} and not f["in"] and not f["stays"]


def test_for_one_matter_she_lets_it_out_beside_you(scene):  # noqa: F811
    g, w, (f,) = scene(("cage", 1, 0))
    w.bag.add({"scrap": 2})
    had = w.bag.total()
    shut_in(f, "animal", dict(id=90, k="hen", at=(0, 0), home=(0, 0), pose=""))
    f["rest"] = 9
    assert "Give her 1 matter: she lets the hen out beside you" in offers(g)
    LIFE.deeds(g)[0][5]()
    assert w.bag.total() == had - 1 and w.gap(w.folk[-1]["at"], w.me) == 1 and not f["in"]


def test_when_she_is_hit_the_cage_falls_open_and_when_you_kill_a_small_one_she_minds(scene):  # noqa: F811
    g, w, (f,) = scene(("cage", 1, 0))
    shut_in(f, "crystal", ICE)
    g.went = {}
    LIFE.blown(g, {f["at"]: (5, 1, 0, False)})
    assert f["hurt"] and not f["in"] and ICE in g.level.bodies.values()
    hen = small(g, "hen", by(w, 3, 0))
    LIFE.blown(g, {hen["at"]: (5, 1, 0, False)})
    turn(g)
    turn(g)
    assert mind(g, "cage")["you"] <= -1


def test_she_never_changes_places_with_you_or_puts_anybody_on_a_mark(scene):  # noqa: F811
    g, w, (f, _) = scene(("cage", -1, 0), ("moth", 0, 0))
    here, cage = f["at"], life.PEOPLE["cage"]
    w.to = lambda *a: False
    w.free = lambda c: False
    assert not cage.go(w, f, by(w, 3, 0)) and f["at"] == here
    small(g, "hen", by(w, -2, 0))
    g.marks = {here: ((4, 0, 0, 0, 0, 0), 2, 0)}
    assert not cage.go(w, f, by(w, -4, 0)) and f["at"] == here


def test_same_moves_same_end(scene):  # noqa: F811
    ends = []
    for _ in range(2):
        g, w, (f, _) = scene(("cage", -2, 0), ("post", 3, 0))
        small(g, "rat", by(w, 3, 1), far=by(w, -2, 3))
        w.lay(by(w, 2, 2), ICE)
        for _ in range(80):
            turn(g)
        ends.append(repr([{k: v for k, v in a.items()} for a in w.folk]) + repr(sorted(g.level.bodies.items())))
    assert ends[0] == ends[1]
