"use strict";
// What the fallen leave behind, and who has it on. The rules are in web/toys/pieces.py
// A piece is cut from the drawing of whoever it came off. Folded on, its edges stand off. Two bright staples, or a seam, say that it holds better.
{
const mine = () => st.toys.pieces, SLOT = { wings: "torso", blade: "arms" }, HOW = { fold: "folded on", staple: "stapled on", sew: "sewn on" };
const NAMES = ["fire", "water", "charge", "ice", "acid", "light"], id = (k, e, how) => `pc${k}${e}${how}`;
const HOLD = { staple: ["ksssssk", "kskkksk", ".......", "ksssssk", "kskkksk"], sew: ["rk.rk.rk.rk", "kr.kr.kr.kr"] }, INKS = { k: rgb("#180f26"), s: rgb("#f4f6ff"), r: rgb("#ff6a5a") };
MORE.sprites.push(make => { for (const [k, rows] of Object.entries(HOLD)) make("pc" + k, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => INKS[c] && g.p(x, y, INKS[c], c === "k" ? 0 : .5)))); const cut = (name, s) => { let x0 = s.w, y0 = s.h, x1 = 0, y1 = 0; for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) if (s.p[(y * s.w + x) * 4 + 3]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    make(name, x1 - x0 + 1, y1 - y0 + 1, g => { for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const i = (y * s.w + x) * 4; if (s.p[i + 3]) g.p(x - x0, y - y0, [s.p[i], s.p[i + 1], s.p[i + 2]], .1); } }); };
  for (const e of NAMES) { cut(id("wings", e, "lies"), Alebrijes.piece("wings", e, .62, .16)); cut(id("wings", e, "on"), Alebrijes.piece("wings", e, .92, 0)); cut(id("wings", e, "shut"), Alebrijes.piece("wings", e, .8, 0, true)); cut(id("wings", e, "onme"), Alebrijes.piece("wings", e, .84, 0)); cut(id("wings", e, "shutme"), Alebrijes.piece("wings", e, .5, 0, true));
    cut(id("blade", e, "lies"), Alebrijes.piece("blade", e, .85, 1.1)); cut(id("blade", e, "on"), Alebrijes.piece("blade", e, .85, 0)); } });

// ---- on somebody: wings behind the back, or shut in front of it; a blade at the side it faces
const hold = (how, x, y, z) => { if (how !== "fold") spr("pc" + how, x, y + 6, { m: 9, z: z + 6 }); };
const dress = (list, x, y, face, tall, shut, me = "") => { for (const [k, e, how] of list) { const loose = how === "fold" && !calm ? Math.sin(time * 3 + x) * 1.2 : 0;
  if (k === "wings") { spr(id(k, e, (shut ? "shut" : "on") + me), x, y + (shut ? 3 : me ? -7 : -2), { m: me && !shut ? 0 : 9, z: tall * (me ? shut ? 0 : .34 : shut ? .12 : .28) + loose }); hold(how, x, y + 4, tall * .5); }
  else { spr(id(k, e, "on"), x + face * 15, y + 3, { m: 9, flip: face, z: tall * .26 + loose }); hold(how, x + face * 11, y + 4, tall * .32); } } };
MORE.toys.pieces = (d, light) => {
  for (const [cx, cy, k, e, torn] of d.lie) { const [x, y] = px2([cx, cy]); spr(id(k, e, "lies"), x, y + 13, { m: 9, z: 1, c: torn ? [.62, .58, .6] : [1, 1, 1] }); light(x, y + 4, 12, torn ? 34 : 60, EL[e], torn ? .15 : .4); }
  for (const [who, o] of Object.entries(d.on)) { const w = find(+who); if (!w) continue; const [x, y] = at(w); dress(o.has, x, y, w.face, 40, o.shut);
    if (o.full) for (let i = 0; i < 6; i++) { const a = i * 1.047 + (calm ? 0 : time * 2); spr({ w: 4, h: 4 }, x + Math.cos(a) * 20, y + 1 + Math.sin(a) * 6, { m: 3, z: 26, c: EL[o.has[0][1]], k: 1.5 }); } }
  // whoever goes for a piece has a line on the floor to it. While it puts it on, the line is a ring
  for (const [who, cx, cy, busy] of d.goes) { const w = find(who), it = d.lie.find(l => l[0] === cx && l[1] === cy); if (!w || !it) continue; const [x, y] = at(w), [X, Y] = px2([cx, cy]), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.max(2, Math.hypot(dx, dy) / 9 | 0), c = EL[it[3]];
    if (busy) for (let i = 0; i < 10; i++) { const a = i * .628 + (calm ? 0 : time * 3); spr({ w: 4, h: 2 }, X + Math.cos(a) * 15, Y + 6 + Math.sin(a) * 9, { m: 3, z: 1, c, k: 1.8 }); }
    else for (let i = 1; i < n; i++) { const u = (i + (calm ? 0 : time * 2 % 1)) / n; spr({ w: 4, h: 2 }, x + dx * u, y + 6 + dy * u, { m: 3, z: 1, c, k: 1.3 }); } }
  if (st.alive && d.you.length) { const [x, y] = at(me); dress(d.you, x, y, me.face || 1, 34, me.mt >= 1 && st.toys.body && still(), "me"); } };
let was = "", since = 0; const still = () => { const k = me.x + "," + me.y; if (k !== was) { was = k; since = st.turn; } return st.turn > since; };
MORE.acts.piece = f => { const [x, y] = px2(f.at), c = EL[f.e]; if (f.what === "on") { hoop(x, y, 40, 8, .35, c, { n: 36 }); return; } if (f.what === "fix") { hoop(x, y + 5, 18, 12, .4, c, { n: 24 }); return; }
  for (let i = 0; i < (f.torn || f.what === "torn" ? 12 : 6); i++) bit({ x, y: y + 2, h: 14, vx: (i % 6 - 2.5) * 13, vh: 26, g: 70, life: .6, c: i & 1 ? c : [.96, .92, .78], k: 1.3 }); };

// ---- said, where you point
const row = ([k, e, how, left, torn]) => `${torn ? "torn " : ""}${k} of ${e}, ${HOW[how]}${how === "sew" ? "" : `: ${some(left, "more hit")} there and ${k === "wings" ? "they are" : "it is"} off`}`;
MORE.worn = part => { const p = mine()?.you.find(p => SLOT[p[0]] === part); return p ? ` On ${/s$/.test(part) ? "them" : "it"}: ${row(p)}.` : ""; };
MORE.tips.push((cx, cy) => { if ((peek || st.marks).some(m => m[0] === cx && m[1] === cy) || who.some(w => w.x === cx && w.y === cy)) return null; const l = mine()?.lie.find(l => l[0] === cx && l[1] === cy); if (!l) return null; const go = mine().goes.find(g => g[1] === cx && g[2] === cy), w = go && find(go[0]);
  return [`${l[4] ? "Torn " : ""}${l[4] ? l[2] : l[2][0].toUpperCase() + l[2].slice(1)} of ${l[3]}`, `${l[5]}. It goes on your ${SLOT[l[2]]}.${l[4] ? " Torn, it can only be folded on, and another blast ends it." : " A blast tears it."}${w ? ` ${w.name} ${go[3] ? "is putting it on" : "is going for it"}.` : ""}`]; });
MORE.of.push(w => { const o = mine()?.on[w.id], go = mine()?.goes.find(g => g[0] === w.id), l = go && mine().lie.find(l => l[0] === go[1] && l[1] === go[2]); return (o ? ` It has on: ${o.has.map(row).join("; ")}.${o.shut ? " The wings are shut: a hit goes in, and comes out as a cross round it." : ""}` : "") + (l ? ` It is ${go[3] ? "putting on" : "going for"} the ${l[2]} of ${l[3]}.` : ""); });
MORE.help.push(() => ["", "Pieces", "Some of the fallen leave a piece of themselves: felled by a blow it is whole, by a blast it is torn. Step onto it and press E. Folded on, it takes a turn and the first hit there takes it off. Stapled, it takes two turns and 1 matter, holds three hits, and tears off with 3 life. The tailor can sew it on for good. Creatures with room for it go for it too, and stand open while they put it on."]);
}
