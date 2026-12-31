"""Machines are there for whoever gets to them first, and never hurt who set them off."""
from tests.test_toys_brews import play  # noqa: F401
from tests.test_toys_vault import field
from web.marks import FIRE, ORTH, add
from web.places import KIND, RIGS
from web.toys import TOYS

RACE = next(t for t in TOYS if t.name == "race")


def scene(g, kind="ladle", who="warden"):
    """You, a machine three squares off in your row, and one of them two squares beyond it."""
    foe = next(iter(g.holders.values()))
    x, y = field(g, "ready")
    del g.rigs[x + 1, y]
    x -= 2
    g.player.x, g.player.y = x, y
    g.rigs[x + 3, y] = [kind, 0]
    g.actors.append(foe)
    foe.x, foe.y, foe.kind, foe.pieces = x + 5, y + 1, who, []
    g._rouse(foe)
    from web.toys.senses import wits
    wits(foe).update(pin=None, lost=False)
    foe.open, foe._staggered = 0, 0
    g._arrive()
    g._look()
    return foe, (x + 3, y)


def test_it_goes_there_and_sets_it_off(play):  # noqa: F811
    g = play("world").game
    foe, rig = scene(g)
    assert RACE.wants(g, foe) == (rig, (rig[0] + 1, rig[1]))
    while (foe.x, foe.y) != (rig[0] + 1, rig[1]):
        assert RACE.leads(g, foe)
    life = foe.hp
    assert RACE.leads(g, foe) and g.rigs[rig][1] and (g.player.x, g.player.y) in g.marks and (foe.x, foe.y) not in g.marks
    assert g.marks[g.player.x, g.player.y][1] == 2 and (g.fair() or g.knotted())
    assert not any(gone.get((foe.x, foe.y), (0,))[0] for gone in g.ahead()) and foe.hp == life
    assert RACE.wants(g, foe) is None              # it rests now, for both of you


def test_you_can_be_first_or_in_the_way(play):  # noqa: F811
    g = play("world").game
    foe, rig = scene(g)
    g.rigs[rig][1] = 5
    assert RACE.wants(g, foe) is None
    g.rigs[rig][1] = 0
    g.player.y += 1                                # out of its line
    assert RACE.wants(g, foe) is None


def test_it_takes_a_hand(play):  # noqa: F811
    g = play("world").game
    foe, _ = scene(g, who="wisp")
    assert RACE.wants(g, foe) is None
    foe.pieces = [dict(k="hand", e=0, torn=False, how="staple", left=3)]      # somebody else's will do
    assert RACE.wants(g, foe)


def test_whoever_works_one_is_not_hurt_by_it(play):  # noqa: F811
    """With things about to go off all round, which is where one spills into the other."""
    for kind in RIGS:
        for e in range(6):
            g = play("world").game
            x, y = field(g, "ready")
            g.rigs[x + 1, y][0] = kind
            for i, j in ((1, 1), (1, -1), (2, 0), (0, 1)):
                add(g.marks, (x + i, y + j), e, 5, 1)
            was = (g.ahead()[0].get((x, y), (0,)))[0]
            if w := g.tipped((x + 1, y), (1, 0)):
                assert w["me"] <= was, (kind, e, w["me"], was)
    assert KIND and FIRE == 0 and len(ORTH) == 4


def test_it_aims_where_it_last_had_you_and_is_never_hurt_by_it(play):  # noqa: F811
    """From right behind a machine it cannot see you: step aside, and it goes off at nothing. It takes nothing from it either, for as long as it lasts."""
    done = 0
    for kind in KIND:
        g = play("world").game
        foe, rig = scene(g, kind)
        foe.x, foe.y = rig[0] + 1, rig[1]
        if not RACE.wants(g, foe):                 # not every one of them reaches three squares along
            continue
        assert RACE.leads(g, foe), kind
        done += 1
        laid, life = {c for c, by in g.signed.items() if by is foe}, foe.hp
        assert laid and (foe.x, foe.y) not in laid
        g.player.y += 2 if (g.player.x, g.player.y + 2) not in laid else 3
        mine = g.player.hp
        for _ in range(3):
            g.marks = {c: m for c, m in g.marks.items() if c in laid}      # only what came out of the machine
            g.wait()
            assert foe.hp >= life and g.player.hp >= mine, (kind, foe.hp, life)
    assert done > 2
