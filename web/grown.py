"""Which notes have grown and which have shrunk since the vault was last opened here.

A world is baked afresh from the notes, and an old one is not kept. So the first time a world opens, how much every note weighed in it is written down beside the graves and the chronicle
(~/.vaultcrawl/bakes.json), under the vault it came from. When another world comes from the same vault, the two are compared as `vaultcrawl.evolve` does. What came of
it is kept as long as that world is played: a new run on it does not undo it. The path of the vault is not written down, only a mark of it.
"""
from __future__ import annotations

import hashlib
import json

from vaultcrawl.evolve import shifts, tiers

MOST = 8                              # how many vaults are remembered


def since(m: dict, home) -> list:
    """The events, as web/serve.py hands them to the engine. Writes down what is new; if it cannot, the next world has nothing to compare with."""
    whose = hashlib.sha256(str((m.get("generatedFrom") or {}).get("vaultPath") or "").encode()).hexdigest()[:16]
    at, seed = home / "bakes.json", str(m.get("seed", ""))
    try:
        kept = json.loads(at.read_text(encoding="utf-8"))
        old = kept.get(whose)
    except (OSError, ValueError, AttributeError):
        kept, old = {}, None
    if isinstance(old, dict) and old.get("seed") == seed:
        return old.get("events", [])
    now = tiers(m)
    events = [dict(kind=kind, note=note) for kind, note in shifts(old.get("tier", {}), now)] if isinstance(old, dict) else []
    kept.pop(whose, None)
    kept[whose] = dict(seed=seed, tier=now, events=events)
    try:
        home.mkdir(parents=True, exist_ok=True)
        at.write_text(json.dumps(dict([*kept.items()][-MOST:])), encoding="utf-8")
    except OSError:
        pass
    return events
