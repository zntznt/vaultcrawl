"use strict";
// The punched roll: along the top a strip of paper, a bar for every mark: where it begins the mark comes down, where it ends it goes off. A crank at
// its end. On the floor a card where each comes down, with what it is and how strong, and in the middle the scale. The rule is web/puzzles/brews.py
{
const PA = { k: "#180f26", c: "#f8edcc", d: "#d9c594", s: "#a98a5c", b: "#e0b050", g: "#a8742c", q: "#7a4f24", r: "#c0478a", v: "#892f72" }, C = Object.fromEntries(Object.entries(PA).map(([k, v]) => [k, rgb(v)]));
const cut = (g, x, y, w, h, c, lo) => { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const e = Math.min(i, w - 1 - i) + Math.min(j, h - 1 - j); if (e > 2) g.p(x + i, y + j, j < 1 || i < 1 ? C.c : j > h - 2 || i > w - 2 ? lo : c, .1); } };
MORE.sprites.push(make => {
  make("pbcard", 30, 29, g => { cut(g, 2, 3, 28, 26, C.k, C.k); cut(g, 0, 0, 28, 26, C.d, C.s); g.r(3, 3, 22, 20, C.c, .12); });
  make("pbstrip", 32, 31, g => { g.r(0, 3, 32, 28, C.k); g.r(0, 0, 32, 28, C.c, .1); g.r(0, 27, 32, 1, C.s); g.r(0, 3, 32, 22, rgb("#2a1c40")); for (let x = 2; x < 32; x += 6) { g.r(x, 1, 2, 1, C.s); g.r(x, 25, 2, 1, C.s); } });
  make("pbbar", 186, 4, g => { g.r(0, 0, 186, 3, [255, 255, 255], 1); g.r(0, 3, 186, 1, [120, 110, 130], .4); }); make("pbtag", 38, 11, g => { g.r(0, 0, 38, 11, C.c, .1); g.r(0, 10, 38, 1, C.s); g.outline(C.k); });
  make("pbdial", 32, 31, g => { const at = (x, y, r, f) => { for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) if (i * i + j * j <= r * r + r * .6) g.p(x + i, y + j, f(i, j), .1); }; at(16, 17, 13, () => C.k); at(15, 14, 14, (i, j) => i + j < -12 ? C.c : i + j > 13 ? C.q : C.b); at(15, 14, 10, (i, j) => i + j < -8 ? C.g : C.c);
    for (let a = 0; a < 12; a++) g.r(Math.round(15 + Math.cos(a * .5236) * 8.5), Math.round(14 + Math.sin(a * .5236) * 8.5), a % 3 ? 1 : 2, a % 3 ? 1 : 2, C.g); });
  for (let f = 0; f < 4; f++) make("pbcrank" + f, 32, 40, g => { g.r(3, 16, 26, 22, C.v); g.r(3, 16, 26, 3, C.r); g.r(3, 16, 2, 22, C.r); g.r(5, 21, 21, 7, C.c); for (let x = 7; x < 25; x += 4) g.r(x, 23 + (x + f * 4) % 3, 2, 2, C.k); g.r(3, 36, 26, 2, C.k);
    const a = f * 1.5708 + .6, X = Math.round(16 + Math.cos(a) * 9), Y = Math.round(12 + Math.sin(a) * 9); for (let i = 0; i <= 9; i++) g.r(Math.round(lerp(15, X, i / 9)), Math.round(lerp(11, Y, i / 9)), 3, 3, i < 2 ? C.c : C.b, .1); g.r(X - 2, Y - 2, 6, 6, C.c, .15); g.r(X + 3, Y - 1, 1, 5, C.s); g.outline(C.k); });
});
const SAY = { string: ["Drawstring", "bwstring"], weight: ["Paperweight", "bwweight"], cup: ["Paper cup", "bwcup"] }, rows = o => [...o.roll].sort((a, b) => a[4] - b[4] || a[4] + a[5] - b[4] - b[5]), end = o => Math.max(...o.roll.map(r => r[4] + r[5])) - 1;
const lent = o => { const left = [...o.left]; return o.kit.map((k, i) => { const j = left.indexOf(k); if (j >= 0) left.splice(j, 1); return [k, [o.at[0] + 5, o.at[1] + 1 + i], !o.beat || j >= 0]; }); };
let spun = 0;
MORE.puzzles.brews = {
  draw(o, light) {
    const [x0, y0] = px2([o.at[0] - 1, o.at[1] - 1]), flat = (s, c, q) => { const [x, y] = px2(c); spr(s, x, y + 16, { m: 5, ...q }); }, now = o.beat - 1, wide = 184 / end(o), left = x0 - 12;
    for (let i = 0; i < 6; i++) flat("pbstrip", [o.at[0] - 1 + i, o.at[1] - 1]);
    // the strip: a column for every beat, a bar for every mark, in the colour of its card
    for (let b = 1; b < end(o); b++) spr({ w: 1, h: 22 }, left + b * wide, y0 + 10, { m: 3, z: 1, c: [.6, .5, .8], k: .35 });
    rows(o).forEach(([, , e, , beat, fuse], i) => { const w = fuse * wide - 3, x = left + (beat - 1) * wide + w / 2 + 1, y = y0 - 9 + (i + .5) * 22 / o.roll.length; spr("pbbar", x, y + 2, { m: 5, w: Math.round(w), c: EL[e], k: .9 }); });
    if (o.beat && !o.done) spr({ w: 3, h: 24 }, left + (now - .5) * wide, y0 + 13, { m: 3, z: 3, c: [1.3, .3, .6], k: 1.5 });
    for (const [x, y, e, n, beat, fuse] of o.roll) { if (x === o.mid[0] && y === o.mid[1]) continue; const [X, Y] = px2([x, y]), past = o.beat && now >= beat + fuse; flat("pbcard", [x, y], { c: past ? [.5, .46, .5] : [1, 1, 1] }); if (o.beat && now >= beat && !past) continue;
      spr("sign" + e, X - 6, Y + 5, { m: 6, z: 1, c: EL[e], k: past ? .4 : 1.1 }); spr("n" + n, X + 6, Y + 9, { m: 6, z: 1, c: EL[e], k: past ? .3 : .8 }); }
    const [mx, my] = px2(o.mid); flat("pbdial", o.mid); if (!o.done) { light(mx, my, 10, 44, [1, .84, .5], .35); [...String(o.want)].forEach((d, i, a) => spr("n" + d, mx + (i - (a.length - 1) / 2) * 11, my + 16, { m: 6, z: 1, c: [1.4, 1.05, .4], k: 1.1 })); if (o.last) { spr("pbtag", mx, my + 16, { m: 6, z: 20, k: .5 }); tagline("was " + o.last, mx, my + 16.1, 22, [.8, .12, .2]); } }
    for (const [x, y, e, n] of o.roll) if (x === o.mid[0] && y === o.mid[1] && !o.beat) { spr("sign" + e, mx - 6, my + 9, { m: 6, z: 14, c: EL[e], k: 1.1 }); spr("n" + n, mx + 7, my + 13, { m: 6, z: 14, c: EL[e], k: .8 }); }
    for (const [k, c, there] of o.done ? [] : lent(o)) { flat("pbcard", c, { c: there ? [.8, .7, .9] : [.4, .38, .44] }); const [x, y] = px2(c); if (there) spr(SAY[k][1], x, y + 7, { m: 5 }); }
    const [cx, cy] = px2(o.crank); spr({ w: 28, h: 7 }, cx, cy + 17, { m: 4 }); spr("pbcrank" + (o.beat && !calm ? (time * 6 | 0) & 3 : (o.beat || spun) & 3), cx, cy + 16); if (!o.done && !o.beat && o.on) tagline("TURN", cx, cy + 16, 46, [1.3, 1.1, .7]);
  },
  tip(o, cx, cy) { const is = c => c[0] === cx && c[1] === cy; if (o.done) return null;
    if (is(o.crank)) return ["The crank", o.beat ? "The roll is running." : "Walk into it, and the roll runs once: every mark comes down when its bar begins, and goes off when it ends."];
    const r = o.roll.find(is); if (is(o.mid)) return [o.word, o.says + (r ? ` A mark comes down here too: ${r[2]} ${r[3]}, on beat ${r[4]}, and goes off ${r[5]} turns later.` : "")];
    if (r) return [`${r[2]} ${r[3]}`, `Comes down on beat ${r[4]}, and goes off ${r[5]} turns later.`];
    if (cy === o.at[1] - 1 && cx < o.crank[0] && cx >= o.at[0] - 1) return ["The roll", `${end(o)} beats, one a turn. A bar for every mark, in its colour: it lies there as long as the bar is.` + (o.beat ? ` This is beat ${o.beat - 1}.` : "")];
    const l = lent(o).find(l => is(l[1])); if (l) return [`${SAY[l[0]][0]}, lent`, l[2] ? (o.beat ? "Press W to set it down." : "Yours while the roll runs. Press W then.") : "Used. Another run brings another."]; },
};
MORE.acts.puzzle = (was => f => { if (f.what !== "crank") return was(f); const [x, y] = px2(f.at); spun++; hoop(x, y + 4, 6, 40, .4, [1, .84, .5], { n: 40 }); })(MORE.acts.puzzle || (() => {}));
}
