"use strict";
// What the fallen leave behind, and who has it on. The rules are in web/toys/pieces.py
// A piece is cut from the drawing of whoever it came off. Folded on, its edges stand off. Two bright staples, or a seam, say that it holds better.
{
const mine = () => st.toys.pieces, HOW = { fold: "folded on", staple: "stapled on", sew: "sewn on" };
const NAMES = ["fire", "water", "charge", "ice", "acid", "light"], id = (k, e, how) => `pc${k}${e}${how}`;
const HOLD = { staple: ["ksssssk", "kskkksk", ".......", "ksssssk", "kskkksk"], sew: ["rk.rk.rk.rk", "kr.kr.kr.kr"], tab: ["kkkkkkkkkkk", "ksssssssssk", "kssssssssck", ".ksssssscck", "..kssssccck", "...kssccck.", "....kscck..", ".....kkk..."] }, INKS = { k: rgb("#180f26"), c: rgb("#b9a58a"), s: rgb("#f4f6ff"), r: rgb("#ff6a5a") };
// how large each is and how it is turned: [on the floor], on a creature, on you; and shut, if it can be: wings when nobody moves, a hand when it holds something
const LOOK = { wings: [[.62, .16], .92, .84, .8, .5], blade: [[.85, 1.1], .85, .85], hand: [[.6, .5], .66, .5, .66, .5], horns: [[.66, .2], .6, .46], fists: [[.62, .25], .8, .7], tail: [[.66, .5], .95, .74], feet: [[.62, 0], [.86, .5], [.6, .4]] };
MORE.sprites.push(make => { for (const [k, rows] of Object.entries(HOLD)) make("pc" + k, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => INKS[c] && g.p(x, y, INKS[c], c === "k" ? 0 : .5)))); const cut = (name, s) => { let x0 = s.w, y0 = s.h, x1 = 0, y1 = 0; for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) if (s.p[(y * s.w + x) * 4 + 3]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    make(name, x1 - x0 + 1, y1 - y0 + 1, g => { for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const i = (y * s.w + x) * 4; if (s.p[i + 3]) g.p(x - x0, y - y0, [s.p[i], s.p[i + 1], s.p[i + 2]], .1); } }); };
  for (const [k, [floor, on, me, shut, shutme]] of Object.entries(LOOK)) for (const e of NAMES) { cut(id(k, e, "lies"), Alebrijes.piece(k, e, ...floor)); cut(id(k, e, "on"), Alebrijes.piece(k, e, on, 0, k === "fists")); if (me !== on) cut(id(k, e, "onme"), Alebrijes.piece(k, e, me, 0, k === "fists"));
    if (shut) { cut(id(k, e, "shut"), Alebrijes.piece(k, e, shut, 0, true)); cut(id(k, e, "shutme"), Alebrijes.piece(k, e, shutme, 0, true)); if (k === "hand") cut(id(k, e, "full"), Alebrijes.piece(k, e, ...floor, true)); } } });

// ---- on somebody. Where a brow is, on each kind that has room for something there: how far forward, how high
const BROW = { drifter: [11, 20], wisp: [0, 48], myriad: [-3, 40], golem: [11, 34], gloom: [0, 39], construct: [6, 46], revenant: [-9, 40], seraph: [12, 38] };
// what is somebody's own and coming off is not drawn twice: two tabs of paper flap where it is folded on
const hold = (how, x, y, z) => { if (how === "tab") for (const d of [-1, 1]) spr("pctab", x + d * 16, y + 6, { m: 9, flip: d, z: z + 10 + (calm ? 0 : Math.round(Math.sin(time * 7 + d) * 1.4)) }); else if (how !== "fold") spr("pc" + how, x, y + 6, { m: 9, z: z + 6 }); };
// behind the back or shut in front of it, at the side it faces, over the shoulders, on the brow, or under it all.
const dress = (list, x, y, face, tall, shut, me = "", arch = "") => { for (const [k, e, how, , , , held] of list) { const loose = how === "fold" && !calm ? Math.sin(time * 3 + x) * 1.2 : 0, on = (e, s = "on") => id(k, e, s + (me && LOOK[k][2] !== LOOK[k][1] ? "me" : "")), put = (n, x, y, z, o = {}) => spr(n, x, y, { m: 9, flip: face, z: z + loose, ...o });
  if (how === "tab") hold(how, x, y + 4, tall * (k === "horns" ? .5 : k === "feet" ? 0 : .22));
  else if (k === "wings") { put(on(e, shut ? "shut" : "on"), x, y + (shut ? 3 : me ? -7 : -2), tall * (me ? shut ? 0 : .12 : shut ? .12 : .28), { m: me && !shut ? 0 : 9, flip: 1 }); hold(how, x, y + 4, tall * .5); }
  else if (k === "tail") { put(on(e), x - face * (me ? 11 : 10), y - (me ? 7 : 2), me ? 3 : 8, { m: me ? 0 : 9 }); hold(how, x - face * 10, y + 4, tall * .2); }
  else if (k === "horns") { const [f, z] = me ? [0, tall * .78 + 8] : BROW[arch] || [0, tall * .7]; put(on(e), x + f * face, y + 4, z); hold(how, x + (f + 7) * face, y + 5, z - (me ? 2 : 3)); }
  else if (k === "feet") { put(on(e), x, y + 5, 0); hold(how, x, y + 6, 7); }
  else if (k === "fists") { put(on(e), x, y + 4, tall * (me ? .02 : .08)); hold(how, x + face * (me ? 14 : 19), y + 5, tall * .3); }
  else { put(held ? id(k, held, me ? "shutme" : "shut") : on(e), x + face * 15, y + 3, tall * .26); hold(how, x + face * 11, y + 4, tall * .32); } } };
MORE.toys.pieces = (d, light) => {
  for (const [cx, cy, k, e, torn, , , held] of d.lie) { const [x, y] = px2([cx, cy]); spr(held ? id(k, held, "full") : id(k, e, "lies"), x, y + 13, { m: 9, z: 1, c: torn ? [.62, .58, .6] : [1, 1, 1] }); light(x, y + 4, 12, torn ? 34 : 60, EL[e], torn ? .15 : .4); }
  for (const [who, o] of Object.entries(d.on)) { const w = find(+who); if (!w) continue; const [x, y] = at(w); dress(o.has, x, y, w.face, 40, o.shut, "", w.arch);
    if (o.full) for (let i = 0; i < 6; i++) { const a = i * 1.047 + (calm ? 0 : time * 2); spr({ w: 4, h: 4 }, x + Math.cos(a) * 20, y + 1 + Math.sin(a) * 6, { m: 3, z: 26, c: EL[o.has[0][1]], k: 1.5 }); } }
  for (const [who, [, own]] of Object.entries(d.come)) { const w = own && find(+who); if (w) { const [x, y] = at(w); dress([[own[0], own[1], "tab"]], x, y, w.face, 46, false, "", w.arch); } }
  // whoever goes for a piece has a line on the floor to it. While it puts it on, the line is a ring
  for (const [who, cx, cy, busy] of d.goes) { const w = find(who), it = d.lie.find(l => l[0] === cx && l[1] === cy); if (!w || !it) continue; const [x, y] = at(w), [X, Y] = px2([cx, cy]), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.max(2, Math.hypot(dx, dy) / 9 | 0), c = EL[it[3]];
    if (busy) for (let i = 0; i < 10; i++) { const a = i * .628 + (calm ? 0 : time * 3); spr({ w: 4, h: 2 }, X + Math.cos(a) * 15, Y + 6 + Math.sin(a) * 9, { m: 3, z: 1, c, k: 1.8 }); }
    else for (let i = 1; i < n; i++) { const u = (i + (calm ? 0 : time * 2 % 1)) / n; spr({ w: 4, h: 2 }, x + dx * u, y + 6 + dy * u, { m: 3, z: 1, c, k: 1.3 }); } }
  if (st.alive && d.you.length) { const [x, y] = at(me); dress(d.you, x, y, me.face || 1, 34, me.mt >= 1 && st.toys.body && still(), "me"); } };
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
