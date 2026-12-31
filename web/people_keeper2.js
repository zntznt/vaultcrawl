"use strict";
{ const P = KIN;
// The Keeper who is two. It has got up out of the card index: a tall case in old rose cloth, with an open tray of cards on its head.
// It has been asleep on its feet for years. The other one lives up there among the cards, leans over the edge, and does the talking for both.
{
  const ROSE = P.R("#2e1428", "#5c2844", "#8c4258", "#b56a76", "#e2a49c"), TEAL = P.R("#0f3040", "#1c5a68", "#2f8a90", "#5cb8b0", "#a8e4d0"), OAK = P.R("#5a3420", "#8e5a30", "#c08a4c", "#e2b878"), { C, SH, G, K, PAPER } = P;
  const INK = { 1: ROSE[0], 2: ROSE[1], 3: ROSE[2], 4: ROSE[3], 5: ROSE[4], b: PAPER[2], c: PAPER[3], d: PAPER[4], r: ROSE[2], R: ROSE[3], s: TEAL[1], w: OAK[1], x: OAK[2], y: OAK[3] };
  const rows = (g, x, y, art) => P.over(g, () => art.forEach((row, j) => [...row].forEach((q, i) => q !== "." && g.p(x + i, y + j, INK[q]))));
  // two cards stand on edge behind the one who talks, each with its tab; and one lies on its head, written on
  const CARDS = ["...RR", "...rr", "...dc", "...dc", "RR.dc", "rr.dc", "dc.dc", "dc.dc", "dc.dc", "dc.dc"];
  const HAT = ["dddddddddddddd", "dcsssscsscsscb", "dcccccccccccbb"];
  const TRAY = ["yyyyyyyyyyyyyyyyyyyyyx", "xxxxxxxxxxxxxxxxxxwwww", "wwwwwwwwwwwwwwwwwwwwww"], CARD = ["ddddddddd", "dsssscssb", "dcccccccb", "dssssscsb", "cbbbbbbbb"];
  PEOPLE.keeper2 = { draw(g, f, P) {
    const at = f === 2, b = f === 1 || f === 4 ? 1 : 0, y = SH + b, up = at ? -1 : f === 1 || f === 4 ? -1 : 0;      // up: the one above, who is never still when the one below is
    // the case: upright and square, light on its back edge, a dark front, two drawers that are shut with a card in each, and a hem that runs out behind
    for (let j = 0; j <= G - y; j++) { const e = G - y - j, x0 = C - 9 - ([4, 3, 2, 1, 1][e] || 0), x1 = C + 5, seam = e === 9 || e === 4;
      for (let x = x0; x <= x1; x++) g.p(x, y + j, seam && x > C - 4 ? ROSE[0] : (e === 8 || e === 3) && x > C - 4 && x < C + 3 ? ROSE[3] : x === x0 ? ROSE[4] : x > C + 2 ? ROSE[1] : x < C - 5 ? ROSE[3] : ROSE[2]); }
    for (const e of [6, 1]) { g.r(C - 2, G - e, 4, 1, PAPER[4]); g.r(C - 2, G - e + 1, 4, 1, PAPER[2]); }
    P.face(g, ROSE, { bob: b, eye: 0 });
    // up there: the cards, the one who talks in front of them, and the edge of the tray
    rows(g, C - 12, y - 20 + (f === 1 ? -1 : 0), CARDS);
    P.over(g, () => P.face(g, TEAL, { x: 2, y: -10 + up, eye: at ? "glad" : 1 })); rows(g, C - 6, SH - 20 + up, HAT);
    if (at) { rows(g, C + 13, SH - 22, CARD); P.arm(g, TEAL, C + 14, SH - 17, { bob: -13, from: C + 9, bend: 1 }); } else P.arm(g, TEAL, C + 13, SH - (b ? 15 : 12), { bob: -13, from: C + 9, bend: 1 });
    rows(g, C - 14, y - 10, TRAY);
    P.over(g, () => { g.r(C - 6, y - 11, 3, 3, PAPER[4]); g.r(C - 6, y - 9, 3, 1, PAPER[2]); });
    // the one below lets its arm hang
    P.arm(g, ROSE, C - 6, y + 10, { bob: b, from: C - 6, bend: -1 });
    P.office(g, C - 1, y + 2);
  } };
}
}
