"""Listening. It is blind, and goes for the nearest thing that moved or made a noise in the turn just gone. While that is you it has
folded its ears shut about the sound of you: no blow hurts it and no blast, nor what burns on the floor, no shove moves it and nobody pulls it along. While it listens elsewhere all of that counts as ever.

Everything is heard the same way: steps of anybody, beast or person, a blow, something shoved or thrown (where it lands, not where it left), a machine, a burst, ground that goes
off. Its own marks it knows, and what they set off. As near as you is not nearer. What draws a creature off by some other rule (a paper double, a sigil, one of yours, a
rival) draws this one too, and then that is what it listens to. After a few turns in which nothing stirred it goes home.

`a.ear` is what it listens to, [tile, name, is it you], settled once a turn before it moves, so that what the page says stays true until your turn is over.
"""
from __future__ import annotations

from web.heavy import Burden
from web.toys.senses import LOUD

HEARS, QUIET = 4, 4                   # from how far it hears, and the turns of silence after which it goes home
LANDS = {**{t: at for t, (at, _) in LOUD.items()}, "life": "at", "call": "at"}     # where a thing that happened was heard. To this one all of it is equally loud


def far(g, a, c) -> int:
    return max(map(abs, g.off((a.x, a.y), c)))


class Deaf(Burden):
    name, word = "deaf", "Listening"
    rule = f"It is blind, and goes for whatever moved or made a noise nearest to it, within {HEARS} steps. While that is you, nothing hurts it and no shove moves it."
    sign = "Somebody has laid felt on the ground here, and has left their shoes on it."

    def fits(self, g, a, room):
        return a.kind != "scribe"                  # you write with your steps, and it would be listening to you whenever a word came up under it

    def arm(self, g, a):
        a.ear, a.ears, a.din, a.quiet, a.up, a.turned, a.braced, a.had = None, None, [], 0, False, 0, False, a.hp
        a.guarded = True                           # it comes alone: nothing that walks about lasts long beside it

    def place(self, g, a, room):
        a.temper = "proud"                         # nobody wins it over by standing about beside it: its own attacks would do that for whoever only steps aside

    @staticmethod
    def on_you(a) -> bool:
        return bool(a.awake and a.ear and a.ear[2] and not getattr(a, "down", 0))

    # ---------------------------------------------------------------- what there is to hear
    @staticmethod
    def _stand(g, a) -> dict:
        """Who stands where: {who: (tile, name)}."""
        from web.relight import tag                # it is what loads this file
        from web.toys.life import CALLED, WHO
        folk = g.level.__dict__.get("toys", {}).get("life", {}).get("folk") or ()
        return {**{tag(o): ((o.x, o.y), o.name.split(" of ")[0]) for o in g.actors if o is not a and o.hp > 0},
                **{("folk", f["id"]): (tuple(f["at"]), CALLED.get(f["k"]) or WHO.get(f["k"], "somebody")) for f in folk}}

    def _stirs(self, g, a) -> list:
        """Who has moved since it last listened, you not among them: [(tile, name)]."""
        if not a.ears or a.ears["level"] is not g.level:
            return []
        return [v for k, v in self._stand(g, a).items() if a.ears["them"].get(k, ((),))[0] != v[0]]

    def _nearest(self, g, a, heard):
        """[(tile, name, is it you)] down to the one it turns to: you before anybody as near."""
        return min(((far(g, a, c), not you, c, name) for c, name, you in heard if far(g, a, c) <= HEARS), default=None)

    def _heard(self, g, a) -> list:
        me, was = (g.player.x, g.player.y), a.ears
        if not was or was["level"] is not g.level or was["turn"] != g.turn - 1:
            return []
        out = [(*v, False) for v in self._stirs(g, a)] + [(c, "what went off", False) for c in a.din if far(g, a, c)]      # one square under its own feet tells it nothing
        loud = me != was["me"] and not g.sense.hidden(g) or bool(g.struck_way)
        own = any(by is a for by in g.went.values())
        for f in g.fx[was["n"]:] if was["fx"] is g.fx else g.fx:
            if f["t"] == "boom" and own:           # and from here on it is what its own marks have set off
                break
            if f["t"] == "shove" and f["what"] != "body":
                loud = loud or "by" not in f
            elif f["t"] in LANDS and "by" not in f and (f["t"] == "burst" or far(g, a, f[LANDS[f["t"]]])):       # a piece of scrap that hits it is no news to it; what bursts under it is
                out.append((tuple(f[LANDS[f["t"]]]), dict(throw="what you threw", rig="the machine", life="somebody").get(f["t"], "what went off"), False))
        return [*out, (me, "you", True)] if loud else out

    @staticmethod
    def _drawn_off(g, a):
        """What else has it by the nose."""
        from web.toys import TOYS
        c, t = next(((c, t) for t in sorted(TOYS, key=lambda t: t.name != "hunters") if t.name != "heavy" and (c := t.aims(g, a))), (None, None))
        o = c and g.actor_at(*c)
        return c and [tuple(c), dict(brews="the paper double", sigils="the sigil that stands there").get(t.name) or o and o is not a and o.name.split(" of ")[0] or "what is there", False]

    def blown(self, g, a, gone):
        a.din = [c for c in sorted(gone) if gone[c][0] and g.went.get(c) is not a and c not in g.strays]

    # ---------------------------------------------------------------- once a turn
    def world(self, g, a):
        heard, was, mine = self._heard(g, a), a.ear, self.on_you(a)
        me, struck = (g.player.x, g.player.y), bool(g.struck_way) and far(g, a, (g.player.x, g.player.y)) == 1
        a.ears, a.din = dict(turn=g.turn, level=g.level, me=me, fx=g.fx, n=len(g.fx), them=self._stand(g, a)), []
        a.had = a.hp = max(a.hp, a.had) if mine else a.hp      # embers and charged puddles ask nobody whether it feels them
        if not a.awake or getattr(a, "down", 0):   # asleep, or felled and not done
            a.ear, a.up, a.quiet, a.braced = None, False, 0, False
            return
        near, off = self._nearest(g, a, heard), self._drawn_off(g, a)
        if off:
            a.ear = off
        elif near:
            a.ear = [near[2], near[3], not near[1]]
        elif not a.up:                             # you woke it
            a.ear = [me, "you", True]
        a.quiet = 0 if off or near or not a.ear or self.on_you(a) and a.ear[0] == me else a.quiet + 1      # not while you stand where it heard you
        if a.quiet >= QUIET:
            a.ear = None
        a.up, a.braced = True, self.on_you(a)
        if (a.x, a.y) in g._eyes:                  # you see its head go round
            a.turned += bool(was) and was[:1] != (a.ear or [None])[:1]
            if struck and mine or a.turned > 2 or was and a.ear and was[2] != a.ear[2]:
                from web.toys.heavy import know
                know(g, a)

    def hurt(self, g, a, n, how):
        a.had = a.hp

    def over(self, g, a):
        a.open = 0 if self.on_you(a) else a.open   # it hears where you went, and has no need to look for you

    def aims(self, g, a):
        from web.toys.beings import NOWHERE
        return None if not a.awake or not a.up else a.ear[0] if a.ear else NOWHERE

    def takes(self, g, a, n, how, wait):
        return 0 if not wait and a.allegiance == "monster" and self.on_you(a) else n

    # ---------------------------------------------------------------- what the page is told
    def _next(self, g, a):
        return self._nearest(g, a, [(*v, False) for v in self._stirs(g, a)])

    def says(self, g, a):
        steps, o, still = (lambda n: f"{n} step{'s' * (n > 1)}"), self._next(g, a), f" Silent for {a.quiet} of {QUIET} turns, then it goes home." if a.quiet else ""
        if not a.awake or getattr(a, "down", 0):
            return "It hears nothing now."
        if not a.ear:
            return "It hears nothing, and goes home." if a.up else "It has just woken, and has not heard you yet."
        if self.on_you(a) and o:
            return f"It listens to you. {o[3][:1].upper() + o[3][1:]} stirred too, {steps(o[0])} from it: keep still, and it turns to the nearest that did."
        if self.on_you(a):
            return ("It listens to you, and nobody else near it has stirred." if a.ear[0] == (g.player.x, g.player.y) else "It listens to where it last heard you.") + still
        return f"It listens to {a.ear[1]}, {steps(max(1, far(g, a, a.ear[0])))} from it, and not to you." + still

    def shows(self, g, a):
        o = self._next(g, a) if a.awake else None
        return dict(ear=[*a.ear[0]] if a.awake and a.ear else None, you=self.on_you(a), next=[*o[2]] if o else None)
