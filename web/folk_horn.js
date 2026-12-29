"use strict";
// The horn player: what they do, drawn. The rule is in web/folk/horn.py
{
// Three slips of paper, one for each call. The next one stands in the bell while he draws breath, and goes out over the floor when he blows:
// Come is a finger that beckons, Up a cock's comb, Go a pair of heels.
const COL = [[1, .84, .46], [1, .5, .34], [.56, .84, 1.05]], PAPER = [R("#5a3a14", "#b8842c", "#f0c458", "#fff0b8"), R("#5a1a1c", "#b43a34", "#f07a58", "#ffd8b8"), R("#1a3050", "#3a6c9c", "#84bcdc", "#e8f8ff")];
const SHAPE = [
  (x, y) => { const d = Math.hypot(x - 9, y - 8); return d < 7.5 && d > 3 && !(x < 8 && y > 9) || x > 11 && x < 16.5 && y >= 8 && y < 18 || Math.hypot(x - 4, y - 9.5) < 2.4; },
  (x, y) => y > 12 ? y < 18 && x > 3 && x < 15 : y > 12 - 11 * Math.abs(Math.cos((x - 1.6) * .6)) && x > 1.5 && x < 16.5,
  (x, y) => [0, 8].some(k => { const u = x - k - Math.abs(y - 9) * -.75; return u > 7 && u < 12 && Math.abs(y - 9) < 8; })];
MORE.sprites.push(make => SHAPE.forEach((on, k) => make("hncall" + k, 22, 20, g => { for (let y = 0; y < 19; y++) for (let x = 0; x < 21; x++) if (on(x, y)) g.p(x, y, ramp(PAPER[k], !on(x - 1, y) || !on(x, y - 1) ? 1 : !on(x + 1, y) || !on(x, y + 1) ? .3 : .68 - x / 90, x, y), .4); g.outline(rgb("#0a0d16")); })));
MORE.folk.horn = (d, x, y, light, o) => {
  const moves = o.k < 1, X = x + (d.want ? 9 : 0), bx = X - 2 * o.face, up = d.pose === "glad" && Math.sin(time * 1.1 + o.seed * 9) > .2 || time - o.at < 1.2 && o.act === "glad" ? 2 : 0, z = 35 + up + (moves && !calm ? Math.sin(o.k * 3.1416) * 4 : 0), t = time - o.at, blows = o.act === "call" && t >= 0 && t < .9;
  if (d.e) { spr("o_hand" + d.e, bx, y + 1.4, { z: z - 2 }); light(bx, y + 4, 38, 60, EL[d.e], .6); }
  if (d.hush === 2) return; if (d.hush) { spr({ w: 20, h: 3 }, bx, y + 1.5, { m: 3, z: z - 1, c: [.5, .3, .26] }); spr({ w: 14, h: 3 }, bx, y + 1.6, { m: 3, z: z + 2, c: [.62, .38, .32] }); return; }      // something is stuffed in it
  if (!blows) { spr("hncall" + d.call, bx, y + 1.5, { m: 6, z: z + (d.e ? 11 : 0) + (calm ? 0 : Math.sin(time * 2 + o.seed * 9) * 1.5) }); return; }
  const c = COL[d.last], far = d.r * 2 * T, u = clamp(t / .9), k = d.last === 0 ? 1 - u : u;
  if (o.blew !== o.at) { o.blew = o.at; if (!calm) for (let i = 0; i < 3; i++) later(i * .1, () => d.last === 0 ? hoop(x, y + 4, far - i * 34, 14, .7, c, { n: 110 }) : hoop(x, y + 4, 10, far - i * 34, .7, c, { n: 110 })); light(bx, y + 4, 36, 120, c, .8); }
  // eight slips go out over the floor, or come in over it
  for (let i = 0; i < 8; i++) { const a = i * .7854 + .4, r = calm ? far * .5 : 16 + k * (far - 16); spr("hncall" + d.last, x + Math.cos(a) * r, y + 5 + Math.sin(a) * r, { m: 6, z: 5, w: 18 * (1 - u * .5), h: 16 * (1 - u * .5), flip: Math.cos(a) < 0 ? -1 : 1 }); }
};
}
