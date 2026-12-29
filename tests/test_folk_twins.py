"""The two in one coat: they bring together what goes together, and pull apart what is marked, themselves first."""
import random
from types import SimpleNamespace as N

from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401, F811
from web.folk import PEOPLE, mind
from web.folk.twins import lay
from web.marks import ACID, FIRE, ICE, WATER, add
from web.toys import life

US = PEOPLE["twins"]


def two(g):
    return [f for f in LIFE.at(g)["folk"] if f["k"] == "twins"]


def feels(g, red, blue):
    m = mind(g, "twins")
    m["red"], m["blue"], m["you"] = red, blue, red + blue


def foe(at):
    return N(x=at[0], y=at[1], allegiance="monster", awake=True, faction=None, hp=9, max_hp=9, kind="x", open=0)


def on(w, x, y=0):
    return w.me[0] + x, w.me[1] + y


def test_they_bring_a_crystal_to_one_that_goes_with_it(scene):  # noqa: F811
    g, w, (f,) = scene(("twins", 1, -1))
    f["e"] = None
    lay(w, on(w, 2, 2), FIRE), lay(w, on(w, -3, 3), ICE)
    for _ in range(25):
        turn(g)
    at = sorted(w.shards)
    assert len(at) == 2 and w.gap(*at) == 1 and {g.loads[c] for c in at} == {FIRE, ICE} and f["e"] is None


def test_what_undoes_each_other_is_never_laid_together(scene):  # noqa: F811
    g, w, (f,) = scene(("twins", 1, -1))
    f.update(e=None, found=99)
    lay(w, on(w, 2, 2), FIRE), lay(w, on(w, -3, 3), WATER)
    for _ in range(25):
        turn(g)
    assert sorted(w.shards) == sorted([on(w, 2, 2), on(w, -3, 3)])


def test_a_mark_under_them_goes_two_ways_and_so_do_they(scene):  # noqa: F811
    g, w, (f,) = scene(("twins", 3, 0))
    c = f["at"]
    add(g.marks, c, FIRE, 4, 3), add(g.marks, c, ICE, 3, 3)
    turn(g)
    assert c not in g.marks and len(g.marks) == 2 and sorted(m[0] for m in g.marks.values()) == [(0, 0, 0, 3, 0, 0), (4, 0, 0, 0, 0, 0)]
    assert len(two(g)) == 2 and all(o["at"] not in g.marks for o in two(g)) and [o["half"] for o in two(g)] == ["red", "blue"]
    g.marks = {}
    for _ in range(12):
        turn(g)
    assert len(two(g)) == 1 and not f.get("half")


def test_the_red_one_leaves_what_it_has_in_the_pocket_beside_a_creature(scene):  # noqa: F811
    g, w, (f,) = scene(("twins", 0, 3))
    f["e"] = FIRE
    a = foe(on(w, 0, -2))
    US.part(w, f, spots=(on(w, 1, 1), on(w, -2, 3)))
    for _ in range(4):
        US.danger(w, f, [a])
    assert f["e"] is None and [w.gap(c, (a.x, a.y)) for c in w.shards] == [1]


def test_the_second_wound_takes_one_and_the_other_brings_things_to_where_it_was(scene):  # noqa: F811
    g, w, (f, post) = scene(("twins", 2, 0), ("post", 0, 2))
    f["hurt"], f["e"], g.went, c = 1, None, {}, f["at"]
    mind(g, "post")["you"] = 0
    LIFE.blown(g, {c: (5, 1, 0, False)})
    assert two(g) == [f] and g.twins_lone == "blue" and "twins" not in g.__dict__.get("folk_gone", [])
    lay(w, on(w, -3, -3), FIRE)
    turn(g)
    assert mind(g, "post")["you"] < 0 and mind(g, "twins")["you"] == -2
    feels(g, 0, 0)             # or it would keep away from you, and nothing else
    for _ in range(25):
        turn(g)
    assert w.gap(next(iter(w.shards)), c) <= 2
    LIFE.blown(g, {f["at"]: (5, 1, 0, False)})
    assert not two(g) and g.folk_gone == ["twins"]


def test_who_fell_elsewhere_is_not_here_either(scene):  # noqa: F811
    g, w, (f,) = scene(("twins", 2, 0))
    US.part(w, f, "red", None, 9)
    g.twins_lone = "blue"
    turn(g)
    assert [o["half"] for o in two(g)] == ["blue"]


def test_one_goes_to_the_horn_player_with_a_present_and_the_other_stays_away(scene):  # noqa: F811
    g, w, (f, horn) = scene(("twins", -3, 0), ("horn", 4, 0))
    PEOPLE["horn"].live = lambda w, f: True
    try:
        f["e"], had = FIRE, mind(g, "horn")["twins"]
        for _ in range(12):
            turn(g)
            if len(two(g)) == 2 and w.shards:
                break
        red, blue = two(g)
        assert w.gap(red["at"], horn["at"]) <= 2 < w.gap(blue["at"], horn["at"]) and g.level.bodies[next(iter(w.shards))] == FIRE
        turn(g)
        assert mind(g, "horn")["twins"] > had
    finally:
        del PEOPLE["horn"].live


def test_your_crystal_is_laid_beside_theirs_here(scene):  # noqa: F811
    g, w, (f,) = scene(("twins", 1, 0))
    f["e"], g.held = FIRE, ICE
    o = next(o for words, o in offers(g).items() if "beside their fire" in words)
    o[5]()
    at = sorted(w.shards)
    assert len(at) == 2 and w.gap(*at) == 1 and g.held is None and f["e"] is None and mind(g, "twins")["blue"] == 1


def test_they_pull_the_mark_from_under_you_as_they_said(scene):  # noqa: F811
    g, w, (f,) = scene(("twins", 1, 0))
    add(g.marks, w.me, FIRE, 5, 2), add(g.marks, w.me, ACID, 2, 2)
    assert not offers(g)
    feels(g, 2, 0)
    words, o = next(iter(offers(g).items()))
    o[5]()
    way = {"east": (2, 0), "west": (-2, 0), "south": (0, 2), "north": (0, -2)}
    for e, said in ((FIRE, "5 fire two squares "), (ACID, "2 acid two squares ")):
        c = on(w, *way[words.split(said)[1].split(".")[0].split(",")[0]])
        assert g.marks[c][0][e] and w.me not in g.marks
    assert w.me not in g.threat() and g.fair() and mind(g, "twins")["blue"] == -1


def test_they_think_differently_of_you(scene):  # noqa: F811
    g, w, (f, post) = scene(("twins", 2, 0), ("post", 0, 2))
    w.news("hurt", "you", "post", post["at"])
    turn(g)
    m = mind(g, "twins")
    assert m["red"] == 1 and m["blue"] == -2 and m["you"] == -1


def test_same_moves_same_end(scene):  # noqa: F811
    ends = []
    for _ in range(2):
        g, w, _ = scene(("twins", 1, 0), ("horn", 4, 1), ("cage", -4, 1), room=4)
        rng = random.Random(3)
        for e in range(6):
            lay(w, on(w, rng.randint(-4, 4), rng.randint(-4, 4)), e)
        for _ in range(60):
            turn(g)
        ends.append(repr((sorted(g.loads.items()), LIFE.at(g)["folk"], sorted(mind(g, "twins").items()))))
    assert ends[0] == ends[1] and life
