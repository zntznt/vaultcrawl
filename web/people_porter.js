"use strict";
{ const P = KIN;
// The porter: a door that got up. Blue paint, a sunk panel, two strap hinges and a kick plate for a hem; on its head the padlock that kept it shut.
// The lock springs open when he shows the way. The ring with all the keys hangs from his hand and swings a frame late; when he points it slides up the arm.
PEOPLE.porter = { draw(g, f, P) {
  const { C, SH, K, PAL } = P, BL = P.R("#101c40", "#1f3a72", "#2f5fa6", "#4b8bcb", "#8cc4ea"), BR = P.R("#4a2412", "#96551f", "#d3902f", "#f3c450", "#fff0a8"), ST = P.R("#2a3442", "#5b6b7c", "#93a5b2", "#d3dfe2"), { bob, foot } = P.gait(f), y = SH + bob, X = C - 1, show = f === 2, late = [0, -1, 0, 1, -1][f];
  P.feet(g, { foot });
  // the leaf, and on the far side how thick it is
  const n = 15 - bob, x0 = X - 9;
  P.over(g, () => {
    g.r(x0, y, 15, n, BL[2]); g.r(x0, y, 15, 1, BL[4]); g.r(x0, y, 1, n, BL[4]); g.r(x0 + 15, y, 2, n, BL[1]);
    g.r(x0 + 5, y + 3, 8, 9 - bob, BL[3]); g.r(x0 + 5, y + 3, 7, 8 - bob, BL[1]); g.r(x0 + 6, y + 4, 6, 7 - bob, BL[2]);
    g.r(x0, y + n - 2, 15, 2, BR[2]); g.r(x0, y + n - 2, 5, 1, BR[3]); g.r(x0 + 15, y + n - 2, 2, 2, BR[1]);
  });
  for (const j of [2, 9]) P.over(g, () => { g.r(x0 - 2, y + j - 1, 2, 4, BR[3]); g.r(x0 - 2, y + j - 1, 1, 3, BR[4]); g.r(x0, y + j, 3, 2, BR[3]); g.r(x0, y + j + 1, 3, 1, BR[2]); }, BL[0]);
  P.face(g, BL, { bob, eye: 1 });
  // every key there is
  const hx = show ? C + 15 : C + 9, hy = show ? y : y + 2, rx = show ? C + 10 : hx + 2, ry = show ? y + 6 : hy + 5;
  const keys = () => {
    for (const [i, j, h, bit] of [[-2, 3, 7, -2], [2, 3, 9, 2]]) { const kx = rx + i + late, ky = ry + j; P.over(g, () => { g.r(kx, ky, 2, h, BR[3]); g.r(kx, ky, 1, h - 1, BR[4]); g.r(kx + bit, ky + h - 2, 2, 2, BR[2]); g.r(kx + bit, ky + h - 5, 2, 2, BR[3]); }); }
    P.over(g, () => { for (let j = -4; j <= 4; j++) for (let i = -4; i <= 4; i++) { const d = i * i + j * j; if (d > 9 && d < 21) g.p(rx + i, ry + j, ST[i + j < 1 ? 3 : 2]); } });
  };
  keys();
  if (!show) P.arm(g, BL, hx, hy, { bob, from: C, bend: 0, v: .75 });
  else { P.over(g, () => { g.r(C - 1, y + 1, 5, 3, BL[3]); g.r(C + 2, y, hx - C - 2, 3, BL[3]); g.r(C + 1, y, hx - C - 1, 1, BL[4]); g.r(C + 3, y + 2, hx - C - 3, 1, BL[2]); g.r(hx, y - 1, 3, 4, P.PAPER[4]); g.r(hx, y + 2, 3, 1, P.PAPER[2]); g.r(hx + 3, y, 4, 1, P.PAPER[4]); g.r(hx + 3, y + 1, 2, 1, P.PAPER[2]); }, BL[0]); P.face(g, BL, { bob }); }
  // the padlock
  const lx = X - 9, ly = y - 13, up = show ? 2 : 0, top = ly - 5 - up;
  P.over(g, () => {
    g.r(X - 6, top + 1, 2, 5 + up, ST[3]); g.r(X + 5, top + 1, 2, show ? 3 : 5, ST[1]); g.r(X - 5, top, 11, 2, ST[2]); g.r(X - 5, top, 7, 1, ST[3]);
    for (let j = 0; j < 7; j++) for (let i = 0; i < 19; i++) g.p(lx + i, ly + j, BR[j === 0 || i === 0 ? (i < 13 ? 4 : 3) : j === 6 || i > 16 ? 1 : i < 6 ? 3 : 2]);
  });
  g.r(X + 1, ly + 2, 3, 2, K); g.r(X + 2, ly + 4, 1, 2, K);
} };
}
