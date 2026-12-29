"use strict";
{ const P = KIN;
// The one with the cage. A birdcage of wicker that got up, with its night cloth drawn back to see out: its dome is the hat, its bars are the body, there is
// nobody in it, and so it carries a small one like itself, for whoever is found lying about. The cloth hangs down behind and its end comes a frame late.
PEOPLE.cage = { draw(g, f, P) {
  const { C, SH } = P, WI = P.R("#4a2a1c", "#8a5630", "#c48a44", "#e8bc68", "#fbe6a8"), CL = P.R("#0f2a34", "#174850", "#23706c", "#3f9c86", "#8ad0ac"), IN = rgb("#151a2e"), { bob, foot } = P.gait(f), y = SH + bob, X = C - 1, glad = f === 2, late = [0, 1, 0, 2, 1][f];
  const m = X - 1, hy = y - 7, tone = i => i < -2 ? 4 : i < 4 ? 3 : 2;      // m: the middle of it, hat and body; hy: the crown of the head
  P.feet(g, { foot });
  // the body: a round cage, straight up and down, dark inside, with a tray for a floor
  P.over(g, () => { for (let j = 1; j < 14 - bob; j++) for (let i = -8; i <= 8; i++) { const low = 13 - bob - j, bar = i % 4 === 0; g.p(m + i, y + j, j === 1 || low === 1 ? WI[tone(i)] : low === 0 ? WI[tone(i) - 2] : bar ? WI[tone(i)] : IN); } });
  // the night cloth: one sheet from the top of the hat to the heels, drawn back behind. Row 0 is the top of the dome
  const sheet = (from, to) => { for (let j = from; j < to; j++) { const d = j > 22 ? Math.round(late * (j - 22) / 6) : 0, a = m - ([2, 4, 6, 8, 9, 10][j] ?? (j < 22 ? 11 : 12)) - d, b = m - ([0, 1, 2, 3, 4, 4, 5, 5][j] ?? (j < 15 ? 6 : j < 17 ? 4 : j < 19 ? 5 : j < 26 ? 6 : 5)), w = b - a;
    for (let x = a; x <= b; x++) { const i = x - a; g.p(x, hy - 8 + j, j === 28 ? CL[i < w - 1 ? 4 : 3] : CL[i === 0 || j === 0 ? 4 : x === b || w > 3 && x === b - 3 ? 1 : x > b - 3 ? 2 : 3]); } } };
  P.over(g, () => sheet(4, 29));
  P.over(g, () => { g.r(m - 5, y - 1, 11, 1, CL[3]); g.r(m - 6, y, 13, 1, CL[3]); g.r(m + 2, y, 5, 1, CL[2]); }, CL[0]);
  P.face(g, CL, { bob, eye: glad ? "glad" : 1 });
  // the dome for a hat, as wide as the body, and the ring it hangs by
  P.over(g, () => {
    [5, 9, 13, 15, 17, 17, 17].forEach((w, j) => { const h = w >> 1; for (let i = -h; i <= h; i++) g.p(m + i, hy - 8 + j, j === 0 || [-1, -.5, 0, .5, 1].some(q => Math.round(q * h) === i) ? WI[tone(i)] : IN); });
    for (let i = -8; i <= 8; i++) { g.p(m + i, hy - 1, WI[tone(i)]); g.p(m + i, hy, WI[tone(i) - 2]); }
  });
  P.over(g, () => sheet(0, 10)); sheet(9, 12);
  P.over(g, () => { g.r(m - 1, hy - 11, 3, 1, WI[4]); g.r(m - 2, hy - 10, 1, 2, WI[4]); g.r(m + 2, hy - 10, 1, 2, WI[3]); g.r(m - 1, hy - 8, 3, 1, WI[3]); });
  // the small one, held out by its ring: 13 wide with its edge, which is the room folk_cage.js counts on
  const by = glad ? SH - 9 : f > 2 ? y - 1 : SH - 1, cx = C + 14, top = by + 4;
  P.over(g, () => { g.r(cx - 1, by + 2, 3, 2, WI[3]);
    for (let j = 0; j < 13; j++) { const h = [2, 4, 5][j] ?? 6; for (let i = -h; i <= h; i++) g.p(cx + i, top + j, j === 0 || i === -h || i === h || Math.abs(i) === 2 ? WI[i < 1 ? 4 : 3] : IN); }
    g.r(cx - 7, top + 13, 15, 1, WI[4]); g.r(cx - 7, top + 14, 15, 1, WI[2]); });
  P.arm(g, CL, cx - 1, by, { bob, from: C + 2, bend: 0, v: .75 });
} };
}
