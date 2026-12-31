"""Whoever lives here: they are never in the way, never do harm, and whatever is offered about them is what happens."""
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from web.marks import ACID, FIRE, LIGHT, add
from web.relight import LAND
from web.toys import TOYS
from web.serve import Session
from web.toys import life

ROOT = Path(__file__).resolve().parent.parent
LIFE = next(t for t in TOYS if t.name == "life")


@pytest.fixture
def start(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))

    def go(land=None, name="world_mega"):
        s = Session(str(shutil.copy(ROOT / "examples" / f"{name}.json", tmp_path)), None, "exploiter", False)
        g = s.game
        if land != life.HALL:
            g._go(LAND + (land or g.m["first"][0]))
        return s
    return go


@pytest.fixture(autouse=True)
def nobody_sent(monkeypatch):
    """No house sends anybody after you here: these are about what you do in peace. tests/test_toys_hunters.py is about them."""
    monkeypatch.setattr(next(t for t in TOYS if t.name == "hunters"), "turn", lambda g: None)


def alone(g, k=None, at=1, **more):
    """Nobody about but one of this kind, so many tiles away from you, on open ground."""
    s = LIFE.at(g)
    g.actors.clear()
    s["folk"].clear()
    s["drops"].clear()
    s["due"] = 1 << 20
    w = life.Turn(g, s).begin()
    g.player.x, g.player.y = max(sorted(s["floor"] - s["dark"] - set(g._gates) - set(g.steps)), key=lambda c: sum(n in s["floor"] and n not in g.steps for n in w.about(c, 4)))
    s["me"] = s["was"] = g.player.x, g.player.y
    g.marks.clear()
    for lying in (g.system("structures").crystals, g.system("flora").plants, g.system("decay").corpses, g.level.bodies):
        lying.clear()
    w = life.Turn(g, s).begin()
    return k and life.add(s, k, next(c for c in sorted(w.mine()) if w.gap(c, w.me) == at and w.free(c)), **more)


def offers(g):
    return {o[3]: o for o in LIFE.can(g)}


def test_everybody_keeps_out_of_the_way(start, monkeypatch):
    """Over a few worlds: only on free ground, never on marks or thresholds, no offers in a fight, never a scratch from them, and every offer spends the turn."""
    rng, held = random.Random(5), 0

    def harmless(name):
        def go(g, *a, do=getattr(LIFE, name)):
            hp, at = g.player.hp, (g.player.x, g.player.y)
            out = do(g, *a)
            assert g.player.hp >= hp, name
            assert (g.player.x, g.player.y) == at
            return out
        return go
    for name in ("turn", "entered"):
        monkeypatch.setattr(LIFE, name, harmless(name))
    for land in sorted(start().game.lands)[:4]:
        s = start(land)
        g = s.game
        for _ in range(120):
            mine = [o for o in LIFE.can(g)] if g.alive else []
            t, toy = g.turn, LIFE.at(g)
            if mine and rng.random() < .7:
                o = rng.choice(mine)
                s.act(o[1], o[2])
                assert g.turn > t, o
                held += 1
            else:
                s.act(rng.choice(("explore", "wait", "explore")))
            if not g.alive:
                break
            json.dumps(s.state()["toys"])
            if g.level.__dict__["toys"]["life"] is toy and not toy["hid"]:
                for f in toy["folk"]:
                    assert f["pose"] == "perch" or f["at"] in toy["floor"] and f["at"] not in g._gates and f["at"] not in g.steps, f
            shown = LIFE.show(g, set(toy["floor"]))
            assert not g.marks or shown["hid"] and not LIFE.can(g)
    assert held > 5


def test_what_is_offered_is_what_happens(start):
    g = start().game
    bag = g.system("salvage").inventory(g)
    bag.add({"scrap": 9})

    f = alone(g, "hermit", e=ACID)                           # a crystal, for matter
    o, had = next(o for w, o in offers(g).items() if "for its shell" in w), bag.total()
    assert LIFE.act(g) and g.held == ACID and bag.total() == had - 1 and f["e"] is None and o[1] == "act"

    alone(g, "tent", e=LIGHT)                                # sell it
    assert any("Sell the tent your crystal of acid for 2 matter" in w for w in offers(g))
    had = bag.total()
    assert LIFE.act(g) and g.held is None and bag.total() == had + 2

    f = alone(g, "hen")                                      # fed, she lays
    assert any(w.startswith("Feed the hen 2 matter") for w in offers(g)) and LIFE.act(g)
    for _ in range(2):
        g.pass_turn()
    assert FIRE in g.level.bodies.values()

    f = alone(g, "heron", at=2)                              # as many turns as it said, and as much life
    g.player.hp = 5
    g.pass_turn()
    words = next(w for w in offers(g) if "heron" in w)
    for _ in range(int(words.split(": ")[1].split()[0])):
        assert g.player.hp < 9
        g.pass_turn()
    assert g.player.hp >= 9, words

    f = alone(g, "hare")                                     # it was there all along
    f["den"], f["pose"] = f["at"], "sit"
    way = next(o for w, o in offers(g).items() if "under it" in w)
    had = bag.total(), g.sparks
    from web.serve import DIRS
    assert g.try_move(*DIRS[way[2]]) is not False and (bag.total(), g.sparks) != had and f["at"] != (g.player.x, g.player.y)


def test_a_chain_by_itself(start):
    """A body, a silverfish, a rat: what was in the one ends up in the nest of the other."""
    g = start().game
    f = alone(g, "silverfish", at=4)
    s = LIFE.at(g)
    w = life.Turn(g, s).begin()
    c = next(c for c in sorted(w.mine()) if w.gap(c, w.me) == 5 and w.field(c).get(f["at"], 99) <= 4 and w.bare(c))
    g.system("decay").corpses[c] = 40
    g.level.bodies[c] = ACID
    s["lone"] = -99                                # where you cannot see it, it would be sent past you as somebody new
    for _ in range(12):
        g.pass_turn()
    assert c not in g.system("decay").corpses and g.system("structures").crystals.get(c) == 0 and g.level.bodies[c] == ACID
    s["folk"].clear()
    r = life.add(s, "rat", next(n for n in w.about(c, 2) if w.free(n)), far=s["me"])
    for _ in range(4):
        g.pass_turn()
    assert r.get("e") == ACID or c not in g.level.bodies


def test_somebody_gets_what_they_want_and_stays(start):
    s = start()
    g = s.game
    f = alone(g, "cook", want=["crystal", LIGHT])
    assert not offers(g)                                     # nothing to give: nothing offered
    g.held = LIGHT
    assert any(w == "Give the cook your crystal of light" for w in offers(g)) and LIFE.act(g)
    toy = LIFE.at(g)
    assert g.held is None and f["pose"] == "glad" and toy["camps"] and toy["camps"][0]["at"] in g._town_tiles
    assert [x for x in LIFE.show(g, toy["floor"])["camps"]] and g.life_met == [["cook", g.land]]
    g._go(LAND + life.HALL)                                         # and is there when you are home
    assert "cook" in LIFE.show(g, set())["cast"]             # the page has to have drawn them before they turn up
    LIFE.entered(g, (g.player.x, g.player.y))
    assert any(x["k"] == "cook" and x["pose"] == "glad" for x in LIFE.at(g)["folk"])


def test_every_want_can_be_met(start):
    s = start()
    g = s.game
    f = alone(g, "post", want=["matter", life.THRICE + 3])      # you start with a little
    assert not offers(g)
    g.system("salvage").inventory(g).add({"scrap": life.THRICE})
    g.sparks, g.player.hp = 0, 5
    g.fx.clear()
    assert LIFE.act(g) and f["pose"] == "glad" and g.system("salvage").inventory(g).total() < life.THRICE + 3
    # with no fighter left every room lights up in the same turn and pays too, so count only what was handed over
    assert [(e["what"], e["n"]) for e in g.fx if e["t"] == "gave"] == [("spark", 1), ("life", 6)]

    f = alone(g, "moon", want=["word", 0])
    here, note = (g.player.x, g.player.y), next(n for n in g.level.room_of if n in g.lit)
    g.player.x, g.player.y = sorted(g._room(note) & LIFE.at(g)["floor"])[0]
    said = next(w for w in offers(g) if w.startswith("Take a word"))
    assert LIFE.act(g) and LIFE.at(g)["word"] in said
    g.player.x, g.player.y = here
    assert any(w.startswith("Say the word") for w in offers(g)) and LIFE.act(g) and f["pose"] == "glad" and not LIFE.at(g).get("word")

    f = alone(g, "horn", want=["walk", min(g.ways)])
    assert LIFE.act(g) and f["pose"] == "walk"
    for _ in range(120):
        g.actors.clear()
        if f["pose"] == "glad":
            break
        g.try_move(*g.route(min(g.ways)))
    assert f["pose"] == "glad"


def test_the_hours_are_told_of_and_wait_for_a_fight(start):
    seen = set()
    for land in sorted(start().game.lands):
        s = start(land)
        g = s.game
        kind = life.SKY[g.country()]
        if kind in seen:
            continue
        seen.add(kind)
        alone(g)
        toy = LIFE.at(g)
        toy["n"], toy["due"] = 0, life.SIGNS + 1
        g.fx.clear()
        g.pass_turn()
        assert toy["sky"] == kind and not toy["on"] and any(f["t"] == "hour" and f["n"] == life.SIGNS for f in g.fx)
        add(g.marks, (g.player.x + 1, g.player.y), 2, 1, 1)  # a fight: it holds its breath
        at = toy["n"]
        LIFE.turn(g)
        assert toy["n"] == at and not toy["on"]
        g.marks.clear()
        hp = g.player.hp
        for _ in range(life.SIGNS + life.LASTS + 6):
            g.system("weather").weather = "still air"        # that one does bite
            g.pass_turn()
            seen.add(toy["on"])
        assert g.player.hp >= hp and not toy["on"], kind
    assert len(seen - {""}) > 3


def test_the_same_whatever_the_hash_seed(tmp_path):
    run = """
import json, random, sys
from web.serve import Session
s = Session(sys.argv[1], None, 'exploiter', False); g = s.game; g._go('land:' + g.m['first'][0]); rng = random.Random(2); out = []
for _ in range(90):
    o = [c for c in s.state()['can']]; c = rng.choice(o) if o and rng.random() < .5 else ['', 'explore', None]
    s.act(c[1], c[2]); out.append(s.state()['toys'].get('life'))
print(json.dumps(out))
"""
    world = str(shutil.copy(ROOT / "examples" / "world_mega.json", tmp_path))
    said = [subprocess.run([sys.executable, "-c", run, world], cwd=ROOT, env={**os.environ, "HOME": str(tmp_path), "PYTHONHASHSEED": n}, capture_output=True, text=True, check=True).stdout for n in ("1", "77")]
    assert said[0] == said[1] and '"folk"' in said[0]


def open_ground(g):
    """A tile with clear floor all round it, in sight and out of everybody's way."""
    floor = LIFE.at(g)["floor"] - {c for n in g.holders for c in g._room(n)}
    return next(c for c in sorted(floor) if all((c[0] + i, c[1] + j) in floor and g.actor_at(c[0] + i, c[1] + j) is None for i in range(-3, 4) for j in range(-3, 4)))


@pytest.mark.parametrize("k,steps", [("rat", 2), ("hermit", 1)])
def test_they_run_from_a_mark_as_far_as_their_legs_go(start, k, steps):
    g = start(name="world").game
    c = open_ground(g)
    g.actors[:] = []
    f = alone(g, k)
    f["at"] = f["home"] = c
    g.player.x, g.player.y = c[0] + 3, c[1]
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            add(g.marks, (c[0] + i, c[1] + j), 0, 5, 3)
    LIFE.turn(g)
    assert max(abs(f["at"][0] - c[0]), abs(f["at"][1] - c[1])) == steps and (f["at"] in g.marks) == (steps == 1)
    LIFE.turn(g)
    assert f["at"] not in g.marks and LIFE.show(g, LIFE.at(g)["floor"])["folk"]


def test_what_goes_off_under_them_hurts_them_and_what_they_carried_stays(start):
    g = start(name="world").game
    c = open_ground(g)
    g.actors[:] = []
    f = alone(g, "rat", e=2)
    f["at"] = c
    g._eyes, g.went, g.fx = {c}, {}, []
    LIFE.blown(g, {c: (0, 1, 0, False)})
    assert LIFE.at(g)["folk"] == [f]               # a mark with no harm in it
    LIFE.blown(g, {c: (5, 1, 0, False)})
    assert not LIFE.at(g)["folk"] and g.loads[c] == 2 and g.fx[-1]["what"] == "caught"


@pytest.mark.parametrize("yours", [True, False])
def test_somebody_falls_at_the_second_wound_and_the_house_remembers_whose_it_was(start, yours):
    g = start(name="world").game
    c, house = open_ground(g), g.lands[g.land]["factionId"]
    by = next(a for a in g.actors if a.allegiance == "monster")
    f = alone(g, "cook", want=["matter", 3])
    f["at"], g.went = c, {} if yours else {c: by}
    was = g.__dict__.get("hunt", {}).get("hurts", {}).get(house, 0)
    LIFE.blown(g, {c: (5, 1, 0, False)})
    assert LIFE.at(g)["folk"] == [f] and f["hurt"]
    LIFE.blown(g, {c: (5, 1, 0, False)})
    assert not LIFE.at(g)["folk"] and g.__dict__.get("hunt", {}).get("hurts", {}).get(house, 0) == was + yours


def test_the_keeper_of_a_world_feels_it_too_and_gets_off_a_mark(start):
    g = start(name="world").game
    a = next(a for a in g.actors if a.allegiance == "npc")
    c, hp = open_ground(g), a.hp
    g.actors[:] = [a]
    g.holders.clear()
    a.x, a.y = c
    g.player.x, g.player.y = c[0] + 3, c[1]
    add(g.marks, c, 0, 5, 1)
    g.shown = g.ahead()
    g.wait()
    assert a.hp == hp - 5
    a.x, a.y = c
    add(g.marks, c, 0, 5, 3)
    g.wait()
    assert (a.x, a.y) != c and (a.x, a.y) not in g.marks
