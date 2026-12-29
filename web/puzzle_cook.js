"use strict";
// The shut mouth: a box with a paper mouth, and the soup it wants on a card over it, so many bowls and so many hearts in each. What the pot is worth now is filled in, what is missing is a hole, and what is too much hangs over in red; in the corner the turns it still cooks. The rule is in web/puzzles/cook.py
{
const INK = Object.fromEntries(Object.entries({ p: "#fbeec8", P: "#d9c294", q: "#a07c58", Q: "#6b4c3a", r: "#e8714e", R: "#a93a34", d: "#5c1c26", w: "#fff7e0", y: "#ffd27a", s: "#2c2230", b: "#7fb2de", g: "#77ad4a" }).map(([k, v]) => [k, rgb(v)]));
const CUT = {
  mouth0: ["....yy........yy....", "...y..y......y..y...", ".........pP.........", ".........pPq........", "........ppPq........", "........qPPq........", "....................", "..rr....rr....rr....", ".rrrrrrrrrrrrrrrrr..", "rRddddddddddddddddRr", ".RRRRRRRRRRRRRRRRRs.", "..RRRRRRRRRRRRRRss..", "....ssssssssssss...."],
  mouth1: ["....yy........yy....", "...y..y......y..y...", "........pPP.........", ".......ppPPq........", ".......pPPPq........", ".......qPsPq........", "....................", "..rr...rrr....rr....", ".rrrrrrrrrrrrrrrrr..", "rRdddwwdwwdwwddddRr.", ".RRRRRRRRRRRRRRRRRs.", "..RRRRRRRRRRRRRRss..", "....ssssssssssss...."],
  bowl: ["..y..y..y..", "pppppppppp.", "pyyryyyryyq", ".PPPPPPPPq.", ".PPPPPPPqq.", "..PPPPPqq..", "...qqqqq..."],
  hole: ["...........", "QQQQQQQQQQ.", "Q........QQ", ".Q......QQ.", ".Q......QQ.", "..Q....QQ..", "...QQQQQ..."],
  heart: [".rr.rr..", "rwrrrrR.", "rrrrrRR.", ".rrrRR..", "..rRR...", "...R...."],
  gap: [".QQ.QQ..", "Q..Q..Q.", "Q.....Q.", ".Q...Q..", "..Q.Q...", "...Q...."],
};
const CARD = { w: 66, h: 34 };
MORE.sprites.push(make => { for (const [n, rows] of Object.entries(CUT)) make("pk" + n, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INK[c], n === "bowl" || n === "heart" ? .35 : .08))));
  make("pkcard", CARD.w, CARD.h, g => { for (let y = 0; y < CARD.h; y++) for (let x = 0; x < CARD.w; x++) { const cut = (x < 3 || x > CARD.w - 4) && (y < 3 || y > CARD.h - 4) && (Math.min(x, CARD.w - 1 - x) + Math.min(y, CARD.h - 1 - y) < 3); if (cut) continue;
    g.p(x, y, INK[y < 1 || x < 1 ? "w" : y > CARD.h - 3 || x > CARD.w - 3 ? "Q" : "s"], .05); } }); });
const row = (have, want, on, off, step, x, y, z) => { const n = Math.max(want, have); for (let i = 0; i < n; i++) { const X = x + (i - (n - 1) / 2) * step, too = i >= want;
  spr(i < have ? on : off, X, y, { m: 6, z: z + (too && !calm ? Math.sin(time * 9 + i) * .8 : 0), c: too ? [1.5, .38, .34] : undefined, k: i < have ? 1.1 : .8 }); } };
MORE.puzzles.cook = { draw(o, light) {
  if (o.done) return;
  const [x, y] = px2(o.box), smells = o.stage === "serve", near = o.now[0] === o.want[0] && o.now[1] === o.want[1];
  spr("pkmouth" + (smells || o.stage === "cook" && !calm && (time * 3 & 3) === 0 ? 1 : 0), x, y + 12.6, { z: 2, w: 22, h: 14, m: 6 });
  spr("pkcard", x, y + 16.6, { m: 6, z: 34, k: o.here ? 1 : .6 });
  row(o.now[0], o.want[0], "pkbowl", "pkhole", 12, x, y + 16.7, 50);
  row(o.now[1], o.want[1], "pkheart", "pkgap", 10, x, y + 16.8, 38);
  if (near) light(x, y + 6, 40, 70, [1, .8, .45], .7);
  if (o.left) tagline(String(o.left), x + 27, y + 16.9, 37, o.left < 3 ? [1.4, .5, .4] : [1.2, .95, .55]);      // the turns it still cooks
}, tip(o, cx, cy) { if (!o.done && !o.here && o.pot[0] === cx && o.pot[1] === cy) return ["Where the pot goes", "The cook is not at it now. The cord calls him back."]; } };
}
