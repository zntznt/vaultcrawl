"use strict";
// The postman. The pattern for the other sixteen: what is his, and nothing of what is everybody's.
PEOPLE.post = { draw(g, f, P) {
  const { C, SH, G, PAL } = P, RED = P.R("#2a0c18", "#561424", "#8c2430", "#c23e3c", "#e8714e"), Br = PAL.brass, V = PAL.vellum, Wd = PAL.wood, { bob, foot } = P.gait(f), y = SH + bob;
  P.feet(g, { foot }); P.coat(g, RED, { bob });
  for (let j = 3; j < 12; j += 3) g.p(C + 3, y + j, Br[4]);
  P.over(g, () => { P.poly(g, [[C - 11, y + 7], [C - 1, y + 7], [C - 1, y + 14], [C - 11, y + 14]], Wd, (u, v) => .9 - v * .4); g.r(C - 11, y + 7, 11, 3, Wd[4]); g.p(C - 6, y + 10, Br[4]); });
  g.r(C - 9, y + 4, 4, 3, V[5]); g.r(C - 5, y + 5, 4, 2, V[4]); g.line(C - 6, y + 7, C + 3, y + 1, Wd[2]);
  P.face(g, RED, { bob, eye: f === 2 ? "glad" : 1 });
  P.over(g, () => { g.body(C - 1, y - 12, [12, 14, 15, 15], RED, .2, .9); g.r(C - 9, y - 8, 18, 2, PAL.iron[1]); g.r(C - 1, y - 11, 3, 3, Br[4]); });
  f === 2 ? (P.arm(g, RED, C + 9, y - 6, { bob }), g.r(C + 8, y - 12, 8, 6, V[5]), g.line(C + 8, y - 12, C + 12, y - 9, V[2]), g.line(C + 12, y - 9, C + 15, y - 12, V[2])) : P.arm(g, RED, C + 6, y + 7, { bob });
} };
