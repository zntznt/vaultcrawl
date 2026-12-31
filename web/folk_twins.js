"use strict";
// The two in one coat: what they do, drawn. The rule is in web/folk/twins.py
{
// The coat comes apart where it is buttoned: each half is a figure of its own, with the pale edge of torn paper. Whoever is left alone wears all of
// it, and one half of it is empty. They are drawn in people_twins.js, next to the two together.
const now = new WeakMap(), KINDS = ["twinred", "twinblue", "twinredL", "twinblueL"];
MORE.sprites.push(make => { const cast = st.toys.life?.cast; if (!PEOPLE.twins || cast && !cast.includes("twins")) return;
  for (const k of KINDS) for (let f = 0; f < 5; f++) { const { g: a, w, h, x: x0, y: y0 } = KIN.cut(k, f); make("pe" + k + f, w, h, g => { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = ((y + y0) * a.w + x + x0) * 4; if (a.A[i + 3]) g.p(x, y, a.A.subarray(i, i + 3), Math.max(...[0, 1, 2].map(n => a.E[i + n] / (a.A[i + n] || 1)))); } }); }
});

// Apart they are drawn as two kinds of their own. The page keeps what it was sent, only the drawing is given the other names.
const all = MORE.toys.life;
MORE.toys.life = (d, light) => {
  if (!d.folk.some(f => f[1] === "twins" && f[5].half)) return all(d, light);
  if (!now.has(d)) now.set(d, { ...d, folk: d.folk.map(f => f[1] === "twins" && f[5].half ? [f[0], "twin" + f[5].half + (f[5].lone ? "L" : ""), ...f.slice(2)] : f) });
  all(now.get(d), light);
};

// what was in the pocket is in the hand of the one it belongs to
const warm = e => e === "fire" || e === "charge" || e === "light";
const pocket = (d, x, y, light, o) => { if (!d.e) return; const X = x + (d.want ? 9 : 0) + (d.half && !d.lone ? (d.half === "red" ? 7 : -1) : (d.half ? d.half === "red" : warm(d.e)) ? 12 : -4) * o.face,
  high = (d.half ? d.half === "red" : warm(d.e)) && (d.pose === "glad" && Math.sin(time * 1.1 + o.seed * 9) > .2 || time - o.at < 1.2 && o.act === "glad");      // red holds it up when glad: the same moment as `person` in toys_life.js
  spr("o_hand" + d.e, X + (high ? 2 * o.face : 0), y + 1.6, { z: high ? 24 : 8, w: 9, h: 11 }); light(X, y + 4, 14, 40, EL[d.e], .4); };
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
