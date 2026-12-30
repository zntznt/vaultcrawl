"""Folds: rooms whose notes link touch, once there is light on one side."""
import pytest

from tests.test_relight import play  # noqa: F401
from web.marks import add, forecast
from web.relight import LAND
from web.toys import TOYS

FOLDS = next(t for t in TOYS if t.name == "folds")


def folds(g):
    return {c: ends for c, ends in FOLDS.at(g).items() if ends}


@pytest.fixture(params=["world", "world_v2"])
def lands(play, request):  # noqa: F811
    """Every world of a small vault, one after the other."""
    def each():
        g = play(request.param, hall=True).game
        for land in sorted(g.lands):
            g._go(LAND + land)
            yield g
    return each


def test_a_fold_joins_two_rooms_whose_notes_link_and_comes_back(lands):
    some = 0
    for g in lands():
        nodes = g.m["graph"]["nodes"]
        for c, (a, b) in folds(g).items():
            some += 1
            assert b in nodes[a]["neighbors"] or a in nodes[b]["neighbors"]
            out = g.steps[c]
            assert g.level.tiles[out[1]][out[0]] != "#" and out not in g.steps
            back = next(p for p in folds(g) if abs(p[0] - out[0]) + abs(p[1] - out[1]) == 1 and folds(g)[p] == (b, a))
            assert abs(g.steps[back][0] - c[0]) + abs(g.steps[back][1] - c[1]) == 1
    assert some


def test_it_is_shut_until_one_of_the_two_is_lit(lands):
    for g in lands():
        for c, (a, b) in folds(g).items():
            g.lit -= {a, b}
            assert FOLDS.shut(g, c) and not g.level.walkable(*c)
            g.lit.add(b)
            assert not FOLDS.shut(g, c) and g.level.walkable(*c)


def test_you_step_in_and_stand_in_the_other_room(lands):
    for g in lands():
        for c, (a, b) in list(folds(g).items())[:4]:
            g._settle(a)
            g.actors[:] = []
            at = next((x, y) for x, y in FOLDS.at(g) if FOLDS.at(g)[x, y] is None and abs(x - c[0]) + abs(y - c[1]) == 1)
            g.player.x, g.player.y = at
            g.try_move(c[0] - at[0], c[1] - at[1])
            assert (g.player.x, g.player.y) == g.steps[c]


def test_nobody_mistakes_a_fold_for_the_front_door(lands):
    for g in lands():
        assert not set(g.sills) & set(folds(g))


# ---------------------------------------------------------------- one sheet: what goes in at one mouth is out at the other
WAY = {(1, 0): "l", (-1, 0): "h", (0, 1): "j", (0, -1): "k"}


def on(c, way, n=1):
    return c[0] + way[0] * n, c[1] + way[1] * n


@pytest.fixture
def open_fold(play):  # noqa: F811
    """You in a lit room before a fold into a dark one, nobody else about but the keeper over there: (game, your mouth, the way in, its mouth, the way out there, the keeper)."""
    def start(behind=3, beyond=3):
        for world in ("world", "world_v2", "world_hamlet"):
            g = play(world, hall=True).game
            for land in sorted(g.lands):
                g._go(LAND + land)
                for p, (a, b) in sorted(folds(g).items()):
                    if b not in g.holders or g.holders[b].is_boss or getattr(g.holders[b], "burden", ""):
                        continue
                    g.lit.add(a)
                    m, (_, w, o) = next((m, v) for m, v in FOLDS.open(g).items() if v[0] == p)
                    i, j = FOLDS.open(g)[o][1]
                    out = -i, -j
                    here, there = [on(m, w, -k) for k in range(behind)], [on(o, out, k) for k in range(beyond)]
                    for c in here + there:         # nothing lies about on the line
                        g.system("structures").crystals.pop(c, None)
                        g.system("structures").traps.pop(c, None)
                    if all(g.level.walkable(*c) and c not in g.rigs and c not in g.steps for c in here + there) and set(there) <= set(g._room(b)) and not g.level.__dict__.get("ice"):
                        g._settle(a)
                        k = g.holders[b]
                        g.actors[:] = [k]
                        k.wits = None
                        del k.wits
                        g.player.x, g.player.y = here[-1]
                        g._arrive()
                        g._legislate()
                        g._look()
                        return g, m, w, o, out, k
        raise AssertionError("no such fold")
    return start


def lay(g, c, e=0):
    g.system("structures").crystals[c] = 0
    g.level.__dict__.setdefault("bodies", {})[c] = e


def test_a_crystal_shoved_into_a_fold_bursts_on_whoever_is_in_line_beyond_it(open_fold):
    g, m, w, o, out, k = open_fold()
    k.x, k.y = on(o, out)
    lay(g, on(m, w, -1))
    would = g.heft(*w)
    assert would["foe"] is k and would["by"] == m and would["gain"] > 0
    was = k.hp
    g.shove(*w)
    assert k.awake and g.marks.get((k.x, k.y)) and not g.loads.get(m)
    g.wait()
    assert k.hp < was


def test_with_nobody_there_it_comes_to_rest_in_the_other_room(open_fold):
    g, m, w, o, out, k = open_fold()
    k.x, k.y = next(c for c in sorted(g._room(k.source)) if g.level.walkable(*c) and min(abs(c[0] - o[0]), abs(c[1] - o[1])) > 1)
    lay(g, on(m, w, -1))
    g.shove(*w)
    at = next(c for c, e in g.loads.items() if c in {on(o, out, n) for n in range(6)})
    assert at != o and on(m, w, -1) not in g.loads


def test_nothing_goes_through_a_shut_one(open_fold):
    g, m, w, o, out, k = open_fold()
    g.lit.clear()
    assert not FOLDS.open(g) and FOLDS.past(g, m, w) is None
    g._legislate()
    assert not g.law.folds


def test_whoever_is_shoved_out_comes_back_by_the_way_it_went_and_stands_open(open_fold):
    g, m, w, o, out, k = open_fold()
    g.player.x, g.player.y = on(o, out)            # in its own room, and it has the fold at its back
    k.x, k.y = o
    g._rouse(k, dict(pin=None, how="sight"))
    g.shove(-out[0], -out[1])
    assert (k.x, k.y) == m and [b[2] for b in g.behind if b[0] is k] == [o]
    for _ in range(2):
        assert (k.x, k.y) == m and not k.wind
        g.wait()
    assert (k.x, k.y) == o and k.open and k.awake


def test_while_you_stand_before_the_fold_it_stays_out(open_fold):
    g, m, w, o, out, k = open_fold()
    g.player.x, g.player.y = on(o, out)
    k.x, k.y = o
    g.shove(-out[0], -out[1])
    g.try_move(-out[0], -out[1])
    for _ in range(6):
        assert (g.player.x, g.player.y) == o and (k.x, k.y) == m and not g.marks
        g.wait()
    g.try_move(*out)
    g.wait()
    assert (k.x, k.y) == o


def test_a_blow_with_a_run_behind_it_sends_it_out_as_well(open_fold):
    g, m, w, o, out, k = open_fold(beyond=4)
    g.player.x, g.player.y = on(o, out, 2)
    k.x, k.y, k.hp, k.max_hp = *on(o, out), 90, 90
    g.run = 3
    f = g.flies(k)
    assert f["by"] == o and f["to"] == on(m, w, 1 - f["far"] + 1)
    g.try_move(-out[0], -out[1])
    assert (k.x, k.y) == f["to"] and any(b[0] is k for b in g.behind)


def test_a_warden_is_not_put_out(open_fold):
    g, m, w, o, out, k = open_fold()
    k.x, k.y, k.kind = *o, "warden"
    assert FOLDS.past(g, o, (-out[0], -out[1]), k) is None and FOLDS.past(g, o, (-out[0], -out[1])) == (m, (-w[0], -w[1]))


def test_what_goes_off_before_one_mouth_goes_off_before_the_other(open_fold):
    g, m, w, o, out, k = open_fold()
    add(g.marks, m, 0, 5, 1)
    add(g.marks, on(m, w, -1), 1, 5, 2)
    assert g.ahead()[0][o][0] == g.ahead()[0][m][0] > 0
    add(g.marks, m, 0, 5, 2)
    assert (o in g.ahead()[0]) and g.law.folds and forecast({m: ((5, 0, 0, 0, 0, 0), 1, 0), o: ((0, 0, 5, 0, 0, 0), 2, 0)}, set(), g.law)[-1][m][0]      # it does not wear out
    k.x, k.y = o
    was = k.hp
    g.wait()
    assert k.hp < was


def test_a_noise_goes_through_and_whoever_hears_it_strikes_or_looks_there_and_never_comes_out(open_fold):
    """And what it strikes there comes out on your side: it is on the ground before you a turn sooner."""
    g, m, w, o, out, k = open_fold()
    k.x, k.y = on(o, out, 2)
    for c in [c for c in g.loads if c in g._room(k.source)]:
        g.system("structures").crystals.pop(c)
    lay(g, m)
    g._burst(m)
    g.marks.clear()
    g.sown.clear()
    g.wait()
    assert k.awake and k.wits["pin"] == o
    came = struck = False
    for _ in range(4):
        g.wait()
        came |= (k.x, k.y) == o
        struck |= any(o in gone and gone[m][0] == gone[o][0] for gone in g.ahead())
        assert (k.x, k.y) in g._room(k.source)
    assert came or struck


def test_you_step_out_beside_whoever_is_waiting_there(open_fold):
    g, m, w, o, out, k = open_fold()
    g.player.x, g.player.y = m
    k.x, k.y = o
    g._rouse(k, dict(pin=o, how="noise"))
    g.try_move(*w)
    assert (g.player.x, g.player.y) != (k.x, k.y) == o and k.awake and max(abs(g.player.x - o[0]), abs(g.player.y - o[1])) < 3


def test_the_page_is_told_whose_eyes_are_beyond_it(open_fold):
    g, m, w, o, out, k = open_fold()
    seen = lambda: next(f["eyes"] for f in FOLDS.show(g, {on(m, w), m}) if f["at"] == [*on(m, w)])
    k.x, k.y = on(o, out)
    assert seen() == 1
    k.awake = True
    assert seen() == 2
    g.actors.clear()
    assert not seen()


def test_what_is_offered_says_where_it_goes(play, open_fold):  # noqa: F811
    g, m, w, o, out, k = open_fold()
    k.x, k.y = on(o, out)
    lay(g, on(m, w, -1))
    assert g.heft(*w)["by"] == m
    g.player.x, g.player.y = on(o, out)
    k.x, k.y = o
    assert g.heft(-out[0], -out[1])["by"] == o
