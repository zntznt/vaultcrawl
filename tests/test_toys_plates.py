"""A plate feels any weight: what presses it, what comes of that and when, where none lies, and that the page says so beforehand."""
import pytest

from tests.test_relight import arena, lie, play  # noqa: F401
from tests.test_toys_feet import field, other  # noqa: F401
from tests.test_toys_shy import burn, play_page, winding
from web.marks import FIRE, LIGHT, WATER, beside
from web.relight import PLATES, gap


def plate(g, *at, e=FIRE):
    PLATES.at(g).clear()
    PLATES.at(g).update(dict.fromkeys(at, e))
    g.level.toys.get("life", {}).get("folk", []).clear()


def fired(g, c, e=FIRE):
    """It has unfolded: its colour on five squares, two turns off."""
    return c not in PLATES.lie(g) and all(g.marks[t][0][e] == g.force() and g.marks[t][1] == 2 for t in (c, *beside(c)))


def test_at_most_one_room_in_three_and_never_by_a_bed_or_a_door(play):
    seen = 0
    for name in ("world", "world_mega"):
        g = play(name).game
        for land in sorted(g.lands)[:8]:
            g._go("land:" + land if not land.startswith("land:") else land)
            lies, rooms = PLATES.lie(g), {n: set(g._room(n)) for n in g.holders}
            seen += len(lies)
            assert not g.system("structures").traps and len(lies) <= len(rooms) / 3
            for c in lies:
                assert g.level.walkable(*c) and not any(t in g.steps or t in g._gates for t in beside(c))
                assert all(gap(c, a._home) > 2 for a in g.actors if a.allegiance == "monster" and getattr(a, "_home", None))
                n, = [n for n, r in rooms.items() if c in r]
                assert not getattr(g.holders[n], "burden", "") and sum(c in rooms[n] for c in lies) == 1
    assert seen > 3


@pytest.mark.parametrize("what", ["you", "shove", "body over", "body onto", "flight", "crystal", "walks", "run", "swap", "beast"])
def test_whatever_has_a_weight_presses_it(field, what):
    g, a, (x, y) = field(you=0)
    a.open, p = 9, (x + 3, y)
    a.x = x + 6
    plate(g, p)
    if what == "you":
        g.player.x = x + 2
        g.try_move(1, 0)
    elif what == "shove":
        g.player.x, a.x = x + 1, x + 2
        g.shove(1, 0)
        assert a.x == x + 3
    elif what.startswith("body"):
        lie(g, (x + 1, y), WATER)
        a.x = x + (6 if what == "body over" else 4)
        if what == "body onto":
            g.level.tiles[y][x + 4], a.y = "#", y + 2
        g.shove(1, 0)
    elif what == "flight":
        g._send((x + 1, y), (1, 0), 4) if lie(g, (x + 1, y), WATER) is None else None
        g.wait(False)
    elif what == "crystal":
        g.passes(p, p)
        g.wait(False)
    elif what == "walks":
        a.x, a.open, a.score = x + 4, 0, [("jab", LIGHT)]
        g.player.x = x
        a._home, g.marks = (x + 4, y), {}
        g._walk(a, (x, y))
        PLATES.settled(g)
    elif what == "run":
        g.passes((x + 1, y), (x + 5, y))
        PLATES.turn(g)
    elif what == "swap":
        a.x = x + 3
        PLATES.turn(g)
    elif what == "beast":
        other(g, a, p, "wild")
        PLATES.settled(g)
    assert p not in PLATES.lie(g) and any(f["t"] == "click" and f["at"] == [*p] for f in g.fx)
    assert all(g.marks.get(t, ((0,) * 6, 0))[0][FIRE] >= g.force() for t in beside(p) if g.level.walkable(*t)), what


def test_two_turns_later_it_goes_off_and_a_walker_is_long_gone(field):
    g, a, (x, y) = field(you=0)
    a.open, a.x = 99, x + 3
    plate(g, (x + 3, y + 1))
    g.passes((x + 1, y + 1), (x + 5, y + 1))
    hp = a.hp
    g.wait(False)
    assert fired(g, (x + 3, y + 1))
    g.wait(False)
    assert a.hp == hp and g.marks
    g.wait(False)
    assert a.hp == hp - g.force() and not g.marks


def test_it_waits_until_you_have_a_way_out(field):
    g, a, (x, y) = field(you=0)
    for i in range(1, 7):
        for j in (-2, -1, 1, 2):
            g.level.tiles[y + j][x + i] = "#"
    for j in (-2, -1, 1, 2):
        g.level.tiles[y + j][x] = "#"
    a.x, a.open = x + 5, 99                        # a passage one wide, with you at the end of it
    plate(g, (x + 1, y))
    before = dict(g.marks)
    g.passes((x + 1, y), (x + 1, y))
    g.wait(False)
    assert g.fair()
    if (x + 1, y) in PLATES.lie(g):
        assert g.marks == before and PLATES.show(g, {(x + 1, y)})[0][3]
    else:
        assert (x, y) not in g.marks


def test_the_key_says_whom_it_will_hurt_and_it_does(field):
    """T0  @ b . P . .      you shove the body over the plate
           . . . G . .      it is winding up, and stays
       T3  6 under it"""
    g, a, (x, y) = field(you=0)
    s = play_page(g)
    lie(g, (x + 1, y), WATER)
    a.x, a.y = x + 3, y + 1
    plate(g, (x + 3, y))
    winding(g, a, (x + 6, y + 2), turns=4)
    key, verb, way, words, hot = PLATES.strike(g)[0]
    n = g.force()
    assert (key, verb, way, hot) == ("p l", "shove", "l", True) and words == f"Shove the body over the plate: {n} under {a.name.split(' of ')[0]} in 2 turns"
    assert ", over the plate: fire there in 2 turns" in next(w[1] for w in s.shoves() if w[0] == "l")
    hp = a.hp
    g.shove(1, 0)
    assert fired(g, (x + 3, y))
    g.wait(False)
    g.wait(False)
    assert a.hp == hp - n


def test_burnt_twice_and_then_the_plate(field):
    """The two together, by the game's own rules. `b` is a body full of fire, P a plate of water, digits are turns left."""
    g, a, (x, y) = field(you=1)
    s = play_page(g)
    a.x = x + 4
    burn(g, a)
    plate(g, (x + 5, y), e=WATER)
    lie(g, (x + 2, y + 1), FIRE)
    winding(g, a, (x + 1, y), (x + 1, y - 1), turns=3)
    a.score = [("lance", LIGHT)]
    g.system("salvage").inventory(g).add({"scrap": 1})
    assert drawn(g, a, x, y) == """
        . . . . . . .
        . 3 . . . . .
        . @ . . G P .
        . . b . . . .
        . . . . . . ."""
    name, hp = a.name.split(" of ")[0], a.hp
    way = next(w for w in s.throws() if w[0] == "n")
    assert way[1] == f"Throw scrap at the body: fire next turn, {name} lets go and steps aside, over the plate: water there in 2 turns" and way[3]
    s.do_toss("n")                                 # the fire reaches it, but not the square behind it: it steps onto the plate, and its attack is out
    assert drawn(g, a, x, y) == """
        . . 1 . . . .
        . . . 1 . 2 .
        . @ . 1 1 G 2
        . . . 1 1 1 .
        1 1 1 1 1 . ."""
    g.wait(False)                                  # the fire hits nobody. It winds up again where it stands
    assert a.hp == hp and a.wind and drawn(g, a, x, y) == """
        . . . . . . .
        . . . . . 1 .
        1 @ 1 1 1 G 1
        . . . . . . .
        . . . . . . ."""
    g.try_move(0, 1)                               # off its line, and the plate goes off under it
    assert a.hp == hp - g.force() and g.player.hp == 999 and a.open


def test_on_any_ground_what_the_key_says_is_what_it_loses(field):
    """Random ground, a body or a creature to shove, a plate, somebody in the middle of an attack. Whoever is said to stay is hurt for that much."""
    import random
    seen = 0
    for seed in range(60):
        g, a, (x, y) = field(you=1)
        rng = random.Random(seed)
        play_page(g)
        spots = [(x + i, y + j) for i in range(7) for j in range(-2, 3) if (i, j) not in ((1, 0), (2, 0))]
        for c in rng.sample(spots, 5):
            g.level.tiles[c[1]][c[0]] = "#"
        free = [c for c in spots if g.level.walkable(*c)]
        lie(g, (x + 2, y), rng.randrange(6))
        a.x, a.y = rng.choice([c for c in free if gap(c, (g.player.x, g.player.y)) > 1])
        plate(g, *rng.sample([c for c in free if c[0] > x + 2 and c != (a.x, a.y)], 2), e=rng.randrange(6))
        winding(g, a, (g.player.x, g.player.y), turns=5)
        for _, verb, k, words, hot in PLATES.strike(g):
            n, hp = int(words.split("plate: ")[1].split()[0]), a.hp
            d = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1), "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}[k]
            if not hot or verb == "shove" and g.heft(*d).get("gain"):      # what the body does as it bursts is another number
                continue
            seen += 1
            g.shove(*d) if verb == "shove" else g.try_move(*d)
            for _ in range(2):
                assert a.hp == hp or not a.wind, (seed, words)
                g.wait(False)
            assert a.hp <= hp - n, (seed, words)
    assert seen > 3


def test_what_it_adds_to_a_burst_is_in_the_number(field):
    """A body of fire slides over a plate of light into somebody: the plate's marks lie among the fire's, and go with them."""
    g, a, (x, y) = field(you=0)
    lie(g, (x + 1, y), FIRE)
    a.x, a.open = x + 4, 9
    plate(g, (x + 3, y), e=LIGHT)
    w = g.heft(1, 0)
    hp = a.hp
    assert w["kind"] == "body" and w["foe"] is a and w["gain"]
    g.shove(1, 0)
    assert a.hp == hp
    g.wait(False)
    assert a.hp == hp - w["gain"]


def test_a_walk_of_the_page_goes_round_it(field):
    g, a, (x, y) = field(you=0)
    a.x, a.y = x + 6, y + 2
    plate(g, (x + 1, y))
    d = g.route((x + 3, y))
    assert d and d != (1, 0)



def drawn(g, a, x, y):
    def sign(c):
        return "@" if c == (g.player.x, g.player.y) else "G" if c == (a.x, a.y) else str(g.marks[c][1]) if c in g.marks else "P" if c in PLATES.lie(g) else "b" if c in g.loads else "."
    return "".join("\n        " + " ".join(sign((x + i, y + j)) for i in range(7)) for j in range(-2, 3))
