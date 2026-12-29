"""A house that stands with you gives its rooms up, each for one thing, and whoever held one lives on there."""
import json

import pytest

from tests.test_errands import E, beside
from tests.test_relight import play, reader  # noqa: F401
from web.marks import FIRE, WATER, add
from web.relight import BLOW, LAND, tag
from web.toys import TOYS, ways
from web.toys.allies import near
from web.toys.beings import NOWHERE
from web.toys.hunters import STAND, Hunters
from web.toys.way_word import NEIGHBOUR, PRICE, TRIBUTE, TURNS

T, H = (next(t for t in TOYS if t.name == n) for n in ("word", "hunters"))
spot = lambda a: (a.x, a.y)
bag = lambda g: g.system("salvage").inventory(g)


def rich(g, n):
    from runtime.game import _spend_matter
    have = bag(g)
    _spend_matter(have, have.total())
    have.add({"scrap": n})
    assert bag(g).total() == n


@pytest.fixture
def friend(play):  # noqa: F811
    """You right beside a sleeping keeper of this temper, in a land where its house stands with you."""
    def go(temper, stands=True):
        s = play()
        g = s.game
        a = next(o for n, o in sorted(g.holders.items()) if not getattr(o, "burden", "") and ways.ajar(g, n) and g.subject(n) != "groceries" and H.house(o) == g.lands[g.land]["factionId"]
                 and sum(g.level.walkable(o.x + i, o.y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)) > 6)
        a.temper = temper
        for o in g.actors:
            if o is not a and o.allegiance != "npc" and near(g, o, spot(a)) < 9:      # nobody else has a say in it
                o.x, o.y = o._home = next(c for c in sorted(g._reach(spot(a)), key=lambda c: (-g._reach(spot(a))[c], c)) if g.actor_at(*c) is None) if hasattr(o, "_home") else (o.x, o.y)
        g.system("structures").crystals.clear()
        beside(g, a)
        g._look()
        H.mind(g)["hurts"][H.house(a)] = -STAND if stands else 0
        g.player.hp, g.fx = 7, []
        return s, g, a
    return go


def offer(s, what="use"):
    return next((o for o in s.state()["can"] if o[1] == what and (what != "use" or o[2][0] == "word")), None)


def lived_on(g, a, house):
    assert a.source in g.lit and g.opened_by[a.source] == "word" and a in g.actors and a.allegiance == NEIGHBOUR
    assert not sum(g.boons.values()) and g.player.hp <= 7 and H.mind(g)["hurts"][house] == 1 - STAND


# ================================================================ one thing, by its temper
def test_the_hungry_one_is_fed_and_the_words_say_what_it_pays_and_costs(friend):
    s, g, a = friend("hungry")
    house, lamps = H.house(a), g.lamps()[g.land][0]
    rich(g, 5)
    o = offer(s)
    c = s.state()["toys"]["word"]["card"]
    assert "1 matter" in o[3] and c["gives"] and "1 matter" in c["asks"] and "Not its power" in c["pays"] and "no longer stands with you" in c["costs"]
    s.reply(dict(do=o[1], arg=o[2]))
    lived_on(g, a, house)
    assert bag(g).total() == 4 and g.lamps()[g.land][0] == lamps + 1
    json.dumps(s.state())


def test_nobody_gives_anything_up_whose_house_does_not_stand_with_you(friend):
    s, g, a = friend("hungry", stands=False)
    rich(g, 5)
    assert not T.yields(g, a) and offer(s) is None
    T.do(g, "give")
    assert a.source not in g.lit and bag(g).total() == 5


def test_no_heart_and_no_burden_lets_go(friend):
    s, g, a = friend("hungry")
    rich(g, 5)
    a.is_boss = True
    assert not T.yields(g, a)
    a.is_boss = False
    assert T.yields(g, a)
    a.source, was = next(iter(g.hearts)), a.source
    assert not T.yields(g, a)
    a.source = was
    next(t for t in TOYS if t.name == "heavy").load(g, a, "plate", set(g._room(a.source)))
    assert not T.yields(g, a) and offer(s) is None and not s.state()["toys"]["word"]["card"]["can"]


def test_the_lonely_one_counts_your_turns_from_when_you_ask(friend):
    s, g, a = friend("lonely")
    house = H.house(a)
    for _ in range(TURNS + 1):
        s.reply({"do": "wait"})
    assert a.source not in g.lit                   # nothing happens to you that you did not ask for
    o = offer(s)
    s.reply(dict(do=o[1], arg=o[2]))
    assert T.at(g)["ask"]["n"] == 1 and "2 more turns" in offer(s, "wait")[3]
    s.reply({"do": "wait"})
    assert a.source not in g.lit
    s.reply({"do": "wait"})
    lived_on(g, a, house)


def test_the_shy_one_wants_you_where_it_cannot_tell(friend):
    s, g, a = friend("shy")
    house, far = H.house(a), g._reach(spot(a))
    o = offer(s)
    s.reply(dict(do=o[1], arg=o[2]))
    for _ in range(TURNS + 1):
        s.reply({"do": "wait"})
    assert a.source not in g.lit and T.at(g)["ask"]["how"] == "touch"
    g.player.x, g.player.y = max((c for c in far if g.actor_at(*c) is None and c not in g._gates and c not in g.steps), key=lambda c: (far[c], c))
    for n in range(TURNS):
        assert a.source not in g.lit
        g.wait()
    lived_on(g, a, house)


@pytest.mark.parametrize("own", [True, False])
def test_the_curious_one_wants_a_colour_it_does_not_use(friend, own):
    s, g, a = friend("curious")
    a.score = [(a.score[0][0], WATER)]
    house, me = H.house(a), spot(g.player)
    o = offer(s)
    s.reply(dict(do=o[1], arg=o[2]))
    c = next(c for c in sorted(g._reach(spot(a))) if near(g, a, c) == 2 and near(g, g.player, c) >= 2)
    g.marks.clear()
    add(g.marks, c, WATER if own else FIRE, 3, 1)
    g.wait()
    assert spot(g.player) == me
    if own:
        assert a.source not in g.lit
    else:
        lived_on(g, a, house)


def test_a_blast_on_the_curious_one_costs_you_its_house(friend):
    s, g, a = friend("curious")
    a.score = [(a.score[0][0], WATER)]
    T.do(g, "ask")
    add(g.marks, spot(a), FIRE, 3, 1)
    g.player.x, g.player.y = next(c for c, n in sorted(g._reach(spot(a)).items()) if n == 4)
    g.wait()
    g.wait()
    assert a.source not in g.lit and not H.spares(g, a) and T.at(g)["ask"] is None


def test_the_proud_one_wants_to_hear_who_fell_and_where_there_is_no_rival_matter(friend):
    s, g, a = friend("proud")
    house = H.house(a)
    for o in g.holders.values():
        o.faction = house
    rich(g, TRIBUTE)
    assert "matter" in T.asks(g, a) and f"Lay {TRIBUTE} matter" in offer(s)[3]
    rival = next(o for n, o in sorted(g.holders.items()) if o is not a and n not in g.hearts and not getattr(o, "burden", ""))
    rival.faction = next(f["id"] for f in g.m["bible"]["factions"] if H.at_odds(g, house, f["id"]))
    T.at(g)["held"][rival.source] = rival.faction
    assert "fallen" in T.asks(g, a) and offer(s) is None
    g.kill(rival, "test")
    g.wait()
    g.marks.clear()
    H.mind(g)["hurts"][house], g.boons, g.player.hp = -STAND, type(g.boons)(), 7
    o = offer(s)
    assert "who has fallen" in o[3]
    s.reply(dict(do=o[1], arg=o[2]))
    lived_on(g, a, house)
    assert bag(g).total() == TRIBUTE


# ================================================================ what it does as a neighbour
@pytest.fixture
def home(friend):
    """A neighbour, asleep in its room with you, and another keeper of its house that is awake a few steps off, in sight."""
    s, g, a = friend("hungry")
    rich(g, 1)
    T.do(g, "give")
    g.player.max_hp = g.player._base_max_hp = g.player.hp = 500
    a.hp = a.max_hp = 200
    o = next(o for n, o in sorted(g.holders.items()) if n not in g.hearts and not getattr(o, "burden", ""))
    room = g._room(a.source)
    o.x, o.y = next(c for c in sorted(g._reach(spot(a)), key=lambda c: (g._reach(spot(a))[c], c)) if near(g, a, c) in (2, 3) and g._sees(spot(a), c) and g.actor_at(*c) is None and near(g, g.player, c) > 1)
    o.faction, o.awake, o.hp, o.max_hp, o._home, o.temper, o.kind = a.faction, True, 200, 200, spot(o), "proud", "golem"
    a.kind = "golem"
    H.mind(g)["hurts"].clear()
    g.sense.woke(g, o)
    g.marks.clear()
    g.fx = []
    assert spot(g.player) in room
    return s, g, a, o


def test_in_its_room_nobody_of_its_house_touches_you(home):
    s, g, a, o = home
    assert g.prey(o) == NOWHERE and T.spares(g, o)
    for _ in range(8):
        g.wait()
        assert not g.marks
        assert not o.awake or _ < 1
    room = g._room(a.source)
    out = next(c for c in sorted(g._reach(spot(a))) if c not in room)
    was, (g.player.x, g.player.y) = spot(g.player), out
    o.awake = True
    assert g.prey(o) != NOWHERE and not T.spares(g, o)      # its room, and no further
    g.player.x, g.player.y = was
    assert g.prey(o) == NOWHERE
    o.sore = 3                                     # nor for one you have just struck
    assert g.prey(o) != NOWHERE


def test_a_rival_goes_for_it_and_it_for_the_rival(home):
    s, g, a, o = home
    o.faction = next(f["id"] for f in g.m["bible"]["factions"] if H.at_odds(g, a.faction, f["id"]))
    assert g.prey(o) == spot(a) and T.foe(g, a) is o and not g.hostile(g.player, a) and g.hostile(o, a)
    whose = set()
    for _ in range(12):
        g.wait()
        whose |= {id(by) for by in g.signed.values()}
        assert g.fair() or g.knotted()
    assert whose == {id(a), id(o)} and a.awake and a.hp < 200 and o.hp < 200


def test_it_goes_home_sleeps_and_mends_and_you_can_walk_past_it(home):
    s, g, a, o = home
    g.actors.remove(o)
    del g.holders[o.source]
    a.hp, bed = 100, a._home
    d = (a.x - g.player.x, a.y - g.player.y)
    g.try_move(*d)
    assert spot(g.player) == bed and a.hp >= 100 and not sum(f["t"] == "hit" for f in g.fx)
    g.try_move(*d) if g.level.walkable(g.player.x + d[0], g.player.y + d[1]) else g.wait()
    for _ in range(6):
        g.wait()
    assert (spot(a) == bed or near(g, a, bed) == 1) and not a.awake and a.hp > 103


def test_hurt_it_and_its_house_holds_that_against_you_once(home):
    s, g, a, o = home
    g.actors.remove(o)
    del g.holders[o.source], H.at(g)["held"][o.source]
    was = H.mind(g)["hurts"][a.faction]
    for _ in range(3):
        hp = a.hp
        add(g.marks, spot(a), FIRE, 9, 1)
        g.wait()
        assert a.hp <= hp - 8 and H.mind(g)["hurts"][a.faction] == was + 1
    a.hp = 1
    add(g.marks, spot(a), FIRE, 9, 1)
    g.wait()
    g.wait()
    assert T.at(g)["homes"] == [] and a not in g.actors and a.source in g.lit


def test_it_costs_you_no_life_to_have_neighbours(home):
    """The engine takes four life for every companion past the first. These are none."""
    s, g, a, o = home
    most = g.player.max_hp
    for q in [q for n, q in sorted(g.holders.items()) if n not in g.hearts and q is not o][:2]:
        H.mind(g)["hurts"][H.house(q)] = -STAND
        T.give(g, q)
    g.kill(o, "test")
    assert len(T.at(g)["homes"]) >= 2 and g.player.max_hp >= most


# ================================================================ the Keeper speaks for its house
@pytest.fixture
def keeper(play):  # noqa: F811
    s = play()
    g = s.game
    for r in sorted(g.lands):
        g._go(LAND + r)
        if E.keeper(g) and not g.lands[r]["still"]:
            break
    beside(g, E.keeper(g))
    for a in g.holders.values():
        a.awake = False
    g.fx = []
    return s, g, g.lands[g.land]["factionId"]


def test_an_errand_done_and_its_house_stands_with_you(keeper):
    s, g, house = keeper
    who, note = E.keeper(g), next(n for n in sorted(g.holders) if n not in g.hearts)
    e = dict(k="burn", note=note, over="", at=None, held=False, hp=0, land=g.land)
    g.errands = {g.land: e}
    assert "stand with you" in E.words(g, e)
    H.mind(g)["hurts"][house] = 2          # whatever was before
    E.thanks(g, e, who)
    assert H.mind(g)["hurts"][house] == -STAND and house in H.mind(g)["owes"]


def test_matter_calms_a_house_at_a_price_that_goes_up_and_says_so(keeper):
    s, g, house = keeper
    H.mind(g)["hurts"][house] = 1
    rich(g, 2 * PRICE)
    o = offer(s)
    assert f"{PRICE} matter" in o[3] and f"Next time {PRICE + 1}" in o[3]
    s.reply(dict(do=o[1], arg=o[2]))
    assert H.mind(g)["hurts"][house] == 0 and bag(g).total() == PRICE and T.price(g) == PRICE + 1
    assert offer(s) is None                        # three left, and it is four now
    T.do(g, "pay")
    assert bag(g).total() == PRICE


def test_matter_calls_the_hunter_off(keeper):
    s, g, house = keeper
    H._send(g, house)
    rich(g, PRICE)
    assert "calls its hunter off" in offer(s)[3]
    T.do(g, "pay")
    assert g.hunt["out"] is None and bag(g).total() == 0


def test_a_house_without_rivals_can_be_won_with_matter_alone_and_it_says_what_that_costs_in_all(keeper):
    s, g, house = keeper
    for a in g.holders.values():
        a.faction = house
    n = sum(PRICE + i for i in range(STAND))
    rich(g, n - 1)
    assert T.dear(g) == n and T.goal(g) is None
    rich(g, n)
    for i in range(STAND):
        assert not any(T.yields(g, a) for a in g.holders.values())
        T.do(g, "pay")
    assert any(T.yields(g, a) for a in g.holders.values()) and bag(g).total() == 0 and T.buys(g) == ""


def test_the_walk_to_the_keeper_is_offered_once_you_can_pay_for_all_of_it(keeper):
    s, g, house = keeper
    who, far = E.keeper(g), g._reach(spot(E.keeper(g)))
    g.player.x, g.player.y = next(c for c in sorted(far) if far[c] == 5 and c not in g._gates and c not in g.steps and g.actor_at(*c) is None)
    g._look()
    g.system("knowledge").seen.setdefault(g.floor, set()).add(spot(who))
    rich(g, 11)
    assert offer(s, "goto") is None or "Go to the Keeper: for" not in offer(s, "goto")[3]
    rich(g, 12)
    assert "for 12 matter in all" in T.goal(g)[1]


def test_whoever_would_give_up_a_room_is_offered_from_anywhere_in_the_land(friend):
    s, g, a = friend("lonely")
    far = g._reach(spot(a))
    g.system("knowledge").seen.setdefault(g.floor, set()).add(spot(a))
    g.player.x, g.player.y = max((c for c in far if g.actor_at(*c) is None and c not in g._gates and c not in g.steps), key=lambda c: (far[c], c))
    g._look()
    assert far[spot(g.player)] > 40 and "would give up its room" in T.goal(g)[1]
    assert next(o for o in T.can(g) if o[1] == "goto")[4]      # it is what G leads to, before a place to listen at


def test_the_walk_goes_on_to_the_next_friend_and_not_for_ever_to_the_nearest(play):  # noqa: F811
    s = play()
    g, stood = s.game, []
    for a in g.holders.values():
        H.mind(g)["hurts"][H.house(a)] = -STAND
    for _ in range(400):
        if (s.do_explore(None) or {}).get("arrived"):
            stood.append(spot(g.player))
            if len(stood) > 1:
                break
    them = [min(g.holders, key=lambda n: (near(g, g.holders[n], c), n)) for c in stood]
    assert len(set(them)) == 2 and all(near(g, g.holders[n], c) == 1 for n, c in zip(them, stood))


# ================================================================ any notes, any run
@pytest.fixture(scope="module")
def small(tmp_path_factory):
    """A few notes, some with no link at all, and nobody a rival of anybody."""
    from vaultcrawl.bake import bake
    at = tmp_path_factory.mktemp("small")
    (at / "v").mkdir()
    for i in range(14):
        (at / "v" / f"note {i}.md").write_text(f"# note {i}\n\nThe lamp of the river number {i} is kept by the garden." + (f"\n[[note {i // 2}]]" if i % 3 else ""), encoding="utf-8")
    bake(str(at / "v"), str(at / "w.json"))
    return at / "w.json"


@pytest.mark.parametrize("name", ["world", "small"])
def test_it_all_holds_in_a_whole_run_on_good_terms(play, small, name, tmp_path):  # noqa: F811
    """Kept on good terms with everybody, a plain player goes on as ever, and whatever is offered works."""
    import random

    from web.serve import Session
    s = play() if name == "world" else Session(str(small), None, "exploiter", False)
    g, rng, to = s.game, random.Random(3), None
    if name == "small":
        g._go(LAND + g.m["first"][0])
    while g.alive and not g.won and g.turn < 260:
        turn = g.turn
        g.player.hp = max(g.player.hp, 20)
        rich(g, 6)
        for f in g.m["bible"].get("factions", ()):
            H.mind(g)["hurts"][f["id"]] = min(H.mind(g)["hurts"][f["id"]], -STAND)
        json.dumps(s.state())
        assert g.fair() or g.knotted()
        if o := offer(s):
            s.reply(dict(do=o[1], arg=o[2]))
            assert g.turn > turn, o
        elif not g.marks and (to or (o := offer(s, "goto")) and "give up its room" in o[3]):
            to = to or o[2]                        # a walk once begun is walked to its end, as the page does
            s.reply(dict(do="goto", arg=to))
        else:
            reader(s, rng)
        if g.turn == turn:
            g.wait()
        if g.marks or to in ([g.player.x, g.player.y], None) or rng.random() < .05:
            to = None
    assert g.alive and "word" in g.opened_by.values()
