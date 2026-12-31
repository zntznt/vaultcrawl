"use strict";
// Keepers that are too much for you as you are. The rule is web/toys/heavy.py, what makes each one so is in web/heavy/ and heavy_*.js
{
const all = () => st.toys.heavy?.list || [];
MORE.toys.heavy = (d, light) => { for (const o of d.list) { const how = MORE.heavy[o.kind];
  if (o.door && how?.door) how.door(o, (2 * o.door[0] + .5) * T, (2 * o.door[1] + .5) * T + 5, light);
  const w = o.at && who.find(w => w.id === o.id); if (w && how?.draw) { const [x, y] = at(w); how.draw(o, x, y, light); }
  if (w && o.stir) { const [x, y] = at(w); for (let i = 0; i < o.stir; i++) spr({ w: 5, h: 2 }, x - 26, y + 27 - 0, { m: 3, z: 16 + i * 4 + 27, c: i > 3 ? [1.3, .45, .2] : [1.1, .85, .5], k: 1 }); } } };
MORE.tips.push((cx, cy) => { const o = all().find(o => o.door && Math.max(Math.abs(o.door[0] - cx), Math.abs(o.door[1] - cy)) < 1 || o.at && o.at[0] === cx && o.at[1] === cy && o.knows && o.asleep); return o && [o.knows ? `${o.word}: more than you can take on as you are` : "Something about this room", o.knows ? o.rule : o.sign]; });
const told = tell; tell = () => { told(); if (!st.alive) return; for (const o of all()) { const card = o.id && $("foes").querySelector(`[data-id="${o.id}"]`); if (card) card.querySelector("p").after(make("p", "trade", o.knows ? [o.rule, o.says].filter(Boolean).join(" ") : "Something is odd about this one."), ...(o.warn ? [make("p", "trade hot", o.warn)] : [])); } };
MORE.acts.heavy = f => { if (f.say) say(f.say); if (f.what === "out") { const [x, y] = px2(f.at); burst(x, y, "", 22, [1.3, .8, .45], 1.4); } };
MORE.help.push(() => ["", "Keepers that are too much", "Some rooms are held by one that you will not beat by stepping aside and striking. There is a sign by the door. Look at it, ask around, get something ready, or leave it be: you can open the way down without it. Its room gives twice. It does not go on for ever: after six attacks that leave it no worse off it throws you out. The strips beside it count them. Hurt it more than before and they are gone."]);
}
