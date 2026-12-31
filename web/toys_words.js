"use strict";
// A dark room's own words. The rule is in web/toys/words.py
// They lie there as one long strip, torn off a page and curled at both ends, written on in the colour its keeper strikes with first, and letters rise from it as
// they do from the one asleep. Read, it is a tag that hangs over that keeper, with a picture of what wins it. The tag is gone once the words are said.
{
// what wins it: k ink, r red, o gold. The print of a foot, two eyes over the edge of something, an open eye, an open mouth, a crown
const WINS = {
  lonely: [".kk..kk..", ".kk..kk..", "k..kk..k.", "k.kkkk.k.", "..kkkkk..", ".kkkkkk..", ".kkkkkk..", "..kk.kk.."],
  shy: ["..kkkkk..", ".k.....k.", ".k.k.k.k.", ".k.....k.", "kkkkkkkkk", "rr.rr.rr.", "rr.rr.rr.", "kkkkkkkkk"],
  curious: ["k...k...k", ".k.....k.", "...kkk...", ".kk...kk.", "k..rrr..k", "k..rkr..k", ".kk...kk.", "...kkk..."],
  hungry: [".kkkkkkk.", "kr.r.r.rk", "krrrrrrrk", "krrooorrk", "krrooorrk", "kr.r.r.rk", ".kkkkkkk.", "........."],
  proud: ["k...k...k", "kk.kok.kk", "kokkokkok", "koooooook", "korooorok", "koooooook", "kkkkkkkkk", "........."],
};
const PAPER = R("#7c6748", "#b89c6c", "#e2cc98", "#f6ebc8", "#fffbe8"), K = rgb("#180f26"), INK = { k: rgb("#2a1b38"), r: rgb("#d8463c"), o: rgb("#eea62e") }, CREAM = [1, .92, .74];
MORE.sprites.push(make => {
  for (const el of ELEMENTS) { const own = Alebrijes.skin("", el, "").G; make("ownwords" + el, 32, 19, g => {
    const top = x => 5 + Math.round(2.2 * Math.sin(x / 31 * 6.28));
    for (let x = 4; x < 28; x++) for (let y = 0; y < 10; y++) g.p(x, top(x) + y, y === 9 ? PAPER[1] : y ? PAPER[3] : PAPER[4], .55);
    for (const [x, s] of [[1, 1], [27, -1]]) { const t = top(s > 0 ? 4 : 27); for (let i = 0; i < 4; i++) for (let y = -1; y < 11; y++) g.p(x + i, t + y, PAPER[(s > 0 ? [1, 3, 2, 0] : [0, 2, 3, 1])[i]], .15); }      // where it rolls up again one sees its back
    g.r(7, top(7) + 2, 3, 6, own[2], .7); g.r(9, top(8) + 2, 2, 2, own[2], .7); g.r(9, top(8) + 5, 2, 1, own[2], .7);                // its first letter, large
    for (const [y, words] of [[2, [[13, 4], [18, 3], [22, 4]]], [5, [[13, 2], [16, 6], [23, 2]]]]) for (const [x, n] of words) for (let i = 0; i < n; i++) g.r(x + i, top(x + i) + y, 1, i % 2 ? 1 : 2, INK.k);
    g.outline(K); }); }
  for (const [k, rows] of Object.entries(WINS)) make("owntag" + k, 15, 17, g => { g.r(1, 4, 13, 12, PAPER[3], .4); g.r(1, 4, 13, 1, PAPER[4], .5); g.r(1, 15, 13, 1, PAPER[1], .2); g.r(6, 1, 3, 3, INK.r, .4); rows.forEach((r, y) => [...r].forEach((c, x) => INK[c] && g.p(x + 3, y + 6, INK[c], c === "k" ? 0 : .5))); g.outline(K); });
});
const data = () => st.toys.words;
MORE.toys.words = (d, light) => {
  for (const [cx, cy, e] of d.lie) { const [x, y] = px2([cx, cy]), c = EL[ELEMENTS[e]]; spr("ownwords" + ELEMENTS[e], x, y + 10, { m: 5 }); light(x, y + 4, 12, 78, CREAM, calm ? .75 : .7 + .1 * Math.sin(time * 1.7 + x));
    for (let i = 0; i < 3; i++) { const u = calm ? .3 + i * .2 : (time * .22 + i / 3) % 1; glyph(97 + (cx * 7 + cy * 3 + i * 5 + (calm ? 0 : Math.floor(time * .22 + i / 3))) % 26, x - 8 + i * 8 + 2 * Math.sin(u * 6 + i), y + 4, { m: 6, z: 3 + u * 20, c: c.map(v => v * Math.sin(u * Math.PI)), k: .8 }); } }
  for (const [id, temper, , , left] of d.have) { const w = find(id); if (!w || !(w.asleep || left)) continue; const [x, y] = at(w); spr("owntag" + temper, x + (w.asleep ? 0 : 24), y + 2, { m: 6, z: (w.asleep ? 46 : 50) + (calm ? 0 : Math.round(1.4 * Math.sin(time * 2))) }); }
};
MORE.acts.words = f => { const [x, y] = px2(f.at), w = find(f.b), [X, Y] = w ? at(w) : [x, y]; hoop(X, Y + 4, 24, 7, .5, CREAM, { n: 40 });
  if (f.what === "read") for (let i = 0; i < (calm ? 6 : 16); i++) bit({ x: x + (i % 8 - 4) * 3, y: y + 4, h: 6, vx: (X - x) * .9, vy: (Y - y) * .9, vh: 26, g: 44, life: 1.05, ch: 97 + i * 7 % 26, c: CREAM, k: 1.2 }); };
MORE.tips.unshift((cx, cy) => data()?.lie.some(o => o[0] === cx && o[1] === cy) ? ["Its own words", "Step here while it sleeps, and you know what wins it over. When it wakes it takes them up."] : null);
MORE.of.push(w => { const o = data()?.have.find(o => o[0] === w.id); return !o ? "" : `Its own words: \u201c${o[2].replace(/[.\s]+$/, "")}\u201d. ${o[5] ? o[5] + " " : ""}${w.asleep || o[4] ? o[3] : ""}${o[4] ? ". Said back to it, right beside it, they are one step towards that" : ""}`; });
MORE.help.push(() => ["e", "Its own words", "In some dark rooms a line of the note lies on the floor, as near to its keeper as one can come at a walk. While that one sleeps, step on it: then a tag over it shows what wins it over, and pointing at it says so. Go and get what you need. Once, right beside it when it is awake, you can say the words back: one step towards winning it, never the last."]);
}
