"use strict";
// Starving: how it looks, and its sign by the door. The rule is in web/heavy/hunger.py
{
// One pocket cut out of paper hangs open at its belly, and what it has eaten stands in there, small, each in its own light: count them, and the number
// over the pocket is what they do together. Crumbs run to what it goes for next. By its door lie crystals with nothing left in them.
const INK = Object.fromEntries(Object.entries({ p: "#f6ebc8", P: "#d5c194", q: "#a98f68", d: "#241722", k: "#120b14", g: "#b9b3b0", G: "#817a80", h: "#4a434e" }).map(([k, v]) => [k, rgb(v)]));
const POCKET = [".kkkkkkkkkkkkkkkkkkkkkkkkk.", "kpPpppPppppPppppPpppPpppPqk", "kpddddddddddddddddddddddPqk", "kpdddddddddddddddddddddddqk", "kPddddddddddddddddddddddPqk", "kpdddddddddddddddddddddddqk", "kpddddddddddddddddddddddPqk", ".kPdddddddddddddddddddddqk.", ".kpPddddddddddddddddddPqqk.", "..kppPPPPPPPPPPPPPPPPqqqk..", "...kkqqqqqqqqqqqqqqqqkkk...", ".....kkkkkkkkkkkkkkkkk....."];
// two of them: one that still stands, open at the top, and one fallen over and trodden flat
const SHELL = [["...k.....", "..kpk..k.", "..kpgkkGk", ".kpghkhGk", ".kpghhhGk", "kpghhhhGk", "kpghhhGhk", "kPghhhGhk", ".kPggGhk.", "..kkkkk.."], ["....kkkk...", "..kkpppgk..", ".kppghhhGk.", "kpghhhhhhGk", "kPgGhhkhGhk", ".kkGGkkGhk.", "...kk..kk.."]];
MORE.sprites.push(make => { for (const [n, rows] of [["hgpocket", POCKET], ["hgshell0", SHELL[0]], ["hgshell1", SHELL[1]]]) make(n, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INK[c], c === "p" ? .25 : c === "d" || c === "k" ? 0 : .1)))); });
const PALE = [1, .92, .74], COLD = [.62, .58, .6], LIE = [[-12, 6, 0], [9, 10, 1], [-2, 14, 0], [13, 1, 0], [-15, 13, 1], [3, 3, 1]];

MORE.heavy.hunger = {
  draw(o, x, y, ...rest) { const light = rest.at(-1), {      // the last one: `at` hands over a lift as well
      belly, worth, goes, eats } = o.more, w = find(o.id), n = Math.min(5, belly.length), sway = calm ? 0 : Math.round(Math.sin(time * 1.7) * 1);
    if (goes) { const [X, Y] = px2(goes), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), m = Math.max(2, Math.hypot(dx, dy) / 9 | 0);      // crumbs, drawn towards it
      for (let i = 1; i < m; i++) { const u = (i + (calm ? 0 : 1 - time * (eats ? 2.2 : .8) % 1)) / m; if (u < .95) spr({ w: 3, h: 3 }, x + dx * u, y + dy * u + 9, { m: 3, z: eats ? 3 + Math.sin(u * 3.14) * 9 : 1, c: PALE, k: eats ? 1.3 : .7 }); }
      brackets(x + dx, y + dy, PALE, eats ? 1.1 : .55); }
    if (o.asleep && !belly.length) return;
    spr("hgpocket", x, y + 7.2, { z: 10 + sway });
    belly.slice(-5).forEach((e, i) => { const k = ELEMENTS[e], a = x + (i - (n - 1) / 2) * (n > 4 ? 4.4 : 5.4); spr("o_hand" + k, a, y + 7.4 + i * .02, { z: 13 + sway + (calm ? 0 : Math.max(0, Math.sin(time * 5 + i * 2)) * 1.5), w: 6, h: 8 }); if (i < 3) light(a, y + 6, 16, 34, EL[k], .4); });
    if (worth) tagline(String(worth), x, y + 8, 24 + sway, worth >= (w?.hp ?? 1e9) ? [1.4, .6, .3] : PALE); },
  door(o, x, y) { for (const [i, j, k] of LIE.slice(0, o.out.shells)) spr("hgshell" + k, x + i, y + j, { m: 5, c: [.92, .92, .92], flip: i < 0 ? 1 : -1 }); } };

MORE.acts.eats = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), e = ELEMENTS[f.what], c = EL[e]; if (!(vis[idx(tileX(2 * f.to[0]), tileY(2 * f.to[1]))] > .2)) return;
  for (let i = 0; i < 12; i++) later(i * .018, () => { const u = i / 11; bit({ x: x + dx * u, y: y + dy * u + 6, h: 6 + Math.sin(u * 3.14) * 18, g: 0, life: .3, c: i & 1 ? c : PALE, k: 1.8 }); });
  later(.22, () => { shake = Math.max(shake, 3); burst(x + dx, y + dy + 6, "", 8, c, .6); cry(`eats ${e}`, x + dx, y + dy, c, 46); }); };
MORE.acts.belly = f => { const [x, y] = px2(f.at); shake = Math.max(shake, 4 + f.what.length * 2); f.what.forEach((e, i) => later(i * .05, () => { const c = EL[ELEMENTS[e]]; burst(x, y + 4, "", 10, c, 1 + i * .3); hoop(x, y + 4, 6, 26 + i * 12, .4, c, { n: 40 }); })); };
}
