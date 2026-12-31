"""Over it: whatever stands on one square, a post or a machine, you can go over in one jump, and stand behind it.

It is the way out where no walk is left. The game never closes the ground on you without an answer (`Relit.outs`), and something solid at your side is one:
what shuts you in on that side is what you go over. And you kick off from it, so it answers:

    a post      what was about to go off under you catches on it, or else what clings to you, and stays there as a crystal. Whoever is shoved against it has it
    a machine   goes off behind you, the way you came from, if it is ready and that leaves you a way out

You go over a post by walking into it, and over a machine by walking into it while it rests. Cornered, E offers it over both.
"""
from __future__ import annotations

from web.marks import ELEMENTS
from web.toys import Toy

KICK = 3                               # how far, at least, a machine you kicked strikes back the way you came
KEYS = {"l": (1, 0), "h": (-1, 0), "j": (0, 1), "k": (0, -1)}      # ponytail: straight over, never slantwise. Nothing asks for that yet


class Vault(Toy):
    name = "vault"

    def lands(self, g, way):
        """Where you would come down, or None if nothing stands there, or there is no room behind it."""
        x, y = g.player.x, g.player.y
        mid, to = g.lap((x + way[0], y + way[1])), g.lap((x + 2 * way[0], y + 2 * way[1]))
        if mid not in g.rigs and mid not in getattr(g.level, "kept", {}).get("posts", ()):
            return None
        return to if g.level.walkable(*to) and g.actor_at(*to) is None and to not in g.steps and to not in g._gates and g.glide(to, way) == to else None

    def ways(self, g) -> list:
        """The jumps that leave you untouched, with a way through whatever comes after."""
        return [way for way in KEYS.values() if (to := self.lands(g, way)) and g.haven(to)]

    def catches(self, g, mid):
        """The element that would stay on this post: what is about to go off under you, or else what clings to you. None if it holds one already."""
        me = g.player.x, g.player.y
        if mid in g.rigs or mid in g.loads:
            return None
        has = (g.ahead() or [{}])[0].get(me, (0, 0))[1]
        on = [e for e in range(len(ELEMENTS)) if has >> e & 1] or sorted((g.__dict__.get("flesh") or {}).get("on", ()))
        return on[0] if on else None

    @staticmethod
    def kick(g, mid, to, way):
        """What the machine does as you kick off from it (`Relit.tipped`), or None if it stands still: it rests, it has nothing to work on, or you would not get out."""
        if mid not in g.rigs or g.rigs[mid][1]:
            return None
        with g.as_if([], to):
            w = g.tipped(mid, (-way[0], -way[1]), KICK)
        return w if w and w["way"] and not any(gone.get(to, (0,))[0] for gone in w["ahead"]) else None      # not this turn, and not later: it never hurts you

    def go(self, g, way) -> bool:
        if (to := self.lands(g, way)) is None:
            return False
        me, mid, back = (g.player.x, g.player.y), g.lap((g.player.x + way[0], g.player.y + way[1])), (-way[0], -way[1])
        g._arrive()
        e = self.catches(g, mid)
        g.player.x, g.player.y = to
        g.run, g.phased, g.deed = 0, True, "legs"
        g.fx.append(dict(t="vault", at=[*me], over=[*mid], to=[*to], e=ELEMENTS[e] if e is not None else ""))
        if not (self.kick(g, mid, to, way) and g.work(mid, back, KICK)):
            g.pass_turn()
        if e is not None and mid not in g.loads:   # once it has gone off, or that alone would set it off. A crystal like any other from here on: what sets those off sets it off, and a shove against it does (`Relit.heft`)
            g.system("structures").crystals[mid], g.level.bodies[mid] = 0, e
            (g.__dict__.get("flesh") or {}).get("on", {}).pop(e, None)
        if g.alive:
            from web.toys import TOYS
            for toy in TOYS:
                toy.entered(g, to)
        return True

    # ---------------------------------------------------------------- what the page offers
    def strike(self, g):
        me = g.player.x, g.player.y
        if not g.marks or g.fair() and not (g.ahead() or [{}])[0].get(me, (0,))[0]:
            return []
        for k, way in KEYS.items():
            if way in self.ways(g):
                mid = g.lap((me[0] + way[0], me[1] + way[1]))
                what, e = (g.rigs[mid][0] if mid in g.rigs else "post"), self.catches(g, mid)
                then = f", and leave the {ELEMENTS[e]} on it" if e is not None else f", and set it off behind you: {w['hurt'] or 'no'} harm" if (w := self.kick(g, mid, self.lands(g, way), way)) else ", clear of this"
                return [["e", "use", [self.name, k], f"Vault over the {what}{then}", True]]
        return []

    def do(self, g, arg):
        if not (isinstance(arg, str) and arg in KEYS and self.go(g, KEYS[arg])):
            g.log("There is nothing there to go over.")


TOYS = [Vault]
