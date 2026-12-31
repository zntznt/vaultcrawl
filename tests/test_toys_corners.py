"""Four squares pay into a corner, and whatever comes onto the corner sets it all off a turn later."""
import json
import random
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_relight import add, arena, lie, play, reader  # noqa: F401
from web.relight import BODY
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, NOTHING, WATER
from web.relight import LAND, Relit
from web.toys import TOYS
from web.trades import TRADES

CORNERS = next(t for t in TOYS if t.name == "corners")
me = lambda g: (g.player.x, g.player.y)
powers = lambda **v: tuple(v.get(k, 0) for k in ("fire", "water", "charge", "ice", "acid", "light"))


@pytest.fixture
def cage(play, monkeypatch):  # noqa: F811
    """You at x + 1, a keeper at x + 3 that stands open, nothing else about, and a corner where you ask for it with the squares south of it."""
    def start(kind="beast", at=4, **kept):
        look = Relit.creature_look
        monkeypatch.setattr(Relit, "creature_look", lambda g, a: (kind, look(g, a)[1]))
        g, a, (x, y) = arena(play)
        g._arm(a, 2)
        a.kind, a.temper, a.awake, a.open, a.hp, a.max_hp = kind, "", True, 9, 200, 200
        g.level.grass, g.level.ice, g.level.pools = frozenset(), {}, set()
        g.system("reactions").props.clear()
        c, have = (x + at, y), CORNERS.at(g)
        have.clear()
        have[c] = dict(four=[c, (c[0] + 1, y), (c[0], y + 1), (c[0] + 1, y + 1)], kept=powers(**kept), paid=[], there=[], off=False)
        return g, a, (x, y), c
    return start


def kept(g, c):
    return CORNERS.at(g)[c]["kept"]


def offers(g):
    return [o for o in CORNERS.strike(g) if o[1] in ("shove", "move")]


def test_each_square_pays_in_once_and_colours_multiply(cage):
    g, a, (x, y), c = cage()
    east, south = CORNERS.at(g)[c]["four"][1:3]
    add(g.marks, east, FIRE, 2, 1)
    g.wait()
    assert kept(g, c) == powers(fire=2) and CORNERS._worth(g, c, kept(g, c)) == 2
    add(g.marks, east, FIRE, 9, 1)                 # it has paid already
    add(g.marks, south, CHARGE, 4, 1)
    g.wait()
    assert kept(g, c) == powers(fire=2, charge=4) and CORNERS.show(g, {c})[0][4] == 12
    for _ in range(20):
        a.open = 9
        g.wait()
    assert kept(g, c) == powers(fire=2, charge=4) and a.hp == 200 and not g.marks      # it stays


def test_a_splash_and_a_charge_through_water_pay_in_as_well(cage):
    g, a, (x, y), c = cage()
    add(g.marks, (c[0] + 2, y + 2), ACID, 3, 1)    # diagonal to the far square: nothing was laid there
    g.wait()
    assert kept(g, c) == powers(acid=3)
    g, a, (x, y), c = cage()
    g.level.pools = {(c[0] + 1, y + 1), (c[0] + 2, y + 1)}
    add(g.marks, (c[0] + 2, y + 1), CHARGE, 3, 1)
    g.wait()
    assert kept(g, c) == powers(charge=3)


def test_a_shove_onto_it_does_what_the_page_says(cage):
    g, a, (x, y), c = cage(fire=2, charge=4)
    g.player.x = x + 2
    offer = next(o for o in offers(g) if o[1] == "shove")
    assert "onto the corner: 12 next turn" in offer[3] and offer[4]
    g.shove(1, 0)
    assert (a.x, a.y) == c and a.hp == 200 and g.ahead()[0][c][0] == 12      # seen first
    g.wait()
    assert a.hp == 188 and kept(g, c) == NOTHING and not CORNERS.at(g)[c]["paid"]


def test_what_goes_off_in_this_very_turn_is_counted_in(cage):
    g, a, (x, y), c = cage(fire=2)
    g.player.x = x + 2
    add(g.marks, (c[0] + 1, y + 1), CHARGE, 3, 1)
    assert "10 next turn" in offers(g)[0][3]
    g.shove(1, 0)
    g.wait()
    assert a.hp == 190


def test_you_set_it_off_too_and_can_always_step_off(cage):
    g, a, (x, y), c = cage(at=2, fire=5)
    a.x = x + 6
    g.try_move(1, 0)
    life = g.player.hp
    assert g.ahead()[0][c][0] == 5 and g.fair()
    g.try_move(-1, 0)
    assert g.player.hp == life and kept(g, c) == NOTHING


# ---------------------------------------------------------------- what came by itself: none of these is named in the rule
def test_stand_on_it_yourself_and_pull_somebody_onto_what_you_saved(cage):
    g, a, (x, y), c = cage(at=3, fire=3, charge=3)
    a.x, a.y, a.open, g.player.x = x + 2, y, 1, x + 2
    g.player.y = y + 1                             # it stands beside the corner, and so do you: the page says how
    assert [o[1:4] for o in offers(g) if "then pull" in o[3]] == [["move", "u", "Step onto the corner, then pull " + a.name.split(" of ")[0] + " onto it for 12"]]
    g.try_move(1, -1)                              # onto the corner: it is lit under you
    w = g.heft(1, 0)
    assert w["kind"] == "pull" and w["gain"] == w["hurt"] == 12
    g.shove(1, 0)
    assert a.hp == 188 and (a.x, a.y) == c and g.player.hp == g.player.max_hp


def test_a_run_up_sends_it_there(cage):
    g, a, (x, y), c = cage(at=5, fire=4)
    g.player.x, g.run, g.heading = x + 2, 2, (1, 0)
    assert "flies onto the corner: 4 next turn" in next(o for o in offers(g) if o[1] == "move")[3]
    g.try_move(1, 0)
    assert (a.x, a.y) == c and a.hp == 196
    g.wait()
    assert a.hp == 192


def test_a_crystal_that_goes_off_there_pays_in_from_every_square_it_reaches(cage):
    g, a, (x, y), c = cage(at=3)
    a.x = x + 6
    lie(g, (c[0] + 1, y + 1), CHARGE)
    g._burst((c[0] + 1, y + 1), ride=False)
    g.wait()
    g.wait()
    assert len(CORNERS.at(g)[c]["paid"]) == 4 and kept(g, c) == powers(charge=4 * g.force())


def test_a_body_slid_onto_it_sets_it_off_and_goes_off_with_it(cage):
    g, a, (x, y), c = cage(fire=5)
    a.x, a.y = x + 6, y + 1
    g.level.tiles[y][c[0] + 1] = "#"               # where it comes to rest
    lie(g, (x + 2, y), CHARGE)
    g.shove(1, 0)
    assert c in g.loads and g.ahead()[0][c][0] == 5
    g.wait()
    assert c not in g.loads and any(m[0][CHARGE] for m in g.marks.values())


def test_over_ice_it_slides_onto_it(cage):
    g, a, (x, y), c = cage(at=5, fire=6)
    g.player.x, g.level.ice = x + 2, {(x + 4, y): (4, False)}
    assert any("onto the corner: 6" in o[3] for o in offers(g))
    g.shove(1, 0)
    g.wait()
    assert a.hp == 194


def test_change_places_with_it_when_it_is_lit_under_you(cage):
    g, a, (x, y), c = cage(at=2, fire=7)
    a.x = x + 5
    g.try_move(1, 0)
    g._eyes = {(a.x, a.y)}
    assert me(g) == c and g.foresee("Phase")["hurt"] == 7
    g.art("Phase", free=True)
    assert a.hp == 193 and g.player.hp == g.player.max_hp


def test_fire_and_water_undo_each_other_and_leave_a_cloud(cage):
    g, a, (x, y), c = cage(fire=4, water=2)
    g.player.x = x + 2
    assert CORNERS._worth(g, c, kept(g, c)) == 0 and not offers(g)
    g.shove(1, 0)
    g.wait()
    assert a.hp == 200 and c in g.steam


def test_light_comes_round_again_and_pays_the_rest_back_in(cage):
    g, a, (x, y), c = cage(fire=3, light=2)
    g.player.x = x + 2
    g.shove(1, 0)
    g.wait()
    assert a.hp == 190
    g.wait()
    assert a.hp == 187 and kept(g, c) == powers(fire=3)


def test_one_of_yours_and_a_beast_set_it_off_like_anybody(cage):
    for side in ("companion", "wild"):
        g, a, (x, y), c = cage(at=6, fire=2)
        b = type(a)(x=c[0], y=y, glyph="b", name="Other", hp=50, max_hp=50, atk=1, source=None)
        b.allegiance, b.awake = side, True
        g.actors.append(b)
        CORNERS.turn(g)
        assert g.ahead()[0][c][0] == 2 and kept(g, c) == NOTHING


def test_an_echo_walks_onto_it_because_you_went_that_way(cage):
    g, a, (x, y), c = cage("echo", at=4, fire=6)
    a.x, a.open = x + 5, 0
    g.wait()
    g.try_move(-1, 0)
    a.wind, a.rest = None, 9
    g.wait()
    assert (a.x, a.y) == c and g.ahead()[0][c][0] == 6


def test_a_shut_wisp_is_promised_nothing_it_would_not_feel(cage):
    g, a, (x, y), c = cage("wisp", fire=5)
    g.player.x = x + 2
    for a.open in (0, 9):
        said, was = next((int(o[3].split("corner: ")[1].split()[0]) for o in offers(g) if o[1] == "shove"), 0), a.hp
        would = CORNERS._would(g, a, c)
        assert said == max(0, would)


# ---------------------------------------------------------------- how they answer, and what it never does
def test_from_danger_three_it_pushes_you_onto_what_you_saved(cage):
    for danger, pushed in ((2, False), (3, True)):
        g, a, (x, y), c = cage(at=1, fire=9)
        a.x, g.player.x, a.open, a.danger = x + 3, x + 2, 0, danger
        life = g.player.hp
        g.wait()
        assert (me(g) == c) == pushed
        if pushed:
            assert not a.wind and g.fair() and g.ahead()[0][c][0] == 9
            g.try_move(0, 1)
            assert g.player.hp == life


def test_it_never_shuts_you_in(cage):
    g, a, (x, y), c = cage(at=2, fire=5)
    a.x = x + 6
    for t in [(c[0] + i, y + j) for i, j in ((1, 0), (0, 1), (0, -1))]:
        g.level.tiles[t[1]][t[0]] = "#"
    g.player.x, CORNERS.at(g)[c]["there"] = c[0], []
    add(g.marks, (x + 1, y), ICE, 5, 1)
    add(g.marks, (x + 1, y), ICE, 5, 1)
    marks = dict(g.marks)
    CORNERS.turn(g)
    assert g.fair() and g.marks == marks and any(kept(g, c))      # it waits
    g.wait()
    assert g.fair() and g.ahead()[0][c][0] == 5                  # and goes when it can


def test_it_is_in_the_rooms_and_gone_from_a_lit_one(play):
    s = play()
    g = s.game
    for land in [r for r in g.m["first"] if not g.lands[r]["still"]][:2]:
        g._go(LAND + land)
        have = CORNERS.at(g)
        assert have and all(g.level.walkable(*t) and t not in g.steps and t not in g._gates for it in have.values() for t in it["four"])
        rooms = [set(g._room(n)) for n in g.holders]
        assert sum(any(c in r for c in have) for r in rooms) * 2 >= len(rooms)
    g._town_tiles |= set(have)
    g.wait()
    assert not CORNERS.at(g)


def test_the_number_comes_true_whatever_else_is_on_the_ground(cage):
    g, a, (x, y), c = cage()
    rng, held_to = random.Random(3), 0
    for n in range(400):
        g.marks, g.steam, g.signed, g.run, g.level.ice, g.player.hp, g.fumes, g.sown = {}, {}, {}, 0, {}, 999, [], []
        BODY.of(g)["on"].clear()                       # what an element on you asks for is said and paid elsewhere
        BODY.fresh(g).clear()
        g.system("reactions").props.clear()
        g.system("decay").corpses.clear()
        g.player.x, g.player.y, a.x, a.y, a.open, a.hp, a.dug, a.wind, a._staggered, a.slammed = x + 2, y, x + 3, y, 9, 200, 0, None, 0, False
        g.level.pools = {(c[0] + rng.randrange(-1, 3), y + rng.randrange(2)) for _ in range(rng.randrange(3))}
        CORNERS.at(g)[c].update(kept=tuple(rng.choice((0, 0, 3, 5)) for _ in range(6)), paid=rng.sample(CORNERS.at(g)[c]["four"], rng.randrange(4)), there=[], off=False)
        for _ in range(rng.randrange(5)):
            add(g.marks, (x + rng.randrange(1, 7), y + rng.randrange(-1, 2)), rng.randrange(6), rng.randint(1, 4), rng.randint(1, 3))
        mine = [o for o in CORNERS.strike(g) if "corner: " in o[3]] if g.haven(me(g)) else []
        if not mine:
            continue
        g.shove(1, 0)
        was, said = a.hp, int(mine[0][3].split("corner: ")[1].split()[0])
        assert mine[0][4] and (a.x, a.y) == c and g.fair()
        if g.haven(me(g)):
            g.wait()
        else:
            g.try_move(*next(d for d in ((-1, 0), (0, 1), (0, -1)) if g.haven((g.player.x + d[0], y + d[1]))))
        assert was - a.hp == said and g.player.hp == 999, (n, mine)
        held_to += 1
    assert held_to > 100


def test_the_same_moves_do_the_same_and_nothing_safe_hurts(play):
    def run(seed):
        s, rng, log = play(("world", "world_v2")[seed]), random.Random(seed), []
        g = s.game
        for _ in range(300):
            if not g.alive or g.won:
                break
            turn, g.fx = g.turn, []
            mine = [o for o in CORNERS.strike(g) if g.haven(me(g))]
            if mine:
                o = rng.choice(mine)
                s.act(o[1], o[2])
                assert g.turn == turn + 1, o
            else:
                reader(s, rng)
            if g.turn == turn:
                g.wait()
            assert g.fair() or g.knotted()
            assert not any(f["t"] == "hit" and f["b"] == getattr(g.player, "_tag", 0) for f in g.fx)
            log.append((me(g), g.player.hp, str(CORNERS.show(g, set(CORNERS.at(g))))))
        return log
    first = [run(n) for n in range(2)]
    assert run(0) == first[0]


# ---------------------------------------------------------------- what the page draws, by its own code
WEB = Path(__file__).resolve().parent.parent / "web"
PAGE = r"""
const px = [], size = {}, MORE = { sprites: [], toys: {}, acts: {}, tips: [], help: [], each: [] }, T = 16, calm = true, time = 0, LX = 0, LY = 0, st = { me: { x: 0, y: 0 }, toys: {}, marks: [], steam: [] }, mouse = { on: 0 };
const make = (n, w, h, f) => { size[n] = { w, h }; f({ w, h, p() {}, r() {}, outline() {} }); }, rgb = () => [0, 0, 0], clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), hash = () => .5, light = () => {}, peek = null, blasts = [], beams = [];
let point = [0, 0]; const toWorld = () => point, cellAt = (x, y) => [Math.round((x / T - .5) / 2), Math.round((y / T - .5) / 2)];
const SIZE = { n: [12, 18], ch: [5, 8], sign: [9, 9], threat: [16, 16], corners: [34, 34] };
const spr = (s, x, y, o = {}) => { const a = typeof s === "string" ? size[s] || (([w, h]) => ({ w, h }))(SIZE[s.match(/^(sign|threat|corners|ch|n)/)[0]]) : s; px.push([typeof s === "string" ? s : "dot", x - a.w / 2, y - (o.z || 0) - a.h, x + a.w / 2, y - (o.z || 0)]); };
"""
RUN = r"""
for (const f of MORE.sprites) f(make, null, { dark: [0, 0, 0] });
const drawn = f => { px.length = 0; f(); return px.slice(); }, out = [];
for (const q of ASK) { st.me = { x: q.me[0], y: q.me[1] }; mouse.on = +!!q.at; if (q.at) point = px2(q.at); st.marks = q.marks || [];
  out.push([drawn(() => MORE.toys.corners([q.corner], light)), drawn(() => threats(light)), drawn(() => { for (const [x, y, n] of q.hurt || []) { const [X, Y] = px2([x, y]); tagline("-" + n, X + 23, Y + 9, 3, [1, 1, 1]); } })]); }
console.log(JSON.stringify(out));
"""


def drawn(asks):
    """For each: the boxes (name, left, top, right, bottom) of the corner, of the marks and of what somebody has lost."""
    if not shutil.which("node"):
        pytest.skip("runs the page's own code")
    art, game, hud = ((WEB / f"{n}.js").read_text("utf8") for n in ("art", "game", "hud"))
    own = [re.search(r"const FONT = .*?;\n", art, re.S)[0], re.search(r"const bareOf = .*", art)[0], *(re.search(rf"^const {n} = .*", game, re.M)[0] for n in ("px2", "EL", "glyph")),
           re.search(r"^function threats\(.*?\n(?=function stars)", game, re.M | re.S)[0], re.search(r"^const tagline = .*", hud, re.M)[0]]
    code = "\n".join([PAGE, "const ELEMENTS = ['fire', 'water', 'charge', 'ice', 'acid', 'light'];", *own, (WEB / "toys_corners.js").read_text("utf8"), f"const ASK = {json.dumps(asks)};", RUN])
    got = subprocess.run(["node", "-"], input=code, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert got.returncode == 0, got.stderr[-1500:]
    return json.loads(got.stdout.splitlines()[-1])


def block(i, j, n=0, has=(), paid=()):
    c = (10, 10)
    four = [c, (10 + i, 10), (10, 10 + j), (10 + i, 10 + j)]
    return four, [*c, four, [four[k] for k in paid], n, list(has)]


def test_an_empty_corner_is_one_piece_of_paper():
    four, empty = block(1, 1)
    far, on, at, full = drawn([dict(me=(3, 3), corner=empty), dict(me=(11, 11), corner=empty), dict(me=(3, 3), at=(10, 11), corner=empty), dict(me=(3, 3), corner=block(1, 1, 4, [0], [1])[1])])
    names = lambda d: [b[0] for b in d[0]]
    assert len(far[0]) == 1 and names(far)[0].startswith("cnfold")          # no dots
    assert names(on).count("dot") == names(at).count("dot") == 24          # which squares it is, once you stand there, or ask
    assert names(full).count("dot") == 6                                    # and else only the one that has paid


def test_its_number_lies_on_no_other_number():
    asks = []
    for i in (1, -1):
        for j in (1, -1):
            for n in (4, 88):
                four, corner = block(i, j, n, [0, 2], [1, 2])
                for worth in (3, 47):
                    for turns in (1, 2, 3):
                        for mask in (1, 5):
                            for me in ((3, 3), *four):                      # under you the number goes down to your feet
                                asks.append(dict(me=me, corner=corner, marks=[[*t, turns, worth, mask, 0, 0] for t in four]))
                around = [(x, y) for x in range(8, 13) for y in range(8, 13)]
                asks += [dict(me=(3, 3), corner=corner, hurt=[(*t, lost) for t in around]) for lost in (4, 27)]
    inner = lambda b: (b[1] + 1, b[2] + 1, b[3] - 1, b[4] - 1)              # an edge may touch an edge
    seen = 0
    for q, (own, marks, lost) in zip(asks, drawn(asks)):
        mine = [inner(b) for b in own if b[0].startswith("cndigit")]
        assert len(mine) == len(str(q["corner"][4]))
        for name, *b in marks + lost:
            if re.match(r"n\d|ch|sign", name):
                seen, b = seen + 1, b if name.startswith("ch") else inner((name, *b))      # these have no edge of their own
                assert not any(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3] for a in mine), (q, name, b, mine)
    assert seen > 1000
