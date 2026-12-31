"""The horn player: three calls in one order, what they do to whoever hears them, what goes into the horn and comes out, and who thinks what of it."""
import pytest

from tests.folk_kit import LIFE, offers, scene, turn  # noqa: F401
from web.folk import PEOPLE, mind
from web.folk.horn import BREATH, COME, FUSE, GO, HUSHED, LONG, SPENT, UP
from web.marks import FIRE, add
from web.toys import life

H = PEOPLE["horn"]


def beast(g, at, awake=False, home=None):
    """Somebody of the game's own, put here."""
    from web.relight import Actor
    a = Actor(x=at[0], y=at[1], glyph="w", name="a keeper", hp=9, max_hp=9, atk=2, source="nobody", faction="", allegiance="monster")
    g._arm(a, 1)
    a.awake, a._home = awake, home or at
    a.kind = "nothing in particular"
    g.actors.append(a)
    return a


def at(w, i, j):
    return w.me[0] + i, w.me[1] + j


def blow(g, f, call, w=None, **more):
    f.update(call=call, breath=0, n=0, spot=f["at"], **more)
    H.play(w or life.Turn(g, LIFE.at(g)).begin(), f)


def test_come_brings_animals_and_go_sends_them_off(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    hen = life.add(LIFE.at(g), "snail", at(w, -3, 0), rest=0)
    d = w.gap(hen["at"], f["at"])
    blow(g, f, COME)
    near = w.gap(hen["at"], f["at"])
    assert near < d
    blow(g, f, GO)
    assert w.gap(hen["at"], f["at"]) > near


def test_a_keeper_walks_in_its_sleep_wakes_at_up_and_is_sent_home(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    home = at(w, -4, 0)
    a = beast(g, home)
    blow(g, f, COME)
    assert (a.x, a.y) != home and not a.awake
    f["at"] = a.x + 2, a.y
    blow(g, f, UP)
    assert a.awake and a.open > 0
    a.open = a._staggered = 0
    blow(g, f, GO)
    assert (a.x, a.y) == home


def test_in_the_middle_of_an_attack_nobody_listens(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    a = beast(g, at(w, -4, 0), awake=True)
    a.wind = [w.me]
    blow(g, f, COME)
    assert (a.x, a.y) == at(w, -4, 0) and not getattr(a, "_staggered", 0)


def test_he_plays_on_in_a_fight_and_a_blast_is_an_answer(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    f.update(call=COME, breath=BREATH, n=0, blew=g.turn)
    add(g.marks, at(w, -1, 0), FIRE, 3, 5)
    g.yours = set(g.marks)
    turn(g)
    assert f["at"] == at(w, 2, 0) and f["breath"] == BREATH - 1
    g.fx, g.went = [dict(t="boom", tiles=[[*at(w, -1, 0), 3, 1, 0, False]])], {}
    turn(g)
    assert f["on"] == COME and f["n"] == 1 and mind(g, "horn")["you"] == 1


def test_he_does_step_off_a_mark(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    add(g.marks, f["at"], FIRE, 3, 3)
    turn(g)
    assert f["at"] not in g.marks


@pytest.mark.parametrize("you", (0, 2))
def test_what_you_put_into_the_horn_comes_out_under_whoever_hears_it(scene, you):  # noqa: F811
    g, w, (f, cook) = scene("horn", ("cook", 0, 2))
    a = beast(g, at(w, -3, 0))
    mind(g, "horn")["you"], g.held = you, FIRE
    f.update(call=UP, breath=0, spot=f["at"])
    f["at"] = at(w, 1, 0)
    said, do = next((words, o[5]) for words, o in offers(g).items() if "into the horn" in words)
    assert f"Up, his next call, lays {g.force()} fire" in said and ("animals and people" in said) == (you < 2)
    do()
    assert g.held is None and f["e"] == FIRE
    H.play(life.Turn(g, LIFE.at(g)).begin(), f)
    assert g.marks[a.x, a.y][0][FIRE] == g.force() and g.marks[a.x, a.y][1] == FUSE
    assert (cook["at"] in g.marks) == (you < 2) and w.me not in g.marks and f["at"] not in g.marks and "e" not in f


def test_a_hand_in_the_horn_stops_him_and_he_minds(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    next(o[5] for words, o in offers(g).items() if "hand in the horn" in words)()
    for _ in range(HUSHED):
        turn(g)
    assert "on" not in f and mind(g, "horn")["you"] == -1
    assert H.loud(w, f, UP) > 4


def test_who_likes_you_plays_go_when_asked_for_as_long_as_he_says(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    mind(g, "horn")["you"] = 2
    said, do = next((words, o[5]) for words, o in offers(g).items() if "Ask him for Go" in words)
    assert f"for {LONG[GO]} turns" in said
    do()
    blown = 0
    for _ in range(LONG[GO] + 1):
        g.fx = []
        turn(g)
        blown += any(x.get("what") == "call" and x["n"] == GO for x in g.fx)
    assert blown == LONG[GO]


def test_one_of_the_two_in_the_coat_stops_him(scene):  # noqa: F811
    g, w, (f, _) = scene("horn", ("twins", 3, 1))
    turn(g)
    assert f.get("hush") and mind(g, "horn")["twins"] < 0


def test_he_empties_the_horn_and_leaves_no_more_than_three_wet_places(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    g.level.pools.clear()
    for i in range(5):
        f["at"] = at(w, i - 2, 2)
        H.drain(w, f)
    assert g.level.pools == {at(w, i, 2) for i in (0, 1, 2)}


def test_when_somebody_falls_he_plays_go(scene):  # noqa: F811
    g, w, (f, _) = scene("horn", ("cook", 0, 2))
    w.news("fell", None, "cook", at(w, 0, 2))
    turn(g)
    assert f["on"] == GO


def test_the_same_moves_end_the_same(scene):  # noqa: F811
    def run():
        g, w, (f, *_) = scene("horn", ("cook", -3, 2), ("post", 0, 3))
        life.add(LIFE.at(g), "snail", at(w, -2, -2), rest=0)
        for _ in range(60):
            turn(g)
        return [(o["k"], o["at"], o["pose"]) for o in LIFE.at(g)["folk"]], sorted(g.level.pools)
    assert run() == run()


def test_after_playing_go_for_you_he_has_no_breath(scene):  # noqa: F811
    g, w, (f,) = scene("horn")
    mind(g, "horn")["you"] = 2
    next(o[5] for words, o in offers(g).items() if "Ask him for Go" in words)()
    for _ in range(LONG[GO]):
        turn(g)
    assert f["hush"] == SPENT and not offers(g) and "Out of breath" in H.says(w, f)
