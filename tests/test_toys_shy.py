"""Burnt twice by one colour, a creature steps aside from the next of it, once: where to, who never does, and that the page says so before you do it."""
import random

import pytest

from tests.test_relight import arena, play  # noqa: F401
from tests.test_toys_feet import field, other  # noqa: F401
from web.marks import CHARGE, FIRE, LIGHT, add
from web.relight import SHY, Relit, tag
from web.toys.heavy import burden

EVERY = {(x, y) for x in range(200) for y in range(200)}


def burn(g, a, e=FIRE, n=2):
    """It is hurt that often by this colour, for real, and stands where it stood."""
    at, a.hp = (a.x, a.y), 200
    for _ in range(n):
        a.x, a.y, a.open, a._staggered, a.wind = *at, 9, 0, None
        g.marks, g.signed, g.level.ice, g.level.pools = {}, {}, {}, set()
        add(g.marks, at, e, 2, 1)
        g.wait(False)
    a.x, a.y, a.open, a._staggered = *at, 0, 0
    g.marks, g.signed, g.level.ice, g.level.pools = {}, {}, {}, set()


def winding(g, a, *tiles, turns=3):
    """It is in the middle of an attack in light, on those squares."""
    for c in tiles:
        add(g.marks, c, LIGHT, 3, turns)
        g.signed[c] = a
    a.wind, a.commit, a.score, a.blow, a.goal = [*tiles], turns, [("jab", LIGHT)], "jab", tiles[0]


def told(g):
    return (SHY.show(g, EVERY) or {}).get("goes", [])


def test_the_page_can_ask_about_one_hurt_in_a_turn_that_never_ended(field):
    g, a, _ = field(you=0)
    SHY.blown(g, {(a.x, a.y): (2, 1 << FIRE)})
    assert a.burnt[FIRE] == 1 and not hasattr(a, "fears")
    assert SHY.show(g, EVERY)["worn"][0][1:] == [[], {"fire": 1}]


def test_the_scrap_is_there_after_the_second_wound_and_not_before(field):
    g, a, (x, y) = field(you=0)
    burn(g, a, n=1)
    assert a.fears == [] and SHY.show(g, EVERY)["worn"] == [[tag(a), [], {"fire": 1}]]
    burn(g, a, n=1)
    assert a.fears == [FIRE] and SHY.show(g, EVERY)["worn"][0][1] == ["fire"]


def test_at_the_edge_it_steps_away_from_you_lets_go_and_is_not_hurt(field):
    """T0  @ . G . .     winding up, burnt twice
       T1  @ . . G .     the fire has come within a turn of it
       T2  @ . * G .     and hits nobody"""
    g, a, (x, y) = field(you=0)
    a.x = x + 2
    burn(g, a)
    winding(g, a, (x, y), (x, y + 1))
    add(g.marks, (x + 2, y), FIRE, 5, 2)
    hp = a.hp
    assert told(g) == [[tag(a), [x + 2, y], [x + 3, y], "fire", [[x, y], [x, y + 1]]]]
    g.wait(False)
    assert (a.x, a.y) == (x + 3, y) and not a.wind and a.open == 0 and [*g.marks] == [(x + 2, y)]
    g.wait(False)
    assert a.hp == hp


def test_right_under_it_there_is_nowhere_to_go(field):
    g, a, (x, y) = field(you=0)
    a.x = x + 3
    burn(g, a)
    for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
        add(g.marks, (a.x + i, a.y + j), FIRE, 5, 2)
    winding(g, a, (x, y))
    assert told(g) == []
    hp = a.hp
    g.wait(False)
    assert a.wind and a.x == x + 3
    g.wait(False)
    assert a.hp == hp - 5


def test_only_once_until_it_has_slept(field):
    g, a, (x, y) = field(you=0)
    burn(g, a)
    add(g.marks, (a.x, a.y), FIRE, 5, 2)
    g.wait(False)
    assert a.x == x + 2 and a.shied and a.fears == []
    g.marks.clear()
    add(g.marks, (a.x, a.y), FIRE, 5, 2)
    a.open = 9
    g.wait(False)
    a.open = 0
    hp = a.hp
    assert told(g) == []
    g.wait(False)
    assert a.hp == hp - 5
    a.awake = False
    SHY.settled(g)
    a.awake = True
    SHY.settled(g)
    assert a.fears == [FIRE]


@pytest.mark.parametrize("what", ["open", "frozen", "another colour", "this turn", "over"])
def test_when_it_cannot(field, what):
    g, a, (x, y) = field(you=0)
    a.x = x + 3
    burn(g, a)
    add(g.marks, (a.x, a.y), CHARGE if what == "another colour" else FIRE, 5, 1 if what == "this turn" else 2)
    if what == "open":
        a.open = 3
    if what == "frozen":
        a._staggered = 2
    if what == "over":
        winding(g, a, (x, y - 1), turns=1)
    assert told(g) == []
    hp = a.hp
    g.wait(False)
    if what != "this turn":
        g.wait(False) if any(c == (x + 3, y) for c in g.marks) else None
    assert a.hp < hp


def test_the_throw_says_it_before_you_let_go_and_then_it_happens(field, monkeypatch):
    """The key says who will step aside and where to, the number is what is left of the harm, and both come true."""
    g, a, (x, y) = field(you=0)
    s = play_page(g)
    a.x = x + 4
    burn(g, a)
    winding(g, a, (x, y), (x, y + 1))
    g.held = FIRE
    monkeypatch.setattr(Relit, "spread", lambda g, c, e=None: [(x + 4, y), (x + 3, y)])      # its edge
    would = g.flung(1, 0)
    assert would["gain"] == 0 and [(o["who"], o["to"]) for o in would["shy"]] == [(a, (x + 5, y))]
    way = next(w for w in s.throws() if w[0] == "l")
    assert "lets go and steps aside" in way[1] and way[3] and s.aside["toss", "l"] == [[tag(a), [x + 4, y], [x + 5, y], "fire"]]
    hp = a.hp
    s.do_toss("l")
    assert (a.x, a.y) == (x + 5, y) and not a.wind
    g.wait(False)
    assert a.hp == hp


def play_page(g):
    from web.serve import Session
    s = object.__new__(Session)
    s.game, s.loud, s.aside, s.plain = g, {}, {}, False
    return s


def test_it_does_not_step_where_that_would_shut_you_in(field):
    g, a, (x, y) = field(you=0)
    for j in (-2, -1, 1, 2):
        for i in range(7):
            g.level.tiles[y + j][x + i] = "#"
    a.x = x + 2
    burn(g, a)
    add(g.marks, (x, y), FIRE, 3, 3)
    add(g.marks, (x + 2, y), FIRE, 5, 2)
    a.x, was = x + 2, g.fair()
    g.wait(False)
    assert g.fair() or not was


@pytest.mark.parametrize("who, does", [("beast", True), ("echo", False), ("scribe", False), ("warden", False), ("wisp", True), ("revenant", True)])
def test_who_does_and_who_never(field, who, does):
    g, a, (x, y) = field(you=0, who=who)
    a.burnt, a.fears = [2, 0, 0, 0, 0, 0], [FIRE]
    assert bool(SHY.wary(a)) == does


@pytest.mark.parametrize("name", ["bell", "court", "deaf", "gloam", "hunger", "plate", "root", "scale"])
def test_which_burdens_go_with_it(field, name):
    g, a, (x, y) = field(you=0)
    a.burden, a.fears = name, [FIRE]
    assert burden(a).name == name and bool(SHY.wary(a)) == (name in ("root", "scale"))


def test_it_never_learns_to_fear_the_colour_it_is_at_home_in(field):
    g, a, (x, y) = field(you=0)
    a.home = FIRE
    for _ in range(2):
        a.open, a.hp = 9, 200
        add(g.marks, (a.x, a.y), FIRE, 3, 1)
        add(g.marks, (a.x, a.y), CHARGE, 3, 1)
        g.wait(False)
    assert a.burnt[FIRE] == 0 and a.burnt[CHARGE] == 2


def test_a_wisp_with_its_wings_shut_has_nothing_to_run_from(field):
    g, a, (x, y) = field(you=0, who="wisp")
    a.burnt, a.fears, a.flap = [2, 0, 0, 0, 0, 0], [FIRE], 1
    add(g.marks, (a.x, a.y), FIRE, 5, 2)
    shut = g.takes(a, 5, wait=1) == 0
    assert (told(g) == []) == shut
    was = a.x
    g.wait(False)
    assert (a.x == was) == shut


def test_a_revenant_that_shied_still_gets_up_and_does_not_shy_while_it_is_down(field):
    g, a, (x, y) = field(you=0, who="revenant")
    a.x = x + 3
    burn(g, a)
    add(g.marks, (a.x, a.y), FIRE, 5, 2)
    g.wait(False)
    assert a.x == x + 4 and a.shied
    a.fears, a.shied = [FIRE], False
    a.hp, a.rose = 0, False
    g._fell(a)
    assert a in g.actors and a.down and not SHY.wary(a)


def test_one_that_is_rooted_can_be_driven_off_its_ground(field):
    """Whatever moves a creature will do, its own feet too. Torn off, it stands still, and that wound stays."""
    from web.toys.heavy import BURDENS
    g, a, (x, y) = field(you=0)
    a.x, a.burden, a.burnt = x + 3, "root", [2, 0, 0, 0, 0, 0]
    root = BURDENS["root"]
    root.at(g, a).update(ground={(x + i, y): abs(3 - i) for i in range(4)}, rim=[], roots=[])
    a.bed, a.rooted, a.fears = (x + 3, y), True, [FIRE]
    assert root.held(g, a)
    add(g.marks, (a.x, a.y), FIRE, 5, 2)
    g.wait(False)
    assert (a.x, a.y) == (x + 4, y) and root.out(g, a) and a._staggered == 2


def test_the_square_it_leaves_is_the_one_a_lonely_one_wants_you_on(field):
    g, a, (x, y) = field(you=0)
    a.x, a.temper, a.won, a.trace, a.spot = x + 2, "lonely", 0, None, (x + 2, y)
    burn(g, a)
    a.spot, a.won = (x + 2, y), 0
    add(g.marks, (a.x, a.y), FIRE, 5, 2)
    g.wait(False)
    assert a.x == x + 3 and a.trace == (x + 2, y)


def test_a_paw_for_an_attack_it_will_let_go_of_is_not_drawn(field):
    from web.toys.shy import toy
    g, a, (x, y) = field("lance", you=4)
    burn(g, a)
    winding(g, a, (x, y - 1), (x, y + 1))
    a.score, a.blow, a.commit, a.foot = [("lance", LIGHT)], "lance", 3, ((1, 0), 2)
    before = toy("feet").coming(g)
    add(g.marks, (a.x, a.y), FIRE, 5, 2)
    assert before and told(g) and not toy("feet").coming(g)


@pytest.mark.parametrize("seed", range(5))
def test_whatever_the_ground_is_like_what_the_page_says_is_what_they_do(field, seed):
    """Two of them, ice, puddles, crystals and marks strewn about: whoever is said to step aside does, to that square, and nobody else."""
    rng, said = random.Random(seed), 0
    for _ in range(8):
        g, a, (x, y) = field(you=0)
        cells = [(x + i, y + j) for i in range(1, 7) for j in range(-2, 3)]
        b = other(g, a, (x + 5, y))
        (a.x, a.y), (b.x, b.y), *rest = rng.sample(cells, 14)
        for o in (a, b):
            o.burnt, o.fears, o.open, o.awake, o.hp = [2] * 6, rng.sample(range(6), 3), 0, True, 200
        g.level.ice = {c: (4, False) for c in rest[:4]}
        g.level.pools = {*rest[4:7]}
        g.system("structures").crystals = {rest[7]: 0}
        g.level.bodies = {rest[7]: rng.randrange(6)}
        for c in [(a.x, a.y), (b.x, b.y), *rng.sample(cells, 8)]:
            add(g.marks, c, rng.randrange(6), 4, rng.choice((1, 2, 2, 3)))
        if not g.fair():
            continue
        if rng.random() < .5:
            winding(g, a, *rest[8:11])
        goes, sure = told(g), {tag(w["who"]) for w in SHY.coming(g)}
        g.fx = []
        g.wait(False)
        did = [[f["b"], f["at"], f["to"]] for f in g.fx if f["t"] == "shies"]
        assert [w[:3] for w in goes] == did or {w[0] for w in did} - sure and any(f["t"] == "burst" for f in g.fx), (seed, goes, did)
        said += len(did)
    assert said
