"""How a real vault is filed: same-named notes, path links, folders, and the bin."""
from __future__ import annotations

import base64
import json
import zlib

from vaultcrawl.analyze import analyze
from vaultcrawl.ingest import load_vault
from web.about import about, blueprint
from web.serve import prose


def _vault(tmp_path, files: dict):
    for name, body in files.items():
        p = tmp_path / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return load_vault(str(tmp_path))


def test_deleted_notes_stay_deleted(tmp_path):
    v = _vault(tmp_path, {"A.md": "kept", ".trash/B.md": "binned", ".obsidian/C.md": "not yours"})
    assert set(v.notes) == {"a"}


def test_notes_that_share_a_name_all_survive_and_links_find_the_right_one(tmp_path):
    v = _vault(tmp_path, {
        "Trains/_Index.md": "the layout", "Trains/Points.md": "[[_Index]]",
        "Code/_Index.md": "the apps", "Code/App.md": "see [[Trains/_Index\\|trains]] and [[_Index]]"})
    assert set(v.notes) == {"trains/_index", "code/_index", "points", "app"}
    assert v.notes["trains/_index"].title == "Trains"
    assert v.out_adj["points"] == ["trains/_index"]
    assert v.out_adj["app"] == ["trains/_index", "code/_index"]


def test_a_folder_holds_its_unlinked_notes_together(tmp_path):
    v = _vault(tmp_path, {**{f"Games/{n}.md": n for n in ("Ash", "Bolt", "Cairn", "Dune")},
                          "Games/Old/Elk.md": "too few here to be a place",
                          "Alone/Only.md": "by itself", "Loose.md": "at the top"})
    an = analyze(v)
    assert an.orphans == ["loose", "only"]
    assert len(an.communities) == 1 and len(an.communities[0]) == 5


def test_links_you_wrote_are_left_alone(tmp_path):
    v = _vault(tmp_path, {"F/A.md": "[[B]]", "F/B.md": "", "F/C.md": "[[B]]"})
    assert v.link_count == 2 and v.out_adj["b"] == []


def test_a_note_is_known_by_what_it_is_called_then_where_it_is_kept():
    assert about("Old Semaphore", ["Toy Trains", "Things"]) == "signal"
    assert about("Daily Soup Recipe", ["Winter"]) == "stove"
    assert about("Decision Log", ["Story"], text="a planet, a world, its geography") == "scales"
    assert about("Brush-Reference", ["Figurines", "References"]) == "paints"
    assert about("Untitled") is None
    assert about("Zebra", ["Tabletop", "Fun"]) in ("wartable", "mech")


def test_a_blueprint_reads_as_what_it_builds():
    book = {"blueprint_book": {"label": "Yard", "blueprints": [
        {"blueprint": {"label": "Belt", "entities": [{"name": "transport-belt"}] * 3}}]}}
    code = "0" + base64.b64encode(zlib.compress(json.dumps(book).encode())).decode()
    assert blueprint(f"text\n{code}\n") == "Yard, Belt. To build this: 3 transport belt."
    assert blueprint("0e" + "A" * 80) is None and blueprint("no code here") is None
    for odd in ("[[a" * 9000, "[[" * 14000, "[x](" * 7000):
        prose(odd)                                 # a second or so at worst, never minutes
    assert prose(f"Mine. {code} See https://example.com now.") == "Mine. See now."


def test_any_script_is_read_and_machine_text_is_not():
    from web.serve import prose
    assert prose("El a\u00f1o pasado com\u00ed pi\u00f1\u00f3n \U0001f332.") == "El a\u00f1o pasado com\u00ed pi\u00f1\u00f3n ."
    assert prose("n\u0303u\u200bn\u0303u") == "\u00f1u\u00f1u"
    told = "\u6628\u65e5\u306f\u68ee\u3092\u6b69\u3044\u305f\u3002" * 9
    assert len(told) > 60 and prose(told) == told
    assert prose("see " + "aGk9" * 20 + " here") == "see here"
