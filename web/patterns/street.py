"""The promenade: what most ways lead through becomes the street."""
from __future__ import annotations

from collections import Counter

from web.patterns import Pattern

STRIP = 9                              # what a gallery needs between two rows of rooms, beyond what lies there anyway


def seam(grid, links):
    """Between which rows (1) or columns (0) of a maze a long gallery is crossed by the most walks from room to room: (0 or 1, the last one before it)."""
    load, on, long = Counter(), {c: [] for c in grid}, (14 * (1 + max(x for x, _ in grid)), 11 * (1 + max(y for _, y in grid)))
    for a, b in sorted(links):
        on[a].append(b)
        on[b].append(a)
    for start in grid:
        back, order = {start: None}, [start]
        for c in order:
            for n in on[c]:
                if n not in back:
                    back[n] = c
                    order.append(n)
        under = dict.fromkeys(order, 1)
        for c in reversed(order[1:]):
            up = back[c]
            under[up] += under[c]
            k = int(up[0] == c[0])
            load[k, min(up[k], c[k])] += under[c]
    return max(load, key=lambda s: (load[s] * long[1 - s[0]], s))


class Street(Pattern):
    name = "street"
