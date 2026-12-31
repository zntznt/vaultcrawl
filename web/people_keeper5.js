"use strict";
{ const P = KIN;
// The Keeper who says you will have some tea. It has got up off the tea table: the iron kettle on its head, still on the boil, its hoop standing up,
// and for a gown the quilted cosy that kept it warm, let down to the floor. It bows, and the kettle pours into the cup. The steam comes a breath after.
{
  const Q = P.R("#4a1c14", "#8a4319", "#c4731f", "#e8a63a", "#f9d980"), IR = P.R("#141a26", "#2b3547", "#46566c", "#71869a", "#b4c6cc"), CUP = P.R("#4f7f86", "#8dbdb6", "#d5efdf"), TEA = P.R("#a83c1c", "#d9682a"), { C, SH, G, K, PAPER } = P;
  // the kettle, squat and wide, seen from the side: hoop (w wood where it is gripped), lid with its knob, belly, spout
  const KETTLE = [
    "", "", "", "", "......5443..........55.", ".......43..........543.", ".....544332.......543..", "....33333222......543..",
    "..544443333322...543...", ".55444433333222.543....", "5554444333332222433....", "554444333333222233.....", "544443333332222113.....", ".3333333222222111......", "..22222221111111......."];
  const HOOP = ["....wwwwwwwx..", "..54........32", "..4..........2", "..4..........2", "..4..........2", "..4..........2", "..3..........2", "..3..........2"];
  const TIPPED = [".....ww.......", "...54..wwww...", "..54.......x2.", "..4.........32", "..4..........2", "..3..........2", "..3..........2", "..3..........2", ".............2", ".............2"];
  // tipped, it is sheared twice, columns and then rows, so that no hole opens in it
  const kettle = (g, x, y, tip) => P.over(g, () => { (tip ? TIPPED : HOOP).forEach((row, j) => [...row].forEach((d, i) => d !== "." && g.p(x + i + (tip ? 1 : 0), y + j, d === "w" ? Q[3] : d === "x" ? Q[2] : IR[+d - 1]))); for (let j = -3; j < 19; j++) for (let i = 0; i < 27; i++) { const a = i - (tip ? Math.round((11 - j) / 5) : 0), d = KETTLE[j - (tip ? Math.round((a - 8) / 5) : 0)]?.[a]; if (d && d !== ".") g.p(x + i, y + j, IR[+d - 1]); } });
  const puff = (g, x, y, a, b) => g.disc(x, y, a, b, (i, j, u, v) => PAPER[v > .4 ? 3 : 4]);
  PEOPLE.keeper5 = { draw(g, f, P) {
    const at = f === 2, b = f === 1 || f === 4 ? 1 : 0, y = SH + b, hy = y - 7;
    // the cosy: straight in front, out over the floor behind, stitched into diamonds, a thick rolled edge below
    for (let j = 0; j <= G - y; j++) { const u = j / (G - y), up = G - y - j, x0 = Math.round(C - 6 - 7 * Math.pow(u, 1.5)), x1 = Math.round(C + 4 + 3 * u);
      for (let x = x0; x <= x1; x++) { const t = (x - x0) / (x1 - x0), n = t < .4 ? 3 : t < .78 ? 2 : 1, a = x - C + 41 + j, c = x - C + 41 - j, seam = up > 3 && n > 1 && (a % 8 === 0 || c % 8 === 0); g.p(x, y + j, up === 3 ? Q[0] : up < 3 ? Q[up === 2 ? n + 1 : n] : Q[seam ? n - 1 : n]); } }
    P.face(g, Q, { bob: b, eye: at ? "glad" : 1 });
    kettle(g, C - 9, hy - 14, at);
    // the cup, held out
    const cx = C + 10, cy = y + 2;
    if (at) { P.over(g, () => { g.r(cx + 3, hy - 7, 2, 4, TEA[1]); g.r(cx + 4, hy - 4, 1, cy - hy + 4, TEA[1]); }); }
    P.over(g, () => ["2ttttttt1", "221111100", "221111100", "221111100", ".2111110.", "...000..."].forEach((row, j) => [...row].forEach((d, i) => d !== "." && g.p(cx + i, cy + j, d === "t" ? TEA[i < 5 ? 1 : 0] : CUP[+d]))));
    P.arm(g, Q, C + 12, y + 9, { bob: b, from: C + 1, bend: -1, v: .75 });
    if (!at) { puff(g, C + 13, hy - 13 - b, 2, 2); puff(g, C + 10, hy - 17 + b, 3, 2); }
    P.office(g, C - 1, y + 2);
  } };
}
}
