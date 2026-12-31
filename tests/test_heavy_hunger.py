"""The Starving one: it eats what lies loaded near it, and nothing hurts it but what is in its belly."""
import pytest

from tests.test_relight import arena, play  # noqa: F401
from web.heavy import BURDENS
from web.heavy.hunger import NEAR
from web.marks import ACID, CHARGE, ELEMENTS, FIRE, ICE, LIGHT, WATER, add
from web.relight import CLOCK
from web.toys import TOYS

H, B = next(t for t in TOYS if t.name == "heavy"), BURDENS["hunger"]
toy = lambda n: next(t for t in TOYS if t.name == n)  # noqa: E731


@pytest.fixture
def one(play, monkeypatch):  # noqa: F811
    """You at (x, y), and the Starving one three squares east of you in the open. Nothing lies about. It stays where it is, unless it may act."""
    def start(kind="hound", danger=3, acts=False):
        g, a, at = arena(play)
        monkeypatch.setattr(type(g), "creature_look", lambda self, b: (kind if b is a else "hound", ""))
        g.system("structures").crystals.clear(), g.system("decay").corpses.clear(), g.level.__dict__.setdefault("bodies", {}).clear()
        a.__dict__.pop("burden", None)
        H.load(g, a, "hunger", set(g._room(a.source)))
        g._arm(a, danger)
        a.awake = a.guarded = True
        g._eyes = {(a.x, a.y)}
        if not acts:
            for does in ("_lay", "_walk", "_retire", "_call", "_hurl"):      # what it does not want it may throw at you
                monkeypatch.setattr(type(g), does, lambda *_: False)
        return g, a, at
    return start


def put(g, c, e):
    g.system("structures").crystals[c], g.level.bodies[c] = 0, e


def sum_of(g, *kinds):
    """Power times kinds. Some lands count three kinds for more (`Law.kinds`), and the belly goes by the law of the land."""
    n = len({*kinds})
    return g.force() * len(kinds) * (n + (g.law[3] if n > 2 else 0))


def fed(g, a, *kinds):
    for e in kinds:
        put(g, (a.x + 1, a.y), e)
        B._eat(g, a, (a.x + 1, a.y))


def test_your_hand_does_nothing_and_that_tells_you(one):
    g, a, _ = one()
    g.player.x, hp = a.x - 1, a.hp
    assert g.takes(a, g.might(), "blow") == 0 and not any(c[1] == "move" and "Strike" in c[3] for c in _can(g))
    g.try_move(1, 0)
    assert a.hp == hp and "hunger" in g.heavy_known


def _can(g):
    from web.serve import Session
    s = Session.__new__(Session)
    s.game = g
    return s.can(g.ahead())


def test_empty_nothing_at_all_hurts_it(one):
    g, a, _ = one()
    hp = a.hp
    g._ping(a, 50)
    add(g.marks, (a.x, a.y), FIRE, 9, 1)
    assert g.feels(a, 9) == 0
    g.wait()
    assert a.hp == hp


def test_it_eats_one_thing_a_turn_and_grows_by_it(one):
    g, a, _ = one()
    hp, atk = a.hp, a.atk
    put(g, (a.x + 1, a.y), CHARGE), put(g, (a.x, a.y + NEAR), ICE), put(g, (a.x, a.y - NEAR - 1), FIRE)
    assert "Next it eats the charge" in B.says(g, a) and B.shows(g, a)["eats"]
    g.wait()
    assert [e for e, _ in a.belly] == [CHARGE] and (a.hp, a.max_hp, a.atk) == (hp + 3, hp + 3, atk + 1) and "hunger" in g.heavy_known
    g.wait()
    g.wait()
    assert [e for e, _ in a.belly] == [CHARGE, ICE] and [*g.loads.values()] == [FIRE] and a.score[0][1] == ICE


@pytest.mark.parametrize("kinds", [(FIRE,), (FIRE, FIRE), (FIRE, ICE), (WATER, ICE, CHARGE), (FIRE, ICE, CHARGE, ACID)])
def test_what_is_in_it_goes_off_by_the_arithmetic_of_the_ground(one, kinds):
    g, a, _ = one()
    n = sum_of(g, *kinds)
    a.hp = a.max_hp = 200
    fed(g, a, *kinds)
    hp = a.hp
    assert g.takes(a, 1) == n == B.worth(g, a) and f"does {n}." in B.says(g, a)
    g._ping(a, 1)
    assert a.hp == hp - n and a.belly == [] and g.takes(a, 99) == 0


def test_light_leaves_the_rest_in_there(one):
    g, a, _ = one()
    a.hp = a.max_hp = 200
    fed(g, a, LIGHT, CHARGE)
    g._ping(a, 1)
    assert [e for e, _ in a.belly] == [CHARGE] and g.takes(a, 1) == 5


def test_its_room_is_eaten_bare_but_for_two_things_and_two_never_fell_it(one):
    g, a, _ = one()
    room = {c for c in g._reach((a.x, a.y)) if max(abs(c[0] - a.x), abs(c[1] - a.y)) < 4}
    for c, e in zip(sorted(room)[:5], (FIRE, ICE, CHARGE, ACID, FIRE)):
        put(g, c, e)
    a.__dict__.pop("burden")
    H.load(g, a, "hunger", room)
    assert len(g.loads) == 2
    g._arm(a, 3)
    fed(g, a, FIRE, ICE)
    assert g.takes(a, 1) < a.hp


def test_it_does_not_touch_what_would_undo_it(one):
    g, a, _ = one()
    fed(g, a, FIRE)
    put(g, (a.x + 1, a.y), WATER)
    g._eyes = {(a.x + 1, a.y)}
    assert "It will not touch water now." in B.says(g, a)
    g.wait()
    assert [e for e, _ in a.belly] == [FIRE] and (a.x + 1, a.y) in g.loads


def test_the_promise_for_the_next_turn_holds_with_food_beside_it(one):
    """A mark lies under it by the time it would eat, so it eats nothing, and the number stands."""
    g, a, _ = one()
    fed(g, a, FIRE)
    put(g, (a.x + 1, a.y), ICE)
    add(g.marks, (a.x, a.y), CHARGE, 5, 2)
    said, hp = g.feels(a, 5, wait=1), a.hp
    g.wait()
    assert [e for e, _ in a.belly] == [FIRE]
    g.wait()
    assert a.hp == hp - said == hp - 5


def test_three_kinds_fell_it_and_a_piece_of_scrap_sets_them_off(one):
    g, a, (x, y) = one()
    fed(g, a, WATER, ICE, CHARGE)
    way = next(d for d in CLOCK if (w := g.flung(*d)) and w["kind"] == "foe")
    assert g.flung(*way)["gain"] == a.hp
    assert g.toss(*way) and a not in g.actors


def test_a_machine_and_a_body_do_as_well(one):
    g, a, _ = one()
    g.level.bodies[a.x + 1, a.y], g.system("decay").corpses[a.x + 1, a.y] = ACID, 5      # what somebody left behind
    g.wait()
    fed(g, a, CHARGE)
    g.rigs.clear()
    g.rigs[a.x + 2, a.y] = ["puffball", 0]
    g._set_off((a.x + 2, a.y))
    a.x, hp = a.x + 1, a.hp
    g.wait()
    g.wait()
    assert a.hp == hp - 20


def test_a_wound_of_somebody_else_goes_through_it(one):
    """As hurt as it is, and joined to it (web/toys/fates.py): that life is gone, and what it has eaten stays where it is."""
    g, a, _ = one()
    fed(g, a, FIRE)
    hp = a.hp
    toy("fates").lose(g, g.player, [a], 4)
    assert a.hp == hp - 4 and len(a.belly) == 1


def test_it_goes_for_what_it_would_spoil_and_does_not_strike(one):
    g, a, (x, y) = one(acts=True)
    put(g, (x, y), FIRE)                       # just behind you: its blow would set that off
    full = {c for w, _ in a.score for c in g._drawn(a, w)}
    assert full & {(x, y), (x + 1, y), (x, y + 1), (x, y - 1)}
    a.belly = [(WATER, 5)]                     # that one it does not want
    assert B.after(g, a) == (None, False)
    a.belly = []
    assert B.after(g, a) == ((x, y), True) and B.leads(g, a) and not g.marks


@pytest.mark.parametrize("kind", ["echo", "wisp", "revenant", "scribe"])
def test_the_four_keep_what_they_are_known_for(one, kind):
    g, a, _ = one(kind)
    t = g.trade(a)
    assert t.name == kind and g.takes(a, 4, "blow") == 0
    fed(g, a, WATER, ICE, CHARGE)
    if kind == "echo":
        t.at(g).update(did=[None, None, None])      # it stands: you went nowhere
    if kind == "scribe":
        assert g.takes(a, 5) == 0
        a.open = 2
    if kind == "wisp":
        a.flap = 0
        assert g.takes(a, 5) == 0
        a.flap = 1
    assert g.takes(a, 5) == sum_of(g, WATER, ICE, CHARGE) >= a.hp
    g._ping(a, 5)
    if kind == "revenant":                          # it lies there, and is a body like any other
        assert a in g.actors and a.down and g.takes(a, 2) >= a.hp and g.takes(a, 4, "blow") == 0
    else:
        assert a not in g.actors


def test_won_over_it_is_as_anybody(one):
    g, a, _ = one()
    a.allegiance = "companion"
    assert g.takes(a, 4) == 4 and B.says(g, a) == ""


def test_shells_by_the_door_and_the_same_end_twice(one):
    def run():
        g, a, _ = one(acts=True)
        for i, e in enumerate((FIRE, ICE, ACID)):
            put(g, (a.x + 1 + i % 2, a.y + (i > 1)), e)
        for i in range(12):
            g.try_move(*[(-1, 0), (0, 1), (0, -1)][i % 3])
        return (a.x, a.y), a.hp, a.belly, sorted(g.loads.items()), g.player.hp, B.outside(g, a)
    was = run()
    assert was == run() and 3 <= was[-1]["shells"] <= 6 and all(0 <= e < len(ELEMENTS) for e, _ in was[2])


def test_a_mark_of_its_own_caught_in_a_paper_cup_is_food_too(one):
    g, a, _ = one()
    fed(g, a, WATER, CHARGE)
    g.system("salvage").inventory(g).add({"scrap": 9})
    c = next(c for c in toy("brews").tiles(g, "cup") if max(abs(c[0] - a.x), abs(c[1] - a.y)) <= NEAR and c != (a.x, a.y))
    add(g.marks, c, ICE, 5, 3)
    toy("brews").do(g, ["cup", *c])
    assert not g.marks                         # and next turn it is a crystal
    for _ in range(3):
        g.wait()
    assert {e for e, _ in a.belly} == {WATER, CHARGE, ICE} and g.takes(a, 1) >= a.hp


def test_striking_alone_never_gets_through(one):
    g, a, _ = one()
    fed(g, a, WATER, ICE, CHARGE)
    g.player.x, hp = a.x - 1, a.hp
    for _ in range(12):
        g.try_move(1, 0)
    assert a.hp == hp and len(a.belly) == 3


def test_you_can_walk_away_unhurt(one):
    """It may come after you, as any keeper does."""
    g, a, _ = one(acts=True)
    hp = g.player.hp
    from tests.test_relight import safe
    from web.marks import ORTH
    for _ in range(25):
        me, far = (g.player.x, g.player.y), g._reach((a.x, a.y))
        go = [d for d in ORTH if g.level.walkable(me[0] + d[0], me[1] + d[1]) and safe(g, (me[0] + d[0], me[1] + d[1]))]
        g.try_move(*max(go, key=lambda d: (far.get((me[0] + d[0], me[1] + d[1]), 0), d))) if go else g.wait()
    assert g.alive and g.player.hp >= hp
