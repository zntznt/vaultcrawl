"use strict";
// Dry grass and ice, on the floor. The rule is in web/toys/ground.py, and the numbers fire will have along the way are marks like any other
{
// One flat sheet to a patch, cut with scissors along whatever side has no more of it: one piece for each way it can join (1 up, 2 right, 4 down,
// 8 left). Both papers are darker than any mark that can lie on them.
const SIDES = [[0, -1, 1], [1, 0, 2], [0, 1, 4], [-1, 0, 8]], side = (m, x, y) => Math.min(m & 1 ? 40 : y, m & 2 ? 40 : 31 - x, m & 4 ? 40 : 31 - y, m & 8 ? 40 : x);
const teeth = (m, x, y, deep) => side(m, x, y) - Math.abs((side(m, x, y) === (m & 1 ? 40 : y) || side(m, x, y) === (m & 4 ? 40 : 31 - y) ? x : y) % 8 - 4) * deep / 4;
const sheet = (g, m, r, deep, inner) => { for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) { const e = teeth(m, x, y, deep); if (e < 1) continue;
  const lit = !(m & 1) && y < 16 && e < 2 || !(m & 8) && x < 16 && e < 2, dim = !lit && e < 3 && (!(m & 4) && y > 15 || !(m & 2) && x > 15); g.p(x, y, lit ? r[3] : dim ? r[0] : inner(x, y), .06); } };
MORE.sprites.push(make => {
  const S = TONE.sand, L = TONE.leaf, I = TONE.ice;
  for (let m = 0; m < 16; m++) for (let v = 0; v < 2; v++) {
    // straw: rows of folded blades, each with a lit half and a dark one, leaning the other way in every second tile
    make(`gdgrass${m}_${v}`, 32, 32, g => sheet(g, m, [L[1], L[2], S[1], S[2]], 4, (x, y) => { const row = y >> 3, u = ((v ? 31 - x : x) + row * 5 + (y & 7 ^ 7) / 2) % 11, w = (y & 7) * .55 + 1; return u < w ? S[1] : u < w * 2 ? L[2] : L[1]; }));
    // ice: a thin pale sheet with two folds in it. In its last turn it is cracked through
    make(`gdice${m}_${v}`, 32, 32, g => sheet(g, m, [I[0], I[1], I[2], I[3]], 1, (x, y) => { const fold = (x + 2 * y) % 32, far = (3 * x - y + 64) % 32; if (v && (Math.abs(x - 15 + (y >> 2) % 3 * 3 - 3) < 1.5 || Math.abs(y - 17 + (x >> 2) % 3 * 2) < 1.2)) return I[0]; return fold < 2 ? I[2] : far < 1 ? I[0] : I[1]; }));
  }
  make("gdash", 32, 32, g => { for (const [x, y, w] of [[7, 9, 6], [19, 6, 4], [14, 17, 7], [24, 20, 4], [6, 24, 4], [18, 26, 5]]) { g.r(x, y, w, 3, TONE.soot[1]); g.r(x, y, w, 1, TONE.soot[3]); g.r(x + 1, y + 3, w - 1, 1, TONE.soot[0]); } });
});
// grass that was here and is gone has burnt: its ashes lie there for as long as you are in this world
let had = new Map(), ash = new Map();
const key = (x, y) => x + "," + y, PALE = [.86, .94, .96];
const patch = (name, list, v) => { const on = new Set(list.map(([x, y]) => key(x, y))); for (const c of list) { const [x, y] = c, [X, Y] = px2(c), m = SIDES.reduce((m, [i, j, b]) => m | (on.has(key(x + i, y + j)) ? b : 0), 0); spr(`${name}${m}_${v(c)}`, X, Y + 16, { m: 5 }); } };
const lie = d => {
  if (lie.turn !== st) { lie.turn = st; const now = new Map(d.dry.map(c => [key(...c), c])); for (const [k, c] of had) if (!now.has(k) && st.vis.includes(c[1] * CW + c[0])) ash.set(k, c); had = now; }
  for (const c of ash.values()) { const [X, Y] = px2(c); spr("gdash", X, Y + 16, { m: 5 }); }
  patch("gdgrass", d.dry, ([x, y]) => x + y & 1); patch("gdice", d.ice, c => +(c[2] < 2));
  // where each step onto the ice would leave you: scraps along the way, and four corners where it ends
  for (const [, x, y] of d.to) { const [x0, y0] = px2([st.me.x, st.me.y]), [X, Y] = px2([x, y]), dx = nigh(X - x0, LX), dy = nigh(Y - y0, LY), n = Math.max(1, Math.hypot(dx, dy) / 16 | 0);
    for (let i = 2; i < n; i++) spr({ w: 4, h: 2 }, x0 + dx * i / n, y0 + dy * i / n + 5, { m: 3, c: PALE, k: .45 });
    for (const [i, j] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { spr({ w: 6, h: 2 }, x0 + dx + i * 11, y0 + dy + j * 11 + 1, { m: 3, c: PALE, k: .7 }); spr({ w: 2, h: 6 }, x0 + dx + i * 13, y0 + dy + j * 9 + 3, { m: 3, c: PALE, k: .7 }); } }
};
MORE.toys.ground = lie;
MORE.tips.push((cx, cy) => { const d = st.toys.ground; if (!d) return null; const is = c => c[0] === cx && c[1] === cy, ice = d.ice.find(is);
  if (ice) return ["ice", `Step on it and you slide until it ends. ${ice[2] < 2 ? "It melts after this turn" : `It lies ${ice[2]} more turns`}. Fire melts it.`];
  return d.dry.some(is) ? ["dry grass", "Fire does double in it, and walks through it a tile a turn. Light it from beside it."] : null; });
MORE.help.push(() => ["e", "Fire, water and ice", "Fire does double in dry grass, and walks through it a tile a turn. Light it from beside it, when somebody will still be standing in it. Weeds burn as grass does, once something else has lit them. Cold leaves ice: whoever comes onto it slides until it ends, and you stop short of harm. Frozen water carries no charge."]);
}
