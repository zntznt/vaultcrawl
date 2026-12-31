"use strict";
// What the fallen leave behind, and who has it on. The rules are in web/toys/pieces.py
// A piece is cut from the drawing of whoever it came off. Folded on, its edges stand off. Two bright staples, or a seam, say that it holds better.
{
const mine = () => st.toys.pieces, HOW = { fold: "folded on", staple: "stapled on", sew: "sewn on" };
const NAMES = ["fire", "water", "charge", "ice", "acid", "light"], id = (k, e, how) => `pc${k}${e}${how}`;
const HOLD = { staple: ["kkkkkkkkk", "ksssssssk", "kskkkkksk", "kkkkkkkkk", "ksssssssk", "kskkkkksk", "kkkkkkkkk"], sew: ["kkkkkkkkkkkkk", "krkkrkkrkkrkk", "kkrkkrkkrkkrk", "kkkkkkkkkkkkk"], fold: ["kkkkkkkkkkk", "ksssssssssk", "kssssssscck", ".kkccccckk.", "...kkkkk..."], tab: ["kkkkkkkkkkk", "ksssssssssk", "kssssssssck", ".ksssssscck", "..kssssccck", "...kssccck.", "....kscck..", ".....kkk..."] }, INKS = { k: rgb("#180f26"), c: rgb("#b9a58a"), s: rgb("#f4f6ff"), r: rgb("#ff6a5a"), e: rgb("#f8edcc") };
// how large each is and how it is turned: on the floor, on you, on a creature; and shut, if it can be, on you and on a creature: wings when nobody moves, a hand when it holds something
const LOOK = { wings: [[.62, .16], .84, [.88, 0], .5, [[.92, .74], 0]], blade: [[.85, 1.1], .85, [[.95, 1.2], .3]], hand: [[.6, .5], .5, [.72, .5], .5, [.72, .5]], horns: [[.66, .2], .46, [.57, 0]], fists: [[.62, .25], .7, [.68, 0]], tail: [[.66, .5], .74, [.66, 0]], feet: [[.62, 0], [.6, .4], [[.84, .5], 0]] };
// What stands out at a side of a creature is as well lit as the creature: a sprite is lit by the square its middle is on. So these have nothing on the side towards it, and their middle is BY nearer to it.
// 1: that side is the left of the drawing
const BY = 17, OUT = { wings: 1, blade: 1, hand: 1, tail: -1, fists: -1 };
MORE.sprites.push(make => { for (const [k, rows] of Object.entries(HOLD)) for (const by of [0, BY * 2]) make("pc" + k + (by ? "by" : ""), rows[0].length + by, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => INKS[c] && g.p(x + by, y, INKS[c], c === "k" ? 0 : .5))));
  // cut out to its own outline. On a creature it keeps an edge of bare paper and a dark line round that, so that it never runs into the coat behind it
  const cut = (name, s, edge = 0, out = 0) => { const on = (x, y) => x >= 0 && y >= 0 && x < s.w && y < s.h && s.p[(y * s.w + x) * 4 + 3], P = []; let x0 = s.w, y0 = s.h, x1 = 0, y1 = 0; for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) if (on(x, y)) { P.push([x, y]); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    x0 -= out > 0 ? BY * 2 : 0; x1 += out < 0 ? BY * 2 : 0; make(name, x1 - x0 + 1 + edge * 2, y1 - y0 + 1 + edge * 2, g => { for (let r = edge; r; r--) for (const [x, y] of P) for (let i = -r; i <= r; i++) for (let j = Math.abs(i) - r; j <= r - Math.abs(i); j++) g.p(x - x0 + edge + i, y - y0 + edge + j, r > 1 ? INKS.k : INKS.e, r > 1 ? 0 : .1); for (const [x, y] of P) { const i = (y * s.w + x) * 4; g.p(x - x0 + edge, y - y0 + edge, [s.p[i], s.p[i + 1], s.p[i + 2]], .1); } }); };
  for (const [k, [floor, you, on, shutyou, shut]] of Object.entries(LOOK)) for (const e of NAMES) { cut(id(k, e, "lies"), Alebrijes.piece(k, e, ...floor)); cut(id(k, e, "on"), Alebrijes.piece(k, e, ...on, k !== "hand" && "worn"), 2, OUT[k]); cut(id(k, e, "onme"), Alebrijes.piece(k, e, you, 0, k === "fists"));
    if (shut) { cut(id(k, e, "shut"), Alebrijes.piece(k, e, ...shut, k === "wings" ? "worn" : true), 2, k === "hand" && 1); cut(id(k, e, "shutme"), Alebrijes.piece(k, e, shutyou, 0, true)); if (k === "hand") cut(id(k, e, "full"), Alebrijes.piece(k, e, ...floor, true)); } } });

// ---- on you: behind the back or shut in front of it, at the side you face, over the shoulders, on the brow, or under it all
const hold = (how, x, y, z) => how !== "fold" && spr("pc" + how, x, y + 6, { m: 9, z: z + 6 }), loose = (how, x) => how === "fold" && !calm ? Math.sin(time * 3 + x) * 1.2 : 0;
const dress = (list, x, y, face, tall, shut) => { for (const [k, e, how, , , , held] of list) { const on = id(k, e, "onme"), put = (n, x, y, z, o = {}) => spr(n, x, y, { m: 9, flip: face, z: z + loose(how, x), ...o });
  if (k === "wings") { put(shut ? id(k, e, "shutme") : on, x, y + (shut ? 3 : -7), shut ? 0 : tall * .12, { m: shut ? 9 : 0, flip: 1 }); hold(how, x, y + 4, tall * .5); }
  else if (k === "tail") { put(on, x - face * 11, y - 7, 3, { m: 0 }); hold(how, x - face * 10, y + 4, tall * .2); }
  else if (k === "horns") { put(on, x, y + 4, tall * .78 + 8); hold(how, x + 7 * face, y + 5, tall * .78 + 6); }
  else if (k === "feet") { put(on, x, y + 5, 0); hold(how, x, y + 6, 7); }
  else if (k === "fists") { put(on, x, y + 4, tall * .02); hold(how, x + face * 14, y + 5, tall * .3); }
  else { put(held ? id(k, held, "shutme") : on, x + face * 15, y + 3, tall * .26); hold(how, x + face * 11, y + 4, tall * .32); } } };

// ---- on a creature. Each kind of piece has one place, whoever wears it, and no two share one: horns over the top of it, wings behind it and out past both shoulders, a tail low at its
// back, a blade upright before it, a hand low before it (over the fists, if it has those too, and under the blade), fists on the ground at both sides, and feet under it all, which lift it.
// The places go by the outline of the pose it is in: how far forward its brow is, how high, how tall it is, and how far it reaches before and behind. A pose that changes takes them along, not at once
const LIFT = 9, HORNS = 14, wears = (w, k) => mine()?.on[w.id]?.has.some(p => p[0] === k), stands = w => wears(w, "feet") ? LIFT : 0;
// w.rise: how much higher than usual whatever is said over its head has to be
const body = MORE.body; MORE.body = (w, x, y, b, light) => { const drawn = body(w, x, y, b + stands(w), light); w.rise = stands(w) + (wears(w, "horns") ? HORNS : 0); if (drawn) w.size += w.rise; return drawn; };
const fit = w => { const a = atlas.S[w.pose], side = v => Math.max(13, Math.min(20, v)), to = a?.crown ? [Math.max(-13, Math.min(13, a.crown[0])), a.crown[1], a.dz + a.h, side(a.dx + a.w / 2), side(a.w / 2 - a.dx)] : [0, 42, 42, 18, 18]; return w.fit = !w.fit || calm ? to : w.fit.map((v, i) => v + (to[i] - v) * .2); };
const wear = (list, w, shut) => { const [x, y, hop = 0] = at(w), f = w.face, up = hop + stands(w) - 2, [cx, top, tall, fore, aft] = fit(w).map(Math.round), over = k => list.some(p => p[0] === k);
  // dx: how far forward, z: how high its foot is, d: how near to us
  for (const [k, e, how, , , , held] of list) { const flap = loose(how, x), on = id(k, e, "on"), by = (dx, on) => x + (dx - (on ? Math.sign(dx) * BY : 0)) * f, put = (n, dx, z, d, flip = f) => spr(n, by(dx, OUT[k] && !(k === "wings" && shut)), y + d, { m: 9, flip, z: z + d + up + flap }), mark = (dx, z) => { const far = Math.abs(dx) > 9; spr("pc" + how + (far ? "by" : ""), by(dx, far), y + 8, { m: 9, flip: far ? Math.sign(dx) * f : 1, z: z + 8 + up }); };
    if (how === "tab") for (const d of [-1, 1]) spr("pctab", x + d * 16, y + 10, { m: 9, flip: d, z: tall * (k === "horns" ? .5 : k === "feet" ? 0 : .22) + 14 + (calm ? 0 : Math.round(Math.sin(time * 7 + d) * 1.4)) });      // its own, coming off, is not drawn twice: two tabs of paper flap
    else if (k === "wings" && shut) { const s = id(k, e, "shut"); put(s, -10, 1, 3, f); put(s, 10, 1, 3, -f); mark(0, 12); }
    else if (k === "wings") { const z = Math.max(6, tall * .4 | 0); put(on, fore + 1, z, -2, f); put(on, -aft - 1, z, -2, -f); mark(-aft + 4, z + 5); }
    else if (k === "tail") { put(on, -aft + 1, -1, 3, f); mark(-aft - 8, 5); }
    else if (k === "horns") { put(on, cx, top - 9, 4); mark(cx, top - 10); }
    else if (k === "feet") { spr(on, x, y + 5, { m: 9, flip: f, z: hop - 1 + flap }); mark(8, 4); }
    else if (k === "fists") { put(on, fore + 1, -4, 5, -f); put(on, -aft - 1, -4, 5, f); mark(fore + 1, -3); }
    else if (k === "blade") { const h = over("hand") ? 12 : 0, z = Math.min(13, tall * .3 | 0) + h; put(on, fore + 5, z, 4); mark(fore - 1 + h / 2, z + 1 + h); }
    else { const z = over("fists") ? 17 : -1; put(held ? id(k, held, "shut") : on, fore + 4, z, 5); mark(fore + 1, z + 11); } } };
MORE.toys.pieces = (d, light) => {
  for (const [cx, cy, k, e, torn, , , held] of d.lie) { const [x, y] = px2([cx, cy]); spr(held ? id(k, held, "full") : id(k, e, "lies"), x, y + 13, { m: 9, z: 1, c: torn ? [.62, .58, .6] : [1, 1, 1] }); light(x, y + 4, 12, torn ? 34 : 60, EL[e], torn ? .15 : .4); }
  for (const [who, o] of Object.entries(d.on)) { const w = find(+who); if (!w) continue; const [x, y] = at(w); wear(o.has, w, o.shut);
    if (o.full) for (let i = 0; i < 6; i++) { const a = i * 1.047 + (calm ? 0 : time * 2); spr({ w: 4, h: 4 }, x + Math.cos(a) * 20, y + 1 + Math.sin(a) * 6, { m: 3, z: 26, c: EL[o.has[0][1]], k: 1.5 }); } }
  for (const [who, [, own]] of Object.entries(d.come)) { const w = own && find(+who); if (w) wear([[own[0], own[1], "tab"]], w); }
  // whoever goes for a piece has a line on the floor to it. While it puts it on, the line is a ring
  for (const [who, cx, cy, busy] of d.goes) { const w = find(who), it = d.lie.find(l => l[0] === cx && l[1] === cy); if (!w || !it) continue; const [x, y] = at(w), [X, Y] = px2([cx, cy]), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.max(2, Math.hypot(dx, dy) / 9 | 0), c = EL[it[3]];
    if (busy) for (let i = 0; i < 10; i++) { const a = i * .628 + (calm ? 0 : time * 3); spr({ w: 4, h: 2 }, X + Math.cos(a) * 15, Y + 6 + Math.sin(a) * 9, { m: 3, z: 1, c, k: 1.8 }); }
    else for (let i = 1; i < n; i++) { const u = (i + (calm ? 0 : time * 2 % 1)) / n; spr({ w: 4, h: 2 }, x + dx * u, y + 6 + dy * u, { m: 3, z: 1, c, k: 1.3 }); } }
  if (st.alive && d.you.length) { const [x, y] = at(me); dress(d.you, x, y, me.face || 1, 34, me.mt >= 1 && st.toys.body && still()); } };
let was = "", since = 0; const still = () => { const k = me.x + "," + me.y; if (k !== was) { was = k; since = st.turn; } return st.turn > since; };
MORE.acts.piece = f => { const [x, y] = px2(f.at), c = EL[f.e] || [.96, .92, .78]; if (f.what === "round") { hoop(x, y + 4, 30, 22, .4, c, { n: 24 }); return; } if (f.what === "pass") { const [X, Y] = px2(f.to); for (let i = 0; i < 8; i++) bit({ x, y: y + 4, h: 3 + i % 3, vx: nigh(X - x, LX) * (1.4 + i * .2), vy: nigh(Y - y, LY) * (1.4 + i * .2), vh: 10, g: 60, life: .4, c, k: 1.4 }); return; } if (f.what === "takes") { hoop(x, y, 20, 6, .35, c, { n: 24 }); return; } if (f.what === "on") { hoop(x, y, 40, 8, .35, c, { n: 36 }); return; } if (f.what === "fix") { hoop(x, y + 5, 18, 12, .4, c, { n: 24 }); return; }
  for (let i = 0; i < (f.torn || f.what === "torn" ? 12 : 6); i++) bit({ x, y: y + 2, h: 14, vx: (i % 6 - 2.5) * 13, vh: 26, g: 70, life: .6, c: i & 1 ? c : [.96, .92, .78], k: 1.3 }); };

// ---- said, where you point
const row = ([k, e, how, left, torn, , held, many]) => `${torn ? "torn " : ""}${k} of ${e}, ${HOW[how]}${how === "sew" ? "" : `: ${some(left, "more hit")} there and ${many ? "they are" : "it is"} off`}${held ? `, ${held} in it` : ""}`;
MORE.worn = part => { const p = mine()?.you.find(p => p[5] === part); return p ? ` On ${/s$/.test(part) ? "them" : "it"}: ${row(p)}.` : ""; };
MORE.tips.push((cx, cy) => { if ((peek || st.marks).some(m => m[0] === cx && m[1] === cy) || who.some(w => w.x === cx && w.y === cy)) return null; const l = mine()?.lie.find(l => l[0] === cx && l[1] === cy); if (!l) return null; const go = mine().goes.find(g => g[1] === cx && g[2] === cy), w = go && find(go[0]);
  return [`${l[4] ? "Torn " : ""}${l[4] ? l[2] : l[2][0].toUpperCase() + l[2].slice(1)} of ${l[3]}`, `${l[5]}. ${l[7] ? `There is a crystal of ${l[7]} in it. ` : ""}It goes on your ${l[6]}.${l[4] ? " Torn, it can only be folded on, and another blast ends it." : " A blast tears it."}${w ? ` ${w.name} ${go[3] ? "is putting it on" : "is going for it"}.` : ""}`]; });
MORE.of.push(w => { const o = mine()?.on[w.id], why = mine()?.come[w.id]?.[0], go = mine()?.goes.find(g => g[0] === w.id), l = go && mine().lie.find(l => l[0] === go[1] && l[1] === go[2]); return (why ? ` ${why}.` : "") + (o ? ` It has on: ${o.has.map(row).join("; ")}. ${o.does.join(". ")}.${o.shut ? " They are shut now." : ""}` : "") + (l ? ` It is ${go[3] ? "putting on" : "going for"} the ${l[2]} of ${l[3]}.` : ""); });
MORE.help.push(() => ["", "Pieces", "Some of the fallen leave a piece of themselves: felled by a blow it is whole, by a blast it is torn. Step onto it and press E. Folded on, it takes a turn and the first hit there takes it off. Stapled, it takes two turns and 1 matter, holds three hits, and tears off with 3 life. The tailor can sew it on for good. Creatures with room for it go for it too, and stand open while they put it on. Each does what its owner was known for: point at it.", "One whose note has grown since you last opened the vault is Ascendant, and wears a piece already. One whose note has shrunk is Fading: the first blast takes off it what it is known for."]);
}
