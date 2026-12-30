"""Four parts, what becomes of them, and the one law of injuries: the key you press does what it says."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from web.marks import CHARGE, FIRE, ICE
from web.relight import BODY, BOONS, HP
from web.toys.body import AGAIN, FROM, INJURIES, PARTS, REACH, ROOMS, SHUT, shares


@pytest.fixture
def game(play):  # noqa: F811
    s = play()
    g = s.game
    BODY.of(g)
    for a in [a for a in g.actors if a.allegiance == "monster" and a not in g.holders.values()]:
        g.actors.remove(a)
    return s, g


def ill(g, part, times=1, what=0):
    f = BODY.of(g)
    for _ in range(times):
        BODY._harm(g, f, part, what)
    f["ill"][part]["turn"] = -1
    return f


def sums(g):
    f = BODY.of(g)
    assert g.player.hp == sum(f["has"].values()) and g.player.max_hp == sum(BODY.holds(f, q) for q in PARTS)
    assert all(0 <= f["has"][q] <= BODY.holds(f, q) for q in PARTS)


def test_every_injury_is_told_whole_and_every_part_has_one():
    assert set(FROM) == set(PARTS) and all(len(INJURIES[w]) == 4 and all(INJURIES[w]) for w in FROM.values())


def test_the_parts_are_your_life(game):
    _, g = game
    assert shares(HP) == dict(head=6, arms=6, torso=12, legs=6)
    sums(g)
    g.player.hp = 11
    sums(g)
    g._mend(4)
    sums(g)
    g._grant("groceries", 1)
    assert g.player.max_hp == HP + 6
    sums(g)


@pytest.mark.parametrize("deed, part", [("arms", "arms"), ("head", "head"), ("", "torso")])
def test_what_you_did_says_where_it_lands(game, deed, part):
    _, g = game
    g.at, g.deed = (g.player.x, g.player.y), deed
    g._wound(None, 3)
    f = BODY.of(g)
    assert f["has"][part] == shares(HP)[part] - 3
    sums(g)


def test_a_step_puts_your_legs_at_risk(game):
    _, g = game
    g.at = (g.player.x - 1, g.player.y)
    assert BODY.part(g) == "legs"


@pytest.mark.parametrize("part", PARTS)
def test_worse_and_worse_and_never_dead_of_one_part(game, part):
    _, g = game
    most = [g.player.max_hp]
    for _ in range(4):
        ill(g, part)
        g.player.hp = g.player.max_hp
        sums(g)
        most.append(g.player.max_hp)
    n = shares(HP)[part]
    assert most[1] < most[0] and most[2] < most[1] and most[3] == most[4] == HP - n and g.alive


def test_too_much_for_one_part_goes_on(game):
    _, g = game
    g.at, g.deed = (g.player.x, g.player.y), "arms"
    g._wound(None, 9)
    f = BODY.of(g)
    assert f["has"]["arms"] == 0 and f["has"]["torso"] == 11 and f["ill"]["arms"]["bad"] == 1 and g.player.hp == HP - 7      # and one wound takes a quarter of you at most
    g.wait(allow_heal=False)
    g.deed = "arms"
    g._wound(None, 2)                              # it has not come back since, so it is not hurt again
    assert BODY.of(g)["ill"]["arms"]["bad"] == 1
    sums(g)


def test_a_light_one_goes_with_two_rooms_and_a_serious_one_does_not(game):
    _, g = game
    ill(g, "head")
    ill(g, "legs", 2)
    g.relit += ROOMS
    BODY.settled(g)
    f = BODY.of(g)
    assert "head" not in f["ill"] and f["ill"]["legs"]["bad"] == 2
    sums(g)


def test_a_page_on_the_floor_keeps_only_its_own_injury_open(game):
    _, g = game
    g._grant("sword", 1)
    ill(g, "head"), ill(g, "torso")
    BODY.of(g)["page"].update(at=(g.player.x, g.player.y), land=(g.land, g.current_z))
    g.relit += ROOMS
    BODY.settled(g)
    assert [*BODY.of(g)["ill"]] == ["torso"]


def test_every_key_still_does_what_it_says(play):  # noqa: F811
    """The same walk, with every injury there is and without any: the same squares, turn for turn."""
    paths = []
    for hurt in (0, 1):
        g = play().game
        for a in [a for a in g.actors if a.allegiance != "npc"]:
            g.actors.remove(a)
        for q in PARTS if hurt else ():
            ill(g, q, 2)
        path = []
        for k in (1, 0), (1, 0), (0, 1), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1), (0, 1), (1, 0):
            turn = g.turn
            g.try_move(*k)
            path.append((g.player.x, g.player.y, g.turn - turn, g.held))
        paths.append(path)
    assert paths[0] == paths[1]


def test_hushed_is_a_silence_both_ways(game):
    s, g = game
    free = next((i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if g.level.walkable(g.player.x + i, g.player.y + j))
    g.run, g.phased = 3, False
    g.system("senses").sounds.append([g.player.x, g.player.y, 3, 2])
    assert g.sense.steps(g) > 0
    ill(g, "head")
    assert g.sense.steps(g) == 0 and BODY.deaf(g) and free
    g.behind = [[next(iter(g.holders.values())), 3, (1, 1), 0]]
    assert s.state()["behind"] == []
    g.system("effects").worn = "hush"
    assert not BODY.deaf(g)
    g.system("effects").worn = None
    g.emit("noise", pos=(g.player.x + 1, g.player.y), volume=15)
    BODY.settled(g)
    assert "head" not in BODY.of(g)["ill"]


def test_smouldering_hands_make_fire_of_a_crystal_and_water_puts_them_out(game):
    _, g = game
    ill(g, "arms")
    me = g.player.x, g.player.y
    g.system("structures").crystals[me] = "frozen"
    g.level.bodies[me] = ICE
    assert g.loads[me] == ICE and g.take() and g.held == FIRE
    g.level.pools.add((g.player.x, g.player.y))
    assert (g.player.x, g.player.y) in g.wet()
    BODY.settled(g)
    assert "arms" not in BODY.of(g)["ill"]


def test_a_page_sleeps_doubles_near_where_it_lies_and_comes_back(game):
    _, g = game
    busy = g._busy()
    g.player.x, g.player.y = min((c for c in g._reach((g.player.x, g.player.y)) if c not in busy and c not in g.steps and g.level.walkable(c[0] + REACH + 1, c[1]) and g.actor_at(*c) is None), key=lambda c: (c[0], c[1]))
    g._grant("sword", 2)
    might = g.might()
    f = ill(g, "torso")
    assert g.might() == might - 2 and f["page"]["kind"] == "sword"
    me = g.player.x, g.player.y
    BODY.do(g, ["lay"])
    assert f["page"]["at"] == me and g.might() == might + 2
    g._grant("sword", 1)                           # what comes in the meantime is not on the page
    g.player.x += REACH + 1
    BODY.settled(g)
    assert g.might() == might - 2 + 1
    g.player.x -= REACH + 1
    BODY.entered(g, me)
    assert f["page"]["at"] is None
    BODY.heal(g, "torso", "")
    assert g.might() == might + 1 and f["page"] is None


def test_which_power_sleeps_is_yours_to_say(game):
    s, g = game
    g._grant("sword", 1), g._grant("jar", 2), g._grant("rack", 1)
    f = ill(g, "torso")
    assert f["page"]["kind"] == "jar"              # the last that can sleep
    turn = g.turn
    BODY.do(g, ["pick", "sword"])
    assert f["page"]["kind"] == "sword" and g.boons["jar"] == 2 and not g.boons["sword"] and g.turn == turn
    BODY.do(g, ["pick", "rack"])
    assert f["page"]["kind"] == "sword"
    json.dumps(s.state())


def test_a_creature_whose_attack_lands_on_it_has_it_until_it_falls(game):
    _, g = game
    g._grant("sword", 1)
    f, a = ill(g, "torso"), next(iter(g.holders.values()))
    me = g.player.x, g.player.y
    f["page"].update(at=me, land=(g.land, g.current_z))
    g.went = {me: a}
    BODY.blown(g, {me: (4, 1, 0, False)})
    BODY.settled(g)
    assert f["page"]["who"] is a and f["page"]["at"] == (a.x, a.y) and not g.boons["sword"]
    g.actors.remove(a)
    BODY.settled(g)
    assert f["page"]["who"] is None and f["page"]["at"] == (a.x, a.y)


def test_no_run_adds_up_but_you_can_blink_and_only_when_you_say_so(game):
    s, g = game
    ill(g, "legs")
    me = g.player.x, g.player.y
    ways = BODY.blinks(g)
    assert ways
    way, to = next(iter(ways.items()))
    s.act("use", ["body", ["blink", way]])
    assert (g.player.x, g.player.y) == to != me and not BODY.blinks(g) and BODY.of(g)["blink"] == AGAIN - 1
    assert g.marks.get(me, ((0,) * 6,))[0][CHARGE] > 0
    for _ in range(AGAIN):
        g.wait(allow_heal=False)
    assert BODY.blinks(g)


def test_a_blow_from_smouldering_hands_leaves_fire_under_what_it_hits(game):
    s, g = game
    for q in PARTS:
        ill(g, q)
    a = next(a for _, a in sorted(g.holders.items()) if not getattr(a, "burden", ""))
    way = next((i, j) for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if g.level.walkable(g.player.x + i, g.player.y + j) and g.actor_at(g.player.x + i, g.player.y + j) is None)
    at = a.x, a.y = g.player.x + way[0], g.player.y + way[1]
    g._arm(a, 2)
    a.hp = a.max_hp = 40
    s.state()
    g.try_move(*way)
    assert a.hp < 40 and g.marks.get(at, ((0,) * 6,))[0][FIRE] > 0
    json.dumps(s.state())


def test_nonsense_from_a_page_is_refused(game):
    s, g = game
    for arg in (None, [], ["blink"], ["blink", "q"], ["lay"], ["sew"], ["pick", "sword"], ["pick", "nothing"], [1], {"a": 1}, "blink"):
        turn = g.turn
        s.act("use", ["body", arg])
        assert g.turn == turn


def test_a_grave_injury_is_bound_anew_at_a_workbench_out_of_a_power_of_your_choice(game):
    s, g = game
    me = (g.player.x, g.player.y)
    g.boons.update(sword=2, jar=1, arch=1)
    ill(g, "legs", 2)
    g.system("machines").fabricators = {me}
    offers = lambda: [o for o in s.state()["can"] if o[1] == "bind"]
    assert not offers()                                                       # serious: its own cure is enough
    ill(g, "legs")
    g.system("machines").fabricators = set()
    assert not offers()
    s.act("bind", 0)
    assert BODY.of(g)["ill"]["legs"]["bad"] == 3 and g.boons["sword"] == 2
    g.system("machines").fabricators = {me}
    assert offers()
    menu = s.act("bind", None)["menu"]
    assert [o.split(":")[0] for o in menu["options"]] == ["Your legs, out of Edge", "Your legs, out of Spark"]      # never what was given to you on the spot
    turn = g.turn
    s.act("bind", 7)
    assert g.turn == turn
    s.act("bind", 1)
    assert "legs" not in BODY.of(g)["ill"] and not g.boons["jar"] and g.boons["sword"] == 2 and g.turn == turn + 1
    sums(g)


@pytest.mark.parametrize("part", PARTS)
def test_every_injury_there_is_can_be_bound_away(game, part):
    _, g = game
    g.system("machines").fabricators = {(g.player.x, g.player.y)}
    for what in range(6):
        g.boons.update(sword=1)
        g.last_boon = "jar"
        g.boons["jar"] = 1
        ill(g, part, 3, 1 << what)
        BODY.bind(g, *next(b for b in BODY.binds(g) if b[1] == "sword"))
        assert part not in BODY.of(g)["ill"] and not g.boons["sword"] and BODY.of(g)["page"] is None
        sums(g)
