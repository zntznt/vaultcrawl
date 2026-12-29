"use strict";
{ const P = KIN;
// The paper moon: the one cut out of card that hung before a painted night, for people to have their picture taken with. It got down. The night it hung
// in is the coat and hood, cut short in front and long behind; the moon goes round the head from behind, flat, with the pale edge of cut card, one horn
// over the brow and one under the chin. The red ribbon it hung by still trails from it, a frame late. It fills as it pulls: every phase is a figure
// of its own (folk_moon.js says which is shown), each with one more slice of card. PEOPLE.moon is the thin one, moonB its unprinted back.
{
const MO = P.R("#8c6844", "#cfa562", "#efcf82", "#fbe7a4", "#fffae0"), NIGHT = P.R("#0d1330", "#1a2450", "#2a3a78", "#40569f", "#6f8acb"), BACK = P.R("#1a2142", "#39456f", "#4d5b88", "#566596", "#a3b0d6"), RED = P.R("#5a0f1c", "#a81f30", "#e0414a", "#ff9a88");
const R = 11.6;
// how far it is laid in at each phase, i and j from its middle
const LAID = [(i, j) => Math.hypot(i - 6, j) >= 9.6, (i, j) => Math.hypot(i - 12, j) >= 12, (i, j) => i < .7 * Math.sqrt(R * R - j * j), () => true];
const has = (n, i, j) => Math.hypot(i, j) < R && (LAID[n](i, j) || n === 1 && LAID[0](i, j));
const draw = phase => (g, f) => {
  const { C, SH } = P, { bob, foot } = P.gait(f), y = SH + bob, X = C - 1, glad = f === 2, dark = phase === "B", n = dark ? 0 : phase, late = [0, 1, 0, 2, 1][f], cx = C - 3, cy = y - 7, r = dark ? BACK : MO;
  const cloth = (u, v, x, yy) => { const k = x - X + 9 + (yy - y) * .3; return [.95, .7, .5, .3][k < 3 ? 0 : k < 8 ? 1 : k < 13 ? 2 : 3]; };
  P.feet(g, { foot });
  // the ribbon, behind
  P.over(g, () => { for (let j = 0; j < 12; j++) { const x = cx - 12 - Math.round(j * .25 + late * j / 7), w = j > 9 ? 1 : 3; g.r(x, cy + j, w, 1, RED[2]); g.p(x + 2, cy + j, RED[1]); } });
  // the moon: flat, the light only on the edge of it, two marks. What is laid in is a tone darker, so the crescent stays to be seen
  const moon = (some, cut = P.over) => cut(g, () => { for (let j = -12; j <= 12; j++) for (let i = -12; i <= 12; i++) { if (!has(n, i, j) || some && !some(i, j)) continue; const edge = !(Math.hypot(i - 1, j - 1) < R - .4), low = !has(n, i, j + 2) && j > 0, mark = j > 0 && j < 4 && i > -11 && i < -7 || j > -8 && j < -5 && i > -7 && i < -3;
    g.p(cx + i, cy + j, r[!has(0, i, j) ? (edge && i + j < 0 ? 3 : 2) : edge && i + j < -3 ? 4 : low || mark ? 1 : 3], dark ? .1 : .42); } }); moon();
  // the coat goes over it: short in front, its tail behind comes to a point
  P.over(g, () => P.poly(g, [[X - 3, y + 1], [X + 4, y + 1], [X + 6, y + 9 - bob], [X + 1, y + 10 - bob], [X - 4, y + 14 - bob], [X - 12 - late, y + 15 - bob - (late >> 1)], [X - 8, y + 7], [X - 5, y + 2]], NIGHT, cloth));
  if (!glad) P.arm(g, NIGHT, C + 9, y + 7, { bob, v: .8 });
  moon((i, j) => j > 4 && has(0, i, j)); moon((i, j) => j === 4 && i < -2, (g, f) => f());      // the lower horn over the coat, under the chin, and no line where the two parts of it meet
  P.over(g, () => { g.disc(C - .5, y - 4, 7, 5, (x, yy) => yy < y - 5 && NIGHT[3]); P.face(g, NIGHT, { bob, eye: glad ? "glad" : 1 }); });
  if (glad) P.arm(g, NIGHT, C + 11, y - 3, { bob, v: .8, from: C + 3 });
};
PEOPLE.moon = { draw: draw(0) };
for (const n of [1, 2, 3, "B"]) Object.defineProperty(PEOPLE, "moon" + n, { value: { draw: draw(n) } });      // not counted among the people: only there when asked for by name
}
}
