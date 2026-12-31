"""The Scribe: you are its pen. What goes off on the sign it wears comes up under it."""
import random

import pytest

from tests.test_relight import arena, lie, play  # noqa: F401
from web.marks import CHARGE, FIRE, ICE, add
from web.relight import Relit
from web.trades.scribe import SHAPES, signs


@pytest.fixture
def scribe(play, monkeypatch):  # noqa: F811
    def start(danger=2, title="Gato", quiet=True):
        monkeypatch.setattr(Relit, "creature_look", lambda g, a: ("scribe", ""))
        g, a, at = arena(play)
        monkeypatch.setattr(Relit, "_title", lambda g, note: title)
        g._arm(a, danger)
        a.score, a.kinds = [("script", CHARGE), *a.score[1:]], [CHARGE, ICE, FIRE]
        a.awake, a.hp, a.max_hp, a.guarded = True, 200, 200, True
        a.rest = 99 if quiet else 0                # it stands there, and does not attack
        g.wait()                                   # it has seen you
        return g, a, at
    return start


def test_a_title_in_any_script_gives_signs():
    assert signs("Gato") == ("G", "A", "T", "O") and signs("Anna") == ("A", "N")
    assert signs("  A\u00f1o, an\u0303o!") == ("A", "\u00d1", "O") and signs("Yo") == ("Y", "O")
    assert signs("\u6625\u306e\u5ead") == ("\u6625", "\u306e", "\u5ead") and len(signs("\u0928\u093f\u0930\u094d\u0923\u092f")) == 4
    assert signs("!!!") == signs("") == signs("Aaa a") == signs(" \u0301") == SHAPES


def test_each_step_brings_the_next_sign_and_standing_still_none(scribe):
    g, a, (x, y) = scribe()
    assert (a.worn, a.next) == (0, 1)
    g.wait()
    assert a.next == 1
    for n in (2, 3, 0, 1):
        g.try_move(-1 if n % 2 == 0 else 1, 0)
        assert a.next == n


def on(g, a):
    """You stand on the sign it wears."""
    a.next = a.worn


def test_the_blast_you_step_out_of_on_its_sign_comes_up_under_it(scribe):
    g, a, (x, y) = scribe()
    on(g, a)
    add(g.marks, (x + 1, y), CHARGE, 6, 1)
    g.try_move(-1, 0)
    assert a.hp == 200 and g.ahead()[0][a.x, a.y][0] == 6 and a.worn == 1 == a.next
    g.wait()
    assert a.hp == 194 and a.open > 0


def test_what_meets_there_comes_up_multiplied(scribe):
    g, a, (x, y) = scribe()
    on(g, a)
    add(g.marks, (x + 1, y), CHARGE, 3, 1)
    add(g.marks, (x + 1, y), FIRE, 2, 1)
    g.try_move(-1, 0)
    g.wait()
    assert a.hp == 200 - 5 * 2


def test_out_of_step_nothing_comes_back(scribe):
    g, a, (x, y) = scribe()
    add(g.marks, (x + 1, y), CHARGE, 6, 1)
    g.try_move(-1, 0)
    g.wait()
    assert a.hp == 200 and a.worn == 0 and a.open < 1


def test_once_in_step_you_stay_in_step(scribe):
    g, a, (x, y) = scribe()
    on(g, a)
    for way in (-1, 1, -1, 1):
        add(g.marks, (g.player.x, y), CHARGE, 5, 1)
        g.try_move(way, 0)
    g.wait()
    assert a.hp == 180 and a.worn == 0 == a.next


def test_shut_only_its_own_words_hurt_it_and_they_open_it(scribe):
    g, a, (x, y) = scribe()
    g.player.x = a.x - 1
    trade = g.trade(a)
    assert trade.strike(g, a) is None and g.feels(a, 5) == 0
    g.try_move(1, 0)
    add(g.marks, (a.x, a.y), CHARGE, 5, 1)         # anybody's
    g.wait()
    assert a.hp == 200 and a.open < 1
    add(g.marks, (a.x, a.y), CHARGE, 5, 1)
    g.signed[a.x, a.y] = a                         # its own, as when it is shoved into them
    assert g.feels(a, 5) == 5 and g.feels(a, 4, "blow") == 0 and g.feels(a, 4, "blow", 1) == 4
    g.wait()
    assert a.hp == 195 and trade.strike(g, a) == "" and a.open == 1
    g.try_move(1, 0)
    g.try_move(1, 0)
    assert a.hp == 195 - g.might()                 # and then it has shut again


def test_a_crystal_counts_with_its_own_words_and_not_alone(scribe):
    g, a, (x, y) = scribe()
    g._let_go(dict(g.goes((a.x, a.y), FIRE)))
    g.wait()
    assert g.ahead()[0][a.x, a.y][0]
    g.wait()
    assert a.hp == 200
    a.x = x + 4
    on(g, a)
    add(g.marks, (x + 1, y), CHARGE, 6, 1)
    g._let_go(dict(g.goes((a.x, a.y), FIRE)))
    g.try_move(-1, 0)
    due = g.ahead()[0][a.x, a.y][0]
    g.wait()
    assert due == (6 + g.force()) * 2 and a.hp == 200 - due


def test_its_own_attack_leaves_it_shut(scribe):
    g, a, (x, y) = scribe(quiet=False)
    laid = 0
    for _ in range(14):
        g.wait()
        assert a.open < 1
        laid += bool(a.wind)
    assert laid > 2


def test_pulled_out_of_the_blast_with_you_it_is_struck_twice(scribe):
    g, a, (x, y) = scribe()
    a.x = x
    on(g, a)
    add(g.marks, (x + 1, y), CHARGE, 6, 1)
    assert g.heft(1, 0)["gain"] == 0               # somebody else's would not touch it
    g.signed[x + 1, y] = a
    assert g.heft(1, 0)["kind"] == "pull" and g.heft(1, 0)["gain"] == 6
    g.shove(1, 0)
    assert (a.x, a.y) == (x + 1, y) and a.hp == 194
    g.wait()
    assert a.hp == 188


def test_shoved_into_its_own_marks_it_is_struck_and_the_page_knows(scribe):
    g, a, (x, y) = scribe()
    add(g.marks, (a.x + 1, y), CHARGE, 6, 1)
    g.signed[a.x + 1, y] = a
    g.player.x = a.x - 1
    assert g.heft(1, 0)["gain"] == 6
    g.shove(1, 0)
    assert a.hp == 194 and a.open > 0


def test_what_it_throws_at_you_goes_back_to_it(scribe):
    g, a, (x, y) = scribe()
    a.x = x + 5
    lie(g, (x + 4, y), ICE)
    assert g._hurl(a)
    g.wait()
    on(g, a)
    due = g.ahead()[0][x + 1, y][0]
    g.try_move(-1, 1) if g.haven((x, y + 1)) else g.try_move(-1, -1)
    g.wait()
    assert due and a.hp == 200 - due


def test_from_danger_3_it_comes_for_the_sign_you_waste(scribe):
    for danger, comes in ((2, False), (4, True)):
        g, a, (x, y) = scribe(danger)
        a.x, a.rest = x + 5, 0
        on(g, a)
        a.wind, a.commit = None, 0
        g.marks = {}
        a.rest = 1                                 # it is not free before the end of this turn
        g.try_move(-1, 0)
        assert a.x == x + 5
        assert bool(g.trade(a).show(g, a)["door"]) == comes
        g.wait()
        assert ((a.x, a.y) == (x + 1, y)) == comes, danger
        assert a.worn == comes


def test_a_mark_under_it_keeps_it_from_coming(scribe):
    g, a, (x, y) = scribe(4)
    a.x, a.rest = x + 5, 1
    on(g, a)
    g.try_move(-1, 0)
    add(g.marks, (a.x, a.y), CHARGE, 5, 3)
    assert g.trade(a).show(g, a)["door"] is None
    g.wait()
    assert a.worn == 0


def test_at_danger_5_whoever_stands_beside_it_shares_it(scribe):
    for danger, hurt in ((4, 0), (5, 6)):
        g, a, (x, y) = scribe(danger)
        b = type(a)(x=a.x + 1, y=y, glyph="w", name="another", hp=50, max_hp=50, atk=2, source=a.source)
        g._arm(b, 1)
        b.awake, b.hp, b.open, b.kind = True, 50, 9, ""
        g.actors.append(b)
        on(g, a)
        add(g.marks, (x + 1, y), CHARGE, 6, 1)
        g.try_move(-1, 0)
        g.wait()
        assert (a.hp, b.hp) == (194, 50 - hurt)


def test_asleep_it_forgets(scribe):
    g, a, (x, y) = scribe()
    g.try_move(-1, 0)
    a.awake = False
    g.wait()
    assert (a.worn, a.next) == (0, 1)


@pytest.mark.parametrize("danger", [1, 2, 4, 5])
def test_the_card_and_the_ground_never_lie(scribe, danger):
    """Wander at random near it: what the card and the ground say happens, and there is always a way out."""
    g, a, (x, y) = scribe(danger, quiet=False)
    a.hp = a.max_hp = 9999
    rng, read = random.Random(danger), 0
    for _ in range(120):
        g.player.hp = 999
        trade, was, me = g.trade(a), a.hp, (g.player.x, g.player.y)
        said, shown, now = trade.says(g, a), trade.show(g, a), (g.ahead() or [{}])[0]
        due, mine = g.feels(a, now.get((a.x, a.y), (0,))[0]), now.get(me, (0,))[0]
        assert said and "\u2014" not in said and (not shown["held"] or due or not now.get((a.x, a.y), (0,))[0])
        steps = [c for c in ((i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)) if g.haven((me[0] + c[0], me[1] + c[1]))]
        off = lambda c: max(abs(me[0] + c[0] - x - 3), abs(me[1] + c[1] - y))
        near = [c for c in steps if off(c) < 5]
        way = rng.choice(near or sorted(steps, key=off)[:2] or [(0, 0)])      # ice can carry you far off: come back
        g.fx = []
        g.try_move(*way) if way != (0, 0) else g.wait()
        assert a.hp == was - due and g.fair()
        reads = any(f["t"] == "read" for f in g.fx)
        assert reads == bool(mine and way != (0, 0) and shown["worn"] == shown["next"])
        read += reads
    assert read > 1
