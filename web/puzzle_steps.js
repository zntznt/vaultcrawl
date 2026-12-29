"use strict";
// The wound-up figure, its ring, the screens on its mat, and its paper. The rule is web/puzzles/steps.py
{
const INK = Object.fromEntries(Object.entries({ teal: "#1c8a88", deep: "#125a66", pink: "#d8407c", rose: "#97285e", gold: "#f0b434", brass: "#a8742c", cream: "#f6ebc8", sand: "#cdb88a", coral: "#ec6a40", rust: "#a63e2c", plum: "#4c3a78", dusk: "#33265a", night: "#150f24" }).map(([k, v]) => [k, rgb(v)]));
const PALE = [1.05, .98, .80], HOT = [1.3, .62, .3];
// one flat sheet over the next: a pale edge where the light comes from, a hard shadow on what lies under it
const cutter = (w, h) => { const on = new Map(), at = (x, y) => y * 256 + x, dim = c => c.map(v => v * .55);
  return { sheet(pts, name, bare) { const mine = new Set(); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let q = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [a, b] = pts[i], [c, d] = pts[j]; if (b > y + .5 !== d > y + .5 && x + .5 < (c - a) * (y + .5 - b) / (d - b) + a) q = !q; } if (q) mine.add(at(x, y)); }
      if (!bare) for (const k of mine) for (const s of [k + 257, k + 512]) if (!mine.has(s) && on.has(s)) on.set(s, dim(on.get(s)));
      for (const k of mine) on.set(k, !bare && (!mine.has(k - 1) || !mine.has(k - 256)) ? INK[name].map(v => v + (255 - v) * .5) : INK[name]); },
    out(pts) { for (const [x, y, a, b] of pts) for (let j = 0; j < b; j++) for (let i = 0; i < a; i++) on.delete(at(x + i, y + j)); },
    done(g, glow = .1) { for (const [k, c] of on) g.p(k & 255, k >> 8, c, glow); g.outline(INK.night); } }; };
const oval = (cx, cy, rx, ry, n = 20) => Array.from({ length: n }, (_, i) => [cx + rx * Math.cos(i / n * 6.2832), cy + ry * Math.sin(i / n * 6.2832)]);
MORE.sprites.push(make => {
  // half a cock and half a goat on a brass foot, with a key in its back. f: which way the key is turned; up: its fan is raised
  for (const up of [0, 1]) for (const f of [0, 1]) make("sp" + (up ? "up" : "at") + f, 46, 56, g => { const s = cutter(46, 56), d = up ? 2 : 0;
    s.sheet([[13, 38], [1, 30], [2, 22], [9, 26], [4, 14], [13, 20], [14, 9], [20, 24], [22, 36]], "rose"); s.sheet([[15, 38], [6, 29], [8, 22], [14, 27], [13, 16], [20, 26], [22, 36]], "pink");   // its tail
    s.sheet(f ? [[2, 40], [6, 36], [10, 40], [6, 44]] : [[4, 37], [8, 37], [8, 43], [4, 43]], "gold"); s.sheet([[8, 39], [15, 39], [15, 41], [8, 41]], "brass", 1);
    s.sheet([[10, 48], [36, 48], [40, 54], [6, 54]], "brass"); s.sheet([[12, 47], [34, 47], [37, 51], [9, 51]], "gold");
    s.sheet([[17, 25], [23, 23], [23, 48], [10, 48]], "teal"); s.sheet([[23, 23], [30, 25], [36, 48], [23, 48]], "deep");           // one sheet, folded down the middle
    s.sheet([[13, 39], [17, 36], [20, 39], [23, 36], [27, 39], [31, 36], [34, 41], [35, 44], [31, 41], [27, 44], [23, 41], [20, 44], [17, 41], [12, 44]], "gold");
    for (const [x, y] of [[18, 29], [17, 33], [21, 32]]) s.sheet([[x, y], [x + 2, y], [x + 2, y + 2], [x, y + 2]], "cream", 1);
    s.sheet([[18 + d, 8], [12 + d, 1], [23 + d, 5]], "gold"); s.sheet([[25 + d, 7], [28 + d, 0], [30 + d, 8]], "gold");                  // horns
    s.sheet([[18 + d, 7], [28 + d, 6], [32 + d, 12], [29, 28], [23, 33], [17, 28]], "coral"); s.sheet([[24 + d, 7], [28 + d, 6], [32 + d, 12], [29, 28], [23, 33]], "rust");
    s.sheet([[31 + d, 9], [41 + d, 14], [30 + d, 17]], "gold"); s.sheet([[28 + d, 17], [32 + d, 18], [30 + d, 23]], "pink");             // beak and beard
    s.sheet([[23 + d, 9], [29 + d, 9], [29 + d, 14], [23 + d, 14]], "cream"); s.sheet([[26 + d, 10], [28 + d, 10], [28 + d, 13], [26 + d, 13]], "night", 1);
    if (up) { s.sheet([[31, 30], [35, 12], [40, 10], [45, 14], [44, 22], [34, 32]], "cream"); s.sheet([[35, 28], [39, 12], [41, 12], [38, 28]], "sand", 1); } else { s.sheet([[30, 30], [35, 31], [43, 42], [41, 47], [35, 45]], "cream"); s.sheet([[33, 33], [35, 33], [40, 44], [38, 44]], "sand", 1); }
    s.done(g); });
  make("sptorn", 38, 20, g => { const s = cutter(38, 20); s.sheet([[2, 17], [9, 5], [17, 15]], "deep"); s.sheet([[12, 18], [19, 7], [29, 11], [26, 19]], "teal"); s.sheet([[24, 15], [31, 6], [36, 17]], "coral"); s.sheet([[7, 13], [14, 10], [15, 18]], "pink"); s.sheet([[20, 13], [25, 13], [25, 18], [20, 18]], "cream"); s.sheet([[29, 14], [35, 15], [31, 19]], "gold"); s.done(g); });
  // its ring: a brass sheet lying flat, with its own foot cut out of it
  make("spring", 32, 32, g => { const s = cutter(32, 32); s.sheet(oval(16, 16, 15.5, 14.5, 24).map(([x, y], i) => i % 3 ? [x, y] : [lerp(16, x, .84), lerp(16, y, .84)]), "gold"); s.sheet(oval(16, 16, 11.5, 10.5), "brass"); s.sheet([[10, 13], [22, 13], [26, 23], [6, 23]], "night", 1); s.done(g, .12); });
  // a screen: three leaves of cut paper, folded
  make("spfold", 32, 48, g => { const s = cutter(32, 48); s.sheet([[1, 5], [11, 1], [11, 43], [1, 47]], "plum"); s.sheet([[11, 1], [21, 5], [21, 47], [11, 43]], "dusk"); s.sheet([[21, 5], [31, 1], [31, 43], [21, 47]], "plum");
    for (const [x, y, c] of [[6, 13, "gold"], [16, 13, "rose"], [26, 13, "gold"], [6, 33, "rose"], [16, 33, "gold"], [26, 33, "rose"]]) s.sheet([[x, y - 6], [x + 3, y], [x, y + 6], [x - 3, y]], c); s.sheet([[1, 22], [11, 19], [21, 23], [31, 19], [31, 22], [21, 26], [11, 22], [1, 25]], "sand", 1); s.done(g, .06); });
  // its paper, lying on a square: folded shut, and open with its teeth up
  for (const f of [0, 1]) make("sppaper" + f, 32, 32, g => { const s = cutter(32, 32), a = f ? 1 : 5, b = 31 - (f ? 0 : 4), teeth = []; for (let i = 0; i < 4; i++) { const u = a + (b - a) * i / 4, v = a + (b - a) * (i + .5) / 4; teeth.push([u, v]); }
    const n = f ? 6 : 3; for (const [u, v] of teeth) { const w = 2 * v - u; s.sheet([[u, a], [w, a], [v, a + n]], "cream"); s.sheet([[u, b], [w, b], [v, b - n]], "cream"); s.sheet([[a, u], [a, w], [a + n, v]], "cream"); s.sheet([[b, u], [b, w], [b - n, v]], "sand"); } s.done(g, .3); });
  // its two blows, each on a tag of its own, as they are marked: a wall, a ring, a line. The last one laid is the one that counts, and is lit
  for (const [n, at] of Object.entries({ wall: [[4, 6, 9, 3]], sweep: [[5, 3, 7, 2], [5, 10, 7, 2], [4, 4, 2, 7], [11, 4, 2, 7]], lance: [[7, 3, 3, 9]] })) make("spsign" + n, 17, 16, g => { const s = cutter(17, 16); s.sheet([[1, 1], [16, 1], [16, 14], [1, 14]], "cream"); for (const [x, y, w, h] of at) s.sheet([[x, y], [x + w, y], [x + w, y + h], [x, y + h]], "night", 1); s.done(g); });
});
const flat = (n, c, o) => { const [x, y] = px2(c); spr(n, x, y + 16, { m: 5, ...o }); }, was = new Map();
MORE.puzzles.steps = {
  draw(o, light) { const key = o.cord.join(), [x, y] = px2(o.at), seen = was.get(key) || was.set(key, { at: o.at, from: o.at, t: -9 }).get(key);
    if (seen.at.join() !== o.at.join()) { seen.from = seen.at; seen.at = o.at; seen.t = time; }
    const [x0, y0, x1, y1] = o.mat, u = calm ? 1 : clamp((time - seen.t) / .28), [fx, fy] = px2(seen.from), X = lerp(fx, x, u), Y = lerp(fy, y, u), hop = Math.sin(u * Math.PI) * 9;
    for (let i = x0; i <= x1; i++) for (const [j, d] of [[y0, -15], [y1, 17]]) { const [a, b] = px2([i, j]); spr({ w: 22, h: 2 }, a, b + d, { m: 3, c: PALE, k: .3 }); }
    for (let j = y0; j <= y1; j++) for (const [i, d] of [[x0, -15], [x1, 15]]) { const [a, b] = px2([i, j]); spr({ w: 2, h: 22 }, a + d, b + 11, { m: 3, c: PALE, k: .3 }); }
    flat("spring", o.stand, { c: o.done ? [1.3, 1.2, .9] : [1, 1, 1] }); const [rx, ry] = px2(o.stand); light(rx, ry + 4, 10, o.done ? 90 : 54, [1, .8, .4], o.done ? .9 : .28);
    if (o.start.join() !== o.at.join() && !o.done) { const [a, b] = px2(o.start); for (const i of [-1, 1]) for (const j of [-1, 1]) spr({ w: 5, h: 2 }, a + i * 10, b + 1 + j * 10, { m: 3, c: PALE, k: .4 }); }       // where it goes back to
    const dx = o.at[0] - o.stand[0], dy = o.at[1] - o.stand[1];
    if (!o.done && !o.torn) { for (const [n, i, j] of [[dx, 1, 0], [dy, 0, 1]]) if (n) { const X = rx + Math.sign(n) * i * 23, Y = ry + 5 + Math.sign(n) * j * 23; spr({ w: 11, h: 11 }, X, Y + 2, { m: 4, z: 1 }); tagline(String(Math.abs(n)), X, Y, 3, [1.3, 1.15, .7]); } }           // how many squares are missing, on the side they are missing from
    for (const c of o.paper) { flat("sppaper" + (o.due < 2 ? 1 : 0), c, { c: o.due < 2 ? [1.15, .95, .8] : [.8, .8, .8] }); }
    for (const c of o.walls) { const [a, b] = px2(c); spr({ w: 30, h: 8 }, a, b + 17, { m: 4 }); spr("spfold", a, b + 15); }
    spr({ w: 30, h: 9 }, X, Y + 17, { m: 4 }); light(X, Y + 2, 14, 60, [1, .8, .55], .45);
    if (o.torn) return spr("sptorn", X, Y + 14);
    const face = o.goal && o.goal[0] < o.at[0] ? -1 : 1, tick = calm || o.done ? 0 : (time * (o.due ? 6 : 1.4) | 0) & 1; spr("sp" + (o.due ? "up" : "at") + tick, X, Y + 14, { z: calm ? 0 : hop, flip: face });
    if (o.on && !o.done) o.score.forEach((v, i) => spr("spsign" + v, X - 9 + i * 18, Y + 15, { m: 6, z: 60 + hop, c: o.laid === v ? HOT : PALE, k: o.laid === v ? .6 : .2 }));
    if (o.foot) { const [to, into, stop, [i, j]] = o.foot, [a, b] = px2(to), k = calm ? 0 : Math.max(0, Math.sin(time * 5)) * 2, n = Math.hypot(a - x, b - y) / 11 | 0; for (let q = 1; q < n; q++) { const v = (q + (calm ? 0 : time * 1.6 % 1)) / n; if (v < .85) spr({ w: 4, h: 2 }, lerp(x, a, v), lerp(y, b, v) + 9, { m: 3, c: PALE, k: .9 }); }
      if (n) spr("ftpaw", a + 9, b + 14, { m: 6, z: 3 + k, c: stop ? HOT : PALE, k: .55 }); if (stop) for (let q = -3; q <= 3; q++) { const e = 16 + (q & 1 ? 3 : -2); spr({ w: 4, h: 4 }, a + i * e - j * q * 4, b + 2 + j * e + i * q * 4, { m: 3, c: HOT, k: 1.2 }); } } },
  tip(o, cx, cy) { const is = c => c && c[0] === cx && c[1] === cy, blow = { wall: "a wall across you, if you are within four squares", sweep: "a ring about itself, if you stand beside it" }[o.score[0]];
    if (is(o.at)) return o.torn ? ["In pieces", "The cord gives you another."] : ["The wound-up figure", `It strikes at whoever comes near, as they all do, only with paper: first ${blow}, then a line at you, if you are on one of its eight. ` + (o.done ? "It is at rest." : o.open ? `It is open for ${some(o.open, "turn")}.` : o.due ? `Its paper goes off in ${some(o.due, "turn")}.` : "It is wound up.") + " It cannot be pushed, and does not leave its mat."];
    if (o.foot && is(o.foot[0]) && !is(o.at)) return ["It comes to rest here this turn", o.foot[2] === "wall" ? "Something stops it there, and it loses a turn." : o.foot[2] ? "It runs into what is there." : "Its attack ends in a step."];
    if (is(o.stand)) return ["Its ring", o.says]; if (o.walls.some(is)) return ["A paper screen", "Nobody goes through it, and nobody sees through it."];
    if (o.paper.some(is)) return [`Paper, ${o.due < 2 ? "this turn" : "next turn"}`, "It does no harm. If it touches you, the figure goes back to where it began."]; } };
const act = MORE.acts.puzzle;
MORE.acts.puzzle = f => { if (f.what !== "paper") return act(f); shake = Math.max(shake, 2); if (!calm) for (const c of f.tiles) { const [x, y] = px2(c); for (let i = 0; i < 5; i++) bit({ x: x + (Math.random() - .5) * 26, y: y + 8 + (Math.random() - .5) * 18, h: 2, vh: 30 + Math.random() * 30, g: 80, life: .5, c: PALE, k: .7 }); } };
}
