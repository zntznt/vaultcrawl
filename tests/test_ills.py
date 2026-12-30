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


@pytest.mark.parametrize("seed", range(6))
def test_all_of_them_at_once(play, seed):  # noqa: F811
    """Play at random with an injury in every part, a new set every few turns: nothing breaks, the price the page gives is the one paid,
    a step it calls safe is safe, and the same keys give the same run."""
    import json
    import random

    from web.serve import DIRS

    def run():
        s, dice, out = play(), random.Random(seed), []
        for n in range(90):
            g = s.game
            if not g.alive:
                break
            f = body.TOYS[0]().of(g)
            if n % 15 == 0:
                for q in PARTS:
                    if q in f["ill"]:
                        body.TOYS[0]().heal(g, q, "")
                    body.TOYS[0]()._harm(g, f, q, 1 << dice.randrange(6))
                g.system("salvage").inventory(g).add({"scrap": 3})
            g.player.hp, g.sparks = g.player.max_hp, max(1, g.sparks)
            st = s.state()
            json.dumps(st)
            can = [(o[1], o[2]) for o in st["can"] if o[1] == "use" and o[2][0] == "body"]
            can += [("use", ["body", [k, *w[0]]]) for k, i in st["toys"]["body"]["ills"].items() for w in i.get("ways") or ()]
            can += [("toss", t[0]) for t in st["throws"]]
            here, turn, g.fx = (g.player.x, g.player.y), g.turn, []
            if can and dice.random() < .5:
                s.act(*dice.choice(can))
            elif st["safe"] and dice.random() < .7:
                x, y = dice.choice(st["safe"])
                key = next((k for k, d in DIRS.items() if d == (x - here[0], y - here[1])), None)
                s.act("move", key) if key else s.act("wait")
                assert not any(e["t"] == "hit" and e["b"] == g.player._tag for e in g.fx)
            else:
                s.act("wait")
            sums(g)
            assert g.turn >= turn and (g.fair() or not g.alive)
            out.append(((g.player.x, g.player.y), g.player.hp, sorted(g.marks), sorted((q, i["what"], i["bad"]) for q, i in f["ill"].items())))
        return out

    first = run()
    assert len(first) > 20 and first == run()
