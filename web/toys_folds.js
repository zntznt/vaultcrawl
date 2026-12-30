"use strict";
// Folds: where two rooms whose notes link touch. The rule is in web/toys/folds.py
// A leaf of written paper stands in the wall, closed like a gatefold with a pressed seam. Once open its two halves lie turned back, with a pale edge,
// and between them is the other room: warm if it is lit, blue as night if it is dark.
{
const P = R("#3a2c26", "#8a7454", "#c4ab7c", "#e6d5a8", "#fbf2d6"), INK = rgb("#6d5a48"), DK = rgb("#15101c"), RED = R("#5c1a22", "#b23a3a", "#e8705a");
const W = 30, H = 50, top = x => 4 + Math.abs(x - 14.5) * .42 | 0;      // the sheet has a gable, like a house a child has folded
MORE.sprites.push((make, tri) => {
  const half = (g, side, turn) => {                                       // one half of the gatefold; `turn`ed back it is narrow, and one sees its bare back
    const w = turn ? 7 : 14; for (let i = 0; i < w; i++) { const x = side ? W - 2 - i : 1 + i, lift = turn ? Math.round(i * .7) : 0; for (let y = top(side ? W - 1 - i : i) + (turn ? 4 - lift : 0); y < H - 1 - (turn ? 0 : 0) + 0; y++) {
      let c = ramp(P, (turn ? .5 : .74) - (side ? .16 : 0) - i / w * (turn ? -.35 : .1) + (hash(x >> 1, y >> 1, 41) - .5) * .06, x, y);
      if (!turn && y > 17 && y < H - 6 && (y - 17) % 5 === 0 && i > 2 && i < w - 2 && hash(x >> 1, y, 7) > .2) c = INK;                       // somebody's words
      g.p(x, y, c); } const x0 = side ? W - 2 - i : 1 + i; g.p(x0, top(side ? W - 1 - i : i) + (turn ? 4 - lift : 0), P[4]); } };
  make("foldshut", W, H, g => { half(g, 0, 0); half(g, 1, 0); for (let y = 5; y < H - 1; y++) { g.p(14, y, P[1]); g.p(15, y, y % 3 ? P[4] : P[3]); }
    for (let j = 0; j < 7; j++) for (let i = 0; i < 7; i++) if (Math.hypot(i - 3, j - 3) < 3.6) g.p(11.5 + i, 26 + j, ramp(RED, .85 - (i + j) / 13, i, j)); g.p(14, 28, RED[2]); g.outline(DK); });
  for (const on of [0, 1]) make("foldopen" + on, W, H, g => { const N = on ? R("#5a2a12", "#c8742a", "#ffc868", "#fff3c4") : R("#0a0c1a", "#141a38", "#28346a", "#4a5ea0");
    for (let x = 6; x < W - 6; x++) for (let y = top(x) + 2; y < H - 1; y++) { const d = Math.abs(x - 14.5) / 9; g.p(x, y, ramp(N, .15 + (y / H) * .6 - d * .35 + (hash(x, y, 13) - .5) * .12, x, y), on ? .8 : .28); }
    if (!on) for (const [x, y] of [[12, 16], [17, 21], [14, 11]]) g.p(x, y, N[3], 1);
    half(g, 0, 1); half(g, 1, 1); g.outline(DK); });
});
const all = () => st.toys.folds || [];
MORE.toys.folds = (l, light) => { for (const o of l) { const [x, y] = px2(o.at); spr(o.open ? "foldopen" + (o.dark ? 0 : 1) : "foldshut", x, y + 15, { m: 1 });
  if (o.open) light(x, y - 4, 14, o.dark ? 34 : 56, o.dark ? [.35, .5, 1] : [1.2, .82, .42], o.dark ? .35 : .5); } };
MORE.acts.fold = f => { for (const c of f.at) { const [x, y] = px2(c); hoop(x, y, calm ? 20 : 6, 26, .6, [1.2, .95, .6], { n: 36 }); } };
MORE.tips.unshift((cx, cy) => { const o = all().find(o => o.at[0] === cx && o.at[1] === cy); if (!o) return null;
  return [o.open ? `A fold into ${o.title}` : `A fold, pressed flat`, o.open ? `Two notes that link are one sheet of paper here. Step in and you stand in ${o.title}, ${o.dark ? "which is still dark" : "which is lit"}.` : `On the other side is ${o.title}. It opens for good when either of the two rooms is lit.`]; });
MORE.help.push(() => ["", "Folds", "Notes that link touch, however far apart their rooms lie: a leaf of paper in the wall of each. It opens for good when one of the two rooms is lit. So you can come into a dark room from behind, and out of a bad moment into a lit one."]);
}
