"use strict";
{ const P = KIN;
// The Keeper who has nothing for you today. It has got up out of the post that was never called for: a post sack turned over for a gown, with the blue
// stripe such sacks have, full and slumped behind; on its head the rack of pigeonholes, every one of them crammed
// but one, and that one is yours. What found no place lies on top, tied up and leaning. A label on a string comes a breath after.
{
  const SACK = P.R("#2e2430", "#644c48", "#977c60", "#c4aa7c", "#eedfae"), BLUE = P.R("#1f2c5c", "#34509a", "#5f86cc"), { C, SH, G, K, PAL, PAPER } = P, V = PAL.vellum;
  const NUT = P.R("#2a1622", "#4e2a2c", "#7c4636", "#ab6c48"), ROSE = P.R("#a8606a", "#d99a94"), SKY = P.R("#6d8fb4", "#a9c6d8");
  // w W paper, r R rose, s S pale blue, n N the wood, d the dark in a hole, b B string
  const INK = { w: V[3], W: V[5], v: V[4], r: ROSE[0], R: ROSE[1], s: SKY[0], S: SKY[1], n: NUT[1], N: NUT[2], M: NUT[3], d: NUT[0], b: BLUE[0], B: BLUE[1] };
  const RACK = [
    "MMMMMMMMMMMMMMMMMMMMn",
    ".MdddddNdddddNdddddn.",
    ".MWWWWdNdSSSSNdddddn.",
    ".MwwwwdNdssssNdddddn.",
    ".MWWWWWNWWWWWNdddddn.",
    ".MNNNNNNNNNNNNNNNNnn.",
    ".MdddddNdddddNdddddn.",
    ".MdRRRRNWWWWdNdWWWWn.",
    ".MdrrrrNwwwwdNdwwwwn.",
    ".MWWWWWNWWWWWNSSSSSn.",
    ".MNNNNNNNNNNNNNNNNnn."];
  const STACK = ["WWWWBWWWW....", "wwwwbwwwwv...", "..RRRBRRRRRRR"];
  // the back of the sack, from the shoulders to the floor: it is full, and it has sat down
  const BACK = [6, 6, 6, 6, 6, 6, 7, 7, 8, 9, 10, 11, 12, 12, 13, 13, 13, 13, 12, 12];
  const put = (g, rows, x, y) => rows.forEach((row, j) => [...row].forEach((d, i) => d !== "." && g.p(x + i, y + j, INK[d])));
  PEOPLE.keeper4 = { draw(g, f, P) {
    const at = f === 2, b = f === 1 || f === 4 ? 1 : 0, y = SH + b, hy = y - 7;
    // the sack, with the stripe such sacks have, and the corner of something in it
    P.over(g, () => { for (let j = 0; j <= G - y; j++) { const u = j / (G - y), x0 = C - BACK[j + b], x1 = Math.round(C + 4 + 3 * u), s0 = Math.round(C - 3 - 4 * u);
      for (let x = x0; x <= x1; x++) { const t = (x - x0) / (x1 - x0), n = t < .42 ? 3 : t < .8 ? 2 : 1, i = x - s0; g.p(x, y + j, j === G - y ? SACK[1] : j > 2 && i >= 0 && i < 3 ? BLUE[i ? 1 : 2] : x === x0 || (j > 9 && j < 12 && x < x0 + 2) ? SACK[4] : SACK[n]); } } });
    g.r(C - 11, G - 5, 4, 1, SACK[2]); g.r(C - 8, G - 5, 1, 3, SACK[2]);
    P.face(g, SACK, { bob: b, eye: at ? "glad" : 1 });
    // the stack on the rack leans
    P.over(g, () => put(g, STACK, C - 13, hy - 14));
    P.over(g, () => put(g, RACK, C - 12, hy - 10));
    // the label
    P.over(g, () => { const s = b; g.line(C - 13, hy - 1, C - 13 - s, hy + 3, V[4]); g.r(C - 15 - s, hy + 4, 4, 5, V[4]); g.r(C - 15 - s, hy + 4, 1, 5, V[5]); g.r(C - 14 - s, hy + 6, 2, 1, BLUE[1]); });
    // at it: the far hand feels about in the hole that is yours, and there is nothing in it
    if (at) P.arm(g, SACK, C + 5, hy - 8, { bob: b, from: C + 3, bend: 7, v: .62 });
    P.arm(g, SACK, C + 4, y + 10, { bob: b, from: C - 6, bend: -3 });
    P.office(g, C - 1, y + 2);
  } };
}
}
