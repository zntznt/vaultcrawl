"""Play the real game in a browser.

    python3 -m web.serve examples/world.json
    python3 -m web.serve my-world.json --vault ~/Notes

The engine decides everything; the page only draws it. One verb in, one picture of the world
out. Listens on this machine only: the page carries the text of your notes.
"""
from __future__ import annotations

import argparse
import json
import re
import threading
import unicodedata
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zlib import crc32

from runtime import play
from runtime.agent_action import AgentAction, dispatch
from runtime.caches import PERIL_DMG
from runtime.game import load_manifest
from runtime.negotiate import MOVES, Parley
from runtime.proficiency import exercise
from runtime.sense import make_brain
from runtime.sigils import base_ability
from runtime.stack import build_systems, register_brains, reset_run_state
from vaultcrawl.ingest import load_vault
from web.about import about, blueprint, written
from web.figures import CLOCK, SMALL, WIDE, plan
from web.marks import ELEMENTS
from web.ground import ROAD, disc
from web.places import PLACES, RIGS
from web.grown import since
from web.relight import ARTS, BEHIND, BODY, BOONS, BREATH, BUILD, LAND, PIECES, PLATES, REST, ROLE, Relit, boon_line, gap, tag
from web.toys import TOYS
from web.toys.beings import NAMES
from web.toys.body import SOUND
from web.toys.heavy import told, untold
from web.toys.lining import COST as LINING, HITS, PARTS, WHEN, linings
from web.toys.senses import LOUD
from web.worlds import HALL
from web.worlds import plan as plan_worlds

HERE = Path(__file__).parent
FILES = {"/": ("index.html", "text/html"), **{f"/{p.name}": (p.name, "text/javascript") for p in sorted(HERE.glob("*.js"))}}
# what the engine says as it takes life from you by its own means, which is no blow and no mark
BITES = re.compile(r"^(Spikes|Its ward bites|You bleed|You burn|The blast tears|The warded cache)")
WARDS = dict(charged="charge", flammable="fire", corrosive="acid")      # what is in the ward of a chest (runtime/caches.py)
WAY = dict(h="left", l="right", k="up", j="down", y="up and left", u="up and right", b="down and left", n="down and right")
TALK = ("Speak with it", "Ask its history", "Offer matter", "Confide a truth", "Seek a truce")
# While you walk and fight, only what changes your fortunes is worth reading. The log (m) keeps it all.
WALKING = {"", "new", "move", "goto", "explore", "wait", "dream"}
MATTERS = re.compile(r"It murmurs|\bis lit\b|way down|down is sealed|strikes you down|You die|You win|You find|You take|You read"
                     r"|^A .* sigil|crumbles|dwells in the deep|your companion|follows you", re.I)
DIRS = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1),
        "y": (-1, -1), "u": (1, -1), "b": (-1, 1), "n": (1, 1)}


FORGE = 2                              # what a sigil costs, in matter: `ForgeSystem._COST` in runtime/forge.py
AIMED = ("Phase", "Recall")            # the arts that ask which way
OWN_KEY = {"brews", "sigils", "beings"}      # what these toys do has a key that asks what and where (W, S, E). The others can only be used by their strip


def prose(md: str) -> str:
    """A note's own sentences, with the markdown furniture taken off."""
    md = re.sub(r"\A---.*?\n---\s", "", md, flags=re.S)
    md = re.sub(r"```.*?```", "", md, flags=re.S)
    keep = [ln for ln in md.splitlines()
            if ln.strip() and not re.match(r"\s*(#|- \[|!\[|\||>?\s*\[!)", ln)]
    text = re.sub(r"\[\[(?:[^\[\]|]+\|)?([^\[\]]+)\]\]", r"\1", " ".join(keep))
    text = re.sub(r"\[([^\[\]]+)\]\([^)]{0,2000}\)", r"\1", text)
    text = re.sub(r"https?://\S+|[!-~]{60,}", "", text)    # addresses and machine text are not words
    text = re.sub(r"[*_`]", "", text).replace("\u2014", ",").replace(" ,", ",").replace("->", "to")
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2013", "-")):
        text = text.replace(a, b)
    text = "".join(c for c in unicodedata.normalize("NFC", text) if c.isspace() or c.isascii() and c.isprintable() or unicodedata.category(c)[0] in "LMNP")      # any script, but no little pictures
    return re.sub(r"\s+", " ", text).strip()


# what a shrine asks, and what your blow, your bag and your eyes have of it
GIVES = {"sigil": "Give up the last sigil you took up. Your blow does 2 more", "matter": "Give up all your matter. You get a sigil of Ward",
         "effect": "Give up {}. You see 4 squares further"}


class Stage(Relit):
    """The game, writing down each blow so the page can act it out."""

    def attack(self, att, dfn):
        if dfn.is_player and self.dark_rules:      # wounds of yours report themselves
            return super().attack(att, dfn)
        before, most = dfn.hp, dfn.max_hp
        self.fx.append(dict(t="hit", a=tag(att), b=tag(dfn), at=[dfn.x, dfn.y], n=0))
        mark = self.fx[-1]
        super().attack(att, dfn)
        mark["n"] = max(0, before + max(0, dfn.max_hp - most) - dfn.hp)      # one that slept may have grown with the dark as it woke

    def emit(self, etype, **data):
        if etype == "forge_used":
            self.show("forge", what=data["ability"], tier=data["tier"])
        super().emit(etype, **data)

    def show(self, t, **what):
        p = self.player
        self.fx.append(dict(t=t, b=tag(p), at=[p.x, p.y], **what))

    def kill(self, actor, cause="other", killer=None):
        self.fx.append(dict(t="die", b=tag(actor), at=[actor.x, actor.y], cause=cause,
                            note=getattr(actor, "source", "")))
        arch, dmg = self.creature_look(actor)
        self.fell[actor.x, actor.y] = dict(who=actor.name, note=getattr(actor, "source", ""), arch=arch, dmg=dmg,
                                           side=actor.allegiance, boss=actor.is_boss)
        super().kill(actor, cause, killer)

    # ---------------------------------------------------------------- in words: what the page says of a deed before you do it
    def blow(self, a, verb="Strike") -> str:
        """What a blow of yours would do to this one now. Nothing, if nothing would come of it."""
        does, d = t.strike(self, a) if (t := self.trade(a)) else "", self.takes(a, self.might(), "blow")
        if does is None or not does and not d:
            return ""
        name, free, w = a.name.split(" of ")[0], getattr(a, "open", 0) > 0 or not getattr(a, "awake", True), self.flies(a)
        return (f"{verb} {name}: {does}" if does else f"{verb} {name} for {d}" + (", enough to fell it" if d >= a.hp else ", it is open" if free else "") + self.off_it_goes(w) + (PLATES.word(self, (a.x, a.y), w["to"]) if w and w["far"] else "")
                + self.more((a, d), *((b, self.feels(b, w["hurt"])) for b in ([a, w.get("other")] if w and w["hurt"] and not w["body"] else ()) if b))) + PIECES.told(self, a) + self.left_there(a)

    def left_there(self, a) -> str:
        """What comes of the body, if your next blow fells it."""
        w = self.flies(a) or dict(to=(a.x, a.y), stop="")
        falls = self.takes(a, self.might(), "blow") >= a.hp and w["stop"] not in ("who", "load") and w["to"] not in self.loads and hasattr(a, "score")
        return "".join(t.rests(self, w["to"], a.score[0][1]) for t in TOYS) if falls else ""

    def more(self, *wounds) -> str:
        return "".join(t.tells(self, list(wounds)) for t in TOYS)

    @staticmethod
    def off_it_goes(w) -> str:
        """What the run behind a blow adds to it, in words: how far it flies, and what it meets."""
        if not w:
            return ""
        n = f", and {'what is left' if w['body'] else 'it'} flies {w['far']}{' and out through the fold' if w['by'] else ''}" if w["far"] else ", and it goes"
        met = {"who": lambda: f" into {w['other'].name.split(' of ')[0]}" + ("" if w["body"] else f": {w['hurt']} to each"), "wall": lambda: " into the wall" + ("" if w["body"] else f": {w['hurt']} more"),
               "rig": lambda: " into the machine", "load": lambda: " into what lies there: it goes off"}.get(w["stop"], str)()
        return n + met + (f", onto the {w['due']}" if w["due"] and not w["body"] else "") if w["far"] or met else ""

    def tale(self, w) -> str:
        """What a burst would do, in as few words as will say it."""
        n, more, also = w["gain"], [], w.get("more", ())
        if "seeds" not in w:
            return "it goes off" + (f" for {n} next turn" + " if they stay" * w.get("wary", False) if n else ", hurts nobody")
        if len(w["lit"]) > 1 + len(also):
            more.append(f"sets off {len(w['lit']) - 1 - len(also)} more")
        if w["froze"]:
            more.append(f"stops {len(w['froze'])} for a turn")
        if w["moved"]:
            more.append(f"{'washes' if any(e == 1 for _, e in w['lit']) else 'draws'} {w['moved']} {'back' if any(e == 1 for _, e in w['lit']) else 'in'}")
        if w["me"] != (self.player.x, self.player.y):
            more.append("carries you")
        if w["shy"]:
            more.append(" and ".join(o["who"].name.split(" of ")[0] + (" lets go and" if o["who"].wind else "") + " steps aside" + PLATES.word(self, o["at"], o["to"]) for o in w["shy"]))
        return " and ".join(ELEMENTS[e] for e in (w["element"], *also)) + (f" for {n}" if n else "") + " next turn" * bool(n or w["shy"]) + "".join(", " + m for m in more) + ("" if n or more else ", hurts nobody")

    def watch(self):
        """Sigils fire and storms strike without telling anyone. Note when they do."""
        sig, sky = self.system("sigils"), self.system("weather")
        spend, fray, storm = sig._consume, sig._corrode, sky._static_storm
        rot = []

        def consume(game, s):
            spend(game, s)
            self.show("fray" if rot else "cast", what=base_ability(s), broke=s not in sig.slots)

        def corrode(game):
            rot.append(1)
            fray(game)
            rot.clear()

        def strike(game, r, free):
            fire = r.props                         # asked for each time: every world has its own ground
            lit = {c for c, v in fire.items() if "fire" in v}
            storm(game, r, free)
            self.fx.extend(dict(t="bolt", at=[*c]) for c, v in fire.items() if "fire" in v and c not in lit)
        sig._consume, sig._corrode, sky._static_storm = consume, corrode, strike


class Session:
    plain = False                # did the page ask for the facts and no advice? See `can` and `plainly`
    loud = {}                    # what the acts on offer sound like: `state` begins it anew each time
    aside = {}                   # and who would step out of the way of them

    def __init__(self, world: str, vault: str | None, brain: str, chronicle: bool):
        self.opts = (world, vault, brain, chronicle)
        self.lock = threading.Lock()
        register_brains()
        self.new()

    def new(self):
        world, vault, brain, chronicle = self.opts
        self.close()
        reset_run_state()
        m = plan_worlds(load_manifest(world))
        upheaval = None
        if chronicle:
            from runtime.persistence import load_chronicle_events
            from runtime.upheaval import Upheaval
            past = since(m, Path.home() / ".vaultcrawl") + load_chronicle_events(str(m.get("seed", "")))
            upheaval = Upheaval.from_events(past) if past else None
        Stage.fx, Stage.fell = [], {}           # the constructor may already strike
        g = self.game = Stage(m, 56, 20, upheaval=upheaval, systems=build_systems(), sandbox=True,
                              chronicle_out=chronicle)
        g.fx, g.fell = [], {}
        g.watch()
        g.player.brain = make_brain(g, g.player, name=brain)
        g.player.brain.name = g.player._agent_name = brain
        g.starting_kit(brain)
        g._seed_attractors()
        g.has_ui = True
        if g.system("forge") is not None:
            g.system("forge").auto = False
        self.stood = {}          # where furniture stood at first sight, so opening a chest moves nothing
        self.talk = self.parley = None
        self.heard, self.last, self.verb = 0, "", ""
        self.had, self.end = {}, None      # what the page was last given to show, and how the last turn of a lost run went
        root = vault or (m.get("generatedFrom") or {}).get("vaultPath") or ""
        self.notes, self.scrub = {}, str
        if root and Path(root).is_dir():
            self.root = Path(root)
            try:
                read = load_vault(root)
            except OSError as e:
                if vault:                       # you asked for these notes, so you hear about it
                    raise SystemExit(str(e)) from e
                print(f"{e}. The world opens without the words of your notes.")
            else:
                self.notes, self.scrub = {nid: Path(n.path) for nid, n in read.notes.items()}, read.scrub
        self.raw = {nid: self.scrub(p.read_text(encoding="utf-8-sig", errors="ignore")) for nid, p in sorted(self.notes.items())}
        self.written = written({nid: (m["graph"]["nodes"].get(nid, {}).get("title", ""), text) for nid, text in self.raw.items()})
        weave = g._weave_note                      # what a place murmurs: the engine's phrase for it, or a line of the note itself
        g._weave_note = lambda nid, salt="": weave(nid, salt) or self.line(nid, salt)
        g.darken(lambda nid: self.about(nid, self.text(nid)))
        g.fx = []
        know = g.system("knowledge")
        if know is not None:     # see the first room before the first step
            know.seen[g.floor] = set(self.visible())

    def close(self):
        if getattr(self, "game", None) is not None:
            self.game._close_chronicle()

    # ---------------------------------------------------------------- what there is to draw
    def text(self, nid: str) -> str:
        raw = self.raw.get(nid, "")
        said = self.scrub(prose(blueprint(raw) or raw))[:900]
        return said or self.game._weave_note(nid, salt="floor") or ""

    def line(self, nid: str, salt: str) -> str:
        said = [s.strip() for s in re.split(r"(?<=[.!?。！？])\s*|\n", self.scrub(prose(self.raw.get(nid, "")))) if len(s.strip()) > 3]
        return said[crc32(f"{nid}:{salt}".encode()) % len(said)][:110] if said else ""

    def about(self, nid: str, text: str) -> str:
        """Which centerpiece stands for this note: what it says it is about, or how it is written, or its place in the graph."""
        node, p = self.game.m["graph"]["nodes"].get(nid, {}), self.notes.get(nid)
        folders = p.relative_to(self.root).parts[:-1] if p else ()
        return about(node.get("title", ""), folders, node.get("tags", []), text) or self.written.get(nid) or ROLE.get(node.get("role"), "lectern")

    def realm_id(self) -> str:
        return f"{self.game._realm}:{self.game.current_z}"

    def realm(self) -> dict:
        """Everything about this ground that does not change from turn to turn."""
        g, nodes = self.game, self.game.m["graph"]["nodes"]
        surface = g._on_surface()
        rooms = ([(sorted(p.cells), p.center) for p, _c in g._places] if surface else
                 [([(x, y) for y in range(r.y, r.y + r.h) for x in range(r.x, r.x + r.w)], r.center)
                  for r in g.level.rooms])
        places = []
        for i, (cells, at) in enumerate(rooms):
            nid = g.room_notes.get(i)
            node, text = nodes.get(nid, {}), self.text(nid) if nid else ""
            places.append(dict(id=nid or f"room{i}", title=node.get("title", "").strip("_ "), at=at, cells=cells,
                               role=node.get("role", ""), tags=node.get("tags", []),
                               region=g.land,
                               text=text, about=self.about(nid, text) if nid else ""))
            if nid:
                places[-1]["heart"] = nid in g.hearts
                places[-1]["gives"] = [BOONS[places[-1]["about"]][0], boon_line(places[-1]["about"])]
                if stand := (at := getattr(g.level, "toys", {})).get("way_gift", {}).get("stands", {}).get(nid) or at.get("lone", {}).get("those", {}).get(nid):
                    places[-1]["stand"] = [*stand["at"]]
        here = {p["id"] for p in places}
        posts = dict.fromkeys(getattr(g.level, "kept", {}).get("posts", ())) if surface else {}
        lands = [dict(id=r["id"], name=r["name"], element=r.get("element", "inert"), biome=r["biome"], flavor=r.get("flavor", ""), form=r.get("form", ""))
                 for r in (*g.lands.values(), dict(id=HALL, name=g.m["bible"]["worldName"], biome=HALL))]
        return dict(
            id=self.realm_id(), loop=g.loop if surface else None, world=g.m["bible"]["worldName"], tone=g.m["bible"]["tone"],
            depths=not surface, rows=["".join(ROAD if (x, y) in posts else t for x, t in enumerate(r)) for y, r in enumerate(g.level.tiles)], posts=[[*c] for c in posts],      # paved round the foot of a post: it is a thing, not a wall
            wild=self.flat(g.level.wild) if surface and g.lands.get(g.land, {}).get("form") not in ("maze", None) else [],
            houses=[[x, y, n] for n, (x, y) in getattr(g.level, "fronts", {}).items()] if surface else [],
            below=getattr(g.level, "below", g.level.h) if surface else g.level.h,       # rows from here down are inside the houses
            overlay=["".join(g._overlay.get((x, y), " ") for x in range(g.level.w))
                     for y in range(g.level.h)],
            regions=lands, land=next(i for i, r in enumerate(lands) if r["id"] == g.land),
            figures={s: plan(s) for s in (*SMALL, *WIDE)}, places=places, weed=g.system("flora").weed or "",
            rigs=RIGS, wrong=[[i, b] for i, p in enumerate(places) if (b := g.lands.get(g.land, {}).get("wrong", {}).get(p["id"])) and surface],
            courts=[[i, *g.level.courts[p["id"]]] for i, p in enumerate(places) if surface and p["id"] in getattr(g.level, "courts", ())],      # rooms that lie in two worlds, and the tiles of the other one
            halves=[[b, self.flat(sorted(c for c, k in g.level.halves.items() if k == b))] for b in sorted({*g.level.halves.values()})] if surface and getattr(g.level, "halves", None) else [],
            clear=self.flat([*(disc(g.gift, 3) if g.gift else ()), *self.ways(), *g.rigs, *g._gates, *(c for held in getattr(g.level, "toys", {}).values() for c in held if isinstance(c, tuple)), *getattr(g.level, "spots", {}).values(), *g.system("machines").fabricators,
                             *g.system("machines").terminals, *g.system("sacrifice").shrines]),
            chests=self.stood.setdefault(self.realm_id(), self.flat(
                [*g.system("caches").caches, *g.system("salvage").heaps])),
            links=sorted({tuple(sorted((a, b))) for a in here for b in nodes.get(a, {}).get("neighbors", [])
                          if b in here and a != b and not {a, b} & g.lands.get(g.land, {}).get("lone", {}).keys()}) if surface else [],      # no road leads to what nobody has found
            seen=self.flat(self.game.system("knowledge").seen.get(g.floor, ())))

    def flat(self, cells) -> list:
        w, h = self.game.level.w, self.game.level.h
        return [y * w + x for x, y in cells if 0 <= x < w and 0 <= y < h]

    def visible(self) -> set:
        g, know = self.game, self.game.system("knowledge")
        eff = g.system("effects")
        if eff is not None and eff.all_seen(g):
            return {(x, y) for y in range(g.level.h) for x in range(g.level.w)}
        return know._visible(g, g.player.x, g.player.y, know._sight(g))

    def things(self, known) -> list:
        """Every object lying in the world that the player has laid eyes on."""
        g, s, out = self.game, self.game.system, []

        def add(kind, cells, extra=lambda c: 0):
            out.extend([kind, x, y, extra((x, y))] for x, y in cells if (x, y) in known)
        ways = self.ways()
        add("gate", ways, ways.get)
        add("door", g.ways.keys() - s("portals").portals.keys(), self.door)
        add("grave", g._graves)
        add("item", [(i.x, i.y) for i in g.items])
        add("cache", s("caches").caches, lambda c: [PERIL_DMG, WARDS[w]] if (w := s("caches").caches[c]["peril"]) else 0)
        rot = s("decay").corpses
        loads = g.loads
        add("crystal", s("structures").crystals, lambda c: dict(holds=ELEMENTS[loads[c]]))
        add("corpse", rot, lambda c: dict(g.fell.get(c, {}), left=rot[c], holds=ELEMENTS[loads[c]] if c in loads else ""))
        add("plant", s("flora").plants)
        add("lore", s("history").ground)
        add("mark", s("marginalia").ground)
        add("locus", [c for c, v in s("loci").loci.items() if not (v or {}).get("depleted")])
        add("bench", s("machines").fabricators)
        add("terminal", s("machines").terminals)
        add("portal", s("portals").portals)
        add("shrine", s("sacrifice").shrines)
        add("salvage", s("salvage").ground)
        add("heap", [c for c, h in s("salvage").heaps.items() if not h["depleted"]])
        add("sigil", s("sigils").ground, lambda c: self.sigil(s("sigils").ground[c]))
        add("trap", s("structures").traps, lambda c: s("structures").traps[c])
        add("scar", s("terrain")._scarred)
        add("gift", [g.gift] if g.gift else [], lambda c: g.lands[g.land]["gift"])
        if getattr(g.level, "watcher", None) in self.visible():
            out.append(["watcher", *g.level.watcher, 0])
        return out

    def ways(self) -> dict:
        """Every stair that leads somewhere, and where. The generator also draws some that do not."""
        g, out = self.game, {}
        names = {r["id"]: r["name"] for r in g.m["regions"]}
        for y, row in enumerate(g.level.tiles):
            for x, c in enumerate(row):
                if c in "<>" and ((x, y) in g._gates or g.current_z + (1 if c == "<" else -1) in g._levels):
                    to = g._gates.get((x, y))
                    out[x, y] = [int(c == "<"), "the open air" if (to or "").startswith(LAND) else names.get(to, "")]
        return out

    def door(self, at) -> list:
        """Where a door leads: the world, whether you have been, whether nothing there is dark, whether it has only just come."""
        g, to = self.game, self.game.ways[at]
        r = g.lands.get(to, {})
        return [to, LAND + to in g._realms, r.get("sourceNoteId") in g.lit or bool(r.get("still")), g.land == HALL and to == self.new_door()]

    def sigil(self, s) -> dict:
        node = self.game.m["graph"]["nodes"].get(s.get("note"), {})
        return dict(base=base_ability(s), name=s["ability"], left=s["durability"], q=s.get("quality", 0),
                    note=node.get("title", ""))

    def actor(self, a) -> dict:
        arch, dmg = self.game.creature_look(a)
        return dict(id=tag(a), name=a.name, x=a.x, y=a.y, hp=max(0, a.hp), max=a.max_hp, arch=arch, dmg=dmg,
                    side=a.allegiance, boss=a.is_boss, q=a.quality, tier=a.tier, note=a.source,
                    foe=bool(self.game.hostile(self.game.player, a)), look=self.game.creature_stats(a),
                    asleep=a.allegiance in ("monster", "neighbour") and not getattr(a, "awake", True),
                    open=getattr(a, "open", 0), firm=getattr(a, "open", 0) > 0 and not self.game.takes(a, self.game.player.atk, "blow"), due=self.due.get(tag(a), 0), hits=a.atk, danger=getattr(a, "danger", 0), small=getattr(a, "small", False), dug=getattr(a, "dug", 0),
                    wind=bool(getattr(a, "wind", None)), score=[[s, ELEMENTS[e]] for s, e in getattr(a, "score", ())],
                    lord=not a.is_boss and self.game.holders.get(a.source) is a, calling=getattr(a, "calling", 0),
                    calls=self.game._title(a.called.source) if getattr(a, "calling", 0) else "", called=a.called.source if getattr(a, "calling", 0) else "",
                    bound=tag(a.bound) if getattr(a, "bound", None) else 0, title=self.game._title(a.source), chain=getattr(a, "chain", 0),
                    lent=ELEMENTS[e] if getattr(a, "bound", None) and (e := self.game.lent(a, a.score[0][1])) is not None else "",      # two of one single colour have nothing to lend
                    mind=self.game.sense.says(self.game, a), bed=self.game.bed.card(self.game, a) if a.allegiance == "monster" else "",
                    **(dict(says=t.says(self.game, a), trade=t.show(self.game, a)) if (t := self.game.trade(a)) and getattr(a, "awake", False) else {}))

    def state(self) -> dict:
        self.game.still = {}
        try:
            return self._state()
        finally:
            self.game.still = None

    def _state(self) -> dict:
        g, p, vis = self.game, self.game.player, self.visible()
        known = vis | g.system("knowledge").seen.get(g.floor, set())
        sig, salv = g.system("sigils"), g.system("salvage")
        wp = getattr(g, "_ow_waypoint", None)
        ahead, pools = g.ahead(), getattr(g.level, "pools", set())
        self.loud = {}                              # what offered here makes a noise: where, and how loud
        self.aside = {}                             # and whom it would make step aside (web/toys/shy.py)
        self.due = {}                               # when the next mark of each foe goes off
        for n, gone in reversed(list(enumerate(ahead, 1))):
            by = g.whose(n)
            self.due.update({tag(by[c]): 0 for c in gone if c in by} | {tag(by[c]): n for c in gone if c in by and BODY.whole(g, c)[0]})
        out = dict(
            realm=self.realm_id(), turn=g.turn, region=g.region_name, room=g.room_at(p.x, p.y),
            me=dict(id=tag(p), x=p.x, y=p.y, hp=max(0, p.hp), max=p.max_hp, atk=p.atk, defense=p.defense, feels=g.felt(n := ahead[0].get((p.x, p.y), (0,))[0] if ahead else 0), stand=bool(g.standins and g.born(n))),
            vis=self.flat(vis), actors=[self.actor(a) for a in g.actors if (a.x, a.y) in vis],
            things=self.things(known), toys={t.name: v for t in TOYS if (v := t.show(g, known)) is not None},
            props=[[*c, sorted(g.system("reactions").props.get(c, set()) | ({"wet"} if c in pools else set()))]
                   for c in sorted((g.system("reactions").props.keys() | pools) & known)],
            rigs=[[*c, kind, cool] for c, (kind, cool) in g.rigs.items() if c in known], push=self.push(), run=self.run(), behind=[] if BODY.deaf(g) else [[*at, max(1, n), g._title(a.source)] for a, n, at, _ in g.behind],
            place=[k := g.country((p.x, p.y)), PLACES.get(k, ("",))[0]],
            weather="still air" if g.indoors else g.system("weather").weather, waypoint=wp,
            hush=self.flat({*g._town_tiles, *g._weather_suppressed}), rests=self.flat(g.rests() & known) if g._on_surface() else [],
            ways=list(g.system("effects").collected), worn=g.system("effects").worn,
            sigils=[self.sigil(s) for s in sig.slots], slots=sig.max_slots(g),
            matter=salv.inventory(g).total(), costs=dict(build=g.costs(BUILD), forge=g.costs(FORGE)), stairs=g.on_stairs(),
            log=self.news(),
            lit=sorted(g.lit - getattr(g.level, "unfound", set())), next=g.next_dark(), left=len(self.dark()),
            lamps=self.lamps(), score=g.relit,
            boons=[[k, n, BOONS[k][0], boon_line(k, n)] for k, n in g.boons.items()],
            marks=self.marks(ahead), kinds=g.law.kinds, steam=[[*c, n] for c, n in g.steam.items()], sparks=g.sparks, most=g.most(),
            arts=self.arts(), can=self.can(ahead), shoves=self.shoves(), throws=self.throws(), builds=self.builds(), goal=self.goal(), safe=self.safe(ahead), knot=self.knot(), held="" if g.held is None else ELEMENTS[g.held], spare=g.spare, alive=g.alive, won=g.won, fx=self.laid(g.fx))
        out["noise"], out["aside"] = self.carries(out), {f"{v} {k}": w for (v, k), w in self.aside.items()}
        self.prices(out)
        if self.end and not g.alive:
            out["end"] = self.end
        g.fx, self.had = [], out
        return self.plainly(out) if self.plain else out

    @staticmethod
    def plainly(out) -> dict:
        """The same without a word on which of it is worth doing: every way keeps what it would do, in the order of the keys."""
        keys, toys = [*DIRS], out["toys"]
        for ways in (out["shoves"], out["throws"]):
            ways.sort(key=lambda w: keys.index(w[0]))
            for w in ways:
                w[3] = False
        for w in (w for t in ("brews", "sigils") for w in (toys.get(t) or {}).get("ways", ())):
            w[4] = False
        if toys.get("beings"):
            toys["beings"]["hot"] = False
        return dict(out, plain=True)

    def marks(self, ahead) -> list:
        """When each tile next goes off, how hard, and what is in it: [x, y, turns, damage, elements, link, steam]."""
        out = {}
        for n, gone in enumerate(ahead, 1):
            for c, g in gone.items():
                if self.game.level.walkable(*c):
                    out.setdefault(c, [*c, n, *g])
        return BODY.told(self.game, list(out.values()))

    def laid(self, fx) -> list:
        """What has happened. The laying of a mark gives away as much as the mark does, so where that is not told whole, nor is this."""
        if not BODY.has(self.game):
            return fx
        near = [f if f["t"] != "lay" else dict(f, tiles=[t for t in f["tiles"] if all(BODY.whole(self.game, t[:2]))]) for f in fx]
        return [f for f in near if f["t"] != "lay" or f["tiles"]]

    def arts(self) -> list:
        """Everything you can do to the marks, or will: who has learned what, what pays, and what each would do now."""
        g, out = self.game, []
        for name, (_, need, line) in ARTS.items():
            known, charges = g.relit >= need, sum(s["durability"] for s in self.charged(name))
            ways = {}
            if known or charges:
                for k, d in DIRS.items() if name in AIMED else [("", None)]:
                    if would := g.foresee(name, d):
                        ways[k] = dict(would, ahead=None, marks=self.marks(would["ahead"]) if would["ahead"] else [])
            out.append(dict(name=name, line=line, need=need, known=known, charges=charges, ways=ways))
        return out

    def push(self) -> dict:
        """The machines within arm's reach, by the way you would push them: what working each one now would do."""
        g, p, out = self.game, self.game.player, {}
        for k, (i, j) in DIRS.items():
            rig = g.rigs.get((p.x + i, p.y + j))
            if rig and not rig[1] and (would := g.tipped((p.x + i, p.y + j), (i, j))):
                out[k] = dict(kind=rig[0], say=RIGS[rig[0]][0], hurt=would["hurt"], me=would["me"], way=would["way"],
                              marks=self.marks(would["ahead"]))
        return out

    def nearby(self):
        """The nearest thing worth walking to while nothing is hunting you: (tile, steps, what it is for)."""
        g, s, p = self.game, self.game.system, self.game.player
        seen = self.visible() | s("knowledge").seen.get(g.floor, set())
        want, room = {}, len(s("sigils").slots) < s("sigils").max_slots(g)
        for cells, words in ((s("loci").loci if not g.marks else (), "Go and listen at the strange place"), (s("machines").terminals, "Read the terminal"),
                             ([c for c, v in s("caches").caches.items() if not v["peril"]], "Open the chest"),
                             ([c for c, v in s("caches").caches.items() if v["peril"] and p.hp > PERIL_DMG], f"Open the chest: its ward takes {PERIL_DMG} life"), (s("sigils").ground if room else (), "Pick up the sigil"),
                             (s("machines").fabricators if room and not BODY.benches(g) else (), f"Go to the workbench: it forges a sigil for {g.costs(FORGE)} matter, and lines a part of you with a crystal you hold"),
                             (BODY.hopes(g), "Walk to the grave: it may have what you need"),
                             ([c for c, text in g._graves.items() if untold(g, text)], "Walk to the grave: it knows something you do not"),
                             (s("sacrifice").shrines, "Go to the shrine: trade something away for good")):
            for c in cells:
                if c in seen and not (words.startswith("Go and") and (s("loci").loci[c] or {}).get("type")):
                    want[c] = words
        near = {c for c in want if gap(c, (p.x, p.y)) <= 9}
        far = g._reach((p.x, p.y)) if near else {}
        at = min((c for c in near if 0 < far.get(c, 99) <= 12), key=lambda c: (far[c], c), default=None)
        return (at, far[at], want[at]) if at else None

    def forgeable(self) -> list:
        """The sigils you could forge right now."""
        g, f = self.game, self.game.system("forge")
        if self.game.system("salvage").inventory(g).total() < g.costs(FORGE) or len(g.system("sigils").slots) >= g.system("sigils").max_slots(g):
            return []
        return [a for a in play.ABILITIES if f._has_proficiency(g, a)]

    def charged(self, name) -> list:
        """The sigils you carry that would pay for this art in place of a spark."""
        return [s for s in self.game.system("sigils").slots if base_ability(s) == name]

    def knot(self) -> list:
        """When you cannot walk out of what is coming: which tools would get you out from here. How is yours to find."""
        from web.heavy.gloam import HELD
        g = self.game
        runs = {c: m for c, m in g.marks.items() if m[2] != HELD}      # what waits for somebody to stand on it shuts nobody in
        return sorted({what if what == "step" else name or what for what, name, _ in g.outs()}) if runs and not g.fair(runs, CLOCK) else []

    def safe(self, ahead) -> list:
        """If the ground under you is about to go off: where one step would take you clear of it."""
        g, p = self.game, self.game.player
        if not ahead or not ahead[0].get((p.x, p.y), (0,))[0]:
            return []
        return [[p.x + i, p.y + j] for i, j in DIRS.values() if g.haven(g.glide((p.x + i, p.y + j), (i, j)))]

    def dark(self) -> list:
        """Every room in every world that something still holds, wardens' own rooms aside."""
        g = self.game
        return [n for r in g.lands.values() if not r["still"] for n in r["notes"] if n not in g.lit and n not in g.hearts and n not in r.get("lone", ())]

    def unwon(self) -> set:
        """The worlds with a warden you could go and fell."""
        g = self.game
        return {r for n, r in g.hearts.items() if n not in g.lit and (r != g.last_region or g.last_open())}

    def new_door(self):
        """The last world, once its door has come to the hall and until you have been through it."""
        g = self.game
        return g.last_region if g.came and LAND + g.last_region not in (g._realm, *g._realms) else None

    def last_door(self) -> str:
        """What to say of the last way down once it is open, wherever you are. Nothing before that."""
        g = self.game
        if g.came is None:
            return ""
        if self.new_door():
            return "One of these doors was not here before" if g.land == HALL else "A door that was not there before stands in the hall"
        if LAND + g.last_region in g._realms:
            return f"The last way down is open, in {g.lands[g.last_region]['name']}"
        return "The last way down is open, behind one of these doors" if g.land == HALL else "The last way down is open, behind a door in the hall"

    def spared(self, a) -> bool:
        return any(t.spares(self.game, a) for t in TOYS)

    def onward(self):
        """Where the light goes next, and what to call it: the nearest held room, an open way down, a door, or the way back."""
        g, p = self.game, self.game.player
        if g._on_surface():
            lamps = g.lamps()
            goals = {(a.x, a.y): "the nearest dark room" for a in g.holders.values() if not self.spared(a) and not getattr(a, "burden", "")} | {
                pos: "the open way down" for r, pos in g.doors.items() if lamps[r][0] >= lamps[r][1] and r in self.unwon()}
            if not goals and g.land != g.last_region and lamps.get(g.land, (0, 0))[0] < lamps.get(g.land, (0, 0))[1]:
                left = [a for a in g.holders.values() if self.spared(a) and not getattr(a, "met", False)] or g.holders.values()      # one after the other, not for ever to the nearest
                goals = {(a.x, a.y): "a dark room whose keeper is too much for you as you are" if getattr(a, "burden", "") else "a dark room whose keeper leaves you be" for a in left}
            if g.land == HALL and g.came is not None:
                goals = {at: "the door that was not here before" if self.new_door() else "the door to the last way down" for at, to in g.ways.items() if to == g.last_region}
            if not goals:                          # nothing left here: the door that is fewest doors from something
                q, seen, goals = [(to, at) for at, to in g.ways.items()], {g.land}, {}
                for to, at in q:
                    if to in self.unwon():
                        to = g.ways[at]
                        goals = {at: "the door back to the hall" if to == HALL else f"the door to {g.lands[to]['name']}" if LAND + to in g._realms else "a door you have not tried"}
                        break
                    if to not in seen:
                        seen.add(to)
                        q += [(n, at) for n in ([HALL, *g.lands[to]["to"]] if to != HALL else sorted(g.known))]
        else:
            goals = {(a.x, a.y): "what waits here" for a in g.actors if g.hostile(p, a)} or {
                c: "the way back up" for c in g._gates}
        far = g._reach((p.x, p.y))
        goal = min((c for c in goals if c in far), key=lambda c: (far[c], c), default=None)
        return (goal, goals[goal], far[goal]) if goal else None

    def goal(self) -> dict:
        """The one thing to be getting on with, in words, and which way it lies."""
        g, names = self.game, {r["id"]: r["name"] for r in self.game.m["regions"]}
        on = self.onward()
        out = dict(at=list(on[0]) if on else None, what=on[1] if on else "", far=on[2] if on else 0, have=0, need=0)
        many = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
        if not g._on_surface():
            boss = next((a for a in g.actors if a.is_boss and a.allegiance == "monster"), None)
            return dict(out, text=f"Strike down the warden: {boss.name}" if boss else "The warden is gone. Climb back up")
        rid, lamps = g.land, g.lamps()
        if rid == HALL:
            return dict(out, text=self.last_door() or "Pick a door")
        if rid not in lamps:
            return dict(out, text="Nothing is held here")
        if rid not in self.unwon() and g.lands[rid]["sourceNoteId"] in g.lit:
            rest = self.last_door() or "The other worlds wait behind the doors"
            return dict(out, text=f"{many(len(g.holders), 'dark room')} left here. {rest}" if g.holders else f"This world is lit. {rest}")
        have, need = lamps[rid]
        if have >= need:
            return dict(out, have=have, need=need, text=f"The way down in {names[rid]} is open. A warden waits below")
        if rid == g.last_region:
            return dict(out, have=have, need=need, text=f"{names[rid]}: fell {many(need - have, 'more warden')} below to open the last door")
        return dict(out, have=have, need=need, text=f"{names[rid]}: light {many(need - have, 'more dark room')} to open the way down")

    def can(self, ahead) -> list:
        """What you can do from right here, the most pressing first: [key, verb, argument, words, pressing].
        Whatever is on this list works: the page offers it, and a test holds it to that.
        When `plain`, what the game had to search for (`tip`) is left out, if it can be done without its strip. What is beside you stays."""
        g, p, s, out = self.game, self.game.player, self.game.system, []
        tip = (lambda o: None) if self.plain else out.append
        if not g.alive or g.won:
            return out
        me, now = (p.x, p.y), ahead[0] if ahead else {}
        near = [(k, a) for k, (i, j) in DIRS.items() for a in [g.actor_at(p.x + i, p.y + j)] if a is not None]
        foes = [(k, a) for k, a in near if g.hostile(p, a)] if self.plain else sorted(((k, a) for k, a in near if g.hostile(p, a)), key=lambda f: (getattr(f[1], "open", 0) < 1, f[1].hp))
        for k, a in foes[:8 if self.plain else 2]:
            free = getattr(a, "open", 0) > 0 or not getattr(a, "awake", True)
            if says := g.blow(a):                  # or nothing would come of it
                out.append([k, "move", k, says, free])
        for k, words, gain, hot, _ in self.shoves():
            if gain > 0 or ("shove", k) in self.aside:
                tip(["p " + k, "shove", k, words, hot])
        base = sum(g.feels(a, now.get((a.x, a.y), (0,))[0]) for a in g.actors if a.allegiance == "monster")
        awake = any(getattr(a, "awake", False) and g.hostile(p, a) and gap((a.x, a.y), me) <= 8 for a in g.actors)
        for k, w in sorted(self.push().items(), key=lambda w: -w[1]["hurt"]):
            if w["hurt"] > base and w["way"] or self.plain and (awake or ahead):
                out.append([k, "move", k, f"{w['say']}: does {w['hurt'] or 'no harm'}" + (f", but hits you for {w['me']}" if w["me"] else "") + ("" if w["way"] else ", and leaves you no way out"), not w["me"]])
            elif not awake and not ahead:
                out.append([k, "move", k, f"{w['say']}: {RIGS[w['kind']][1]}", False])
        for o in sorted((o for t in TOYS for o in t.strike(g)), key=lambda o: not o[4] and not self.plain) if awake or ahead else ():
            (out.append if o[1] == "use" and o[2][0] not in OWN_KEY else tip)(["" if o[0] == "e" and any(q[0] == "e" for q in out) else o[0], *o[1:]])       # E does one thing: the best
        for k, words, gain, hot, _ in self.throws()[:1]:
            if (gain > 0 or hot) and awake and not (foes and not hot):
                tip(["z " + k, "toss", k, words, hot])
        if awake and not ahead and (plan := max((b for b in self.builds() if b[2]), key=lambda b: b[2], default=None)):
            tip(["r " + plan[0], "build", plan[0], plan[1], False])
        to = g._gates.get(me)
        if me in g.ways:
            out.append([">", "down", None, "Go back through the door", False])
        elif (to or "").startswith(LAND):
            out.append(["<", "up", None, "Climb back up", False])
        elif to in g.doors and g.lamps().get(to, (0, 1))[0] >= g.lamps().get(to, (0, 1))[1]:
            out.append([">", "down", None, "Go down", to in self.unwon()])
        for k, a in near:
            if a.allegiance == "npc":
                out.append(["t", "talk", None, f"Talk to {a.name.split(' of ')[0]}", False])
                break
        if me in s("sacrifice").shrines:
            if s("sacrifice").offers_for(g, s("sacrifice").shrines[me]):
                out.append(["a", "act", None, "Give something up at the shrine", False])
        elif me in s("structures").crystals:
            left = f", and leave your {ELEMENTS[g.held]} there" + "".join(t.rests(g, me, g.held, me) for t in TOYS) if g.held is not None and not PIECES.spare(g) else ""
            out.append(["a", "act", None, f"Pick up the crystal of {ELEMENTS[g.loads[me]]}{', and it turns to fire in your hands' * (BODY.ails(g, 'smoulder') and g.loads[me] != 0)}{left}", False])
        elif me in s("flora").plants:
            out.append(["a", "act", None, "Harvest the weed", False])
        if me in g._graves:
            out.append(["G", "grave", None, "Read the grave", False])
        if ahead and g.haven(me):
            out.append(["Space", "wait", None, "You are safe here: let it go off", False])
        up = min((a for a in g.actors if getattr(a, "awake", False) and g.hostile(p, a) and gap((a.x, a.y), me) <= 8),
                 key=lambda a: (getattr(a, "open", 0) < 1, gap((a.x, a.y), me), tag(a)), default=None)
        if up and not foes and (d := g.route((up.x, up.y))) and g.haven((me[0] + d[0], me[1] + d[1])):
            k, wide = next(k for k, v in DIRS.items() if v == d), getattr(up, "open", 0) > 0
            tip([k, "move", k, f"Close in on {up.name.split(' of ')[0]}" + (": it is open" if wide else ""), wide])
        if not awake and not ahead:
            near_ = None if any(t.name == "errands" and t.busy(g) for t in TOYS) else self.nearby()      # one walk is offered at a time, and what you have in your hands comes first
            more = [o for t in TOYS for o in t.can(g)]
            walk = [] if near_ or any(q[1] == "goto" for q in out) else sorted((o for o in more if o[1] == "goto"), key=lambda o: not o[4])[:1]      # G goes to one place: the best
            for o in (o for o in more if o[1] != "goto" or o in walk):
                out.append(["", *o[1:]] if o[0] == "e" and any(q[0] == "e" for q in out) else o)       # E does one thing here too: the first
            if p.hp < p.max_hp and g._on_surface() and all(i.mends(g) for i in BODY.has(g)) and (room := g.resting()) and (left := REST - g.rested[room]):
                out.append(["Space", "wait", None, f"Rest in the light: {min(BREATH, left)} life a turn, {f'{left} left here' if BODY.rest(g, 1) else 'and none of it is used up'}", p.hp * 2 < p.max_hp])
            if near_:
                out += [["g", "goto", list(near_[0]), near_[2], False]] * (me not in g._graves)      # on a grave this key reads it
            if self.forgeable():
                out.append(["f", "forge", None, "Forge a sigil, to set down in a fight", False])
            if (on := self.onward()) and on[0] != me and not (gap(on[0], me) == 1 and (a := g.actor_at(*on[0])) and self.spared(a)):      # the walk ends beside one that leaves you be
                out.append(["o", "explore", None, f"Walk to {on[1]}", False])
        if self.plain:
            return [[*o[:4], False] for o in out]
        return [out[i] for i in sorted(sorted(range(len(out)), key=lambda i: not out[i][4])[:5])]       # what presses is never cut

    def shoves(self) -> list:
        """Everything a shove could do from here, the most harmful first: [way, words, harm it adds, worth doing now, where it ends]."""
        g, out = self.game, []
        for k, d in DIRS.items():
            if not (w := g.heft(*d)):
                continue
            if w["kind"] != "pull":
                self.loud["shove", k] = w.get("to") or w.get("at") or (w["foe"].x, w["foe"].y), LOUD["burst" if w["kind"] == "body" and w["foe"] else "rig" if w["kind"] == "rig" else "shove"][1]
            name, thru = w["foe"].name.split(" of ")[0] if w["foe"] else "", " through the fold" * bool(w.get("by"))
            words = {"along": lambda: f"Shove {name} out through the fold: it is back in {BEHIND} turns, and open" if w["by"] else f"Shove {name} onto the " + (f"spikes: {w['hurt']}" if w["spikes"] else str(w["hurt"])) if w["gain"] > 0 else f"Shove {name} back " + ("a step" if (n := gap(w["to"], (w["foe"].x, w["foe"].y))) == 1 else f"{n} steps"),
                     "wall": lambda: f"Shove {name} into the wall for {w['gain']}" + (": it loses a turn" if w["winds"] else ""),
                     "pair": lambda: f"Shove {name} into {w['other'].name.split(' of ')[0]}: " + (f"{g.might()} to each" if (n := [g.takes(a, g.might()) for a in (w["foe"], w["other"])]) == [g.might()] * 2 else f"{n[0]} to it, {n[1]} to the other"),
                     "rig": lambda: f"Shove {name} into the {w['what']}: does {w['gain']}",
                     "pull": lambda: (f"Pull {name} onto the {w['hurt']}" if w["gain"] > 0 else f"Pull {name} along" if name else f"Pull the {g.lying(w['at'])} along")
                     + (f", but step into {w['me']}" if w["me"] else ""),
                     "body": lambda: f"Shove the {g.lying(w['at'])}{thru} into {name}: {g.tale(w)}" if name else f"Slide the {g.lying(w['at'])} {'through the fold' if thru else 'that way'}, {ELEMENTS[w['element']]} and all"}[w["kind"]]()
            if w["kind"] == "along":
                words += PLATES.word(g, (w["foe"].x, w["foe"].y), w["to"])
            if w["foe"] is None:
                words += "".join(t.rests(g, w["to"], w["element"], w["at"]) for t in TOYS)
            if w["kind"] in ("wall", "pair"):
                n = g.might() if w["kind"] == "pair" else w["gain"]
                words += g.more(*((a, g.feels(a, n)) for a in (w["foe"], w.get("other")) if a))
            elif w.get("felt"):                    # it goes off under it when this turn ends
                words += g.more((w["foe"], w["felt"]))
            out.append([k, words, w["gain"], (w["gain"] > 0 or bool(w.get("shy"))) and w["kind"] != "wall" and not w.get("me"), w.get("to") or w.get("at")])
            self.steps_off("shove", k, w)
        return sorted(out, key=lambda s: -s[2])

    def steps_off(self, verb, k, w):
        """Who will not stand still for what is offered here: [who, from, to, colour], by the deed."""
        self.aside.pop((verb, k), None)
        if w.get("shy"):
            self.aside[verb, k] = [[tag(o["who"]), [*o["at"]], [*o["to"]], ELEMENTS[o["e"]]] for o in w["shy"]]

    def run(self) -> list:
        """The steps in a row behind you: how many, over which squares, and where your next blow would send whom: [who, from, to, into, what stops it]."""
        g, p = self.game, self.game.player
        near = (a for i, j in DIRS.values() if (a := g.actor_at(p.x + i, p.y + j)) is not None and g.hostile(p, a) and hasattr(a, "awake"))
        fly = [[tag(a), [a.x, a.y], [*(w["by"] or w["to"])], [*w["at"]], w["stop"]] for a in near if (w := g.flies(a))]
        return [g.run, [[*c] for c in [*g.trail][-min(g.run, 4) - 1:]] if g.run and all(i.tracks for i in BODY.has(g)) else [], fly]

    def throws(self) -> list:
        """What a piece of matter would hit from here, the most harmful first: [way, words, harm, worth doing now, where it hits]."""
        g, out = self.game, []
        for k, d in DIRS.items():
            if w := g.flung(*d):
                n = w["gain"]
                self.loud["toss", k] = w["at"], LOUD[{"foe": "throw", "rig": "rig"}.get(w["kind"], "burst")][1]
                foe = w.get("foe") and w["foe"].name.split(" of ")[0]
                words = f"Throw scrap at {foe} for {n}" + g.more((w["foe"], n)) if w["kind"] == "foe" else \
                    ("Throw your crystal" + "s" * bool(w["more"]) + (f" at {foe}" if foe else "") if w["kind"] == "held" else f"Throw scrap at the {w['what']}") + ": " + g.tale(w)
                out.append([k, words, n, w["kind"] != "foe" and bool(n or w.get("froze") or w.get("shy")), w["at"]])
                self.steps_off("toss", k, w)
        return sorted(out, key=lambda t: (-t[2], ("toss", t[0]) not in self.aside))

    def builds(self) -> list:
        """Where you could raise a machine: [way, words, what working it from here would do to them]."""
        g = self.game
        have = g.system("salvage").inventory(g).total()
        return [[k, f"Build {'an' if w['kind'] == 'urn' else 'a'} {w['kind']}, {g.costs(BUILD)} of {have} matter" + (f": working it does {w['hurt']}" if w["hurt"] else ""), w["hurt"]]
                for k, d in (DIRS.items() if have >= g.costs(BUILD) else ()) if (w := g.planned(*d))]

    def carries(self, out) -> dict:
        """What is offered and makes a noise: who would hear it is said with it, and the page draws a thread to each of them: {"verb way": [x, y, steps, who]}."""
        g, rings, told = self.game, {}, {}
        self.loud.update({("move", k): ((g.player.x + DIRS[k][0], g.player.y + DIRS[k][1]), LOUD["rig"][1]) for k in out["push"]})
        self.loud.update({("build", b[0]): ((g.player.x + DIRS[b[0]][0], g.player.y + DIRS[b[0]][1]), LOUD["build"][1]) for b in out["builds"]})
        for (verb, k), (c, n) in self.loud.items():
            if (c, n) not in told:
                wakes, comes = g.sense.heard(g, c, n)
                name = lambda a: a.name.split(" of ")[0]
                told[c, n] = [*c, n, [tag(a) for a in wakes + comes]], (f". It wakes {name(wakes[0])}" + (f" and {len(wakes) - 1} more" if len(wakes) > 1 else "") if wakes else "") \
                    + (f". {name(comes[0])[0].upper()}{name(comes[0])[1:]} goes there to look" if comes else "")
            rings[f"{verb} {k}"], say = told[c, n]
            for o in out["can"]:
                if o[1] == verb and o[2] == k:
                    o[3] += say
            for o in {"shove": out["shoves"], "toss": out["throws"], "build": out["builds"]}.get(verb, ()):
                if o[0] == k:
                    o[1] += say
            if verb == "move":
                out["push"][k]["say"] += say
        return rings

    def prices(self, out):
        """What an element on you asks for, said with everything it is asked for."""
        g, p = self.game, self.game.player
        throw = "lay" if g.held is None else "hurl"
        def does(verb, arg):
            if verb == "move":
                c = p.x + DIRS[arg][0], p.y + DIRS[arg][1]
                a = g.actor_at(*c)
                return "strike" if a is not None and g.hostile(p, a) else "" if c in g.rigs or any(c in t.solid(g) for t in TOYS) else "step"
            if verb in ("explore", "goto"):        # a walk begins with a step, unless what it goes to stands beside you
                to = arg if verb == "goto" else (self.onward() or [arg])[0] if BODY.price(g, "step") else None
                a = to and gap(to, (p.x, p.y)) == 1 and g.actor_at(*to)
                return "strike" if a and g.hostile(p, a) else "step"
            if verb == "act":
                return "take" if (p.x, p.y) in {*g.system("flora").plants, *g.system("structures").crystals} else ""
            if verb == "use":
                hand = next(t for t in TOYS if t.name == arg[0]).hand(arg[1])
                return throw if hand == "throw" else hand
            return {"wait": "still", "shove": "take", "toss": throw, "build": "lay"}.get(verb, "")
        for o, i, verb, arg in (*((o, 3, o[1], o[2]) for o in out["can"]), *((o, 1, v, o[0]) for v, k in (("shove", "shoves"), ("toss", "throws"), ("build", "builds")) for o in out[k])):
            if n := BODY.price(g, does(verb, arg)):
                o[i] += f". Costs you {n} life"

    def lamps(self) -> list:
        """The sealed ways down: where, how many lamps burn, how many it takes, whose region, which rooms count."""
        g, names = self.game, {r["id"]: r["name"] for r in self.game.m["regions"]}
        if not g._on_surface():
            return []
        return [[*g.doors[r], have, need, names[r], r == g.last_region,
                 [n for n, k in g.hearts.items() if k != r] if r == g.last_region else g.region_rooms[r]]
                for r, (have, need) in g.lamps().items()]

    def news(self) -> list:
        """What has been said since the page last asked. A repeat rewrites the last line in place."""
        g = self.game
        new = [[m, t] for m, t in zip(g.messages[self.heard:], g.message_tags[self.heard:])]
        if not new and g.messages and g.messages[-1] != self.last:
            new = [[g.messages[-1], g.message_tags[-1]]]
        self.heard, self.last = len(g.messages), g.messages[-1] if g.messages else ""
        if self.verb in WALKING:
            new = [n for n in new if MATTERS.search(n[0]) and "thrums" not in n[0]]
        return new[-6:]

    # ---------------------------------------------------------------- what the player can do
    def act(self, do: str, arg=None) -> dict:
        """One verb. Returns {"menu": ...} when the verb needs a choice first."""
        g = self.game
        if do == "new":
            self.new()
            return {}
        if not g.alive or g.won:
            return {}
        g.deed = ""
        if self.talk is not None and do != "talk":
            self.talk = self.parley = None
        fn = self.converse if self.talk is not None else getattr(self, "do_" + do, None)
        hp, at, said = {tag(a): a.hp for a in [g.player, *g.actors]}, (g.player.x, g.player.y), len(g.messages)
        who, land = {tag(a): a.name.split(" of ")[0] for a in g.actors}, g._realm
        out = (fn(arg) if fn else None) or {}
        # wounds nobody struck: fire, thorns, bad air. Report what the blows do not explain.
        struck = {}
        for f in g.fx:
            if f["t"] == "hit":
                struck[f["b"]] = struck.get(f["b"], 0) + f["n"]
        for a in [g.player, *g.actors]:
            d = a.hp - hp.get(tag(a), a.hp) + struck.get(tag(a), 0)
            if d:
                g.fx.append(dict(t="hurt" if d < 0 else "mend", b=tag(a), at=[a.x, a.y], n=abs(d)))
        if not g.alive:
            self.end = dict(life=hp[tag(g.player)], did=self.did(do, arg, at, land, who), came=self.came(who, g.messages[said:]))
        return out

    def did(self, do, arg, at, land, who) -> str:
        """What you did in the turn that was your last: in the words it was offered in, or by where it took you."""
        g, p = self.game, self.game.player
        dx, dy = g.off(at, (p.x, p.y)) if g._realm == land else (0, 0)
        far, way = max(abs(dx), abs(dy)), next((WAY[k] for k, d in DIRS.items() if d == (dx, dy)), "")
        went = f"You went {way}" if way else f"You ended the turn {far} squares away" if far else ""
        if do in ("move", "goto", "explore"):
            blow = next((f for f in g.fx if f["t"] == "hit" and f["a"] == tag(p) and f["b"] in who), None)
            if blow:
                return f"You struck {who[blow['b']]}" + (f" for {blow['n']}" if blow["n"] else ", to no effect") + "."
            rig = next((RIGS[f["what"]][0] for f in g.fx if f["t"] == "rig"), "") if do != "explore" else ""
            if rig:
                return f"You chose: {rig}."
            if do != "move":
                return (went or "You ended the turn on the same square") + (", one step of a walk." if do == "explore" or arg != [p.x, p.y] else ".")
            return "You went " + WAY.get(arg, "nowhere") + ("." if (dx, dy) == DIRS.get(arg) else f", and ended the turn {far} squares away." if far > 1 else ", and ended the turn beside where you began." if far else ", and ended the turn on the same square.")
        if do == "wait":
            return "You waited."
        words = next((w[1] for w in self.had.get({"shove": "shoves", "toss": "throws", "build": "builds"}.get(do), ()) if w[0] == arg), "") or next(
            (o[3] for o in self.had.get("can", ()) if o[1] == do and o[2] == arg), "")
        if do == "art" and isinstance(arg, list):
            words = arg[0]
        return (f"You chose: {words}." if words else "You did something with what you carry.") + (f" {went}." if went else "")

    def came(self, who, said) -> list:
        """What came of it, in the order it came: every wound, whose it was and how much. No word on what caused what."""
        g, me, out = self.game, tag(self.game.player), []
        for f in g.fx:
            if f["t"] == "hit" and f["b"] == me:
                by = f["by"].split(" of ")[0]
                of = " and ".join(e for i, e in enumerate(ELEMENTS) if f["what"] >> i & 1)
                out.append({"blow": f"{by} hit you for {f['n']}.", "throw": f"{by} threw you out, for {f['n']}.",
                            "own": f"A blast of your own went off under you: {of}, for {f['n']}."}.get(
                    f["how"], f"A mark went off under you: {of}, for {f['n']}." + (f" {by} had laid it." if by else "")))
            elif f["t"] == "hurt" and f["b"] == me:
                out.append(" ".join([*(m for m in said if BITES.match(m)), f"That took {f['n']}."]))
            elif f["t"] == "boon" and f["what"] == "rack":
                out.append("A spare candle took over, with 10 life.")
            elif f["t"] == "die" and f["b"] in who and any(a["id"] == f["b"] for a in self.had.get("actors", ())):
                out.append(f"{who[f['b']]} fell.")
        return [re.sub(r"(?:^|(?<=\. ))[a-z]", lambda c: c[0].upper(), line) for line in out]

    @staticmethod
    def ask(do, title, options, lines=()):
        return dict(menu=dict(do=do, title=title, options=list(options), lines=list(lines)))

    @staticmethod
    def chosen(arg, options):
        return arg if isinstance(arg, int) and 0 <= arg < len(options) else None

    @staticmethod
    def way(arg):
        return DIRS.get(arg) if isinstance(arg, str) else None

    def paid(self, ok):
        if ok:
            self.game.wait()

    def do_move(self, arg):
        if d := self.way(arg):
            self.game.try_move(*d)

    def do_goto(self, arg):
        """One step of a walk to a clicked tile; the page asks again until it arrives."""
        g = self.game
        if not (isinstance(arg, list) and len(arg) == 2 and all(isinstance(v, int) for v in arg)):
            return None
        here, goal = (g.player.x, g.player.y), tuple(arg)
        goal = next((at for at in getattr(g.level, "fronts", {}).values() if abs(at[0] - goal[0]) < 3 and 0 <= at[1] - goal[1] < 5), goal)    # a house is its door
        toy = goal != here and any(goal in t.solid(g) for t in TOYS)
        if goal in g.rigs or toy:                  # walk up to a machine; from right beside it, work it. A toy is worked from its four sides
            sides = [d for d in DIRS.values() if not toy or 0 in d]
            if (goal[0] - here[0], goal[1] - here[1]) in sides:
                g.try_move(goal[0] - here[0], goal[1] - here[1])
                return dict(arrived=True)
            far = g._reach(here)
            goal = min((c for i, j in sides if (c := (goal[0] + i, goal[1] + j)) in far), key=lambda c: (far[c], c), default=here)
        if max(abs(goal[0] - here[0]), abs(goal[1] - here[1])) == 1 and g.level.walkable(*goal):
            step = (goal[0] - here[0], goal[1] - here[1])
        else:
            avoid = {t for s in g.systems for t in s.hazard_tiles(g)} | g.ways.keys() - {goal}
            step = g.route(goal, avoid) or g.route(goal)
        if not step or step == (0, 0):
            return dict(arrived=True)
        land = g._realm
        g.try_move(*step)
        return dict(arrived=(g.player.x, g.player.y) == goal or g._realm != land or any(f["t"] == "ride" for f in g.fx))

    def do_explore(self, _):
        """One step toward whatever is still dark: the nearest held room, an open way down, or the way back."""
        g, p = self.game, self.game.player
        awake = any(getattr(a, "awake", False) and g.hostile(p, a) and gap((a.x, a.y), (p.x, p.y)) <= 5 for a in g.actors)
        on = self.onward()
        if awake or on is None or on[0] == (p.x, p.y):
            return dict(arrived=True)
        if gap(on[0], (p.x, p.y)) == 1 and (a := g.actor_at(*on[0])) and self.spared(a):
            a.met = True
            return dict(arrived=True)
        g.try_move(*(g.route(on[0], g.ways.keys() - {on[0]}) or g.route(on[0])))

    def do_dream(self, _):
        """Hand one decision to the agent that plays this game when nobody is looking."""
        g = self.game
        r = g.player.brain.decide(g, g.player)
        if isinstance(r, tuple):
            r = AgentAction("move", dx=r[0], dy=r[1])
        turn = g.turn
        ok = dispatch(g, r)
        note = getattr(g.player.brain, "note_result", None)
        if note:
            note(ok)
        if g.turn == turn:
            g.wait()             # a dream that cannot act still passes the time

    def do_wait(self, _):
        self.game.wait()

    def do_down(self, _):
        self.game.descend()

    def do_up(self, _):
        self.game.ascend()

    def do_shield(self, _):
        self.game.shield()

    def do_shove(self, arg):
        if d := self.way(arg):
            self.game.shove(*d)

    def do_build(self, arg):
        if (d := self.way(arg)) and not self.game.build(*d):
            self.game.log("Nothing can stand there." if self.game.system("salvage").inventory(self.game).total() >= self.game.costs(BUILD) else f"A machine takes {self.game.costs(BUILD)} matter.")

    def do_toss(self, arg):
        if d := self.way(arg):
            self.paid(self.game.toss(*d))

    def do_examine(self, _):
        self.game.examine()

    def do_inspect(self, _):
        g, p = self.game, self.game.player
        off = lambda a: [abs(d) for d in g.off((p.x, p.y), (a.x, a.y))]
        near = sorted((a for a in g.actors if max(off(a)) <= 1), key=lambda a: sum(off(a)))
        if not near:
            g.log("Nothing to inspect nearby.")
            return None
        return self.ask("close", near[0].name, [], g.inspect_actor(near[0]))

    def do_act(self, arg):
        g = self.game
        if g.take() or not g.marks and any(t.act(g) for t in TOYS):
            return None
        sac, me = g.system("sacrifice"), (g.player.x, g.player.y)
        if me not in sac.shrines:
            g.deed = "take" if me in g.system("flora").plants else ""
            g.interact()
            return None
        offers = sac.offers_for(g, sac.shrines[me])
        if not offers:                             # it waits: come back with something
            return g.log("The shrine takes a sigil, all your matter, or a way of being. You have none of these.")
        i = self.chosen(arg, offers)
        if i is None:                              # and it waits if you leave it be
            return self.ask("act", "Renunciation Shrine", [GIVES[k].format(NAMES.get(min(g.system("effects").collected, default=""), "a way of being")) for _, k, _ in offers], ["What you give up here is gone for good. The shrine works once."])
        sac.on_interact(g)                         # which takes it off the ground
        sac.apply(g, offers[i][1])

    def do_use(self, arg):
        """[which toy, whatever it asked for]"""
        if isinstance(arg, list) and len(arg) == 2 and (toy := next((t for t in TOYS if t.name == arg[0]), None)):
            self.game.deed = toy.hand(arg[1])
            return toy.do(self.game, arg[1])

    def do_cast(self, arg):
        g, sig = self.game, self.game.system("sigils")
        body = list(getattr(g.player, "_special_actions", []) or [])
        names = [s["ability"] for s in sig.slots] + body
        if not names:
            g.log("You have no verbs to cast: no sigils, no body actions.")
            return None
        i = self.chosen(arg, names)
        if i is None:
            return self.ask("cast", "Cast", [f"{s['ability']}  ({s['durability']} left)" for s in sig.slots] + body)
        if i < len(sig.slots):
            skill = sig.slots[i]["ability"]         # read now: a spent sigil leaves its slot when it fires
            art = base_ability(sig.slots[i])
            if art in ARTS and art != "Recall" and (g.in_reach() if art == "Phase" else g.turned(art)):
                sig._consume(g, sig.slots[i])      # a sigil pays for the same arts, sparks or no
                g.art(art, free=True)
                return None
            ok = sig.cast(g, i)                     # and tells the page itself
        else:
            from runtime.abilities import player_cast
            skill = names[i]
            ok = player_cast(g, skill)
            if not ok:
                g.log(f"Your {skill} finds no purchase here.")
            else:
                g.show("cast", what=skill.title())
        if ok:
            exercise(skill)
            g.deed = "head"
            g.wait()

    def do_art(self, arg):
        """["Phase", "h"]: which art, and which way if it takes one."""
        if not (isinstance(arg, list) and len(arg) == 2 and isinstance(arg[0], str) and arg[0] in ARTS):
            return
        g, name, way = self.game, arg[0], self.way(arg[1])
        paid = g.sparks > 0 and g.relit >= ARTS[name][1]
        pay = None if paid else next(iter(self.charged(name)), None)     # a sigil pays when a spark cannot
        if g.art(name, way, free=pay is not None) and pay:
            g.system("sigils")._consume(g, pay)

    def do_forge(self, arg):
        g, able = self.game, self.forgeable()
        if not able:
            g.log(f"Nothing to forge: it takes {g.costs(FORGE)} matter and room to carry another sigil.")
            return None
        i = self.chosen(arg, able)
        if i is None:
            have = g.system("salvage").inventory(g).total()
            return self.ask("forge", "Forge a sigil", [f"{a}: {ARTS[a][2]}" for a in able],
                            [f"Set down on the ground, it does this round itself. Kept, it pays once for it in place of a spark. It costs {g.costs(FORGE)} of your {have} matter."])
        if g.system("forge").forge(g, able[i]):
            exercise(able[i])
            g.wait()
        else:
            g.log("The forge does not answer (need a free slot and matter).")

    def do_line(self, arg):
        """Sew the crystal you hold into a part of you, at a workbench."""
        g, toy = self.game, next(t for t in TOYS if t.name == "lining")
        if not toy.ready(g):
            g.log(f"To line a part of you, stand at a workbench with a crystal in your hands and {g.costs(LINING)} matter.")
            return None
        i = self.chosen(arg, PARTS)
        if i is None:
            had = linings(g)
            return self.ask("line", f"Line a part of you against {ELEMENTS[g.held]}", [f"{q.capitalize()}: it is hit {WHEN[q]}{f'. In place of the one against {ELEMENTS[had[q][0]]}' if q in had else ''}" for q in PARTS],
                            [f"Of the next {HITS} blasts with {ELEMENTS[g.held]} in them that hit that part, none does you any harm, and your next blow lays the {ELEMENTS[g.held]} under what it hits. So get hit there on purpose. Your steps are heard one square further off. It costs the crystal and {g.costs(LINING)} matter."])
        toy.sew(g, PARTS[i])

    def do_bind(self, arg):
        """At a workbench: a new part for a grave injury, out of a power you give up."""
        g = self.game
        if not (new := BODY.binds(g)):
            g.log("To bind a part anew, stand at a workbench with a grave injury and a power to give up.")
            return None
        i = self.chosen(arg, new)
        if i is None:
            return self.ask("bind", "Bind a part anew", [f"Your {q}, out of {BOONS[k][0]}: {boon_line(k)}" for q, k in new],
                            ["The part is whole again, and the injury is gone. The power you bind it from is gone as well."])
        BODY.bind(g, *new[i])

    def do_breakdown(self, arg):
        g, slots = self.game, self.game.system("sigils").slots
        if not slots:
            g.log("Nothing slotted to break down.")
            return None
        i = self.chosen(arg, slots)
        if i is None:
            return self.ask("breakdown", "Break down", [s["ability"] for s in slots])
        g.system("salvage").breakdown_sigil(g, slots[i]["ability"])
        g.wait()

    def do_craft(self, arg):
        from runtime.wear import RECIPE_COSTS, craft_consumable
        g = self.game
        known = sorted(getattr(g.player, "_known_recipes", set()) or ())
        if not known:
            g.log("You know no recipes yet.")
            return None
        i = self.chosen(arg, known)
        if i is None:
            have = g.system("salvage").inventory(g).total()
            return self.ask("craft", "Craft", [f"{r.replace('_', ' ')}  ({g.costs(RECIPE_COSTS.get(r, 99))} matter)" for r in known],
                            [f"You carry {have} matter."])
        if craft_consumable(g, known[i]):
            g.made(known[i])
            g.wait()
        else:
            g.log("You lack the matter for that.")

    def do_effect(self, arg):
        """Be something else: see web/toys/beings.py"""
        return next(t for t in TOYS if t.name == "beings").press(self.game, arg)

    def do_quests(self, _):
        lines = next(t for t in TOYS if t.name == "errands").told(self.game)
        return self.ask("close", "Asked of you", [], lines or ["Nobody has asked you for anything yet. There is a Keeper in every country."])

    def do_companions(self, _):
        who = [a for a in self.game.actors if a.allegiance == "companion"]
        return self.ask("close", "Who walks with you", [],
                        [f"{a.name} ({max(0, a.hp)}/{a.max_hp})" for a in who] or ["No companions walk with you."])

    def do_discoveries(self, _):
        g, know = self.game, self.game.system("knowledge")
        nodes = g.m["graph"]["nodes"]
        lines = [f"{n.get('title', nid)}: {'understood' if nid in know.learned else 'known'}"
                 for nid, n in sorted(nodes.items()) if nid in know.learned or nid in know.known]
        return self.ask("close", f"Notes met: {len(lines)} of {len(nodes)}", [], lines or ["None yet."])

    def do_grave(self, arg):
        g = self.game
        c = (g.player.x, g.player.y)
        if not (text := g._graves.get(c)):
            return g.log("No grave marker here.")
        told(g, text)
        g.__dict__.setdefault("read", set()).add(c)
        had, spare = BODY.buried(g, c), BODY.spares(g, c)
        if (i := self.chosen(arg, spare)) is not None:
            return BODY.rob(g, c, spare[i])
        lines = [w for w in text.split("\n") if not w.startswith(SOUND)]
        if len(lines) < text.count("\n") + 1:
            lines.append(f"{SOUND}{', '.join(had)}." if had else "What was whole of you here is gone.")
        return self.ask("grave" if spare else "close", "A grave", [f"Take its {q}, and leave yours" for q in spare], lines)

    def do_log(self, _):
        return self.ask("close", "What has happened", [], self.game.messages[-60:])

    # ---- one conversation surface for every creature, as in play.py
    def do_talk(self, _):
        g, p = self.game, self.game.player
        if g.commune_landmark() is not None or g.commune() is not None:
            return None
        who = next((a for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1))
                    for a in [g.actor_at(p.x + d[0], p.y + d[1])] if a is not None and a.allegiance != "monster"), None)      # what wins a creature over is something you do: web/toys/allies.py
        if who is None:
            return None
        line = g._weave_note(who.source, salt="talk") if who.source else ""
        told, dia = len(g.messages), g.system("dialogue")
        given = any(k is who for k in dia.npcs) and dia._try_quest(g, who)      # what a Keeper asks of you comes before the small talk
        self.talk = dict(who=who, said=[f'"{line}"' if line else "It regards you.", *(g.messages[told:] if given else ())])
        return self.speech()

    def speech(self):
        g, t = self.game, self.talk
        if self.parley is not None:
            pl = self.parley
            opts = (["Part ways; it goes free", "Walk with me"] if pl.outcome == "swayed" else list(MOVES))
            return self.ask("talk", t["who"].name, opts,
                            t["said"][-7:] + [f"({pl.temperament}; mood {pl.disposition:+d} of {pl.goal})"])
        topics = [lbl for lbl, _ in (g.dialogue_topics(t["who"].source) if t["who"].source else [])]
        return self.ask("talk", t["who"].name, list(TALK) + topics, t["said"][-7:])

    def converse(self, arg):
        g, t = self.game, self.talk
        who, said, pl = t["who"], t["said"], self.parley
        if pl is not None:
            if pl.outcome == "swayed":
                g.log(pl.resolve(g, who, recruit=(arg == 1)))
                return self.part()
            i = self.chosen(arg, MOVES)
            if i is None:
                return self.part()
            said += [f"> {MOVES[i]}", pl.hear(g, who, MOVES[i])]
            if pl.outcome is None:
                said.append(f'"{pl.speak(g, who)}"')
            elif pl.outcome != "swayed":
                g.log(pl.resolve(g, who))
                return self.part()
            return self.speech()
        topics = g.dialogue_topics(who.source) if who.source else []
        i = self.chosen(arg, list(TALK) + topics)
        if i is None:
            return self.part()
        if i >= len(TALK):
            said += [f"> {topics[i - len(TALK)][0].lower()}", topics[i - len(TALK)][1]]
            return self.speech()
        said.append(f"> {TALK[i].lower()}")
        n = len(g.messages)
        if i == 0:
            line = g._weave_note(who.source, salt=f"speak:{g.turn}:{len(said)}") if who.source else ""
            said.append(f'"{line}"' if line else "It says nothing you can hold.")
        elif i == 1:
            said.append((g._note_history(who.source, salt=f"talk:{len(said)}") if who.source else "")
                        or "It has no past you can read.")
        elif i == 2:
            g.becalm(who)
            said += g.messages[n:] or ["It has no need of your matter."]
        elif i == 3:
            g.confide(who)
            said += g.messages[n:] or ["It has no secret to trade."]
        elif who.allegiance == "monster" and not who.is_boss and not getattr(who, "_enraged", False):
            self.parley = Parley(g, who)
            said.append(f'"{self.parley.speak(g, who)}"')
        else:
            said.append("It will not hear you." if who.allegiance == "monster" else "It is not at war with you.")
        return self.speech()

    def part(self):
        self.talk = self.parley = None
        self.game.wait()         # the exchange costs the turn
        return None

    def reply(self, body: dict) -> dict:
        with self.lock:
            self.verb, self.plain = str(body.get("do") or ""), body.get("plain") is True
            out = self.act(self.verb, body.get("arg")) if self.verb else {}
            if body.get("hello"):
                self.heard, self.last = max(0, len(self.game.messages) - 3), ""
            out["state"] = self.state()
            if body.get("realm") != out["state"]["realm"] or body.get("do") == "new":
                out["realm"] = self.realm()
            if body.get("hello"):
                out["keys"] = [[" ".join(k), d, label] for k, label, d, _shown in play.KEY_TABLE]
            return out


def handler(session: Session, port: int):
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def send(self, code, body: bytes, kind="text/plain"):
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def ours(self) -> bool:
            # no other site may read the notes or steer the game through your browser
            origin = self.headers.get("Origin")
            return self.headers.get("Host") in hosts and (origin is None or origin.split("//")[-1] in hosts)

        def do_GET(self):
            name, kind = FILES.get(self.path.split("?")[0], (None, None))
            if not self.ours() or name is None:
                return self.send(404 if self.ours() else 403, b"no")
            self.send(200, (HERE / name).read_bytes(), kind)

        def do_POST(self):
            n = self.headers.get("Content-Length") or ""
            n = int(n) if re.fullmatch("[0-9]{1,4}", n) else 0
            if not self.ours() or self.path != "/act" or not 0 < n < 4096 \
                    or self.headers.get("Content-Type") != "application/json":
                self.close_connection = True
                return self.send(403, b"no")
            try:
                body = json.loads(self.rfile.read(n))
                assert isinstance(body, dict)
            except (ValueError, AssertionError):
                return self.send(400, b"no")
            self.send(200, json.dumps(session.reply(body)).encode(), "application/json")

        def log_message(self, *_):
            pass

    return Handler


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Play a baked vaultcrawl world in a browser.")
    ap.add_argument("world", help="path to world.json")
    ap.add_argument("--vault", help="the notes themselves, for the words on the floors "
                                    "(default: the folder the world was baked from)")
    ap.add_argument("--brain", default="exploiter", help="starting kit, and who plays when you dream")
    ap.add_argument("--port", type=int, default=8137)
    ap.add_argument("--no-chronicle", action="store_true", help="forget earlier runs, and record nothing")
    ap.add_argument("--no-open", action="store_true", help="do not open a browser")
    a = ap.parse_args(argv)
    session = Session(a.world, a.vault, a.brain, not a.no_chronicle)
    server = ThreadingHTTPServer(("127.0.0.1", a.port), handler(session, a.port))
    server.daemon_threads = True
    url = f"http://127.0.0.1:{a.port}/"
    print(f"{session.game.m['bible']['worldName']} is open at {url}  (Ctrl-C to leave)")
    if not a.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        with session.lock:
            session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
