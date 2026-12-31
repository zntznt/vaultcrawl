"use strict";
// The promenade: what most ways lead through becomes the street. The ground is laid in web/patterns/street.py, the rule is in web/toys/street.py
// Its paving is each country's own. What makes it a street from afar is a kerb: a row of dressed stones along both sides, across the mouth of every bay and round every square.
{
const paved = (x, y) => S.rows[y]?.[x] === "░", wide = (x, y) => [0, 1, 2].some(j => [0, 1, 2].some(i => [0, 1, 2].every(b => [0, 1, 2].every(a => paved(x - i + a, y - j + b)))));    // a lane is one wide, and never this
const STONE = [198, 190, 172];
const kerb = L => { const on = new Set(); for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) if (paved(x, y) && wide(x, y)) on.add(y * CW + x);
  for (const k of on) { const x = k % CW, y = k / CW | 0, is = (i, j) => on.has((y + j) * CW + x + i); if (is(1, 0) && is(-1, 0) && is(0, 1) && is(0, -1) && is(1, 1) && is(-1, 1) && is(1, -1) && is(-1, -1)) continue;
    for (let v = 0; v < CELL; v++) for (let u = 0; u < CELL; u++) { const l = is(-1, 0) ? 99 : u, r = is(1, 0) ? 99 : 31 - u, a = is(0, -1) ? 99 : v, b = is(0, 1) ? 99 : 31 - v, nook = (i, j, p, q) => is(i, 0) && is(0, j) && !is(i, j) ? Math.max(p, q) : 99;
      const c = Math.min(nook(-1, -1, u, v), nook(1, -1, 31 - u, v), nook(-1, 1, u, 31 - v), nook(1, 1, 31 - u, 31 - v)), e = Math.min(l, r, a, b, c); if (e > 6) continue;
      const X = edgeOf(x) + u, Y = edgeOf(y) + v; if (X < 0 || Y < 0 || X >= PW || Y >= PH) continue; const run = Math.min(l, r) <= Math.min(a, b) ? v : u, s = hash((X - (run === u ? u : 0)) >> 4, (Y - (run === v ? v : 0)) >> 4, run === u ? 601 + (u >> 4) : 603 + (v >> 4));
      const gap = e === 0 || e === 6 || run % 16 === 15, m = gap ? .42 : (e === 1 ? 1.12 : e === 5 ? .78 : .95) + (s - .5) * .16, i = ((Y + PAD) * L.w + X) * 4; for (let n = 0; n < 3; n++) L.a[i + n] = Math.min(255, (gap ? L.a[i + n] : lerp(L.a[i + n] * 1.3, STONE[n], .55)) * m); } } };
const ground = paintGround, painted = PAINTED.floor;
paintGround = (L, M) => { ground(L, M); kerb(L); };
PAINTED.floor = L => { painted(L); kerb(L); };
MORE.tips.push((cx, cy) => (st.toys.street || []).some(([x, y]) => x === cx && y === cy) ? ["The end of a bay", "Behind the wall: you are seen only from before the mouth and slantwise across, and what goes off in the street does not come round the corner."] : null);
MORE.help.push(() => ["", "The street", "Where most ways lead through there is one wide enough to step aside in, with bays in its walls. The two ends of a bay lie behind the wall. Whatever goes by its eyes loses you there and looks where it had you last, and nothing that goes off in the street reaches them. Whatever walks in your footsteps comes round that corner right beside you. Those who live here know all that too."]);
}
