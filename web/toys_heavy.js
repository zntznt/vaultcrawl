"use strict";
// Keepers that are too much for you as you are. The rule is web/toys/heavy.py, what makes each one so is in web/heavy/ and heavy_*.js
{
const all = () => st.toys.heavy?.list || [];
MORE.toys.heavy = (d, light) => { for (const o of d.list) { const how = MORE.heavy[o.kind];
  if (o.door && how?.door) how.door(o, (2 * o.door[0] + .5) * T, (2 * o.door[1] + .5) * T + 5, light);
  const w = o.at && who.find(w => w.id === o.id); if (w && how?.draw) how.draw(o, ...at(w), light); } };
MORE.tips.push((cx, cy) => { const o = all().find(o => o.door && Math.max(Math.abs(o.door[0] - cx), Math.abs(o.door[1] - cy)) < 1 || o.at && o.at[0] === cx && o.at[1] === cy && o.knows && o.asleep); return o && [o.knows ? `${o.word}: more than you can take on as you are` : "Something about this room", o.knows ? o.rule : o.sign]; });
const told = tell; tell = () => { told(); if (!st.alive) return; for (const o of all()) { const card = o.id && $("foes").querySelector(`[data-id="${o.id}"]`); if (card) card.querySelector("p").after(make("p", "trade", o.knows ? [o.rule, o.says].filter(Boolean).join(" ") : "Something is odd about this one.")); } };
MORE.acts.heavy = f => { if (f.say) say(f.say); };
MORE.help.push(() => ["", "Keepers that are too much", "Some rooms are held by one that you will not beat by stepping aside and striking. There is a sign by the door. Look at it, ask around, get something ready, or leave it be: you can open the way down without it. Its room gives twice."]);
}
