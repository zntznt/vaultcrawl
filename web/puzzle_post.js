"use strict";
// The letterboxes: what is to go lies on top, what came is in the slot, what it wants stands on its front. The dashes on the floor are his last round. The rule is in web/puzzles/post.py
{
const K = rgb("#130c1c"), B = R("#13113a", "#252e66", "#325089", "#4775ac", "#77a3c2", "#e2efe0"), C = R("#3f2c4a", "#8b7180", "#cbb394", "#ecdcb4", "#f8edcc", "#fffbe8"), F = R("#681a36", "#9a2839", "#cd4138", "#e66a49", "#ffe0bc");
MORE.sprites.push(make => { if (st.toys.puzzles && !st.toys.puzzles.list.some(o => o.k === "post")) return;
  // one sheet folded into a box: the front, its darker side, and a tray on top with its lip turned up
  make("pzbox", 32, 48, g => { g.r(3, 13, 23, 31, B[3]); g.r(26, 11, 4, 31, B[1]); g.r(3, 13, 1, 31, B[4]); g.r(6, 44, 5, 3, B[1]); g.r(19, 44, 5, 3, B[1]);
    g.r(1, 6, 30, 7, C[2]); g.r(1, 6, 30, 1, C[5]); g.r(1, 7, 1, 6, C[4]); g.r(4, 8, 24, 4, C[1]); g.r(1, 12, 30, 2, C[3]); g.r(3, 14, 26, 2, B[0]);
    g.r(6, 18, 17, 5, K); g.r(6, 23, 17, 1, B[5]); g.r(7, 26, 15, 15, C[3]); g.r(7, 26, 15, 1, C[5]); g.r(7, 26, 1, 15, C[4]); g.r(8, 41, 15, 1, B[1]); g.outline(K); });
  for (let n = 0; n < 3; n++) make("pzdash" + n, 5 + n * 2, 4 + n, g => { g.r(1, 1, 3 + n * 2, 2 + n, [235, 235, 235], .35); g.outline(K); });      // small where he took it, large where it went
  make("pzflag", 10, 20, g => { g.r(1, 1, 2, 18, C[3]); g.r(1, 1, 1, 18, C[5]); g.r(3, 1, 6, 8, F[2]); g.r(3, 1, 6, 1, F[4]); g.r(3, 6, 6, 3, F[1]); g.outline(K); }); });
const gem = (e, x, y, o) => spr("o_hand" + e, x, y, o);
MORE.puzzles.post = {
  draw(o, light) { if (!atlas.S.pzbox) return; const at_ = o.boxes.map(b => px2(b)), run = o.round !== null;
    // his last round: a dashed line in the colour of what he carried, growing towards the box it went to, and one that goes back beside it
    if (!o.done) for (const [a, b] of o.ran) { const e = o.boxes[b][run ? 4 : 5], [x, y] = at_[a], [X, Y] = at_[b], d = Math.hypot(X - x, Y - y) || 1, m = Math.floor(d / 10), u = -(Y - y) / d * 5, v = (X - x) / d * 5; if (!e) continue;
      for (let i = 1; i < m; i++) { const q = i / m, on = !calm && ((time * 9 | 0) % (m + 6)) === i; spr("pzdash" + (q * 3 | 0), lerp(x, X, q) + u, lerp(y, Y, q) + 11 + v, { m: 5, c: EL[e], k: on ? 2.2 : .9 }); } }
    o.boxes.forEach(([, , want, tray, slot, last], i) => { const [x, y] = at_[i], right = (run ? slot : slot ?? last) === want, f = y + 16; spr({ w: 28, h: 6 }, x, y + 17, { m: 4 }); spr("pzbox", x, f);
      spr("sign" + want, x - 1.5, f + .3, { m: 6, z: 10, c: EL[want], k: o.done || right ? 1.25 : .62 }); if (o.done || right) light(x, y + 10, 16, 34, EL[want], .5);
      if (slot) gem(slot, x - 1.5, f + .4, { z: 20 });
      if (tray) { gem(tray, x, f + .2, { z: 36 }); light(x, y, 40, 46, EL[tray], .4); }
      const up = o.flag === i; if (!o.done) spr("pzflag", x + 14, f + .5, { z: up ? 34 + (calm ? 0 : Math.abs(Math.sin(time * 5)) * 2) : 14, k: up ? 1.25 : .6 }); }); },
  tip(o, cx, cy) { const b = o.boxes.find(b => b[0] === cx && b[1] === cy); if (!b || o.done) return; const [, , want, tray, slot, last] = b;
    return [`The letterbox for ${want}`, `${tray ? `A crystal of ${tray} lies on top, to go.` : "Nothing lies on top."} ${slot ? `The letter carrier has put in ${slot}.` : o.tries && !o.round ? last ? `In his last round it got ${last}.` : "In his last round it got nothing." : "Nothing has come."} Walk into it to take or lay what is to go.`]; },
};
}
