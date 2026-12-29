"use strict";
// The two scales: two trays of folded paper, red and blue as the two halves of the coat, a post between them that leans to the heavier one. The rule is web/puzzles/twins.py
{
const DK = rgb("#0a0d16"), EDGE = rgb("#fff3d2"), GOLD = [1.25, .95, .4], GREY = [.95, .9, .8], BRASS = ["#8a5a1c", "#d9a03c", "#ffdf8c"].map(rgb), SIDES = ["Left", "Right"];
const TRAY = [["#5a1f26", "#8a2f34", "#b8473e", "#e08a4c"], ["#1b3450", "#28567a", "#3a7f9c", "#7cc0b4"]].map(a => a.map(rgb));
MORE.sprites.push(make => { if (!(st.toys.puzzles?.list || []).some(o => o.k === "twins")) return;
  // three tiles by three: the middle one lies flat, and what is round it is folded up, so each side has its own tone and the folds are the edges of the tiles
  TRAY.forEach(([a, b, c, d], k) => make("pztray" + k, 96, 96, g => { for (let y = 0; y < 96; y++) for (let x = 0; x < 96; x++) { const e = Math.min(x, y, 95 - x, 95 - y), slant = Math.min(x + y, 95 - x + y, 95 - y + x, 190 - x - y); if (slant < 14 || e < 2) continue;
    const mid = x > 31 && x < 64 && y > 31 && y < 64, far = Math.max(Math.abs(x - 47.5), Math.abs(y - 47.5)), up = Math.abs(y - 47.5) > Math.abs(x - 47.5), face = mid ? b : up ? y < 48 ? a : c : x < 48 ? a : b, tooth = far > 39 && far < 44 && (((up ? x : y) + 96) % 8) - 4;
    g.p(x, y, slant < 16 || e < 3 ? x + y < 96 ? EDGE : DK : (x % 32 === 0 || y % 32 === 0) && e > 8 ? (x + y & 3) ? face : EDGE : tooth !== false && Math.abs(tooth) <= far - 39 ? d : face, .05); } }));
  for (const lean of [0, 1, 2]) make("pzpost" + lean, 32, 46, g => { const dip = [-1, 0, 1][lean]; g.r(6, 41, 20, 4, BRASS[0]); g.r(6, 41, 20, 1, EDGE); g.r(10, 37, 12, 4, BRASS[1]); g.r(14, 10, 4, 28, BRASS[1]); g.r(14, 10, 1, 28, BRASS[2]);
    for (let x = 2; x < 30; x++) g.r(x, 10 + Math.round((x - 15.5) / 14 * 5) * dip, 1, 3, x < 16 ? TRAY[0][2] : TRAY[1][2], .1);
    for (const [x, s, t] of [[1, -1, TRAY[0]], [23, 1, TRAY[1]]]) { const y = 13 + 5 * s * dip; g.r(x + 3, y, 1, 7, EDGE); for (let j = 0; j < 4; j++) g.r(x + j, y + 7 + j, 8 - 2 * j, 1, j ? t[2] : EDGE, .1); }
    g.r(13, 7, 6, 6, BRASS[2], .2); g.outline(DK); });
  make("pzvoid", 20, 20, g => { for (let i = 0; i < 16; i++) { g.r(1 + i, 2 + i, 3, 2, EDGE, .4); g.r(16 - i, 2 + i, 3, 2, EDGE, .4); } g.outline(DK); }); });      // it counts for nothing: crossed out
const was = new Map(), middle = p => px2(p[4]);
const digits = (n, x, y, c) => [...String(n)].forEach((d, i, a) => spr("n" + d, x + (i - (a.length - 1) / 2) * 12, y, { m: 6, z: 18, c, k: 1.2 }));
MORE.puzzles.twins = {
  draw(o, light) { if (!atlas.S.pztray0) return; const [a, b] = o.reads, id = o.box.join(), old = was.get(id) || o.reads, lean = a > b ? "0" : a < b ? "2" : "1"; was.set(id, o.reads);
    o.pans.forEach((p, k) => { const [x, y] = middle(p), right = o.reads[k] === o.asks, c = right ? GOLD : GREY; spr("pztray" + k, x, y + 48, { m: 5 }); if (right) light(x, y, 10, 90, [1, .8, .4], .5);
      digits(o.reads[k], x - 12, y + 84, c); tagline("of " + o.asks, x + 16, y + 84, 21, c);      // on the near side: the two stand on the far one
      if (right && old[k] !== o.asks) hoop(x, y, 10, 60, .5, GOLD, { n: 60 }); });
    for (const c of [o.beam[0], o.beam[2]]) { const [x, y] = px2(c); spr({ w: 24, h: 8 }, x, y + 18, { m: 4 }); spr("pzpost" + lean, x, y + 16); }
    for (const c of o.void) { const [x, y] = px2(c); spr("pzvoid", x, y + 48.3, { m: 6, z: 36 }); } },
  tip(o, cx, cy) { const k = o.pans.findIndex(p => p.some(c => c[0] === cx && c[1] === cy));
    if (k < 0) return o.beam.some(c => c[0] === cx && c[1] === cy) && !(o.box[0] === cx && o.box[1] === cy) ? [o.word, `The post leans to the side that reads more. ${o.says}`] : null;
    const n = o.n[k], v = o.void.filter(c => o.pans[k].some(p => p[0] === c[0] && p[1] === c[1])).length, kinds = o.kinds[k];
    return [`${SIDES[k]} scale: ${o.reads[k]} of ${o.asks}`, (n ? `${some(n - v, "crystal")} that count${n - v === 1 ? "s" : ""}, ${kinds.length} different${kinds.length ? " (" + kinds.join(", ") + ")" : ""}: ${n - v} times ${kinds.length}.` : "Nothing lies on it.") + (v ? " What is crossed out undoes each other and counts for nothing." : "")]; },
};
}
