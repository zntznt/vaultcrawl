"""Faults a player hit in the first minutes: stairs that crashed both ways, and `o` doing nothing."""
import shutil
from pathlib import Path

import pytest

from runtime.game import Game, load_manifest
from runtime.play import explore_step
from runtime.stack import build_systems, register_brains

WORLDS = ["world", "world_v2", "world_mega"]
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def _game(name, tmp_path):
    world = shutil.copy(EXAMPLES / f"{name}.json", tmp_path)
    register_brains()
    return Game(load_manifest(world), 70, 40, systems=build_systems(), sandbox=True,
                sprawl=2.0, chronicle_out=False)


@pytest.mark.parametrize("name", WORLDS)
def test_every_gate_leads_somewhere_and_home_again(name, tmp_path):
    gates = sorted(_game(name, tmp_path)._gates)
    assert gates
    for gate in gates:
        g = _game(name, tmp_path)
        g.player.x, g.player.y = gate
        home, notes = g.level, dict(g.room_notes)
        assert g.traverse()
        assert set(g.room_notes) <= set(range(len(g.level.rooms)))
        assert g.level is not home
        g.player.x, g.player.y = next(p for p, realm in sorted(g._gates.items()) if realm == "surface")
        assert g.ascend()
        assert g.level is home and g.room_notes == notes
        assert g._realm == "surface" and g.current_z == 0


@pytest.mark.parametrize("name", WORLDS)
def test_explore_moves_on_the_first_press(name, tmp_path):
    g = _game(name, tmp_path)
    assert g.turn == 0
    step = explore_step(g)
    assert step not in (None, (0, 0))
    assert g.level.walkable(g.player.x + step[0], g.player.y + step[1])
