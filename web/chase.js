"use strict";
// Who comes through a door behind you. The rule is `_cross` and `_come_through` in web/relight.py
{
const RED = [1.2, .5, .26];
MORE.each.push(() => { for (const [cx, cy, n] of st.behind || []) { const [x, y] = px2([cx, cy]), k = calm ? .5 : time * .8 % 1; tagline(String(n), x, y + 20, 60, RED); hoop(x, y + 4, 30 * (1 - k) + 4, 30 * (1 - k) + 6, .05, RED, { n: 14 }); } });
MORE.acts.behind = f => { const [x, y] = px2(f.at); cry("behind you", x, y, RED, 48); hoop(x, y + 4, 4, 34, .4, RED, { n: 30 }); shake = Math.max(shake, 4); };
MORE.tips.push((cx, cy) => { const b = (st.behind || []).find(b => b[0] === cx && b[1] === cy); return b && ["Somebody is behind you", `The keeper of ${b[3]} comes out here in ${b[2]} turn${b[2] === 1 ? "" : "s"}, and stands open. While you are on this square it waits.`]; });
MORE.help.push(() => ["", "Let it follow you", "A keeper that has seen you comes after you wherever you go, as long as it is within 9 steps. Lead it over bad ground, or to somebody it cannot stand. Get further off, or into steam, and it goes home. It keeps its wounds and mends one a turn in its sleep. Whoever is right at your heels comes through a door after you."]);
}
