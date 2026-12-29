"use strict";
// Tolling: how it looks, and its sign by the door. The rule is in web/heavy/bell.py
{
// Three cuts of the same card: the bell itself, hung over its square; the band the keeper wears round its feet as long as nothing hurts it; and that band torn in two.
const PALE = [1, .92, .74], RED = [1.25, .42, .3], DUST = [.8, .7, .54], INK = { p: "#f6ebc8", P: "#d5c194", q: "#a98f68", o: "#c79a4b", O: "#8a5a2c", d: "#4c2a22", k: "#1a1016" };
const BELL = ["......kpk......", ".....kpqpk.....", "......kpk......", ".....ppppO.....", "....ppoooOO....", "...ppoooooOO...", "...poooooooO...", "...poooooooO...", "...ppppppppO...", "...poooooooO...", "..ppoooooooOO..", "..poooooooooO..", ".ppoooooooooOO.", "ppppppppppppppO", "poooooooooooooO", ".OOOOOddddOOOOk", "......ppO.....k", "......pOO......", ".......O......."];
const band = tear => Array.from({ length: 17 }, (_, y) => Array.from({ length: 40 }, (_, x) => { const u = (x - 19) / 19, v = (y - 7.5) / 7.5, r = Math.hypot(u, v), d = Math.hypot((x - 20.5) / 19, (y - 9) / 7.5);
  if (tear && Math.abs(x - 19 + (y - 7) * .7 + (y & 1)) < 3.2) return "."; if (r <= 1 && r > .77) return v < -.1 || u < -.72 ? "p" : (x + y) % 7 ? "o" : "O"; return d <= 1 && d > .8 ? "k" : "."; }).join(""));
MORE.sprites.push(make => { for (const [n, rows] of [["tobell", BELL], ["toband", band(0)], ["totorn", band(1)]]) make(n, rows[0].length, rows.length, g => rows.forEach((s, y) => [...s].forEach((c, x) => c !== "." && g.p(x, y, rgb(INK[c]), .22)))); });
// nine cuts in a row, as many of them raised as turns have gone since it struck
const nine = (x, y, n, o = {}) => { for (let i = 0; i < 9; i++) { const up = i < 9 - n, X = x + (i - 4) * 6; spr({ w: 5, h: up ? 9 : 4 }, X + 1, y + 1, { m: 3, z: 1, ...o, c: [.1, .06, .08] }); spr({ w: 4, h: up ? 8 : 3 }, X, y, { m: 3, z: 1, ...o, c: up ? PALE : DUST, k: up ? 1.1 : .5 }); } };
MORE.heavy.bell = {
  draw(o, x, y, ...rest) {                                 // toys_heavy.js spreads `at`, which has a height in it as well: the light is what comes last
    const m = o.more, light = rest.at(-1); if (!m) return;
    if (m.bell) { const [X, Y] = px2(m.bell), near = m.n < 3, sway = calm ? 0 : Math.round(Math.sin(time * (near ? 9 : 2)) * (near ? 3 : 1)); spr("tobell", X + sway, Y + 9, { m: 6, z: 44 }); nine(X, Y + 9, m.n, { z: 68 }); if (near) light(X, Y - 30, 12, 70, PALE, .5); }
    if (o.asleep) return;
    spr(m.held ? "toband" : "totorn", x, y + 12, { w: 58, h: 25, m: 6, z: 1, c: m.held ? [1, 1, 1] : [1.1, .62, .5] });
    let from = [x, y]; for (const c of m.back) { const [X, Y] = px2(c), dx = nigh(X - from[0], LX), dy = nigh(Y - from[1], LY); for (let i = 1; i < 4; i++) spr({ w: 5, h: 2 }, from[0] + dx * i / 4, from[1] + dy * i / 4 + 7, { m: 3, z: 1, c: PALE, k: calm ? .8 : .5 + .5 * Math.max(0, Math.sin(time * 6 - i)) }); from = [X, Y]; }
  },
  door(o, x, y, light) {                                   // dust in rings, one wider with every turn, and lying still for the moment after
    const n = o.out?.n || 9, r = 4 + (9 - n) * 1.5; for (let i = 0; i < 22; i++) { const a = i * .2856 + (i % 3) * .05, k = r + (i % 2) * 2.5; spr({ w: 2 + i % 2, h: 2 }, x + Math.cos(a) * k, y - 3 + Math.sin(a) * k * .55, { m: 3, z: calm || n > 1 ? 1 : 1 + 4 * Math.abs(Math.sin(time * 8 + i)), c: i % 4 ? DUST : PALE, k: .95 }); }
    nine(x, y + 12, n);
  }
};
// while nothing hurts it, its card does not send you to strike it because it has just attacked
const told = tell; tell = () => { told(); for (const o of st.toys.heavy?.list || []) { const p = o.kind === "bell" && o.knows && o.more?.held && $("foes").querySelector(`[data-id="${o.id}"].open > p`); if (p) p.textContent = "Open, and nothing hurts it now"; } };
MORE.acts.toll = f => { const [x, y] = px2(f.at);
  if (f.what === "strike") { hoop(x, y + 4, 4, 40, .6, PALE, { n: 50 }); hoop(x, y + 4, 2, 24, .45, [1, .82, .4], { n: 30 }); shake = Math.max(shake, 3); }
  else if (f.what === "under") hoop(x, y + 5, 34, 18, .35, PALE, { n: 40 });
  else { cry("missed it", x, y, RED, 50); burst(x, y, "", 16, PALE, .7); hoop(x, y + 5, 16, 36, .4, RED, { n: 30 }); } };
}
