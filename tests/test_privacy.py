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
                  "[Zq Secret](notes/Zq%20Secret.md#top)", "#ZqSecret", "(#ZqSecret)", "#food,#ZqSecret", "**Zq** Secret", "[[Zq]] Secret", "#people/zq-secret", "[[Zq Secret.md|zq secret]]",
                  "ZqSecret", "#lunchWithZqSecret", "MeetZqSecretNotes", "@zqsecret", "zq.secret@example.org", "zq.secret", "Zq\u200b Secret", "Z\u00adq Secret",
                  "Zq Secret\u200bRose", "Zq&nbsp;Secret", "<b>Zq</b> Secret", "Zq\\_Secret", "\uff3a\uff51 Secret",
                  "obsidian://open?vault=v&file=People%2FZq%20Secret", '[so](Zq%20Secret.md "Zq Secret")'),
    "\u79d8\u5bc6\u8a08\u753b": ("\u4eca\u65e5\u306f\u79d8\u5bc6\u8a08\u753b\u306e\u8a71", "#\u79d8\u5bc6\u8a08\u753b"),
    "Caf\u00e9 Zq": ("Cafe\u0301 Zq", "[[Cafe\u0301 Zq|a place]]"),
    "Ann's Zq": ("Ann\u2019s Zq",),
    "Ren\u00e9e Zqar": ("Renee Zqar", "RENEE ZQAR"),       # accents get dropped from full names
    "Dr. Zq & Co": ("Dr Zq &amp; Co",),
    "\u7530\u4e2d \u592a\u90ce": ("\u7530\u4e2d\u592a\u90ce\u3055\u3093", "\u7530\u4e2d\u3000\u592a\u90ce"),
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


ALSO = ("aliases: [Zed Marrow, zm]", "aliases:\n  - Zed Marrow\n  - 'Other, Zq'", "aliases: Zed Marrow", "Alias: 'Zed Marrow'", 'title: "Zed Marrow"',
        "aliases: [\n  Zed Marrow,\n]", "title: Zed\n  Marrow", "title: >-\n  Zed Marrow", "aliases: ['Zed Marrow'] # so called",
        '"title": "Zed Marrow"', "title:\n  Zed Marrow", "aliases: # so called\n\n  - Zed Marrow", "aliases:\n  # so called\n  - Zed Marrow",
        "aliases: [\"Foo [old] Bar\", Zed Marrow]", 'aliases: ["[[Zed Marrow]]"]', 'title: "Zed\\u0020Marrow"', "aliases: [[Zed Marrow]]",
        "aliases:\n  - Zed\n    Marrow\n  - x", "aliases:\n  - >-\n    Zed Marrow", 'aliases: [Zq 6", Zed Marrow]', "aliases: [\n  Zq,\n\n  # old]\n  Zed Marrow\n]",
        'aliases: ["[[Zed Marrow|Z]]"]', "aliases: [" + "Zq1's lamp, " * 45 + "Zed Marrow]")


def test_the_other_names_a_hidden_note_goes_by_are_taken_out_too():
    from vaultcrawl.ingest import _also_called, load_vault
    for also in ALSO:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "Zq Secret.md").write_text(f"---\n{also}\ntags: private\ndescription: a lamp\n---\nx\n")
            (Path(d) / "LunchZedMarrow.md").write_text("The lamp is private. Met Zed Marrow and #ZedMarrow. [[Zed Marrow|so]] [[Zq Secret|Zed Marrow]].\n- [ ] ask Zed Marrow\n")
            (nid, n), = load_vault(d).notes.items()
            for text in (nid, n.title, n.body, *n.tags, *n.todos):
                assert "marrow" not in text.lower(), (also, text)
            assert "The lamp is private. Met  and" in n.body and nid == "lunch", (also, n.body)
    assert _also_called("---\naliases:\ntags: private\ntitle:\n---\n") == _also_called('---\n{"aliases": [], "tags": ["private"]}\n---\n') == set()
    assert _also_called('---\n{"aliases": ["Zed Marrow"], "tags": ["private"]}\n---\n') == {"Zed Marrow"}
    assert _also_called('---\n{\n  "title": "Zed, Marrow", "aliases": ["Zq"]\n}\n---\n') == {"Zed, Marrow", "Zq"}
    assert _also_called('---\n{\n"aliases": [\n"Zed Marrow"\n]\n}\n---\n') == _also_called("---\n  title: Zed Marrow\n  tags: private\n---\n") == {"Zed Marrow"}
    assert _also_called('---\ntitle: "Zed \\ud83d Marrow"\n---\n') == {"Zed Marrow"}
    assert _also_called('---\n{"tags": ["private"],\n  "title":\n    "Zed, Marrow"\n}\n---\n') == {"Zed, Marrow"}
    for line, names in {"title: # fill in later": set(), "book:\n  title: Home": set(), "about: |\n  title: Home": set(), "aliases: [": set(),
                        'title: "Work #3"': {"Work #3"}, "aliases: ['Team #2', \"Marrow, Zed\"]": {"Team #2", "Marrow, Zed"}, "aliases:\n- Marrow, Zed": {"Marrow, Zed"},
                        "title: 'Zed''s, Marrow'": {"Zed's, Marrow"}, "aliases: ['Zed''s, Marrow', Zq]": {"Zed's, Marrow", "Zq"},
                        "title: [Book] Zq Quill": {"[Book] Zq Quill"}, 'title: "Dune" by Zq # old': {'"Dune" by Zq'}, "title: [it's " + "it's " * 900: {("[it's " + "it's " * 900).strip()}, "aliases: O'Zed, Zq": {"O'Zed", "Zq"}, "aliases: [O'Zed, Zq]": {"O'Zed", "Zq"}}.items():
        assert _also_called(f"---\n{line}\ntags: private\n---\nx\n") == names, line


def test_a_name_goes_whatever_stands_next_to_it_and_whichever_others_are_hidden():
    from vaultcrawl.ingest import _Scrubber
    for titles, text, left in (({"Zqa Falcon"}, "Zqa Falcon\u2122 and Zqa Falcon\u2120", "\u2122 and \u2120"), ({"Meals&notes"}, "my Meals&notes.", "my ."),
                               ({"C%20Quux"}, "my C%20Quux.", "my ."), ({"Project Falcon", "ProjectFalcon Budget Cuts"}, "ProjectFalcon Budget Cuts.", "."),
                               ({"Zara Falcon", "Zara Falcon Q3"}, "Zara Falcon Q3.", "."), ({"Ren\u00e9e's", "Renee"}, "Renee's.", "'s."),
                               ({"\u0130stanbul"}, "in istanbul.", "in ."), ({"J (b)"}, "a [friend](J%20(b).md).", "a ."), ({"Falcon 2025"}, "Falcon2025.", "."),
                               ({"\u0645\u062d\u0645\u062f"}, "\u0645\u062d\u0645\u062f\u064b", "\u064b"),
                               ({"Zqa \u2764"}, "Zqa \u2764\ufe0f.", "\ufe0f."), ({"Zara", "Zara Falcon"}, "[met Zara](a.md) Falcon", "[met ](a.md) Falcon"),
                               ({"\u0130zmir"}, "in i\u0307zmir.", "in ."), ({"Zorblax"}, "Zorblax\u20a8", "\u20a8")):
        assert _Scrubber(titles)(text) == left, (titles, text)


UNRELATED = {                                      # a hidden title, and text that only happens to look like it
    "Art": "The party started smartly.",
    "The Rapist": "The therapist spoke.",
    "No Where": "It is nowhere to be seen, NOWHERE.",
    "Milk Eggs": "- Milk\n- Eggs\n\n1. Milk\n2. Eggs",
    "Red Door": "It was red.\n\nDoor two was open. It was red. Door two too, red, door | red | door.",
    "Zq Quill": "See [[Zq Quillfeather]] and ZqQuillfeather.",
    "R\u00e9sum\u00e9": "They resume the walk.",
    "\u0e01\u0e32": "\u0e01\u0e35",
    "Issue #3": "See [[Issue]] and [[#Plan]] and [top](#top) and [site](https://example.org/).",
    "C#": "See [[C]].",
    "Input/Output": "See [[Output]].",
    "\uc774\ud558\ub298": "\ub192\uc774 \ud558\ub298\uc744 \ub09c\ub2e4",
    "Qu\u00e9 es": "que es",
    "\u0930\u093e\u092e": "\u0930\u093e\u092e\u093e\u092f\u0923",
    "It Red Door": "[paint it red](other.md) door",
    "Core": "@angular/core2 and @angular/kernel",
    "Gross": "gro\u00df",
    "Get A": "getABTest",
    "20-21": "In 2021.",
    "102": "10\u00b2",
}


def test_text_that_only_looks_like_a_hidden_title_is_left_alone():
    from vaultcrawl.ingest import _Scrubber
    for title, text in UNRELATED.items():
        assert _Scrubber({title})(text) == text, title
    every = _Scrubber(set(UNRELATED) - {"Art"})
    for name in ("Cafe\u0301 lamp", "a\u200bb"):       # nothing to take out: not a byte is touched
        assert every(name) == name


def test_what_a_blueprint_is_called_is_scrubbed_once_it_can_be_read():
    import base64
    import zlib
    from web.serve import Session
    code = "0" + base64.b64encode(zlib.compress(json.dumps({"blueprint": {"label": "Zq Secret yard", "entities": [{"name": "belt"}]}}).encode())).decode()
    with tempfile.TemporaryDirectory() as d:
        vault = Path(d) / "vault"
        vault.mkdir()
        (vault / "Zq Secret.md").write_text("#private\n")
        (vault / "Open.md").write_text(f"{code}\n")
        (vault / "Split.md").write_text("A lamp for [Zq](a.md) Secret and Zq [[Open|Secret]] hums here.\n")
        bake(str(vault), str(Path(d) / "world.json"))
        assert "hums" in (world := (Path(d) / "world.json").read_text()) and "Zq Secret" not in world      # nor once the markup in it is gone
        said = Session(str(Path(d) / "world.json"), str(vault), "exploiter", False).text("open")
        assert "yard" in said and "Secret" not in said, said


def test_odd_notes_do_not_stall_the_scrub():
    import time
    from vaultcrawl.ingest import _Scrubber, opted_out
    scrub, t = _Scrubber({f"Name {i}" for i in range(50)} | {"Jo"}), time.time()
    for text in ("[[a/" * 16000, "[[Jo|" * 16000, "[x](" * 16000, "- " * 30000, "Name 1 " * 9000, "Name" + " " * 60000, "a@" * 30000, "a.b" * 30000, "---\n" + "tags: a\n" * 8000):
        scrub(text), opted_out(text)
    assert time.time() - t < 20


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("ok", name)
