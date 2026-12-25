"""Ingest a folder of markdown into Notes + a directed link graph. Pure stdlib.

A note's `id` is its filename stem, lowercased; notes that share a filename carry as much
of their path as it takes to tell them apart. Wikilinks resolve against those ids, by path
where one is given; unresolved links (to notes that don't exist) are dropped from the graph.

A folder is a weaker kind of link: a note nobody linked, filed beside others, is tied to
its folder's front page (see `_file_away`). A note alone in its folder, or loose at the top
of the vault, stays an orphan.

The vault *seed* is a hash of note ids + bodies + resolved links only -- NOT mtimes or
absolute paths -- so copying the vault to another machine yields the identical world.

That last sentence was false for as long as it had been written. The seed was clean, but
`activity` was min-max normalised from mtimes and reached the mechanical layer, so a clone
really did bake a different world: different creature archetypes, and with them different
family actions, glyphs and sense profiles. mtimes are now read but unused unless a caller
opts in with `use_mtime_activity`; the default is a stable per-note hash, which reproduces
recency actually supplied (a spread uncorrelated with graph position) without the clock.
See mapping.activity_map().
"""
from __future__ import annotations

import hashlib
import os
import re
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import quote

_WIKILINK = re.compile(r"\[\[([^\]|#^]+)(?:[#^][^\]|]*)?(?:\|[^\]]*)?\]\]")
_TAG = re.compile(r"(?:^|\s)#([A-Za-z][\w/-]*)")
_TODO = re.compile(r"^\s*[-*]\s+\[ \]\s+(.+)$", re.M)
_FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
_IMG = re.compile(r"!\[\[([^\]]+)\]\]|!\[[^\]]*\]\(([^)]+)\)")
# Read apart from the tags a note is mapped by, and on purpose more loosely: a world made without a note
# can be made again, but words that got out cannot be taken back.
_HEAD = re.compile(r"\A\ufeff?\s*---[ \t]*\n(.*?)(?:^(?:---|\.\.\.)[ \t]*$|\Z)", re.S | re.M)
_TAGS_KEY = re.compile(r"(?:^|[{,])[ \t]*[\"']?tags?[\"']?[ \t]*:(.*?)(?=^[^\s#\-\]\"',][^\n]*?:|\Z)", re.S | re.M | re.I)
_OPT_OUT = re.compile(r"(?<![\w/-])(?:nogame|private)(?![\w-])", re.I)
# inline, also right after a bracket, a quote mark or a comma; but not a link to a heading called Private
_MARK = re.compile(r"(?<![\w/#&])(?<!\]\()(?<!\[\[)#(?:nogame|private)(?![\w-])", re.I)
_KV = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")


def _norm(name: str) -> str:
    return name.strip().lower()


def parse_frontmatter(text: str):
    """Tiny YAML-ish frontmatter reader: scalars, inline `[a, b]`, and block lists."""
    m = _FRONTMATTER.match(text)
    if not m:
        return {}, text
    raw, body = m.group(1), text[m.end():]
    fm: dict = {}
    key = None
    for line in raw.splitlines():
        if not line.strip():
            continue
        if re.match(r"^\s*-\s+", line) and key is not None:
            fm.setdefault(key, [])
            if isinstance(fm[key], list):
                fm[key].append(line.split("-", 1)[1].strip().strip("\"'"))
            continue
        kv = _KV.match(line.strip())
        if not kv:
            continue
        key, val = kv.group(1).strip(), kv.group(2).strip()
        if val == "":
            fm[key] = []  # a block list likely follows
        elif val.startswith("[") and val.endswith("]"):
            fm[key] = [v.strip().strip("\"'") for v in val[1:-1].split(",") if v.strip()]
            key = None
        else:
            fm[key] = val.strip("\"'")
            key = None
    return fm, body


def opted_out(text: str) -> bool:
    """Whether a note asks to be left out: a #nogame or #private tag, inline or in the frontmatter however it is
    spelled there (a list, one word, several), and any nesting like private/journal."""
    head = _HEAD.match(text)
    return bool(_MARK.search(text) or head and any(_OPT_OUT.search(v) for v in _TAGS_KEY.findall(head.group(1))))


# Scripts written without spaces between words: there, a title may stand right against its neighbours.
_JOINED = ("\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3005-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff\uff66-\uff9f"
           "\U00020000-\U0003ffff")
_GAPS = r"\s_\-\u2010-\u2015"
_ALIKE = {c: f"[{same}]" for same in ("'\u2018\u2019\u02bc", '"\u201c\u201d') for c in same}


def _squash(text: str) -> str:
    return re.sub(r"[\W_]", "", unicodedata.normalize("NFC", text).casefold())


def _shape(title: str) -> str:
    """A pattern for a title however it is typed: spaces or dashes, straight or curly quotes, composed accents or not."""
    def word(w):
        ways = {unicodedata.normalize(f, w) for f in ("NFC", "NFD")}
        return "(?:%s)" % "|".join(["".join(_ALIKE.get(c, re.escape(c)) for c in v) for v in sorted(ways)]
                                   + [re.escape(quote(v)) for v in sorted(ways)])
    return rf"(?:[{_GAPS}*`~=\[\]]|%20)+".join(word(w) for w in re.split(f"[{_GAPS}]+", title) if w)


class _Scrubber:
    """Takes every mention of these titles out of a text: whole links to them, tags named after them, the words."""

    def __init__(self, titles):
        titles = {t for t in titles if _shape(t)}
        # Very short titles are only taken out of links: as words they are too ambiguous to redact safely.
        long = [t for t in titles if len(_squash(t)) >= (2 if re.search(f"[{_JOINED}]", t) else 3)]
        self.names = {_squash(t) for t in long}
        any_of = lambda ts: "(?:%s)" % "|".join(_shape(t) for t in sorted(ts, key=lambda t: (-len(t), t)))
        self.links, self.word = [], None
        if titles:
            end = r"(?:\.(?:md|markdown))?\s*"
            self.links = [
                re.compile(r"!?\[\[(?:[^\[\]|#^\n]{0,300}/)?\s*" + any_of(titles) + end + r"(?:[|#^\\][^\[\]\n]{0,300})?\]\]", re.I),
                re.compile(r"!?\[[^\[\]\n]{0,300}\]\(<?(?:[^()\n]{0,300}/)?" + any_of(titles) + end + r"(?:#[^()\n]{0,300})?>?\)", re.I)]
        if long:
            # Anchored to whole words: a bare substring scrub silently corrupts every kept body when a private
            # note has a common title (one called "AI" would strip "ai" out of "said", "detail", "maintain").
            letter = rf"[^\W_{_JOINED}]"
            self.word = re.compile(f"(?<!{letter}){any_of(long)}(?!{letter})", re.I)

    def tag(self, tag: str) -> bool:
        """Whether a tag gives a title away."""
        return any(_squash(part) in self.names or self.word and self.word.search(part) for part in tag.split("/"))

    def __call__(self, text: str) -> str:
        for rx in self.links:
            text = rx.sub("", text)
        if self.word:
            text = re.sub(r"(?<![\w&])#([\w/-]+)", lambda m: "" if self.tag(m[1]) else m[0], text)
            text = self.word.sub("", text)
        return text


@dataclass
class Note:
    id: str
    title: str
    path: str
    body: str
    tags: list = field(default_factory=list)
    links: list = field(default_factory=list)        # resolved note ids
    raw_links: list = field(default_factory=list)     # all link targets (pre-resolution)
    todos: list = field(default_factory=list)
    images: list = field(default_factory=list)
    mtime: float = 0.0


@dataclass
class Vault:
    notes: dict          # id -> Note
    out_adj: dict        # id -> [linked ids]  (directed: source -> target)
    seed: str
    link_count: int
    # Opt in to deriving `activity` from file modification times instead of from graph
    # position. Off by default because mtimes do not survive a copy or a clone, so a world
    # baked with this on is reproducible only on the machine that made it. See
    # mapping.activity_map().
    use_mtime_activity: bool = False
    # Whoever shows a note's own words must put them through this: it takes out the titles of the notes left out.
    scrub: _Scrubber = field(default_factory=lambda: _Scrubber(()), repr=False)


def _iter_markdown(root: str):
    for dirpath, dirs, files in os.walk(root):
        # hidden folders are the app's, not the vault's: .trash holds notes you deleted
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fn in sorted(files):
            if fn.lower().endswith((".md", ".markdown")):
                yield os.path.join(dirpath, fn)


def load_vault(root: str) -> Vault:
    paths = sorted(_iter_markdown(root))
    names = _names(paths, root)
    notes: dict = {}
    excluded_titles: list = []
    kept: list = []

    for path in paths:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
            text = fh.read()
        # privacy opt-out: the note stays out of the world entirely --
        # no graph node, no corpus words, no seed contribution
        if opted_out(text):
            excluded_titles.append(os.path.splitext(os.path.basename(path))[0])
        else:
            kept.append((path, text))

    # and it leaves NO trace: even its title is scrubbed from the notes that are kept, their names and tags
    # included (a private note's filename can itself be sensitive), so nothing of it reaches the seed, the
    # corpus, or an LLM prompt
    scrub = _Scrubber(excluded_titles)
    taken = {nid for nid, _ in names.values()}
    for path, text in kept:
        nid, title = names[path]
        if scrub(nid) != nid or scrub(title) != title:
            title = " ".join(scrub(title).split()) or "Untitled"
            bare = nid = " ".join(scrub(nid).split()).strip("/ ") or "untitled"
            k = 1
            while nid in taken:
                k += 1
                nid = f"{bare} {k}"
            taken.add(nid)
        fm, body = parse_frontmatter(text)
        tags = list(_TAG.findall(body))
        for t in fm.get("tags", []) if isinstance(fm.get("tags"), list) else []:
            tags.append(str(t).lstrip("#"))
        notes[nid] = Note(
            id=nid,
            title=title,
            path=path,
            body=scrub(body.strip()),
            tags=sorted({t for t in tags if not scrub.tag(t)}),
            raw_links=[_norm(x) for x in _WIKILINK.findall(body)],
            todos=[scrub(t.strip()) for t in _TODO.findall(body)],
            images=[a or b for a, b in _IMG.findall(body)],
            mtime=os.path.getmtime(path),
        )

    # resolve links against existing note ids
    out_adj = {nid: [] for nid in notes}
    where = {nid: _norm(os.path.splitext(os.path.relpath(n.path, root))[0]).split(os.sep)
             for nid, n in notes.items()}
    by_stem: dict = {}
    for nid, w in where.items():
        by_stem.setdefault(w[-1], []).append((nid, w))
    link_count = 0
    for nid, note in notes.items():
        seen = set()
        for tgt in note.raw_links:
            tgt = _resolve(tgt, where[nid], by_stem)
            if tgt and tgt != nid and tgt not in seen:
                out_adj[nid].append(tgt)
                note.links.append(tgt)
                seen.add(tgt)
                link_count += 1

    link_count += _file_away(notes, out_adj, root)

    seed = _vault_seed(notes, out_adj)
    return Vault(notes=notes, out_adj=out_adj, seed=seed, link_count=link_count, scrub=scrub)


_INDEX = ("index", "readme", "overview", "moc", "home")


def _names(paths: list, root: str) -> dict:
    """path -> (id, title). The stem, plus parent folders only where two notes collide."""
    parts = {p: os.path.splitext(os.path.relpath(p, root))[0].split(os.sep) for p in paths}
    depth = {p: 1 for p in paths}
    while True:
        at: dict = {}
        for p in paths:
            at.setdefault(_norm("/".join(parts[p][-depth[p]:])), []).append(p)
        clash = [p for same in at.values() if len(same) > 1 for p in same
                 if depth[p] < len(parts[p])]
        if not clash:
            break
        for p in clash:
            depth[p] += 1
    out = {}
    for p in paths:
        stem, own = parts[p][-1], parts[p][-depth[p]:]
        if depth[p] > 1:          # a folder's front page goes by the folder's name
            own = own[:-1] if _is_index(stem) else [own[-2], stem]
        out[p] = (_norm("/".join(parts[p][-depth[p]:])), " ".join(own[-2:]))
    return out


def _is_index(stem: str) -> bool:
    return _norm(stem).strip("_ ") in _INDEX


def _resolve(target: str, home: list, by_stem: dict):
    """The note a wikilink means: by path if it gives one, else the nearest by that name."""
    want = target.strip("\\/ ").split("/")
    fits = [(nid, where) for nid, where in by_stem.get(want[-1], ())
            if where[-len(want):] == want]
    if not fits:
        return None

    def near(where):
        n = 0
        while n < min(len(home), len(where)) - 1 and home[n] == where[n]:
            n += 1
        return n
    return min(fits, key=lambda f: (-near(f[1]), len(f[1]), f[0]))[0]


def _file_away(notes: dict, out_adj: dict, root: str) -> int:
    """Tie each unlinked note to its folder's front page, and that page to the folder above."""
    degree = {nid: len(out) for nid, out in out_adj.items()}
    for out in out_adj.values():
        for t in out:
            degree[t] += 1
    loose = {nid for nid, d in degree.items() if d == 0}
    folders: dict = {}
    for nid, n in notes.items():
        folders.setdefault(os.path.relpath(os.path.dirname(n.path), root), []).append(nid)
    for f in list(folders):                      # folders that hold only folders count too
        while os.path.dirname(f):
            f = os.path.dirname(f)
            folders.setdefault(f, [])
    added = 0
    for f in sorted(folders, key=lambda f: (-f.count(os.sep), f)):
        inside = folders[f]
        if f == "." or not inside:
            continue
        if os.path.dirname(f) and len(inside) < 4:   # too few to be a place of their own
            folders[os.path.dirname(f)] += [nid for nid in inside if nid in loose]
            continue
        page = min(inside, key=lambda nid: (
            not _is_index(os.path.splitext(os.path.basename(notes[nid].path))[0]),
            -degree[nid], nid))
        for nid in sorted(inside):
            if nid in loose and nid != page:
                out_adj[nid].append(page)
                notes[nid].links.append(page)
                added += 1
        if os.path.dirname(f):
            folders[os.path.dirname(f)].append(page)
    return added


def _vault_seed(notes: dict, out_adj: dict) -> str:
    h = hashlib.sha256()
    for nid in sorted(notes):
        n = notes[nid]
        h.update(nid.encode())
        h.update(b"\x00")
        h.update(n.body.encode())
        h.update(b"\x00")
        h.update(",".join(sorted(out_adj[nid])).encode())
        h.update(b"\x01")
    return h.hexdigest()[:16]
