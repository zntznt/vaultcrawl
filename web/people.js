"use strict";
// The people of this world. They are of your kind: a dark place where a face would be, with two lights in it, and everything else is what
// they put on. Nobody here is a human being. All of them stand as high as you do, on the same feet, with the same paper hands, and this
// file is what they have in common. Who each of them is stands in people_NAME.js: PEOPLE.NAME = { draw(g, f, P) {} }, P being KIN below.
// f: 0 and 1 standing (1 is the breath), 2 what they do when they are glad or at it, 3 and 4 the two steps of a walk. More are welcome: how many is `frames`.
const PEOPLE = {};
const KIN = (() => {
  const { W, H, G, C, HEAD, FACE, hot, PAPER } = YOU, K = rgb("#0a0d16"), Wd = PAL.wood, Ir = PAL.iron, SH = G - 19;      // SH: where your shoulders are, and theirs
  const at = (r, v, x, y) => Array.isArray(r[0]) ? ramp(r, v, x, y) : r;
  // a flat shape, and its light: v is a number or (u, v, x, y) => number
  const poly = (g, pts, r, v = .55, glow = 0) => { const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    for (let y = Math.floor(y0); y <= y1; y++) for (let x = Math.floor(x0); x <= x1; x++) { let q = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [a, b] = pts[i], [c, d] = pts[j]; if (b > y + .01 !== d > y + .01 && x < (c - a) * (y + .01 - b) / (d - b) + a + .5) q = !q; } if (q) g.p(x, y, at(r, typeof v === "function" ? v((x - x0) / (x1 - x0 || 1), (y - y0) / (y1 - y0 || 1), x, y) : v, x, y), glow); } };
  const ball = (g, cx, cy, rx, ry, r, v = .7, glow = 0) => g.disc(cx, cy, rx, ry, (x, y, a, b) => at(r, v - a * .2 - b * .32, x, y), glow);
  // whatever f draws gets a dark line where it lies over something else
  const over = (g, f, line = K) => { const mine = new Set(), p = g.p; g.p = (x, y, c, k) => { x = Math.round(x); y = Math.round(y); if (c && x >= 0 && y >= 0 && x < g.w && y < g.h) { mine.add(y * 256 + x); p(x, y, c, k); } }; f(); g.p = p; for (const k of mine) for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const x = (k & 255) + i, y = (k >> 8) + j; if (!mine.has(y * 256 + x) && g.has(x, y)) p(x, y, line); } };
  // how the body goes in each frame: up and down, and how far the feet are apart
  const gait = f => ({ bob: f === 1 ? 1 : f > 2 ? -1 : 0, foot: f === 3 ? 1 : f === 4 ? -1 : 0 });
  // your feet: boot and sole. foot is -1 to 1
  const feet = (g, { foot = 0, boot = Ir, sole = Wd, x = C - 1 } = {}) => { for (const k of [-1, 1]) { const a = k * foot, up = Math.max(0, a) * 2 | 0, fx = Math.round(x - 1 + a * 5 + (foot ? 0 : k * 2)), fy = G - up; g.r(fx, fy - 5, 3, 4, boot[k > 0 ? 2 : 1]); g.r(fx, fy - 1, 5, 2, sole[k > 0 ? 3 : 2]); g.p(fx + 3, fy - 1, sole[k > 0 ? 5 : 3]); } };
  // a coat from the shoulders to the hem, seen from the side, 8 wide above and 15 below as yours is. x of its middle at row j comes back
  const coat = (g, r, { bob = 0, top = 8, hem = 15, long = 14, lean = 0, x = C - 1, v = .92 } = {}) => { const y = SH + bob, n = long - bob; for (let j = 0; j < n; j++) { const u = j / n, w = Math.round(top + (hem - top) * Math.pow(u, .8)), x0 = Math.round(x - w / 2 + lean * (1 - u)); for (let i = 0; i < w; i++) g.p(x0 + i, y + j, at(r, v - i / (w - 1) * .62 - u * .12 + (j < 2 ? .1 : 0), x0 + i, j)); } return y; };
  // an arm from a shoulder to a hand, and the hand: paper, like yours. Give x, y of the hand
  const arm = (g, r, x, y, { bob = 0, from = C - 2, bend = -1, v = .7, hand = PAPER } = {}) => over(g, () => { const sy = SH + 2 + bob, mx = (from + x) / 2 + bend, my = (sy + y) / 2 + 1, c = [at(r, v, 0, 0), at(r, v - .3, 0, 0)]; g.line(from, sy, mx, my, [c[1], c[0], c[0]], 3); g.line(mx, my, x, y, [c[1], c[0], c[0]], 3); g.r(x, y, 3, 3, hand[4]); g.p(x + 2, y + 2, hand[2]); g.p(x, y + 2, hand[2]); }, at(r, .05, 0, 0));
  // THE FACE. Always this one: the dark, 15 wide and 7 high, in a hood of the ramp r, and two lights in it. x, y move it from where yours is.
  // eye: 1 open, 0 shut, 2 wide, 3 hurt, "glad" narrowed to two dashes: anything more bent runs together into a mouth. view "s" from the side, "f" from the front
  const face = (g, r, { bob = 0, x = 0, y = 0, eye = 1, view = "s", hood = 1 } = {}) => { const hx = C - 9 + (view === "f" ? 1 : 0) + x, hy = SH - 7 + bob + y, R5 = [r[1], r[2], r[3], r[4], r[4]].map((c, i) => c || r[Math.min(i, r.length - 1)]);
    HEAD[view].forEach((row, j) => [...row].forEach((d, i) => d !== "." && (d === "k" || hood) && g.p(hx + i, hy + j, d === "k" ? FACE : R5[+d - 1])));
    for (const i of view === "s" ? [9, 12] : [5, 9]) { const j = view === "s" ? 3 : 2; if (eye === 1) g.r(hx + i, hy + j, 1, 2, hot, 1.2); else if (eye === 2) g.r(hx + i - 1, hy + j, 2, 2, hot, 1.4); else if (eye === 0) g.p(hx + i, hy + j + 1, rgb("#b98a4a"), .5); else if (eye === "glad") { g.r(hx + i - 1, hy + j + 1, 2, 1, hot, 1.3); } else { g.p(hx + i - 1, hy + j, hot, 1); g.p(hx + i, hy + j + 1, hot, 1); g.p(hx + i - 1, hy + j + 2, hot, 1); } }
    return [hx, hy]; };      // the upper left corner of the head: the crown is at hy, its middle at hx + 7
  // THE BRASS OF OFFICE, on the breast of every Keeper and of nobody else: the label off a drawer with its card, 7 by 6. Last of all, at (g, C - 1, SH + bob + 2)
  const office = (g, x, y) => over(g, () => { const Br = PAL.brass; g.r(x, y, 7, 6, Br[3]); g.r(x, y, 7, 1, Br[4]); g.r(x, y, 1, 5, Br[4]); g.r(x + 1, y + 5, 6, 1, Br[2]); g.r(x + 1, y + 1, 5, 3, PAPER[4]); g.r(x + 2, y + 2, 3, 1, K); });
  // one drawing, finished, cut close with its feet in the middle of the lower edge
  function cut(name, f) { const p = PEOPLE[name], g = YOU.leaf(); p.draw(g, f, KIN); g.outline(); let top = G, half = 8; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (g.has(x, y)) { top = Math.min(top, y); half = Math.max(half, C - x, x - C + 1); } const low = Math.min(H, G + 2); return { g, w: half * 2, h: low - top, x: C - half, y: top }; }
  return { W, H, G, C, SH, K, PAPER, hot, R, PAL, poly, ball, over, gait, feet, coat, arm, face, office, cut };
})();
// into the atlas: the ten and the porter under the names they had, the Keepers under their own
MORE.sprites.push(make => { const cast = st.toys.life?.cast; for (const [name, p] of Object.entries(PEOPLE)) { if (!name.startsWith("keeper") && cast && !cast.includes(name)) continue;
  for (let f = 0; f < (p.frames || 5); f++) { const c = KIN.cut(name, f); make("pe" + name + f, c.w, c.h, g => { for (let y = 0; y < c.h; y++) for (let x = 0; x < c.w; x++) { const i = ((y + c.y) * KIN.W + x + c.x) * 4; if (c.g.A[i + 3]) g.p(x, y, c.g.A.subarray(i, i + 3), Math.max(...[0, 1, 2].map(n => c.g.E[i + n] / (c.g.A[i + n] || 1)))); } }); } } });
// a Keeper, who is a creature and stands still. Which of the six it is goes by the note it keeps, as before
{ const rest = MORE.body; MORE.body = (w, x, y, b, light) => { if (w.side !== "npc") return rest?.(w, x, y, b, light); const n = "keeper" + (Math.imul(seedOf(w.note || w.name), 0x9e3779b1) >>> 16) % 6; if (!PEOPLE[n]) return rest?.(w, x, y, b, light);
  const f = w.mt < 1 ? 3 + (w.step & 1) : calm ? 0 : Math.sin(time * 1.6 + x) > 0 ? 1 : 0, dx = nigh(at(me)[0] - x, LX), dy = nigh(at(me)[1] - y, LY), near = w.mt >= 1 && Math.hypot(dx, dy) < T * 1.6; spr("pe" + n + (near ? 2 : f), x, y + 1, { z: b, flip: PEOPLE[n].still ? 1 : dx < 0 ? -1 : 1, flash: w.flash }); light(x, y + 6, 26, 90, [1, .8, .5], .42); PEOPLE[n].show?.(w, x, y, light); return true; }; }
