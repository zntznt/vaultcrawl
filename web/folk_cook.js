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

const px = c => (2 * c + .5) * T, eye = (x, y) => vis[idx(clamp(tileX(x / T | 0), 0, M.W - 1), clamp(tileY((y - 5) / T | 0), 0, M.H - 1))] || 0;
const SOUP = [1, .78, .46], chip = (k, x, y, o) => spr(k === "weed" || k === "fish" ? "ck" + k : "o_hand" + k, x, y, o);
MORE.folk.cook = (d, x, y, light, o) => {
  const f = o.face || 1, bob = calm ? 0 : Math.sin(time * 5) * .8, load = d.e || d.has, up = d.pose === "glad" && Math.sin(time * 1.1 + o.seed * 9) > .2 || time - o.at < 1.2 && o.act === "glad" ? 7 : 0;      // up: the ladle goes up when he is glad
  if (load) { chip(load, x + 17 * f, y + 3, { z: 19 + up + bob, w: 14, h: 15 }); if (EL[load]) light(x + 14 * f, y, 14, 46, EL[load], .45); }      // on the ladle
  if (d.bowl) { spr("ckbowl", x + 17 * f, y + 2.8, { z: 13 + up + bob, w: 13, h: 8 }); light(x, y, 16, 50, SOUP, .4); }
  if (!d.pot) { spr("ckpot", x - 15 * f, y + .6, { z: 6, w: 20, h: 13, flip: f }); return; }                                     // taken along behind him, on his own handle
  const X = px(d.pot[0]), Y = px(d.pot[1]) + 10, hot = d.stage === "cook" || d.stage === "serve", n = d.in.length, shake = d.stage === "cook" && !calm ? Math.sin(time * 21) * .7 : 0;
  spr({ w: 36, h: 10 }, X, Y + 2, { m: 4 });
  if (hot) { spr("ckfire" + (calm ? 0 : time * 7 & 1), X, Y + 3, { w: 26, h: 12 }); light(X, Y, 26, 96, [1, .56, .22], .6 + (calm ? 0 : .07 * Math.sin(time * 9))); }
  spr("ckpot", X + shake, Y + 1, { z: hot ? 5 : 1, w: 36, h: 24 });
  d.in.forEach((k, i) => { const a = X + (i - (n - 1) / 2) * 8, z = (hot ? 24 : 20) + (hot && !calm ? Math.sin(time * 3 + i * 2) * 1.6 : 0); chip(k, a + shake, Y + .6, { z, w: 11, h: 13 }); if (EL[k]) light(a, Y, 10, 38, EL[k], .3); });      // what is in it looks out over the rim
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
