"use strict";
// What each of them believes. The rule is in web/toys/senses.py
{
// One paper pin to a creature, with its own colour on the head. It stands beside you while that creature has you, and in the middle of whatever square it takes for yours when it
// has not, with a thread to whoever it belongs to. Who has given you up carries it lying down.
const INK = Object.fromEntries(Object.entries({ o: "#ffffff", O: "#c9c9c9", q: "#8d8d8d", p: "#efe4c4", P: "#b9a67e", k: "#180f26" }).map(([k, v]) => [k, rgb(v)]));
const DRAWN = {
  stand: ["....kkkkk....", "..kkoooOOkk..", ".koooOOOOOqk.", ".kooOOOOOqqk.", "koooOOOOOOqqk", "kooOOOOOOqqqk", "kOOOOOOOOqqqk", ".kOOOOOOqqqk.", ".kqOOOOqqqqk.", "..kkqqqqqkk..", "....kkkkk....", ".....kpk.....", ".....kpk.....", ".....kpk.....", ".....kpk.....", ".....kPk.....", ".....kPk.....", "......k......"],
  small: ["..kkkkk..", ".kooOOqk.", "kooOOOqqk", "koOOOOqqk", ".kOOOqqk.", "..kkkkk..", "...kpk...", "...kpk...", "...kpk...", "...kPk...", "....k...."],
  lie: ["..kkk......", ".kooOk.....", "kooOOkkkkk.", "koOOOkpppPk", ".kOqkkkkkk.", "..kkk......"],
  crack: ["k...k..k...", ".k..kk.k.k.", "..kpppk.k..", "kkpPppPkk..", "..kpPppk..k", ".kkppPpkkk.", "..kkppk....", ".k..k..k...", "k...k...k.."],
};
MORE.sprites.push(make => { for (const [name, rows] of Object.entries(DRAWN)) make("sn" + name, rows[0].length, rows.length, g => rows.forEach((row, y) => [...row].forEach((c, x) => c !== "." && g.p(x, y, INK[c], c === "k" ? 0 : .16)))); });
const GREY = [.72, .68, .62], PAPER = [1.15, 1.02, .78], tint = w => { const c = w?.tint || GREY, m = Math.max(...c, .01); return c.map(v => .25 + v / m * .95); };
const there = (cx, cy) => (known[idx(2 * cx, 2 * cy)] || 0) > .5;

// ---- a noise before it is made: where, and a thread to everybody you can see who would hear it
const HEARS = [1.25, .86, .34];
function noise(o) { const [x, y] = px2(o), beat = calm ? .5 : time * .9 % 1; spr("sncrack", x, y + 8, { m: 6, z: 2 });
  for (const id of o[3] || []) { const w = find(id); if (!w) continue; const [X, Y] = at(w), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), many = Math.max(3, Math.hypot(dx, dy) / 10 | 0), run = calm ? -1 : (time * 9 | 0) % many;
    for (let i = 1; i < many; i++) spr(Math.abs(dx) > Math.abs(dy) ? { w: 6, h: 3 } : { w: 3, h: 6 }, x + dx * i / many, y + 8 + dy * i / many, { m: 3, z: 1, c: HEARS, k: i === run ? 2.6 : 1.5 });
    spr("fttag20", X, Y + 24, { m: 6, z: 76 + (w.rise || 0), k: .4 }); tagline(w.asleep ? "!" : "?", X, Y + 25, 80 + (w.rise || 0), HEARS); }
  if (!calm) for (let i = 0; i < 24; i++) { const a = i / 24 * 6.283, r = beat * Math.min(o[2], 6) * T * 1.6; spr("dot", x + Math.cos(a) * r, y + 4 + Math.sin(a) * r * .8, { m: 3, z: 1, c: PAPER, k: 1.1 * (1 - beat) }); } }
const lure = () => { const all = aiming?.brew?.filter(w => w[0] === "lure"); if (!all?.length) return null; const [cx, cy] = mouse.on ? cellAt(...toWorld()) : [], w = all.find(w => w[1] === cx && w[2] === cy) || all[0]; return [w[1], w[2], 15, w[5]]; };

MORE.toys.senses = d => { if (!st.alive) return; const o = hark || lure(); if (o) noise(o);
  let n = 0; for (const w of who) { if (!w.foe || !w.mind || w.asleep) continue; const [x, y] = at(w), c = tint(w);
    if (w.mind.mood === "after") { if (w.small) continue; const [X, Y] = at(me); spr("snsmall", X - 13 + n++ * 9, Y + 11, { m: 6, c }); }
    if (w.mind.mood === "lost") spr("snlie", x + 14, y + 22, { m: 6, z: 10, c: GREY });
    if (w.mind.mood === "looking") { spr("fttag20", x, y + 24, { m: 6, z: 76 + (w.rise || 0), k: .4 }); tagline("?" + (w.mind.left < 4 ? w.mind.left : ""), x, y + 25, 80 + (w.rise || 0), PAPER); } }
  for (const [id, cx, cy] of d.pins) { const w = find(id), [x, y] = px2([cx, cy]), c = tint(w), bob = calm ? 0 : Math.max(0, Math.sin(time * 5 + id)) * 2; brackets(x, y, c, .9); spr({ w: 9, h: 4 }, x, y + 7, { m: 4 }); spr("snstand", x, y + 7, { m: 6, z: bob, c });
    if (!w) continue; const [X, Y] = at(w), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), l = Math.hypot(dx, dy), many = l / 9 | 0; for (let i = 2; i < many - 1; i++) spr(Math.abs(dx) > Math.abs(dy) ? { w: 5, h: 2 } : { w: 2, h: 5 }, x + dx * i / many, y + 5 + dy * i / many, { m: 3, z: 1, c, k: 1.1 }); } };

// ---- when it changes its mind
MORE.acts.wits = f => { const w = find(f.b), up = w && !w.asleep && at(w), c = tint(w), on = f.pin && there(...f.pin) && px2(f.pin);
  if (up) cry({ finds: "!", loses: "?", hears: "?", trails: "?", forgets: "...", "gives up": "..." }[f.what] || "", up[0], up[1], f.what === "finds" ? [1.25, .5, .26] : PAPER, 48);
  if (on && f.what !== "gives up" && f.what !== "forgets") hoop(on[0], on[1] + 4, 26, 6, .3, c, { n: 24 });
  if (f.what === "forgets" && up) for (let i = 0; i < 14; i++) { const a = i * 2.4; bit({ x: up[0] + Math.cos(a) * 14, y: up[1] + Math.sin(a) * 9, h: 40, vh: 6, g: 40, life: .9, c: PAPER, k: 1.2 }); } };
MORE.spent = (what, x, y) => { if (what === "dust") return; if (what === "mask") { hoop(x, y + 4, 30, 8, .4, [.7, .95, .8], { n: 30 }); return; } for (let i = 0; i < 3; i++) hoop(x, y + 4, 6, 60 + i * 60, .4 + i * .12, PAPER, { n: 44 }); shake = Math.max(shake, 3); };

// ---- said
MORE.tips.push((cx, cy) => { const p = st.toys.senses?.pins.find(p => p[1] === cx && p[2] === cy); if (!p || cx === st.me.x && cy === st.me.y) return null; const a = st.actors.find(a => a.id === p[0]);
  return [a ? `Where ${short(a.name)} thinks you are` : "Somebody thinks you are here", a?.mind?.now ? `${a.mind.now}.` : "You cannot see whose pin this is. It is on its way here."]; });
const by = (...k) => s => s.actors.some(a => a.foe && !a.asleep && k.includes(a.mind?.by)), heard = s => s.fx.some(f => f.t === "wits" && f.what === "hears");
LESSONS.splice(LESSONS.findIndex(l => l[0] === "mix"), 0,
  ["pin", s => s.toys.senses?.pins.length, "It has lost you", "The pin is the square where it believes you are. It goes there, strikes there, looks round for three turns, and goes home. Be somewhere else, and its attack is wasted: then it stands open."],
  ["noise", heard, "It heard that", "Bursts, machines, throws and shoves are heard round corners. Before you make one, a thread runs from it to everybody in sight who would hear. Whoever does not see you goes to look, and a sleeper may wake. So choose where the noise is."],
  ["ears", by("hear"), "This one is blind", "It hears you walk, and further off the longer you go without stopping. Stand still and it hears nothing. Any louder noise draws it away from you."],
  ["nose", by("smell"), "This one has a nose", "It follows the way you came, round corners too. Cross wet ground and the trail ends there."],
  ["life", by("life", "mind"), "Hiding does not help here", "This one feels you through walls and steam. It loses you only when you are more than nine squares off."]);
MORE.help.push(() => ["", "What they know of you", "Each creature goes by its own sense. Point at it to read which. Eyes need a clear line, and steam, walls and shut doors stop them. The blind hear steps and noises. A nose follows your trail. Some feel you through walls. Whoever has you puts its pin beside your feet. Whoever has lost you puts it where it thinks you are, and goes and strikes there."]);
}
