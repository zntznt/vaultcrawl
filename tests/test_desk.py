"""You and your desk are drawn by the page. Here the page's own files draw them in node, with no browser, and the drawings are looked at."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"
FILES = ["art", "kit", "lands", "shaders", "desks", "desk", "hud", "you"]

# just enough of a page for the files to load in: a canvas remembers what was put on it and nothing else is real
PAGE = r"""
const fs = require("fs"), vm = require("vm");
class ImageData { constructor(a, b, c) { [this.data, this.width, this.height] = a.length ? [a, b, c] : [new Uint8ClampedArray(a * b * 4), a, b]; } }
const elem = () => { const e = { style: { setProperty() {} }, dataset: {}, kids: [], append(...k) { e.kids.push(...k); }, setAttribute() {}, classList: { add() {}, contains: () => false }, get firstChild() { return e.kids[0]; }, get lastChild() { return e.kids.at(-1); }, toDataURL: () => "data:", getContext: () => ({ putImageData(im) { e.im = im; }, drawImage() {}, clearRect() {}, fillRect() {} }) }; return e; };
const page = vm.createContext({ console, ImageData, matchMedia: () => ({ matches: false }), document: { createElement: elem, getElementById: elem, body: elem(), fonts: { add() {} }, documentElement: elem() }, FontFace: class {}, addEventListener() {}, window: {}, S: { rows: [".."], houses: [] }, st: { score: 5, boons: [] }, time: 3 });
const run = code => vm.runInContext(code, page);
run(process.argv[2].split(",").map(f => fs.readFileSync(f, "utf8").replace(/^"use strict";/, "")).join("\n;\n"));
"""


def drawn(code):
    if not shutil.which("node"):
        pytest.skip("needs node")
    done = subprocess.run(["node", "-", ",".join(str(WEB / f"{f}.js") for f in FILES)], input=PAGE + "console.log(JSON.stringify(run(" + json.dumps(code) + ")))", capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.splitlines()[-1])


def test_every_body_does_everything_differently_and_inside_its_frame():
    bad = drawn(r"""(() => { const bad = [], print = g => { let h = 0, n = 0, edge = 0; for (let i = 0; i < g.w * g.h; i++) if (g.A[i * 4 + 3]) { n++; h = (h * 31 + i * 7 + g.A[i * 4] + g.A[i * 4 + 1] * 3) | 0; const x = i % g.w, y = i / g.w | 0; if (!x || !y || x === g.w - 1 || y === g.h - 1) edge++; } return [h, n, edge]; };
      for (const as of ["", ...Object.keys(YOU.WAY)]) for (const v of "sfb") { const [still] = print(YOU.pose({ as, act: "stand", t: 0, v, kept: [] }));
        for (const act of ["walk", "fall", ...Object.keys(YOU.LASTS)]) { let moved = false; for (let t = 0; t < 1; t += .125) { const [h, n, edge] = print(YOU.pose({ as, act, t, v, n: 1, el: "ice", kept: ["sword", "jar", "mech"] })); if (n < 60 || edge) bad.push([as, act, v, t, n, edge]); moved ||= h !== still; } if (!moved) bad.push([as, act, v, "stood still"]); }
        for (const mark of Object.values(YOU.MARKS)) if (print(YOU.pose({ as, act: "stand", t: 0, v, kept: [], mark, lv: 1 }))[0] === still) bad.push([as, mark, "does not show"]); }
      return bad; })()""")
    assert not bad, bad[:12]


def test_words_are_as_easy_to_read_on_every_desk():
    desks = drawn(r"""(() => { const lin = v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4, lum = c => lin(c[0]) * .2126 + lin(c[1]) * .7152 + lin(c[2]) * .0722, against = (a, b) => { const [p, q] = [lum(a), lum(b)].sort((x, y) => y - x); return (p + .05) / (q + .05); };
      const words = ["#1a1016", "#643c29", "#8a1f14", "#17492a", "#4a2470", "#5a2414"].map(rgb), out = {};
      for (const id of Object.keys(DESKS.D)) { dress(id); const faces = own.paper.slice(0, 4).map(rgb), seen = [...DESKS.THINGS[id].map(([w, h, f]) => { const g = YOU.leaf(w, h); f(g, 1.3, 5); return g; }), (() => { const G = DESKS.GUESTS[id], g = YOU.leaf(G.w, G.h); G.draw(g, 1.3); return g; })()].map(g => g.A.filter((v, i) => i % 4 === 3 && v).length);
        const im = boards(9).im, rows = []; for (let y = 38; y < 50; y++) for (let x = 90; x < 640; x++) rows.push(against(rgb("#cbb79d"), im.data.subarray((y * 1400 + x) * 4, (y * 1400 + x) * 4 + 3)));
        rows.sort((a, b) => a - b); out[id] = { keys: rows[rows.length * .05 | 0], paper: faces.map(f => Math.min(...words.map(w => against(w, f)))), seen }; }
      return out; })()""")
    assert len(desks) == 9
    for name, d in desks.items():
        assert all(n > 15 for n in d["seen"]), (name, d["seen"])
        assert d["keys"] >= 5.8, (name, d["keys"])      # the names under the keys, on all but the brightest twentieth of the boards
        for new, old in zip(d["paper"], desks["archive"]["paper"]):      # the archive has the papers the game began with
            assert new >= old - .05, (name, d["paper"], desks["archive"]["paper"])
