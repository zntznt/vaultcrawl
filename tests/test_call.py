"""A keeper calls another: what the card may say of who would come, and the one line that says why a room gave what it gave."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_relight import called, play, until  # noqa: F401
from web.relight import BOONS

HUD = Path(__file__).resolve().parent.parent / "web" / "hud.js"


@pytest.fixture
def two(play):  # noqa: F811
    """A keeper that has called, whoever came, and a way to say what is in their rooms."""
    g = play().game
    a, b = called(g)
    for x in (a, b):
        x.__dict__.pop("burden", None)
    kinds, was = {}, g.subject
    g.subject = lambda note: kinds.get(note) or was(note)
    kinds.update({a.source: "railway", b.source: "bench"})
    return g, a, b, kinds


def fell(g, *foes, how=None):
    g.fx = []
    for foe in foes:
        (how or g._fell)(foe)
    return [f["why"] for f in g.fx if f["t"] == "relit"], g._title(foes[0].source), g._title(foes[-1].source)


def test_the_last_to_fall_copies_the_first_and_says_so(two):
    g, a, b, _ = two
    assert until(g, "answer")
    why, x, y = fell(g, a, b)
    assert why == ["", f"{y} copied Momentum twice, since {x} was lit first."] and g.boons["railway"] == 3


def test_the_other_way_round_it_copies_what_you_had(two):
    g, a, b, _ = two
    assert until(g, "answer")
    g._grant("mirror", 1)
    why, y, x = fell(g, b, a)
    assert why == [f"{y} copied Reflection.", f"{x} gave Momentum twice, since {y} was lit first."]
    assert (g.boons["mirror"], g.boons["railway"]) == (2, 2)


def test_with_nothing_to_copy_it_says_that(two):
    g, a, b, _ = two
    why, y, _ = fell(g, b)
    assert why == [f"{y} had no power to copy and gave Edge."] and g.boons["sword"] == 1


def test_one_that_fell_before_anybody_came_has_no_line(two):
    g, a, b, _ = two
    assert until(g, "call", 2)
    assert fell(g, a)[0] == [""]


@pytest.mark.parametrize("how", ["killed by an ally", "talked round"])
def test_it_is_true_whoever_did_it(two, how):
    g, a, b, _ = two
    assert until(g, "answer")
    if how == "talked round":
        a.allegiance, g.fx = "companion", []
        g.wait()
        assert a.source in g.lit
    else:
        assert fell(g, a, how=lambda foe: g.kill(foe, "struck down", killer=b))[0] == [""]
    assert fell(g, b)[0] == [f"{g._title(b.source)} copied Momentum twice, since {g._title(a.source)} was lit first."]


def test_three_in_a_row_names_the_two_before(two):
    g, a, b, kinds = two
    c = next(o for _, o in sorted(g.holders.items()) if o is not a and o is not b and not getattr(o, "burden", ""))
    kinds[c.source] = "mirror"
    assert until(g, "answer")
    fell(g, a)
    b.bound, c.bound = c, b
    assert fell(g, b, c)[0][1] == f"{g._title(c.source)} gave Reflection three times, since {g._title(a.source)} and {g._title(b.source)} were lit first."


def test_a_burden_is_named_with_or_without_a_tie(two):
    g, a, b, _ = two
    a.burden = b.burden = "root"
    assert until(g, "answer")
    x, y = g._title(a.source), g._title(b.source)
    assert fell(g, a, b)[0] == [f"{x} gave Momentum twice, since a Rooted keeper held it.",
                                f"{y} copied Momentum three times, since a Rooted keeper held it and {x} was lit first."]
    assert [f["n"] for f in g.fx if f["t"] == "relit"] == [2, 3]      # one more for the tie, not double: the card says "power +1"


def test_a_heart_gives_twice_and_says_so(play):  # noqa: F811
    g = play().game
    note, rid = next((n, r) for n, r in sorted(g.hearts.items()) if r != g.last_region)
    g.subject = lambda n: "mirror"
    g.fx = []
    g._relight(note, (g.player.x, g.player.y))
    f = next(f for f in g.fx if f["t"] == "relit" and f["note"] == note)
    assert f["why"] == f"{g._title(note)} gave Reflection twice, since it is the heart of {g.lands[rid]['name']}." and g.boons["mirror"] >= 2


def test_what_a_keeper_gave_you_is_the_last_power_too(two):
    """Prototype says it copies the last power you took. One you were thanked with is one you took."""
    from web.toys import TOYS
    g, a, b, kinds = two
    errands, who = next(t for t in TOYS if t.name == "errands"), g.player
    e = dict(k="fetch", note=a.source, over="", at=None, held=True, hp=0, land=g.land)
    g._grant("mirror", 1)
    g.fx = []
    errands.thanks(g, dict(e, note=b.source), who)
    assert "You get a copy of Reflection:" in [f for f in g.fx if f["t"] == "errands"][-1]["say"] and g.boons["mirror"] == 2
    errands.thanks(g, e, who)
    assert "You get Momentum:" in [f for f in g.fx if f["t"] == "errands"][-1]["say"]
    assert fell(g, b)[0] == [f"{g._title(b.source)} copied Momentum."]


@pytest.mark.skipif(not shutil.which("node"), reason="runs a line of the page's own code")
def test_the_card_knows_what_you_have_seen_and_no_more(play):  # noqa: F811
    s = play()
    g = s.game
    a, b = called(g)
    assert until(g, "call", 2)
    card = next(x for x in s.state()["actors"] if x["calling"])
    assert (card["calls"], card["called"]) == (g._title(b.source), b.source)
    assert all(not x["called"] for x in s.state()["actors"] if not x["calling"])
    line = re.search(r"^const holds = .*$", HUD.read_text(encoding="utf-8"), re.M)[0]

    def says(kind, seen, stands=True):
        gives = [BOONS[kind][0], BOONS[kind][1].format(n=3, k=1, m=2)]
        props = [dict(x=10, y=30, note=b.source, gives=gives, dim=True)] if stands else []
        code = f"const T = 16, idx = () => 0, known = [{seen}], props = {json.dumps(props)}; {line} console.log(JSON.stringify(holds({json.dumps(card)})))"
        return json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
    assert says("bench", 1)[0] == "copies the last power you took"
    assert says("railway", 1)[0] == "Momentum" and "road of fire" in says("railway", 1)[2]
    for hidden in (says("bench", 0), says("railway", 0), says("bench", 1, stands=False)):
        assert hidden == ["not seen yet"]


def test_two_of_one_single_colour_tied_do_not_break_the_page(play):  # noqa: F811
    """Neither has a second element to lend, and the page must be told so and not be left without an answer."""
    s = play()
    g = s.game
    a, b = called(g)
    assert until(g, "answer") and a.bound is b
    s.state()
    for o in (a, b):
        o.kinds, o.score = [2], [(o.score[0][0], 2)]
    assert g.lent(a, 2) is None and s.actor(a)["lent"] == ""
