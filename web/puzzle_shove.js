"use strict";
// All in one go. The rule is web/puzzles/shove.py. Three things to read: a card pinned over the box, with a paper lozenge for every crystal that has to go and an arrow for
// every shove; a string of scraps on the floor from each crystal to whatever it would set off; and, beside a crystal, paper rings as far as it reaches.
{
const nth = { 1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six" };
MORE.sprites.push((make, tri, { dark }) => { const V = PAL.vellum, white = rgb("#ffffff"), grey = rgb("#a9a9b2"), deep = rgb("#1a1420");
  const gem = (g, x, y, r, f) => { for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) if (Math.abs(i) + Math.abs(j) <= r) g.p(x + i, y + j, f(i, j)); };
  make("svcard", 60, 33, g => { g.r(2, 3, 58, 30, dark); g.r(0, 0, 57, 30, V[3]); g.r(0, 0, 57, 1, V[5]); g.r(0, 0, 1, 30, V[5]); g.r(0, 29, 57, 1, V[1]); g.r(56, 1, 1, 29, V[1]); tri(g, [49, 0], [57, 0], [57, 8], V[1]); g.r(4, 16, 49, 1, V[2]); });      // one corner turned down
  make("svgem", 9, 9, g => { gem(g, 4, 4, 4, (i, j) => i + j < 0 ? white : grey); });                             // folded across: one side to the light
  make("svhole", 9, 9, g => { gem(g, 4, 4, 4, (i, j) => Math.abs(i) + Math.abs(j) > 3 && i + j > 0 ? V[5] : deep); });      // where it was punched out
  make("svbit", 11, 8, g => { g.r(1, 1, 9, 6, white, .6); g.r(1, 5, 9, 2, grey, .4); g.outline(dark); });
  make("svpin", 19, 12, g => { for (let j = -5; j <= 5; j++) for (let i = -9; i <= 9; i++) { const d = Math.abs(i) / 9 + Math.abs(j) / 5; if (d <= 1) g.p(9 + i, 5 + j, d > .62 ? (i + j < 0 ? white : grey) : null, .5); } g.outline(dark); });      // a paper lozenge with its middle cut out, lying flat
  make("svarrow", 13, 11, g => { g.r(1, 4, 6, 3, white); tri(g, [6, 0], [12, 5.5], [6, 11], white); g.r(1, 6, 6, 1, grey); g.outline(dark); });
});
// scraps along the way from one to the other, running the way it would go
const string = (a, b, c, both, k) => { const [x, y] = px2(a), [X, Y] = px2(b), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), d = Math.hypot(dx, dy) || 1, n = Math.max(2, d / 17 | 0), u0 = both ? -dy / d * 4 : 0, v0 = both ? dx / d * 4 : 0;
  for (let i = 0; i < n; i++) { const u = (i + .5 + (calm ? 0 : time * .9 % 1 - .5)) / n; if (u * d < 14 || (1 - u) * d < 12) continue; const s = 3 + 3 * (1 - Math.abs(u * 2 - 1)); spr("svbit", x + dx * u + u0, y + dy * u + v0 + 11 + s / 2, { m: 5, w: 6 + s, h: 3 + s, c, k }); } };
MORE.puzzles.shove = {
  draw(o, light) {
    if (o.done) return; const [bx, by] = px2(o.box), here = new Set(o.lie.map(l => l[0] + "," + l[1])), hue = Object.fromEntries(o.lie.map(l => [l[0] + "," + l[1], EL[l[2]]])), links = new Set(o.links.map(String));
    for (const [x, y, X, Y] of o.links) if (here.has(x + "," + y) && here.has(X + "," + Y)) string([x, y], [X, Y], hue[x + "," + y], links.has([X, Y, x, y].join()), o.on ? 1.15 : .6);
    for (const [x, y, e] of o.far) { const [X, Y] = px2([x, y]); spr("svpin", X, Y + 14, { m: 5, c: EL[e], k: .9 }); }
    // the card: what is still to go is there in its colour, what has gone is a hole; under them the shoves you have left
    const z = 34, Y = by + 17.4, left = o.lie.map(l => l[2]), gems = o.left.map(([, , e]) => { const i = left.indexOf(e); if (i >= 0) left.splice(i, 1); return [e, i >= 0]; }), wide = gems.length > 5 ? 9 : 10; spr("svcard", bx + 1, Y, { m: 6, z });
    gems.forEach(([e, there], i) => { const x = bx - 1 + (i - (gems.length - 1) / 2) * wide; spr(there ? "svgem" : "svhole", x, Y + .1, { m: 6, z: z + 19, c: there ? EL[e].map(v => Math.min(1.1, v * .8 + .12)) : undefined }); });
    for (let i = 0; i < o.most; i++) spr("svarrow", bx - 1 + (i - (o.most - 1) / 2) * 16, Y + .1, { m: 6, z: z + 4, c: i < o.most - o.used ? [1.05, .62, .2] : [.36, .32, .36] });
    if (o.used > o.most) tagline("TOO MANY", bx, Y + .2, z + 38, [1.3, .4, .25]); else if (o.over) tagline(`${o.went} OF ${o.n}`, bx, Y + .2, z + 38, [1.3, .4, .25]);
    if (o.on) light(bx, by + 8, 40, 70, [1, .86, .6], .35);
  },
  tip(o, cx, cy) {
    const one = !o.done && o.lie.find(l => l[0] === cx && l[1] === cy); if (!one) return; const at = Object.fromEntries(o.lie.map(l => [l[0] + "," + l[1], l[2]])), to = o.links.filter(l => l[0] === cx && l[1] === cy).map(l => at[l[2] + "," + l[3]]).filter(Boolean);
    return [`A crystal of ${one[2]}: one of the ${(nth[o.n] || String(o.n)).toLowerCase()}`, (to.length ? `Going off, it reaches the one of ${to.join(" and the one of ")}.` : "Going off, it reaches none of the others from here.") + " Stand beside it to see how far it reaches."];
  },
};
MORE.help.push(() => ["", "All in one go", "Some crystals and a card with a lozenge for each. All of them have to go off in one run, each setting off the next, before the arrows on the card are spent: one for each shove or pull. A string on the floor runs from a crystal to whatever it would set off. What undoes another on the way, as water does fire, breaks a string. While you are there nobody carries any of them off."]);
}
