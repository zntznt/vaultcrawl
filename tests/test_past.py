"""What earlier runs and the shrines leave you: a grave tells what killed you, and every country throws its own dice for a shrine."""
import json
from types import SimpleNamespace as N

import pytest

from runtime.sacrifice import SacrificeSystem
from tests.test_relight import play  # noqa: F401
from web.heavy import BURDENS
from web.relight import BODY, HALL, LAND
from web.toys import TOYS
from web.toys.signs import RULE, WHOSE

SIGNS = next(t for t in TOYS if t.name == "signs")


def die(s, a):
    s.game.player.hp, s.game.spare, s.game.standins = 1, 0, 0
    s.game._wound(a, 9)
    assert not s.game.alive


def grave(s, *has):
    """You stand on the grave in the hall on which all of this is written."""
    g = s.game
    if g.land != HALL:
        g._go(LAND + HALL)
    g.player.x, g.player.y = next(c for c, text in g._graves.items() if all(h in text for h in has))
    can = s.state()["can"]
    assert sum(o[0].lower() == "g" for o in can) == 1, can          # one key, one thing
    return next(o for o in can if o[1] == "grave")


def odd(g):
    return next(a for a in g.holders.values() if getattr(a, "burden", ""))


def test_the_next_run_knows_what_killed_you_once_you_have_read_it(play):  # noqa: F811
    s = play("world")
    a = odd(s.game)
    k, note, land = a.burden, a.source, s.game.land
    die(s, a)
    s.new()
    grave(s, BURDENS[k].word)
    assert k not in s.game.__dict__.get("heavy_known", ())          # it lies there, and you have not read it
    menu = s.reply({"do": "grave"})["menu"]
    assert any(BURDENS[k].rule in line for line in menu["lines"]) and s.game.heavy_known == [k]
    s.reply({"do": "grave"})
    assert s.game.heavy_known == [k]
    json.dumps(s.state())
    s.game._go(LAND + land)
    b = s.game.holders[note]
    assert b.burden == k and SIGNS.lacks(s.game, note, b) == WHOSE < RULE      # whose room it is you still find out at the door


def test_whoever_stands_in_for_it_counts_as_it(play):  # noqa: F811
    s = play("world")
    a = odd(s.game)
    die(s, N(name="a page", lord=a, x=a.x, y=a.y))
    s.new()
    assert grave(s, BURDENS[a.burden].rule)


@pytest.mark.parametrize("who", ["plain", "ground"])
def test_a_grave_without_a_rule_teaches_none(play, who):  # noqa: F811
    s = play("world")
    a = None if who == "ground" else next(a for a in s.game.holders.values() if not getattr(a, "burden", ""))
    die(s, a)
    s.new()
    grave(s, "slain by")
    lines = " ".join(s.reply({"do": "grave"})["menu"]["lines"])
    assert not s.game.__dict__.get("heavy_known") and not any(b.rule in lines for b in BURDENS.values()) and "floor" not in lines and "DEF" not in lines


def test_the_last_of_many_is_not_the_one_that_is_left_out(play, tmp_path):  # noqa: F811
    s = play("world")
    die(s, None)
    at = tmp_path / ".vaultcrawl" / "graves.json"
    data = json.loads(at.read_text())
    [(seed, _)] = data.items()
    data[seed] = [dict(pos=[i, 0], text=f"slain by number {i}.") for i in range(300)]
    at.write_text(json.dumps(data))
    s.new()
    assert any("number 299." in t for t in s.game._graves.values())


def test_every_country_throws_its_own_dice():
    sac, some = SacrificeSystem(), 0
    level = N(w=9, h=9, tiles=[["."] * 9 for _ in range(9)], rooms=[], walkable=lambda x, y: 0 <= x < 9 and 0 <= y < 9)
    for seed in range(40):
        has = []
        for land in (f"w{i}" for i in range(6)):
            sac.on_floor_enter(N(seed=seed, floor=1, max_floor=26, land=land, level=level, player=N(x=0, y=0), _overlay={}))
            has.append(bool(sac.shrines))
        some += 0 < sum(has) < 6
    assert some > 25


def shrine(s, kind):
    g = s.game
    sac = g.system("sacrifice")
    from runtime.sacrifice import _OFFERINGS
    sac.shrines[g.player.x, g.player.y] = [o for o in _OFFERINGS if o[1] == kind]
    return g, sac


@pytest.mark.parametrize("kind", ["sigil", "matter", "effect"])
def test_a_shrine_takes_what_it_says_and_gives_what_it_says(play, kind):  # noqa: F811
    s = play("world")
    g, sac = shrine(s, kind)
    g.marks.clear()
    sig, bag = g.system("sigils"), g.system("salvage").inventory(g)
    sig.slots[:] = [dict(ability="Phase", base="Phase", durability=3, note="x", role="hub")]
    bag.add({"scrap": 5})
    g.system("effects").collected.update(small="a", drift="b")
    was, saw = g.might(), g.system("knowledge")._sight(g)
    menu = s.reply({"do": "act"})["menu"]
    assert len(menu["options"]) == 1 and menu["title"] == "Renunciation Shrine"
    assert sac.shrines and s.reply({"do": "act"})["menu"] == menu     # you left it be, and it is still there
    assert kind != "effect" or "Umbrella" in menu["options"][0]
    s.reply({"do": "act", "arg": 0})
    assert not sac.shrines and g._pending_sacrifice is None
    assert dict(sigil=not sig.slots and g.might() == was + 2, effect=[*g.system("effects").collected] == ["small"] and g.system("knowledge")._sight(g) == saw + 4,
                matter=not bag.total() and [o["base"] for o in sig.slots] == ["Phase", "Ward"])[kind]


def test_nobody_is_asked_for_what_costs_nothing_and_the_shrine_waits(play):  # noqa: F811
    s = play("world")
    g, sac = shrine(s, "rest")
    g.marks.clear()
    g.system("knowledge").known.add(sorted(g.m["graph"]["nodes"])[0])
    g.system("sigils").slots.clear()
    g.system("salvage").inventory(g).reset()
    for _ in range(4):
        g.wait()
    assert not sac.can_renounce(g, "rest") and not sac.can_renounce(g, "note")
    assert not any("shrine" in o[3] for o in s.state()["can"]) and "menu" not in s.reply({"do": "act"}) and sac.shrines
    g.system("salvage").inventory(g).add({"scrap": 1})
    assert any("shrine" in o[3] for o in s.state()["can"])


def test_a_shrine_can_be_walked_to(play):  # noqa: F811
    from web.relight import gap
    found = 0
    for name in ("world", "world_v2"):
        for seed in range(6):
            s = play(name)
            g = s.game
            g.seed = f"{g.seed}:{seed}"
            for r in [r for r in g.lands if not g.lands[r]["still"] and LAND + r not in g._realms]:
                g._go(LAND + r)
                far = g._reach((g.player.x, g.player.y))
                for c in g.system("sacrifice").shrines:
                    found += 1
                    assert c in far or any(gap(c, d) <= 1 for d in far), (name, seed, r, c)
    assert found


def test_you_are_shown_to_a_grave_that_has_something_to_tell(play):  # noqa: F811
    s = play("world")
    die(s, odd(s.game))
    s.new()
    assert "Walk to the grave" in s.nearby()[2]   # from where you wake
    grave(s, "slain by")
    g = s.game
    x, y = g.player.x, g.player.y
    g.player.x, g.player.y = next(c for c in sorted(g._reach((x, y))) if max(abs(c[0] - x), abs(c[1] - y)) == 2)
    g._arrive()
    assert s.nearby()[0] == (x, y) and "grave" in s.nearby()[2]
    s.reply({"do": "grave"})                   # not standing on it: nothing read
    assert s.nearby()
    g.player.x, g.player.y = x, y
    s.reply({"do": "grave"})
    g.player.x, g.player.y = next(c for c in sorted(g._reach((x, y))) if max(abs(c[0] - x), abs(c[1] - y)) == 2)
    assert not (s.nearby() or ((), 0, ""))[2].startswith("Walk to the grave")


def test_what_the_shrine_says_in_the_browser_is_what_it_does():
    from runtime.sacrifice import SIGHT_PER_RENUNCIATION, SIGIL_ATK_GAIN, _OFFERINGS
    from web.serve import GIVES
    assert f"does {SIGIL_ATK_GAIN} more" in GIVES["sigil"] and f"see {SIGHT_PER_RENUNCIATION} squares" in GIVES["effect"]
    assert GIVES.keys() == {k for _, k, _ in _OFFERINGS} - {"note", "rest"}


def hurt(g, part, times):
    for _ in range(times):
        BODY._harm(g, BODY.of(g), part)


def test_what_was_whole_of_you_is_there_for_who_comes_after(play):  # noqa: F811
    """A grave says which parts of you were never injured, but for the one the last blow found. Whoever needs one takes it, once."""
    s = play("world")
    hurt(s.game, "head", 1)
    s.game.at, s.game.deed = (s.game.player.x, s.game.player.y), "arms"
    die(s, None)                                                    # by the ground, on your arms
    s.new()
    g = s.game
    grave(s, "Still whole: torso, legs.")
    c = (g.player.x, g.player.y)
    assert "Still whole: torso, legs." in s.reply({"do": "grave"})["menu"]["lines"] and not BODY.hopes(g)
    hurt(g, "legs", 1)
    assert not s.reply({"do": "grave"})["menu"]["options"]          # light: it heals by itself
    hurt(g, "legs", 2)
    hurt(g, "arms", 2)
    g.player.hp = g.player.max_hp
    assert BODY.hopes(g) == [c]
    menu = s.reply({"do": "grave"})["menu"]
    assert menu["do"] == "grave" and menu["options"] == ["Take its legs, and leave yours"]
    turn = g.turn
    for junk in (5, -1, "legs", [0]):
        s.reply({"do": "grave", "arg": junk})
    assert g.turn == turn
    s.reply({"do": "grave", "arg": 0})
    assert set(BODY.of(g)["ill"]) == {"arms"} and g.turn == turn + 1 and not BODY.hopes(g)
    hurt(g, "legs", 3)
    menu = s.reply({"do": "grave"})["menu"]
    assert not menu["options"] and "Still whole: torso." in menu["lines"]


def test_only_the_last_few_graves_have_anything_and_you_hope_until_you_have_read_them(play, tmp_path):  # noqa: F811
    from web.toys.body import DUST
    s = play("world")
    die(s, None)
    at = tmp_path / ".vaultcrawl" / "graves.json"
    data = json.loads(at.read_text())
    [(seed, _)] = data.items()
    data[seed] = [dict(pos=[i, 0], text=f"slain by number {i}." + "\nStill whole: legs." * (i in (1, 8))) for i in range(10)]      # some of them from before graves said so
    at.write_text(json.dumps(data))
    s.new()
    g = s.game
    if g.land != HALL:
        g._go(LAND + HALL)
    hurt(g, "legs", 2)
    three = list(g._graves)[:DUST]
    assert [g._graves[c].split("\n")[0] for c in three] == [f"slain by number {i}." for i in (9, 8, 7)] and BODY.hopes(g) == three
    for c in [*three, next(c for c, t in g._graves.items() if "number 1." in t)]:
        g.player.x, g.player.y = c
        menu = s.reply({"do": "grave"})["menu"]
        assert bool(menu["options"]) == (c == three[1])
    assert "What was whole of you here is gone." in menu["lines"] and BODY.hopes(g) == [three[1]]
