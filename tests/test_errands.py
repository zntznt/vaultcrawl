"""What a Keeper asks is about how things stand in a real room, and any way of getting there is a way."""
import json

import pytest

from tests.test_relight import play  # noqa: F401
from web.relight import LAND
from web.toys import TOYS, errands

E = next(t for t in TOYS if t.name == "errands")


@pytest.fixture
def asked(play, monkeypatch):  # noqa: F811
    """You stand by a Keeper that has just asked you for this."""
    def go(kind, world="world"):
        monkeypatch.setattr(errands, "KINDS", (kind,) * 3)
        s = play(world)
        g = s.game
        g.m["quests"] = []
        for r in sorted(g.lands):
            g._go(LAND + r)
            if E.wish(g):
                break
        who = E.keeper(g)
        beside(g, who)
        menu = s.reply({"do": "talk"})["menu"]
        s.reply({"do": "close"})
        e = E.of(g)
        assert e and e["k"] == kind and any(g._title(e["note"]) in line for line in menu["lines"])
        g.player.hp = g.player.max_hp = 500
        return s, e, who
    return go


def beside(g, a):
    far = g._reach((a.x, a.y))
    g.player.x, g.player.y = next(c for c in sorted(far, key=lambda c: (far[c], c)) if far[c] == 1 and g.actor_at(*c) is None and c not in g._gates and c not in g.steps)


def offer(s, verb):
    return next((o for o in s.state()["can"] if o[1] == verb), None)


def test_the_parcel_wakes_the_room_falls_with_a_wound_and_is_thanked_for(asked):
    s, e, who = asked("fetch")
    g = s.game
    lord, had = g.holders[e["note"]], sum(g.boons.values())
    assert e["at"] in g._room(e["note"]) and E.goal(g)[0] == e["at"]
    json.dumps(s.state())
    g.player.x, g.player.y = at = e["at"]
    lord.awake = False
    assert "wakes" in E.deed(g)[0]
    s.reply({"do": "act"})
    assert e["held"] and e["at"] is None and lord.awake
    g.marks, lord.x, lord.y = {}, *lord._home
    e["hp"], g.player.hp = 400, 399
    E.settled(g)
    assert not e["held"] and e["at"] == (g.player.x, g.player.y) and at
    E.entered(g, e["at"])
    assert e["held"] and E.busy(g)
    g.actors.remove(lord)                          # it is not the fight that is asked for
    g.holders.pop(e["note"], None)
    g.marks = {}
    for x in g.actors:
        x.awake = False
    assert offer(s, "goto")[2] == [*E.goal(g)[0]] and "parcel" in offer(s, "goto")[3]       # what is in your hands comes before whatever lies near
    beside(g, who)
    g.pass_turn()
    assert e["over"] == "done" and sum(g.boons.values()) > had
    assert E.goal(g) is None and not E.show(g, set())["waits"]


def test_a_room_is_burned_out_whoever_lit_it(asked):
    s, e, _ = asked("burn")
    g = s.game
    dry, had = E.dry(g, e["note"]), sum(g.boons.values())
    assert len(dry) >= errands.DRY
    g.pass_turn()
    assert not e["over"]
    g.level.grass = g.level.grass - dry
    g.pass_turn()
    assert e["over"] == "done" and sum(g.boons.values()) > had


def test_what_it_offers_to_light_can_be_lit(asked):
    s, e, _ = asked("burn")
    g = s.game
    for a in [a for a in g.actors if a.allegiance == "monster"]:
        a._staggered = 99
    n = len(E.dry(g, e["note"]))
    g.player.x, g.player.y = E.goal(g)[0]
    assert "dry grass" in E.deed(g)[0]
    s.reply({"do": "act"})
    for _ in range(12):
        s.reply({"do": "wait"})
    assert len(E.dry(g, e["note"])) < n


def test_the_keeper_walks_with_you_makes_room_and_says_what_it_has_to_say(asked):
    s, e, who = asked("bring")
    g = s.game
    a = g.holders[e["note"]]
    life = a.max_hp
    assert "Take the Keeper" in offer(s, "act")[3]
    s.reply({"do": "act"})
    assert g.led is who
    was, his = (g.player.x, g.player.y), (who.x, who.y)
    if abs(was[0] - his[0]) + abs(was[1] - his[1]) == 1:       # no corridor is closed by whom you lead
        g.try_move(his[0] - was[0], his[1] - was[1])
        assert (g.player.x, g.player.y) == his
    who.hp, e["hp"] = 5, 9
    E.settled(g)
    assert g.led is None and not e["over"]         # hurt, it stays where it is
    g.led = who
    who.x, who.y = next(c for c in sorted(g._room(e["note"])) if g.level.walkable(*c) and g.actor_at(*c) is None)
    e["hp"] = who.hp
    E.settled(g)
    assert e["over"] == "done" and a.max_hp == (life + 1) // 2 and a.hp <= a.max_hp and g.led is None


def test_it_follows_you_on_foot(asked):
    s, e, who = asked("bring")
    g = s.game
    g.actors[:] = [a for a in g.actors if a.allegiance != "monster"]
    s.reply({"do": "act"})
    for _ in range(12):
        to = E.goal(g)
        if e["over"] or not to:
            break
        s.reply({"do": "goto", "arg": [*to[0]]})
        assert g.crossed or g.indoors != (who.y >= getattr(g.level, "below", 1 << 30)) or max(abs(who.x - g.player.x), abs(who.y - g.player.y)) <= 3


def test_no_keeper_dies_of_your_fight(asked):
    s, _, who = asked("bring")
    assert s.game.feels(who, 99) == who.hp - 1


@pytest.mark.parametrize("world", ["world", "world_v2"])
def test_nothing_hollow_is_handed_out(play, world):  # noqa: F811
    s = play(world)
    g = s.game
    seen = set()
    for r in sorted(g.lands):
        g._go(LAND + r)
        who = E.keeper(g)
        g.system("dialogue").on_event(g, "interact", {"target": who})      # walking into it asks as well
        e = E.of(g)
        assert bool(e) == bool([n for n in g.holders if n not in g.hearts])
        if e:
            assert e["note"] in g.holders and e["note"] not in g.hearts
            seen.add(e["k"])
            assert not E.wish(g)                   # one to a country
    assert not g.system("quests").active and seen
    lines = s.reply({"do": "quests"})["menu"]["lines"]
    assert len(lines) == len(g.errands) and all(any(g._title(e["note"]) in li for li in lines) for e in g.errands.values())


def test_what_is_unfinished_in_a_note_goes_first(play):  # noqa: F811
    s = play("world")
    g = s.game
    for r in sorted(g.lands):
        g._go(LAND + r)
        rooms = sorted(n for n in g.holders if n not in g.hearts)
        if rooms:
            break
    g.m["quests"] = [dict(id="q", kind="escort", sourceNoteId=rooms[-1])]
    assert E.wish(g) == ("bring", rooms[-1])


def test_a_keeper_you_have_helped_still_talks(asked, monkeypatch):
    s, e, who = asked("burn")
    g, talk, heard = s.game, s.game.system("dialogue"), []
    e["over"] = "done"
    monkeypatch.setattr(g, "log", heard.append)
    talk.on_event(g, "interact", {"target": who})
    assert heard and not any(line.startswith("Done:") for line in heard)


def test_the_parcel_can_be_had_in_the_middle_of_a_fight(asked):
    s, e, _ = asked("fetch")
    g = s.game
    lord = g.holders[e["note"]]
    lord.awake = True
    g.player.x, g.player.y = at = e["at"]
    g.marks[at] = next(iter(g.marks.values()), 1)
    assert E.deed(g) is None                       # nothing is offered while something is about to land
    E.settled(g)
    assert e["held"] and e["at"] is None


def test_a_keeper_takes_nothing_without_a_word(asked):
    """The first game took a unit of matter for good standing here. Nobody in the browser reads that standing."""
    s, e, who = asked("fetch")
    g = s.game
    e["over"] = "done"                             # nothing left to ask for
    beside(g, who)
    bag = g.system("salvage").inventory(g)
    bag.add({"scrap": 5})
    had = bag.total()
    for _ in range(3):
        g.interact()                               # what A comes to when nothing else is to be had
    assert bag.total() == had
