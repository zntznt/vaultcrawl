"""What a wound is worth: how much one takes, what comes back and what does not, and that the page says it as it is."""
import pytest

from tests.test_relight import play  # noqa: F401
from tests.test_toys_body import game, ill  # noqa: F401
from web.marks import WATER, add
from web.relight import BODY, BREATH, CAP, FIT, HP, REST, WHET


def foe(g, danger):
    a = next(a for _, a in sorted(g.holders.items()) if not getattr(a, "burden", ""))
    g.actors[:] = [a]
    g._arm(a, danger)
    return a


def test_being_hurt_is_no_shelter(game):  # noqa: F811
    _, g = game
    whole = g.cap()
    assert whole == HP // CAP
    for part, times in (("legs", 3), ("arms", 3), ("head", 3)):
        ill(g, part, times)
        assert g.cap() == whole and g.born(999) == whole


def test_what_the_page_says_is_what_you_lose(game):  # noqa: F811
    s, g = game
    for plating in (0, 1, 2):
        for copies in (0, 1):
            g.boons["mech"] = plating
            for n in (0, 1, 4, 99):
                g.standins, g.player.hp = copies, g.player.max_hp
                says, was = g.felt(n), g.player.hp
                if n:
                    g._wound(None, n)
                assert was - g.player.hp == says, (plating, copies, n)
                g.flesh = None
                g.player.max_hp = g.player.hp = HP
    g.boons["mech"], g.standins, g.marks = 1, 1, {}
    add(g.marks, (g.player.x, g.player.y), WATER, 5, 1)
    me = s.state()["me"]
    assert me["feels"] == 0 and me["stand"]


@pytest.mark.parametrize("danger, mark", [(1, 3), (2, 4), (3, 5), (4, 6), (5, 8)])
def test_the_harder_the_keeper_the_harder_its_mark(game, danger, mark):  # noqa: F811
    _, g = game
    a = foe(g, danger)
    assert max(2, -(-a.atk * 3 // 5)) == mark


def test_a_beast_never_gives_a_keeper_its_life_back(game):  # noqa: F811
    _, g = game
    a = foe(g, 3)
    beast = next(o for o in g.holders.values() if o is not a)
    beast.allegiance, beast.atk = "wild", 2
    g.actors.append(beast)
    a.hp = 9
    g.attack(beast, a)
    assert a.hp in (7, 9)                          # some feel no such blow. None is the better for it


def test_the_rest_in_a_light_runs_out(game):  # noqa: F811
    s, g = game
    g.holders.clear()                              # or every room whose keeper is gone lights by itself
    g.actors[:], g.marks = [], {}
    note = next(n for n in g.level.room_of if g._room(n))
    g.lit.add(note)
    g._town_tiles |= set(g._room(note))
    g.player.x, g.player.y = next(c for c in sorted(g._room(note)) if g.level.walkable(*c))
    had = REST - g.rested[g.resting()]
    g.player.hp, turns = 5, 0
    assert (g.player.x, g.player.y) in g.rests() and any("left here" in c[3] for c in s.state()["can"])
    while (g.player.x, g.player.y) in g.rests():
        was = g.player.hp
        g.wait()
        turns += 1
        assert 0 < g.player.hp - was <= BREATH and turns < 9
    assert g.player.hp == 5 + had == 5 + g.rested[note]
    g.wait()
    assert g.player.hp == 5 + had and not any("left here" in c[3] for c in s.state()["can"])


def test_who_is_whole_uses_up_none_of_it(game):  # noqa: F811
    _, g = game
    g.holders.clear()                              # or every room whose keeper is gone lights by itself
    g.actors[:], g.marks = [], {}
    note = next(n for n in g.level.room_of if g._room(n))
    g.lit.add(note)
    g._town_tiles |= set(g._room(note))
    g.player.x, g.player.y = next(c for c in sorted(g._room(note)) if g.level.walkable(*c))
    g.player.hp = g.player.max_hp
    g.wait()
    assert not g.rested[note]


def test_thrown_out_you_lose_a_part_and_never_your_last_life(game):  # noqa: F811
    _, g = game
    a = foe(g, 3)
    for _ in range(14):
        (part, n), was, bad = BODY.yields(g), g.player.hp, {q: i["bad"] for q, i in g.flesh["ill"].items()}
        BODY.lame(g, a)
        assert g.alive and 1 <= g.player.hp <= was and g.flesh["ill"][part]["bad"] == min(3, bad.get(part, 0) + 1)
        assert was - g.player.hp >= n
        assert sum(BODY.of(g)["has"].values()) == g.player.hp or g.player.max_hp == 1      # all four grave: a last life that is in no part
    g.standins, was = 1, g.player.hp
    BODY.lame(g, a)
    assert g.player.hp == was and not g.standins


def test_nothing_takes_life_from_you_that_the_page_has_not_shown(game):  # noqa: F811
    """A body underfoot does not gnaw, and a step the page calls safe does not end on spikes."""
    s, g = game
    g.actors[:], g.marks = [], {}
    me = g.player.x, g.player.y
    g.system("decay").corpses[me] = 9
    was = g.player.hp
    g.wait(False)
    g.wait(False)
    assert g.player.hp == was
    add(g.marks, me, 0, 3, 1)
    g._look()
    x, y = s.state()["safe"][0]
    g.system("structures").traps[x, y] = "spike"
    assert [x, y] not in s.state()["safe"]


def test_edge_waits_good_fit_limps_and_provisions_sleep_it_off(game):  # noqa: F811
    """Three powers that answer to how you are: standing still, injured, rested."""
    s, g = game
    a = foe(g, 2)
    g.boons["sword"] = 2
    g.wait(False)
    still = g.might()
    way = next(d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if g.level.walkable(g.player.x + d[0], g.player.y + d[1]) and g.actor_at(g.player.x + d[0], g.player.y + d[1]) is None)
    g.try_move(*way)
    assert (still, g.might()) == (g.player.atk + 2 + 2 * WHET, g.player.atk + 2)
    g.boons["mannequin"] = 1
    ill(g, "legs")
    ill(g, "head")
    assert g.might() == g.player.atk + 2 + 2 * FIT
    g.wait(False)
    a.x, a.y, a.awake, a.open, a.hp, a.max_hp, a.kind = g.player.x + way[0], g.player.y + way[1], True, 9, 500, 500, "beast"
    g.fx = []
    does = g.takes(a, g.might(), "blow")
    g.try_move(*way)
    assert next(f["n"] for f in g.fx if f["t"] == "hit" and f["b"] == a._tag) == does == g.player.atk + 2 + 2 * WHET + 2 * FIT
    g.actors[:], g.marks = [], {}
    g._town_tiles.add((g.player.x, g.player.y))
    ill(g, "torso", 2)
    g.player.hp = g.player.max_hp
    g.wait()
    assert set(BODY.of(g)["ill"]) == {"legs", "head", "torso"}
    g.boons["groceries"] = 1
    g.player.hp = g.player.max_hp
    g.wait()
    assert set(BODY.of(g)["ill"]) == {"torso"}       # the light ones only
