"""Dog-Eared, Crumbling and Frozen to the Spot: what each takes, what each gives, how it ends, and that the page says so beforehand."""
import random

import pytest

from tests.folk_kit import offers, scene  # noqa: F401
from tests.test_relight import add, play  # noqa: F401
from tests.test_toys_beings import ring  # noqa: F401
from tests.test_toys_body import ill, sums
from tests.test_toys_corners import cage  # noqa: F401
from tests.test_toys_feet import field  # noqa: F401
from tests.test_toys_senses import keeper  # noqa: F401
from tests.test_toys_worth import foe
from web.ills import ILLS
from web.ills.legs import ASH, FAR, TENTH, TOLD
from web.marks import ACID, FIRE, ICE, LIGHT, WATER
from web.relight import BODY, FLY, SHORT, gap
from web.serve import DIRS, Session
from web.toys import TOYS
from web.toys.senses import RUN, wits

BY = dict(dogeared=ACID, crumbling=FIRE, frozen=ICE)


def give(g, key, times=1):
    ill(g, "legs", times, 1 << BY[key])
    assert g.flesh["ill"]["legs"]["what"] == key
    g.at, g.run, g.flesh["calm"] = (g.player.x, g.player.y), 0, False
    return ILLS[key]


def page(g):
    s = Session.__new__(Session)
    s.game = g
    return s


def body(g):
    return BODY.show(g, {(x, y) for x in range(g.level.w) for y in range(g.level.h)})


def paid(g):
    return sum(f["n"] for f in g.fx if f["t"] == "body" and f["what"] == "price")


def me(g):
    return g.player.x, g.player.y


def still(g, a):
    """This one does nothing by itself."""
    a.awake, a.open, a.wind, a.temper, a.burden = True, 999, None, "", ""


# ---------------------------------------------------------------- Dog-Eared
def test_a_straight_step_adds_nothing_and_a_corner_counts_for_two(field):  # noqa: F811
    g, a, (x, y) = field(you=5)
    still(g, a)
    give(g, "dogeared")
    g.heading, runs = (-1, 0), []
    for way in (-1, 0), (0, 1), (0, 1), (1, 0), (1, 0):
        said = body(g)["ills"]["dogeared"]
        straight = said["flat"] and tuple(said["flat"]) == (g.player.x + way[0], g.player.y + way[1])
        was = g.run
        g.try_move(*way)
        runs.append(g.run)
        assert (g.run == was) == bool(straight) and g.run - was in (0, 2)
    assert runs == [0, 2, 2, 4, 4] and body(g)["ills"]["dogeared"]["folds"] == [[x + 4, y, x + 4, y + 1], [x + 4, y + 2, x + 5, y + 2]]
    assert not page(g).run()[1]                       # the page draws those, and not a step too many
    g.wait()
    assert g.run == 0


def test_only_a_blow_with_five_behind_it_presses_the_fold_flat(field):  # noqa: F811
    for run, over in ((FLY, False), (FAR, True)):
        g, a, (x, y) = field(you=2)
        still(g, a)
        give(g, "dogeared")
        g.run = run
        g.try_move(-1, 0)
        assert g.run == 0 and ("legs" not in g.flesh["ill"]) == over
    g, a, (x, y) = field(you=2)
    still(g, a)
    give(g, "dogeared", 3)
    g.run = FAR
    g.try_move(-1, 0)
    assert g.flesh["ill"]["legs"]["bad"] == 3
    sums(g)


def test_where_a_blow_would_send_it_is_where_it_goes(field):  # noqa: F811
    """200 blows, each after a few steps of any kind: the page has said how far it flies, into what, and for how much."""
    g, a, (x, y) = field(you=5)
    dice, seen = random.Random(4), set()
    free = [(x + i, y + j) for i in range(7) for j in range(-2, 3)]
    for _ in range(200):
        still(g, a)
        g.marks, a.hp, a._staggered, a.slammed, g.player.hp = {}, 200, 0, False, g.player.max_hp
        g.level.bodies, g.sown = {}, []
        (a.x, a.y), (g.player.x, g.player.y) = dice.sample(free, 2)
        if "legs" not in BODY.of(g)["ill"]:
            give(g, "dogeared")
        g.at, g.run = me(g), 0
        for _ in range(dice.randrange(6)):
            ways = [d for d in DIRS.values() if (g.player.x + d[0], g.player.y + d[1]) in free and (g.player.x + d[0], g.player.y + d[1]) != (a.x, a.y)]
            g.try_move(*dice.choice(ways))
        if gap(me(g), (a.x, a.y)) != 1:
            continue
        _, _, fly = page(g).run()
        said, w, hp = (fly[0][2] if fly else [a.x, a.y]), g.flies(a), a.hp
        g._blow(a)
        assert [a.x, a.y] == said and hp - a.hp == g.might() + (w["hurt"] if w else 0)
        seen.add((w and w["far"], w and w["stop"]))
        g.wait()
    assert len(seen) > 6, seen


def test_a_straight_walk_is_as_quiet_as_one_step_and_a_corner_is_a_run(keeper):  # noqa: F811
    """Not planned: the blind hear how long you have been running, and straight on you are not."""
    g, a, (x, y) = keeper("golem", at=6)
    heard = {}
    for key in ("", "dogeared"):
        g.player.x, g.player.y, g.heading = x + 1, y, (1, 0)
        BODY.of(g)["ill"].clear()
        if key:
            give(g, key)
        g.at, g.run, heard[key], loud = me(g), 0, [], g.sense.steps
        g.sense.__dict__["steps"] = lambda g: heard[key].append(loud(g)) or heard[key][-1]
        try:
            for way in (1, 0), (1, 0), (1, 0), (0, 1), (-1, 0):
                g.try_move(*way)
        finally:
            del g.sense.__dict__["steps"]
    assert heard[""] == [1, 2, 3, 4, RUN] and heard["dogeared"] == [1, 1, 1, 2, 4]


# ---------------------------------------------------------------- Crumbling
def pace(g, x, y, n):
    """Up and down the same two squares."""
    for _ in range(n):
        g.fx = []
        g.try_move(1 if g.player.x == x else -1, 0)


def test_every_tenth_step_costs_a_life_and_the_last_three_are_counted(field):  # noqa: F811
    g, a, (x, y) = field(you=4)
    still(g, a)
    give(g, "crumbling")
    for n in range(1, 2 * TENTH + 1):
        left = TENTH - (n - 1) % TENTH
        said = body(g)
        assert said["ills"]["crumbling"]["left"] == (left if left <= TOLD else 0) and said["step"] == (left == 1)
        pace(g, x + 4, y, 1)
        assert paid(g) == (left == 1)
        g.fx = []
        g.wait()                                      # and standing about does not count
        assert not paid(g)
    sums(g)


def test_lit_ground_is_easy_on_it(field):  # noqa: F811
    g, a, (x, y) = field(you=4)
    still(g, a)
    give(g, "crumbling")
    g._town_tiles |= {(x + 4, y), (x + 5, y)}
    pace(g, x + 4, y, 12)
    assert ILLS["crumbling"].its(g).get("n", 0) == 0


def test_no_nose_follows_you_over_ash(keeper):  # noqa: F811
    g, a, (x, y) = keeper("hound", at=6)
    scent = g.system("senses").scent
    for ashen in (False, True):
        if ashen:
            give(g, "crumbling")
        scent.clear()
        g.player.x, g.player.y = x + 5, y
        g.at = me(g)
        g.try_move(-1, 0)
        g.try_move(-1, 0)
        a.x, a.y = x + 5, y
        assert (g.sense.trail(g, a) is None) == ashen and scent[x + 4, y][0] > 0
    assert ILLS["crumbling"].ash(g) == {(x + 5, y), (x + 4, y)}
    g.turn += ASH
    assert not ILLS["crumbling"].ash(g)


def test_what_a_creature_marks_on_ash_has_half_its_power_and_blows_it_away(field):  # noqa: F811
    g, a, (x, y) = field("lance", 4)
    g._arm(a, 4)
    a.score, a.awake, a.hp, a.temper, a.shape = [("lance", LIGHT)], True, 200, "", "lance"
    whole = g._inked(a, ("lance", LIGHT), 1)[x + 4, y][0][LIGHT]
    give(g, "crumbling")
    still(g, a)
    pace(g, x + 4, y, 2)
    assert me(g) == (x + 4, y) and ILLS["crumbling"].ash(g) >= {(x + 4, y), (x + 5, y)}
    a.open = 0
    g.wait()
    ahead = g.ahead()[0]
    assert ahead[x + 4, y][0] == ahead[x + 5, y][0] == -(-whole // 2) and ahead[x + 3, y][0] == whole
    hp = g.player.hp
    g.wait()
    assert hp - g.player.hp == -(-whole // 2) and not ILLS["crumbling"].ash(g)


def test_the_tailor_sews_it_up(scene):  # noqa: F811
    g, w, (f,) = scene(("tailor", 1, 1))
    g.fx = []
    give(g, "crumbling")
    next(o[5] for k, o in offers(g).items() if "crumbling" in k)()
    assert "legs" not in g.flesh["ill"] and not [k for k in offers(g) if "crumbling" in k]


def test_water_ends_it_and_grave_it_stays(field):  # noqa: F811
    g, a, (x, y) = field(you=4)
    still(g, a)
    give(g, "crumbling")
    pace(g, x + 4, y, 1)
    g.system("reactions").add_prop(*me(g), "wet")
    g.wait()
    assert "legs" not in g.flesh["ill"] and not BODY.ash(g) and not BODY.at(g).get("ash")
    give(g, "crumbling", 3)
    g.wait()
    assert "legs" in g.flesh["ill"]                   # grave: nothing here ends it


# ---------------------------------------------------------------- Frozen to the Spot
def test_the_first_step_of_a_run_costs_a_life_and_the_next_do_not(field):  # noqa: F811
    g, a, (x, y) = field(you=3)
    still(g, a)
    give(g, "frozen")
    for way, cost in (((1, 0), 1), ((1, 0), 0), ((-1, 0), 0), (None, 0), ((1, 0), 1)):
        g.fx = []
        assert way is None or body(g)["step"] == cost
        g.try_move(*way) if way else g.wait()
        assert paid(g) == cost
    g.actors.remove(a)
    g.wait()
    assert body(g)["step"] == 0                       # nobody is after you
    sums(g)


def test_nobody_pushes_you_onto_a_corner(cage):  # noqa: F811
    g, a, (x, y), c = cage(at=1, fire=9)
    a.x, g.player.x, a.open, a.danger = x + 3, x + 2, 0, 3
    give(g, "frozen")
    g.wait()
    assert me(g) == (x + 2, y) and a.open == SHORT and any(f.get("what") == "firm" for f in g.fx)


def test_a_keeper_cannot_throw_you_out_while_you_stand(play):  # noqa: F811
    from web.toys.heavy import ENOUGH
    heavy = next(t for t in TOYS if t.name == "heavy")
    for stood in (True, False):
        g = play().game
        a = next(a for a in g.holders.values() if getattr(a, "burden", ""))
        g.actors[:], room = [a], set(g._room(a.source))
        g.player.x, g.player.y = here = next(c for c in sorted(room) if g.level.walkable(*c) and c != (a.x, a.y))
        give(g, "frozen")
        assert "stand still" in heavy.warn(g, ENOUGH - 1)
        a.awake, a.stir, a.hp = True, ENOUGH, a.max_hp - 3
        g.at, bad = here if stood else (0, 0), g.flesh["ill"]["legs"]["bad"]
        heavy.throw(g, a)
        assert (me(g) == here) == stood == (a.hp == a.max_hp - 3) == a.awake and (g.flesh["ill"]["legs"]["bad"] == bad) == stood and a.stir == 0


def test_no_water_washes_you_and_the_page_does_not_say_it_would(field):  # noqa: F811
    g, a, (x, y) = field(you=5)
    still(g, a)
    w = {}
    for key in (None, "frozen"):
        if key:
            give(g, key)
        g.at = me(g)
        w[key] = g.goes((x + 4, y), WATER)["me"]
    assert w[None] != (x + 5, y) == w["frozen"]
    g.held = WATER
    hit = g.flung(-1, 0)
    page(g).game.toss(-1, 0)
    g.wait()
    assert hit["me"] == me(g) == (x + 5, y)


def test_fire_under_you_ends_it(field):  # noqa: F811
    g, a, (x, y) = field(you=5)
    still(g, a)
    give(g, "frozen")
    add(g.marks, me(g), FIRE, 1, 1)
    g.wait()
    assert "legs" not in g.flesh["ill"]


def test_who_runs_into_you_runs_into_a_wall_and_the_page_has_said_for_how_much(field):  # noqa: F811
    """200 attacks that end in a run, from anywhere about you, with you standing where you are: what is said of each comes true."""
    met = quiet = 0
    dice = random.Random(9)
    g, a, (x, y) = field("lance", 4)
    free = [(x + i, y + j) for i in range(7) for j in range(-2, 3)]
    for _ in range(200):
        g._arm(a, 1)
        a.score, a.awake, a.hp, a.max_hp, a.temper, a._staggered, a.slammed, a.foot, a.commit = [(dice.choice(("lance", "jab", "wall")), LIGHT)], True, 200, 200, "", 0, False, None, 0
        a.burden, a.wits = "", dict(wits(a), pin=None, lost=False, blank=0, tried=None)
        g.marks, g.signed, g.player.hp, g.trail = {}, {}, g.player.max_hp, type(g.trail)(maxlen=6)
        (a.x, a.y), (g.player.x, g.player.y) = dice.sample(free, 2)
        if "legs" not in BODY.of(g)["ill"]:
            give(g, "frozen")
        g.at = here = me(g)
        g.wait()
        if not g.marks:
            continue
        said, hp = body(g)["ills"]["frozen"]["into"], a.hp
        g.fx = []
        g.wait()
        assert me(g) == here
        crash = [f for f in g.fx if f["t"] == "fly" and tuple(f["into"]) == here]
        assert bool(said) == bool(crash)
        if said:
            (_, *to, n), = said
            assert [a.x, a.y] == to and hp - a.hp == n > 0 and a.slammed
            g.wait()
            assert a.open == SHORT
            met += 1
        else:
            quiet += 1
    assert met > 20 and quiet > 20, (met, quiet)


def test_under_the_umbrella_you_stay_where_you_are(play):  # noqa: F811
    """Not planned: every mark passes under you, and the wind has nothing to take."""
    beings = next(t for t in TOYS if t.name == "beings")
    for key in (None, "frozen"):
        g = ring(play, "drift")[0]
        if key:
            give(g, key)
        g.heading, here = (1, 0), me(g)
        said = beings.words(g, "drift")
        beings.do(g, "drift")
        assert ("wind" in said) == (me(g) != here) == (key is None)


# ---------------------------------------------------------------- all three
@pytest.mark.parametrize("key", BY)
@pytest.mark.parametrize("seed", range(3))
def test_the_page_says_what_every_step_costs(play, key, seed):  # noqa: F811
    s, dice, steps, dear = play(), random.Random(f"{key}{seed}"), 0, 0
    g = s.game
    a = foe(g, 2)
    far = g._reach((a.x, a.y))
    g.player.x, g.player.y = next(c for c in sorted(far, key=lambda c: (far[c], c)) if far[c] == 3)
    for _ in range(70):
        if "legs" not in BODY.of(g)["ill"]:
            give(g, key).its(g)["n"] = TENTH - 2
        g.player.hp = g.player.max_hp
        BODY.of(g)["on"].clear()                    # what an element on you asks is not theirs
        st = s.state()
        if not g.alive or g.won:
            break
        says = st["toys"]["body"]["step"]
        shut = {c for t in TOYS for c in t.solid(g)}
        ways = [k for k, (i, j) in DIRS.items() if g.level.walkable(c := g.player.x + i, d := g.player.y + j) and g.actor_at(c, d) is None and (c, d) not in g.rigs and (c, d) not in shut]
        do = dice.choice(ways + ["wait"] * 2) if ways else "wait"
        turn, had = g.turn, key
        s.act(*(("wait",) if do == "wait" else ("move", do)))
        if g.turn > turn and g.flesh["ill"].get("legs", {}).get("what") == had:
            assert paid(g) == (says if do != "wait" else 0), (do, says)
            assert all(("Costs you" in o[3]) == bool(says) for o in st["can"] if o[1] in ("explore", "goto")), st["can"]
            steps, dear = steps + (do != "wait"), dear + bool(says and do != "wait")
    assert steps > 15 and (dear > 0 or key == "dogeared"), (steps, dear)


def test_every_key_still_does_what_it_says(play):  # noqa: F811
    paths = []
    for key in (None, *BY):
        g = play().game
        g.actors[:] = [a for a in g.actors if a.allegiance == "npc"]
        path = []
        for k in (1, 0), (1, 0), (0, 1), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, -1), (0, 1), (1, 0):
            if key and not BODY.ails(g, key):
                give(g, key)
            turn = g.turn
            g.try_move(*k)
            path.append((g.player.x, g.player.y, g.turn - turn))
        paths.append(path)
    assert all(p == paths[0] for p in paths)


def test_the_same_moves_give_the_same_run(play):  # noqa: F811
    import json
    runs = []
    for _ in range(2):
        s, out = play(), []
        for i, key in enumerate(BY):
            s.game.flesh = None if i == 0 else s.game.flesh
            s.game.__dict__.pop("flesh") if i == 0 else s.game.flesh["ill"].clear()
            give(s.game, key)
            for do in "llkkjhulbn":
                s.act("move", do)
                out.append(json.dumps(s.state()["toys"]["body"], sort_keys=True))
        runs.append(out)
    assert runs[0] == runs[1]
