"""Living ground: what lies on the floor does what it shows, to everybody, and never closes your last way out."""
import random

from runtime.components import inv
from runtime.game import _spend_matter
from tests.test_relight import arena, lie, play, reader  # noqa: F401
from web.marks import CHARGE, FIRE, HOLD, ICE, PLAIN, WATER, Floor, Law, add, forecast, step
from web.relight import LAND, Relit
from web.toys import TOYS
from web.trades import TRADES

GROUND = next(t for t in TOYS if t.name == "ground")
me = lambda g: (g.player.x, g.player.y)


def bare(play):
    """The arena with nothing on its floor."""
    g, a, at = arena(play)
    g.level.grass, g.level.ice, g.level.pools = frozenset(), {}, set()
    g.system("reactions").props.clear()
    return g, a, at


def broke(g):
    _spend_matter(inv(g.player), inv(g.player).total())
    assert not inv(g.player).total()


def test_fire_walks_a_tile_a_turn_and_does_double():
    line, marks = [(n, 0) for n in range(6)], {}
    add(marks, (0, 0), FIRE, 5, 1)
    assert [{t: v[0] for t, v in gone.items()} for gone in forecast(marks, Floor(grass=frozenset(line)))] == [{c: 10} for c in line]
    assert len(forecast(marks, Floor(grass=frozenset(line)), Law(fire=1))) == 4     # where fire reaches further it walks faster
    left, floor, _ = step(marks, Floor(grass=frozenset(line)))
    assert floor.grass == frozenset(line[1:]) and left.keys() == {(1, 0)}      # and nothing is left to burn twice


def test_wet_grass_does_not_burn_and_makes_a_cloud():
    marks = {}
    add(marks, (0, 0), FIRE, 5, 1)
    ahead = forecast(marks, Floor({(2, 0)}, grass=frozenset((n, 0) for n in range(5))))
    assert len(ahead) == 3 and ahead[2][2, 0][0] == 0 and ahead[2][2, 0][3]


def test_frozen_water_is_out_of_reach_of_a_charge_until_it_thaws():
    pool, marks = {(n, 0) for n in range(4)}, {}
    add(marks, (1, 0), ICE, 3, 1)
    left, floor, _ = step(marks, Floor(pool))
    assert floor == pool - {(1, 0)} and floor.ice == {(1, 0): (HOLD, True)}
    shot = {}
    add(shot, (0, 0), CHARGE, 4, 1)
    assert step(shot, floor)[2].keys() == {(0, 0)} and step(shot, Floor(pool))[2].keys() == pool
    for _ in range(HOLD):
        assert floor.ice
        _, floor, _ = step({}, floor)
    assert floor == pool and not floor.ice
    fire = {}
    add(fire, (1, 0), FIRE, 4, 1)
    assert (1, 0) in step(fire, step(marks, Floor())[1])[1]            # and fire melts it to water


def test_what_the_ground_shows_is_what_happens_however_it_is_mixed():
    rng, tile = random.Random(5), lambda: (rng.randrange(6), rng.randrange(6))
    for _ in range(1500):
        strikes = [(tile(), rng.randrange(6), rng.randint(1, 9), rng.randint(1, 3)) for _ in range(rng.randint(1, 10))]
        floor = Floor({tile() for _ in range(6)}, {}, frozenset(tile() for _ in range(rng.randrange(20))))
        _, floor, _ = step({tile(): ((0, 0, 0, 1, 0, 0), 1, 0)}, floor)
        out = []
        for _ in range(2):
            marks = {}
            rng.shuffle(strikes)
            for s in strikes:
                add(marks, *s)
            out.append(forecast(marks, floor, PLAIN))
        assert out[0] == out[1] and len(out[0]) < 60 and not floor & floor.ice.keys()


def test_you_light_it_and_it_gets_there_when_it_said_for_what_it_said(play):
    g, a, (x, y) = bare(play)
    a.x = x + 4
    g.level.grass = frozenset((x + n, y) for n in range(2, 6))
    broke(g)
    offer = GROUND.strike(g)[0]
    assert offer[1:3] == ["use", ["ground", [x + 2, y]]] and "in 3 turns" in offer[3] and offer[4]
    n, was = int(offer[3].split("for ")[1].split()[0]), a.hp
    GROUND.do(g, offer[2][1])
    assert a.hp == was and (x + 2, y) in g.marks                     # seen before it goes off
    for turn in range(2):
        assert a.hp == was and g.fair()
        g.player.x, a.open = x, 9
        g.wait()
    g.wait()
    assert a.hp == was - n and (x + 4, y) not in g.level.grass


def test_a_light_can_be_thrown_into_the_grass_for_one_matter(play):
    g, a, (x, y) = bare(play)
    a.x = x + 5
    broke(g)
    g.level.grass = frozenset({(x + 5, y), (x + 5, y + 1)})
    assert not GROUND.strike(g) and GROUND.lit(g, (x + 5, y)) is None
    inv(g.player).add({"scrap": 1})
    offer, was = GROUND.strike(g)[0], a.hp
    assert offer[2] == ["ground", [x + 5, y]] and "next turn" in offer[3] and offer[4]
    GROUND.do(g, offer[2][1])
    assert a.hp == was and not inv(g.player).total()
    a.open = 9
    g.wait()
    assert was - a.hp == int(offer[3].split("for ")[1].split()[0]) == 2 * g.force()


def test_junk_from_the_page_does_nothing(play):
    g, a, (x, y) = bare(play)
    turn = g.turn
    for arg in (None, 3, "x", [], [1], [1, "a"], [[1], 2], {"a": 1}, [x + 2, y], [x + 1, y], [10 ** 9, -4], [True, False], [1.5, 2]):
        GROUND.do(g, arg)
    assert g.turn == turn and not g.marks


def test_you_slide_until_the_ice_ends_but_never_into_harm(play):
    g, a, (x, y) = bare(play)
    a.x, a.y = x + 6, y + 1
    g.level.ice = {(x + n, y): (3, False) for n in range(2, 5)}
    assert g.glide((x + 2, y), (1, 0)) == (x + 5, y)
    add(g.marks, (x + 5, y), ICE, 5, 1)
    add(g.marks, (x + 4, y), ICE, 5, 1)
    assert ["l", x + 3, y] in GROUND.show(g, {me(g)})["to"]
    g.try_move(1, 0)
    assert me(g) == (x + 3, y) and g.player.hp == g.player.max_hp


def test_no_step_is_called_safe_where_somebody_stands_on_the_ice(play):
    g, a, (x, y) = bare(play)
    a.x = x + 2
    g.level.ice = {(x + 2, y): (3, False), (x + 3, y): (3, False)}
    assert g.glide((x + 2, y), (1, 0)) == (x + 2, y) and not g.haven(g.glide((x + 2, y), (1, 0)))
    assert not GROUND.show(g, {me(g)})["to"]


def test_nobody_asks_the_others(play):
    g, a, (x, y) = bare(play)
    a.x, g.player.x = x + 2, x + 1
    g.level.ice = {(x + 3, y): (3, False), (x + 4, y): (3, False)}
    add(g.marks, (x + 5, y), CHARGE, 7, 1)
    assert g.heft(1, 0)["to"] == (x + 5, y) and g.heft(1, 0)["gain"] == 7
    g.shove(1, 0)
    assert a.hp == 200 - 7
    # and one that comes for you comes the whole way, and lands in what is there
    g, a, (x, y) = bare(play)
    a.x, a.open, g.player.x, g.level.ice = x + 6, 0, x, {(x + 5, y): (3, False), (x + 4, y): (3, False)}
    assert g._walk(a, me(g)) and (a.x, a.y) == (x + 3, y)


def test_whoever_is_free_steps_out_of_the_fire_and_loses_its_turn(play):
    g, a, (x, y) = bare(play)
    a.x, a.open, a.danger = x + 4, 0, 3
    g.level.grass = frozenset({(x + 4, y)})
    add(g.marks, (x + 4, y), FIRE, 5, 2)
    g.wait()
    assert (a.x, a.y) != (x + 4, y) and not a.wind
    g.wait()
    assert a.hp == 200


def test_the_grass_is_a_fuse_to_whatever_lies_in_it(play):
    g, a, (x, y) = bare(play)
    g.level.grass = frozenset((x + n, y) for n in range(2, 5))
    a.x = x + 6
    lie(g, (x + 5, y), WATER)
    GROUND.do(g, [x + 2, y])
    for _ in range(3):
        assert g.loads
        a.open = 9
        g.wait()
    assert not g.loads and any(m[0][WATER] for m in g.marks.values())


def known_for(g, a, name, monkeypatch):
    look = Relit.creature_look
    monkeypatch.setattr(Relit, "creature_look", lambda self, b: (name, look(self, b)[1]) if b is a else look(self, b))
    g._arm(a, 2)
    a.awake, a.hp, a.max_hp = True, 200, 200


def test_an_echo_goes_the_whole_way_over_ice(play, monkeypatch):
    g, a, (x, y) = bare(play)
    a.x = x + 5
    known_for(g, a, "echo", monkeypatch)
    g.level.ice = {(x + 4, y): (4, False), (x + 3, y): (4, False)}
    g.wait()
    g.try_move(-1, 0)
    a.wind, a.rest = None, 9
    said = TRADES["echo"].show(g, a)["next"][0]
    assert said[0] == "step" and said[3:5] == [x + 2, y]
    g.wait()
    assert (a.x, a.y) == (x + 2, y)


def test_fire_in_the_grass_ends_a_revenant_that_fell_in_it(play, monkeypatch):
    g, a, (x, y) = bare(play)
    a.x = x + 4
    known_for(g, a, "revenant", monkeypatch)
    a.open = 9
    g.level.grass = frozenset((x + n, y) for n in range(2, 5))
    g._fell(a)
    assert a in g.actors                          # down, and not done
    GROUND.do(g, [x + 2, y])
    for _ in range(4):
        g.wait()
    assert a not in g.actors


def test_a_wisp_struck_by_the_fire_lets_it_out_again(play, monkeypatch):
    """What reaches it with its wings shut is not lost: count the tiles, and it comes out when you want it."""
    felt = set()
    for wait in (0, 1):
        g, a, (x, y) = bare(play)
        a.x = x + 4
        known_for(g, a, "wisp", monkeypatch)
        g.level.grass = frozenset((x + n, y) for n in range(3, 5))
        g.player.x = x + 2
        for _ in range(wait):
            g.wait()
        GROUND.do(g, [x + 3, y])
        g.player.x = x
        for _ in range(2):
            a.wind, a.x = None, x + 4
            g.wait()
        felt.add(200 - a.hp)
    assert len(felt) == 2


def test_it_grows_where_you_fight_from_the_first_world_on(play):
    s = play()
    g = s.game
    for land in [r for r in g.m["first"] if not g.lands[r]["still"]][:2]:
        g._go(LAND + land)
        rooms = [set(g._room(n)) for n in g.holders]
        assert rooms and all(r & g.level.grass for r in rooms if len(r) >= 20)
        assert not g.level.grass & (g.steps.keys() | g._gates.keys())


def test_nothing_burns_in_a_lit_room(play):
    g, a, _ = arena(play)
    room = set(g._room(a.source))
    g.level.grass = frozenset(room)
    g._fell(a)
    g.marks = {}
    g.wait()
    assert not g.level.grass & g._town_tiles


def test_whatever_it_offers_works_and_the_same_moves_do_the_same(play):
    """Play by its offers wherever there are any. You are never without a way out, and nothing you were told is safe hurts you."""
    def run(seed):
        s, rng, used, log = play(("world", "world_v2", "world_mega")[seed]), random.Random(seed), 0, []
        g = s.game
        for _ in range(260):
            if not g.alive or g.won:
                break
            can = s.can(g.ahead())
            mine = [o for o in can if o[1] == "use" and o[2][0] == "ground" or o[3].startswith("Slide")]
            turn, g.fx = g.turn, []
            if mine and rng.random() < .7:
                o = rng.choice(mine)
                s.act(o[1], o[2])
                used += 1
                assert g.turn == turn + 1, o
            else:
                reader(s, rng)
            if g.turn == turn:
                g.wait()
            assert g.fair() or g.knotted()
            assert not any(f["t"] == "hit" and f["b"] == g.player._tag for f in g.fx)
            log.append((me(g), g.player.hp, sorted(g.level.__dict__.get("ice", ())), sorted(g.level.__dict__.get("grass", ()))))
        return used, log
    first = [run(n) for n in range(3)]
    assert sum(u for u, _ in first) > 2 and run(0) == first[0]
