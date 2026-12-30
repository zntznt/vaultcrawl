"""Facts without advice: the switch on the help page. What the game had to search for goes, what warns stays, and nothing can be done any less."""
import json
import random
import shutil
import subprocess

import pytest
from tests.test_desk import WEB, drawn
from tests.test_relight import play  # noqa: F401

from web.relight import gap
from web.serve import OWN_KEY

KINDS = ("shove", "toss", "build")


def bare(state):
    """All of it but the two things the switch is for: which way is marked as worth doing, and in what order the ways come."""
    s = json.loads(json.dumps(state))
    for k in ("shoves", "throws"):
        s[k] = sorted(w[:3] + w[4:] for w in s[k])
    for t in ("brews", "sigils"):
        for w in (s["toys"].get(t) or {}).get("ways", ()):
            w[4] = 0
    if s["toys"].get("beings"):
        s["toys"]["beings"]["hot"] = 0
    s.pop("can"), s.pop("plain", 0)
    return s


def by_hand(offer, state):
    """Is there a key that does this without its strip, and does it ask with these very words or squares?"""
    _, verb, arg, *_ = offer
    if verb in KINDS:
        return arg in [w[0] for w in state[{"shove": "shoves", "toss": "throws", "build": "builds"}[verb]]]
    if verb == "use":
        ways = (state["toys"].get(arg[0]) or {}).get("ways", ())
        return {"brews": lambda: any(w[:3] == arg[1] for w in ways), "sigils": lambda: any(w[:2] == arg[1] for w in ways),
                "beings": lambda: arg[1] in state["ways"]}[arg[0]]()
    return verb in ("move", "wait")                # the arrows, and Space


def before(s, *own):
    """You stand three squares from somebody who is awake, and these ways of being are yours."""
    g, p = s.game, s.game.player
    foe = next(a for _, a in sorted(g.holders.items()))
    p.x, p.y = next(c for c in sorted(g._reach((foe.x, foe.y))) if gap(c, (foe.x, foe.y)) == 3)
    foe.awake = True
    for w in own:
        g.system("effects").collected[w] = "x"
    g._arrive()
    return foe


def both(s):
    """The same moment as the page gets it now, and with the switch on."""
    was = s.heard, s.last, s.game.fx
    full = s.reply({})["state"]
    s.heard, s.last, s.game.fx = was
    return full, s.reply({"plain": True})["state"]


@pytest.mark.parametrize("seed", [1, 2])
def test_the_switch_hides_advice_and_nothing_else(play, seed):  # noqa: F811
    s, rng, gone, kept = play(), random.Random(seed), set(), 0
    g = s.game
    g.system("salvage").inventory(g).add({"scrap": 30})
    g.relit = 9
    foe = before(s, "drift", "hush")
    foe.hp = foe.max_hp = 400                      # it lasts
    for _ in range(120):
        if not g.alive or g.won:
            break
        g.player.hp = g.player.max_hp
        s.state()                                  # whoever is hurt has less room for life than that
        full, plain = both(s)
        assert plain["plain"] is True and "plain" not in full
        assert bare(full) == bare(plain)           # every mark, warning, forecast, count and rule is there
        assert not any(o[4] for o in plain["can"]) and not any(w[3] for w in plain["shoves"] + plain["throws"])
        stays = [o[1:4] for o in plain["can"]]
        for o in full["can"]:
            if o[1:4] not in stays:
                gone.add((o[1], o[2][0] if o[1] == "use" else ""))
                assert by_hand(o, plain), o
            kept += o[1:4] in stays
        for k, w in plain["push"].items() if full["marks"] else ():      # a machine beside you says what it does to them and to you, any good or not
            words = [o[3] for o in plain["can"] if o[:3] == [k, "move", k]]
            assert any(f"does {w['hurt'] or 'no harm'}" in t and (not w["me"] or f"hits you for {w['me']}" in t) and (w["way"] or "no way out" in t) for t in words), (k, w, words)
        do = rng.choice([o for o in full["can"] if o[1] != "talk"] or [["", "wait", None]]) if rng.random() < .8 else ["", "move", rng.choice("hjklyubn")]
        m = s.act(do[1], do[2]).get("menu")
        if m and m["do"] != "close":
            s.act(m["do"], 0)
    assert kept > 20 and len(gone) > 3, gone       # nothing is proved by a run in which there was no advice


def test_what_you_can_be_is_still_yours_without_its_strip(play):  # noqa: F811
    for own in (["drift"], ["drift", "hush"]):
        s = play()
        g, foe = s.game, before(s, *own)
        g.actors[:], foe._staggered = [foe], 9
        assert not any(o[1] == "use" and o[2][0] in OWN_KEY for o in s.reply({"plain": True})["state"]["can"])
        menu = s.reply({"do": "effect", "plain": True}).get("menu")      # E, when no strip has that key
        if len(own) > 1:
            assert len(menu["options"]) == 2
            s.reply({"do": "effect", "arg": 0, "plain": True})
        assert g.system("effects").worn == "drift"


def test_the_page_lights_nothing_up_and_still_teaches_the_rules():
    got = drawn(r"""(() => { globalThis.nigh ??= d => d; globalThis.LX = globalThis.LY = 512; if (typeof T === "undefined") globalThis.T = 16; const way = { hurt: 9, me: 0, way: 1, marks: [] }, foe = { id: 2, foe: 1, x: 1, y: 0, hp: 9, open: 1, score: [] };
      const at = plain => { st = { plain, me: { x: 0, y: 0, feels: 0 }, marks: [], knot: [], sparks: 1, score: 9, actors: [foe], can: [], throws: [], toys: {}, boons: [], push: {}, realm: "", builds: [["l", "", 9]],
        shoves: [["l", "Shove the body of fire into it", 9, !plain, [1, 0]]], arts: [{ name: "Rally", need: 1, known: true, charges: 0, ways: { "": way } }] };
        return [HANDS.filter(h => h.id === "strike" && h.hot()).length, !!worth(st.arts[0]), ["art", "body", "shove", "build"].map(k => !!LESSONS.find(l => l[0] === k)[1](st))]; };
      return [at(undefined), at(true)]; })()""")
    assert got == [[1, True, [True, True, True, False]], [0, False, [False, True, True, True]]]


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
@pytest.mark.parametrize("name", ["hud", "game", "toys_brews"])
def test_the_pages_files_can_be_read(name):
    assert subprocess.run(["node", "--check", str(WEB / f"{name}.js")], capture_output=True).returncode == 0
