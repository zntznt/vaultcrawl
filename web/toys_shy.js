"use strict";
// Burnt twice, it shies. The rule is web/toys/shy.py
{
// What it has had enough of it wears: a scrap of that colour pinned to it, singed along one side, with the sign on it. Where it will step aside to lies that colour again,
// as the print of a cloven hoof, and a row of snips leads there: bright if that is settled for this turn, dull if it is what something you could do now would come to.
// What it was winding up goes out then: those squares have a snipped corner.
const data = () => st.toys.shy, short = w => w.name.split(" of ")[0], CLOTH = ["....ppppp......", ".ccccccccccc...", "ccccccccccccc..", "cccccccccccccb.", "ccccccccccccbb.", "cccccccccccccb.", "cccccccccccbbb.", "ccccccccccccb..", "cccccccccccbb..", "ccccccccccccbb.", "cccccccccccbb..", "c.cc.ccc.cbbb..", ".c..c..c...b..."];
const HOOF = ["...cc...cc...", "..ccc...ccc..", ".cccc...cccc.", ".cccc...cccc.", "ccccc...ccccc", "ccccc...ccccc", "ccccc...ccccc", "ccccc...ccccc", ".cccc...cccc.", ".............", ".ccc.....ccc.", ".ccc.....ccc."], paint = e => EL[e].map(v => .1 + v * .95);
MORE.sprites.push((make, tri, { dark }) => { const cut = (name, rows) => make(name, rows[0].length + 2, rows.length + 2, g => { rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x + 1, y + 1, c === "b" ? rgb("#2a1a20") : c === "p" ? rgb("#f4e8c8") : [255, 255, 255].map(v => v * (y < 1 ? 1 : y > 7 ? .62 : .82)), c === "b" ? 0 : .15))); g.outline(dark); });
  cut("shscrap", CLOTH); cut("shhoof", HOOF); });
const step = ([, a, b, e, out], sure) => { const [x, y] = px2(a), [X, Y] = px2(b), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.max(2, Math.hypot(dx, dy) / 8 | 0), up = (peek || st.marks).some(m => m[0] === b[0] && m[1] === b[1]) ? 11 : 0, c = EL[e];
  for (let i = 1; i < n; i++) { const u = (i + (calm || !sure ? 0 : time * 1.4 % 1)) / n; if (u < .9) spr({ w: 3, h: 3 }, x + dx * u, y + 9 + dy * u + (i & 1 ? 2 : -2), { m: 3, z: 1, c, k: sure ? 1.3 : .6 }); }
  spr("shhoof", x + dx + up, y + dy + 13 - up, { m: 6, z: 1 + (sure && !calm ? Math.max(0, Math.sin(time * 5)) * 2 : 0), c: paint(e).map(v => v * (sure ? 1 : .75)), k: sure ? .6 : .3 });
  for (const t of out || []) { const [p, q] = px2(t); for (let i = 0; i < 4; i++) spr({ w: 4, h: 4 }, p - 14 + i * 4, q - 2 - i * 4, { m: 3, z: 0, c: [1, .92, .74], k: .9 }); } };
MORE.toys.shy = d => { if (!st.alive) return;
  for (const [id, es] of d.worn) { const w = find(id); if (!w) continue; const [x, y] = at(w); es.forEach((e, i) => { const X = x + 11 * (w.face || 1) - i * 11, Z = 13 + (calm ? 0 : Math.sin(time * 3 + i + x) * .8); spr("shscrap", X, y + 9, { m: 9, z: Z, c: paint(e) }); spr("sign" + e, X - 1, y + 17.1, { m: 6, z: Z + 10, c: [1.25, 1.2, 1.05], k: .9 }); }); }
  const said = new Set(d.goes.map(g => g[0] + ":" + g[2])); for (const g of d.goes) step(g, true);
  for (const g of Object.values(st.aside || {}).flat()) if (!said.has(g[0] + ":" + g[2])) { said.add(g[0] + ":" + g[2]); step(g, false); } };
MORE.acts.shies = f => { const [x, y] = px2(f.at), c = ELS[f.what]; for (let i = 0; i < 9; i++) bit({ x: x + (i % 3 - 1) * 6, y: y + 6, h: 16, vx: (i % 5 - 2) * 14, vh: 30, g: 80, life: .6, c: i & 1 ? c : [.96, .92, .78], k: 1.3 });
  for (const t of f.out) { const [X, Y] = px2(t); for (let i = 0; i < 4; i++) bit({ x: X + (i - 1.5) * 6, y: Y + 4, h: 4, vh: 14, g: 50, life: .45, c: [.96, .92, .78], k: 1 }); } };

// ---- said, where you point
const many = n => n === 1 ? "once" : n === 2 ? "twice" : `${n} times`;
MORE.of.push(w => { const o = data()?.worn.find(o => o[0] === w.id), g = data()?.goes.find(g => g[0] === w.id); if (!o) return "";
  const once = Object.entries(o[2]).filter(([e]) => !o[1].includes(e)).map(([e, n]) => `${many(n)} by ${e}`).join(", ");
  return (g ? ` It steps aside from the ${g[3]} this turn${w.wind ? ", and lets go of its attack" : ""}.` : o[1].length ? ` It has had enough of ${o[1].join(" and ")}: the next that comes within a turn of it, it takes one step away, once` : "") + (once ? ` Hurt ${once} so far.` : ""); });
MORE.tips.push((cx, cy) => { const g = data()?.goes.find(g => g[2][0] === cx && g[2][1] === cy), o = g || Object.values(st.aside || {}).flat().find(g => g[2][0] === cx && g[2][1] === cy), w = o && find(o[0]); if (!w) return null;
  return [`${short(w)} ${g ? "steps aside to here this turn" : "would step aside to here"}`, `It has been hurt twice by ${o[3]}, and steps out of the next, the way that leads furthest from you.${w.wind ? " Its attack goes out." : ""}`]; });
MORE.help.push(() => ["", "Burnt twice, it shies", "A creature hurt twice by one colour wears a scrap of it. When that colour is next about to go off under it, it takes one straight step to a quiet square, as far from you as it can, and lets go of its attack. Then the scrap is off until it has slept. Right under it there is no quiet square beside it: it stays and is hurt. So hurt it, or move it, and stand on the side it should not go to. It cannot while it is open, and a machine is too quick for it."]);
}
