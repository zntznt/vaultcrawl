"use strict";
// The discovery: a note that hardly hangs on anything is found from the one place that comes nearest to it. The ground is laid in web/patterns/lone.py, the rule is in web/toys/lone.py
// One sheet of the wall is only paper, pasted over a gap and lit from behind: the shadow on it is that of the thing in there. Torn, its two halves hang at the sides.
{
const P = R("#5a3a22", "#a8763c", "#e0a850", "#ffd98a", "#fff4cc"), V = R("#4a3a30", "#8a7454", "#c4ab7c", "#e6d5a8", "#fbf2d6"), DK = rgb("#15101c"), WARM = [1.25, .84, .42];
const W = 32, H = 40, SIDE = 12, HS = 62;                                  // seen from the front it fills the gap; in a wall that runs away from us one sees its edge, as deep as the tile
const edge = (i, s, a = 2) => Math.round((hash(i >> 1, s, 61) - .3) * a + Math.sin(i * .5 + s) * .8);     // nobody cut this straight
MORE.sprites.push((make, tri, { S: DONE }) => {
  // the thing in there stands before its own lamp, so its shadow is on the paper. Only a lone room is as small as nine squares
  const shades = {}; for (const p of S.places) { const q = p.cells.length === 9 && look(p).prop, n = q === "globe" ? "globe0" : q, s = n && DONE[n]; if (s && !shades[q]) make("lonething" + q, s.w, s.h, g => { g.again(n); const f = Math.max(s.w / 20, s.h / 25); shades[q] = (x, y) => { const X = Math.round(s.w / 2 + (x - 15.5) * f), Y = Math.round(s.h - 1 - (H - 4 - y) * f); return y < H - 3 && g.has(X, Y); }; }); }
  for (const [q, shade] of [["", () => 0], ...Object.entries(shades)]) make("loneleaf" + q, W, H, g => {
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { if (y < 1 + edge(x, 1) || x < edge(y, 2) || x >= W - edge(y, 3)) continue;
      const d = Math.hypot((x - 15.5) / 18, (y - 24) / 24), fibre = (hash(x, y >> 2, 5) - .5) * .08 + (hash(x >> 2, y, 9) - .5) * .08; let v = 1.02 - d * .55 + fibre, k = .72 - d * .42;
      if (y > 4 && y < H - 4 && y % 5 === 0 && x > 3 && x < W - 4 && hash(x >> 1, y, 7) > .28) { v -= .22; k -= .12; }                  // somebody's words, seen from the wrong side
      if (x === 10 || x === 21) v += .08;                                                                                          // it was folded once, to be sent
      let n = 0; for (const [i, j] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) n += shade(x + i, y + j) ? 1 : 0; 
      const c = ramp(P, v, x, y), q1 = 1 - n * (.13 + y / H * .03); g.p(x, y, n ? [c[0] * q1, c[1] * q1 * (1 - n * .04), c[2] * q1] : c, k * (1 - n * .15)); }
    for (const [x, y, s] of [[0, 2, 1], [W - 8, 2, -1], [0, H - 7, -1], [W - 8, H - 7, 1]]) for (let i = 0; i < 8; i++) for (let j = 0; j < 4; j++) g.p(x + i, y + j + (s > 0 ? 4 - i / 2 : i / 2), V[j ? 3 : 4], .06);      // strips that hold it
    g.outline(DK); });
  make("lonetorn", W, H, g => { for (const s of [0, 1]) for (let y = 1; y < H; y++) { const w = 5 + Math.abs(edge(y, 11 + s, 7)) + Math.round(3 * Math.sin(y / H * 3.1 + s)) + (y < 9 ? 9 - y : 0); for (let i = 0; i < w; i++) { const last = i >= w - 2; g.p(s ? W - 1 - i : i, y, ramp(last ? V : P, last ? 1 : .8 - i / w * .4 + (hash(i, y, 4) - .5) * .1, i, y), last ? .25 : .4); } } g.outline(DK); });
  make("loneedge", SIDE, HS, g => { for (let y = 1; y < HS - 1; y++) { const a = 3 + edge(y, 21, 2), w = 5; for (let i = 0; i < w; i++) g.p(a + i, y, ramp(P, 1 - Math.abs(y - HS / 2) / HS * .8 - i * .07, i, y), .85); } g.outline(DK); });
  make("lonerags", SIDE, HS, g => { for (let y = 1; y < HS - 1; y++) { if (y > 15 && y < HS - 9) continue; const a = 3 + edge(y, 21, 2); for (let i = 0; i < 5; i++) g.p(a + i, y, ramp(V, .95 - i * .1, i, y), .3); } g.outline(DK); });
  // what falls through it onto the floor, wider the further it goes: down, up, to the right, to the left
  for (const [k, w, h] of [[0, 64, 58], [1, 58, 64], [2, 58, 64], [3, 64, 58]]) make("lonefall" + k, w, h, g => { const long = k % 3 ? w : h, wide = k % 3 ? h : w;
    for (let q = 0; q < long; q++) for (let s = 0; s < wide; s++) { const half = 13 + q * .3, d = Math.abs(s - wide / 2 + .5) / half; if (d > 1) continue; const v = (1 - q / long) * (1 - d * d * .5); if (v * .85 < BAYER[(q & 3) * 4 + (s & 3)]) continue;
      const [x, y] = k === 0 ? [s, q] : k === 3 ? [s, h - 1 - q] : k === 1 ? [q, s] : [w - 1 - q, s]; g.p(x, y, ramp(P, .45 + v * .5, x, y), .16 + v * .3); } });
});
const all = () => st.toys.lone || [];
// `side` is where the room behind it lies: 0 up, 1 left, 2 right, 3 down. Its light falls the other way
MORE.toys.lone = (l, light) => { for (const o of l) { const [x, y] = px2(o.at), front = o.side === 0 || o.side === 3, q = props.find(q => q.note === o.note), fl = calm ? 1 : .94 + .06 * Math.sin(time * 2.1 + x), [i, j] = [[0, 1], [1, 0], [-1, 0], [0, -1]][o.side];
  if (!o.torn) light(x + i * 26, y + j * 26 + 4, 12, 96, WARM, .7 * fl);
  if (front) spr(o.torn ? "lonetorn" : atlas.S["loneleaf" + q?.s] ? "loneleaf" + q.s : "loneleaf", x, y + 15, { m: 1, k: fl });
  else spr(o.torn ? "lonerags" : "loneedge", x + i * 11, y + 16, { m: 1, k: fl });
  if (o.torn && o.full) { const [X, Y] = px2(o.stand); spr("gfmat", X, Y + 18, { m: 5 }); } } };
MORE.each.push(() => { for (const o of all()) if (!o.torn) { const [x, y] = px2(o.at), [i, j] = [[0, 1], [1, 0], [-1, 0], [0, -1]][o.side]; spr("lonefall" + o.side, x + i * 45, y + j * 45 + (i ? 32 : 29), { m: 5 }); } });      // over whatever is laid on the floor there
MORE.acts.tear = f => { const [x, y] = px2(f.at); const n = S.places.findIndex(p => p.id === f.note) + 1; if (n) { home.add(f.note); dusky = true; for (let k = 0; k < heldNow.length; k++) if (M.room[k] === n) heldAt[k] = time + Math.hypot((k % M.W + .5) * T - x, ((k / M.W | 0) + .5) * T - y) / 260 + .001; } shake = Math.max(shake, 2); flashes.push({ x, y, c: WARM, t: 0 }); for (let i = 0; i < (calm ? 8 : 34); i++) bit({ x: x + (Math.random() - .5) * 26, y: y + 6, h: 6 + Math.random() * 38, vx: (Math.random() - .5) * 90, vy: (Math.random() - .5) * 50, vh: 10 + Math.random() * 40, g: 70, life: .7 + Math.random() * .8, c: i % 3 ? [1, .92, .70] : [1.2, .80, .4], k: 1.2 }); };
MORE.tips.unshift((cx, cy) => { const o = all().find(o => o.at[0] === cx && o.at[1] === cy); if (!o) return null;
  return o.torn ? ["Torn paper", `Behind it is ${o.title}. Hardly anything links to it, so nobody had been here.`] : ["Paper, with a light behind it", "This piece of the wall is only a sheet. Walk at it and you are through. Tearing it is heard five steps off."]; });
MORE.help.push(() => ["", "Light in a wall", "A note that hardly links to anything has no door and no road. It lies behind the wall of the one room that comes nearest to it, and where the wall is only paper its light comes through. Walk at it, or send something through. No keeper has it: it is lit, no creature walks in, and its power is there to take."]);
}
