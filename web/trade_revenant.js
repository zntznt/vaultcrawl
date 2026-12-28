"use strict";
// What the Revenant is known for, drawn. See web/trades/revenant.py
// Felled, it folds up where it falls and three stems of its antlers stand over it, in bud. One opens each turn: as many as are still shut, as many turns
// you have. A wreath lies where it will get up. Once it has been up, the petals are off, and they lie about its feet.
{
// by the pixel, from the tones its own drawing is cut from: skin and green for the stems, rose and cream for the flowers
const INK = Object.fromEntries(Object.entries({ s: "#e39f78", d: "#7c4148", g: "#337c58", L: "#c6e08c", G: "#5c9f68", e: "#153a46", r: "#c0478a", R: "#e4799f", q: "#892f72", c: "#f8edcc", k: "#180f26" }).map(([k, v]) => [k, rgb(v)]));
const STALK = ["......ksk......", "......ksdk.....", ".....kksdk.....", ".....kssdkkk...", ".....ksdkssk...", ".....ksdssdk...", ".....kssddk....", "......ksdk.....", "......ksdk.....", "......kssdk....", ".......ksdk....", ".......ksdk...."];
const DRAWN = {
  stem0: ["...............", "...............", "...............", "...............", ".......k.......", "......kRk......", ".....kRRrk.....", ".....kcRrk.....", "....kLcLGgk....", "....kLLGggk....", "....kLGGggk....", ".....kkkkk.....", ...STALK],
  stem1: ["...............", "...............", ".......k.......", "......kRk......", ".....kRRrk.....", "....kRRrrqk....", "....kRrRrqk....", "....kRrRrqk....", "....kGrrqek....", "....kGGgeek....", ".....kGgek.....", "......kkk......", ...STALK],
  stem2: [".....kkkkk.....", "....kRRRRRk....", ".kkkRRRRRRrkkk.", "kRRRrRRRRrrRRrk", "kRRRRrcccrRRrrk", "kRRRRcccccRrrqk", ".krrrcccccrrqk.", "..kRRrcccrrrk..", ".kRRRRrrrrrrqk.", ".kRRRrrkrrrrqk.", ".kkrrrk.krrqkk.", "...kkkk.kkkk...", ...STALK],
  petal0: ["..kkk.", ".kRRrk", "kRRrqk", ".krqk.", "..kk.."], petal1: [".kk...", "kRRkk.", "kRrrrk", ".kqqqk", "..kkk."] };
// flat on the floor of one square: a ring of leaves and flowers, open in the middle, where somebody will stand
const RING = Array.from({ length: 16 }, (_, i) => [Math.round(15 + Math.cos(i * .3927) * 12), Math.round(12 + Math.sin(i * .3927) * 9)]);
MORE.sprites.push(make => { for (const [name, rows] of Object.entries(DRAWN)) make("rv" + name, rows[0].length, rows.length, g => rows.forEach((row, y) => [...row].forEach((c, x) => g.p(x, y, INK[c], c === "k" ? 0 : .12))));
  make("rvwreath", 32, 26, g => { RING.forEach(([x, y], i) => { if (i % 2) { g.r(x - 2, y - 1, 5, 3, INK.g, .1); g.r(x - 1, y - 1, 3, 1, INK.G, .2); } }); RING.forEach(([x, y], i) => { if (i % 2 === 0) { g.r(x - 2, y - 1, 5, 3, INK.R, .3); g.r(x - 1, y - 2, 3, 5, INK.R, .3); g.r(x - 1, y + 1, 3, 1, INK.r, .2); g.p(x, y, INK.c, .5); } }); g.outline(INK.k); }); });

const ROSE = [1, .42, .66], OF = 3, opened = new Map();      // which turn of its lying we have seen, and since when: a bud takes a moment to open
MORE.trades.revenant = {
  pose: w => w.trade.down || w.trade.broken ? "z" : null,
  draw(w, x, y, light) { const { down, broken, rose, to } = w.trade;
    if (!down) { if (rose) for (let i = 0; i < 4; i++) spr("rvpetal" + (i & 1), x + [-15, 13, -8, 17][i], y + [4, 1, 9, 8][i], { m: 5 }); return; }
    if (broken) { const e = EL[w.score[0][1]] || EL.fire, k = calm ? .8 : .6 + .4 * Math.sin(time * 16); if (!calm) w.flash = Math.max(w.flash, .5 * Math.abs(Math.sin(time * 24))); light(x, y, 18, 110, e, k); return; }
    const was = opened.get(w.id); if (!was || was[0] !== down) opened.set(w.id, [down, time]); const since = calm ? 9 : time - opened.get(w.id)[1], last = down === 1;
    if (last && !calm) w.flash = Math.max(w.flash, .3 * Math.abs(Math.sin(time * 19)));      // it is about to move
    for (let i = 0; i < OF; i++) { const mine = OF - down - i, o = mine > 1 || mine === 1 && since > .3 ? 2 : mine === 1 ? since > .15 ? 1 : 0 : 0; spr("rvstem" + o, x + (i - 1) * 15, y + 2, { m: 6, z: 25 + (i === 1 ? 5 : 0) + (calm ? 0 : Math.sin(time * 1.6 + i * 2)), c: o ? [1.1, 1.05, 1.05] : [.95, .95, .95], k: 1 }); }
    // where it gets up, if you stay where you are, and the way there. Whoever comes along has one of his own
    to.forEach(([a, b, c, d]) => { const [X0, Y0] = px2([a, b]), [X, Y] = px2([c, d]), k = last ? 1 : .55, dx = nigh(X - X0, LX), dy = nigh(Y - Y0, LY), n = Math.hypot(dx, dy) / 13 | 0;
      spr("rvwreath", X, Y + 15, { m: 5, c: [k, k, k] }); if (last) light(X, Y + 4, 10, 60, ROSE, calm ? .6 : .5 + .2 * Math.sin(time * 8));
      for (let i = 1; i < n; i++) spr("rvpetal" + (i & 1), X0 + dx * i / n, Y0 + dy * i / n + 6, { m: 5, c: [k, k, k] }); }); } };

const petals = (x, y, n, v) => { for (let i = 0; i < n; i++) { const a = i * 2.4; bit({ x, y, h: 16, vx: Math.cos(a) * v, vy: Math.sin(a) * v * .7, vh: 40 + i % 5 * 12, g: 90, life: .9 + i % 3 * .3, c: i % 3 ? ROSE : [1, .92, .8], k: 1.4 }); } };
MORE.acts.lies = f => { const [x, y] = px2(f.at); shake = Math.max(shake, 5); petals(x, y, 16, 34); cry("not done", x, y, ROSE, 46); };
MORE.acts.rises = f => { for (const [a, b, c, d] of f.who) { const [x, y] = px2([a, b]), [X, Y] = px2([c, d]); petals(x, y, 14, 50); hoop(X, Y + 4, 30, 5, .35, ROSE, { n: 40 }); } alarm = true; run = null; shake = Math.max(shake, 5); };

// the card says of whoever is neither open nor winding up that it is coming for you. This one is lying down
MORE.each.push(() => { for (const w of who) if (w.trade?.down && w.arch === "revenant") { const p = document.querySelector(`#foes [data-id="${w.id}"] > p`), t = w.trade.broken ? "Going off" : "Down, but not done"; if (p && p.textContent !== t) p.textContent = t; } });
}
