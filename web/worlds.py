"""Which worlds a vault makes, what shape each one has, and which doors join them.

Reads only what every vault has: which notes link to which, how many there are, what they are called. Never what they
are about. Every measure is a rank inside its own vault, so ten notes and ten thousand both have a loneliest place.

    road    notes one after another: a long way, to walk from end to end
    town    many notes round one: houses about a square
    maze    notes that all link each other: rooms behind rooms, never the open air
    plain   notes with few links or none: a great emptiness with lone things standing in it
"""
from __future__ import annotations

import random
import re
import zlib
from collections import Counter, defaultdict

from runtime.effects import EFFECTS
from vaultcrawl.llm import OfflineStubLLM
from vaultcrawl.mapping import BIOMES, _archetype_for
from web.patterns.lone import lonely

FORMS = ("road", "town", "maze", "plain")
SIZE = 14                              # notes in a world, when a crowd has to be split
MOST = 22                              # more than this is a crowd
START = 5                              # doors standing in the hall when you first wake
WAYS = 4                               # doors a world has to others, besides the one home
HALL = "hall"
# the weather a country has, four times in five. The fifth has whatever its notes brought with them
SKY = {"archive": "sacred", "garden": "corrosive", "foundry": "flammable", "marsh": "wet", "catacomb": "inert", "observatory": "charged",
       "spire": "frozen", "wastes": "inert"}


def natural(name) -> list:
    return [(0, int(p), "") if p.isdigit() else (1, 0, p) for p in re.split(r"(\d+)", str(name)) if p]


def h(*of) -> int:
    return zlib.crc32(":".join(map(str, of)).encode())


def groups(adj: dict, own: dict) -> list:
    """The notes, gathered into worlds of a size worth walking: crowds split, crumbs swept together."""
    least = max(3, min(8, round(.6 * len(adj) ** .5)))
    sets = defaultdict(list)
    for n in sorted(adj, key=natural):
        sets[own.get(n, -1) if adj[n] else None].append(n)
    lone = sets.pop(None, [])
    sets = dict(enumerate(sets.values()))
    of = {n: k for k, s in sets.items() for n in s}
    ties = {k: Counter(of[b] for a in s for b in adj[a] if of[b] != k) for k, s in sets.items()}
    done = set()
    while (small := min((k for k in sets if len(sets[k]) < least and k not in done), key=lambda k: (len(sets[k]), k), default=None)) is not None:
        to = min((k for k in ties[small] if len(sets[k]) + len(sets[small]) <= 2 * least + 3),
                 key=lambda k: (-ties[small][k], len(sets[k]), k), default=None)
        if to is None:
            done.add(small)
            continue
        sets[to] += sets.pop(small)
        done.discard(to)
        for k, n in ties.pop(small).items():
            ties[k].pop(small, None)
            if k != to:
                ties[to][k] += n
                ties[k][to] += n
    crumbs = [n for k in sorted(sets) if len(sets[k]) < least for n in sets[k]]
    out = [s for s in sets.values() if len(s) >= least]
    for s in [*([crumbs] if crumbs else []), *([lone] if lone else [])]:
        out.append(s)
    return [p for s in out for p in split(s, adj)]


def split(notes: list, adj: dict) -> list:
    """A crowd, cut into neighbourhoods: each grows from its best linked note by whatever is tied to it most."""
    if len(notes) <= MOST:
        return [notes]
    size = -(-len(notes) // round(len(notes) / SIZE))
    left, out = dict.fromkeys(notes), []
    while left:
        part, pull = [], Counter()
        while left and len(part) < size:
            n = max(pull, key=lambda n: (pull[n], -list(notes).index(n)), default=None) if pull else None
            if n is None:
                n = max(left, key=lambda n: len(adj[n] & left.keys())) if not part else next(iter(left))
            part.append(n)
            del left[n]
            pull.pop(n, None)
            for b in adj[n]:
                if b in left:
                    pull[b] += 1
        out.append(part)
    if len(out) > 1 and len(out[-1]) < size // 2:
        out[-2] += out.pop()
    return out


def far(adj: dict, a) -> dict:
    out, q = {a: 0}, [a]
    for n in q:
        for b in sorted(adj[n], key=natural):
            if b not in out:
                out[b] = out[n] + 1
                q.append(b)
    return out


def measure(adj: dict) -> dict:
    """How much a bundle of notes is a road, a town, a maze or a plain, each from 0 to 1."""
    n, ways = len(adj), sorted((len(v) for v in adj.values()), reverse=True)
    if n < 3:
        return dict(road=0, town=0, maze=0, plain=1)
    alone, mean = ways.count(0) / n, sum(ways) / n
    a = max(far(adj, max(adj, key=lambda k: len(adj[k]))).items(), key=lambda kv: kv[1])[0]
    long = max(far(adj, a).values())
    return dict(road=min(1, 1.25 * long / (n - 1)) * (ways[0] <= 4), town=(ways[0] - ways[1] * .5) / (n - 1),
                maze=min(1, mean / max(5, .6 * (n - 1))), plain=max(alone, 1 - mean / 2))


def shapes(marks: list) -> list:
    """What each world is laid out as: what it is most, against the others, with no shape taking over a whole vault."""
    rank = {f: sorted(x[f] for x in marks) for f in FORMS}
    want = [{f: v + .5 * rank[f].index(v) / len(marks) if v else -9 for f, v in x.items()} for x in marks]
    out, used = {}, Counter()
    for i in sorted(range(len(marks)), key=lambda i: (sorted(want[i].values())[-2] - max(want[i].values()), i)):    # the surest first
        out[i] = max(FORMS, key=lambda f: (want[i][f] - 1.2 * used[f] / len(marks), f))
        used[out[i]] += 1
    return [out[i] for i in range(len(marks))]


def in_order(adj: dict) -> list:
    """The notes the way a road passes them: from one end of their links to the other."""
    out, left = [], sorted(adj, key=natural)
    while left:
        end = max(far(adj, left[0]).items(), key=lambda kv: kv[1])[0]
        seen = far(adj, end)
        out += sorted(seen, key=lambda n: (seen[n], natural(n)))
        left = [n for n in left if n not in seen]
    return out


def doors(sets: list, adj: dict, seed) -> tuple:
    """Which worlds open into which: the strongest ties between their notes. Every world can be reached from the hall."""
    of = {n: i for i, s in enumerate(sets) for n in s}
    tie = Counter((min(of[a], of[b]), max(of[a], of[b])) for a in adj for b in adj[a] if of[a] != of[b])
    to, root = {i: [] for i in range(len(sets))}, list(range(len(sets)))

    def top(i):
        while root[i] != i:
            i = root[i]
        return i

    def join(a, b):
        to[a].append(b)
        to[b].append(a)
        root[top(a)] = top(b)
    rest = []
    for (a, b), n in sorted(tie.items(), key=lambda t: (-t[1], h(seed, *t[0]))):
        if len(to[a]) < WAYS and len(to[b]) < WAYS and top(a) != top(b):
            join(a, b)
        else:
            rest.append((a, b))
    for a, b in rest:
        if len(to[a]) < WAYS - 1 and len(to[b]) < WAYS - 1:
            join(a, b)
    lands = defaultdict(list)
    for i in to:
        lands[top(i)].append(i)
    lands = sorted(lands.values(), key=lambda l: (-len(l), l[0]))
    first = [min(l, key=lambda i: (-len(to[i]), i)) for l in lands[:START]]
    for l in lands[START:]:                        # more islands than the hall has doors: a back way from somewhere else
        a = min((i for m in lands if m is not l and top(m[0]) != top(l[0]) for i in m), key=lambda i: (len(to[i]), h(seed, "back", i, l[0])))
        join(a, min(l, key=lambda i: (len(to[i]), i)))
    for i in sorted(to, key=lambda i: (len(to[i]), h(seed, "hall", i))):
        if len(first) >= min(START, len(sets)):
            break
        if i not in first and not set(to[i]) & set(first):
            first.append(i)
    return to, first


def courts(regions: list, adj: dict) -> None:
    """The rooms that lie in two worlds. Where a door joins two of them, the note that leans over furthest, with most of its links into the other
    one, is a court of both, and the door stands in it. No heart is one, and no world gives up more than a third of its notes."""
    at, lean = {n: r for r in regions for n in r["notes"]}, []
    for r in regions:
        for n in r["notes"]:
            over = Counter(at[b]["id"] for b in adj[n])
            lean += [(-over[o], -over[o] / over.total(), natural(n), n, r["id"], o) for o in r["to"] if over[o] and n != r["sourceNoteId"] and n not in r["lone"]]
    own, done = Counter(), set()
    by = {r["id"]: r for r in regions}
    for *_, n, a, b in sorted(lean):
        if {n, frozenset((a, b))} & done or by[a]["biome"] == by[b]["biome"] or own[a] >= -(-len(by[a]["notes"]) // 3):
            continue
        done |= {n, frozenset((a, b))}
        own[a] += 1
        for r, o in ((by[a], by[b]), (by[b], by[a])):
            r.setdefault("court", {})[n] = dict(to=o["id"], biome=o["biome"], west=r["world"] < o["world"])


def plan(m: dict) -> dict:
    """The same baked world, regrouped into worlds: a new manifest whose regions each know their notes, form and doors."""
    seed, stub = m["seed"], OfflineStubLLM()
    nodes = {k: dict(v) for k, v in m["graph"]["nodes"].items()}
    if not nodes:                                  # an empty folder is one blank page
        nodes = {"": dict(title="The blank page", pagerank=1.0, degree=0, community=-1, members=[], role="orphan", activity=0.0, tags=[], neighbors=[])}
    adj = {n: {b for b in v.get("neighbors", ()) if b in nodes and b != n} for n, v in nodes.items()}
    sets = groups(adj, {n: v.get("community", -1) for n, v in nodes.items()})
    inside = [{n: adj[n] & set(s) for n in s} for s in sets]
    marks = [measure(a) for a in inside]
    form = shapes(marks)
    to, first = doors(sets, adj, seed)
    # how many doors away each world lies
    deep, q = {i: 1 for i in first}, list(first)
    for i in q:
        for j in to[i]:
            if j not in deep:
                deep[j] = deep[i] + 1
                q.append(j)
    weight = lambda n: (nodes[n].get("pagerank", 0), natural(n))
    heart = [max(s, key=weight) for s in sets]
    last = max(range(len(sets)), key=lambda i: (len(sets[i]) > 2, deep[i], weight(heart[i])))
    # the loneliest quarter holds nothing that wants to hurt you
    still = sorted((i for i in range(len(sets)) if i != last and (len(first) < 2 or i != first[0])), key=lambda i: (-marks[i]["plain"], len(sets[i]), h(seed, i)))
    still = set(still[:round(len(sets) / 4 + .1) if len(sets) > 2 else 0])

    old = {r["id"]: r for r in m["regions"]}
    home = {v.get("community", -1): next((r for r in m["regions"] if r.get("factionId") == f"faction_{v.get('community', -1)}"), None) for v in nodes.values()}
    houses = {f["id"]: f for f in m.get("bible", {}).get("factions", ())}
    bosses, foes = {b["sourceNoteId"]: b for b in m["bosses"]}, {e["sourceNoteId"]: e for e in m["enemies"]}
    corpus, looks, taken = m.get("corpus") or {}, Counter(), set()
    regions, enemies, wardens, factions, speech = [], [], [], [], {}
    for i, s in sorted(enumerate(sets), key=lambda t: (deep[t[0]], t[0])):
        was = Counter(nodes[n].get("community", -1) for n in sorted(s, key=natural)).most_common(1)[0][0]
        r = home.get(was) or next(iter(old.values()), {})
        near = {q["biome"] for q in regions if q["world"] in to[i]}
        biome = min(BIOMES, key=lambda b: (looks[b] - .5 * (b == r.get("biome")) + 2 * (b in near), h(seed, i, b)))
        looks[biome] += 1
        name, k = r.get("name", ""), 0
        while not name or name in taken or biome != r.get("biome"):
            name, k = stub.complete_json("", "", {"x-kind": "region"}, dict(seedKey=f"{seed}:world{i}:{k}", biome=biome))["name"], k + 1
            if name not in taken:
                break
        taken.add(name)
        rid, title = f"w{i}", nodes[heart[i]].get("title", heart[i])
        regions.append({**r, "id": rid, "name": name, "biome": biome, "factionId": f"faction_{i}", "sourceNoteId": heart[i], "depthBand": [deep[i], deep[i]],
                        "element": SKY[biome] if h(seed, "sky", i) % 5 else r.get("element", "inert"), "world": i, "form": form[i], "deep": deep[i], "still": i in still, "notes": in_order(inside[i]),
                        "lone": {} if i in still else lonely(s, adj, nodes, heart[i]),
                        "to": [f"w{j}" for j in to[i]]})
        f = houses.get(r.get("factionId")) or next(iter(houses.values()), {"name": "The Marginalia", "ethos": ""})
        factions.append({**f, "id": f"faction_{i}", "clusterId": i, "relations": [
            {"factionId": f"faction_{j}", "stance": random.Random(f"{seed}:{min(i, j)}:{max(i, j)}").choice(("ally", "rival", "neutral", "vassal"))} for j in to[i]]})
        if str(was) in corpus:
            speech[str(i)] = corpus[str(was)]
        for n in s:
            nodes[n].update(community=i, members=sorted({i, *(j for j in to[i] if adj[n] & set(sets[j]))}))
        if i in still:
            continue
        b = bosses.get(heart[i]) or stub.complete_json("", "", {"x-kind": "boss"}, dict(seedKey=f"{seed}:warden{i}", biome=biome, title=title, backlinks=len(adj[heart[i]])))
        wardens.append({**b, "id": f"boss_{i}", "regionId": rid, "sourceNoteId": heart[i], "tier": min(5, deep[i]), "depth": 99 if i == last else deep[i]})
        for n in s:
            if n != heart[i] and n not in regions[-1]["lone"]:      # nobody ever came to that one
                v = nodes[n]
                e = foes.get(n) or dict(archetype=_archetype_for(v.get("role"), v.get("activity", .5), len(adj[n]), n), damageType="decay", flavor="")
                enemies.append({**e, "id": f"enemy_{n}", "tier": e.get("tier", 1), "regionId": rid, "sourceNoteId": n,
                                "name": e.get("name") if n in foes else f"the {e['archetype'].capitalize()} of '{nodes[n].get('title', n)}'"})
    courts(regions, adj)
    # what is odd here. Nobody explains any of it: a room or two that belong to another country, somebody who only
    # stands and watches, and in each empty world one thing that changes what you are
    odd = random.Random(f"{seed}:odd")
    rooms = sorted((r["id"], n) for r in regions if not r["still"] for n in r["notes"] if n != r["sourceNoteId"] and n not in r.get("court", ()))
    at = {r["id"]: r for r in regions}
    for rid, n in odd.sample(rooms, (len(rooms) + 7) // 9):
        at[rid].setdefault("wrong", {})[n] = odd.choice([b for b in BIOMES if b != at[rid]["biome"]])
    ways = odd.sample(EFFECTS, len(EFFECTS))
    for k, r in enumerate(r for r in regions if r["still"]):
        r["gift"] = ways[k % len(ways)]
    return {**m, "haunts": odd.sample(sorted(at), len(at)), "graph": {**m["graph"], "nodes": nodes}, "regions": regions, "bosses": wardens, "enemies": enemies, "corpus": speech,
            "bible": {**m["bible"], "factions": factions}, "first": [f"w{i}" for i in first]}
