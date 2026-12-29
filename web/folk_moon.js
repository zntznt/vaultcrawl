"use strict";
// The paper moon: what they do, drawn. The rule is in web/folk/moon.py
{
// It fills: every phase of it, and its dark back, is a figure of its own (moon1 to moon3 and moonB in people_moon.js), with all five frames.
const FULL = 6, now = new WeakMap(), KINDS = ["moon1", "moon2", "moon3", "moonB"], phase = d => d.rest ? "moonB" : d.fill ? "moon" + Math.min(3, Math.ceil(d.fill / FULL * 3)) : "moon";
MORE.sprites.push(make => { const cast = st.toys.life?.cast; if (!PEOPLE.moon || cast && !cast.includes("moon")) return;
  for (const k of KINDS) for (let f = 0; f < 5; f++) { const { g: a, w, h, x: x0, y: y0 } = KIN.cut(k, f); make("pe" + k + f, w, h, g => { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = ((y + y0) * a.w + x + x0) * 4; if (a.A[i + 3]) g.p(x, y, a.A.subarray(i, i + 3), Math.max(...[0, 1, 2].map(n => a.E[i + n] / (a.A[i + n] || 1)))); } }); }
});
// The page keeps what it was sent, only the drawing is given the name of the phase.
const all = MORE.toys.life;
MORE.toys.life = (d, light) => {
  if (!d.folk.some(f => f[1] === "moon" && phase(f[5]) !== "moon")) return all(d, light);
  if (!now.has(d)) now.set(d, { ...d, folk: d.folk.map(f => f[1] === "moon" ? [f[0], phase(f[5]), ...f.slice(2)] : f) });
  all(now.get(d), light);
};
const COLD = [.62, .86, 1.15], PALE = [1, .94, .74], VIOLET = [.95, .72, 1.2];
const drawn = (d, x, y, light, o) => {
  const X = x + (d.want ? 9 : 0);
  if (d.fill >= FULL && !d.rest) { light(X, y + 4, 44, 150, [1, .92, .66], .7); if (d.saw) for (let i = 0; i < 5; i++) spr({ w: 18 - Math.abs(i - 2) * 5, h: 2 }, X + (calm ? 0 : Math.sin(time * 2 + i) * 1.5), y + 8 + i * 3, { m: 3, z: 1, c: PALE, k: .8 }); }
  // how far it reaches among marks: slips of paper round the edge of that square, pointing at it
  if (d.pulls && !d.rest) { const [a, b] = d.at, r = d.pulls, slip = (i, j) => { const [u, v] = px2([a + i, b + j]), beat = calm ? 0 : (time * 1.4 % 1) * 6; spr(Math.abs(i) === r ? { w: 10, h: 2 } : { w: 2, h: 10 }, u - Math.sign(Math.abs(i) === r ? i : 0) * beat, v + 5 - Math.sign(Math.abs(j) === r ? j : 0) * beat, { m: 3, z: 1, c: PALE, k: .75 }); };
    for (let n = -r; n <= r; n++) for (const s of [-r, r]) { slip(s, n); if (Math.abs(n) < r) slip(n, s); } }
  // and what came nearer just now, each with the way it came behind it
  const t = time - o.at; if (!d.drew || t > 1 || t < 0) return;
  if (o.act !== "wave" && o.tide !== o.at && !calm) { o.tide = o.at; hoop(X, y + 2, 90, 14, .7, PALE); }
  for (const [ax, ay, bx, by, kind] of d.drew) { const [u, v] = px2([ax, ay]), [p, q] = px2([bx, by]), c = [PALE, COLD, VIOLET][kind]; for (let i = 0; i < 4; i++) { const k = i / 4 + .1; if (t * 1.6 < 1 + k) spr({ w: 4 + i, h: 2 }, u + nigh(p - u, LX) * k, v + 6 + nigh(q - v, LY) * k, { m: 3, z: 1, c, k: (1 - t) * (.4 + k) }); } }
};
MORE.folk.moon = drawn; for (const k of KINDS) MORE.folk[k] = drawn;
}
