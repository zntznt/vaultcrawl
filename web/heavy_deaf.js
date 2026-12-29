"use strict";
// Listening: how it looks, and its sign by the door. The rule is in web/heavy/deaf.py
{
// Two ears of folded paper, too big for it. Red and hanging about its sides like a shut coat: it has you, and nothing hurts it. Upright, they lean to what it hears instead.
// Where the noise was, a few arcs cut out of paper; thin ones where the next one is that it would turn to if you kept still.
const INK = Object.fromEntries(Object.entries({ p: "#f6ebc8", P: "#d5c194", q: "#a98f68", o: "#de7543", O: "#a94432", d: "#5e2321", k: "#1a1016", f: "#5f7f78", F: "#47625e", h: "#8fb0a4", s: "#c79a4b", S: "#8a6430" }).map(([k, v]) => [k, rgb(v)]));
const CUT = {
  ear: ["....kkk......", "...kpppk.....", "..kppPPPk....", "..kppPPPPk...", ".kppoooPPk...", ".kpooooOPPk..", ".kpooooOPPk..", ".kpooooOPPqk.", ".kpooooOPPqk.", ".kpooooOPPqk.", ".kPpoooOOPqk.", ".kPpooooOPqk.", "..kPpoooOPqk.", "..kPpoooOPqk.", "..kPPpooOPqk.", "...kPPooOPqk.", "...kPPpoOPk..", "....kPPoOPk..", "....kPPpPqk..", ".....kPPPqk..", ".....kPPPk...", "......kkk...."],
  arcs: [".....pppppp.....", "...pp......pp...", "..p...pppp...p..", ".p..pp....pp..p.", "....p......p....", "......pppp......", ".....p....p.....", "................"],
  felt: ["..hhhhhhhhhhhhhhhhhhhhhhhhhh..", ".hffffffffffffffffffffffffffF.", "hfffffffssffssffffffffffffffFF", "hffffffsppsSppsfffffffffffffFF", "hffffffspSksPSkffffffssfssffFF", "hffffffssSkssSkfffffspssspsfFF", "hffffffsSSksSSkfffffsSkssSkfFF", "hffffffksSkksSkfffffsSksSSkfFF", "hfffffffkkffkkffffffkkfkkkffFF", ".fFfFfFfFfFfFfFfFfFfFfFfFfFfF.", "..F.F.F.F.F.F.F.F.F.F.F.F.F..."],
};
MORE.sprites.push(make => { for (const [name, rows] of Object.entries(CUT)) make("df" + name, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INK[c], c === "k" ? 0 : .14)))); });
const RED = [1.35, .5, .3], GOLD = [1.35, 1.12, .6], DIM = [.6, .56, .48];
const arcs = (c, col, k, up) => { const [x, y] = px2(c); spr("dfarcs", x, y - 2, { m: 6, z: 8 + up, c: col.map(v => v * k), k: 1 }); };
MORE.heavy.deaf = {
  draw(o, x, y, ...rest) {
    if (o.asleep || !o.more) return; const { ear, you, next } = o.more, light = rest.at(-1), sway = calm ? 0 : Math.sin(time * 5);
    let lean = 0; if (ear) { const [X, Y] = px2(ear), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.max(2, Math.hypot(dx, dy) / 12 | 0); lean = Math.sign(Math.round(dx / T)) * 4;
      arcs(ear, you ? RED : GOLD, 1, calm ? 0 : 2 * Math.abs(sway)); light(X, Y + 4, 12, 44, you ? RED : GOLD, .3);
      if (n < 40) for (let i = 1; i < n; i++) spr({ w: 4, h: 3 }, x + dx * i / n, y + dy * i / n + 5, { m: 3, z: 2, c: you ? RED : GOLD, k: calm ? 1 : .6 + .6 * Math.max(0, Math.sin(time * 6 + i)) }); }
    if (you && next) arcs(next, DIM, 1.2, 0);
    for (const s of [-1, 1]) spr("dfear", x + s * (you ? 17 : 10) + (you ? 0 : lean), y + 3, { m: 6, z: you ? 14 : 32 + (s === Math.sign(lean) && !calm ? sway : 0), flip: s, ...(you ? { c: [1.05, .6, .48] } : {}) });
  },
  door(o, x, y) { spr("dffelt", x - 17, y + 8, { m: 6, c: [.95, .95, .95], k: .3 }); },      // to one side: you stand in front of the middle
};
}
