"""The houses: whom they send after you, what it has learned, and what they owe."""
import random
from copy import copy

import pytest

from tests.test_relight import arena, play, reader  # noqa: F401
from web.marks import CHARGE, ELEMENTS, FIRE, WATER, add
from web.relight import LAND, Relit
from web.toys import TOYS
from web.toys.hunters import AID, STAY, BOARD, DOORS, GRUDGE, LEAD, NEED, STAND

T = next(t for t in TOYS if t.name == "hunters")
spot = lambda a: (a.x, a.y)


@pytest.fixture
def hunt(play, monkeypatch):  # noqa: F811
    """You in the open and a hunter two tiles east of you, in sight, with nobody else about."""
    def start(*learned, kind="golem", two=False):
        g, keeper, (x, y) = arena(play)
        monkeypatch.setattr(Relit, "creature_look", lambda g, a, was=Relit.creature_look: (kind, "") if a.glyph == "H" else was(g, a))
        if not two:
            g.actors.clear()
            g.holders.clear()
        keeper.open, keeper.awake = 0, False
        g.wait()
        g.marks.clear()
        house = g.lands[g.land]["factionId"]
        T._send(g, house)
        h = g.hunt["out"]
        a = h["who"]
        a.learned, a.braced = list(learned), "shove" in learned
        a.hp = a.max_hp = h["hp"] = 200
        a.x, a.y, g.player.x, g.player.y = x + 3, y, x + 1, y
        g.actors.append(a)
        h.update(here=True, on=True, calm=200)
        a.awake, a.stood, a.kept, a.post = True, spot(a), True, spot(g.player)
        T.at(g).update(way={}, last=(x + 1, y))
        g.fx = []
        return g, a, (x, y)
    return start


def quiet(a, n=99):
    a.open = n


def test_the_first_one_is_told_of_long_before_it_comes_in_by_the_door_you_used(play):  # noqa: F811
    s = play()
    g, house = s.game, None
    door = spot(g.player)
    g.wait()
    for n, a in sorted(g.holders.items()):
        if T.house(a) == g.lands[g.land]["factionId"] and g.hunt["out"] is None:
            g.kill(a, "test")
            house = T.house(a)
            g.wait()
            g.marks.clear()
    assert g.hunt["out"]["house"] == house and g.hunt["sent"] == 1 and NEED - 1 >= 2
    h, a = g.hunt["out"], g.hunt["out"]["who"]
    far = g._reach(door)
    g.player.x, g.player.y = max((c for c in far if c in g._town_tiles or far[c] > 9), key=lambda c: (far[c], c))
    for left in range(LEAD - 1, 0, -1):
        g.wait()
        assert h["left"] <= left + 1 and not h["here"] or left < 2
        assert T.show(g, set())["hunter"]["door"] == [*door]
    for _ in range(4):
        g.wait()
    assert h["here"] and any(o is a for o in g.actors)
    for f in g.hunt["hurts"]:                      # and never two at a time
        g.hunt["hurts"][f] = 9
    g.wait()
    assert sum(o.glyph == "H" for o in g.actors) == 1


def test_it_goes_where_you_went_and_looks_at_nothing_else(hunt):
    g, a, (x, y) = hunt()
    far = g._reach(spot(g.player))
    room = next(c for c in sorted(far) if far[c] > 14 and all(g.level.walkable(c[0] + i, c[1] + j) for i in range(-2, 3) for j in range(-2, 3)))
    way = [room]
    for d in ((1, 0), (1, 0), (0, 1), (0, 1), (-1, 0), (-1, 0)):
        way.append((way[-1][0] + d[0], way[-1][1] + d[1]))
    way = [c for c in way if g.level.walkable(*c)]
    T.at(g)["way"] = dict(zip(way, way[1:]))
    a.x, a.y = way[0]
    assert T.path(g, a)[:len(way) - 1] == way[1:]
    add(g.marks, way[1], FIRE, 7, 2)               # it walks into whatever goes off there: that is what the footsteps are for
    g.wait()
    assert spot(a) == way[1] and a.hp == 200
    g.wait()
    assert a.hp == 193 and spot(a) == way[2]


def test_a_house_door_does_not_heal_it_and_a_world_door_loses_it_only_the_third_time(hunt):
    g, a, _ = hunt()
    h = g.hunt["out"]
    a.hp = 50
    g.wait()
    hp = a.hp
    a.awake, a.hp = False, a.max_hp                # what `_cross` does to everybody
    T.entered(g, spot(g.player))
    assert a.hp == hp
    worlds = [LAND + i for i in sorted(g.lands) if not g.lands[i]["still"]]
    here = g._realm
    for n in range(DOORS + 1):
        g._go(LAND + "hall")
        for _ in range(LEAD * 2):
            g.wait()
        assert not h["here"] and not any(o is a for o in g.actors)
        assert not any(o is a for snap in g._realms.values() for o in snap["actors"])
        g._go(here if n % 2 else worlds[-1])
        g.wait()
        assert (g.hunt["out"] is None) == (n == DOORS)
        h["on"] = True
    assert g.hunt["lost"][h["house"]] == 1 and g.hunt["taught"][h["house"]] == a.learned


def test_its_board_goes_where_you_struck_last_and_four_blows_break_it(hunt):
    g, a, (x, y) = hunt("blow")
    quiet(a)
    g.player.x = x + 2
    g.try_move(1, 0)
    assert a.hp == 196 and g.takes(a, 4, "blow") == 0 and g.takes(a, 4) == 4
    g.try_move(1, 0)
    assert a.hp == 196 and a.board == BOARD - 1
    g.player.x, g.player.y = a.x, a.y - 1          # from another side it counts, and the board comes after you
    assert g.takes(a, 4, "blow") == 4
    g.try_move(0, 1)
    assert a.hp == 192 and g.takes(a, 4, "blow") == 0
    for _ in range(BOARD - 1):
        g.try_move(0, 1)
    assert a.hp == 192 and a.board == 0 and g.takes(a, 4, "blow") == 4


def test_it_does_not_budge_and_you_can_fly_off_it(hunt):
    g, a, (x, y) = hunt("shove")
    quiet(a)
    a.x, g.player.x = x + 5, x + 4
    assert g.heft(1, 0) is None
    offer = next(o for o in T.strike(g) if o[2][1][0] == "off")
    assert "3 back" in offer[3]
    T.do(g, offer[2][1])
    assert spot(g.player) == (x + 1, y) and spot(a) == (x + 5, y)
    a.x, g.player.x = x + 5, x + 4
    add(g.marks, (x + 1, y), FIRE, 5, 1)
    assert not [o for o in T.strike(g) if o[2][1][0] == "off"]          # never onto a tile that goes off


def test_it_treads_out_your_marks_unless_it_is_busy_and_it_costs_its_turn(hunt):
    g, a, (x, y) = hunt("burst")
    add(g.marks, (a.x, a.y + 1), FIRE, 9, 2)
    assert g.takes(a, 5, "blast", 1) == 0 and g.takes(a, 5, "blast", 0) == 5
    was = spot(a)
    g.wait()
    assert not g.marks and spot(a) == was and not a.wind
    quiet(a)
    assert g.takes(a, 5, "blast", 1) == 5
    add(g.marks, spot(a), FIRE, 9, 1)
    g.wait()
    assert a.hp == 191


def test_two_houses_at_odds_go_for_each_other_and_the_room_is_yours(hunt):
    g, a, (x, y) = hunt(two=True)
    note, b = next(iter(g.holders.items()))
    b.faction, b.x, b.y, b._home = "faction_nobody", x + 5, y, (x + 5, y)
    b.hp = b.max_hp = 9
    assert T.at_odds(g, T.house(a), T.house(b)) and not T.at_odds(g, T.house(a), T.house(a))
    g.player.x = x                                 # they are nearer to each other than to you
    g.wait()
    assert b.awake and g.prey(a) == spot(b) and g.prey(b) == spot(a)
    for _ in range(40):                            # what they do to each other can splash as far as you: step aside then
        me = spot(g.player)
        way = next((w for w in ((0, 0), (0, 1), (0, -1), (-1, 0), (1, 0)) if g.haven((me[0] + w[0], me[1] + w[1]))), (0, 0))
        g.try_move(*way) if way != (0, 0) else g.wait()
        if note in g.lit:
            break
    assert note in g.lit and a.hp < 200 and g.player.hp == g.player.max_hp and not g.hunt["hurts"]["faction_nobody"]


def test_it_leaves_you_to_its_own_kin(hunt):
    g, a, (x, y) = hunt(two=True)
    b = next(iter(g.holders.values()))
    b.faction, b.x, b.y, b.awake, b.open = a.faction, x + 2, y + 1, True, 99
    a.x, b.temper = x + 6, ""                       # not one you win over by standing here
    for _ in range(4):
        g.wait()
    assert spot(a) == (x + 6, y) and not a.wind
    a.hp -= 1                                      # but not once you have hurt it
    g.wait()
    g.wait()
    assert a.wind or spot(a) != (x + 6, y)


def test_felling_it_gives_you_one_strike_of_its_kind(hunt):
    g, a, (x, y) = hunt()
    quiet(a)
    a.hp, g.player.x = 4, x + 2
    g.try_move(1, 0)
    assert g.hunt["out"] is None and g.hunt["owes"] == {T.house(a): [a.score[0][0], a.score[0][1]]}
    assert T.need(g, T.house(a)) > NEED - 1


@pytest.mark.parametrize("shape", ["ripple", "cross", "beam", "leap"])
def test_what_is_owed_does_what_it_says_and_more_on_marked_ground(hunt, shape):
    g, a, (x, y) = hunt()
    quiet(a)
    house = T.house(a)
    g.hunt["owes"] = {house: [shape, CHARGE]}
    w = T.called(g, house)
    assert w["n"] == 2 * g.force()
    add(g.marks, spot(a), FIRE, 5, 3)
    w, line = T.called(g, house), T.strike(g)[-1]
    assert w["n"] == (2 * g.force() + 5) * 2 and str(w["n"]) in line[3]
    T.do(g, line[2][1])
    assert a.hp == 200 - w["n"] and g.player.hp == 999 and not g.hunt["owes"]
    assert not T.strike(g)


def test_a_good_turn_calls_it_off_or_is_owed(hunt):
    g, a, _ = hunt()
    house = T.house(a)
    T._good(g, house)
    assert g.hunt["out"] is None and not g.hunt["owes"] and not any(o is a for o in g.actors)
    T._good(g, house)
    assert list(g.hunt["owes"]) == [house] and g.hunt["owes"][house][1] in range(len(ELEMENTS))


def test_junk_does_nothing(hunt):
    g, a, _ = hunt("shove")
    turn = g.turn
    for junk in (None, [], ["call"], ["off", "z"], ["off", None], ["call", "x"], [["call"], {}], {"a": 1}, 7, ["call", ["x"]]):
        T.do(g, junk)
    assert g.turn == turn


@pytest.mark.parametrize("name", ["world", "world_v2", "world_hamlet"])
def test_any_vault_every_offer_works_and_the_same_moves_end_the_same(play, name):  # noqa: F811
    def run():
        s = play(name)
        g, rng, out, used = s.game, random.Random(3), [], 0
        while g.alive and not g.won and g.turn < (260 if g.hunt["sent"] else 700):
            turn, offers = g.turn, [o for o in s.can(g.ahead()) if o[1] == "use" and o[2][0] == "hunters"]
            assert g.fair() or g.knotted()
            if offers and rng.random() < .5:
                s.act("use", offers[0][2])
                assert g.turn == turn + 1
                used += 1
            else:
                reader(s, rng)
            if g.turn == turn:
                g.wait()
            out.append((g.player.x, g.player.y, g.player.hp, sorted((a.name, a.x, a.y, a.hp) for a in g.actors)))
            show = s.state()["toys"]["hunters"]
            assert all(0 <= f["hurts"] <= f["need"] for f in show["houses"])
        assert g.hunt["sent"] or g.won, "nobody ever came"      # two rooms, and it was over before anybody could
        return out
    assert run() == run()


def test_water_under_a_mark_of_the_called_strike_is_counted(hunt):
    g, a, (x, y) = hunt()
    quiet(a)
    g.hunt["owes"] = {T.house(a): ["cross", FIRE]}
    add(g.marks, spot(a), WATER, 3, 2)             # fire and water undo each other: nothing to gain, so nothing is offered
    assert T.called(g, T.house(a)) is None


@pytest.mark.parametrize("name", ["world", "world_v2", "world_hamlet"])
def test_most_of_a_world_is_its_own_houses_and_only_neighbours_hold_the_rest(play, name):  # noqa: F811
    g = play(name).game
    for rid in sorted(r for r in g.lands if not g.lands[r]["still"]):
        g._go(LAND + rid)
        home, them = g.lands[rid]["factionId"], [T.house(a) for a in g.holders.values()]
        theirs = [h for h in them if h != home]
        assert len(theirs) <= max(len(them) // 4, len(them) > 2)
        for n, a in g.holders.items():
            near = {f"faction_{g.m['graph']['nodes'][b]['community']}" for b in g.m["graph"]["nodes"].get(n, {}).get("neighbors", ()) if b in g.m["graph"]["nodes"]}
            assert T.house(a) in {home, *near}


def test_one_that_falls_may_move_another_in_the_middle_of_a_blast(hunt, monkeypatch):
    g, a, (x, y) = hunt()
    b = copy(a)
    b.hp, b.x, b._tag = 200, a.x + 1, 9999
    g.actors.append(b)
    was = Relit._ping

    def ping(g, o, n, by=None):
        was(g, o, n, by)
        if o is a:
            b.x += 1
    monkeypatch.setattr(Relit, "_ping", ping)
    for c in (spot(a), spot(b)):
        add(g.marks, c, FIRE, 5, 1)
    g._tick()
    assert a.hp == b.hp == 195


def test_whoever_you_win_over_counts_before_the_house_sends_anybody(play):  # noqa: F811
    g = play().game
    g.wait()
    house = g.lands[g.land]["factionId"]
    assert not g.hunt["owes"], "nobody owes you for walking in"
    a = next(a for a in g.holders.values() if T.house(a) == house)
    g.hunt["hurts"][house] = T.need(g, house)
    g.marks.clear()
    a.allegiance = "companion"
    g.fx = []
    T._count(g)
    T._news(g)
    assert g.hunt["out"] is None and not any(f["t"] == "hunt" for f in g.fx)


def test_it_goes_round_a_machine_you_raised_on_your_own_trail(hunt):
    g, a, (x, y) = hunt()
    T.at(g)["way"] = {(x + i, y): (x + i + 1, y) for i in range(6)}
    a.x, a.y, g.player.x, g.player.y = x, y, x + 5, y
    assert T.path(g, a)[1] == (x + 2, y)
    g.rigs[x + 2, y] = ["lens", 0]
    now = T.path(g, a)
    assert (x + 2, y) not in now and now[-1] == (x + 5, y)


def test_who_marked_the_square_answers_for_it_wherever_you_stand(hunt):
    for mine, blamed in ((False, 0), (True, 1)):
        g, a, (x, y) = hunt(two=True)
        note, b = next(iter(g.holders.items()))
        b.faction, b.x, b.y, b._home, b.hp, b.max_hp, b.open = "faction_nobody", x + 6, y, (x + 6, y), 3, 9, 9
        a.x, a.y, a.open, g.player.x = x, y, 9, x + 4      # you are the nearer one: they are not at each other
        b.awake = True
        g.marks.clear()
        add(g.marks, (b.x, b.y), FIRE, 5, 1)
        g.signed = {} if mine else {(b.x, b.y): a}
        g.wait()
        assert note in g.lit and g.hunt["hurts"]["faction_nobody"] == blamed


# ================================================================ the houses among themselves
@pytest.fixture
def three(play):  # noqa: F811
    """You in the open, a keeper of this house, and room for others: (game, keeper, (x, y), put), `put` standing another keeper of a house somewhere."""
    def start():
        g, a, (x, y) = arena(play)
        a.open = 0
        g.system("knowledge").seen.clear()

        def put(faction, at, hp=200, **more):
            b = copy(a)
            b.__dict__.pop("_tag", None)
            b.faction, b.x, b.y, b._home, b.hp, b.max_hp, b.source, b.awake = faction, *at, at, hp, 200, f"note of {faction}", False
            b.__dict__.update(more)
            g.actors.append(b)
            return b
        g.wait()
        g.marks.clear()
        g.fx = []
        a.wind, a.open, a.x, a.y, g.player.x, g.player.y = None, 9, x + 3, y, x + 1, y
        return g, a, (x, y), put
    return start


def told(g):
    everywhere = {(x, y) for x in range(g.level.w) for y in range(g.level.h)}
    return T.show(g, everywhere)


def test_a_rival_comes_first_and_none_is_invented(play):  # noqa: F811
    for name in ("world", "world_v2"):
        g = play(name).game
        for rid in sorted(r for r in g.lands if not g.lands[r]["still"]):
            g._go(LAND + rid)
            home, nodes = g.lands[rid]["factionId"], g.m["graph"]["nodes"]
            of = lambda n: {f"faction_{nodes[b]['community']}" for b in nodes[n].get("neighbors", ()) if b in nodes}
            may = [n for n in g.holders if any(T.at_odds(g, home, f) and not T.land(g, f)["still"] for f in of(n) - {home})]
            have = [n for n, a in g.holders.items() if T.at_odds(g, home, T.house(a))]
            assert set(have) <= set(may) and bool(have) == bool(may and len(g.holders) > 2)


def test_two_at_odds_leave_you_for_each_other_but_not_one_you_struck(three):
    g, a, (x, y), put = three()
    b = put("faction_nobody", (x + 6, y))
    assert T.rival(g, a) is b and [[*spot(a), *spot(b)], [*spot(b), *spot(a)]] == told(g)["feuds"]
    g.wait()                                       # you stand two steps from it, the other three
    assert a.quarrel is b and b.quarrel is a and g.prey(a) == spot(b) and b.awake
    g.player.x = x + 2
    g.try_move(1, 0)
    assert a.hp < 200 and a.quarrel is None and g.prey(a) == spot(g.player) and b.quarrel is a
    turns = 0
    while T.rival(g, a) is None:
        g.wait()
        turns += 1
        assert g.prey(a) == spot(g.player)
    assert turns == GRUDGE - 1
    g.wait()
    assert a.quarrel is b


def test_who_goes_for_whom_is_what_was_shown(three):
    g, a, (x, y), put = three()
    a.open = 0
    put("faction_nobody", (x + 6, y))
    put("faction_nothing", (x + 5, y + 1))
    for _ in range(12):
        shown = sorted(f[:2] for f in told(g)["feuds"])
        who = {id(o): list(spot(o)) for o in g.actors}
        g.fx = []
        g.wait()
        assert shown == sorted(who[id(o)] for o in g.actors if getattr(o, "quarrel", None)) or any(f["t"] == "die" for f in g.fx)


def test_felling_one_pleases_the_rivals_who_are_there_and_costs_its_own(three):
    g, a, (x, y), put = three()
    home, h = T.house(a), T.mind(g)["hurts"]
    put("faction_nobody", (x + 6, y + 1), sore=99)
    was = h[home]
    for n in range(1, STAND + 2):
        T._please(g, home)
        assert h["faction_nobody"] == -min(n, STAND) and h["faction_elsewhere"] == 0 and h[home] == was
    assert [f["how"] for f in g.fx if f["t"] == "stand"] == ["with"]
    T._good(g, "faction_other")
    assert h["faction_other"] == -2                # a good turn is worth more


def test_a_house_that_stands_with_you_leaves_you_be_until_you_strike_one(three):
    g, a, (x, y), put = three()
    g.actors.remove(a)
    b, c = put("faction_nobody", (x + 3, y)), put("faction_nobody", (x + 6, y + 1))
    g.hunt["hurts"]["faction_nobody"] = -STAND
    for _ in range(6):
        g.wait()
    assert not b.awake and not c.awake and not g.marks and all(s[3] for s in told(g)["strangers"])
    g.player.x = x + 2
    assert "no longer stands with you" in T.tells(g, [(b, 4)]) and not T.tells(g, [(b, 0)]) and not T.tells(g, [(a, 4)])
    g.try_move(1, 0)
    assert b.awake and not T.spares(g, c) and g.hunt["hurts"]["faction_nobody"] == 1 - STAND
    for _ in range(3):
        g.wait()
    assert b.wind or g.marks


def test_one_that_stands_with_you_goes_for_whoever_hurts_you(three):
    g, a, (x, y), put = three()
    b = put("faction_nobody", (x + 1, y + 1))
    g.hunt["hurts"]["faction_nobody"] = -STAND
    a.open = a.sore = 9
    g.wait()
    assert not b.awake and not b.quarrel and T.steps_in(g, a) is b      # nobody has hurt you yet
    add(g.marks, spot(g.player), FIRE, 5, 1)
    g.signed = {spot(g.player): a}
    g.fx = []
    g.wait()
    assert b.sworn is a and b.quarrel is a and b.awake and g.prey(b) == spot(a)
    assert [f["how"] for f in g.fx if f["t"] == "stand"] == ["in"]
    g.actors.remove(a)
    g.wait()
    assert b.quarrel is None and g.prey(b) != spot(g.player)


def test_it_does_not_step_in_for_what_you_did_to_yourself_or_against_its_friends(three):
    for own in (True, False):
        g, a, (x, y), put = three()
        b = put("faction_nobody", (x + 1, y + 1))
        g.hunt["hurts"]["faction_nobody"] = -STAND
        a.faction, a.sore = a.faction if own else "faction_nobody", 9
        add(g.marks, spot(g.player), FIRE, 5, 1)
        g.signed = {} if own else {spot(g.player): a}
        g.wait()
        assert not getattr(b, "sworn", None) and not b.awake


def test_a_walk_of_the_page_never_ends_in_striking_a_friend(play):  # noqa: F811
    s = play()
    g = s.game
    for a in g.holders.values():
        g.hunt = g.__dict__.get("hunt") or T.mind(g)
        g.hunt["hurts"][T.house(a)] = -STAND
    for _ in range(300):
        if (s.do_explore(None) or {}).get("arrived"):
            break
    a = next(a for a in g.holders.values() if max(abs(a.x - g.player.x), abs(a.y - g.player.y)) == 1)
    assert a.hp == a.max_hp and not a.awake and any("no longer stands with you" in o[3] for o in s.can(g.ahead()))


def test_who_is_called_by_somebody_it_hates_comes_and_goes_for_the_caller(three):
    g, a, (x, y), put = three()
    b = put("faction_nobody", (x + 5, y))
    a.bound, b.bound, a.called, b.awake, a.open = b, a, b, True, 0
    b.__dict__.pop("called", None)
    g.wait()
    assert a.quarrel is b and b.quarrel is a and not a.bound and not b.bound and a.called is b and g.lent(a, FIRE) is None


@pytest.fixture
def near_death(three):
    """You at half your life, hurt this very turn by the hunter's kind, and a house at odds with it that stands with you."""
    g, a, (x, y), put = three()
    house = next(r["factionId"] for r in g.m["regions"] if T.land(g, r["factionId"]) and T.at_odds(g, r["factionId"], T.house(a)))
    g.hunt["hurts"][house] = -STAND
    a.open = a.sore = 99
    a.__dict__.pop("_tag", None)              # one that came after the page's list was made has no name for it yet: it gets one
    assert T.helper(g, a) == house and any(s[0] == a._tag for s in told(g)["sends"])
    g.player.max_hp, g.player.hp = 100, 50
    add(g.marks, spot(g.player), FIRE, 5, 1)
    g.signed = {spot(g.player): a}
    g.shown = g.ahead()
    g.wait()
    return g, a, house


def test_badly_hurt_help_comes_where_and_when_the_page_said(near_death):
    g, a, house = near_death
    cx, cy, left, _, here = told(g)["aid"]
    assert not here and left == AID
    for n in range(left):
        assert not told(g)["aid"][4] and told(g)["aid"][2] == left - n
        g.wait()
    b = g.hunt["aid"]["who"]
    assert told(g)["aid"][4] and T.house(b) == house and T.spares(g, b) and b.quarrel is a and max(abs(b.x - cx), abs(b.y - cy)) < 2      # there, and at work at once
    was = a.hp
    for _ in range(STAY + 2):
        g.wait()
    assert a.hp < was and g.hunt["aid"] is None and not any(o is b for o in g.actors) and g.hunt["hurts"][house] == 0      # spent


def test_no_help_and_nothing_spent_once_it_is_over(near_death):
    g, a, house = near_death
    g.actors.remove(a)
    g.wait()
    assert g.hunt["aid"] is None and g.hunt["hurts"][house] == -STAND


def test_strike_your_helper_and_it_leaves(near_death):
    g, a, house = near_death
    for _ in range(AID):
        g.wait()
    b = g.hunt["aid"]["who"]
    g.player.x, g.player.y = next((b.x + i, b.y + j) for i, j in ((-1, 0), (1, 0), (0, 1), (0, -1)) if g.level.walkable(b.x + i, b.y + j) and g.actor_at(b.x + i, b.y + j) is None)
    g.marks.clear()
    g.try_move(b.x - g.player.x, b.y - g.player.y)
    g.wait()
    assert g.hunt["aid"] is None and not any(o is b for o in g.actors) and not g.hunt["hurts"][house] <= -STAND
