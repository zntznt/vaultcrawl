"use strict";
// The six ways of being, as something you put on in a fight. The rule is in web/toys/beings.py
// What you turn into is drawn in you.js. Here are only the papers round it: a sheet where one lies, a slip for every turn that is left, and on
// the floor what it does. The square the wind will put you on, you cut out of paper where you were, a band round the one that is held, scraps from
// your horn to whoever hears it.
{
const PAPER = [1, .92, .74], STUCK = [1.3, .5, .15], TONE = { drift: [.62, .84, 1.05], hush: [.98, .94, .9], small: [.66, 1.05, .68], echo: [1.05, .86, .48], lantern: [1.05, .78, .4], eyeless: [1.05, .5, .58] };
const own = () => st.toys.beings, cap1 = s => s[0].toUpperCase() + s.slice(1), more = n => `${n} more turn${n === 1 ? "" : "s"}`;
const scrap = (x, y, c, w = 5, h = 4, z = 1) => { spr({ w, h }, x + 1, y + 1.5, { m: 4 }); spr({ w, h }, x, y, { m: 3, z, c, k: .9 }); };
const row = (x, y, X, Y, n, c) => { for (let i = 1; i < n; i++) { const u = (i + (calm ? 0 : time * 1.4 % 1)) / n; scrap(x + nigh(X - x, LX) * u, y + nigh(Y - y, LY) * u + 4, c, 5, 3); } };
MORE.sprites.push((make, tri, { dark }) => {
  const P = R("#4d4150", "#7f7067", "#b3a07f", "#dccb9f", "#f5ebca", "#fffbe8");
  make("besheet", 30, 18, g => { for (let y = 0; y < 18; y++) for (let x = 0; x < 30; x++) { const s = (17 - y) * .3; if (x < s || x > 24 + s) continue; g.p(x, y, x < s + 1 || !y ? P[5] : P[(x - s < 12) === (y < 9) ? 4 : 3]); } for (let x = 5; x < 30; x++) if (g.has(x, 17)) g.p(x, 17, P[1]); });
  make("beband", 34, 16, g => { for (let x = 0; x < 34; x++) { const y = 5 + Math.round(3 * Math.sin(x / 33 * 3.14)); g.r(x, y, 1, 4, P[x < 17 ? 4 : 3]); g.p(x, y, P[5]); g.p(x, y + 4, P[1]); }
    for (const s of [-1, 1]) for (let i = 0; i < 8; i++) { const h = 1 + (i >> 1); g.r(17 + s * i, 8 - h, 1, h * 2, P[s < 0 ? 5 : 3]); } g.r(15, 6, 4, 5, P[2]); g.r(15, 6, 4, 1, P[5]); g.outline(dark); });
});
let was = null;
// what the card of one says while it cannot see you, or cannot move
function cards(d) { if (was === st) return; was = st; const word = d.whom ? `Held. It stands still for ${more(d.left)}` : d.spot ? "Going for where you were" : ""; if (!word) return;
  for (const f of $("foes").children) if (d.whom ? +f.dataset.id === d.whom : f.classList.length === 1 && d.fooled.includes(+f.dataset.id)) f.querySelector("p").textContent = word; }
MORE.toys.beings = (d, light) => { const [x, y] = at(me); cards(d);
  for (const [cx, cy, w] of d.lie) { const [X, Y] = px2([cx, cy]), z = calm ? 5 : 5 + 2 * Math.sin(time * 1.4); spr("besheet", X, Y + 13, { m: 5 }); spr("way" + w, X, Y + 5, { z, k: 1.05 }); light(X, Y + 5, 26, 130, TONE[w], .8); }
  if (!d.way || !st.alive) return; const c = TONE[d.way];
  for (let i = 0; i < d.left; i++) scrap(x + (i - (d.left - 1) / 2) * 9, y + 13, PAPER, 6, 6);                   // a slip for each turn left
  if (d.to) { const [X, Y] = px2(d.to); row(x, y, X, Y, 4, c); brackets(X, Y, c.map(v => v * .7)); }
  if (d.spot && (d.spot[0] !== st.me.x || d.spot[1] !== st.me.y)) { const [X, Y] = px2(d.spot), hides = Math.abs(nigh(X - x, LX)) < T && Math.round(nigh(Y - y, LY) / T) === 2; spr("besheet", X, Y + 13, { m: 5 }); spr("you0", X, Y + 6, { flash: .3, c: PAPER, flip: me.face, ...(hides ? { h: 17 } : {}) }); }       // folded down while you stand behind it, or it would hide you
  const held = d.whom && find(d.whom); if (held) { const [X, Y, b] = at(held); spr("beband", X, Y + 11, { m: 6, z: b + 21 }); }      // a sign, or the page would thin it out: nothing else may stand in front of a creature
  for (const id of d.led) { const w = find(id); if (!w) continue; const [X, Y] = at(w); row(x, y, X, Y, 6, c); brackets(X, Y - 5, c.map(v => v * .6)); } };
MORE.acts.become = f => { const [x, y] = at(me), c = TONE[f.what] || PAPER; if (f.what) { stop = .06; for (let i = 0; i < 3; i++) hoop(x, y + 4, 40 - i * 8, 4, .5 + i * .12, c, { n: 50 }); say(`${own().names[f.what]}: ${own().says[f.what]}.${own().left ? " Strike from another square and it is wide open." : ""}`); } burst(x, y, "", f.what ? 30 : 14, PAPER, f.what ? .9 : .6); };
MORE.acts.way = f => { const [x, y] = px2(f.at), c = TONE[f.what]; hoop(x, y + 4, 40, 6, .5, c, { n: 50 }); burst(x, y, "", 30, PAPER, .9); cry(own().names[f.what], x, y, c, 50); };
MORE.acts.caught = f => { const [x, y] = px2(f.at); hoop(x, y + 4, 6, 34, .35, PAPER, { n: 40 }); burst(x, y, "", 16, PAPER, .8); cry("off guard", x, y, PAPER, 50); };
MORE.acts.wind = f => { const [x, y] = px2(f.at); burst(x, y, "", 6, TONE.drift, .5); };
MORE.acts.led = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to); if (f.ok) return burst(x, y, "", 5, TONE.echo, .4); hoop(x + nigh(X - x, LX) * .5, y + nigh(Y - y, LY) * .5 + 4, 2, 13, .25, STUCK, { n: 16 }); };
// the button in the bar
MORE.change = e => { const d = own(), w = st.worn; e.hidden = !st.ways.length; if (!d) return;
  e.children[2].textContent = w ? cap1(d.names[w].split(" ").pop()) : "Change";       // one word fits a key
  paint(e, !d.rest && !d.left, d.hot, String(d.left || d.rest || ""), d.left ? `${cap1(d.says[w || d.way])}. ${cap1(more(d.left))}. Strike from another square: that ends it, and it is wide open.` : d.rest ? `You can be nothing else for ${d.rest} turn${d.rest === 1 ? "" : "s"} yet.`
    : `${w ? `${cap1(d.says[w])}. ` : ""}Press E to be something else. In a fight it takes a turn and lasts a few. A blow of yours ends it, and from another square than this it leaves them wide open. Then there is nothing else to be for a while.`); };
MORE.tips.push((cx, cy) => { const d = own(), eq = c => c && c[0] === cx && c[1] === cy; if (!d) return null; const l = d.lie.find(eq); if (l) return [d.names[l[2]], `Another way to be: ${d.says[l[2]]}. Walk onto it.`];
  return eq(d.spot) && !eq([st.me.x, st.me.y]) ? ["Where you were", `All but a hound go for this square for ${more(d.left)}.`] : eq(d.to) ? ["Where the wind takes you", "If you stay as you are. Take a step, and it takes you one further that way."] : null; });
MORE.help.push(() => ["e", "Be something else", `${st.ways.length ? st.ways.map(w => `${own().names[w]}: ${own().says[w]}.`).join(" ") : "Other ways to be lie about in the dark worlds."} In a fight it takes a turn. A blow of yours ends it, and from another square than the one you changed on it leaves them wide open.`]);
}
