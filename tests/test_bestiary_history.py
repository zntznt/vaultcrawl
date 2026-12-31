"""More creature types (read from note nature) + more things telling note histories."""
from __future__ import annotations

from vaultcrawl.analyze import analyze
from vaultcrawl.ingest import load_vault
from vaultcrawl.mapping import _archetype_for, _FAMILY, build_blueprint, build_graph_block
from runtime.notehistory import facts, one_fact
from runtime.game import Game, load_manifest


def test_archetype_reads_from_role():
    # each role maps to a distinct family; a hub note is never a feral orphan-beast
    hub = _archetype_for("hub", 0.9, 15, "n1")
    orphan = _archetype_for("orphan", 0.9, 0, "n2")
    assert hub in _FAMILY["hub"]
    assert orphan in _FAMILY["orphan"]
    assert hub != orphan


def test_archetype_varies_within_a_family():
    # a flat vault (all fresh) must still spread across a family via degree + hash
    kinds = {_archetype_for("cluster", 1.0, d, f"note{d}") for d in range(6)}
    assert len(kinds) >= 2, "same-role notes should not all become one creature"


def test_note_history_is_read_from_graph_facts():
    hub = {"degree": 20, "activity": 0.9, "role": "hub", "bridge": True,
           "tags": ["a", "b"], "neighbors": ["x", "y", "z", "w"]}
    fs = facts(hub, "Big Note")
    joined = " ".join(fs)
    assert "keystone" in joined and "20 roads" in joined
    assert "bridge" in joined
    lonely = {"degree": 0, "activity": 0.05}
    assert "orphan" in " ".join(facts(lonely, "Lost"))
    assert "first age" in " ".join(facts(lonely, "Lost"))


def test_examine_tells_a_creatures_note_history():
    g = Game(load_manifest("examples/world.json"), sandbox=True)
    foe = next((a for a in g.actors if a.allegiance == "monster"
                and getattr(a, "source", "")), None)
    if foe is None:
        return
    g.player.x, g.player.y = foe.x - 1, foe.y
    before = len(g.messages)
    g.examine()
    said = " ".join(g.messages[before:])
    assert "Of its origin:" in said, "the nearest creature recounts its note's history"


if __name__ == "__main__":
    for fn in (test_archetype_reads_from_role, test_archetype_varies_within_a_family,
               test_note_history_is_read_from_graph_facts,
               test_examine_tells_a_creatures_note_history):
        fn()
        print(f"ok {fn.__name__}")


def test_a_well_linked_vault_still_has_solitary_creatures(tmp_path):
    """Nearly every note of a woven vault spans two clusters. The least linked quarter is still solitary; in a small vault nothing changes."""
    n = 40
    for i in range(n):
        to = {(i * 7 + 1) % n, (i * 11 + 3) % n, (i + 1) % n} if i % 5 else {(i + 1) % n}
        (tmp_path / f"n{i}.md").write_text("# n%d\n\n%s\n" % (i, " ".join(f"[[n{t}]]" for t in sorted(to - {i}))), encoding="utf-8")
    vault = load_vault(str(tmp_path))
    m = build_blueprint(vault, analyze(vault))
    degree = {k: v["degree"] for k, v in build_graph_block(vault, analyze(vault))["nodes"].items()}
    linked = sorted(d for d in degree.values() if d)
    few = {e["sourceNoteId"]: e["archetype"] for e in m["enemies"] if 0 < degree[e["sourceNoteId"]] < linked[len(linked) // 4]}
    assert few and set(few.values()) <= set(_FAMILY["leaf"]) and len(set(few.values())) > 1
