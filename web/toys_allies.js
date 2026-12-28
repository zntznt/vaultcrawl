"use strict";
// Winning a creature over in the middle of a fight, and having it fight in its own way for you. The rule is in web/toys/allies.py
// Over one you are bringing round stand as many paper slips as it takes, and those you have are folded up into the light. Yours stands on a
// stitched cream square, where the others stand on coloured corners; the slips over it are the attacks it still has for you. Whoever is
// going for it instead of you has a row of stitches leading there.
{
const CREAM = [1, .92, .74], WARM = [1, .80, .42];
MORE.sprites.push(make => {
  const paper = rgb("#f3e6c4"), core = rgb("#fffbe8"), fold = rgb("#c9ab7c"), dark = rgb("#5a4a52"), dim = rgb("#7d6a6c"), ink = rgb("#180f26");
  make("alslip1", 9, 11, g => { g.r(1, 1, 7, 9, paper, .35); g.r(1, 1, 7, 1, core, .5); g.r(1, 1, 1, 9, core, .5); g.r(5, 1, 3, 3, fold, .1); g.outline(ink); });      // up, with its corner turned over
  make("alslip0", 9, 11, g => { g.r(1, 7, 7, 3, dark, 0); g.r(1, 7, 7, 1, dim, 0); g.outline(ink); });       // still lying flat
  make("alsquare", 32, 26, g => { for (const [x, y] of [[0, 0], [22, 0], [0, 23], [22, 23]]) g.r(x, y, 10, 3, paper, .15); for (const [x, y] of [[0, 0], [29, 0], [0, 16], [29, 16]]) g.r(x, y, 3, 10, paper, .15); for (let i = 12; i < 20; i += 4) { g.r(i, 1, 2, 1, fold, .1); g.r(i, 24, 2, 1, fold, .1); } g.outline(ink); });
  // the print of a paw, cut out twice: the square a lonely one has just left
  make("alpaw", 26, 20, g => { for (const [x, y] of [[1, 8], [14, 1]]) { g.r(x + 3, y + 5, 5, 4, paper, .3); g.r(x + 2, y + 6, 7, 3, paper, .3); g.r(x + 3, y + 5, 4, 1, core, .5); for (const [i, j] of [[0, 3], [3, 0], [6, 0], [9, 3]]) { g.r(x + i, y + j, 2, 3, paper, .3); g.r(x + i, y + j, 2, 1, core, .5); } } g.outline(ink); });
});
const slips = (w, x, y, have, of) => { for (let i = 0; i < of; i++) spr(i < have ? "alslip1" : "alslip0", x + (i - (of - 1) / 2) * 10, y + 2, { m: 6, z: 62 + (calm || i >= have ? 0 : Math.round(Math.sin(time * 2 + i))) }); };
MORE.toys.allies = (d, light) => {
  for (const [id, , have, of, , left] of d.woo) { const w = find(id); if (w && left) { const [X, Y] = px2(left); spr("alpaw", X, Y + 13, { m: 5, c: CREAM.map(v => v * (calm ? 1 : .9 + .2 * Math.sin(time * 4))) }); light(X, Y + 4, 10, 60, CREAM, .3); } if (w && (have || w.near)) { const [x, y] = at(w); slips(w, x, y, have, of); } }
  if (!d.mine) return; const [id, left, of, , after] = d.mine, w = find(id); if (!w) return;
  const [x, y] = at(w); spr("alsquare", x, y + 11, { m: 5 }); light(x, y + 4, 12, 70, WARM, .4); slips(w, x, y, left, of);
  for (const b of after) { const o = find(b); if (!o) continue; const [X, Y] = at(o), dx = nigh(x - X, LX), dy = nigh(y - Y, LY), n = Math.hypot(dx, dy) / 9 | 0; for (let i = 2; i < n - 1; i++) spr({ w: 5, h: 2 }, X + dx * i / n, Y + dy * i / n + 6, { m: 3, c: [1.2, .5, .2], k: calm ? .8 : .5 + .5 * Math.max(0, Math.sin(time * 6 - i)) }); }
};
MORE.acts.ally = f => { const [x, y] = px2(f.at);
  if (f.what === "warm") { if (f.n < f.of) cry(`${f.n} of ${f.of}`, x, y, CREAM, 60); hoop(x, y + 6, 22, 8, .35, CREAM, { n: 30 }); }
  else if (f.what === "joins") { cry("yours now", x, y, WARM, 60); hoop(x, y + 6, 6, 40, .5, WARM, { n: 50 }); burst(x, y, "", 24, CREAM, .8); flashes.push({ x, y, c: WARM, t: -.1 }); run = null; }
  else { cry("goes its way", x, y, CREAM, 50); burst(x, y, "", 18, CREAM, .7); } };

// ---- on the desk: what would win each of them is a line on its card, and yours has a card of its own. After `tell`, which reads the cards out
const said = tell; tell = () => { said(); const d = st.toys.allies; if (!d || !st.alive) return; const box = $("foes");
  for (const [id, line, have, of] of d.woo) { const w = find(id), card = box.querySelector(`[data-id="${id}"]`); if (w) w.near = !!card; if (card) card.querySelector("p").after(make("p", "trade", of > 1 ? `${line}. You have ${have} of ${of}` : line)); }
  const a = d.mine && st.actors.find(a => a.id === d.mine[0]); if (!a) return; const [, left, , gives] = d.mine, life = make("div", "hp", make("s", "")); life.firstChild.style.width = a.hp / a.max * 100 + "%";
  const card = make("div", "foe mine", photo(a.id), make("div", "who", make("strong", "", short(a.name)), make("small", "", `${a.hp} of ${a.max} life`), life), make("p", "", a.wind ? "Attacking for you" : left ? `Yours. Attacks for you ${some(left, "more time")}` : "Its last attack for you"), make("p", "trade", gives)); card.dataset.id = a.id; box.append(card); };
document.head.append(make("style", "", ".foe.mine::after{display:none} .foe.mine::before{background:#c9973f;box-shadow:0 0 0 2px #1a1016,inset 4px 4px #ffe0a0}"));
LESSONS.splice(-3, 0, ["woo", s => (s.toys.allies?.woo || []).length && s.score, "It can be won over", "Its card says what would do it. Its room lights all the same, and it comes with you: it draws the others off, and attacks three times when you send it. Whoever it hits stands open to you. Its marks hurt you too."],
  ["mine", s => s.toys.allies?.mine, "It is yours", "Sending it takes your turn, and is offered at the bottom when it can reach. Creatures go for whichever of you is nearer. Walk into it to change places."]);
MORE.tips.push((cx, cy) => { const o = st.toys.allies?.woo.find(o => o[5] && o[5][0] === cx && o[5][1] === cy); return o ? ["Where it just stood", `It is lonely: step here. You have ${o[2]} of ${o[3]}.`] : null; });
MORE.help.push(() => ["e", "Win one over", "Every creature that holds a room can be won by something you do, and its card says what. It walks with you, attacks three times when you send it, and then goes its own way. Whoever its attack hits stands open to your next blow. One at a time."]);
}
