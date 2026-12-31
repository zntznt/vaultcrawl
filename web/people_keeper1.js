"use strict";
{ const P = KIN;
// The Keeper who lights the lamps. A candle that got up: the gown is wax that has run down to the floor and set there behind it, the stump
// with its flame stands on its head. On a rod it has a lamp of folded paper, which is dark, until you come: then it is lit from the flame.
{
  const WAX = P.R("#2f1d22", "#955a34", "#d79f50", "#f3dca0", "#fffbe2"), FIRE = P.R("#c8421e", "#f58a28", "#ffd257", "#fffbe0"), { C, SH, G, K, PAL } = P, Wd = PAL.wood;
  const COLD = P.R("#3c4a5e", "#74879a", "#a9bac0", "#dfe8e2"), LIT = P.R("#c04a22", "#f2862e", "#ffc650", "#fff3b4");
  const rows = (g, map, x, y, ink, glow = 0) => map.forEach((row, j) => [...row].forEach((d, i) => d !== "." && g.p(x + i, y + j, ink(d), glow)));
  const STUMP = [".5555555555...", "55433333333554", "54555555555443", "54444444444332", "54444444444332", "44444444443332", "4443444443322.", "444.344......."];
  const FLAME = [["..2...", "..22..", ".232..", ".2332.", "223432", "234432", ".2442."], ["...2..", "..22..", "..232.", ".2332.", "223432", "234432", ".2442."]];
  // paper folded like a bellows, between two lids of wood
  const LAMP = ["....k....", "..kkkkk..", ".4443332.", "444433322", ".2222221.", "444433322", ".2222221.", "444433322", ".3333221.", "..kkkkk.."];
  // where the wax stopped running, on the gown from the back to the front
  const RUN = [8, 11, 12, 11, 7, 6, 7, 14, 15, 14, 10, 9, 10];
  PEOPLE.keeper1 = { draw(g, f, P) {
    const at = f === 2, b = f === 1 || f === 4 ? 1 : 0, y = SH + b, hy = y - 7;
    // the rod is behind, with the lamp at its end
    const tx = C + 16, ty = y - (at ? 6 : 1), lx = tx - 4 - (at ? 0 : b), ly = ty + 2 - (at ? 0 : b);
    P.over(g, () => { g.line(C + 7, y + (at ? 6 : 8), tx, ty, [Wd[3], Wd[5]], 2); g.r(tx, ty + 1, 1, 2, Wd[4]); });
    P.over(g, () => rows(g, LAMP, lx, ly, d => d === "k" ? Wd[2] : (at ? LIT : COLD)[+d - 1], at ? 1.1 : 0));
    // the gown: a straight candle, and the pool it stands in
    for (let j = 0; j <= G - y; j++) { const up = G - y - j, pool = [9, 10, 9, 5, 2, 1][up] || 0, x0 = C - 8 - pool, x1 = C + 4 + ([3, 3, 2, 1][up] || 0);
      for (let x = x0; x <= x1; x++) { const i = x - C + 8, r = RUN[i] ?? 0, t = (x - x0) / (x1 - x0); g.p(x, y + j, up < 6 && x < C - 8 + [0, 6, 4, 2, 1, 0][up] ? WAX[up === 0 ? 2 : up > 1 && x < C - 8 && (up > 2 || x < C - 13) ? 4 : 3] : i >= 0 && j === r ? WAX[1] : j < r ? WAX[i < 2 || i === 7 && j > 8 ? 4 : i < 10 ? 3 : 2] : WAX[i < 10 ? 2 : 1]); } }
    P.face(g, WAX, { bob: b, eye: at ? "glad" : 1 });
    P.over(g, () => rows(g, STUMP, C - 9, hy - 6, d => WAX[+d - 1]));
    g.r(C - 2, hy - 8, 1, 3, K);
    P.over(g, () => rows(g, FLAME[b], C - 5, hy - 14, d => FIRE[+d - 1], 1.2), FIRE[0]);
    P.arm(g, WAX, C + 7, y + (at ? 5 : 7), { bob: b, from: C - 4, bend: -2, v: .5 });
    P.office(g, C - 1, y + 2);
  } };
}
}
