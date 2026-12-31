"use strict";
// The little one with the scarf: what they do, drawn. The rule is in web/folk/scarf.py
{
// The rest of her scarf, a piece at a time, in the wool it is knitted in where it leaves the figure; and the knot she ties it with.
const C = { p: rgb("#ffe594"), b: rgb("#f3c04a"), B: rgb("#d8922e"), r: rgb("#d64a3c"), R: rgb("#a92c30"), k: rgb("#1a1016") };
const PLAIN = ["pppppp.", "bbbbbbk", "bbbbbbk", "bbbbbbk", "bbbbbBk", "BBBBBBk", ".kkkkkk"], STRIPE = ["prrppr.", "brrbbrk", "brrbbrk", "brrbbrk", "brrbbRk", "BRRBBRk", ".kkkkkk"];
const KNOT = ["..ppp....ppp..", ".pbbbp..pbbbk.", "pbrrbbppbbrrbk", "bbRrbbrrbbRrBk", ".bbbbBrRbbbBk.", "..kkkbRRBkkk..", "...pbbkkbbk...", "..pbrk..brbk..", "..bBk....bBk..", "..kk......kk.."];
const PALE = [1, .92, .74], RED = [1.25, .42, .3];
MORE.sprites.push(make => { for (const [n, rows] of [["sfplain", PLAIN], ["sfstripe", STRIPE], ["sfknot", KNOT]]) make(n, rows[0].length, rows.length, g => rows.forEach((s, y) => [...s].forEach((c, x) => c !== "." && g.p(x, y, C[c], .15)))); });

// Torn, or with the long end on something, it is a drawing of its own (people_scarf.js). The page keeps what it was sent, only the drawing is given the other name
const KINDS = ["scarfhurt", "scarftow"], now = new WeakMap(), all = MORE.toys.life, kind = m => m.hurt ? KINDS[0] : m.tow ? KINDS[1] : "";
MORE.sprites.push(make => { const cast = st.toys.life?.cast; if (!PEOPLE.scarf || cast && !cast.includes("scarf")) return;
  for (const k of KINDS) for (let f = 0; f < 5; f++) { const { g: a, w, h, x: x0, y: y0 } = KIN.cut(k, f); make("pe" + k + f, w, h, g => { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = ((y + y0) * a.w + x + x0) * 4; if (a.A[i + 3]) g.p(x, y, a.A.subarray(i, i + 3), Math.max(...[0, 1, 2].map(n => a.E[i + n] / (a.A[i + n] || 1)))); } }); }
});
MORE.toys.life = (d, light) => { if (!d.folk.some(f => f[1] === "scarf" && kind(f[5]))) return all(d, light);
  if (!now.has(d)) now.set(d, { ...d, folk: d.folk.map(f => f[1] === "scarf" && kind(f[5]) ? [f[0], kind(f[5]), ...f.slice(2)] : f) }); all(now.get(d), light); };

const slide = { x: 0, y: 0, fx: 0, fy: 0, t: -9 };      // the end of it goes from tile to tile as she does
const does = (d, x, y, light, o) => {
  if (d.tow) {
    const [X, Y] = px2(d.tow); if (slide.x !== X || slide.y !== Y) { const near = Math.hypot(nigh(X - slide.x, LX), nigh(Y - slide.y, LY)) < 130; Object.assign(slide, { fx: near ? slide.x : X, fy: near ? slide.y : Y, x: X, y: Y, t: time }); }
    const k = calm ? 1 : clamp((time - slide.t) / .24), ex = slide.fx + nigh(X - slide.fx, LX) * k, ey = slide.fy + nigh(Y - slide.fy, LY) * k + 8, from = x + (d.want ? 9 : 0) + clamp(nigh(ex - x, LX) / 14, -1, 1) * 9, dx = nigh(ex - from, LX), dy = nigh(ey - y, LY), far = Math.hypot(dx, dy), n = Math.max(4, Math.min(16, (far + 16) / 5 | 0));
    for (let i = 1; i < n; i++) { const u = i / n, wag = calm ? 0 : Math.sin(time * 7 - i * .8) * 2 * Math.sin(u * 3.1416) * (o.k < 1 ? 1.6 : .5);      // from her neck down to the floor, slack when she stands
      spr(i % 2 ? "sfplain" : "sfstripe", from + dx * u, y + dy * u + (dy < 0 ? 0 : 2), { m: 6, z: 11 * (1 - u) ** 2 + 1 + wag, flip: dx < 0 ? -1 : 1 }); }
    spr("sfknot", ex, ey + 3, { m: 6, z: 1 });
  }
  if (d.it) { const [X, Y] = px2(d.it), beat = calm ? 0 : Math.abs(Math.sin(time * 5)) * 3; spr("sfknot", X, Y + 10, { m: 6, z: 42 + beat }); if (d.it[2]) tagline(`${d.it[2]}`, X, Y + 11, 54 + beat, PALE); light(X, Y, 30, 70, RED, .35); }
  if (d.eye) tagline("!", x, y + 2, 32, RED);
  if (d.puff) for (let i = 0; i < 3; i++) { const u = calm ? i / 3 : (time * 1.3 + i / 3) % 1; spr({ w: 4 - i % 2, h: 3 }, x + o.face * (8 + u * 12), y + 2, { m: 3, z: 15 + u * 9, c: [1, .97, .9], k: 1.3 * (1 - u) }); }
};
for (const k of ["scarf", ...KINDS]) MORE.folk[k] = does;
}
