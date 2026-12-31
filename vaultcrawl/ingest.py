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
import json
import os
import re
import textwrap
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from urllib.parse import quote, unquote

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


# The names a marked note goes by besides its file's: what Obsidian calls its aliases, and its title. Only keys of the
# note itself, not of something listed in it: a word taken for a name by mistake is cut from every other note.
_ALSO = r"""(["']?)(alias(?:es)?|title)\1[ \t]*:"""
_QUOTED = r"""(?:"(?:\\.|[^"\\])*"|'(?:''|[^'])*')(?=\s*(?:#|\Z))"""


def _value(text: str) -> str:
    """A name as YAML means it: without its quotes, or without the comment after it."""
    text = re.sub(r"\A[|>][+-]?(?=\s|\Z)", "", text.strip()).strip()
    quoted = re.match(_QUOTED, text, re.S)
    if not quoted:
        text = re.split(r"(?:^|\s)#", text)[0]
    elif text[0] == "'":
        text = quoted[0][1:-1].replace("''", "'")
    else:
        try:
            text = json.loads(quoted[0], strict=False)
        except ValueError:
            text = quoted[0][1:-1]
    text = " ".join(text.encode("utf-8", "ignore").decode().split())        # an escape can spell half a character
    link = re.fullmatch(r"\[{1,2}([^\[\]]*)\]{1,2}", text)
    return link[1].split("|")[0].strip() if link else text


def _items(text: str, ends: str, flow=False):
    """What stands between commas up to one of `ends`, and the rest. Nothing if it never ends."""
    items, item, mark, deep, skip, note = [], "", "", 0, False, False
    for i, c in enumerate(text):
        note = c != "\n" if note else c == "#" and not mark and text[i - 1:i].isspace()
        if note:
            continue
        if mark:
            mark, skip = "" if c == mark and not skip else mark, c == "\\" and mark == '"' and not skip
        elif c in "\"'" and (not item.strip() or c == "'" and item[-1] == c and item.lstrip()[0] == c):
            mark = c
        elif c in ends and not deep:
            return [*items, item], text[i + 1:]
        elif c == "\n" and not flow and text[i + 1:i + 2] not in (" ", "\t", "]", "\n"):
            break
        elif c == "," and not deep:
            items.append(item)
            item = ""
            continue
        else:
            deep += (c == "[") - (c == "]")
        item += c
    return [], text


def _also_called(text: str) -> set:
    head = _HEAD.match(text)
    if not head:
        return set()
    head, found = textwrap.dedent(head[1]), []
    flow = head.lstrip().startswith("{")
    for m in re.finditer(r"[{,]\s*" + _ALSO if flow else "^" + _ALSO, head, re.I | re.M):
        rest = re.sub(r"\A[ \t]*(?:#[^\n]*)?", "", head[m.end():m.end() + 9999])
        row, after = _items(rest.lstrip()[1:], "]", flow) if rest.lstrip().startswith("[") else ([], "")
        if row and (flow or not after.split("\n")[0].split("#")[0].strip()):       # "[Book] A name" is not a list
            found += row
        elif flow:
            found += _items(rest.lstrip() + "}", ",}\n")[0]
        else:
            lines = [rest.split("\n")[0]]
            for line in rest.split("\n")[1:]:
                if line.strip() and line[0] not in " \t" and not re.match(r"-(?:[ \t]|$)|#", line):
                    break
                lines += [line] if line.strip() and line.strip()[0] != "#" else []
            whole = " ".join(lines)
            rows = [r for r in re.split(r"\n\s*-\s", "\n".join(lines))][1:] if not lines[0].strip() else []
            found += rows or ([whole] if m[2].lower() == "title" or re.match(r"\s*[\"']", whole) else _items(whole + "\n]", "\n")[0])
    return {n for n in map(_value, found) if n and n.lower() not in ("null", "none", "true", "false", "~", "untitled")}


# Scripts written without spaces between words: there, a title may stand right against its neighbours.
_JOINED = ("\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3005-\u30ff\u3400-\u9fff\uac00-\ud7af\uf900-\ufaff\uff66-\uff9f"
           "\U00020000-\U0003ffff")
_LETTER = rf"[^\W_{_JOINED}]"
_SPLIT = r"[\s_\-]+"
# What may stand between two words of one title: spaces, dashes, markup, a wrapped line. Not the end of a paragraph
# or of an item in a list: what follows that is another thing said, and only next to it by chance.
_GAP = (r"(?:(?!\n[ \t>]*(?:\n|[-*+#|][ \t]|\d+[.)][ \t]))[\s_\-*`~=\[\]\\>\u00ad\u200b\u2060\ufeff]|%20|&nbsp;|&\#160;|</?[a-z][^<>\n]{0,100}>"
        r"|\.(?=\S))+")
_UNSEEN = "\u00ad\u200b\u2060\ufeff"                             # characters nobody sees, between words or inside one
_ALIKE = {"\u2018": "'", "\u2019": "'", "\u02bc": "'", "\u201c": '"', "\u201d": '"', "\u0130": "i", "\u0131": "i", **dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2015", "-")}


@lru_cache(8192)
def _plain(c: str, accents: bool) -> str:
    """A character without its case or its width, and without its accents if they do not matter."""
    c = _ALIKE.get(c, c)
    if unicodedata.category(c)[0] == "S" or unicodedata.category(c) == "No" or accents and unicodedata.combining(c):                      # not the letters in a trade mark, nor a power of two
        return c
    if accents:
        return c.lower() if c in "\u00df\u1e9e" else unicodedata.normalize("NFKC", c).casefold()
    return "".join(x for x in unicodedata.normalize("NFKD", c.casefold()) if not unicodedata.combining(x))


def _fold(text: str, accents=True, unseen=True):
    """The text in plain characters, and where each of them stands in it (None: right where it is)."""
    if text.isascii():
        return text.lower(), None
    parts = [_plain(c, accents) if (unseen or c not in _UNSEEN) and before + c != "i\u0307" else "" for before, c in zip(" " + text, text)]
    at = None if all(len(p) == 1 for p in parts) else [i for i, p in enumerate(parts) for _ in p] + [len(text)]
    return "".join(parts), at


def _squash(text: str) -> str:
    flat = unicodedata.normalize("NFKC", text).lower().replace("\u00df", "sz").casefold()     # gross is not gro\u00df
    return "".join(c for c in flat if c.isalnum() or unicodedata.category(c)[0] == "M")


def _key(name: str) -> str:
    return re.sub(_SPLIT, " ", unicodedata.normalize("NFC", name).casefold()).strip()


def _targets(link: str) -> set:
    """The names a link may mean, however it is written."""
    whole = re.split(r"/|file=", unquote(re.split(r"\\?\|", link)[0]))[-1]       # "C#" can be a note, or a heading in C
    return {_key(re.sub(r"\.(?:md|markdown)$", "", x.strip(), flags=re.I)) for x in (whole, re.split(r"[#^]", whole)[0], re.split(r"[#^]", unquote(link))[0].split("/")[-1])}


def _words(title: str) -> list:
    return [w for w in re.split(r"[\s_\-\u2010-\u2015]+", title) if w]


def _shape(title: str, accents=True) -> str:
    """A pattern, for folded text, for a title however it is typed."""
    typed = _words(title)

    def letters(word):
        out = ""
        for a, b in zip(word, word[1:] + " "):
            out += re.escape(a) if a.isalnum() else "&(?:amp;)?" if a == "&" else r"\.?" if a == "." and len(typed) > 1 else r"\\?" + re.escape(a)
            out += " ?" if len(word) > 3 and re.match("[\u3400-\u9fff]{2}", a + b) else ""       # a full name in Chinese characters may have a space in it
        return out

    def word(w):
        coded = {quote(unicodedata.normalize(f, w)).lower() for f in ("NFC", "NFD")} - {w.lower()}
        return "(?:%s)" % "|".join([letters(_fold(w, accents)[0]), *map(re.escape, sorted(coded))]) if coded else letters(_fold(w, accents)[0])
    out = word(typed[0])
    for a, b in zip(typed, typed[1:]):
        out += (f"(?:{_GAP})?" if re.match(f"[{_JOINED}]{{2}}", a[-1] + b[0]) and len(_squash(title)) > 3 else _GAP) + word(b)
    return out


def _camel(title: str) -> str:
    """RunTogether, or insideLongerWordsToo: only its capitals tell it from a word that happens to have the same letters."""
    typed = _words(title)
    if len(typed) < 2 or "".join(typed).isdigit() or any(len(w) < 2 or w[0].upper() == w[0].lower() and not w.isdigit() for w in typed):
        return ""
    first, *rest = ("(?:%s|%s)" % (re.escape(w[0].upper() + w[1:]), re.escape(w[0].upper() + w[1:].lower())) for w in typed)
    return f"(?:{first}|(?<![^\\W_]){re.escape(typed[0].lower())})" + "".join(rest)


class _Scrubber:
    """Takes every mention of these titles out of a text: whole links to them, tags named after them, the words."""

    def __init__(self, titles):
        titles = {t for t in (unicodedata.normalize("NFC", t.translate(dict.fromkeys(map(ord, _UNSEEN)))) for t in titles) if _words(t)}
        self.targets = {_key(t) for t in titles} - {""}
        # Very short titles are only taken out of links: as words they are too ambiguous to redact safely.
        long = [t for t in sorted(titles, key=lambda t: (-len(t), t)) if len(_squash(t)) >= (2 if re.search(f"[{_JOINED}]", t) else 3)]
        self.names = {_squash(t) for t in long}
        # Anchored to whole words: a bare substring scrub silently corrupts every kept body when a private
        # note has a common title (one called "AI" would strip "ai" out of "said", "detail", "maintain").
        whole = lambda ts, accents: ts and re.compile(rf"(?:(?<!{_LETTER})|(?<=%[0-9a-f]{{2}}))(?:{'|'.join(_shape(t, accents) for t in ts)})(?!{_LETTER})")
        # Accents tell one word from another (resume, r\u00e9sum\u00e9), but hardly ever one full name from another.
        full = [t for t in long if (f := _fold(t, False)[0]).isascii() and len(_squash(f)) > 7 and len(_words(f)) > 1 and all(len(w) > 2 for w in _words(f))]
        self.said, self.bare, self.accented = whole(long, True), whole(full, False), not all(t.isascii() for t in full)
        self.runs = {"".join(_words(t)).lower(): re.compile(_camel(t)) for t in long if _camel(t)}

    def tag(self, tag: str) -> bool:
        """Whether a tag gives a title away."""
        return any(_squash(part) in self.names or self._said(part) != part for part in unicodedata.normalize("NFC", tag).split("/"))

    def _said(self, text: str) -> str:
        """The text without the titles that are said in it as words."""
        def goes_on(last, after):                               # a vowel sign of an Indian script is still the same word
            return "\u0900" <= last <= "\u0dff" and "\u0900" <= after <= "\u0dff" and unicodedata.category(after)[0] == "M" and not unicodedata.combining(after)

        def run(m):
            before, after = m.string[m.start() - 1:m.start()], m.string[m.end():m.end() + 1]
            return m[0] if before.isupper() or after.islower() or m[0][-1].isdigit() and after.isdigit() else ""
        for unseen in (True, False) if any(c in text for c in _UNSEEN) else (True,):
            for rx, accents in (self.said, True), (self.bare, False):
                if not rx or not accents and not self.accented and text.isascii():
                    continue
                folded, at = _fold(text, accents, unseen)
                kept, end = [], 0
                for m in rx.finditer(folded):
                    a, b = m.span() if at is None else (at[m.start()], at[m.end()])
                    if not goes_on(text[b - 1], text[b:b + 1]):
                        kept.append(text[end:a])
                        end = b
                text = "".join(kept) + text[end:]
        low = text.lower()
        for name, rx in self.runs.items():
            if name in low:
                text = rx.sub(run, text)
        return text

    def __call__(self, text: str) -> str:
        if not self.targets:
            return text
        was = said = unicodedata.normalize("NFC", text)
        link = lambda m: m[0] if self.targets.isdisjoint(_targets(m[1])) else ""
        said = re.sub(r"!?\[\[([^\[\]\n]{1,2000})\]\]", link, said)
        said = re.sub(r"""!?\[[^\[\]\n]{0,300}\]\([ \t]*<?((?:[^()<>\n]|\([^()<>\n]{0,100}\)){1,600}?)>?(?:[ \t]+(?:"[^"\n]{0,300}"|'[^'\n]{0,300}'))?[ \t]*\)""", link, said)
        if self.names:
            said = re.sub(r"(?<![\w.+-])([\w.+-]+)@[\w-]+(?:\.[\w-]+)*", lambda m: "" if _squash(m[1]) in self.names else m[0], said)
            said = re.sub(r"(?<![\w&])@([\w-]+)(?![\w/-])", lambda m: "" if _squash(m[1]) in self.names else m[0], said)
            said = re.sub(r"(?<![\w&])#([\w/-]+)", lambda m: "" if self.tag(m[1]) else m[0], said)
            said = self._said(said)
        return text if said == was else said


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
        try:
            with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
                text = fh.read()
        except OSError as e:       # never left out in silence: nobody could say whether it asked to be kept private
            raise OSError(e.errno, "This note could not be read. If your notes are in iCloud or another cloud folder, download the folder first", path) from e
        # privacy opt-out: the note stays out of the world entirely --
        # no graph node, no corpus words, no seed contribution
        if opted_out(text):
            excluded_titles += [os.path.splitext(os.path.basename(path))[0], *_also_called(text)]
        else:
            kept.append((path, text))

    # and it leaves NO trace: even its title is scrubbed from the notes that are kept, their names and tags
    # included (a private note's filename can itself be sensitive), so nothing of it reaches the seed, the
    # corpus, or an LLM prompt
    scrub = _Scrubber(excluded_titles)
    taken = {nid for nid, _ in names.values()}
    for path, text in kept:
        nid, title = names[path]
        own = _own(path, nid, root)                # as it is written on disk: capitals can tell two names apart
        if scrub(own) != own or scrub(title) != title:
            title = " ".join(scrub(title).split()) or "Untitled"
            bare = nid = _norm(" ".join(scrub(own).split())).strip("/ ") or "untitled"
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


_FENCE = re.compile(r"^ {0,3}(```+|~~~+).*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)", re.S | re.M)
_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+[^\s#].*$|^(?![ \t]*(?:[-*+>|#]|\d+[.)])[ \t])[ \t]*\S.*\n {0,3}(=+|-{2,})[ \t]*$", re.M)


def parts_of(body: str) -> dict:
    """How a note is divided, in numbers only: its headings (not the one that is its title), the headings under those,
    the blocks of text with an empty line between them, and its length. No word of it is kept."""
    body = _FENCE.sub(lambda m: "x" * len(m[0].strip()), body)          # what stands in code is no heading, however it looks
    heads = [(m.start(), len(m[1]) if m[1] else 1 + (m[2][0] == "-")) for m in _HEADING.finditer(body)]
    if heads and not body[:heads[0][0]].strip() and all(n > heads[0][1] for _, n in heads[1:]):
        heads.pop(0)
    top = min((n for _, n in heads), default=0)
    text = _HEADING.sub("\n\n", body)
    return {"headings": sum(n == top for _, n in heads), "nested": sum(n > top for _, n in heads),
            "blocks": sum(bool(b.strip()) for b in re.split(r"\n[ \t]*\n", text)), "length": len("".join(body.split()))}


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


def _own(path: str, nid: str, root: str) -> str:
    """A note's id, before it was lowercased."""
    return "/".join(os.path.splitext(os.path.relpath(path, root))[0].split(os.sep)[-1 - nid.count("/"):])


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
