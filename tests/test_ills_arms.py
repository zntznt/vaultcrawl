"""Your arms: one that comes off and can be sent, fingers frozen to what they hold, and hands that will not keep still."""
import json
import random
import re

import pytest

from tests.folk_kit import offers, scene  # noqa: F401
from tests.test_relight import play  # noqa: F401
from tests.test_toys_body import game, ill, sums  # noqa: F401
from tests.test_toys_worth import foe
from web.ills import ILLS
from web.ills.arms import RIME, SEW, THINGS
from web.marks import ACID, CHARGE, ELEMENTS, FIRE, ICE, LIGHT, WATER, add
from web.relight import BODY, BUILD
from web.serve import DIRS
from web.toys.brews import MAKES

LOSE, COLD, QUICK = ILLS["unstitched"], ILLS["frostbound"], ILLS["restless"]


def bag(g):
    return g.system("salvage").inventory(g)


def alone(g, far=4):
    """The most open square there is, dark and with nobody about."""
    g.actors[:] = []
    g.marks, g._town_tiles = {}, set()
    busy = g._busy() | g.steps.keys() | g._gates.keys()
    free = lambda c: g.level.walkable(*c) and c not in busy
    g.player.x, g.player.y = max(sorted(g._reach((g.player.x, g.player.y))), key=lambda c: (sum(free((c[0] + i, c[1] + j)) for i in range(-far, far + 1) for j in range(-far, far + 1)), c))
    g._arrive()
    g.wait(False)                                  # the rooms they leave empty are lit now, and that is worth something to you
    return g.player.x, g.player.y


def hurt(g, by):
    ill(g, "arms", 1, 1 << by)
    g.player.hp = g.player.max_hp
    return BODY.of(g)["ill"]["arms"]


def have_it(g):
    """The arm is on you."""
    LOSE.its(g)["at"] = None


def crystal(g, c, e):
    g.system("structures").crystals[c] = 0
    g.level.__dict__.setdefault("bodies", {})[c] = e


def ways(s, key):
    return {tuple(w[0]): w for w in s.state()["toys"]["body"]["ills"][key]["ways"]}


def use(s, key, *arg):
    s.act("use", ["body", [key, *arg]])


def test_each_is_brought_by_its_own_elements(game):  # noqa: F811
    _, g = game
    for e, key in {WATER: "unstitched", ACID: "unstitched", ICE: "frostbound", CHARGE: "restless", LIGHT: "restless", FIRE: "smoulder"}.items():
        g.flesh = None
        assert hurt(g, e)["what"] == key


# ================================================================ Unstitched
def test_it_falls_beside_you_and_your_blows_do_half_until_you_step_on_it(game):  # noqa: F811
    s, g = game
    me = alone(g)
    whole = g.might()
    hurt(g, ACID)
    at = LOSE.lies(g)
    assert max(abs(at[0] - me[0]), abs(at[1] - me[1])) == 1 and g.might() == whole - whole // 2
    assert s.state()["toys"]["body"]["ills"]["unstitched"]["at"] == [*at] and not ways(s, "unstitched")
    s.act("move", next(k for k, d in DIRS.items() if d == (at[0] - me[0], at[1] - me[1])))
    assert LOSE.lies(g) is None and g.might() == whole


def test_sent_it_strikes_with_all_of_your_blow_and_lies_there(game):  # noqa: F811
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    a.kind, a.awake, a.open, a.x, a.y, a.hp, a.max_hp = "beast", True, 5, x + 3, y, 30, 30
    g._grant("sword", 2), g._grant("jar", 1)
    hurt(g, WATER)
    have_it(g)
    whole = g.might()
    say = ways(s, "unstitched")["strike", "3,0"][2]
    assert f"for {whole}" in say and any(o[2] == ["body", ["unstitched", "strike", "3,0"]] and o[4] for o in s.state()["can"])
    use(s, "unstitched", "strike", "3,0")
    assert a.hp == 30 - whole and LOSE.lies(g) == (x + 3, y) and g.might() == whole - whole // 2
    assert g.marks[x + 3, y][0][CHARGE]            # and what your blows leave, it leaves
    turn = g.turn
    use(s, "unstitched", "strike", "3,0")
    assert g.turn == turn                          # you have only the one to spare


def test_it_tosses_you_what_lies_there_whatever_that_is(game):  # noqa: F811
    s, g = game
    x, y = alone(g)
    hurt(g, WATER)
    have_it(g)
    crystal(g, (x + 2, y), ICE)
    assert ways(s, "unstitched")["take", "2,0"][2] == "Have your arm toss you the crystal of ice"
    use(s, "unstitched", "take", "2,0")
    assert g.held == ICE and (x + 2, y) not in g.loads and LOSE.lies(g) == (x + 2, y)
    have_it(g)
    g.system("salvage").heaps[x, y + 3] = dict(depleted=False, matter=2)
    n = bag(g).total()
    use(s, "unstitched", "take", "0,3")
    assert bag(g).total() > n
    have_it(g)
    g._grant("sword", 1)
    f = ill(g, "torso")
    f["page"].update(at=(x - 2, y), who=None, land=(g.land, g.current_z))
    use(s, "unstitched", "take", "-2,0")
    assert f["page"]["at"] is None and LOSE.lies(g) == (x - 2, y)


def test_a_workbench_or_a_thread_sews_it_on_but_only_when_you_have_it(game):  # noqa: F811
    s, g = game
    x, y = alone(g)
    hurt(g, ACID)
    g.system("machines").fabricators.add((x + 1, y + 1))
    bag(g).add({"scrap": 5})
    assert not LOSE.thread(g) and not any("Sew" in o[3] for o in s.state()["can"])
    have_it(g)
    n = bag(g).total()
    assert LOSE.thread(g) and any(o[2] == ["body", ["unstitched", "sew"]] for o in s.state()["can"])
    use(s, "unstitched", "sew")
    assert "arms" not in g.flesh["ill"] and bag(g).total() == n - SEW
    sums(g)


def test_lit_rooms_do_not_end_it_while_your_arm_lies_somewhere(game):  # noqa: F811
    _, g = game
    alone(g)
    i = hurt(g, WATER)
    i["lit"], i["turn"] = g.relit - 9, -1
    g.wait(False)
    assert "arms" in g.flesh["ill"]
    have_it(g)
    g.wait(False)
    assert "arms" not in g.flesh["ill"]


def test_the_tailor_sews_it_on(scene):  # noqa: F811
    g, _, (f,) = scene(("tailor", 1, 0))
    hurt(g, ACID)
    assert not any("sew your arm" in k for k in offers(g))
    have_it(g)
    next(o[5] for k, o in offers(g).items() if "sew your arm on for good, for 1 of his 2 threads" in k)()
    assert "arms" not in g.flesh["ill"] and f["reel"] == 1


def test_a_run_goes_into_the_arm(game):  # noqa: F811
    """Not planned: three steps behind you, and what your arm strikes three squares off goes flying."""
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    a.kind, a.awake, a.open, a.x, a.y, a.hp, a.max_hp = "beast", True, 5, x + 2, y, 30, 30
    hurt(g, WATER)
    have_it(g)
    g.run = 2
    w = g.flies(a)
    assert w["far"] and "flies" in ways(s, "unstitched")["strike", "2,0"][2]
    use(s, "unstitched", "strike", "2,0")
    assert (a.x, a.y) == w["to"] and LOSE.lies(g) == (x + 2, y)


# ================================================================ Frostbound
def test_throwing_what_you_hold_costs_a_life_and_throwing_scrap_does_not(game):  # noqa: F811
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    a.kind, a.awake, a.x, a.y = "beast", True, x + 4, y
    hurt(g, ICE)
    bag(g).add({"scrap": 3})
    for held, cost in ((None, 0), (WATER, 1)):
        a.hp = a.max_hp = 60
        g.marks, g.held = {}, held
        k, words, *_ = next(t for t in s.state()["throws"] if t[0] == "l")
        assert ("Costs you 1 life" in words) == bool(cost)
        g.fx = []
        s.act("toss", k)
        assert [f["n"] for f in g.fx if f["t"] == "body" and f["what"] == "price"] == [1] * cost


def test_what_you_hold_goes_under_what_you_strike_and_you_keep_it(game):  # noqa: F811
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    hurt(g, ICE)
    a.kind, a.awake, a.open, a.x, a.y, a.hp, a.max_hp = "beast", True, 9, x + 1, y, 60, 60
    g.held = WATER
    s.act("move", "l")
    assert g.marks[a.x, a.y][0][WATER] == RIME and g.held == WATER


def test_ice_in_your_hand_does_not_hold_anything_still_for_ever(game):  # noqa: F811
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    hurt(g, ICE)
    BODY.of(g)["ill"]["arms"]["bad"] = 2
    a.kind, a.awake, a.x, a.y = "beast", True, x + 1, y
    g.held, froze = ICE, 0
    for _ in range(12):
        a.hp = a.max_hp = 90
        g.player.x, g.player.y, a.x, a.y, a.wind, a.open = x, y, x + 1, y, None, 9
        g.fx = []
        g.try_move(1, 0)
        froze += any(f["t"] == "boom" and any(t[:2] == [x + 1, y] and t[3] >> ICE & 1 for t in f["tiles"]) for f in g.fx)
    assert 2 <= froze <= 4


def test_fire_beside_you_thaws_you_and_steam_does_not(game):  # noqa: F811
    _, g = game
    x, y = alone(g)
    hurt(g, ICE)
    g.level.pools.add((x + 1, y))
    add(g.marks, (x + 1, y), FIRE, 2, 1)
    g.wait(False)
    assert "arms" in g.flesh["ill"]
    add(g.marks, (x - 1, y), FIRE, 2, 1)
    g.wait(False)
    assert "arms" not in g.flesh["ill"]


def test_fire_in_your_hand_thaws_you_by_way_of_what_you_strike(game):  # noqa: F811
    """Not planned: the fire you lay under what is beside you goes off beside you."""
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    hurt(g, ICE)
    a.kind, a.awake, a.open, a.x, a.y, a.hp, a.max_hp = "beast", True, 9, x + 1, y, 60, 60
    g.held = FIRE
    s.act("move", "l")
    assert "arms" in g.flesh["ill"]
    s.act("wait")
    assert "arms" not in g.flesh["ill"] and g.held == FIRE


# ================================================================ Restless Hands
def test_everything_you_make_takes_one_more_and_says_so(game):  # noqa: F811
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    a.kind, a.awake, a.x, a.y = "beast", True, x + 4, y
    hurt(g, CHARGE)
    bag(g).add({"scrap": 30})
    st = s.state()
    assert st["costs"] == dict(build=BUILD + 1, forge=3)
    assert all(price == MAKES[k][1] + 1 for k, _, price, *_ in st["toys"]["brews"]["makes"])
    n = bag(g).total()
    kind, cx, cy, *_ = next(w for w in st["toys"]["brews"]["ways"] if w[0] == "double")
    s.act("use", ["brews", [kind, cx, cy]])
    assert bag(g).total() == n - MAKES["double"][1] - 1
    if b := s.state()["builds"]:
        n = bag(g).total()
        assert f", {BUILD + 1} of {n} matter" in b[0][1]
        s.act("build", b[0][0])
        assert bag(g).total() == n - BUILD - 1
    n, able = bag(g).total(), s.forgeable()
    if able:
        s.act("forge", 0)
        assert bag(g).total() <= n - 3             # and what the forge adds of its own accord


def test_with_too_little_nothing_is_offered(game):  # noqa: F811
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    a.kind, a.awake, a.x, a.y = "beast", True, x + 4, y
    b = bag(g)
    b.comp.clear()
    b.add({"scrap": 2})
    assert any(w[0] == "double" for w in s.state()["toys"]["brews"]["ways"]) and s.forgeable()
    hurt(g, LIGHT)
    assert not s.state()["toys"]["brews"]["ways"] and not s.forgeable()


def test_three_different_things_and_they_are_quiet(game):  # noqa: F811
    _, g = game
    hurt(g, CHARGE)
    for what in ("cup", "cup", "double", "cup"):
        g.made(what)
        g.wait(False)
    assert "arms" in g.flesh["ill"]
    g.made("Ward")
    g.wait(False)
    assert "arms" not in g.flesh["ill"] and THINGS == 3


def test_they_take_work_and_pull_what_is_two_squares_off(game):  # noqa: F811
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    hurt(g, LIGHT)
    crystal(g, (x, y - 2), WATER)
    g.rigs[x - 2, y] = ["urn", 0]
    a.kind, a.awake, a.open, a.x, a.y, a.hp, a.max_hp = "beast", True, 9, x + 2, y, 60, 60
    add(g.marks, (x + 1, y), CHARGE, 7, 1)
    w = ways(s, "restless")
    assert w["take", "0,-2"][2] == "Take the crystal of water" and "onto the 7" in w["pull", "2,0"][2] and w["work", "-2,0"][4]
    use(s, "restless", "pull", "2,0")
    assert (a.x, a.y) == (x + 1, y) and a.hp == 53 and a.dug
    use(s, "restless", "take", "0,-2")
    assert g.held == WATER
    was, n = a.hp, int(ways(s, "restless")["work", "-2,0"][2].split("does ")[1].split(",")[0])
    use(s, "restless", "work", "-2,0")
    assert g.rigs[x - 2, y][1] and a.hp == was - n
    assert (g.player.x, g.player.y) == (x, y)


def test_a_body_pulled_from_behind_goes_off_on_whoever_stands_between(game):  # noqa: F811
    """Not planned as an attack: it is only what a pull meets."""
    s, g = game
    a = foe(g, 2)
    x, y = alone(g)
    g.actors[:] = [a]
    hurt(g, CHARGE)
    a.kind, a.awake, a.open, a.x, a.y, a.hp, a.max_hp = "beast", True, 9, x + 1, y, 60, 60
    crystal(g, (x + 2, y), CHARGE)
    say = ways(s, "restless")["pull", "2,0"][2]
    n = int(say.split(" for ")[1].split()[0])
    use(s, "restless", "pull", "2,0")
    assert (x + 2, y) not in g.loads
    s.act("wait")
    assert a.hp <= 60 - n


# ================================================================ all three
ARGS = (None, [], [[]], ["strike"], ["strike", "0,0"], ["strike", "9,9"], ["take", "2,-1", "x"], ["pull", ""], ["work", "2,0"], ["sew"], [{}], [1, 2], ["strike", None], "strike")


@pytest.mark.parametrize("e", [WATER, ICE, LIGHT])
def test_nonsense_is_refused(game, e):  # noqa: F811
    s, g = game
    alone(g)
    key = hurt(g, e)["what"]
    for arg in ARGS:
        turn = g.turn
        s.act("use", ["body", [key, *arg] if isinstance(arg, list) else arg])
        assert g.turn == turn
    for other in ("unstitched", "restless", "frostbound"):
        s.act("use", ["body", [other, "strike", "2,0"]])
    json.dumps(s.state())


@pytest.mark.parametrize("e", [ACID, LIGHT])
def test_what_it_says_comes_true_two_hundred_times(game, e):  # noqa: F811
    """Everything it offers, in any situation: the number of a blow is what is lost, the thing named is the thing had, and nothing moves you."""
    s, g = game
    a, dice = foe(g, 2), random.Random(e)
    b = next(o for _, o in sorted(g.holders.items()) if o is not a and not getattr(o, "burden", ""))
    x, y = alone(g)
    g._arm(b, 1)
    key, seen, keep = hurt(g, e)["what"], {}, dict(g.system("structures").crystals)
    BODY.of(g)["ill"]["arms"]["bad"] = 3           # nothing ends it
    for n in range(200):
        g.marks, g.signed, g.sown, g.fumes, g.steam, g.behind = {}, {}, [], [], {}, []
        g.level.pools.clear(), g.system("reactions").props.clear(), g.rigs.clear(), g.system("decay").corpses.clear(), g.level.bodies.clear()
        g.system("structures").crystals.clear()
        g.player.x, g.player.y, g.held, g.run, g.at = x, y, dice.choice([None, None, FIRE, ICE]), dice.randrange(4), (x, y)
        g.player.hp = g.player.max_hp
        for k in ("sword", "jar", "paints"):
            g.boons[k] = dice.randrange(3)
        g.actors[:] = [a, b][:dice.choice([1, 2])]
        free = [(x + i, y + j) for i in range(-3, 4) for j in range(-3, 4) if (i or j) and g.level.walkable(x + i, y + j) and (x + i, y + j) not in g._busy()]
        dice.shuffle(free)
        for o in g.actors:
            o.kind, o.awake, o.open, o.wind, o.dug, o.rest = "beast", True, dice.choice([0, 9]), None, 0, 0
            o.x, o.y = free.pop()
            o.hp = o.max_hp = dice.choice([3, 60])
        for _ in range(3):
            crystal(g, free.pop(), dice.randrange(6))
        g.rigs[free.pop()] = [dice.choice(["urn", "lens", "ladle"]), 0]
        for _ in range(dice.randrange(4)):
            add(g.marks, free.pop(), dice.randrange(6), 3, dice.choice([1, 2]))
        g._look()
        if key == "unstitched":
            have_it(g)
        on = BODY.of(g)["on"] = {k: 3 for k in range(6) if dice.random() < .2}
        there = ways(s, key)
        if not there:
            continue
        (verb, sq), w = dice.choice(sorted(there.items()))
        c, say, hot = tuple(w[1]), w[2], w[3]
        o, was, load = g.actor_at(*c), {i.name: i.hp for i in g.actors}, g.loads.get(c)
        g.fx, turn, hp = [], g.turn, g.player.hp
        use(s, key, verb, sq)
        assert g.turn == turn + 1, say
        paid = [f["n"] for f in g.fx if f["t"] == "body" and f["what"] == "price"]
        assert paid == ([1] if "Costs you 1 life" in say else []), (say, on)
        if verb == "strike":
            hit = next(f for f in g.fx if f["t"] == "hit" and f["a"])
            first, then = int(re.search(r" for (\d+)", say)[1]), re.search(r": (\d+) (?:more|to each)", say)
            assert hit["n"] == first + int(then[1] if then else 0) and ("fell it" in say) == (was[o.name] <= first) and LOSE.lies(g) == c, (say, hit)
        elif verb == "take":
            assert load is None or ELEMENTS[load] in say and any(f"You pick up a crystal of {ELEMENTS[load]}." in m for m in g.messages[-9:])      # it may be put to use at once
        elif verb == "pull" and o and hot:
            assert any(f["t"] == "hit" and f["n"] >= min(was[o.name], int(say.split("onto the ")[1].split(",")[0].split(".")[0])) for f in g.fx) or a.kind != "beast", say
        elif verb == "work":
            did = sum(f["n"] for f in g.fx if f["t"] == "hit" and not f["a"] and f["b"] != g.player._tag)
            assert f"does {did or 'no harm'}" in say, (say, g.fx)
        if verb in ("strike", "take"):
            assert (g.player.x, g.player.y) == (x, y)
        seen[verb] = seen.get(verb, 0) + 1
        if o is a or a not in g.holders.values() or b not in g.holders.values():
            for i in (a, b):
                g.holders[i.source] = i
                g.lit.discard(i.source)
        g.relit, g._town_tiles, g.lit = 0, set(), g.lit
        BODY.of(g)["ill"] = {"arms": BODY.of(g)["ill"]["arms"]}
        g.alive = True
    assert sum(seen.values()) > 150 and len(seen) == (2 if key == "unstitched" else 3), seen
    g.system("structures").crystals.update(keep)


def test_the_sign_of_what_you_hold_comes_true_two_hundred_times(game):  # noqa: F811
    """Under whom it shows, there it lies after your blow, and under nobody else; you hold it still, and the blow does what it says."""
    s, g = game
    a, dice, met = foe(g, 2), random.Random(7), set()
    x, y = alone(g)
    hurt(g, ICE)
    BODY.of(g)["ill"]["arms"]["bad"] = 3
    sides = [(k, (x + i, y + j)) for k, (i, j) in DIRS.items() if len(k) == 1 and g.level.walkable(x + i, y + j)]
    for _ in range(200):
        g.marks, g.signed, g.sown, g.fumes, g.steam, g.behind, g.actors[:] = {}, {}, [], [], {}, [], [a]
        g.level.pools.clear(), g.system("reactions").props.clear(), g.system("structures").crystals.clear(), g.level.bodies.clear()
        g.player.x, g.player.y, g.player.hp, g.held, g.run, g.at = x, y, g.player.max_hp, dice.choice([None, *range(6)]), 0, (x, y)
        key, c = dice.choice(sides)
        a.kind, a.awake, a.open, a.wind, a.rest, (a.x, a.y), a.hp, a.max_hp = "beast", True, 9, None, 0, c, 500, 500
        BODY.fresh(g).clear()
        if dice.random() < .4:
            BODY.fresh(g)[c] = [1 << dice.randrange(6), 2]
        if dice.random() < .4:
            add(g.marks, c, dice.randrange(6), 3, 4)
        g._look()
        held, sign, does = g.held, [*c] in s.state()["toys"]["body"]["ills"]["frostbound"]["under"], g.takes(a, g.might(), "blow")
        g.fx = []
        s.act("move", key)
        laid = any(f["t"] == "boon" and f["what"] == "rime" for f in g.fx)      # what becomes of it after that is up to whoever is about
        assert laid == sign and g.held == held
        assert next(f["n"] for f in g.fx if f["t"] == "hit" and f["b"] == a._tag) == does
        met.add((sign, held is None))
    assert met == {(True, False), (False, False), (False, True)}
