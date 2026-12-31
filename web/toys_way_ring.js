"use strict";
// How far a keeper is surrounded, and what a lit room knows of its neighbours. The rule is in web/toys/way_ring.py
// By the door of a dark room one paper lantern for every road: burning, its other end is won; folded, still dark; torn, lit in a way that does not count.
// In a lit room, where a road sets out for a dark one, a slip on the floor with the scrap of whoever holds it. A red corner: a burden.
{
const LANTERN = {
  on: ["...k...", ".kbbbk.", "kLWWWlk", "kLWFWlk", "kLWFWlk", "kLWWWlk", ".kbbbk.", "...r..."],
  off: ["...k...", ".kdddk.", "kpcqcqk", "kpcqcqk", "kpcqcqk", "kpcqcqk", ".kdddk.", "...d..."],
  torn: ["...k...", ".kdddk.", "kpc.k..", "kpck...", "kpk..kk", "kk.kcqk", "..kdddk", "...d..."] };
const SLIP = ["kkkkkkkkkkkkkkkkkkk.", "kLLLLLLLLLLLLLLLLlk.", ...Array(17).fill("kLvvvvvvvvvvvvvvvlk."), "kLvvvvvvvvvvvvvvvqk.", "kLvvvvvvvvvvvvvqqk..", "kllllllllllllllkk...", ".kkkkkkkkkkkkkkk...."], CORNER = ["rrrrr", "rrrr.", "rrr..", "rr...", "r...."];
const K = rgb("#20172a"), INKS = { k: K, b: rgb("#7c4a2a"), d: rgb("#4a4356"), L: rgb("#fff3c4"), W: rgb("#ffcf70"), l: rgb("#d98a3c"), F: rgb("#fffdf0"), p: rgb("#b7b0b4"), c: rgb("#8d8796"), q: rgb("#6a6478"), r: rgb("#b8372c") };
MORE.sprites.push(make => {
  const lay = (name, rows, ink, glow) => make(name, Math.max(...rows.map(r => r.length)), rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => ink[c] && g.p(x, y, ink[c], glow && "LWFl".includes(c) ? glow : c === "k" ? 0 : .1))));
  for (const [k, rows] of Object.entries(LANTERN)) lay("wr" + k, rows, INKS, k === "on" ? .9 : 0);
  lay("wrcut", ["r", "k", "k", "k"].map(c => c + c), INKS); lay("wrslip", SLIP, { ...INKS, L: rgb("#fbf2d6"), v: rgb("#e2d3ab"), l: rgb("#c3ad80"), q: rgb("#a58e66") }); lay("wrodd", CORNER, INKS); });
const all = () => st.toys.ring || [], WARM = [1, .78, .4], list = l => l.length > 1 ? `${l.slice(0, -1).join(", ")} and ${l.at(-1)}` : l[0];
const total = o => o.won + o.dark.length + o.lost.length;
// what the page says of a ring, in one line, and of what this room would close, in another
const ringed = o => !total(o) ? "" : o.stir ? `It has been ${o.stir}, and will not let go of its own accord.` : o.lost.length ? `It will not let go of its own accord: ${list(o.lost)} ${o.lost.length > 1 ? "were" : "was"} lit without being won.` : !o.dark.length ? "It is alone now: tell it so at its door, and it goes. Light and a lamp, no power, no life." :
  `It would go at a word once ${list(o.dark)} ${o.dark.length > 1 ? "are" : "is"} won${o.won ? ` too: ${o.won} of ${total(o)} so far` : ""}. If it is woken or robbed before that, it stays. Light and a lamp, no power, no life.`;
const frees = o => o.frees.length ? `Win this room and ${list(o.frees)} can be had for a word at its door: light and a lamp, no power, no life.` : "";
const gives = (o, all) => o.gives ? `Its room gives ${o.gives[0]}${o.twice ? " twice" : ""}${all ? `: ${o.gives[1]}` : ""}.` : "";

// ---- where a road leaves a lit room, on a tile of its own; where no road is drawn, beside the thing in its middle
let spots = new Map(), took = new Set();
const road = (a, b) => roads.find(r => r.a.id === a && r.b.id === b || r.a.id === b && r.b.id === a), run = (r, a, s) => walk(r, r.a.id === a ? s : r.len - s);
const mouth = (a, b) => { const key = a + "\n" + b; if (spots.has(key)) return spots.get(key); const A = S.places.find(p => p.id === a), r = road(a, b), tries = [];
  if (r) for (let s = 60; s < r.len / 2; s += 14) tries.push(run(r, a, s).map((v, i) => Math.round((v / T - .5) / 2)));
  if (A) tries.push(...A.cells.map(c => [Math.hypot(c[0] - A.spot[0] / 2, c[1] - A.spot[1] / 2), c]).filter(([d]) => d >= 2).sort((p, q) => p[0] - q[0]).map(([, c]) => c));
  const c = tries.find(([x, y]) => !rock(x, y) && !took.has(x + "," + y) && !st.things.some(t => t[1] === x && t[2] === y) && !st.rigs.some(t => t[0] === x && t[1] === y)); if (c) took.add(c + ""); spots.set(key, c); return c; };
const slips = () => all().flatMap(o => (o.frm || []).map(a => [mouth(a, o.note), o, a])).filter(([c]) => c);
let was = null, now = [];
MORE.toys.ring = (l, light) => { if (l !== was) { was = l; now = slips(); }
  for (const o of l) { const n = o.stir ? 0 : total(o), step = Math.min(8, 30 / n); if (!n) continue;
    for (const c of o.door) { const [x, y] = px2(c); [...Array(o.won).fill("on"), ...o.dark.map(() => "off"), ...o.lost.map(() => "torn")].forEach((k, i) => spr("wr" + k, x + Math.round((i - (n - 1) / 2) * step), y - 7, { m: 5, z: 0 }));
      if (o.won) light(x, y - 6, 9, 46, WARM, .3 + .12 * Math.min(4, o.won)); } }
  for (const [c, o] of now) { const [x, y] = px2(c); spr("wrslip", x, y + 13, { m: 5 }); spr(`trk${o.kind}_${ELEMENTS[o.e[0]]}`, x - 1, y + 13.1, { m: 5, z: 7.5 }); if (o.odd) spr("wrodd", x - 6, y + 13.1, { m: 5, z: 17 }); for (let i = 0; i < o.hard; i++) spr("wrcut", x - 1 - (o.hard - 1) * 2 + i * 4, y + 13.2, { m: 5, z: 2 }); } };

// ---- a run of light along the roads: outwards with the news, inwards when a ring closes
const lightRun = (a, b, c) => { const r = road(a, b); if (!r) return 0; const d = Math.min(1.6, .5 + r.len / 700); for (let i = 0; i < 44; i++) later(i / 44 * d, () => { const [x, y] = run(r, a, i / 43 * r.len); for (let k = 0; k < 2; k++) bit({ x: x + (Math.random() - .5) * 8, y: y + (Math.random() - .5) * 6, h: 3, vh: 14, g: 6, life: .8, c, k: 1.5 }); }); return d; };
MORE.acts.ring = f => { if (f.say) say(f.say); if (f.what === "news") for (const n of f.to) if (f.note) lightRun(f.note, n, [.9, .66, .34]);
  if (f.what === "ready") for (const n of f.frm) lightRun(n, f.note, [1.3, .95, .45]);
  if (f.what === "closed") { const [x, y] = px2(f.at), d = Math.max(0, ...f.frm.map(n => lightRun(n, f.note, [1.3, .95, .45]))); later(calm ? 0 : d, () => { hoop(x, y + 6, 70, 8, .5, WARM, { n: 60 }); hoop(x, y + 6, 8, 40, .7, WARM, { n: 40 }); }); } };

// ---- in words: at the door, on the slip, on the creature, on its card
MORE.tips.unshift((cx, cy) => { const here = c => c[0] === cx && c[1] === cy, s = now.find(([c]) => here(c)); if (s) { const o = s[1]; return [`This road goes to ${o.title}`, [`${o.who[0].toUpperCase()}${o.who.slice(1)} holds it, ${o.hard} of 5 hard, and strikes with ${o.e.map(e => ELEMENTS[e]).join(", then ")}.`, gives(o, 1), o.odd, ringed(o), frees(o)].filter(Boolean).join(" ")]; }
  const o = all().find(o => o.door.some(here)); if (!o) return null; const t = MORE.tips.slice(1).map(f => f(cx, cy)).find(Boolean) || [o.title, ""], more = [gives(o), ringed(o), frees(o)].filter(Boolean).join(" "); return [t[0], `${t[1]} ${more}`.trim()]; });
const of = w => all().find(o => o.note === w.note); MORE.of.push(w => { const o = w.foe && w.lord && of(w); return o ? [gives(o), ringed(o), frees(o)].filter(Boolean).join(" ") : ""; });
const before = tell; tell = () => { before(); if (!st.alive) return; for (const a of st.actors) { const o = a.foe && !a.asleep && a.lord && of(a), card = o && $("foes").querySelector(`[data-id="${a.id}"]`); if (!card || !card.querySelector("p")) continue; const lines = [o.frees.length ? `Win it and ${list(o.frees)} can be had for a word at its door: light and a lamp, no power, no life.` : ""].filter(Boolean); card.querySelector("p").after(...lines.map(t => make("p", "trade", t))); } };
LESSONS.push(["ring", s => (s.toys.ring || []).some(o => o.won && o.dark.length && !o.lost.length), "It can be surrounded", "The lanterns by a dark door are its roads, one for each note it links to. Win every room they lead to without ever waking it, and whoever is in there goes when you tell it so at its door. You get the light and the lamp, but not its power. A slip in a lit room tells you who sits at the far end of that road."]);
MORE.help.push(() => ["", "Surrounding a keeper", "A keeper whose note links to two dark rooms or more, or three if it has a burden, lets go once you have won them all, if it has slept through it: one that was ever awake, or was robbed, stays. The lanterns by its door count them: burning is won, folded is dark, torn was lit in another way and never counts. Then go to its door and tell it: E. It pays light and a lamp, no power and no life, and what was in the room is lost. If you want that, do not tell it, and win the room. It has more to tell, though: who holds the rooms it knows in other lands, and their doors come to the hall."]);
}
