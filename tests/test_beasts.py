"""What the creatures look like: everybody the engine can send has a body, in every country, and the page can afford it."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from vaultcrawl import mapping

WEB = Path(__file__).resolve().parent.parent / "web"
RUN = r"""
const fs = require("fs"), vm = require("vm"), W = process.argv[1], arches = JSON.parse(process.argv[2]), said = {};
const src = ["kit.js", "art.js", "lands.js", "beasts.js"].map(f => fs.readFileSync(W + "/" + f, "utf8").replace('"use strict";', "")).join("\n") + "\n;" + (() => {
  const names = {}, size = 2048; let area = 0; globalThis.atlas = { S: names, A: new Uint8Array(size * size * 4) };
  const make = (n, w, h, f) => { if (names[n]) throw Error("twice: " + n); if (!(w > 0 && h > 0)) throw Error("empty: " + n); names[n] = { u: 0, v: 0, w, h }; area += (w + 1) * (h + 1); f({ w, h, p() {}, r() {} }); };
  Beasts.bake(make, HERE.biome); let now = 0, bad = 0; const drew = {}, seen = new Set();
  globalThis.spr = (s, x, y, o = {}) => { now++; if (typeof s === "string" && s !== "dot" && s !== "signlight" && !names[s]) throw Error("no sprite " + s); if (typeof s === "string") seen.add(s); for (const v of [x, y, o.z ?? 0, o.k ?? 1, ...(o.c || [])]) if (!Number.isFinite(v)) bad++; }; globalThis.glyph = (c, x, y, o) => spr({}, x, y, o);
  const poses = [{}, { mt: .5, step: 1 }, { mt: .5, step: 2 }, { wind: true, due: 1 }, { lt: .3 }, { open: 2 }, { asleep: true }, { flash: 1 }];
  const base = { id: 7, name: "it", x: 0, y: 0, mt: 1, step: 0, face: -1, flash: 0, lt: 9, seed: .37, side: "monster", foe: true, asleep: false, open: 0, due: 2, danger: 3, wind: false, score: [["jab", "ice"]], hp: 3, max: 9, text: "a few words", tint: [1, 1, 1], motes: 20, note: "n" };
  const cast = [...arches.map(arch => ({ arch })), { arch: "construct", boss: true }, { arch: "construct", small: true }, { arch: "echo", side: "wild", foe: false }, ...["grazer", "scavenger", "predator"].flatMap(beast => ["wild", "companion"].map(side => ({ arch: "beast", beast, side, foe: false }))), { arch: "scribe", side: "npc", foe: false }];
  const most = {}; for (const who of cast) { const looks = new Set(); for (const q of poses) for (const t of [0, 3.3]) { globalThis.time = t; now = 0; seen.clear(); const w = { ...base, ...who, ...q }; if (MORE.body(w, 100, 100, 0, () => {}) !== true || !(w.size > 0)) bad++; most[who.arch + (who.boss ? "!" : "")] = Math.max(most[who.arch + (who.boss ? "!" : "")] || 0, now); looks.add([...seen].sort().join()); }
    const s = Beasts.still({ ...base, ...who }); if (!(s.w > 4 && s.h > 4)) bad++; drew[who.arch + (who.small ? " small" : who.boss ? "!" : who.beast || who.side || "")] = looks.size; }
  return { area, bad, looks: drew, most };
}).toString().replace(/^\(\) =>/, "(() =>") + ")()";
for (const biome of JSON.parse(process.argv[3])) said[biome] = vm.runInContext(src, vm.createContext({ console, Math, performance, arches, HERE: { biome }, S: { houses: [], rows: [""] }, LX: 0, calm: false, time: 0, seedOf: t => [...t].reduce((h, c) => h * 31 + c.charCodeAt(0) | 0, 7), EL: { fire: [1, 0, 0], ice: [0, 1, 1] }, ATLAS: 2048 }));
console.log(JSON.stringify(said));
"""


def _arches():
    """Every kind the engine names, read from the engine."""
    return sorted({a for fam in mapping._FAMILY.values() for a in fam} | set(mapping._ARCHETYPE_OVERRIDES) | {"construct", "golem", "shade"})


@pytest.mark.skipif(not shutil.which("node"), reason="runs the page's own code")
def test_everybody_has_a_body_everywhere():
    kinds = _arches()
    assert len(kinds) >= 15
    got = subprocess.run(["node", "-e", RUN, str(WEB), json.dumps([*kinds, "nobody_yet"]), json.dumps([*mapping.BIOMES, "hall", "no such place"])], capture_output=True, text=True, timeout=120)
    assert got.returncode == 0, got.stderr[-1500:]
    for biome, said in json.loads(got.stdout.splitlines()[-1]).items():
        assert said["bad"] == 0, biome
        assert said["area"] < 900_000, (biome, said["area"])
        for kind in kinds:      # standing, stepping, winding up, striking, open, asleep: not one drawing for all of it
            assert said["looks"][kind] >= (2 if kind == "swarm" else 6), (biome, kind, said["looks"][kind])
        assert max(v for k, v in said["most"].items()) < 700, (biome, said["most"])


def test_the_words_of_the_file_are_plain():
    text = (WEB / "beasts.js").read_text()
    assert "\u2014" not in text and "innerHTML" not in text and "Math.random" not in text
