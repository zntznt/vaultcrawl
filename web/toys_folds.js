"use strict";
// Folds: where two rooms whose notes link touch. The rule is in web/toys/folds.py
// One long sheet of written paper, pleated like a pocket map. Shut, it stands in the wall in its pleats, with a tape round it. Open, the pleats are pushed
// aside and the sheet runs through between them and out onto the floor, over the very square that is one with the square on the other side.
// What one sees between the pleats is the other room: warm if it is lit, night if it is dark, and eyes if somebody is near.
{
// every country writes on its own paper: [the sheet, its ink, its ruling, how it is ruled]
const SHEETS = {
  archive: ["#5a4632", "#a88a5a", "#dcc596", "#f3e6c0", "#fffaea", "#4a3426", "#c0604a", "margin"], garden: ["#34452a", "#7c9460", "#bfd09a", "#e2ebc4", "#fafdec", "#2c5a34", "#8cb070", "lines"],
  catacomb: ["#3a3440", "#857c8c", "#bdb4ba", "#e2dbd8", "#f8f4ee", "#241c2c", "#141018", "border"], foundry: ["#122a4a", "#24507c", "#3a76a8", "#5c9cca", "#a4d2ee", "#e8f6ff", "#86bce0", "grid"],
  observatory: ["#3e345a", "#82749e", "#bcaed0", "#e0d8ec", "#fbf6ff", "#46327a", "#a48cc8", "grid"], spire: ["#3c566e", "#84a4ba", "#bcd4e0", "#e2f0f4", "#ffffff", "#2a4a70", "#c84a50", "post"],
  wastes: ["#5a3c2a", "#a88868", "#d2bc9c", "#ece0c8", "#fffaf0", "#3a1e12", "#8a3a24", "lines"], marsh: ["#3a4030", "#7e8660", "#b4b688", "#d8d8ae", "#f4f2d4", "#2e3a3a", "#5e7a70", "staves"] };
let P, INK, RULE, RULED;
const DK = rgb("#120d18"), TAPE = R("#5c1420", "#a82e34", "#e06a58");
const DAY = R("#5e260e", "#9c4a18", "#cc7a2a", "#eca848", "#ffd888"), NIGHT = R("#05060f", "#0b1022", "#141c3a", "#22305a", "#3a4c80");
// the sheet as it was written, laid flat: u across it, 0 to 27, v along it. `b` is how much light falls on this bit
const page = (u, v, b, x, y) => { let c = ramp(P, b + (hash(u >> 1, v >> 1, 41) - .5) * .05, x, y); const q = v & 7, l = v >> 3;
  if (RULED === "grid" && (u % 5 === 2 || v % 5 === 2)) c = c.map((k, i) => lerp(k, RULE[i], .4)); if (RULED === "margin" && u === 4) c = c.map((k, i) => lerp(k, RULE[i], .75)); if (RULED === "border" && (u < 2 || u > 25)) c = INK;
  if (RULED === "post" && (u < 2 || u > 25)) c = (v + u) % 9 < 3 ? RULE : (v + u) % 9 < 6 ? c : INK; if (RULED === "staves" && q > 1 && q < 7 && !(q & 1)) c = c.map((k, i) => lerp(k, RULE[i], .5));
  const from = RULED === "margin" ? 6 : 4, to = 23 - (hash(l, 3, 5) * 9 | 0) * (hash(l, 4) > .5), word = hash((u + l * 7) / 5 | 0, l, 7) > .22 && (u + l * 7) % 5 !== 4;       // a line of somebody's hand to every pleat
  if (u >= from && u <= to && word && (q === 3 || q === 4 && hash(u, l, 9) > .45 || q === 2 && hash(u, l, 11) > .72)) c = c.map((k, i) => lerp(k, INK[i], q === 3 ? .85 : .6)); return c; };
const pleat = v => { const q = v & 15; return q < 8 ? .92 - q * .02 : .44 + (q - 8) * .02; };                                       // one to the light, one away from it
const ridge = v => (v & 15) === 0 ? 1 : (v & 15) === 8 ? -1 : 0;
MORE.sprites.push(make => { const own = SHEETS[S.regions[S.land]?.biome] || SHEETS.archive; P = R(...own.slice(0, 5)); INK = rgb(own[5]); RULE = rgb(own[6]); RULED = own[7];
  // what stands: `n` pleats of `w`, from x0 on, `h` high, each with a slanting top and foot
  const stand = (g, x0, n, w, y0, h, seed, dim = 0) => { for (let i = 0; i < n * w; i++) { const k = i / w | 0, t = i % w / w, up = k & 1, s = Math.round((up ? t : 1 - t) * Math.min(4, w * .55)), x = x0 + i;
    for (let y = 0; y < h; y++) g.p(x, y0 + s + y, page((i * 28 / (n * w) | 0), y + seed, (up ? .5 : .88) - dim - (y > h - 5 ? .12 : 0) + (i % w === 0 ? (up ? -.2 : .12) : 0), x, y), .1); g.p(x, y0 + s, P[4], .25); g.p(x, y0 + s + h - 1, P[1]); } };
  // the other room, seen through the gap
  const beyond = (g, on, x0, x1, y0, y1) => { const N = on ? DAY : NIGHT, hz = y0 + (y1 - y0) * .5 | 0, mid = (x0 + x1) / 2; for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const t = (y - hz) / (y1 - hz), wide = 3.4 + (x1 - x0) * .5 * t, d = Math.abs(x - mid);
    let c, k = .3; if (y < hz) c = ramp(N, (on ? .42 : .12) + (y - y0) / (hz - y0) * (on ? .4 : .3) - d * .02, x, y); else if (d < wide) { const z = 9 / (t + .32) | 0; c = ramp(P, (z & 1 ? .86 : .5), x, y).map((v, i) => v * lerp(on ? [.95, .74, .46][i] : [.1, .13, .3][i], 1, t * t)); k = .2 * (1 - t); }
      else c = ramp(N, (on ? .3 : .16) + t * .2 - (d < wide + 1.2 ? .15 : 0), x, y); g.p(x, y, c, k); } };
  make("foldshut0", 32, 44, g => { stand(g, 1, 5, 6, 1, 38, 3); for (let i = 0; i < 30; i++) { const t = i % 6 / 6, up = i / 6 & 1, s = Math.round((up ? t : 1 - t) * 3.3); for (let j = 0; j < 4; j++) g.p(1 + i, 20 + s + j, TAPE[j === 0 ? 2 : j === 3 || up ? 0 : 1], .1); }
    for (const [x, y, c] of [[13, 19, 2], [14, 18, 2], [17, 18, 2], [18, 19, 2], [15, 20, 1], [16, 20, 1], [15, 21, 2], [16, 22, 0], [12, 20, 1], [19, 20, 1], [13, 21, 0], [18, 21, 0], [14, 24, 1], [13, 25, 1], [13, 26, 1], [17, 24, 1], [18, 25, 1], [18, 26, 1], [18, 27, 0]]) g.r(x, y, 1, 2, TAPE[c], .15); g.outline(DK); });
  make("foldshut3", 32, 28, g => { stand(g, 1, 5, 6, 1, 22, 3, .14); for (let i = 0; i < 30; i++) { const t = i % 6 / 6, up = i / 6 & 1; g.r(1 + i, 11 + Math.round((up ? t : 1 - t) * 3.3), 1, 3, TAPE[up ? 0 : 1]); } g.outline(DK); });
  for (const on of [0, 1]) {
    make("foldopen0" + on, 32, 50, g => { beyond(g, on, 6, 25, 8, 49); stand(g, 1, 2, 3, 1, 46, 5); stand(g, 25, 2, 3, 1, 46, 21); for (let x = 7; x < 25; x++) for (let y = 0; y < 8; y++) g.p(x, 2 + y, page(x - 2, y + 40, .78 - (y > 5 ? .3 : 0), x, y), .1); for (let x = 7; x < 25; x++) { g.p(x, 2, P[4], .25); g.p(x, 10, DK); } g.outline(DK); });
    // in a wall at the side the pleats stand one behind the other, and the sheet goes in between them
    make("foldopen1" + on, 32, 58, g => { const N = on ? DAY : NIGHT; for (let x = 1; x < 32; x++) for (let y = 26; y < 52; y++) { const t = clamp((x - 1) / 17); let c = page(y - 25, x + 3, pleat(x), x, y).map((v, i) => v * lerp(on ? [1, .72, .4][i] : [.1, .13, .28][i], 1, t)); if (x < 6) c = ramp(N, on ? .55 + x * .07 : .1 + x * .07, x, y); g.p(x, y, c, x < 12 ? .25 * (1 - t) : 0); }
      for (let x = 1; x < 8; x++) for (let y = 6; y < 26; y++) g.p(x, y, ramp(N, (on ? .5 : .08) + y * .012, x, y), on ? .35 : .25); stand(g, 6, 4, 6, 1, 27, 5); stand(g, 4, 4, 6, 42, 11, 21, .12); g.outline(DK); });
    // and in the near wall it goes over the edge, away from you
    make("foldopen3" + on, 32, 40, g => { const N = on ? DAY : NIGHT; for (let x = 3; x < 29; x++) { for (let y = 0; y < 20; y++) g.p(x, y, page(x - 2, y + 32, pleat(y) - (y > 15 ? (y - 15) * .08 : 0), x, y)); for (let y = 20; y < 38; y++) { const t = (y - 20) / 17; g.p(x, y, x < 7 + t * 4 || x > 24 - t * 4 ? ramp(N, on ? .12 : .03, x, y) : y > 34 ? ramp(N, on ? .95 : .5, x, y) : page(x - 2, y + 32, .74 - t * .3, x, y).map((v, i) => v * lerp(1, (on ? [1, .56, .2] : [.06, .08, .24])[i], Math.min(1, t * 1.5))), t * .4); } }
      stand(g, 0, 2, 3, 12, 22, 5, .1); stand(g, 26, 2, 3, 12, 22, 21, .1); g.outline(DK); }); }
  // the sheet on the floor. Its far end is torn, and it lies in the creases it was folded in
  for (const side of [0, 1]) make("foldsheet" + side, 32, 32, g => { for (let v = 0; v < 32; v++) for (let u = 0; u < 28; u++) { const n = v & 15, edge = n < 8 ? n >> 2 : 15 - n >> 2; if (u < (edge ? 0 : 1) || u > (edge ? 27 : 26) || v > 29 - hash(u >> 1, 5, 3) * 3.4 || v > 28 && hash(u, 2) > .6) continue;
      const [x, y] = side ? [v, 2 + u] : [2 + u, v]; g.p(x, y, ridge(v) > 0 ? P[4] : ridge(v) < 0 ? P[1] : page(u, v + 16, pleat(v), x, y), .04); } g.outline(rgb("#2a2024")); });
  make("foldeyes", 11, 4, g => { for (const x of [1, 7]) { g.r(x, 0, 3, 4, rgb("#fff0b8"), 1); g.r(x + 1, 1, 1, 2, DK); } }); make("foldlids", 11, 2, g => { for (const x of [1, 7]) g.r(x, 0, 3, 1, rgb("#8a93b8"), .5); });
});
const all = () => st.toys.folds || [], IN = [[0, -1], [-1, 0], [1, 0], [0, 1]];
MORE.toys.folds = (l, light) => { for (const o of l) { const [x, y] = px2(o.at), [i, j] = IN[o.side], X = x - i * 32, Y = y - j * 32, on = o.dark ? 0 : 1, flip = o.side === 2 ? -1 : 1, wide = o.side === 1 || o.side === 2, z = isWall(o.at[0], o.at[1] + 1) ? 30 : 0;      // `z`: in front of the wall to the south, which would hide its foot
  if (!o.open) { spr(o.side === 3 ? "foldshut3" : "foldshut0", x, y + 15 + z, { m: 1, z }); continue; }
  spr("foldsheet" + (wide ? 1 : 0), X, Y + 16, { m: 5, flip });
  spr("foldopen" + (wide ? 1 : o.side) + on, x, y + (wide ? 19 : 15) + z, { m: 1, flip, z }); light(x - i * 6, y - j * 8, 12, on ? 56 : 40, on ? [1.2, .72, .3] : [.32, .46, 1], .34);
  if (o.eyes) { const wink = !calm && (time * .23 + o.at[0] * .37) % 1 > .96, s = o.eyes < 2 || wink ? "foldlids" : "foldeyes"; if (!wide) spr(s, x, y + 16 + z, { m: 6, z: z + (o.side ? 7 : 24) }); else spr(s, x + i * 9, y + 20 + z, { m: 6, z: z + 30, w: 8 }); } } };
// something has gone in: it is drawn as far as the paper, which shivers, and the rest of it is over there
MORE.into = by => { const o = all().find(o => o.open && o.at[0] - IN[o.side][0] === by[0] && o.at[1] - IN[o.side][1] === by[1]); if (!o) return by; const [x, y] = px2(o.at); later(.14, () => { for (let k = 0; k < 14; k++) bit({ x: x + (hash(k, 1) - .5) * 26, y: y + 8, h: 6 + hash(k, 2) * 30, vx: -IN[o.side][0] * 40 + (hash(k, 3) - .5) * 50, vy: -IN[o.side][1] * 40, vh: 14, g: 60, life: .55, c: [1.1, 1, .8], k: 1.2 }); hoop(x, y + 6, 6, 24, .25, o.dark ? [.5, .65, 1.2] : [1.25, .9, .5], { n: 26 }); }); return o.at; };
MORE.acts.unfold = f => { for (const c of f.at) { const [x, y] = px2(c); hoop(x, y, calm ? 20 : 6, 26, .6, [1.2, .95, .6], { n: 36 }); for (let k = 0; k < 10; k++) bit({ x: x + (hash(k, c[0]) - .5) * 26, y: y + 10, h: 18, vx: (hash(k, 5) - .5) * 60, vh: 30, g: 90, life: .7, c: [1.1, .3, .3], k: 1.2 }); } };
const under = (cx, cy) => all().find(o => o.open && o.at[0] - IN[o.side][0] === cx && o.at[1] - IN[o.side][1] === cy);
MORE.tips.unshift((cx, cy) => { const o = all().find(o => o.at[0] === cx && o.at[1] === cy); if (!o) return null;
  return [o.open ? `A fold into ${o.title}` : `A fold, still taped shut`, o.open ? `Two notes that link are one sheet of paper here. Step in and you stand in ${o.title}, ${o.dark ? "which is still dark" : "which is lit"}.${o.eyes ? ` Somebody is ${o.eyes > 1 ? "up" : "asleep"} just beyond.` : ""} What you shove in slides on over there.` : `On the other side is ${o.title}. It opens for good when either of the two rooms is lit.`]; });
MORE.tips.push((cx, cy) => { const o = under(cx, cy); return o && [`The sheet from ${o.title}`, "This square and the one at the other end of the sheet are the same. What goes off on one goes off on both, and a noise here is heard there."]; });
MORE.help.push(() => ["", "Folds", "Notes that link touch, however far apart their rooms lie: one pleated sheet of paper stands in the wall of each. It opens for good when one of the two rooms is lit, and shows whether the other is lit, and eyes if somebody is near. You can come into a dark room from behind, and out of a bad moment into a lit one. Whatever is shoved or sent flying goes through too. A keeper you put out that way is gone for three turns, then comes back by the same fold and stands open. What goes off on the end of the sheet goes off at both ends. A noise by the fold brings whoever hears it over there up to it, and no further."]);
}
