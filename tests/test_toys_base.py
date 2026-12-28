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
