"use strict";
// The one with the map: what he has drawn, what he carries, and the fold. The rule is in web/folk/chart.py
{
const PALE = [1, .92, .74], RED = [1.25, .42, .3], C = { p: "#f6ebc8", P: "#d5c194", q: "#a98f68", r: "#c8382e", R: "#7d1f22", b: "#5b93ad", k: "#1a1016" };
MORE.sprites.push(make => {
  const cut = (name, rows, glow) => make(name, rows[0].length, rows.length, g => rows.forEach((s, y) => [...s].forEach((c, x) => c !== "." && g.p(x, y, rgb(C[c]), glow))));
  cut("chcross", ["pr.......pr.", "prr.....prrR", ".prr...prrR.", "..prr.prrR..", "...prrrrR...", "....prrR....", "...prrrrR...", "..prrR.prr..", ".prrR...prr.", "prrR.....prr", ".RR.......RR"], .2);
  // one square of his map: a river, a dotted way, a fold down the middle, and the shadow under it
  cut("chleaf", Array.from({ length: 20 }, (_, y) => Array.from({ length: 22 }, (_, x) => x > 20 || y > 18 ? (x > 1 && y > 1 ? "k" : ".") : !x || !y ? "p" : x === 10 ? "q" : Math.abs(y - 12 - 2.4 * Math.sin(x * .5)) < .8 ? "b" : x + y === 16 && x % 3 ? "r" : x > 10 ? "P" : "p").join("")), .3);
  for (const [q, w, h] of [[0, 9, 3], [1, 3, 9]]) make("chdash" + q, w, h, g => { g.r(0, 0, w, h, rgb(C.k)); g.r(0, 0, w - 1, h - 1, rgb(C.p), .5); });
});
const mid2 = (a, b) => { const [x, y] = px2(a), [X, Y] = px2(b); return [x, y, nigh(X - x, LX), nigh(Y - y, LY)]; };
let leaves = [];
MORE.folk.chart = (d, x, y, light, o) => {
  const beat = calm ? 1 : .8 + .2 * Math.sin(time * 5), close = Math.hypot(nigh(at(me)[0] - x, LX), nigh(at(me)[1] - y, LY)) < 150;
  let from = null; for (const [cx, cy, , there] of d.map || []) { const c = [cx, cy], [X, Y] = px2(c);
    spr("chcross", X, Y + 10, { m: 6, z: 1, c: there ? [1, 1, 1] : [1.5, 1.35, 1.2] }); if (!there) tagline("?", X, Y + 6, calm ? 14 : 14 + 2 * Math.sin(time * 3), PALE);
    if (from && close) { const [a, b, dx, dy] = mid2(from, c), n = Math.max(2, Math.hypot(dx, dy) / 11 | 0); for (let i = 1; i < n; i++) spr("chdash0", a + dx * i / n, b + dy * i / n + 6, { m: 6, z: 1, w: 4, h: 2, c: [.95, .5, .42] }); } from = c; }
  if (d.e) { spr("o_hand" + d.e, x + 12 * o.face, y + .4, { z: 15, w: 9, h: 11 }); light(x, y, 18, 50, EL[d.e], .45); }
  if (d.fold) { const [fx, fy, i, j] = d.fold, [X, Y] = px2([fx, fy]), s = px2([1, 0])[0] - px2([0, 0])[0];      // the crease, as long as the sheet, and where each marked square will lie
    for (let n = -14; n <= 14; n++) if (n & 1) spr("chdash" + (i ? 1 : 0), X + i * s / 2 + (i ? 0 : n * s / 4), Y + 5 + j * s / 2 + (i ? n * s / 4 : 0), { m: 6, z: 1, c: PALE, k: beat });
    for (const [a, b, A, B] of d.over || []) { const [px0, py0, dx, dy] = mid2([a, b], [A, B]), u = calm ? .5 : (time * .7 + (a * 3 + b) % 5 / 5) % 1; brackets(px0 + dx, py0 + dy, PALE, beat); spr("chleaf", px0 + dx * u, py0 + dy * u + 9, { m: 6, z: 6 + 26 * Math.sin(u * 3.1416), w: 14, h: 12, k: .8 }); }
    light(x, y, 22, 90, PALE, .4 * beat); }
  leaves = leaves.filter(l => time - l.t < .5); for (const l of leaves) { const u = Math.max(0, (time - l.t) / .5), w = Math.max(2, Math.abs(Math.cos(u * 3.1416)) * 22); spr("chleaf", l.x + l.dx * u, l.y + l.dy * u + 10, { m: 6, z: 2 + 34 * Math.sin(u * 3.1416), w: l.dx ? w : 22, h: l.dx ? 20 : w * 20 / 22 }); }
};
const before = MORE.acts.life;
MORE.acts.life = f => { before(f); if (f.k !== "chart" || f.what !== "fold") return; for (const [a, b, A, B] of f.over) { const [x, y, dx, dy] = mid2([a, b], [A, B]); if (!calm) leaves.push({ x, y, dx, dy, t: time }); later(calm ? 0 : .45, () => hoop(x + dx, y + dy + 4, 16, 5, .3, PALE, { n: 20 })); } shake = Math.max(shake, 2); };
}
