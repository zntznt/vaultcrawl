"""What is this note about? The page stands a different thing in the room for each answer.

Plain keyword scoring: what a note is called counts most, then the folder it is filed in,
then its tags, then what it says. That only helps a vault written in English about these things,
so it is a bonus: `written` works for any vault, from how each note is set down on the page.
"""
from __future__ import annotations

import base64
import binascii
import json
import re
import zlib
from bisect import bisect_left
from collections import Counter

# centerpiece -> the words that call for it. Ties go to the earlier row.
SUBJECTS = {
    "railway": "train|rail|railway|railroad|locomotive|tram|station",
    "signal": "semaphore|railway signal|beacon|lighthouse|traffic light",
    "mast": "wifi|wireless|network|antenna|radio|router|internet|broadcast",
    "rack": "server|database|container|docker|hosting|cloud|data center|backup",
    "mech": "mech|mecha|robot|robotics|android|exoskeleton",
    "figure": "miniature|figurine|statue|sculpture|sculpt|model",
    "paints": "paint|painting|acrylic|oil paint|brush|pigment|watercolour|watercolor|drawing",
    "wartable": "wargame|army|armies|tabletop|battle|skirmish|strategy|chess|board game",
    "rocket": "rocket|spaceship|space station|starship|orbit|astronaut",
    "assembler": "factory|conveyor|blueprint|automation|manufacturing|assembly|machining",
    "gramophone": "music|song|album|playlist|guitar|piano|band|synth|vinyl",
    "groceries": "grocery|groceries|pantry|shopping|shopping list|market",
    "stove": "meal|cook|cooking|food|kitchen|recipe|baking|dinner|nutrition",
    "mannequin": "fashion|clothes|clothing|outfit|wardrobe|sewing|knitting",
    "shatter": "cataclysm|apocalypse|collapse|ruin|extinction|catastrophe",
    "globe": "world|worldbuilding|map|cartography|planet|geography|travel|trip|country",
    "orrery": "physics|quantum|relativity|theory|theoretical|universe|astronomy|cosmology|second brain|zettelkasten",
    "drawers": "inventory|part|hardware|materials|tool|electronics|components",
    "scales": "decision|tradeoff|trade off|ethics|stoicism|philosophy|law|justice|budget|finance",
    "jar": "idea|inbox|brainstorm|spark",
    "sword": "quest|challenge|goal|habit|discipline|training|workout|fitness",
    "bench": "prototype|playtest|game design|gamedev|roguelike|procedural generation|invention",
    "desk": "code|coding|terminal|frontend|app|website|site|software|javascript|python|programming|repo",
    "hourglass": "death|mortality|memento mori|history|obituary|grief|ageing|aging",
    "board": "todo|task|tracker|checklist|roadmap|review|backlog|kanban|progress",
    "mirror": "journal|journaling|diary|session|log|daily|reflection|therapy|dream",
    "lectern": "reference|learning|book|cheatsheet|reading|question|article|essay|paper|lecture|course",
}
# words that say what SORT of note it is, not what it is about: outvoted by any real subject
FORM = {"board", "mirror", "lectern", "desk", "scales"}
# a shelf of near-identical notes should not be a corridor of identical furniture
VARY = {"wartable": ("wartable", "mech"), "paints": ("paints", "paints", "figure")}
_RX = {k: re.compile(rf"\b(?:{v})(?:s|es)?\b") for k, v in SUBJECTS.items()}


def about(title: str, folders=(), tags=(), text: str = "") -> str | None:
    """The centerpiece for a note, or None if nothing it says gives it away."""
    def words(s):
        return re.sub(r"[-_/.]+", " ", str(s)).lower()
    said = [(words(title), 6.0)]
    said += [(words(f), 3.0 if i == 0 else 2.0) for i, f in enumerate(reversed(list(folders)))]
    said += [(words(t), 1.5) for t in tags]
    body, best, top = words(text[:4000]), None, 0.0
    for kind, rx in _RX.items():
        score = sum(w for s, w in said if rx.search(s)) + min(4, len(rx.findall(body))) * .5
        score *= .45 if kind in FORM else 1
        if score > top:
            best, top = kind, score
    if top < .9:
        return None
    pool = VARY.get(best)
    # the note's own name chose this one, or its shelf did and the shelf may vary
    if pool and not _RX[best].search(words(title)):
        return pool[zlib.crc32(title.encode()) % len(pool)]
    return best


# how a note is written, whatever it says and in whatever language: the marks to count, a line at a time
SIGNS = {k: re.compile(v, re.M) for k, v in {
    "board": r"^\s*[-*+] \[.\]",                   # boxes to tick
    "drawers": r"^\s*\|.*\|",                      # tables
    "desk": r"^\s*(?:```|~~~)|`[^`\n]+`",          # code
    "orrery": r"\$[^$\n]+\$",                      # sums
    "signal": r"^\s*> ?\[!",                       # callouts
    "gramophone": r"^\s*>(?! ?\[!)",               # somebody else's words
    "stove": r"^\s*\d+[.)、] ?\D",                 # steps, in order
    "arch": r"\[\^",                              # footnotes
    "figure": r"!\[\[|!\[[^\]]*\]\(",            # pictures
    "mast": r"https?://",                         # the world outside
    "assembler": r"^[\w-]+::? \S",                # fields
    "paints": r"\*\*|==|__",                      # words leaned on
    "globe": r"(?:^|\s)#[^\W\d]",                 # tags
    "railway": r"(?<!!)\[\[",                     # links
    "rack": r"^#{1,6} ",                          # headings
    "jar": r"[?？؟]",                             # questions
    "sword": r"[!！](?!\[)",
    "mannequin": r"[“”«»「」『』]",                # speech
    "groceries": r"^\s*[-*+] (?!\[.\])",          # plain lists
    "scales": r"\d+(?:[.,:]\d+)*",                # figures
}.items()}
# and what is left when a note has no marks to speak of: how long it goes on, shortest first
LENGTH = ("hourglass", "bench", "shatter", "rocket", "mech", "wartable", "lectern")


def written(notes: dict) -> dict:
    """{note: centerpiece} from {note: (title, text)}. A note gets the thing it does more of than its neighbours do,
    so a vault that is all checklists is not a street of identical boards."""
    rate = {k: {n: len(rx.findall(text)) / (text.count("\n") + 3) for n, (_, text) in notes.items()} for k, rx in SIGNS.items()}
    rate["mirror"] = {n: float(bool(re.fullmatch(r"[\d\W_]*\d[\d\W_]*", title))) for n, (title, _) in notes.items()}    # called after a day
    most, out = {}, {}
    for kind, by in rate.items():
        order = sorted(by.values())
        for n, v in by.items():
            rank = bisect_left(order, v) / len(order)      # how much of the vault does less of it
            if v and rank >= .5 and rank > most.get(n, 0):
                most[n], out[n] = rank, kind
    plain = sorted(notes.keys() - out.keys(), key=lambda n: (len(notes[n][1]), n))
    return out | {n: LENGTH[i * len(LENGTH) // len(plain)] for i, n in enumerate(plain)}


def blueprint(text: str) -> str | None:
    """A Factorio blueprint string, read back as the things it would build."""
    m = re.search(r"\b0(e[A-Za-z0-9+/=]{40,})", text)
    if not m:
        return None
    try:
        raw = zlib.decompressobj().decompress(base64.b64decode(m[1]), 1 << 26)
        made, names = Counter(), []

        def walk(d):
            for v in d.get("blueprints", []):
                walk(v)
            for v in (d.get("blueprint_book"), d.get("blueprint")):
                if v:
                    names.append(v.get("label", ""))
                    made.update(e["name"] for e in v.get("entities", []))
                    made.update(t["name"] for t in v.get("tiles", []))
                    walk(v)
        walk(json.loads(raw))
    except (ValueError, KeyError, TypeError, AttributeError, zlib.error, binascii.Error):
        return None
    list_ = ", ".join(f"{n} {k.replace('-', ' ')}" for k, n in made.most_common(14))
    called = ", ".join(dict.fromkeys(n for n in names if n))
    return f"{called + '. ' if called else ''}To build this: {list_}." if list_ else called or None
