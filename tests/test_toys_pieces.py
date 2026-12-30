"""What the fallen leave: whoever has room for it takes it in plain sight, how it is put on says what takes it off, and what the page says you would feel is what you feel."""
import pytest

from tests.test_relight import arena, play  # noqa: F401
from tests.test_toys_body import sums
from vaultcrawl import bake
from web.figures import OWN
from web.marks import CHARGE, FIRE, ICE, LIGHT, NOTHING, WATER, add
from web.pieces import PIECES as KINDS, ROOM, SLOTS
from web.relight import BODY, LAND, PIECES, Relit, tag
from web.serve import Session  # noqa: F401
from web.toys.pieces import HOLDS, TEAR, has, on, shut, yours


@pytest.fixture
def meet(play, monkeypatch):  # noqa: F811
    monkeypatch.setattr(Relit, "creature_look", lambda g, a: (getattr(a, "is", "beast"), ""))

    def start(kind="beast", at=4):
        """You at x + 1, and one of this kind `at` tiles along, awake."""
        g, a, (x, y) = arena(play)
        a.__dict__["is"] = kind
        g._arm(a, 2)
        a.x, a.awake, a.hp, a.max_hp, a.open = x + at, True, 40, 40, 0
        g._town_tiles, g.marks = set(), {}
        BODY.of(g)
        g.at = (x + 1, y)
        return g, a, x, y
    return start


def alone(g):
    g.actors[:] = []
    g.holders.clear()


def lay(g, c, k="wings", torn=False):
    PIECES.lie(g)[c] = dict(k=k, e=FIRE, torn=torn, new=-1)


def wear(g, k, how):
    BODY.of(g).setdefault("pieces", {})[dict(wings="torso", blade="arms")[k]] = dict(k=k, e=FIRE, torn=False, how=how, left=HOLDS.get(how, 0))


@pytest.mark.parametrize("kind, leaves", [("wisp", "wings"), ("revenant", "blade"), ("beast", "hand"), ("hound", None)])
@pytest.mark.parametrize("how, torn", [("blow", False), ("blast", True)])
def test_whoever_falls_leaves_what_it_is_known_for(meet, kind, leaves, how, torn):
    g, a, x, y = meet(kind)
    a.hp, a.rose, a.flap = 0, True, 1
    PIECES.hurt(g, a, 9, how)
    g._fell(a)
    assert a not in g.actors
    left = list(PIECES.lie(g).values())
    assert [(p["k"], p["torn"], p["e"]) for p in left] == ([(leaves, torn, a.score[0][1])] if leaves else [])


def test_a_revenant_that_will_get_up_leaves_nothing_yet(meet):
    g, a, x, y = meet("revenant")
    a.hp = 0
    g._fell(a)
    assert a in g.actors and not PIECES.lie(g)


def test_a_beast_goes_for_it_puts_it_on_in_plain_sight_and_a_hit_wears_it(meet):
    g, a, x, y = meet(at=5)
    lay(g, (x + 7, y))
    assert PIECES.wants(g, a) == (x + 7, y)
    g.wait(False)
    assert (a.x, a.y) == (x + 6, y) and not a.wind
    g.wait(False)
    assert a.fixing and a.open == 2 and PIECES.lie(g)
    g.wait(False)
    assert a.open == 1 and not on(a)
    g.wait(False)
    assert [(p["k"], p["how"], p["left"]) for p in on(a)] == [("wings", "staple", 3)] and not PIECES.lie(g) and a.open == 0
    hp = a.hp
    for _ in range(3):
        PIECES._wear(g, a, "torso")
    assert not on(a) and a.hp == hp - TEAR and [p["torn"] for p in PIECES.lie(g).values()] == [True]


def test_you_can_take_it_from_under_its_hands(meet):
    g, a, x, y = meet(at=5)
    lay(g, (x + 6, y))
    g.wait(False)
    assert a.fixing
    PIECES.lie(g).clear()
    g.wait(False)
    assert not a.fixing and not on(a)


@pytest.mark.parametrize("kind, k, goes", [("beast", "blade", True), ("wisp", "wings", False), ("wisp", "blade", False), ("revenant", "wings", False)])
def test_only_a_free_slot_of_its_kind(meet, kind, k, goes):
    g, a, x, y = meet(kind, at=5)
    lay(g, (x + 7, y), k)
    assert bool(PIECES.wants(g, a)) == goes
    PIECES.lie(g).clear()
    lay(g, (x, y), k)                              # you are nearer to it than the piece is
    assert not PIECES.wants(g, a)


def test_a_revenant_gets_up_with_what_lies_beside_it(meet):
    g, a, x, y = meet("revenant", at=6)
    a.hp = 0
    g._fell(a)
    lay(g, (x + 6, y + 1))
    for _ in range(9):
        if not a.down:
            break
        g.wait(False)
    assert not a.down and has(a, "wings") and on(a)[0]["how"] == "staple" and not PIECES.lie(g)


def test_shut_wings_on_a_creature_swallow_a_blow_and_let_it_out(meet):
    g, a, x, y = meet(at=2)
    PIECES.put(a, dict(k="wings", e=FIRE, torn=False), "staple")
    a.stood = a.was = (a.x, a.y)
    a.commit, a.blow, a.goal = 9, (x + 1, y), (x + 1, y)
    add(g.marks, (x + 1, y + 2), CHARGE, 3, 9)
    a.wind = [(x + 1, y + 2)]
    assert shut(a) and g.takes(a, 9, "blow") == 0
    hp = a.hp
    g.try_move(1, 0)
    assert a.hp == hp and on(a)[0]["left"] == 2 and any(f["t"] == "fold" for f in g.fx)
    for _ in range(12):
        if any(f["t"] == "lay" and f["a"] == tag(a) and len(f["tiles"]) > 1 for f in g.fx) and not any(a.inside):
            break
        a.stood = None
        g.wait(False)
    assert a.inside == NOTHING


@pytest.mark.parametrize("still", [True, False])
def test_your_wings_shut_when_you_stand_and_what_goes_in_comes_out(meet, still):
    g, a, x, y = meet()
    alone(g)
    wear(g, "wings", "staple")
    me = (g.player.x, g.player.y)
    to = me if still else (x, y)
    add(g.marks, to, FIRE, 6, 1)
    hp, g.fx = g.player.hp, []
    g.wait(False) if still else g.try_move(-1, 0)
    assert (g.player.hp == hp) == still and yours(g)["torso"]["left"] == HOLDS["staple"] - still
    if still:
        assert sum(sum(m[0]) for m in g.marks.values()) and me not in g.marks and g.flesh["inside"] == NOTHING
    sums(g)


@pytest.mark.parametrize("how, tears", [("fold", False), ("staple", True), ("sew", None)])
def test_how_it_is_put_on_says_how_it_comes_off(meet, how, tears):
    g, a, x, y = meet()
    alone(g)
    wear(g, "wings", how)
    hp = g.player.hp
    for n in range(3):
        g.marks, g.flesh["on"], g.flesh["deep"] = {}, {}, {}      # fire that lies on you has a price of its own
        add(g.marks, (g.player.x, g.player.y), FIRE, 6, 1)
        g.wait(False)
        if how == "fold":
            break
    assert bool(yours(g)) == (how == "sew") and g.player.hp == hp - TEAR * bool(tears)
    assert [p["torn"] for p in PIECES.lie(g).values()] == ([] if how == "sew" else [tears])
    sums(g)


def test_what_tears_off_never_kills(meet):
    g, a, x, y = meet()
    alone(g)
    wear(g, "wings", "staple")
    yours(g)["torso"]["left"] = 1
    f = BODY.of(g)
    f["has"].update(dict.fromkeys(f["has"], 0), torso=2)
    g.player.hp = 2
    add(g.marks, (g.player.x, g.player.y), FIRE, 6, 1)
    g.wait(False)
    assert g.alive and g.player.hp == 1


def test_a_blade_on_your_arms_finds_both_sides(meet):
    g, a, x, y = meet(at=2)
    b = type(a)(x=x + 2, y=y + 1, glyph="w", name="another", hp=1, max_hp=1, atk=1, source=a.source)
    g._arm(b, 2)
    b.awake, b.hp, b.max_hp = True, 40, 40
    g.actors.append(b)
    a.open = b.open = 5
    g.try_move(1, 0)
    assert a.hp < 40 and b.hp == 40
    wear(g, "blade", "fold")
    was = a.hp
    assert "another" in PIECES.told(g, a)
    g.try_move(1, 0)
    assert a.hp < was and b.hp < 40


def test_folding_takes_a_turn_and_stapling_two_and_matter(meet):
    g, a, x, y = meet()
    alone(g)
    me, bag = (g.player.x, g.player.y), g.system("salvage").inventory(g)
    lay(g, me)
    bag.add({"scrap": 3})
    had, turn = bag.total(), g.turn
    assert [o[2][1] for o in PIECES.can(g)] == [["fold"], ["staple"]]
    PIECES.do(g, ["staple"])
    assert not yours(g) and bag.total() == had
    PIECES.do(g, ["staple"])
    assert yours(g)["torso"]["how"] == "staple" and bag.total() == had - 1 and g.turn == turn + 2 and not PIECES.lie(g)
    for junk in (None, 3, "fold", ["sew"], {}, []):
        PIECES.do(g, junk)
    lay(g, me, torn=True)
    assert [o[2][1] for o in PIECES.can(g)] == [["fold"]]


def test_a_blast_tears_it_and_the_next_one_ends_it(meet):
    g, a, x, y = meet()
    alone(g)
    c = (x + 6, y)
    lay(g, c)
    for left in ([True], []):
        add(g.marks, c, FIRE, 4, 1)
        g.wait(False)
        assert [p["torn"] for p in PIECES.lie(g).values()] == left


# ---------------------------------------------------------------- the Hand, and what came after it
def cast(meet, k, how="staple", at=2, **more):
    """You with this one on, and a Beast `at` tiles from x."""
    g, a, x, y = meet(at=at)
    BODY.of(g).setdefault("pieces", {}).update({KINDS[k].slot: dict(k=k, e=FIRE, torn=False, how=how, left=HOLDS[how], **more)})
    g.at = (g.player.x, g.player.y)
    return g, a, x, y


def put(a, k, e=FIRE, **more):
    PIECES.put(a, dict(k=k, e=e, torn=False, **more), "staple")


def crystal(g, c, e):
    g.system("structures").crystals[c] = 0
    g.level.__dict__.setdefault("bodies", {})[c] = e


@pytest.mark.parametrize("k", sorted(KINDS))
def test_every_piece_says_who_it_is_and_somebody_else_has_room_for_it(k):
    t = KINDS[k]
    assert t.name == k and t.slot in SLOTS and t.kind in OWN and t.words and not t.words.endswith(".")
    assert any(t.slot in room for kind, room in ROOM.items() if kind != t.kind)
    assert sum(o.kind == t.kind for o in KINDS.values()) == 1


def test_the_hand_comes_with_what_its_owner_held_and_your_own_hands_come_first(meet):
    g, a, x, y = meet()
    a.hp, a.by = 0, "blow"
    g._fell(a)
    [(c, p)] = PIECES.lie(g).items()
    assert p["k"] == "hand" and p["in"] == p["e"]
    e = p["in"]
    g.player.x, g.player.y = c
    PIECES.do(g, ["fold"])
    assert g.held == e and yours(g)["arms"]["in"] is None
    c = (x + 3, y)
    g.player.x, g.player.y = c
    crystal(g, c, ICE)
    assert PIECES.spare(g) and g.lift(c)
    assert (g.held, yours(g)["arms"]["in"]) == (ICE, e) and c not in g.loads
    crystal(g, c, WATER)
    assert not PIECES.spare(g) and g.lift(c) and g.loads[c] == ICE and g.held == WATER      # full: what was in your own hands is left there


@pytest.mark.parametrize("second, kinds", [(ICE, 2), (WATER, 0)])
def test_a_throw_takes_both_onto_one_square(meet, second, kinds):
    g, a, x, y = cast(meet, "hand", at=5, **{"in": second})
    a.open, g.held = 9, FIRE
    p = yours(g)["arms"]
    p["in"], one = None, g.goes((a.x, a.y), FIRE)
    p["in"] = second
    two = g.goes((a.x, a.y), FIRE, more=PIECES.adds(g))
    assert two["gain"] > one["gain"] if kinds else two["gain"] < one["gain"]
    w = g.flung(1, 0)
    assert w["more"] == [second]
    crystal(g, w["at"], LIGHT)                     # and what lies there stays, for the blast to set off
    w = g.flung(1, 0)
    g.toss(1, 0)
    assert g.held is None and p.get("in") is None and w["at"] in g.loads
    g.wait(False)
    assert g.held is None


def test_what_a_creatures_hand_holds_goes_into_its_attack_and_can_undo_it(meet):
    g, a, x, y = meet(at=3)
    a.score = [("leap", FIRE)]
    put(a, "hand", **{"in": ICE})
    assert g._lay(a, 0, 1)
    was = {c: m for c, m in g.marks.items()}
    assert all(m[0][FIRE] and m[0][ICE] for m in was.values())
    g.marks, a.wind = {}, None
    PIECES.over(g, a)
    assert a.pieces[0]["in"] is None
    c = (a.x, a.y + 1)
    crystal(g, c, WATER)                           # left beside it
    assert PIECES.leads(g, a) and a.pieces[0]["in"] == WATER and c not in g.loads
    assert g._lay(a, 0, 1) and not any(v[0] for v in g.ahead()[0].values())


def test_horns_drive_it_back_and_take_you_along_out_of_what_was_meant_for_you(meet):
    g, a, x, y = cast(meet, "horns")
    a.open, me = 5, (g.player.x, g.player.y)
    add(g.marks, me, CHARGE, 5, 1)
    hp, at = g.player.hp, (a.x, a.y)
    assert "you go after it" in PIECES.told(g, a)
    g.try_move(1, 0)
    assert (g.player.x, g.player.y) == at and (a.x, a.y) == (at[0] + 1, y) and g.player.hp == hp and a.hp < 40
    sums(g)


def test_horns_never_take_you_onto_what_goes_off(meet):
    g, a, x, y = cast(meet, "horns")
    a.open, me, at = 5, (g.player.x, g.player.y), (a.x, a.y)
    add(g.marks, at, FIRE, 5, 1)
    assert "you go after it" not in PIECES.told(g, a)
    hp = g.player.hp
    g.try_move(1, 0)
    assert (g.player.x, g.player.y) == me and g.player.hp == hp


@pytest.mark.parametrize("there", ["body", "creature"])
def test_a_horned_creature_runs_at_where_you_were_and_butts_what_is_in_the_way(meet, there):
    g, a, x, y = meet(at=6)
    put(a, "horns")
    g.player.x, g.player.y = x + 1, y + 2
    a.goal, a.blow = (x + 2, y), "beam"
    if there == "body":
        crystal(g, (x + 4, y), FIRE)
    else:
        b = type(a)(x=x + 4, y=y, glyph="w", name="another", hp=1, max_hp=1, atk=1, source=a.source)
        g._arm(b, 2)
        g.actors.append(b)
    a.wind = [(x + 1, y)]
    g._spent(a)
    assert a.x == x + 5 and a.open > 0
    assert (x + 4, y) not in g.loads if there == "body" else b.x < x + 4


def test_fists_send_a_ring_round_you_and_not_onto_you(meet):
    g, a, x, y = cast(meet, "fists")
    a.open, me = 9, (g.player.x, g.player.y)
    g.try_move(1, 0)
    near = {c: m[1] for c, m in g.marks.items()}
    assert me not in near and near[a.x, a.y] == 1 and near[x + 3, y] == 2 and g.fair()
    hp, mine = a.hp, g.player.hp
    g.wait(False)
    assert a.hp < hp and g.player.hp == mine
    g.wait(False)
    assert g.player.hp == mine


def test_a_creature_with_fists_is_open_inside_its_own_ring(meet):
    g, a, x, y = meet(at=5)
    put(a, "fists", e=ICE)
    a.goal, a.blow, a.wind = (x + 1, y), "beam", [(x + 1, y)]
    g._spent(a)
    ring = {c for c, by in g.signed.items() if by is a}
    assert ring and (a.x, a.y) not in ring and max(max(abs(i - a.x), abs(j - a.y)) for i, j in ring) == 2 and g.fair() and a.open > 0


def test_a_tail_turns_what_lies_beside_whoever_stands_still(meet):
    g, a, x, y = cast(meet, "tail")
    alone(g)
    me = (g.player.x, g.player.y)
    add(g.marks, (me[0], me[1] - 1), FIRE, 4, 9)
    g.wait(False)
    assert [*g.marks] == [(me[0] + 1, me[1] - 1)]
    g.wait(False)
    assert [*g.marks] == [(me[0] + 1, me[1])]
    g.try_move(0, 1)
    assert [*g.marks] == [(me[0] + 1, me[1])]      # a step is not standing still


def test_the_tail_of_a_creature_turns_its_own_attack_too(meet):
    g, a, x, y = meet(at=5)
    put(a, "tail")
    a.stood = a.was = (a.x, a.y)
    add(g.marks, (a.x - 1, a.y), FIRE, 4, 5)
    a.wind, a.commit = [(a.x - 1, a.y)], 5
    g.signed[a.x - 1, a.y] = a
    PIECES.turn(g)
    to = (a.x - 1, a.y - 1)
    assert [*g.marks] == [to] == a.wind and g.signed == {to: a}
    a.open = 2
    PIECES.turn(g)
    assert [*g.marks] == [to]                      # spent, it turns nothing


def test_feet_pass_the_mark_on_under_whoever_is_behind_it(meet):
    g, a, x, y = cast(meet, "feet", at=3)
    a.open, me = 9, (g.player.x, g.player.y)
    c = (me[0] + 1, y)
    add(g.marks, c, CHARGE, 5, 1)
    hp, mine = a.hp, g.player.hp
    [o] = [o for o in PIECES.strike(g) if o[2][1][0] == "feet"]
    assert "pass it on" in o[3] and o[4]
    PIECES.do(g, o[2][1])
    assert (g.player.x, g.player.y) == c and a.hp < hp and g.player.hp == mine and yours(g)["legs"]["left"] == HOLDS["staple"] - 1
    sums(g)


def test_feet_pass_nothing_on_into_a_wall(meet):
    g, a, x, y = cast(meet, "feet")
    alone(g)
    me = (g.player.x, g.player.y)
    g.level.tiles[y][x - 1] = "#"
    add(g.marks, (x, y), CHARGE, 5, 1)
    assert me[0] - 1 == x and not PIECES.strike(g)
    hp = g.player.hp
    g.try_move(-1, 0)
    assert g.player.hp < hp


def test_a_creature_with_feet_walks_through_a_fence_and_pushes_it(meet):
    g, a, x, y = meet(at=5)
    c = (a.x - 1, a.y)
    add(g.marks, c, FIRE, 4, 6)
    assert g._walk(a, (x + 1, y)) and (a.x, a.y) == (c[0] + 1, y)
    put(a, "feet")
    assert g._walk(a, (x + 1, y)) and (a.x, a.y) == c and [*g.marks] == [(c[0] - 1, y)] and a.pieces[0]["left"] == HOLDS["staple"] - 1


@pytest.mark.parametrize("junk", [["feet"], ["feet", 3], ["feet", "x"], ["feet", "l"], ["hand", {}], ["wings", None], ["nobody", "l"], [["feet"], 1]])
def test_nothing_a_page_could_send_breaks_it(meet, junk):
    g, *_ = cast(meet, "feet")
    PIECES.hand(junk)
    PIECES.do(g, junk)


# ---------------------------------------------------------------- notes that grew or shrank
def test_one_whose_note_has_grown_wears_what_a_keeper_it_links_to_is_known_for(play):  # noqa: F811
    g = play("world_mega").game
    given = 0
    for land in sorted(g.lands):
        g.known.add(land)
        g._go(LAND + land)
        for note, a in g.holders.items():
            a.turned = "Ascendant"
            g._arm(a, 2)
            g._arm(a, 3)
            if not on(a):
                assert "Ascendant" not in a.name
                continue
            [p], given = on(a), given + 1
            who = next(e for e in g.m["enemies"] if e["sourceNoteId"] == a.lent_by)
            assert p["how"] == "staple" and KINDS[p["k"]].kind == who["archetype"] and a.name.count("Ascendant") == 1 and a.lent_by != note
    assert given


@pytest.mark.parametrize("kind", sorted(t.kind for t in KINDS.values()))
def test_one_blast_takes_from_a_fading_one_what_it_is_known_for(meet, kind):
    g, a, x, y = meet(kind, at=4)
    a.turned, a.name = "Fading", "somebody"
    g._arm(a, 2)
    a.awake, a.hp, a.max_hp = True, 40, 40
    assert a.own and a.name == "Fading somebody" and not on(a)
    if kind == "wisp":
        a.flap = 1
    g._ping(a, 3)
    assert not a.own and a.shape == "jab" and g.trade(a) is None and OWN[kind] not in [w for w, _ in a.score]
    assert [(p["k"], p["torn"]) for p in PIECES.lie(g).values()] == [(next(t.name for t in KINDS.values() if t.kind == kind), False)]
    g._arm(a, 3)                                   # the dark thickens: it does not get it back
    assert a.shape == "jab" and not a.own
    PIECES.lie(g).clear()
    a.hp, a.by = 0, "blow"
    g._fell(a)
    assert not PIECES.lie(g) and a not in g.actors


def test_a_world_with_a_changed_note_reaches_the_game(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    vault = tmp_path / "vault"
    vault.mkdir()

    def write(links):
        for n in "abcdefgh":
            (vault / f"{n}.md").write_text(f"# {n}\n\nWords about {n}.\n\n" + " ".join(f"[[{m}]]" for m in links.get(n, "a")), encoding="utf-8")
        bake.main([str(vault), "-q", "-o", str(tmp_path / "world.json")])
        return Session(str(tmp_path / "world.json"), None, "exploiter", True).game.up

    first = write({"b": "a", "c": "ab", "d": "abc"})
    assert not first.ascended and not first.waned
    then = write({n: "gh" for n in "abcdef"} | {"g": "h", "h": "g"})
    assert then.ascended and then.waned
    again = write({n: "gh" for n in "abcdef"} | {"g": "h", "h": "g"})      # another run on the same world: it is still so
    assert (again.ascended, again.waned) == (then.ascended, then.waned)
    assert str(vault) not in (tmp_path / ".vaultcrawl" / "bakes.json").read_text()
