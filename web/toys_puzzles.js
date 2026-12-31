"use strict";
// Things to work out, in the open: the box, the cord, and what is asked. The rule is web/toys/puzzles.py; each one is drawn by its own puzzle_*.js
{
const all = () => st.toys.puzzles?.list || [], GOOD = { matter: "chest", sparks: "lkmatches", life: "lkflask", window: "lkwindow" };
MORE.toys.puzzles = (d, light) => { for (const o of d.list) { MORE.puzzles[o.k]?.draw?.(o, light); const [x, y] = px2(o.box);
  if (o.cord && !o.done) { const [X, Y] = px2(o.cord); spr("lkpull" + (o.moved && !calm ? [0, 1, 0, 2][(time * 2 | 0) & 3] : 0), X, Y + 16, { k: o.moved ? 1.5 : .7 }); }
  if (o.taken) continue; spr({ w: 28, h: 8 }, x, y + 17, { m: 4 }); spr(o.done ? GOOD[o.good] : "chest", x, y + (o.done && o.good !== "matter" ? 16 : 12), o.done ? {} : { c: [.62, .6, .7] });
  if (o.done) light(x, y + 8, 16, 76, [1, .84, .5], .8); else if (o.on) spr("lkbadge", x, y + 16.4, { z: 34, c: [.7, .7, .8] }); } };
MORE.acts.puzzle = f => { const [x, y] = px2(f.at); if (f.what === "cord") hoop(x, y, 6, 110, .8, [1, .84, .5], { n: 70 });
  else if (f.what === "open") { shake = Math.max(shake, 4); flashes.push({ x, y, c: [1, .84, .5], t: 0 }); hoop(x, y + 6, 4, 60, .5, [1, .84, .5], { n: 60 }); }
  else if (f.what === "find") { flashes.push({ x, y, c: [1, .9, .6], t: -.1 }); burst(x, y, "", 26, [1, .84, .5], 1); } };
MORE.tips.push((cx, cy) => { for (const o of all()) { const own = MORE.puzzles[o.k]?.tip?.(o, cx, cy); if (own) return own; if (o.box[0] === cx && o.box[1] === cy && !o.taken) return o.done ? ["The box is open", "Walk onto it and take what is in it."] : [o.word, "The box is shut. " + o.says];
  if (o.cord && !o.done && o.cord[0] === cx && o.cord[1] === cy) return ["A cord", "Stand here and pull it, and all of this goes back to how it was."]; } });
MORE.help.push(() => ["", "Things to work out", "Out in the open there is sometimes a shut box beside something odd. Point at it and it says what it wants. Nothing there needs a trick of its own: it is done with what you can do anywhere, and with whoever is about. The cord puts it back, as often as you like."]);
}
