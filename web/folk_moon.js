"use strict";
// The paper moon: what they do, drawn. The rule is in web/folk/moon.py
{
// What is missing of its face, cut out of paler paper and laid in, a slice wider each time; and the back of it, which is dark.
const FULL = 6, V = PAL.vellum, BACK = R("#0c1020", "#1a2140", "#2c3768", "#48588c");
MORE.sprites.push(make => {
  const disc = (name, f) => make(name, 44, 58, g => { for (let y = 0; y < 36; y++) for (let x = 0; x < 36; x++) { const d = Math.hypot(x - 17, y - 17.5) / 17.4, nose = x > 12 && x - 13 < 5.5 - Math.abs(y - 20.5) * 1.1; if (d < 1.06) f(g, x, y, d, nose, (a, b) => Math.hypot(x - a, y - 14.5) / b); } });
  [32, 37, 60].forEach((cut, i) => disc("mnface" + (i + 1), (g, x, y, d, nose, q) => d < 1 && !nose && q(29, 15) <= 1 && q(cut, 15) > 1 && g.p(4 + x, y, ramp(V, q(cut, 15) < 1.09 ? 1 : .94 - d * .14 - x / 130 + (hash(x, y, 3) - .5) * .06, x, y), .5)));
  disc("mnback", (g, x, y, d, nose, q) => (nose || q(29, 15) > .94) && g.p(4 + x, y, ramp(BACK, .7 - d * .3 - x / 60 + (d > .93 ? .3 : 0), x, y), .1));
});
const COLD = [.62, .86, 1.15], PALE = [1, .94, .74], VIOLET = [.95, .72, 1.2];
MORE.folk.moon = (d, x, y, light, o) => {
  const moves = o.k < 1, X = x + (d.want ? 9 : 0), hop = moves && !calm ? Math.sin(o.k * 3.1416) * 4 : 0, bob = calm ? 0 : (time * (moves ? 8 : 1.1) + (moves ? 0 : o.seed * 9) | 0) & 1;
  const lay = name => spr(name, X, y + 1.2, { z: hop + .2 - bob, flip: o.face });
  if (d.rest) lay("mnback"); else if (d.fill) lay("mnface" + Math.min(3, Math.ceil(d.fill / FULL * 3)));
  if (d.fill >= FULL && !d.rest) { light(X, y + 4, 44, 150, [1, .92, .66], .7); if (d.saw) for (let i = 0; i < 5; i++) spr({ w: 18 - Math.abs(i - 2) * 5, h: 2 }, X + (calm ? 0 : Math.sin(time * 2 + i) * 1.5), y + 8 + i * 3, { m: 3, z: 1, c: PALE, k: .8 }); }
  // how far it reaches among marks: slips of paper round the edge of that square, pointing at it
  if (d.pulls && !d.rest) { const [a, b] = d.at, r = d.pulls, slip = (i, j) => { const [u, v] = px2([a + i, b + j]), beat = calm ? 0 : (time * 1.4 % 1) * 6; spr(Math.abs(i) === r ? { w: 10, h: 2 } : { w: 2, h: 10 }, u - Math.sign(Math.abs(i) === r ? i : 0) * beat, v + 5 - Math.sign(Math.abs(j) === r ? j : 0) * beat, { m: 3, z: 1, c: PALE, k: .75 }); };
    for (let n = -r; n <= r; n++) for (const s of [-r, r]) { slip(s, n); if (Math.abs(n) < r) slip(n, s); } }
  // and what came nearer just now, each with the way it came behind it
  const t = time - o.at; if (!d.drew || t > 1 || t < 0) return;
  if (o.act !== "wave" && o.tide !== o.at && !calm) { o.tide = o.at; hoop(X, y + 2, 90, 14, .7, PALE); }
  for (const [ax, ay, bx, by, kind] of d.drew) { const [u, v] = px2([ax, ay]), [p, q] = px2([bx, by]), c = [PALE, COLD, VIOLET][kind]; for (let i = 0; i < 4; i++) { const k = i / 4 + .1; if (t * 1.6 < 1 + k) spr({ w: 4 + i, h: 2 }, u + nigh(p - u, LX) * k, v + 6 + nigh(q - v, LY) * k, { m: 3, z: 1, c, k: (1 - t) * (.4 + k) }); } }
};
}
