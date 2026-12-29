"use strict";
{ const P = KIN;
// The one with the map. A sea chart that was opened once and never went back into its folds. It stands in five leaves on the head, too long
// behind; the coat is the same sheet in pleats with its shore for a hem; and one end is held out in the hand to be read, with the cross on it.
// The last leaf behind swings a frame after the rest. When it is glad the end in the hand is pulled open to its third leaf.
PEOPLE.chart = { draw(g, f, P) {
  const { C, SH } = P, SEA = P.R("#142a38", "#28566a", "#4a8a94", "#86c0b4", "#c4e8d0"), LAND = P.R("#6e5236", "#b08a4c", "#dcb868", "#f4dc98", "#fff2c8"), RED = P.R("#7a1c24", "#d0392f"), { bob, foot } = P.gait(f), y = SH + bob, X = C - 1, glad = f === 2, late = [0, 1, 0, -1, 1][f];
  // a sheet in folds: at = [x, y] of its upper edge at every fold, h high. A leaf turned to the light, a leaf turned away, by turns.
  // land(u, v) says where there is ground: u goes along the sheet, v down it
  const sheet = (at, h, land) => P.over(g, () => { for (let k = 0; k + 1 < at.length; k++) { const [a, b] = at[k], [c, d] = at[k + 1], n = c - a; for (let x = a; x < c; x++) { const i = x - a, t = d > b ? b + Math.ceil(i * (d - b) / n) : d + Math.ceil((n - 1 - i) * (b - d) / n); for (let j = 0; j < h; j++) g.p(x, t + j, (land(x - at[0][0], j) ? LAND : SEA)[(k & 1 ? 2 : 3) + (j && (k & 1 || i) ? 0 : 1)]); } } });
  P.feet(g, { foot });
  // the coat: the sheet in pleats, the hem in points
  P.over(g, () => { for (let j = 0; j < 15 - bob; j++) { const w = Math.round(12 + 6 * Math.pow(j / 14, .8)), x0 = X - (w >> 1); for (let i = 0; i < w; i++) { const p = i / w * 4, k = p | 0, q = p - k, hem = 11 - bob + Math.round((k & 1 ? 1 - q : q) * 3.6); if (j < hem) g.p(x0 + i, y + j, (j > hem - 4 ? LAND : SEA)[(k & 1 ? 1 : 2) + (q < 1 / w * 4 && !(k & 1) ? 1 : 0)]); } } });
  P.face(g, SEA, { bob, eye: glad ? "glad" : 1 });
  // the hat: five leaves, standing, and a red way over them
  const hy = y - 17; g.r(X - 6, y - 8, 11, 2, SEA[1]);
  const top = [[X - 20, hy + 3 + late], [X - 14, hy], [X - 8, hy + 3], [X - 2, hy], [X + 4, hy + 3], [X + 10, hy]];
  sheet(top, 8, (u, v) => (u > 5 && u < 18 && v > 2 && u + v > 9 && u + v < 22) || (u > 25 && v > 4));
  for (const [x, t] of [[X - 12, 6], [X - 8, 7], [X - 4, 5], [X, 4]]) g.r(x, hy + t, 2, 1, RED[1]);
  // in the hand
  const ay = glad ? y - 2 : y + 5, lx = X + 7;
  sheet(glad ? [[lx, ay - 4], [lx + 6, ay - 1], [lx + 12, ay - 4], [lx + 18, ay - 1]] : [[lx, ay - 6], [lx + 6, ay - 3], [lx + 12, ay - 6]], 11, (u, v) => (u > 5 || v > 6) && u - v < 13);
  const cx = lx + 7, cy = ay + (glad ? 0 : -2); for (let i = 0; i < 5; i++) for (const q of [i, 4 - i]) g.p(cx + q, cy + i, RED[1]);
  P.arm(g, SEA, C + 6, ay + 1, { bob, v: .55 });
} };
}
