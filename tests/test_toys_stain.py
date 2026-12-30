"""What the ground leaves on you: one thing you do costs a life while it lasts, and you are told beforehand."""
import random

import pytest

from tests.test_relight import play  # noqa: F401
from tests.test_toys_body import game, ill, sums  # noqa: F401
from tests.test_toys_worth import foe
from web.marks import ACID, CHARGE, ELEMENTS, FIRE, ICE, LIGHT, WATER, add
from web.relight import BODY
from web.serve import DIRS
from web.toys.body import ASKS, FRESH, FURTHER, STAYS

BIT = ". Costs you "


def on(g, *es):
    BODY.of(g)["on"] = {e: STAYS[e] for e in es}


def told(words):
    return int(words.split(BIT)[1].split(" ")[0]) if BIT in words else 0


def noisy(g):
    """A mark a long way off: it is not quiet."""
    add(g.marks, (-50, -50), WATER, 1, 40)


def paid(g):
    return [f for f in g.fx if f["t"] == "body" and f["what"] == "price"]


def test_ground_keeps_what_went_off_for_two_turns_and_gives_it_to_whoever_ends_a_turn_there(game):  # noqa: F811
    _, g = game
    g.actors[:], me = [], (g.player.x, g.player.y)
    c = next((me[0] + i, me[1] + j) for i, j in DIRS.values() if g.level.walkable(me[0] + i, me[1] + j) and (me[0] + i, me[1] + j) not in g.steps | g._gates.keys())
    g._town_tiles = set()
    noisy(g)
    add(g.marks, c, CHARGE, 1, 1)
    g.wait(False)
    assert c in BODY.fresh(g) and not BODY.of(g)["on"]
    g.try_move(c[0] - me[0], c[1] - me[1])
    assert BODY.of(g)["on"] == {CHARGE: STAYS[CHARGE]}
    for _ in range(FRESH):
        g.wait(False)
    assert not BODY.fresh(g)
    for _ in range(STAYS[CHARGE]):
        g.wait(False)
    assert not BODY.of(g)["on"]


@pytest.mark.parametrize("e, deed, part", [(FIRE, "", "torso"), (WATER, "lay", "arms"), (CHARGE, "strike", "arms"), (ICE, "step", "legs"), (ACID, "take", "arms")])
def test_each_asks_for_one_thing_out_of_the_part_that_does_it(game, e, deed, part):  # noqa: F811
    _, g = game
    for other in range(6):
        on(g, other)
        g.at, g.deed, g.run, g.fx, g.player.hp = (g.player.x, g.player.y), deed, 1, [], g.player.max_hp
        BODY.of(g)
        BODY.pays(g)
        assert [(f["e"], f["part"]) for f in paid(g)] == ([(ELEMENTS[e], part)] if other == e else [])
        sums(g)
    for free in ("head", "arms", "legs"):          # the arts, the machines, a blink
        on(g, *range(6))
        g.deed, g.fx = free, []
        BODY.pays(g)
        assert not paid(g)


def test_it_never_takes_your_last_and_a_first_step_is_free(game):  # noqa: F811
    _, g = game
    on(g, *range(6))
    g.run = 0
    assert BODY.price(g, "step") == 0
    g.run = 1
    assert BODY.price(g, "step") == 1
    g.player.hp = 1
    assert not any(BODY.price(g, d) for d in ASKS.values())


def test_what_undoes_it_on_the_ground_undoes_it_on_you(game):  # noqa: F811
    _, g = game
    noisy(g)
    me = g.player.x, g.player.y
    g._town_tiles = set()
    for a, b in (FIRE, WATER), (WATER, FIRE), (ACID, LIGHT), (LIGHT, ACID):
        on(g, a)
        BODY._clings(g, {**BODY.of(g)}, (-9, -9))
        BODY.fresh(g)[me] = [1 << b, 2]
        f = BODY.of(g)
        BODY._clings(g, f, me)
        assert f["on"] == {}
    BODY.fresh(g).clear()
    on(g, FIRE)
    g.system("reactions").add_prop(*me, "wet")
    BODY._clings(g, BODY.of(g), me)
    assert not BODY.of(g)["on"]


def test_with_nobody_after_you_only_light_stays(game):  # noqa: F811
    _, g = game
    g.actors[:] = []
    on(g, *range(6))
    g.wait(False)
    assert [*BODY.of(g)["on"]] == [LIGHT]


def test_with_light_on_you_you_are_seen_from_further_off(game):  # noqa: F811
    from web.toys.senses import SIGHT, profile, way, wits
    _, g = game
    a = foe(g, 2)
    a.kind = next(k for k in sorted(__import__("web.toys.senses", fromlist=["ARCH_GLYPH"]).ARCH_GLYPH) if way(type("A", (), {"kind": k})) == "sight")
    r, me = profile(a).ranges[SIGHT], (g.player.x, g.player.y)
    a.awake, a.x, a.y, g._eyes = True, me[0] + r + 2, me[1], {(me[0] + r + 2, me[1])}
    wits(a)
    g._sees = lambda *_: True
    on(g)
    assert not g.sense.senses(g, a)
    said = g.sense.says(g, a)["goes"]
    on(g, LIGHT)
    assert g.sense.senses(g, a) == "sight" and g.sense.says(g, a)["goes"] != said and f"{r + FURTHER} squares" in g.sense.says(g, a)["goes"]


@pytest.mark.parametrize("seed", range(6))
def test_the_page_says_the_price_of_everything_it_offers(play, seed):  # noqa: F811
    """Played at random with things on you: whatever says it costs life costs that, and nothing else does."""
    s, dice, seen = play(), random.Random(seed), set()
    g = s.game
    a = foe(g, 2)
    far = g._reach((a.x, a.y))
    g.player.x, g.player.y = next(c for c in sorted(far, key=lambda c: (far[c], c)) if far[c] == 2)
    g._grant("jar", 1)
    g.system("salvage").inventory(g).add({"scrap": 30})
    for _ in range(60):
        g.player.hp, g.sparks = g.player.max_hp, 3
        st = s.state()
        if not g.alive or g.won:
            break
        costs = {e: now for e, _, _, _, now, _ in st["toys"]["body"]["on"]}
        steps = [("move", k, st["toys"]["body"]["step"]) for k, (i, j) in DIRS.items() if g.level.walkable(c := g.player.x + i, d := g.player.y + j) and g.actor_at(c, d) is None and (c, d) not in g.rigs and not any((c, d) in t.solid(g) for t in _toys())]
        all_ = [(o[1], o[2], told(o[3])) for o in st["can"] if o[1] not in ("explore", "goto", "down", "up", "talk", "forge", "grave")]
        all_ += [(v, o[0], told(o[1])) for v, k in (("shove", "shoves"), ("toss", "throws"), ("build", "builds")) for o in st[k]] + [("wait", None, costs.get("fire", 0))] + steps
        do, arg, says = dice.choice(all_)
        turn = g.turn
        s.act(do, arg)
        if g.turn > turn:
            assert sum(f["n"] for f in paid(g)) == says, (do, arg, says, paid(g))
            seen.add((do if do != "use" else arg[0], says))
        f, e = BODY.of(g), dice.randrange(6)
        f["on"][e] = 3
        f.setdefault("deep", {})[e] = dice.randint(1, 3)
    assert any(says for _, says in seen)


def _toys():
    from web.toys import TOYS
    return TOYS


def test_every_key_still_does_what_it_says_with_all_six_on_you(play):  # noqa: F811
    paths = []
    for es in (), range(6):
        g = play().game
        g.actors[:] = [a for a in g.actors if a.allegiance == "npc"]
        path = []
        for k in (1, 0), (1, 0), (0, 1), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1), (0, 1), (1, 0):
            on(g, *es)
            turn = g.turn
            g.try_move(*k)
            path.append((g.player.x, g.player.y, g.turn - turn))
        paths.append(path)
    assert paths[0] == paths[1]


def test_light_alone_never_says_it_costs_a_life(game):  # noqa: F811
    s, g = game
    on(g, LIGHT)
    assert [o[4] for o in s.state()["toys"]["body"]["on"]] == [0]


def test_caught_again_before_it_is_gone_it_asks_for_more(game):  # noqa: F811
    s, g = game
    g.actors[:], me = [], (g.player.x, g.player.y)
    g._town_tiles = set()
    noisy(g)
    said = []
    for n in range(5):
        BODY.fresh(g)[me] = [1 << FIRE, 2]
        g.player.hp = g.player.max_hp
        said.append(BODY.price(g, "still"))
        assert s.state()["toys"]["body"]["on"][0][4] == said[-1] if n else not said[-1]
        g.fx = []
        g.wait(False)
        assert sum(f["n"] for f in paid(g)) == said[-1]
    assert said == [0, 1, 2, 3, 3]
    BODY.fresh(g).clear()
    for _ in range(STAYS[FIRE]):
        g.wait(False)
    assert not BODY.of(g)["on"] and not BODY.of(g)["deep"]
    BODY.fresh(g)[me] = [1 << FIRE, 2]
    g.wait(False)
    assert BODY.price(g, "still") == 1               # and it begins again
