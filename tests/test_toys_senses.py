"""A keeper goes by what it perceives: one square it believes you are on, and how it comes to believe it."""
import re

import pytest

from tests.test_relight import arena, play  # noqa: F401
from web.marks import FIRE, add
from web.relight import CLOCK, STEAM, Relit, tag
from web.serve import DIRS
from web.toys import TOYS, brews
from web.toys.senses import LOOK, spot, wits


@pytest.fixture
def keeper(play, monkeypatch):  # noqa: F811
    """You at x + 1 of a free strip of 7 by 3, and one keeper of a kind `at` tiles along, awake. It neither strikes nor walks unless you say so."""
    def start(kind="golem", at=5, still=True):
        monkeypatch.setattr(Relit, "creature_look", lambda g, a: (kind, ""))
        g, a, (x, y) = arena(play)
        plants = {(x + i, y + j) for i in range(7) for j in (-1, 0, 1)}
        look = g.system("knowledge")._occludes
        monkeypatch.setattr(g.system("knowledge"), "_occludes", lambda g, i, j: ((i, j) not in plants or (i, j) in g.steam) and look(g, i, j))      # open ground: nothing grows in the way
        g._arm(a, 2)
        a.x, a.y, a.awake, a.guarded, a.hp, a.max_hp, a._home = x + at, y, True, True, 200, 200, (x + at, y)
        if still:
            for does, came in (("_lay", False), ("_walk", True), ("_call", False)):      # as if it had taken a step
                monkeypatch.setattr(Relit, does, lambda *_, came=came: came)
        g._look()
        g.wait()
        return g, a, (x, y)
    return start


def cloud(g):
    g.steam = {(g.player.x + i, g.player.y + j): 9 for i, j in [(0, 0), *CLOCK]}


def test_what_goes_by_its_eyes_loses_you_in_steam_and_strikes_where_it_last_had_you(keeper):
    g, a, (x, y) = keeper()
    assert g.knows(a) and wits(a)["how"] == "sight" and g.prey(a) == (x + 1, y)
    cloud(g)
    g.wait()
    assert not g.knows(a) and wits(a)["pin"] == (x + 1, y)
    cloud(g)
    g.try_move(-1, 1)
    assert g.prey(a) == wits(a)["pin"] == (x + 1, y) != (g.player.x, g.player.y)
    said = g.sense.says(g, a)
    assert said["mood"] == "looking" and said["pin"] == [x + 1, y] and "cannot see you" in said["now"]
    g.steam = {}
    g.wait()
    assert g.knows(a) and g.prey(a) == (g.player.x, g.player.y)


def test_its_attack_comes_down_on_the_pin_and_not_on_you(keeper, monkeypatch):
    g, a, (x, y) = keeper(at=4, still=False)
    a.x, a.wind, a.commit, a.open, g.marks, g.signed = x + 4, None, 0, 0, {}, {}
    monkeypatch.setattr(Relit, "_walk", lambda *_: True)
    wits(a).update(pin=(x + 2, y - 1), how="", since=0)
    monkeypatch.setattr(type(g.sense), "senses", lambda *_: "")
    for _ in range(3):
        cloud(g)
        g.wait()
        if a.wind:
            break
    assert a.goal == (x + 2, y - 1) and a.wind and wits(a)["pin"] == (x + 2, y - 1)
    a.wind, g.marks, g.signed = None, {}, {}
    g._spent(a)
    assert wits(a)["tried"] == (x + 2, y - 1)
    a.open = 0
    assert g.sense.leads(g, a) and not a.wind      # it does not strike there twice


def test_the_blind_hear_you_step_and_not_stand(keeper):
    g, a, (x, y) = keeper("echo")
    assert wits(a)["how"] == "" and not g.knows(a)      # you have stood still
    g.run = 0
    g.try_move(0, 1)
    assert g.knows(a) and wits(a)["how"] == "hear"
    g.wait()
    assert not g.knows(a) and wits(a)["pin"] == (x + 1, y + 1)
    a.x, g.run = g.player.x + 7, 0
    if g.level.walkable(a.x, a.y):
        g.try_move(0, -1)
        assert not g.knows(a)                      # one step carries five squares


def test_a_run_is_heard_further_than_a_step(keeper):
    g, a, _ = keeper("echo")
    from web.toys.senses import ears
    assert [ears(a, n) for n in (1, 2, 3, 4)] == [5, 6, 7, 8] and ears(a, 4, 2) == 4
    a.kind = "hound"
    assert ears(a, 4) == 0 and ears(a, 8) == 4


def test_a_louder_noise_puts_the_pin_elsewhere(keeper):
    g, a, (x, y) = keeper("echo")
    g.try_move(0, 1)
    assert g.knows(a)
    g.emit("noise", pos=(x + 6, y + 1), volume=8)
    g.try_move(0, -1)
    assert wits(a)["pin"] == (x + 6, y + 1) and "heard something" in g.sense.says(g, a)["now"]


def test_who_sees_you_does_not_go_for_a_noise(keeper):
    g, a, (x, y) = keeper()
    g.emit("noise", pos=(x + 6, y), volume=15)
    g.wait()
    assert g.knows(a)


def test_life_is_felt_through_steam_and_not_from_far(keeper):
    g, a, (x, y) = keeper("revenant")
    cloud(g)
    g.wait()
    assert g.knows(a) and wits(a)["how"] == "life"


def test_a_nose_follows_the_trail_and_wet_ground_holds_none(keeper):
    g, a, (x, y) = keeper("hound", at=6)
    scent, me = g.system("senses").scent, id(g.player)
    wits(a).update(pin=(x + 6, y), how="")
    scent.clear()
    scent.update({(x + 5, y): [4, me], (x + 5, y + 1): [6, me]})
    assert g.sense.trail(g, a) == (x + 5, y + 1)
    scent[x + 5, y + 1] = [1, me]
    scent[x + 5, y] = [1, me]
    assert g.sense.trail(g, a) is None             # as old as the nose is good, and no older
    scent[x + 5, y] = [6, me]
    g.masked = g.turn + 5
    assert g.sense.trail(g, a) is None
    g.masked = 0
    wet = type(g).wet
    type(g).wet = lambda self: {(x + 5, y)}
    try:
        assert g.sense.trail(g, a) is None
    finally:
        type(g).wet = wet


def test_one_without_a_home_sleeps_where_it_gives_up(keeper):
    g, a, (x, y) = keeper("golem")
    a._home = None
    a.wits.update(pin=spot(a), how="", lost=True)
    cloud(g)
    g.wait()
    assert not a.awake and spot(a) == (x + 5, y)


@pytest.mark.parametrize("kind", ["golem", "beast"])
def test_the_eyes_it_is_said_to_have_see_as_far_as_that(keeper, kind):
    """A nose is not all a beast goes by, and its card says so."""
    g, a, (x, y) = keeper(kind, at=4)
    says = g.sense.says(g, a)["goes"]
    n = int(re.search(r"Sees (\d+)", says)[1])
    assert n >= 4
    a.x = g.player.x + min(n, 5)
    g._look()
    assert g.sense.senses(g, a) in ("sight", "touch"), says


def test_it_looks_round_and_goes_home_and_to_sleep(keeper, monkeypatch):
    g, a, (x, y) = keeper()
    monkeypatch.setattr(type(g.sense), "senses", lambda *_: "")
    wits(a).update(pin=spot(a), how="")
    a._home = x, y
    for left in range(LOOK, 0, -1):
        g.wait()
        assert not wits(a)["lost"] and g.sense.says(g, a)["left"] == left and f"for {left} more" in g.sense.says(g, a)["now"]
    g.wait()
    assert wits(a)["lost"] and g.sense.says(g, a)["mood"] == "lost"
    a._home = spot(a)
    g.wait()
    assert not a.awake and a.hp == a.max_hp


def test_a_noise_wakes_it_looking_and_you_beside_it_wake_it_knowing(keeper):
    g, a, (x, y) = keeper(at=6)
    g.player.x, a.awake = x, False
    g.emit("noise", pos=(x + 5, y), volume=8)
    g._look()
    g.wait()
    assert a.awake and not g.knows(a) and wits(a)["pin"] == (x + 5, y)
    g, a, (x, y) = keeper(at=3)
    a.awake = False
    g._look()
    g.wait()
    assert a.awake and g.knows(a)


def test_struck_from_afar_it_only_knows_that_something_was_there(keeper):
    g, a, _ = keeper()
    a.awake = False
    g._rouse(a)
    assert a.awake and wits(a)["pin"] == spot(a)


def test_a_door_is_only_followed_by_who_knows_where_you_are(keeper):
    g, a, (x, y) = keeper(at=3)
    g.holders[a.source] = a
    assert [o for _, o in g._after()] == [a]
    wits(a).update(pin=(x, y))
    assert g._after() == []


def test_steam_hides_what_is_behind_it_from_you_as_well(keeper):
    g, a, (x, y) = keeper(at=5)
    assert spot(a) in g._eyes
    g.steam = {(x + 3, y + j): STEAM for j in (-1, 0, 1)}
    g._look()
    assert spot(a) not in g._eyes and (x + 3, y) not in g._eyes and (x + 2, y) in g._eyes


def test_a_knock_is_a_noise(keeper):
    g, a, (x, y) = keeper(at=6)
    from web.toys.life import Turn
    field = g.system("senses").sounds
    field.clear()
    w = Turn.__new__(Turn)
    w.g, w.s = g, dict(folk=[])
    try:
        w.startle((x + 5, y), 3)
    except AttributeError:
        pass
    assert any((s[0], s[1], s[2]) == (x + 5, y, 6) for s in field)


# ---------------------------------------------------------------- what is made for it
def make(g):
    g.relit = 9
    g.system("salvage").inventory(g).add({"scrap": 9})
    return next(t for t in TOYS if t.name == "brews")


def test_the_three_that_wait_for_it_do_what_they_say(keeper):
    g, a, (x, y) = keeper("echo", at=6)
    B, foes = make(g), {(a.x, a.y): a}
    w = B._lure_at(g, (x + 3, y + 1), (x + 1, y), foes, None)
    assert w["who"] == [a]
    assert [o for o in B.options(g) if o[0] == "lure"] and B.strike(g) is not None and all(o[5] == [tag(a)] for o in B.show(g, set())["ways"] if o[0] == "lure")
    B.do(g, ["lure", x + 3, y + 1])
    assert wits(a)["pin"] == (x + 3, y + 1)
    a._home, g.player.x = (x, y), x + 3
    B.do(g, ["dust", a.x, a.y])
    assert g.sense.says(g, a)["mood"] == "lost" and g.loses(a, g.prey(a))
    g.try_move(0, 1)
    assert not g.knows(a)


def test_a_mask_wipes_the_trail_and_leaves_none(keeper):
    g, a, (x, y) = keeper("hound", at=6)
    g.try_move(0, 1)
    scent = g.system("senses").scent
    assert any(s[1] == id(g.player) for s in scent.values())
    make(g).do(g, ["mask", g.player.x, g.player.y])
    g.try_move(0, -1)
    g.try_move(0, 1)
    assert g.sense.trail(g, a) is None and g.sense.show(g, set())["masked"] > 0


# ---------------------------------------------------------------- what the page is told
def test_a_noise_is_told_before_it_is_made(keeper):
    g, a, (x, y) = keeper(at=6)
    a.awake = False
    g.player.x = x
    g._look()
    wakes, comes = g.sense.heard(g, (x + 5, y), 8)
    assert wakes == [a] and not comes
    assert g.sense.heard(g, (x + 1, y), 4) == ([], [])


def test_the_page_can_draw_who_hears(play):  # noqa: F811
    """Whoever is named with an act that makes a noise is sent along with it, and nobody who is not there."""
    s, heard = play(), 0
    g = s.game
    for a in sorted(g.holders.values(), key=lambda a: (a.x, a.y)):
        for c in g._reach((a.x, a.y)):
            if 2 <= max(map(abs, g.off(c, (a.x, a.y)))) <= 4 and g.actor_at(*c) is None and g.level.walkable(*c):
                g.player.x, g.player.y = c
                g._look()
                out = s.state()
                here = {o["id"] for o in out["actors"]}
                for k, (_, _, n, who) in out["noise"].items():
                    assert n > 0 and set(who) <= here
                    said = [o[3] for o in out["can"] if f"{o[1]} {o[2]}" == k] + [o[1] for v, l in (("shove", out["shoves"]), ("toss", out["throws"]), ("build", out["builds"])) for o in l if f"{v} {o[0]}" == k]
                    assert all(bool(who) == ("It wakes" in t or "goes there to look" in t) for t in said), (who, said)
                    heard += bool(who)
                break
    assert heard


def test_the_pins_are_sent_also_of_those_you_cannot_see(keeper):
    g, a, (x, y) = keeper()
    wits(a).update(pin=(x + 2, y), how="noise", since=0)
    g._eyes = set()
    assert g.sense.show(g, {(x + 2, y)})["pins"] == [[tag(a), x + 2, y, 0]] and g.sense.show(g, set())["pins"] == []


def test_the_same_moves_give_the_same_world(play):  # noqa: F811
    def run():
        s = play()
        g, out = s.game, []
        for k in "lljjllkkhhjjll" * 3:
            g.try_move(*DIRS[k])
            out.append([(a.x, a.y, getattr(a, "awake", None), str(a.__dict__.get("wits"))) for a in g.actors])
        return out
    assert run() == run()


def test_there_is_always_a_way_out_wherever_it_thinks_you_are(keeper):
    import random
    for kind in ("golem", "echo", "hound", "revenant"):
        g, a, (x, y) = keeper(kind, at=3, still=False)
        rng = random.Random(kind)
        for n in range(90):
            g.player.hp = 999
            a.hp = 200
            if n % 9 == 4:
                cloud(g)
            if n % 11 == 5:
                g.emit("noise", pos=(x + rng.randrange(7), y), volume=8)
            ways = [d for d in DIRS.values() if g.haven((g.player.x + d[0], g.player.y + d[1]))]
            stay = g.haven((g.player.x, g.player.y)) and rng.random() < .3
            g.try_move(*rng.choice(ways)) if ways and not stay else g.wait()
            assert g.fair() or g.knotted(), (kind, n)
