"use strict";
{ const P = KIN;
// The two in one coat are the pencil that is red at one end and blue at the other, the one for marking what is right and what is wrong. Each has
// a sharpened end for a hat, and where red and blue go over each other it is plum: that is the coat.
// Blue stands behind and looks at you; red goes in front and is fond of everybody. When the one breathes in the other breathes out, and they are never in step.
{
const RED = P.R("#3a0d18", "#7a1a28", "#b82e32", "#e4553f", "#ff9468"), BLUE = P.R("#0f1c46", "#1c3a7c", "#2c62b4", "#4c94dc", "#9ad0f6"), PLUM = P.R("#1c1030", "#34204e", "#4e3270", "#6e4a94", "#9a74bc");
const WOOD = P.R("#a06a3c", "#d09a60", "#ecca90", "#fbeac0"), PALE = rgb("#f6ebc8"), WIDE = [3, 3, 5, 5, 7, 7, 9, 11, 11, 11, 11, 11];
const hood = r => [r[0], r[1], r[2], r[2], r[2]];
// a sharpened end, upright: a blunt lead, a short cone of bare wood, and the straight shaft, of which three flat sides are seen, with the scalloped edge
// the sharpener leaves. mx, y: the middle of its lowest row
const point = (g, mx, y, r) => P.over(g, () => WIDE.forEach((w, j) => { const x0 = Math.round(mx) - (w >> 1); for (let i = 0; i < w; i++) { const side = w > 9 ? (i < 3 ? 0 : i < 8 ? 1 : 2) : i < w * .3 ? 0 : i < w * .7 ? 1 : 2;
  g.p(x0 + i, y - 11 + j, j < 3 ? r[i ? 2 : 3] : j < 7 || j === 7 && [1, 4, 5, 6, 9].includes(i) ? WOOD[3 - side] : r[[4, 2, 1][side]]); } }));

// who: "both", or the one that is left; lone: it wears all of the coat, and the other half of it is empty
const draw = (who, lone) => (g, f) => { const { C, SH, PAL } = P, Br = PAL.brass, both = who === "both", all = both || lone, glad = f === 2, walk = f > 2, red = who !== "blue", blue = who !== "red";
  const bob = walk ? -1 : 0, bR = bob + (f === 1 || both && f === 3 ? 1 : 0), bB = both ? bob + (f === 1 || f === 3 ? 0 : 1) : bR, foot = f === 3 ? 1 : f === 4 ? -1 : 0, lag = f === 1 ? 1 : f === 3 ? 2 : f === 4 ? 3 : 0;      // lag: how far the tail of the coat is still behind
  const off = all ? 0 : red ? -5 : 5, y = SH + bob, n = 14 - bob, m = C - 1, XB = C - 7 + off, XR = C + 4 + off;
  if (blue) P.feet(g, { foot: -foot * .6, x: XB }); if (red) P.feet(g, { foot: foot * .6, x: XR });
  // the coat: the blue one's half and the red one's half, each with a hem of its own colour. An empty half hangs from the shoulder it still has
  for (const left of [true, false]) { const mine = left ? blue : red; if (!mine && !lone) continue; const s = left ? -1 : 1, hem = left ? BLUE : RED;
    for (let k = 0; k < (left ? 15 : 13); k++) { const x = left ? m - 1 - k : m + k, from = mine ? Math.max(0, (k - 8) * 3) : 1 + Math.round(k * k / 14), to = mine ? n : n + Math.round(k / 5);
      for (let j = from; j < to; j++) { if (k > (mine ? 8 : 6) + j / 4 + (left && j > 7 ? lag * (j - 7) / 6 : 0)) continue; g.p(x + off, y + j, !all && (k === 0 || k === 1 && j % 5 < 2) ? PALE : j === to - 1 ? hem[mine ? 2 : 1] : PLUM[mine ? (left ? (k > 7 ? 4 : k > 4 ? 3 : 2) : k < 2 ? 3 : k < 7 ? 2 : 1) : (k % 4 === 3 ? 0 : left ? 2 : 1)]); } } }
  if (all) for (let j = 1; j < n; j++) { g.p(m, y + j, PLUM[0]); if (j % 4 === 2 && j < n - 2) g.r(m + 1, y + j, 2, 2, Br[4]); }
  if (blue) { P.face(g, hood(BLUE), { bob: bB, x: XB - C + 1, view: "f", eye: glad ? 0 : 1 }); point(g, XB, SH - 7 + bB, BLUE); }
  if (red) { P.over(g, () => P.face(g, hood(RED), { bob: bR, x: XR - C + 1, eye: glad ? "glad" : 1 })); point(g, XR, SH - 7 + bR, RED); }
  if (red) glad ? P.arm(g, PLUM, XR + 9, y - 6, { bob, from: XR }) : P.arm(g, PLUM, XR + 7, y + 7, { bob, from: XR });
  if (blue) P.arm(g, PLUM, XB + (all ? 2 : 0), y + 7, { bob, from: XB - 2, bend: -2 });
};
PEOPLE.twins = { draw: draw("both") };
// apart, each is a figure of its own (folk_twins.js puts them in the atlas). Not counted among the people: they are only there when asked for by name
for (const who of ["red", "blue"]) for (const lone of [false, true]) Object.defineProperty(PEOPLE, "twin" + who + (lone ? "L" : ""), { value: { draw: draw(who, lone) } });
}
}
