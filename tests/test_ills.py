"""The frame the injuries of web/ills/ hang in: what brings one, what it is asked, and that it ends. Each has a test file of its own."""
import pytest

from tests.test_toys_body import game, sums  # noqa: F401
from tests.test_relight import play  # noqa: F401
from web.ills import ILLS, Ill
from web.marks import FIRE, Harm
from web.toys import body
from web.toys.body import BROUGHT, INJURIES, PARTS


class Odd(Ill):
    key, part, name, takes, gives, ends, by = "odd", "torso", "Odd", "Waiting costs 1.", "You can hum.", "humming", (FIRE,)

    def begins(self, g):
        self.its(g)["n"] = 1

    def over(self, g):
        g.hummed = self.its(g)["n"]

    def settled(self, g):
        return "You hummed." if self.its(g)["n"] > 2 else ""

    def price(self, g, does):
        return int(does == "still")

    def might(self, g, n):
        return n + 5

    def feels(self, g, n, what):
        return 0 if what == 1 << FIRE else n

    def felt(self, g, n, what):
        g.felt_it = n, what

    def offers(self, g, fight):
        return [[["hum"], "Hum", False]]

    def do(self, g, arg):
        self.its(g)["n"] += 2

    def show(self, g, known):
        return dict(n=self.its(g)["n"])


@pytest.fixture
def odd(game, monkeypatch):  # noqa: F811
    monkeypatch.setitem(ILLS, "odd", Odd())
    monkeypatch.setitem(INJURIES, "odd", ("Odd", "a", "b", "c"))
    monkeypatch.setitem(BROUGHT, ("torso", FIRE), "odd")
    s, g = game
    f = body.TOYS[0]().of(g)
    body.TOYS[0]()._harm(g, f, "torso", 1 << FIRE)
    f["ill"]["torso"]["turn"] = -1
    g.phased = False
    return s, g


def test_the_element_that_did_it_says_which(odd):
    _, g = odd
    assert g.flesh["ill"]["torso"]["what"] == "odd"


def test_it_is_asked_everywhere(odd):
    s, g = odd
    g.actors[:] = []
    g.marks = {}
    assert g.might() == g.player.atk + g.boons["sword"] + 5
    assert g.born(Harm(4, 4, 1 << FIRE)) == 0 and g.born(4) == 4
    g._wound(None, Harm(4, 4, 1 << FIRE), what=1 << FIRE)
    assert g.felt_it == (0, 1 << FIRE)
    g.fx = []
    s.act("wait")
    assert [f["n"] for f in g.fx if f["t"] == "body" and f["what"] == "price"] == [1]      # and the light you stand in may give it back
    st = s.state()
    assert st["toys"]["body"]["ills"] == {"odd": {"n": 1}} and any(o[2] == ["body", ["odd", "hum"]] for o in st["can"])
    s.act("use", ["body", ["odd", "hum"]])
    s.act("wait")
    assert "torso" not in g.flesh["ill"] and g.hummed == 3
    sums(g)


def test_every_injury_there_is_says_everything_and_belongs_somewhere():
    assert all(i.part in PARTS and i.name and i.takes and i.gives and i.ends and i.key == k for k, i in ILLS.items() if k != "odd")
    assert len(BROUGHT) == sum(len(i.by) for i in ILLS.values())
