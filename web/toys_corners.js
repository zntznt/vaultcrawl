"use strict";
// Four squares pay into a corner. The rule is web/toys/corners.py
{
// Four squares with a dotted edge, as on a coupon. The dots along a square that has paid take the colours it brought. One of the four has its
// corner turned up: empty it is plain paper, and with something in it, it takes the colours and says how much it would do.
const PAPER = [1, .92, .74], N = 12, on = d => d.reduce((m, e) => m | 1 << e, 0);
MORE.sprites.push((make, tri, { dark }) => { const lit = rgb("#f5ebca"), back = rgb("#cbb890"), crease = rgb("#8f7c5c");
  for (const up of [0, 1]) make("cnfold" + up, N + 2, N + 2, g => { for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const v = up ? y : N - 1 - y, s = x + v; if (s >= N - 1) g.p(x + 1, y + 1, s === N - 1 ? crease : s < N + 2 ? lit : back, .2); } g.outline(dark); }); });
const data = () => st.toys.corners || [];
MORE.toys.corners = (list, light) => {
  for (const [cx, cy, four, paid, n, has] of list) {
    const c = has.length ? mixOf(on(has)) : [PAPER], full = has.length > 0, did = new Set(paid.map(String)), i = Math.sign(cx - four[3][0]) || 1, j = Math.sign(cy - four[3][1]) || 1, [x, y] = px2([cx, cy]);
    four.forEach(([a, b], q) => { const p = did.has(a + "," + b), [X, Y] = px2([a, b]), si = q === 1 || q === 3 ? -i : i, sj = q > 1 ? -j : j;
      for (let k = -1; k < 2; k++) { const e = p ? c[(k + 1 + q) % c.length] : PAPER, o = { m: 3, c: e, k: p ? .9 : .34 };
        spr({ w: 5, h: 2 }, X + k * 10, Y + 1 + sj * 14, o); spr({ w: 2, h: 5 }, X + si * 14, Y + 2 + k * 10, o); } });
    const X = x + i * 9, Y = y + j * 9, beat = full && !calm ? .9 + .1 * Math.sin(time * 3 + cx) : 1;
    spr("cnfold" + +(j < 0), X, Y + 8, { m: 6, flip: i < 0 ? 1 : -1, c: full ? c[(calm ? 0 : time * 1.4 | 0) % c.length].map(v => .35 + v * .75) : [.8, .76, .68], k: full ? .35 * beat : .05 });
    if (full) { const d = String(n); [...d].forEach((v, q) => glyph(v.charCodeAt(0), X - i * 11 + (q - (d.length - 1) / 2) * 6, Y + 4, { m: 6, z: 2, c: [1.25, 1.18, 1.02], k: 1.1 * beat })); light(X, Y, 8, 40, c[0], .3 * beat); }
  }
};
MORE.acts.corner = f => { const [x, y] = px2(f.at); hoop(x, y + 4, 24, 4, .3, PAPER, { n: 40 }); for (let k = 0; k < 10; k++) later(k * .015, () => bit({ x: x + (hash(k, 1) - .5) * 26, y: y + (hash(k, 2) - .5) * 20 + 5, h: 3, g: 6, life: .5, c: PAPER, k: 1.4 })); };
MORE.tips.push((cx, cy) => {
  const d = data().find(d => d[2].some(([x, y]) => x === cx && y === cy)); if (!d) return null;
  const [x, y, , paid, n, has] = d, what = has.length ? `It holds ${has.map(e => ELEMENTS[e]).join(" and ")}, worth ${n}. ` : "";
  if (x === cx && y === cy) return ["the corner", what + (has.length ? "Whoever or whatever comes onto it sets that off a turn later." : "What goes off on these four squares is saved up here. Whoever comes onto it sets that off a turn later.")];
  return paid.some(([a, b]) => a === cx && b === cy) ? ["it has paid", what + "Not again until the corner has gone off."] : ["a square that pays", what + "What goes off here is added to the corner, once."]; });
MORE.help.push(() => ["", "Four squares and a corner", "What goes off on the dotted squares is saved up in the turned-up corner: each square pays once, and different colours multiply. Whatever comes onto the corner sets it off a turn later. Shove, pull or strike somebody onto it. From danger 3 they push you."]);
}
