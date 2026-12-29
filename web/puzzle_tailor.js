"use strict";
// The gongs: brass paper let into the floor, a square each. They light when they are struck, and say how long after the first they came. The rule is web/puzzles/tailor.py
{
const GOLD = [1, .84, .5], LATE = [1, .42, .3], EDGE = rgb("#1c1020"), BRASS = ["#5e3a14", "#9a6420", "#cf9630", "#f2c95c", "#fff0b8"].map(rgb), ROSE = rgb("#c8325a"), TEAL = rgb("#1f8f88");
MORE.sprites.push(make => { for (const lit of [0, 1]) make(lit ? "tagonglit" : "tagong", 32, 32, g => { for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) {
  const u = x - 15.5, v = y - 15.5, d = Math.hypot(u, v), a = Math.atan2(v, u), out = 15.4 - (Math.abs(((a / 6.2832 * 16 + 16) % 1) - .5) < .14 ? 1.6 : 0), nw = u + v < 0; if (d > out) continue;      // snipped round its edge
  const dots = d > 9.6 && d < 12.8 && Math.hypot(u - Math.cos(Math.round(a / .7854) * .7854) * 11.2, v - Math.sin(Math.round(a / .7854) * .7854) * 11.2) < 1.8, up = lit ? 1 : 0;
  const c = d > out - 1.3 ? (nw ? BRASS[4] : EDGE) : dots ? (Math.round(a / .7854) & 1 ? ROSE : TEAL) : d > 13 ? BRASS[2 + up] : d > 9 ? BRASS[0 + up * 3] : d > 7.8 ? (nw ? EDGE : BRASS[3 + up]) : d < 3.2 ? (d > 2.2 && !nw ? EDGE : BRASS[3 + up]) : BRASS[1 + up * 2 + (nw ? 0 : 1)];
  g.p(x, y, c, lit ? .75 : .1); } }); });
let rang = null;
MORE.puzzles.tailor = {
  draw(o, light) {
    const all = o.gongs.filter(c => c[2] >= 0), first = Math.max(...all.map(c => c[2]), 0), now = [];
    for (const c of o.gongs) { const [x, y] = px2(c), hot = o.done || c[2] >= 0 && c[2] < 2; spr(hot ? "tagonglit" : "tagong", x, y + 16, { m: 5 }); if (hot) light(x, y, 10, 60, GOLD, .7); if (c[2] === 0) now.push([x, y]);
      if (!o.done && c[2] >= 0 && o.on) tagline(c[2] === first ? "1st" : `+${first - c[2]}`, x, y + 14, 30, c[2] === first ? GOLD : LATE); }      // it was struck, and so many turns after the first
    if (rang !== st) { rang = st; for (const [x, y] of now) hoop(x, y, 5, 44, .7, GOLD, { n: 44 }); }
    if (o.on && !o.done) { const [x, y] = px2(o.box); tagline(o.late > 0 ? `${o.late} late` : `${all.length} of ${o.gongs.length}`, x, y + 14, 50, o.late > 0 ? LATE : GOLD); }
  },
  tip: (o, cx, cy) => o.gongs.some(c => c[0] === cx && c[1] === cy) && !st.things.some(t => t[1] === cx && t[2] === cy) ? [o.done ? "A gong, struck" : "A gong", o.says || "They were all struck in the same turn."] : null,
};
}
