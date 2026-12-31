"""The hooks that reach into a fight: what a toy can do there, and that the page is told the truth about it."""
from tests.test_relight import arena, play  # noqa: F401
from web import relight, serve
from web.toys import TOYS, Toy


def test_a_toy_reaches_into_a_fight(play, monkeypatch):  # noqa: F811
    class Probe(Toy):
        name, tile, led, got = "probe", None, 0, None

        def do(self, g, arg):
            self.got = arg
            g.wait()

        def leads(self, g, a):
            self.led += a.allegiance == "monster"
            return False

        def aims(self, g, a):
            return self.tile

        def bears(self, g, n):
            return 0

    t = Probe()
    for m in (relight, serve):
        monkeypatch.setattr(m, "TOYS", [*TOYS, t])
    s = play()
    g = s.game
    turn, life = g.turn, g.player.hp
    s.reply({"do": "use", "arg": ["probe", "x"]})
    assert t.got == "x" and g.turn == turn + 1
    g._wound(None, 9)
    assert g.born(9) == 0 and g.player.hp == life
    foe = next(a for a in g.actors if a.allegiance == "monster" and not a.is_boss)
    assert g.prey(foe) == (g.player.x, g.player.y)
    t.tile = (foe.x + 1, foe.y)
    assert g.prey(foe) == t.tile
    for junk in (None, [], ["probe"], ["nobody", 1], [["probe"], 1], 7):
        s.reply({"do": "use", "arg": junk})


def test_a_toy_shuts_squares_and_hears_of_wounds_and_of_an_attack_that_is_over(play, monkeypatch):  # noqa: F811
    class Probe(Toy):
        name, closed, heard, done = "probe2", set(), [], 0

        def closes(self, g, element):
            return self.closed

        def hurt(self, g, a, n, how):
            self.heard.append((n, how))

        def over(self, g, a):
            self.done += 1

    t = Probe()
    for m in (relight, serve):
        monkeypatch.setattr(m, "TOYS", [*TOYS, t])
    g, a, _ = arena(play)
    a.kind, a.temper, me = "beast", "", (g.player.x, g.player.y)
    a.open = 0
    assert g._inked(a, ("wall", 0), 2)
    whole = set(g.inked)
    t.closed = {me}
    assert g._inked(a, ("wall", 0), 2) and set(g.inked) == whole - {me} != whole
    t.closed = whole
    assert g._inked(a, ("wall", 0), 2) is None
    t.closed = set()
    g._ping(a, 3)
    g._blow(a)
    assert t.heard == [(3, "blast"), (g.might(), "blow")]
    g._lay(a, 0, 2)
    a.commit = 2
    for _ in range(4):
        g.player.hp = 999
        g.wait()
    assert t.done == 1
