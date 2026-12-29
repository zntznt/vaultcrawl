"use strict";
// The two in one coat: what they do, drawn. The rule is in web/folk/twins.py
{
// The coat comes apart where it is buttoned: each half is the figure itself, cut down the middle, with the pale edge of torn paper. Whoever is left
// alone wears all of it, and one half of it is empty.
const PALE = rgb("#f6ebc8"), HOLLOW = 24, now = new WeakMap(), KINDS = ["twinred", "twinblue", "twinredL", "twinblueL"];
MORE.sprites.push((make, tri, { dark, S }) => {
  if (!S.litwins0) return;
  for (const [who, dx] of [["red", 0], ["blue", -19]]) {
    const cut = (g, top) => { for (let y = top; y < g.h; y++) { const x = dx ? (y >> 1) & 1 : 18 - ((y >> 1) & 1); if (g.has(x, y) || g.has(x + (dx ? 1 : -1), y)) g.p(x, y, PALE, .12); } g.outline(dark); };
    for (let f = 0; f < 3; f++) make("litwin" + who + f, 19, S.litwins0.h, g => { g.again("litwins" + f, dx); cut(g, HOLLOW); });
    make("twhollow" + who, 19, S.litwins0.h - HOLLOW, g => { g.again("litwins0", dx, -HOLLOW); g.outline(dark); });
  }
  for (const [who, gone, a, b] of [["red", "blue", 0, 19], ["blue", "red", 19, 0]]) for (let f = 0; f < 3; f++)
    make("litwin" + who + "L" + f, 38, S.litwins0.h, g => { g.again("twhollow" + gone, b, HOLLOW); g.again("litwin" + who + f, a); });
});

// Apart they are drawn as two kinds of their own. The page keeps what it was sent, only the drawing is given the other names.
const all = MORE.toys.life;
MORE.toys.life = (d, light) => {
  if (!d.folk.some(f => f[1] === "twins" && f[5].half)) return all(d, light);
  if (!now.has(d)) now.set(d, { ...d, folk: d.folk.map(f => f[1] === "twins" && f[5].half ? [f[0], "twin" + f[5].half + (f[5].lone ? "L" : ""), ...f.slice(2)] : f) });
  all(now.get(d), light);
};

// what is in the pocket looks out of it, on the side of the one it belongs to
const warm = e => e === "fire" || e === "charge" || e === "light";
const pocket = (d, x, y, light, o) => { if (!d.e) return; const X = x + (d.want ? 9 : 0) + (d.half ? 0 : (warm(d.e) ? -8 : 8) * o.face);
  spr("o_hand" + d.e, X, y + 1.6, { z: 9 }); light(X, y + 4, 14, 40, EL[d.e], .4); };
MORE.folk.twins = pocket; for (const k of KINDS) MORE.folk[k] = pocket;

// a mark pulled in two: each kind goes its own way, and is seen to go
const act = MORE.acts.life, px = c => (2 * c + .5) * T;
MORE.acts.life = f => { act(f); if (f.k !== "twins") return;
  if (f.what === "tore") { const x = px(f.of[0]), y = px(f.of[1]) + 5; hoop(x, y, 4, 34, .4, [1, .92, .74]);
    f.ends.forEach(([a, b], k) => { const X = px(a), Y = px(b) + 5, mine = f.es.filter(e => f.ends.length < 2 || warm(e) === !k);
      for (let i = 0; i < 18 && !calm; i++) later(i * .012, () => bit({ x: lerp(x, X, i / 18), y: lerp(y, Y, i / 18), h: 8 + Math.sin(i / 18 * 3.14) * 14, vh: 6, g: 20, life: .7, c: EL[mine[i % mine.length]], k: 1.3 })); hoop(X, Y, 3, 22, .5, EL[mine[0]]); }); }
  if (f.what === "paired" && f.by) for (const [c, e] of [[f.by, [1, .92, .74]], [f.to, EL[ELEMENTS[f.e]]]]) hoop(px(c[0]), px(c[1]) + 5, 3, 24, .6, e);
  if (f.what === "apart" && !calm) burst(px(f.at[0]), px(f.at[1]) + 5, "", 10, [.62, .46, .76], .5); };
}
