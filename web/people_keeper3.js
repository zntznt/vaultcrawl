"use strict";
{ const P = KIN;
// The Keeper who knits. It has got up out of its own knitting: a ball of wool for a hat, the thread runs down from it to the needles,
// and what has come of it so far lies folded under it for a seat, with the end where it began still running out over the floor.
{
  const WOOL = P.R("#3a1230", "#6d2148", "#a93a64", "#d4688a", "#f2aeb4"), { C, SH, G, K, PAL, PAPER } = P, Wd = PAL.wood, CREAM = [PAPER[1], PAPER[1], PAPER[2], PAPER[3], PAPER[4]];
  // the ball: the last turns lie slantwise over the ones before
  const BALL = [".....55444.....", "...554442433...", "..55424432433..", ".5542443244323.", ".5424432443243.", "442443244324332", "424432443243322", "222224432433221", ".5544222233221.", ".4433344322211.", "..33322233221..", "....2222211...."];
  // a stretch of the long one: it goes from rose to cream and back, n counts along it
  const row = n => ((n % 8) + 8) % 8 < 5 ? WOOL : CREAM;
  PEOPLE.keeper3 = { draw(g, f, P) {
    const at = f === 2, b = f === 1 || f === 4 ? 1 : 0, y = SH + 2 + b, hy = y - 7, px = C + (at ? 11 : 10), py = at ? y - 3 : y + 6;
    // the seat: a fold of it, and under that the end with its fringe, which lies where it lies
    for (const [x0, x1, y0, n] of [[C - 18, C + 6, G - 2, 1], [C - 13, C + 4, G - 6, 4]]) P.over(g, () => { for (let x = x0; x <= x1; x++) for (let j = 0; j < 3; j++) if (y0 === G - 2 || x > x0 || j === 1) g.p(x, y0 + j, (x > C - 3 + (n === 1 ? 6 : 0) ? WOOL : row(x - C + n))[3 - j]); });
    for (const j of [0, 2]) g.r(C - 21, G - 2 + j, 3, 1, PAPER[3]);
    // a needle that is not wanted just now, through the ball
    P.over(g, () => { g.line(C - 13, hy - 9, C + 8, hy - 6, [Wd[5]], 1); g.r(C - 14, hy - 10, 2, 3, PAPER[4]); });
    // the gown, sitting: back, lap, and down over the knees
    P.over(g, () => P.poly(g, [[C - 6, y], [C + 3, y], [C + 5, y + 6], [C + 10, y + 7], [C + 12, G - 6], [C + 12, G + 1], [C + 5, G + 1], [C + 3, G - 7], [C - 10, G - 7], [C - 9, y + 5]], WOOL, (u, v) => u < .12 ? .9 : u < .42 ? .55 : .32));
    P.face(g, WOOL, { bob: b, y: 2, eye: at ? "glad" : 1 });
    P.over(g, () => BALL.forEach((r, j) => [...r].forEach((d, i) => d !== "." && g.p(C - 9 + i, hy - 11 + j, WOOL[+d - 1]))));
    // the piece it is at: from the needle over the knees, and on over the floor
    P.over(g, () => { for (let x = px - 1; x <= C + 21; x++) for (let j = 0; j < 3; j++) if (x < C + 21 || j) g.p(x, G - 2 + j, row(x - px + 5)[3 - j]); });
    P.over(g, () => { for (let j = 0; j < G - 2 - py; j++) for (let i = 0; i < 7; i++) g.p(px + i + (at ? Math.round(.5 + .6 * Math.sin(j * .5)) : j > 3 && !b ? 1 : 0), py + j, row(G - py - j + (i > 1 && i < 5 ? 1 : 0))[i < 1 ? 4 : i < 5 ? 3 : 2]); });
    // the needles, and the thread that comes down to them
    if (at) g.line(C + 6, hy - 3, px + 2, py - 2, [WOOL[4]], 1); else { g.line(C + 6, hy - 2, C + 10 + b, hy + 4, [WOOL[4]], 1); g.line(C + 10 + b, hy + 4, px + 2, py - 2, [WOOL[4]], 1); }
    P.over(g, () => { g.line(px - 2, py, px + 9, py - 1, [Wd[5]], 1); g.r(px + 9, py - 2, 2, 3, PAPER[4]); if (!at) { g.line(px, py + 2, px + 7, py - 5, [Wd[5]], 1); g.r(px + 7, py - 7, 2, 2, PAPER[4]); } });
    // the arm goes round under the brass
    P.over(g, () => { const c = [WOOL[1], WOOL[2], WOOL[3]], ey = y + 8; g.line(C - 5, y + 3, C - 1, ey, c, 3); g.line(C - 1, ey, px - 2, at ? py + 3 : py + 1, c, 3); g.r(px - 2, py, 3, 3, PAPER[4]); g.p(px, py + 2, PAPER[2]); g.p(px - 2, py + 2, PAPER[2]); }, WOOL[0]);
    P.office(g, C - 1, y + 1);
  } };
}
}
