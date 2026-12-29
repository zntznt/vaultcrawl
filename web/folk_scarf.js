"use strict";
// The little one with the scarf: what they do, drawn. The rule is in web/folk/scarf.py
{
// The rest of her scarf, a piece at a time, in the wool it is knitted in where it leaves the figure; and the knot she ties it with.
const C = { p: PAL.brass[4], b: PAL.brass[3], B: PAL.brass[1], r: rgb("#c23e3c"), R: rgb("#8c2430"), k: rgb("#1a1016") };
const PLAIN = ["pppppp.", "bbbbbbk", "bbbbbbk", "bbbbbbk", "bbbbbBk", "BBBBBBk", ".kkkkkk"], STRIPE = ["prrppr.", "brrbbrk", "brrbbrk", "brrbbrk", "brrbbRk", "BRRBBRk", ".kkkkkk"];
const KNOT = ["..ppp....ppp..", ".pbbbp..pbbbk.", "pbrrbbppbbrrbk", "bbRrbbrrbbRrBk", ".bbbbBrRbbbBk.", "..kkkbRRBkkk..", "...pbbkkbbk...", "..pbrk..brbk..", "..bBk....bBk..", "..kk......kk.."];
const PALE = [1, .92, .74], RED = [1.25, .42, .3];
MORE.sprites.push(make => { for (const [n, rows] of [["sfplain", PLAIN], ["sfstripe", STRIPE], ["sfknot", KNOT]]) make(n, rows[0].length, rows.length, g => rows.forEach((s, y) => [...s].forEach((c, x) => c !== "." && g.p(x, y, C[c], .15)))); });

const slide = { x: 0, y: 0, fx: 0, fy: 0, t: -9 };      // the end of it goes from tile to tile as she does
MORE.folk.scarf = (d, x, y, light, o) => {
  if (d.tow) {
    const [X, Y] = px2(d.tow); if (slide.x !== X || slide.y !== Y) { const near = Math.hypot(nigh(X - slide.x, LX), nigh(Y - slide.y, LY)) < 130; Object.assign(slide, { fx: near ? slide.x : X, fy: near ? slide.y : Y, x: X, y: Y, t: time }); }
    const k = calm ? 1 : clamp((time - slide.t) / .24), ex = slide.fx + nigh(X - slide.fx, LX) * k, ey = slide.fy + nigh(Y - slide.fy, LY) * k + 8, dx = nigh(ex - x, LX), dy = nigh(ey - y, LY), far = Math.hypot(dx, dy), n = Math.max(4, Math.min(16, (far + 16) / 5 | 0));
    for (let i = 1; i < n; i++) { const u = i / n, wag = calm ? 0 : Math.sin(time * 7 - i * .8) * 2 * Math.sin(u * 3.1416) * (o.k < 1 ? 1.6 : .5);      // from her neck down to the floor, slack when she stands
      spr(i % 2 ? "sfplain" : "sfstripe", x + dx * u, y + dy * u + 2, { m: 6, z: 20 * (1 - u) ** 2 + 1 + wag, flip: dx < 0 ? -1 : 1 }); }
    spr("sfknot", ex, ey + 3, { m: 6, z: 1 });
  }
  if (d.it) { const [X, Y] = px2(d.it), beat = calm ? 0 : Math.abs(Math.sin(time * 5)) * 3; spr("sfknot", X, Y + 10, { m: 6, z: 42 + beat }); if (d.it[2]) tagline(`${d.it[2]}`, X, Y + 11, 54 + beat, PALE); light(X, Y, 30, 70, RED, .35); }
  if (d.eye) tagline("!", x, y + 2, 52, RED);
  if (d.puff) for (let i = 0; i < 3; i++) { const u = calm ? i / 3 : (time * 1.3 + i / 3) % 1; spr({ w: 4 - i % 2, h: 3 }, x + o.face * (8 + u * 12), y + 2, { m: 3, z: 27 + u * 9, c: [1, .97, .9], k: 1.3 * (1 - u) }); }
};
}
