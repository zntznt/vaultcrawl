"use strict";
// What can become of your torso. The rules are in web/ills/torso.py
// Ink is cut out of one dark sheet with a pale edge, so it is seen on a dark floor: your trail in drops that dry as it ages, and a blot on each square you spat at.
{
const SHEET = Object.fromEntries(Object.entries({ e: "#8fa35c", i: "#1d1836", j: "#322a5a", s: "#e8efc4" }).map(([k, v]) => [k, rgb(v)]));
const BLOTS = {
  0: [".......eee..........", "...ee.eiiie...ee....", "..eiieeiiiieeeiie...", "...eeiijjiiiiiiee...", ".eeeiijsjjjiiiie....", "eiiiiijjjjjjiiiiee..", ".eeiiiijjjjiiiiiiie.", "...eiiiiiiiiiiieee..", "..eiieiiiiiieeiie...", "...ee.eeiiie..ee.ee.", ".........ee.....eiie", ".................ee."],
  1: ["..ee......", ".eiie..ee.", "eijiieeiie", "eisjiiiie.", ".eiiiiie..", "..eeiie...", "....ee...."],
  2: [".ee...", "eije..", "eiie.e", ".ee.ei"], 3: [".e..", "eie.", ".e.e"] };
MORE.sprites.push(make => { for (const [k, rows] of Object.entries(BLOTS)) make("itblot" + k, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, SHEET[c], c === "s" ? .3 : c === "e" ? .12 : 0)))); });
const INKY = [.62, .74, .34], DROP = [.42, .74, 1.1], FLASH = [1.5, 1.35, .7];
let drip = 0;

MORE.ills.ink = { hue: "#8fa35c", hand: "Spit ink for 1 life. Where?", no: o => o.can ? "" : "You have no life to spare for ink.",
  air: (x, y) => bit({ x: x + (drip++ % 3 - 1) * 5, y: y + 3, h: 13, vh: 4, g: 150, life: .45, c: INKY, k: 1.1 }),
  draw(o) { for (const [cx, cy, s] of o.trail) { const [x, y] = px2([cx, cy]), q = hash(cx, cy, 71) * 4 | 0; spr("itblot" + (s > 7 ? 1 : s > 3 ? 2 : 3), x + (q & 1 ? 5 : -5), y + (q & 2 ? 9 : 1), { m: 6, z: 0, flip: q & 1 ? 1 : -1, k: 1 }); }
    for (const c of o.blots) { const [x, y] = px2(c); spr("itblot0", x, y + 11, { m: 6, z: 0, flip: hash(...c, 72) < .5 ? 1 : -1 }); } } };
MORE.acts.spat = f => { const [a, b] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - a, LX), dy = nigh(Y - b, LY), d = .22;
  for (let i = 0; i < 12; i++) later(i * .012, () => bit({ x: a, y: b + 2, h: 14, vx: dx / d + (i % 5 - 2) * 9, vy: dy / d + (i % 3 - 1) * 9, vh: 14, g: 200, life: d + .05, c: INKY, k: 1.4 })); later(d, () => hoop(X, Y + 5, 3, 17, .3, INKY, { n: 26 })); };

MORE.ills.soaked = { hue: "#6fb7e8",
  air: (x, y) => { const s = drip++ % 2 ? 1 : -1; bit({ x: x + s * (4 + drip % 5), y: y + 3, h: 16, vh: 2, g: 170, life: .45, c: DROP, k: 1.3 }); hoop(x + s * 6, y + 5, 1, 6, .4, DROP, { n: 10, z: 1 }); },
  draw() {} };
const puffs = [];
MORE.acts.dried = f => { const [x, y] = px2(f.at); puffs.push([x, y, time]); hoop(x, y + 4, 8, 34, .4, [1.2, .7, .35], { n: 36 }); };
MORE.each.push(() => { for (let i = puffs.length; i--;) { const [x, y, t] = puffs[i], u = (time - t) / 1.1; if (u >= 1) { puffs.splice(i, 1); continue; } for (let n = 0; n < 9; n++) spr({ w: 10 + u * 14, h: 8 + u * 10 }, x + (hash(n, 5) - .5) * 26, y + (hash(n, 6) - .5) * 12, { m: 3, z: 8 + u * 34 + n, c: [.80, .86, .92], k: (1 - u) * .5 }); } });

// not there: only the place where you were cut out is left, and you come and go in it. Without motion it is the outline alone
const gone = () => st?.alive && st.toys.body?.ills.flicker?.gone, OUT = [[-9, 0], [-9, 8], [-9, 16], [-9, 24], [-5, 30], [0, 32], [5, 30], [9, 24], [9, 16], [9, 8], [9, 0], [5, -3], [0, -3], [-5, -3]], stood = MORE.you, EDGE = OUT.flatMap(([a, b], n) => { const [c, d] = OUT[(n + 1) % OUT.length]; return [[a, b], [(a + c) / 2, (b + d) / 2]]; });
MORE.you = (x, y, b, light) => { if (gone()) { EDGE.forEach(([i, z], n) => spr({ w: 2, h: 3 }, x + i, y + 3, { m: 3, z: z + 3, c: FLASH, k: calm || (n + (time * 6 | 0)) % 3 ? 1.1 : .35 })); if (!calm && time * 1.6 % 1 < .45) return true; } return stood?.(x, y, b, light); };
MORE.ills.flicker = { hue: "#ffd98a", hand: "Vanish for a turn, for a spark?", no: () => st.sparks ? "Nobody here would lose you by it, and nothing is about to go off under you." : "It takes a spark to vanish.", now: o => ` ${o.left} more to go.`,
  air: (x, y) => { drip++; for (const s of [-1, 1]) bit({ x: x + s * (6 + drip % 4), y: y + 2, h: 10 + drip % 3 * 6, vx: s * 20, vh: 6, g: 10, life: .25, c: FLASH, k: 1.7 }); },
  draw() {} };
MORE.acts.vanished = f => { const [x, y] = px2(f.at); for (let i = 0; i < 14; i++) { const a = i * 2.4; bit({ x, y: y + 2, h: 4 + i * 2, vx: Math.cos(a) * 46, vy: Math.sin(a) * 26, vh: 12, g: 20, life: .4, c: FLASH, k: 1.8 }); } hoop(x, y + 4, 26, 4, .3, FLASH, { n: 34 }); };

// ---- said
const own = (list, cx, cy) => list?.some(c => c[0] === cx && c[1] === cy);
MORE.tips.push((cx, cy) => { const o = st.toys.body?.ills.ink; if (!o) return null;
  if (own(o.blots, cx, cy)) return ["your ink", "Wet ground, as long as it is there. Fire goes up in steam on it, charge runs through it, and cold freezes it."];
  const t = o.trail.find(t => t[0] === cx && t[1] === cy); return t ? ["your trail", `Every nose follows it, over wet ground too. It is dry in ${some(t[2], "turn")}.`] : null; });
MORE.help.push(() => ["", "What can become of your torso", "Besides loose pages: acid makes it leak ink, water and ice soak it through, fire and light make you flicker. Each takes something from you, lets you do something you could not, and says how it ends when you point at its name."],
  () => ["q", "Spit ink, or vanish", "While you leak, 1 life wets one square within 3 of you, and each square says what that would do. While you flicker, a spark lets you vanish for a turn."]);
}
