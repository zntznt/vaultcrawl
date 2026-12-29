"use strict";
{ const P = KIN;
// The letter carrier. A letter that got up to deliver itself: red paper with square corners for a coat, its lower flap folded up in front,
// and the envelope on its head, sealed with red wax. When it is glad the envelope stands open. Its corners lift a frame late when it walks.
PEOPLE.post = { draw(g, f, P) {
  const { C, SH, PAL } = P, RED = P.R("#2a0c18", "#5e1526", "#982a32", "#cc4640", "#f07c56"), Br = PAL.brass, V = PAL.vellum, Wd = PAL.wood, { bob, foot } = P.gait(f), y = SH + bob, glad = f === 2, late = [0, -1, 0, 1, -1][f];
  // the bag hangs on the far side, behind the coat, and is always too full
  P.over(g, () => { g.r(C - 16, y + 1 - (late > 0), 5, 5, V[4]); g.r(C - 16, y + 1 - (late > 0), 5, 1, V[5]); });
  P.over(g, () => { g.r(C - 18, y + 5, 12, 8, Wd[3]); g.r(C - 18, y + 5, 12, 3, Wd[4]); g.r(C - 18, y + 5, 12, 1, Wd[5]); g.r(C - 17, y + 13, 10, 1, Wd[2]); g.r(C - 15, y + 7, 2, 2, Br[4]); });
  P.feet(g, { foot });
  P.over(g, () => { P.coat(g, RED, { bob, top: 14, hem: 17, v: .82 }); });
  for (let j = 7; j < 14 - bob; j++) { const w = Math.round((j - 7) * 1.3); for (let i = -w; i <= w; i++) g.p(C - 1 + i, y + j, i === -w ? RED[4] : i === w ? RED[1] : RED[3]); }
  P.over(g, () => g.line(C - 2, y + 1, C - 9, y + 6, Wd[4], 2), RED[1]);
  P.face(g, RED, { bob, eye: glad ? "glad" : 1 });
  // the envelope for a cap: its corners hang a little, and lift a frame late in a walk. Open, it shows its red lining
  const hx = C - 12, hy = y - 14, up = glad ? 5 : 0, sag = i => i < 3 ? (late < 0 ? 2 : late > 0 ? 0 : 1) : i > 17 ? (late > 0 ? 0 : 1) : 0;
  P.over(g, () => {
    for (let j = 0; j < up; j++) { const a = 2 + j * 2; for (let i = a; i < 21 - a; i++) g.p(hx + i, hy - 1 - j, j === up - 1 || i < a + 2 || i > 18 - a ? V[i < 12 ? 5 : 3] : RED[i < 12 ? 3 : 2]); }
    for (let i = 0; i < 21; i++) for (let j = 0; j < 8; j++) { const fold = 5 - (Math.abs(i - 10) >> 1); g.p(hx + i, hy + j + sag(i), glad && !j ? V[2] : !glad && j === fold ? V[2] : j === 7 || i === 20 ? V[3] : !glad && j < fold || !i ? V[5] : V[4]); }
  });
  if (!glad) { g.r(hx + 9, hy + 4, 3, 3, RED[3]); g.p(hx + 9, hy + 4, RED[4]); g.p(hx + 11, hy + 6, RED[1]); }
  // the near hand holds out a letter
  const ay = glad ? y - 4 : y + 5, lx = C + 9, ly = ay - 4;
  P.over(g, () => { g.r(lx, ly, 10, 7, V[4]); g.r(lx, ly, 10, 1, V[5]); g.r(lx, ly, 1, 7, V[5]); for (let i = 1; i < 4; i++) { g.p(lx + i, ly + i, V[2]); g.p(lx + 9 - i, ly + i, V[2]); } g.r(lx + 4, ly + 3, 2, 2, RED[3]); });
  P.arm(g, RED, C + 7, ay, { bob, v: .8 });
} };
}
