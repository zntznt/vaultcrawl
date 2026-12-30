"""Winning a creature over, and what it does for you: every way to do it, and that nothing on offer is a lie."""
import random
from types import SimpleNamespace

import pytest

from tests.test_relight import arena, lie, play  # noqa: F401
from web.marks import CHARGE, FIRE, ICE, LIGHT, add
from web.relight import LAND, SCRAP, Relit, gap
from web.serve import DIRS, Session, tag
from web.toys.allies import SENDS, TEMPERS, Allies


def toy():
    from web.toys import TOYS
    return next(t for t in TOYS if isinstance(t, Allies))


@pytest.fixture
def pair(play, monkeypatch):  # noqa: F811
    """You at x + 1, a creature of `temper` beside you at x + 2, and another of `kind` at x + 5 that stays open; nobody does anything by itself."""
    kinds = {}
    look = Relit.creature_look
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: (kinds.get(id(a)) or look(g, a)[0], ""))

    def start(temper="shy", mine="golem", other="golem", danger=2):
        g, a, (x, y) = arena(play)
        b = type(a)(x=x + 5, y=y, glyph="w", name="Other of them", hp=1, max_hp=1, atk=1, source=a.source)
        kinds.update({id(a): mine, id(b): other})
        g._arm(a, danger)
        g._arm(b, danger)
        a.name, a.x, a.y, a.temper, a.won, a.saw = "Friend of them", x + 2, y, temper, 0, []
        for o in (a, b):
            o.spot, o.trace = (o.x, o.y), None
            o.awake, o.hp, o.max_hp, o.open, o.guarded = True, 100, 100, 99, True
        g.actors.append(b)
        g.holders.clear()                          # nobody's room lights, and no power gets in the way
        for lying in (g.system("structures").crystals, g.system("structures").traps, g.level.bodies):
            lying.clear()                          # nor does what happens to lie about here
        g.level.grass = frozenset()
        g.fx = []
        return SimpleNamespace(g=g, a=a, b=b, x=x, y=y, t=toy(), offers=lambda: {o[2][1]: o for o in toy().strike(g)})
    return start


def won(p):
    """It is yours, and beside you."""
    p.t.join(p.g, p.a)
    p.g.wait()
    p.g.fx = []
    return p


def attacks(p, at, by=None):
    """This one's attack goes off on that square next turn."""
    add(p.g.marks, at, p.a.score[0][1], 1, 1)
    p.g.signed[at] = by or p.a


def test_each_temper_is_won_by_what_it_says(pair):
    p = pair("shy")
    for n, words in enumerate(("1 more and it is yours", "it is yours")):
        assert p.a.won == n and "still" not in p.offers()
        attacks(p, (p.x + 2, p.y + 1))
        assert p.offers()["still"][3] == f"Stay right here as its attack goes off: {words}" and p.offers()["still"][4] == n
        p.t.do(p.g, "still")
    assert p.a.allegiance == "companion" and p.g.ally is p.a

    p = pair("lonely")
    p.g.wait()
    for n in range(2):
        was = p.a.x, p.a.y
        p.a.x += 1 - 2 * n                         # it goes a step, and you go where it was
        p.a.y += n
        p.t.settled(p.g)
        assert p.a.trace == was and p.a.won == n and p.t.show(p.g, {was, (p.a.x, p.a.y)})["woo"][0][5] == [*was]
        p.t.do(p.g, "step")
        assert (p.g.player.x, p.g.player.y) == was and p.a.trace is None
    assert p.g.ally is p.a

    p = pair("proud")
    attacks(p, (p.x + 2, p.y + 1))
    assert "still" not in p.offers()
    p.a.hp = p.g.might() + 1
    p.g.try_move(1, 0)
    assert p.a.hp == 1 and not p.a.won             # a blow is not holding your ground
    attacks(p, (p.x + 2, p.y + 1))
    p.t.do(p.g, "still")
    assert p.g.ally is p.a and p.a.hp == 1        # it comes with the life it has

    p = pair("hungry")
    bag = p.g.system("salvage").inventory(p.g)
    had, p.g.held = bag.total(), ICE
    assert had and "crystal of ice" in p.offers()["feed"][3]
    p.t.do(p.g, "feed")
    assert p.g.held is None and bag.total() == had and p.a.won == 1 and "1 matter" in p.offers()["feed"][3]
    p.t.do(p.g, "feed")
    assert p.g.ally is p.a and bag.total() == had - 1

    p = pair("curious")
    p.a.score = [("ripple", FIRE)]
    for e, n in ((FIRE, 0), (ICE, 1), (ICE, 1), (CHARGE, 2), (LIGHT, 3)):       # its own colour is no news, and nor is the same one twice
        add(p.g.marks, (p.a.x, p.a.y + 1), e, 1, 1)
        p.g.wait()
        assert p.a.won == n
    assert p.g.ally is p.a


def test_waiting_about_wins_nobody(pair):
    """It is something you set out to do: not waiting, not being struck, and not what another one marked."""
    for temper in TEMPERS:
        p = pair(temper)
        p.a.hp = 1
        for _ in range(12):
            p.g.wait()
        assert p.a.won == 0 and p.a.allegiance == "monster", temper
    p = pair("shy")
    attacks(p, (p.g.player.x, p.g.player.y))
    p.g.wait()
    attacks(p, (p.x + 2, p.y + 1), by=p.b)
    p.g.wait()
    assert p.a.won == 0


def test_whoever_yours_hits_stands_open(pair):
    p = won(pair())
    p.b.open, p.b.wind, p.b.commit = 0, [(p.x + 6, p.y)], 2
    attacks(p, (p.b.x, p.b.y))
    p.g.wait()
    assert p.b.open == 2 and p.b.wind is None and any(f["t"] == "caught" and f["b"] == tag(p.b) for f in p.g.fx)


def test_a_blow_and_it_starts_over(pair):
    p = pair("shy")
    attacks(p, (p.x + 2, p.y + 1))
    p.g.wait()
    assert p.a.won == 1
    p.g.try_move(1, 0)
    assert p.a.won == 0 and p.a.hp < 100


def test_winning_it_lights_its_room_and_puts_out_its_marks(pair):
    p = pair()
    p.g.holders[p.a.source] = p.a
    add(p.g.marks, (p.x + 3, p.y), FIRE, 5, 4)
    p.g.signed[p.x + 3, p.y] = p.a
    p.a.won = 5
    p.g.wait()
    assert p.a.source in p.g.lit and not p.g.marks and sum(p.g.boons.values()) and p.g.ally is p.a


def test_what_you_are_told_a_send_does_is_what_goes_off(pair):
    for kind in ("golem", "gloom", "wisp", "echo", "shade", "chorus", "revenant"):
        p = won(pair(mine=kind))
        p.a.x, p.a.y = p.x + 3, p.y - 1
        for _ in range(4):                         # an echo and a wisp have their own time
            if "send" in p.offers():
                break
            p.g.wait()
        words, turn, was = p.offers()["send"][3], p.g.turn, p.b.hp
        does, n = int(words.split(": ")[1].split()[0]), int(words.split(" in ")[1].split()[0])
        p.t.do(p.g, "send")
        assert p.g.turn == turn + 1 and p.a.sends == SENDS - 1 and "send" not in p.offers()
        p.g.player.x, p.g.player.y = p.x, p.y + 1
        p.g.fx = []
        for _ in range(n):
            assert p.b.hp == was, kind
            p.g.wait()
        boom = {(x, y): v for f in p.g.fx if f["t"] == "boom" for x, y, v, *_ in f["tiles"]}
        ran = sum(f["n"] for f in p.g.fx if f["t"] == "hit" and f["b"] == p.b._tag and "link" not in f)      # its attack can end in a step, right into the other
        assert boom[p.b.x, p.b.y] == does and p.b.hp == was - does - ran, (kind, words)


def test_three_times_and_it_goes_its_own_way(pair):
    p = won(pair())
    p.a.x, p.a.y = p.x + 3, p.y - 1
    p.g.player.x, p.b.hp, p.b.max_hp = p.x, 999, 999      # it outlasts all three, whatever colours they are
    sent = 0
    for _ in range(40):
        if "send" in p.offers():
            p.t.do(p.g, "send")
            sent += 1
        else:
            p.g.wait()
        if p.a not in p.g.actors:
            break
    assert sent == SENDS and p.g.ally is None


def test_its_marks_can_hurt_you_and_never_shut_you_in(pair):
    p = won(pair())
    p.a.x, p.a.y = p.x + 3, p.y
    p.g.player.x = p.x + 4                         # between the two of them
    p.t.do(p.g, "send")
    assert any(c == (p.g.player.x, p.g.player.y) for c in p.g.marks) and p.g.fair()
    life = p.g.player.hp
    for _ in range(4):
        p.g.wait()
    assert p.g.player.hp < life


def test_they_go_for_whoever_is_nearer_and_it_falls_for_good(pair):
    p = won(pair())
    p.g.player.x = p.x
    p.a.x = p.x + 3
    assert p.g.prey(p.b) == (p.a.x, p.a.y)
    p.g.player.x = p.x + 4
    assert p.g.prey(p.b) == (p.x + 4, p.y)
    p.g.player.x, p.b.open, p.a.hp = p.x, 0, 1
    kills = p.g.kills
    for _ in range(12):
        p.g.wait()
        if p.a not in p.g.actors:
            break
    assert p.a not in p.g.actors and p.g.kills == kills and not p.g.boons
    p.g.marks.clear()
    p.g.wait()
    assert p.g.ally is None and p.g.loads.get((p.a.x, p.a.y)) == p.a.score[0][1]     # what is left of it is loaded like any other


def test_one_at_a_time(pair):
    p = won(pair())
    p.b.temper, p.b.won, p.b.saw = "shy", 1, []
    p.g.player.x = p.x + 4
    p.g.wait()
    attacks(p, (p.x + 5, p.y + 1), by=p.b)
    assert p.offers()["still"][3].endswith("it is yours, in place of Friend")
    p.t.do(p.g, "still")
    assert p.g.ally is p.b and p.a not in p.g.actors


def test_you_can_push_it_out_of_the_way(pair):
    p = won(pair())
    p.a.x, p.a.y = p.x + 2, p.y
    add(p.g.marks, (p.a.x, p.a.y), FIRE, 7, 1)
    assert p.offers()["save"][3] == "Push Friend out of the way: it would take 7"
    p.t.do(p.g, "save")
    assert p.a.hp == 100 and p.g.last


# ---- three that go together
def test_your_echo_strikes_when_you_step(pair):
    """It is beside the other one. You walk the same way somewhere else, and it strikes."""
    p = won(pair(mine="echo"))
    p.g.player.x, p.g.player.y, p.a.x, p.a.y = p.x, p.y + 1, p.x + 4, p.y
    p.g.wait()
    p.g.wait()                                     # it has gone your last way by now
    p.a.x, p.a.y = at = p.x + 4, p.y
    was = p.b.hp
    p.g.try_move(1, 0)
    assert p.g.ahead()[0][p.b.x, p.b.y][0] == p.g.might()
    p.g.wait()
    assert p.b.hp == was - p.g.might() and (p.a.x, p.a.y) == at


def test_your_wisp_throws_back_what_is_meant_for_it(pair):
    p = won(pair(mine="wisp"))
    p.a.x, p.a.y, p.g.player.x = p.x + 4, p.y, p.x
    for _ in range(3):
        if not p.a.flap:
            break
        p.g.wait()
    add(p.g.marks, (p.a.x, p.a.y), FIRE, 9, 1)
    p.g.wait()
    assert p.a.hp == 100 and p.g.ahead()[0][p.b.x, p.b.y][0] == 9
    p.g.wait()
    assert p.b.hp == 100 - 9


def test_your_revenant_gets_up_or_goes_off_beside_them(pair):
    for burst in (False, True):
        p = won(pair(mine="revenant"))
        p.a.x, p.a.y, p.g.player.x, p.a.hp = p.x + 4, p.y, p.x, 5
        add(p.g.marks, (p.a.x, p.a.y), FIRE, 9, 1)
        p.g.wait()
        assert p.a in p.g.actors and p.a.down and p.g.ally is p.a and "send" not in p.offers()
        if burst:                                  # down, it is as loaded as any body: scrap from across the room
            assert p.g.toss(1, 0)
            p.g.wait()
            assert p.g.ahead()[0][p.b.x, p.b.y][0] == p.g.force()
            for _ in range(3):
                p.g.wait()
            assert p.b.hp == 100 - p.g.force() and p.a not in p.g.actors and p.g.ally is None
        else:
            for _ in range(4):
                p.g.wait()
            assert not p.a.down and p.a.hp == 50 and p.a.allegiance == "companion"


# ---- it comes along
def test_your_revenant_goes_off_once(pair):
    """It breaks with one life left in it: that is no reason to be fetched back, and felled again, every turn from then on."""
    p = won(pair(mine="revenant"))
    a, fell, falls = p.a, p.g._fell, []
    p.g._fell = lambda o, *more, **how: (falls.append(o), fell(o, *more, **how))[1]
    a.down = 3
    p.g.trade(a)._break(a)                         # and no mark on its tile, so it is felled where it lies
    for _ in range(12):
        p.g.wait()
    assert falls.count(a) == 1 and p.g.ally is None and a not in p.g.actors


def test_it_comes_through_doors_with_the_life_it_has(play):  # noqa: F811
    s = play()
    g, t = s.game, toy()
    a = next(o for _, o in sorted(g.holders.items()))
    t.join(g, a)
    a.hp = 3
    g.wait()
    a.awake = True
    mat = next(iter(sorted(g.steps)))
    g._cross(g.steps[mat])
    g.wait()
    assert a in g.actors and gap((a.x, a.y), (g.player.x, g.player.y)) <= 3 and a.hp == 3
    old = g.actors
    to = next(r for r in sorted(g.lands) if r != g.land and not g.lands[r]["still"])
    g._go(LAND + to)
    g.wait()
    assert a in g.actors and gap((a.x, a.y), (g.player.x, g.player.y)) <= 3 and a.hp == 3 and a not in old
    assert g.level.walkable(a.x, a.y)


def test_every_world_has_every_sort_it_has_room_for(play):  # noqa: F811
    for name in ("world", "world_v2"):
        g = play(name).game
        have = [a.temper for a in g.holders.values()]
        assert len(set(have)) == min(len(have), len(TEMPERS))


def test_what_others_mark_wins_nobody(pair):
    """Curious is won by what you let off, and not by what another creature does beside it."""
    p = pair("curious")
    e = next(e for e in range(6) if all(e != k for _, k in [*p.a.score, *p.b.score]))
    p.b.score = [(p.b.score[0][0], e)]
    for by, count in ((p.b, 0), (None, 1)):
        p.g.marks, p.g.signed = {(p.x + 2, p.y + 1): (tuple(2 * (i == e) for i in range(6)), 1, 0)}, {}
        if by:
            p.g.signed[p.x + 2, p.y + 1] = by
        p.g.wait()
        assert p.a.won == count


def test_one_of_yours_does_not_shut_you_in(pair):
    """You can change places with it, so what carries you off when you are shut in stays quiet."""
    p, gone = won(pair("shy")), []
    g, (x, y) = p.g, (p.g.player.x, p.g.player.y)
    p.a.x, p.a.y = x + 1, y
    for i, j in ((x - 1, y), (x, y - 1), (x, y + 1)):
        g.level.tiles[j][i] = "#"
    s = g.system("sigils")
    s._first, s._fire_phase = lambda verb: verb, lambda *_: gone.append(1)
    s._phase(g)
    assert not gone
    p.a.allegiance = "monster"
    s._phase(g)
    assert gone


def test_no_creature_is_talked_to_any_more(play):  # noqa: F811
    s = play()
    g, a = s.game, next(o for _, o in sorted(s.game.holders.items()))
    g.player.x, g.player.y = next((a.x + i, a.y + j) for i, j in DIRS.values() if g.level.walkable(a.x + i, a.y + j))
    a.awake, a.open = True, 3
    assert not any(o[1] == "talk" for o in s.state()["can"]) and "menu" not in s.act("talk")


def test_junk_does_nothing(pair):
    p = pair()
    turn = p.g.turn
    for junk in (None, [], {}, 7, "send", "feed me", ["still"], "save", True):
        p.t.do(p.g, junk)
    assert p.g.turn == turn


@pytest.mark.parametrize("name", ["world", "world_v2"])
def test_whole_runs_that_take_every_offer_keep_every_promise(play, name):  # noqa: F811
    """Take what this offers whenever it offers it: the turn passes, you are not hurt in it, there is a way out, and the same moves end the same."""
    def run(seed):
        s, out, rng = play(name), [], random.Random(seed)
        for _ in range(260):
            g = s.game
            if not g.alive or g.won:
                break
            st = s.state()
            use = [o for o in st["can"] if o[1] == "use" and o[2][0] == "allies"]
            turn, life = g.turn, g.player.hp
            if use:
                s.act("use", use[0][2])
                assert g.turn == turn + 1 and g.player.hp >= life, use[0]
                out.append(use[0][2][1])
            elif st["safe"]:
                x, y = rng.choice(st["safe"])
                s.act("move", next(k for k, d in DIRS.items() if d == (x - g.player.x, y - g.player.y)))
            elif offer := next((o for o in st["can"] if o[1] == "explore" or o[1] == "move" and rng.random() < .5), None):
                s.act(*offer[1:3])
            else:                                  # standing about on what goes off in two turns is how one shuts oneself in
                me = g.player.x, g.player.y
                way = None if not g.marks or g.haven(me) else next((k for k, (i, j) in DIRS.items() if g.haven(g.glide((me[0] + i, me[1] + j), (i, j)))), None)
                s.act("move", way) if way else s.act("wait")
            assert g.fair() or g.knotted()
        return out, s.game.turn, s.game.player.hp, s.game.relit
    runs = {seed: run(seed) for seed in (3, 4, 5)}      # one walk may meet nobody who has anything to offer
    assert runs[3] == run(3) and any(out for out, *_ in runs.values()), runs


def test_it_keeps_to_its_own_notes(play):  # noqa: F811
    """What this writes on a creature, no trademark writes there too: a Scribe has a square of its own to remember."""
    from pathlib import Path
    import re
    mine = {"temper", "won", "saw", "spot", "trace"}
    for f in (Path(__file__).parent.parent / "web" / "trades").glob("*.py"):
        assert not mine & set(re.findall(r"\ba\.(\w+)", f.read_text("utf-8"))), f.name
