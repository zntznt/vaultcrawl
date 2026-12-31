"""The page's scripts share one room: a name that two of them give away stops the later one before its first line, and nothing is drawn."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_no_two_scripts_of_the_page_claim_the_same_name(tmp_path):
    names = re.findall(r'<script src="([^"]+)"', (WEB / "index.html").read_text(encoding="utf-8")) + ["game.js"]
    assert "people.js" in names and len(names) == len(set(names))
    every = tmp_path / "every.js"
    every.write_text("\n".join((WEB / n).read_text(encoding="utf-8").replace('"use strict";', "", 1) for n in names), encoding="utf-8")
    said = subprocess.run(["node", "--check", str(every)], capture_output=True, text=True)
    assert said.returncode == 0, said.stderr[-600:]


def test_everybody_with_a_face_has_a_drawing():
    from web.folk import PEOPLE
    page = (WEB / "index.html").read_text(encoding="utf-8")
    for name in [*PEOPLE, "porter", *(f"keeper{i}" for i in range(6))]:
        assert f'src="people_{name}.js"' in page and "PEOPLE" in (WEB / f"people_{name}.js").read_text(encoding="utf-8"), name


def test_who_draws_something_that_is_drawn_already_keeps_what_was_there():
    """Two scripts gave the same word to two things that happen, and the page stopped drawing whenever the first of them did."""
    names, first = re.findall(r'<script src="([^"]+)"', (WEB / "index.html").read_text(encoding="utf-8")), {}
    for n in names:
        page = (WEB / n).read_text(encoding="utf-8")
        for act in re.findall(r"MORE\.acts\.(\w+) = ", page):
            assert act not in first or re.search(rf"(= |\()MORE\.acts\.{act}\b(?! = )", page), f"{n} draws over {act} of {first[act]}"
            first.setdefault(act, n)


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_every_piece_on_a_creature_has_a_place_of_its_own(tmp_path):
    """Three pieces were a jumble. Whichever way it faces and however it stands, no two kinds lie on top of one another, and none is far from its square."""
    page = """
const calm = true, time = 0, atlas = { S: {} }, rgb = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16)), st = { toys: {}, me: {} }, me = { x: 0, y: 0 }, EL = {}, seen = [];
const MORE = { sprites: [], toys: {}, acts: {}, tips: [], of: [], help: [], body: () => true }, w = { id: 1, pose: "pose", size: 46 }, find = () => w, at = () => [0, 0, 0];
const spr = (n, x, y, o) => { if (!atlas.S[n]) throw Error("no drawing " + n); seen.push([n, x, y - (o.z || 0), o.flip || 1]); };
const make = (n, w, h, f) => { const s = atlas.S[n] = { w, h, x0: w, x1: 0 }; f({ p: x => { s.x0 = Math.min(s.x0, x); s.x1 = Math.max(s.x1, x); } }); };
ALEBRIJES
PIECES
MORE.sprites.forEach(f => f(make));
const KINDS = ["horns", "wings", "tail", "blade", "hand", "fists", "feet"], row = k => [k, "fire", "staple", 3, false, "", "", false];
for (const face of [1, -1]) for (const [wide, tall] of [[46, 52], [40, 22], [30, 40]]) for (const a of KINDS) for (const b of KINDS) { if (a >= b || a + b === "tailwings") continue;
  atlas.S.pose = { w: wide, h: tall, dx: 0, dz: 0, crown: [4, tall] }; w.face = face; w.fit = null; seen.length = 0; MORE.toys.pieces({ lie: [], come: {}, goes: [], you: [], on: { 1: { has: [row(a), row(b)] } } }, () => 0);
  const mid = k => seen.filter(([n]) => n.startsWith("pc" + k)).map(([n, x, y, flip]) => { const s = atlas.S[n], l = x - s.w / 2, x0 = flip > 0 ? l + s.x0 : l + s.w - 1 - s.x1, x1 = x0 + s.x1 - s.x0; if (x0 < -48 || x1 > 48) throw Error(`${k} is far off its square: ${x0} to ${x1}`); return [(x0 + x1) / 2, y - s.h / 2]; });
  // at least one of a pair stands clear of the other piece
  const clear = (P, Q) => P.some(p => Q.every(q => Math.hypot(p[0] - q[0], p[1] - q[1]) > 11)); if (!clear(mid(a), mid(b)) && !clear(mid(b), mid(a))) throw Error(`${a} and ${b} share a place, facing ${face}, ${wide} by ${tall}`); }
"""
    every = tmp_path / "wear.js"
    for name, file in (("ALEBRIJES", "alebrijes.js"), ("PIECES", "toys_pieces.js")):
        page = page.replace(f"\n{name}\n", "\n" + (WEB / file).read_text(encoding="utf-8").replace('"use strict";', "", 1) + "\n", 1)
    every.write_text(page, encoding="utf-8")
    said = subprocess.run(["node", str(every)], capture_output=True, text=True)
    assert said.returncode == 0, said.stderr[-600:]
