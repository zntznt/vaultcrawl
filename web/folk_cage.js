"use strict";
// The one with the cage: what they do, drawn. The rule is in web/folk/cage.py
// What is in the cage is to be seen through its bars, and the straw she carries them to lies on the floor.
{
MORE.sprites.push(make => { const K = rgb("#0a0d16"), S = ["#6b4a26", "#a87c3c", "#d8b25c", "#fbe6a4"].map(c => rgb(c));
  make("fcbars", 13, 13, g => { for (let y = 0; y < 13; y++) { const w = [2, 4, 5][y] ?? 6; for (let x = -w; x <= w; x++) if (!y || Math.abs(x) === w || Math.abs(x) === 2) g.p(6 + x, y, rgb(x < 1 ? "#fbe6a8" : "#e8bc68"), .2); } });      // the front of it, over whoever sits inside: the same bars as in people_cage.js
  make("fcstraw", 46, 34, g => { for (let i = 0; i < 46; i++) { const a = hash(i, 1) * 6.283, r = 5 + hash(i, 2) * 13, x = 23 + Math.cos(a) * r, y = 17 + Math.sin(a) * r * .68, b = hash(i, 3) * 3.14, n = 4 + hash(i, 4) * 4; for (let j = -n; j <= n; j++) { const X = x + Math.cos(b) * j * .6, Y = y + Math.sin(b) * j * .4; g.p(X, Y + 1, K); } for (let j = -n; j <= n; j++) g.p(x + Math.cos(b) * j * .6, y + Math.sin(b) * j * .4, S[1 + (hash(i, 5) * 3 | 0)]); } }); });

MORE.folk.cage = (d, x, y, light, o) => { if (!d.cage) return; const [kind, what] = d.cage, s = o.face || 1, up = d.pose === "glad" && Math.sin(time * 1.1 + o.seed * 9) > .2 || time - o.at < 1.2 && o.act === "glad";      // as the figure holds it
  const hop = o.k < 1 && !calm ? Math.sin(o.k * 3.1416) * 4 : 0, X = x + (d.want ? 9 : 0) + 14.5 * s, z = (up ? 12.4 : o.k < 1 ? 5.4 : 4.4) + hop, shake = calm ? 0 : Math.sin(time * 31);
  if (kind === "animal") { const f = "li" + what + (calm ? 0 : (time * 1.7 | 0) & 1), a = atlas.S[f]; if (a) spr(f, X, y + 1.4, { z: z + 1, w: 12, h: Math.min(12, 12 * a.h / a.w), flip: s }); else for (const i of [-2, 2]) spr({ w: 2, h: 2 }, X + i, y + 1.4, { m: 3, z: z + 6, c: [1, .95, .7], k: Math.sin(time * 2) > .95 ? 0 : 1.3 }); }
  else if (kind === "crystal" || kind === "egg") { spr("o_hand" + what, X, y + 1.4, { z: z + 1, w: 9, h: 11 }); light(X, y, z + 6, 46, EL[what], .5); }
  else { const c = EL[what[(calm ? 0 : time * 5 | 0) % what.length]]; spr({ w: 9, h: 9 }, X + shake * .6, y + 1.4, { m: 3, z: z + 2, c, k: .8 + .3 * shake }); light(X, y, z + 6, 90, c, .9 + .2 * shake); if (!calm && Math.random() < .12) bit({ x: X, y: y + 2, h: z + 8, vx: (Math.random() - .5) * 26, vh: 16, g: 60, life: .5, c, k: 1.2 }); }
  spr("fcbars", X, y + 1.8, { z: z + 1.4, flip: s }); };

MORE.each.push(() => { for (const f of st.toys.life?.folk || []) if (f[1] === "cage" && f[5].fold) { const [x, y] = px2(f[5].fold), i = idx(tileX(2 * f[5].fold[0]), tileY(2 * f[5].fold[1])); if ((known[i] || 0) > .1) spr("fcstraw", x, y + 17, { m: 5 }); } });
}
