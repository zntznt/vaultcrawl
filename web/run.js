"use strict";
// A run behind a blow: whatever you strike flies as many squares. The rule is `flight` in web/relight.py
{
// One folded paper arrow for every step in a row, laid where you walked, and gone when you stand still. Once somebody is in reach:
// scraps along the way it would fly, corners where it would come to rest, and a cross on what would stop it.
const PAPER = [1.0, .92, .74], HOT = [1.25, .55, .25], CUT = ["pp......", ".ppp....", "..pppp..", "...ppppp", "..pppp..", ".ppp....", "pp......"];
MORE.sprites.push((make, tri, { dark }) => { const p = rgb("#f5ebca"), q = rgb("#b3a07f"); make("runfold", 10, 9, g => { CUT.forEach((r, y) => [...r].forEach((c, x) => c === "p" && g.p(x + 1, y + 1, y < 4 ? p : q, .2))); g.outline(dark); }); });
MORE.each.push(() => {
  if (!st.alive || !st.run) return; const [n, walk, fly] = st.run, hot = n > 1;
  for (let k = 1; k < walk.length; k++) { const [ax, ay] = px2(walk[k - 1]), [bx, by] = px2(walk[k]), i = Math.sign(nigh(bx - ax, LX)), j = Math.sign(nigh(by - ay, LY)), u = calm ? 0 : Math.sin(time * 6 + k) * 1.5, X = ax + i * (T / 2 + u), Y = ay + j * (T / 2 + u) + 5; if (j) for (const s of [-3, 0, 3]) spr({ w: 9 - Math.abs(s) * 2, h: 2 }, X, Y + s * -j, { m: 3, c: hot ? HOT : PAPER, k: .9 }); else spr("runfold", X, Y, { m: 6, flip: i, c: hot ? [1.25, .8, .45] : [1, 1, 1], k: hot ? .5 : .2 }); }
  for (const [, from, to, into, stop] of fly) { const [ax, ay] = px2(from), [bx, by] = px2(to), dx = nigh(bx - ax, LX), dy = nigh(by - ay, LY), m = Math.hypot(dx, dy) / 9 | 0;
    for (let k = 1; k < m; k++) { const u = (k + (calm ? 0 : time * 2 % 1)) / m; spr({ w: 5, h: 3 }, ax + dx * u, ay + dy * u + 6, { m: 3, c: PAPER, k: 1.1 }); }
    if (m) brackets(bx, by, HOT); if (stop) { const [X, Y] = px2(into); for (let k = -3; k <= 3; k++) for (const s of [-1, 1]) spr({ w: 4, h: 4 }, X + k * 3, Y + 5 + k * 3 * s, { m: 3, z: 2, c: HOT, k: 1.4 }); } }
});
MORE.acts.fly = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.by ? MORE.into(f.by) : f.to), dx = nigh(X - x, LX), dy = nigh(Y - y, LY); shake = Math.max(shake, f.stop ? 7 : 4); stop = .05;
  for (let i = 0; i < 12; i++) later(i * .012, () => bit({ x: x + dx * i / 12, y: y + dy * i / 12 + 6, h: 4, g: 0, life: .4, c: PAPER, k: 1.5 }));
  if (f.stop && !f.by) later(.16, () => { const [a, b] = px2(f.into); burst(a, b, "", 18, PAPER, .9); hoop(a, b + 4, 4, 26, .25, HOT, { n: 26 }); }); };
MORE.help.push(() => ["", "Run at it", "Every step counts, turns too, and standing still loses them. With two or more behind you, whatever you strike flies as many squares, up to four. What it meets decides the rest: a wall, somebody else, a machine, or something loaded."]);
}
