"""The shapes a foe can mark, and when each tile of them goes off.

A figure is a pure function of where the foe stands and where you stand: {tile: turns late}. Turns
late is what makes a figure move. A wave, a closing ring and a clock hand are the same idea with
different arithmetic. Every kind of creature has one figure that is its own, so what you see it
draw once is what it will draw again.
"""
from __future__ import annotations

import zlib

ORTH = ((1, 0), (-1, 0), (0, 1), (0, -1))
# the eight tiles around something, in the order a clock hand passes them
CLOCK = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))
REACH = 4                              # how close you must be for any of these


def ring(x, y, r):
    return [(x + i, y + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if max(abs(i), abs(j)) == r]


def ahead(foe, you):
    """The way from the foe to you, if you stand on one of its eight lines."""
    dx, dy = you[0] - foe[0], you[1] - foe[1]
    return ((dx > 0) - (dx < 0), (dy > 0) - (dy < 0)) if not dx or not dy or abs(dx) == abs(dy) else None


def lines(foe, ways, n):
    return {(foe[0] + i * k, foe[1] + j * k): 0 for i, j in ways for k in range(1, n + 1)}


def jab(foe, you, trail):
    d = ahead(foe, you)
    return {you: 0, (you[0] + d[0], you[1] + d[1]): 0} if d and max(abs(you[0] - foe[0]), abs(you[1] - foe[1])) == 1 else {}


def wall(foe, you, trail):
    dx, dy = you[0] - foe[0], you[1] - foe[1]
    i, j = (0, 1) if abs(dx) >= abs(dy) else (1, 0)
    return {(you[0] + i * k, you[1] + j * k): 0 for k in (0, 1, -1)}


def sweep(foe, you, trail):
    return dict.fromkeys(ring(*foe, 1), 0)


def lance(foe, you, trail):
    d = ahead(foe, you)
    return lines(foe, [d], 5) if d else {}


def leap(foe, you, trail):
    return {you: 0}


def swarm(foe, you, trail):
    """All about you, thick and uneven."""
    near = [c for r in (1, 2) for c in ring(*you, r)]
    return {you: 0, **{c: 0 for c in near if zlib.crc32(repr((foe, c)).encode()) % 5 < 2}}


def snare(foe, you, trail):
    """Everything within four steps of you."""
    return {(you[0] + i, you[1] + j): 0 for i in range(-4, 5) for j in range(-4, 5) if abs(i) + abs(j) < 5}


def vice(foe, you, trail):
    """A broad band across you: too long to run along, and too thick to cross."""
    dx, dy = you[0] - foe[0], you[1] - foe[1]
    return {(you[0] + (k if abs(dx) < abs(dy) else d), you[1] + (d if abs(dx) < abs(dy) else k)): 0
            for k in range(-4, 5) for d in range(-3, 4)}


def answer(foe, you, trail):
    """Where you are, and then the same on its other side."""
    five = ((0, 0), (1, 1), (1, -1), (-1, 1), (-1, -1))
    out = {(2 * foe[0] - you[0] + i, 2 * foe[1] - you[1] + j): 1 for i, j in five}
    return out | {(you[0] + i, you[1] + j): 0 for i, j in five}


def spiral(foe, you, trail):
    """A hand going round it, long enough to reach two tiles."""
    return {(foe[0] + i * k, foe[1] + j * k): n // 2 for n, (i, j) in enumerate(CLOCK) for k in (1, 2)}


def flicker(foe, you, trail):
    """One colour of a chessboard, then nothing."""
    return {(you[0] + i, you[1] + j): 0 for i in range(-2, 3) for j in range(-2, 3) if not (i + j) % 2}


def ripple(foe, you, trail):
    return {c: r - 1 for r in (1, 2, 3) for c in ring(*foe, r)}


def tread(foe, you, trail):
    """A road three wide, coming at you two tiles a turn."""
    dx, dy = you[0] - foe[0], you[1] - foe[1]
    i, j = ((dx > 0) - (dx < 0), 0) if abs(dx) >= abs(dy) else (0, (dy > 0) - (dy < 0))
    return {(foe[0] + i * k + j * w, foe[1] + j * k + i * w): (k - 1) // 2 for k in range(1, 7) for w in (-1, 0, 1)}


def cage(foe, you, trail):
    """The bars first, and then what is inside them."""
    return {you: 1, **dict.fromkeys(ring(*you, 1), 0)}


def piston(foe, you, trail):
    d = ahead(foe, you)
    if not d:
        return {}
    i, j = (d[1], -d[0]) if 0 in d else (d[0], 0)
    out = {}
    for x, y in lines(foe, [d], 5):
        out.update({(x + i, y + j): 1, (x - i, y - j): 1})
    return out | lines(foe, [d], 5)


def scythe(foe, you, trail):
    """Half a circle on your side, from one hand to the other."""
    dx, dy = you[0] - foe[0], you[1] - foe[1]
    near = max(range(8), key=lambda n: (CLOCK[n][0] * dx + CLOCK[n][1] * dy) / (1.415 if n % 2 else 1))
    return {(foe[0] + CLOCK[(near + s) % 8][0] * k, foe[1] + CLOCK[(near + s) % 8][1] * k): (s + 2) // 2
            for s in range(-2, 3) for k in (1, 2, 3)}


def beam(foe, you, trail):
    d = ahead(foe, you)
    return lines(foe, [d, (-d[0], -d[1])], 8) if d else {}


def script(foe, you, trail):
    """Three lines of writing, and then what was between them."""
    return {(you[0] + i, you[1] + j): j % 2 for i in range(-3, 4) for j in range(-2, 3)}


def saltire(foe, you, trail):
    return {you: 0, **lines(you, [(1, 1), (1, -1), (-1, 1), (-1, -1)], 3)}


def verse(foe, you, trail):
    """Call, and response: one colour of a chessboard, then the other."""
    return {(you[0] + i, you[1] + j): (i + j) % 2 for i in range(-2, 3) for j in range(-2, 3)}


def knights(foe, you, trail):
    return {you: 0, **{(you[0] + i, you[1] + j): 0 for i in (-2, -1, 1, 2) for j in (-2, -1, 1, 2) if abs(i) != abs(j)}}


def scent(foe, you, trail):
    """The way you came, running up behind you."""
    way = [c for c in dict.fromkeys([you, *reversed(trail)])][:6]
    return {c: (len(way) - 1 - n) // 2 for n, c in enumerate(way)}


def cross(foe, you, trail):
    return lines(foe, ORTH, 4)


def star(foe, you, trail):
    return {c: (max(abs(c[0] - foe[0]), abs(c[1] - foe[1])) - 1) // 2 for c in lines(foe, CLOCK, 4)}


# what only a warden can draw: the whole room at once. `room` is every tile it can reach nearby.
def tide(foe, room, turn):
    """A wave from one side of the room to the other."""
    axis, back = turn % 2, turn // 2 % 2
    at = [c[axis] for c in room]
    pace = 1 + (max(at) - min(at)) // 7            # a long room gets a faster wave
    return {c: (max(at) - c[axis] if back else c[axis] - min(at)) // pace for c in room}


def closing(foe, room, turn):
    far = max(_far(foe, c) for c in room)
    return {c: far - _far(foe, c) for c in room}


def opening(foe, room, turn):
    return {c: _far(foe, c) - 1 for c in room}


def hours(foe, room, turn):
    """The hand of a clock, with the warden at the middle."""
    out = {}
    for x, y in room:
        dx, dy = x - foe[0], y - foe[1]
        n = max(range(8), key=lambda n: (CLOCK[n][0] * dx + CLOCK[n][1] * dy) / (1.415 if n % 2 else 1))
        out[x, y] = (n + turn) % 8 // 2
    return out


def tiles(foe, room, turn):
    """Squares two wide, one colour and then the other."""
    return {(x, y): ((x - foe[0]) // 2 + (y - foe[1]) // 2 + turn) % 2 for x, y in room}


def rain(foe, room, turn):
    return {c: zlib.crc32(repr((c, turn)).encode()) % 4 for c in room}


def _far(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


SMALL = {f.__name__: f for f in (jab, wall, sweep, lance, leap, swarm, snare, vice, answer, spiral, flicker, ripple, tread, cage, piston,
                                 scythe, beam, script, saltire, verse, knights, scent, cross, star)}
WIDE = {f.__name__: f for f in (tide, closing, opening, hours, tiles, rain)}
KNOTS = {"snare", "vice"}              # you cannot walk out of these in time. They are only drawn if something else gets you out
LEAPS = {"leap", "knights"}            # after these it lands where you were
OWN = {"swarm": "swarm", "echo": "answer", "drifter": "spiral", "myriad": "flicker", "golem": "ripple", "colossus": "tread",
       "gloom": "cage", "construct": "piston", "revenant": "scythe", "sentinel": "beam", "scribe": "script",
       "wisp": "saltire", "chorus": "verse", "beast": "leap", "shade": "knights", "hound": "scent", "warden": "cross",
       "seraph": "star"}


def plan(shape) -> dict:
    """The figure as you would sketch it: the foe in the middle of a page nine tiles wide, you to its right."""
    foe, page = (0, 0), {(x, y) for x in range(-4, 5) for y in range(-4, 5)}
    for n in (2, 1, 3):
        you = (n, 0)
        out = WIDE[shape](foe, page - {foe}, 0) if shape in WIDE else SMALL[shape](foe, you, [(3, 4), (3, 3), (2, 3), (2, 2), (2, 1)])
        if you in out:
            break
    return dict(you=n, tiles=[[*c, late] for c, late in sorted(out.items()) if c in page and c != foe])
