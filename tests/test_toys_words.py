"""A dark room's own words: they lie where one can come without waking whoever sleeps there, they tell what wins it, and they are worth one step and never the last."""
import json
from collections import deque

import pytest

from tests.test_relight import EXAMPLES, play  # noqa: F401
from tests.test_toys_allies import attacks, pair  # noqa: F401
from vaultcrawl.bake import bake
from web.marks import ORTH
from web.relight import LAND
from web.serve import Session, tag
from web.toys import TOYS
from web.toys.allies import TEMPERS, need

WORDS, ALLIES = (next(t for t in TOYS if t.name == n) for n in ("words", "allies"))


@pytest.fixture
def lands(play, monkeypatch):  # noqa: F811
    """Every land of a world, one after the other, on which nobody comes by on their own account."""
    for t in TOYS:
        if t.name in ("hunters", "life", "country"):
            monkeypatch.setattr(t, "turn", lambda g: None)

    def each(name="world"):
        g = play(name).game
        for r in [r for r in g.m["regions"] if not r["still"]]:
            g._go(LAND + r["id"])
            yield g
    return each


def lie(g):
    return {c: n for c, n in WORDS.at(g).items() if isinstance(c, tuple)}


def put(g, c):
    g.player.x, g.player.y = c
    g.marks.clear()
    g.run = 0


def test_they_lie_in_the_dark_room_they_are_about_and_nowhere_in_the_way(lands):
    some = 0
    for name in ("world", "world_v2", "world_mega"):
        for g in lands(name):
            assert not g.system("marginalia").ground and len(lie(g)) <= 2
            for c, n in lie(g).items():
                some += 1
                assert c in g._room(n) and g.level.walkable(*c) and c not in g.rigs and c not in g.loads and c not in g._gates and c not in {*g.steps, *g.sills.values()}
                assert not any(c in t.solid(g) for t in TOYS) and not WORDS.stirs(g, g.holders[n], c)
    assert some >= 6


@pytest.mark.parametrize("name", ["world", "world_v2"])
@pytest.mark.parametrize("which", [0, 1])
def test_one_who_walks_gets_there_without_waking_it(lands, name, which):
    for g in lands(name):
        for c, n in [*lie(g).items()][which:which + 1]:
            a, room = g.holders[n], g._room(n)
            g.actors[:] = [a]
            quiet, came, todo = {t for t in room if g.level.walkable(*t) and not WORDS.stirs(g, a, t)}, {c: None}, deque([c])
            while todo:                            # from the words back to the way in
                t = todo.popleft()
                if t in g.sills.values() or any((q := (t[0] + i, t[1] + j)) not in room and g.level.walkable(*q) for i, j in ORTH):
                    break
                for i, j in ORTH:
                    if (q := (t[0] + i, t[1] + j)) in quiet and q not in came:
                        came[q] = t
                        todo.append(q)
            put(g, t)
            while (to := came[g.player.x, g.player.y]) and not a.awake:
                g.wait()                           # whoever stands still between two steps is not running
                g.try_move(to[0] - g.player.x, to[1] - g.player.y)
                assert (g.player.x, g.player.y) == to
            assert not a.awake and c not in lie(g) and WORDS.at(g)["had"][n][0]


def test_nobody_is_told_before_and_then_it_is_on_the_page(lands):
    g = next(lands())
    c, n = sorted(lie(g).items())[0]
    a, known = g.holders[n], {c, (g.holders[n].x, g.holders[n].y)}
    said = lambda: json.dumps([t.show(g, known) for t in (WORDS, ALLIES)])
    assert WORDS.show(g, known) == dict(lie=[[*c, a.score[0][1]]], have=[]) and TEMPERS[a.temper][1] not in said()
    logged = len(g.messages)
    put(g, c)
    WORDS.entered(g, c)
    assert WORDS.show(g, known)["have"] == [[tag(a), a.temper, WORDS.at(g)["had"][n][0], TEMPERS[a.temper][1], need(a) > 1, ""]] and not WORDS.show(g, known)["lie"]
    assert len(g.messages) == logged and all("say" not in f for f in g.fx)      # no line on the screen
    assert WORDS.show(g, set()) is None


def test_awake_it_has_them_about_it_and_asleep_again_they_lie_there_again(lands):
    g = next(lands())
    c, n = sorted(lie(g).items())[0]
    a = g.holders[n]
    a.awake = True
    WORDS.entered(g, c)
    assert not WORDS.at(g)["had"] and not WORDS.lies(g, c) and WORDS.show(g, {c, (a.x, a.y)}) is None
    a.awake = False
    assert WORDS.lies(g, c)
    WORDS.brings(g, c)                             # from afar, with a hand
    assert n in WORDS.at(g)["had"]


def test_the_rule_of_a_burden_comes_with_them(lands):
    g = next(lands())
    c, n = sorted(lie(g).items())[0]
    a = g.holders[n]
    a.burden = "bell"
    WORDS.entered(g, c)
    WORDS.entered(g, c)
    assert g.heavy_known.count("bell") == 1 and WORDS.show(g, {(a.x, a.y)})["have"][0][5]


def knows(p):
    p.a.source = "its note"
    p.g.holders["its note"] = p.a
    WORDS.at(p.g).setdefault("had", {})["its note"] = ["Words.", False]
    return p


def test_said_back_they_are_one_step_and_only_once(pair):  # noqa: F811
    p = knows(pair("hungry", danger=3))
    p.g.held = 0
    assert ALLIES.strike(p.g)[0] == ["e", "use", ["allies", "back"], "Say its own words back to Friend: 2 more and it is yours", False]
    turn = p.g.turn
    p.t.do(p.g, "back")
    assert p.a.won == 1 and p.g.held == 0 and p.g.turn == turn + 1 and "back" not in p.offers() and "feed" in p.offers()
    p.t.do(p.g, "back")
    assert p.a.won == 1


def test_never_the_last_step_and_only_right_beside_it(pair):  # noqa: F811
    p = knows(pair("proud"))
    assert "back" not in p.offers()                # one step wins it, and that one is not said
    p = knows(pair("hungry"))
    p.a.won = 1
    assert "back" not in p.offers()
    p.a.won, p.a.x = 0, p.a.x + 1
    assert "back" not in p.offers()
    p = pair("hungry")
    assert "back" not in p.offers()                # and nobody says what they have not read


def test_said_as_its_attack_goes_off_beside_you_both_count(pair):  # noqa: F811
    p = knows(pair("shy"))
    assert p.offers()["back"][3].endswith("1 more and it is yours")
    attacks(p, (p.x + 2, p.y + 1))
    assert p.offers()["back"][3].endswith(": it is yours") and p.offers()["back"][4]
    p.t.do(p.g, "back")
    assert p.g.ally is p.a


@pytest.mark.parametrize("body", ["", "One line only.", "---\ntags: []\n---\n\n"])
def test_any_notes_will_do_and_the_hidden_stay_hidden(tmp_path, monkeypatch, body):
    monkeypatch.setenv("HOME", str(tmp_path))
    vault = tmp_path / "notes"
    vault.mkdir()
    for i in range(9):
        (vault / f"Shelf {i}.md").write_text(f"{body}\n" + (f"[[Shelf {(i + 1) % 9}]] and Zqhidden Garden [[Zqhidden Garden]]\n" if body else ""), encoding="utf-8")
    (vault / "Zqhidden Garden.md").write_text("#private\nzqsecret\n", encoding="utf-8")
    bake(str(vault), str(tmp_path / "w.json"))
    runs = []
    for _ in range(2):
        g = Session(str(tmp_path / "w.json"), str(vault), "exploiter", False).game
        got = []
        for r in [r for r in g.m["regions"] if not r["still"]]:
            g._go(LAND + r["id"])
            for c in sorted(lie(g)):
                WORDS.entered(g, c)
            got.append(sorted(WORDS.at(g)["had"].items()))
        runs.append(got)
    assert runs[0] == runs[1] and any(runs[0]) and all(line for land in runs[0] for _, (line, _) in land) and "zq" not in json.dumps(runs).lower()
