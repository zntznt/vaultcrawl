"use strict";
// The diver: what they do, drawn. The rule is in web/folk/diver.py
{
// The hole he stands in, a piece of water cut out of the floor with the pale edge toward the light, its near half once more to lie over his boots, and one link of his air hose.
const C = { p: "#e6f1dc", w: "#7cc8b8", W: "#2c7a80", d: "#154250", k: "#0a1c2a", o: "#c49458", O: "#63402c" };
const HOLE = [".......kkkkkkkkkkkkkk.......", "....kkkddddddddddddddkkk....", "..kkddWWWWWWWWWWWWWWWWddpp..", ".kddWWWWwwwwwWWWWWWWWWWWdpp.", "kddWWWWWWWWWWWWWWwwwwWWWWdpp", "kddWWWWWWWWWWWWWWWWWWWWWWdpp", ".kddWWWWWwwwwwwWWWWWWWWWdpp.", "..kkddWWWWWWWWWWWWWWWWddpp..", "....pppddddddddddddddppp....", ".......pppppppppppppp......."];
const LINK = [".ppp..", "poooO.", "pooOOk", ".OOOkk", "..kkk."];
MORE.sprites.push(make => { for (const [n, rows] of [["fdhole", HOLE], ["fdlip", HOLE.slice(5)], ["fdlink", LINK]]) make(n, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, rgb(C[c]), n === "fdlink" ? .1 : .18)))); });

const SEA = [.5, .95, .95], PALE = [1, .92, .74];
const splash = (x, y) => { hoop(x, y, 4, 34, .5, SEA, { n: 40 }); if (!calm) burst(x, y, "", 14, SEA, .7); };

MORE.folk.diver = (d, x, y, light, o) => {
  if (d.pose !== "under" && d.pose !== "hole") return;
  const under = d.pose === "under", [i, j] = d.line || [0, 0], far = Math.hypot(i, j) || 1;
  const X = x + 9 * !!d.want;
  if (under) spr("fdhole", x, y + 5, { m: 5, w: 22, h: 8 });
  else { spr("fdhole", X, y - 1, { m: 6, z: -3, w: 34, h: 14 }); spr("fdlip", X, y + 3, { m: 6, z: 1, w: 34, h: 7 }); }      // the water behind him, then the near half over his boots: he stands in it
  // his hose runs off along the floor, the way he goes, and is under it after a step and a half. Its links creep toward where he is bound
  const run = calm ? 0 : (time * (under ? -.5 : .5) % 1 + 1) % 1;
  for (let n = 0; n < 7; n++) { const u = 12 + (n + run) * 6.4, w = Math.sin((n + run) * 1.1) * 3; spr("fdlink", x + i / far * u - j / far * w, y + 3 + j / far * u * .9 + i / far * w, { m: 5, k: 1 - Math.max(0, n + run - 4) / 4 }); }
  if (under) {                                   // breath coming up
    for (let n = 0; n < 5; n++) { const t = calm ? n / 5 : (time * .7 + n / 5) % 1, r = 2 + (n % 3); spr({ w: r, h: r }, x + Math.sin(n * 2.4) * 8, y + 2, { m: 3, z: 2 + t * 20, c: SEA, k: 1.3 * (1 - t) }); }
  } else {                                       // everything inside this square goes with him
    const s = T * 3 - 4, beat = calm ? 1 : .75 + .25 * Math.sin(time * (d.t < 2 ? 9 : 4));
    for (let n = -s; n <= s; n += 8) for (const e of [-1, 1]) { spr({ w: 4, h: 2 }, x + n, y - 4 + e * s, { m: 8, z: 1, c: SEA, k: beat }); spr({ w: 2, h: 4 }, x + e * s, y - 4 + n, { m: 8, z: 1, c: SEA, k: beat }); }
  }
  if (d.t) tagline(`${d.t}`, x + 20, y + 12, 4, PALE);
};

const told = MORE.acts.life;
MORE.acts.life = f => { told(f); if (f.k !== "diver" || !["dive", "sink", "up", "fish", "pour", "took"].includes(f.what)) return;
  const [x, y] = px2(f.at); splash(x, y + 5); if (f.what === "took") { const [X, Y] = px2(f.to); later(calm ? 0 : .15, () => splash(X, Y + 5)); } };
}
