"use strict";
{ const P = KIN;
// The horn player. A horn that got up out of its case: the brass pipe is wound into its body, goes up behind the nape and opens over the head,
// and what it wears under it is the green felt it lay in. The mouthpiece stands off while it listens, and is at the dark when it plays.
// The red cord on the pipe swings a frame late, and the bell opens wider when it is glad.
PEOPLE.horn = { draw(g, f, P) {
  const { C, SH } = P, BR = P.R("#4a2814", "#8a5520", "#cf8f30", "#f2c24e", "#fff0a8"), FE = P.R("#0b2426", "#14443f", "#1f6a58", "#3d9676", "#7cc8a0"), RD = P.R("#5a1220", "#b02c34", "#ec5c4c"), { bob, foot } = P.gait(f), y = SH + bob, X = C - 1, glad = f === 2, late = [0, 1, -1, -1, 1][f];
  P.feet(g, { foot });
  P.over(g, () => P.coat(g, FE, { bob, top: 12, hem: 12, v: .8 }));
  // the pipe up behind the nape, three pixels thick, light on its outer side
  const by = SH - 8 + bob - (glad ? 2 : 0), bx = C - 2;
  P.over(g, () => { for (let j = by; j < y + 1; j++) { const u = j - by, a = Math.round(bx - 3 - 9 * Math.sin(Math.min(1, u / 6) * 1.571)); g.r(a, j, 4, 1, BR[2]); g.p(a, j, BR[4]); g.p(a + 1, j, BR[3]); g.p(a + 3, j, BR[1]); } });
  // the coil: one thick turn round the felt, and in the felt the three valves, where a coat has its buttons
  g.disc(X, y + 7, 9, 5, (x, j, a, b) => FE[a + b < -.3 ? 3 : a + b < .5 ? 2 : 1]);
  P.over(g, () => { const cy = y + 7; for (let j = -7; j <= 7; j++) for (let i = -11; i <= 11; i++) { const d = Math.hypot(i / 11.4, j / 7.5), e = Math.hypot(i / 8.4, j / 4.8); if (d > 1 || e <= 1) continue; const o = (1 - d) * 3.8, k = (-i / 11 - j / 7) * .5; g.p(X + i, cy + j, BR[o < .34 ? (k > .1 ? 4 : k > -.4 ? 3 : 2) : o < .7 ? (k > -.35 ? 3 : 2) : k > .2 ? 2 : 1]); } });
  for (const [i, j] of [[-7, 6], [-4, 8], [-1, 10]]) P.over(g, () => { g.r(X + i, y + j, 2, 1, BR[4]); g.r(X + i, y + j + 1, 2, 1, BR[2]); }, FE[0]);
  P.face(g, FE, { bob, eye: glad ? "glad" : 1 });
  // the bell: the rim, the dark in it, and the throat that stands on the head
  const w = glad ? 13 : 12;
  P.over(g, () => {
    [21, 18, 15, 12, 10, 9, 8].forEach((n, j) => { for (let i = 0; i < n; i++) { const u = i / (n - 1); g.p(bx - (n >> 1) + i, by - 5 + j, BR[u < .12 ? 4 : u < .42 ? 3 : u < .75 ? 2 : 1]); } });
    for (let j = -3; j <= 2; j++) for (let i = -w; i <= w; i++) { const d = Math.hypot(i / (w + .3), (j + .5) / 3), e = Math.hypot(i / (w - 1.6), (j + .5) / 2.1); if (d <= 1) g.p(bx + i, by - 7 + j, e <= 1 ? BR[0] : j < 0 ? BR[i < 4 ? 3 : 2] : BR[i < 2 ? 4 : 3]); }
  });
  // the cord: tied round the pipe, and a tassel
  P.over(g, () => { const x = C - 15, s = late; g.r(x, y - 1, 5, 2, RD[1]); g.r(x, y - 1, 2, 1, RD[2]); g.r(x + (s < 0 ? -1 : 0), y + 1, 1, 3, RD[1]); g.r(x - 1 + s, y + 4, 3, 2, RD[2]); g.r(x - 2 + s, y + 6, 5, 4, RD[2]); g.r(x + s, y + 7, 1, 3, RD[1]); g.r(x + 2 + s, y + 6, 1, 4, RD[1]); });
  // the lead pipe: off the top of the coil in front, and the mouthpiece on it looks at the dark. The hand rests on the felt, or holds the pipe to play
  const px = C + (glad ? 9 : 12), my = y - (glad ? 4 : 3);
  P.over(g, () => { g.line(X + 9, y + 3, px, my + 3, BR[2], 2); g.r(px, my + 1, 2, 3, BR[3]); g.r(px - 1, my, 3, 2, BR[3]); g.r(px - 3, my - 1, 2, 4, BR[4]); });
  P.arm(g, FE, glad ? C + 9 : X + 2, glad ? y : y + 4, { bob, from: C - 4, v: .8 });
} };
}
