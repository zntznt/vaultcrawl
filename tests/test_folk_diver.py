"""The diver: what lies about has sunk, and whatever is beside him when he goes down goes with him."""
from types import SimpleNamespace as N

from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401
from web.folk import PEOPLE, mind
from web.marks import CHARGE, FIRE, ICE

HIM = PEOPLE["diver"]


def at_home(g, w, f, x=8, y=0):
    """A shore of his, some steps off, and he in his hole."""
    c = min((c for c in HIM.ground(w, f, 5)), key=lambda c: (w.gap(c, (w.me[0] + x, w.me[1] + y)), c))
    f.update(shore=c, pose="hole", t=2, heap=[])
    return c


def foe(at):
    return N(x=at[0], y=at[1], awake=True, allegiance="monster", hp=5, faction=None, id=99, name="Somebody of There", is_boss=False)


def test_what_lies_far_from_his_shore_ends_up_on_it(scene):  # noqa: F811
    g, w, (f,) = scene(("diver", 3, 0))
    far = max((c for c in HIM.ground(w, f, 6, 9) if w.gap(c, w.me) > 3), key=lambda c: (len(w.field(c, 40)), c))
    assert w.lay(far, FIRE)
    ends, shores = [], []
    for _ in range(40):
        turn(g)
        shores.append(f.get("shore"))
        ends.append(next(iter(g.loads)))
    first = next(i for i, c in enumerate(ends) if c != far)
    assert g.loads[ends[-1]] == FIRE and w.gap(ends[first], shores[first]) <= 2 and shores[first] in g.wet()


def test_when_the_ground_is_marked_he_takes_whoever_stands_beside_him(scene):  # noqa: F811
    g, w, (f, cook, far) = scene(("diver", 3, 0), ("cook", 4, 0), ("post", -4, 0), only="diver")
    to, was = at_home(g, w, f, 12), far["at"]
    a = foe((f["at"][0], f["at"][1] + 1))
    g.actors.append(a)
    w.mark([f["at"], cook["at"]], FIRE, 5, 2)
    turn(g)
    beside = [w.gap(c, to) <= 2 for c in (f["at"], cook["at"])]
    assert beside == [True, True] and w.gap((a.x, a.y), to) <= (2 if w.gap(w.me, to) > 3 else 99) and far["at"] == was
    turn(g)
    assert mind(g, "cook")["diver"] > 0                # that was help


def test_the_offer_says_where_you_come_up_and_there_you_come_up(scene):  # noqa: F811
    g, w, (f,) = scene(("diver", 1, 0))
    at_home(g, w, f)
    was = g.player.x, g.player.y
    [words] = offers(g)
    n = int(words.split("come up ")[1].split()[0])
    offers(g)[words][5]()
    now = g.player.x, g.player.y
    assert n == w.gap(was, now) > 2 and w.gap(now, f["at"]) <= 2 and not offers(g)


def test_he_counts_his_heap_and_what_he_does_not_see_he_does_not_know(scene):  # noqa: F811
    g, w, (f,) = scene(("diver", 1, 0))
    f.update(shore=f["at"], t=9)
    w.lay((w.me[0], w.me[1] + 1), FIRE)
    turn(g)
    assert mind(g, "diver")["you"] == 1                # you put it there
    w.lift((w.me[0], w.me[1] + 1))
    turn(g)
    assert mind(g, "diver")["you"] == 0
    w.lay((w.me[0], w.me[1] + 1), FIRE)
    f["heap"], f["pose"], f["t"] = [(w.me[0], w.me[1] + 1)], "under", 3
    w.lift((w.me[0], w.me[1] + 1))
    turn(g)
    assert mind(g, "diver")["you"] == 0


def test_somebody_he_likes_is_fetched_out_of_trouble(scene):  # noqa: F811
    for mood in (1, 2):
        g, w, (f,) = scene(("diver", 4, 0))
        mind(g, "diver")["you"] = mood
        g.actors.append(foe((w.me[0] - 2, w.me[1])))
        for _ in range(3):
            turn(g)
        assert (f["pose"] == "hole" and w.gap(f["at"], w.me) == 1 and bool(offers(g))) == (mood == 2)


def test_cold_does_nothing_to_him_and_under_the_floor_only_a_charge_does(scene):  # noqa: F811
    def hit(pose, e):
        g, w, (f,) = scene("diver")
        f["pose"], g.went = pose, {}
        g.last = {f["at"]: (tuple(5 * (i == e) for i in range(6)), 1, 0)}
        LIFE.blown(g, {f["at"]: (5, 1 << e, 0, False)})
        return bool(f.get("hurt"))
    assert [hit("", ICE), hit("", FIRE), hit("under", FIRE), hit("under", CHARGE)] == [False, True, False, True]


def test_he_brings_the_cook_a_fish_and_never_comes_up_beside_the_horn(scene):  # noqa: F811
    g, w, (f, cook) = scene(("diver", 2, 0), ("cook", -3, 0))
    f["trip"] = 2
    for _ in range(12):
        turn(g)
    assert any(d["k"] == "fish" for d in LIFE.at(g)["drops"])
    g, w, (f, horn) = scene(("diver", 2, 0), ("horn", -3, 0))
    assert all(w.gap(c, horn["at"]) > 4 for c in HIM.ground(w, f))


def test_he_keeps_no_more_than_three_holes_and_goes_the_same_way_twice(scene):  # noqa: F811
    def run():
        g, w, (f,) = scene(("diver", 3, 0))
        dry, out = len(g.wet()), []
        for _ in range(90):
            turn(g)
            out.append((f["at"], f["pose"], f["t"]))
        assert len(g.wet()) - dry <= 3
        return out
    one = run()
    assert one == run() and len({c for c, _, _ in one}) > 2


def test_on_dry_ground_he_can_only_walk_off_what_is_coming(scene):  # noqa: F811
    g, w, (f,) = scene(("diver", 3, 0))
    f.update(shore=f["at"], t=9)
    was = f["at"]
    w.mark([was], FIRE, 5, 2)
    assert not any(c in g.wet() for c in (was, *w.about(was)))
    turn(g)
    assert w.gap(was, f["at"]) == 1 and f["at"] not in g.marks


def test_the_offer_never_leaves_you_on_a_marked_square(scene):  # noqa: F811
    g, w, (f,) = scene(("diver", 1, 0))
    shore = at_home(g, w, f)
    w.mark([shore, *w.about(shore)], FIRE, 5, 2)
    [words] = offers(g)
    offers(g)[words][5]()
    at = g.player.x, g.player.y
    assert at not in g.marks and f["at"] not in g.marks
