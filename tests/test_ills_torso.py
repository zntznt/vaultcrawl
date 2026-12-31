"""Three injuries of the torso: what each takes, what it lets you do, how it ends, that what the page says comes true, and one meeting nobody planned."""
import random
import re

import pytest

from tests.test_heavy_deaf import meet
from tests.test_relight import arena, play  # noqa: F401
from tests.test_toys_body import game, sums  # noqa: F401
from tests.test_toys_senses import keeper  # noqa: F401
from web.ills import ILLS
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, WATER, add
from web.relight import BODY, SPARKS, Relit
from web.serve import DIRS
from web.toys import TOYS
from web.toys.body import STAYS
from web.toys.senses import wits

me = lambda g: (g.player.x, g.player.y)
toy = lambda name: next(t for t in TOYS if t.name == name)


def have(g, key, times=1):
    f = BODY.of(g)
    for _ in range(times):
        BODY._harm(g, f, "torso", 1 << ILLS[key].by[0])
    f["ill"]["torso"]["turn"] = -1
    g.phased = False
    assert BODY.ails(g, key)
    return ILLS[key].its(g)


def bare(play, monkeypatch, key, times=1):  # noqa: F811
    """You and one keeper that does nothing, on a floor with nothing on it."""
    g, a, at = arena(play)
    for does in ("_lay", "_walk", "_call"):
        monkeypatch.setattr(Relit, does, lambda *_: False)
    g.level.grass, g.level.ice, g.level.pools, g.marks, g._town_tiles = frozenset(), {}, set(), {}, set()
    g.system("reactions").props.clear()
    a.open, a.max_hp, a.hp = 99, 9999, 9999
    g.player.max_hp = g.player.hp = 27
    BODY.of(g)
    its = have(g, key, times)
    g.player.hp = g.player.max_hp
    BODY.of(g)
    return g, a, at, its


def use(g, *arg):
    TOYS[TOYS.index(BODY)].do(g, [*arg])


def distant(g):
    """Something far off, so that it is not quiet."""
    add(g.marks, (-50, -50), WATER, 1, 6)


def test_no_injury_costs_nothing_and_changes_nothing(game):  # noqa: F811
    _, g = game
    assert BODY.has(g) == [] and g.most() == SPARKS + g.boons["arch"] and not g.sense.inked(g) and not g.sense.hidden(g)
    assert BODY.sticks(g, 63) == 63


@pytest.mark.parametrize("key", ["ink", "soaked", "flicker"])
def test_whatever_a_page_sends_is_safe(play, monkeypatch, key):  # noqa: F811
    g, _, (x, y), _ = bare(play, monkeypatch, key)
    distant(g)
    was = g.turn, g.player.hp, g.sparks
    g.sparks = 0
    for arg in ([], ["spit"], ["spit", "1"], ["spit", "x", "y"], ["spit", "-1", "0"], ["spit", "99999", "99999"], ["spit", "9" * 5000, "1"], ["spit", "\u00b2", "1"], ["spit", str(x + 1), str(y), "0"], ["stay"], ["vanish"], ["vanish", "x"], ["nothing"]):
        use(g, key, *arg)
    assert (g.turn, g.player.hp) == was[:2]
    TOYS[TOYS.index(BODY)].do(g, [key, 3])
    sums(g)


# ---------------------------------------------------------------- Leaking Ink
def scented(keeper):  # noqa: F811
    """A keeper with eyes and a little nose, that has lost you beside the end of your trail."""
    g, a, (x, y) = keeper(at=4)
    field = g.system("senses")
    field.scent.clear()
    g.level.pools = set()
    g.system("reactions").props.clear()
    for k, i in enumerate((3, 2, 1)):
        field.scent[x + i, y] = [2 + k, id(g.player)]
    return g, a, (x, y)


def test_every_nose_follows_the_ink_to_its_end_and_over_water(keeper):  # noqa: F811
    g, a, (x, y) = scented(keeper)
    assert g.sense.trail(g, a) is None             # five turns old at most, and this is nine
    have(g, "ink")
    assert g.sense.trail(g, a) == (x + 3, y)
    g.level.pools = {(x + 3, y)}
    assert g.sense.trail(g, a) == (x + 3, y)
    assert "over wet ground too" in str(g.sense.says(g, a))
    g.masked = g.turn + 5                          # what hides your smell hides this
    assert g.sense.trail(g, a) is None


def test_ink_puts_the_fire_out_under_you_for_one_life(play, monkeypatch):  # noqa: F811
    g, a, _, _ = bare(play, monkeypatch, "ink")
    add(g.marks, me(g), FIRE, 6, 1)
    offer = next(o for o in BODY.strike(g) if o[2][1][:2] == ["ink", "spit"])
    assert offer[2][1][2:] == [str(v) for v in me(g)] and offer[4] and "at your feet" in offer[3] and offer[3].endswith("Costs you 1 life")
    was, turn = g.player.hp, g.turn
    use(g, *offer[2][1])
    assert g.player.hp == was - 1 and g.turn == turn + 1 and BODY.ails(g, "ink")
    sums(g)


def test_ink_carries_a_charge_under_a_foe_by_the_number_it_says(play, monkeypatch):  # noqa: F811
    g, a, (x, y), _ = bare(play, monkeypatch, "ink")
    a.x, a.burden = x + 4, ""
    g.level.pools = {(x + 4, y)}
    add(g.marks, (x + 2, y), CHARGE, 5, 1)
    assert g.feels(a, 5) and not g.ahead()[0].get((a.x, a.y), (0,))[0]
    ways = {tuple(c): (words, hot) for c, words, hot, _ in ILLS["ink"].ways(g)}
    assert (x + 4, y) not in ways and ways[x + 3, y][1]        # it is wet already, and one square is missing
    said = int(re.search(r"takes (\d+) now", ways[x + 3, y][0])[1])
    was = a.hp
    use(g, "ink", "spit", str(x + 3), str(y))
    assert was - a.hp == said > 0


def test_ink_never_takes_the_last_of_a_part_and_never_injures(play, monkeypatch):  # noqa: F811
    g, a, _, _ = bare(play, monkeypatch, "ink")
    f = BODY.of(g)
    distant(g)
    for _ in range(60):
        BODY.fresh(g).clear()
        g.system("reactions").props.clear()
        c = next(iter(ILLS["ink"]._squares(g)))
        use(g, "ink", "spit", *map(str, c))
        sums(g)
        assert len(f["ill"]) == 1
    assert g.player.hp == sum(f["has"].values()) and max(f["has"].values()) == 1
    turn = g.turn
    use(g, "ink", "spit", *map(str, me(g)))
    assert g.turn == turn and not ILLS["ink"].ways(g)


def test_ink_keeps_off_what_is_laid_out_to_be_thought_about(play, monkeypatch):  # noqa: F811
    g, _, (x, y), _ = bare(play, monkeypatch, "ink")
    c = (x + 2, y)
    assert c in ILLS["ink"]._squares(g)
    monkeypatch.setattr(toy("puzzles"), "those", lambda g: [dict(tiles={c}, done=False)])
    assert c not in ILLS["ink"]._squares(g)
    monkeypatch.setattr(toy("puzzles"), "those", lambda g: [dict(tiles={c}, done=True)])
    assert c in ILLS["ink"]._squares(g)
    for ground in (g._town_tiles, g.level.pools):
        ground.add(c)
        assert c not in ILLS["ink"]._squares(g)
        ground.clear()
    g.level.ice = {c: (3, False)}
    turn = g.turn
    use(g, "ink", "spit", *map(str, c))
    assert g.turn == turn and c not in g.wet()


@pytest.mark.parametrize("how", ["on", "ice", "fresh"])
def test_cold_sets_the_ink_unless_it_is_grave(play, monkeypatch, how):  # noqa: F811
    for times in (1, 3):
        g, _, _, _ = bare(play, monkeypatch, "ink", times)
        distant(g)
        g.wait(False)
        assert BODY.ails(g, "ink")
        if how == "on":
            BODY.of(g)["on"] = {ICE: STAYS[ICE]}
        elif how == "ice":
            g.level.ice = {me(g): (5, False)}
        else:
            add(g.marks, me(g), ICE, 1, 1)
        g.wait(False)
        assert BODY.ails(g, "ink") == (times == 3)


def scatter(g, a, rng, at):
    x, y = at
    g.marks, g.level.pools, g.level.ice = {}, {(x + i, y + j) for i in range(7) for j in (-1, 0, 1) if rng.random() < .3}, {}
    g.level.grass = frozenset((x + i, y + j) for i in range(7) for j in (-1, 0, 1) if rng.random() < .3) - g.level.pools
    g.system("reactions").props.clear()
    BODY.fresh(g).clear()
    BODY.of(g)["on"] = {}
    g.phased, g.deed, g.run = False, "", 0
    g.player.x, g.player.y = x + 1, y + rng.choice((-1, 0, 1))
    a.x, a.y, a.hp, a.open = x + rng.randrange(2, 6), y, a.max_hp, 99
    g._arrive()
    for _ in range(rng.randrange(1, 12)):
        add(g.marks, (x + rng.randrange(7), y + rng.choice((-1, 0, 1))), rng.randrange(6), rng.randrange(1, 6), rng.choice((1, 1, 2, 3)))
    if rng.random() < .5:
        add(g.marks, me(g), FIRE, rng.randrange(1, 6), 1)
    distant(g)


def test_what_the_ink_says_comes_true(play, monkeypatch):  # noqa: F811
    g, a, at, _ = bare(play, monkeypatch, "ink")
    rng, seen, hits, saves = random.Random(4), 0, 0, 0
    monkeypatch.setattr(BODY, "_harm", lambda *_: None)        # one injury at a time
    monkeypatch.setattr(ILLS["ink"], "settled", lambda g: "")
    while seen < 200:
        g.player.hp = g.player.max_hp
        BODY.of(g)
        scatter(g, a, rng, at)
        ways = ILLS["ink"].ways(g)
        if not ways:
            continue
        c, words, _, _ = rng.choice(ways[:4])
        seen += 1
        safe = g.haven(me(g))
        due = g.felt((g.ahead()[0]).get(me(g), (0,))[0])
        foe, mine = a.hp, g.player.hp
        use(g, "ink", "spit", *map(str, c))
        lost = mine - g.player.hp
        assert lost == 1 if "coming under you goes up in steam" in words or safe else 1 <= lost <= 1 + due, (words, lost, due)
        saves += "under you" in words
        if said := re.search(r"takes (\d+) (now|next turn)( if it stays)?", words):
            if said[2] == "now":
                hits += 1
                assert foe - a.hp == int(said[1]), words
    assert hits > 10 and saves > 10


def test_ink_puts_out_a_smouldering_hand(play, monkeypatch):  # noqa: F811
    """Not planned: wet ground is wet ground, and the arms that smoulder ask for nothing else."""
    g, _, _, _ = bare(play, monkeypatch, "ink")
    distant(g)
    f = BODY.of(g)
    BODY._harm(g, f, "arms")
    f["ill"]["arms"]["turn"] = -1
    assert BODY.ails(g, "smoulder")
    g.phased = False
    use(g, "ink", "spit", *map(str, me(g)))
    assert not BODY.ails(g, "smoulder")


# ---------------------------------------------------------------- Soaked Through
def test_rest_does_not_mend_the_soaked_and_is_not_used_up(game):  # noqa: F811
    s, g = game
    g.holders.clear()                              # or every room whose keeper is gone lights by itself
    g.actors[:], g.marks = [], {}
    room = next(n for n in g.level.room_of if g._room(n))
    g.lit.add(room)
    g._town_tiles |= set(g._room(room))
    g.player.x, g.player.y = next(c for c in sorted(g._room(room)) if g.level.walkable(*c))
    g.player.hp = 10
    assert g.resting() == room and any("Rest in the light" in o[3] for o in s.state()["can"])
    have(g, "soaked")
    g.player.hp = 10
    had = g.rested[room]
    assert not any("Rest in the light" in o[3] for o in s.state()["can"])
    g.wait()
    assert g.player.hp == 10 and g.rested[room] == had
    BODY.heal(g, "torso", "")
    g.wait()
    assert g.player.hp > 10


def test_the_next_fire_does_no_harm_and_dries(play, monkeypatch):  # noqa: F811
    g, _, _, _ = bare(play, monkeypatch, "soaked")
    distant(g)
    add(g.marks, me(g), ACID, 3, 1)
    was = g.player.hp
    g.wait(False)
    assert g.player.hp < was and BODY.ails(g, "soaked")        # only fire
    BODY.of(g)["on"], was = {}, g.player.hp
    BODY.fresh(g).clear()
    for e in (FIRE, ACID, CHARGE):
        add(g.marks, me(g), e, 5, 1)
    offer = next(o for o in BODY.strike(g) if o[2][1] == ["soaked", "stay"])
    assert "does you no harm" in offer[3]
    use(g, *offer[2][1])
    assert g.player.hp == was and not BODY.ails(g, "soaked") and FIRE not in BODY.of(g)["on"]
    add(g.marks, me(g), FIRE, 5, 1)
    g.wait(False)
    assert g.player.hp < was                       # once


def test_a_grave_soaking_never_dries(play, monkeypatch):  # noqa: F811
    g, _, _, _ = bare(play, monkeypatch, "soaked", 3)
    distant(g)
    for _ in range(3):
        was = g.player.hp
        add(g.marks, me(g), FIRE, 5, 1)
        g.wait(False)
        assert g.player.hp == was and BODY.ails(g, "soaked")


def test_what_the_page_says_of_a_blast_is_what_it_does_to_the_soaked(play, monkeypatch):  # noqa: F811
    g, a, at, its = bare(play, monkeypatch, "soaked")
    rng, dried, hurt = random.Random(7), 0, 0
    monkeypatch.setattr(BODY, "_harm", lambda *_: None)
    monkeypatch.setattr(ILLS["soaked"], "settled", lambda g: "")
    for _ in range(200):
        g.player.hp = g.player.max_hp
        BODY.of(g)
        its.clear()
        scatter(g, a, rng, at)
        says, was = g.felt(g.ahead()[0].get(me(g), (0,))[0]), g.player.hp
        free = ILLS["soaked"]._free(g)
        g.wait(False)
        assert was - g.player.hp == says and (not free or its.get("dry"))
        dried, hurt = dried + bool(its.get("dry")), hurt + bool(says)
    assert dried > 10 and hurt > 10


def test_a_fire_of_your_own_dries_you(play, monkeypatch):  # noqa: F811
    """Not planned: dry grass you set light to yourself is a towel."""
    g, _, (x, y), _ = bare(play, monkeypatch, "soaked")
    distant(g)
    g.level.grass = frozenset({me(g), (x + 2, y)})
    add(g.marks, (x + 2, y), FIRE, 4, 1)
    was = g.player.hp
    g.wait(False)
    g.wait(False)
    assert g.player.hp == was and not BODY.ails(g, "soaked")


# ---------------------------------------------------------------- Flickering
def test_you_hold_one_spark_fewer(play, monkeypatch):  # noqa: F811
    g, _, _ = arena(play)
    BODY.of(g)
    g.sparks = most = g.most()
    have(g, "flicker")
    assert g.sparks == g.most() == most - 1


def test_to_vanish_is_to_be_nowhere_for_a_turn(keeper):  # noqa: F811
    g, a, (x, y) = keeper()
    have(g, "flicker")
    g.sparks, was = 2, g.player.hp
    assert g.knows(a)
    add(g.marks, me(g), FIRE, 9, 1)
    pin = me(g)
    offer = next(o for o in BODY.strike(g) if o[2][1] == ["flicker", "vanish"])
    n = int(re.search(r"the (\d+) under you", offer[3])[1])
    assert n == g.born(9) and "loses you" in offer[3]
    use(g, *offer[2][1])
    assert g.player.hp == was and g.sparks == 1 and not g.knows(a) and wits(a)["pin"] == pin and not BODY.of(g)["on"]
    g.try_move(-1, 1)
    assert not g.knows(a) and g.prey(a) == pin != me(g)        # one more turn
    g.wait(False)
    assert g.knows(a)


def test_the_second_turn_is_hidden_and_not_safe(play, monkeypatch):  # noqa: F811
    g, _, _, _ = bare(play, monkeypatch, "flicker")
    distant(g)
    g.sparks = 1
    use(g, "flicker", "vanish")
    add(g.marks, me(g), CHARGE, 4, 1)
    was = g.player.hp
    said = g.felt(g.ahead()[0][me(g)][0])
    g.wait(False)
    assert was - g.player.hp == said > 0


def test_three_sparks_however_you_come_by_them(play, monkeypatch):  # noqa: F811
    for times in (1, 3):
        g, _, _, _ = bare(play, monkeypatch, "flicker", times)
        distant(g)
        for k in range(3):
            assert ILLS["flicker"].show(g, set())["left"] == 3 - k
            g.sparks = 0
            g.sparks += 1
            g.wait(False)
        assert BODY.ails(g, "flicker") == (times == 3)
        assert g.most() == SPARKS + g.boons["arch"] - (times == 3)


def test_what_vanishing_says_comes_true(play, monkeypatch):  # noqa: F811
    g, a, at, its = bare(play, monkeypatch, "flicker")
    a.kind = "golem"
    rng, went, lost = random.Random(9), 0, 0
    for _ in range(200):
        g.player.hp = g.player.max_hp
        BODY.of(g)
        a.__dict__.pop("wits", None)
        scatter(g, a, rng, at)
        a.awake, g.sparks = True, 1
        its.update(gone=0, had=g.earned)
        w = ILLS["flicker"].would(g)
        assert g.felt(g.ahead()[0].get(me(g), (0,))[0]) >= bool(w and w["n"])
        if not w:
            continue
        was = g.player.hp
        use(g, "flicker", "vanish")
        assert g.player.hp == was and g.sparks == g.earned - its["had"] and not BODY.of(g)["on"]      # what goes off may earn one back
        assert not any(g.knows(b) for b in w["who"])
        went, lost = went + bool(w["n"]), lost + len(w["who"])
    assert went > 10 and lost > 10


@pytest.mark.parametrize("ill", [False, True])
def test_a_step_nobody_hears_leaves_the_listening_one_facing_where_you_were(play, monkeypatch, ill):  # noqa: F811
    """Not planned: a keeper that nothing hurts while it is turned to you, and that turns to whatever makes a noise."""
    g, a = meet(play)
    monkeypatch.setattr(Relit, "_lay", lambda *_: False)
    monkeypatch.setattr(Relit, "_walk", lambda *_: False)
    distant(g)
    BODY.of(g)
    if ill:
        have(g, "flicker")
        g.sparks = 1
        assert "does not hear your next step" in ILLS["flicker"].offers(g, True)[0][1]
        use(g, "flicker", "vanish")
    else:
        g.wait(False)
    was = me(g)
    i, j = next((i, j) for i, j in DIRS.values() if g.level.walkable(was[0] + i, was[1] + j) and g.actor_at(was[0] + i, was[1] + j) is None and (was[0] + i, was[1] + j) not in g.steps and (was[0] + i, was[1] + j) not in g._gates)
    g.try_move(i, j)
    assert me(g) != was and a.ear[0] == (was if ill else me(g))
