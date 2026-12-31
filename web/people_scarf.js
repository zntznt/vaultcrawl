"use strict";
{ const P = KIN;
// The little one: a scarf that got up. One long scarf of yellow wool with red bands, over the head, down the back and twice about the middle,
// and there is more of it than of anybody inside: the rest lies out behind over the floor. A head smaller than the others, the same face.
// The end of it lags a frame. Glad, the other end is waved. "scarfhurt" is torn; "scarftow" has the long end on what it drags, and folk_scarf.js draws that.
{
const Y = P.R("#4a2412", "#9a5a1c", "#d8922e", "#f3c04a", "#ffe594"), D = P.R("#3c0e1a", "#741c28", "#a92c30", "#d64a3c", "#f0805a");
const draw = kind => (g, f, P) => {
  const { C, K } = P, { bob, foot } = P.gait(f), X = C - 1, b = bob + 6, y = P.SH + b, glad = f === 2, torn = kind === "hurt", walk = f > 2;
  // a length of it, column by column: top(n) and h(n) where it runs, red(n) whether a band is there. The bands lean, as it is wound and not stacked
  const wool = (x, dir, len, top, h, red, tone = 0, lean = 1) => { for (let n = 0; n < len; n++) { const t = top(n), H = h(n); for (let j = 0; j < H; j++) g.p(x + n * dir, t + j, (red(n + ((j + 1) / 3 | 0) * lean) ? D : Y)[Math.max(1, (j === 0 ? 4 : j >= H - 1 ? 2 : 3) - tone)]); } };
  const band = (a, every = 9, w = 3) => n => ((n + a) % every + every) % every < w, ends = (n, len, k) => n < 1 || n > len - 2 ? k : 0;
  // the long end, out behind. On the floor when it stands, in the air when it runs. Torn, it hangs together by one thread
  if (kind !== "tow") { const L = 18, s = f === 3 ? 0 : 2.2, low = [0, 0, 1, 2, 3, 4, 5, 6, 6, 7, 7, 7, 7, 7, 7, 7, 7, 7], x = X - 9;
    const t = n => walk ? y + 1 + Math.round(n * .12 + Math.sin(n * .4 + s) * 1.6) : y + 1 - bob + low[n] + (n < 6 ? bob : 0) - (f === 1 && n > 12 || glad && n > 10 ? 1 : 0) - (glad && n > 13 ? 1 : 0), h = n => !walk && n > 1 && n < 7 ? 7 : 6, red = n => n > 3 && n < 7 || n > 12 && n < 16;
    const part = (n0, n1) => wool(x - n0, -1, n1 - n0, n => t(n + n0), n => h(n + n0), n => red(n + n0), 0, 0);
    const end = () => { part(torn ? 12 : 0, L); for (let j = 0; j < 6; j += 2) g.r(x - L - 1, t(L - 1) + j, 2, 1, D[3]); };
    if (torn) { P.over(g, () => { part(0, 7); g.r(x - 7, t(7) + 1, 1, 2, Y[3]); g.p(x - 7, t(7) + 5, Y[2]); }); P.over(g, () => { end(); g.r(x - 11, t(12), 1, 2, Y[4]); g.p(x - 11, t(12) + 4, Y[2]); }); for (const [n, j] of [[8, 3], [9, 4], [10, 4]]) g.p(x - n, t(n) + j, D[3]); } else P.over(g, end); }
  P.feet(g, { foot });
  // twice about the middle, the upper turn over the lower
  P.over(g, () => wool(X - 8, 1, 17, n => y + 5 - (n > 8 ? 1 : 0) + ends(n, 17, 1), n => 6 - bob - (walk ? 2 : 0) - ends(n, 17, 2) + (n > 8 ? 1 : 0), band(1), 1));
  P.face(g, Y, { bob: b, eye: glad ? "glad" : torn ? 3 : 1 });
  // down the back, then round the neck
  P.over(g, () => { g.r(X - 10, y - 7, 5, 8, Y[3]); g.r(X - 10, y - 7, 1, 8, Y[4]); g.r(X - 6, y - 7, 1, 8, Y[2]); }); g.p(X - 4, y - 2, K); g.p(X - 4, y - 1, K);
  P.over(g, () => wool(X - 10, 1, 20, n => y - (n > 9 ? 1 : 0) + ends(n, 20, 1), n => 6 - ends(n, 20, 2), band(6)));
  // over the head
  P.over(g, () => wool(X - 10, 1, 18, n => y - 11 + ends(n, 18, 1) + (n < 5 ? 1 : 0), n => 5 - (n > 16 ? 1 : 0), band(3)));
  const hx = C + 8, hy = glad ? y - 5 : y + 4;
  if (glad) { P.over(g, () => { for (let j = 0; j < 10; j++) for (let i = 0; i < 5; i++) g.p(hx + 2 + i, hy + 1 + j, (j > 5 && j < 8 ? D : Y)[i < 1 ? 4 : i > 3 ? 2 : 3]); for (const i of [0, 2, 4]) g.r(hx + 2 + i, hy + 11, 1, 2, D[3]); }); P.arm(g, Y, hx, hy, { bob: b, from: C + 5 }); }
  else P.over(g, () => { g.r(hx, hy, 3, 3, P.PAPER[4]); g.p(hx + 2, hy + 2, P.PAPER[2]); g.p(hx, hy + 2, P.PAPER[2]); });
};
for (const k of ["", "hurt", "tow"]) PEOPLE["scarf" + k] = { draw: draw(k) };
}
}
