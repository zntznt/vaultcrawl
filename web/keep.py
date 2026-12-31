"""A game that remembers itself as the moves that were made in it.

The same moves in the same game always end the same way, so a run is kept as a list of them and played back,
which is short to store. The same game means the same rules, the same world file AND the same notes, which are read
afresh at every start: one changed mark in one of them can be another power, and another end. Nothing here can tell,
so whoever keeps the moves keeps the mark of the game beside them and compares it first (web/online/worker.js).
What earlier runs left behind (graves, the chronicle) is kept beside it.
"""
from __future__ import annotations

import json
from pathlib import Path

from web.serve import Session

HOME = ".vaultcrawl"


class Kept:
    def __init__(self, world: str, vault: str, kept: str = "", told=lambda done, of: None):
        self.home = Path.home() / HOME
        old = json.loads(kept) if kept else {}
        self.start(old.get("left", {}))
        self.session = Session(world, vault, "exploiter", True)
        self.moves = []
        for i, move in enumerate(old.get("moves", ())):
            if i % 10 == 0:
                told(i, len(old["moves"]))
            self.move(move)

    def start(self, left: dict) -> None:
        """What lay about when this run began."""
        self.left = left
        self.home.mkdir(parents=True, exist_ok=True)
        for name, text in left.items():
            (self.home / Path(name).name).write_text(text, encoding="utf-8")

    def move(self, move: list) -> None:
        s = self.session
        s.verb = move[0]
        s.act(*move)
        s.game.fx = []
        self.moves.append(move)

    def reply(self, body: str) -> str:
        """One verb in, one picture of the world out, as the server would."""
        asked = json.loads(body)
        verb = str(asked.get("do") or "")
        if verb == "new":
            self.session.close()
            self.left, self.moves = {p.name: p.read_text(encoding="utf-8") for p in sorted(self.home.glob("*.json"))}, []
        out = json.dumps(self.session.reply(asked))
        if verb and verb != "new":
            self.moves.append([verb, asked.get("arg")])
        return out

    def kept(self) -> str:
        return json.dumps({"left": self.left, "moves": self.moves})
