"use strict";
// A house that stands with you gives its rooms up, and whoever held one lives on there. The rule is in web/toys/way_word.py
// Over a creature that would let go of its room hangs a small key cut out of card, gold. Asked, it has as many tags below it as there are turns to go.
// A neighbour lies on its own stitched rug; whoever goes for it, or it for them, is tied to it by a row of stitches.
{
const NIGHT = rgb("#180f26"), CARD = rgb("#f3e6c4"), LIGHT = rgb("#fffbe8"), FOLD = rgb("#c9ab7c"), BRASS = rgb("#e0a83e"), DEEP = rgb("#94602a"), ROSE = rgb("#b8534a"), PLUM = rgb("#6f3345"), GOLDEN = [1, .82, .42], ANGRY = [1.2, .5, .26];
const KEY = ["..bbbb....", ".bBllBd...", "bBd..dBd..", "bB....Bd..", "bBd..dBd..", ".bBBBBd...", "..dBBd....", "...Bd.....", "...Bd.....", "...BBBd...", "...Bdd....", "...BBBd...", "...ddd...."];
const TAG = [".cc.", "cLcf", "cccf", "cccf", ".ff."];
MORE.sprites.push(make => {
  const cut = (name, rows, of) => make(name, rows[0].length + 2, rows.length + 2, g => { rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x + 1, y + 1, of[c], .3))); g.outline(NIGHT); });
  cut("wwkey", KEY, { b: LIGHT, B: BRASS, l: LIGHT, d: DEEP }); cut("wwtag1", TAG, { c: BRASS, L: LIGHT, f: DEEP }); cut("wwtag0", TAG, { c: FOLD, L: FOLD, f: PLUM });
  make("wwrug", 54, 26, g => { g.r(2, 1, 50, 23, NIGHT, 0); g.r(3, 2, 48, 20, PLUM, .06); g.r(5, 3, 44, 18, ROSE, .08); g.r(8, 5, 38, 14, CARD, .1); g.r(10, 6, 34, 12, ROSE, .08); for (let y = 2; y < 22; y += 3) { g.r(0, y, 3, 1, CARD, .1); g.r(51, y, 3, 1, CARD, .1); } for (let x = 6; x < 48; x += 4) g.r(x, 20, 2, 1, CARD, .1); }); });

const data = () => st.toys.word || {}, seenNow = c => (vis[idx(tileX(2 * c[0]), tileY(2 * c[1]))] || 0) > .25, bob = () => calm ? 0 : Math.sin(time * 2.2) * 1.8;
const stitch = (a, b, c) => { const [x, y] = px2(a), [X, Y] = px2(b), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.max(3, Math.hypot(dx, dy) / 9 | 0); for (let i = 1; i < n; i++) spr({ w: 5, h: 3 }, x + dx * i / n, y + dy * i / n + 6, { m: 3, z: 2, c, k: 1.4 * (calm ? 1 : .5 + .5 * Math.max(0, Math.sin(time * 6 - i))) }); };
let before = null, line = null;
// under the goal: how far you have come with the house of this land, as long as that is somewhere between nothing and all of it
function favour(k) {
  line = line || make("div", "way houses"); line.style.cssText = "gap:4px;margin-top:0;font-size:18px;line-height:22px";
  line.replaceChildren(...(k && k.have > 0 && k.have < k.of ? [...Array.from({ length: k.of }, (_, i) => pip(i < k.have)), make("span", "", `${k.house}: ${k.have} of ${k.of} good turns`)] : []));
}
MORE.toys.word = (d, light) => {
  if (d !== before) { before = d; favour(d.keeper); } if (line && !line.isConnected) $("goal").append(line);
  const c = d.card;
  for (const [id, x, y] of d.rooms) { const w = find(id); if (!w || w === me || !seenNow([x, y])) continue; const [X, Y] = at(w), on = c && c.id === id && c.asked; spr("wwkey", X, Y + 2, { m: 6, z: 46 + bob() }); light(X, Y + 4, 12, 54, GOLDEN, .35);
    if (on && c.turns) for (let i = 0; i < c.turns; i++) spr(i < c.n ? "wwtag1" : "wwtag0", X + (i - (c.turns - 1) / 2) * 8, Y + 2, { m: 6, z: 38 + bob() }); }
  for (const h of d.homes) { if (seenNow(h.bed)) { const [x, y] = px2(h.bed); spr("wwrug", x, y + 20, { m: 5 }); light(x, y + 4, 12, 62, GOLDEN, .4); }
    if (h.foe && (seenNow(h.at) || seenNow(h.foe))) stitch(h.at, h.foe, GOLDEN); for (const id of h.after) { const o = st.actors.find(a => a.id === id); if (o) stitch([o.x, o.y], h.at, ANGRY); } }
};
MORE.acts.word = f => { if (f.say) say(f.say); const [x, y] = px2(f.at);
  if (f.what === "gives") { hoop(x, y + 6, 6, 44, .6, GOLDEN, { n: 60 }); burst(x, y, "", 22, GOLDEN, .8); }
  else if (f.what === "cross" || f.what === "gone") { hoop(x, y + 4, 40, 6, .6, ANGRY, { n: 44 }); shake = Math.max(shake, 3); }
  else hoop(x, y + 4, 4, 26, .4, GOLDEN, { n: 30 }); };

// ---- at the side: the sleeping creature you stand before, and what would open its room. After `tell`, which reads out those that are awake
const told = tell; tell = () => { told(); const d = data(); if (!st.alive || !d.homes) return; const all = $("foes"), awake = st.actors.some(a => a.foe && !a.asleep), c = d.card;
  const put = (id, head, small, ...rest) => { if (!all.querySelector(`[data-id="${id}"]`)) all.append(make("div", "foe mine", photo(id), make("div", "who", make("strong", "", head), make("small", "", small)), ...rest.filter(Boolean).map((t, i) => make("p", i ? "trade" : "", t)))); };
  const w = c && st.actors.find(a => a.id === c.id);
  if (w && (!awake || c.asked)) put(c.id, short(w.name), c.house, ...(!c.can ? ["It carries a burden, and keeps its room"] : !c.gives ? [`Its house would let you have this room after ${c.of} good turns. You have ${c.have}`]
    : c.asked && c.turns ? [c.now ? `It can tell where you are: ${c.now}` : `${some(c.turns - c.n, "more turn")}, and the room is yours`, c.asks] : [c.asks, c.pays, c.costs]));
  const h = d.homes.find(h => h.inside && !awake) || d.homes.find(h => h.foe && seenNow(h.at)), a = h && st.actors.find(a => a.id === h.id);
  if (a && (!awake || all.children.length < 2)) put(a.id, short(a.name), h.foe ? `Fights for its room: ${a.hp} of ${a.max} life. Its attacks hurt you too` : `Your neighbour, ${a.hp} of ${a.max} life`, !h.foe && "Nobody of its house touches you in this room");
};
LESSONS.splice(-3, 0, ["word", s => (s.toys.word?.rooms || []).length && !s.actors.some(a => a.foe && !a.asleep), "It would give you its room", "Its house stands with you. A gold key hangs over it, and its card says what it wants. You get the light and a lamp, but not its power."],
  ["neighbour", s => (s.toys.word?.homes || []).length, "It lives on here", "In its room nobody of its house touches you. Its enemies go for it, so lead them there. Do not hurt it: its house would hold that against you."]);
MORE.tips.push((cx, cy) => { const d = data(), on = c => c[0] === cx && c[1] === cy, h = (d.homes || []).find(h => on(h.at) || on(h.bed)); if (h) return ["Your neighbour", `${h.name[0].toUpperCase()}${h.name.slice(1)} of ${h.house} lives here. Its friends leave you be in this room.`];
  const k = d.keeper, w = k && k.buys && st.actors.find(a => a.side === "npc" && on([a.x, a.y])); return w ? ["The Keeper", `It speaks for ${k.house}. ${k.price} matter ${{ off: "calls its hunter off", forgets: "makes it forget one room", word: "is a good turn" }[k.buys]}. You have ${k.matter}.`] : null; });
MORE.help.push(() => ["e", "Rooms without a fight", "Three good turns, and a house stands with you. Do what its Keeper asks and you have all three at once. Felling one of its rivals is one, and the Keeper takes matter for one, dearer each time. Rob one of its keepers and you lose one. Then each of its creatures gives you its room for one thing, for one good turn. You get the light, not the power. It lives on there."]);
document.head.append(make("style", "", "#goal .houses:empty{display:none}"));
}
