"use strict";
// The tailor: what they do, drawn. The rule is in web/folk/tailor.py
// The thread is the red one that runs off the reel the tailor is: a running stitch through the floor, over and under, with a button where each end is made fast.
{
const RED1 = [1, .17, .14], PALE = [1.2, 1.08, .86], INK = Object.fromEntries(Object.entries({ c: "#f8edcc", d: "#d9c594", s: "#a98a5c", k: "#180f26" }).map(([k, v]) => [k, rgb(v)]));
const BUTTON = ["...kkkkkk...", ".kkcccccdkk.", "kcccccccddsk", "kcckcccckdsk", "kccccccccdsk", "kcckcccckdsk", "kkdcccccdskk", ".kkddddsskk.", "...kkkkkk..."];
MORE.sprites.push(make => make("tabutton", 12, 9, g => BUTTON.forEach((row, y) => [...row].forEach((c, x) => c !== "." && g.p(x, y, INK[c], c === "k" ? 0 : .15)))));
const on = (x, y) => (known[idx(tileX(x / T | 0), tileY(y / T | 0))] || 0) > .1, flying = [];

// from one point to another, a stitch over and a stitch under. `much`: how much of it is there yet
function run1(x, y, X0, Y0, o = {}) { const dx = nigh(X0 - x, LX), dy = nigh(Y0 - y, LY), l = Math.hypot(dx, dy), n = Math.max(2, l / 3 | 0), wide = Math.abs(dx) > Math.abs(dy), upto = n * (o.much ?? 1);
  for (let i = 0; i <= upto; i++) { if (i % 5 > 2 && !o.whole) continue; const a = x + dx * i / n, b = y + dy * i / n, z = (o.z || 0) * (1 - i / n) + (o.sag || 0) * Math.sin(i / n * 3.1416); if (!o.air && !on(a, b)) continue;
    if (!o.air) spr({ w: wide ? 4 : 3, h: wide ? 3 : 4 }, a + 1, b + 2, { m: 4 }); spr({ w: wide ? 4 : 2, h: wide ? 2 : 4 }, a, b, { m: 3, z: 1 + z, c: o.c || RED1, k: o.k ?? .85 }); } }

MORE.each.push(() => { const d = st.toys.life; if (!d?.seams) return; const mine = st.toys.brews?.stitch;
  for (const [ax, ay, bx, by] of d.seams) { if (mine && mine[0][0] === ax && mine[0][1] === ay && mine[1][0] === bx && mine[1][1] === by) continue; const [x, y] = px2([ax, ay]), [X, Y] = px2([bx, by]); run1(x, y + 10, X, Y + 10); for (const [u, v] of [[x, y], [X, Y]]) if (on(u, v)) spr("tabutton", u, v + 14, { m: 6, z: 0 }); }
  for (let i = flying.length; i--;) { const q = flying[i], u = (time - q.t) / .55; if (u >= 1) { flying.splice(i, 1); continue; } run1(q.x, q.y, q.X, q.Y, { air: 1, whole: 1, z: 20, sag: 10, much: calm ? 1 : Math.min(1, u * 1.6), k: 1.2 * (1 - u * .5) }); } });

MORE.folk.tailor = (d, x, y, light, o) => {
  if (d.end) { const [a, b] = px2(d.end); run1(a, b + 10, x - 6 * o.face, y + 1); if (on(a, b)) spr("tabutton", a, b + 14, { m: 6 }); }      // it runs out behind him, from under the reel
  if (d.aim) { const [a, b] = px2(d.aim), k = calm ? 1 : .8 + .3 * Math.sin(time * 6); run1(x + 13 * o.face, y + 1, a, b + 6, { air: 1, z: d.pose === "glad" ? 31 : 22, c: PALE, k }); }                // the needle knows where it is going
  if (Math.hypot(nigh(x - at(me)[0], LX), nigh(y - at(me)[1], LY)) < 130) for (let i = 0; i < 3; i++) spr({ w: 5, h: 3 }, x + (i - 1) * 7, y + 6, { m: 3, z: 1, c: i < d.reel ? RED1 : [.3, .24, .26], k: i < d.reel ? .9 : .5 });      // what is left on the reel
};
const was = MORE.acts.life; MORE.acts.life = f => { was(f); if (f.k !== "tailor" || !f.to || !["needle", "sewn", "tack", "knot", "seam", "comb", "unpick"].includes(f.what)) return; const [x, y] = px2(f.at), [X, Y] = px2(f.to); if (f.what !== "seam") flying.push({ x, y, X, Y, t: time });
  if (f.what === "sewn" || f.what === "tack") hoop(X, Y + 4, 22, 5, .35, RED1, { n: 30 }); if (f.what === "seam") for (const [u, v] of [[x, y], [X, Y]]) hoop(u, v + 8, 4, 20, .3, RED1, { n: 26 }); };

MORE.tips.push((cx, cy) => { const s = st.toys.life?.seams?.find(([a, b, c, d]) => a === cx && b === cy || c === cx && d === cy); return s && !st.things.some(t => t[1] === cx && t[2] === cy) && !st.toys.life.folk.some(f => f[2] === cx && f[3] === cy) ? ["The end of a seam", "What goes off here goes off at the other end as well, once. It tears the seam."] : null; });
}
