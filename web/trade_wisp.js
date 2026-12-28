"use strict";
// What the Wisp is known for, drawn. See web/trades/wisp.py
// Shut, its two wings are one big face, and four rows of lights on the floor say where it will open on to. Open, the face has split and the seahorse looks out.
{
// single pictures out of its own idle walk, so that a pose can be held: "=7" is the eighth
const { states, frame } = Alebrijes, N = states.i, one = n => "=" + n, SHUT = [7, 8, 8, 10], OPEN = [0, 1, 2, 3, 4, 5], cream = [1, .92, .74];
for (let n = 0; n < N; n++) states[one(n)] = 1;
Alebrijes.frame = (kind, t, q, k) => q[0] === "=" ? frame(kind, +q.slice(1) / N, "i", k) : frame(kind, t, q, k);
const run = (L, rate, w) => one(L[(calm ? 0 : (time + w.seed) * rate | 0) % L.length]);
MORE.trades.wisp = {
  pose(w, q) {
    if (!w.trade) return q;
    const { shut } = w.trade; if (w.shut !== shut) { w.turned = w.shut === undefined ? -9 : time; w.shut = shut; }
    if (!calm && time - w.turned < .16) return one(shut ? 6 : 11);
    return shut ? run(SHUT, w.wind ? 11 : 4, w) : q === "w" || q === "m" || q === "h" ? q : run(OPEN, 7, w);
  },
  draw(w, x, y, light) {
    if (!w.trade) return;
    const { shut, out, n, what } = w.trade, c = EL[what];
    if (shut) for (const [i, j] of out) for (let k = 0; k < 4; k++) { const u = calm ? .7 : .35 + .65 * Math.max(0, Math.sin(time * 5 - k * .9)); spr({ w: 7, h: 5 }, x + i * (17 + k * 6), y + 1 + j * (15 + k * 6), { m: 3, z: 1, c, k: 2.4 * u }); }
    if (n) for (let i = 0; i < 6; i++) { const a = i * 1.047 + (calm ? 0 : time * 2); spr({ w: 4, h: 4 }, x + Math.cos(a) * 20, y + 1 + Math.sin(a) * 6, { m: 3, z: 26, c, k: 1.5 }); }      // it holds more than it could let go of
    if (shut && w.wind) light(x, y + 4, 24, 96, c, .6);
  },
};
// something goes into shut wings: rings close on it, and it says how much
MORE.acts.fold = f => { const [x, y] = px2(f.at), c = ELS[f.what]; for (let i = 0; i < 3; i++) later(i * .06, () => hoop(x, y + 2, 44, 6, .34, c, { n: 44, z: 8 + i * 12 })); cry(f.n + " in", x, y, cream, 48); };
}
