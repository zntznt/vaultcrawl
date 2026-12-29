"use strict";
// Even: how it looks, and its sign by the door. The rule is in web/heavy/scale.py
{
// A tally: one stick, notched across and split down its length, so that both halves carry the same count. It has one half, and whoever is near enough to count has the other.
const INK = Object.fromEntries(Object.entries({ p: "#f6ebc8", P: "#d5c194", q: "#a98f68", d: "#5e2321", r: "#de7543", k: "#1a1016" }).map(([k, v]) => [k, rgb(v)]));
const HALF = [".pppk", "pPPqk", "prrdk", "pPPqk", "prrdk", "pPPqk", "pPPqk", "prrdk", "pPPqk", "prrdk", "pPPqk", "prrdk", "pPPqk", "pPPqk", ".qqk."];
const LIES = ["..pppppppppppppppppp....", ".pPPrPPrPPPrPrPrPPPPPp..", "pPPPrPPrPPPrPrPrPPPPqk..", ".kkkdkkdkkkdkdkdkkkkk...", "........................", "....pppppppppppppppppp..", "...pPPrPPrPPPrPrPrPPPPPp", "..pPPPrPPrPPPrPrPrPPPPqk", "...kkkdkkdkkkdkdkdkkkkk."];
MORE.sprites.push(make => { for (const [name, rows] of [["half", HALF], ["lies", LIES]]) make("ev" + name, Math.max(...rows.map(r => r.length)), rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INK[c], .14)))); });
const PALE = [1, .92, .74], HOT = [1.3, .6, .3], UP = 26;      // UP: as far in front as something almost a square further down
const half = (x, y, z, side, n) => { const dip = n && !calm ? 2 * Math.sin(time * 7) : 0; spr("evhalf", x + 15 * side, y + UP, { m: 6, z: UP + z - dip, flip: side, c: n ? [1.4, 1.2, 1] : [1, 1, 1] }); if (n) tagline(`-${n}`, x + 15 * side, y + UP + 1, UP + z + 17 - dip, HOT); };
MORE.heavy.scale = {
  draw(o, x, y, ...rest) {                       // toys_heavy.js spreads `at`, which has a height in it as well: the light is what comes last
    const light = rest.at(-1);
    if (o.asleep || !o.more) return;
    half(x, y, 22, -1, o.more.due);
    for (const [cx, cy, n] of o.more.near) half(...px2([cx, cy]), 2, 1, n);      // what each of them will have lost when this turn ends
    if (o.more.due) light(x, y, 18, 60, HOT, .35);
  },
  door(o, x, y, light) { spr({ w: 24, h: 8 }, x - 12, y + 4, { m: 3, c: [.03, .03, .06], k: .5 }); spr("evlies", x - 13, y + 14, { m: 6, z: 11, c: [1.25, 1.2, 1.1] }); light(x - 13, y, 10, 34, PALE, .3); }      // to one side: you stand in front of the middle,
};
// what they lost runs over to it, and it loses the same
MORE.acts.even = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - x, LX), dy = nigh(Y - y, LY); cry(`-${f.n}`, x + 15, y, HOT, 30);
  for (let i = 0; i <= 12; i++) later(.1 + i * .016, () => bit({ x: x + dx * i / 12, y: y + dy * i / 12 + 4, h: 14 + 8 * Math.sin(i / 12 * Math.PI), g: 0, life: .4, c: i % 2 ? PALE : HOT, k: 1.6 })); later(.32, () => hoop(x + dx, y + dy + 5, 18, 5, .22, HOT, { n: 20 })); };
}
