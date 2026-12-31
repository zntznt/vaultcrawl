"""Over a post or a machine: a way of moving, and the way out where no walk is left."""
import json

from tests.test_toys_brews import play  # noqa: F401
from web.marks import FIRE, ORTH, WATER, add
from web.toys import TOYS

VAULT = next(t for t in TOYS if t.name == "vault")


def field(g, thing):
    """You in the open with one thing at your right, and nobody about."""
    g.actors.clear()
    g.marks.clear()
    ok = lambda c: g.level.walkable(*c) and c not in g.steps and c not in g._gates and c not in g.level.grass and c not in g.level.ice
    x, y = next((x, y) for y in range(g.level.h) for x in range(g.level.w) if all(ok((x + i, y + j)) for i in range(-2, 5) for j in range(-2, 3)))
    g.player.x, g.player.y = x, y
    if thing == "post":
        g.level.tiles[y][x + 1] = "#"
        g.level.kept = dict(getattr(g.level, "kept", {}), posts=[(x + 1, y)])
    else:
        g.rigs[x + 1, y] = ["bellows", 2 if thing == "resting" else 0]
    return x, y


def test_walking_into_it_takes_you_over(play):  # noqa: F811
    for thing in ("post", "resting"):
        g = play("world").game
        x, y = field(g, thing)
        turn = g.turn
        g.try_move(1, 0)
        assert (g.player.x, g.player.y) == (x + 2, y) and g.turn == turn + 1, thing
        g.level.tiles[y][x + 3] = "#"              # and a wall is none
        g.try_move(1, 0)
        assert (g.player.x, g.player.y) == (x + 2, y), thing


def test_a_machine_that_is_ready_is_worked(play):  # noqa: F811
    g = play("world").game
    x, y = field(g, "ready")
    g.try_move(1, 0)
    assert (g.player.x, g.player.y) == (x, y)


def test_it_is_the_way_out_where_no_walk_is_left(play):  # noqa: F811
    for thing in ("post", "ready", "resting"):
        s = play("world")
        g = s.game
        x, y = field(g, thing)
        marks = {}
        for c in [(x, y), *((x + i, y + j) for i, j in ORTH), (x - 1, y - 1), (x - 1, y + 1), (x + 1, y - 1), (x + 1, y + 1)]:
            if c != (x + 1, y):
                add(marks, c, FIRE, 5, 1)
        g.marks = marks
        assert not g.fair() and g.knotted() and ["vault", "", (1, 0)] in g.outs(), thing
        e = next(o for o in s.state()["can"] if o[0] == "e")
        assert e[2] == ["vault", "l"] and e[4], e
        life = g.player.hp
        s.act("use", json.loads(json.dumps(e[2])))
        assert (g.player.x, g.player.y) == (x + 2, y) and g.player.hp == life, thing


def test_nothing_a_page_sends_breaks_it(play):  # noqa: F811
    g = play("world").game
    x, y = field(g, "post")
    for arg in (None, "", "q", [], ["l"], 3, "h"):
        VAULT.do(g, arg)
    assert (g.player.x, g.player.y) == (x, y)


def test_what_cornered_you_stays_on_the_post_and_a_shove_sets_it_off(play):  # noqa: F811
    s = play("world")
    g = s.game
    foe = next(a for a in g.actors if a.allegiance == "monster" and not a.is_boss) if any(a.allegiance == "monster" and not a.is_boss for a in g.actors) else next(iter(g.holders.values()))
    x, y = field(g, "post")
    g.marks = {}
    add(g.marks, (x, y), WATER, 5, 1)
    assert VAULT.strike(g)[0][3].endswith("leave the water on it")
    g.try_move(1, 0)
    assert g.loads[x + 1, y] == WATER
    g.actors.append(foe)                           # it comes round to your side, and you push it back against the post
    foe.x, foe.y, foe.hp, foe.max_hp = x + 2, y, 40, 40
    g.player.x, g.player.y = x + 3, y
    w = g.heft(-1, 0)
    assert w["kind"] == "body" and w["foe"] is foe and w["at"] == (x + 1, y)
    assert any("against the post" in o[1] for o in s.state()["shoves"])
    g.shove(-1, 0)
    assert (x + 1, y) not in g.loads and any(m[0][WATER] for m in g.marks.values()) and (g.fair() or g.knotted())


def test_what_clings_to_you_comes_off_on_it(play):  # noqa: F811
    g = play("world").game
    x, y = field(g, "post")
    g.marks.clear()
    from web.relight import BODY
    BODY.of(g)["on"] = {FIRE: 3}
    g.try_move(1, 0)
    assert g.loads[x + 1, y] == FIRE and FIRE not in g.flesh["on"]


def test_a_machine_goes_off_behind_you(play):  # noqa: F811
    g = play("world").game
    x, y = field(g, "ready")
    g.rigs[x + 1, y][0] = "cask"
    assert VAULT.go(g, (1, 0)) and (g.player.x, g.player.y) == (x + 2, y) and g.rigs[x + 1, y][1]


def test_every_machine_you_kick_strikes_back_at_who_cornered_you(play):  # noqa: F811
    """Two squares behind you, in the thick of what is about to go off: E says what it does, that is what it does, and you are clear."""
    from web.places import RIGS
    for kind in RIGS:
        g = play("world").game
        foe = next(iter(g.holders.values()))
        x, y = field(g, "ready")
        g.rigs[x + 1, y][0] = kind
        g.actors.append(foe)
        foe.x, foe.y, foe.hp, foe.max_hp, foe.awake = x - 2, y, 40, 40, True
        for i, j in ((0, 0), (0, 1), (0, -1), (-1, 0), (-1, 1), (-1, -1), (1, 1), (1, -1)):
            add(g.marks, (x + i, y + j), FIRE, 5, 1)
        words, life = VAULT.strike(g)[0][3], g.player.hp
        assert VAULT.go(g, (1, 0)) and g.player.hp == life, kind
        assert foe.hp < 40 and words.endswith(f"behind you: {40 - foe.hp} harm"), (kind, words, foe.hp)


def test_what_you_kicked_never_hurts_you(play):  # noqa: F811
    """Every machine, every way, with the ground wet or dry: stand still where you came down, for as long as anything goes off, and lose nothing."""
    from web.places import RIGS
    kicked = 0
    for kind in RIGS:
        for way in ORTH:
            for wet in (False, True):
                g = play("world").game
                x, y = field(g, "ready")
                del g.rigs[x + 1, y]
                x += 1                             # in the middle of the open ground
                g.player.x, g.player.y = x - way[0], y - way[1]
                g.rigs[x, y] = [kind, 0]
                if wet:
                    g.level.pools |= {(x + i, y + j) for i in range(-2, 3) for j in range(-2, 3)}
                me = g.player.x, g.player.y
                for i, j in ((0, 0), *ORTH):
                    if (c := (me[0] + i, me[1] + j)) != (x, y):
                        add(g.marks, c, FIRE, 5, 1)
                life, kicked = g.player.hp, kicked + bool(VAULT.kick(g, (x, y), (x + way[0], y + way[1]), way))
                assert VAULT.go(g, way)
                for _ in range(6):
                    assert (g.player.x, g.player.y) == (x + way[0], y + way[1]) and g.player.hp >= life, (kind, way, wet)
                    g.wait()
    assert kicked > 48, kicked                     # and that is not because they stand still
