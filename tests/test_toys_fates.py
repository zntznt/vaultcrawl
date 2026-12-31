"""Hurt alike, one fate: who is joined, what they lose together, what it does with everything else, and that the page says so."""
import random
from types import SimpleNamespace

import pytest

from tests.test_relight import add, arena, lie, play  # noqa: F401
from web.relight import BODY
from web.marks import CHARGE, FIRE
from web.relight import Relit
from web.serve import DIRS, tag
from web.toys.fates import Fates, after


def toy():
    from web.toys import TOYS
    return next(t for t in TOYS if isinstance(t, Fates))


@pytest.fixture
def two(play, monkeypatch):  # noqa: F811
    """You at x + 1, `a` beside you at x + 2, and `b` at x + 5. Both awake and open, nobody does anything by itself."""
    kinds, look = {}, Relit.creature_look
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: (kinds.get(id(a)) or look(g, a)[0], ""))

    def start(a_hp=24, b_hp=20, first="beast", second="beast"):      # both had 40
        g, a, (x, y) = arena(play)
        b = type(a)(x=x + 5, y=y, glyph="w", name="Other of them", hp=1, max_hp=1, atk=1, source=a.source)
        kinds.update({id(a): first, id(b): second})
        for o, hp in ((a, a_hp), (b, b_hp)):
            g._arm(o, 2)
            o.awake, o.hp, o.max_hp, o.open, o.guarded, o.called, o.temper = True, hp, 40, 99, True, o, ""
        a.name, a.x, a.y = "Friend of them", x + 2, y
        g.actors.append(b)
        g.holders.clear()
        g.rigs.clear()
        g.fx = []
        return SimpleNamespace(g=g, a=a, b=b, x=x, y=y, t=toy(), life=lambda: (a.hp, b.hp))
    return start


# ---- the rule
def test_a_wound_that_leaves_two_alike_joins_them_and_a_mend_parts_them(two):
    p = two(28, 20)
    p.g._blow(p.a)
    assert p.life() == (24, 20)
    p.g._blow(p.a)
    assert p.life() == (20, 20)                    # joined by this one, not hurt by it
    p.g._blow(p.a)
    assert p.life() == (16, 16)
    p.g._ping(p.b, 3)
    assert p.life() == (13, 13)
    p.b.hp += 2
    p.g._blow(p.a)
    assert p.life() == (9, 15)


def test_it_is_what_they_have_lost_and_not_what_they_have_left(two):
    p = two(36, 40)
    p.b.max_hp = p.b.hp = 12
    p.g._ping(p.b, 4)
    p.g._ping(p.a, 6)
    assert p.life() == (30, 2)
    p.a.hp = 30
    p.b.hp, p.b.max_hp = 6, 16                     # both have lost 10. The small one has no more to give than it has
    p.g._ping(p.b, 9)
    assert p.a.hp == 24 and p.b not in p.g.actors


def test_two_that_nobody_has_touched_are_not_joined(two):
    p = two(40, 40)
    p.g._blow(p.a)
    assert p.life() == (36, 40)
    p.g._blow(p.b)
    p.g._blow(p.b)
    assert p.life() == (32, 32)


def test_it_sleeps_apart(two):
    p = two(20, 20)
    p.b.awake = False
    p.g._blow(p.a)
    assert p.life() == (16, 20)


def test_both_fall_and_each_leaves_what_it_leaves(two):
    p = two(4, 4)
    p.g._blow(p.a)
    assert not p.g.actors and {(p.x + 2, p.y), (p.x + 5, p.y)} <= p.g.loads.keys() and p.g.kills >= 2


def test_what_you_feel_it_loses_and_never_the_other_way(two):
    p = two(24, 9)
    g = p.g
    g.player.hp, g.player.max_hp = 24, 40
    g._blow(p.a)
    assert g.player.hp == 24 and p.a.hp == 20
    p.a.hp = 24
    add(g.marks, (g.player.x, g.player.y), FIRE, 5, 1)
    assert g.ahead()[0][g.player.x, g.player.y][0] == 5
    assert p.t.show(g, {(p.a.x, p.a.y)})["on"] == [[16, [tag(p.a)], True, [5], False]]
    g.wait()
    assert g.player.hp == 19 and p.life() == (19, 9)
    p.b.hp = 19
    BODY.of(g)["on"].clear()                       # nothing to pay for standing still
    add(g.marks, (g.player.x, g.player.y), FIRE, 5, 1)
    g.wait()                                       # three alike: nobody pays twice
    assert g.player.hp == 14 and p.life() == (14, 14)


# ---- what it does with the rest. None of this is written anywhere in web/toys/fates.py
def test_one_blast_under_both_counts_for_both(two):
    p = two(30, 30)
    add(p.g.marks, (p.a.x, p.a.y), FIRE, 4, 1)
    add(p.g.marks, (p.b.x, p.b.y), FIRE, 7, 1)
    ids = sorted([tag(p.a), tag(p.b)])
    said = p.t.show(p.g, {(p.a.x, p.a.y), (p.b.x, p.b.y)})["on"]
    assert [(s[0], sorted(s[1]), *s[2:]) for s in said] == [(10, ids, False, [11, 11], True)]
    p.g.wait()
    assert p.life() == (19, 19)


def test_shut_wings_and_a_shut_book_do_not_help(two):
    for kind in ("wisp", "scribe"):
        p = two(20, 20, "beast", kind)
        p.b.flap, p.b.open = 0, 0
        assert p.g.takes(p.b, 4, "blow") == 0
        p.g._blow(p.a)
        assert p.life() == (16, 16)
        assert not any(getattr(p.b, "inside", ()) or ())      # and nothing has gone in


def test_an_echo_that_steps_out_of_everything_is_hit_through_its_twin(two):
    p = two(20, 20, "beast", "echo")
    p.b.open = 0
    p.g._blow(p.a)
    assert p.b.hp == 16


def test_a_revenant_falls_with_it_and_gets_up_alone(two):
    p = two(4, 4, "beast", "revenant")
    p.g._blow(p.a)
    assert p.a not in p.g.actors and p.b in p.g.actors and p.b.down


def test_a_revenant_that_lies_there_is_a_bomb_for_whoever_has_its_life(two):
    p = two(40, 4, "beast", "revenant")
    p.g._blow(p.b)
    p.g.wait()
    p.a.max_hp, lies = 60, p.b.hp
    p.a.hp = 60 - (p.b.max_hp - lies)
    was = p.a.hp
    add(p.g.marks, (p.b.x, p.b.y), CHARGE, 1, 1)
    p.g.wait()
    assert p.b.broken and p.a.hp == was - lies > 0


def test_a_run_into_the_other_counts_twice_once_they_are_alike(two):
    p = two(24, 20)
    p.b.x = p.x + 4
    p.g.run, p.g.heading, might = 3, (1, 0), p.g.might()
    p.g.try_move(1, 0)
    assert p.life() == (20 - 2 * might,) * 2       # the blow made them alike, and then they met


def test_two_that_are_shoved_into_each_other(two):
    p = two(20, 20)
    p.b.x, might = p.x + 3, p.g.might()
    words = p.t.tells(p.g, [(p.a, might), (p.b, might)])
    assert "each loses the other's as well" in words
    p.g.shove(1, 0)
    assert p.life() == (20 - 2 * might,) * 2


def test_a_body_that_goes_off_under_one(two):
    p = two(30, 30)
    lie(p.g, (p.x + 4, p.y), FIRE)
    p.g._burst((p.x + 4, p.y), (p.b.x, p.b.y))
    p.g.wait()
    p.g.player.x -= 1
    p.g.wait()
    assert p.a.hp == p.b.hp < 30


def test_yours_is_joined_like_any_other(two):
    p = two(20, 20)
    p.a.allegiance, p.a.sends, p.a.life, p.g.ally = "companion", 3, 20, p.a
    p.g._ping(p.a, 5)
    assert p.life() == (15, 15)                    # they strike yours, and feel it
    p.g._ping(p.b, 5)
    assert p.life() == (10, 10)


def test_scrap_makes_the_odd_two(two):
    p = two(22, 20)
    p.b.x = p.x + 4
    p.g._ping(p.a, 2)
    p.g._ping(p.a, 2)
    assert p.life() == (18, 18)


# ---- what the page says
def test_the_words_say_what_happens(two):
    p = two(24, 20)
    say = lambda a, n: p.t.tells(p.g, [(a, n)])
    assert say(p.a, 4) == ", then as hurt as Other" and say(p.a, 3) == ""
    p.a.hp = 20
    assert say(p.a, 4) == ", and Other loses 4" and say(p.a, 20) == ", and Other goes with it"
    p.g.player.max_hp, p.g.player.hp, p.a.hp = 30, 4, 18
    assert say(p.a, 4) == ", then as hurt as you"


@pytest.mark.parametrize("name", ["world", "world_v2"])
def test_whole_runs_do_what_was_said(play, monkeypatch, name):  # noqa: F811
    """Two at a time, hit now one and now the other: every blow leaves them with the life the page gave, there is a way out, and the same moves end the same."""
    said, blow = [0, 0], Relit._blow

    def held(g, foe):
        want = {id(a): a.max_hp - n for a, n in after(g, [(foe, g.takes(foe, g.might(), "blow"))])}
        plain, ground = not g.runs(foe) and foe.awake, {id(a): a.hp for a in g.actors}
        blow(g, foe)
        if plain and all(id(a) in ground for a in g.actors) and not any(a.is_boss for a in g.actors):
            for a in g.actors:
                if id(a) in want and want[id(a)] > 0:
                    assert a.hp == want[id(a)]
                    said[0] += a is not foe and a.hp < ground[id(a)]
            said[1] += 1
    monkeypatch.setattr(Relit, "_blow", held)

    def run(seed):
        s, rng = play(name), random.Random(seed)
        for _ in range(350):
            g = s.game
            if not g.alive or g.won:
                break
            foes = [a for a in g.actors if a.allegiance == "monster" and not a.is_boss]
            if len(up := [a for a in foes if a.awake]) == 1:
                for a in sorted(foes, key=lambda a: abs(a.x - up[0].x) + abs(a.y - up[0].y))[1:2]:
                    g._rouse(a)
            st = s.state()
            g.player.hp = g.player.max_hp - rng.randrange(8)
            ok = [o[1:3] for o in st["can"] if o[1] in ("move", "shove", "toss", "use")]
            if st["marks"] and st["safe"]:
                ok = [["move", k] for k, (i, j) in DIRS.items() if [g.player.x + i, g.player.y + j] in st["safe"]]
            s.act(*(rng.choice(ok) if ok and (rng.random() < .8 or not g.haven((g.player.x, g.player.y))) else ["explore" if not st["marks"] else "wait", None]))
            assert g.fair() or g.knotted()
            assert all(a.hp > 0 or getattr(a, "down", 0) or getattr(a, "broken", 0) for a in g.actors)
        return s.game.turn, s.game.relit, s.game.player.x, [a.hp for a in s.game.actors]
    for seed in range(11, 17):                     # everything above holds in each; the first with a plain blow in it is played again
        first = run(seed)
        if said[1]:
            break
    assert said[1] and first == run(seed)


def test_a_machine_that_goes_over_one(two):
    p = two(30, 30)
    p.g.rigs[p.x + 6, p.y] = ["ladle", 0]
    p.g._set_off((p.x + 6, p.y))
    p.g.player.x -= 1
    p.g.wait()
    p.g.wait()
    assert p.a.hp == p.b.hp < 30


def test_pulled_onto_what_was_meant_for_you(two):
    p = two(30, 30)
    p.g.level.tiles[p.y][p.x] = "."
    add(p.g.marks, (p.x + 1, p.y), FIRE, 6, 1)
    w = p.g.heft(-1, 0)
    assert w["kind"] == "pull" and p.t.tells(p.g, [(w["foe"], w["felt"])]) == ", and Other loses 6"
    p.g.shove(-1, 0)
    assert p.life() == (24, 24)
