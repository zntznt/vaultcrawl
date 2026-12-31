"""What was made apart, used together: the floor still says what will happen, and everything offered works."""
import json
import random

from tests.test_relight import arena, play  # noqa: F401
from tests.test_trade_scribe import scribe  # noqa: F401
from web.marks import Bent, Floor, Law, Stone, forecast, step
from web.toys import TOYS

BEINGS = next(t for t in TOYS if t.name == "beings")


def test_a_ward_throws_fire_into_grass_and_it_walks_on():
    ward = Stone((5, 5), "Ward", 3, frozenset({(4, 5), (6, 5)}), {(4, 5): (6, 5)})
    law, wet = Bent(*Law(), (ward,)), Floor(set(), {}, frozenset({(6, 5), (7, 5), (8, 5)}))
    marks = {(4, 5): ((6, 0, 0, 0, 0, 0), 1, 0)}
    ahead = forecast(marks, wet, law)
    assert [sorted(g) for g in ahead] == [[(6, 5)], [(7, 5)], [(8, 5)]] and ahead[0][6, 5][0] == 12
    marks, wet, gone = step(marks, wet, law)
    assert gone == ahead[0] and (6, 5) not in wet.grass


def test_a_stitch_is_foretold_once_and_works_with_a_ward():
    ends, fire = ((6, 5), (9, 9)), (6, 0, 0, 0, 0, 0)
    marks = {(4, 5): (fire, 1, 0), (9, 9): (fire, 3, 0)}
    ward = Stone((5, 5), "Ward", 3, frozenset({(4, 5), (6, 5)}), {(4, 5): (6, 5)})
    ahead = forecast(marks, set(), Bent(*Law(sewn=(ends,)), (ward,)))
    assert [{t: v[0] for t, v in g.items() if v[0]} for g in ahead] == [{(6, 5): 6, (9, 9): 6}, {}, {(9, 9): 6}]
    assert (6, 5) not in forecast(marks, set(), Law(sewn=(((8, 8), (9, 9)),)))[0]


def test_one_that_has_learned_to_stand_is_not_pulled_either(play):  # noqa: F811
    g, a, _ = arena(play)
    g._arm(a, 2)
    a.x, a.y = g.player.x + 1, g.player.y
    assert g.heft(-1, 0)["kind"] == "pull"
    a.braced = True
    assert g.heft(-1, 0) is None and g.heft(1, 0) is None


def test_the_horn_does_not_lead_what_will_not_be_pulled(play):  # noqa: F811
    for stands in (False, True):
        g, a, (x, y) = arena(play)
        g._arm(a, 2)
        a.x, a.y, a.awake, a.open, a.braced = x + 3, y, True, 99, stands
        g.player.x, g.player.y = x, y
        BEINGS._start(g, "echo", [a])
        g.player.y = y + 1
        BEINGS._lead(g, 0, 1)
        assert (a.x, a.y) == (x + 3, y + (not stands))


def test_the_wind_writes_nothing_for_a_scribe(scribe):  # noqa: F811
    g, a, (x, y) = scribe()
    was = a.next
    g.wait()
    BEINGS._start(g, "drift", [a])
    g.try_move(0, 1)
    assert a.next == was and a.left is None
    BEINGS._end(g)
    g.try_move(0, 1)
    assert a.next != was


def test_g_goes_to_one_place_and_it_is_the_one_that_matters(play, monkeypatch):  # noqa: F811
    s = play()
    for t, hot in ((TOYS[0], False), (BEINGS, True)):
        monkeypatch.setattr(t, "can", lambda g, hot=hot: [["g", "goto", [1, 1 + hot], "Walk", hot]])
    got = [c for c in s.state()["can"] if c[0] == "g"]
    assert len(got) == 1 and got[0][2] == [1, 2]


def test_e_does_one_thing_when_nothing_is_marked_either(play, monkeypatch):  # noqa: F811
    s = play()
    for t in (TOYS[0], BEINGS):
        monkeypatch.setattr(t, "can", lambda g, t=t: [["e", "use", [t.name, 1], t.name, True]])
    got = [c for c in s.state()["can"] if c[1] == "use" and c[3] in (TOYS[0].name, BEINGS.name)]
    assert [c[0] for c in got] == ["e", ""]


def test_everything_at_once_keeps_its_word(play):  # noqa: F811
    """Long walks that take whatever the page offers. Whatever it offers does something, and on every turn that is only waited out,
    what the floor said would go off is what goes off, for exactly that much."""
    used, blasts = set(), 0
    for seed in range(5):
        s, rng = play("world_v2"), random.Random(seed)
        for _ in range(220):
            g = s.game
            if not g.alive or g.won:
                break
            g.player.hp = g.player.max_hp
            st = json.loads(json.dumps(s.state()))
            assert len(st["can"]) <= 5 and sum(c[0] == "e" for c in st["can"]) < 2 and sum(c[0] == "g" for c in st["can"]) < 2
            offers = [c for c in st["can"] if c[1] == "use"]
            if g.marks and rng.random() < .5:
                said = {c: v[0] for c, v in g.ahead()[0].items()}
                s.act("wait", None)
                boom = next((f for f in g.fx if f["t"] == "boom"), dict(tiles=[]))
                assert {(x, y): n for x, y, n, *_ in boom["tiles"]} == said, (seed, g.turn)
                blasts += bool(said)
                continue
            o = rng.choice(offers) if offers and rng.random() < .7 else rng.choice(st["can"]) if st["can"] else [".", "wait", None, "", False]
            turn, said = g.turn, len(g.messages)
            r = s.act(o[1], o[2])
            if r and r.get("menu"):
                s.act(r["menu"]["do"], -1)
            if o[1] == "use":
                used.add(o[2][0])
                assert g.turn > turn or len(g.messages) > said, o
    print(blasts, used)
    assert blasts > 20 and used >= {"brews", "ground", "sigils"}, (blasts, used)
