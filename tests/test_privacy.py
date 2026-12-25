"""The #nogame / #private opt-out: a marked note never reaches the world."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from vaultcrawl.bake import bake


def _vault(tmp):
    (tmp / "Open Thought.md").write_text(
        "A public note. Links [[Secret Journal]] and [[Also Hidden]] and [[Friend]].\n"
        "#philosophy\n- [ ] a public todo\n")
    (tmp / "Friend.md").write_text("Also public. [[Open Thought]] #philosophy\n")
    (tmp / "Secret Journal.md").write_text(
        "#private/journal\nReal names live here. Alice Bob Carol.\n")
    (tmp / "Also Hidden.md").write_text(
        "---\ntags: [nogame]\n---\nAn embarrassing draft.\n")


def test_marked_notes_never_reach_the_manifest():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        _vault(tmp)
        out = tmp / "world.json"
        bake(str(tmp), str(out))
        raw = out.read_text()
        m = json.loads(raw)
        assert "secret journal" not in m["graph"]["nodes"]
        assert "also hidden" not in m["graph"]["nodes"]
        assert "open thought" in m["graph"]["nodes"]
        # not the ids only: the marked notes' CONTENT must be absent everywhere
        for leak in ("Alice", "Bob", "Carol", "embarrassing", "Secret Journal"):
            assert leak not in raw, f"{leak!r} leaked into world.json"


def test_short_private_title_does_not_corrupt_other_bodies():
    # a private note with a short/common title must NOT be substring-stripped from
    # every kept body (the "AI" note used to gut "said", "detail", "maintain")
    from vaultcrawl.ingest import load_vault
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / "AI.md").write_text("#private\nsecret note\n")
        (tmp / "Public.md").write_text(
            "I maintain detailed notes and said so. The category matters.\n")
        v = load_vault(str(tmp))
        body = next(n.body for n in v.notes.values() if n.title == "Public")
        assert "maintain" in body and "detailed" in body and "said" in body, body
        assert "category" in body, body


HIDDEN = {
    "inline nogame": "#nogame\n{}",
    "inline nested": "words #private/journal here\n{}",
    "yaml list": "---\ntags: [private]\n---\n{}",
    "yaml list over lines": "---\ntags: [work,\n  private]\n---\n{}",
    "yaml block": "---\naliases: x\ntags:\n- work\n- '#private'\ndate: 2026\n---\n{}",
    "scalar": "---\ntags: private\n---\n{}",
    "scalar nogame": "---\ntags: nogame\n---\n{}",
    "scalar nested": "---\ntags: private/journal\n---\n{}",
    "scalar hash": "---\ntags: #private\n---\n{}",
    "scalar quoted": "---\ntags: \"#private\"\n---\n{}",
    "several by comma": "---\ntags: work, private\n---\n{}",
    "several by space": "---\ntags: work private\n---\n{}",
    "one tag": "---\nTag: Private\n---\n{}",
    "comment": "---\ntags: private # keep out\n---\n{}",
    "bom": "\ufeff---\ntags: private\n---\n{}",
    "crlf": "---\r\ntags: private\r\n---\r\n{}",
    "never closed": "---\ntags: private\n{}",
    "bom inline": "\ufeff#private\n{}",
    "flow": "---\n{{title: x, tags: [private]}}\n---\n{}",
    "json": "---\n{{\"tags\": [\"private\"]}}\n---\n{}",
    "bracket": "Notes (#private), {}",
    "quote mark": ">#nogame\n{}",
}
KEPT = {
    "Near": "---\ntags: [non-private, privateer]\n---\nzqkeptone is about a private garden.",
    "Other Key": "---\ntags: garden\ndescription: a private place\n---\nzqkepttwo stands here.",
    "Link": "See [[#Private]] and [below](#private), and the #private-sector. The zqkeptfour lantern is kept here.",
    "Rule": "---\nBetween two lines, nothing is a tag.\n---\nzqkeptthree has private thoughts.",
}


def test_every_way_of_marking_a_note_keeps_it_out_of_everything():
    """The baked world, and all that the browser game sends to the page, with the notes at hand and without."""
    from web.serve import Session
    with tempfile.TemporaryDirectory() as d:
        tmp, vault = Path(d), Path(d) / "vault"
        vault.mkdir()
        secret = {k: (f"Zqtitle{i:02d}x", f"zqbody{i:02d}x") for i, k in enumerate(HIDDEN)}
        for k, (title, words) in secret.items():
            (vault / f"{title}.md").write_bytes(HIDDEN[k].format(f"{words} is here. {words}!\n- [ ] {words}\n").encode())
        for name, text in KEPT.items():
            (vault / f"{name}.md").write_text(text)
        for i, (title, _) in enumerate(secret.values()):
            (vault / f"Open {i}.md").write_text(
                f"An open lantern hums. [[Open {i // 2}]] [[{title}]] [[sub/{title}|a name]] ![[{title}.png]] {title}.\n- [ ] ask {title}\n")
        bake(str(vault), str(tmp / "world.json"))
        said = {"world.json": (tmp / "world.json").read_text()}
        for word in ("zqkeptone", "zqkepttwo", "zqkeptthree", "zqkeptfour", "lantern"):
            assert word in said["world.json"].lower(), f"{word} should have been kept"
        for notes in (str(vault), None):
            s = Session(str(tmp / "world.json"), notes, "exploiter", False)
            sent = [s.reply({"hello": 1})]
            for land in s.game.lands:
                s.game._go("land:" + land)
                sent += [s.realm(), s.state(), s.game.messages]
            said[f"browser, vault {bool(notes)}"] = json.dumps([sent, s.raw])
        assert "An open lantern hums" in said["browser, vault True"]
        for where, text in said.items():
            for how, words in secret.items():
                for w in words:
                    assert w.lower() not in text.lower(), f"{how}: {w} leaked into {where}"


def test_a_hidden_title_is_taken_out_whatever_it_looks_like():
    from vaultcrawl.ingest import load_vault
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        for title in ("Who am I?", "(draft)", "Jo"):
            (tmp / f"{title}.md").write_text("---\ntags: private\n---\nx\n")
        (tmp / "Open.md").write_text("Ask Who am I? and (draft), then [[Jo|my friend]] and [[Jo Index]]. Join in.\n- [ ] read Who am I?\n")
        note = load_vault(str(tmp)).notes["open"]
        for text in (note.body, *note.todos):
            assert "Who am I" not in text and "draft" not in text and "friend" not in text, text
        assert "[[Jo Index]]. Join in." in note.body


SAID = {                                           # a hidden title, and the ways a kept note may say it
    "Zq Secret": ("_Zq Secret_", "__Zq Secret__", "Zq  Secret", "Zq\u00a0Secret", "Zq\nSecret", "zq-secret", "[here](Zq%20Secret.md)",
                  "[Zq Secret](notes/Zq%20Secret.md#top)", "#ZqSecret", "(#ZqSecret)", "#food,#ZqSecret", "**Zq** Secret", "[[Zq]] Secret", "#people/zq-secret", "[[Zq Secret.md|zq secret]]"),
    "\u79d8\u5bc6\u8a08\u753b": ("\u4eca\u65e5\u306f\u79d8\u5bc6\u8a08\u753b\u306e\u8a71", "#\u79d8\u5bc6\u8a08\u753b"),
    "Caf\u00e9 Zq": ("Cafe\u0301 Zq", "[[Cafe\u0301 Zq|a place]]"),
    "Ann's Zq": ("Ann\u2019s Zq",),
}


def test_a_hidden_title_is_taken_out_however_it_is_typed_and_wherever():
    from vaultcrawl.ingest import _squash, load_vault
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        for i, (title, ways) in enumerate(SAID.items()):
            (tmp / f"{title}.md").write_text("#private\nx\n", encoding="utf-8")
            (tmp / f"Lunch with {title} {i}.md").write_text(
                f"---\ntags: [{title.replace(' ', '-')}, food]\n---\nKept.\n" + "\n".join(f"One {w} two.\n- [ ] ask {w}" for w in ways), encoding="utf-8")
        v = load_vault(str(tmp))
        assert len(v.notes) == len(SAID)
        for nid, n in v.notes.items():
            assert "lunch with" in nid and "Kept." in n.body and "food" in n.tags
            for text in (nid, n.title, n.body, *n.tags, *n.todos):
                for title in SAID:
                    assert _squash(title) not in _squash(text), (title, text)


def test_odd_notes_do_not_stall_the_scrub():
    import time
    from vaultcrawl.ingest import _Scrubber, opted_out
    scrub, t = _Scrubber({f"Name {i}" for i in range(50)} | {"Jo"}), time.time()
    for text in ("[[a/" * 16000, "[[Jo|" * 16000, "[x](" * 16000, "- " * 30000, "---\n" + "tags: a\n" * 8000):
        scrub(text), opted_out(text)
    assert time.time() - t < 20


if __name__ == "__main__":
    test_marked_notes_never_reach_the_manifest()
    print("ok test_marked_notes_never_reach_the_manifest")
    test_short_private_title_does_not_corrupt_other_bodies()
    print("ok test_short_private_title_does_not_corrupt_other_bodies")
    test_every_way_of_marking_a_note_keeps_it_out_of_everything()
    print("ok test_every_way_of_marking_a_note_keeps_it_out_of_everything")
    test_a_hidden_title_is_taken_out_whatever_it_looks_like()
    print("ok test_a_hidden_title_is_taken_out_whatever_it_looks_like")
    test_a_hidden_title_is_taken_out_however_it_is_typed_and_wherever()
    print("ok test_a_hidden_title_is_taken_out_however_it_is_typed_and_wherever")
