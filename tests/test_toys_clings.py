"""What clings to you clings to them, and what grows burns: fire goes where somebody carries it, and nowhere the page did not say."""
import random

from tests.test_relight import arena, lie, play, reader  # noqa: F401
from tests.test_toys_feet import field, other  # noqa: F401
from web.marks import CHARGE, FIRE, WATER, add
from web.relight import LAND
from web.toys import TOYS
from web.toys.body import FLAME

BODY, GROUND = (next(t for t in TOYS if t.name == n) for n in ("body", "ground"))
me = lambda g: (g.player.x, g.player.y)
EVERY = {(x, y) for x in range(300) for y in range(300)}


def blast(g, c, e, power=3):
    """Something of this colour goes off there with this turn."""
    add(g.marks, c, e, power, 1)
    g.wait(False)


def grass(g, *cells):
    g.level.grass = frozenset(cells)


def still(a, at=None):
    a.open = 9
    if at:
        a.x, a.y = at


def test_whoever_stands_in_a_blast_carries_it_for_three_turns(field):
    g, a, (x, y) = field(you=6)
    still(a)
    blast(g, (a.x, a.y), FIRE)
    seen = []
    for n in range(5):
        seen.append(a.on.get(FIRE, 0))
        still(a, (x + n % 2, y + 1))               # off the ground that is still hot
        g.wait(False)
    assert seen == [3, 2, 1, 0, 0]
    blast(g, (a.x, a.y), CHARGE)
    assert not a.on                                # the ground would not answer to it


def test_it_lights_the_grass_and_the_fire_is_at_its_heels(field):
    """The first position of look/FIRE_TRAVELS.md."""
    g, a, (x, y) = field(you=6)
    still(a, (x, y))
    row = [(x + n, y) for n in range(2, 5)]
    grass(g, *row)
    blast(g, (x, y), FIRE)
    was = a.hp
    still(a, (x + 1, y)), g.wait(False)
    assert not g.marks                             # bare floor does not answer
    still(a, row[0]), g.wait(False)
    assert [(n + 1, *c, gone[c][0]) for n, gone in enumerate(g.ahead()) for c in gone] == [(n + 2, *c, 2 * FLAME) for n, c in enumerate(row)]
    for c in row[1:]:                              # two turns to see it, and whoever goes on gets away with it
        still(a, c), g.wait(False)
        assert a.hp == was
    g.wait(False)
    assert a.hp == was
    still(a), g.wait(False)                        # whoever stops does not
    assert a.hp == was - 2 * FLAME and not g.level.grass


def test_water_on_you_leaves_the_square_wet_and_the_fire_goes_up_in_steam(field):
    """The second."""
    g, a, (x, y) = field(you=5)
    still(a, (x, y))
    grass(g, *((x + n, y) for n in range(1, 5)))
    BODY.of(g)["on"] = {WATER: 3}
    add(g.marks, (x + 1, y), FIRE, 5, 2)
    g.try_move(-1, 0)
    assert me(g) == (x + 4, y) in g.wet() and g.ahead()[3][me(g)][0] == 0
    was = g.player.hp
    for _ in range(4):
        g.wait(False)
    assert g.player.hp == was and me(g) in g.steam


def test_you_run_through_the_grass_alight_and_what_comes_after_you_waits(field):
    """The third."""
    g, a, (x, y) = field(you=2)
    a.open, a.x, a.score = 0, x, [("jab", FIRE)]
    grass(g, *((x + n, y) for n in range(2, 6)))
    BODY.of(g)["on"] = {FIRE: 3}
    a._staggered = 1
    was = g.player.hp
    g.try_move(1, 0)
    assert g.marks[x + 3, y][1] == 2 and g.fair()
    g.try_move(1, 0)
    assert g.marks[x + 3, y][1] == 1 and (x + 4, y) not in g.marks      # the fire comes there by itself
    a.wind, a.x = None, x + 2
    assert not g._walk(a, me(g)) or (a.x, a.y) != (x + 3, y)
    g.try_move(1, 0), g.try_move(1, 0)
    assert g.player.hp == was and not {(x + 3, y), (x + 4, y)} & g.level.grass


def test_a_shove_sends_the_fire_to_the_one_that_sleeps(field):
    """And how the third ends."""
    g, a, (x, y) = field(you=0)
    b = other(g, a, (x + 4, y))
    still(a, (x + 1, y))
    b.home, b.open, b.awake, b.hp, b.max_hp = None, 0, False, 100, 100
    g.system("flora").plants.clear()
    g.system("flora").plants |= {(x + n, y) for n in range(2, 5)}
    GROUND.settled(g)
    a.on = {FIRE: 3}
    g.shove(1, 0)
    assert (a.x, a.y) == (x + 2, y) and g.marks[x + 2, y][1] == 2 and not b.awake
    for n in range(4):
        still(a), g.wait(False)
    assert b.hp == 100 - 2 * FLAME and b.awake


def test_weeds_burn_like_grass_and_are_never_all_gone(field):
    g, a, (x, y) = field(you=0)
    still(a, (x + 6, y))
    plants = g.system("flora").plants
    plants.clear()
    plants |= {(x + n, y) for n in range(2, 5)}
    GROUND.settled(g)
    plants.add((x + 5, y))                         # planted in the fight: too young to burn in it
    add(g.marks, (x + 2, y), FIRE, 5, 1)
    assert [c for gone in g.ahead() for c in gone] == [(x + n, y) for n in range(2, 5)] and g.ahead()[2][x + 4, y][0] == 10
    for _ in range(3):
        g.wait(False)
    assert {(x + n, y) for n in range(2, 6)} & plants == {(x + 5, y)} and not g.marks
    plants.clear()
    for _ in range(60):
        g.wait(False)
    assert plants


def test_no_patch_of_weeds_is_large_and_nothing_grows_in_a_fight(play):
    g = play().game
    f = g.system("flora")
    assert f.plants
    for _ in range(300):
        g.turn += 1
        GROUND.settled(g)
    left = set(f.plants)
    assert len(left) > 5 and not left & g._town_tiles and not left & g.steps.keys()
    for c in left:
        assert GROUND._hang(left, c) <= 7          # `_hang` counts no further
    add(g.marks, (1, 1), FIRE, 1, 9)
    GROUND.settled(g), f.on_player_act(g)
    assert f.plants == left


def test_notes_without_tags_have_weeds_too(play, monkeypatch):
    from runtime.flora import FloraSystem
    monkeypatch.setattr(FloraSystem, "_dominant_tag", lambda self, g: None)
    s = play()
    assert s.game.system("flora").plants and s.hello()["weed"] == "" if hasattr(s, "hello") else s.game.system("flora").plants


def test_one_that_had_enough_of_fire_steps_out_of_its_own(field):
    g, a, (x, y) = field(you=6)
    row = [(x + n, y) for n in range(1, 5)]
    grass(g, *row)
    still(a, row[0])
    a.home, a.burnt, a.fears, a.shied, a.on, a.open, a._staggered = None, [2, 0, 0, 0, 0, 0], [FIRE], False, {FIRE: 3}, 0, 1
    a.temper = ""
    g.wait(False)
    assert g.marks[row[0]][1] == 2                 # it stood there alight
    a.open = 0
    g.wait(False)
    assert (a.x, a.y) not in row and a.shied and a.hp == 200


def test_with_everybody_alight_you_still_have_a_way_out_and_what_is_called_safe_is(play):
    """The worst there can be: grass wherever anybody goes, and fire or water on all of them, turn after turn."""
    def run(seed):
        s, rng, log = play(("world", "world_mega")[seed]), random.Random(seed), []
        g = s.game
        for n in range(90):
            if not g.alive or g.won:
                break
            for a in g.actors:
                a.on = {(FIRE, WATER)[(n // 9 + a.x) % 2]: 3}
            BODY.of(g)["on"] = {(FIRE, WATER)[n // 7 % 2]: 3}
            if n % 25 == 0 and not g.marks:
                at = me(g)
                g.level.grass = frozenset(c for c in g._reach(at) if max(map(abs, g.off(at, c))) < 9 and GROUND.bare(g, c))
            g.fx = []
            turn = g.turn
            reader(s, rng)
            if g.turn == turn:
                g.wait()
            assert g.fair() or g.knotted()
            assert not any(f["t"] == "hit" and f["b"] == g.player._tag for f in g.fx)
            log.append((me(g), g.player.hp, sorted(g.marks), sorted(g.system("flora").plants)))
        return log
    first = [run(n) for n in range(2)]
    assert any(marks for log in first for _, _, marks, _ in log) and run(1) == first[1]
