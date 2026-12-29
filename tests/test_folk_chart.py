"""The man with the map: the ground is made to fit what he drew, and a folded map folds the ground."""
import copy
from types import SimpleNamespace

from tests.folk_kit import offers, scene, turn  # noqa: F401
from web.folk import PEOPLE, mind
from web.marks import CHARGE, FIRE, ICE

CHART = PEOPLE["chart"]


def at(w, x, y):
    return w.me[0] + x, w.me[1] + y


def until(g, ok, most=60):
    for _ in range(most):
        if ok():
            return True
        turn(g)
    return ok()


def lines(g, f):
    return [words for words in offers(g) if words.startswith(("Give him", "Look at his", "Tell him", "Have him"))]


def test_a_crystal_that_is_not_where_he_drew_it_is_put_there(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 2, 0))
    drawn, stray = at(w, 3, 2), at(w, -3, -2)
    f["map"] = [[*drawn, FIRE, 0]]
    w.lay(stray, ICE)
    assert until(g, lambda: drawn in w.shards)
    assert stray not in w.shards and g.level.bodies[drawn] == ICE and len(w.shards) == 1


def test_in_a_hurry_he_draws_it_one_out_and_then_moves_the_crystal(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 2, 0))
    c = at(w, 3, 2)
    w.lay(c, FIRE)
    f["shy"] = 9
    assert until(g, lambda: f.get("map"))
    drawn = tuple(f["map"][0][:2])
    assert w.gap(drawn, c) == 1
    assert until(g, lambda: drawn in w.shards) and c not in w.shards


def test_what_is_marked_on_his_side_is_folded_over_and_told_a_turn_ahead(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 2, 0))
    x, y = f["at"]
    w.mark([(x, y), (x, y + 1)], FIRE, 5, 4)
    was = dict(g.marks)
    turn(g)
    assert f["fold"] and g.marks == was and "crease" in CHART.says(w, f)
    said = {tuple(o[:2]): tuple(o[2:]) for o in CHART.show(w, f)["over"]}
    turn(g)
    assert (x, y) not in g.marks and f["at"] == (x, y)
    assert set(g.marks) == {said.get(c, c) for c in was} and g.fair()
    g.marks.clear()
    w.mark([f["at"]], FIRE, 5, 4)
    turn(g)
    assert not f["fold"], "the paper needs a rest"


def test_he_lays_the_crease_against_a_creature_and_what_it_marks_behind_him_goes_back_to_it(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 1, 0))
    foe = SimpleNamespace(x=w.me[0] + 5, y=w.me[1], awake=True, allegiance="monster", wind=None)
    g.actors.append(foe)
    turn(g)
    x, y = f["at"]
    assert f["fold"] == [x, y, 1, 0] and not g.marks
    w.mark([w.me, (x + 2, y)], FIRE, 5, 2)
    foe.wind = [w.me]
    turn(g)
    assert set(g.marks) == {(x + 2, y)} and g.marks[x + 2, y][0][FIRE] == 10 and foe.wind == [(x + 2, y)]


def test_a_creature_close_by_has_him_run(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 1, 0))
    was = f["at"]
    g.actors.append(SimpleNamespace(x=w.me[0] + 2, y=w.me[1], awake=True, allegiance="monster", wind=None))
    turn(g)
    assert not f["fold"] and f["at"] != was


def test_whoever_steps_onto_him_has_spoiled_the_fold(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 2, 0))
    w.mark([f["at"]], FIRE, 5, 5)
    turn(g)
    assert f["fold"]
    was = dict(g.marks)
    g.player.x, g.player.y = f["at"]
    turn(g)
    assert g.marks == was and not f["fold"]


def test_no_fold_lays_a_mark_on_you_that_goes_off_at_once(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 1, 0))
    w.mark([at(w, 2, 0)], FIRE, 5, 1)
    crease = (*f["at"], -1, 0)
    assert CHART.over(w, crease)(at(w, 1, 0)) == w.me
    w.mark([f["at"]], FIRE, 5, 1)
    assert CHART.after(w, crease) is None and CHART.after(w, crease, True) is None


def test_he_would_sooner_have_the_diver_on_the_clear_side_than_the_tailor(scene):  # noqa: F811
    g, w, (f, diver, tailor) = scene(("chart", 1, 0), ("diver", 3, 0), ("tailor", 3, 1))
    x, y = f["at"]
    w.mark([diver["at"]], FIRE, 5, 4)
    assert CHART.care(w, (x + 2, y, -1, 0)) == 1
    g.marks.clear()
    w.mark([tailor["at"]], FIRE, 5, 4)
    assert CHART.care(w, (x + 2, y, -1, 0)) == -1


def test_the_diver_tells_him_of_a_crystal_he_has_not_seen(scene):  # noqa: F811
    g, w, (f, diver) = scene(("chart", 2, 0), ("diver", 3, 1))
    c = at(w, -3, 3)
    w.lay(c, CHARGE)
    was = mind(g, "chart")["diver"]
    turn(g)
    assert f["map"][0][:3] == [*c, CHARGE]
    turn(g)
    assert mind(g, "chart")["diver"] > was


def test_you_tell_him_of_a_crystal_and_he_brings_it(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 2, 0))
    c = at(w, 4, 3)
    w.lay(c, ICE)
    words, = lines(g, f)
    assert "crystal of ice" in words and "4 steps" in words
    offers(g)[words][5]()
    assert until(g, lambda: w.me in w.shards) and c not in w.shards and g.level.bodies[w.me] == ICE


def test_told_of_one_that_never_was_he_believes_you_less(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 2, 0))
    c = at(w, 4, 3)
    w.lay(c, ICE)
    offers(g)[lines(g, f)[0]][5]()
    w.lift(c)
    assert until(g, lambda: mind(g, "chart")["you"] == -1) and not f["map"]


def test_you_give_him_back_what_is_missing(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 1, 0))
    drawn = at(w, 3, 3)
    f["map"], g.held = [[*drawn, FIRE, 0]], ICE
    offers(g)[lines(g, f)[0]][5]()
    assert g.held is None and mind(g, "chart")["you"] == 1
    assert until(g, lambda: drawn in w.shards)


def test_for_a_friend_he_folds_when_asked_and_does_what_the_words_say(scene):  # noqa: F811
    g, w, (f,) = scene(("chart", 1, 0))
    mind(g, "chart")["you"] = 1
    w.mark([w.me, at(w, 0, 1)], FIRE, 5, 1) or w.mark([w.me, at(w, 0, 1)], FIRE, 5, 2)
    assert not lines(g, f)
    mind(g, "chart")["you"] = 2
    words, = lines(g, f)
    assert "2 marked tiles" in words
    offers(g)[words][5]()
    assert w.me not in g.marks and len(g.marks) == 2 and mind(g, "chart")["you"] == 1


def test_the_same_turns_end_the_same(scene):  # noqa: F811
    ends = []
    for _ in range(2):
        g, w, (f, moon) = scene(("chart", 2, 0), ("moon", -3, 0))
        for i, c in enumerate([(3, 3), (-3, 3), (0, -3)]):
            w.lay(at(w, *c), i)
        for _ in range(40):
            turn(g)
        ends.append(copy.deepcopy((f, sorted(g.loads.items()))))
    assert ends[0] == ends[1]
