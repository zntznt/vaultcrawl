"""What the fallen leave: whoever has room for it takes it in plain sight, how it is put on says what takes it off, and what the page says you would feel is what you feel."""
import pytest

from tests.test_relight import arena, play  # noqa: F401
from tests.test_toys_body import sums
from web.marks import CHARGE, FIRE, NOTHING, add
from web.relight import BODY, PIECES, Relit, tag
from web.serve import Session  # noqa: F401
from web.toys.pieces import HOLDS, TEAR, has, on, shut, yours


@pytest.fixture
def meet(play, monkeypatch):  # noqa: F811
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: (getattr(a, "is", "beast"), ""))

    def start(kind="beast", at=4):
        """You at x + 1, and one of this kind `at` tiles along, awake."""
        g, a, (x, y) = arena(play)
        a.__dict__["is"] = kind
        g._arm(a, 2)
        a.x, a.awake, a.hp, a.max_hp, a.open = x + at, True, 40, 40, 0
        g._town_tiles, g.marks = set(), {}
        BODY.of(g)
        g.at = (x + 1, y)
        return g, a, x, y
    return start


def alone(g):
    g.actors[:] = []
    g.holders.clear()


def lay(g, c, k="wings", torn=False):
    PIECES.lie(g)[c] = dict(k=k, e=FIRE, torn=torn, new=-1)


def wear(g, k, how):
    BODY.of(g).setdefault("pieces", {})[dict(wings="torso", blade="arms")[k]] = dict(k=k, e=FIRE, torn=False, how=how, left=HOLDS.get(how, 0))


@pytest.mark.parametrize("kind, leaves", [("wisp", "wings"), ("revenant", "blade"), ("beast", None)])
@pytest.mark.parametrize("how, torn", [("blow", False), ("blast", True)])
def test_whoever_falls_leaves_what_it_is_known_for(meet, kind, leaves, how, torn):
    g, a, x, y = meet(kind)
    a.hp, a.rose, a.flap = 0, True, 1
    PIECES.hurt(g, a, 9, how)
    g._fell(a)
    assert a not in g.actors
    left = list(PIECES.lie(g).values())
    assert [(p["k"], p["torn"], p["e"]) for p in left] == ([(leaves, torn, a.score[0][1])] if leaves else [])


def test_a_revenant_that_will_get_up_leaves_nothing_yet(meet):
    g, a, x, y = meet("revenant")
    a.hp = 0
    g._fell(a)
    assert a in g.actors and not PIECES.lie(g)


def test_a_beast_goes_for_it_puts_it_on_in_plain_sight_and_a_hit_wears_it(meet):
    g, a, x, y = meet(at=5)
    lay(g, (x + 7, y))
    assert PIECES.wants(g, a) == (x + 7, y)
    g.wait(False)
    assert (a.x, a.y) == (x + 6, y) and not a.wind
    g.wait(False)
    assert a.fixing and a.open == 2 and PIECES.lie(g)
    g.wait(False)
    assert a.open == 1 and not on(a)
    g.wait(False)
    assert [(p["k"], p["how"], p["left"]) for p in on(a)] == [("wings", "staple", 3)] and not PIECES.lie(g) and a.open == 0
    hp = a.hp
    for _ in range(3):
        PIECES._wear(g, a, "torso")
    assert not on(a) and a.hp == hp - TEAR and [p["torn"] for p in PIECES.lie(g).values()] == [True]


def test_you_can_take_it_from_under_its_hands(meet):
    g, a, x, y = meet(at=5)
    lay(g, (x + 6, y))
    g.wait(False)
    assert a.fixing
    PIECES.lie(g).clear()
    g.wait(False)
    assert not a.fixing and not on(a)


@pytest.mark.parametrize("kind, k, goes", [("beast", "blade", True), ("wisp", "wings", False), ("wisp", "blade", False), ("revenant", "wings", False)])
def test_only_a_free_slot_of_its_kind(meet, kind, k, goes):
    g, a, x, y = meet(kind, at=5)
    lay(g, (x + 7, y), k)
    assert bool(PIECES.wants(g, a)) == goes
    PIECES.lie(g).clear()
    lay(g, (x, y), k)                              # you are nearer to it than the piece is
    assert not PIECES.wants(g, a)


def test_a_revenant_gets_up_with_what_lies_beside_it(meet):
    g, a, x, y = meet("revenant", at=6)
    a.hp = 0
    g._fell(a)
    lay(g, (x + 6, y + 1))
    for _ in range(9):
        if not a.down:
            break
        g.wait(False)
    assert not a.down and has(a, "wings") and on(a)[0]["how"] == "staple" and not PIECES.lie(g)


def test_shut_wings_on_a_creature_swallow_a_blow_and_let_it_out(meet):
    g, a, x, y = meet(at=2)
    PIECES.put(a, dict(k="wings", e=FIRE, torn=False), "staple")
    a.stood = a.was = (a.x, a.y)
    a.commit, a.blow, a.goal = 9, (x + 1, y), (x + 1, y)
    add(g.marks, (x + 1, y + 2), CHARGE, 3, 9)
    a.wind = [(x + 1, y + 2)]
    assert shut(a) and g.takes(a, 9, "blow") == 0
    hp = a.hp
    g.try_move(1, 0)
    assert a.hp == hp and on(a)[0]["left"] == 2 and any(f["t"] == "fold" for f in g.fx)
    for _ in range(12):
        if any(f["t"] == "lay" and f["a"] == tag(a) and len(f["tiles"]) > 1 for f in g.fx) and not any(a.inside):
            break
        a.stood = None
        g.wait(False)
    assert a.inside == NOTHING


@pytest.mark.parametrize("still", [True, False])
def test_your_wings_shut_when_you_stand_and_what_goes_in_comes_out(meet, still):
    g, a, x, y = meet()
    alone(g)
    wear(g, "wings", "staple")
    me = (g.player.x, g.player.y)
    to = me if still else (x, y)
    add(g.marks, to, FIRE, 6, 1)
    hp, g.fx = g.player.hp, []
    g.wait(False) if still else g.try_move(-1, 0)
    assert (g.player.hp == hp) == still and yours(g)["torso"]["left"] == HOLDS["staple"] - still
    if still:
        assert sum(sum(m[0]) for m in g.marks.values()) and me not in g.marks and g.flesh["inside"] == NOTHING
    sums(g)


@pytest.mark.parametrize("how, tears", [("fold", False), ("staple", True), ("sew", None)])
def test_how_it_is_put_on_says_how_it_comes_off(meet, how, tears):
    g, a, x, y = meet()
    alone(g)
    wear(g, "wings", how)
    hp = g.player.hp
    for n in range(3):
        g.marks, g.flesh["on"], g.flesh["deep"] = {}, {}, {}      # fire that lies on you has a price of its own
        add(g.marks, (g.player.x, g.player.y), FIRE, 6, 1)
        g.wait(False)
        if how == "fold":
            break
    assert bool(yours(g)) == (how == "sew") and g.player.hp == hp - TEAR * bool(tears)
    assert [p["torn"] for p in PIECES.lie(g).values()] == ([] if how == "sew" else [tears])
    sums(g)


def test_what_tears_off_never_kills(meet):
    g, a, x, y = meet()
    alone(g)
    wear(g, "wings", "staple")
    yours(g)["torso"]["left"] = 1
    f = BODY.of(g)
    f["has"].update(dict.fromkeys(f["has"], 0), torso=2)
    g.player.hp = 2
    add(g.marks, (g.player.x, g.player.y), FIRE, 6, 1)
    g.wait(False)
    assert g.alive and g.player.hp == 1


def test_a_blade_on_your_arms_finds_both_sides(meet):
    g, a, x, y = meet(at=2)
    b = type(a)(x=x + 2, y=y + 1, glyph="w", name="another", hp=1, max_hp=1, atk=1, source=a.source)
    g._arm(b, 2)
    b.awake, b.hp, b.max_hp = True, 40, 40
    g.actors.append(b)
    a.open = b.open = 5
    g.try_move(1, 0)
    assert a.hp < 40 and b.hp == 40
    wear(g, "blade", "fold")
    was = a.hp
    assert "another" in PIECES.told(g, a)
    g.try_move(1, 0)
    assert a.hp < was and b.hp < 40


def test_folding_takes_a_turn_and_stapling_two_and_matter(meet):
    g, a, x, y = meet()
    alone(g)
    me, bag = (g.player.x, g.player.y), g.system("salvage").inventory(g)
    lay(g, me)
    bag.add({"scrap": 3})
    had, turn = bag.total(), g.turn
    assert [o[2][1] for o in PIECES.can(g)] == [["fold"], ["staple"]]
    PIECES.do(g, ["staple"])
    assert not yours(g) and bag.total() == had
    PIECES.do(g, ["staple"])
    assert yours(g)["torso"]["how"] == "staple" and bag.total() == had - 1 and g.turn == turn + 2 and not PIECES.lie(g)
    for junk in (None, 3, "fold", ["sew"], {}, []):
        PIECES.do(g, junk)
    lay(g, me, torn=True)
    assert [o[2][1] for o in PIECES.can(g)] == [["fold"]]


def test_a_blast_tears_it_and_the_next_one_ends_it(meet):
    g, a, x, y = meet()
    alone(g)
    c = (x + 6, y)
    lay(g, c)
    for left in ([True], []):
        add(g.marks, c, FIRE, 4, 1)
        g.wait(False)
        assert [p["torn"] for p in PIECES.lie(g).values()] == left
