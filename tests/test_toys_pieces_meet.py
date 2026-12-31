"""What the pieces of web/pieces do with the rest of the game. Nobody wrote these down anywhere as rules: each is two of them at work."""
from tests.test_toys_pieces import alone, cast, crystal, meet, play, put  # noqa: F401
from web.marks import ACID, CHARGE, FIRE, ICE, LIGHT, add


def test_a_ring_of_the_fists_sets_off_a_crystal_that_lies_in_it(meet):
    g, a, x, y = cast(meet, "fists")
    a.open = 9
    c = (x + 2, y + 1)
    crystal(g, c, ICE)
    g.try_move(1, 0)
    g.wait(False)
    assert c not in g.loads
    g.wait(False)
    one = 40 - a.hp

    g, a, x, y = cast(meet, "fists")
    a.open = 9
    g.try_move(1, 0)
    g.wait(False)
    g.wait(False)
    assert one > 40 - a.hp                         # and it hits harder for it


def test_two_rings_of_two_colours_multiply(meet):
    g, a, x, y = cast(meet, "fists")
    a.open = 9
    add(g.marks, (a.x, a.y), ICE, 2, 2)
    g.try_move(1, 0)
    assert {i for i, v in enumerate(g.marks[a.x, a.y][0]) if v} == {FIRE, ICE}


def test_a_tail_carries_a_mark_to_a_crystal_and_that_sets_it_off(meet):
    g, a, x, y = cast(meet, "tail")
    alone(g)
    me = (g.player.x, g.player.y)
    add(g.marks, (me[0], me[1] - 1), FIRE, 4, 2)
    crystal(g, (me[0] + 1, me[1] - 1), ICE)
    g.wait(False)
    g.wait(False)
    assert (me[0] + 1, me[1] - 1) not in g.loads


def test_a_ring_of_fists_goes_into_shut_wings(meet):
    g, a, x, y = cast(meet, "fists")
    put(a, "wings")
    a.hp = a.max_hp = 200
    for _ in range(3):
        a.open, a.stood, a.was = 0, (a.x, a.y), (a.x, a.y)
        g.try_move(1, 0)
    assert any(a.inside)


def test_horns_drive_it_onto_a_crystal_and_a_run_goes_further(meet):
    g, a, x, y = cast(meet, "horns")
    a.open = 5
    c = (a.x + 1, a.y)
    crystal(g, c, CHARGE)
    g.try_move(1, 0)
    assert c not in g.loads                        # it lands in it

    g, a, x, y = cast(meet, "horns")
    a.open = 5
    was = a.x
    g.run = 3
    g.try_move(1, 0)
    assert a.x - was >= 2 and g.player.x == was


def test_feet_push_a_mark_onto_another_and_the_two_multiply(meet):
    g, a, x, y = cast(meet, "feet", at=3)
    a.open = 9
    me = (g.player.x, g.player.y)
    add(g.marks, (me[0] + 1, y), CHARGE, 3, 1)
    add(g.marks, (me[0] + 2, y), ACID, 3, 1)
    g.try_move(1, 0)
    assert (a.x, a.y) == (me[0] + 2, y) and 40 - a.hp > 3 + 3


def test_a_creature_with_a_hand_can_be_made_to_undo_itself(meet):
    g, a, x, y = meet(at=4)
    a.score = [("leap", LIGHT)]
    put(a, "hand", **{"in": ACID})
    assert g._lay(a, 0, 1)
    assert not any(v[0] for v in g.ahead()[0].values())


def test_its_note_and_its_burden_do_not_get_in_each_others_way(meet):
    """A plate that has come off, or a deaf one that has turned round, says nothing about its note."""
    for how in ("bare", "turned"):                 # the names web/heavy uses
        g, a, x, y = meet("wisp", at=5)
        setattr(a, how, 1)
        assert g.trade(a) is not None
        g._arm(a, 2)
        assert not getattr(a, "own", None)
