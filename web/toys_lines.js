"use strict";
// A loaded thing closes its row and column to its colour. The rule is web/toys/lines.py
{
// One sign: a bookmark in that colour, a narrow ribbon with a notch cut in its end, hung over the edge of a square. It is on the squares round you, for the
// colours of whoever is awake, and it is bright where an attack has a hole for it. From there a thread of scraps runs back to the thing that keeps the hole.
// Whoever is shut out has a hook in that thing, and the thread runs from it.
const dataOf = () => st.toys.lines, hueAt = e => ELS[e], HOT = [1.25, .55, .25];
const MARK = ["ppppp", "ppppp", "qqqqq", "ppppp", "ppppp", "ppppp", "ppppp", "ppppp", "pp.pp", "p...p"], HOOK = ["......pp", "......pp", "......pp", "p.....pp", "pp....pp", "ppp...pp", "pp....pp", ".pp..pp.", "..pppp.."];
MORE.sprites.push((make, tri, { dark }) => { const lit = rgb("#ffffff"), low = rgb("#8d8d96"); for (const [name, cut] of [["lnmark", MARK], ["lnhook", HOOK]]) make(name, cut[0].length + 2, cut.length + 2, g => { cut.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x + 1, y + 1, c === "q" ? low : lit, .1))); g.outline(dark); }); });
const dashes = (a, b, c, k, run) => { const [x, y] = px2(a), [X, Y] = px2(b), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.max(1, Math.hypot(dx, dy) / 10 | 0);
  for (let i = 1; i < n; i++) { const u = (i + (run && !calm ? time * 3 % 1 : 0)) / n; spr({ w: dx ? 5 : 2, h: dx ? 2 : 5 }, x + dx * u, y + dy * u + 5, { m: 3, c, k }); } };
MORE.toys.lines = ({ lines, holes, tug }) => {
  if (!st.alive) return; const hole = new Set(holes.map(String)), here = [st.me.x, st.me.y], stacked = {};
  for (const [from, e, squares] of lines) { const c = hueAt(e);
    for (const t of squares) { const own = t[0] === here[0] && t[1] === here[1], open = hole.has([...t, e].join()), near = Math.max(Math.abs(t[0] - here[0]), Math.abs(t[1] - here[1])) < 2; if (!own && !open && !near) continue;
      const n = stacked[t] = (stacked[t] || 0) + 1, [X, Y] = px2(t), hot = own || open; if (n < 5) spr("lnmark", X + (n % 2 ? -12 : 12), Y + (n < 3 ? -4 : 9), { m: 6, c, k: hot ? .9 : .3 });
      if (hot) dashes(from, t, c, own ? .8 : .45); } }
  for (const [x, y, X, Y] of tug) { dashes([X, Y], [x, y], HOT, 1.3, true); const [a, b] = px2([X, Y]); spr("lnhook", a + 3, b + 17, { m: 6, z: 14 + (calm ? 0 : Math.sin(time * 5) * 1.5), c: HOT, k: 1 }); }
};
const flash = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), c = hueAt(f.what); for (let i = 0; i <= 14; i++) later(i * .01, () => bit({ x: x + dx * i / 14, y: y + dy * i / 14 + 5, h: 5, g: 0, life: .5, c, k: 1.5 })); };
MORE.acts.tug = flash;
MORE.acts.clash = f => { flash(f); shake = Math.max(shake, 6); };
MORE.tips.push((cx, cy) => { const d = dataOf(); if (!d || (peek || st.marks).some(m => m[0] === cx && m[1] === cy)) return null; const is = ([x, y]) => x === cx && y === cy, on = [...new Set(d.lines.filter(l => l[2].some(is)).map(l => ELEMENTS[l[1]]))]; if (!on.length) return null;
  const pulled = d.tug.some(t => is([t[2], t[3]])); return [`Closed to ${on.join(" and ")}`, `No attack is drawn in ${on.join(" or ")} here: something of that colour lies in this row or column. What is thrown still lands.${pulled ? " Somebody is shut out, and sets this off next." : ""}`]; });
MORE.help.push(() => ["", "One colour to a line", "A crystal or a body closes its row and column to its own colour, four squares each way until something solid. An attack has a hole there. Whoever is shut out altogether sets it off. Two of a colour that come to rest in one line, up to six apart, both go off, and all between them."]);
}
