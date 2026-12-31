"""The browser view: every verb answers, the page can follow, and nobody else can read the notes."""
import re
import http.client
import itertools
import json
import random
import shutil
import subprocess
import threading
from collections import Counter
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from web.marks import add
from web.relight import LAND, tag
from web.serve import DIRS, Session, handler

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
VERBS = sorted(n[3:] for n in dir(Session) if n.startswith("do_"))


def _session(name, tmp_path, hall=False):
    s = Session(str(shutil.copy(EXAMPLES / f"{name}.json", tmp_path)), None, "exploiter", False)
    if not hall:                                   # through the first door, which never leads anywhere empty
        s.game._go(LAND + s.game.m["first"][0])
    return s


@pytest.mark.parametrize("name", ["world", "world_v2", "world_mega"])
def test_any_verb_in_any_order_answers(name, tmp_path):
    s, rng = _session(name, tmp_path, hall=True), random.Random(name)
    first = s.reply({"hello": 1})
    realm = first["realm"]["id"]
    assert first["keys"] and first["state"]["can"]
    for _ in range(500):
        do = rng.choice(VERBS + ["move", "explore"] * 12)
        arg = rng.choice([None, rng.choice(sorted(DIRS)), -1, 0, 99, "zz", [3, 4], ["x", None], {}])
        if rng.random() < 0.05 and s.game._gates:
            s.game.player.x, s.game.player.y = rng.choice(sorted(s.game._gates))
        r = s.reply({"do": do, "arg": arg, "realm": realm})
        while r.get("menu", {}).get("options"):
            m = r["menu"]
            r = s.reply({"do": m["do"], "arg": rng.randrange(-1, len(m["options"])), "realm": realm})
        json.dumps(r)
        st = r["state"]
        assert ("realm" in r) == (st["realm"] != realm)     # new ground is always described, once
        realm = st["realm"]
        assert st["me"]["y"] * s.game.level.w + st["me"]["x"] in st["vis"]
        assert len({a["id"] for a in st["actors"]}) == len(st["actors"])
        if not st["alive"] or st["won"]:
            realm = s.reply({"do": "new"})["realm"]["id"]


def test_a_blow_is_reported_with_what_it_cost(tmp_path):
    s = _session("world", tmp_path)
    g = s.game
    foe = next(a for a in g.actors if g.hostile(g.player, a) and not getattr(a, "burden", ""))
    here = next((foe.x + d[0], foe.y + d[1]) for d in DIRS.values()
                if g.level.walkable(foe.x + d[0], foe.y + d[1]) and not g.actor_at(foe.x + d[0], foe.y + d[1]))
    g.player.x, g.player.y = here
    before = foe.hp
    fx = s.reply({"do": "goto", "arg": [foe.x, foe.y]})["state"]["fx"]
    mine = next(f for f in fx if f["t"] == "hit" and f["b"] == foe._tag)
    assert mine["a"] == g.player._tag and mine["n"] > 0 and before - mine["n"] <= max(foe.hp, 0)


def test_the_page_hears_what_the_engine_keeps_to_itself(tmp_path):
    """Sigils firing, sigils fraying, forging, lightning, and who a corpse was."""
    s = _session("world", tmp_path)
    g, sig, props = s.game, s.game.system("sigils"), s.game.system("reactions").props
    g.actors.clear()
    here = (g.player.x, g.player.y)

    def heard(kind):
        return [f for f in s.state()["fx"] if f["t"] == kind]
    sig.slots = [dict(note="", role="hub", ability="Epic Recall", base="Recall", durability=1)]
    g.player.hp = 3
    s.reply({"do": "cast"})
    fx = s.reply({"do": "cast", "arg": 0})["state"]["fx"]
    assert [(f["what"], f["broke"]) for f in fx if f["t"] == "cast"] == [("Recall", True)]
    sig.slots = [dict(note="", role="leaf", ability="Ward", base="Ward", durability=2)]
    props[here] = {"charged"}
    sig._corrode(g)
    assert [(f["what"], f["broke"]) for f in heard("fray")] == [("Ward", False)]
    del props[here]
    g.emit("forge_used", ability="Echo", tier=1)
    assert [(f["what"], f["tier"]) for f in heard("forge")] == [("Echo", 1)]
    sky, bolts = g.system("weather"), []
    for _ in range(20):
        before = {c for c, v in props.items() if "fire" in v}
        sky._static_storm(g, g.system("reactions"), [(x, y) for y, r in enumerate(g.level.tiles)
                                                     for x, c in enumerate(r) if c == "."])
        new = {c for c, v in props.items() if "fire" in v} - before
        assert {tuple(f["at"]) for f in heard("bolt")} == new
        bolts += new
    assert bolts
    s.new()
    g = s.game
    foe = next(a for a in g.actors if a.source)
    foe.x, foe.y = here = (g.player.x, g.player.y)
    g.kill(foe, "test")
    left = next(t for t in s.state()["things"] if t[0] == "corpse" and tuple(t[1:3]) == here)[3]
    assert left["who"] == foe.name and left["note"] == foe.source and left["left"] > 0


@pytest.mark.parametrize("name", ["world", "world_mega"])
def test_every_stair_drawn_leads_somewhere(name, tmp_path):
    s = _session(name, tmp_path)
    g = s.game
    for foe in list(g.holders.values()):            # a way down opens once its rooms are lit
        g.kill(foe, "test")
    g.player.x, g.player.y = sorted(pos for r, pos in g.doors.items() if r != g.last_region)[0]
    s.reply({"do": "down"})
    assert g.current_z == -1
    for cell, (up, _to) in sorted(s.ways().items()):
        g.player.x, g.player.y = cell
        was, realms, z = s.realm_id(), dict(g._realms), g.current_z
        s.reply({"do": "up" if up else "down"})
        assert s.realm_id() != was, (cell, realms.keys(), z)
        back = next(c for c, (_u, _t) in s.ways().items() if g._gates.get(c) == was.split(":")[0])
        g.player.x, g.player.y = back
        s.reply({"do": "up"})
        assert s.realm_id() == was


def test_only_this_page_gets_in(tmp_path):
    s = _session("world", tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), None)
    port = srv.server_address[1]
    srv.RequestHandlerClass = handler(s, port)
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def ask(method, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        c.request(method, path, body, {k.replace("_", "-"): v for k, v in headers.items()})
        return c.getresponse().status
    js = {"Content_Type": "application/json"}
    try:
        assert ask("GET", "/") == 200
        assert ask("POST", "/act", '{"hello":1}', **js) == 200
        assert ask("POST", "/act", '{"hello":1}', Origin="https://elsewhere.example", **js) == 403
        assert ask("POST", "/act", '{"hello":1}', Host="elsewhere.example", **js) == 403
        assert ask("POST", "/act", '{"hello":1}', Content_Type="text/plain") == 403
        assert ask("POST", "/act", "not json", **js) == 400
        assert ask("POST", "/act", "", Content_Length="lots", **js) == 403
        assert ask("POST", "/act", '{"do":"art","arg":[["x"],"h"]}', **js) == 200
        assert ask("GET", "/../examples/world.json") == 404
        assert ask("GET", "/serve.py") == 404
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.parametrize("seed", range(6))
def test_the_page_never_offers_what_does_not_work(tmp_path, monkeypatch, seed):
    """Take the page at its word: whatever it offers does something, every step it calls safe is safe,
    and every ability does exactly what it said it would."""
    monkeypatch.setenv("HOME", str(tmp_path))
    s = Session(str(shutil.copy(EXAMPLES / "world_mega.json", tmp_path)), None, "exploiter", False)
    rng, took, asked = random.Random(seed), Counter(), 0
    s.game.relit = 9                               # every art learned from the start
    while s.game.alive and not s.game.won and s.game.turn < 330 and asked < 1100:
        g, asked = s.game, asked + 1
        g.sparks = max(g.sparks, 1)
        g.player.hp = g.player.max_hp
        st, me = s.state(), g.player._tag
        turn, said = g.turn, len(g.messages)
        arts = [(a["name"], k, w) for a in st["arts"] for k, w in a["ways"].items()]
        if st["safe"] and rng.random() < .6:
            x, y = rng.choice(st["safe"])
            s.act("move", next(k for k, d in DIRS.items() if d == (x - g.player.x, y - g.player.y)))
            assert not any(f["t"] == "hit" and f["b"] == me for f in g.fx)
            took["safe"] += 1
        elif arts and st["marks"] and rng.random() < .4:
            name, way, would = rng.choice(arts)
            foes = {tag(a) for a in g.actors if a.allegiance == "monster"}      # a hare in the blast is not a foe
            s.act("art", [name, way or None])
            assert g.turn == turn + 1
            i = next((i for i, f in enumerate(g.fx) if f["t"] == "boom"), len(g.fx))
            hits = {f["b"]: f["n"] for f in g.fx[i:] if f["t"] == "hit" and not f["a"] and "link" in f}   # a blast is nobody's blow
            sure, tied = (sum(n for b, n in got if b in foes) for got in (hits.items(), [(f["b"], f["n"]) for f in g.fx[i:] if f["t"] == "fate"]))
            assert sure <= would["hurt"] <= sure + tied        # who shares a fate may have lost some of it before its own turn came
            assert (me in hits) == bool(would["me"]) or g.boons["figure"]
            took[name] += 1
        elif st["can"]:
            key, verb, arg, words, _ = rng.choice(st["can"])
            d = DIRS.get(arg, (0, 0)) if isinstance(arg, str) else (0, 0)
            foe = g.actor_at(g.player.x + d[0], g.player.y + d[1]) if d != (0, 0) else None
            if verb == "toss":                     # it goes for what it was said to go for, not for whoever is beside you
                foe = (g.flung(*d) or {}).get("foe")
            life, rig = foe and foe.hp, verb == "move" and st["push"].get(arg)
            menu = s.act(verb, arg).get("menu")
            if verb in ("talk", "act", "forge", "line"):      # these open a menu
                assert menu or g.turn > turn or len(g.messages) > said, words
                if menu:
                    s.act(verb, -1)
            else:
                assert g.turn > turn or len(g.messages) > said, words
            if "next turn" in words or "the plate:" in words:               # it goes off now, and the ground shows it for a turn before it hurts
                assert any(f["t"] == "corner" or f["t"] == "lay" and not f["a"] for f in g.fx) or g.sown, words
                assert "the plate:" not in words or any(f["t"] == "click" for f in g.fx), words
            elif foe:                              # a strike lands, and a shove puts it where the blast is
                assert foe.hp < life or foe not in g.actors or any(f["t"] in ("hit", "fold") and f["b"] == tag(foe) and f["n"] for f in g.fx), words
            took["rig" if rig else verb] += 1
        else:
            s.act("wait")
    assert took["move"] and took["explore"] and took["safe"] and sum(took[a] for a in ("Phase", "Rally", "Ward", "Recall", "Echo")) > 5


def test_a_ward_on_a_chest_is_told_before_you_open_it(tmp_path, monkeypatch):
    """On the map, with its number, and on the key; no walk to somewhere else goes over it, and nobody is offered the last of their life for one."""
    from runtime.caches import PERIL_DMG
    monkeypatch.setenv("HOME", str(tmp_path))
    s = Session(str(shutil.copy(EXAMPLES / "world.json", tmp_path)), None, "exploiter", False)
    g = s.game
    g._go("land:" + g.m["first"][0])
    g.actors[:], me = [], (g.player.x, g.player.y)
    far = g._reach(me)
    c = min(t for t in far if far[t] == 2 and t not in g._busy() and t not in g.steps and t not in g._gates)
    g.system("caches").caches = {c: dict(note="", material="scrap", peril="flammable", aged=False)}
    assert ["cache", *c, [PERIL_DMG, "fire"]] in s.things({c})
    s.visible = lambda: {c}
    assert s.nearby()[2] == f"Open the chest: its ward takes {PERIL_DMG} life"
    was, g.player.hp = g.player.hp, PERIL_DMG
    assert (s.nearby() or ("", "", ""))[2] != f"Open the chest: its ward takes {PERIL_DMG} life"
    g.player.hp = was
    for _ in range(4):
        if (g.player.x, g.player.y) != c:
            g.try_move(*g.route(c))
    assert g.player.hp == was - PERIL_DMG and c not in g.system("caches").caches


def test_a_sigil_pays_for_an_ability_when_no_spark_can(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    s = Session(str(shutil.copy(EXAMPLES / "world.json", tmp_path)), None, "exploiter", False)
    g, slots = s.game, s.game.system("sigils").slots
    slots[:] = [dict(note="", role="", ability="Rally", base="Rally", durability=1, quality=0)]
    g.relit, g.sparks, g.ground = 0, 0, g.level
    add(g.marks, (g.player.x, g.player.y), 2, 1, 3)
    rally = next(a for a in s.arts() if a["name"] == "Rally")
    assert not rally["known"] and rally["charges"] == 1 and rally["ways"][""]["me"] == 1
    s.act("art", ["Rally", None])
    assert not any(x["base"] == "Rally" for x in slots) and not g.marks


def test_every_figure_can_be_sketched_and_every_letter_is_drawn():
    """A foe's card shows its attack on a page of nine tiles, with you standing in it."""
    from web.figures import SMALL, WIDE, plan
    for shape in (*SMALL, *WIDE):
        p = plan(shape)
        assert [p["you"], 0] in [t[:2] for t in p["tiles"]], shape
        assert all(abs(x) <= 4 and abs(y) <= 4 and n >= 0 for x, y, n in p["tiles"]), shape
    face = (Path(__file__).parent.parent / "web" / "desk.js").read_text()
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789":
        assert re.search(rf"[ {{]{ch}: \"", face), ch


def test_no_element_is_told_by_its_color_alone():
    """Each has a sign of its own on the ground and in the help, and no two signs are nearly the same."""
    web = Path(__file__).parent.parent / "web"
    names = re.findall(r'"(\w+)"', re.search(r"const ELEMENTS = \[(.*?)\]", (web / "hud.js").read_text())[1])
    signs = dict(re.findall(r'(\w+): "([.#|]+)"', re.search(r"Object\.entries\(\{(.*?)\}\)", (web / "art.js").read_text())[1]))
    assert len(names) == 6 and set(names) == set(signs)
    for a, b in itertools.combinations(names, 2):
        assert len(signs[a]) == 55 and sum(x != y for x, y in zip(signs[a], signs[b])) >= 12, (a, b)


@pytest.mark.skipif(not shutil.which("node"), reason="runs a line of the page's own code")
def test_life_is_spoken_when_it_matters_and_not_at_every_breath():
    line = re.search(r"^const lifeNews = .*$", (Path(__file__).parent.parent / "web" / "hud.js").read_text(), re.M)[0]
    asked = [(None, 30, 30), (30, 30, 30), (30, 26, 30), (20, 23, 30), (27, 30, 30), (3, 11, 30), (2, 10, 30, True), (10, 10, 30, True), (None, 10, 30, True)]
    said = json.loads(subprocess.run(["node", "-e", f"{line} console.log(JSON.stringify({json.dumps(asked)}.map(a => lifeNews(...a))))"],
                                     capture_output=True, text=True, check=True).stdout)
    assert said == ["", "", "You lose 4 life, 26 of 30 left.", "", "You have all your life back, 30.", "You get 8 life back, 11 of 30.",
                    *["That blow would have killed you. You get back up, 10 of 30 life."] * 2, ""]


@pytest.mark.parametrize("seed", range(4))
def test_a_machine_does_what_it_says_and_shuts_nobody_in(tmp_path, monkeypatch, seed):
    """Every kind of machine, worked from every side among real foes: the damage is the damage promised."""
    from web.places import PLACES, RIGS
    monkeypatch.setenv("HOME", str(tmp_path))
    s = _session("world_mega", tmp_path)
    g, rng, worked = s.game, random.Random(seed), Counter()
    assert g.rigs and all(any(c in g._reach((g.player.x, g.player.y)) for c in g._room(n)) for n in g.holders)
    spots = sorted(g.rigs)
    for n in range(40):
        at, (dx, dy) = spots[(n * 7 + seed) % len(spots)], rng.choice(list(DIRS.values()))
        me = (at[0] - dx, at[1] - dy)
        if not g.level.walkable(*me) or g.actor_at(*me) is not None:
            continue
        kind = list(RIGS)[(n + seed) % len(RIGS)]
        g.rigs[at], g.marks, g.sown, g.player.x, g.player.y, g.player.hp = [kind, 0], {}, [], *me, g.player.max_hp
        for a in list(g.holders.values())[n % 5:n % 5 + 3]:     # three foes about the machine, and marks to print
            free = [c for i in range(-3, 4) for j in range(-3, 4) if g.level.walkable(*(c := (at[0] + i, at[1] + j)))
                    and g.actor_at(*c) is None and c != me]
            if free:
                a.x, a.y = rng.choice(free)
                a.hp = a.max_hp
                if kind == "press" and (a.x, a.y) != me:
                    add(g.marks, (a.x, a.y), 0, 3, 2)
        way = next(k for k, d in DIRS.items() if d == (dx, dy))
        would = s.state()["push"].get(way)
        if would is None:
            continue
        foes, turn = {tag(a) for a in g.actors if a.allegiance == "monster"}, g.turn
        g.fx = []
        s.act("move", way)
        assert g.turn == turn + 1 and g.rigs[at][1] > 0
        hits = {f["b"]: f["n"] for f in g.fx if f["t"] == "hit" and not f["a"] and "link" in f}      # the blast itself, and not what somebody ran into afterwards
        assert sum(n for b, n in hits.items() if b in foes) == would["hurt"], kind
        worked[kind] += 1
        g.sparks = 0
        if any(f["t"] == "shove" and f["what"] == "you" for f in g.fx):     # a corner threw you out of the way in the same turn (web/toys/corners.py)
            g.player.x, g.player.y = me
        assert (g.player.x, g.player.y) == me and way not in s.state()["push"]      # and it needs a rest
    assert len(worked) >= 5, worked
    assert all(rule and a in RIGS and b in RIGS for rule, a, b in PLACES.values())


def test_each_kind_of_country_bends_the_law_its_own_way(tmp_path, monkeypatch):
    from web.places import PLACES
    monkeypatch.setenv("HOME", str(tmp_path))
    s = Session(str(shutil.copy(EXAMPLES / "world_mega.json", tmp_path)), None, "exploiter", False)
    g, laws = s.game, {}
    for biome in PLACES:
        g.country = lambda at=None, b=biome: b
        g._legislate()
        laws[biome] = tuple(g.law)[:4]                # the fifth is what you have sewn together, not the country's
    assert laws["foundry"] == (1, 0, 0, 0) and laws["spire"] == (0, 1, 0, 0)
    assert laws["garden"] == (0, 0, 1, 0) and laws["observatory"] == (0, 0, 0, 1) and laws["wastes"] == (0, 0, 0, 0)


def test_the_pointer_is_never_hidden():
    page = (Path(__file__).resolve().parent.parent / "web" / "index.html").read_text()
    assert "cursor:none" not in page and "html{cursor:var(--arrow,auto)}" in page
