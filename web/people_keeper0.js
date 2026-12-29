"use strict";
// A Keeper with a crown of pens. It has got up out of the inkstand: a gown of green blotting paper that has drunk ink from the floor upwards,
// the inkwell itself on its head, and the pens still standing in it, nibs up. One of them is a quill, and its feather comes after.
{
  const BLOT = P.R("#1c2f35", "#38564f", "#648370", "#98b48f", "#d3dfb4"), INK = P.R("#12143a", "#232c74", "#3b52b4", "#8fabf0"), { C, SH, G, K, PAL, PAPER } = P, Br = PAL.brass, Wd = PAL.wood;
  // THE BRASS OF OFFICE, the same on every Keeper: the label off a drawer, a brass frame with the card in it, on the breast. x, y: its upper left corner. 7 by 6
  const office = (g, x, y) => P.over(g, () => { g.r(x, y, 7, 6, Br[3]); g.r(x, y, 7, 1, Br[4]); g.r(x, y, 1, 5, Br[4]); g.r(x + 1, y + 5, 6, 1, Br[2]); g.r(x + 1, y + 1, 5, 3, PAPER[4]); g.r(x + 2, y + 2, 3, 1, K); });
  const Ir = PAL.iron, ST = [Ir[1], Ir[3], P.R("#b9c6cc")[0], P.R("#eef3ee")[0]];
  // the pens standing in the well: steel nibs with their slits, wet at the point (i), and the ends of the holders (a, b, c)
  const PENS = [".......i.......", "......4k3......", ".i....4k3....i.", ".43...4k3...43.", ".4k3..433..4k3.", "..4k3.abc.4k3..", "..433.abc.433..", "..abc.abc.abc.."];
  const PLUME = ["..555.......", ".555554.....", "55544s54....", "55.555s54...", "5...555s54..", "....555s54..", ".....3.5s54.", "......555s4.", ".......335s.", "..........s."];
  // how high the ink has climbed, from the back of the gown to the front
  const TIDE = [3, 4, 4, 5, 7, 8, 8, 8, 7, 5, 4, 4, 4, 5, 6, 6, 5, 4, 3, 3, 3, 3];
  PEOPLE.keeper0 = { draw(g, f, P) {
    const at = f === 2, b = f === 1 || f === 4 ? 1 : 0, y = SH + b, hy = y - 7;
    // the gown: nearly straight in front, and behind it runs out over the floor
    for (let j = 0; j <= G - y; j++) { const u = j / (G - y), x0 = Math.round(C - 6 - 6 * Math.pow(u, 1.7)), x1 = Math.round(C + 4 + 3 * u), up = G - y - j;
      for (let x = x0; x <= x1; x++) { const t = (x - x0) / (x1 - x0), tide = TIDE[x - C + 13], n = t < .36 ? 3 : t < .76 ? 2 : 1;
        g.p(x, y + j, up < tide ? INK[n - 1] : up === tide ? BLOT[1] : x <= x0 + (j < 3 ? 1 : 0) ? BLOT[4] : BLOT[n]); } }
    P.face(g, BLOT, { bob: b, eye: at ? "glad" : 1 });
    // the quill, and its feather a breath behind
    P.over(g, () => PLUME.forEach((row, j) => [...row].forEach((d, i) => d !== "." && g.p(C - 19 + i + (j < 4 ? b : 0), hy - 11 + j, d === "s" ? PAPER[1] : PAPER[+d - 1]))));
    // the pens, and the well they stand in: a pale rim, and blue glass that widens to the brow
    P.over(g, () => PENS.forEach((row, j) => [...row].forEach((d, i) => d !== "." && !(at && i > 9) && g.p(C - 9 + i, hy - 11 + j, { k: K, i: INK[2], a: Wd[5], b: Wd[4], c: Wd[3] }[d] || ST[+d - 1]))));
    P.over(g, () => { g.r(C - 7, hy - 3, 11, 1, INK[3]); g.r(C - 8, hy - 2, 13, 1, INK[2]); g.r(C - 9, hy - 1, 15, 1, INK[2]); g.r(C - 9, hy, 16, 1, INK[1]); g.r(C, hy - 2, 5, 1, INK[1]); g.r(C + 2, hy - 1, 4, 1, INK[1]); g.r(C - 7, hy - 1, 2, 1, INK[3]); g.r(C - 6, hy - 2, 2, 1, INK[3]); });
    // at it: the far hand writes a line on the air
    if (at) { P.over(g, () => { for (let j = 0; j < 15; j++) { const x = C + 9 + (j >> 1), c = j < 10 ? [Wd[5], Wd[3]] : j < 13 ? [ST[3], ST[2]] : [j < 14 ? ST[2] : INK[2]]; c.forEach((q, i) => g.p(x + i, y - 11 + j, q)); } }); P.arm(g, BLOT, C + 11, y - 5, { bob: b, from: C + 1, bend: 1, v: .55 }); g.r(C + 16, y + 6, 2, 2, INK[2]); g.p(C + 16, y + 6, INK[3]); }
    // the near arm hangs, and the hand lies in front
    P.arm(g, BLOT, C + 4, y + 10, { bob: b, from: C - 6, bend: -3 });
    office(g, C - 1, y + 2);
  } };
}
