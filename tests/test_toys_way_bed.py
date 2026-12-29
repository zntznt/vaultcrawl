"""A room lights behind its keeper's back: who may lie down in whose bed, what it pays, and what becomes of the keeper."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from tests.test_toys_senses import keeper  # noqa: F401
from web.relight import BED, LEASH, Relit, gap
from web.toys.senses import spot, wits
from web.toys.way_bed import STAY


@pytest.fixture
def empty(play, monkeypatch):  # noqa: F811
    """You on the bed of a keeper that is out, as far off as can be, and neither has you nor finds you: (session, game, its room, it, the bed)."""
    s = play()
    g = s.game
    note, a = next((n, a) for _, (n, a) in sorted(BED.beds(g).items()) if any(o != n and o in g.holders for o in g.m["graph"]["nodes"][n].get("neighbors", ())))
    bed, far = BED.of(a), g._reach(BED.of(a))
    g.player.x, g.player.y, g.fx = *bed, []
    a.x, a.y = max((c for c in far if c not in g._room(note) and c not in g.steps and c not in g._gates and g.actor_at(*c) is None), key=lambda c: (far[c], c))
    a.awake, a.guarded = True, True
    wits(a).update(pin=spot(a), lost=False)
    monkeypatch.setattr(type(g.sense), "senses", lambda *_: "")
    BED.at(g)["me"] = bed
    return s, g, note, a, bed


def lie(g, a, n=STAY):
    for _ in range(n):
        wits(a).update(pin=wits(a)["pin"] or spot(a))
        g.wait()


def test_three_turns_on_its_bed_and_the_room_lights_without_power_or_life(empty):
    s, g, note, a, bed = empty
    g.player.hp = 7
    lie(g, a, STAY - 1)
    assert note not in g.lit
    lie(g, a, 1)
    assert note in g.lit and g.opened_by[note] == "bed" and g.player.hp == 7 and not sum(g.boons.values())
    assert a in g.actors and a.bears == note and note not in g.holders and bed in g._town_tiles and spot(a) not in g._town_tiles
    json.dumps(s.state())


def test_stepping_over_it_or_off_it_begins_again(empty):
    _, g, note, a, bed = empty
    lie(g, a, STAY - 1)
    d = next(d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if g.level.walkable(bed[0] + d[0], bed[1] + d[1]) and g.actor_at(bed[0] + d[0], bed[1] + d[1]) is None)
    g.try_move(*d)
    g.try_move(-d[0], -d[1])
    assert spot(g.player) == bed and note not in g.lit and BED.at(g)["n"] == 0      # you have only just come
    lie(g, a, STAY - 1)
    assert note not in g.lit


def test_nothing_begins_while_it_has_you_or_lies_beside_you(empty):
    _, g, note, a, bed = empty
    wits(a).update(pin=None)
    assert BED.has(g, a) and BED.offer(g)          # it heard you come: lie still, and it loses you
    BED.settled(g)
    assert not BED.at(g)["n"]
    wits(a).update(pin=bed)
    a.x, a.y = bed[0] + 1, bed[1]
    BED.settled(g)
    assert not BED.at(g)["n"] and not BED.offer(g)


def test_it_feels_you_from_the_first_turn_and_comes_home(empty):
    _, g, note, a, bed = empty
    lie(g, a, 1)
    felt = next(f for f in g.fx if f["t"] == "bed")
    assert felt["what"] == "felt" and "comes home" in felt["say"]
    if BED.shut_out(g, a, bed):
        assert g.behind[0][0] is a and g.behind[0][1] >= STAY
    else:
        assert wits(a)["pin"] == bed and wits(a)["how"] == "bed"


def test_dust_in_its_head_keeps_it_from_feeling_it(empty):
    _, g, note, a, bed = empty
    g.sense.forget(g, a, 5)
    BED.settled(g)
    assert BED.at(g)["n"] == 1 and not any(f["t"] == "bed" for f in g.fx) and wits(a)["pin"] != bed and wits(a)["how"] != "bed"


def test_what_the_page_says_before_is_what_comes(empty):
    s, g, note, a, bed = empty
    key, verb, arg, words, hot = BED.offer(g)[0]
    assert (verb, hot) == ("wait", True) and g._title(note) in words and f"{STAY} turns" in words and "No power, no life" in words
    assert "no power and no life" in BED.card(g, a)
    b = next(b for b in s.state()["toys"]["bed"]["beds"] if tuple(b["at"]) == bed)
    assert b["out"] and not b["has"] and b["of"] == STAY and b["far"] == BED.steps(g, a, bed)
    a.burden = "mirror"
    assert bed not in BED.beds(g) and not BED.offer(g)      # a burden is to be beaten, not slept away


def test_the_blind_do_not_hear_you_lie_still_and_eyes_see_you(keeper):  # noqa: F811
    for kind, counts in (("echo", True), ("golem", False), ("shade", False)):
        g, a, (x, y) = keeper(kind, at=6)
        g.player.x, g.player.y = a._home = x, y
        g._look()
        for _ in range(2):
            g.wait()
        assert BED.beds(g)[x, y][1] is a and (BED.at(g)["n"] > 0) is counts, kind


@pytest.mark.parametrize("kind", ["shade", "golem", "echo"])
def test_against_what_feels_you_through_walls_there_is_dust_thrown_from_the_bed_while_it_is_open(keeper, kind):  # noqa: F811
    from web.toys import TOYS
    from web.toys.brews import MAKES
    brews = next(t for t in TOYS if t.name == "brews")
    g, a, (x, y) = keeper(kind, at=5, still=False)
    a.x, a.y, a.wind, a.open = x + 5, y, None, 4              # it has just struck, and stands there open
    g.player.x, g.player.y = a._home = x + 1, y
    wits(a).update(pin=None, lost=False)
    BED.at(g).update(me=(x + 1, y), n=0)
    note = BED.beds(g)[x + 1, y][0]
    assert ("dust" in BED.card(g, a)) == (kind == "shade")
    g.relit = 9
    g.system("salvage").inventory(g).add({"scrap": MAKES["dust"][1]})
    brews.do(g, ["dust", a.x, a.y])
    assert note not in g.lit
    g.wait()
    g.wait()
    assert g.opened_by.get(note) == "bed", spot(a)


def test_it_moves_in_with_a_neighbour_its_note_links_to_and_not_for_ever_after_you(empty):
    _, g, note, a, bed = empty
    lie(g, a)
    links = g.m["graph"]["nodes"][note]["neighbors"]
    assert a.guest in links and a.guest in g.holders and a._home in g._room(a.guest) and gap(a._home, BED.of(g.holders[a.guest])) > 1
    assert g.keeps(a) and note not in {n for n, _ in BED.beds(g).values()}
    for _ in range(60):
        if not a.awake:
            break
        g.wait()
    assert not a.awake and gap(spot(a), a._home) <= 1
    a.hp = a.max_hp - 5
    g.wait()
    assert a.hp == a.max_hp - 5                    # it has nowhere to mend


def test_when_that_room_lights_too_it_goes_on_and_never_stays_on_lit_ground(empty):
    _, g, note, a, bed = empty
    lie(g, a)
    g._rest(a)
    seen = set()
    while a.guest:
        seen.add(a.guest)
        assert len(seen) < 99 and spot(a) in g._room(a.guest)
        host = g.holders[a.guest]
        g._relight(a.guest, spot(host))
        g.actors.remove(host)
        BED.turn(g)
        assert spot(a) not in g._town_tiles and a.guest not in seen
    assert a._home is None and a in g.actors and not a.awake
    had = sum(g.boons.values())
    g.kill(a, "struck down")                      # and it is worth going after
    assert g.taken[note] == 1 and sum(g.boons.values()) == had + 1


def test_it_still_comes_after_you_while_it_has_you(empty):
    _, g, note, a, bed = empty
    lie(g, a)
    wits(a).update(pin=None, lost=False)
    far = g._reach(spot(a))
    g.player.x, g.player.y = next(c for c in sorted(far) if gap(c, spot(a)) == 3)
    assert not g.loses(a)
    g.player.x, g.player.y = next(c for c in sorted(far) if gap(c, spot(a)) == LEASH + 1)
    assert g.loses(a)


@pytest.fixture
def house(play):  # noqa: F811
    """A keeper that holds a room behind a door, or skip: (game, its room, it, its bed, the square before the door, the square behind it)."""
    for name in ("world", "world_forest"):
        try:
            g = play(name).game
        except FileNotFoundError:
            continue
        for rid in sorted(g.lands):
            if g.lands[rid]["still"]:
                continue
            g._go("land:" + rid)
            for bed, (n, a) in sorted(BED.beds(g).items()):
                front = next((p for p, to in g.steps.items() if to in g._room(n) and p[1] < g.level.below), None)
                if front and bed[1] >= g.level.below:
                    g.actors[:] = [o for o in g.actors if o is a or g.keeps(o)]
                    return g, n, a, bed, front, g.steps[front]
    pytest.skip("no house here")


def test_one_that_is_outside_is_not_in_its_bed_when_you_go_in_and_the_door_counts_its_steps(house, monkeypatch):
    g, note, a, bed, front, mat = house
    far = g._reach((front[0], front[1] + 1))
    a.x, a.y = next(c for c in sorted(far, key=lambda c: (abs(far[c] - 9), c)) if c not in g._room(note) and c not in g.steps and c not in g._gates and c[1] < g.level.below and g.actor_at(*c) is None)
    out = spot(a)
    a.awake, a.guarded = True, True
    monkeypatch.setattr(type(g.sense), "senses", lambda *_: "")
    wits(a).update(pin=out, lost=False)
    g.player.x, g.player.y = front[0], front[1] + 1
    g._cross(mat)
    assert a.awake and spot(a) == out and BED.shut_out(g, a, spot(g.player))
    g.player.x, g.player.y = bed
    BED.at(g)["me"] = bed
    BED.settled(g)
    who, n, at, _ = g.behind[0]
    assert who is a and at == mat and n == g._reach(out)[mat]
    for _ in range(n):
        BED.at(g)["n"] = 0                         # as if you did something else there
        wits(a).update(blank=99)
        g.wait()
    assert spot(a) in g._room(note) and not g.behind


def test_whoever_is_out_there_and_gives_up_comes_in_by_the_door_and_not_by_a_miracle(house, monkeypatch):
    g, note, a, bed, front, mat = house
    monkeypatch.setattr(type(g.sense), "senses", lambda *_: "")
    a.x, a.y, a.awake, a.guarded = front[0], front[1] + 1, True, True
    wits(a).update(pin=None, lost=True)
    g.player.x, g.player.y = mat
    BED.settled(g)
    assert spot(a) != bed and [b[0] for b in g.behind] == [a]


@pytest.mark.parametrize("off,late", [(2, True), (6, False)])
def test_the_offer_says_when_it_would_have_you_first(keeper, off, late):  # noqa: F811
    g, a, (x, y) = keeper("echo", at=6)
    a.x = x + off
    g.player.x, g.player.y = a._home = x, y
    wits(a).update(pin=spot(a), lost=False)
    BED.at(g).update(me=(x, y), n=0)
    g.run = 0
    _, _, _, words, hot = BED.offer(g)[0]
    assert ("it would have you before that" in words) is late and hot is not late
