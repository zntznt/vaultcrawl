"use strict";
{ const P = KIN;
// A Keeper with a crown of pens. It has got up out of the inkstand: a gown of green blotting paper that has drunk ink from the floor upwards,
// the glass inkwell itself on its head, half full, and the pens still standing in it, nibs up. One of them is a quill, and its feather comes after.
{
  const BLOT = P.R("#1c2f35", "#38564f", "#648370", "#98b48f", "#d3dfb4"), INK = P.R("#12143a", "#232c74", "#3b52b4", "#8fabf0"), { C, SH, G, K, PAL, PAPER } = P, Br = PAL.brass, Wd = PAL.wood;
  const Ir = PAL.iron, ST = [Ir[1], Ir[3], P.R("#b9c6cc")[0], P.R("#eef3ee")[0]];
  // the pens standing in the well: steel nibs with their slits, wet at the point (i)
  const PENS = [".......i.......", "......4k3......", ".i....4k3....i.", ".43...4k3...43.", ".4k3..433..4k3.", "..4k3.4k3.4k3..", "..433.433.433.."];
  const PLUME = ["...5555.......", ".55555555.....", "5555ssss554...", "555s5554ssss..", "55s44334.44sss", "55............", ".5............"];
  // the well: a lip and a neck, square shoulders, walls of pale glass (1 to 3), full of ink (a, b, c), a thick foot. It stands on the head and leaves the face free
  const GLASS = P.R("#6f9fb0", "#a9d2d6", "#ecf8ee"), WELL = ["...33333321...", "....222211....", ".33aaabbbbc21.", "33aabbbbbbbc21", "3aabbbbbbbccc1", "3abbbbbbbbccc1", "33333332222211"];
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
    P.over(g, () => PLUME.forEach((row, j) => [...row].forEach((d, i) => d !== "." && g.p(C - 21 + i + (j < 2 ? b : 0), hy - 10 + j, d === "s" ? PAPER[1] : PAPER[+d - 1]))));
    // the pens, and the well they stand in
    P.over(g, () => PENS.forEach((row, j) => [...row].forEach((d, i) => d !== "." && !(at && i > 9) && g.p(C - 9 + i, hy - 13 + j, { k: K, i: INK[2] }[d] || ST[+d - 1]))));
    P.over(g, () => WELL.forEach((row, j) => [...row].forEach((d, i) => d !== "." && g.p(C - 8 + i, hy - 6 + j, { a: INK[3], b: INK[2], c: INK[1] }[d] || GLASS[+d - 1]))));
    // at it: the far hand writes a line on the air
    if (at) { P.over(g, () => { for (let j = 0; j < 15; j++) { const x = C + 9 + (j >> 1), c = j < 10 ? [Wd[5], Wd[3]] : j < 13 ? [ST[3], ST[2]] : [j < 14 ? ST[2] : INK[2]]; c.forEach((q, i) => g.p(x + i, y - 11 + j, q)); } }); P.arm(g, BLOT, C + 11, y - 5, { bob: b, from: C + 1, bend: 1, v: .55 }); g.r(C + 16, y + 6, 2, 2, INK[2]); g.p(C + 16, y + 6, INK[3]); }
    // the near arm hangs, and the hand lies in front
    P.arm(g, BLOT, C + 4, y + 10, { bob: b, from: C - 6, bend: -3 });
    P.office(g, C - 1, y + 2);
  } };
}
}
