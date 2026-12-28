"use strict";
// Each creature holds three colours and uses each once. The rule is web/toys/hands.py
// Its coat is already the colour it will use next (creatures.js). What is added is one slip of paper at its shoulder, and only while the
// attack it is at will empty its hand: the last colour. Where you stand on something that undoes it, or hold it, the slip is struck through.
{
const PAPER = [1, .94, .78], CUT = [1.25, .3, .22];
MORE.sprites.push((make, tri, { dark }) => { const p = rgb("#f3e6c4"), q = rgb("#c9ab7c"), l = rgb("#fffbe8");
  make("hdslip", 15, 16, g => { g.r(1, 1, 13, 14, p, .25); g.r(1, 1, 13, 1, l, .4); g.r(1, 1, 1, 14, l, .4); g.r(10, 11, 4, 4, q, .05); g.r(1, 14, 10, 1, q, .05); g.outline(dark); }); });
const WHY = { ground: "what lies under you undoes it", beside: "what lies loaded beside you undoes it, and is used up", held: "what you hold undoes it, and is used up", closed: "this square is closed to it" };
MORE.toys.hands = d => { for (const [id, hand, ends, why] of d) { const w = find(id); if (!ends || !w || w.open > 0) continue; const e = hand[hand.length - 1], [x, y] = at(w), X = x + 21, z = 30 + (calm ? 0 : Math.round(Math.sin(time * 2)));
  spr("hdslip", X, y + 3, { m: 6, z, c: PAPER, k: why ? .1 : .3 }); spr("sign" + e, X, y + 3, { m: 6, z: z + 3, c: EL[e], k: why ? .25 : 1 });
  if (why) for (let k = -4; k <= 4; k++) spr({ w: 4, h: 3 }, X + k * 2, y + 4, { m: 3, z: z + 7 + k * 2, c: CUT, k: 1.4 }); } };
MORE.acts.stuck = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to); cry("stuck", x, y, PAPER, 56); hoop(x, y + 6, 24, 6, .35, PAPER, { n: 30 }); burst(X, Y, "", 14, EL[f.what], .5); };

// ---- on its card: what it still holds, in order, and whether the last of it is any good here
const said = tell; tell = () => { said(); if (!st.alive) return; for (const [id, hand, ends, why] of st.toys.hands || []) { const card = $("foes").querySelector(`[data-id="${id}"]`); if (!card || !card.querySelector("p")) continue;
  const last = hand[hand.length - 1], held = hand.length > 1 ? `Holds ${hand.slice(0, -1).join(", ")} and last ${last}` : `Only ${last} left`;
  card.querySelector("p").after(make("p", "trade", held + (ends && why ? `. Here that is nothing: ${WHY[why]}` : ""))); } };
LESSONS.splice(-3, 0, ["hand", s => s.actors.some(a => a.foe) && (s.toys.hands || []).some(h => h[2]), "Its last colour", "A creature uses each of its three colours once before they come back. The slip beside it is the last one. Be where that does nothing, in water for fire, or beside a crystal or a body that undoes it, or with one in your hand: it is stuck with it. It goes off under the creature, which stands open longer. Fire and water undo each other, and so do acid and light."]);
MORE.help.push(() => ["", "Its last colour", "Each creature holds three colours and uses each once before they come back. If the last one would do nothing where you stand, it is stuck: that colour goes off under the creature itself, and it stands open a turn longer. What undid it is used up: the water under you, the crystal or body beside you, or the crystal in your hand."]);
}
