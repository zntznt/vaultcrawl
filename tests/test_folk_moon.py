"""The paper moon: what is loose comes to it, marks as well, and it is full when somebody looks."""
from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401
from web.folk import PEOPLE, mind
from web.marks import CHARGE, FIRE, ICE, LIGHT, WATER, add

MOON = PEOPLE["moon"]


def at_its_place(g, w, f):
    f["spot"] = f["at"]
    g.level.pools = set()
    return lambda x, y: (w.me[0] + x, w.me[1] + y)


def crystal(g, c, e):
    g.system("structures").crystals[c], g.level.bodies[c] = 0, e


def mark(g, c, e, n=5, fuse=4):
    add(g.marks, c, e, n, fuse)


def test_what_is_loose_creeps_up_to_it_and_stays_when_it_has_gone(scene):  # noqa: F811
    g, w, (f,) = scene(("moon", -3, 0))
    c = at_its_place(g, w, f)
    crystal(g, c(1, 1), WATER)
    crystal(g, c(-3, 3), CHARGE)
    g.level.pools.add(c(3, 0))
    seen = left = 0
    for _ in range(20):
        turn(g)
        if f.get("look") and not seen:
            seen, saw, light = 1, f["saw"], LIGHT in g.level.bodies.values()
            assert all(w.gap(p, f["at"]) <= 3 for p in g.level.pools) and len(g.level.pools) >= 3      # the crystal of water ran out there
        if seen and not f.get("look") and not left:
            left = [k for k in g.level.bodies if w.gap(k, c(-3, 0)) <= 2]
    assert seen and saw and light and f["at"] != c(-3, 0)
    assert left


def test_it_fills_twice_as_fast_when_you_look_and_thinks_well_of_you(scene):  # noqa: F811
    def turns(still):
        g, w, (f,) = scene(("moon", 3, 0))
        at_its_place(g, w, f)
        g.level.pools.add(f["at"])
        for n in range(1, 30):
            if not still:
                LIFE.at(g)["me"] = (0, 0)      # as if you had just come
            turn(g)
            if f.get("look"):
                return n, mind(g, "moon")["you"]
    (quick, liked), (slow, not_) = turns(True), turns(False)
    assert quick < slow and liked == 1 and not_ == 0


def test_the_man_with_the_map_is_as_good_as_you(scene):  # noqa: F811
    g, w, (f, him) = scene(("moon", 3, 0), ("chart", 3, 3))
    assert MOON.watched(w, f) == "chart"


def test_it_goes_where_the_diver_is(scene):  # noqa: F811
    g, w, (f, her) = scene(("moon", -4, 0), ("diver", 4, 0))
    g.level.pools = set()
    assert w.gap(MOON.place(w, f), her["at"]) <= 3


def test_fire_beside_it_sends_it_off(scene):  # noqa: F811
    g, w, (f,) = scene(("moon", 3, 0))
    c = at_its_place(g, w, f)
    crystal(g, c(4, 0), FIRE)
    turn(g)
    assert f["spot"] != c(3, 0) and f["been"]


def test_what_you_take_from_its_feet_it_minds(scene):  # noqa: F811
    g, w, (f,) = scene(("moon", 1, 0))
    at_its_place(g, w, f)
    f["kept"], g.held = [w.me], LIGHT
    turn(g)
    assert mind(g, "moon")["you"] == -1


def test_marks_creep_up_to_it_but_not_fire_and_not_onto_you(scene):  # noqa: F811
    g, w, (f,) = scene(("moon", 4, 0))
    c = at_its_place(g, w, f)
    mark(g, c(1, 0), ICE)
    mark(g, c(4, 3), CHARGE)
    mark(g, c(4, -3), FIRE)
    turn(g)
    assert set(g.marks) == {c(2, 0), c(4, 2), c(4, -3)} and f["at"] == c(4, 0)
    turn(g)
    turn(g)
    assert set(g.marks) == {c(3, 0), c(4, 1), c(4, -3)}


def test_for_a_friend_it_reaches_further_and_for_somebody_it_minds_not_at_all(scene):  # noqa: F811
    for you, there in ((2, 1), (0, 0), (-1, 0)):
        g, w, (f,) = scene(("moon", 5, 0))
        c = at_its_place(g, w, f)
        mind(g, "moon")["you"] = you
        mark(g, w.me, ICE)
        turn(g)
        assert set(g.marks) == {c(there, 0)}


def test_paper_goes_into_the_water_when_there_is_fire(scene):  # noqa: F811
    g, w, (f,) = scene(("moon", 3, 0))
    c = at_its_place(g, w, f)
    g.level.pools = {c(3, 2)}
    mark(g, c(4, 0), FIRE)
    turn(g)
    turn(g)
    assert f["at"] == c(3, 2)


def test_light_fills_it_and_does_not_hurt_it(scene):  # noqa: F811
    g, w, (f,) = scene(("moon", 3, 0))
    for e, hurt in ((LIGHT, None), (ICE, 1)):
        g.last, g.went = {f["at"]: (tuple(5 * (i == e) for i in range(6)), 1, 99)}, {}
        LIFE.blown(g, {f["at"]: (5, 1 << e, 0, False)})
        assert f.get("hurt") == hurt and f["fill"] == 5


def test_it_turns_its_back_for_a_friend_and_as_many_marks_go_as_it_said(scene):  # noqa: F811
    g, w, (f,) = scene(("moon", 1, 0))
    c = at_its_place(g, w, f)
    mark(g, w.me, ICE, fuse=1)
    mark(g, c(1, 2), CHARGE)
    assert not [o for o in offers(g) if "turn its back" in o]
    mind(g, "moon")["you"] = 2
    said = next(o for o in offers(g) if "turn its back" in o)
    assert "2 marks go up to 2 tiles" in said
    offers(g)[said][5]()
    assert set(g.marks) == {c(-2, 0), c(1, 4)} and f["rest"] == 30


def test_a_crystal_of_light_fills_it_at_once(scene):  # noqa: F811
    g, w, (f,) = scene(("moon", 1, 0))
    c = at_its_place(g, w, f)
    crystal(g, c(-4, 0), CHARGE)
    g.held = LIGHT
    said = next(o for o in offers(g) if "crystal of light" in o)
    offers(g)[said][5]()
    assert g.held is None and f["look"] and c(-4, 0) not in g.level.bodies and CHARGE in g.level.bodies.values()


def test_same_moves_same_end(scene):  # noqa: F811
    def end():
        g, w, (f, her) = scene(("moon", -3, 0), ("diver", 4, 2))
        g.level.pools = {(w.me[0] + i, w.me[1] + 3) for i in range(-3, 4)}
        crystal(g, (w.me[0] + 2, w.me[1] - 2), WATER)
        for _ in range(40):
            turn(g)
        return f["at"], sorted(g.level.pools), sorted(g.level.bodies.items()), dict(mind(g, "moon"))
    assert end() == end()
