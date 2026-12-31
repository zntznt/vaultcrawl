"use strict";
// Unlit: how it looks, and its sign by the door. The rule is in web/heavy/gloam.py
{
// One cut-out: a lantern of folded card. Out, it hangs over whoever carries the burden, and lies on its side by the door. Lit, it shines, and a dot under it stands for each turn that is left of that.
const INK = Object.fromEntries(Object.entries({ p: "#f6ebc8", P: "#c9b88c", q: "#8d7a5a", d: "#4a3a34", k: "#1a1016", g: "#5b5a66", G: "#3d3b49", y: "#ffd76a", Y: "#fff3c0", o: "#e08a3c" }).map(([k, v]) => [k, rgb(v)]));
const OUT = ["....pq....", "...p..q...", "..pppppq..", ".pPPPPPPq.", ".pggpgGGq.", ".pggpgGGq.", ".pggpgGGq.", ".pggpGGGq.", ".pPPPPPPq.", "..qqqqqk.."], LIT = OUT.map(r => r.replace(/g/g, "y").replace(/G/g, "o").replace("ypy", "yYy"));
const LAID = OUT[0].split("").map((_, x) => OUT.map(r => r[x]).reverse().join(""));
MORE.sprites.push(make => { for (const [name, rows] of Object.entries({ gloamout: OUT, gloamlit: LIT, gloamlaid: LAID })) make(name, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INK[c], .14)))); });
const those = () => (st.toys.heavy?.list || []).filter(o => o.kind === "gloam" && o.more), waits = () => those().flatMap(o => o.more.waits), key = t => t[0] + "," + t[1];
// A mark that waits is as plain to see as any other, colours and all, and lies quite still. It has no number and no dots, because it has no time
// (game.js, where marks are drawn, is loaded after this: so it is taken over just before the first of them is)
let drawn = null; MORE.each.push(() => { if (!drawn) { drawn = threats; threats = still; } });
const still = light => { const W = waits(), hid = new Set(W.map(key)); if (!W.length) return drawn(light);
  const all = st.marks, p = peek; st.marks = all.filter(m => !hid.has(key(m))); if (p) peek = p.filter(m => m[2] === 1 || !hid.has(key(m)));
  try { drawn(light); } finally { st.marks = all; peek = p; }
  for (const [x, y, mask] of W) { const [X, Y] = px2([x, y]), c = mixOf(mask), es = ELEMENTS.filter((_, i) => mask >> i & 1);
    for (let q = 0; q < 4; q++) spr("threat" + q, X + (q & 1 ? 8 : -8), Y + (q > 1 ? 16 : 0), { m: 5, c: c[q % c.length].map(v => v * .42), k: .42 });
    es.forEach((e, i) => spr("sign" + e, X + (i - (es.length - 1) / 2) * 9, Y + 34, { m: 6, z: 19, c: [.62, .6, .6], k: .55 })); } };
MORE.heavy.gloam = {
  draw(o, x, y, ...rest) { const light = rest.at(-1), n = o.more.light,      // the last one: a height comes before it
      sway = calm ? 0 : Math.sin(time * 1.6 + x) * 1.5;
    spr(n ? "gloamlit" : "gloamout", x + sway, y + 3, { m: 6, z: 62, c: n ? [1.2, 1.1, .9] : [.8, .78, .8], k: n ? 1.2 : .2 });
    if (!n) return; for (let i = 0; i < Math.min(n, o.more.most); i++) spr({ w: 4, h: 4 }, x + (i - (n - 1) / 2) * 7, y + 3, { m: 3, z: 56, c: [1.2, 1, .55], k: 1.7 }); light(x, y, 40, 120, [1, .8, .42], .8); },
  door(o, x, y) { spr("gloamlaid", x + 9, y + 6, { m: 6, c: [.95, .92, .9], k: .25 }); },
};
MORE.tips.push((cx, cy) => { const w = waits().find(t => t[0] === cx && t[1] === cy); return w && [ELEMENTS.filter((_, i) => w[2] >> i & 1).join(" and ") || "a mark", "This mark does not say when it goes off."]; });
}
