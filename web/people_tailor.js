"use strict";
{ const P = KIN;
// The tailor. A reel of thread that got up: two turned discs of wood, the thread wound between them for a coat, and a button for a hat.
// The red it sews with is the last of what is wound on it: it runs off the reel, sags, and goes through the eye of the needle in its hand. That slack lags a frame.
PEOPLE.tailor = { draw(g, f, P) {
  const { C, SH } = P, TH = P.R("#0c2a38", "#15505e", "#23808a", "#4db3ac", "#9fe0c8"), WO = P.R("#4a2a22", "#8a5636", "#c08a52", "#e6bd7c", "#fbe3ae"), RED = P.R("#4a0f1c", "#96222c", "#d2402f", "#f5835c", "#ffab84"), ST = P.R("#8fa3b4", "#e4eef2"), { bob, foot } = P.gait(f), y = SH + bob, X = C - 1, glad = f === 2, late = [0, -1, 0, 1, -1][f];
  // a disc of the reel: its upper face, its edge, its shade
  const disc = y0 => [18, 20, 20].forEach((m, j) => { for (let i = 0; i < m; i++) g.p(X - (m >> 1) + i, y0 + j, WO[j === 0 ? (i < 13 ? 4 : 3) : (i < 2 ? 4 : i < 11 ? 3 : i < 16 ? 2 : 1) - (j > 1 && i > 1 ? 1 : 0)]); });
  P.feet(g, { foot });
  P.over(g, () => disc(P.G - 8));
  // the thread, round and round, fuller in the middle: a light turn, its shade, and the dark between
  P.over(g, () => { for (let j = 0; j < 8 - bob; j++) { const w = j < 1 || j > 6 - bob ? 12 : 14, t = [1, 0, 2][j % 3]; for (let k = 7 - (w >> 1); k < 7 + (w >> 1); k++) g.p(X - 7 + k, y + 3 + j, TH[t > 1 ? (k < 9 ? 1 : 0) : (k < 2 ? 3 : k < 6 - t ? 4 : k < 11 - t ? 3 : 2) - t]); } });
  P.over(g, () => disc(y));
  P.face(g, TH, { bob, eye: glad ? "glad" : 1 });
  // the button, standing a little up: its edge, the rim, the dish and four holes
  const by = y - 16, bx = X - 10;
  P.over(g, () => { [10, 14, 18, 20, 20, 20, 20, 18, 14, 10].forEach((w, j) => { for (let i = 0; i < w; i++) { const x = X - (w >> 1) + i, a = (x - X + .5) / 7, b = (j - 4) / 3, d = a * a + b * b; g.p(x, by + j, RED[j > 7 || (j > 5 && (i < 1 || i > w - 2)) ? 0 : d < 1 ? 1 : (j < 1 || i < 2) && x < X + 4 ? 3 : 2]); } }); });
  for (const [a, b] of [[7, 2], [11, 2], [7, 5], [11, 5]]) g.r(bx + a, by + b, 2, 2, P.K);
  const hx = C + 9, hy = glad ? y - 3 : y + 5, ex = hx + 4, ey = hy - 9, low = y + 11 - late, line = (pts) => P.over(g, () => { for (let k = 0; k < pts.length - 1; k++) g.line(...pts[k], ...pts[k + 1], RED[2], 1); });
  // the slack of the thread from the reel down and round to the eye, and the needle, eye up
  line(glad ? [[X + 7, y + 8], [hx + 5, y + 9], [hx + 9, y + 5], [hx + 9, ey + 4], [ex + 4, ey + 2]] : [[X + 7, y + 8], [hx, low], [hx + 5, low], [hx + 9 + late, y + 7 - late], [hx + 9 + late, y + 1], [ex + 4, ey + 2]]);
  P.over(g, () => { g.line(ex, ey + 4, hx, hy + 10, ST[1], 1); g.line(ex + 1, ey + 4, hx + 1, hy + 6, ST[0], 1); g.r(ex - 1, ey, 4, 5, ST[1]); g.r(ex + 2, ey + 1, 1, 4, ST[0]); g.r(ex, ey + 1, 1, 3, P.K); });
  g.r(ex, ey + 2, 5, 1, RED[2]);
  P.arm(g, TH, hx, hy, { bob: bob + 1, from: C + 5, bend: 0, v: .95 });
} };
}
