"""Lost Count, Stray Eye and Colourless: what is kept from you is kept everywhere and never told wrong, and what you get for it is real."""
import json
import random

import pytest

from tests.test_relight import play  # noqa: F401
from tests.test_toys_body import game, ill, sums  # noqa: F401
from web.ills import ILLS, UNSEEN
from web.ills.head import COUNT, NEAR, SOAK
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, WATER, add
from web.relight import BODY, BREATH, REST
from web.toys.body import FRESH


def has(g, key):
    """This one of the head, as if you had had it for a while."""
    ill(g, "head", what=1 << ILLS[key].by[0])
    assert g.flesh["ill"]["head"]["what"] == key
    g.fx = []
    return ILLS[key].its(g)


def alone(g):
    """Nobody about, and no room that lights because its keeper is gone."""
    g.actors[:], g.marks, g.fx = [], {}, []
    g.holders.clear()


def far(g, a, b=None):
    return max(map(abs, g.off(b or (g.player.x, g.player.y), a)))


def open_floor(g):
    """Floor you can walk to, without doors, stairs or lit ground."""
    return [c for c in sorted(g._reach((g.player.x, g.player.y))) if c not in g.steps and c not in g._gates and c not in g.rigs and g.actor_at(*c) is None]


def scatter(g, rng, floor, n=9):
    """You somewhere, marks of every kind near and far, and one keeper awake whose they are."""
    g.actors[:] = [a for a in g.holders.values()][:1]
    a, me = g.actors[0], rng.choice(floor)
    g.player.x, g.player.y, g.player.hp = *me, g.player.max_hp
    about = [c for c in floor if 0 < far(g, c) <= 8]
    a.x, a.y = rng.choice(about)
    a.awake, a.wind, a.commit, a.open, a.hp = True, None, 0, 0, a.max_hp
    g.marks, g.signed, g.sown, g.fumes, g.steam, g.fx = {}, {}, [], [], {}, []
    for c in rng.sample(about, min(n, len(about))):
        for e in rng.sample(range(6), rng.choice((1, 1, 2, 3))):
            add(g.marks, c, e, rng.randint(1, 5), rng.randint(1, 5))
        g.signed[c] = a
    g._arrive()
    g._look()
    return a


@pytest.mark.parametrize("es, key", [((FIRE, ICE), "lost"), ((LIGHT,), "stray"), ((WATER, ACID), "pale"), ((CHARGE,), "hushed")])
def test_what_did_it_says_which(game, es, key):  # noqa: F811
    _, g = game
    for e in es:
        ill(g, "head", what=1 << e)
        assert g.flesh["ill"].pop("head")["what"] == key


# ---------------------------------------------------------------- what is kept from you
@pytest.mark.parametrize("key", ["lost", "pale"])
def test_what_is_told_is_true_and_what_is_not_is_not_told_anywhere(game, key):  # noqa: F811
    """Two hundred times over: every mark near you whole, every other without its turns or its colours, and what goes off is what was told."""
    s, g = game
    floor, rng, hidden = open_floor(g), random.Random(key), 0
    for _ in range(200):
        g.flesh["ill"].clear()
        has(g, key)
        a = scatter(g, rng, floor)
        true = {}
        for n, gone in enumerate(g.ahead(), 1):
            for c, m in gone.items():
                true.setdefault(c, [*c, n, *m])
        st = s.state()
        json.dumps(st)
        shown = {tuple(m[:2]): m for m in st["marks"]}
        assert shown.keys() == {c for c in true if g.level.walkable(*c)}
        assert [m[:2] for m in st["marks"]] == sorted((m[:2] for m in st["marks"]), key=lambda c: (c[1], c[0]))      # nor by the order they come in
        for c, m in shown.items():
            if far(g, c) <= NEAR:
                assert m == true[c]
            else:
                hidden += 1
                assert m[3] == true[c][3] and (m[2] == 0 and m[4] == true[c][4] if key == "lost" else m[2] == true[c][2] and m[4] == UNSEEN and not m[6])
        peeks = [m for art in st["arts"] for w in art["ways"].values() for m in w["marks"]] + [m for w in (st["toys"].get("sigils") or {}).get("ways", ()) for m in w[6]]
        assert all((m[2] == 0 if key == "lost" else m[4] == UNSEEN) == (far(g, m[:2]) > NEAR) for m in peeks)
        card, under = next(x for x in st["actors"] if x["foe"]) if any(x["foe"] for x in st["actors"]) else None, true.get((a.x, a.y))
        if card and key == "lost":
            first = min(m[2] for c, m in true.items() if c in g.signed)
            assert card["due"] in (0, first) and (card["due"] == 0 or any(m[2] == first and far(g, c) <= NEAR for c, m in true.items() if c in g.signed))
        for _, _, _, due, felt in (st["toys"].get("home") or dict(list=[]))["list"]:
            assert far(g, (a.x, a.y)) <= NEAR or due == felt == 0
        assert not under or under[2] != 1 or far(g, (a.x, a.y)) > NEAR or not st["toys"].get("home") or st["toys"]["home"]["list"][0][3] == under[3]
        was = g.player.hp
        g.fx = []
        feels = st["me"]["feels"]
        g.wait(False)
        boom = next((f["tiles"] for f in g.fx if f["t"] == "boom"), [])
        for x, y, n, mask, *_ in boom:
            if (x, y) in shown:
                m = shown[x, y]
                assert m[2] in (0, 1) and m[3] == n and m[4] in (UNSEEN, mask)
        if g.alive and not any(f["t"] == "hurt" for f in g.fx):
            assert was - g.player.hp == feels + sum(f["n"] for f in g.fx if f["t"] == "body" and f["what"] == "price")
        g.alive, g.player.hp = True, g.player.max_hp
    assert hidden > 300


def test_laying_a_mark_far_off_gives_nothing_away(game):  # noqa: F811
    s, g = game
    me = g.player.x, g.player.y
    has(g, "pale")
    near, off = [me[0] + 1, me[1], 0], [me[0] + 6, me[1], 2]
    g.fx = [dict(t="lay", a=0, what=FIRE, tiles=[near, off]), dict(t="lay", a=0, what=FIRE, tiles=[off])]
    assert [f["tiles"] for f in s.state()["fx"] if f["t"] == "lay"] == [[near]]


def test_whole_you_are_told_as_before(game):  # noqa: F811
    s, g = game
    rng = random.Random(1)
    scatter(g, rng, open_floor(g))
    assert g._open is None and BODY.told(g, [[1, 2, 3, 4, 5, 6, False]]) == [[1, 2, 3, 4, 5, 6, False]] and BODY.whole(g, (g.player.x + 9, g.player.y)) == (True, True)
    assert all(m[2] and m[4] != UNSEEN for m in s.state()["marks"])


# ---------------------------------------------------------------- Lost Count
def lit(s, g):
    a = next(iter(g.holders.values()))
    note, c = a.source, (a.x, a.y)
    s.state()
    g._fell(a)
    alone(g)
    g.boons.clear()
    g.flesh["on"].clear()
    BODY.fresh(g).clear()
    g.player.x, g.player.y = next(t for t in sorted(g._room(note)) if g.level.walkable(*t) and far(g, t, c) == 2 and t not in g.steps and t not in g._gates and t not in g.loads)
    return g.resting() or note


def test_rest_is_free_while_you_have_lost_count_and_the_page_says_so(game):  # noqa: F811
    s, g = game
    room = lit(s, g)
    for lost in (0, 1):
        g.flesh["ill"].clear()
        BODY._fit(g, g.flesh)
        if lost:
            has(g, "lost")
        g.rested[room], g.player.hp = REST - BREATH, 5
        words = next(o[3] for o in s.state()["can"] if o[3].startswith("Rest"))
        assert (f"{BREATH} left here" in words) != lost and ("none of it is used up" in words) == lost
        s.act("wait")
        assert g.player.hp == 5 + BREATH and g.rested[room] == (REST - BREATH if lost else REST)
        s.act("wait")
        assert g.player.hp == 5 + BREATH * (1 + lost)
    sums(g)


def beside_you(g):
    me = g.player.x, g.player.y
    return next(c for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if g.level.walkable(*(c := (me[0] + i, me[1] + j))) and c not in g.steps and c not in g._gates)


def test_three_blasts_beside_you_give_the_count_back_and_a_wound_does_not(game):  # noqa: F811
    s, g = game
    alone(g)
    g._town_tiles = set()
    its = has(g, "lost")
    add(g.marks, (g.player.x, g.player.y), CHARGE, 1, 1)
    g.wait(False)
    assert not its.get("n")                      # it hit you
    c, me = beside_you(g), (g.player.x, g.player.y)
    add(g.marks, me, CHARGE, 1, 1)
    g.try_move(c[0] - me[0], c[1] - me[1])
    assert not its.get("n")                      # you stepped past it
    for n in range(1, COUNT + 1):
        add(g.marks, beside_you(g), CHARGE, 1, 1)
        g.wait(False)
        assert s.state()["toys"]["body"]["ills"].get("lost", {}).get("n") == (n if n < COUNT else None)
        g.wait(False)                            # nothing goes off: nothing to count
    assert "head" not in g.flesh["ill"]
    sums(g)


def test_a_blast_your_stand_in_takes_counts(game):  # noqa: F811
    """Not planned: who takes the wound for you leaves you unhurt, and so it is one of the three."""
    _, g = game
    alone(g)
    g._town_tiles, g.standins = set(), 1
    its = has(g, "lost")
    add(g.marks, (g.player.x, g.player.y), CHARGE, 3, 1)
    g.wait(False)
    assert its["n"] == 1 and not g.standins


# ---------------------------------------------------------------- Stray Eye
def test_you_see_half_as_far_and_are_seen_as_before(game):  # noqa: F811
    s, g = game
    know = g.system("knowledge")
    g._look()
    whole, r = set(g._eyes), know._sight(g)
    has(g, "stray")
    assert g._eyes == {c for c in whole if far(g, c) <= (r + 1) // 2} == s.visible() and g._eyes < whole
    assert g._open == whole
    st = s.state()
    assert st["toys"]["body"]["ills"]["stray"] == dict(at=None, far=(r + 1) // 2, away=False)
    a = g.holders[min(g.holders)]
    a.awake, a.kind = True, getattr(a, "kind", "")
    c = next((c for c in sorted(whole) if far(g, c) > (r + 1) // 2 and g.level.walkable(*c)), None)
    if c:
        a.x, a.y = c
        assert g.sense.seen(g, a, (g.player.x, g.player.y), 99) == g._sees(c, (g.player.x, g.player.y)) and all(x["id"] != getattr(a, "_tag", 0) for x in s.state()["actors"])


def test_from_where_the_eye_lies_you_see_and_throw_and_what_you_are_told_comes_true(game):  # noqa: F811
    """Two hundred situations: every throw on offer lands on what is seen, for as much as was said, and some of them only the eye could aim."""
    s, g = game
    floor, rng, over = open_floor(g), random.Random(7), 0
    pack = g.system("salvage").inventory(g)
    for k in range(200):
        g.flesh["ill"].clear()
        its = has(g, "stray")
        a = scatter(g, rng, floor, 0)
        me = g.player.x, g.player.y
        its.update(at=[*rng.choice([c for c in floor if 0 < far(g, c) <= 8])], land=ILLS["stray"].here(g))
        g._look()
        g.held = rng.choice((None, None, *range(6)))
        pack.add({"scrap": 1})
        st = s.state()
        eye = its["at"]
        assert st["toys"]["body"]["ills"]["stray"]["at"] == eye and s.visible() == g._eyes
        for way, words, n, _, at in st["throws"]:
            assert tuple(at) in g._eyes and far(g, at) <= 6
            over += not g._sees(me, tuple(at))
        hits = [t for t in st["throws"] if t[1].startswith("Throw scrap at") and tuple(t[4]) == (a.x, a.y)]
        if hits:
            hp = a.hp
            g.fx = []
            s.act("toss", hits[0][0])
            assert next(f["n"] for f in g.fx if f["t"] == "hit" and f["b"] == a._tag) == hits[0][2] == hp - max(a.hp, hp - hits[0][2])
        g.alive, g.player.hp = True, g.player.max_hp
        if a not in g.actors:
            g.holders.setdefault(a.source, a)
    assert over > 5


def test_the_eye_is_set_down_seen_through_and_taken_up_again(game):  # noqa: F811
    s, g = game
    its = has(g, "stray")
    a = g.holders[min(g.holders)]
    g.player.x, g.player.y = next(c for c in open_floor(g) if far(g, c) > 2)
    a.x, a.y, a.awake = *beside_you(g), False
    g._look()
    me = g.player.x, g.player.y
    offer = next(o for o in s.state()["can"] if o[2] == ["body", ["stray", "set"]])
    assert "Set your eye down" in offer[3]
    turn = g.turn
    s.act("use", offer[2])
    assert its["at"] == [*me] and g.turn == turn + 1 and not any(o[2] == ["body", ["stray", "set"]] for o in s.state()["can"])
    alone(g)
    c = beside_you(g)
    g.try_move(c[0] - me[0], c[1] - me[1])
    assert ILLS["stray"].lies(g) == me
    g.try_move(me[0] - c[0], me[1] - c[1])
    assert its["at"] is None and ILLS["stray"].lies(g) is None


def test_nothing_a_page_could_send_does_harm(game):  # noqa: F811
    s, g = game
    for key in ("lost", "stray", "pale"):
        g.flesh["ill"].clear()
        has(g, key)
        for arg in ([], ["set", "set"], ["x"], [""], ["set", ""], [key]):
            turn = g.turn
            s.act("use", ["body", [key, *arg]])
            assert g.turn == turn and not ILLS[key].its(g).get("at")
        for arg in (None, 5, [key, 5], [key, None], {}, [[key]]):
            s.act("use", ["body", arg])
    json.dumps(s.state())


def test_another_world_ends_it_only_if_the_eye_comes_with_you(game):  # noqa: F811
    s, g = game
    its = has(g, "stray")
    alone(g)
    here, there = g._realm, next(iter(g._gates.values()))
    its.update(at=[g.player.x, g.player.y], land=ILLS["stray"].here(g))
    g._go(there)
    g.wait(False)
    assert "head" in g.flesh["ill"] and s.state()["toys"]["body"]["ills"]["stray"]["away"]
    g._go(here)
    g.wait(False)
    assert "head" in g.flesh["ill"]
    its.update(at=None, land=None)
    g._go(there)
    g.wait(False)
    assert "head" not in g.flesh["ill"]
    sums(g)


def test_you_change_places_with_what_only_the_eye_sees(game):  # noqa: F811
    """Not planned: Phase takes whoever you see, so an eye round the corner lets you swap with somebody behind a wall."""
    s, g = game
    a = g.holders[min(g.holders)]
    floor = open_floor(g)
    c, spot = next((c, t) for c in floor for t in floor if far(g, t, c) <= 4 and t != c and not g._sees(c, t) and t not in g.system("knowledge")._whole(g, *c, 9))
    its = has(g, "stray")
    g.actors[:] = [a]
    g.player.x, g.player.y = c
    a.x, a.y, a.awake, g.sparks = *spot, True, 2
    g._look()
    assert not g.in_reach()
    its.update(at=[*next(t for t in floor if far(g, t, spot) == 1)], land=ILLS["stray"].here(g))
    g._look()
    assert g.in_reach() == [a] and any(art["name"] == "Phase" and art["ways"] for art in s.state()["arts"])


# ---------------------------------------------------------------- Colourless
def test_nothing_the_ground_leaves_sticks_so_every_deed_is_free(game):  # noqa: F811
    s, g = game
    alone(g)
    g._town_tiles, me = set(), (g.player.x, g.player.y)
    for pale in (False, True):
        g.flesh["ill"].clear()
        g.flesh["on"] = {CHARGE: 3}
        if pale:
            has(g, "pale")
            assert not g.flesh["on"]
        for e in range(6):
            g.flesh["on"].clear()
            g.marks = {}
            add(g.marks, (-50, -50), WATER, 1, 40)
            BODY.fresh(g)[me] = [1 << e, FRESH]
            g.wait(False)
            assert (e in g.flesh["on"]) != pale
            assert BODY.lit(g) == (4 if e == LIGHT and not pale else 0)
        on = s.state()["toys"]["body"]["on"]
        assert bool(on) != pale


def test_a_crystal_held_for_five_turns_gives_the_colours_back(game):  # noqa: F811
    s, g = game
    alone(g)
    has(g, "pale")
    g.held = ICE
    for _ in range(SOAK - 1):
        g.wait(False)
    g.held = None
    g.wait(False)                                # let go of it, and it begins anew
    g.held = ACID
    for n in range(1, SOAK + 1):
        assert "head" in g.flesh["ill"] and s.state()["toys"]["body"]["ills"]["pale"]["n"] == n - 1
        g.wait(False)
    assert "head" not in g.flesh["ill"]
    sums(g)


def test_not_even_a_mark_that_waits_shows_its_colours(game):  # noqa: F811
    """Not planned: the marks of an Unlit keeper wait without a count. From afar they now have no colours either."""
    from web.heavy.gloam import HELD, HOLD, Gloam
    _, g = game
    a, me = g.holders[min(g.holders)], (g.player.x, g.player.y)
    a.glow = 0
    c, d = (me[0] + 2, me[1]), (me[0] + 6, me[1])
    g.marks = {t: ((0, 3, 0, 0, 0, 0), HOLD, HELD) for t in (c, d)}
    g.signed = {c: a, d: a}
    has(g, "pale")
    assert [[*c, 1 << WATER], [*d, UNSEEN]] == Gloam().shows(g, a)["waits"]


def test_grave_ones_stay_and_a_run_played_again_is_the_same(play):  # noqa: F811
    outs = []
    for _ in range(2):
        s = play()
        g = s.game
        BODY.of(g)
        rng, log = random.Random(3), []
        for key in ("lost", "stray", "pale"):
            g.flesh["ill"].clear()
            for _ in range(3):
                has(g, key)
            for _ in range(12):
                s.act(*rng.choice([("wait", None), *(("move", k) for k in "hjkl"), ("use", ["body", ["stray", "set"]])]))
                st = s.state()
                log.append(json.dumps([st[k] for k in ("turn", "me", "vis", "marks", "can", "throws")] + [st["toys"]["body"]]).replace(f'"id": {st["me"]["id"]}', ""))
            assert not g.alive or g.flesh["ill"]["head"]["what"] == key
        outs.append(log)
    assert outs[0] == outs[1]
