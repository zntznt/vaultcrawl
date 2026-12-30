"use strict";
// What can become of your legs. The rules are in web/ills/legs.py
{
const PAPER = [1, .92, .74], HOT = [1.25, .55, .25], DULL = [.5, .46, .42], ASH = ["#2a2530", "#564e5b", "#8d838f", "#d6cec6"].map(v => rgb(v)), RIME = ["#5f9fc0", "#a9dcec", "#eafaff"].map(v => rgb(v)), body = () => st.toys.body;
// ash, two sheets of it by turns, and small ones for its last turns. And two wedges of ice, one to each foot
const FLAKES = [[[9, 12, 4], [17, 10, 3], [13, 16, 5], [21, 15, 3], [8, 20, 3], [16, 21, 4]], [[12, 10, 3], [19, 12, 4], [7, 16, 3], [14, 18, 4], [21, 19, 3], [11, 22, 3]]], WEDGE = [".....h...", "....hi...", "..h.hik..", ".hi.hiik.", ".hikhiik.", "hiikiiiik", "hiiiiiiik"];
MORE.sprites.push((make, tri, { dark }) => {
  FLAKES.forEach((list, v) => { for (const few of [0, 1]) make(`lgash${v}${few}`, 32, 32, g => {      // a torn sheet of it, dark, with a pale upper edge, and flakes on top
    const R = few ? 9 : 13, on = (x, y) => { const u = (x - 15.5) / R, w = (y - 17) / (R * .72); return u * u + w * w < .62 + ((x >> 1) * 7 + (y >> 1) * (v ? 5 : 11)) % 5 * .13; };
    for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) if (on(x, y)) g.p(x, y, !on(x, y - 1) ? ASH[2] : !on(x, y + 1) ? ASH[0] : ASH[1], .06);
    for (const [x, y, w] of list) if (on(x, y) && on(x + w, y + 2)) { g.r(x, y, w, 2, ASH[3]); g.r(x, y + 2, w, 1, ASH[0]); } }); });
  make("lgminus", 7, 9, g => { g.r(1, 4, 5, 1, [255, 255, 255], 1); g.outline(dark); });
  make("lgrime", 11, 9, g => { WEDGE.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x + 1, y + 1, RIME[{ h: 2, i: 1, k: 0 }[c]], .2))); g.outline(dark); }); });
const arrow = (X, Y, i, j, c, k) => { if (j) for (const s of [-3, 0, 3]) spr({ w: 9 - Math.abs(s) * 2, h: 2 }, X, Y + s * -j, { m: 3, c, k }); else spr("runfold", X, Y, { m: 6, flip: i, c, k: k * .4 }); };
const way = (a, b) => { const [x, y] = px2(a), [X, Y] = px2(b); return [x, y, nigh(X - x, LX), nigh(Y - y, LY)]; }, same = (a, b) => a[0] === b[0] && a[1] === b[1];
const count = (t, X, Y, z, c) => [...t].forEach((d, i) => spr(d === "-" ? "lgminus" : "cndigit" + d, X + (i - (t.length - 1) / 2) * 6, Y, { m: 6, z, c, k: 1.1 })), foot = (t, c) => { const [x, y] = at(me); count(t, x + 20, y + 18, 4, c); }, costs = () => { const n = body().step; if (n) foot("-" + n, HOT); return n; };

// two arrows to a corner, because it counts for two; and on the one square that adds nothing, the same arrow without its colour
MORE.ills.dogeared = { hue: "#e8c987", air: (x, y) => bit({ x: x + 6, y: y + 4, h: 3, vx: 10, vh: 14, g: 50, life: .6, c: PAPER, k: 1.1 }),
  draw(o) { if (!st.alive) return; const hot = o.run > 1;
    for (const [a, b, c, d] of o.folds) { const [x, y, dx, dy] = way([a, b], [c, d]), i = Math.sign(dx), j = Math.sign(dy); for (const u of [.33, .7]) arrow(x + dx * u, y + dy * u + 5, i, j, hot ? HOT : PAPER, .9); }
    if (o.flat && !st.marks.some(m => same(m, o.flat))) { const [x, y, dx, dy] = way([st.me.x, st.me.y], o.flat); arrow(x + dx, y + dy + 5, Math.sign(dx), Math.sign(dy), DULL, .5); } } };
MORE.ills.crumbling = { hue: "#a59da3", air: (x, y) => { for (const s of [-1, 1]) bit({ x: x + s * 6, y: y + 5, h: 8, vx: s * 5, vh: 4, g: 40, life: .8, c: [.62, .58, .6], k: 1 }); },
  draw(o) { for (const [cx, cy, n] of o.ash) { const [x, y] = px2([cx, cy]); spr(`lgash${cx + cy & 1}${+(n < 4)}`, x, y + 16, { m: 5 }); } if (st.alive && !costs() && o.left) foot(String(o.left), PAPER); } };
// and what it does to itself, where it runs into you
MORE.ills.frozen = { hue: "#8fd2ea", air: (x, y) => bit({ x: x - 7, y: y + 5, h: 4, vh: 10, g: 12, life: .7, c: [.7, 1.1, 1.3], k: 1.2 }),
  draw(o) { if (!st.alive) return; const [x, y] = at(me); for (const s of [-1, 1]) spr("lgrime", x + s * 9, y + 13, { m: 6, z: 0, flip: s }); costs();
    for (const [, cx, cy, n] of o.into) { const [X, Y, dx, dy] = way([cx, cy], [st.me.x, st.me.y]); count(String(n), X + dx * .5, Y + dy * .5 + 12, 26, HOT); } } };

MORE.tips.push((cx, cy) => { const { crumbling, dogeared } = body()?.ills || {}, clear = !st.marks.some(m => m[0] === cx && m[1] === cy), ash = clear && crumbling?.ash.find(c => same(c, [cx, cy]));
  if (ash) return ["your ash", `It lies ${some(ash[2], "more turn")}. No nose follows you over it, and what a creature marks here has half its power. What goes off here blows it away.`];
  return clear && dogeared?.flat && same(dogeared.flat, [cx, cy]) && !st.actors.some(a => a.x === cx && a.y === cy) ? ["straight on", `The same way as your last step: it adds nothing to your run${dogeared.run ? `, which stays at ${dogeared.run}` : ""}. A step any other way counts for two.`] : null; });
MORE.help.push(() => ["", "Three injuries of the legs", "Dog-Eared: only corners build a run, and each counts for two. Crumbling: every tenth step off lit ground costs 1 life, and the last three are counted at your feet; your ash stops noses and halves what is marked on it. Frozen to the Spot: the first step of a run costs 1 life while anybody is after you; stand still, and nothing moves you, and whoever runs into you is hurt by half your blow and loses a turn."]);
}
