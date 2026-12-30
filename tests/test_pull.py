"""Stepping away from something and taking it along, into the square you leave."""
import pytest

from tests.test_relight import add, arena, lie, play  # noqa: F401
from web.figures import CLOCK
from web.relight import BODY, Relit


@pytest.fixture
def held(play):  # noqa: F811
    """You with a keeper right behind you, west of you, and open ground ahead."""
    g, a, (x, y) = arena(play)
    a.x, g.player.x, a.kind = x + 1, x + 2, "beast"
    g._arrive()
    return g, a, (x, y)


def test_it_comes_into_the_square_you_leave_and_takes_what_was_meant_for_you(held):
    g, a, (x, y) = held
    add(g.marks, (x + 2, y), 0, 8, 1)
    w = g.heft(1, 0)
    assert (w["kind"], w["foe"], w["hurt"], w["gain"], w["me"]) == ("pull", a, 8, 8, 0)
    life, sparks = g.player.hp, g.sparks
    g.shown, g.at = g.ahead(), (x + 2, y)
    g.shove(1, 0)
    assert (g.player.x, g.player.y) == (x + 3, y) and (a.x, a.y) == (x + 2, y)
    assert a.hp == 192 and g.player.hp == life
    assert g.sparks == sparks and not g.hauling    # not a clean dodge


def test_it_digs_in_until_its_next_attack_is_over(held):
    g, a, _ = held
    a.temper = ""                                  # or waiting beside it wins it over
    g.shove(1, 0)
    assert a.dug == 1 and g.heft(1, 0) is None
    a.open = 0
    seen = False
    for _ in range(30):
        seen = seen or bool(a.wind)
        if not a.dug:
            break
        g.player.hp = 999
        g.wait()
    assert seen and not a.dug


def test_no_pull_where_you_could_not_step_or_would_be_trapped(held):
    g, a, (x, y) = held
    assert g.heft(1, 0)["kind"] == "pull"
    for i in range(-3, 6):
        for j in range(-3, 4):
            if (i, j) != (1, 0) and g.level.walkable(x + 2 + i, y + j):
                add(g.marks, (x + 2 + i, y + j), 0, 5, 2)
    add(g.marks, (x + 3, y), 0, 5, 2)
    assert g.heft(1, 0) is None                    # everything round you goes off on the turn after
    g.marks.clear()
    a.is_boss = True
    assert g.heft(1, 0) is None
    a.is_boss, a.kind = False, "warden"
    assert g.heft(1, 0) is None
    a.kind = "beast"
    g._town_tiles = {*g._town_tiles, (x + 2, y)}
    assert g.heft(1, 0) is None                    # nothing follows you onto lit ground


def test_a_crystal_or_a_body_comes_along_as_loaded_as_it_was(held):
    g, a, (x, y) = held
    a.x = x + 6
    lie(g, (x + 1, y), 1)
    assert g.heft(1, 0)["kind"] == "pull"
    g.shove(1, 0)
    assert g.loads.get((x + 2, y)) == 1 and (x + 1, y) not in g.loads and (g.player.x, g.player.y) == (x + 3, y)


def test_a_shove_still_comes_first(held):
    g, a, (x, y) = held
    assert g.heft(-1, 0)["kind"] in ("along", "wall", "pair")


def test_the_page_says_what_a_pull_would_do(play):  # noqa: F811
    s = play()
    play_ = lambda: s                              # the same session, so that the page can be asked
    g, a, (x, y) = arena(play_)
    a.x, g.player.x, a.kind = x + 1, x + 2, "beast"
    g._arrive()
    add(g.marks, (x + 2, y), 0, 8, 1)
    pulls = [w for w in s.shoves() if w[1].startswith("Pull")]
    assert [w[0] for w in pulls] == ["l"] and pulls[0][1].endswith("onto the 8") and pulls[0][3]
    assert any(c[1] == "shove" and c[2] == "l" and c[4] for c in s.state()["can"])
    s.reply({"do": "shove", "arg": "l"})
    assert a.hp == 192


@pytest.mark.parametrize("kind", ["echo", "wisp", "revenant", "beast", "golem"])
def test_what_a_pull_promises_is_what_it_does(play, kind, tmp_path, monkeypatch):  # noqa: F811
    """Every way round, over some turns of a real fight: the harm it says is the harm that is done."""
    done, look = 0, Relit.creature_look
    for wait in range(12):
        for d in CLOCK:
            g, a, (x, y) = arena(play)
            monkeypatch.setattr(type(g), "creature_look", lambda self, b: (kind, look(self, b)[1]) if b is a else look(self, b))
            g._arm(a, 2)
            monkeypatch.undo()
            a.x, g.player.x, a.hp, a.max_hp, a.open, a.awake = x + 2, x + 3, 200, 200, 0, True
            g._arrive()
            for _ in range(wait):
                g.wait()
            g.player.hp = 999
            w = g.heft(*d)
            if not w or w["kind"] != "pull" or w["foe"] is not a:
                continue
            hp, life, base = a.hp, g.player.hp, g.feels(a, (g.ahead() or [{}])[0].get((a.x, a.y), (0,))[0])
            fee = BODY.price(g, "take")                  # what acid on you asks for it, said beside the harm
            g.shove(*d)
            assert (hp - a.hp, life - g.player.hp) == (w["gain"] + base, w["me"] + fee), (kind, wait, d, w)
            done += w["gain"] > 0
    assert done or kind in ("wisp", "revenant")


def test_over_ice_you_slide_on_and_it_stays_where_you_stood(held):
    g, a, (x, y) = held
    g.level.ice = {(x + 3, y): (4, False), (x + 4, y): (4, False)}
    add(g.marks, (x + 2, y), 0, 8, 1)
    w = g.heft(1, 0)
    assert (w["kind"], w["gain"], w["me"]) == ("pull", 8, 0)
    g.shove(1, 0)
    assert (g.player.x, g.player.y) == (x + 5, y) and (a.x, a.y) == (x + 2, y) and a.hp == 192
