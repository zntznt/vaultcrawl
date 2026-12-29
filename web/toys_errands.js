"use strict";
// What a Keeper asks of you: the parcel, the slip of paper over a Keeper who wants something, and what comes of it. The rule is web/toys/errands.py
{
const K = rgb("#0a0d16"), P = ["#1f3350", "#34567e", "#5b86ab", "#a9cbd8"].map(c => rgb(c)), V = PAL.vellum, WARM = [1, .84, .5];
// a slip folded once down the middle, one half in the light; what is on it is cut out, not written
const SLIP = [".pppppppp.", "pLLLLLlllk", "pLLLkklllk", "pLLLkklllk", "pLLLkklllk", "pLLLkklllk", "pLLLLLlllk", "pLLLkklllk", "pLLLLLlllk", ".kkLLkkkk.", "...pLk....", "....k....."];
MORE.sprites.push(make => {
  make("erparcel", 18, 15, g => { for (let y = 1; y < 13; y++) for (let x = 1; x < 16; x++) g.p(x, y, y < 4 ? P[3] : x > 12 ? P[0] : y === 4 || x < 3 ? P[2] : P[1], .1); g.r(7, 1, 2, 12, V[5], .15); g.r(1, 7, 15, 1, V[4], .15); g.r(4, 0, 3, 2, V[5], .15); g.r(9, 0, 3, 2, V[5], .15); g.outline(K); });
  make("erslip", 10, SLIP.length, g => SLIP.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, { p: V[5], L: V[4], l: V[3], k: K }[c], c === "k" ? 0 : .25)))); });
const d = () => st.toys.errands || {}, nod = () => calm ? 0 : Math.sin(time * 2.4) * 1.6;
MORE.toys.errands = (o, light) => {
  if (o.at) { const [x, y] = px2(o.at); spr({ w: 18, h: 6 }, x, y + 16, { m: 4 }); spr("erparcel", x, y + 12); light(x, y + 6, 14, 54, [.7, .86, 1], .5); }
  if (o.held) { const [x, y] = at(me); spr("erparcel", x, y + 2, { m: 6, z: 40 + nod() * .5 }); }
  if (o.who && (o.waits || o.led)) { const w = who.find(w => w.side === "npc" && w.x / 2 === o.who[0] && w.y / 2 === o.who[1]), [x, y] = w ? at(w) : px2(o.who); if (o.waits) spr("erslip", x, y + 2, { m: 6, z: 43 + nod(), w: 20, h: 24 }); light(x, y + 4, 24, 96, WARM, o.led ? .6 : .35); } };
MORE.acts.errands = f => { if (f.say) say(f.say); const [x, y] = px2(f.at);
  if (f.what === "done") { flashes.push({ x, y, c: WARM, t: 0 }); hoop(x, y + 6, 4, 60, .5, WARM, { n: 60 }); burst(x, y, "", 24, WARM, 1); }
  else if (f.what === "said") { hoop(x, y + 4, 44, 6, .7, [1, .5, .4], { n: 50 }); shake = Math.max(shake, 3); }
  else hoop(x, y + 4, 4, 26, .35, [.7, .86, 1], { n: 30 }); };
MORE.tips.push((cx, cy) => { const o = d(); return o.at && o.at[0] === cx && o.at[1] === cy ? ["A parcel", "It is the Keeper's. Stand on it and take it. Whoever holds this room wakes when you do, and a wound knocks it out of your hands."] : null; });
MORE.help.push(() => ["", "What a Keeper asks", "In every country with dark rooms there is a Keeper, and it wants one thing: something brought back, a room burned out, or to be taken somewhere. A slip of paper hangs over its head while it is waiting for you. It thanks you with a power, and tells you what it knows of whoever holds that room."]);
}
