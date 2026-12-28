"use strict";
// What the Echo is known for, drawn. See web/trades/echo.py
{
// Its next step stands on the floor before it is taken: the creature again, in thin paper, on the square it will go to, with scraps
// leading there. If it will strike, or cannot go, the paper one only leans that way, and is orange if it cannot. Two turns late there are
// two of them, and the second has the two dots of a mark that goes off in two turns. The body says whether a hit counts: on the move, or open.
const PAPER = [1.0, .92, .74], STUCK = [1.3, .5, .15], lean = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k)];
MORE.trades.echo = {
  pose: (w, q) => !w.trade || (q !== "i" && q !== "o") ? q : w.trade.slips ? "m" : "o",
  draw(w, x, y) {
    if (!w.trade) return; let from = [x, y];
    w.trade.next.forEach((n, i) => { if (!n) return;
      const [what, , , cx, cy, ok] = n, [X, Y] = px2([cx, cy]), to = [from[0] + nigh(X - from[0], LX), from[1] + nigh(Y + 5 - from[1], LY)], goes = what === "step" && ok, sway = calm ? 0 : Math.sin(time * 3 + i);
      const [gx, gy] = lean(from, to, goes ? 1 : .36 + .06 * sway), a = atlas.S[w.pose], c = ok ? PAPER : STUCK, k = (i ? .35 : .7) + .08 * sway;
      if (a) spr(w.pose, gx + a.dx * w.face, gy + 2, { m: 6, z: a.dz, flip: w.face, seed: i ? .4 : .88, flash: ok ? (i ? .25 : .5) : 0, c, k: ok ? k * .5 : 1.6 });
      for (let j = 1; j < 4; j++) { const [sx, sy] = lean(from, to, j / 4); spr({ w: 5, h: 3 }, sx, sy + 4, { m: 3, c, k }); }
      if (i) for (const s of [-4, 4]) spr({ w: 5, h: 5 }, gx + s, gy + 2, { m: 3, z: 50, c: [1.2, 1.1, .8], k: 1.8 });
      if (goes) from = to; });
  } };
// a blow that went past it, because it was on its way
MORE.acts.past = f => { const [x, y] = px2(f.at); cry("past it", x, y, PAPER, 44); burst(x, y, "", 6, PAPER, .5); };
// it could not go where you went
MORE.acts.echoed = f => { if (f.ok) return; const [x, y] = px2(f.at), [X, Y] = px2(f.to), mx = x + nigh(X - x, LX) * .5, my = y + nigh(Y - y, LY) * .5; hoop(mx, my + 4, 2, 13, .25, STUCK, { n: 16 }); burst(mx, my, "", 8, STUCK, .6); };
}
