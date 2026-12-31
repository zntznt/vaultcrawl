"use strict";
{ const P = KIN;
// The diver: a copper diving helmet that got up from the sea floor and thinks it is still down there. The round helmet is nearly half of it, the
// suit is only the canvas that hung on its collar. Nobody screwed its hose on to anything: the end swings behind, a frame late.
// In its hand a glass float in a net, the first thing it ever brought in. When it is glad it holds that up, and air comes out at the top.
PEOPLE.diver = { draw(g, f, P) {
  const { C, SH, PAL } = P, CU = P.R("#2e131d", "#632a22", "#97472a", "#c96f36", "#f0a55c", "#ffdc9c"), CV = P.R("#1b2634", "#2f4552", "#4d6b72", "#7a9892", "#b3c7b0"), SEA = P.R("#0f3a44", "#1f6f74", "#45b0a4", "#a6ecd2"), RO = P.R("#3a2620", "#7a5636", "#c49a62", "#ecd09a");
  const { bob, foot } = P.gait(f), y = SH + bob, X = C - 1, glad = f === 2, late = [0, 1, -1, -1, 1][f];
  // the hose, out of the back of the helmet, over and down behind: a rib at every fourth row
  const sag = b => b > 5 ? late : b > 1 && late > 0 ? 1 : 0;
  P.over(g, () => { g.r(X - 15, y - 10, 7, 4, RO[1]); g.r(X - 15, y - 10, 7, 1, RO[2]); g.r(X - 12, y - 9, 1, 3, RO[0]);
    for (let b = -9; b < 8; b++) { const a = X - (b < -8 ? 16 : 17) + sag(b), rib = (b + 9) % 4 === 3; g.r(a, b + y, b < -8 ? 3 : 4, 1, RO[rib ? 0 : 1]); if (!rib) g.p(a, b + y, RO[2]); } });
  P.over(g, () => { const a = X - 17 + late; g.r(a, y + 8, 4, 2, CU[3]); g.r(a, y + 8, 2, 2, CU[4]); g.r(a - 1, y + 10, 6, 1, CU[2]); g.r(a - 1, y + 10, 3, 1, CU[4]); });
  P.feet(g, { foot, sole: [CU[0], CU[1], CU[1], CU[2], CU[3], CU[4]] });
  // the suit: a sack of canvas, gathered in at the hem
  P.over(g, () => [15, 16, 17, 18, 18, 18, 18, 17, 15].forEach((w, j) => { for (let i = 0; i < w; i++) { const k = i / w; g.p(X - (w >> 1) + i, y + 5 + j - (bob > 0 && j > 6 ? 1 : 0), CV[(k < .12 ? 4 : k < .5 ? 3 : k < .8 ? 2 : 1) - (j === 8 ? 1 : 0)]); } }));
  // the helmet
  P.over(g, () => {
    g.r(X - 2, y - 17, 5, 3, CU[2]); g.r(X - 2, y - 17, 5, 1, CU[4]); g.r(X - 2, y - 16, 2, 2, CU[3]);
    g.disc(X, y - 5, 11, 10, (x, j, a, b) => { const d = a * .75 + b * .75; return CU[d < -.62 ? 4 : d < -.1 ? 3 : d < .5 ? 2 : 1]; });
    g.r(X - 6, y - 12, 3, 1, CU[5]); g.r(X - 7, y - 11, 2, 1, CU[5]);
  });
  P.over(g, () => { g.r(X - 10, y + 3, 21, 3, CU[2]); g.r(X - 10, y + 3, 14, 1, CU[4]); g.r(X + 4, y + 3, 7, 1, CU[3]); g.r(X + 6, y + 4, 5, 2, CU[1]); for (let i = 0; i < 4; i++) g.r(X - 8 + i * 5, y + 4, 2, 1, CU[i > 2 ? 3 : 5]); });
  // the window: a bright ring round the dark
  P.over(g, () => g.disc(C, y - 4, 7.4, 5.4, (x, j, a, b) => CU[a + b < -.1 ? 5 : a + b < .7 ? 4 : 3]), CU[0]);
  P.face(g, CU, { bob, eye: glad ? "glad" : 1, hood: 0 });
  // the float in its net, on a short cord
  const hx = C + (glad ? 11 : 9), hy = glad ? y - 2 : y + 8, fx = hx + 4 + (glad || late < 0 ? 0 : late), fy = glad ? hy - 7 : hy + 5;
  P.over(g, () => { g.line(hx + 1, hy + 1, fx, fy, RO[2]); g.disc(fx, fy, 4, 4, (x, j, a, b) => SEA[a + b < -.7 ? 3 : a + b < .35 ? 2 : 1], .25); g.line(fx - 3, fy + 2, fx + 2, fy - 3, RO[2]); g.line(fx - 2, fy - 3, fx + 3, fy + 2, RO[2]); });
  P.arm(g, CV, hx, hy, { bob: bob + (glad ? 5 : 6), from: C + 1, bend: glad ? 2 : -1, v: .75 });
  if (glad) P.over(g, () => { g.r(X - 7, y - 21, 5, 3, SEA[2]); g.r(X - 6, y - 22, 3, 5, SEA[2]); g.r(X - 6, y - 21, 2, 2, SEA[3]); g.r(X, y - 22, 2, 2, SEA[3]); });
} };
}
