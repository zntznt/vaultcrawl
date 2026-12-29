"use strict";
// The letter carrier: what they do, drawn. The rule is in web/folk/post.py
{
  const K = rgb("#0a0d16"), V = PAL.vellum, RED = rgb("#c23e3c"), TWINE = rgb("#8f6238");
  MORE.sprites.push(make => { const cast = st.toys.life?.cast; if (cast && !cast.includes("post")) return;
    // a folded letter: a flat sheet, a pale edge to the light, the shadow of the flap, one wax seal. The second has a black border: bad news
    for (const f of [0, 1]) make("poletter" + f, 20, 15, g => { for (let y = 1; y < 13; y++) for (let x = 1; x < 18; x++) { const e = Math.min(x - 1, 17 - x, y - 1, 12 - y), flap = y - 1 < 8 - Math.abs(x - 9), fold = y - 1 === 8 - Math.abs(x - 9); g.p(x, y, f && e < 2 ? K : e < 1 && (y < 2 || x < 2) ? V[5] : fold ? V[1] : flap ? V[4] : V[3], .25); }
      g.r(8, 7, 3, 3, f ? K : RED, .3); g.p(8, 7, f ? V[2] : rgb("#ffb48a"), .3); g.outline(K); });
    make("poparcel", 17, 14, g => { for (let y = 1; y < 12; y++) for (let x = 1; x < 15; x++) g.p(x, y, y < 4 ? PAL.wood[5] : x > 11 ? PAL.wood[2] : PAL.wood[4], .1); g.r(7, 1, 2, 11, V[5], .15); g.r(1, 6, 14, 1, V[4], .15); g.r(5, 0, 2, 2, V[5]); g.r(9, 0, 2, 2, V[5]); g.outline(K); }); });

  MORE.folk.post = (d, x, y, light, o) => { if (!atlas.S.poletter0) return;
    const bob = calm ? 0 : Math.sin(time * 2.2 + o.seed * 9) * 1.5, side = o.face;
    if (d.e) { spr("o_hand" + d.e, x + 14 * side, y + 2, { z: 11 }); spr({ w: 1, h: 13 }, x + 14 * side, y + 2.3, { m: 3, z: 10, c: TWINE, k: 1.2 }); glimmer(light, x + 14 * side, y, EL[d.e]); }      // tied with a string
    else if (d.has) spr("poparcel", x + 14 * side, y + 2, { z: 9, flip: side });
    if (d.tale) spr("poletter" + (d.tale - 1), x - 8 * side, y + 3, { z: 41 + bob, w: 16, h: 12, flip: side });      // he has something to tell about you, and of which sort
    // what he hands over goes there through the air
    if (d.sent && o.act === "post") { const k = (time - o.at) / .55; if (k >= 0 && k < 1 && !calm) { const a = px2(d.sent), dx = nigh(a[0] - x, LX), dy = nigh(a[1] - y, LY); spr("poletter0", x + dx * k, y + dy * k + 2, { z: 18 * (1 - k) + Math.sin(k * 3.1416) * 26, flip: k * 6 & 1 ? 1 : -1 }); } }
  };
  const glimmer = (light, x, y, c) => light(x, y, 16, 46, c, .45);
}
