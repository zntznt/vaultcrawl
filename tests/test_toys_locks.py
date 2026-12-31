"""The sealed courts: every one that stands can be opened, by hand, in the game itself, and none of them can shut you in."""
import json
import os
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from tests.test_any_vault import VAULTS, made
from web.marks import FIRE
from web.relight import LAND
from web.serve import DIRS, Session
from web.toys import TOYS
from web.toys import locks as L

LOCKS = next(t for t in TOYS if t.name == "locks")
KEY = {d: k for k, d in DIRS.items()}


@pytest.fixture(autouse=True)
def nobody_sent(monkeypatch):
    """No house sends anybody after you here: these are about what you do in peace. tests/test_toys_hunters.py is about them."""
    monkeypatch.setattr(next(t for t in TOYS if t.name == "hunters"), "turn", lambda g: None)


def walk(s, to) -> bool:
    """Go there on foot, one real step after another, corners and stairs and all."""
    g = s.game
    while (me := (g.player.x, g.player.y)) != to:
        first, edge = {me: None}, [me]
        for c in edge:
            for d in DIRS.values():
                n = c[0] + d[0], c[1] + d[1]
                at = g.steps.get(n, n)
                if at not in first and n not in g._gates and g.level.walkable(*n):
                    first[at] = first[c] or (d, at)
                    edge.append(at)
        if to not in first:
            return False
        d, at = first[to]
        s.act("move", KEY[d])
        if (g.player.x, g.player.y) != at:
            return False
    return True


def play(s, c):
    """Open it by what the solver said, with the player's own verbs, and walk in."""
    g = s.game
    assert walk(s, c.xy(c.mat)), c.kind
    for t, did, what, d in c.plan:
        assert walk(s, c.xy(t)), (c.kind, c.plan, t)
        turn, way = g.turn, None if did in ("stand", "lift") else KEY[(d, 0) if d in (1, -1) else (0, d // L.W)]
        if did in ("turn", "push", "roll", "set", "take"):
            assert [o for o in LOCKS.can(g) if o[2] == way], (c.kind, did)
            s.act("move", way)
        elif did == "lift":
            s.act("act")
        elif did == "shove":
            s.act("shove", way)
        assert did == "stand" or g.turn == turn + 1, (c.kind, c.plan, did)
        if did != "stand" and c.lamps:                           # and step out of the light to see what it did
            s0 = c.lay
            lit = {q for a, b, _, _ in L.light(c, dict(s0.things), dict(s0.gems), s0.up, s0.done, ())[0] for q in L.between(a, b)}
            at = c.tile((g.player.x, g.player.y))
            ground = L.walk(c, dict(s0.things), s0.up, s0.done, at, True)
            clear = [q for q in sorted(c.floor) if ground >> q & 1 and q not in lit and q not in c.plates and q not in c.slabs]
            assert not clear or walk(s, c.xy(min(clear, key=lambda q: abs(q % L.W - at % L.W) + abs(q // L.W - at // L.W)))), (c.kind, c.plan, did)
    assert walk(s, c.xy(c.door - c.out)) and c.open, (c.kind, c.plan)
    assert walk(s, c.xy(c.door)) and walk(s, c.xy(c.vault[0]))
    assert c.over


def tour(s):
    """Every world this vault has, each once, with nobody awake in it."""
    g = s.game
    for rid in sorted(g.lands):
        g._go(LAND + rid)
        g.actors[:] = []
        g.holders.clear()
        g.system("sigils").slots.clear()                        # one of them blinks you about
        yield g, LOCKS.courts(g)


@pytest.mark.parametrize("name", VAULTS)
def test_every_court_that_stands_can_be_opened_by_hand(name, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    world, d = made(tmp_path, name)
    s = Session(str(world), str(d), "exploiter", False)
    s.game.relit = {"islands": 6, "big": 12}.get(name, 0)
    for n, (g, courts) in enumerate(tour(s)):
        assert len({c.kind for c in courts}) == len(courts)      # never the same thing twice in a place
        g._dim = lambda: None
        for c in courts:
            assert g._reach((g.player.x, g.player.y)).keys() >= {c.xy(c.mat)}
            assert L.MOVES[c.hard][0] <= c.best <= L.MOVES[c.hard][1]
            play(s, c)
            g.held, g.player.hp = None, g.player.max_hp
            json.dumps(s.state()["toys"])
        if n > 25:
            break


def test_nothing_you_do_shuts_you_in_and_the_cord_puts_it_all_back(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    world, d = made(tmp_path, "islands")
    s, rng = Session(str(world), str(d), "exploiter", False), random.Random(5)
    s.game.relit = 9
    for g, courts in tour(s):
        g._dim = lambda: None
        for c in courts:
            assert walk(s, c.xy(c.mat))
            for _ in range(60):
                was, turn = (c.lay, g.held, g.player.x, g.player.y), g.turn
                offers = [o for o in LOCKS.can(g) if o[1] == "move"]
                if offers and rng.random() < .6:       # whatever is offered does something, and costs a turn
                    s.act("move", rng.choice(offers)[2])
                    assert g.turn == turn + 1 and (c.lay, g.held, g.player.x, g.player.y) != was, c.kind
                else:
                    s.act(*rng.choice([("move", rng.choice("hjklyubn")), ("act",), ("shove", rng.choice("hjkl"))]))
                g.player.hp = g.player.max_hp
                at = c.tile((g.player.x, g.player.y))
                if at in (None, c.door, *c.vault):     # it went off somewhere else, or right through
                    break
                assert L.walk(c, dict(c.lay.things), c.lay.up, c.lay.done, at, True, True) >> c.mat & 1, (c.kind, c.lay)
            if c.over or not walk(s, c.xy(c.mat)):
                continue
            if LOCKS.corded(g) is c:
                s.act("act")
            assert c.lay.things == c.start.things and LOCKS.look(g, c).gems == c.start.gems, c.kind
            g.held = None


def test_a_door_does_not_shut_while_something_is_after_you(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    world, d = made(tmp_path, "islands")
    s = Session(str(world), str(d), "exploiter", False)
    for g, courts in tour(s):
        for c in courts:
            if c.kind == "weight":
                c.open = True                          # as if somebody stood on its plate a moment ago
                g.marks[c.xy(c.mat)] = [3, 1, 1 << FIRE, 0]
                LOCKS.turn(g)
                assert c.open
                g.marks.clear()
                g.player.x, g.player.y = c.xy(c.mat)
                LOCKS.turn(g)
                assert not c.open                      # and once it is quiet it does
                return
    pytest.skip("no court with a plate in this one")


def test_a_click_never_walks_you_to_and_fro_over_a_plate(tmp_path, monkeypatch):
    """Bars that are down for your own weight are no way through: they are up again when you get there."""
    monkeypatch.setenv("HOME", str(tmp_path))
    world, d = made(tmp_path, "no_links")
    s, tried = Session(str(world), str(d), "exploiter", False), 0
    s.game.relit = 5
    for g, courts in tour(s):
        g._dim = lambda: None
        for c in courts:
            for plate in sorted(c.plates) if c.slabs else ():
                for goal in sorted(c.floor - set(c.slabs)):
                    if c.over or not walk(s, c.xy(plate)):
                        break
                    tried += bool(g.level.yours)
                    for _ in range(60):
                        g.player.hp = g.player.max_hp
                        if s.do_goto(list(c.xy(goal)))["arrived"]:
                            break
                    else:
                        raise AssertionError((c.kind, plate, goal))
                    if c.lay.things != c.start.things:     # that click worked something: put it back
                        break
    assert tried > 2


def by_steps(c) -> bool:
    """The solver's answer walked one tile at a time, with the court settling after every single step, as it does in the game."""
    lay, me = L.seen(c, c.start, c.mat)["lay"], c.mat

    def go(to):
        nonlocal lay, me
        for _ in range(99):                            # a walk that paces to and fro is a failure too
            if me == to:
                return True
            free, yours = L.firm(c, dict(lay.things), lay.up, lay.done), L.yours(c, lay, me)
            first, edge = {me: None}, [me]
            for t in edge:
                for d in (*L.WAYS, L.W + 1, L.W - 1, 1 - L.W, -1 - L.W):
                    if t + d not in first and free >> t + d & 1 and (t == me or t + d not in yours):
                        first[t + d] = first[t] or t + d
                        edge.append(t + d)
            if to not in first:
                return False
            me = first[to]
            lay = L.seen(c, lay, me)["lay"]
        return False

    for at, did, what, d in c.plan:
        if not go(at):
            return False
        if did in ("lift", "shove"):
            lay = next(got for got, act in L.reach_for(c, lay, at) if act[:2] == (did, what))
        elif did != "stand":
            lay, me, _ = L.bump(c, lay, at, what, d)
        lay = L.seen(c, lay, me)["lay"]
        if did != "stand" and c.lamps:                 # and step out of the light to see what it did
            lit = {q for a, b, _, _ in L.light(c, dict(lay.things), dict(lay.gems), lay.up, lay.done, ())[0] for q in L.between(a, b)}
            ground = L.walk(c, dict(lay.things), lay.up, lay.done, me, True)
            clear = [q for q in sorted(c.floor) if ground >> q & 1 and q not in lit and q not in c.plates and q not in c.slabs]
            if clear and not go(min(clear, key=lambda q: max(abs(q % L.W - me % L.W), abs(q // L.W - me // L.W)))):
                return False
    return go(c.door - c.out) and L.seen(c, lay, me)["open"]


def test_a_thousand_of_them_and_every_one_has_an_answer(tries=1000):
    seen, rng = Counter(), random.Random(11)
    for i in range(tries):
        kind = sorted(L.KINDS)[i % len(L.KINDS)]
        hard = L.KINDS[kind][0]
        w, h = rng.choice(L.SIZE[hard])
        side = rng.choice(L.WAYS)
        c = L.court(rng, kind, w, h, side, rng.choice([d for d in L.WAYS if d != -side]))
        if c is None:
            continue
        seen[kind] += 1
        assert len(c.plan) == c.best and L.MOVES[hard][0] <= c.best <= L.MOVES[hard][1]
        assert by_steps(c), (kind, c.plan)
    assert len(seen) == len(L.KINDS), set(L.KINDS) - set(seen)


def test_the_same_courts_whatever_the_hash_seed(tmp_path):
    world, d = made(tmp_path, "islands")
    code = ("import json, sys; from web.serve import Session; from web.relight import LAND; from web.toys import TOYS\n"
            "k = next(t for t in TOYS if t.name == 'locks'); s = Session(sys.argv[1], sys.argv[2], 'exploiter', False); g = s.game; g.relit = 7\n"
            "for r in sorted(g.lands):\n    g._go(LAND + r); print(json.dumps([k.show(g, c.tiles) for c in k.courts(g)]), [(c.plan, c.good, c.picks, c.back) for c in k.courts(g)])")
    out = [subprocess.run([sys.executable, "-c", code, str(world), str(d)], capture_output=True, text=True, check=True, cwd=Path(__file__).parents[1],
                          env={**os.environ, "HOME": str(tmp_path), "PYTHONHASHSEED": n}).stdout for n in "17"]
    assert out[0] == out[1] and "things" in out[0]
