"use strict";
// A page without its stamps. Paper screens with gaps in them, in one gap of each a stamp face up on the floor, and at the far end the mat that is home. The rule is web/puzzles/scarf.py
{
const DK = rgb("#0a0d16"), EDGE = rgb("#fff3d2"), INK = [["#8c2430", "#d8463c", "#ff9a6a"], ["#14504e", "#2a9484", "#8fe0c0"], ["#7a4a12", "#dc9a2c", "#ffe08a"]].map(a => a.map(rgb)), LIT = [[1.2, .42, .32], [.4, 1.1, .92], [1.25, .85, .3]];
const SCREEN = [["#b98f5a", "#e2bd80"], ["#a87a52", "#d3a670"]].map(a => a.map(rgb)), BAND = ["#c23e3c", "#1f6f68", "#d99a2e"].map(rgb), PAPER = ["#f3e6c0", "#d8c698", "#b7a47c"].map(rgb), WOOL = ["#f0c04a", "#c88a24", "#b8383a"].map(rgb);
// the three pictures, one a stamp: a fish, a hand, a sun. Nine wide, and drawn twice as big on the floor
const PIC = [["....##...", "#..#####.", "##.##.###", "#########", "##.#####.", "#..####..", "....#...."], ["..#.#.#..", "..#.#.#..", "#.#.#.#..", "#.#####..", "#######..", ".######..", "..####..."], ["#...#...#", ".#.###.#.", "..#####..", "#########", "..#####..", ".#.###.#.", "#...#...#"]];
MORE.sprites.push(make => { if (!(st.toys.puzzles?.list || []).some(o => o.k === "scarf")) return;
  for (const v of [0, 1]) make("pzscreen" + v, 32, 42, g => { for (let x = 0; x < 32; x++) { const n = x >> 3, u = x & 7, up = n & 1 ? 7 - u : u, top = 4 - (up >> 1), foot = 41 - (up >> 1), [a, b] = SCREEN[v], front = n & 1;      // four leaves, folded to and fro: one tone to each
      for (let y = top; y < foot; y++) { const h = y - top, stripe = h > 5 && h < 9 ? BAND[v] : h > 27 && h < 31 ? BAND[2] : null, d = Math.abs(u - 3.5) + Math.abs(h - 18) * .7, cut = d < 3.4 ? BAND[1 - v] : null, c = cut || stripe || (front ? a : b);
        g.p(x, y, h < 1 ? EDGE : front && c !== a ? c.map(q => q * .72) : c, .06); } g.p(x, foot, DK); if (!u) for (let y = top + 1; y < foot; y++) g.p(x, y, front ? c0(SCREEN[v][0]) : EDGE, .05); } for (let y = 3; y < 42; y++) g.p(31, y, DK); });
  PIC.forEach((rows, i) => { const [dk, md, hi] = INK[i];
    make("pzstamp" + i, 32, 32, g => { g.r(3, 5, 28, 26, DK); g.r(1, 3, 28, 26, md); g.r(1, 3, 28, 1, EDGE); g.r(1, 3, 1, 26, EDGE); g.r(4, 6, 22, 20, dk); rows.forEach((r, y) => [...r].forEach((c, x) => c === "#" && g.r(6 + x * 2, 9 + y * 2, 2, 2, hi, .5))); });
    make("pzprint" + i, 13, 11, g => { g.r(1, 1, 11, 9, EDGE, .3); rows.forEach((r, y) => [...r].forEach((c, x) => c === "#" && g.p(2 + x, 2 + y, md, .5))); g.outline(DK); });
    make("pzblank" + i, 13, 11, g => { g.r(1, 1, 11, 9, rgb("#2a2430")); rows.forEach((r, y) => [...r].forEach((c, x) => c === "#" && g.p(2 + x, 2 + y, rgb("#6e6270"), .2))); for (let x = 1; x < 12; x += 2) { g.p(x, 1, EDGE, .3); g.p(x, 9, EDGE, .3); } for (let y = 1; y < 10; y += 2) { g.p(1, y, EDGE, .3); g.p(11, y, EDGE, .3); } g.outline(DK); }); });
  // a loose page is drawn by toys_life.js, but only cut where pages fall from the sky: anywhere else it is this one, a sheet folded once, with nothing on it
  if (S.regions[S.land]?.biome !== "archive") for (let q = 0; q < 3; q++) make("lipage" + q, 24, 20, g => { for (let y = 0; y < 17; y++) for (let x = 0; x < 21; x++) { const X = x + 1 + (q & 1 ? 0 : y >> 3), Y = y + 1 + (x > 10 ? (x - 10) / 5 | 0 : 0) - (x > 10 ? 0 : (10 - x) / 9 | 0);
    g.p(X, Y, !y || !x ? EDGE : x === 10 ? SCREEN[0][0] : y % 4 === 2 && y > 2 && x > 2 && x < 18 && x !== 9 && x !== 11 ? PAPER[2] : PAPER[x > 10 ? 1 : 0], .25); } g.outline(DK); });
  make("pzhome", 32, 32, g => { for (let y = 0; y < 27; y++) for (let x = 0; x < 30; x++) { const u = Math.abs(x - 14.5), e = Math.min(14.5 - u, y, 26 - y), band = (y / 3 | 0) % 4; g.p(x + 1, y + 3, e < 1 && (y < 1 || x < 1) ? EDGE : e < 3 ? WOOL[2] : band === 1 ? WOOL[1] : WOOL[0], .08); }
    for (let y = 0; y < 8; y++) g.r(16 - y - 1, 7 + y, 2 * y + 2, 1, WOOL[2], .2); g.r(10, 15, 12, 10, WOOL[2], .2); g.r(14, 18, 4, 7, EDGE, .3); for (let x = 2; x < 31; x += 3) g.r(x, 30, 1, 2, WOOL[1]); }); });
const c0 = c => c.map(q => q * .62), had = new Map();
MORE.puzzles.scarf = {
  draw(o, light) { if (!atlas.S.pzhome) return;
    const seen = had.get(o.home.join()) || 0, got = o.stamps.filter(s => s[2]).length; had.set(o.home.join(), got);
    { const [x, y] = px2(o.home); spr("pzhome", x, y + 16, { m: 5 }); if (!o.done) light(x, y, 8, 44, [1, .8, .4], .35); }
    o.stamps.forEach(([cx, cy, on], i) => { const [x, y] = px2([cx, cy]); spr("pzstamp" + i, x, y + 16, { m: 5, c: on ? [.5, .48, .5] : [1, 1, 1] }); if (!on) light(x, y, 8, 46, LIT[i], calm ? .5 : .42 + .12 * Math.sin(time * 2.4 + i));
      if (on && got > seen && i === last(o)) { hoop(x, y + 4, 4, 44, .45, LIT[i], { n: 50 }); burst(x, y, "", 16, LIT[i], .9); } });
    for (const c of o.shut) { const [x, y] = px2(c); spr({ w: 32, h: 9 }, x, y + 18, { m: 4 }); spr("pzscreen" + (c[0] + c[1] & 1), x, y + 16); }
    if (o.page && !o.done) { const [x, y] = px2(o.page), n = o.stamps.length; o.stamps.forEach((s, i) => spr((s[2] ? "pzprint" : "pzblank") + i, x + (i - (n - 1) / 2) * 13, y + 17, { m: 6, z: 27 })); }      // what it has, and what it has not, over the page itself
  },
  tip(o, cx, cy) { const at = c => c && c[0] === cx && c[1] === cy, s = o.stamps.find(at), n = o.stamps.length, got = o.stamps.filter(s => s[2]).length;
    if (!o.done && at(o.page)) return [o.word, `It has ${got} of ${n} stamps on it. Nobody can shove a page, and if you step on it you have picked it up. The cord gives another.`];
    if (s) return ["A stamp, face up", s[2] ? "The page has been over this one." : "Whatever is dragged across it is printed. The page has not been here."];
    if (at(o.home)) return ["Home", "This is where the little one with the scarf runs to with the page. What she has let go of here she does not take again."];
    if (o.shut.some(at)) return ["A folding screen", "Nobody gets through, you or anybody else. The gaps are the way."]; },
};
// which of them it was, just now: the one the page lies on, or the nearest to it
const last = o => { if (!o.page) return -1; const far = s => Math.max(Math.abs(s[0] - o.page[0]), Math.abs(s[1] - o.page[1])); return o.stamps.reduce((b, s, i) => s[2] && (b < 0 || far(s) < far(o.stamps[b])) ? i : b, -1); };
}
