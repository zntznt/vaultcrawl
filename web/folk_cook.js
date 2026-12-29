"use strict";
// The cook: what they do, drawn. The rule is in web/folk/cook.py
{
// Cut out and folded like the rest: a pot of one dark sheet with a pale rim to the light, a flame of two, a bowl, a sprig, a fish.
const INK = Object.fromEntries(Object.entries({ p: "#fbeec8", P: "#d9c294", q: "#a07c58", z: "#7d93a3", Z: "#4a5c6c", s: "#2c3746", k: "#12101a", o: "#e8714e", O: "#a93a34", y: "#ffd27a", g: "#77ad4a", G: "#33692f", b: "#7fb2de", B: "#2f6299" }).map(([k, v]) => [k, rgb(v)]));
const CUT = {
  pot: ["....zzzzzzzzzzzzzzzz....", "..zpppppppppppppppppZs..", ".zpkkkkkkkkkkkkkkkkkkZs.", ".zZkkkkkkkkkkkkkkkkkkZs.", "..zpppppppppppppppZZZs..", "zz.zpZZZZZZZZZZZZZZss.zs", "z.szpZZZZZZZZZZZZZZssz.s", "z.szpZZZZZZZZZZZZZZssz.s", ".zszpZZZZZZZZZZZZZZsszs.", "...zpZooooooooooooZss...", "...zpZOOOOOOOOOOOOZss...", "...zpZZZZZZZZZZZZZZss...", "....zZZZZZZZZZZZZZss....", ".....zZZZZZZZZZZsss.....", ".....zs.sssssss.zs......", ".....zs.........zs......"],
  fire0: ["....y.......", "...oy...y...", "...oyo.oy...", ".o.oyyooyo..", ".ooyyyyyyoo.", "OooyyyyyyooO", ".OOooooooOO."],
  fire1: ["........y...", "...y...yo...", "..oy..oyo...", ".ooyo.oyyoo.", ".oyyyooyyyo.", "OooyyyyyyooO", ".OOooooooOO."],
  bowl: ["pppppppppp", "poyoyyoyoq", ".PPPPPPPq.", ".PPPPPPqq.", "..PPPPqq..", "...qqq...."],
  weed: ["...g...", ".g.gG..", ".ggg.g.", "..ggGg.", ".g.gG..", "..ggG..", "...G...", "...G..."],
  fish: ["....bbb....", "b.bbbbbbB..", "bbbbBbbbpk.", "b.BBbbbbbB.", "B..BBBBB..."],
};
MORE.sprites.push(make => { for (const [n, rows] of Object.entries(CUT)) make("ck" + n, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INK[c], n.startsWith("fire") ? .8 : .1)))); });

const SOUP = [1, .78, .46], chip = (k, x, y, o) => spr(k === "weed" || k === "fish" ? "ck" + k : "o_hand" + k, x, y, o);
MORE.folk.cook = (d, x, y, light, o) => {
  const f = o.face || 1, bob = calm ? 0 : Math.sin(time * 5) * .8, load = d.e || d.has;
  if (load) { chip(load, x + 17 * f, y + 3, { z: 33 + bob }); if (EL[load]) glim(light, x + 14 * f, y, 14, 46, EL[load], .45); }      // on the ladle
  if (d.bowl) { spr("ckbowl", x + 13 * f, y + 3, { z: 20 + bob, w: 13, h: 8 }); glim(light, x, y, 16, 50, SOUP, .4); }
  if (!d.pot) { spr("ckpot", x - 9 * f, y + 2, { z: 14, w: 20, h: 13, flip: f }); return; }                                       // on his back
  const X = px(d.pot[0]), Y = px(d.pot[1]) + 10, hot = d.stage === "cook" || d.stage === "serve", n = d.in.length, shake = d.stage === "cook" && !calm ? Math.sin(time * 21) * .7 : 0;
  spr({ w: 30, h: 9 }, X, Y + 2, { m: 4 });
  if (hot) { spr("ckfire" + (calm ? 0 : time * 7 & 1), X, Y + 3, { w: 20, h: 9 }); glim(light, X, Y, 26, 96, [1, .56, .22], .6 + (calm ? 0 : .07 * Math.sin(time * 9))); }
  spr("ckpot", X + shake, Y + 1, { z: hot ? 5 : 1, w: 30, h: 20 });
  d.in.forEach((k, i) => { const a = X + (i - (n - 1) / 2) * 7, z = (hot ? 19 : 15) + (hot && !calm ? Math.sin(time * 3 + i * 2) * 1.6 : 0); chip(k, a + shake, Y + .6, { z, w: 9, h: 11 }); if (EL[k]) glim(light, a, Y, 10, 38, EL[k], .3); });      // what is in it looks out over the rim
  if (hot && !calm && Math.random() < .12) bit({ x: X + (Math.random() - .5) * 14, y: Y, h: 24, vh: 16, g: -6, life: 1.3, c: [.95, .9, .8], k: .7 });
};
const at2 = f => [px(f.to[0]), px(f.to[1]) + 6], was = MORE.acts.life, DO = {
  plop: ([x, y]) => burst(x, y, "", 7, [.8, .9, 1], .4), stir: ([x, y]) => hoop(x, y, 3, 13, .5, SOUP, { n: 18 }), ready: ([x, y]) => { hoop(x, y, 6, 44, .8, SOUP); burst(x, y, "", 16, SOUP, .6); },
  flat: ([x, y]) => { hoop(x, y, 4, 40, .9, [.85, .9, .95]); burst(x, y, "", 26, [.85, .9, .95], .7); }, ladle: ([x, y], f) => { const c = EL[ELEMENTS[f.e]]; hoop(x, y, 18, 3, .35, c, { n: 24 }); },
  tip: ([x, y]) => { hoop(x, y, 4, 52, .5, [1.2, .5, .26]); burst(x, y, "", 40, SOUP, 1.1); if (!calm) shake = Math.max(shake, 4); }, bowl: ([x, y]) => burst(x, y, "", 10, SOUP, .5), sow: ([x, y]) => burst(x, y, "", 6, [.5, .8, .35], .4), dregs: ([x, y]) => burst(x, y, "", 12, [.5, .8, .35], .6) };
MORE.acts.life = f => { was?.(f); if (f.k === "cook" && f.to && DO[f.what]) { const p = at2(f); if (eye(...p) > .2) DO[f.what](p, f); } };
MORE.tips.push((cx, cy) => { const d = st.toys.life?.folk.find(f => f[1] === "cook" && f[5].pot && f[5].pot[0] === cx && f[5].pot[1] === cy)?.[5]; if (!d) return;
  return ["The cook's pot", [d.in.length ? `In it: ${d.in.join(", ")}.` : "Empty.", d.stage === "serve" ? `A bowl is ${d.n} life.` : "Three things and it cooks. A bowl is 2 life for each different thing.", d.boom ? `Struck, it goes over: ${d.boom} on every square round it.` : ""].filter(Boolean).join(" ")]; });
}
