"""What grows in each country: enough of it, the same every time, and never in front of what you came for."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.test_any_vault import made
from web.relight import LAND
from web.serve import Session

ROOT = Path(__file__).resolve().parent.parent
PAGE = r"""
const fs = require("fs"), here = JSON.parse(fs.readFileSync(0)), web = process.argv[1] + "/web/", read = f => fs.readFileSync(web + f, "utf8").replace(/^"use strict";/, "");
const game = read("game.js"), top = game.slice(0, game.indexOf("// ================================================================ who is here"));
const grow = FIRST => new Function("window", "document", "matchMedia", ["art.js", "kit.js", "lands.js", "growth.js", "form.js", "tiles.js", "archive.js", "paint.js", "painted.js"].map(read).join("\n") + top + `
  const at = buildAtlas([255, 200, 100]).S, W = g => g.t.w / 2, behind = (X, Y, m = 0) => grown.filter(g => g.t.h > 36 && !g.t.hung && !g.t.flat && !g.t.far && Math.abs(nigh(g.x - X, LX)) < W(g) + m && nigh(g.y - Y, LY) > 0 && nigh(g.y - Y, LY) < g.t.h).map(g => g.s);
  return { biome: HERE.biome, plan: grown.map(g => [g.s, g.i, g.x | 0, g.y | 0]), px: Object.values(at).reduce((n, s) => n + (s.w + 1) * (s.h + 1), 0),
    missing: [...new Set(grown.flatMap(g => Array.from({ length: g.t.n }, (_, i) => g.s + i)))].filter(n => !at[n]),
    hidden: [[2 * st.me.x, 2 * st.me.y], ...stood, ...chests].flatMap(([x, y]) => behind((x + .5) * T, (y + .5) * T)),
    lies: grown.filter(g => g.t.flat && M.wall[idx(g.x >> 4, (g.y >> 4) - 1)]).length, marks: grown.filter(g => g.t.mark).length, quarters: new Set(QUARTER).size,
    book: Object.fromEntries(Object.entries(GROWTH).map(([k, g]) => [k, { q: g.quarters.map(q => ["tall", "mid", "small", "flat", "hung"].map(t => new Set(q[t]).size)), things: new Set(g.quarters.flatMap(q => ["tall", "mid", "small", "flat"].flatMap(t => q[t]))).size,
      unknown: [...g.quarters.flatMap(q => Object.values(q).flat()), ...g.marks, ...g.deep, ...g.sets.flat().map(t => t[0])].filter(n => !THINGS[n]), moving: new Set(g.quarters.flatMap(q => Object.values(q).flat()).filter(n => THINGS[n].life || THINGS[n].sway)).size, marks: g.marks.length, soils: SOILS[k]?.length, walls: MASONS[k]?.length }])) };`)({ FIRST }, { getElementById: () => ({}) }, () => ({ matches: false }));
console.log(JSON.stringify(here.map(f => { const a = grow(f), b = grow(f); return { ...a, plan: a.plan.length, same: JSON.stringify(a.plan) === JSON.stringify(b.plan) }; })));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="runs the page's own planting")
@pytest.mark.parametrize("vault", ["one", "hub", "islands"])
def test_every_country_is_planted_well_and_in_nobodys_way(tmp_path, monkeypatch, vault):
    monkeypatch.setenv("HOME", str(tmp_path))
    world, notes = made(tmp_path, vault)
    s = Session(str(world), str(notes), "exploiter", False)
    places = [dict(realm=s.realm(), state=s.state())]
    for land in sorted(s.game.lands)[:6]:
        s.game._go(LAND + land)
        places.append(dict(realm=s.realm(), state=s.state()))
    out = json.loads(subprocess.run(["node", "-e", PAGE, str(ROOT)], input=json.dumps(places, default=list), capture_output=True, text=True, check=True).stdout)
    for r in out:
        assert r["same"] and not r["missing"] and not r["hidden"], (r["biome"], r["missing"], r["hidden"])
        assert r["px"] < 700_000 and r["plan"] >= 9 and not r["lies"], (r["biome"], r["px"], r["plan"], r["lies"])
    book = out[0]["book"]
    assert len(book) == 9
    for k, g in book.items():
        assert not g["unknown"], (k, g["unknown"])
        if k == "hall":
            continue
        assert len(g["q"]) == g["soils"] == g["walls"] == 3 and all(min(q) >= 1 for q in g["q"])
        assert g["things"] >= 16 and g["moving"] >= 5 and 3 <= g["marks"] <= 4, (k, g)
