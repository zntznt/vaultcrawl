"""An attack ends in a step: where it goes, what it meets there, and that the page says so beforehand."""
import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_relight import add, arena, play  # noqa: F401
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, WATER
from web.relight import Relit, gap
from web.serve import DIRS
from web.toys import TOYS
from web.trades import TRADES

FEET = next(t for t in TOYS if t.name == "feet")


@pytest.fixture
def field(play, monkeypatch):  # noqa: F811
    """You at x + 3, a creature at x + 1 with one shape to draw, and seven by five clear squares, walls round them."""
    kind = {}
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: (kind.get(id(a), "beast"), ""))

    def start(shape="lance", you=3, element=LIGHT, who="beast"):
        g, a, (x, y) = arena(play)
        kind[id(a)] = a.kind = who
        g.system("reactions").props.clear()
        g.level.pools, g.level.grass, g.level.ice, g.level.bodies = set(), frozenset(), {}, {}
        for i in range(-1, 8):
            for j in range(-3, 4):
                c = x + i, y + j
                g.level.tiles[c[1]][c[0]] = "." if 0 <= i < 7 and abs(j) < 3 else "#"
                g.steps.pop(c, None)
                g._gates.pop(c, None)
                g._town_tiles.discard(c)
        g._arm(a, 1)
        a.x, a.temper, a.awake, a.hp, a.max_hp, a.score, a._home, a.post = x + 1, "", True, 200, 200, [(shape, element)], (x + 1, y), None
        g.player.x = x + you
        return g, a, (x, y)
    return start


def other(g, a, at, side="monster"):
    b = type(a)(x=at[0], y=at[1], glyph="w", name="Other of them", hp=100, max_hp=100, atk=1, source=a.source)
    g._arm(b, 1)
    b.kind, b.hp, b.max_hp, b.awake, b.open, b.guarded, b.allegiance, b.temper = "beast", 100, 100, True, 99, True, side, ""
    g.actors.append(b)
    return b


def told(g):
    """What the page shows, or None."""
    every = {(x, y) for x in range(g.level.w) for y in range(g.level.h)}
    return FEET.show(g, every)


def test_down_a_line_it_runs_two_squares_and_the_foot_says_so(field):
    g, a, (x, y) = field()
    g.wait()                                          # it lays its line, and the foot is there at once
    foot, = told(g)
    assert foot["to"] == [x + 3, y] and foot["turns"] == 1 and not foot["stop"]
    g.try_move(0, 1)                                  # you leave the line, and it runs to where you stood
    assert (a.x, a.y) == (x + 3, y) and a.open == 1 and told(g) is None      # beside you now: time for one blow, not for two
    hp = a.hp
    g.try_move(0, -1)
    assert a.hp == hp - g.might()


def test_a_wall_throws_it_back_and_leaves_a_square_more_to_run(field):
    g, a, (x, y) = field("wall", 2)
    a.x, g.player.x = x + 3, x + 4
    g.wait()
    assert told(g)[0]["to"] == [x + 2, y]
    g.try_move(1, 0)
    assert (a.x, a.y) == (x + 2, y) and gap((a.x, a.y), (g.player.x, g.player.y)) == 3 == a.open


def test_it_stays_after_any_other_shape(field):
    g, a, (x, y) = field("sweep", 2)
    g.wait()
    assert g.marks and told(g) is None
    g.try_move(1, 0)
    assert (a.x, a.y) == (x + 1, y)


def test_a_leap_is_told_as_well(field):
    g, a, (x, y) = field("leap")
    g.wait()
    assert told(g)[0]["to"] == [x + 3, y]
    g.try_move(0, 1)
    assert (a.x, a.y) == (x + 3, y)


def test_you_only_stand_in_its_way(field):
    g, a, (x, y) = field("wall", 2)                   # behind a creature that would be thrown back: it cannot go, and nobody is hurt
    a.x, g.player.x = x + 3, x + 4
    g.wait()
    g.player.x, hp = x + 2, (g.player.hp, a.hp)
    assert told(g) is None
    g.wait()
    assert a.x == x + 3 and (g.player.hp, a.hp) == hp


# ---------------------------------------------------------------- what came by itself
def test_with_your_back_to_a_wall_it_runs_into_the_wall(field):
    g, a, (x, y) = field("lance", 2)
    for j in (-1, 0, 1):
        g.level.tiles[y + j][x + 3] = "#"
    g.wait()
    foot, = told(g)
    assert (foot["to"], foot["stop"]) == ([x + 2, y], "wall")
    words = FEET.strike(g)[0]
    assert "into the wall: 2" in words[3]
    hp = a.hp
    g.try_move(*DIRS[words[2]])
    assert (a.x, a.hp) == (x + 2, hp - g.might() // 2) and a.open == 0      # and it has lost a turn
    g.wait()
    assert a.open and not g.marks


def test_it_runs_into_a_friend_or_into_yours_and_both_are_hurt(field):
    for side in ("monster", "companion"):
        g, a, (x, y) = field()
        g.wait()
        b = other(g, a, (x + 3, y - 1), side)         # you led it here, and somebody steps where you stood
        g.player.y, b.y = y + 1, y
        if side == "companion":
            g.ally, b.sends, b.life, b.danger = b, 3, 100, 2
        g.marks = {}
        assert told(g)[0]["stop"] == "who"
        hp = a.hp, b.hp
        g.wait()
        assert (a.x, a.hp, b.hp) == (x + 2, hp[0] - g.might(), hp[1] - g.might())


def test_a_crystal_in_its_way_goes_off_under_it(field):
    g, a, (x, y) = field()
    g.wait()
    g.player.x, g.player.y = x + 5, y + 2
    g.system("structures").crystals[x + 3, y] = 1
    g.level.bodies[x + 3, y] = FIRE
    g.signed.clear()
    g.marks = {}                                      # or the line itself would set it off
    assert told(g)[0]["stop"] == "load"
    g.wait()
    assert (x + 3, y) not in g.loads and a.x == x + 2
    g._reap()
    assert g.marks.get((x + 2, y))


def test_it_fells_a_friend_on_its_line_and_trips_over_what_is_left(field):
    g, a, (x, y) = field(element=CHARGE)
    b = other(g, a, (x + 2, y + 2))
    g.holders.clear()
    g.wait()
    b.y, b.hp, b.score = y, 1, [("sweep", FIRE)]
    g.player.x, g.player.y = x + 5, y + 2
    assert (told(g)[0]["stop"], told(g)[0]["into"]) == ("load", [x + 2, y]) and b in g.actors and not g.loads
    g.wait()
    assert b not in g.actors and a.x == x + 1 and not g.loads
    g.wait()                                          # seen for a turn, and then it goes off under the one that tripped
    hp = a.hp
    assert g.ahead()[0][a.x, a.y][0]
    g.wait()
    assert a.hp < hp


def test_a_machine_goes_off(field):
    g, a, (x, y) = field()
    g.wait()
    g.player.x, g.player.y, g.marks = x + 5, y + 2, {}
    g.rigs[x + 3, y] = ["ladle", 0]
    assert told(g)[0]["stop"] == "rig"
    g.wait()
    assert g.rigs[x + 3, y][1] and a.x == x + 2


def test_it_steps_onto_what_somebody_else_has_laid_but_not_onto_its_own(field):
    g, a, (x, y) = field()
    g.wait()
    add(g.marks, (x + 3, y), CHARGE, 7, 2)            # a mark lying there counts with the line, so lay it on the next turn
    g.marks[x + 3, y] = (g.marks[x + 3, y][0], 2, 0)
    g.signed.pop((x + 3, y))
    g.player.x, g.player.y = x + 5, y + 2
    assert told(g)[0]["to"] == [x + 3, y]
    g.wait()
    hp = a.hp
    assert a.x == x + 3
    g.wait()
    assert a.hp < hp

    g, a, (x, y) = field("tread", 4)                  # its road goes on for two more turns: it stops behind its own wave
    g.wait()
    g.player.x, g.player.y = x + 5, y + 2
    assert told(g)[0]["to"] == [x + 3, y]
    g.signed[x + 3, y], g.marks[x + 3, y] = a, (g.marks[x + 3, y][0], 2, 0)
    assert told(g)[0]["to"] == [x + 2, y]


def test_over_ice_it_runs_on_to_the_end(field):
    g, a, (x, y) = field(element=ACID)
    g.wait()
    g.level.ice = {(x + 3, y): (4, False), (x + 4, y): (4, False)}
    g.player.y = y + 2
    g.marks = {}
    assert told(g)[0]["to"] == [x + 5, y]
    g.wait()
    assert a.x == x + 5


def test_move_it_and_the_foot_goes_with_it(field):
    g, a, (x, y) = field("lance", 2)
    g.wait()
    foot, = told(g)
    a.y += 1                                          # shoved, pulled, blown: from where it stands now, the same way
    g.player.x, g.player.y = x + 1, y - 1
    now, = told(g)
    assert now["to"] == [foot["to"][0], y + 1]
    g.wait()
    assert [a.x, a.y] == now["to"]


def test_a_blow_that_sends_it_flying_changes_where_it_lands(field):
    g, a, (x, y) = field("lance", 2)
    g.wait()
    a.y, g.player.x, g.player.y, g.run, g.heading = y, x + 1, y - 1, 2, (0, 1)
    g.try_move(0, 1)                                  # two squares south, and from there two squares east
    assert (a.x, a.y) == (x + 3, y + 2)


def test_each_trademark_keeps_its_own(field):
    for who, steps in (("echo", False), ("scribe", True), ("wisp", True), ("revenant", True)):
        g, a, (x, y) = field(who=who)
        assert g.trade(a) is TRADES[who]
        a.score = [("lance", LIGHT)]
        for _ in range(6):
            if a.wind:
                break
            g.wait()
        assert a.wind and bool(told(g)) == steps
        if steps:
            to = told(g)[0]["to"]
            g.player.y += 1
            g.wait()
            assert [a.x, a.y] == to


def test_a_revenant_that_is_felled_goes_nowhere(field):
    g, a, (x, y) = field(who="revenant")
    a.score = [("lance", LIGHT)]
    g.wait()
    a.hp = 1
    g.player.x = x + 2
    g.try_move(-1, 0)
    assert a.down and told(g) is None and a.x == x + 1


def test_lit_ground_stays_shut(field):
    g, a, (x, y) = field()
    g.wait()
    g._town_tiles |= {(x + 3, y + j) for j in range(-2, 3)}
    assert told(g)[0]["to"] == [x + 2, y]


def test_one_of_yours_steps_as_well(field):
    g, a, (x, y) = field()
    b = other(g, a, (x + 1, y + 2), "companion")
    a.y, a.open, a._staggered = y + 2, 99, 9
    a.x = x + 4
    g.ally, b.sends, b.life, b.danger, b.score, b.open = b, 3, 100, 2, [("lance", LIGHT)], 0
    g._lay(b, 0, 1)
    b.commit, b.wind = 1, [*b.wind]
    FEET.settled(g)
    foot, = [f for f in told(g) if not f["foe"]]
    g.wait()
    assert [b.x, b.y] == foot["to"] != [x + 1, y + 2]


def test_what_is_offered_works_and_the_foot_tells_the_truth(play):  # noqa: F811
    """Whole rooms, moved about in at random among what the page offers and what is safe: whoever has a foot lands there."""
    kept = broken = offered = led = astray = loud = 0
    for seed in range(30):                         # in twelve rooms you steer it a dozen times, and one chance more or less decides
        s = play()
        g, rng = s.game, random.Random(seed)
        hold = [g.holders[k] for k in sorted(g.holders)]
        hold = [a for a in hold if len(g._reach((a.x, a.y))) > 20]
        foes = [hold[seed % len(hold)], hold[(seed + 1) % len(hold)]]
        for a in foes:
            g._arm(a, 2 + seed % 3)
        g.actors[:] = foes
        far = {c: d for c, d in g._reach((foes[0].x, foes[0].y)).items() if c not in g.steps and c not in g._gates}
        near = sorted((c for c in far if far[c]), key=lambda c: (abs(far[c] - 3), c))
        (foes[1].x, foes[1].y), (g.player.x, g.player.y) = near[:2]
        g._arrive()
        for a in foes:
            g._rouse(a)
        for _ in range(60):
            g.player.hp = g.player.max_hp
            for a in foes:
                a.hp = a.max_hp
            offers = FEET.strike(g)
            for o in offers:
                assert o in [q for q in s.can(g.ahead())] or len(s.can(g.ahead())) == 5
            ways = [(0, 0), *DIRS.values()]
            safe = [w for w in ways if g.haven((g.player.x + w[0], g.player.y + w[1])) and (g.player.x + w[0], g.player.y + w[1]) not in g.rigs]
            way = DIRS[offers[0][2]] if offers and rng.random() < .7 else rng.choice(safe or [(0, 0)])
            me = g.player.x + way[0], g.player.y + way[1]
            plan, turn, level = [w for w in FEET.coming(g, me) if w["turns"] == 1], g.turn, g.level
            g.fx, lead = [], FEET.led(g, me)
            g.wait() if way == (0, 0) else g.try_move(*way)
            if g.turn == turn:
                g.wait()
            offered += bool(offers)
            if g.level is not level or (g.player.x, g.player.y) != me:
                continue
            loud += len(plan) * any(f["t"] == "burst" for f in g.fx)
            then = {id(w["who"]): w["to"] for w in FEET.coming(g, (-99, -99))}
            for w in lead:                            # and whoever you steer mostly goes where it could: somebody else may walk or lay a mark in between
                led, astray = led + 1, astray + (then.get(id(w["who"])) != w["to"])
            for w in plan:
                if (w["who"].x, w["who"].y) == tuple(w["to"]) or not w["sure"] and any(f["t"] == "fly" and tuple(f["into"]) == w["at"] for f in g.fx):
                    kept += 1
                else:
                    broken += 1
    assert kept > 20 and loud and offered and broken <= kept // 20, (kept, broken, offered, loud)
    assert led > 10 and astray <= led // 5, (led, astray)


def test_thrown_back_by_its_own_wall_it_is_far_enough_for_a_run(field):
    g, a, (x, y) = field("wall", 2)
    a.x, g.player.x = x + 3, x + 4
    g.wait()
    g.try_move(1, 0)                                  # you a step off, it a step off: two straight steps, and the blow sends it
    assert a.x == x + 2
    g.try_move(-1, 0)
    g.try_move(-1, 0)
    assert g.run > 1 and g.flies(a) and g.flies(a)["to"] == (x, y)
    g.try_move(-1, 0)
    assert a.x == x


def test_pull_it_and_it_runs_from_there(field):
    g, a, (x, y) = field("lance", 2)
    g.wait()
    g.player.x, g.player.y = x + 1, y + 1             # beside it; one step down, and it comes into the square you leave
    assert g.heft(0, 1)["kind"] == "pull"
    g.shove(0, 1)
    assert (a.x, a.y) == (x + 3, y + 1)


def test_a_crystal_shoved_into_its_road_and_lit_by_it(field):
    g, a, (x, y) = field("wall", 2)                   # thrown back onto what you have put behind it
    a.x, g.player.x = x + 3, x + 4
    g.wait()
    g.system("structures").crystals[x + 2, y] = 1
    g.player.x = x + 5
    assert told(g)[0]["stop"] == "load" and told(g)[0]["to"] == [x + 3, y]
    g.wait()
    assert (x + 2, y) not in g.loads and a.x == x + 3
    hp = a.hp
    g.wait()
    g.wait()
    assert a.hp < hp


def test_you_steer_it_the_turn_before(field):
    """Two shapes: the second is aimed at wherever you have got to. The page says which square leads it into something, and it does."""
    g, a, (x, y) = field()
    a.score = [("saltire", LIGHT), ("lance", LIGHT)]
    g.system("structures").crystals[x + 1, y + 2] = 1
    b = other(g, a, (x + 2, y + 1))
    b._staggered = 99
    g.player.x, g.player.y = x + 4, y + 2
    g.wait()
    assert a.wind and told(g) is None
    k, _, _, words, hot = FEET.strike(g)[0]
    assert words.startswith("From there you could lead ") and "into Other: 4 to each" in words and not hot
    g.try_move(*DIRS[k])
    assert told(g)[0]["stop"] == "who"
    hp = a.hp, b.hp
    g.marks = {c: m for c, m in g.marks.items() if c not in ((a.x, a.y), (b.x, b.y))}
    way = next(w for w in DIRS.values() if g.haven((g.player.x + w[0], g.player.y + w[1])))
    g.try_move(*way)
    assert (a.hp, b.hp) == (hp[0] - g.might(), hp[1] - g.might())


# ---------------------------------------------------------------- what the paw does not know, it does not say
def test_the_paw_knows_the_ice_the_blast_leaves_and_the_ice_it_melts(field):
    g, a, (x, y) = field(element=ICE)
    g.wait()                                          # its own cold freezes the road under it: it slides on to the end of that
    g.player.x, g.player.y = x + 5, y + 2
    foot, = told(g)
    assert not g.level.ice and foot["to"][0] > x + 3
    g.wait()
    assert g.level.ice and [a.x, a.y] == foot["to"]

    g, a, (x, y) = field(element=FIRE)
    g.wait()
    g.level.ice = {(x + 3, y): (4, False), (x + 4, y): (4, False)}
    add(g.marks, (x + 3, y), FIRE, 1, 1)
    add(g.marks, (x + 4, y), FIRE, 1, 1)
    g.player.x, g.player.y = x + 5, y + 2
    ice = dict(g.level.ice)
    foot, = told(g)
    assert foot["to"] == [x + 3, y] and g.level.ice == ice       # and asking has melted nothing
    g.wait()
    assert (a.x, a.y) == (x + 3, y)


def loaded(g, c, element):
    g.system("structures").crystals[c] = 1
    g.level.bodies[c] = element


def test_no_paw_for_whoever_something_loaded_carries_off_or_holds(field):
    for element in (WATER, LIGHT, ICE):
        g, a, (x, y) = field()
        g.wait()
        g.player.x, g.player.y = x + 5, y + 2
        assert told(g)
        loaded(g, (x + 1, y - 1) if element != LIGHT else (x + 1, y - 2), element)
        add(g.marks, (x + 1, y - 2), FIRE, 1, 1)
        before = dict(g.loads), dict(g.marks), (a.x, a.y)
        assert told(g) is None and before == (g.loads, g.marks, (a.x, a.y))
        g.wait()
        assert (a.x, a.y) != (x + 3, y)


def test_what_goes_off_and_moves_nobody_leaves_the_paw_and_opens_the_road(field):
    g, a, (x, y) = field()
    g.wait()
    g.player.x, g.player.y = x + 5, y + 2
    loaded(g, (x + 3, y), FIRE)                       # on its own line: gone before it runs, so it does not trip over it
    foot, = told(g)
    assert foot["to"] == [x + 3, y] and not foot["stop"]
    g.wait()
    assert (a.x, a.y) == (x + 3, y) and not g.loads


def test_running_into_what_carries_it_on_there_is_the_edge_but_no_paw(field):
    for element, sure in ((WATER, False), (FIRE, True)):
        g, a, (x, y) = field()
        g.wait()
        g.player.x, g.player.y, g.marks = x + 5, y + 2, {}
        g.signed.clear()
        loaded(g, (x + 3, y), element)
        foot, = told(g)
        assert foot["stop"] == "load" and foot["sure"] is sure
        g.wait()
        assert ((a.x, a.y) == (x + 2, y)) is sure


def test_no_paw_when_another_rule_will_set_off_what_has_just_fallen(field, monkeypatch):
    monkeypatch.setattr(type(FEET), "rests", lambda t, g, c, e, own=None: ", both go off" if e == FIRE else "", raising=False)      # as the lines have it
    for element in (FIRE, CHARGE):
        g, a, (x, y) = field()
        g.wait()
        b = other(g, a, (x + 1, y + 2))
        b.hp, b.score = 1, [("sweep", element)]
        g.player.x, g.player.y = x + 5, y - 2
        assert told(g)
        add(g.marks, (b.x, b.y), LIGHT, 1, 1)
        assert bool(told(g)) == (element != FIRE)


def test_one_that_falls_in_a_crash_lies_in_the_road_of_the_next(field):
    g, a, (x, y) = field()
    g.wait()
    b, c = other(g, a, (x + 3, y)), other(g, a, (x + 3, y - 2))
    b.hp = 1
    c.wind, c.commit, c.foot, c.blow = [(x + 3, y + 1)], 1, ((0, 1), 2), "lance"
    g.player.x, g.player.y, g.marks = x + 5, y + 2, {}
    assert [f["stop"] for f in told(g)] == ["who", "load"] and b in g.actors and not g.loads
    g.wait()
    assert b not in g.actors and [f["stop"] for f in g.fx if f["t"] == "fly"][-2:] == ["who", "load"]


def drawn(marks, foot):
    """What web/toys_feet.js puts on the floor for one foot, and the cross of web/run.js at the same place: [name, left, top, right, bottom], from the middle of the square."""
    web = Path(__file__).parents[1] / "web"
    code = """const MORE = { sprites: [], toys: {}, acts: {}, tips: [], help: [], each: [] }, SIZE = { ftpaw: [13, 10] }, out = [], LX = 0, LY = 0, calm = true, time = 0, peek = null, me = {};
    const st = { alive: true, marks: MARKS, run: [0, [], [[0, FOOT.at, FOOT.at, FOOT.into, "wall"]]] }, px2 = ([x, y]) => [x * 32, y * 32], nigh = v => v, at = () => [0, 0], brackets = () => 0, find = () => null; let shake = 0;
    const spr = (s, x, y, o) => { const [w, h] = SIZE[s] || [s.w, s.h], b = y - (o.z || 0); out.push([typeof s === "string" ? s : "", x - w / 2, b - h, x + w / 2, b]); };"""
    code = code.replace("MARKS", json.dumps(marks)).replace("FOOT", json.dumps(foot)) + (web / "toys_feet.js").read_text() + (web / "run.js").read_text()
    code += f"\nMORE.toys.feet([{json.dumps(foot)}]); const feet = out.splice(0); MORE.each.forEach(f => f()); console.log(JSON.stringify([feet, out]))"
    return json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)


@pytest.mark.skipif(not shutil.which("node"), reason="runs the page's own script")
def test_the_paw_is_clear_of_the_signs_of_a_mark():
    foot = dict(b=1, at=[-2, 0], to=[0, 0], into=[0, 0], stop="", turns=1, way=[1, 0], sure=True, line=True, foe=True)
    for marks in ([], [[0, 0, 1, 7, 1, 0, 0]], [[0, 0, 2, 7, 1, 0, 0]]):
        feet, _ = drawn(marks, foot)
        (_, left, top, right, bottom), = [r for r in feet if r[0] == "ftpaw"]
        assert -16 <= (left + right) / 2 <= 16 and -16 <= (top + bottom) / 2 <= 16      # its middle is on its own square
        if marks:                                     # the signs: nine high, a pixel above the foot of the square (`threats` in web/game.js)
            assert bottom <= -10                      # and clear of the number under it, whose top is there
    assert not [r for r in drawn([], dict(foot, sure=False, stop="load", into=[1, 0]))[0] if r[0] == "ftpaw"]


@pytest.mark.skipif(not shutil.which("node"), reason="runs the page's own script")
def test_what_stops_it_has_a_sign_of_its_own():
    for i, j in DIRS.values():
        foot = dict(b=1, at=[0, 0], to=[0, 0], into=[i, j], stop="wall", turns=1, way=[i, j], sure=True, line=True, foe=True)
        feet, run = drawn([], foot)
        middle = lambda rects: {((r[1] + r[3]) / 2 - i * 32, (r[2] + r[4]) / 2 - j * 32) for r in rects if not r[0]}
        edge, cross = middle(feet), middle(run)
        assert len(cross) == 13 and len(edge) == 7 and not edge & cross
        assert min(abs(u) + abs(v) for u, v in cross) < 6 and min(max(abs(u), abs(v)) for u, v in edge) > 8      # the cross lies on what is met, this one before it
