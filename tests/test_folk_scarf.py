"""The little one with the scarf: what is on the end of it is the prize, whoever stands on it has won, and a creature is somebody to play tag with."""
from types import SimpleNamespace as N

from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401
from web.folk import PEOPLE, mind
from web.marks import FIRE, WATER
from web.relight import tag
from web.toys import life


def put(w, x, y, e=FIRE):
    c = w.me[0] + x, w.me[1] + y
    assert w.lay(c, e)
    return c


def foe(g, w, x, y, hp=20):
    a = N(x=w.me[0] + x, y=w.me[1] + y, hp=hp, max_hp=hp, awake=True, allegiance="monster", faction=None, is_boss=False, kind="", name="the Echo", open=0, wind=None, source=None,
          is_player=False, danger=1, score=[("ring", 0)], small=True)
    tag(a)
    g.actors.append(a)
    return a


def test_she_drags_a_crystal_somewhere_else_and_leaves_it_there(scene):  # noqa: F811
    g, w, (f,) = scene(("scarf", -4, -3))
    c = put(w, -3, -3)
    for _ in range(40):
        turn(g)
        if f.get("dull"):
            break
    assert c not in w.shards and len(w.shards) == 1 and g.level.bodies[min(w.shards)] == FIRE and min(w.shards) in f["dull"]


def test_you_win_what_she_drags_by_standing_on_it(scene):  # noqa: F811
    g, w, (f,) = scene(("scarf", 2, 0))
    c = put(w, 1, 0)
    f.update(tow=c, what=FIRE, goal=(w.me[0] + 4, w.me[1]), n=0, late=0, stuck=0)
    g.player.x, g.player.y = c
    turn(g)
    assert not f["tow"] and c in w.shards and mind(g, "scarf")["you"] == 1


def test_the_rat_plays_without_having_been_told(scene):  # noqa: F811
    g, w, (f, rat) = scene(("scarf", -3, 1), ("rat", 2, -3))
    rat["far"] = rat["home"]
    put(w, -4, 1, WATER)
    seen = []
    for _ in range(60):
        g.fx = []
        turn(g)
        seen += [e["what"] for e in g.fx if e["t"] == "life"]
    assert "hook" in seen and ("got" in seen or "steal" in seen)


def test_a_creature_is_after_her_and_not_after_you_until_you_strike_it(scene):  # noqa: F811
    g, w, (f,) = scene(("scarf", 2, 0))
    a = foe(g, w, 4, 0)
    turn(g)                                    # she looks, and then she does it
    assert f["eye"] and g.prey(a) == w.me
    turn(g)
    assert g.prey(a) == f["at"] != w.me
    a.hp -= 1
    g.blows += 1
    turn(g)
    assert g.prey(a) == w.me and g.turn < f["again"]


def test_she_steps_off_before_it_goes_off_but_not_twice_running(scene):  # noqa: F811
    g, w, (f,) = scene(("scarf", 2, 0))
    g.last, g.went, g.shown, was = {}, {}, None, f["at"]
    boom = lambda: LIFE.blown(g, {f["at"]: (5, 1, 0, False)})
    boom()
    assert f["at"] != was and not f.get("hurt")
    boom()
    assert f["hurt"]
    g.turn += 5
    f["leapt"] = g.turn
    boom()
    assert f not in LIFE.at(g)["folk"] and "scarf" not in g.__dict__.get("folk_gone", ())      # off, not dead


def test_the_dare_is_for_a_friend_and_does_what_it_says(scene):  # noqa: F811
    g, w, (f,) = scene(("scarf", 1, 0))
    a = foe(g, w, 4, 0)
    f["again"] = 99                            # no whims of her own
    assert not offers(g)
    mind(g, "scarf")["you"], f["again"] = 2, 0
    words, o = next((k, o) for k, o in offers(g).items() if "Dare" in k)
    assert "8 turns" in words and a.name in words
    o[5]()
    n = 0
    while True:
        g.turn += 1
        w2 = life.Turn(g, LIFE.at(g)).begin()
        PEOPLE["scarf"].danger(w2, f, [a])
        if g.prey(a) == w.me:
            break
        n += 1
    assert n == 8 and not any("Dare" in k for k in offers(g))


def test_hurt_she_goes_to_the_tailor_and_crossed_she_takes_what_lies_round_you(scene):  # noqa: F811
    g, w, (f, tailor) = scene(("scarf", -3, 0), ("tailor", 3, 3))
    f["hurt"], far = 1, w.gap(f["at"], tailor["at"])
    PEOPLE["scarf"].live(w, f)
    assert w.gap(f["at"], tailor["at"]) < far
    g, w, (f,) = scene(("scarf", -3, 0))
    c = put(w, -1, 0)
    mind(g, "scarf")["you"] = -1
    for _ in range(8):
        PEOPLE["scarf"].danger(w, f, [])
    assert c not in w.shards and min(w.gap(n, w.me) for n in w.shards) > 1


def test_same_moves_same_end(scene):  # noqa: F811
    ends = []
    for _ in range(2):
        g, w, folk = scene(("scarf", -3, 1), ("rat", 2, -3), ("moth", 3, 3))
        for f in folk[1:]:
            f["far"] = f["home"]
        put(w, -4, 1), put(w, 3, 0, WATER)
        for _ in range(50):
            turn(g)
        ends.append((sorted(w.shards), [(f["k"], f["at"]) for f in folk]))
    assert ends[0] == ends[1]
