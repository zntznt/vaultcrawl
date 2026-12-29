"use strict";
// Who comes through a door behind you. The rule is `_cross` and `_come_through` in web/relight.py
{
const RED = [1.2, .5, .26];
// two soles on the square somebody will stand on, and the turns left on a dark tag in front of everything
MORE.arrives = (cx, cy, n, c) => { const [x, y] = px2([cx, cy]), k = calm ? 1.2 : 1.1 + .35 * Math.sin(time * 6);
  for (const s of [-1, 1]) spr("hnsole0", x + s * 8, y + 6 + s * 2, { m: 6, z: 1, c: c.map(v => v * k) });
  spr("fttag20", x, y + 40, { m: 6, z: 17, k: .4 }); tagline(` ${n}`, x - 3, y + 47, 27, [1, .92, .74]); brackets(x, y, c); };
MORE.each.push(() => { for (const [cx, cy, n] of st.behind || []) MORE.arrives(cx, cy, n, RED); });
MORE.acts.behind = f => { const [x, y] = px2(f.at); cry("behind you", x, y, RED, 48); hoop(x, y + 4, 4, 34, .4, RED, { n: 30 }); shake = Math.max(shake, 4); };
MORE.tips.push((cx, cy) => { const b = (st.behind || []).find(b => b[0] === cx && b[1] === cy); return b && ["Somebody is behind you", `The keeper of ${b[3]} comes out here in ${b[2]} turn${b[2] === 1 ? "" : "s"}, and stands open. While you are on this square it waits.`]; });
MORE.help.push(() => ["", "Let it follow you", "A keeper that has seen you comes after you wherever you go, as long as it knows where you are and you are within 9 steps. Lead it over bad ground, or to somebody it cannot stand. Lose it, and it goes home. It keeps its wounds and mends one a turn in its sleep. Doors do not stop it: whoever knew you went through comes out behind you, as many turns later as it was steps away. Only the hall, the quiet worlds and the ways down are safe from it."]);
}
