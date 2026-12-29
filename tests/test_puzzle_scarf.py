"""A page that wants stamps, and the only one who can move it. It can always be done, by her own rule; and that rule is the same anywhere else."""
import pytest

from tests.folk_kit import scene  # noqa: F401
from tests.test_puzzles import P, ground
from tests.test_relight import play  # noqa: F401
from web.folk import PEOPLE
from web.puzzles import PUZZLES
from web.puzzles.scarf import MOST, Paper, gap, her
from web.toys import TOYS, life

LIFE, TAIL = next(t for t in TOYS if t.name == "life"), PUZZLES["scarf"]


@pytest.fixture
def laid(play, monkeypatch):  # noqa: F811
    """One of them, if this world has room, with nobody else about."""
    monkeypatch.setenv("PUZZLE", "scarf")

    def at(n):
        g, o = ground(play, "scarf", n)
        if o:
            LIFE.at(g)["folk"][:] = [her(g)]
            LIFE.at(g)["due"] = 1 << 30        # and no weather: she goes round whatever falls
            g.actors[:] = [a for a in g.actors if a is g.player]
        return g, o
    return at


def step(g, to=None):
    """A turn of the two of them, and of nobody else."""
    s = LIFE.at(g)
    g.turn += 1
    if to:
        g.player.x, g.player.y = to
    LIFE.turn(g)
    P.turn(g)
    LIFE.entered(g, (g.player.x, g.player.y))
    return s


def on_paper(g, o):
    cut = {c for x, y in o["tiles"][:1] for i in range(-24, 25) for j in range(-24, 25) for c in [(x + i, y + j)] if g.level.walkable(*c)}
    return Paper(cut, o["home"], frozenset(o["stamps"]))


def test_it_can_be_done_as_it_was_laid_and_the_ground_does_what_the_paper_said(laid):
    done = 0
    for n in range(4):
        g, o = laid(n)
        if not o:
            continue
        paper, f = on_paper(g, o), her(g)
        for hook in paper.steps(o["start"], o["start"]):
            TAIL.undo(g, o)
            way = paper.best(hook, o["start"], paper.near(o["cord"], o["start"]), MOST[o["hard"] - 1])
            assert way, "from there it cannot be done"
            g.player.x, g.player.y = way[0]
            f["at"] = hook
            step(g)
            assert f["tow"] == o["start"]
            for to in way[1:]:
                step(g, to)
            assert o["done"], "she did not do what she did on paper"
            o["done"] = False
            done += 1
    assert done > 4


def test_left_to_it_she_never_brings_it_home_with_all_of_them(laid):
    for n in range(4):
        g, o = laid(n)
        if not o:
            continue
        g.player.x, g.player.y = o["cord"]
        for _ in range(40):
            step(g)
        assert not o["done"] and TAIL.moved(g, o) and "home without" in TAIL.says(g, o)


def test_the_cord_puts_it_all_back_and_gives_a_new_page_for_one_that_is_gone(laid):
    g, o = next(q for q in map(laid, range(4)) if q[1])
    s, was = LIFE.at(g), TAIL.shows(g, o)
    g.player.x, g.player.y = o["cord"]
    for _ in range(14):
        step(g)
    s["drops"][:] = []                         # and then somebody took it
    assert TAIL.lies(g, o) is None and P.corded(g) is o
    TAIL.undo(g, o)
    assert TAIL.shows(g, o) == was and not TAIL.moved(g, o) and sum(d["k"] == "page" for d in s["drops"]) == 1


def test_nobody_plays_with_it_while_you_are_not_there(laid):
    g, o = next(q for q in map(laid, range(4)) if q[1])
    far = g._reach(o["cord"])
    g.player.x, g.player.y = min((c for c in far if c not in o["tiles"] and 3 <= min(gap(c, t) for t in o["tiles"]) <= 5), key=lambda c: (far[c], c))
    for _ in range(25):
        step(g)
    assert not TAIL.moved(g, o)


def test_it_says_so_when_she_will_not_play(laid):
    g, o = next(q for q in map(laid, range(4)) if q[1])
    her(g)["hurt"] = 1
    assert "torn" in TAIL.says(g, o)
    LIFE.at(g)["folk"][:] = []
    assert "not in this world" in TAIL.says(g, o)
    for _ in range(3):
        step(g)


def test_out_in_the_open_she_goes_round_you_just_the_same(scene):  # noqa: F811
    """No page laid out, no stamps, no fence: a piece of scrap. Beside her you turn her, and only while you are on the move."""
    def after(ran):
        g, w, (f,) = scene(("scarf", 2, 0))
        x, y = w.me
        w.drop((x + 3, y), "scrap", 90)
        f.update(tow=(x + 3, y), what="scrap", goal=(x - 6, y), n=0, late=0, stuck=0)
        w.run = int(ran)
        was = w.gap(f["at"], w.me)
        PEOPLE["scarf"].play(w, f)
        return was, w.gap(f["at"], w.me)
    assert after(True)[1] >= 2 and after(False)[1] == 1


def test_the_cord_is_pulled_even_with_somebody_beside_you_who_would_talk(laid, monkeypatch):
    g, o = next(q for q in map(laid, range(4)) if q[1])
    g.player.x, g.player.y = o["cord"]
    LIFE.at(g)["drops"][:] = []
    monkeypatch.setattr(PEOPLE["scarf"], "offers", lambda *a: [(9, "Something else altogether", lambda: None)])
    her(g)["at"] = min((c for c in LIFE.at(g)["floor"] if gap(c, o["cord"]) == 1 and g.level.walkable(*c)))
    said = [q[3] for t in TOYS for q in t.can(g) if q[0] == "a"]
    assert said == ["Pull the cord: all of this goes back to how it was"]
    assert any(t.act(g) for t in TOYS) and any(d["id"] == o["page"] for d in LIFE.at(g)["drops"])


def test_a_silverfish_eats_one_page_and_leaves_you_the_next(laid):
    g, o = next(q for q in map(laid, range(4)) if q[1])
    s = LIFE.at(g)
    fish = life.add(s, "silverfish", o["start"], want=None)
    g.player.x, g.player.y = o["cord"]
    step(g)
    assert TAIL.lies(g, o) is None
    TAIL.undo(g, o)
    her(g)["at"] = o["home"]
    fish["at"] = fish["home"] = o["start"]
    step(g)
    assert TAIL.lies(g, o)


def test_when_somebody_treads_on_it_at_the_start_she_takes_it_again(laid):
    g, o = next(q for q in map(laid, range(4)) if q[1])
    g.player.x, g.player.y = o["cord"]
    f = her(g)
    f["at"] = on_paper(g, o).steps(o["start"], o["start"])[0]
    step(g)
    hen = life.add(LIFE.at(g), "hen", o["start"], want=None)
    PEOPLE["scarf"].won(life.Turn(g, LIFE.at(g)).begin(), f)
    LIFE.at(g)["folk"].remove(hen)
    assert not f["tow"] and not TAIL.moved(g, o)      # so the cord is of no use
    for _ in range(12):
        step(g)
        if f["tow"]:
            break
    assert f["tow"]
