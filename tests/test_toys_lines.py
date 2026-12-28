"""One colour to a line: what it promises, and what it does with rules that know nothing of it."""
import json
import pathlib

import pytest

from tests.test_relight import arena, play  # noqa: F401
from web.marks import CHARGE, FIRE, ICE, LIGHT, WATER, add
from web.relight import SCRAP
from web.toys import TOYS
from web.toys.lines import FAR, MEET
from web.trades import TRADES

T = next(t for t in TOYS if t.name == "lines")


@pytest.fixture
def ring(play):  # noqa: F811
    """You at (1,0), a keeper at (3,0) of a floor of seven by three, no trade, nothing lying about. `put` lays a crystal without moving time."""
    g, a, (x, y) = arena(play)
    a.kind, a.shape, a.score, a.kinds, a.hp, a.max_hp = "beast", "jab", [("wall", FIRE)], [FIRE, ICE, WATER], 200, 200
    g.system("decay").corpses.clear()
    g.level.bodies = {}

    def put(i, j, e, rest=True):
        g.system("structures").crystals[x + i, y + j] = 0
        g.level.bodies[x + i, y + j] = e
        if rest:
            T.at(g)["was"] = g.loads
    T.at(g)["was"] = g.loads
    return g, a, put, lambda i, j=0: (x + i, y + j)


def drawn(g, a, e, shape="wall"):
    return set(g.inked) if g._inked(a, (shape, e), 2) else set()


def test_it_closes_its_row_and_column_to_its_own_colour_and_no_other(ring):
    g, a, put, at = ring
    whole = drawn(g, a, FIRE)
    assert whole == {at(1, -1), at(1), at(1, 1)}
    put(0, 0, FIRE)
    assert drawn(g, a, FIRE) == whole - {at(1)} and drawn(g, a, ICE) == whole
    shut = T.closes(g, FIRE)
    assert at(0) in shut and at(FAR) in shut and at(FAR + 1) not in shut and at(1, 1) not in shut and not T.closes(g, ICE)


def test_something_solid_ends_the_line(ring):
    g, a, put, at = ring
    put(0, 0, FIRE)
    x, y = at(2)
    g.level.tiles[y][x] = "#"
    assert at(1) in T.closes(g, FIRE) and at(3) not in T.closes(g, FIRE)


def test_a_tie_lends_nothing_there_either(ring, monkeypatch):
    g, a, put, at = ring
    monkeypatch.setattr(type(g), "lent", lambda self, a, e: WATER)
    put(0, 0, WATER)
    marks = g._inked(a, ("wall", FIRE), 2)
    assert not marks[at(1)][0][WATER] and marks[at(1)][0][FIRE] and marks[at(1, 1)][0][WATER]


def test_shut_out_it_sets_off_what_shuts_it_out_and_that_was_its_turn(ring):
    g, a, put, at = ring
    put(0, 0, FIRE)
    a.open = 0
    assert T.show(g, {at(i, j) for i in range(7) for j in (-1, 0, 1)})["tug"] == [[*at(3), *at(0)]]
    g.wait()
    assert at(0) not in g.loads and not a.wind and g.marks and g.player.hp == 999 and g.fair()      # seen first
    g.marks = {}
    g.wait()
    assert a.wind                                  # and now it can


def test_one_that_lies_beside_it_comes_at_you_instead(ring):
    g, a, put, at = ring
    put(4, 0, FIRE)
    a.open = 0
    g.wait()
    assert at(4) not in g.loads and g.marks[at(1)][0][FIRE] and any(f["t"] == "shove" and f.get("by") for f in g.fx)


def test_with_a_second_colour_it_is_not_shut_out(ring):
    g, a, put, at = ring
    a.score, a.open = [("wall", FIRE), ("wall", ICE)], 0
    put(0, 0, FIRE)
    g.wait()
    assert at(0) in g.loads and at(1) not in g.marks and at(1, 1) in g.marks


def test_what_has_long_been_at_rest_stays_and_what_comes_to_rest_in_line_goes_off(ring):
    g, a, put, at = ring
    put(0, 0, FIRE)
    put(5, 0, FIRE)
    g.wait()
    assert len(g.loads) == 2
    del g.level.bodies[at(5)], g.system("structures").crystals[at(5)]
    g.wait()
    put(5, 0, FIRE, rest=False)
    g.wait()
    assert not g.loads and any(f["t"] == "clash" for f in g.fx)


def test_the_words_of_the_shove_are_what_happens(ring):
    g, a, put, at = ring
    g.player.x, g.player.y = at(0, 1)
    put(1, 1, LIGHT)
    put(6, -1, LIGHT)
    a.x, a.y = at(6, 0)
    a.kind = "beast"
    offers = [o for o in T.strike(g) if o[1] == "shove" and "both go off" in o[3]]
    assert len(offers) == 1 and offers[0][4]
    n, was = int(offers[0][3].split("both go off, ")[1].split()[0]), a.hp
    g.shove(1, 0)
    assert a.hp == was and not g.loads
    g.wait()
    assert was - a.hp == n > 0


@pytest.mark.parametrize("apart", [MEET, 3])
def test_every_square_between_goes_off(ring, apart):
    g, a, put, at = ring
    g.player.x, g.player.y = at(6, 1)
    a.x, a.y = at(6, -1)
    put(0, 0, ICE)
    w = T._clash(g, at(apart), ICE)
    assert {at(i) for i in range(apart + 1)} <= {t for t, *_ in w["seeds"]} and T._clash(g, at(apart), FIRE) is None


def test_set_down_what_you_carry(ring):
    g, a, put, at = ring
    g.held = FIRE
    offer = next(o for o in T.strike(g) if o[1] == "use")
    assert "no attack in fire" in offer[3]
    for junk in (None, 3, [], {}, "x", ["set"]):
        T.do(g, junk)
    assert g.held == FIRE and not g.loads
    turn = g.turn
    T.do(g, offer[2][1])
    assert g.held is None and g.loads == {at(1): FIRE} and g.turn == turn + 1 and at(1) not in drawn(g, a, FIRE)
    T.do(g, "set")
    assert g.turn == turn + 1


def test_the_page_can_read_it(ring):
    g, a, put, at = ring
    put(0, 0, FIRE)
    a.score = [("wall", FIRE), ("wall", ICE)]
    known = {at(i, j) for i in range(7) for j in (-1, 0, 1)}
    g.marks = g._inked(a, ("wall", FIRE), 2)
    d = json.loads(json.dumps(T.show(g, known)))
    assert [*at(1), FIRE] in d["holes"] and d["lines"][0][:2] == [[*at(0)], FIRE] and not d["tug"]
    a.awake = False
    assert T.show(g, known) is None


# ---------------------------------------------------------------- it says nothing that this turn's marks undo
EVERY = [(i, j) for i in range(7) for j in (-1, 0, 1)]


def tugs(g, at):
    return (T.show(g, {at(i, j) for i, j in EVERY}) or {}).get("tug", [])


def test_nobody_is_said_to_set_off_what_goes_off_by_itself_first(ring):
    g, a, put, at = ring
    put(0, 0, FIRE)
    a.open = 0
    assert tugs(g, at)
    add(g.marks, at(0, 1), ICE, 2, 1)
    assert not tugs(g, at)
    g.wait()
    assert not g.loads and not any(f["t"] == "tug" for f in g.fx)


def test_nor_what_a_charge_takes_along(ring):
    g, a, put, at = ring
    put(0, 0, FIRE)
    put(5, 1, CHARGE)
    a.open = 0
    assert tugs(g, at)
    add(g.marks, at(6, 1), ICE, 2, 1)              # beside the charge only, and that finds the fire
    assert not tugs(g, at)
    g.wait()
    assert not g.loads and not any(f["t"] == "tug" for f in g.fx)


@pytest.mark.parametrize("element, hp", [(FIRE, 1), (ICE, 200)])
def test_nor_is_it_said_of_one_the_marks_catch(ring, element, hp):
    g, a, put, at = ring
    put(0, 0, FIRE)
    a.open, a.hp = 0, hp
    add(g.marks, at(3), element, 2, 1)
    assert not tugs(g, at)
    g.wait()
    assert not any(f["t"] == "tug" for f in g.fx)  # felled, or held for a turn


def second(g, a, c):
    b = type(a).__new__(type(a))
    b.__dict__.update(a.__dict__)
    b.source, b._tag, b.x, b.y = "nobody", -1, *c
    g.actors.append(b)
    return b


def test_nor_of_what_goes_off_with_one_that_falls_this_turn(ring):
    g, a, put, at = ring
    put(0, 0, FIRE)
    a.x, a.y, a.open = *at(3, 1), 0
    b = second(g, a, at(4))
    b.hp = 1
    assert tugs(g, at)
    add(g.marks, at(4), LIGHT, 2, 1)
    assert not tugs(g, at)
    g.wait()
    assert b not in g.actors and any(f["t"] == "clash" for f in g.fx) and not any(f["t"] == "tug" for f in g.fx)


def test_one_crystal_is_promised_to_one_creature(ring):
    g, a, put, at = ring
    b = second(g, a, at(3, 1))
    put(0, 0, FIRE)
    a.open = b.open = 0
    said = tugs(g, at)
    assert len(said) == 1
    g.wait()
    assert [[*f["at"], *f["to"]] for f in g.fx if f["t"] == "tug"] == said


def shoving(ring):
    """You at (0,1) with a body of light beside you, another at (6,-1): shoved along, the first comes to rest in line with it."""
    g, a, put, at = ring
    g.player.x, g.player.y = at(0, 1)
    put(1, 1, LIGHT)
    put(6, -1, LIGHT)
    a.x, a.y = at(6, 0)
    return g, a, put, at, lambda: [o[3] for o in T.strike(g) if o[1] == "shove"] + [T.rests(g, at(6, 1), LIGHT, at(1, 1))]


@pytest.mark.parametrize("spot", [(5, 1), (5, -1)])
def test_both_go_off_is_not_said_if_a_mark_sets_one_of_them_off_first(ring, spot):
    g, a, put, at, said = shoving(ring)
    assert sum("both go off" in w for w in said()) == 2
    add(g.marks, at(*spot), ICE, 2, 1)
    assert not any("both go off" in w for w in said())
    g.shove(1, 0)
    assert not any(f["t"] == "clash" for f in g.fx)


def test_what_is_burst_that_very_turn_is_not_said_to_close_anything(ring):
    g, a, put, at = ring
    g.held = FIRE
    assert any("no attack in fire" in o[3] for o in T.strike(g))
    add(g.marks, at(1, 1), ICE, 2, 1)
    assert not T.strike(g)


def test_both_go_off_is_not_said_if_somebody_may_use_it_up_first(ring):
    g, a, put, at = ring
    put(4, 0, FIRE)
    a.x, a.y = at(3, 1)
    a.score, a.wind, a.commit, a.open = [("wall", ICE), ("wall", WATER)], [at(1, 1)], 2, 0
    assert not T.rests(g, at(1), FIRE)             # it is about to lay water on you, and fire beside you undoes that
    a.score = [("wall", WATER), ("wall", ICE)]
    assert "both go off" in T.rests(g, at(1), FIRE)


def test_its_signs_are_its_own():
    page = (pathlib.Path(__file__).parents[1] / "web" / "toys_lines.js").read_text()
    assert "brackets(" not in page and "fold" not in page      # those say "it lands here", and "saved up here"


# ---------------------------------------------------------------- what nobody wrote
def test_by_itself_what_you_fell_in_line_goes_off(ring):
    g, a, put, at = ring
    b = type(a).__new__(type(a))
    b.__dict__.update(a.__dict__)
    b.hp, b.source, b.x, b.y = 1, "nobody", *at(2)
    g.actors.append(b)
    put(6, 0, FIRE)
    a.x, a.y = at(4)
    g.try_move(1, 0)
    assert b not in g.actors and not g.loads and g.ahead()[0][at(4)][0] > 0      # it fell beside you, and its fire found the other


def test_by_itself_a_run_sends_the_body_into_line(ring):
    g, a, put, at = ring
    a.hp, a.x, a.y = 1, *at(3)
    put(6, 1, FIRE)
    g.player.x, g.player.y = at(0)
    g.holders.clear()                              # its room would light, and sweep the floor
    a.source = "nobody"
    g.try_move(1, 0)
    g.try_move(1, 0)
    assert g.runs(a) == 2
    to = g.flies(a)["to"]
    put(to[0] - at(0)[0], -1, FIRE)
    g.try_move(1, 0)
    assert a not in g.actors and any(f["t"] == "clash" and f["at"] == [*to] for f in g.fx)


def test_by_itself_a_pull_brings_it_into_line(ring):
    g, a, put, at = ring
    put(0, 0, WATER)
    put(1, -1, WATER)
    a.x, a.y = at(6)
    w = g.heft(1, 0)
    assert w["kind"] == "pull" and "in line with other water" in T.rests(g, w["to"], w["element"], w["at"])
    g.shove(1, 0)
    assert any(f["t"] == "clash" for f in g.fx) and not g.loads


def test_by_itself_a_revenant_that_lies_down_closes_its_lines_and_can_be_finished_by_them(ring):
    g, a, put, at = ring
    a.kind = "revenant"
    TRADES["revenant"].arm(g, a)
    a.score, a.hp = [("wall", FIRE)], 1
    g.player.x, g.player.y = at(2)
    g._ping(a, 5)
    assert a.down and at(3) in g.loads and at(5) in T.closes(g, FIRE)
    put(6, 0, FIRE)
    T.at(g)["was"] = {at(6): FIRE}
    g.wait()
    assert at(3) not in g.loads and a.broken       # its own body went off with the other: it will not get up


def test_by_itself_your_ally_draws_nothing_there(ring):
    g, a, put, at = ring
    put(1, 1, FIRE)
    a.allegiance = "companion"
    assert at(1) not in drawn(g, a, FIRE)


def test_by_itself_an_echo_draws_nothing_there_but_strikes_back_all_the_same(ring):
    g, a, put, at = ring
    a.kind = "echo"
    TRADES["echo"].arm(g, a)
    a.score = [("wall", FIRE)]
    put(0, 0, FIRE)
    a.x, a.y = at(2)
    assert at(1) not in drawn(g, a, FIRE)
    TRADES["echo"]._strike(g, a, "go", (-1, 0))
    assert g.marks[at(1)][0][FIRE] == g.might() > SCRAP


def test_by_itself_a_charge_in_line_runs_through_the_puddle_between(ring):
    g, a, put, at = ring
    g.level.pools = {at(3, 0), at(3, 1), at(4, 1), at(5, 1)}
    g.player.x, g.player.y = at(0, -1)
    a.x, a.y = at(5, 1)
    put(0, 0, CHARGE)
    put(6, 0, CHARGE, rest=False)
    g.wait()
    assert g.ahead()[0][at(5, 1)][0] > g.force()


def test_by_itself_a_paper_cup_turns_a_mark_into_what_stops_the_next(ring):
    g, a, put, at = ring
    next(t for t in TOYS if t.name == "brews").at(g)[at(1, 1)] = ["cup", 1, FIRE]
    assert at(1) in drawn(g, a, FIRE)
    g.wait()
    assert g.loads == {at(1, 1): FIRE} and at(1) not in drawn(g, a, FIRE)


def test_by_itself_a_blast_beside_the_crystal_opens_the_line_again(ring):
    g, a, put, at = ring
    put(0, 0, FIRE)
    add(g.marks, at(0, 1), ICE, 2, 1)
    g.wait()
    assert not T.closes(g, FIRE)


def test_nobody_is_ever_shut_in_by_a_clash(ring):
    g, a, put, at = ring
    put(0, 0, FIRE)
    put(4, 0, FIRE, rest=False)
    g.wait()
    assert g.fair() and not g.ahead()[0].get(at(1), (0,))[0]


def test_by_itself_a_clash_sets_off_the_machine_it_passes(ring):
    g, a, put, at = ring
    a.x, a.y = at(6, 1)
    g.player.x, g.player.y = at(0, 1)
    g.level.rigs[at(3, -1)] = ["ladle", 0]
    put(1, 0, FIRE)
    put(6, 0, FIRE, rest=False)
    g.wait()
    g.wait()
    assert g.rigs[at(3, -1)][1]


def test_by_itself_a_clash_fills_shut_wings(ring):
    g, a, put, at = ring
    a.kind = "wisp"
    TRADES["wisp"].arm(g, a)
    a.open, a.flap, a.lull, a.score = 0, 1, 5, [("wall", ICE)]
    a.x, a.y = at(4, 1)
    g.player.x, g.player.y = at(0, 1)
    put(2, 0, FIRE)
    put(6, 0, FIRE, rest=False)
    g.wait()
    hp, due = a.hp, g.ahead()[0][at(4, 1)][0]
    g.wait()
    assert due and a.hp == hp and a.let and g.marks[at(4, 1)][0][FIRE] >= due      # it went in, and comes out again


def test_by_itself_a_closed_line_is_the_way_out_of_an_attack_too_wide_to_leave(ring):
    g, a, put, at = ring
    every = {at(i, j): 0 for i in range(7) for j in (-1, 0, 1)}
    g._drawn = lambda a, shape: {c: 0 for c in every if c != (a.x, a.y)}
    # nowhere to walk in time
    for c in [(x, y) for x in range(g.level.w) for y in range(g.level.h) if (x, y) not in every]:
        g.level.tiles[c[1]][c[0]] = "#"
    a.open = 0
    assert not g.fair(g._inked(a, ("wall", FIRE), 2))
    put(0, 0, FIRE)
    assert g.fair(g._inked(a, ("wall", FIRE), 2))
