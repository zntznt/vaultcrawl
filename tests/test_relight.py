"""The relighting game: what it promises the player, held to by playing it."""
import random
import shutil
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from runtime.play import bfs_step
from web.figures import CLOCK
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, ORTH, PLAIN, Law, add, forecast, survivable
from web.relight import BOONS, BUILD, CALL, CHAIN, KNOT, LAND, SCRAP, SNAP, boon_line, gap
from web.serve import Session
from web.toys import TOYS

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture
def play(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))      # deaths leave graves; not in the player's real home

    def start(name="world", hall=False):
        s = Session(str(shutil.copy(EXAMPLES / f"{name}.json", tmp_path)), None, "exploiter", False)
        if not hall:                               # through the first door, which never leads anywhere empty
            s.game._go(LAND + s.game.m["first"][0])
        return s
    return start


def safe(g, at):
    """Would ending this turn here leave you untouched, with a way through the rest of it?"""
    full, ahead = {(a.x, a.y) for a in g.actors}, g.ahead()
    return at not in full and not (ahead and ahead[0].get(at, (0,))[0]) and survivable(
        at, ahead[1:], lambda c: g.level.walkable(*c) and c not in full)


def reader(s, rng):
    """Only ever do what the ground says is safe. Strike what is near, rest where it is lit, walk toward the dark."""
    g, p = s.game, s.game.player
    me = (p.x, p.y)
    if g.marks and not g.fair():                   # no walk is left: whatever the game says would do
        what, name, way = g.outs(most=1)[0]
        return {"art": lambda: g.art(name, way), "shove": lambda: g.shove(*way), "toss": lambda: g.toss(*way) and g.wait(),
                "vault": lambda: next(t for t in TOYS if t.name == "vault").go(g, way)}.get(
            what, lambda: g.try_move(*way))()
    foes = sorted((a for a in g.actors if getattr(a, "awake", False) and a.allegiance == "monster" and gap((a.x, a.y), me) <= 8),
                  key=lambda a: (gap((a.x, a.y), me), a.hp))      # walking into one of yours changes places with it
    if not safe(g, me):
        outs = [d for d in ORTH if g.level.walkable(me[0] + d[0], me[1] + d[1]) and safe(g, (me[0] + d[0], me[1] + d[1]))]
        return g.try_move(*rng.choice(outs)) if outs else g.wait()
    if foes:
        a = foes[0]
        if gap((a.x, a.y), me) == 1:
            return g.try_move(a.x - me[0], a.y - me[1])
        d = bfs_step(g.level, me, (a.x, a.y))
        return g.try_move(*d) if d and safe(g, (me[0] + d[0], me[1] + d[1])) else g.wait()
    if g.marks or p.hp < p.max_hp and me in g._town_tiles and g._on_surface():
        return g.wait()
    to = g._gates.get(me)
    if to and not g._on_surface() and g.current_z == -1 and to.startswith(LAND) and not any(a.is_boss for a in g.actors):
        return g.ascend()
    if to in g.doors and g.lamps()[to][0] >= g.lamps()[to][1] and not any(n in g.lit for n, r in g.hearts.items() if r == to):
        return g.descend()
    return s.do_explore(None)


@pytest.mark.parametrize("name", ["world", "world_mega"])
def test_the_ground_never_lies_and_never_traps_you(play, name):
    """Play whole runs doing only what the marks say is safe. No mark ever lands, no position is ever lost,
    and what goes off is exactly what was shown the turn before."""
    s = play(name, hall=True)
    g, rng, won, booms = s.game, random.Random(1), 0, 0
    for _ in range(2):
        while g.alive and not g.won and g.turn < 1500:
            due, turn, level = (g.ahead() or [{}])[0], g.turn, g.level
            assert g.fair() or g.knotted()
            reader(s, rng)
            if g.turn == turn:
                g.wait()
            yours = any(f["t"] in ("rig", "art") for f in g.fx)      # the way out of a knot can be to change this very turn
            for f in g.fx:
                if f["t"] == "boom" and g.turn == turn + 1 and g.level is level and not yours:
                    booms += 1
                    assert {tuple(t[:2]) for t in f["tiles"]} <= due.keys()
                    assert all(due[t[0], t[1]][0] == t[2] for t in f["tiles"])
                assert not (f["t"] == "hit" and f["b"] == g.player._tag)
            g.fx = []
        won += g.won
        s.new()
        g = s.game
    assert won and booms > 8


def test_each_art_moves_the_marks_and_costs_a_spark(play):
    g = play().game
    foe = next(iter(g.holders.values()))
    g.actors[:] = [foe]
    p, g.relit = g.player, 99
    x, y = p.x, p.y = next((x, y) for y in range(3, g.level.h - 3) for x in range(3, g.level.w - 3)
                           if all(g.level.walkable(x + i, y + j) for i in range(-3, 4) for j in range(-2, 3)))
    foe.x, foe.y, foe.awake, foe._staggered, foe.hp, foe.max_hp = x + 2, y, True, 99, 500, 500
    g._eyes, g.ground = {(x + 2, y)}, g.level

    def after(name, *marks, way=None):
        p.x, p.y, foe.x, foe.y, g.marks, g.sparks, was = x, y, x + 2, y, {}, 2, foe.hp
        for tile, fuse in marks:
            add(g.marks, tile, 2, 5, fuse)
        assert g.art(name, way) and g.sparks == 1
        return was - foe.hp
    assert after("Phase", ((x, y), 1)) == 5 and (p.x, p.y) == (x + 2, y)
    assert after("Rally", ((x + 2, y), 3)) == 5
    assert after("Ward", ((x - 2, y), 1), ((x, y), 1)) == 5
    assert after("Recall", ((x + 1, y), 1), way=(1, 0)) == 5
    after("Rally", ((x + 2, y), 3))
    assert after("Echo") == 5
    g.sparks = 0
    assert not g.art("Echo")


def test_the_first_moves_teach_the_game(play):
    s = play("world_v2", hall=True)
    g, rng, seen = s.game, random.Random(0), {}
    for _ in range(40):
        reader(s, rng)
        for f in g.fx:
            seen.setdefault(f["t"], g.turn)
        g.fx = []
        if "relit" in seen:
            break
    assert seen["wake"] <= seen["relit"] <= 25 and sum(g.boons.values()) == 1


def test_a_felled_foe_gives_its_room_back(play):
    s = play()
    g = s.game
    note, foe = sorted(g.holders.items())[0]
    room = set(g._room(note))
    assert note not in g.lit and not room & g._town_tiles
    g.player.hp = 5
    g.kill(foe, "test")
    assert note in g.lit and room <= g._town_tiles and g.player.hp > 5
    home = next(f for f in g.fx if f["t"] == "relit")
    assert home["note"] == note and g.boons[home["got"]] == home["copies"]
    assert s.state()["score"] == 1


def test_talking_one_round_counts_too(play):
    g = play().game
    note, foe = sorted(g.holders.items())[0]
    foe.allegiance = "companion"
    g.wait()
    assert note in g.lit


def test_a_way_down_stays_shut_until_its_lamps_burn(play):
    s = play()
    g = s.game
    rid, (have, need) = next((r, v) for r, v in sorted(g.lamps().items()) if r != g.last_region and v[1])
    g.player.x, g.player.y = g.doors[rid]
    assert have < need and not g.descend() and g._on_surface()
    for foe in list(g.holders.values()):
        g.kill(foe, "test")
    assert any(f["t"] == "open" for f in g.fx)
    g.player.x, g.player.y = g.doors[rid]
    assert g.descend() and not g._on_surface()
    boss = next(a for a in g.actors if a.is_boss)
    at = (boss.x, boss.y)
    g.kill(boss, "test")
    assert g._gates[at] == LAND + rid and any(g.hearts[n] == rid for n in g.lit if n in g.hearts)


def test_every_centerpiece_gives_something_and_says_what():
    from web.about import SUBJECTS
    from web.relight import ROLE
    assert set(SUBJECTS) | set(ROLE.values()) == set(BOONS)
    assert all("{" not in boon_line(k, 2) for k in BOONS)


def test_every_power_does_what_it_says_to_the_ground(play):
    """Each power alone, in an open room with one foe, read off the marks it leaves."""
    g = play().game
    foe, p, note = next(iter(g.holders.values())), g.player, next(iter(g.holders))
    x, y = next((x, y) for y in range(5, g.level.h - 5) for x in range(5, g.level.w - 5)
                if all(g.level.walkable(x + i, y + j) for i in range(-2, 5) for j in range(-2, 3)))
    g._eyes, g.ground, at = {(x + 1, y)}, g.level, (x + 1, y)

    def reset(kind, copies=1, **on_foe):
        p.max_hp, g.flesh = p._base_max_hp, None       # nobody comes into the next one injured by the last
        p.x, p.y, p.hp = x, y, 20
        g.actors[:] = [foe]
        foe.x, foe.y, foe.hp, foe.max_hp, foe.awake, foe.coated, foe.wind, foe.open = *at, 500, 500, True, True, None, 0
        for k, v in on_foe.items():
            setattr(foe, k, v)
        g.marks, g.sown, g.signed, g.law, g.run, g.stepped = {}, [], {}, PLAIN, 0, False
        g.boons.clear()
        g.boons[kind] = copies

    def ground():
        g._reap()
        return {c: m[0] for c, m in g.marks.items()}

    def only(e, n):
        return tuple(n * (i == e) for i in range(6))

    def blow(kind, run=0, stepped=False, **on_foe):
        reset(kind, **on_foe)
        g.run, g.stepped = run, stepped
        g._blow(foe)
        return ground()
    reset("sword")
    g._blow(foe)
    assert foe.hp == 495 and not ground()
    assert blow("jar") == {at: only(CHARGE, 2)}
    assert not blow("gramophone") and blow("gramophone", stepped=True) == {at: only(LIGHT, 2)}
    assert blow("paints", coated=False) == {at: only(ACID, 3)} and not blow("paints")
    assert not blow("railway") and blow("railway", run=3) == {(x + k, y): only(FIRE, 3) for k in range(1, 5)}
    assert not blow("mast") and len(blow("mast", awake=False)) == 8 and (x, y) not in g.marks
    assert not blow("drawers") and blow("drawers", open=1) == {at: only(FIRE, 3)}

    reset("drawers", open=1)                       # fire is there, water would undo it, so it lays charge
    add(g.marks, at, FIRE, 2, 1)
    g._blow(foe)
    assert ground() == {at: (2, 0, 3, 0, 0, 0)}
    reset("wartable", wind=[(x + 2, y), (x + 3, y)])
    add(g.marks, (x + 2, y), ICE, 4, 2)
    add(g.marks, (x + 3, y), ICE, 4, 2)
    g._blow(foe)
    assert ground() == {at: only(ICE, 4), (x + 3, y): only(ICE, 4)}

    def slip(kind):
        reset(kind)
        g.at = (x, y)
        g._slip(foe, (only(ICE, 4), 1, 0))
        return ground()
    assert slip("mirror") == {at: only(ICE, 5)} and slip("rocket") == {at: only(FIRE, 4)}
    assert not slip("mannequin") and p.hp == 21
    reset("scales")
    g._wound(foe, 3)
    assert p.hp == 17 and ground() == {at: only(ACID, 5)}
    reset("mech")
    g._wound(foe, 3)
    assert p.hp == 18
    reset("sword")
    most = p.max_hp                                # what it does to you may leave you with less of that
    g._wound(None, 999)
    assert p.hp == 20 - most // 4              # no single blast is the end of you
    reset("rack")
    g.spare = 1
    add(g.marks, (x + 1, y), FIRE, 4, 3)
    p.hp = 5
    g._wound(foe, 99)
    assert g.alive and p.hp == 10 and not g.marks
    reset("board")
    g.boons["jar"], g.lit = 1, set(range(12))
    g._blow(foe)
    assert ground() == {at: only(CHARGE, 4)}
    g.lit = set()

    g.country = lambda at=None: ""               # plain ground: every real place adds a rule of its own
    for kind, law in dict(stove=Law(fire=1), hourglass=Law(cold=1), paints=Law(splash=1), assembler=Law(kinds=1)).items():
        reset(kind)
        g._legislate()
        assert g.law == law
    reset("desk")
    g.blasts, g.loops, booms = 2, 0, 0
    add(g.marks, (x + 3, y), CHARGE, 2, 1)
    for _ in range(4):
        g.fx = []
        g._tick()
        g._reap()
        booms += any(f["t"] == "boom" for f in g.fx)
    assert booms == 2                              # the third blast, and once more
    reset("shatter", hp=1)
    g._blow(foe)
    assert len(ground()) == 7 and set(g.marks.values()) == {(only(ICE, 2), 1, 0)}


def test_no_power_goes_off_where_you_stand(play):
    g = play().game
    p, g.ground = g.player, g.level
    g.actors.clear()
    p.x, p.y = x, y = next((x, y) for y in range(3, g.level.h - 3) for x in range(3, g.level.w - 3)
                           if all(g.level.walkable(x + i, y + j) for i in range(-2, 3) for j in range(-2, 3)))
    g._sow("jar", ((x, y), CHARGE, 3), ((x + 1, y), CHARGE, 3))
    g._sow("paints", ((x + 1, y + 1), ACID, 3))    # its splash would reach you
    g._reap()
    assert set(g.marks) == {(x + 1, y)}


def test_the_law_changes_the_habits():
    ice = {(0, 0): ((0, 0, 1, 1, 0, 0), 1, 0)}
    assert [bool(g) for g in forecast(ice, set())] == [False, True]
    assert [bool(g) for g in forecast(ice, set(), Law(cold=1))] == [False, False, True]
    fire = {(0, 0): ((1, 0, 0, 0, 0, 0), 1, 0), (2, 0): ((0, 0, 1, 0, 0, 0), 5, 0)}
    assert len(forecast(fire, set())) == 5 and len(forecast(fire, set(), Law(fire=1))) == 1
    acid = {(0, 0): ((0, 0, 0, 0, 1, 0), 1, 0)}
    assert len(forecast(acid, set())[0]) == 5 and len(forecast(acid, set(), Law(splash=1))[0]) == 9
    three = {(0, 0): ((1, 0, 1, 1, 0, 0), 1, 9)}
    assert forecast(three, set())[0][0, 0][0] == 9 and forecast(three, set(), Law(kinds=1))[0][0, 0][0] == 12


@pytest.mark.parametrize("seed", range(6))
def test_no_stack_of_powers_breaks_the_promise(play, seed):
    """Hold a dozen powers at once, picked at random: the ground still never lies and never closes."""
    s = play("world_mega")
    g, rng = s.game, random.Random(seed)
    for kind in rng.choices(sorted(BOONS.keys() - {"bench"}), k=12):
        g._grant(kind, 1)
    while g.alive and not g.won and g.turn < 400:
        due, turn, level = (g.ahead() or [{}])[0], g.turn, g.level
        assert g.fair() or g.knotted()
        reader(s, rng)
        if g.turn == turn:
            g.wait()
        for f in g.fx:
            if f["t"] == "boom" and g.turn == turn + 1 and g.level is level:
                assert max(t[2] for t in f["tiles"]) < 2000      # a dozen powers add up, but nothing doubles
                assert all(due[t[0], t[1]][0] == t[2] for t in f["tiles"])
            assert not (f["t"] == "hit" and f["b"] == g.player._tag)
        g.fx = []
    assert g.alive and g.relit


def called(g):
    """A room's worth of light, then a keeper whose note links to another dark one, half dead and you beside it."""
    g.relit = 1
    g.system("structures").crystals.clear()        # what this keeper does with its own hands
    a = next(a for _, a in sorted(g.holders.items()) if g._friend(a))
    g.actors[:] = [a, *(b for b in g.holders.values() if b is not a)]
    g.player.x, g.player.y = next((x, y) for (x, y), n in sorted(g._reach((a.x, a.y)).items(), key=lambda c: c[1])
                                  if n > 1 and (x, y) not in g._gates and (x, y) not in g.steps
                                  and (a.x, a.y) in g.system("knowledge")._visible(g, x, y, 12))
    g._arrive()
    a.awake, a._staggered, a.hp, a.max_hp, a.atk, g.player.max_hp = True, 0, 3 * g.might(), 400, 2, 9999
    g.player.hp = 9999
    return a, g._friend(a)


def until(g, kind, most=12):
    for _ in range(most):
        g.fx = []
        g.wait()
        if found := [f for f in g.fx if f["t"] == kind]:
            return found[0]
    return None


def test_a_keeper_calls_a_linked_note_and_the_tie_snaps(play):
    s = play()
    g = s.game
    a, b = called(g)
    was = b.x, b.y
    assert b.source in g.m["graph"]["nodes"][a.source]["neighbors"]
    assert until(g, "call", 2) and a.calling == CALL and not b.awake
    assert until(g, "answer") and b.awake and a.bound is b and b.bound is a and a.hp == a.max_hp
    assert (b.x, b.y) != was and (b.x, b.y) in s.visible() and gap((b.x, b.y), (g.player.x, g.player.y)) > 2 and g.fair()
    g.fx = []
    g._fell(a)
    assert [f["t"] for f in g.fx].count("snap") == 1 and b.open >= SNAP and not b.wind and not b.bound
    b.open = 0
    g._retire(b, b.post)                           # and one you walk away from is back in its own room
    assert (b.x, b.y) == was and not b.awake and g.holders[b.source] is b


def test_talking_one_round_snaps_the_tie_too(play):
    g = play().game
    a, b = called(g)
    assert until(g, "answer")
    a.allegiance, g.fx = "companion", []
    g.wait()
    assert a.source in g.lit and not a.bound and not b.bound and [f["t"] for f in g.fx].count("snap") == 1


def test_a_call_is_answered_however_tight_the_place(play):
    g = play().game
    a, b = called(g)
    assert until(g, "call", 2)
    g._eyes, g.marks = frozenset(), {}
    assert g._answer(a) and b.awake and gap((b.x, b.y), (g.player.x, g.player.y)) > 1


def test_two_that_are_tied_lend_each_other_an_element(play):
    g = play().game
    a, b = called(g)
    assert until(g, "answer")
    for foe, other in ((a, b), (b, a)):
        g.marks, g.signed, foe.wind = {}, {}, None
        foe.x, foe.y = next(c for c in sorted(g._reach((g.player.x, g.player.y))) if gap(c, (g.player.x, g.player.y)) == 2
                            and g._sees(c, (g.player.x, g.player.y)) and not g.actor_at(*c))
        foe.score = [("wall", foe.kinds[0])]
        assert g._lay(foe, 0, 6) and all(sum(map(bool, v)) == 2 and v[g.lent(foe, foe.kinds[0])] for v, *_ in g.marks.values())
    g._unbind(a)
    assert g.lent(a, a.kinds[0]) is None


def test_the_last_to_fall_gives_more_for_every_tie_you_snapped(play):
    g = play().game
    a, b = called(g)
    assert until(g, "answer")
    for chain, foe, other in ((0, a, b), (1, b, None)):
        g.fx = []
        g._fell(foe)
        lit = next(f for f in g.fx if f["t"] == "relit")
        assert lit["chain"] == chain and (other is None or other.chain == 1)
    c = SimpleNamespace(chain=CHAIN, called=None, calling=0, bound=None)
    g._unbind(c)                                   # walk away, and the chain is gone
    assert c.chain == 0


def test_nobody_comes_if_you_fell_it_in_time(play):
    g = play().game
    a, b = called(g)
    was = b.x, b.y
    assert until(g, "call", 2)
    g._fell(a)
    assert not until(g, "answer") and (b.x, b.y) == was and not b.awake


def test_a_keeper_that_gives_up_the_chase_does_not_call_all_the_way_home(play):
    g = play().game
    a, _ = called(g)
    g._call(a)
    assert a.calling
    a.x, a.y = next(c for c in sorted(g._reach((a.x, a.y))) if gap(c, a._home) > 4 and not g.actor_at(*c))
    a.awake = True
    g._retire(a, a._home)
    g._call(a)
    assert not a.calling


def test_nobody_calls_before_you_know_the_ground(play):
    g = play().game
    a, _ = called(g)
    g.relit = 0
    assert not until(g, "call", 4)


def arena(play):
    """You and one keeper in the open, two tiles apart on one line, with nothing else about: (game, you, keeper, the way to it)."""
    g = play().game
    a = next(iter(sorted(g.holders.items())))[1]
    g.actors[:] = [a]
    for note in [n for n, o in g.holders.items() if o is not a]:       # or their rooms would light, and sweep the ground clean
        del g.holders[note]
    g.system("structures").crystals.clear()
    g.system("structures").traps.clear()
    g.level.rigs.clear()
    free = lambda c: g.level.walkable(*c) and c not in g._gates and c not in g.steps
    x, y = next(c for c in sorted((x, y) for x in range(g.level.w) for y in range(g.level.h)) if all(free((c[0] + i, c[1] + j)) for i in range(7) for j in (-1, 0, 1)))
    g.player.x, g.player.y, a.x, a.y, a._home = x + 1, y, x + 3, y, (x + 3, y)
    g._arrive()
    g._eyes = {(i, j) for i in range(g.level.w) for j in range(g.level.h)}
    a.awake, a.hp, a.max_hp, a.open, g.player.hp, g.player.max_hp = True, 200, 200, 9, 999, 999
    return g, a, (x, y)


def lie(g, at, element):
    g.level.bodies = {at: element}
    g.system("decay").corpses[at] = 12


def test_what_falls_is_loaded_and_bursts_on_whoever_it_is_shoved_into(play):
    g, a, (x, y) = arena(play)
    lie(g, (x + 2, y), 0)
    w = g.heft(1, 0)
    assert (w["kind"], w["foe"], w["gain"]) == ("body", a, g.force()) and g.heft(-1, 0)["kind"] == "pull"      # or walk away, and take it along
    g.shove(1, 0)
    assert a.hp == 200 and g.ahead()[0][a.x, a.y][0] == g.force() and not g.loads      # seen for a turn first
    g.wait()
    assert a.hp == 200 - g.force()


def test_winning_a_room_wakes_nothing_that_was_shown_as_harmless(play):
    g, a, (x, y) = arena(play)
    add(g.marks, (x + 5, y), 5, 5, 1)
    add(g.marks, (x + 6, y + 1), 4, 5, 1)
    assert g.ahead()[0][x + 5, y][0] == 0          # light and acid undo each other
    g._sweep({(x + 6, y + 1)})
    assert not g.marks


def test_a_body_with_nowhere_to_go_is_not_offered(play):
    g, a, (x, y) = arena(play)
    a.x, a.allegiance = x + 3, "npc"
    lie(g, (x + 2, y), 0)
    assert g.heft(1, 0) is None


def test_a_blast_with_no_room_for_it_waits_instead_of_being_lost(play):
    g, a, (x, y) = arena(play)
    lie(g, (x + 4, y), 0)
    fit, g._fit = g._fit, lambda *_: None
    g._burst((x + 4, y))
    g._reap()
    assert g.sown and not g.marks
    g._fit = fit
    g._reap()
    assert g.marks and not g.sown


def test_a_blast_beside_a_body_sets_it_off(play):
    g, a, (x, y) = arena(play)
    lie(g, (x + 4, y), 4)
    add(g.marks, (x + 5, y), 2, 3, 1)
    g.wait()
    assert not g.loads and (x + 4, y) in g.marks


def test_what_stops_a_shove_decides_what_it_does(play):
    g, a, (x, y) = arena(play)
    a.x = x + 2
    wall, solid = (x + 3, y), g.level.walkable
    g.level.walkable = lambda i, j: (i, j) != wall and solid(i, j)
    assert g.heft(1, 0)["kind"] == "wall"
    g.shove(1, 0)
    assert a.hp == 200 - g.might() // 2 and a.slammed and not g.heft(1, 0)["winds"]     # but never two turns running
    g.level.walkable = solid
    b = type(a)(x=x + 3, y=y, glyph="w", name="another", hp=50, max_hp=50, atk=2, source=a.source)
    g._arm(b, 1)
    b.awake, b.hp, b.open = True, 50, 9
    g.actors.append(b)
    was = a.hp
    g.shove(1, 0)
    assert (a.hp, b.hp) == (was - g.might(), 50 - g.might())


def test_scrap_sets_things_off_from_afar_and_matter_builds_machines(play):
    from runtime.components import inv
    g, a, (x, y) = arena(play)
    inv(g.player).add({"scrap": BUILD + 2})
    assert g.flung(1, 0)["kind"] == "foe" and g.toss(1, 0) and a.hp == 200 - SCRAP
    lie(g, (x + 2, y), 0)
    assert g.toss(1, 0) and not g.loads
    assert g.toss(1, 0) is False or g.system("salvage").inventory(g).total() >= BUILD - 1
    inv(g.player).add({"scrap": BUILD})
    plan, had = g.planned(1, 0), g.system("salvage").inventory(g).total()
    assert plan and g.build(1, 0) and g.rigs[x + 2, y][0] == plan["kind"] and g.system("salvage").inventory(g).total() == had - BUILD


def test_every_dark_room_worth_a_fight_has_something_loaded_in_it(play):
    g = play().game
    rooms = [set(g._room(n)) for n in g.holders]
    big = [r for r in rooms if len(r) >= 40]
    assert big and all(r & set(g.loads) for r in big) and len(set(g.loads.values())) > 2


def test_a_foe_throws_a_body_at_you_and_leaves_you_a_way_out(play):
    g, a, (x, y) = arena(play)
    a.open, a.x = 0, x + 4
    lie(g, (x + 3, y), 0)
    assert g._hurl(a) and (g.player.x, g.player.y) in g.marks and g.fair() and not g.loads


def test_a_knot_is_only_tied_where_something_gets_you_out(play):
    """Late on, the strong close the ground further than you can walk: never without an answer, and never early."""
    seen = Counter()
    for seed in range(3):
        s = play("world_mega")
        g, rng = s.game, random.Random(seed)
        for a in g.holders.values():
            g._arm(a, 4 + seed % 2)
        while g.alive and not g.won and g.turn < 300:
            g.relit = max(g.relit, KNOT) if seed else min(g.relit, KNOT - 1)
            turn, g.fx = g.turn, []
            if g.marks and not g.fair():
                assert g.knotted()
            if g.marks and not g.fair(ways=CLOCK):
                assert seed
                seen[g.outs(most=1)[0][0]] += 1
            reader(s, rng)
            if g.turn == turn:
                g.wait()
            assert not any(f["t"] == "hit" and f["b"] == g.player._tag for f in g.fx)
    assert sum(seen.values()) > 3


def test_opposites_make_the_ground_you_stand_on_safe(play):
    g, a, (x, y) = arena(play)
    a.awake, a.x = False, x + 6
    me = g.player.x, g.player.y
    for i in range(-4, 5):
        for j in range(-4, 5):
            if abs(i) + abs(j) < 5 and g.level.walkable(me[0] + i, me[1] + j):
                add(g.marks, (me[0] + i, me[1] + j), 5, 6, 2)
    g.sparks = 0
    assert not g.fair() and not g.outs()
    lie(g, (x + 2, y), 4)
    g.system("salvage").inventory(g).add({"scrap": 2})
    assert ["toss", "", (1, 0)] in g.outs()        # acid on light
    assert g.toss(1, 0)
    g.wait()
    g.wait()
    assert g.player.hp == g.player.max_hp


def test_each_element_does_its_own_thing_to_the_room(play):
    """And all of it is exactly what was said beforehand."""
    def burst(element, **more):
        g, a, (x, y) = arena(play)
        a.x = x + 4
        lie(g, (x + 5, y), element)
        for at, e in more.items():
            g.level.bodies[x + int(at[1:]), y + 1] = e
            g.system("decay").corpses[x + int(at[1:]), y + 1] = 12
        said = g.goes((x + 5, y), element, (x + 5, y))
        g._burst((x + 5, y))
        assert (a.x, a.y) == said["stand"][id(a)] and (g.player.x, g.player.y) == said["me"]
        g._reap()
        return g, a, x, y, said
    g, a, x, y, said = burst(1)
    assert a.x == x + 2 or a.x == x + 3            # water carries it off, as far as there is room
    g, a, x, y, said = burst(5)
    assert a.x == x + 5                            # and light draws it in
    g, a, x, y, said = burst(3)
    assert a._staggered == 1
    g, a, x, y, said = burst(0)
    assert (x + 2, y) in g.marks                   # fire reaches a step further
    g, a, x, y, said = burst(2, t3=0)
    assert len(said["lit"]) == 2 and not g.loads and {f["what"] for f in g.fx if f["t"] == "burst"} == {0, 2}
    g, a, x, y, said = burst(4)
    a.hp = a.max_hp = 9999
    for _ in range(2):
        g._tick()
        g._reap()
        assert (x + 5, y) in g.marks
    g._tick()
    g._reap()
    assert not g.marks and not g.fumes


def test_water_never_carries_you_into_harm(play):
    g, a, (x, y) = arena(play)
    a.x, a.awake = x + 6, False
    lie(g, (x + 2, y), 1)
    assert g.goes((x + 2, y), 1, (x + 2, y))["me"] != (x + 1, y)
    for i in range(-3, 4):
        for j in range(-3, 4):
            if (i, j) != (0, 0):
                add(g.marks, (x + 1 + i, y + j), 0, 5, 1)
    assert g.goes((x + 2, y), 1, (x + 2, y))["me"] == (x + 1, y)


def test_a_blast_that_sets_off_water_does_not_move_you(play):
    g, a, (x, y) = arena(play)
    a.x, a.awake, me = x + 6, False, (g.player.x, g.player.y)
    lie(g, (x + 2, y), 1)
    assert g.goes((x + 2, y), 1, (x + 2, y))["me"] != me       # it would, if you burst it
    add(g.marks, (x + 3, y), 2, 3, 1)
    g._tick()
    assert not g.loads and (g.player.x, g.player.y) == me


def test_a_crystal_can_be_carried_and_thrown_somewhere_else(play):
    g, a, (x, y) = arena(play)
    a.x, me = x + 4, (g.player.x, g.player.y)
    g.system("structures").crystals[me] = 0
    g.level.bodies = {me: 3}
    assert g.take() and g.held == 3 and not g.loads
    w = g.flung(1, 0)
    assert w["kind"] == "held" and id(a) in w["froze"] and w["gain"] == g.force()
    assert g.toss(1, 0) and g.held is None


def test_one_loaded_thing_setting_off_another_in_the_weather_goes_off_once(play):
    g, a, (x, y) = arena(play)
    a.x, a.awake, me = x + 6, False, (g.player.x, g.player.y)
    shards = g.system("structures").crystals
    g.level.bodies = {(x + 3, y): 2, (x + 3, y + 1): 1}
    shards.update(dict.fromkeys(g.level.bodies, 0))
    for c in sorted(shards):
        g.system("structures")._detonate(g, None, c)
    assert not shards and not g.level.bodies and (g.player.x, g.player.y) == me and not getattr(g, "phased", False)


def test_water_never_carries_you_onto_spikes(play):
    g, a, (x, y) = arena(play)
    a.x, a.awake = x + 6, False
    lie(g, (x + 3, y), 1)
    to = g.goes((x + 3, y), 1, (x + 3, y))["me"]
    assert to != (x + 1, y)
    g.system("structures").traps[to] = "spike"
    assert g.goes((x + 3, y), 1, (x + 3, y))["me"] == (x + 1, y)


def test_the_one_answer_to_a_knot_does_not_rot_away(play):
    g, a, (x, y) = arena(play)
    a.x, a.awake, g.sparks = x + 6, False, 0
    rot = g.system("decay").corpses
    for e in range(6):
        g.marks = {}
        for i in range(-3, 4):
            for j in range(-3, 4):
                add(g.marks, (x + 1 + i, y + j), 1, 5, 3)
        lie(g, (x + 2, y), e)
        if not g.fair() and g.knotted():
            break
    else:
        raise AssertionError("nothing answers it")
    g._mind_the_way(lambda _: rot.clear(), g)
    assert rot and g.knotted()


def test_what_a_throw_promises_is_what_the_ground_then_holds(play):
    g, a, (x, y) = arena(play)
    a.hp = a.max_hp = 9999
    for e in range(6):
        for at in range(2, 6):
            for foe in range(2, 7):
                g.marks, g.sown, g.fumes, a.x, a.y = {}, [], [], x + foe, y
                g.player.x, g.player.y, g.phased = x + 1, y, False
                lie(g, (x + at, y), e)
                said = g.goes((x + at, y), e, (x + at, y))["gain"]
                g._burst((x + at, y))
                g._reap()
                assert said == (g.ahead() or [{}])[0].get((a.x, a.y), (0,))[0], (e, at, foe)


def test_the_warden_keeps_the_crystals_laid_in_its_rooms(play):
    g = play().game
    to = next(iter(g.lamps()), None) or next(t for t in g._gates.values() if not t.startswith(LAND))
    g._go(to)
    shards = g.system("structures").crystals
    assert len(shards) > 3 and not set(shards) & set(g.rigs)


# ---- what the game says happens, happens
def test_the_scarab_charm_makes_one_scarab(play):
    s = play()
    s.game.player._known_recipes = {"scarab_charm"}
    s.game.system("salvage").inventory(s.game).add({"paper": 4})
    s.reply({"do": "craft", "arg": 0})
    assert [a.allegiance for a in s.game.actors if a.name == "scarab"] == ["companion"]


def test_hunters_the_game_announces_are_there_a_turn_later(play):
    g = play().game
    houses, told = g.system("factions"), len(g.messages)
    houses.disturbance = {r["factionId"]: 4 for r in g.m["regions"] if r.get("factionId")}
    houses.on_floor_enter(g)
    said = any("dispatches hunters" in m or "hunts you in earnest" in m for m in g.messages[told:])
    g.wait()
    assert not said or any(getattr(a, "is_hunter", False) for a in g.actors)


def beside(g, who):
    return next((who.x + i, who.y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)
                if (i or j) and g.level.walkable(who.x + i, who.y + j) and g.actor_at(who.x + i, who.y + j) is None)


def test_the_key_the_page_offers_beside_a_keeper_gives_the_charge(play):
    s = play()
    g = s.game
    g.player.x, g.player.y = beside(g, g.system("dialogue").npcs[0])
    talk = next(o for o in s.state()["can"] if o[3] == "Talk to Keeper")
    told = len(g.messages)
    s.reply({"do": talk[1], "arg": talk[2]})
    e = g.errands[g.land]                          # what it asks of you is a real room: tests/test_errands.py
    assert any(g._title(e["note"]) in m for m in g.messages[told:])


def test_a_place_that_says_it_hardens_you_does(play):
    g = play().game
    p, places = g.player, g.system("loci")

    def blow():
        p.hp = p.max_hp
        g._wound(None, 6)
        return p.max_hp - p.hp
    before, told = blow(), len(g.messages)
    places.loci[p.x, p.y] = dict(type=None, room=0, note="", depleted=False)
    places.on_player_act(g)
    assert places.loci[p.x, p.y]["type"] is not None
    said = any("DEF" in m for m in g.messages[told:])
    assert not said or blow() < before


def test_standing_somewhere_takes_nothing_you_were_not_told_of(play):
    """The first game's rituals took two notes, a bench or a way of being, for wires that nothing in the browser game reads."""
    g = play().game
    know, eff, me = g.system("knowledge"), g.system("effects"), (g.player.x, g.player.y)
    know.known |= {"a", "b", "c"}
    eff.collected["umbrella"] = "a"
    g.system("sigils").slots[:] = [{"base": "Ward", "ability": "Ward", "durability": 3}]
    g.system("machines").fabricators.add(me)
    g.system("machines").terminals.add(me)
    g.system("loci").loci[me] = {"depleted": True}
    g.system("craft").on_player_act(g)
    assert {"a", "b", "c"} <= know.known and "umbrella" in eff.collected and me in g.system("machines").fabricators and me in g.system("machines").terminals


def test_no_sky_takes_your_life(play):
    g = play().game
    sky, had = g.system("weather"), g.player.hp
    for sky.weather in ("acrid haze", "cold snap", "ember drift", "static storm", "rising damp"):
        for sky._turn in range(1, 20):
            sky._affect_player(g)
    assert g.player.hp == had
