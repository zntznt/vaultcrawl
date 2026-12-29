"use strict";
{ const P = KIN;
// The cook: a stockpot that got up. White enamel with a dark rim for a body, its lid for a hat, the kitchen cloth it was lifted with for sleeves and hood.
// The lid is never quite still: it comes down a frame after the rest, and what is under it lifts it when he is glad. The end of the cloth lags as well.
PEOPLE.cook = { draw(g, f, P) {
  const { C, SH, PAL } = P, EN = P.R("#6f6470", "#a3957f", "#d0bf98", "#eee0ba", "#fff6dc"), RIM = P.R("#18213a", "#263a5c", "#3f5f8c", "#7ea2c8"), CL = P.R("#3c0f1c", "#7a1f2a", "#b8382f", "#e0603f", "#f59a68"), Ir = PAL.iron, { bob, foot } = P.gait(f), y = SH + bob, X = C - 1, glad = f === 2;
  const row = (x, y, w, r, a, b) => { for (let i = 0; i < w; i++) g.p(x + i, y, r[i < a ? 3 : i < b ? 2 : 1]); };      // a rim, light to dark
  P.feet(g, { foot });
  // the handle behind: a loop one can take hold of
  g.r(X - 14, y + 4, 4, 2, RIM[3]); g.r(X - 15, y + 5, 2, 4, RIM[3]); g.r(X - 14, y + 8, 4, 2, RIM[2]);
  // shoulders, then the pot: rim, wall, foot
  g.body(X, y - 1, [10, 13, 14], CL, .2, .85);
  [20, 20, 20, 20, 20, 20, 20, 20, 20, 18, 16].forEach((w, j) => { for (let i = 0; i < w; i++) { const x = X - (w >> 1) + i, k = x - X + 10; g.p(x, y + 3 + j, EN[(k < 2 ? 3 : k < 5 ? 4 : k < 12 ? 3 : k < 16 ? 2 : 1) - ((j > 8 && k > 2) || j === 0 ? 1 : 0)]); } });
  row(X - 11, y + 1, 22, RIM, 9, 17); g.r(X - 11, y + 2, 22, 1, RIM[1]);
  P.face(g, CL, { bob, eye: glad ? "glad" : 1 });
  // the end of the cloth, out behind the nape and down over the rim
  P.over(g, () => { const a = f === 1 ? -1 : f === 3 ? -1 : 0, s = f === 3 ? -1 : f === 4 ? 1 : 0; g.r(X - 9, y - 4, 2, 2, CL[4]); g.r(X - 11, y - 3, 2, 2, CL[4]); g.r(X - 12 + s, y - 1 + a, 2, 2, CL[3]); g.r(X - 14 + s, y + 1 + a, 3, 1, CL[3]); g.r(X - 14 + s, y + 2 + a, 3, 1, EN[4]); });
  // the lid
  const ly = SH - 7 + (f > 2 ? bob : 0) - (glad ? 4 : 0);
  if (glad) { const puff = (x, y, a, b) => g.disc(x, y, a, b, (i, j, u, v) => EN[v > .45 ? 3 : 4]); g.r(X - 5, ly + 1, 12, 2, EN[3]); puff(X - 14, ly - 6, 2, 2); puff(X - 12, ly - 1, 5, 4); }
  P.over(g, () => { [12, 16, 18, 20].forEach((w, j) => { for (let i = 0; i < w; i++) { const k = X - (w >> 1) + i - X + 10; g.p(k + X - 10, ly - 5 + j, EN[j === 0 ? (k < 12 ? 4 : 3) : k < 3 ? 3 : k < 7 ? 4 : k < 12 ? 3 : k < 16 ? 2 : 1]); } }); row(X - 11, ly - 1, 22, RIM, 9, 17); g.r(X - 11, ly, 22, 1, RIM[1]); g.r(X - 1, ly - 6, 2, 1, RIM[1]); g.r(X - 3, ly - 8, 6, 2, CL[3]); g.r(X - 3, ly - 8, 3, 1, CL[4]); });
  // the ladle
  const hx = C + 9, hy = glad ? y - 2 : y + 6;
  P.over(g, () => { g.line(hx + 1, hy, hx + 5, hy - 5, Ir[4], 2); g.r(hx + 5, hy - 6, 7, 1, EN[4]); g.r(hx + 6, hy - 5, 5, 1, CL[3]); g.p(hx + 5, hy - 5, Ir[4]); g.p(hx + 11, hy - 5, Ir[3]); g.r(hx + 5, hy - 4, 3, 2, Ir[4]); g.r(hx + 8, hy - 4, 4, 2, Ir[3]); g.r(hx + 6, hy - 2, 5, 1, Ir[3]); g.r(hx + 7, hy - 1, 3, 1, Ir[2]); });
  P.arm(g, CL, hx, hy, { bob, from: C + 1 });
} };
}
