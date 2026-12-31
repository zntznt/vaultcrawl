"""Keepers that are too much for you as you are: who carries what, what shows before you go in, and that you can always do without them."""
import pytest

from tests.test_relight import play  # noqa: F401
from web.heavy import BURDENS
from web.relight import LAMPS, LAND
from web.toys import TOYS
from web.toys.heavy import know

HEAVY = next(t for t in TOYS if t.name == "heavy")


def test_every_burden_says_what_it_is():
    assert len(BURDENS) == 8 and all(b.name == k and b.word and b.rule.endswith(".") and b.sign.endswith(".") for k, b in BURDENS.items())


def test_there_are_a_few_and_you_can_do_without_them(play):  # noqa: F811
    g = play().game
    met = 0
    for r in g.m["regions"]:
        if r["still"]:
            continue
        g._go(LAND + r["id"])
        those = [a for a in g.holders.values() if getattr(a, "burden", "")]
        met += len(those)
        assert len({a.burden for a in those}) == len(those) and len(g.holders) - len(those) >= min(LAMPS, max(2, len(g.holders) - 1))
        assert r["id"] == g.last_region or g.lamps().get(r["id"], (0, 0))[1] <= len(g.region_rooms[r["id"]]) - len(those), "the way down asks for a room you cannot be asked for"
        assert all(a.danger >= 3 and BURDENS[a.burden].word in a.name for a in those)
        assert not (on := play_onward(g)) or not getattr(on, "burden", "")
    assert met


def play_onward(g):
    near = g._reach((g.player.x, g.player.y))
    return min((a for a in g.holders.values() if (a.x, a.y) in near and not getattr(a, "burden", "")), key=lambda a: near[a.x, a.y], default=None)


def test_a_sign_first_and_the_rule_once_you_know(play):  # noqa: F811
    g = play().game
    a = next(a for a in g.holders.values() if getattr(a, "burden", ""))
    door = HEAVY.at(g)["doors"][a.source]
    g._eyes = set()
    assert HEAVY.show(g, set()) is None
    o = next(o for o in HEAVY.show(g, {tuple(door)})["list"] if o["note"] == a.source)
    assert o["sign"] and "rule" not in o and "at" not in o
    assert know(g, a) and not know(g, a)
    o = next(o for o in HEAVY.show(g, {tuple(door)})["list"] if o["note"] == a.source)
    assert o["rule"] == BURDENS[a.burden].rule


def test_its_room_gives_twice(play):  # noqa: F811
    g = play().game
    a, b = (next(a for a in g.holders.values() if bool(getattr(a, "burden", "")) == is_) for is_ in (True, False))
    for x, n in ((a, 2), (b, 1)):
        g.fx = []
        was = dict(g.boons)
        g._relight(x.source, (x.x, x.y))
        f = next(f for f in g.fx if f["t"] == "relit" and f["note"] == x.source)
        assert g.boons[f["got"]] - was.get(f["got"], 0) == n


@pytest.mark.parametrize("k", sorted(BURDENS))
def test_the_page_gets_something_plain(play, k):  # noqa: F811
    import json
    g = play().game
    a = next(iter(sorted(g.holders.items())))[1]
    a.__dict__.pop("burden", None)
    HEAVY.load(g, a, k, set(g._room(a.source)))
    know(g, a)
    a.awake = True
    g._eyes = {(a.x, a.y)}
    json.dumps(HEAVY.show(g, set(g._eyes)))
    assert g.takes(a, 5, "blow") >= 0


def test_it_does_not_go_on_for_ever(play):  # noqa: F811
    """Attack after attack without a dent: it says so, strikes wider, and throws you out. A new wound begins the count again, and leaving ends it."""
    from tests.test_relight import arena
    from web.heavy import Burden
    from web.toys.heavy import ENOUGH
    g, a, at = arena(play)
    a.burden, a.low, BURDENS["none"] = "none", a.hp, Burden()
    try:
        g.player.hp = g.player.max_hp = 30
        for n in range(1, ENOUGH):
            a.open = 3
            HEAVY.over(g, a)
            assert a.stir == n and a.open == max(1, 3 - n // 2) and bool(HEAVY.warn(g, n)) == (n > 1)
        one = {(a.x + 2, a.y): 0}
        g._room = lambda name: set()
        assert HEAVY.wider(g, a, one) == one           # you are out of its room: it lets you go
        g._room = lambda name: {(g.player.x, g.player.y)}
        assert len(HEAVY.wider(g, a, one)) > 5 and "none" in g.heavy_known
        a.hp -= 1
        HEAVY.over(g, a)
        assert a.stir == 0 and HEAVY.wider(g, a, one) == one
        a.hp += 1                                      # it mends, and the same wound again is no news
        HEAVY.over(g, a)
        a.hp -= 1
        HEAVY.over(g, a)
        assert a.stir == 2
        a.stir = ENOUGH - 1
        HEAVY.over(g, a)
        assert g.player.hp == 24 and g.flesh["ill"]["legs"]["bad"] == 1 and not a.awake and a.hp == a.max_hp and a.stir == 0
    finally:
        del BURDENS["none"]


def test_the_page_never_says_strike_where_a_blow_does_nothing(play):  # noqa: F811
    s = play()
    g = s.game
    a = next(a for a in g.holders.values() if not getattr(a, "burden", ""))
    a.awake, a.open, s.due = True, 2, {}
    assert not s.actor(a)["firm"]
    H = next(t for t in TOYS if t.name == "heavy")
    H.load(g, a, "scale", set(g._room(a.source)))
    a.awake, a.open = True, 2
    assert s.actor(a)["firm"]


def test_a_dog_that_has_walked_with_you_lies_down_again(play):  # noqa: F811
    """It never barked, so it had no count of how long it is up: that ended the game."""
    from web.toys import life
    g = play().game
    L = next(t for t in TOYS if t.name == "life")
    s = L.at(g)
    f = life.add(s, "dog", next(c for c in sorted(s["floor"]) if g.actor_at(*c) is None and c != (g.player.x, g.player.y)), **{"with": 1})
    for _ in range(4):
        life.dog(life.Turn(g, s).begin(), f)
    assert f["pose"] in ("sleep", "")


def test_a_blow_that_wakes_one_that_has_grown_is_told_for_what_it_did(play):  # noqa: F811
    s = play()
    g = s.game
    a = next(a for a in g.holders.values() if not getattr(a, "burden", "") and a.kind not in ("wisp", "scribe", "revenant"))
    g._arm(a, 1)
    a.awake, a.temper, g.relit, g.fx = False, "", 14, []
    g.player.x, g.player.y = next((a.x + i, a.y + j) for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1)) if g.level.walkable(a.x + i, a.y + j))
    g.attack(g.player, a)
    assert a.max_hp > 12 and next(f for f in g.fx if f["t"] == "hit")["n"] == g.might() == a.max_hp - a.hp


def test_who_throws_you_out_leaves_you_a_way_to_walk(play):  # noqa: F811
    """The fight is over then, and so is what it left on the ground, if you could not walk out of that."""
    from web.marks import ACID, add
    from web.toys.heavy import ENOUGH
    g = play().game
    a = next(a for a in g.holders.values() if getattr(a, "burden", ""))
    g.actors[:], room, door = [a], set(g._room(a.source)), tuple(HEAVY.at(g)["doors"][a.source])
    a.awake, a.stir, a.low = True, ENOUGH - 1, a.hp
    g.player.x, g.player.y = next(c for c in sorted(room) if g.level.walkable(*c) and c != (a.x, a.y))
    far = g._reach(door)
    spot = min((c for c in far if c not in room and c not in g.steps and c not in g._gates), key=lambda c: (far[c], c))
    for c in far:                                  # acid all about, which splashes: the one clean square is where you are put
        if c != spot:
            add(g.marks, c, ACID, 1, 1)
    assert (g.ahead()[0].get(spot) or (0,))[0]
    HEAVY.throw(g, a)
    assert (g.player.x, g.player.y) == spot and g.fair()
