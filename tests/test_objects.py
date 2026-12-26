"""The things that lie about: every kind the rules can send has a picture, in every country, and nothing is left half drawn.
The drawings are JavaScript, so these run them in node with no window. Where there is no node the reading of the file remains."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from web.marks import ELEMENTS
from web.places import RIGS
from web.relight import BOONS

WEB = Path(__file__).parent.parent / "web"
OBJECTS = (WEB / "objects.js").read_text(encoding="utf-8")
COUNTRIES = "archive garden foundry marsh catacomb observatory spire wastes hall".split()
LIES = "crystal cache heap salvage item lore mark grave shrine terminal bench portal locus trap scar sigil corpse".split()

DRAW = """
const fs = require("fs"), vm = require("vm"), [, web, abouts] = process.argv;
const src = f => fs.readFileSync(web + "/" + f, "utf8").replace('"use strict";', ""), all = {};
for (const biome of %s) for (const about of [null, ...JSON.parse(abouts)].slice(0, biome === "archive" ? 99 : 1)) {
  const places = about ? [{ id: "a", title: "a", about, cells: [] }] : [], out = {};
  vm.runInNewContext(`const LX=0,LY=0,PW=9,PH=9,round1=v=>v,S={houses:[],rows:[[]],figures:{},places:${JSON.stringify(places)}},HERE={biome:"${biome}"},window={},calm=false;`
    + ["art.js", "kit.js", "lands.js", "objects.js"].map(src).join("\\n") + ";out.S=buildAtlas([255,190,90]).S;out.kit={...MORE.kit,home:MORE.home};out.lies=Object.keys(MORE.lies);out.shine=MORE.shine", { out, console });
  all[about || biome] = { kit: out.kit, lies: out.lies, shine: out.shine, S: Object.fromEntries(Object.entries(out.S).filter(([k]) => k.startsWith("o_")).map(([k, s]) => [k, [s.w, s.h]])) }; }
console.log(JSON.stringify(all));
""" % json.dumps(COUNTRIES)


@pytest.fixture(scope="module")
def drawn():
    node = shutil.which("node")
    if not node:
        pytest.skip("no node here to draw with")
    done = subprocess.run([node, "-e", DRAW, str(WEB), json.dumps(sorted(BOONS))], capture_output=True, text=True, timeout=170)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


def test_everything_that_can_lie_about_is_drawn_in_every_country(drawn):
    for land in COUNTRIES:
        have = drawn[land]["S"]
        assert set(LIES) <= set(drawn[land]["lies"])
        for e in ELEMENTS:
            assert {f"o_hand{e}", f"o_{e}0"} <= set(have), (land, e)
        for r in RIGS:                                  # at work, and spent
            assert {f"o_rig{r}", f"o_rest{r}"} <= set(have), (land, r)
        for n in "cache0 heap0 part0 item0 lore0 mark0 grave0 shrine terminal forge portal0 ear0 spike0 spike1 gas scar0 wax0 lamp rug0".split():
            assert "o_" + n in have, (land, n)
        assert sum((w + 1) * (h + 1) for w, h in have.values()) < 500_000


def test_every_centerpiece_brings_its_own_small_things(drawn):
    for about in BOONS:
        kit, have = drawn[about]["kit"].get(about), drawn[about]["S"]
        assert kit and len(kit) >= 4, about
        for k in kit:
            assert k["s"] in have and k["role"] in "bhs", (about, k)


def test_a_piece_that_moves_knows_how(drawn):
    knows = set(re.findall(r"(\w+)\(x, y, dx", OBJECTS)) | set(re.findall(r"(\w+): b =>", OBJECTS))
    asked = {m[0] for d in drawn.values() for kit in d["kit"].values() for k in kit for m in k["live"]}
    assert asked and asked <= knows


def test_nothing_that_matters_is_left_to_chance():
    """A room is laid out the same way for everybody: only sparks may use the real dice."""
    lay = OBJECTS[OBJECTS.index("function lay(q)"):OBJECTS.index("const LIVE = {")]
    assert "Math.random" not in lay and "time" not in re.findall(r"\w+", re.sub(r"//.*", "", lay))
    assert chr(0x2014) not in OBJECTS
