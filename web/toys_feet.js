"use strict";
// An attack ends in a step. The rule is web/toys/feet.py
{
// One paw cut out of paper, on the square where it will come to rest, and scraps along the way there. If something stops it, a cross lies on
// that, as for a flight. It is the only sign: no foot, and it stays where it is. Bright in its last turn, dull before.
const PAPER = [1.0, .92, .74], HOT = [1.25, .55, .25], OURS = [.45, 1.15, .7];
const PAW = ["...pp.pp...", "...pp.pp...", "pp.......pp", "pp..ppp..pp", "...ppppp...", "..ppppppp..", "..ppppppp..", "...pp.pp..."];
MORE.sprites.push((make, tri, { dark }) => { const p = rgb("#f5ebca"), q = rgb("#b3a07f"); make("ftpaw", 13, 10, g => { PAW.forEach((r, y) => [...r].forEach((c, x) => c === "p" && g.p(x + 1, y + 1, y < 6 ? p : q, .2))); g.outline(dark); }); });
const name = id => (find(id)?.name || "it").split(" of ")[0];
MORE.toys.feet = list => { if (!st.alive) return; for (const f of list) {
  const [x, y] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.hypot(dx, dy) / 11 | 0, now = f.turns < 2, c = !f.foe ? OURS : f.stop ? HOT : PAPER, k = now ? .55 : .15;
  for (let i = 1; i < n; i++) { const u = (i + (calm || !now ? 0 : time * 1.6 % 1)) / n; if (u < .85) spr({ w: 4, h: 2 }, x + dx * u, y + dy * u + 9, { m: 3, c, k: now ? .9 : .5 }); }
  if (n) spr("ftpaw", x + dx, y + dy + 14 + (calm || !now ? 0 : Math.max(0, Math.sin(time * 5)) * -2), { m: 6, z: 1, c, k });
  if (f.stop) { const [a, b] = px2(f.into); for (let i = -2; i <= 2; i++) for (const s of [-1, 1]) spr({ w: 4, h: 4 }, a + i * 3, b + 5 + i * 3 * s, { m: 3, z: 2, c: HOT, k: now ? 1.3 : .7 }); }
} };
MORE.acts.ran = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - x, LX), dy = nigh(Y - y, LY); shake = Math.max(shake, 2);
  for (let i = 0; i < 8; i++) later(i * .014, () => bit({ x: x + dx * i / 8, y: y + dy * i / 8 + 8, h: 1, g: 0, life: .3, c: PAPER, k: 1.2 })); };
const MET = { wall: "It hits the wall there and loses a turn", who: "Somebody is in the way, and both are hurt", rig: "It sets off the machine there", load: "What lies there goes off" };
MORE.tips.push((cx, cy) => { const f = (st.toys.feet || []).find(f => f.to[0] === cx && f.to[1] === cy); if (!f) return null; const near = st.marks.find(m => m[0] === cx && m[1] === cy);
  return [`${name(f.b)} comes to rest here ${f.turns < 2 ? "this turn" : `in ${f.turns} turns`}`, `${f.stop ? MET[f.stop] : f.line ? "It runs down its own line" : "Its attack ends in a step"}.${near && near[2] > 1 ? " What is marked here will catch it." : ""}`]; });
MORE.help.push(() => ["", "Where it lands", "An attack ends in a step, and a paw on the floor shows where. Down a line it runs two squares, after a wall it is thrown one back, after a leap it is where you were. Put something in its way, or be there first."]);
}
