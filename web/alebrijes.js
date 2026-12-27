"use strict";
// The creatures, one drawing for each kind, after the alebrijes of Mexico City cartoneria (Pedro Linares and his family) and of the Oaxaca carvers.
// The tradition is theirs and is named with thanks. Nobody's figure is copied. Made in the studio, one kind at a time: change it there, not here.
const Alebrijes = (() => {
// Paper. There is only one thing to draw with: a flat sheet, cut to a shape, lying some pixels in front of another.
// A sheet has one colour. It may be folded (each plane is one tone), printed on, or lifted at one side. Nothing is ever rounded.
// Light comes from the upper left: a cut edge that faces it shows the pale core of the card, and what is in front throws a hard shadow.
const PAPER = (() => {
const rnd = (x, y = 0, s = 0) => { let h = Math.imul(Math.floor(x * 97) | 0, 374761393) + Math.imul(Math.floor(y * 89) | 0, 668265263) + Math.imul(s | 0, 2147383656) | 0; h = Math.imul(h ^ h >>> 13, 1274126177); h = Math.imul(h ^ h >>> 16, 2246822519); return ((h ^ h >>> 13) >>> 0) / 4294967296; };
const mix = (a, b, t) => a + (b - a) * t, lim = (v, a, b) => v < a ? a : v > b ? b : v, hex = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16));
// deep, in shadow, folded away, face, folded to the light, core
const INKS = Object.fromEntries(Object.entries({
  cream: "#3f2c4a #8b7180 #cbb394 #ecdcb4 #f8edcc #fffbe8", kraft: "#2a1829 #58383b #8c5d43 #b98252 #d5a46b #f6deb0", red: "#2c0f2a #681a36 #9a2839 #cd4138 #e66a49 #ffe0bc",
  green: "#0b1a2e #153a46 #1f584e #337c58 #5c9f68 #e6ecc0", moss: "#141c30 #2f4146 #4d6350 #75895c #9ba86e #f2edc4", blue: "#13113a #252e66 #325089 #4775ac #77a3c2 #e2efe0",
  gold: "#381b2c #774325 #b07227 #dfa430 #f3c95a #fff4c8", plum: "#1a0e2e #391f4d #573165 #7d487d #a56c96 #f2d8dc", rose: "#290f36 #581d56 #892f72 #c0478a #e4799f #ffe6de",
  old: "#33253f #604f62 #8d7a78 #ab9a8a #bfae98 #d6c8ab",
  umber: "#1b1024 #352030 #4b2f39 #644041 #7b554a #b98a66",
  night: "#0b0818 #150f28 #20183a #30274f #473c6e #b3a4c4", board: "#201a32 #433d58 #6c6679 #96918f #b8b4aa #f0ecd8", acid: "#16240e #355a18 #5f9a22 #9cd532 #d4f264 #fbffc8", skin: "#3a1a30 #7c4148 #b9705a #e39f78 #f6c59b #fff0d4", ink: "#05040c #0a0818 #0f0c20 #171230 #2a2350 #2a2350",
}).map(([k, v]) => [k, Object.assign(v.split(" ").map(hex), { id: k })]));
const DARK = hex("#130c1c");
class Card {
  constructor(w, h) { const n = w * h; Object.assign(this, { w, h, z: new Float32Array(n).fill(-1e3), t: new Int8Array(n), m: new Array(n), s: new Uint16Array(n), th: new Uint8Array(n), hot: new Uint8Array(n), M: [1, 0, 0, 1, 0, 0], up: 0, no: 0 }); }
  // work inside a frame that is moved, turned, stretched and lifted
  at(x, y, a, f, o = {}) { const M = this.M, up = this.up, sx = o.sx ?? 1, sy = o.sy ?? 1, c = Math.cos(a), s = Math.sin(a), [A, B, C, E, F, G] = M, p = c * sx, q = s * sx, r = -s * sy, u = c * sy; this.M = [A * p + C * q, B * p + E * q, A * r + C * u, B * r + E * u, A * x + C * y + F, B * x + E * y + G]; this.up += o.up ?? 0; f(this); this.M = M; this.up = up; return this; }
  spot(x, y) { const [a, b, c, d, e, f] = this.M; return [a * x + c * y + e, b * x + d * y + f]; }
  // one sheet. P: its outline, or [x, y, w, h]. o.t: tone 0 to 5, or (x, y) => tone; [ink, tone] prints. o.rise: how far it lifts there. o.th: thickness of the board. o.e: 0 for no pale edge
  sheet(P, z, m, o = {}) { if (typeof P[0] === "number") { const [x, y, w, h] = P; P = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]; } const [a, b, c, d, e, f] = this.M, k = a * d - b * c; if (Math.abs(k) < .02) return this; const Q = P.map(p => this.spot(...p)), X = Q.map(p => p[0]), Y = Q.map(p => p[1]), id = o.same ? this.no : ++this.no, holes = (o.holes || []).map(h => h.map(p => this.spot(...p)));
    const inside = (Q, x, y) => { let r = 0; for (let i = 0, j = Q.length - 1; i < Q.length; j = i++) { const [ax, ay] = Q[i], [bx, by] = Q[j]; if (ay > y !== by > y && x < (bx - ax) * (y - ay) / (by - ay) + ax) r ^= 1; } return r; };
    for (let y = Math.max(0, Math.floor(Math.min(...Y))); y <= Math.min(this.h - 1, Math.max(...Y)); y++) for (let x = Math.max(0, Math.floor(Math.min(...X))); x <= Math.min(this.w - 1, Math.max(...X)); x++) { if (!inside(Q, x + .5, y + .5) || holes.some(h => inside(h, x + .5, y + .5))) continue;
      const u = x + .5 - e, v = y + .5 - f, lx = (d * u - c * v) / k, ly = (a * v - b * u) / k; let t = typeof o.t === "function" ? o.t(lx, ly, x, y) : o.t ?? 3, mm = m; if (t == null) continue; if (Array.isArray(t)) { mm = INKS[t[0]] || t[0]; t = t[1]; } const zz = z + this.up + (o.rise ? o.rise(lx, ly) : 0), i = y * this.w + x; if (zz < this.z[i]) continue; this.z[i] = zz; this.t[i] = t; this.m[i] = mm; this.s[i] = id; this.th[i] = o.e === 0 ? 0 : o.th ?? 1; this.hot[i] = o.hot ? 1 : 0; } return this; }
  // ink on whatever sheet is there
  dot(x, y, m, t = 1) { const [X, Y] = this.spot(x, y), a = Math.floor(X), b = Math.floor(Y), i = b * this.w + a; if (a >= 0 && b >= 0 && a < this.w && b < this.h && this.m[i]) { this.m[i] = m; this.t[i] = t; } return this; }
  line(x0, y0, x1, y1, m, t = 1) { const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 1.5) || 1; for (let k = 0; k <= n; k++) this.dot(mix(x0, x1, k / n), mix(y0, y1, k / n), m, t); return this; }
  write(x, y, w, n, m = INKS.plum, t = 2, s = 1, gap = 3) { for (let j = 0; j < n; j++) { const end = w * (j === n - 1 ? .5 + rnd(j, s) * .2 : 1 - rnd(j, s) * .15); let i = 0; while (i < end) { const l = 1 + rnd(i, j, s) * 4 | 0; for (let q = 0; q <= l && i + q < end; q++) this.dot(x + i + q + .5, y + j * gap + .5, m, t); i += l + 2; } } return this; }
  // the light. Returns rgba. drop: the dark side of a thing that stands by itself
  done(o = {}) { const { w, h, z, t, m, s, th } = this, out = new Uint8Array(w * h * 4), wrap = o.tile, at = (x, y) => wrap ? lim(y, 0, h - 1) * w + lim(x, 0, w - 1) : x < 0 || y < 0 || x >= w || y >= h ? -1 : y * w + x, up = (j, i) => j < 0 || !m[j] ? 0 : z[j] - z[i], low = (j, i) => j < 0 ? !wrap : !m[j] || s[j] !== s[i] && z[j] < z[i] - .3;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; if (!m[i]) { if (o.drop !== 0 && [[1, 0], [0, 1], [1, 1]].some(([a, b]) => { const j = at(x - a, y - b); return j >= 0 && m[j] && !this.hot[j]; })) out.set([...DARK, 255], i * 4); continue; }
      let k = t[i], dark = 0; if (!this.hot[i]) { for (let q = 1; q < 12 && !dark; q++) if (up(at(x - q, y - q), i) >= q || q > 1 && up(at(x - q + 1, y - q), i) >= q + .5) dark = 1;
        const n = th[i]; if (n && !dark) { let e = 0; for (let q = 1; q <= n && !e; q++) if (low(at(x, y - q), i)) e = q; if (e) k = n > 2 && e === 2 && (x + (y & 1)) % 3 === 0 ? 2 : 5; else if (low(at(x - 1, y), i)) k = Math.max(k, 4); } if (dark) k = Math.max(0, k - 2); }
      out.set([...m[i][lim(k, 0, 5)], 255], i * 4); } return out; }
}
// ---- cuts used over and over
const bend = (a, b, c, n = 12) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, s = 1 - t; return [s * s * a[0] + 2 * s * t * b[0] + t * t * c[0], s * s * a[1] + 2 * s * t * b[1] + t * t * c[1]]; });
const ring = (x, y, r, n = 14, ry = r) => Array.from({ length: n }, (_, i) => [x + Math.cos(i / n * 6.2832) * r, y + Math.sin(i / n * 6.2832) * ry]);
const along = (P, q) => { const L = P.length - 1, i = lim(Math.floor(q * L), 0, L - 1), f = q * L - i, a = P[i], b = P[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [mix(a[0], b[0], f), mix(a[1], b[1], f), (b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
// a strip, folded once down its length: two planes. w: its width, or [start, end]
const strip = (g, P, w, z, m, o = {}) => { const W = Array.isArray(w) ? w : [w, w], n = P.length - 1, A = [], B = [], C = []; for (let i = 0; i <= n; i++) { const [x, y, a, b] = along(P, i / n), r = mix(W[0], W[1], i / n) / 2; A.push([x - b * r, y + a * r]); B.push([x + b * r, y - a * r]); C.push([x, y]); } const ax = A[n >> 1][0] + A[n >> 1][1] < B[n >> 1][0] + B[n >> 1][1]; if (o.flat) return g.sheet([...A, ...B.reverse()], z, m, o); g.sheet([...A, ...[...C].reverse()], z, m, { ...o, t: ax ? 4 : 2 }); return g.sheet([...B, ...C.reverse()], z, m, { ...o, same: 1, t: ax ? 2 : 4 }); };
// brass goes through two sheets and is bent open behind. Where there is brass, something turns
const brad = (g, x, y, z, r = 1.5) => g.sheet(ring(x, y, r, 8), z, INKS.gold, { t: (u, v) => u + v < x + y ? 4 : 3 });
const tape = (g, x, y, w, a, z, h = 5) => g.at(x, y, a, g => g.sheet([[-w / 2, -h / 2], [-w / 2 + 1, -h / 4], [-w / 2, 0], [-w / 2 + 1, h / 4], [-w / 2, h / 2], [w / 2, h / 2], [w / 2 - 1, h / 4], [w / 2, 0], [w / 2 - 1, -h / 4], [w / 2, -h / 2]], z, INKS.gold, { t: u => Math.abs(u) < 1.5 ? 4 : 3 }));
return { Card, INKS, rnd, mix, lim, bend, ring, along, strip, brad, tape, hex };
})();
const cutout = (w, h, f) => { const g = new PAPER.Card(w, h); f(g); return { w, h, p: g.done() }; };
const BW = 144, BH = 120, TA = Math.PI * 2, { INKS: Z, strip: str, ring: rg, brad: pin, mix: mx, bend: bd } = PAPER, S1 = Math.sin, C1 = Math.cos;
let SHUT = false; const eye = (g, x, y, r, z, iris = Z.blue, o = {}) => { const [a, b] = o.look || [.25, .1], lid = SHUT ? 1 : o.lid ?? .25; g.sheet(rg(x, y, r, 12), z, Z.cream, { t: 5, e: 0 }); for (let i = 0; i < 4; i++) { const k = 2.4 + i * .5; g.line(x + C1(k) * r * .95, y + S1(k) * r * .9, x + C1(k) * r * .6, y + S1(k) * r * .5, Z.red, 3); } g.sheet(rg(x + a * r, y + b * r, r * .6, 10), z + .2, iris, { t: 3, e: 0 }); g.sheet(rg(x + a * r, y + b * r, Math.max(1.2, r * .3 * (o.wide ? .6 : 1)), 8), z + .4, Z.ink, { t: 0, e: 0 }); g.sheet([x + a * r - r * .35, y + b * r - r * .4, 1.6, 1.6], z + .5, Z.cream, { t: 5, e: 0 }); if (lid > 0) g.sheet([...rg(x, y, r + .8, 16).filter(p => p[1] < y - r + lid * 2 * r), ], z + .8, o.skin || Z.plum, { t: 3 }); };
const teeth = (g, x0, y0, x1, y1, n, z, h, s = 0) => { for (let i = 0; i < n; i++) { const a = mx(x0, x1, i / n), b = mx(x0, x1, (i + 1) / n), y = mx(y0, y1, i / n), k = h * (.65 + PAPER.rnd(i, s) * .6); g.sheet([[a, y], [b, mx(y0, y1, (i + 1) / n)], [b - .4, y + k], [a + .4, y + k]], z, Z.cream, { t: i & 1 ? 3 : 4, e: 0 }); } };
const fan = (g, x, y, r, a0, a1, n, z, m, t = [4, 2], ry = 1, r0 = 0) => { for (let i = 0; i < n; i++) { const a = mx(a0, a1, i / n), b = mx(a0, a1, (i + 1) / n), q = r * (i & 1 ? .9 : 1), Q = r * (i & 1 ? 1 : .9), p = (k, d) => [x + C1(k) * d, y + S1(k) * d * ry]; g.sheet([p(a, r0), p(a, q), p(b, Q), p(b, r0)], z, Array.isArray(m[0]) && m.id ? m : m[i % m.length], { t: t[i & 1], e: 0, same: i ? 1 : 0 }); } };
const md = (a, n) => (a % n + n) % n, plain = 3;
const limb = (g, P, w0, w1, z, m, a, b, o = {}) => { const n = o.n || 14; for (let i = 0; i < n; i++) { const p = PAPER.along(P, i / n), q = PAPER.along(P, Math.min(1, (i + 1.15) / n)), r = mx(w0, w1, i / n) / 2, R = mx(w0, w1, (i + 1) / n) / 2, k = i % 3 === 0 ? [a, 4] : i % 3 === 1 && b ? [b, 3] : [m, 3], dk = [k[0], Math.max(1, k[1] - 1)]; g.sheet([[p[0] - p[3] * r, p[1] + p[2] * r], [p[0] + p[3] * r, p[1] - p[2] * r], [q[0] + q[3] * R, q[1] - q[2] * R], [q[0] - q[3] * R, q[1] + q[2] * R]], z + i * .01, m, { t: (x, y) => { const c = (x - p[0]) * -p[3] + (y - p[1]) * p[2]; return (p[2] >= 0 ? c > r * .2 : c < -r * .2) ? dk : k; }, same: i ? 1 : 0 }); } };
// The game's part: the ground colour is its element, and the mark on its skin is the shape of its attack. You can read what it will do before it does it.
// One square each: feet at (32, 60) on 64 x 68, never wider than 46. (g, t, q, k): q: i idle, m walking, w about to strike, h the strike unfolding (t 0 to 1, once), o spent and open, z asleep; k is its skin
const NW = 64, NH = 68, tri = (a, b, c) => [a, b, c];
const HUE = { fire: ["red", "gold", "ink", "gold", "blue"], water: ["blue", "cream", "gold", "rose", "gold"], ice: ["board", "blue", "plum", "blue", "rose"], acid: ["acid", "ink", "plum", "gold", "rose"], light: ["rose", "cream", "gold", "blue", "gold"], charge: ["gold", "ink", "red", "plum", "blue"] };
const MARK = {
  bars: (x, y) => md(x + y * .35, 6) < 2.2 ? 1 : 0, dots: (x, y) => { const r = Math.floor(y / 5), u = md(x + (r & 1) * 2.5, 5), v = md(y, 5); return u < 2 && v < 2 ? 1 : 0; }, rings: (x, y) => { const r = Math.floor(y / 7), u = md(x + (r & 1) * 3.5, 7) - 3, v = md(y, 7) - 3, d = Math.hypot(u, v); return d < .9 ? 2 : d < 2.9 ? 1 : 0; },
  cross: (x, y) => { const r = Math.floor(y / 7), u = Math.floor(md(x + (r & 1) * 3.5, 7)), v = Math.floor(md(y, 7)); return u === 2 && v < 5 || v === 2 && u < 5 ? 1 : 0; }, chequer: (x, y) => Math.floor(x / 3) + Math.floor(y / 3) & 1 ? 1 : 0, wave: (x, y) => { const k = md(y + Math.abs(md(x, 6) - 3), 6); return k < 1.6 ? 1 : k > 3 && k < 4 ? 2 : 0; },
  net: (x, y) => md(x + y, 7) < 1.3 || md(x - y, 7) < 1.3 ? 1 : 0, star: (x, y) => { const r = Math.floor(y / 8), u = Math.floor(md(x + (r & 1) * 4, 8)) - 3, v = Math.floor(md(y, 8)) - 3; return !u && !v ? 2 : (!u || !v || Math.abs(u) === Math.abs(v)) && Math.max(Math.abs(u), Math.abs(v)) < 3 ? 1 : 0; }, spiral: (x, y) => { const d = Math.hypot(x, y), a = Math.atan2(y, x); return md(d - a / TA * 6, 6) < 2.1 ? 1 : 0; } };
const SHAPE = { lance: "bars", beam: "bars", piston: "bars", tread: "bars", vice: "bars", wall: "bars", script: "bars", cross: "cross", saltire: "cross", ripple: "rings", opening: "rings", closing: "rings", sweep: "rings", snare: "rings", flicker: "chequer", verse: "chequer", tiles: "chequer", spiral: "spiral", hours: "spiral", scythe: "spiral", star: "star", tide: "wave", cage: "net" };
// the ground is its element, always, and the marks on it are its attack. Every other part wears inks that belong to its kind alone: the first two of these that are not already on the skin
const TRIM = { scream: "green gold plum rose", coil: "plum gold red cream", charge: "kraft night cream red", veil: "night rose blue gold", grasp: "rose green gold plum", quill: "skin plum blue moss", many: "night gold cream red", legs: "gold rose blue green", fists: "moss skin red night", cage: "plum acid red board", neck: "red cream blue gold", blades: "green skin rose night", eye: "blue cream red plum", beak: "night cream rose moss", heads: "blue gold red rose", ears: "old rose blue night", claw: "red blue gold cream", fan: "green blue gold rose" };
const skinOf = (shape, el, kind) => { let [G, A, B, L, C] = (HUE[el] || HUE.fire).map(n => Z[n]); if (TRIM[kind]) [L, C] = TRIM[kind].split(" ").map(n => Z[n]).filter(m => m !== G && m !== A); return { G, A, B, L, C, m: SHAPE[shape] || "dots", el }; };
// lit: about to strike, the marks light up and go dark in a run along the body
const skin = (k, ox = 0, oy = 0, base = 3, o = {}) => (x, y) => { const T = typeof base === "function" ? base(x, y) : base, v = MARK[k.m](x - ox, y - oy); if (!v) return k.lit !== undefined && k.el === "ice" && !o.dark ? [k.G, Math.min(5, T + 1)] : o.dark ? [Z.night, Math.min(3, T)] : [k.G, T]; if (k.lit !== undefined) { const on = md((x - y) / 20 + k.lit, 1) < .5; if (k.el === "ice") return on ? [Z.blue, 3] : [k.G, 5]; /* cream on grey is no warning: ice goes white and its marks run blue */ return on ? [Z.cream, 5] : [k.G, Math.max(1, T - 1)]; } return v === 2 ? [k.B, 3] : [o.dark ? k.G : k.A, k.A.id === "ink" && !o.dark ? 1 : Math.min(4, T + 1)]; };
// a body as a bent tube, its belly a banded panel of another colour down one side
const tube = (g, P, w0, w1, z, k, o = {}) => { const n = o.n || 16, L = [], R = [], C = []; for (let i = 0; i <= n; i++) { const [x, y, a, b] = PAPER.along(P, i / n), u = i / n, r = (w0.length ? mx(w0[0], w0[1], Math.sin(u * Math.PI)) : mx(w0, w1, u)) / 2; L.push([x + b * r, y - a * r]); R.push([x - b * r, y + a * r]); C.push([x, y, a, b, r]); } const sk = skin(k, o.ox ?? 32, o.oy ?? 34, 3, o), s = o.belly || 0;
  g.sheet([...L, ...R.reverse()], z, k.G, { t: (x, y) => { let j = 0, m = 1e9; for (let i = 0; i <= n; i++) { const d = (C[i][0] - x) ** 2 + (C[i][1] - y) ** 2; if (d < m) { m = d; j = i; } } const [cx, cy, a, b, r] = C[j], c = ((x - cx) * -b + (y - cy) * a) / r; if (s && c * s > .25) return [k.L, j & 1 ? 2 : 4]; const v = sk(x, y); return c * (a >= 0 ? 1 : -1) > .45 ? (Array.isArray(v) ? [v[0], Math.max(1, v[1] - 1)] : v) : v; } });
  if (o.spine) for (let i = o.from || 1; i < n; i += 2) { const [x, y, a, b, r] = C[i], d = o.spine * (.7 + .5 * Math.sin(i / n * Math.PI)); g.sheet([[x + b * r * .8 - a * 2.2, y - a * r * .8 - b * 2.2], [x + b * r * .8 + a * 2.2, y - a * r * .8 + b * 2.2], [x + b * (r + d) - a * 2, y - a * (r + d) - b * 2]], z - .5, k.C, { t: i & 2 ? 4 : 2 }); } return C; };
const hoops = (g, P, w0, w1, z, a, b, n = 9) => limb(g, P, w0, w1, z, a, b, null, { n });
const hand = (g, x, y, a, z, m, s = 5) => { for (const d of [-.75, 0, .75]) str(g, [[x, y], [x + C1(a + d) * s, y + S1(a + d) * s]], [3, 1.6], z, m, { flat: 1, t: d < 0 ? 4 : 3 }); };
const foot = (g, x, y, z, m) => { g.sheet([[x - 3, y - 4], [x + 2, y - 4], [x + 7, y], [x - 4, y]], z, m, { t: 3 }); for (const d of [0, 3]) g.sheet([[x + d, y - 2], [x + d + 2, y - 2], [x + d + 3, y]], z + .2, Z.cream, { t: 5, e: 0 }); };
const fangs = (g, x0, y0, x1, y1, n, h, z) => { for (let i = 0; i < n; i++) { const u = i / n, v = (i + 1) / n; g.sheet([[mx(x0, x1, u), mx(y0, y1, u)], [mx(x0, x1, v), mx(y0, y1, v)], [mx(x0, x1, (u + v) / 2), mx(y0, y1, (u + v) / 2) + h * (i % 3 === 1 ? .7 : 1)]], z, Z.cream, { t: 5, e: 0 }); } };
const viper = (g, P, z, w = 3) => { str(g, P, [w, 2], z, Z.red, { flat: 1, t: 4, e: 0 }); const [x, y, a, b] = PAPER.along(P, .999); for (const d of [-1, 1]) str(g, [[x, y], [x + a * 5 - b * d * 3, y + b * 5 + a * d * 3]], 1.8, z, Z.red, { flat: 1, t: 4, e: 0 }); };
// eyes: whose animal is it?
const EYE = {
  slit(g, x, y, z, m = Z.gold, shut) { if (shut) return g.sheet([x - 3, y, 7, 2], z, Z.ink, { t: 1, e: 0 }); g.sheet([[x - 4, y], [x, y - 3], [x + 4, y - 1], [x + 3, y + 3], [x - 2, y + 3]], z, m, { t: 4, e: 0 }); g.sheet([x - .5, y - 3, 2, 6], z + .2, Z.ink, { t: 0, e: 0 }); g.sheet([[x - 5, y - 4], [x + 5, y - 1], [x + 5, y - 3], [x - 4, y - 6]], z + .4, Z.ink, { t: 1, e: 0 }); },
  bead(g, x, y, z, m = Z.red, shut) { g.sheet(rg(x, y, 3.6, 9), z, m, { t: shut ? 2 : 3, e: 0 }); if (shut) return; g.sheet(rg(x, y, 1.9, 8), z + .2, Z.ink, { t: 0, e: 0 }); g.sheet([x - 2, y - 2, 1.5, 1.5], z + .4, Z.cream, { t: 5, e: 0 }); },
  lamp(g, x, y, z, m = Z.gold, shut) { g.sheet(rg(x, y, 4.6, 10), z, Z.ink, { t: 1, e: 0 }); g.sheet(rg(x, y, 3.6, 10), z + .2, m, { t: shut ? 1 : 4, e: 0 }); if (!shut) g.sheet(rg(x, y, 1.6, 8), z + .4, Z.cream, { t: 5, e: 0 }); },
  almond(g, x, y, z, m = Z.cream, shut) { if (shut) return g.sheet([x - 3, y, 6, 1.6], z, Z.ink, { t: 1, e: 0 }); g.sheet([[x - 4, y], [x, y - 2.4], [x + 4, y], [x, y + 2.4]], z, m, { t: 5, e: 0 }); g.sheet([x - 1, y - 2, 2.4, 3.6], z + .2, Z.ink, { t: 0, e: 0 }); g.sheet([[x - 4, y - 3], [x, y - 5], [x + 4, y - 3], [x, y - 4]], z + .2, Z.ink, { t: 1, e: 0 }); },
  pip(g, x, y, z, m, shut) { g.sheet([x - 1.5, y - 1.5, 3, shut ? 1.4 : 3], z, Z.ink, { t: 0, e: 0 }); if (!shut) g.sheet([x - 1.5, y - 1.5, 1.4, 1.4], z + .2, Z.cream, { t: 5, e: 0 }); },
  comb(g, x, y, z, m, shut) { g.sheet([[x - 3, y - 4], [x + 3, y - 5], [x + 5, y], [x + 1, y + 4], [x - 4, y + 2]], z, Z.ink, { e: 0, t: (a, b) => Math.floor(a / 2) + Math.floor(b / 2) & 1 && !shut ? [m || Z.red, 4] : 2 }); } };
const st3 = (t, q) => ({ w: S1(t * TA), v: C1(t * TA), up: q === "w", hit: q === "h", zz: q === "z", go: q === "m", open: q === "o", j: q === "w" ? S1(t * TA * 2) : 0 });
// each creature lives in its own file, kinds/NAME.js. FIT: tuck shifts it sideways so its weight stands on the middle of its square, wide and tall scale it about its feet
const NAHUI = {}, FIT = {}, STATES = { i: 12, m: 8, w: 8, h: 5, o: 6, z: 4 };
const nahui = (n, t, q, k) => { const F = FIT[n]; return cutout(NW, NH, g => g.at(32 + F.tuck, 60, 0, g => g.at(-32, -60, 0, g => NAHUI[n](g, t, q, q === "w" ? { ...k, lit: t } : k)), { sx: F.wide, sy: F.tall })); };
// the card it stands on: four folded corners, exactly the size of its square, in the colour of its element
const stand4 = k => cutout(32, 32, g => { for (const [a, b] of [[0, 0], [1, 0], [0, 1], [1, 1]]) { const x = a * 32, y = b * 32, p = a ? -1 : 1, r = b ? -1 : 1; g.sheet([[x, y], [x + p * 11, y], [x, y + r * 11]], 1, k.G, { t: a + b === 0 ? 4 : a + b === 1 ? 3 : 2 }); g.sheet([[x + p * 3, y + r * 3], [x + p * 7, y + r * 3], [x + p * 3, y + r * 7]], 2, k.A, { t: 3, e: 0 }); } });
// the beak. Ibis, snail and squirrel. It writes on the floor with the front of its face and does not care for interruptions
{
// a pose is a handful of points; between two poses everything travels at its own speed. S shell and its turn, H head, B bend of the beak, T its tip, N neck, A tail, F near and far foot, lid 0 open to 1 shut, P pupil, sn the snail's head from the shell's middle, out how far it has come out
const go = (a, b, u) => typeof a === "number" ? mx(a, b, u) : Array.isArray(a) ? a.map((v, i) => go(v, b[i], u)) : Object.fromEntries(Object.keys(a).map(n => [n, go(a[n], b[n], u)]));
const WRITE = { S: [24, 34, 0], H: [40, 18], B: [57, 16], T: [51, 59], N: [[27, 40], [37, 38], [38, 28]], A: [[20, 45], [14, 34], [18.5, 19], [14.5, 9]], F: [[36, 60], [24, 60]], lid: .5, P: [1.4, 1.8], sn: [1, -21], out: 1 },
  LOOK = { ...WRITE, S: [23, 35, -.08], H: [36, 14], B: [50, 9], T: [53, 34], N: [[25, 41], [36, 39], [32, 26]], A: [[20, 45], [14, 34], [17, 19], [18.5, 7]], lid: .6, P: [2, .8], sn: [1, -13], out: 0 },
  WALK = { ...WRITE, S: [24, 33, .05], H: [39, 17], B: [54, 15], T: [52, 48], N: [[27, 38], [37, 36], [37, 27]] },
  RAISE = { S: [28, 34, -.3], H: [44, 17], B: [25, 20], T: [13, 4], N: [[29, 40], [43, 40], [49, 27]], A: [[22, 40], [18, 47], [16, 44], [13, 36]], F: [[36, 57], [27, 57]], lid: .2, P: [2, 1], sn: [-2, -10], out: 0 },
  SLASH = { S: [21, 39, .35], H: [36, 29], B: [56, 27], T: [57, 58], N: [[23, 46], [32, 45], [31, 36]], A: [[16, 44], [12, 34], [15, 24], [9, 16]], F: [[37, 60], [12, 59]], lid: .15, P: [2, 1.6], sn: [2, -16], out: .4 },
  STUCK = { S: [27, 29, .7], H: [44, 29], B: [53, 43], T: [40, 58], N: [[25, 37], [36, 42], [38, 30]], A: [[19, 28], [16, 20], [17, 13], [11, 8]], F: [[30, 53], [19, 52]], lid: 0, P: [0, 0], sn: [5, -17], out: 1 },
  SLEEP = { S: [28, 46, .1], H: [40, 48], B: [48, 50], T: [53, 58], N: [[26, 54], [38, 56], [40, 50]], A: [[17, 55], [13, 38], [29, 30], [43, 48]], F: [[33, 60], [26, 60]], lid: 1, P: [0, 0], sn: [0, -23], out: 1 };
const curve = (P, n = 14) => Array.from({ length: n + 1 }, (_, i) => { const u = i / n * (P.length - 1), j = Math.min(P.length - 2, Math.floor(u)), f = u - j, q = m => P[Math.max(0, Math.min(P.length - 1, m))]; return [0, 1].map(c => { const a = q(j - 1)[c], b = q(j)[c], d = q(j + 1)[c], e = q(j + 2)[c]; return b + .5 * f * (d - a + f * (2 * a - 5 * b + 4 * d - e + f * (3 * (b - d) + e - a))); }); });
// the shell: one whorl laid inside the next, ribs across it. The ribs are the skin
const R = 13.6, STEP = 4.3, OFF = .06, turn = (x, y) => md(Math.atan2(y, x) / TA + OFF, 1);
const shell = (g, k, z) => { const sk = [1, 2, 3, 4].map(T => skin(k, 0, 0, T)), out = []; for (let i = 0; i <= 30; i++) { const v = i / 30, r = R - STEP * v, a = (v - OFF) * TA; out.push([C1(a) * r, S1(a) * r]); }
  g.sheet(out, z, k.G, { t: (x, y) => { const r = Math.hypot(x, y), v = turn(x, y), n = (R - r) / STEP - v, w = Math.floor(n), T = x + y < -4 ? 4 : x + y > 8 ? 2 : 3; if (w > 0 && (n - w) * STEP < 1.5) return [k.L, 2]; return w > 0 ? [k.G, T] : sk[T - 1](v * 60, r); } }); };
// the plume: a dark fold with frost on its outer hairs
const plume = (g, k, P, z, w, flip = 1) => { const C = curve(P, 10), at = i => PAPER.along(C, i / 10), wd = i => w * [.35, .55, .75, .9, 1, 1.05, 1.1, 1.15, 1.05, .75, .2][i], side = (i, s, e = 0) => { const [x, y, a, b] = at(i); return [x + b * s * (wd(i) + e), y - a * s * (wd(i) + e)]; };
  for (let i = 2; i < 10; i += 2) { const p = side(i - 1, -flip, -2), q = side(i + 1, -flip, -2), [x, y, a, b] = at(Math.min(10, i + 1)), e = side(Math.min(10, i + 1), -flip, 2); g.sheet([p, [e[0] + a * 2, e[1] + b * 2], q], z - .2 + i * .01, k.C, { t: i & 2 ? 4 : 3 }); }
  const I = [...Array(11).keys()]; g.sheet([...I.map(i => side(i, 1)), ...I.map(i => C[i]).reverse()], z, k.L, { t: 4 }); g.sheet([...I.map(i => side(i, -1)), ...I.map(i => C[i]).reverse()], z, k.L, { t: 3, same: 1 }); };
// a wader's leg: the joint you take for a knee is its heel, and bends backwards
const leg = (g, k, hip, f, z, t, lift, straight) => { const dx = f[0] - hip[0], dy = f[1] - hip[1], d = Math.hypot(dx, dy) || 1, b = Math.sqrt(Math.max(3, 110 - d * d / 4)) * (straight ? .25 : 1), K = [hip[0] + dx * .45 - dy / d * b, hip[1] + dy * .45 + dx / d * b]; str(g, [hip, K, [f[0], f[1] - 1]], [4, 2.4], z, k.C, { flat: 1, t }); const p = lift; for (const [a, l] of [[-.1 + p, 6], [.12 + p, 4], [Math.PI - .1 + p, 3]]) str(g, [[f[0], f[1] - 1.2], [f[0] + C1(a) * l, f[1] - 1.2 + S1(a) * l]], [2.6, 2], z + .1, k.C, { flat: 1, t: t + (l > 6 ? 1 : 0) }); };
const snail = (g, k, x, y, n, out, look, z, wob, shut) => { const X = x + n[0], Y = y + n[1]; if (out > .15) str(g, bd([x - 1, y - 9], [x - 3, y + n[1] * .7], [X + 1, Y], 6), [8, 5], z, k.G); g.sheet(rg(X + 1, Y, 3.4, 8), z + .1, k.G, { t: 4 }); for (const s of [-1, 1]) { const ex = X + .5 + s * 2.6 + look * out, ey = Y - 3 - 2.5 * out - s * (out + wob); str(g, [[X + s, Y], [ex, ey + 1]], 2, z + .2, k.G, { flat: 1, t: 3, e: 0 }); g.sheet([ex - 2, ey - 2, 4, 4], z + .5, Z.cream, { t: 5, e: 0 }); g.sheet([ex - 1 + look, ey - (shut ? -1 : 1), 2, shut ? 1 : 2], z + .6, Z.ink, { t: 0, e: 0 }); } };
FIT.beak = { tuck: 0, wide: 1, tall: 1 };
NAHUI.beak = function (g, t, q, k) { const f = Math.round(t * STATES[q]), s = S1(t * TA), c = C1(t * TA); let p, lift = [0, 0], look = 1, wob = 0, load = 0, ink = 0;
  if (q === "i") { const L = [0, 0, 0, 0, 0, .15, .85, 1.08, 1, 1, .5, .1][f], tip = [[-3, 0], [0, -3], [1.5, 0], [-2, 0], [0, -3], [2, -1]][f] || [0, 0]; p = go(WRITE, LOOK, L); p.T = [p.T[0] + tip[0], p.T[1] + tip[1]]; p.H[0] += tip[0] * .3; p.H[1] += tip[1] * .3; p.out = [.6, .9, 1, 1, 1, 1, .5, 0, 0, 0, .1, .3][f]; p.sn = go(LOOK.sn, WRITE.sn, p.out); p.A[3][0] += [0, 1, 2, 1, 0, 1, 2, 0, -2, -1, 0, 0][f]; if (f === 9) p.lid = .95; wob = f & 1; }
  else if (q === "m") { p = go(WALK, WALK, 0); [0, 1].forEach(i => { const a = md(t + i * .5, 1), u = a < .5 ? a * 2 : (a - .5) * 2, x = a < .5 ? mx(7, -8, u) : mx(-8, 7, u); p.F[i] = [30 + x, 60 - (a < .5 ? 0 : S1(u * Math.PI) * 11)]; lift[i] = a < .5 ? 0 : S1(u * Math.PI) * 1.1; }); const b = C1(t * TA * 2); p.S[1] += b; p.S[2] = b * .06; p.H[0] += b * 1.6; p.T[0] += -b * 1.5; p.T[1] += b * 2; p.B[0] += b; p.A[2][0] += b * .5; p.A[3][0] += 1 - S1(t * TA * 2) * 2; wob = b; }
  else if (q === "w") { const j = f & 1 ? 1 : -1; p = go(RAISE, RAISE, 0); p.T[0] += j * .8; p.T[1] += f % 4 === 1 ? 1 : 0; p.H[0] += j * .4; p.A[3][1] += j * 1.5; load = 1 + (f % 4) * .25; lift = [.75, .75]; wob = j; }
  else if (q === "h") { p = [SLASH, go(SLASH, SLASH, 0), go(SLASH, WRITE, .2), go(SLASH, WRITE, .55), go(SLASH, WRITE, .88)][f]; if (f === 1) { p.T = [59, 54]; p.H[0] += 3; p.H[1] += 2; p.B[1] += 3; p.S[2] = .4; } ink = [24, 14, 30, 46, 0][f]; load = f < 2 ? 1 : 0; }
  else if (q === "o") { p = go(STUCK, STUCK, 0); p.S[0] += s; p.S[2] += s * .12; p.H[0] += s * .6; p.B[0] += s * 2; p.F = [[27 + s * 5, 50 - c * 4], [16 - s * 5, 48 + c * 4]]; lift = [.9 + s * .5, .9 - s * .5]; p.P = [c * 2, s * 2]; p.A[3] = [27 + c * 2, 11 + s * 2]; wob = c * 1.5; look = c > 0 ? 1 : -1; }
  else { p = go(SLEEP, SLEEP, 0); const b = [0, 1, 1, 0][f]; p.S[1] -= b * .6; p.A[1][1] -= b; p.A[2][1] -= b; look = [1, 1, -1, -1][f]; wob = [0, 1, 0, -1][f]; }
  const [sx, sy, sa] = p.S, H = p.H, zz = q === "z", d = Math.hypot(p.B[0] - H[0], p.B[1] - H[1]) || 1, ux = (p.B[0] - H[0]) / d, uy = (p.B[1] - H[1]) / d, back = ux < 0 ? -1 : 1;
  if (ink) g.sheet([ink, 59, Math.max(4, p.T[0] - ink), 2], .1, k.G, { t: 4, e: 0 });
  plume(g, k, p.A, zz ? 9 : 2, zz ? 6 : 5.4, -1);
  const hipA = sa * (q === "o" ? 1 : 0), hip = [sx + 2 - S1(hipA) * 9, sy + 9 * C1(hipA)]; if (!zz) { leg(g, k, [hip[0] - 2, hip[1]], p.F[1], 1, 2, lift[1], q === "w"); leg(g, k, [hip[0] + 3, hip[1]], p.F[0], 6.5, 3, lift[0], q === "w"); } else for (const x of [30, 38]) str(g, [[x, 59], [x + 6, 59]], 2.4, 7, k.C, { flat: 1, t: 3 });
  str(g, curve([...p.N, H], 12), [14, 5.5], 4, k.L);
  if (!zz) str(g, bd([sx + 4, sy - 10], [sx + 16, sy - 3], [sx + 12, sy + 9], 8), 2.6, 5.5, k.C, { flat: 1, t: 3 });
  g.at(sx, sy, sa, g => shell(g, k, 6));
  snail(g, k, sx, sy, p.sn, p.out, look, zz ? 8.6 : 5, wob, zz && f === 1);
  // the head, and the pen
  const b0 = [H[0] + ux * 3, H[1] + uy * 3], bill = bd(b0, p.B, p.T, 14); str(g, bill, [7.5, 2.4], 8, k.C); const tip = bill.slice(-3); str(g, tip, [3.8, 3], 8.3, load ? k.G : k.L, { flat: 1, t: load ? 4 : 1, e: 0 }); if (load && q === "w") g.sheet(rg(p.T[0], p.T[1] + 2, 2 + load * .6, 8), 8.4, k.G, { t: 4 });
  g.sheet(rg(H[0], H[1], 6.6, 12), 9 - (zz ? 1 : 0), k.L, { t: (x, y) => x + y < H[0] + H[1] ? 4 : 3 });
  if (!zz) { const [x, y] = H; g.sheet(rg(x, y, 4.8, 12), 10, Z.cream, { t: 5, e: 0 }); g.sheet([x + p.P[0] - 1.5, y + p.P[1] - 1.5, 3, 3], 10.2, Z.ink, { t: 0, e: 0 }); const e = mx(-4.5, 4, p.lid), L = [[x - 6, y + e - 1.6]]; for (let i = 0; i <= 8; i++) L.push([x - C1(i / 8 * Math.PI) * 6, y - S1(i / 8 * Math.PI) * 6.4]); L.push([x + 6.4, y + e + 1.4]); if (p.lid > .1) g.sheet(L, 10.4, k.G, { t: 3 }); } };
}
// the blades. A mantis with a stag's antlers and a heron's neck, legs and patience. Two scythes held together in prayer, until the gate opens
{
FIT.blades = { tuck: 0, wide: 1, tall: 1 };
const go = (a, b, u) => typeof a === "number" ? mx(a, b, u) : Array.isArray(a) ? a.map((v, i) => go(v, b[i], u)) : Object.fromEntries(Object.keys(a).map(n => [n, go(a[n], b[n], u)])), cub = (a, b, c, d, n = 10) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, s = 1 - t, p = j => s * s * s * a[j] + 3 * s * s * t * b[j] + 3 * s * t * t * c[j] + t * t * t * d[j]; return [p(0), p(1)]; });
// a pose. body: tail, belly, hip, chest. neck: its two bends. head, and each blade: its root, its turn, and which way it is curved (1 or -1, less when the card is turned from us).
// feet. bud: how far the antlers are in flower. ant: how wide they stand, wind: how far they are blown back
const POSE = {
  i: { body: [[12, 37], [14, 53], [26, 48], [30, 40]], neck: [[32, 31], [15, 36]], head: [22, 21, 0], near: [47.5, 45, -.02, .85], far: [37, 44, .1, .6], feet: [[25, 60], [35, 60]], bud: 0, ant: 0, wind: 0 },
  w: { body: [[11, 55], [13, 44], [26, 46], [32, 39]], neck: [[35, 33], [28, 34]], head: [32, 27, 0], near: [43.5, 37, .3, .95], far: [20, 37, -.3, -.95], feet: [[21, 60], [43, 60]], bud: 1, ant: -.2, wind: 0 },
  h: { body: [[11, 38], [11, 54], [21, 49], [26, 41]], neck: [[30, 36], [28, 36]], head: [36, 33, .1], near: [28, 43, 1.5, -1], far: [38, 45, -1.3, -.8], feet: [[13, 60], [43, 60]], bud: 1, ant: 0, wind: -.7 },
  k: { body: [[9, 32], [10, 50], [25, 47], [31, 40]], neck: [[35, 34], [34, 33]], head: [40, 32, .3], near: [35, 41, 2.25, -1], far: [32, 45, -1.1, -.8], feet: [[14, 60], [42, 60]], bud: .8, ant: 0, wind: .35 },
  o: { body: [[11, 48], [15, 56], [28, 53], [31, 42]], neck: [[31, 32], [22, 32]], head: [28, 23, -.2], near: [50, 37, -1.35, 1], far: [13, 41, 1.4, 1], feet: [[19, 60], [47, 60]], bud: .5, ant: .3, wind: 0 },
  z: { body: [[11, 42], [14, 56], [28, 53], [33, 48]], neck: [[38, 42], [28, 42]], head: [26, 44, -.2], near: [49, 56, -1.12, 1], far: [48, 53, -.95, 1], feet: [[25, 60], [40, 60]], bud: 0, ant: 0, wind: 0 } };
const CUT = [...bd([3, 3], [16, -13], [-3, -31], 14), ...bd([-3, -31], [2, -13], [-3, 2], 12).map((p, i) => i & 1 || i > 10 ? p : i ? [p[0] - 3, p[1] + 2] : p)];
const blade = (g, [x, y, a, f], z, k, dim, rise) => g.at(x, y, a, g => { g.sheet(CUT, z, Z.cream, { rise, t: (u, v) => { const q = (v + 31) / 34, s = 1 - q, edge = s * s * -3 + 2 * s * q * 16 + q * q * 3; return edge - u < 2.6 ? [k.C, dim ? 2 : 3] : dim ? 3 : 4; } }); g.sheet(rg(0, 1, 3.2, 8), z + .5, k.L, { t: dim ? 2 : 4 }); }, { sx: f });
// a mantis' eye: a cut stone, and a dark spot that seems to look at you from wherever you stand. After dark the whole eye goes dark
const facet = (g, x, y, d, z, spot, r, dark) => { const P = [[-3, -4], [1, -5], [5, -2], [4, 3], [0, 5], [-4, 2]]; P.forEach((p, i) => { const n = P[(i + 1) % 6]; g.sheet([[x, y], [x + p[0] * d, y + p[1]], [x + n[0] * d, y + n[1]]], z, dark ? Z.night : Z.rose, { t: dark ? 2 + (i & 1) : [5, 3, 2, 1, 2, 4][d > 0 ? i : (6 - i) % 6], e: 0 }); }); if (!dark) g.sheet(rg(x + spot[0], y + spot[1], r, 8), z + .2, Z.ink, { t: 0, e: 0 }); };
const bud = (g, x, y, z, k, o) => { if (o < .3) return g.sheet([[x - 2, y], [x, y - 3], [x + 2, y], [x, y + 2]], z, k.L, { t: 4, e: 0 }); const r = 1.5 + o * 1.3; for (let i = 0; i < 5; i++) { const a = i / 5 * TA - 1.57; g.sheet(rg(x + C1(a) * r * .75, y + S1(a) * r * .75, r * .62, 6), z, Z.rose, { t: i < 1 || i > 3 ? 4 : 3, e: 0 }); } g.sheet([x - 1, y - 1, 2, 2], z + .3, Z.cream, { t: 5, e: 0 }); };
NAHUI.blades = function (g, t, q, k) { const { w, v, j, up, hit, zz, open, go: walk } = st3(t, q), bell = (c, d) => Math.max(0, 1 - Math.abs(t - c) / d);
    let p = hit ? t < .15 ? POSE.h : t < .35 ? POSE.k : go(POSE.k, POSE.i, [.15, .86, .95][Math.min(2, Math.round(t * 5) - 2)]) : go(POSE[up ? "w" : open ? "o" : zz ? "z" : "i"], POSE.i, 0), twig = 0, spot = [1, 0], lift = [0, 0]; const near = p.near, far = p.far; if (hit && t > .35 && t < .5) near[0] -= 6;
    // idle: one slow bow. Then a twig looks round, opens its bud a little, and thinks better of it
    if (q === "i") { const b = Math.min(1, bell(.38, .32) * 1.6); p.head[1] += b * 6; p.head[2] = b * .14; p.neck[1][0] -= b * 2; twig = bell(.84, .14); spot = [1 + twig, b * 1.5 - twig * 1.5]; }
    // walking: a heron's stalk. The foot comes up high and slow, the head stays where it was and then catches up
    if (walk) { for (const i of [0, 1]) { const c = md(t + i * .5, 1); p.feet[i][0] = 30 + (c < .55 ? mx(8, -7, c / .55) : mx(-7, 8, (c - .55) / .45)); lift[i] = c < .55 ? 0 : S1((c - .55) / .45 * Math.PI) * 9; } const c = md(t * 2, 1), h = c < .7 ? mx(2.4, -.4, c / .7) : mx(-.4, 2.4, (c - .7) / .3), y = Math.abs(w); for (const b of p.body) b[1] -= y * 1.5; p.head[0] += h; p.neck[1][0] += h; near[2] += S1(t * TA * 2 - 1) * .03; far[2] += S1(t * TA * 2 - 1.6) * .05; near[1] -= y; far[1] -= y; }
    if (up) { near[2] += j * .04; far[2] -= j * .04; near[1] += j * .7; far[1] += j * .7; p.head[1] -= j * .6; spot = [0, 0]; }
    // spent: after you. No, please, after you
    if (open) { near[0] += w * 1.5; near[1] -= w; far[0] += w * 1.2; far[1] += w * 1.5; p.head[0] += w * 1.5; p.head[2] += v * .14; spot = [w * 1.4, 2]; }
    if (zz) { const b = w; near[2] += b * .04; far[2] += b * .06; p.body[1][1] -= b; p.head[1] -= b * .8; }
    const S = p.body[3];
    if (!zz) for (const i of [0, 1]) { const [fx, fy] = p.feet[i], y = fy - lift[i], T = i ? 3 : 2, z = i ? 4.5 : 1, hx = p.body[2][0] + i * 2 - 1, hy = p.body[2][1], kx = mx(hx, fx, .5) - 4, ky = mx(hy, y, .55); str(g, [[hx, hy], [kx, ky], [fx, y - 1]], [3, 2.2], z, k.L, { flat: 1, t: T, e: 0 }); g.sheet([[fx - 4, y], [fx - 1, y - 2], [fx + 1, y - 2], [fx + 5, y + (lift[i] > 2 ? 2 : 0)]], z + .1, k.L, { t: T, e: 0 }); }
    for (const [b, z, s] of [[far, open ? 6.4 : 2, -2], [near, open ? 6.6 : 10, 1]]) { const A = [S[0] + s, S[1] + 2]; str(g, bd(A, [mx(A[0], b[0], .5), Math.max(A[1], b[1]) + 4], [b[0], b[1]], 6), [5, 3.4], open ? 5.5 : z, k.L, { t: 3 }); blade(g, b, b === far && !(hit && t < .5) && !zz && !open ? 7.5 : z + 1, k, b === far, open && b === far ? (x, y) => y < -15 ? 1 : 0 : null); }
    // the abdomen: the marks go out from the hip, so they lie round it like rings
    tube(g, cub(...p.body), [4, 16], 0, 5, k, { ox: S[0] + 1, oy: S[1] + 3 }); const [tl, bl] = p.body; g.at(...tl, Math.atan2(tl[1] - bl[1], tl[0] - bl[0]), g => g.sheet([[-2, -3.4], [1, -3], [6, 0], [1, 3], [-2, 3.4]], 5.5, k.C, { t: (x, y) => y > 0 ? 2 : 4 }));
    const N = cub([S[0], S[1] + 1], p.neck[0], p.neck[1], [p.head[0] - 2, p.head[1] + 2]); str(g, N, [6, 4], 6, k.L, { t: 3 }); for (const u of [.04, .5]) { const [x, y, a, b] = PAPER.along(N, u), r = u < .1 ? 3.6 : 2.4; str(g, [[x - b * r, y + a * r], [x + b * r, y - a * r]], 2.4, 6.2, k.C, { flat: 1, t: 3, e: 0 }); }
    g.at(...p.head, g => { for (const d of [-1, 1]) { const e = d > 0 ? twig : 0; g.at(d * 3.5, -4, d * p.ant + p.wind, g => { str(g, bd([0, 1], [d * 7, -4], [d * 4.5, -11 - p.bud * 2], 7), [3.2, 2.2], 7, k.C, { flat: 1, t: d < 0 ? 4 : 3 }); str(g, [[d * 4, -4], [d * (9 - e), -7 - e * 4]], 2.4, 7, k.C, { flat: 1, t: 3 }); bud(g, d * 4, -11 - p.bud * 3, 7.5, k, p.bud); bud(g, d * (9.5 - e), -8 - e * 4, 7.6, k, Math.max(p.bud, e > .7 ? .4 : 0)); }); }
      g.sheet([[-6, -5], [6, -5], [6, -1], [4, 4], [-1, 4], [-5, 0]], 9, k.L, { t: (x, y) => x > 2 ? 3 : 4 }); g.sheet([[0, 3], [5, 1], [10, 9]], 9.2, k.C, { t: (x, y) => y > x * .8 + 1 ? 2 : 4 });
      for (const d of [-1, 1]) facet(g, d * 6, -3, d, 9.6, spot, up ? 1.3 : 1.8, zz); });
    // where the blade has been: half a circle, from one hand to the other
    if (hit && t < .15) { const n = 7, a0 = -3.1, a1 = -.05, c = [32, 41], H = 7, Y = 1.3; for (let i = 0; i < n; i++) { const a = mx(a0, a1, i / n), b = mx(a0, a1, (i + 1) / n), R = 25.5, r = R - 2 - (i + 1) / n * H; g.sheet([[a, R], [(a + b) / 2, R + 1], [b, R], [b, r], [a, r + 1]].map(([a, r]) => [c[0] + C1(a) * r, c[1] + S1(a) * r * Y]), 6.8, i > 3 ? Z.cream : k.C, { t: i > 3 ? i & 1 ? 2 : 3 : i & 1 ? 2 : 3, e: 0 }); } } };
}
// the cage. A bat's folded face hung upside down in the tall arches of six octopus arms that learned to stand like a spider.
// Under it is an empty place, sized for you, and it keeps it tidy: the left inner arm ends in a brush
{
FIT.cage = { tuck: 0, wide: 1, tall: 1 };
// a smooth line through points
const run = (P, m = 6) => { const R = []; for (let i = 0; i < P.length - 1; i++) { const a = P[Math.max(0, i - 1)], b = P[i], c = P[i + 1], d = P[Math.min(P.length - 1, i + 2)]; for (let j = 0; j < m; j++) { const t = j / m, f = n => .5 * (2 * b[n] + (c[n] - a[n]) * t + (2 * a[n] - 5 * b[n] + 4 * c[n] - d[n]) * t * t + (3 * b[n] - a[n] - 3 * c[n] + d[n]) * t * t * t); R.push([f(0), f(1)]); } } return [...R, P[P.length - 1]]; };
// one arm, folded down its length, thick at the knee and thin at the curl. far: behind, dark and quiet. Socks of the second ink near the foot, a collar at the knee
const arm = (g, k, P, z, o = {}) => { const Q = run(P), n = Q.length - 1, w0 = o.w || 5.4, W = i => mx(w0, 2.4, i / n) / 2, N = Q.map((p, i) => { const a = Q[Math.max(0, i - 1)], b = Q[Math.min(n, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[1] - a[1]) / l, (a[0] - b[0]) / l]; });
  for (let i = 0; i < n; i++) { const u = i / n, [x, y] = Q[i], [X, Y] = Q[i + 1], [a, b] = N[i], [c, d] = N[i + 1], r = W(i), R = W(i + 1), band = u > .52 && u < .9 && Math.floor(u * 24) % 3 === 0, ink = o.far ? k.L : band ? k.C : k.L, T = o.far ? 1 : 3;
    g.sheet([[x - a * r, y - b * r], [x + a * r, y + b * r], [X + c * R, Y + d * R], [X - c * R, Y - d * R]], z + i * .002 - (o.under && u < .2 ? 2 : 0), k.L, { same: i ? 1 : 0, e: o.far ? 0 : 1, t: (px, py) => [ink, ((px - x) * a + (py - y) * b) * (a + b > 0 ? 1 : -1) > .3 ? T - (o.far ? 0 : 1) : T + (o.far ? 0 : 1)] }); }
  if (o.brush) { const [x, y] = Q[n], q = Math.atan2(y - Q[n - 3][1], x - Q[n - 3][0]); g.at(x, y, q, g => { g.sheet([[-1, -2], [2, -2], [7, -5], [6, -1.5], [8.5, 0], [6, 1.5], [7, 5], [2, 2], [-1, 2]], z + 1, k.C, { t: (x, y) => y < 0 ? 4 : 3 }); }); } };
// its eye: a pale disc in a dark socket and an octopus' pupil, a flat bar that slides about. lid 0 open, 1 shut
const orb = (g, k, x, y, r, z, lid, lx, ly) => { if (lid >= 1) return g.sheet([x - r - .5, y - 1, r * 2 + 1, 2], z, Z.ink, { t: 1, e: 0 }); g.sheet(rg(x, y, r + .9, 10), z, Z.ink, { t: 1, e: 0 }); g.sheet(rg(x, y, r, 10), z + .1, Z.cream, { t: (u, v) => v < y - r + lid * 2 * r ? null : 5, e: 0 }); if (r > 2) g.sheet([x - 1.8 + lx * (r - 2.9), y - 1.2 + ly * (r - 2.7), 3.6, 2.4], z + .2, Z.ink, { t: 0, e: 0 }); };
const EYES = [[-5.4, -1.6, 4], [5.2, -1, 2.8], [1.4, -8, 1.9]];
// the face, drawn the right way up and hung by its angle: dark and quiet, three eyes of three sizes, a leaf for a nose, one wide mouth. gape, look [x, y], lid(i) 0 to 1, ear: how far they spread
const face = (g, k, x, y, a, z, o = {}) => g.at(x, y, a, g => { const gp = o.gape || 0, e = o.ear || 0, [lx, ly] = o.look || [0, 0], up = C1(a) > -.1 ? 1 : -1;
  for (const d of [-1, 1]) { const m = P => P.map(([x, y]) => [x * d, y]); g.sheet(m([[2, -6], [4, -11], [9 + e, -15], [11 + e, -8], [10, -1]]), z - 1, k.L, { t: d * up < 0 ? 4 : 3 }); g.sheet(m([[5, -7], [8.5 + e, -12.5], [9 + e, -7], [8, -4]]), z - .8, k.C, { t: d * up < 0 ? 3 : 2, e: 0 }); }
  g.sheet([[-10, -2], [-7, -8], [-2, -11], [4, -11], [8, -7], [10, -1], [9, 6], [6, 11 + gp], [-6, 11 + gp], [-9, 6]], z, k.L, { t: (x, y) => (x + y) * up > 8 ? 1 : 2 });
  g.sheet([[-7, 6], [7, 6], [5, 9.5 + gp], [-5, 9.5 + gp]], z + .3, Z.ink, { t: 1, e: 0 }); for (const [d, l] of [[-5, 3], [2, 2]]) g.sheet([[d - .5, 6], [d + 3, 6], [d + 1.2, 6.5 + l + gp * .7]], z + .5, Z.cream, { t: 5, e: 0 });
  g.sheet([[0, -3], [3, 3], [1.5, 5], [-1.5, 5], [-3, 3]], z + 1.4, k.C, { t: x => x * up < 0 ? 4 : 3 });
  EYES.forEach(([x, y, r], i) => orb(g, k, x, y, r, z + 1, o.lid ? o.lid(i) : 0, lx * up, ly * up)); }, { sx: o.s || 1, sy: o.s || 1 });
// the hood: web stretched between its arms like a half open umbrella, a fold at every rib. It wears the skin. R: the right half of its edge, from the top middle round to the bottom middle
const hood = (g, k, x, y, R, z, a = 0, c = 9) => g.at(x, y, a, g => g.sheet([...R, ...R.slice().reverse().map(([x, y]) => [-x, y])], z, k.G, { t: skin(k, 0, 0, x => x < -c ? 4 : x < 0 ? 3 : x < c ? 4 : 2) }));
// the six arms: side and place, 0 outer, 1 inner, 2 the pair it keeps folded behind its head until it strikes
const ARMS = [[-1, 0], [1, 0], [-1, 1], [1, 1], [-1, 2], [1, 2]];
const stand = (d, p, dy = 0, lift = 0, dx = 0) => { const X = v => 32 + d * v, y = 58 - lift, L = lift * .25; return p ? [[X(2), 20 + dy], [X(7), 11 + dy - L], [X(11), 8 + dy - L], [X(14), 14 + dy - L], [X(14), 30 - L], [X(13) + dx * .5, 45 - lift * .7], [X(11.5) + dx, y - 1.5], [X(13) + dx, y], [X(14.5) + dx, y - 1.5]] : [[X(3), 19 + dy], [X(10), 8 + dy - L], [X(16), 4 + dy], [X(20), 10 + dy], [X(21), 27], [X(20.5) + dx * .5, 44 - lift * .7], [X(18.5) + dx, y - 1.5], [X(20) + dx, y], [X(21.5) + dx, y - 1.5]]; };
NAHUI.cage = function (g, t, q, k) { const { w, v, j } = st3(t, q), H = Math.PI, f = Math.round(t * STATES[q]);
  const legs = (F, o = () => ({})) => ARMS.forEach(([d, p], i) => { const P = F(d, p, i); if (P) arm(g, k, P, p ? 4 + p : 8, { w: 4.8, under: !p, ...o(d, p, i) }); }), brush = (x, y, b) => [[30, 20 + b], [25, 11 + b], [20, 9 + b], [17.5, 16 + b], [17.5, 32], [19, 42], [mx(19, x, .55), 47], [x - 1, y - 3], [x, y]], B = (d, p, i) => i === 2 ? { brush: 1 } : {};
  const web = (b, l) => hood(g, k, 32, Math.round(b) + .4, [[0, 11], [6, 9], [11, 5], [16, 4], [20, 9], [20.5, 25 + l], [18, 21 + l], [16, 22 + l], [12.5, 32 + l], [9, 27 + l], [0, 27]], 7);
  if (q === "i") { // it dusts the empty place, watching the brush; then turns its head right round and looks at you
    const sw = S1(t * TA * 2), stop = f >= 8 && f <= 10, b = stop ? .6 : 1.4 + w * .8, bx = stop ? 27 : 32 + sw * 7, by = stop ? 45 : 49.8 - Math.abs(sw) * 1.5;
    legs((d, p, i) => p === 2 ? null : i === 2 ? brush(bx, by, b) : stand(d, p, b), B);
    web(b, w * .8); return face(g, k, 32 + (stop ? 0 : sw * 1.2), 26 + b, f === 8 ? H * .5 : f === 9 ? 0 : f === 10 ? -H * .5 : H - sw * .08, 10, { s: .85, look: f === 9 ? [0, 0] : [(bx - 32) / 7, .8], lid: i => f === 9 ? 0 : md(f + i * 5, 12) === 0 || !i && md(f, 12) === 1 ? 1 : 0 }); }
  if (q === "m") { // tiptoe, tiptoe. The brush wipes away where it has been
    const b = 1 + Math.abs(S1(t * TA)) * 2; legs((d, p, i) => { if (p === 2) return null; if (i === 2) return brush(27 - v * 5, 52 + Math.min(0, w) * 3, b); const h = md(t + [0, .33, 0, .67][i], 1), l = h < .4 ? S1(h / .4 * H) * 12 : 0, x = h < .4 ? mx(-3, 2, h / .4) : mx(2, -3, (h - .4) / .6); return stand(d, p, b, l, d * x > 0 && !p ? x * .5 : x); }, B);
    web(b, -v); return face(g, k, 32 + v * 1.5, 26 + b, H + w * .16, 10, { s: .85, look: [.9, .2], lid: i => md(f + i * 3, 8) === 0 ? 1 : 0 }); }
  if (q === "w") { // six, not four: the hand opens above you
    legs((d, p, i) => { const s = j * (i & 1 ? 1 : -1) * .9, X = v => 32 + d * v; return p === 0 ? [[X(5), 30], [X(11), 23], [X(17), 19], [X(20.5), 21 + s], [X(21.3), 26 + s], [X(19.6) + s, 29 + s]] : p === 1 ? [[X(5), 34], [X(12), 31], [X(16), 38], [X(15), 48], [X(13) + s * .3, 57.5], [X(15), 58], [X(16.5), 56.5]] : [[X(3), 24], [X(5), 14], [X(9), 8], [X(14), 5.6 + s * .6], [X(18) + s, 7.5 + s], [X(18) + s, 11 + s]]; }, () => ({ w: 4.6, under: 0 }));
    hood(g, k, 32, 0, [[0, 14], [6, 13], [10, 7], [14, 5 + j * .6], [14, 14], [20, 19 + j], [17, 27], [15, 35], [0, 35]], 3);
    return face(g, k, 32 + j * .6, 35 + Math.abs(j) * .8, 0, 10, { s: .9, gape: 5, ear: 1, look: [0, .9] }); }
  if (q === "h") { const W = [24.5, 20.5, 21, 21][f], top = [14, 5, 8, 6][f], y = [28, 33, 48, 34][f]; // the bars slam down round one gap, and the whole face comes down the middle of it
    if (f === 4) { legs((d, p) => p === 2 ? null : stand(d, p, 3)); web(3, 1); return face(g, k, 32, 28, H, 10, { s: .85 }); }
    legs((d, p) => { const X = v => 32 + d * v, x = [W, W * .5, W * .75][p]; return [[X(2), top + 6], [X(x * .5), top + 2], [X(x * .9), top + 4], [X(x + (f ? 0 : 1)), 30], [X(x + (f ? 0 : 1)), 46], [X(x), 57], [X(x + 2), 58.5]]; }, () => ({ w: 3.7, under: 0 }));
    hood(g, k, 32, top, [[0, -1], [9, 0], [W - 4, 3], [W - 1, 9], [W, 19], [W - 4, 15], [12, 20], [7, 15], [0, 17]], 7.4); return face(g, k, 32, y, f === 3 ? H * .5 : 0, 10, { s: .8, gape: [3, 5, 1, 0][f], ear: -3, look: [0, .8] }); }
  if (q === "o") { const s = w * 1.3, A = (P, z) => arm(g, k, P, z, { w: 4.6 }); // it has caught itself: the hood is tied shut over its head, and only the brush is free, waving for help
    arm(g, k, [[28, 44], [20, 42], [18, 49], [30, 53], [40, 56], [43, 58], [46, 56.5]], 2, { far: 1 }); A([[36, 44], [45, 42], [46, 49], [34, 53], [24, 56], [21, 58], [18, 56.5]], 4);
    hood(g, k, 32 + Math.round(s * .7), 0, [[0, 13], [7, 15], [14, 21], [18, 30], [19, 41], [14, 38], [9, 43], [0, 40]], 5);
    face(g, k, 32 + s, 39 + Math.abs(v), w * .2 + .25, 9, { gape: 2, ear: 1, look: [v, w], lid: i => i ? 0 : .4 });
    A([[17, 44], [11, 37], [14, 27], [26, 24], [38, 26], [50, 24], [53, 16], [48, 11 + s], [43, 15 + s]], 12);
    return arm(g, k, [[36, 25], [41, 18], [36, 12], [30, 17], [25, 24], [19, 20], [18 + s, 12]], 14, { w: 4, brush: 1 }); }
  // asleep: it hangs in its own legs like a shut umbrella, the hood for cloth. One eye is not quite shut
  const s = w * 1.6; for (const d of [-1, 1]) { const X = v => 32 + d * v; arm(g, k, [[X(0), 34], [X(6), 28], [X(13), 28], [X(18), 36], [X(17.5), 48], [X(15.5), 57], [X(17), 58.6], [X(18.5), 57]], 4, { w: 5 }); }
  g.at(32, 31, -s * .05, g => { for (const d of [-1, 1]) { g.sheet([[0, 0], [6 * d, 1], [12 * d, 10], [10.5 * d, 12], [2 * d, 25], [0, 25]], 5, k.L, { t: d < 0 ? 3 : 1 }); g.sheet([[-d, -1], [4.5 * d, 1], [8 * d, 10], [6 * d, 15], [-d, 26], [-d, 14]], 6 + (d < 0 ? .5 : 0), k.G, { t: skin(k, 0, 0, d < 0 ? 4 : 2) }); } g.sheet([[-7.5, 14.5], [7.5, 14.5], [6, 18], [-6, 18]], 8, k.C, { t: x => x < 0 ? 4 : 2 });
    if (f > 1) { g.sheet([[-6, 9], [0, f > 2 ? 5 : 6.5], [6, 9], [0, 12]], 9, Z.ink, { t: 1, e: 0 }); g.sheet([-3, 8, 6, 2], 9.2, Z.cream, { t: 5, e: 0 }); g.sheet([f > 2 ? 0 : -2, 8, 2, 2], 9.4, Z.ink, { t: 0, e: 0 }); } });
};
}
// the horns. A bull in front, a beetle's shell on top, a cricket behind. It is offended, and it has already decided to come through where you are standing
{
FIT.charge = { tuck: 0, wide: 1, tall: 1 };
// a pose: shell x y turn wide tall | crown x y | turn of the face, of the horns | near hind knee, foot | far hind knee, foot | near fore hoof | far fore hoof
const REST = [34, 38, 0, 1, 1, 42, 36, -.15, 0, 20, 21, 11, 60, 27, 47, 23, 59, 35, 60, 42, 59],
  AIM = [32, 35, .28, .9, 1.1, 35, 38, .2, 1.45, 19, 13, 11, 60, 23, 46, 21, 59, 28, 60, 38, 60],
  RAM = [28, 44, .12, 1, .8, 36, 42, 1.05, 1.6, 13, 46, 7, 58, 13, 39, 7, 49, 22, 58, 39, 57],
  TOSS = [34, 38, -.2, 1, 1, 42, 34, -.7, -.25, 20, 25, 10, 60, 27, 47, 22, 59, 37, 60, 43, 59],
  STUCK = [30, 32, 1, 1, 1, 39, 45, 2.1, 2.95, 12, 23, 14, 9, 27, 12, 34, 8, 27, 60, 34, 59],
  HEAP = [33, 50, .05, 1, .75, 39, 44, -.45, .3, 19, 33, 10, 60, 27, 54, 24, 59, 31, 60, 37, 59];
const to = (a, b, u) => a.map((v, i) => mx(v, b[i], u)), add = (p, o) => { p = [...p]; for (const i in o) p[i] += o[i]; return p; };
// a horn: thick card, ringed two thirds of the way, bare at the point. What goes under the floor is not seen
const horn = (g, P, w, z, k, far) => { const n = 13; for (let i = 0; i < n; i++) { const p = PAPER.along(P, i / n), q = PAPER.along(P, Math.min(.999, (i + 1.1) / n)), ring = i === 3 || i === 7, r = (w * (1 - i / n) + 1.8 + (ring ? 1 : 0)) / 2, R = (w * (1 - (i + 1) / n) + 1.8 + (ring ? 1 : 0)) / 2;
  g.sheet([[p[0] - p[3] * r, p[1] + p[2] * r], [p[0] + p[3] * r, p[1] - p[2] * r], [q[0] + q[3] * R, q[1] - q[2] * R], [q[0] - q[3] * R, q[1] + q[2] * R]], z + i * .01, Z.cream, { e: 0, same: i ? 1 : 0, t: (x, y, X, Y) => { if (Y > 60) return null; const c = (x - p[0]) * -p[3] + (y - p[1]) * p[2], d = far ? c > 0 : c < 0; return ring ? [k.C, d ? 4 : 2] : (d ? 4 : 2) + (far ? 0 : 1) - (far && d ? 1 : 0); } }); } };
// a cricket's leg: a drumstick with a herringbone, a thin shin with thorns
const hop = (g, H, K, F, z, k, far) => { const dx = K[0] - H[0], dy = K[1] - H[1], l = Math.hypot(dx, dy) || 1, a = dx / l, b = dy / l, L = [], R = []; for (const [u, r] of [[-.08, 2.4], [.12, 4.6], [.34, 4.4], [.62, 2.6], [1, 1.2]]) { const x = H[0] + dx * u, y = H[1] + dy * u; L.push([x + b * r, y - a * r]); R.push([x - b * r, y + a * r]); }
  g.sheet([...L, ...R.reverse()], z, k.C, { t: (x, y) => { const u = (x - H[0]) * a + (y - H[1]) * b, c = (x - H[0]) * -b + (y - H[1]) * a; return u > l * .3 && md(u + Math.abs(c), 7) < 2.2 ? [k.L, far ? 2 : 4] : (c > 0 ? 3 : 4) - (far ? 1 : 0); } });
  str(g, bd(K, [(K[0] + F[0]) / 2 + (F[1] - K[1]) * .06, (K[1] + F[1]) / 2 + (K[0] - F[0]) * .1], F, 6), [3.6, 2.6], z - .4, k.C, { flat: 1, t: far ? 3 : 4 }); if (F[1] > 56) g.sheet([[F[0] - 1, F[1] - 3], [F[0] + 2, F[1] - 3], [F[0] + 6, F[1]], [F[0] - 1, F[1]]], z - .3, k.L, { t: far ? 2 : 4 }); const m = Math.hypot(F[0] - K[0], F[1] - K[1]) || 1, c = (F[0] - K[0]) / m, d = (F[1] - K[1]) / m; for (const u of [.4, .7]) { const x = mx(K[0], F[0], u), y = mx(K[1], F[1], u); g.sheet([[x, y - 1.5], [x, y + 1.5], [x - d * 4 - c * 2, y + c * 4 - d * 2]], z - .5, Z.cream, { t: far ? 2 : 4, e: 0 }); }
  g.sheet(rg(K[0], K[1], 2.2, 7), z + .2, k.C, { t: 4 }); };
const fore = (g, S, F, z, k, far) => { str(g, [S, [mx(S[0], F[0], .5) + 1, mx(S[1], F[1], .5)], [F[0], F[1] - 3]], [9, 5], z, k.L, { flat: 1, t: far ? 2 : (x, y) => x > mx(S[0], F[0], .5) + 1 ? 2 : 3 }); g.sheet([[F[0] - 3, F[1] - 4], [F[0] + 2, F[1] - 4], [F[0] + 4, F[1]], [F[0] - 3, F[1]]], z + .2, k.C, { t: far ? 3 : 4 }); };
const puff = (g, x, y, r) => { for (const [d, e, m] of [[0, 0, 1], [-r * 1.1, r * .35, .7]]) g.sheet(rg(x + d, y + e, r * m, 7), 3 - d * .02, Z.cream, { t: (u, v) => v > y + r * .3 ? 2 : 4 }); };
// its own eye: a bull's bar of a pupil, the white showing under it, a lid pulled down hard
const glare = (g, look, how) => { if (how === "z") return g.sheet([[-3, 6], [4, 8], [4, 10], [-3, 8]], 7.2, Z.cream, { t: 3, e: 0 }); g.sheet([[-4, 4], [5, 5], [5, 9], [1, 10], [-3, 9]], 7.2, Z.cream, { t: 4, e: 0 }); if (how === "o") return g.sheet(rg(1, 7, 2, 7), 7.4, Z.ink, { t: 0, e: 0 }); g.sheet([-1 + look, 6, 4, 3], 7.4, Z.ink, { t: 0, e: 0 }); g.sheet([[-5, 0], [7, 5], [7, 8], [-5, 4]], 7.5, Z.night, { t: 2, e: 0 }); };

NAHUI.charge = function (g, t, q, k) { const f = Math.round(t * STATES[q]) % STATES[q], s = S1(t * TA); let p, look = 1, ear = 0, how = q, air = [], notes = [];
  if (q === "i") { const bow = [0, 0, 0, 0, .5, 1, 1, 1, 1, 1, .5, 0][f], saw = [0, 0, 0, 0, 0, 0, 5, -1, 5, 1, 0, 0][f], br = [0, 0, 1, 1, 0, 0, 0, 0, 0, 0, -1, -1][f]; look = f > 2 && f < 10 ? -2 : 1; ear = f === 7 || f === 9 ? -.5 : f > 9 ? .3 : 0;
    p = add(REST, { 1: br, 6: br, 4: -br * .02, 5: f > 9 ? -2 : 0, 7: f > 9 ? -.3 : f > 3 ? .08 : 0, 8: f > 9 ? -.2 : f > 3 ? .06 : 0 }); p[11] = mx(11, 33 + saw * .7, bow); p[12] = mx(60, 25 - saw * .8, bow); p[10] -= bow * 1; if (f > 5 && f < 10) notes = [[19 + (f & 1) * 3, 15 - (f - 6) * 2.5]]; }
  // slow, slow, stamp in front; behind, the cricket has to trot to keep up
  else if (q === "m") { const T = (...a) => a[f], h = f & 1; p = add(REST, { 1: T(0, -1, 0, 0, -1, 0, -3, 2), 2: T(.03, 0, -.03, -.03, 0, .03, -.13, .08), 6: T(2, 0, -1, 0, 0, -1, -2, 3), 7: T(.1, 0, 0, 0, 0, 0, -.2, .1), 8: T(.12, 0, -.05, 0, 0, -.05, -.15, .15), 17: T(-3, 1, 4, 3, 1, -1, 4, 4), 18: T(-3, -5, -2, 0, 0, 0, -7, 0), 19: T(2, 0, -2, -3, 1, 4, 3, 2), 20: T(0, 0, 0, -3, -5, -2, 0, 0), 9: h, 10: -h * 2, 11: h * 2, 12: -h * 3, 15: -h * 2, 16: h ? 0 : -3 }); ear = T(.3, 0, -.2, 0, 0, -.2, .5, -.6); }
  else if (q === "w") { const j = f & 1 ? 1 : 0, c = [0, 4, 7, 4, 0, -1, -1, -1][f]; p = add(AIM, { 0: -j, 5: -j, 9: j, 10: -j, 8: j * .04, 19: c, 20: [-2, -4, -2, 0, 0, 0, 0, 0][f] }); look = 1; if (f > 4) air = [[41 + (f - 5) * 4, 56 - (f - 5) * .5, 2 + (f - 5) * .7]]; }
  else if (q === "h") p = [RAM, add(RAM, { 0: 2, 5: 1, 9: 3, 11: 3 }), to(RAM, TOSS, .7), TOSS, to(TOSS, REST, .6)][f];
  else if (q === "o") { const y = [0, -1, -3, -1, 0, 0][f]; p = add(STUCK, { 0: -y * .3, 1: y, 2: y * .03, 9: s, 10: s * 3, 11: s * 3, 12: -s * 4, 13: -s, 14: -s * 3, 15: -s * 4, 16: s * 3 }); }
  else p = add(HEAP, { 1: [0, -1, -2, -1][f], 4: [0, .03, .06, .03][f], 6: [0, 0, -1, 0][f], 10: [0, -1, -2, -1][f], 14: [0, 0, -1, -1][f] });
  const [bx, by, a, sx, sy, cx, cy, fa, ha] = p, on = (x, y) => [bx + x * sx * C1(a) - y * sy * S1(a), by + x * sx * S1(a) + y * sy * C1(a)];
  const long = q === "o" || q === "h" && f < 2; if (long) hop(g, on(-8, 6), [p[13], p[14]], [p[15], p[16]], 1, k, 1); else str(g, [[p[13], p[14]], [p[15], p[16]]], [4, 2.4], 1, k.L, { flat: 1, t: 2 }); fore(g, on(8, 10), [p[19], p[20]], 1.2, k, 1); fore(g, on(4, 13), [p[17], p[18]], 4.6, k);
  g.at(bx, by, a, g => { const B = skin(k, 0, 0, (x, y) => y > 6 ? 2 : x < -3 && y < 0 || y < -12 ? 4 : 3);
    // the treads bend round the barrel, narrow at the hips and broad at the shoulder
    g.sheet(!long ? [[-12, 5], [-9, -5], [-5, -14], [0, -20], [5, -20], [9, -13], [11, -4], [11, 6], [5, 11], [-6, 11], [-12, 10]] : [[-14, 9], [-13, 1], [-9, -9], [-4, -18], [3, -22], [9, -19], [14, -5], [12, 7], [6, 13], [-4, 13], [-11, 12]], 4, k.G, { t: (x, y) => { const v = B(x + (y + 2) * (y + 2) * .018 - y * .35 - (x < 0 ? x * x * -.02 : 0), y); return v; } });
    for (const [x, y] of long ? [[-12, 0], [-10, -6], [-7.5, -12], [-4, -17]] : [[-7.5, -7], [-4, -14]]) g.sheet([[x - 1, y + 3], [x + 2.5, y - 2], [x - 4, y - 3]], 3.8, k.C, { t: 4 }); }, { sx, sy });
  hop(g, on(...(long ? [-10, 8] : [-5, 6])), [p[9], p[10]], [p[11], p[12]], 5.4, k);
  // both horns stand in front of the hump, never across it
  const [F, N] = long ? [[[3, 2], [14, 0], [8, -23]], [[-2, 2], [-14, -4], [-5, -24]]] : [q === "w" ? [[-2, 0], [-2, -13], [-7, -24]] : [[-2, 0], [2, -13], [-1, -26]], q === "w" ? [[2, -1], [12, -6], [8, -21]] : [[2, -1], [17, -4], [8, -26]]];
  g.at(cx, cy, ha, g => { horn(g, bd(...F), 6, 4.8, k, 1); }, { sy: q === "w" ? .86 : 1 });
  g.at(cx, cy, fa, g => { g.sheet([[-6, 0], [0, -3], [6, 0], [8, 7], [7, 15], [-1, 16], [-6, 9]], 6, k.C, { t: (x, y) => x > 4 ? 4 : x < -2 ? 2 : 3 }); g.sheet([[-2, 11], [7, 11], [10, 15], [8, 20], [0, 20], [-3, 16]], 6.6, k.L, { t: (x, y) => y > 17 ? 2 : 4 }); g.sheet([5, 14, 3, 2.4], 7, Z.ink, { t: 0, e: 0 }); glare(g, look, how); g.at(-5, 5, ear, g => g.sheet([[1, -2], [-3, -2], [-6, 2], [-3, 3], [1, 2]], 6.8, k.L, { t: 3 })); });
  g.at(cx, cy, ha, g => { horn(g, bd(...N), 7, 7, k); });
  for (const [x, y, r] of air) puff(g, x, y, r); for (const [x, y] of notes) g.sheet([[x - 4, y + 1], [x, y - 3], [x + 4, y + 1], [x + 3, y + 3], [x, y], [x - 3, y + 3]], 9, Z.cream, { t: 4 });
  if (q === "o") for (const [x, d] of [[45, -1], [52, 1]]) g.sheet([[x, 60], [x + d * 4, 60], [x + d * 3, 56]], 8.5, k.L, { t: d < 0 ? 4 : 2 }); };
}
// the claw. A small crab with one monstrous arm, which it carries upright at its side like a halberd. A rooster's comb, a scorpion's afterthought
// four papers only: the claw wears the element, the whole crab and the thumb of the claw wear L, then night for points and cream for eyes and nubs
{
FIT.claw = { tuck: 0, wide: 1, tall: 1 };
const hump = (t, a, b) => t <= a || t >= b ? 0 : S1((t - a) / (b - a) * TA / 2), turn = (x, y, a, u, v) => [x + u * C1(a) - v * S1(a), y + u * S1(a) + v * C1(a)];
const nub = (g, x, y, d, z) => g.sheet([[x, y], [x, y - d * 2], [x + 1, y - d * 3], [x + 3, y - d * 3], [x + 4, y - d * 2], [x + 4, y]], z, Z.cream, { t: 5, e: 0 });
// the great claw, held by its heel at 0,0 and pointing right: a fat palm that runs out into the fixed jaw, and a thin thumb on a round knuckle. op: how far the thumb stands open
const great = (g, k, op, shut) => { const Y = skin(k, 5, 1, (x, y) => y > 5 ? 2 : y < -5 ? 4 : 3);
  if (!shut) for (const x of [18, 23, 28]) nub(g, x, 2, 1, 20.4);
  g.sheet([[-1, -3], [3, -8], [9, -9], ...(shut ? [[14, -9], [26, -9], [34, -6]] : [[14, -6], [17, 0], [21, 1], [28, 1], [33, -2]]), [37, -7], [38, -1], [34, 5], [26, 8], [13, 8], [4, 7], [-1, 3]], 21, k.G, { t: Y });
  g.at(11, -5, -op, g => { if (!shut) for (const x of [10, 16]) nub(g, x, -2, -1, 20.2);
    g.sheet([[-1, -4], [6, -6], [14, -7], [21, -5], [26, 0], [27, 4], [21, 0], [15, -2], [8, -2], [2, 2]], 21.2, k.L, { t: (x, y) => y < -3.7 + Math.abs(x - 13) * .2 ? 4 : 3 }); g.sheet(rg(0, 0, 4.6, 10), 21.4, k.L, { t: 2 }); g.sheet(rg(0, 0, 2.6, 8), 21.6, k.L, { t: 4, e: 0 }); }); };
// the other one
const tiny = (g, k, op) => { g.sheet([[-2, -2], [2, -3], [4, 0], [2, 3], [-2, 2]], 12, k.L, { t: 3 }); for (const s of [-1, 1]) g.at(2, 0, s * op, g => g.sheet([[0, -s], [2, s * 3], [7, s], [6, -s * .4]], 12.2, k.L, { t: s < 0 ? 4 : 2 })); };
// an eye on a stalk: a tall drum with a window cut in it, and one black block that slides along the window like a watchman
const watch = (g, k, a, b, look, lid, z) => { const m = [(a[0] + b[0]) / 2 + (a[1] - b[1]) * .12, (a[1] + b[1]) / 2]; str(g, bd(a, m, b), [3.6, 2.8], z, k.L, {}); g.sheet([[b[0] - 3, b[1] - 3], [b[0], b[1] - 5], [b[0] + 4, b[1] - 3], [b[0] + 4, b[1] + 3], [b[0] + 1, b[1] + 5], [b[0] - 3, b[1] + 3]], z + .5, k.L, { t: 3 });
  if (lid) return g.sheet([b[0] - 3, b[1], 7, 2], z + .8, Z.ink, { t: 0, e: 0 }); g.sheet([b[0] - 3, b[1] - 2, 7, 4], z + .7, Z.cream, { t: 5, e: 0 }); g.sheet([b[0] - 1 + look * 2, b[1] - 2, 3, 4], z + .9, Z.ink, { t: 0, e: 0 }); };
const sting = (g, k, a, b, c, m = 1) => { const P = bd(a, b, c); for (let i = 0; i < 6; i++) { const [x, y] = PAPER.along(P, i / 6); g.sheet(rg(x, y, (3.8 - i * .25) * m, 7), 4 + i * .01, k.L, { t: i & 1 ? 2 : 4 }); } const [x, y, u, v] = PAPER.along(P, .999); g.at(x, y, Math.atan2(v, u), g => { g.sheet([[-3, -3], [1, -4], [4, 0], [1, 3], [-3, 3]], 4.1, k.L, { t: 4 }); g.sheet([[2, -3], [6, -2], [9, 5], [5, 2], [1, 2]], 4.2, Z.night, { t: 2 }); }, { sx: m, sy: m }); };
NAHUI.claw = function (g, t, q, k) {
  const s = S1(t * TA), c = C1(t * TA), f3 = S1(t * TA * 3), j = S1(t * TA * 2) > 0 ? 1 : 0;
  // where everything is. b: body x, y, lean. w: heel of the claw, its angle, its opening. el: the elbow. n: the small claw. e: eyes, look, lid. T: the tail. f: feet as [x, lift], left to right. kn: how high the knees are
  let p;
  if (q === "w") p = { b: [32, 40 + j, 0], w: [31, 41 + j, -1.12, .95 + j * .07], n: [47, 39 - j, 0, .5 + j * .2], e: [[13, 26 + j, -1, 0], [51, 26 - j, 1, 0]], T: [[28, 40], [22, 40], [17, 40 - j]], f: [[17, 0], [22, 0], [27, 0], [37, 0], [42, 0], [47, 0]], kn: 7 };
  else if (q === "h") { const i = Math.min(4, Math.round(t * 5)), P = (...a) => a[i]; p = { b: [P(22, 23, 22, 21, 21), P(41, 42, 42, 42, 41), P(.28, .3, .15, .04, 0)], w: [P(23, 22, 24, 38, 44), P(43, 45, 45, 47, 48), P(.02, .04, -.35, -1.05, -1.4), P(.42, -.1, .08, .1, .13)], el: [P(26, 26, 32, 40, 43), P(48, 50, 52, 54, 55)], n: [P(33, 32, 24, 13, 11), P(24, 25, 34, 46, 48), P(-1.2, -1, -.8, -.4, -.3), .4], e: [[P(15, 13, 16, 18, 19), P(20, 24, 24, 25, 25), 1, 0], [P(26, 24, 25, 27, 28), P(17, 21, 20, 20, 20), 1, 0]], T: [[12, 40], [P(2, 3, 6, 8, 8), P(14, 20, 23, 25, 25)], [P(18, 13, 12, 12, 12), P(9, 13, 16, 17, 17)]], tm: .8, f: [P(8, 8, 9, 11, 11), P(13, 13, 14, 16, 16), P(18, 18, 19, 21, 21), P(30, 30, 28, 26, 26), P(36, 36, 33, 31, 31), P(42, 42, 38, 36, 36)].map(x => [x, 0]), kn: P(4, 4, 6, 7, 8) }; }
  else if (q === "o") p = { b: [19, 47 + s, .1], w: [46, 9 + s, 1.72 + .03 * c, -.1], el: [29, 18 + s], grip: [43 + c * .6, 30 + s], n: [30, 43 + c * 2, -.5, f3 > 0 ? .6 : .2], e: [[13 + c, 30 + s, 1, 0], [21 + c, 23 - s, 1, 0]], T: [[12, 48], [8, 42], [11, 34 + s]], tm: .75, f: [[12, 0], [16, 0], [20, 0], [25, 0], [30, 0], [36, 0]], kn: 6, gape: 1 };
  else if (q === "z") { const y = t > .3 && t < .8 ? -1 : 0; p = { b: [32, 48 + y, 0], w: [13, 50, 0, -.04], n: [48, 40 + y, -.7, t > .4 && t < .7 ? .6 : .1], e: [[29, 54 + y, 0, 1], [41, 51 + y, 0, 1]], T: [[20, 48], [6, 42], [17, 35 + y]], f: [[13, 0], [17, 0], [22, 0], [42, 0], [47, 0], [51, 0]], kn: 4 }; }
  else if (q === "m") p = { b: [21 + s, 41 - Math.abs(c) * 2, s * .06], w: [42.8 + s * .4, 47 - Math.abs(s) * 2, -1.44 + c * .04, c > .5 ? .26 : .1], el: [41, 54 - Math.abs(s) * 2], n: [11 + c, 48 - s, -.4, .4], e: [[19 - s, 23 + c, 1, 0], [28 - s, 18 - c, 1, 0]], T: [[13, 40], [8, 25], [12 - s, 17 + c]], tm: .8, f: [14, 18, 22, 27, 31, 35].map((x, i) => { const u = t + (i & 1) * .5; return [x + C1(u * TA) * 2, Math.max(0, S1(u * TA)) * 5]; }), kn: 8 };
  else { const a = hump(t, .08, .5), snap = t > .48 && t < .56 ? 1 : 0, sal = hump(t, .55, .85), peek = hump(t, .78, 1.02), bite = f3 > 0 ? 1 : 0; p = { b: [21, 41 - a + snap, -a * .05], w: [42.9 + a, 48 - a * 5 + snap, -1.4 - a * .12, snap ? -.08 : .13 + a * .32], el: [41 + a, 55 - a * 4], n: [11 + sal * 3, 48 - sal * 17 + bite, -.4 - sal * .6, sal > .5 ? .05 : bite ? .5 : .1], e: [[19, 24 + snap * 2 - a * 2 + peek * 6, peek > .3 ? 0 : s > 0 ? 1 : -1, 0], [27.5 - a * 3, 19 + snap * 2 - a * 3, a > .3 || snap ? 1 : c > 0 ? 0 : -1, 0]], T: [[13, 41], [8, 25 + a], [12, 17 + s]], tm: .8, f: [13, 17, 21, 26, 31, 36].map((x, i) => [x, i === 0 && snap ? 3 : 0]), kn: 8 }; }
  const low = q === "z", thin = q === "w" || q === "h" && t < .3, sx = q === "w" ? .8 : low ? 1 : .72, [bx, by, br] = p.b, R = (u, v) => turn(bx, by, br, u * sx, v);
  sting(g, k, ...p.T, p.tm);
  // six legs, each a hip, a knee held up and out, and a dark point
  p.f.forEach(([x, up], i) => { const d = i < 3 ? -1 : 1, n = d < 0 ? i : 5 - i, h = R(d * (12 - n * 2), 4);
    if (p.grip && i === 5) { const G = p.grip, m = [mx(h[0], G[0], .7), mx(h[1], G[1], .7)]; str(g, [h, m], [4, 3.4], 21.1, k.L, { flat: 1, t: 4 }); return str(g, [m, G], [3.4, 2.4], 21.15, Z.night, { flat: 1, t: 4 }); }
    const F = [x, 60 - up], K = [thin || q === "h" ? mx(h[0], x, .8) : x + d * (2 - n * .7), Math.min(56, Math.max(h[1] - 3, 54 - p.kn + n * 4 - up * .7))], m = [mx(K[0], x, .5), mx(K[1], F[1], .5)]; str(g, [h, K], thin ? [3, 2.6] : [4, 3.6], 6 - n * .3, k.L, { flat: 1, t: n > 1 ? 1 : 3 }); str(g, [K, m], thin ? [2.6, 2.6] : [3.4, 3], 6.1 - n * .3, k.L, { flat: 1, t: n > 1 ? 1 : 3 }); str(g, [m, F], [3, 2], 6.2 - n * .3, Z.night, { flat: 1, t: 4 }); });
  // the comb runs along the back, tallest in the middle
  g.at(bx, by, br, g => { [[-13, 4], [-8, 7], [-2, 8], [4, 6]].forEach(([x, h], i) => g.sheet([[x, -5], [x - 1, -7 - h], [x + 2, -9 - h], [x + 5, -7 - h], [x + 6, -5]], 7 - i * .01, k.L, { t: i & 1 ? 1 : 2 }));
    // the shell: a wide low lid with a corner at each end, a row of studs along its edge, and the small worried face under the fold
    g.sheet([[-16, -5], [-12, -8], [0, -10], [12, -8], [16, -5], [13, 3], [8, 8], [-8, 8], [-13, 3]], 8, k.L, { t: (x, y) => { const e = -9 + Math.abs(x) * .22; return y > e + 3 && y < e + 5.2 && md(x + 1.5, 6) < 3 ? 5 : y > 1 ? 2 : y < -6 ? 4 : 3; } });
    if (p.gape) g.sheet(rg(1, 2.5, 5, 9, 4), 9, Z.night, { t: 1, e: 0 }); else g.sheet([[-4, 6], [-3, 2], [8, 2], [10, 6], [6, 5], [0, 5]], 9, Z.night, { t: 1, e: 0 }); }, { sx });
  p.e.forEach(([x, y, l, d], i) => watch(g, k, R(q === "w" ? i * 20 - 10 : i ? 7 : -3, -6), [x, y], l, d, low ? 25 : 10 + i));
  const S = R(p.el && q !== "o" ? -12 : 13, q === "h" ? -2 : 1), N = p.n; str(g, bd(S, [(S[0] + N[0]) / 2, Math.max(S[1], N[1]) + 2], N), [3.4, 2.6], 9.5, k.L, {}); g.at(N[0], N[1], N[2], g => tiny(g, k, N[3]));
  const [wx, wy, wa, op] = p.w, A = R(12, 0); if (p.el) { str(g, [A, p.el], [5, 5], 16, k.L, {}); str(g, [p.el, [wx, wy]], [5.5, 7], 17, k.L, {}); } g.at(wx, wy, wa, g => great(g, k, op, low)); };
}
// the tail. A small dog trots about with its mind on something else, and over it goes a wheel that is wider than it is, with thorns, and in the middle of the wheel somebody is looking at you
{
FIT.coil = { tuck: 0, wide: 1, tall: 1 };
const PI = Math.PI, lerp = (a, b, u) => a.map((v, i) => mx(v, b[i], u)), ease = u => u * u * (3 - 2 * u);
// a smooth line through a few points, then cut in equal steps
const thread = (Q, n = 8) => { const P = [], at = i => Q[Math.max(0, Math.min(Q.length - 1, i))]; for (let i = 0; i < Q.length - 1; i++) for (let j = 0; j < n; j++) { const u = j / n, [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)]; P.push([0, 1].map(q => .5 * (2 * b[q] + (c[q] - a[q]) * u + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * u * u + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * u * u * u))); } P.push(at(9e9)); return P; };
const even = (P, n) => { const D = [0]; for (let i = 1; i < P.length; i++) D.push(D[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const L = D.at(-1), R = []; for (let i = 0, j = 1; i <= n; i++) { const d = L * i / n; while (j < D.length - 1 && D[j] < d) j++; R.push(lerp(P[j - 1], P[j], (d - D[j - 1]) / (D[j] - D[j - 1] || 1))); } R.len = L; return R; };
// the wheel: from the rump up the left side, over, down, under and in. a0: where it begins, turns: how far it winds, r0 and r1: its size at the start and at the tip
const wheel = (root, cx, cy, r0, r1, a0, turns, o = {}) => { const P = [...root]; for (let i = 0; i <= 30; i++) { const u = i / 30, a = a0 + u * turns * TA, r = mx(r0, r1, u ** (o.pow || 1.7)); P.push([cx + C1(a) * r, cy + S1(a) * r * (o.flat || 1)]); } return P; };
// the tail itself. Its marks are measured along it and across it, and by its width, so they grow from the tip to the root. o.z(u): height, o.run: how far the clockwork has turned, o.thorn: their length, o.hook: how far they curl
const tail = (g, P, w0, w1, k, o = {}) => { const n = o.n || 46, E = even(P, n), z = o.z || (() => 3), wd = u => mx(w0, w1, u ** .9), sk = skin(k, 0, 0, 3), seam = o.seam ?? .8; let s = 40 + (o.run || 0) * 6;
  for (let i = 0; i < n; i++) { const u = i / n, [x, y, a, b] = PAPER.along(E, u), [X, Y, c, d] = PAPER.along(E, Math.min(.9999, (i + 1) / n)), r = wd(u) / 2, R = wd((i + 1) / n) / 2, f = 4 / Math.max(2.9, r), s0 = s, lit = b - a < 0 ? 1 : -1; s += E.len / n * f;
    g.sheet([[x + b * r - a * .6, y - a * r - b * .6], [X + d * R + c * .6, Y - c * R + d * .6], [X - d * R + c * .6, Y + c * R + d * .6], [x - b * r - a * .6, y + a * r - b * .6]], z(u) + i * .002, k.G, { t: (px, py) => { const v = (px - x) * b - (py - y) * a, h = (px - x) * a + (py - y) * b, low = v * lit < -r * .1; if (u > seam) return [k.C, low ? 2 : 4]; if (u > seam - .045) return [Z.ink, 1]; if (v < -r * .42) return [k.L, low ? 2 : 3]; const m = sk(s0 + h * f + v * f * .8, v * f * .3); return [m[0], Math.max(1, m[1] - (low ? 1 : 0))]; } }); }
  const T = o.count || 11; for (let j = 0; j < T; j++) { const u = (j + md(o.run || 0, 1)) / T * (seam - .1) + .1; if (u > seam - .03 || o.skip && o.skip(u)) continue; const [x, y, a, b] = PAPER.along(E, u), r = wd(u) / 2, l = (o.thorn ?? 4.6) * (1.12 - u * .5), h = o.hook ?? 3, p = (n, t) => [x + b * (r + n) + a * t, y - a * (r + n) + b * t]; g.sheet(h > 0 ? [p(-1.5, -1.6), p(-1.5, 2.6), p(l * .55, 2.2), p(l, 0), p(l, -h), p(l * .5, -h * .55), p(l * .45, -.4)] : [p(-1.5, -2.2), p(-1.5, 2.2), p(l, 0)], z(u) - .4, k.C, { t: j & 1 ? 4 : 3, e: 0 }); }
  return E; };
// who sits on the tip. It is always upright and it always looks at you. m: beak open, s: eye shut, dizzy: a cross for an eye
const bird = (g, x, y, z, k, o = {}) => g.at(x, y, o.a || 0, g => { g.sheet([[-2, -3], [-5.6, -4.6], [-4, -1.6], [-6, 0], [-3, 2]], z, k.L, { t: 3, e: 0 }); g.sheet([[-4, 0], [-3, -3], [0, -4.4], [3, -3], [4, 0], [2.6, 3], [-1, 4], [-3.4, 2.6]], z + .3, k.C, { t: 4 });
  const m = o.m || 0; g.sheet([[3, -2], [8.6, .4 - m], [3, 1.2]], z + .5, k.L, { t: 4, e: 0 }); g.sheet([[2.6, 1], [7 - m * .4, 1 + m * 1.3], [2.4, 3]], z + .4, k.L, { t: 2, e: 0 });
  if (o.s) g.sheet([-1.5, -.6, 4, 2], z + .8, Z.ink, { t: 0, e: 0 }); else { g.sheet([-1.5, -2.5, 4, 4], z + .8, Z.ink, { t: 0, e: 0 }); g.sheet([o.dizzy ? -1.5 : -.5, o.dizzy ? -.5 : -2.5, 2, 2], z + 1, Z.cream, { t: 5, e: 0 }); } }, { sx: o.k || 1, sy: o.k || 1 });
// its eye: a chameleon's turret, a cone of rings with a pinhole that goes where it likes and never to you. look: an angle, or null shut
const turret = (g, x, y, z, k, look, wide = 1) => { g.sheet(rg(x, y, 4 * wide, 10), z, k.G, { t: (a, b) => look === null ? 4 : a + b < x + y ? 4 : 2 }); if (look === null) return g.sheet([x - 3, y, 6, 2], z + .3, Z.ink, { t: 0, e: 0 }); const a = x + C1(look) * 1.3, b = y + S1(look) * 1.3; g.sheet(rg(a, b, 2.4 * wide, 8), z + .3, Z.cream, { t: 5, e: 0 }); g.sheet([a - 1 + C1(look) * .6, b - 1 + S1(look) * .6, 2, 2], z + .5, Z.ink, { t: 0, e: 0 }); };
const leg = (g, hx, hy, fx, fy, z, k, near, bend = 0) => { str(g, [[hx, hy], [(hx + fx) / 2 + bend, (hy + fy) / 2], [fx, fy - 2]], [4.4, 3], z, near ? k.C : k.L, { flat: 1, t: near ? 3 : 2 }); g.sheet([[fx - 2, fy - 3], [fx + 2, fy - 3], [fx + 4.5, fy], [fx - 2, fy]], z + .2, near ? k.L : Z.night, { t: near ? 4 : 4, e: 0 }); };
// the dog: a loaf, a ruff, a long nose, all a size too small. L: four feet [x, y, bend], far ones first. up: how far its head lies in front of the rest
const dog = (g, X, Y, k, o = {}) => g.at(X, 60, 0, g => { const y = (Y - 60) / .88, L = o.L; if (L) [[-8, 1], [7, 1], [-7, 3], [8, 3]].forEach(([hx, hy], i) => leg(g, hx, y + hy, (L[i][0] - X) / .88, (L[i][1] - 60) / .88, i < 2 ? 4 : 9, k, i > 1, L[i][2] || 0));
  g.at(0, y, o.a || 0, g => { g.sheet([[-12, -2], [-8, -5], [2, -4], [10, -6], [13, -1], [10, 5], [0, 3.4], [-8, 5], [-12, 3]], 8, k.L, { t: (u, v) => v > 1.5 ? 2 : 3 }); g.sheet([-9, -3, 3.4, 3.4], 8.4, k.C, { t: 3, e: 0 }); g.sheet([-3, -2.4, 2.4, 2.4], 8.4, k.C, { t: 3, e: 0 }); });
  g.at(o.hx ?? 12, y + (o.hy ?? -3), o.h || 0, g => { g.sheet([[-6, -4], [-3, -6], [0, 5], [-3, 7], [-5, 4], [-8, 3], [-7, 0]], 10, k.C, { t: 3 });
    g.at(-1, -5, o.ear || 0, g => g.sheet([[-2.5, 1], [-3, -8], [3, 0]], 9.6, k.C, { t: 2 })); g.at(2, -5, o.ear2 ?? .9, g => g.sheet([[-2.6, 1], [-1, -8], [2.6, 1]], 13, k.C, { t: 4 }));
    g.at(3, 2, (o.jaw || 0) * .45, g => { g.sheet([[-2, 0], [6, 1], [5, 3], [-1, 3.4]], 10.5, k.C, { t: 2, e: 0 }); if (o.tongue) g.sheet([[2.6, .6], [6, 1], [6.6, 1 + o.tongue], [3.6, 1.4 + o.tongue]], 12, k.C === Z.red ? Z.cream : Z.red, { t: 4, e: 0 }); });
    g.sheet([[-4, -5], [4, -6], [6, -1], [11, 0], [11, 3], [4, 3.4], [-3, 4]], 11, k.L, { t: (u, v) => u > 6 ? 4 : v < 1 ? 3 : 2 }); g.sheet([9, -1.4, 3.4, 3], 12, Z.ink, { t: 1, e: 0 }); turret(g, 2, -2, 12, k, o.look === undefined ? -1 : o.look, o.wide); }, { up: o.up || 0 }); }, { sx: .88, sy: .88 });
NAHUI.coil = function (g, t, q, k) { const W = S1(t * TA), V = C1(t * TA), f = Math.round(t * STATES[q]);
  const ring = (cx, cy, tw = 0, lean = 0) => wheel([[19, 51], [14, 42]], cx, cy, 15.4, 2.6, 2.75 + lean, 1.42 + tw, { pow: 2.1 });
  const bare = u => u > .57; // no thorns where the wheel runs close over its ears
  if (q === "m") { const ft = p => { const a = (t + p) * TA; return [S1(a) * 4.6, Math.max(0, C1(a)) * 4]; }, b = Math.abs(W) * -2, F = [[21, .5], [36, 0], [22, 0], [37, .5]].map(([x, p]) => { const [d, u] = ft(p); return [x + d, 60 - u, x < 30 ? -1.5 : 1]; }), lag = S1(t * 2 * TA - 1.2), E = tail(g, ring(32.6 - lag * .5, 25.6 + lag * .7), 9, 3.4, k, { run: t, skip: bare });
    bird(g, ...E.at(-1), 7, k, { a: lag * .12 }); return dog(g, 30, 51.4 + b, k, { L: F, h: -.12 + S1(t * 2 * TA - .7) * .1, look: -1.2 + W * .5, ear: -.2 + lag * .25, ear2: .8 + lag * .35, a: S1(t * 2 * TA) * .04, tongue: 3 }); }
  if (q === "w") { const j = f & 1 ? 1 : 0, cx = 26.6 + j, cy = 22; tail(g, wheel([[19, 54], [15, 46], [16, 37]], cx, cy, 11.6, 4, 2.7, 2.1, { pow: .9 }), 6.8, 4, k, { thorn: 6.6, hook: 0, run: t, count: 17, skip: u => u < .2 || u > .56 }); bird(g, cx + 1, cy, 9, k, { m: 2, k: 1.35 });
    return dog(g, 31, 55 + (f & 1) * .6, k, { L: [[17, 60], [42, 60], [20, 60], [45, 60]], h: .12, hy: -2, look: f * .8, wide: 1.2, ear: -1, ear2: -1.1 }); }
  if (q === "h") { const Q = [[[18, 53], [24, 43], [37, 28], [49, 17]], [[22, 44], [14, 48], [28, 57], [48, 53]], [[27, 46], [18, 48], [12, 38], [14, 25]], [[20, 50], [13, 42], [11, 27], [19, 13], [31, 11]], [[19, 51], [14, 39], [17, 19], [34, 10], [47, 22], [42, 36], [31, 33]]][f], up = [2, -9, -6, 0, 0][f], front = f === 1;
    const E = tail(g, thread(Q), [9, 8, 8, 9, 9][f], 4, k, { thorn: f ? 4.6 : 6.4, hook: f ? 3 : 0, z: front ? u => u < .22 ? 3 : 15 : undefined, run: f * .2, count: f ? 9 : 7 }), e = E.at(-1); bird(g, e[0], e[1], front ? 18 : 9, k, { m: f < 3 ? 2.4 : 0, a: [-.6, .1, 0, -.2, 0][f], k: f < 3 ? 1.2 : 1 });
    const F = [[[15, 60], [41, 60], [19, 60], [45, 60]], [[18, 50], [43, 48], [21, 52], [47, 47]], [[24, 55], [44, 53], [27, 56], [47, 54]], [[18, 60], [42, 60], [21, 60], [45, 60]], [[20, 60], [36, 60], [22, 60], [38, 60]]][f]; return dog(g, [30, 32, 35, 31, 30][f], 51 + up, k, { L: F, h: [.2, -.3, -.1, .15, 0][f], ear: [-1, .4, .5, 0, 0][f], ear2: [-1, .6, .2, .6, .9][f], look: f * 1.6, wide: 1.2, jaw: f && f < 3 ? 1 : 0 }); }
  if (q === "o") { const b = W, sw = S1(t * TA - .9), Q = [[19, 55], [15, 49], [16, 40 - b], [26, 37 - b], [31, 46], [24, 53], [17, 47], [21, 35 - b], [31, 32 - b], [40, 35 - b], [47, 38 - b], [51, 45], [51, 53], [47, 57]], E = tail(g, thread(Q), 7, 3.4, k, { z: u => u < .08 ? 5 : 9 + u * 6, thorn: 3.4, hook: 3, count: 12, n: 64, seam: .86 }), e = E.at(-1);
    bird(g, e[0] - 2, 55.4, 17, k, { a: PI + .15 + sw * .15, dizzy: f & 1, m: 1.5 + sw }); return dog(g, 26, 54 + b * .4, k, { L: [[13, 60], [36, 60], [17, 60], [34, 60]], h: -.2 + V * .14, hx: 10, hy: -5, up: 6, look: t * TA, wide: 1.25, jaw: .7, ear: -.9, ear2: 1.6 }); }
  if (q === "z") { const b = (1 - V) / 2; const E = tail(g, thread([[22, 49], [19, 43 - b], [31, 39 - b], [45, 42 - b], [49, 49], [41, 55], [27, 55], [15, 53], [14, 44], [19, 36 - b]]), 8, 4, k, { z: u => u < .42 ? 3 : 10 + u * 4, thorn: 3.6, count: 13 }), e = E.at(-1); bird(g, e[0] + 1, e[1] - 2, 14.5, k, { s: f === 2 });
    return dog(g, 31, 47 - b, k, { h: .3, hx: 9, hy: 2, up: 6, look: null, ear: -.9, ear2: -1.2 }); }
  // idle: three ticks and a rest. Then the dog looks round, and the wheel holds its breath and the bird is asleep, of course it is
  const tick = [0, .33, .28, .28, .66, .6, .6, .6, .6, .6, 1.06, 1][f], caught = f > 5 && f < 10, tw = [0, .05, .02, .02, .06, .03, 0, 0, 0, 0, .07, .02][f], up = [0, 0, 0, 0, 0, .3, .8, 1, 1, .6, .1, 0][f], tap = f === 2 || f === 4 ? 2 : 0;
  const E = tail(g, ring(32.6, 25.4, tw), 9, 3.4, k, { run: tick, skip: bare }); bird(g, ...E.at(-1), 7, k, { s: caught }); dog(g, 30, 51.4 + (f > 5 && f < 9 ? 1 : 0), k, { L: [[20, 60], [36, 60], [23, 60], [38 + tap / 2, 60 - tap]], h: .16 - up * .7, look: caught ? -2.2 : [.6, .6, .2, 0, .3, 0][f] ?? .5, ear: -up * .3, ear2: .95 - up * .9, tongue: caught ? 0 : 3 }); };
}
// the ears. A desert hare in front, a grasshopper behind, an owl moth's ruff at the seam. The ears are longer than all the rest and do the acting; inside them it is night.
// One body, many poses: hip, waist, chest, head [x, y, angle, face], knees and heels [near, far], paws, ears [angle, turn (1 inside, -1 back), fold of the tip, length]
{
const SKY = [[.24, .1], [.38, -.45], [.46, .4], [.62, -.05, 1], [.8, .3], [.86, -.3]], MOON = ["0110", "1100", "1100", "0110"], CUT = .56;
const wide = u => mx(...[[.3, .5, 0, .15], [.5, .85, .15, .35], [.85, 1, .35, .6], [1, .82, .6, .82], [.82, .5, .82, .93], [.5, .12, .93, 1.01]].filter(p => u >= p[2] && u < p[3]).map(([a, b, c, d]) => [a, b, (u - c) / (d - c)])[0]) * 5.8;
// a flat piece of ear from u0 to u1, cut in its own turned frame
const cutEar = (u0, u1, L, s, o = 0) => { const U = [u0, ...[.15, .35, .6, .82, .93].filter(u => u > u0 && u < u1), u1], P = d => U.map(u => [(u - o) * L, d * wide(u) * s]); return [...P(-1), ...P(1).reverse()]; };
const ear = (g, x, y, [a, turn, fold, L], z, k, tw) => {
  const piece = (g, u0, u1, o, side, z) => { const W = Math.max(.42, Math.abs(turn)); g.at(0, 0, 0, g => {
    if (side < 0) return g.sheet(cutEar(u0, u1, L, 1, o), z, k.G, { t: (u, v, X, Y) => { const p = u / L + o; if (p > .87) return [Z.night, v < 0 ? 3 : 2]; if (Math.abs(v) < .9) return [k.G, 1]; return skin(k, 0, 0, v < 0 ? 4 : 3)(X - Math.round(x), Y - Math.round(y)); } });
    g.sheet(cutEar(u0, u1, L, 1, o), z, k.G, { t: (u, v) => v < 0 ? 4 : 3 });
    const S = SKY.map(([u, v, m], i) => { const [X, Y] = g.spot((u - o) * L, v * 3.4); return [Math.floor(X), Math.floor(Y), m, i]; }).filter((_, i) => SKY[i][0] > u0 && SKY[i][0] < u1 && (W > .7 || Math.abs(SKY[i][1]) < .2));
    g.sheet(cutEar(Math.max(.1, u0), Math.min(.94, u1), L, .68, o), z + .3, Z.night, { e: 0, t: (u, v, X, Y) => { for (const [a, b, m, i] of S) { const p = X - a, q = Y - b, on = k.lit === undefined ? i !== tw : md(i / 6 - k.lit, 1) < .5; if (m ? (MOON[q + 1] || "")[p + 1] === "1" : p >= 0 && p < 2 && q >= 0 && q < 2) return [Z.cream, on ? 5 : 2]; } return u / L + o < .2 ? [k.C, 2] : [Z.night, v < 0 ? 1 : 2]; } });
  }, { sy: W }); };
  g.at(x, y, a, g => { if (Math.abs(fold) < .1) return piece(g, 0, 1, 0, turn, z); piece(g, 0, CUT, 0, turn, z); g.at(CUT * L, 0, fold, g => piece(g, CUT, 1, CUT, Math.abs(fold) > 1.7 ? -turn : turn, z + 1)); }); };
// thigh of a grasshopper, marked with chevrons; a thin hooked shin; the long foot of a hare
const leap = (g, [hx, hy], [kx, ky], [fx, fy, fa = 0], z, k, d) => { const l = Math.hypot(kx - hx, ky - hy), m = Math.hypot(fx - kx, fy - ky);
  g.at(kx, ky, Math.atan2(fy - ky, fx - kx), g => { g.sheet([[-1, -1.6], [m, -1.2], [m, 1.2], [-1, 1.6]], z, k.C, { t: d ? 2 : 3 }); g.sheet([[m * .5 - 4, 1], [m * .5 + 3, 1], [m * .5 + 2, 3.2]], z - .1, k.C, { t: d ? 1 : 2, e: 0 }); });
  g.at(fx, fy, fa, g => g.sheet([[-2, -3], [3, -3], [11, -1], [12, 1], [-2, 1]], z + .3, k.C, { t: d ? 2 : 4 }));
  g.at(hx, hy, Math.atan2(ky - hy, kx - hx), g => g.sheet([[-4, -2], [-1, -5], [5, -5], [l - 5, -2.2], [l + 1, -1.8], [l + 2, 0], [l + 1, 1.8], [l - 5, 2], [5, 4], [-2, 4]], z + .5, k.L, { t: (u, v) => md(u + Math.abs(v) * 1.1, 6) < 2.2 && u < l - 5 ? [k.C, d ? 2 : 3] : v < 0 ? (d ? 2 : 4) : d ? 1 : 3 })); };
const plank = (g, [ax, ay], [bx, by], w0, w1, z, k, base) => { const l = Math.hypot(bx - ax, by - ay) || 1, X = (bx - ax) / l, Y = (by - ay) / l, p = (u, v) => [ax + X * u - Y * v, ay + Y * u + X * v]; g.sheet([p(-w0 * .5, -w0 * .22), p(-w0 * .2, -w0 * .5), p(l, -w1 * .5), p(l + w1 * .35, -w1 * .2), p(l + w1 * .35, w1 * .2), p(l, w1 * .5), p(-w0 * .2, w0 * .5), p(-w0 * .5, w0 * .22)], z, k.G, { t: (x, y) => skin(k, Math.round(ax), Math.round(ay), base)(x, y) }); };
const paw = (g, x, y, [px, py], bend, z, d) => { const e = [(x + px) / 2 + bend, (y + py) / 2]; str(g, [[x, y], e, [px, py - 1]], [5, 3], z, Z.night, { flat: 1, t: d ? 2 : 3 }); g.sheet([[px - 2, py - 3], [px + 2, py - 3], [px + 5, py], [px - 2, py]], z + .2, Z.night, { t: d ? 2 : 4 }); };
const draw = (g, k, P) => { const [x, y, a, f = 1] = P.hd, at = (u, v) => [x + (C1(a) * u - S1(a) * v) * f, y + S1(a) * u + C1(a) * v];
  leap(g, [P.hip[0] + 3, P.hip[1]], P.K[1], P.F[1], 1, k, 1); paw(g, P.sh[0] + 3, P.sh[1] + 2, P.H[1], P.el || 0, 2, 1);
  plank(g, P.hip, P.mid, 14, 13, 4, k, 3); plank(g, P.mid, P.sh, 13, 17, 4.5, k, (u, v) => v < P.sh[1] ? 4 : 3); paw(g, P.sh[0], P.sh[1] + 3, P.H[0], P.el || 0, 6, 0);
  leap(g, P.hip, P.K[0], P.F[0], 7, k, 0);
  const nx = mx(P.sh[0], x, .5), ny = mx(P.sh[1], y, .5), na = P.ruff ?? Math.atan2(ny - y, nx - x - 8 * f) + .45 * f; const N = P.tuft || 6; for (let i = 0; i < N; i++) { const b = na + (i - (N - 1) / 2) * .55, l = (P.tl || 9) - (i & 1) * 2, c = C1(b + 1.57) * 3, e = S1(b + 1.57) * 3; g.sheet([[nx + c, ny + e], [nx + C1(b) * l, ny + S1(b) * l], [nx - c, ny - e]].map(([u, v]) => [u, Math.min(v, 60)]), 8 + (i & 1) * .5, Z.cream, { t: i & 1 ? 3 : 4 }); }
  ear(g, ...at(-1, -4), P.E[1], P.back ?? 7.5, k, P.tw); ear(g, ...at(-4, -3), P.E[0], P.front ?? 12, k, P.tw === undefined ? undefined : (P.tw + 3) % 6);
  g.at(x, y, a * f, g => { g.sheet([[-6, -2], [-3, -5], [3, -5], [8, -1.5], [15, 1], [15, 4], [10, 4.6], [4, 3.6], [0, 5], [-5, 3]], 10, k.L, { t: (u, v) => v < -1 + u * .15 ? 4 : 3 }); g.sheet([[0, 2], [9, 2], [8, 4], [2, 4]], 10.2, k.L, { t: 1, e: 0 }); g.sheet([13, .6, 3, 2.4], 10.4, k.C, { t: 3, e: 0 }); g.sheet([[10, 4], [13, 4], [12.6, 5 + (P.jaw || 3)], [10.6, 5 + (P.jaw || 3)]], 9.9, Z.cream, { t: 5, e: 0 });
    // its eye: a blank pale lens sunk in the skull, and somebody thin who passes behind it
    const s = P.eye ?? 0, r = P.r || 4.2; if (P.shut) { g.sheet(rg(2, -3, 3.8, 9), 11, k.L, { t: 3 }); return g.sheet([-1.5, -2.5, 7, 2], 11.2, Z.ink, { t: 1, e: 0 }); }
    const lens = r => [[2 - r, -2], [2 - r * .5, -2 - r * .8], [2 + r * .4, -2 - r * .8], [2 + r, -1.4], [2 + r * .5, -2 + r * .7], [2 - r * .5, -2 + r * .7]]; g.sheet(lens(r + 1.2), 11, Z.ink, { t: 1, e: 0 }); g.sheet(lens(r), 11.2, Z.cream, { t: (u, v) => Math.abs(u - 2 - s) < 1.05 && v > -4 ? 1 : 5, e: 0 }); }, { sx: f }); };
const mixP = (A, B, u) => Array.isArray(A) ? A.map((v, i) => mixP(v, B[i] ?? v, u)) : typeof A === "number" ? mx(A, B, u) : B, pose = (A, B, u) => { const O = { ...B }; for (const n in A) O[n] = n in B ? mixP(A[n], B[n], u) : A[n]; return O; };
const REST = { hip: [26, 50], mid: [31, 49], sh: [36, 47], hd: [40, 37, .06, 1], K: [[11, 31], [19, 35]], F: [[14, 59], [23, 59]], H: [[36, 60], [42, 60]], E: [[-1.85, 1, 0, 31], [-1.3, -.8, 0, 30]] };
const LOW = { hip: [21, 50], mid: [29, 49], sh: [36, 50], hd: [40, 54, .1, 1], K: [[15, 25], [23, 32]], F: [[12, 59], [18, 59]], H: [[42, 60], [46, 60]], E: [[-3.33, 1, 0, 28], [-3.1, -.8, 0, 26]], r: 5, jaw: 1, back: 3, ruff: -2, tuft: 4, tl: 11 };
const FLY = { hip: [28, 35], mid: [27, 23], sh: [37, 20], hd: [42, 19, -.06, 1], K: [[20, 42], [25, 45]], F: [[10, 46, 1.15], [18, 47, 1.15]], H: [[52, 32], [56, 27]], E: [[-3.05, 1, 0, 30], [-2.8, -.8, 0, 28]], ruff: 1.7 };
const FLOP = { hip: [20, 53], mid: [21, 46], sh: [26, 40], hd: [29, 33, .3, 1], K: [[35, 57], [37, 47]], F: [[47, 49, -.8], [43, 59]], H: [[13, 60], [35, 49]], E: [[.02, 1, 1.5, 28], [-2.1, 1, -1.9, 30]], jaw: 4, el: -2 };
const DOZE = { hip: [24, 53], mid: [30, 53], sh: [34, 53], hd: [38, 53, .1, 1], K: [[14, 40], [22, 43]], F: [[12, 59], [19, 59]], H: [[40, 60], [44, 60]], E: [[-3.28, -.8, 0, 27], [-1.5, 1, 0, 30]], shut: 1, jaw: 2, ruff: -2 };
FIT.ears = { tuck: 0, wide: 1, tall: 1 };
NAHUI.ears = function (g, t, q, k) { const { w, v, j } = st3(t, q), n = Math.round(t * STATES[q]);
  if (q === "w") return draw(g, k, { ...LOW, K: [[15 + (n & 1) * 2, 25 + (n & 1)], LOW.K[1]], hd: [40, 54 + (n >> 1 & 1), .06, 1], eye: n & 1 ? 1 : 0 });
  if (q === "h") return draw(g, k, [FLY, { ...FLY, hd: [43, 21, .15, 1], H: [[53, 36], [56, 32]], E: [[-2.8, 1, 0, 28], [-2.6, -.8, 0, 26]] }, { ...pose(FLY, REST, .5), F: [[12, 49, .7], [20, 50, .7]], E: [[-2.35, 1, 0, 28], [-2.05, -.8, 0, 25]], ruff: undefined }, { ...pose(REST, LOW, .6), E: [[-1.3, 1, 0, 30], [-.9, -.8, 0, 28]], ruff: undefined, tuft: 6, tl: 9, back: 7.5 }, { ...REST, hd: [40, 39, .1, 1], E: [[-2.05, 1, 0, 30], [-1.5, -.8, 0, 29]] }][n]);
  if (q === "o") return draw(g, k, { ...FLOP, hd: [29 + w, 33 + v, .3 + w * .08, 1], F: [[47, 49 + v, -.8 + w * .15], [43, 59]], E: [[.02 + w * .06, 1, 1.5 + v * .12, 28], [-2.1 + v * .1, 1, -1.9 + w * .15, 30]], jaw: 4 + w });
  if (q === "z") return draw(g, k, { ...DOZE, E: [DOZE.E[0], [-1.5 + w * .1, [1, .5, -1, -.5][n], 0, 30]], hd: [38, 53 + (n > 1 ? 1 : 0), .1, 1] });
  if (q === "m") { const a = [-1.6, -2.1, -2.6, -2.65, -2.3, -1.7, -1.4, -1.45][n], P = [pose(REST, LOW, .3), pose(REST, FLY, .25), pose(REST, FLY, .5), pose(REST, FLY, .4), pose(REST, FLY, .1), pose(REST, LOW, .4), pose(REST, LOW, .2), REST][n]; return draw(g, k, { ...P, E: [[a, 1, 0, 30], [a + .4, -.8, 0, n === 1 || n === 2 ? 27 : 28]], back: 7.5, ruff: undefined, tuft: 6, tl: 9 }); }
  // frozen, frozen, frozen. One ear goes round behind by itself. Then, in one frame, the whole head is looking the other way
  const back = n >= 6 && n < 10, E = back ? [[[-1.42, -.8, 0, 28], [-2, 1, 0, 30]], [[-1.42, -.8, 0, 28], [-2, 1, 0, 30]], [[-1.35, -.5, 0, 28], [-2, 1, 0, 30]], [[-1.2, .6, 0, 28], [-2, 1, 0, 30]]][n - 6] : [REST.E, REST.E, REST.E, [REST.E[0], [-1.45, -.45, 0, 30]], [[-1.95, .8, 0, 31], [-1.2, .6, 0, 30]], [[-2.1, .6, 0, 30], [-1.15, .8, 0, 30]], 0, 0, 0, 0, [[-1.4, .8, 0, 31], [-1.75, -.8, 0, 30]], [[-1.75, 1, 0, 31], [-1.4, -.8, 0, 30]]][n];
  draw(g, k, { ...REST, hd: back ? [39, 35, -.04, -1] : REST.hd, E, eye: [-3, -3, -2, -1, 0, 1, 1, 1, 0, -1, 2, 3][n], tw: n >> 1 }); };
}
// the eye. An owl in a coat, with a lynx's ears and a pangolin's chest. Its one eye is a machine: a toothed wheel, a white, an iris of six leaves, and a hole.
// The body never moves, only the eye does. In the hole you can see a door standing open, and who stands in it. It blinks, and the door is empty.
{
FIT.eye = { tuck: 0, wide: 1, tall: 1 };
const flip = (d, P, x = 32) => P.map(([a, b]) => [x + d * a, b]);
// a foot that holds on: three toes that arch up and come down on a claw
const grip = (g, x, y, z, m, c = 0) => { for (const [d, l] of [[-1, 5], [1, 6], [0, 0]]) { const X = x + d * (l - c), h = d ? 0 : 1; g.sheet([[x - 2 + d, y - 6], [x + 2 + d, y - 6], [X + 2, y - 3 + h], [X + 1.5, y - 1], [X - 1.5, y - 1], [X - 2, y - 3 + h]], z + h, m, { t: d > 0 ? 2 : 3 }); g.sheet([[X - 1.5, y - 2], [X + 1.5, y - 2], [X + d * 1.5, y + .5]], z + 1.5, Z.cream, { t: 5, e: 0 }); } };
// a wing: an arm from the shoulder to the wrist, and four long feathers from the wrist. a, b: where the first and the last one point
const wing = (g, d, k, z, [sx, sy], [wx, wy], a, b, len, n = 4) => { for (let i = 0; i < n; i++) { const u = i / (n - 1), A = mx(a, b, u), L = len * (1 - u * .22), c = C1(A), s = S1(A), p = (l, r) => [wx + c * l - s * r, wy + s * l + c * r]; g.sheet(flip(d, [p(-2, -2), p(L * .55, -3), p(L * .85, -2.4), p(L, 0), p(L * .8, 2.4), p(L * .5, 2.8), p(-2, 2)]), z - i, k.L, { t: (x, y) => { const l = ((x - 32) * d - wx) * c + (y - wy) * s; return l > L * .52 && l < L * .52 + 2.6 || l > L * .8 ? [k.C, d < 0 ? 4 : 3] : (i & 1 ? 2 : 3) - (d > 0 ? 1 : 0) + (d < 0 && !i ? 1 : 0); } }); }
  g.sheet(flip(d, [[sx - 4, sy + 3], [sx - 2, sy - 3], [wx - 1, wy - 3.5], [wx + 3, wy], [wx + 1, wy + 5], [sx, sy + 6]]), z + 1, k.L, { t: d < 0 ? 4 : 2 }); };
// scales as on a roof, the upper over the lower. up: 0 lying flat, 1 standing on end
const scales = (g, k, x, y, up, rows, j, w = 1, gap = 0) => { for (let r = 0; r < rows; r++) { const n = r & 1 ? 2 : 3; for (let i = 0; i < n; i++) { const u = i - (n - 1) / 2; if (gap && !u) continue; const X = x + u * 10 * w + Math.sign(u) * gap, Y = y + r * 5.5, a = u * .06 + up * (u * .6 + Math.sign(u) * .25) + (i + r & 1 ? j : -j) * .12, l = 10.5 + up * 2, c = C1(a), s = S1(a), p = (q, h) => [X + q * c + h * s, Y - q * s + h * c], sk = skin(k, X - 1.2, Y + 3, up > .8 ? 4 : 3);
    g.sheet([p(-5.4, 0), p(5.4, 0), p(5.4, l * .45), p(0, l), p(-5.4, l * .45)], 16 - r * 1.6, k.G, { t: (a, b) => { const q = (a - X) * c - (b - Y) * s, h = (a - X) * s + (b - Y) * c, v = sk(q + X, Y + 3), f = q > .8 ? 1 : 0; if (h > l - 1.6 - Math.abs(q) * .95) return 4 - f; if (Math.abs(q) > 2.4 || h > l - 3.2) return 3 - f; return Array.isArray(v) ? [v[0], Math.max(1, v[1] - f)] : v - f; } }); } } };
// the same scales on end: a wreath of them round the eye, like a pine cone in the fire
const spikes = (g, k, x, y, r0, r1, n, z, j, o = 0) => { for (let i = 0; i < n; i++) { const a = (i + o) / n * TA - Math.PI / 2 + (i & 1 ? j : -j) * .05, l = r1 + (i & 1 ? j : -j) * .8, c = C1(a), s = S1(a); if (s > .8) continue; const p = (h, q) => [x + c * h - s * q, y + s * h + c * q], sk = skin(k, -1.2, 3, 4), lt = c + s < -.3 ? 0 : 1;
    g.sheet([p(r0, -3.6), p(mx(r0, r1, .45), -4.6), p(l, 0), p(mx(r0, r1, .45), 4.6), p(r0, 3.6)], z + (i & 1) * .6, k.G, { t: (u, v) => { const h = (u - x) * c + (v - y) * s, q = -(u - x) * s + (v - y) * c, on = md(i / n * 2 - k.lit * 2, 1) < .5; if (Math.abs(q) > 1.7) return q * (c - s) > 0 ? 3 - lt : 4 - lt; const w = sk(q, 3); return Array.isArray(w) ? on ? [Z.cream, 5] : [k.A, k.A.id === "ink" ? 1 : 3] : w; } }); } };
// a lynx's ear: it stands up, and has a brush on the end
const ear = (g, d, k, lay, fl, el = 1) => g.at(d * 11, -8, d * lay, g => { g.sheet([[d * -7, 1], [d * 5, 4], [d * 5.5, -4], [d * 4, -12], [d * 1.5, -11]], 18, k.L, { t: d < 0 ? 4 : 2 }); g.sheet([[d * -3, 2], [d * 3, 2], [d * 3, -7]], 18.5, k.C, { t: d < 0 ? 2 : 1, e: 0 }); g.sheet([[d * 1, -9], [d * 4.5, -9], [d * (5.5 + fl), -14.5], [d * (3 + fl), -14.5]], 18.8, k.C, { t: 4, e: 0 }); }, { sy: el });
// the eye, in the frame of the head. e: look x y, p the hole, spin, lid from the side, up: how it stands to the world
const orb = (g, k, e) => { const R = e.R || 12.5, I = k.I, clip = (r, f) => (x, y) => Math.hypot(x, y) > r ? null : typeof f === "function" ? f(x, y) : f, x0 = e.x || 0, y0 = e.y || 0, p = e.p;
  g.sheet(rg(0, 0, R, 20), 24, Z.night, { t: (x, y) => md(Math.atan2(y, x) / TA * 9 + e.spin, 1) < .45 && Math.hypot(x, y) > R - 2.4 ? [I, 4] : 1, e: 0 });
  g.sheet(rg(0, 0, R - 2, 18), 25, Z.cream, { t: (x, y) => x + y > 9 ? 3 : 5, e: 0 }); if (e.blank) return;
  g.sheet(rg(x0, y0, 8.6, 18), 26, I, { e: 0, t: clip(R - 2.2, (x, y) => { const r = Math.hypot(x - x0, y - y0), a = Math.atan2(y - y0, x - x0), i = Math.floor(md((a - e.spin * .7 - Math.acos(Math.min(1, Math.max(p, 1) / Math.max(r, .1)))) / TA * 6, 6)); return r > 7.6 ? 1 : [4, 2, 3][i % 3]; }) });
  if (p < .5) return; const sl = e.slit || 1; g.sheet(rg(x0, y0, p * sl, 12, p), 27, Z.ink, { e: 0, t: clip(R - 2.2, 0) });
  // the door, and you
  if (e.door) g.at(x0, y0, -e.a, g => { const w = e.door / 2, y = e.you; g.sheet([[-w, 3], [-w, -3], [-w + 1, -4.6], [w - 1, -4.6], [w, -3], [w, 3]], 27.4, I === Z.red ? Z.cream : Z.gold, { t: 4, e: 0 }); g.sheet([[-w, 3], [w, 3], [w + 1.5, 5.4], [-w - 1.5, 5.4]], 27.4, I, { t: 2, e: 0 }); if (y) g.sheet([[-y * .16 - .3, 3 - y], [y * .16 + .3, 3 - y], [y * .32 + .3, 3.6], [-y * .32 - .3, 3.6]], 27.8, Z.ink, { t: 0, e: 0 }); });
  else g.sheet([x0 - p * .7 * sl - 1, y0 - p * .7 - 1, 2, 2], 27.6, Z.cream, { t: 5, e: 0 }); };
const lid = (g, k, R, u, m) => { const r = R - 1.6, c = r - 2 * r * u; g.sheet(rg(0, 0, r, 18), 29, m, { e: 0, t: (x, y) => { const q = x - c + (y * y) / (r * r) * 3; return q < 0 ? null : q < 2 ? 5 : Math.floor(q / 4) & 1 ? 3 : 4; } }); };
const beak = (g, k, o = 0) => { if (o) { g.sheet([[-3, 12], [3, 12], [1, 16 + o]], 27, k.I, { t: 1, e: 0 }); g.sheet([[-2, 13], [2, 13], [0, 16 + o]], 28, Z.red, { t: 4, e: 0 }); } g.sheet([[-4, 9], [4, 9], [3, 14], [0, 18 - o * .6], [-3, 14]], 30, k.I, { t: x => x < 0 ? 4 : 2 }); };
const head = (g, k, h) => g.at(h.x, h.y, h.a, g => { if (!h.bare) for (const d of [-1, 1]) ear(g, d, k, h.ear || 0, h.fl || 0, h.el || .9);
  if (!h.bare) g.sheet([[-15, -8], [-6, -12], [6, -12], [15, -8], [17, 1], [12, 12], [5, 15], [-5, 15], [-12, 12], [-17, 1]], 20, k.L, { t: (x, y) => x > 8 ? 2 : 3 });
  g.sheet(rg(0, 0, h.bare ? 13.4 : 16, 22, h.bare ? 13.4 : 14.5), 22, k.C, { t: (x, y) => md(Math.atan2(y, x) / TA * 12 + .5, 1) < .4 ? 3 : 4, e: 0 });
  h.eye(g); const b = h.brow || 0; if (b < 9) g.sheet([[-17, -11 + b], [-9, -12.5], [9, -12.5], [17, -11 + b], [12, -8 + b], [0, -5 + b], [-12, -8 + b]], 31, k.L, { t: x => x < 0 ? 4 : 2 }); beak(g, k, h.open || 0); }, { up: -1 });
const trunk = (g, k, P, m, t = 1) => g.sheet(P, 6, m, { t, e: 0 });

NAHUI.eye = function (g, t, q, k0) { const k = { ...k0, I: k0.G === Z.gold ? Z.red : Z.gold }, { w, v, j } = st3(t, q);
  if (q === "z") { const f = Math.floor(t * 4 + .01), b = [0, 1, 2, 1][f]; for (const d of [-1, 1]) grip(g, 32 + d * 7, 60, 16, k.I, 1);
    trunk(g, k, [[17, 40], [47, 40], [49, 52], [42, 58], [22, 58], [15, 52]], Z.night, 1);
    for (const d of [-1, 1]) wing(g, d, k, 17, [14, 40 + b], [17, 43 + b], 1.75, 2.25, 17);
    head(g, k, { x: 32, y: 39 + b, a: 0, ear: 1.15, el: .6, brow: 2, eye: g => { orb(g, k, { R: 12.5, spin: .2, blank: 1 }); g.sheet(rg(0, 0, 10.8, 18), 28, k.G, { e: 0, t: (x, y) => y > 6 - (f === 2 ? 2 : 0) ? (f && Math.abs(x - [0, -4, 0, 4][f]) < 1.5 ? [Z.ink, 0] : [k.I, 4]) : [4, 3, 1][md(Math.floor(y + 12), 3)] }); g.sheet([-2, 1, 4, 3], 29, k.I, { t: 3 }); } }); return; }
  if (q === "m") { const f = Math.round(t * 8), sw = w * 1.6; for (const d of [-1, 1]) { const p = t * TA + (d > 0 ? Math.PI : 0), x = 32 + d * 5 + C1(p) * 5, y = 60 - Math.max(0, S1(p)) * 6; hoops(g, [[32 + d * 6 + sw, 48], [mx(32 + d * 6, x, .7) + 1.5, y - 8], [x, y - 4]], 7, 4, 7 + d, k.L, k.C, 5); grip(g, x + 1, y, 9 + d, k.I, S1(p) > .1 ? 3 : 0); }
    trunk(g, k, flip(1, [[-14, 30], [14, 30], [15, 42], [8, 49], [-8, 49], [-15, 42]], 32 + sw), Z.night, 1); scales(g, k, 32 + sw, 33, 0, 3, 0, 1); g.at(sw, 0, 0, g => { for (const d of [-1, 1]) wing(g, d, k, 17, [15, 34], [18, 37 - d * w], 1.45 - .12 * d * v, 1.95 - .2 * d * v, 16); });
    return head(g, k, { x: 33, y: 26, a: 0, fl: -v, eye: g => orb(g, k, { x: 2.4, p: 4.4, spin: t }) }); }
  if (q === "w") { for (const d of [-1, 1]) grip(g, 32 + d * 9, 60, 13, k.I, -1); trunk(g, k, [[20, 40], [44, 40], [42, 57], [22, 57]], Z.night, 1);
    spikes(g, k, 32, 35, 11, 23.1, 12, 7, j); spikes(g, k, 32, 35, 11, 18.6, 12, 11, -j, .5);
    return head(g, k, { x: 32 + j * .5, y: 35, a: 0, bare: 1, brow: 1, eye: g => orb(g, k, { R: 12.6, p: 7, slit: .24, spin: t * 3 }) }); }
  if (q === "h") { const f = Math.round(t * 5), H = [[29, 23, -.34], [28, 23, -.45], [31, 24, -.15], [34, 29, .12], [33, 26, 0]][f], W = [[13, 41, 1.35, 1.75, 17], [15, 35, -1.35, .1, 13], [17, 37, -.1, 1.2, 11], [18, 40, 1, 1.7, 17], [18, 40, 1.42, 1.9, 18]][f]; for (const d of [-1, 1]) { grip(g, 32 + d * 9, 60, 9, k.I, 0); wing(g, d, k, 5, [12, 35], [W[0], W[1]].map((n, i) => i ? n : n - 3), W[2], W[3], W[4], f < 3 ? 3 : 4); }
    trunk(g, k, [[21, 32], [43, 32], [43, 44], [41, 54], [23, 54], [21, 44]], Z.night, 1); scales(g, k, 32, 34.5, [0, .5, .4, .1, 0][f], 3, 0, [.8, .9, 1, 1, 1][f]);
    head(g, k, { x: H[0], y: H[1], a: H[2], ear: [.3, .5, .4, .2, 0][f], el: [.6, .5, .8, .9, .9][f], brow: f < 3 ? 9 : 0, open: [4, 4, 3, 0, 0][f], eye: g => orb(g, k, { R: [14.5, 14, 13, 12.5, 12.5][f], blank: f < 3, p: f === 3 ? 1.2 : 3, spin: -t * 2 }) });
    if (f < 2) { const [x, y] = H, n = [27, 23][f], r = [6, 3.5][f]; g.sheet([[32 - n, y], [x - 9, y - r], [x + 9, y - r], [32 + n, y], [x + 9, y + r], [x - 9, y + r]], 25.4, Z.cream, { t: 5, e: 0 }); } return; }
  if (q === "o") { for (const d of [-1, 1]) { grip(g, 32 + d * 9, 60, 9, k.I, -1); wing(g, d, k, 20, [14, 38], [14.5, 46 + w * d * .7], 1.08, 1.5, 12.5); }
    trunk(g, k, [[20, 36], [44, 36], [47, 48], [40, 57], [24, 57], [17, 48]], k.C, (x, y) => Math.floor(y / 3) & 1 ? 3 : 4); scales(g, k, 32, 39.5, .25, 3, w, .62, 3);
    return head(g, k, { x: 32.5 + v, y: 29 + w, a: .42 + v * .12, ear: .6, el: .6, brow: -1, open: 3 + w, eye: g => orb(g, k, { y: -11.5, x: w * 2, p: 2, spin: t }) }); }
  // idle: right, left, then the hole opens; the head goes over to see better; back; the blink
  const f = Math.floor(t * 12 + .01), look = [2.6, 2.4, -2.6, -2.4, 0, 0, 0, 0, 0, 0, 0, 0][f], a = [0, 0, 0, 0, 0, -.12, .5, 1.5, 1.62, .6, -.1, 0][f], p = [3, 3.4, 3.4, 4, 5.4, 6.8, 6.8, 6.8, 7, 6.8, 6, 5][f], door = [0, 0, 0, 0, 2, 6, 6, 6, 6, 6, 6, 6][f], you = [0, 0, 0, 0, 0, 0, 2.6, 3.8, 5, 5, 5, 0][f];
  for (const d of [-1, 1]) { grip(g, 32 + d * 7, 60, 9, k.I); wing(g, d, k, 17, [15, 37], [18, 40], 1.42, 1.9, 18); }
  trunk(g, k, [[18, 32], [46, 32], [47, 44], [41, 54], [23, 54], [17, 44]], Z.night, 1); scales(g, k, 32, 34.5, 0, 3, 0);
  head(g, k, { x: 31.6, y: 26, a, ear: [0, 0, 0, 0, 0, -.1, .2, .1, -.1, .2, .1, 0][f], fl: [0, 0, 0, 0, 0, 1, -2, -1, 0, 2, 1, 0][f], el: [.9, .9, .9, .9, .9, .7, .5, .6, .6, .45, .7, .9][f], eye: g => { orb(g, k, { x: look, p, door, you, a, spin: f / 12 }); if (f > 9) lid(g, k, 12.5, f === 10 ? .5 : 1, k.G); } }); };
}
// the fan. A small vain bird with a lion's mane and its own eyes shut, in front of a folding fan of eight leaves that does the looking for it
{
FIT.fan = { tuck: 0, wide: 1, tall: 1 };
const D = TA / 360, IRIS = [[2, 4], [3, 3], [4, 2], [3, 3], [2, 4], [3, 4], [4, 2], [3, 3]];
// an eye at the end of a leaf: a drop of card, and in it a lid that lifts. o: 0 shut, 1 heavy, 2 open, 3 wide. (gx, gy) where it looks. No two pupils are cut alike
const eye = (g, x, y, z, i, k, o, gx, gy, small) => { x = Math.round(x); y = Math.round(y);
  if (small) { g.sheet(rg(x, y, 3.6, 9), z, k.L, { t: 2, e: 0 }); g.sheet(rg(x, y, 2.7, 9), z + .1, Z.cream, { t: 5, e: 0 }); g.sheet([Math.round(x + gx * 1.2 - 1), Math.round(y + gy * 1.2 - 1), 2, 2], z + .12, Z.ink, { t: 0, e: 0 }); return; }
  g.sheet(rg(x, y, o === 3 ? 5 : 4.6, 10), z, k.L, { t: o ? 2 : 3, e: 0 });
  if (!o) { g.sheet([[x - 3, y], [x + 3, y], [x + 2, y + 2], [x - 2, y + 2]], z + .1, Z.ink, { t: 1, e: 0 }); return; }
  g.sheet(o === 3 ? rg(x, y, 3.7, 10) : [[x - 4, y], [x - 2, y - 3], [x + 2, y - 3], [x + 4, y], [x + 2, y + 3], [x - 2, y + 3]], z + .1, Z.cream, { t: 5, e: 0 });
  const [w, h] = o === 3 ? [3, 3] : IRIS[i]; g.sheet([Math.round(x + gx * 1.6 - w / 2), Math.round(y + gy * 1.4 - h / 2), w, h], z + .12, Z.ink, { t: 0, e: 0 });
  if (o === 1) g.sheet([x - 4, y - 4, 8, 4], z + .14, k.L, { t: 3, e: 0 }); };
// one leaf, folded down its middle: light on one side and dark on the other. bent: it is creased half way. spike: 0 broad to 1 thrown
const leaf = (g, [cx, cy], a, R, hw, z, i, k, e, { bent = 0, spike = 0, star = 1, er = .77, cut = 3, pleat = 0, lift = .1 } = {}) => {
  const m = R * .5, b = a + bent, mxp = cx + C1(a) * m, myp = cy + S1(a) * m, p = (d, s) => d <= m ? [cx + C1(a) * d - S1(a) * s, cy + S1(a) * d + C1(a) * s] : [mxp + C1(b) * (d - m) - S1(b) * s, myp + S1(b) * (d - m) + C1(b) * s];
  const wide = d => 1 + (hw - 1) * d / R, u = mx(R - cut, R * .6, spike), P = [p(3, -1.2), p(m, -wide(m)), p(u, -wide(u)), p(R, 0), p(u, wide(u)), p(m, wide(m)), p(3, 1.2)];
  const [sx, sy] = p(R * .42, 0), O = [Math.round(sx) - 3, Math.round(sy) - 3], L = skin(k, ...O, 4), S = skin(k, ...O, 2), up = -S1(a) + -C1(a) * .2;
  g.sheet(P, z, k.G, { t: (x, y, X, Y) => { const d = (x - cx) * C1(a) + (y - cy) * S1(a), s = d < m ? -(x - cx) * S1(a) + (y - cy) * C1(a) : -(x - mxp) * S1(b) + (y - myp) * C1(b); const v = pleat || (s < 0 ? 4 : 2); return star ? (s < 0 ? L : S)(X, Y) : [k.G, v]; }, e: pleat ? 0 : 1 });
  const q = p(R * er, 0); if (e) eye(g, q[0], q[1], z + lift, i, k, ...e); };
// the bird's head: a pale dove face in a ring of flames. look: its one eye, open for once
const head = (g, x, y, a, z, k, { flare = 0, look = 0, gape = 0, n = 10 } = {}) => g.at(x, y, a, g => {
  for (let i = 0; i < n; i++) { const b = i / n * TA - .1, r = 8.6 + flare + (i & 1) * .8, h = .4; g.sheet([[C1(b - h) * 4, S1(b - h) * 4], [C1(b - h) * 6, S1(b - h) * 6], [C1(b - .08) * r, S1(b - .08) * r], [C1(b + .08) * r, S1(b + .08) * r], [C1(b + h) * 6, S1(b + h) * 6], [C1(b + h) * 4, S1(b + h) * 4]], z + (i & 1) * .1, k.C, { t: b > .3 && b < 2.6 ? 2 : i & 1 ? 3 : 4, e: 0 }); }
  g.sheet([[3, -3], [7, -3], [10.2, gape ? -1 : 1], [9, gape ? 0 : 2], [3, gape ? 1 : 2]], z + 1, k.L, { t: (x, y) => y < -.5 ? 4 : 3, e: 0 }); if (gape) g.sheet([[2, 2], [9, 5], [2, 5]], z + 1, k.L, { t: 2, e: 0 });
  g.sheet(rg(0, 0, 4.7, 10), z + .8, Z.cream, { t: (x, y) => x - y * .6 > 2 || y > 2.5 ? 3 : 4 });
  if (look) { g.sheet(rg(-.5, -1, 3.6, 10), z + 1.2, k.L, { t: 2, e: 0 }); g.sheet(rg(-.5, -1, 2.7, 9), z + 1.3, Z.cream, { t: 5, e: 0 }); g.sheet([-1.8, -2.3, 2.6, 2.6], z + 1.4, Z.ink, { t: 0, e: 0 }); }
  else g.sheet([[-3, -1], [-1, 0], [1, 0], [3, -1], [2, 2], [-2, 2]], z + 1.2, Z.ink, { t: 1, e: 0 }); });
// a thin leg, its knee behind it, three toes
const leg = (g, x, y, fx, fy, z, k) => { str(g, [[x, y], [(x + fx) / 2 - 2, (y + fy) / 2], [fx, fy - 1]], 2.2, z, k.C, { flat: 1, t: 3, e: 0 }); g.sheet([[fx - 3, fy], [fx - 1, fy - 2.4], [fx + 2, fy - 2.4], [fx + 5, fy]], z + .1, k.C, { t: 4, e: 0 }); };
const body = (g, P, z, k) => { const cx = P.reduce((s, p) => s + p[0], 0) / P.length, cy = P.reduce((s, p) => s + p[1], 0) / P.length; g.sheet(P, z, k.L, { t: (x, y) => { const c = (x - cx) + (y - cy) * 1.1; return c < -2 ? 4 : c < 4 ? 3 : 2; } }); };
const pear = (x, y) => [[-8, -3], [-3, -5], [4, -8], [8, -5], [8, 1], [4, 6], [-2, 6], [-7, 2]].map(([a, b]) => [x + a, y + b]);

// how far the fan has come open, and which eyes with it, in twelve frames: slowly, a leaf at a time, then a look, then snap
const OPEN = [.1, 2.2, 3.6, 4.7, 5.6, 6.4, 7.2, 7, 7.1, 7, 6.8, 2.6];
const GAZE = [[-1, 0], [1, -1], [0, 1], [-1, -1], [1, 1], [0, -1], [-1, 1], [1, 0]];
NAHUI.fan = function (g, t, q, k) { const f = Math.round(t * STATES[q]), leaves = (c, F) => { for (let i = 0; i < 8; i++) leaf(g, c, ...F(i)); };
  if (q === "i") { const n = OPEN[f], you = f >= 8 && f < 11, sway = [0, 0, 0, 0, 1, 1, 0, 0, -1, -1, 0, 1][f], c = [35, 41];
    leaves(c, i => { const s = Math.min(i, n), look = GAZE[(i + (f >> 1)) % 8], o = f === 11 && i === 2 ? 2 : f === 11 || f - 1 < i || f === 0 ? 0 : f === 10 ? 1 : you ? 2 : f - 1 === i ? 1 : 2; return [(-210 + s * 16.9) * D, 26.2, 5.6, 1 + i * .35, i, k, [o, ...(you ? [.2, .2] : look)], { star: !(i & 1) }]; });
    leg(g, 33, 46, 32, 59, .5, k); leg(g, 39, 47, 38, 60, 5, k); body(g, pear(38, 43), 6, k); hoops(g, bd([42, 41], [46, 38], [46, 30 + sway * .5]), 7, 5, 7, k.L, k.C, 6); head(g, 46, 28 + sway * .6, -.22 + sway * .06, 9, k); return; }
  if (q === "m") { const s = Math.floor(t * 2), u = t * 2 % 1, n = 5.2 + S1(t * TA * 2 - 1) * .9, by = Math.round(S1(t * TA * 2)), hx = [0, 2, 2, 1][f % 4], c = [35, 40 + by];
    leaves(c, i => [(-208 + Math.min(i, n) * 17.8 + S1(t * TA - i * .3) * 3) * D, 26.4, 5.6, 1 + i * .35, i, k, [(i + f) % 8 < 3 ? 2 : (i + f) % 8 === 3 ? 1 : 0, -1, 0], { star: !(i & 1) }]);
    const step = p => { const v = (t + p) % 1; return v < .5 ? [mx(5, -5, v * 2), 0] : [mx(-5, 5, v * 2 - 1), S1((v - .5) * TA) * 7]; }; for (const [x, p, z] of [[33, .5, .5], [38, 0, 5]]) { const [dx, up] = step(p); leg(g, x, 46 + by, x + dx, 60 - up, z, k); }
    body(g, pear(38, 42 + by), 6, k); hoops(g, bd([42, 40 + by], [46, 38], [44 + hx, 30]), 7, 5, 7, k.L, k.C, 6); head(g, 44 + hx, 28, -.1, 9, k); return; }
  if (q === "w") { const c = [32, 29], j = f & 1 ? 1 : -1; for (let i = 0; i < 8; i++) { const a = [-247, -202.5, -157.5, -112.5, -67.5, -22.5, 22.5, 67][i]; leaf(g, c, (a + j * (i & 1 ? 1.6 : -1.6)) * D, 24.4 + (md(i + f, 3) === 0 ? .4 : 0), 9.8, 1 + i * .3, i, k, [3, 1, .3], { er: .75, cut: 5.5 }); }
    for (const s of [-1, 1]) leg(g, 32 + s * 2, 49, 32 + s * 4, 60, 3.4, k); body(g, [[28, 36], [36, 36], [37, 44], [35, 51], [32, 53], [29, 51], [27, 44]], 3.8, k); head(g, 32 + (f % 4 === 1 ? .6 : 0), 29, -.3, 4.4, k, { flare: 1.2 }); return; }
  if (q === "h") { if (f < 3) { const R = [28, 26, 21][f], c = [32, 31]; for (let i = 0; i < 8; i++) leaf(g, c, (i * 45 + 90 + [0, 4, -8][f]) * D, R, [6, 6.4, 7.5][f], 1 + i * .3, i, k, [3, C1((i * 45 + 90) * D), S1((i * 45 + 90) * D), f < 2], { spike: [1, .9, .4][f], er: [.6, .6, .68][f] });
      for (const s of [-1, 1]) leg(g, 32 + s * 3, 38, 32 + s * [11, 10, 7][f], [55, 58, 60][f], 3.5, k); body(g, [[27, 32], [37, 32], [37, 39], [32, 43], [27, 39]], 3.8, k); head(g, 32, 29, [-.5, -.3, .1][f], 4.4, k, { flare: [2, 1, 0][f], gape: f < 2 }); return; }
    const e = f - 3, c = [[33, 36], [35, 40]][e]; leaves(c, i => [([-250, -215][e] + i * [28, 17.5][e]) * D, [23, 27][e], 6.5, 1 + i * .35, i, k, [i & 1 ? 1 : 2, ...GAZE[i]], { star: !(i & 1) }]); leg(g, 32, 45, 31, 60, .5, k); leg(g, 38, 46, 39, 60, 5, k); body(g, pear([35, 38][e], [42, 43][e]), 6, k); hoops(g, bd([[38, 40], [42, 41]][e], [[42, 38], [46, 40]][e], [[41, 33], [46, 32]][e]), 7, 5, 7, k.L, k.C, 6); head(g, [41, 46][e], [32, 30][e], [.3, 0][e], 9, k); return; }
  if (q === "o") { const c = [31, 41], w = S1(t * TA), v = S1(t * TA - 1.2), A = [122, 146, -172, -156, -132, -108, -38, -66], B = [0, 0, -.5, .1, 0, 1.2, 1.5, 0];
    leaves(c, i => { const a = t * TA * (i & 1 ? 1 : -1) + i * 2.1; return [(A[i] + (B[i] ? w : v) * 3) * D, [20, 23, 22, 23, 28, 25, 24, 30][i], 5.2, 1 + (i * 3 % 8) * .35, i, k, [i === 2 ? 1 : 2, C1(a), S1(a)], { bent: B[i] + (B[i] ? v * .14 : 0), star: !(i & 1) }]; });
    leg(g, 32, 48, 29, 60, 4, k); leg(g, 38, 48, 43, 60, 5, k); body(g, pear(37, 45 + (w > 0 ? 1 : 0)), 6, k); const hy = 44 + v; hoops(g, bd([42, 42], [48, 36], [47, hy - 2]), 7, 5, 7, k.L, k.C, 6); head(g, 47, hy, .35 + w * .1, 9, k, { look: 1, gape: w > -.2 }); return; }
  // asleep: the fan shut and drawn up over it. Now and then one eye in the blanket is not quite shut
  const b = [0, 1, 1, 0][f]; body(g, [[12, 58], [22, 44], [34, 44], [44, 50], [46, 60], [12, 60]], 1, k); leaves([11, 57], i => [(-68 + i * 8.6 - b * (1.6 - i * .2)) * D, 25 + i * 1.1, 5.4, 2 + i * .35, i, k, i & 1 && [i === 3 && f === 2 ? 1 : 0, 1, 0], { bent: .3 - i * .03, star: i === 7, pleat: i === 7 ? 0 : i & 1 ? 4 : 2, lift: .8, er: .84 }]); head(g, 48, 51, .4, 5.5, k); };
}
// the fists. A gorilla's arms under a tortoise's shell, and a boar's long head hung in front of it. Slow, sorry, and too strong for any floor
// It is a puppet: a pose says where the parts are, and every state is a walk between poses. Somebody else rents the shell
{
FIT.fists = { tuck: 0, wide: 1, tall: 1 };
const mixP = (a, b, u) => { if (typeof a === "number") return mx(a, b, u); if (Array.isArray(a)) return a.map((v, i) => mixP(v, b[i], u)); const r = {}; for (const n in a) r[n] = mixP(a[n], b[n], u); return r; };
// shell: x, y, turn. near, far: shoulder, elbow, fist, turn of the fist. legs: hip, knee, foot. head: x, y, turn. jaw: open. lid: 0 wide, 1 shut. squash: of the fists. sunk: fists in the floor. out: how far the lodger leans out
const STAND = { shell: [25, 26, -.36], near: [[31, 30], [27, 41], [30, 53], 0], far: [[38, 30], [46, 39], [46, 53], 0], leg: [[15, 40], [12.5, 48], [13, 59]], leg2: [[16, 40], [14, 48], [16, 58]], head: [38, 27, .5], jaw: 0, lid: .5, squash: 0, sunk: 0, out: 0 };
const P = o => ({ ...STAND, ...o });
const LOOK = P({ shell: [24, 27, -.3], far: [[38, 31], [46.5, 36], [46, 48], -.4], head: [36, 27, .8], lid: .3 }), LAND = P({ shell: [25, 31, -.22], near: [[31, 35], [23, 44], [29, 53.5], 0], far: [[38, 35], [48, 43], [47, 53.5], 0], leg: [[15, 43], [12.5, 50], [13, 59]], leg2: [[17, 43], [15, 50], [17, 58]], head: [38, 33, .6], lid: .8, squash: .6 });
const REAR = P({ shell: [25, 40, -.72], near: [[28, 31], [16, 21], [26, 10], .1], far: [[38, 32], [50, 22], [36, 10], -.1], leg: [[22, 48], [19, 53], [21, 59]], leg2: [[32, 47], [35, 53], [33, 59]], head: [39, 38, .02], lid: 0, jaw: .5, out: 1 });
// the walk is a swing on crutches: plant, over, past, land, reach
const PLANT = P({ shell: [25, 30, -.15], near: [[30, 33], [33, 42], [37, 53.5], 0], far: [[37, 32], [45, 41], [47, 53.5], 0], leg: [[13, 41], [10, 49], [12, 59]], leg2: [[16, 41], [15, 50], [17, 58]], head: [37, 30, .5], squash: .4 });
const SWING = P({ shell: [27, 24, .14], near: [[33, 30], [31, 41], [34, 53], 0], far: [[38, 29], [45, 40], [45, 53], 0], leg: [[14, 34], [10.5, 40], [12, 48]], leg2: [[18, 35], [15, 43], [17, 51]], head: [38, 27, .35] });
const PAST = P({ shell: [28, 23, .24], near: [[35, 31], [29, 41], [27, 53], 0], far: [[40, 31], [42, 42], [38, 53], 0], leg: [[17, 32], [11, 37], [13, 45]], leg2: [[20, 34], [15, 40], [18, 47]], head: [39, 30, .6], out: 1 });
const THUD = P({ ...LAND, shell: [26, 33, -.24], near: [[32, 36], [25, 44], [30, 53.5], 0], far: [[38, 36], [46, 44], [42, 53.5], 0], leg: [[16, 45], [12, 51], [14, 59]], leg2: [[19, 45], [17, 52], [19, 58]], head: [38, 35, .6] });
const REACH = P({ shell: [23, 29, -.55], near: [[31, 31], [32, 41], [38, 46], -.35], far: [[36, 28], [44, 34], [48, 42], -.45], leg: [[16, 42], [13, 50], [14, 59]], leg2: [[19, 42], [18, 50], [20, 58]], head: [34, 24, .25], lid: .3 });
const SLAM = P({ shell: [23, 23, .36], near: [[34, 31], [36, 42], [39, 54], 0], far: [[38, 29], [47, 39], [51, 53], 0], leg: [[11, 25], [8, 31], [10, 39]], leg2: [[17, 27], [14, 34], [16, 43]], head: [36, 27, .1], jaw: .5, lid: 0, squash: .6, out: .7 });
const OVER = P({ ...SLAM, shell: [25, 21, .7], near: [[36, 32], [34, 44], [39, 55], 0], far: [[40, 30], [49, 42], [51, 54], 0], leg: [[14, 14], [9, 16], [8, 23]], leg2: [[17, 21], [12, 25], [12, 33]], head: [38, 31, .4], squash: 1, lid: 1, jaw: .1, out: 1 });
const DROP = P({ ...LAND, shell: [24, 31, -.12], near: [[32, 35], [27, 44], [34, 54], 0], far: [[38, 34], [47, 42], [48, 54], 0], leg: [[12, 43], [9, 50], [12, 59]], leg2: [[16, 43], [15, 51], [17, 59]], head: [37, 33, .5], squash: .4 });
const PULL = P({ shell: [22, 31, -.8], near: [[29, 32], [31, 43], [36, 54], -.25], far: [[33, 28], [44, 39], [48, 54], -.25], leg: [[15, 44], [18, 51], [13, 59]], leg2: [[18, 44], [22, 51], [18, 59]], head: [30, 24, -.45], jaw: .5, lid: 1, sunk: 1 });
const SLUMP = P({ ...PULL, shell: [25, 34, -.26], near: [[32, 37], [29, 46], [36, 54], 0], far: [[38, 36], [47, 43], [48, 54], 0], leg: [[14, 46], [11, 52], [13, 59]], leg2: [[18, 46], [18, 52], [19, 59]], head: [38, 34, .5], jaw: .8, lid: .6, out: 1 });
const SLEEP = P({ shell: [26, 43, -.05], near: [[31, 49], [27, 53], [34, 54.5], 0], far: [[38, 50], [46, 52], [47, 54.5], 0], leg: [[14, 54], [12, 55], [13, 58]], leg2: [[18, 54], [18, 55], [19, 58]], head: [37, 45, .16], lid: 1, out: .55 });
// a shaggy arm, folded once down its length: hoops wide at the shoulder and narrow at the wrist, and long hair off the elbow
const arm = (g, [S, E, F], z, k, dim) => { const L = [], n = 9, C = bd(S, [E[0] * 2 - (S[0] + F[0]) / 2, E[1] * 2 - (S[1] + F[1]) / 2], F, n), l = F[0] - S[0], h = F[1] - S[1], side = l * (E[1] - S[1]) - h * (E[0] - S[0]) < 0 ? 1 : -1;
  for (let i = 0; i <= n; i++) { const [x, y, a, b] = PAPER.along(C, i / n), r = mx(5, 3.1, i / n); L.push([x, y, b * r, -a * r]); }
  for (const i of [4, 6]) { const [x, y, u, v] = L[i], d = Math.hypot(u, v), s = side; g.sheet([[x + u * s * .6, y + v * s * .6 - 3], [x + u * s * .6, y + v * s * .6 + 3], [x + u * s * (1 + 2.4 / d), y + v * s * (1 + 2.4 / d) + 3]], z - .2, k.L, { t: dim ? 1 : 2, e: 0 }); }
  for (let i = 0; i < n; i++) for (const d of [-1, 1]) { const p = L[i], q = L[i + 1], band = i === 1 || i === 2 || i === 5 || i === 7, lt = p[2] * d + p[3] * d < 0; g.sheet([[p[0], p[1]], [p[0] + p[2] * d, p[1] + p[3] * d], [q[0] + q[2] * d, q[1] + q[3] * d], [q[0], q[1]]], z, band ? Z.night : k.L, { t: (lt ? 4 : 2) - (dim ? 1 : 0), e: 0, same: i || d > 0 ? 1 : 0 }); } };
// a fist on its knuckles: the back of the hand is one plane, each finger is a sheet folded down the middle and tucked under
const fist = (g, [, , F, a], z, k, p, dim) => g.at(F[0], F[1] + 6, a, g => { const D = dim ? 1 : 0;
    if (p.sunk > .5) { g.sheet([[-4, -11], [3, -11], [5, -6], [5, -1], [-5, -1], [-5, -6]], z, k.C, { t: x => (x > 2 ? 2 : 4) - D }); return; }
    g.sheet([[-4, -13], [3, -13], [6, -8], [6, -4], [-6, -4], [-6, -8]], z, k.C, { t: x => (x > 3 ? 2 : 3) - D + (x < -2 ? 1 : 0) });
    for (let i = 0; i < 4; i++) { const x = -7 + i * 3.5; g.sheet([[x, -5], [x + 1, -7], [x + 2.5, -7], [x + 3.5, -5], [x + 3.5, -1], [x + 2.5, 0], [x + 1, 0], [x, -1]], z + .4 + i * .02, k.C, { t: u => (u < x + 1.8 ? 4 : 2) - D, e: dim ? 0 : 1 }); } }, { sx: 1 + p.squash * .1, sy: 1 - p.squash * .22 });
const hole = (g, x) => { g.sheet([[x - 7, 58], [x - 5, 56], [x + 5, 56], [x + 6, 58], [x + 6, 61], [x - 6, 61]], 6.5, Z.ink, { t: 0, e: 0 }); for (const [P, t] of [[[[-6, 61], [-7, 54], [-3, 61]], 4], [[[3, 61], [6, 55], [6, 61]], 2]]) g.sheet(P.map(([a, b]) => [x + a, b]), 13, Z.cream, { t, e: 0 }); };
const leg = (g, [H, K, F], z, k, dim) => { const D = dim ? 1 : 0; str(g, [H, K, [F[0], F[1] - 1]], [8, 5], z, k.L, { flat: 1, t: x => (x > K[0] ? 2 : 3) - D }); g.sheet([[F[0] - 4, F[1] - 3], [F[0] + 2, F[1] - 3], [F[0] + 5, F[1] + 1], [F[0] - 4, F[1] + 1]], z + .4, k.C, { t: 3 - D }); };
// where a point of a turned part lands, on a whole pixel: the window and the eye stay level and crisp whichever way the rest hangs
const level = ([x, y, a], u, v, q = 1) => [Math.round(x + (C1(a) * u - S1(a) * v) * q), Math.round(y + (S1(a) * u + C1(a) * v) * q)];
// the lodger: a gecko. out: how far it leans from its window, look: which way, lick: 1 the tongue comes, 2 it washes its own eye. Its tail always hangs outside, and is always late
const lodger = (g, p, look, k, lick, sway) => g.at(...level(p.shell, -5, -4), 0, g => { g.sheet([[-5, 4], [-5, -2], [-3, -4], [3, -4], [5, -2], [5, 4]], 7, k.C, { t: x => x > 3 ? 2 : 4, e: 0 }); g.sheet([[-3, 4], [-3, -1], [-2, -2], [2, -2], [3, -1], [3, 4]], 7.4, Z.ink, { t: 0, e: 0 }); g.sheet([-6, 3, 12, 2], 7.6, k.C, { t: 4, e: 0 });
  str(g, [[0, 2], [0, 7], [-1 + sway, 11], [-4 + sway, 12], [-5 + sway, 9]], [3.4, 2.4], 7.8, k.L, { flat: 1, t: (x, y) => y > 9 ? 3 : 2, e: 0 });
  if (p.out > .2) { for (const d of [-4, 2]) g.sheet([d, 2, 3, 3], 8.4, k.L, { t: 4, e: 0 }); g.at(p.out > .6 ? look : 0, 1 - Math.round(p.out * 3), 0, g => { g.sheet([-2, 2, 4, 3], 7.9, k.L, { t: 2, e: 0 }); g.sheet([[-4, -2], [4, -2], [5, 0], [3, 2], [1, 4], [-1, 4], [-3, 2], [-5, 0]], 8.6, k.L, { t: (x, y) => y > 2 ? 3 : 4, e: 0 });
    for (const d of [-1, 1]) { g.sheet([d * 4.5 - 2, -4, 4, 4], 8.8, Z.cream, { t: 5, e: 0 }); g.sheet([d * 4.5 - (look > 0 ? 0 : 2), -3, 2, 3], 9, Z.ink, { t: 0, e: 0 }); }
    if (lick) str(g, lick > 1 ? [[0, 3], [4, 3], [6, 0], [4, -3]] : [[0, 3], [3, 4], [6, 3]], [2.6, 2.6], 9.4, Z.red, { flat: 1, t: 2, e: 0 }); }); } });
const KNOB = [[-18, 7], [-18, 1], [-15, -4], [-12, -5], [-11, -10], [-7, -13], [-2, -12], [1, -15], [7, -15], [10, -11], [14, -9], [17, -3], [17, 7]];
const shell = (g, p, k) => g.at(...p.shell, g => {
    g.sheet([[-15, 6], [15, 6], [14, 11], [6, 14], [-9, 13], [-15, 10]], 4, Z.night, { t: (x, y) => y > 11 ? 1 : 2, e: 0 });
    // three tall scutes above, three below, each a roof with a light side and a dark one
    const sk = skin(k, 0, 0, (x, y) => { const up = y < -2 + x * -.05, c = up ? (x < -4 ? -8 : x < 10 ? 4 : 15) : x < -9 ? -14 : x < 5 ? -2 : 12; return (x < c ? 4 : 3) - (up ? 0 : 1); });
    g.sheet(KNOB, 5, k.G, { t: sk }); for (const S of [[[-12, -5], [-11, -10], [-7, -13], [-3, -12], [-2, -5], [-6, -1]], [[-1, -5], [1, -15], [7, -15], [9, -11], [9, -4], [4, -1]], [[10, -4], [10, -11], [14, -9], [17, -3], [14, 0]]]) g.sheet(S, 6.2, k.G, { t: sk });
    for (let i = 0; i < 6; i++) { const x = -19 + i * 6.2; g.sheet([[x, 5], [x + 6.2, 5], [x + 5.6, 10], [x + 1.2, 11]], 6, k.C, { t: i & 1 ? 2 : 4, e: 0 }); } });
const head = (g, p, k) => g.at(...p.head, g => { const A = p.head[2];
    g.sheet([[-5, -3], [-8, -8], [-3, -8], [-2, -12], [2, -9], [6, -10], [7, -5]], 8.6, Z.night, { t: 3, e: 0 }); // bristles
    g.at(2, 4, p.jaw * .7, g => { g.sheet([[-4, -2], [12, -1], [11, 2], [3, 4], [-4, 2]], 9, k.L, { t: 2 }); if (p.jaw > .2) g.sheet([[2, -2], [12, -2], [11, 0], [2, 1]], 9.2, k.C, { t: 1, e: 0 }); });
    g.sheet([[-5, -5], [0, -8], [5, -7], [9, -3], [16, -1], [16, 4], [6, 5], [-3, 5], [-6, 1]], 9.6, k.L, { t: (x, y) => y < -4 + x * .3 ? 4 : x < 0 ? 2 : 3 });
    g.sheet([[15, -4], [18, -3], [20, 1], [18, 6], [15, 5]], 10, k.C, { t: x => x > 18 ? 3 : 4 }); g.at(18, 1, -A, g => g.sheet([-1, -1, 2, 2], 10.2, Z.ink, { t: 0, e: 0 }));
    g.at(9, 5, p.jaw * .3, g => g.sheet([[0, 0], [4, 0], [6.4, -4], [6.4, -8], [4, -13], [3.4, -7], [2, -4]], 11.6, Z.cream, { t: (x, y) => y < -5 ? 5 : 4, e: 0 })); // the tusk goes up past its own nose
    g.sheet([[-3, -7], [2, -5], [-1, 1], [-7, 4], [-6, -3]], 11, k.C, { t: x => x < -2 ? 3 : 2 }); // its ear hangs
  }, { sx: .88, sy: .88 });
// a wet eye under a lid too heavy for it. Awake to the blow it is all white
const eyelid = (g, p, k, glance) => g.at(...level(p.head, 6, -2, .88), 0, g => { if (p.lid > .94) return g.sheet([[-3, 0], [3, 1], [3, 3], [-3, 2]], 10.4, Z.night, { t: 0, e: 0 }); const wide = p.lid < .2; g.sheet([[-3, -2], [3, -2], [4, 0], [3, 3], [-3, 3], [-4, 0]], 10.4, Z.night, { t: 1, e: 0 }); g.sheet(wide ? [[-3, 0], [-2, -2], [2, -2], [3, -1], [3, 1], [1, 2.6], [-2, 2.6], [-3, 1]] : [-3, 0, 6, 2], 10.6, Z.cream, { t: 5, e: 0 }); g.sheet([wide ? 0 : glance ? -2 : 0, wide ? -1 : 0, 2, 2], 10.8, Z.ink, { t: 0, e: 0 }); g.sheet([[-5, wide ? -2 : 1], [-4, -4], [2, -4], [4, -3], [4, -2]], 11, k.L, { t: 4, e: 0 }); });
NAHUI.fists = function (g, t, q, k) { const f = Math.round(t * STATES[q]), w = S1(t * TA); let p, look = 1, glance = 0, lick = 0, sway = Math.round(S1(t * TA - 1.2));
  // idle: it lifts a fist to see what it has put it down on. It is sorry. Then the weight lands, and only after that does the lodger look out
  if (q === "i") { const u = [0, .1, .2, .55, .9, 1, 1, .9, 0, 0, 0, 0][f], land = [0, 0, 0, 0, 0, 0, 0, 0, .6, 1, .45, .15][f]; p = mixP(mixP(STAND, LOOK, u), LAND, land); p.out = [.4, 0, 0, 0, 0, 0, 0, 0, 0, .5, 1, 1][f]; look = f === 9 ? -1 : 1; lick = f === 10 ? 1 : f === 11 ? 2 : 0; glance = f > 9 ? 1 : 0; }
  // walking: both fists go down in front, and the whole of it is thrown through between them, hind feet in the air
  else if (q === "m") { p = [PLANT, mixP(PLANT, SWING, .6), SWING, PAST, mixP(PAST, THUD, .55), THUD, mixP(THUD, REACH, .65), REACH][f]; sway = [0, -1, -2, -2, -1, 1, 1, 0][f]; look = -1; }
  else if (q === "w") { const j = f & 1 ? 1 : -1, c = f % 4 === 3 ? 1 : 0; p = mixP(REAR, REAR, 0); for (const a of [p.near, p.far]) { a[2][0] += j; a[2][1] += c; a[1][0] += j * .5; } p.head[1] += c; p.head[0] += j * .4; p.out = f < 4 ? .7 : 1; look = f < 4 ? 1 : -1; sway = j; }
  else if (q === "h") { p = [SLAM, OVER, mixP(OVER, DROP, .6), DROP, mixP(DROP, STAND, .6)][Math.min(4, f)]; look = -1; }
  else if (q === "o") { p = mixP(SLUMP, PULL, [.55, .9, 1.06, .95, .12, 0][f]); p.lid = [.6, 1, 1, 1, .3, .6][f]; p.sunk = 1; p.out = [1, .6, .3, .3, .7, 1][f]; look = f & 1 ? 1 : -1; }
  else { p = mixP(SLEEP, SLEEP, 0); const b = [0, 1, 2, 1][f]; p.shell[1] -= b; p.head[1] -= b * .5; p.head[2] += b * .02; look = f < 2 ? -1 : 1; }
  if (p.sunk > .5) for (const a of [p.near, p.far]) hole(g, a[2][0]);
  leg(g, p.leg2, 2, k, 1); leg(g, p.leg, 3.4, k, 0); arm(g, p.far, 4, k, 1); fist(g, p.far, q === "w" ? 12 : 7, k, p, q !== "w"); shell(g, p, k); lodger(g, p, look, k, lick, sway); arm(g, p.near, q === "w" ? 4.6 : 8, k, 0); fist(g, p.near, 12, k, p, 0); head(g, p, k); eyelid(g, p, k, glance); };
}
// the hands. Tree frog in the hands, monkey in the arms, iguana down the back. It holds one thing it loves and wants you as well.
// One eye is on what it has, the other on what it has not. The kept thing: held when idle, on its head when it crouches, thrown off by the leap, free while it is spent
{
FIT.grasp = { tuck: 0, wide: 1, tall: 1 };
const bump = (t, c, w) => { const d = Math.abs(md(t - c + .5, 1) - .5); return d < w ? .5 + .5 * Math.cos(d / w * Math.PI) : 0; };
// a finger: a cut of its own, two joints and a round pad. c: how far it is curled, 0 to 1
const finger = (g, x, y, a, l, c, z, m, t, r = 2.7) => { const n = l * .5 * (1 - c * .45), b = a + c * .7 * (a < 0 ? 1 : -1), P = [[x, y], [x + C1(a) * n, y + S1(a) * n], [x + C1(a) * n + C1(b) * n, y + S1(a) * n + S1(b) * n]]; str(g, P, [3.4, 2.8], z, m, { flat: 1, t }); g.sheet(rg(...P[2], r, 10), z + .4, m, { t: Math.min(4, t + 1) }); };
// the open hand, its palm to you. a: where it points. c: (finger) => curl
const palm = (g, x, y, a, s, z, k, c = () => 0, sp = 1) => g.at(x, y, a, g => { [[-1.12, 9], [-.42, 13], [.24, 13], [.95, 10]].forEach(([d, l], i) => finger(g, 2 + C1(d * sp) * 2, S1(d * sp) * 3.4, d * sp, l, c(i), z + i * .1, k.L, i & 1 ? 3 : 2)); g.sheet([[-5, -3], [0, -5], [4, -4], [6, 0], [4, 4], [0, 5], [-5, 3]], z + .6, k.L, { t: 3 }); g.sheet(rg(1, 0, 2.2, 8), z + .8, k.C, { t: 4, e: 0 }); cuff(g, -5, 0, z + .9); }, { sx: s, sy: s });
const cuff = (g, x, y, z, w = 4) => g.sheet([[x - 2, y - w], [x + 1, y - w], [x + 1.5, y + w], [x - 1.5, y + w]], z, Z.cream, { t: 4, e: 0 });
// what it loves, a mouse the size of a thumb. d: which way it looks, run: its legs going, flat: its ears blown back
const dear = (g, x, y, z, k, d = 0, o = {}) => { const f = d < 0 ? -1 : 1, l = o.flat || 0; if (o.run !== undefined) { const s = S1(o.run * TA) * 2.4; str(g, bd([x - f * 7, y + 3], [x - f * 12, y + 3], [x - f * 12, y - 3], 5), 2, z - .2, k.L, { flat: 1, t: 4, e: 0 }); for (const q of [-1, 1]) str(g, [[x - f * 4 + q * 2.4, y + 3], [x - f * 4 + q * (2.4 + s), y + 8]], 2, z - .1, Z.cream, { flat: 1, t: 2, e: 0 }); }
  g.sheet(o.run !== undefined ? rg(x - f * 4, y + 2, 5, 9, 3.6) : rg(x, y + (l ? 3 : 6), l ? 4.4 : 5, 9, l ? 3 : 6), z - .05, Z.cream, { t: 3 }); for (const e of [-1, 1]) g.sheet(rg(x + e * (4 + l * .8), y - 4 + l * 1.6, 2.7, 8, 2.7 - l * .5), z, Z.cream, { t: e < 0 ? 4 : 3 }); g.sheet(rg(x, y, 4.2, 10, 3.8), z + .1, Z.cream, { t: 4, e: 0 }); for (const e of [-1, 1]) g.sheet([x + e * 2 - 1 + d, y - 1.5, 2, 2], z + .3, Z.ink, { t: 0, e: 0 }); g.sheet([x - 1 + d * 1.5, y + 1, 2, 2], z + .3, k.L, { t: 3, e: 0 }); };
// the shut hand: palm behind, the loved thing, three fingers in front of it and a thumb that can push it back in
const fist = (g, x, y, a, z, k, up = 0, d = 0, push = 0) => g.at(x, y, a, g => { g.sheet([[-9, -2], [-6, -6], [6, -6], [9, -2], [6, 8], [-5, 8]], z, k.L, { t: 1 }); dear(g, 0, -7 - up, z + .4, k, d);
  g.sheet([[-7, 5], [7, 5], [4, 9], [-4, 9]], z + 1, k.L, { t: 3 }); [-1, 0, 1].forEach(i => { str(g, [[i * 4.6, 6], [i * 5.8, 1], [i * 5.4, -2]], 3, z + 1.1 + i * .1, k.L, { flat: 1, t: i ? 3 : 2 }); g.sheet(rg(i * 5.6, -2.4, 2.5, 10), z + 1.4, k.L, { t: 4, e: 0 }); });
  if (push > .1) { const T = [9 - push * 8, -7 - push * 3]; str(g, [[6, 6], [11, 0], T], 3.2, z + 1.6, k.L, { flat: 1, t: 3 }); g.sheet(rg(...T, 2.7, 10), z + 1.8, k.L, { t: 4 }); } cuff2(g, 0, 8, z + 1.9); });
const cuff2 = (g, x, y, z) => g.sheet([x - 4, y - 1, 8, 3], z, Z.cream, { t: 4, e: 0 });
// its eye: folded across, with a lozenge cut in it that is a slit until it wants something. The lid comes up from BELOW, as a frog's does
const orb = (g, x, y, r, z, k, open, lx, ly, lid) => { const w = 1.1 + open * (r - 1.6), X = x + lx, Y = y + ly; g.sheet(rg(x, y, r + 1.8, 12), z, k.G, { t: (a, b) => a - x > r * .4 ? 2 : 3 }); g.sheet(rg(x, y, r, 12), z + .2, k.L, { t: (a, b) => b > y + 1 ? 3 : 4, e: 0 }); g.sheet([[X - w, Y], [X - .8, Y - r + .6], [X + .8, Y - r + .6], [X + w, Y], [X + .8, Y + r - .6], [X - .8, Y + r - .6]], z + .4, Z.ink, { t: 0, e: 0 }); if (lid < .6) g.sheet([X - w - .6, Y - 2.6, 2, 2], z + .6, Z.cream, { t: 5, e: 0 });
  if (lid) { const T = y + r + 1 - lid * (r * 2 + 1); g.sheet(rg(x, y, r + .6, 14).map(([a, b]) => [a, Math.max(b, T)]), z + .8, k.G, { t: (a, b) => b - T < 2 ? lid > .9 ? [Z.ink, 1] : 4 : lid > .9 ? 3 : 2, e: 0 }); } };
const toes = (g, x, y, d, z, k, a = 0) => g.at(x, y, a, g => { for (const [i, e] of [[-1, -4], [0, 2], [1, 7]]) { str(g, [[0, -4], [e * d, -1.8]], 2.6, z + i * .1, k.L, { flat: 1, t: 3 }); g.sheet(rg(e * d, -1.8, 2, 8), z + .3, k.L, { t: 4, e: 0 }); } });
const arm = (g, A, B, C, z, k) => limb(g, bd(A, B, C), 6.5, 4.8, z, k.C, k.L, null, { n: 9 });
NAHUI.grasp = function (g, t, q, k) { const { w, v, up, hit, zz, go, open, j } = st3(t, q), F = hit ? Math.min(4, Math.round(t * 5)) : 0;
  // the pose. b: body x y, width, height, lean. h: head x y, tilt, mouth. sac: the throat. A: the hand that wants. B: the other one, open. H: the other one, shut on what it has. f: feet, n: knees, left then right
  let b = [28, 47, 1, 1, .12], h = [29, 34, 0, 0], sac = [7, 5], n = [[14, 47], [43, 46]], f = [[17, 60, 0], [41, 60, 0]], A, B, H, eyes = [.1, -1, 1, 0, .4, 1, 0, 0], pet = null, el = [[6, 6], [-5, 7]];
  if (q === "i") { const grab = [0, 1, 2, 3].map(i => bump(t, .28 + i * .04, .13) + bump(t, .5 + i * .04, .1)), peep = bump(t, .76, .2), push = bump(t, .9, .11), br = v * .7; b[1] += br * .5; h = [25.5 + w * .8 + grab[1] * 1.5, 38 + br, -.12 + w * .04 - grab[2] * .08, .12 + grab[2] * .4]; sac = [8 + w * .6, 6 + w];
    A = [39.8 + grab[1] * .3, 23.6 + br * .4 - grab[0], -1.45 + w * .07, 1.02, i => grab[i] * .8]; H = [18.8, 48.6 + br * .6 + push, -.14, 2.4 + peep * 5 * (1 - push) - push * 2, peep > .5 ? 1 : 0, push]; eyes = push > .3 ? [.7, -1, 1.4, 0, .1, -1.6, 1.2, 0] : [.1 + peep * .4, -1, 1.2, bump(t, .12, .06) * .8, .25 + grab[2] * .75, 1.4, -.6, 0]; }
  if (go) { // it has only one hand free, so it goes by that: reach, slap, haul, and the other carries its darling like a tray
    const r = t < .4 ? t / .4 : 1 - (t - .4) / .6, lift = t < .4 ? S1(t / .4 * Math.PI) : 0, hop = t > .45 ? Math.max(0, S1((t - .45) / .5 * Math.PI)) : 0; b = [27 + (1 - r) * 2, 47 - hop * 4, 1, 1, .2 - hop * .15]; h = [29 + (1 - r) * 2, 37 - hop * 4 + lift, .1 - hop * .15, .1]; f = [[17 + r * 2, 60 - hop * 5, hop * .4], [36 + (1 - r) * 4, 60 - hop * 5, hop * .4]]; n = [[13, 46 - hop * 3], [41, 47 - hop * 3]];
    A = [35 + r * 3, 44 - lift * 8, .6 - lift * .9, .95, () => lift * .15]; H = [18, 24 - hop * 2 + lift * 2, -.15 + hop * .15, hop * 3, 1, 0]; eyes = [.3, .5, -1, 0, .4, 1.4, 0, 0]; el[1] = [-6, 5]; }
  if (up) { b = [32, 53, 1, .6, 0]; h = [31, 41 + j * .4, 0, 0]; sac = [10 + w * .7, 7 + w * .5]; n = [[16, 44 + j * .5], [48, 44 - j * .5]]; f = [[22, 60, 0], [42, 60, 0]]; A = [42.6 + j * .5, 46.5, 1.35, .86, () => 0]; B = [21.6 + j * .5, 46.5, Math.PI - 1.35, .86, () => 0]; eyes = [1, .4, .5, 0, 1, .4, .5, 0]; pet = [30, 27 + j * .6, 0, { flat: .4 }]; el = [[18, -24], [-18, -24]]; }
  if (hit) { const p = [[23, 38, 28, 29, -.5, 1], [22, 32, 28, 26, -.2, 1], [25, 34, 34, 36, .55, .6], [32, 52, 33, 43, 0, .1], [30, 49, 31, 38, 0, .2]][F]; b = [p[0], p[1], F === 3 ? 1.2 : .9, F === 3 ? .65 : .95, [.7, 1, 1.5, 0, 0][F]]; h = p.slice(2); sac = [[6, 4], [6, 4], [6, 4], [9, 6], [8, 6]][F];
    f = [[[13, 54, .6], [22, 56, .5]], [[11, 46, 1], [17, 55, .8]], [[10, 18, 2.4], [22, 12, 2.8]], [[14, 60, 0], [50, 60, 0]], [[16, 60, 0], [44, 60, 0]]][F]; n = [[[13, 46], [27, 49]], [[13, 38], [22, 45]], [[13, 28], [24, 24]], [[13, 48], [50, 48]], [[14, 47], [46, 47]]][F];
    A = [[38.8, 22, -.65, 1.1, () => 0], [37, 22, -.4, 1.16, () => 0], [39.5, 41, .25, 1.08, () => 0], [42, 48, .3, .9, i => .1], [43, 38, -.95, .95, i => .1, .75]][F]; B = [[38.4, 39.5, .3, 1.12, () => 0], [35.5, 39, .15, 1.2, () => 0], [27, 42, .9, 1, () => 0], [22, 48, 2.84, .9, i => .1], [19.6, 39, -2.2, .95, i => .1, .75]][F]; eyes = [1, 1, 0, 0, 1, 1, 0, 0]; pet = [[14, 24, 0, { flat: 1 }], [18, 11, 1, { run: .25 }], [42, 9, -1, { run: .75 }], [31, 28, 0, { flat: .4 }], [17, 53, 1, { run: 0 }]][F]; el = [[2, 5], [2, 5]]; }
  if (open) { b = [32, 55, 1.2, .5, 0]; h = [32, 48 + w * .5, w * .05, .2]; sac = [9 + w, 4]; n = [[15, 53], [49, 53]]; f = [[18, 60, 0], [46, 60, 0]]; const c = i => .12 + .15 * S1((t + i * .2) * TA); A = [41.5, 41 + w, -1.5 + v * .08, .94, c]; B = [22, 41 - w, -1.69 + v * .08, .94, c]; eyes = [0, -1.6, -1, .3, 0, 1.8, -1, .3]; el = [[2, 8], [-2, 8]]; }
  if (zz) { b = [31, 52 - w * .5, 1.15, .75, 0]; h = [29, 44 - w, .06, 0]; sac = [9, 5 + w]; n = [[14, 47], [47, 47]]; f = [[18, 60, 0], [44, 60, 0]]; eyes = [0, 0, 0, 1, 0, 0, 0, 1]; H = [20, 50, -.1, t < .5 ? 0 : 1, t < .5 ? -1 : 1, 0]; A = [38.5, 52, -.25, .92, i => i === 1 ? .3 + w * .3 : .1, .88]; }
  const thrown = hit && F < 3;
  for (const d of [0, 1]) { const s = d ? 1 : -1, z = thrown ? 1 : up ? 2 : 2.6; limb(g, [[b[0] + s * 7, b[1] + 5 * b[3]], n[d], [f[d][0], f[d][1] - 3]], 8, 4.6, z, k.C, k.C, null, { n: 10 }); toes(g, ...f[d].slice(0, 2), s, thrown ? 1.5 : 4, k, f[d][2]); }
  // the body, and down its back the comb of an iguana
  g.at(b[0], b[1], b[4], g => { for (const [x, y, a, l] of [[-7, -11, -2, 6], [-11, -6, -2.5, 7], [-13, 0, -2.9, 6]]) g.sheet([[x + S1(a) * 3, y - C1(a) * 3], [x - S1(a) * 3, y + C1(a) * 3], [x + C1(a) * l, y + S1(a) * l]], 2.8, k.C, { t: 4 }); g.sheet([[-9, -9], [-3, -13], [7, -12], [11, -7], [13, 3], [11, 12], [-9, 12], [-14, 5], [-13, -2]], 3, k.G, { t: skin(k, 1, 1, x => x > 7 ? 2 : 3) }); }, { sx: b[2], sy: b[3] });
  for (const [K, s] of [[A, 1], [B, -1], [H, -1]]) if (K) { const sh = [b[0] + s * 8, b[1] - 6 * b[3]], a = K === H ? 1.57 + K[2] : K[2] + Math.PI, r = K === H ? 9 : 5 * K[3], W = [K[0] + C1(a) * r, K[1] + S1(a) * r], E = el[s > 0 ? 0 : 1]; arm(g, sh, [(sh[0] + W[0]) / 2 + E[0], (sh[1] + W[1]) / 2 + E[1]], W, 5, k); if (K === H) fist(g, K[0], K[1], K[2], 7, k, ...K.slice(3)); else palm(g, ...K.slice(0, 4), open ? 5.2 : 7.5, k, K[4], K[5]); }
  // the head: a throat that fills and carries the skin, a brow, a muzzle left plain
  g.at(h[0], h[1], h[2] * .6, g => g.sheet(rg(1, 5 + sac[1] + h[3] * 4, sac[0], 14, sac[1]), up ? 9 : 4.4, k.G, { t: F > 2 ? 4 : skin(k, 1, sac[1], (x, y) => x > sac[0] * .55 ? 2 : up ? 4 : 3) }));
  g.at(...h.slice(0, 3), g => { const o = h[3] * 8; g.sheet([[-11, 2], [14, 1], [12, 5 + o], [3, 8 + o], [-7, 7 + o]], 5, k.G, { t: 2 }); g.sheet([[-11, 1], [15, 0], [12, 3 + o], [3, 5 + o], [-8, 4 + o]], 5.3, Z.ink, { t: 1, e: 0 }); if (o > 2) g.sheet([[-4, 4 + o], [0, 2 + o * .5], [7, 2 + o * .5], [10, 3 + o]], 5.5, k.L, { t: 3, e: 0 });
    for (const [x, l] of [[-6, 4], [4, 3], [10, 6]]) if (o > .8) g.sheet([[x - 1.8, 1], [x + 1.8, 1], [x, 1 + Math.min(l, o + 3)]], 5.7, Z.cream, { t: 5, e: 0 });
    g.sheet([[-12, 2], [-11, -4], [-5, -7], [5, -7], [11, -5], [16, -1], [15, 3], [2, 4], [-7, 4]], 6, k.G, { t: (x, y) => y > -1 ? md(x, 5) < 2 && y > 0 && y < 2 ? [k.A, 3] : 4 : 3 }); g.sheet([11, -3, 2, 2], 6.4, Z.ink, { t: 1, e: 0 });
    for (const [x, X, Y] of [[-4, -8, -16], [-1, -1.5, -21], [2, 4, -19]]) g.sheet([[x - 4, -5], [x + 4, -5], [X + .8, Y], [X - .8, Y]], 5.8 - x * .02, k.C, { t: x < 0 ? 4 : 3 });
    orb(g, -8, -6.6, 3.4, 6.2, k, ...eyes.slice(0, 4)); orb(g, 6, -9, 5, 6.4, k, ...eyes.slice(4)); });
  if (pet) dear(g, pet[0], pet[1], 7, k, pet[2], pet[3]);
  if (open) { const a = t * TA, near = S1(a) > -.01; dear(g, 31.5 + C1(a) * 11, near ? 52 : 31 + C1(a * 2) * 2, near ? 10 : 8, k, near ? -1 : 1, { run: t * 3 }); } };
}
// the heads. A goose who is outraged, a dog who agrees with everyone, a snake who is only waiting, and one pear of a body: it has the goose's foot, the dog's foot and the snake's tail
{
FIT.heads = { tuck: 0, wide: 1, tall: 1 };
const bez = (a, b, c, d, n = 14) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, s = 1 - t, f = j => s * s * s * a[j] + 3 * s * s * t * b[j] + 3 * s * t * t * c[j] + t * t * t * d[j]; return [f(0), f(1)]; });
// o: how far the mouth is open, 0 to 1. p: how full the cheeks are. e: the mood of the eye. s: a small swing for ear and tongue
const HEAD = {
  goose(g, z, k, { o = 0, p = 0, e = "mad", s = 0 }) {
    g.sheet([[-4, -4], [-10, -8 - s], [-7, -3], [-11, -2 - s], [-6, 1]], z - .2, Z.night, { t: 2 });
    g.at(4, 1, o * .55, g => { g.sheet([[-1, -1], [9, 0], [10, 2], [7, 4], [-1, 4]], z + .4, k.C, { t: 2 }); if (o > .3) g.sheet([[0, -1], [7, -2], [9, 0], [0, 2]], z + .5, k.L, { t: 4, e: 0 }); });
    if (o > .3) g.sheet([[2, -3], [9, -3], [8, 5], [2, 4]], z + .2, Z.ink, { t: 1, e: 0 });
    g.sheet([[-6, 6], [-7, -1], [-5, -5], [-1, -7], [4, -6], [7, -2], [6, 3], [2, 6]], z + 1, Z.night, { t: (x, y) => x + y < -4 ? 4 : 3 });
    g.sheet(p ? rg(1, 3, 4 + p * 3, 10) : [[-6, 6], [-6, 1], [-3, 0], [1, 3], [3, 6]], z + (p ? 2.4 : 1.4), Z.cream, { t: (x, y) => p && x + y > 6 ? 2 : 3, e: p ? 1 : 0 });
    g.at(4, -1, -o * .5, g => g.sheet([[-1, -4], [3, -3], [8, -1], [11, -1], [11, 2], [0, 2]], z + 2, k.C, { t: (x, y) => y < -.5 ? 4 : 3 }));
    if (e === "shut") return g.sheet([[-3, -3], [3, -2], [3, 0], [-3, -1]], z + 3, Z.cream, { t: 2, e: 0 });
    g.sheet(rg(1, -3, 3.6, 9), z + 3, Z.cream, { t: 4, e: 0 }); g.sheet([-1, -5, 4, 4], z + 3.1, k.C, { t: 3, e: 0 }); g.sheet([e === "back" ? -1 : 1, -4, 2, 2], z + 3.2, Z.ink, { t: 0, e: 0 }); if (e === "mad") g.sheet([[-4, -8], [5, -5], [5, -3], [-3, -5]], z + 3.4, Z.night, { t: 2, e: 0 });
  },
  dog(g, z, k, { o = 0, p = 0, e = "yes", s = 0 }) {
    g.at(0, 3, o * .7, g => { g.sheet([[-3, -1], [10, -1], [10, 2], [7, 4], [-2, 4]], z + .4, k.L, { t: 2 }); if (o > .15) g.sheet(o > .7 ? [[1, -2], [9, -2], [13, 0], [14, 3 + s * .5], [10, 3 + s * .5], [8, 1], [1, 1]] : [[2, -2], [9, -2], [11, 1], [12, 5 + s], [9, 6 + s], [7, 1], [2, 1]], z + .8, k.C, { t: 4, e: 0 }); });
    if (o > .3) g.sheet([[0, 0], [11, -4], [9, 8], [0, 5]], z + .2, Z.ink, { t: 1, e: 0 });
    g.at(0, 1, -o * .5, g => { g.sheet([[-6, 5], [-7, -2], [-4, -7], [2, -7], [5, -3], [11, -3], [13, 0], [12, 4], [4, 5]], z + 1, k.L, { t: (x, y) => x > 4 && y > 0 ? 3 : 4 }); g.sheet([[9, -5], [13, -5], [14, -2], [11, -1], [9, -2]], z + 2, Z.ink, { t: 2, e: 0 });
      g.at(-4, -6, s * .12 + (p ? .5 : 0) + (o > .5 ? o * .9 : 0), g => g.sheet([[-2, -1], [2, 0], [2, 7], [0, 12], [-4, 12], [-6, 7]], z + 2.8, k.C, { t: x => x < -2 ? 3 : 2 }));
      if (p) g.sheet(rg(5, 2, 3 + p * 3, 10), z + 1.8, k.L, { t: (x, y) => x + y > 9 ? 2 : 4 });
      if (e === "shut") g.sheet([0, -3, 5, 2], z + 3, Z.ink, { t: 1, e: 0 }); else { g.sheet([[-1, -2], [0, -5], [4, -6], [6, -3], [4, 0], [0, 0]], z + 3, Z.cream, { t: 5, e: 0 }); g.sheet([e === "back" ? 0 : 2, -5, 3, 4], z + 3.2, Z.ink, { t: 0, e: 0 }); } });
  },
  snake(g, z, k, { o = 0, p = 0, e = "wait", s = 0, f = 0 }) {
    g.at(-3, 2, o * .75, g => { g.sheet([[-2, -1], [14, -1], [13, 2], [3, 4], [-2, 3]], z + .4, k.C, { t: 2 }); }); if (o > .3) g.sheet([[-3, 1], [8, -2], [7, 7], [-2, 4]], z + .2, Z.ink, { t: 1, e: 0 });
    if (f) viper(g, [[6, 2], [11, 2 + s], [12 + f, 1 + s]], z + .6, 2);
    g.at(-3, 1, -o * .5, g => { g.sheet([[-6, 3], [-8, 0], [-6, -4], [0, -5], [3, -7], [8, -6], [10, -3], [15, -2], [15, 1], [9, 2]], z + 1, k.C, { t: (x, y) => y < -3 ? 4 : 3 }); g.sheet([[-7, 1], [15, 0], [14, 2], [-5, 4]], z + 1.1, k.L, { t: 4, e: 0 });
      if (o > .3) for (const x of [7, 11]) g.sheet([[x - 1.5, 2], [x + 1.5, 2], [x, 7]], z + 1, Z.cream, { t: 5, e: 0 });
      g.sheet([[1, -2], [3, -6], [7, -6], [9, -3], [7, 0], [3, 0]], z + 3, k.L, { t: 5, e: 0 }); g.sheet([4, -6, 2, 6], z + 3.2, Z.ink, { t: 0, e: 0 }); if (e === "wait") g.sheet([[0, -3], [2, -7], [10, -5], [10, -3]], z + 3.4, k.C, { t: 2, e: 0 }); });
    if (p) g.sheet(rg(1, 4, 3 + p * 3, 10), z + 2, k.L, { t: (x, y) => x + y > 6 ? 2 : 4 });
  } };
const NECK = {
  goose: (g, P, z, k) => { str(g, P, [7, 5], z, Z.night, {}); },
  dog: (g, P, z, k) => { str(g, P, [10, 9], z, k.L, {}); const [x, y, a, b] = PAPER.along(P, .62); str(g, [[x, y], [x + a * 3, y + b * 3]], [11, 11], z + .3, k.C, { flat: 1, t: 3 }); },
  snake: (g, P, z, k) => limb(g, P, 8, 6, z, k.C, k.L, null, { n: 12 }) };
const ROOT = { goose: [0, 1, -3, 4], dog: [7, 4, -2, 3], snake: [-7, 4, -4, 1] };
// a pose: b = the body { x, y: its underside, h, a: half width above, c: half width below, l: lean }, goose dog snake = [x, y, way it faces, angle, bends of the neck (4), look], f = feet [x, y, x, y], tail [x, y, angle], cz = the collar's height, order = which neck lies over which, dx = the whole thing moved over
const draw = (g, k, P) => { const { b, f, tail } = P, T = b.y - b.h, at = u => b.x + b.l * (1 - u), half = u => { const m = mx(b.a, b.c, .5 - .5 * C1(Math.min(1, u / .72) * Math.PI)); return m * (u > .72 ? Math.sqrt(Math.max(.12, 1 - ((u - .72) / .3) ** 2)) : u < .1 ? .8 + u * 2 : 1); };
  // the snake's end of it: a tail with a rattle
  const Q = bez([b.x - b.c * .5, b.y - 4], [b.x - b.c - 4, Math.min(58, b.y + 3)], [tail[0] - 3, Math.min(58, b.y + 3)], tail, 10); limb(g, Q, 6, 4, 2, k.C, k.L, null, { n: 7 }); g.at(tail[0], tail[1], tail[2] || 0, g => { g.sheet([[-3, 1], [3, 1], [3, -3], [-3, -3]], 2.6, Z.cream, { t: 3 }); g.sheet([[-2, -3], [2, -3], [1, -6], [-1, -6]], 2.5, Z.cream, { t: 4 }); });
  // one foot is the goose's, one is the dog's
  const [ax, ay, dx, dy] = f; str(g, [[b.x - 6, b.y - 3], [ax - 1, ay - 3]], [4, 3], 3, k.C, { flat: 1, t: 2 }); g.sheet([[ax - 2, ay - 5], [ax + 1, ay - 5], [ax + 7, ay - 2], [ax + 6, ay], [ax + 3, ay - 1], [ax + 1, ay], [ax - 2, ay - 1], [ax - 5, ay]], 3.4, k.C, { t: 4 });
  str(g, [[b.x + 7, b.y - 4], [dx, dy - 2]], [8, 5], 3, k.L, { flat: 1, t: 2 }); g.sheet([[dx - 4, dy], [dx - 4, dy - 4], [dx, dy - 5], [dx + 5, dy - 4], [dx + 7, dy - 2], [dx + 7, dy]], 3.4, k.L, { t: 4 }); for (const x of [2, 5]) g.sheet([dx + x, dy - 2, 1.6, 2], 3.6, Z.ink, { t: 1, e: 0 });
  const L = [], R = [], n = 16; for (let i = 0; i <= n; i++) { const u = i / n, w = half(u); L.push([at(u) - w, T + u * b.h]); R.push([at(u) + w, T + u * b.h]); }
  const N = (x, y) => { const u = Math.max(0, Math.min(1, (y - T) / b.h)); return (x - at(u)) / half(u); }, sk = skin(k, b.x, b.y - 18, (x, y) => { const c = N(x, y); return c > .45 ? 2 : c < -.4 ? 4 : 3; }); g.sheet([...L, ...R.reverse()], 5, k.G, { t: (x, y) => { const c = N(x, y); return sk(x + b.l * (T - y) / b.h, y - 2.5 * (1 - c * c)); } });
  // the choir's collar, one for three necks
  const w = half(.1) + 2.5, cx = at(.05); for (let i = 0; i < 5; i++) { const x = cx - w + i * w * 2 / 5, d = w * 2 / 5, y = T + 2 + (i === 2 ? 1.5 : i % 4 ? 1 : 0); g.sheet([[x, y - 3], [x + d, y - 3], [x + d, y - 1], [x + d / 2, y + 3], [x, y - 1]], P.cz || 8, Z.cream, { t: i & 1 ? 2 : 3 }); }
  for (const [n, z] of P.order || [["snake", 6], ["dog", 6.5], ["goose", 7]]) { const [x, y, way, a, c, o = {}] = P[n], [sx, sy, hx, hy] = ROOT[n], S = [at(0) + sx * (b.a / 9), T + sy], c1 = C1(a), s1 = S1(a), E = [x + (hx * c1 - hy * s1) * way, y + hx * s1 + hy * c1], B = bez(S, [S[0] + c[0], S[1] + c[1]], [E[0] + c[2], E[1] + c[3]], E); if (o.twist === undefined) NECK[n](g, B, z, k); else { const X = i => at(0) + o.lean * i / 12 + S1(o.twist + i * .8) * 5, m = { goose: Z.night, dog: k.L, snake: k.C }[n], top = T + 1 - o.rise; for (let i = 0; i < 12; i++) str(g, [[X(i), T + 1 - o.rise * i / 12], [X(i + 1.4), T + 1 - o.rise * (i + 1.4) / 12]], [6, 6], 7 + C1(o.twist + i * .8) * 1.5, m, {}); str(g, [[X(12), top], E], 6, 6.5, m, {}); } g.at(x, y, a * way, g => HEAD[n](g, z + (o.z || 6), k, o), { sx: way, sy: 1 }); } };
const G0 = [-6, -10, -3, 8], D0 = [6, -2, -4, 5], S0 = [-24, 0, 5, 9], C0 = [-7, -4, -7, 6], B0 = { x: 32, y: 56, h: 19, a: 8, c: 13, l: 0 };
const pose = {
  // it calls, two answer; then the dog and the snake put their heads together behind the goose, until it looks
  i(t) { const f = Math.floor(t * 12 + .01), call = f < 2, dog = f === 2 || f === 3, snk = f === 3 || f === 4, talk = f > 5 && f < 10, look = f === 10, tap = talk && f & 1;
    return { b: { ...B0, h: 19 + (call ? 1 : 0), l: talk ? 2 : call ? 1 : -1, c: f === 5 ? 14 : 13 }, f: [23, 60, 40, 60], tail: [12, 49 + (f & 1 ? 1 : 0), talk ? (f & 1 ? .3 : -.3) : 0],
      goose: look ? [36, 12, -1, .2, G0, { e: "wide" }] : call ? [35, 13 + f, 1, -.2, G0, { o: 1 - f * .2, s: 2 }] : talk ? [34, 12, 1, -.18, G0, { o: f === 8 ? .3 : 0 }] : [33, 12 + (f === 5 ? 1 : 0), 1, .05, G0, { s: 1 }],
      dog: talk ? [44, 27 + (tap ? 2 : 0), -1, .1, D0, { o: f === 7 || f === 9 ? .5 : .1, s: tap ? 1 : -1 }] : [dog ? 40 : 41, dog ? 29 : look ? 30 : 29 + (f & 1), 1, dog ? -.2 : .1, D0, { o: dog ? .9 : look ? 0 : .2, s: f & 1 ? 1 : -1 }],
      snake: talk ? [19, 24 + (f > 7 ? 1 : 0), 1, .05, C0, { f: f === 6 || f === 8 ? 3 : 0, o: f === 8 ? .3 : 0 }] : look ? [23, 24, -1, -.1, S0, { e: "wide" }] : [19, (snk ? 21 : 24) + (f === 1 || f === 5 ? 1 : 0), 1, snk ? -.25 : 0, C0, { o: snk ? .7 : 0, f: f === 0 ? 2 : 0 }] }; },
  // a waddle on one side and a trot on the other. The goose keeps its head still and then throws it forward
  m(t) { const f = Math.floor(t * 8 + .01), s = S1(t * TA), c = C1(t * TA), th = f % 4 < 2; return { b: { ...B0, x: 31 + Math.round(s * 1.5), y: 55 + (f & 1), l: 3 }, f: [24 + c * 5, 60 - Math.max(0, s) * 5, 39 - c * 4, 60 - Math.max(0, -s) * 4], tail: [12, 50 - c * 2, s * .4], goose: [th ? 37 : 34, 13, 1, th ? .15 : -.05, [-5, -9, -5, 8], { s: th ? 2 : 0 }], dog: [41, 28 + (f & 1) * 2, 1, .05, D0, { o: .35, s: f & 1 ? 2 : -1 }], snake: [18, 24, 1, 0, C0, { f: f % 4 === 1 ? 2 : 0 }] }; },
  // a breath held by three: the pear stands on its head, chest full, and the three are pulled down into one knot
  w(t) { const f = Math.floor(t * 8 + .01), j = f & 1 ? 1 : 0, s = f & 2 ? 1 : 0; return { dx: 2, b: { x: 31, y: 57, h: 23 + s, a: 17 + s, c: 9, l: -2 }, f: [23, 60, 40, 60], tail: [10, 47 - j, j ? .4 : -.4], cz: 5.5, order: [["goose", 6], ["snake", 8], ["dog", 10]], goose: [28 + j, 20, 1, .15, [-6, -2, -6, 4], { p: 1, e: "wide", z: .1 }], dog: [38 - j, 32 - s, 1, .05, [2, -2, -4, 2], { p: .8, e: "shut", z: .1 }], snake: [16 + j, 31 - s, 1, -.05, [-2, -2, -4, 4], { p: .5, e: "wide", z: .1 }] }; },
  h(t) { const f = Math.min(4, Math.floor(t * 5 + .01)); return [
    { b: { x: 32, y: 55, h: 14, a: 8, c: 12, l: 2 }, f: [22, 60, 42, 60], tail: [14, 47, -.5], goose: [33, 18, 1, -.75, [-1, -10, -1, 8], { o: 1.3, e: "wide", s: 3 }], dog: [47, 33, 1, -.05, [5, -4, -6, 2], { o: 1.2, s: 3 }], snake: [17, 26, -1, -.1, [-6, -6, 9, 4], { o: 1.2, e: "wide" }] },
    { b: { x: 32, y: 54, h: 14, a: 8, c: 11, l: 3 }, f: [21, 60, 43, 60], tail: [15, 46, -.7], goose: [35, 17, 1, -.5, [0, -10, -1, 8], { o: 1.4, e: "wide", s: -1 }], dog: [47, 35, 1, .1, [5, -4, -6, 2], { o: 1.35, s: -3 }], snake: [17, 28, -1, .05, [-6, -6, 9, 4], { o: 1.35, e: "wide" }] },
    { b: { x: 32, y: 56, h: 16, a: 8, c: 14, l: 2 }, f: [22, 60, 41, 60], tail: [13, 49, 0], goose: [37, 20, 1, .1, G0, { o: .7, e: "wide" }], dog: [44, 37, 1, .3, D0, { o: .8, s: 2 }], snake: [20, 32, -1, .3, S0, { o: .7, e: "wide" }] },
    { b: { x: 32, y: 56, h: 18, a: 8, c: 14, l: 1 }, f: [23, 60, 40, 60], tail: [12, 50, .2], goose: [35, 17, 1, .3, G0, { o: .3 }], dog: [42, 34, 1, .2, D0, { o: .4, s: 1 }], snake: [21, 30, -1, .2, S0, { o: .3 }] },
    { b: B0, f: [23, 60, 40, 60], tail: [12, 49, 0], goose: [33, 13, 1, .1, G0, {}], dog: [41, 30, 1, .1, D0, { o: .2 }], snake: [19, 26, -1, .05, S0, {}] }][f]; },
  // the three necks are one plait, and whose fault is that
  o(t) { const f = Math.floor(t * 6 + .01), who = f >> 1, j = f & 1, sw = Math.round(S1(t * TA) * 1.5), pl = (twist, o) => ({ ...o, twist, rise: 22, z: .1, lean: sw }); return { b: { x: 32, y: 59, h: 11, a: 7, c: 16, l: 0 }, f: [16, 60 - j, 46, 59 + j], tail: [12, 50, j ? .5 : 0], cz: 4, order: [["snake", 9], ["goose", 10], ["dog", 11]],
      goose: [42 + sw - (who === 0 ? j * 2 : 0), who === 0 ? 23 : 21, -1, who === 0 ? .1 : .2, 0, pl(0, { o: who === 0 ? .9 : 0 })], dog: [19 + sw + (who === 1 ? j * 2 : 0), 29 + (who === 1 ? -1 : 1), 1, who === 1 ? -.1 : .15, 0, pl(2.1, { o: who === 1 ? .8 : .1, e: "back", s: j })], snake: [22 + sw, 9 + (who === 2 ? 1 + j * 2 : 0), 1, .3, 0, pl(4.2, { o: who === 2 ? .8 : 0, e: "wide" })] }; },
  // two sleep in a heap on the snake. A snake has no eyelids
  z(t) { const f = Math.floor(t * 4 + .01), u = [0, 1, 1, 0][f], v = [0, 0, 1, 1][f]; return { b: { x: 26, y: 60, h: 17 + u, a: 9, c: 14, l: 1 }, f: [17, 60, 30, 60], tail: [12, 53, 0], order: [["snake", 7], ["goose", 8], ["dog", 9]], snake: [40, 55, 1, 0, [8, 2, -9, 0], { e: "wide", f: f === 2 ? -3 : 0 }], dog: [40, 45 - u, 1, .12, [5, -2, -5, 1], { e: "shut", s: v }], goose: [28, 40 - v, -1, .35, [2, -5, 5, 2], { e: "shut" }] }; } };
NAHUI.heads = (g, t, q, k) => { const P = pose[q](t); g.at(P.dx || 0, 0, 0, g => draw(g, k, P)); };
}
// the legs. A centipede threaded like paper beads: chequered beads carry the attack, the small dark ones between them each hold an eye, and the eyes take turns to blink.
// It gossips. The top legs are its hands: they wring, they count on their fingers, and once a loop it says too much, claps them over its beak and every eye on its side flies open
{
FIT.legs = { tuck: 0, wide: 1, tall: 1 };
const lerp = (A, B, u) => A.map((p, i) => [mx(p[0], B[i][0], u), mx(p[1], B[i][1], u)]), big = i => i % 2 === 0, COMB = i => i === 0 ? [4, 3.4] : big(i) ? [5.4, 4] : [4, 3], SIZE = i => i === 0 ? [5, 4.4] : big(i) ? [6, 5] : [4.6, 3.6];
// a smooth thread through the points, then beads at even wear along it: [x, y, angle]
const thread = (P, N, SIZE) => { const D = [], at = i => P[Math.max(0, Math.min(P.length - 1, i))]; for (let i = 0; i < P.length - 1; i++) for (let j = 0; j < 12; j++) { const t = j / 12, [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)]; D.push([0, 1].map(k => .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t * t * t))); } D.push(P[P.length - 1]);
  const S = [0]; for (let i = 1; i < D.length; i++) S.push(S[i - 1] + Math.hypot(D[i][0] - D[i - 1][0], D[i][1] - D[i - 1][1])); const W = [0]; for (let i = 1; i < N; i++) W.push(W[i - 1] + SIZE(i)[1] + SIZE(i - 1)[1]); const full = W[N - 1] + 5;
  return { D, S, B: W.map(w => { const s = w / full * S[S.length - 1]; let i = 1; while (i < S.length - 1 && S[i] < s) i++; const u = (s - S[i - 1]) / (S[i] - S[i - 1] || 1), p = D[i - 1], q = D[i]; return [mx(p[0], q[0], u), mx(p[1], q[1], u), Math.atan2(q[1] - p[1], q[0] - p[0])]; }) }; };
const bar = (g, p, q, w, v, z, m, t) => { const a = Math.atan2(q[1] - p[1], q[0] - p[0]), c = C1(a), s = S1(a); g.sheet([[p[0] - s * w / 2, p[1] + c * w / 2], [p[0] + s * w / 2, p[1] - c * w / 2], [q[0] + s * v / 2, q[1] - c * v / 2], [q[0] - s * v / 2, q[1] + c * v / 2]], z, m, { t }); };
// the body as one ribbon, for when it is tied or coiled: two checks across, each a true square. up: how much it climbs, so it passes over itself
const ribbon = (g, k, D, S, r, z, up, hem) => { const sk = skin(k, 0, 0, 3), n = D.length - 1, W = i => r * Math.min(1, .5 + S[i] / 12); for (let i = 0; i < n; i++) { const [x, y] = D[i], [X, Y] = D[i + 1], l = S[i + 1] - S[i]; if (l < .01) continue; const a = (X - x) / l, b = (Y - y) / l, p = W(i), q = W(i + 1), e = .7; g.sheet([[x - a * e - b * p, y - b * e + a * p], [x - a * e + b * p, y - b * e - a * p], [X + a * e + b * q, Y + b * e - a * q], [X + a * e - b * q, Y + b * e + a * q]], z + i * up, k.G, { t: (u, v) => { const c = (u - x) * -b + (v - y) * a, d = sk((S[i] + (u - x) * a + (v - y) * b) / r * 3, (c + r) / r * 3), dark = c * (a - b) > r * .45; return hem && c > r - 2 ? [k.L, 3] : !dark ? d : Array.isArray(d) ? [d[0], Math.max(1, d[1] - 1)] : d - 1; } }); } };
// an eye in its own dark bead
const peep = (g, x, y, z, u, v, shut) => { g.sheet(rg(x, y, 4.6, 10), z, Z.night, { t: 3 }); if (shut) g.sheet([x - 2.5, y - .5, 5, 2], z + .3, Z.cream, { t: 1, e: 0 }); else { g.sheet(rg(x, y, 2.9, 8), z + .3, Z.cream, { t: 5, e: 0 }); g.sheet([x - 1 + u, y - 1 + v, 2, 2], z + .5, Z.ink, { t: 0, e: 0 }); } };
// one leg: a thigh, a knee, a painted boot. side 1 is the belly side, a its angle from straight out, b the bend at the knee
const leg = (g, k, [x, y, th], side, r, l, a, b, z, far) => { const o = th + side * Math.PI / 2, p = [x + C1(o) * r * .5, y + S1(o) * r * .5], A = o - side * a, B = A + side * b, q = [p[0] + C1(A) * (r * .5 + l * .45), p[1] + S1(A) * (r * .5 + l * .45)], e = [q[0] + C1(B) * l * .55, Math.min(59.5, q[1] + S1(B) * l * .55)]; bar(g, p, q, 3.4, 3.2, z, k.L, far ? 2 : 4); bar(g, q, e, 3.2, 2.4, z + .4, k.C, far ? 2 : 3); };
// an arm with a hand on it, reaching for a point. f: which fingers are up
const arm = (g, k, [x, y], T, z, far, fa, f = [1, 1, 1]) => { const d = Math.max(3, Math.hypot(T[0] - x, T[1] - y)), h = Math.sqrt(Math.max(0, 64 - d * d / 4)), m = [(x + T[0]) / 2 - (T[1] - y) / d * h, (y + T[1]) / 2 + (T[0] - x) / d * h]; bar(g, [x, y], m, 3.4, 3, z, k.L, far ? 2 : 4); bar(g, m, T, 3, 2.6, z + .4, k.L, far ? 2 : 3); f.forEach((u, i) => { if (u) { const c = fa + (i - 1) * .75; bar(g, T, [T[0] + C1(c) * 5, T[1] + S1(c) * 5], 2.8, 2, z + .8, k.C, far ? 2 : 4); } }); };
// a moth's feather: a bent leaf folded along its rib, teeth on the outer side
const plume = (g, a, l, z, k, t, s) => g.at(0, 0, a, g => { const R = bd([0, 0], [l * .5, -1], [l, 3], 6); g.sheet([...R, [l * .7, -3]].concat([[l * .2, -2]]), z, k.C, { t }); g.sheet([...R, [l * .85, 4.5], [l * .72, 2.6], [l * .6, 4.5], [l * .45, 2], [l * .3, 3]], z, k.C, { t: t - 1, same: 1 }); }, { sy: s });
// the head: gape opens the beak, pin is the size of the pupil (a parrot's grows and shrinks when it is thrilled), look moves it, back lays the feathers down
const head = (g, x, y, a, k, o) => g.at(x, y, a, g => { const s = o.gape || 0;
  g.at(-2, -6, 0, g => { plume(g, o.back ? (o.back > 1 ? -3.1 : -2.8) + (o.sway || 0) : -2.65 + (o.sway || 0), 14, 9, k, 3, 1); plume(g, o.back ? (o.back > 1 ? -2.65 : -2.25) + (o.sway || 0) : -.95 + (o.sway || 0) * .6, 14, 11, k, 4, 1); });
  g.at(4, 3, s * .9, g => { g.sheet([[-3, -2], [6, -1], [7, 2], [3, 5], [-3, 4]], 11, Z.night, { t: 3 }); if (s > .2) g.sheet([[-1, -2], [6, -3], [8, -1], [2, 1]], 11.4, Z.red, { t: 4, e: 0 }); });
  g.sheet([[-9, 2], [-8, -5], [-3, -9], [4, -8], [7, -3], [6, 4], [1, 7], [-6, 7]], 12, k.G, { t: (x, y) => x + y < -6 ? 4 : x * .4 + y > 4 ? 2 : 3 });
  g.at(3, -3, -s * .35, g => g.sheet([[0, -5], [6, -5], [12, -1], [14, 5], [12.5, 11], [10, 6], [6, 4], [0, 4]], 14, k.L, { t: (x, y) => y < x * .35 - 2.5 ? 4 : y > 4 + x * .05 ? 2 : 3 }));
  if (o.shut) { g.sheet(rg(-1.5, -1, 4, 9), 15, Z.cream, { t: 3, e: 0 }); g.sheet([-5, -1, 7, 2], 15.2, Z.ink, { t: 0, e: 0 }); return; }
  g.sheet(rg(-1.5, -1.5, 4.6, 10), 15, Z.cream, { t: 5, e: 0 }); const [u, v] = o.look || [0, 0], p = o.pin || 2; g.sheet(rg(-1.5 + u, -1.5 + v, p, 8), 15.3, Z.ink, { t: 0, e: 0 }); }, { sx: o.big || .88, sy: (o.big || .88) * (o.flip ? -1 : 1), up: o.up ?? -3 });
const POSE = { i: [[14, 47], [22, 46], [31, 47], [37, 40], [32, 31], [26, 27], [26, 18.5]], m: [[15, 45], [21, 44], [27, 45], [33, 44], [38, 38]], w: [[19, 53], [25, 54], [31, 51], [32, 43], [31, 35], [31, 28], [29, 18]], h: [[15, 54], [13, 45], [17, 34], [26, 28], [35, 30], [41, 37], [43, 47]], o: [[50, 52], [43, 46], [33, 37], [23, 28], [25, 18], [35, 14], [44, 19], [42, 30], [31, 39], [23, 45.5]],
  z: Array.from({ length: 16 }, (_, i) => { const a = (3.8 - i * .22) * Math.PI, r = 1 + i * 1.2; return [30.5 + C1(a) * r, 40 + S1(a) * r * .8]; }).concat([[40, 53]]) }, COUNT = { w: 9, m: 5 };
NAHUI.legs = function (g, t, q, k) { const { w, v, j, up, hit, zz, go, open } = st3(t, q), idle = q === "i", oops = idle && t > .7 && t < .95; let P = POSE[q].map(p => [...p]);
  if (idle) P = P.map(([x, y], i) => i < 2 ? [x, y] : [x + S1((t - i * .12) * TA) * i * .28 + (oops ? -i * .4 : 0), y + (oops ? i * .25 : 0)]);
  if (go) P = P.map(([x, y], i) => [x + C1((t - i * .16) * TA) * .5, y + S1((t - i * .22) * TA) * 1.2]);
  if (up) P = P.map(([x, y], i) => [x + j * i * .13, y]);
  if (hit) { const u = t < .1 ? 0 : t < .3 ? 1 : t < .5 ? .8 : t < .7 ? .35 : 0; P = t < .1 ? lerp(POSE.w, P, .8).map(([x, y], i) => [x + i * 1.2, y]) : t < .3 ? P : lerp(POSE.i, P, u).map(([x, y]) => [x, y + (t > .7 ? 1.5 : 0)]); }
  if (open) P = P.map(([x, y], i) => [x + S1((t + i * .2) * TA) * .8, y + C1((t + i * .2) * TA) * .6]);
  if (zz) P = P.map(([x, y], i) => [x, y - (i > 3 ? (1 - v) * .8 : 0)]);
  const R = up ? COMB : SIZE, N = COUNT[q] || 7, { D, S, B } = thread(P, N, R), hx = P[P.length - 1][0], hy = P[P.length - 1][1], spot = u => { const i = Math.round(u * (D.length - 1)); return [D[i][0], D[i][1], Math.atan2(D[Math.min(i + 1, D.length - 1)][1] - D[i - 1][1], D[Math.min(i + 1, D.length - 1)][0] - D[i - 1][0]), i]; };
  if (open) { ribbon(g, k, D, S, 4.8, 4, .05, 1); [[.13, -1, .2], [.33, -1, -.4], [.46, -1, -.5], [.68, -1, -.3]].forEach(([u, s, a], i) => leg(g, k, spot(u), s, 5, [6, 10, 7, 7][i], a + S1((t + i * .3) * TA) * .45, i & 1 ? 1.1 : -.9, 3)); [.1, .4, .62].forEach((u, i) => { const [x, y, , n] = spot(u), c = (t + i * .3) * TA * (i & 1 ? -1 : 1); peep(g, x, y, 4.6 + n * .05, C1(c) * 1.2, S1(c) * 1.2); }); }
  else if (zz) { ribbon(g, k, D, S, 4.8, 4, .012, 1); for (let i = 0; i < 5; i++) { const [x, y, a] = spot(.56 + i * .075), o = a + 1.57; bar(g, [x + C1(o) * 3, y + S1(o) * 3], [x + C1(o + .5) * 7, y + S1(o + .5) * 7], 4, 3, 3, k.C, 3); } const [x, y, , n] = spot(t < .5 ? .64 : .82); peep(g, x, y, 4.6 + n * .012, t * 4 & 1 ? 1 : -1, 0); }
  else str(g, D.filter((_, i) => i % 3 === 0), 3, 4.5, Z.ink, { flat: 1, t: 4, e: 0 });
  if (!open && !zz) B.forEach((b, i) => { const [x, y, a] = b, [r, h] = R(i), z = 6 + i * .06, u = S1((t - i / 8) * TA);
    // legs
    if (up) { const l = [6, 7, 12, 14, 16, 16, 15, 12, 0][i], n = i > 1 ? [x, y, -Math.PI / 2] : b; if (l) for (const s of [1, -1]) if (i > 1 || s > 0) leg(g, k, n, s, 5, l, i > 1 ? (i - 4) * .09 + j * .06 : 0, 0, z - 3); }
    else if (hit) { if (t > .5) leg(g, k, b, 1, r, 8, .5 - t, .4, z - 3); if (t < .5 && i) leg(g, k, b, -1, r, 8, -.9, -.5, z - 4, 1); }
    else if (go) { const c = S1((t - i / 5) * TA); leg(g, k, [x, y, 0], 1, r, 11, c * .36 + (i - 2) * .1, .25, z - 3); }
    else { if (i < 3) leg(g, k, [x, y, 0], 1, r, 10, u * .34 + (i - 1) * .12, .2, z - 3); else if (i < 5) leg(g, k, b, 1, r, 10, u * .5, .6, z - 3); if (i > 3 && i < 6) leg(g, k, b, -1, r, 7, u * .5 + .1, -.5, z - 4, 1); }
    // the bead: a barrel, folded along its back
    const sk = skin(k, 0, 0, 3); g.at(x, y, a, g => { const d = i * 6; g.sheet([[-h, -r * .55], [-h * .55, -r], [h * .55, -r], [h, -r * .55], [h, r * .55], [h * .55, r], [-h * .55, r], [-h, r * .55]], z, big(i) ? k.G : Z.night, { t: (x, y) => { if (!big(i)) return y < 0 ? 4 : 3; const c = sk((x + h) / h * 3 + d, (y + r) / r * (up ? 4.5 : 3)); return y > r * .5 ? Array.isArray(c) ? [c[0], Math.max(1, c[1] - 1)] : c : c; } }); });
    if (!big(i)) { const e = (i - 1) / 2; if (up) { g.sheet(rg(x, y, 3, 8), z + .3, Z.cream, { t: 5, e: 0 }); g.sheet([x - 1, y - 1, 2, 2], z + .5, Z.ink, { t: 0, e: 0 }); } else peep(g, x, y, z + .5, oops || hit ? 0 : .8, 0, !oops && !hit && Math.floor(t * 6) === e); } });
  // the two long legs it trails
  if (!zz && !open) { const [x, y, a] = B[0]; for (const s of [-1, 1]) if (up || !go && s < 0) bar(g, [x, y], [x - C1(a + s * .5) * 8, y - S1(a + s * .5) * 8], 3, 2, 4, k.C, 3); }
  // its hands
  if (idle) { const H = [B[5][0] + 2, B[5][1] + 2], F = [B[4][0] + 4, B[4][1]]; if (oops) { arm(g, k, F, [hx + 9, hy + 7], 5.2, 1, -1.2); arm(g, k, H, [hx + 11, hy + 4], 13, 0, -1.6); } else if (t < .4) { const c = t * 5 * TA / 2; arm(g, k, F, [41 + C1(c) * 2, 34 + S1(c) * 2], 5.2, 1, -.6); arm(g, k, H, [41 - C1(c) * 2, 33 - S1(c) * 2], 7.2, 0, .4); } else { const n = Math.floor((t - .4) * 10); arm(g, k, F, [40 + n * 2, 32 - (n & 1)], 5.2, 1, -.6, [0, 1, 0]); arm(g, k, H, [44, 33], 7.2, 0, -1.4, [1, n > 0, n > 1]); } }
  head(g, hx, hy, up ? -.42 + j * .06 : hit ? (t < .5 ? .95 : .3) : open ? .1 + w * .1 : zz ? .2 : oops ? .1 : go ? .08 + w * .06 : S1((t - .2) * TA) * .08, k, { gape: up ? .8 : hit ? (t < .3 ? .9 : .1) : open ? .3 : idle && !oops ? Math.max(0, S1(t * 5 * TA)) * .45 : 0, back: zz || go ? 2 : up || go || hit && t < .5, sway: up ? j * .06 : S1((t - .3) * TA) * .14, pin: up ? 1 : oops ? 3 : 1.6 + Math.max(0, S1(t * 2 * TA)) * .9, look: open ? [C1(t * TA) * 2, S1(t * TA) * 2] : idle && t < .4 ? [-1.5, .5] : [1.3, 0], shut: zz, flip: open, big: open ? 1 : .88, up: open ? 2 : -3 }); };
}
// the number. Seven wasp fish who want to be one big animal: a large one with a temper, two clerks, four small. The last one always goes the wrong way
{
FIT.many = { tuck: 0, wide: 1, tall: 1 };
const R = [9, 5.2, 5.2, 3.7, 3.7, 3.7, 3.7], ez = v => { v = Math.max(0, Math.min(1, v)); return v * v * (3 - 2 * v); }, sc = (P, r) => P.map(p => [p[0] * r, p[1] * r]);
// poses: x, y, turn, facing, curl of the tail. In this order: the large one, two middling, four small
const LOOSE = [[36, 37, -.08, 1, .1], [23, 23, -.3, 1, .2], [25, 53, .2, 1, -.2], [42, 18, .3, 1, .2], [20, 39, -.2, 1, .2], [44, 55, -.3, 1, 0], [31, 12, .2, -1, .2]];
const FISH = [[41, 34, 0, 1, 0], [29, 27, -.42, 1, .2], [29, 42, .42, 1, -.2], [22, 34.5, 0, 1, 0], [17, 27, .75, 1, .1], [17, 42, -.75, 1, -.1], [24, 34, 0, 1, 0]];
const WASP = [[39, 35, .1, 1, -.5], [25, 31, -.35, 1, 0], [32, 26, -.2, 1, 0], [21, 40, -.8, 1, 0], [16.5, 48, -1.7, 1, 0], [22, 55, .35, -1, 0], [32, 56, -.1, 1, 0]];
const SPEAR = [[48, 34, 0, 1, 0], [32, 26, .32, 1, 0], [32, 42, -.32, 1, 0], [19, 21, .32, 1, 0], [19, 47, -.32, 1, 0], [26, 34, 0, 1, 0], [11, 34, 0, -1, 0]];
const BURST = [[46, 35, .25, 1, .3], [38, 15, -.9, 1, .2], [38, 53, .8, 1, -.2], [22, 14, .9, -1, 0], [23, 54, -.8, -1, 0], [28, 35, .4, 1, 0], [11, 34, .1, -1, 0]];
const DAZED = [[33, 42, 3.35, 1, .2], [22, 21, 2.7, 1, .4], [44, 25, 2.7, -1, .4], [18, 38, 1.6, 1, .5], [32, 15, 2.8, 1, 0], [18, 52, 3.3, 1, 0], [43, 46, -1.2, 1, .5]];
const PILE = [[37, 50, .05, 1, .2], [23, 55, .05, 1, .1], [27, 44, -.15, 1, -.3], [46, 56.5, 0, -1, 0], [38, 39, .2, 1, .3], [20, 47, -.2, 1, -.2], [29, 36, 3.1, 1, .2]];
const to = (A, B, u) => A.map((v, i) => v + (B[i] - v) * u);
// its own eye: a wasp's, taller than wide and notched behind, bulging out of a fish. look moves the pupil, lid closes it
const peep = (g, x, y, e, z, [u, v], lid, ink) => { const p = e > 3 ? 3 : 2; if (lid > .9) return g.sheet([[x - e, y - .5], [x, y + 1], [x + e, y - .5], [x + e, y + 1.5], [x, y + 3], [x - e, y + 1.5]], z, ink, { t: 1, e: 0 }); g.sheet(sc([[-.9, -.5], [-.1, -1.2], [.8, -.9], [1, .2], [.4, 1.1], [-.5, 1], [-.5, .1]], e).map(q => [q[0] + x, q[1] + y]), z, Z.cream, { t: 5, e: 0 }); g.sheet([x - p / 2 + .2 + u * e * .45, y - p / 2 + v * e * .5, p, p], z + .2, Z.ink, { t: 0, e: 0 }); if (lid) g.sheet([[x - e * 1.1, y - e * 1.4], [x + e * 1.1, y - e * 1.4], [x + e * 1.1, y - e * .1], [x - e * 1.1, y - e * .8]], z + .3, ink, { t: 2, e: 0 }); };
const one = (g, i, P, k, o) => { const r = R[i] * o.puff, big = !i, odd = i === 6, [x, y, a, f, c] = P, F = Math.abs(f) < .4 ? (f < 0 ? -.4 : .4) : f, z = o.z, up = k.lit !== undefined; g.at(x, y, a, g => {
  // the wasp's half: a waist, a hooped belly, and a fish's tail on the end of it
  g.at(-r * .85, 0, c + o.wag, g => { if (o.fin) g.sheet(sc([[-1, -.2], [-1.75, -.85 * o.fin], [-1.5, 0], [-1.75, .85 * o.fin], [-1, .2]], r), z + .1, k.C, { t: (u, v) => v < 0 ? 4 : 2 }); g.sheet([[1, -1], [-r * .2, -1], [-r * .45, -r * .52], [-r * .85, -r * .45], [-r * 1.2, 0], [-r * .85, r * .45], [-r * .45, r * .52], [-r * .2, 1], [1, 1]], z + .4, k.L, { t: u => { const n = Math.floor((-u - r * .2) / (big || up ? 2.6 : 2)); return n & 1 ? [odd ? k.G : k.C, up && md(o.t * 8 - i, 4) < 2 ? 5 : 3] : 3; } }); });
  // two wings for fins, beating
  if (o.wing > .2) for (const s of [1, 0]) g.at(-r * .2, -r * .7, o.flap - s * (o.wing > 2 ? .42 : .5), g => g.sheet(sc([[.15, .1], [-.3, -.35], [-1.1, -.5], [-1.5, -.1], [-1.1, .3], [-.2, .25]], r * o.wing), z + (s ? -.3 : .2), k.C, { t: (u, v) => { const n = v < -r * .1 * o.wing; return o.wing > 2 && u < -r * 1.05 * o.wing ? [k.L, n ? 4 : 3] : s ? (n ? 3 : 2) : n ? 4 : 3; } }));
  if (big && o.leg) for (const [u, d] of [[-4, -.4], [0, .3], [4, 1]]) str(g, [[u, 7], [u + 5 + d * 3, 12], [u + 2 + d * 3 + o.leg, 19 - d * 2]], [2.8, 2], z - .3, k.L, { flat: 1, t: 4, e: 0 });
  // the fish's half carries the skin
  const sk = skin(k, 2, 0, (u, v) => v > r * .5 ? 2 : 3); g.sheet(sc([[1.12, -.05], [.75, -.65], [.1, -.98], [-.55, -.78], [-1, -.2], [-1, .2], [-.55, .78], [.1, .98], [.75, .68]], r), z + .5, odd ? k.L : k.G, { t: (big || r > 4.9 && !up) && !odd ? sk : (u, v) => v > 1 ? 2 : odd ? 4 : 3 });
  g.sheet(sc([[-.6, -.78], [-.35, -.84], [-.5, 0], [-.35, .84], [-.6, .78], [-.95, 0]], r), z + .7, odd ? k.G : k.L, { t: 3, e: 0 });
  if (big) { const m = o.gape; g.sheet([[10.6, .4 - m], [4, 3.4], [9, 4.4 + m]], z + .8, Z.night, { t: 1, e: 0 }); for (const [u, h] of [[8.6, 3], [6.2, 2]]) g.sheet([[u - 1.2, 4.4 + m * .6], [u + 1.2, 4.4 + m * .8], [u, 4.4 + m * .7 - h]], z + 1, Z.cream, { t: 5, e: 0 }); }
  if (big) for (const d of [0, 1]) str(g, o.dash ? [[5, -7 + d * 2], [0, -11 + d * 2], [-6, -12 + d * 3]] : o.nap ? [[6, -6], [10, -7 + d * 3], [12, -2 + d * 3]] : [[4 + d * 3, -7 + d], [6 + d * 5, -13 + d * 3 + o.wag * 4], [10 + d * 4, -16 + d * 5 + o.wag * 8]], 2, z + (d ? .6 : .2), k.C, { flat: 1, t: d ? 4 : 2, e: 0 });
  if (odd && up) g.sheet([[r * .8, -r * .45], [r * .8, r * .45], [r * 2.3, 0]], z + .6, Z.cream, { t: (u, v) => v < 0 ? 5 : 3, e: 0 });
  peep(g, r * .42, -r * .42, big ? 3.5 : r > 4.9 ? 2.8 : 2.2, z + 1.2, o.look, o.lid, k.L);
}, { sx: F }); };
const idle = t => LOOSE.map((p, i) => { const e = ez((t - .2 - (i % 4) * .03) / .22) * (1 - ez((t - .68 - (6 - i) * .02) / .2)), a = (t + i * .37) * TA, q = [p[0] + C1(a) * 1.6, p[1] + S1(a) * 2, p[2] + S1(a) * .12, p[3], p[4] + S1(a - 1) * .2]; if (i < 6) return to(q, FISH[i], e);
  // while the others hold the shape he swims the length of it, against the traffic, and it falls apart
  return [32 + 11 * C1(t * TA), 12 + 1.5 * S1(t * TA * 2), .1, S1(t * TA) > -.2 ? -1 : 1, S1(t * TA * 2) * .3]; });
NAHUI.many = function (g, t, q, k) { const { w, up, hit, zz, go, open, j } = st3(t, q);
  let P = idle(t), look = [0, 0], lid = 0, gape = 0;
  if (q === "i") look = t > .42 && t < .7 ? [.6, 0] : t < .42 ? [-.9, -.2] : [-.3, -1];
  if (go) P = LOOSE.map((p, i) => { const a = (t + i * .29) * TA; return i === 6 ? [31 + C1(t * TA) * 6, 12 + S1(a) * 1.5, .1, S1(t * TA) > -.3 ? -1 : 1, S1(a * 2) * .4] : [p[0] + C1(a) * 2.5, p[1] + S1(a) * 2, p[2] * .4 + S1(a) * .1, 1, S1(a - 1) * .5]; });
  if (up) { P = WASP.map((p, i) => [p[0] + (i & 1 ? j : -j) * .5, p[1] + (i % 3 ? j * .5 : 0), p[2] + (i && i < 3 ? j * .07 : 0), p[3], p[4]]); gape = 2.4 + j * .6; look = [.6, .3]; }
  if (hit) { const I = idle(0); P = SPEAR.map((p, i) => t < .4 ? to(p, BURST[i], ez(t / .3)) : to(BURST[i], I[i], ez((t - .3) / .6))); gape = t < .3 ? 3 : 1; }
  if (open) P = DAZED.map((p, i) => { const a = (t + i * .3) * TA; return [p[0] + C1(a) * 1.5, p[1] + S1(a) * 1.5, p[2] + S1(a) * .25, p[3], p[4] + C1(a) * .2]; });
  if (zz) P = PILE.map((p, i) => [p[0], p[1] - (i ? w * .7 + (i === 4 || i === 6 ? w * .6 : 0) : 0), p[2] + w * .03, p[3], p[4] + w * .06]);
  const lock = q === "i" ? ez((t - .3) / .15) * (1 - ez((t - .7) / .15)) : hit ? 1 - ez(t / .25) : 0;
  P.forEach((p, i) => { const beat = up ? 0 : lock * (i < 6 ? 1 : 0); one(g, i, p, k, { t, gape, nap: zz, dash: hit && t < .3, fin: up ? 0 : 1, leg: up ? 1 + j * .5 : 0, puff: up ? [1.08, 1, 1, 1.4, 1.3, 1.2, 1.1][i] : 1, z: 6 + (up ? [6, 1, 2, 5, 4, 3, 7][i] : i) * (zz ? .6 : 1.1), wag: zz ? 0 : S1((t * (up ? 2 : 1) + i * .3) * TA) * (up ? .05 : .25), wing: up ? [.7, 2.15, 2.4, 0, 0, 0, 0][i] : zz ? .75 : 1 - beat * .3,
    flap: zz ? -.1 : open ? .9 + S1((t + i * .2) * TA) * .2 : up ? (i === 2 ? 1.85 : i ? 1.4 : .3) + (i & 1 ? j : -j) * .08 + w * .04 : (.3 + Math.abs(S1((t * 2 + i * .17) * TA)) * .8) * (1 - beat), look: open ? [C1((t + i * .2) * TA), S1((t + i * .2) * TA)] : i ? [.5, 0] : look, lid: zz ? (i === 6 && t === .5 ? .5 : 1) : i === 0 && !open ? .5 : 0 }); }); };
}
// the neck. A cockerel's head, a goat's little body, and between them a paper bellows of five pleats. Always five: only how far apart they are changes, and that is all it knows how to do
{
FIT.neck = { tuck: 0, wide: 1, tall: 1 };
const N = 5, lim = PAPER.lim;
// how it holds itself, one row a frame. head x y, neck's bow x y, head's turn, jaw, comb up, tail up, body x y turn, squash, neck enters: 0 from below 1 from behind, pupil x y, lid
const POSE = {
  i: [[37, 25, -4, 0, .05, 0, .5, .4, 27, 47, 0, 0, 0, 1, 0, .45], [37, 29, -3, 0, .12, 0, .3, .2, 27, 48, 0, .1, 0, 1, 1, .5], [37, 32, -1, 0, .2, 0, .1, 0, 27, 49, .03, .2, 0, 1, 1, .6], [36, 21, -6, 0, -.1, 0, .6, .5, 27, 47, -.1, 0, 0, 1, 0, .2], [35, 16, -7, 0, -.3, 5, 1, 1, 27, 46, -.18, 0, 0, 1, -1, .1], [35, 18, -7, 0, -.22, 5, 1, .8, 27, 46, -.16, 0, 0, 1, -1, .3],
    [35, 17, -7, 0, -.2, 0, .9, .9, 27, 46, -.16, 0, 0, 1, 0, .55], [35, 17, -7, 0, -.2, 0, .8, .9, 27, 46, -.16, 0, 0, -1, 1, .55], [35, 18, -7, 0, -.12, 0, .8, .8, 27, 46, -.14, 0, 0, -1, 1, 0], [36, 18, -6, 0, -.05, 0, .8, .8, 27, 46, -.12, 0, 0, -1, 1, 0], [37, 20, -5, 0, .1, 3, 1, .6, 27, 47, -.05, 0, 0, 1, 0, .1], [37, 22, -4, 0, .06, 0, .7, .5, 27, 47, 0, 0, 0, 1, 0, .4]],
  m: [[41, 22, -3, 2, .05, 0, .6, .5, 27, 47, 0, 0, .1, 1, 0, .45], [38, 20, -6, 0, -.05, 0, .7, .7, 28, 46, -.06, 0, 0, 1, 0, .45], [34, 19, -8, 0, -.12, 0, .8, .8, 28, 45, -.12, 0, 0, 1, 0, .45], [37, 21, -7, 0, 0, 0, .7, .6, 27, 46, -.06, 0, 0, 1, 0, .45]],
  w: [[40, 43, 0, 0, .04, 0, 1, 1, 21, 49, -.1, -.45, 1, 2, 0, .3]],
  h: [[45, 36, 0, 0, -.04, 6, -1, .8, 16, 44, -.25, -.5, 1, 2, 0, 0], [44, 37, 0, -7, .1, 6, -.7, .4, 16, 44, -.2, -.5, 1, 2, 0, 0], [43, 45, 0, -9, .35, 3, .1, 0, 17, 45, -.1, -.3, 1, 1, 1, .2], [40, 39, 2, 6, .3, 1, .2, 0, 22, 46, -.05, 0, .7, 1, 1, .4], [38, 28, 0, 3, .1, 0, .4, .3, 27, 47, 0, 0, .2, 1, 0, .4]],
  o: [[41, 52, -5, 6, .06, 2, -.4, -.5, 18, 44, -1.25, .15, 1, 0, 0, .1], [41, 51, -5, 7, .08, 2, -.5, -.6, 17, 44, -1.35, .15, 1, 0, 0, .1], [40, 51, -2, 2, .1, 3, -.3, -.3, 16, 43, -1.6, .1, 1, 0, 0, .1], [40, 50, -1, 0, .04, 4, -.1, -.1, 16, 42, -1.7, .05, 1, 0, 0, .1], [41, 51, -5, 6, .04, 2, -.5, -.7, 18, 44, -1.3, .15, 1, 0, 0, .1], [41, 51, -6, 8, .06, 2, -.6, -.8, 19, 45, -1.15, .2, 1, 0, 0, .1]],
  z: [[37, 41, 0, 0, .3, 0, -.6, -.9, 28, 52, 0, .15, 0, 0, 0, 1], [36, 37, 0, 0, .2, 0, -.5, -.85, 28, 52, 0, .1, 0, 0, 0, 1], [36, 33, 0, 0, .1, 0, -.4, -.8, 28, 52, 0, 0, 0, 0, 0, 1], [36, 38, 0, 0, .24, 0, -.6, -.85, 28, 52, 0, .1, 0, 0, 0, 1]] };
const at = (q, t) => { const T = POSE[q], n = T.length, u = (q === "h" ? lim(t, 0, .8) * 5 : md(q === "m" ? t * 2 : t, 1) * n) + 1e-6, i = Math.floor(u), A = T[i % n], B = T[q === "h" ? Math.min(i + 1, n - 1) : (i + 1) % n]; return A.map((a, j) => mx(a, B[j], u - i)); };
// the bellows. Two planes to a pleat, one to the light and one away. Shut, they are wide and tight; open, they grow slim and the inside comes out between them
const bellows = (g, P, z, k, fat, slim) => { const D = [0]; for (let i = 1; i < P.length; i++) D.push(D[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1])); const len = D[D.length - 1], s = len / N, r = mx(fat, slim, lim((s - 2) / 2.6, 0, 1)), v = r - Math.min(2, s * .6), f = Math.min(1.7, s / 2);
  const cut = d => { let i = 1; while (i < D.length - 1 && D[i] < d) i++; const u = (d - D[i - 1]) / (D[i] - D[i - 1] || 1), a = P[i - 1], b = P[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [mx(a[0], b[0], u), mx(a[1], b[1], u), (b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
  const band = (d0, d1, r0, r1, m, t) => { const [x, y, a, b] = cut(d0), [X, Y, c, d] = cut(d1); g.sheet([[x - b * r0, y + a * r0], [x + b * r0, y - a * r0], [X + d * r1, Y - c * r1], [X - d * r1, Y + c * r1]], z, m, { t, e: 0 }); };
  // pressed shut you see only the five ridges
  for (let i = 0; i < N; i++) { const d = i * s, gap = s - f * 2; if (s < 2.6) { band(d, d + s, i & 1 ? r - 1.5 : r, i & 1 ? r - 1.5 : r, k.L, i & 1 ? 1 : 4); continue; } if (gap > .8) { const [x, y, a, b] = cut(d + gap / 2); band(d, d + gap, v - .5, v - .5, k.C, (X, Y) => md((X - x) * -b + (Y - y) * a + 1, 4) < 2 ? [Z.night, 2] : 4); } band(d + Math.max(0, gap), d + s - f, v, r, k.L, 1); band(d + s - f, d + s, r, v, k.L, 4); } };
const leg = (g, hx, hy, fx, fy, z, m, n, back) => { const kx = (hx + fx) / 2 + (back ? -2.5 : 2), ky = (hy + fy) / 2 - 1; str(g, [[hx, hy], [kx, ky], [fx, fy - 2]], [5, 3], z, m, { flat: 1, t: n }); g.sheet([[fx - 2, fy - 3], [fx + 2, fy - 3], [fx + 4, fy], [fx - 3, fy]], z + .3, Z.night, { t: n > 3 ? 4 : 2 }); };
// where the wattles hang: streaming behind in the punch, spilt on the floor after it
const ha0 = (q, t) => q === "h" ? -1.3 + t * 1.6 : q === "o" ? -1.2 : q === "w" ? -.35 : q === "z" ? .5 : 0, head = (g, k, p, L, q, t) => { const [, , , , , jaw, comb, , , , , , , ex, ey, lid] = p, R = Z.red, beak = k.C.id === "gold" ? Z.cream : Z.gold, fl = L[6];
  // the comb is one sheet with five points; it lies back with the wind and stands up with the temper
  const C = [[8, -3]]; [[5, 7], [1, 9], [-3, 9], [-7, 7]].forEach(([x, h], i) => { const a = -1.35 - i * .2 - (1 - fl) * .55, H = h * (.75 + .25 * comb); C.push([x + 1 + C1(a) * H, -5 + i * i * .3 + S1(a) * H], [x - 2, -7 + i * i * .7]); }); g.sheet([...C, [-7, 0], [0, 0]], 9, R, { t: (x, y) => y < -9 ? 4 : 3, e: 0 });
  g.sheet([[-7, 5], [-8, -2], [-5, -7], [3, -7], [7, -3], [7, 4], [3, 7], [-3, 7]], 10, k.C, { t: (x, y) => x + y > 5 ? 2 : 3 });
  if (jaw > 1) g.sheet([[4, 1], [12, 2], [9, 3 + jaw], [4, 5]], 10.2, Z.ink, { t: 1, e: 0 });
  g.sheet([[4, 3 + jaw * .3], [10, 3 + jaw], [9, 5 + jaw], [4, 6 + jaw * .3]], 10.4, beak, { t: 2, e: 0 }); g.sheet([[5, -4], [11, -2], [15, 3], [11, 2], [5, 3]], 11, beak, { t: (x, y) => y > x * .3 - 2 ? 3 : 4 });
  const wa = (p[4] - L[4]) * 2 - ha0(q, t); for (const [x, l, z, n] of [[1, 6, 10.5, 2], [5, 8, 10.8, 3]]) g.at(x, 3, wa, g => g.sheet([[-2, 0], [2, 0], [2.5, l], [0, l + 2.5], [-2.5, l]], z, R, { t: n }));
  g.sheet([[-4, -4], [1, -7], [6, -4], [6, 3], [2, 5], [-3, 3]], 11.2, R, { t: 3, e: 0 }); const x = 1.5, y = -1; g.sheet(rg(x, y, 4, 10), 11.4, Z.cream, { t: 5, e: 0 });
  if (q === "z") { g.sheet(rg(x, y, 4, 10), 11.6, R, { t: 2, e: 0 }); return g.sheet([x - 4, y, 8, 2], 11.8, Z.ink, { t: 1, e: 0 }); }
  const X = q === "o" ? C1(t * TA) * 1.8 : ex, Y = q === "o" ? S1(t * TA) * 1.8 : ey; g.sheet([x + X - 1.2, y + Y - 1.2, 2.4, 2.4], 11.6, Z.ink, { t: 0, e: 0 }); if (lid > .05) g.sheet([[x - 5, y - 5], [x + 5, y - 5], [x + 5, y - 4 + lid * 8 + (q === "w" ? 2 : 0)], [x - 5, y - 4 + lid * 8 - (q === "w" ? 3 : 0)]], 11.8, R, { t: (X, Y) => Math.hypot(X - x, Y - y) < 4.4 ? 2 : null, e: 0 }); };
NAHUI.neck = function (g, t, q, k) { const p = at(q, t), L = at(q, q === "h" ? Math.max(0, t - .2) : t - .1), n = Math.floor(t * 8 + .01), j = q === "w" ? (n & 1 ? 1 : -1) : 0, [hx, hy, cx, cy, ha, , , , bx, by, ba, sq, na] = p, c = C1(ba), s = S1(ba), sx = 1 + sq * .35, sy = 1 - sq * .6;
  const on = (x, y) => [bx + j * .5 + x * sx * c - y * sy * s, by + x * sx * s + y * sy * c], F = [bx - 7, bx + 6];
  // the tail: long sickle feathers, a beat behind
  const stiff = q === "w" || q === "h" && t < .3; if (stiff) for (let i = 0; i < 4; i++) { const [x, y] = on(-7, -4 + i), a = q === "w" ? -1.5 - i * .36 + j * .04 : -1.3 - i * .2, l = 18 - i * 3; g.sheet([[x - 2, y], [x + 2.5, y + 1], [x + C1(a) * l + 1.5, y + S1(a) * l], [x + C1(a) * l - 1, y + S1(a) * l - 1]], 3 + i * .3, i & 1 ? k.C : k.L, { t: i & 1 ? 3 : 4 }); }
  const T = (L[7] + 1) / 2, nar = { h: mx(.1, 1, t), o: .1, m: .8 }[q] || 1; if (!stiff) [[-20, -11, -9, 0], [-15, -11, -3, 1], [-10, -9, 2, 0], [-5, -6, 5, 1]].forEach(([up, X, Y, m], i) => { const [x, y] = on(-8, -4 + i), e = .35 + T * .75; str(g, bd([x, y], [x + (X * .35 - 1) * nar, y + up * e * 1.2], [x + X * nar, Math.min(57, y + mx(9 + i, Y, T))]), [5, 2], 3 + i * .3, m ? k.C : k.L, { flat: 1, t: m ? 3 : 4 }); });
  // four small hooves that stay where they are put
  const st = (i, ph) => { if (q === "m") { const u = md(t + ph, 1); return u < .5 ? [4 - u * 16, 0] : [-4 + (u - .5) * 16, S1((u - .5) * TA) * 6]; } if (q === "i" && i === 1) { const u = t * 12; return u > 9.5 && u < 10.5 ? [3, 5] : [0, 0]; } if (q === "w") return [i & 1 ? 8 : -3, 0]; if (q === "h") return [(i & 1 ? 4 : -1) * (1 - t), 0]; if (q === "o") return [2, 0]; return [0, 0]; };
  if (q !== "z") [[F[0], 0, 5], [F[1], .5, 5], [F[0] + 4, .5, 1], [F[1] + 4, 0, 1]].forEach(([x, ph, z], i) => { if (q === "o" && i & 1) return; const [dx, up] = st(i, ph), h = on(i & 1 ? 6 : -6, 3); leg(g, h[0] + (i > 1 ? 3 : 0), h[1], x + dx, 60 - up, z, k.C, i > 1 ? 2 : 4, !(i & 1)); }); else for (const x of [20, 32]) g.sheet([[x, 57], [x + 6, 57], [x + 8, 60], [x - 1, 60]], 7, Z.night, { t: 4 });
  g.at(bx + j * .5, by, ba, g => g.sheet([[-12, -3], [-7, -7], [5, -7], [10, -3], [10, 3], [7, 8], [4, 5], [1, 8], [-2, 5], [-5, 8], [-8, 5], [-11, 6]], 6, k.G, { t: skin(k, 0, 0, (x, y) => y > 3 ? 2 : 3) }), { sx, sy });
  const A = q === "o" ? [bx + 3, by - 7] : on(mx(6, q === "h" ? -2 : 6, na), mx(-1, q === "h" ? -4 : -1, na)), h = [hx + j, hy], ax = mx(-1, -6, na), ay = mx(6, 1, na), B = [h[0] + ax * C1(ha) - ay * S1(ha), h[1] + ax * S1(ha) + ay * C1(ha)];
  if (q === "w") { A[0] = B[0] - 10; A[1] = B[1]; }
  bellows(g, bd(A, [(A[0] + B[0]) / 2 + cx, (A[1] + B[1]) / 2 + cy], B, 24), 8, k, q === "w" ? 16 : 8, q === "o" ? 5 : q === "h" ? 6.2 : 5.6); g.at(h[0], h[1], ha, g => head(g, k, p, L, q, t), q === "w" ? { sx: .88, sy: 1.1 } : q === "h" && t < .3 ? { sx: 1.04, sy: .92 } : {}); };
}
// the nose. An anteater's snout as long as the rest of it, going along the ground in front of everything; behind it an armadillo's back, plate over plate, and a porcupine's quills between the plates.
// It has never looked up. Its tongue has: there is one open eye on this animal, and it is on the tip of the tongue
{
FIT.quill = { tuck: 0, wide: 1, tall: 1 };
const AL = PAPER.along, R2 = Math.round, bump = (t, a, b) => t > a && t < b ? S1((t - a) / (b - a) / 2 * TA) : 0;
// a round bar with rings that go round it. f(n, c): what is painted n pixels down its length, c from -1 (the lit side) to 1
const bar = (g, P, W, z, m, f) => { const n = 22, A = [], B = [], K = []; let l = 0; for (let i = 0; i <= n; i++) { const [x, y, a, b] = AL(P, i / n), r = AL(W.map((w, j) => [j, w]), i / n)[1] / 2; if (i) l += Math.hypot(x - K[i - 1][0], y - K[i - 1][1]); A.push([x + b * r, y - a * r]); B.push([x - b * r, y + a * r]); K.push([x, y, a, b, r, l]); }
  g.sheet([...A, ...B.reverse()], z, m, { t: (x, y) => { let q = K[0], d = 1e9; for (const p of K) { const e = (p[0] - x) ** 2 + (p[1] - y) ** 2; if (e < d) { d = e; q = p; } } const s = q[2] - q[3] >= 0 ? 1 : -1; return f(q[5] + (x - q[0]) * q[2] + (y - q[1]) * q[3], ((x - q[0]) * -q[3] + (y - q[1]) * q[2]) / q[4] * s); } }); };
// one quill: plum, a pale band, a pale point
const spine = (g, x, y, a, L, z, k, dim) => g.at(x, y, a, g => g.sheet([[0, -2], [L * .6, -1.7], [L, 0], [L * .6, 1.7], [0, 2]], z, k.C, { e: 0, t: (u, v) => !dim && u > L * .6 && u > L - 6 ? [Z.cream, 4] : v < 0 ? 4 : 2 }));
// the back: plates on one hinge, the hind ones over the front ones. up(i): how far quill i stands, 0 flat along the back, 1 straight out
const shell = (g, k, x, y, R, a0, a1, n, o) => { const st = (a1 - a0) / n, sk = skin(k, 0, 0, 3), sy = o.sy || 1; for (let i = 0; i < n; i++) { const A = a0 + st * i, B = A + st, z = 14 - i * 1.1, p = (a, r) => [x + C1(a) * r, y + S1(a) * r * sy], E = [p(A, R), p(A + st * .5, R + .8), p(B + st * .12, R + 1.4)], [ox, oy] = o.ap || [x, y], A1 = o.ap ? Math.atan2(E[0][1] - oy, E[0][0] - ox) : A, s1 = o.ap ? md(Math.atan2(E[2][1] - oy, E[2][0] - ox) - A1, TA) : st;
    g.sheet(o.ap ? [o.ap, ...E] : [p(A, 2.5), ...E, p(B, 2.5)], z, k.G, { e: o.ap && i ? 1 : 0, t: (u, v) => { const d = Math.hypot(u - ox, (v - oy) / sy), a = (md(Math.atan2((v - oy) / sy, u - ox) - A1 + 1, TA) - 1) / s1, w = d < (o.ap ? 9 : 4) ? 3 : sk(a * 5 + 5 * i - .5, o.ap ? d - .5 : d - R + 63.5); return Array.isArray(w) && !o.ap && a > .85 ? [w[0], Math.max(1, w[1] - 1)] : w; } });
    for (const h of [0, 1]) { const q = i + h * .5, a = A + st * (.3 + h * .5), [bx, by] = p(a, R - 3); if (by < 54 || o.under) spine(g, bx, by, mx(o.flat, Math.max(o.least ?? -9, Math.min(o.most ?? 9, a)), o.up(q)), o.len(q) * (h ? .72 : 1), z - .4 - h * .3 - (o.back || 0), k, h); } } };
const leg = (g, k, x, y, X, Y, z, far) => { bar(g, [[x, y], [mx(x, X, .5) - 1.5, mx(y, Y, .5)], [X, Y - 2]], [6, 4], z, far ? k.C : k.L, (n, c) => far ? 2 : c > .2 ? 2 : 3); for (const d of [0, 3]) g.sheet([[X - 3 + d, Y - 3], [X + d, Y - 3], [X + 3 + d, Y]], z + .3, Z.cream, { t: far ? 2 : 4, e: 0 }); };
// the head is only where the snout begins: an ear, a shut lid, then nose, nose, nose. w: widths, n: how wide the nostril is open
const nose = (g, k, P, W, n, eye, z, at = .2, from = 12) => { bar(g, P, W, z, k.L, (l, c) => l > from && md(l - from, 6) < 2.2 ? [k.C, c > .3 ? 2 : 3] : c > .35 ? 2 : c < -.3 ? 4 : 3);
  const [x, y, a, b] = AL(P, .999), [ex, ey, ea, eb] = AL(P, at); g.at(x, y, Math.atan2(b, a), g => { const r = 3.4 + n; g.sheet([[-2, -r + 1], [1, -r], [3, -r + 1], [3, r - 1], [1, r], [-2, r - 1]], z + 2, k.C, { t: (u, v) => v < 0 ? 4 : 3 }); g.sheet([[1, -1 - n * .6], [4, -1.4 - n * .6], [4, 1 + n * .8], [1, 1 + n * .8]], z + 2.4, Z.ink, { t: 0, e: 0 }); });
  g.at(ex, ey, Math.atan2(eb, ea), g => { if (eye) { g.sheet(rg(1, -1, 3.6, 8), z + 1, k.C, { t: 2, e: 0 }); g.sheet(rg(1, -1, 2.7, 8), z + 1.1, Z.cream, { t: 5, e: 0 }); g.sheet([eye[0], eye[1] - 2, 2, 2], z + 1.2, Z.ink, { t: 0, e: 0 }); } else g.sheet([0, -1, 4, 2], z + 1, Z.ink, { t: 1, e: 0 }); });
  g.at(ex, ey, Math.atan2(eb, ea) * .4, g => { g.sheet([[1, -3], [-5, -5], [-8, -10], [-3, -11], [2, -7]], z + .6, k.C, { t: 4 }); g.sheet([[0, -4], [-4, -6], [-5, -9], [-1, -7]], z + .8, k.L, { t: 2, e: 0 }); }); };
// the tongue, and what it sees
const tongue = (g, k, P, z, open) => { str(g, P, [2.6, 2.6], z, k.C, { flat: 1, t: 4, e: 0 }); const [x, y] = P[P.length - 1].map(R2); g.sheet([x - 2, y - 2, 5, 5], z + .5, k.C, { t: 4 }); if (open) { g.sheet([x - 1, y - 1, 3, 3], z + .8, Z.cream, { t: 5, e: 0 }); g.sheet([x, y - 1, 2, 2], z + 1, Z.ink, { t: 0, e: 0 }); } };
NAHUI.quill = function (g, t, q, k) { const { w, up, hit, zz, open, go, j, v } = st3(t, q);
  if (zz) { const b = w > .5 ? 1 : 0; shell(g, k, 31, 47, 12.4 + b * .7, -3.9, 2.1, 9, { ap: [36, 55], flat: 0, up: () => .85, len: i => 9 + b + (R2(i * 2) & 1) }); g.at(42, 56.5, -.1, g => { g.sheet([[-5, -3], [2, -2.4], [2, 2.4], [-5, 3]], 17, k.L, { t: (x, y) => y > 1 ? 2 : 4 }); g.sheet([[1, -3 - b], [5, -3.4 - b], [5, 3], [1, 2.6]], 18, k.C, { t: 4 }); g.sheet([3, -1.4 - b, 2, 3], 18.4, Z.ink, { t: 0, e: 0 }); }); return; }
  if (open) { const r = w * .16; g.at(25, 47, r, g => { shell(g, k, 0, -2, 14, .1, 3.05, 6, { under: 1, flat: 1.5, up: () => 1, len: i => i > 1 && i < 4 ? 3 : 7 });
      g.sheet([[-14, -2], [-9, -6], [0, -8], [9, -6], [14, -2], [8, 0], [-8, 0]], 16, k.L, { t: x => md(x + 14, 5) < 2 ? [k.C, 2] : 4 });
      for (const [x, p, z] of [[-9, 0, 15], [-3, .3, 17], [5, .6, 15], [10, .8, 17]]) { const s = S1((t * 2 + p) * TA) * 3; bar(g, [[x, -4], [x + s * .4, -10], [x + s, -14]], [6, 4], z, z > 15 ? k.L : k.C, () => z > 15 ? 3 : 2); g.sheet([[x + s - 2, -13], [x + s + 2, -13], [x + s + 3, -18], [x + s, -15], [x + s - 3, -18]], z + .3, Z.cream, { t: 4, e: 0 }); } });
    nose(g, k, bd([35, 45], [46, 40 + w], [49, 56]), [9, 8, 6, 5], 1, [w * 1.4, v], 18); tongue(g, k, bd([49, 58], [54, 60], [52, 51 + w * 2]), 17, 1); return; }
  // standing: where the hinge is, where the snout goes, how the quills lie
  const f = R2(t * 5), H = hit ? [1, .8, .4, 0, 0][f] : 0, s = go ? bump(md(t * 2, 1), 0, .5) : hit ? 0 : bump(t, 0, .13) + bump(t, .16, .29) + bump(t, .33, .46), lick = go || hit || up ? 0 : bump(t, .5, .98);
  let x = 23, y = 52 - s * .7, sy = 1, tip = 50 + s * 2 - lick * 3, P = bd([28, 47], [36, 59 - s], [tip, 56 - s * 1.5]), wd = [10, 9, 7, 5, 5];
  if (!go && q === "i") wd.forEach((v, i) => wd[i] += i < 4 ? 2 * Math.max(0, 1 - Math.abs(i - 4 + (t - .4) * 18)) : 0); // a swallowed smell goes up the snout
  if (up) { x = 27; P = bd([31, 48], [30, 28], [51, 28]); } if (hit) { x = [20, 20, 22, 26, 24][f]; y = 53; sy = 1 - H * .36; tip = [47, 48, 48, 44, 49][f]; P = bd([x + 5, 45 + H * 3], [35, 58], [tip, 56]); }
  const step = p => go ? Math.max(0, S1((t + p) * TA)) * 3 : 0, sw = (p, a) => go ? -C1((t + p) * TA) * 3 : hit ? H * (a < x ? -4 : 3) : 0;
  for (const [a, z, p] of [[x - 5, 2, 0], [x + 9, 2, .5], [x - 8, 16, .5], [x + 4, 12, 0]]) leg(g, k, a + 1, y - 1, a + sw(p, a), 60 - step(p), z, z < 5);
  g.sheet([[x - 10, y - 3], [x + 9, y - 3], [x + 7, y + 4], [x - 8, y + 4]], 5, k.C, { t: 1, e: 0 });
  shell(g, k, x, y, 12, -3.3, -.35, 5, { sy, back: up ? 14 : 0, least: up ? -2.3 : -9, most: -1.3, flat: hit ? mx(-2.3, -2.9, H) : -2.3, up: i => up ? .92 + j * .05 : hit ? .22 : .3 + .12 * S1((t * (go ? 2 : 1) + i * .1) * TA), len: i => { const u = i / 5; return up ? 9 + 12 * S1(Math.min(1, u * 1.5) * TA / 4) + 7 * Math.max(0, C1((t + u) * TA)) * Math.min(1, .1 + u * 2) : (5 + 9 * S1(Math.min(1, u * 1.7) * TA / 4)) * (1 - H * .25); } });
  nose(g, k, P, wd, up ? 2 : s * .8, up && [1, 0], up ? 7 : 15, up ? .42 : .22, up ? 20 : 12);
  const [nx, ny] = AL(P, 1); if (lick > .15) tongue(g, k, bd([nx, ny + 1], [nx + 6 * lick, ny + 3], [nx + 4, ny + 1 - lick * 15]), 14.5, lick > .8); if (H > .1) { const l = [11, 9, 5][f]; tongue(g, k, bd([nx, ny + 1], [nx + l * .5, ny + 1 + f], [nx + l, ny + 1 - f * 5]), 14.5, 1); }
};
}
// the mouth: a crocodile's jaws on a serpent's throat, carried about by two goat's legs that were not asked. It sings. On its tongue sits a small copy of it that sings the same, late
{
FIT.scream = { tuck: 0, wide: 1, tall: 1 };
const smooth = P => { const R = []; for (let i = 0; i < P.length - 1; i++) { const a = P[i - 1] || P[i], b = P[i], c = P[i + 1], d = P[i + 2] || c; for (let s = 0; s < 4; s++) { const t = s / 4, f = j => .5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t * t * t); R.push([f(0), f(1)]); } } R.push(P[P.length - 1]); return R; };
// one number, or a list of them, read off a row of moments [when, what]
const mixed = (a, b, u) => Array.isArray(a) ? a.map((v, i) => mixed(v, b[i], u)) : mx(a, b, u);
const key = (t, K) => { let i = 0; while (i < K.length - 2 && t >= K[i + 1][0]) i++; const [a, A] = K[i], [b, B] = K[i + 1]; return mixed(A, B, Math.max(0, Math.min(1, (t - a) / (b - a)))); };
const turn = (x, y, a, u, v) => [x + C1(a) * u - S1(a) * v, y + S1(a) * u + C1(a) * v];
// teeth: [where along the jaw, how long, how wide]. No two the same
const teeth = (g, T, s, z, t) => { for (const [x, l, w] of T) g.sheet([[x - w / 2, -s], [x + w / 2, -s], [x + (l > 5 ? -1 : 0), s * l]], z, Z.cream, { t, e: 0 }); };
// a goat's leg: shaggy to the knee, then a stick, then a split hoof
const leg = (g, hx, hy, fx, fy, z, k, d) => { const kx = mx(hx, fx, .5) + 4, ky = mx(hy, fy, .3), bx = fx - 4, by = fy - 6; str(g, [[kx - 1, ky], [bx, by]], [4, 3], z, Z.night, { flat: 1, t: d ? 2 : 3 }); str(g, [[bx, by - 1], [fx, fy - 2]], [3, 3], z, Z.night, { flat: 1, t: d ? 2 : 4 });
  g.sheet([[hx - 5, hy - 3], [hx + 3, hy - 5], [kx + 2, ky - 3], [kx + 3, ky + 2], [kx, ky], [kx - 2, ky + 4], [kx - 5, ky], [hx - 5, hy + 3]], z + .5, k.C, { t: d ? 1 : (x, y) => md(x - y * .4, 5) < 1.7 && md(y, 6) < 3.4 ? 2 : 3 }); g.sheet([[fx - 3, fy - 3], [fx + 2, fy - 3], [fx + 5, fy], [fx - 3, fy]], z + .6, Z.cream, { t: d ? 1 : 3, e: 0 }); };
// the echo: the same head, a quarter the size, in the same colours
const echo = (g, x, y, a, o, z, k) => { g.at(x, y, a, g => { g.sheet([[-2, 0], [C1(o) * 7, -S1(o) * 7], [C1(o) * 7, S1(o) * 7]], z, Z.night, { t: 1, e: 0 }); g.at(0, 0, o * .8, g => g.sheet([[-3, 0], [7, 0], [6, 3], [-2, 3]], z + .1, k.L, { t: 3 })); g.at(0, 0, -o, g => { g.sheet([[-4, 1], [-4, -3], [-1, -5], [3, -4], [8, -3], [8, 0]], z + .3, k.G, { t: 4 }); g.sheet([-1, -3, 2, 2], z + .5, Z.ink, { t: 0, e: 0 }); g.sheet([[-4, -1], [-2, -4], [-7, -6]], z + .2, Z.cream, { t: 4, e: 0 }); }); }); };
// its eye: a goat's, a ball with a slot across it that stays level however the head is thrown, under the painted lid of someone who has heard better. lid 0 open to 1 shut, look: where the slot sits
const eye = (g, x, y, a, z, k, lid, look) => { x = Math.round(x); y = Math.round(y); const shut = lid > .9; g.sheet(rg(x, y, 5.4, 12), z, shut ? k.C : Z.cream, { t: shut ? 3 : 5, e: 0 }); if (!shut) { g.sheet(rg(x + .5 + look[0], y + look[1], 3.4, 10), z + .1, k.C, { t: 4, e: 0 }); g.sheet([x - 2 + look[0], y - 1 + look[1], 5, 2], z + .2, Z.ink, { t: 0, e: 0 }); }
  g.at(x, y, a, g => { if (shut) g.sheet([[-5, -1], [-2, 1], [2, 1], [5, -1], [4, 3], [0, 4], [-4, 3]], z + .4, Z.ink, { t: 0, e: 0 }); else if (lid > .05) g.sheet([[-6, -6 + lid * 7], [-5, -4], [-2, -7], [3, -7], [6, -4], [6, -6 + lid * 7]], z + .4, k.C, { t: 2 }); }); };
NAHUI.scream = function (g, t, q, k) { const { w, v, up, hit, zz, open, go, j } = st3(t, q), T = t * TA;
  // hip, chest, nape, hinge of the jaws; a: where the mouth points, u and l: how far each jaw is from there; fat: the breath in it; toe: near and far foot; tip: end of the tongue, ta and to: which way the small head looks and how wide
  let P;
  if (up) P = { hip: [26, 44], chest: [38, 39], nape: [29, 36], h: [27.5 + j * .6, 34], a: -1.15 + j * .02, u: .8 + j * .03, l: .75 - j * .03, fat: [12, 21 + w], toe: [[33, 60], [23, 60]], tip: [39 + j, 13 - v], bow: 4, ta: -1.1, to: .55 + .2 * S1(T - 1.6), lid: 1, look: [0, 0], arm: [[49, 40 + j], [46, 44 + j]] };
  if (hit) { const K = [[0, [[20, 46], [29, 42], [25, 36], [25, 32], .05, 1.0, .85, [11, 14], [[36, 60], [10, 58]], [40, 32], 0, 0, .15, 0, [1, 0], [[10, 36], [8, 40]]]], [.2, [[21, 46], [30, 42], [26, 36], [26, 32], .1, 1.0, .8, [11, 13], [[36, 60], [11, 59]], [52, 32], 0, 0, .75, 0, [2, 0], [[11, 37], [9, 41]]]], [.4, [[22, 47], [30, 42], [25, 35], [24, 31], .15, .75, .65, [11, 13], [[35, 60], [14, 60]], [49, 35], -3, .1, .8, .2, [2, 1], [[16, 44], [13, 46]]]], [.6, [[23, 47], [30, 41], [24, 33], [23, 29], .1, .5, .5, [11, 15], [[34, 60], [19, 60]], [42, 34], -2, .1, .3, .4, [1, 0], [[33, 47], [30, 48]]]], [.8, [[24, 45], [31, 39], [23, 32], [23, 29], 0, .46, .4, [11, 17], [[32, 60], [22, 60]], [40, 29], -2, -.1, .1, .4, [0, 0], [[41, 42], [39, 43]]]], [1, [[24, 45], [31, 39], [23, 32], [23, 29], 0, .46, .4, [11, 17], [[32, 60], [22, 60]], [40, 29], -2, -.1, .1, .4, [0, 0], [[41, 42], [39, 43]]]]], n = "hip chest nape h a u l fat toe tip bow ta to lid look arm".split(" "), r = key(t, K); P = Object.fromEntries(n.map((m, i) => [m, r[i]])); }
  else if (open) P = { hip: [20, 49 + w * .6], chest: [21, 41 + w], nape: [18, 35 + w], h: [23, 37 + w * 1.5], a: .28, u: .3 + w * .1, l: .3 + w * .04, fat: [11, 11 - w * 2], toe: [[29, 60], [14, 60]], tip: [46, 55], bow: -4, ta: .35 + v * .2, to: .3 + .3 * S1(T + 1), lid: .75, look: [0, 1], arm: [[29 + w, 54], [24 + w, 54]] };
  else if (zz) P = { hip: [21, 53], chest: [16, 46 - w], nape: [18, 43], h: [21, 48], a: .02, u: .06 + .04 * w, l: .02, fat: [12, 15 + w * 2], toe: [[29, 60], [18, 60]], tip: [45, 34 - w], bow: 0, ta: 0, to: 0, out: 1, back: t >= .5, lid: 1, look: [0, 0], arm: [[33, 58], [31, 58]] };
  else if (go) { const s = S1(T * 2), s1 = S1(T * 2 - 1); P = { hip: [25, 45 - Math.abs(w)], chest: [32, 38 - Math.abs(w)], nape: [23, 31 + s * .7], h: [23, 28 + s], a: -.05 + s1 * .05, u: .4 + s1 * .12, l: .36 + s1 * .1, fat: [11, 17], toe: [[29 + v * 7, 60 - Math.max(0, w) * 6], [27 - v * 7, 60 - Math.max(0, -w) * 6]], tip: [38, 26 + s1 * 2], bow: -2, ta: -.1 - s1 * .15, to: .3 + .3 * S1(T * 2 - 2), lid: .4, look: [1, 0], arm: [[41, 42 + s], [39, 43 + s]] }; }
  else if (!P) { const o = key(t, [[0, .46], [.1, .44], [.25, .5], [.4, .4], [.42, .6], [.5, .62], [.58, .04], [.8, .04], [.92, .46], [1, .46]]), e = key(t, [[0, .15], [.3, .1], [.45, .1], [.5, .7], [.75, .7], [.83, .05], [1, .15]]), out = key(t, [[0, 0], [.5, 0], [.58, 1], [.8, 1], [.92, 0], [1, 0]]), y = key(t, [[0, 0], [.35, 1.5], [.42, -2], [.5, -2], [.58, 1], [1, 0]]);
    P = { hip: [24, 45], chest: [31, 39 + y * .5], nape: [23, 32 + y * .5], h: [23, 29 + y], a: 0, u: o, l: o * .85, fat: [11, 17 + key(t, [[0, 0], [.38, 3], [.5, -1], [1, 0]])], toe: [[32, 60], [22, 60]], tip: [mx(40, 45, out), mx(29, 15, out) + y + S1(T * 2)], bow: -2, out, ta: -.1 - out * .35, to: e, lid: t > .4 && t < .55 ? 0 : t >= .55 && t < .85 ? .25 : .5, look: out > .5 ? [2, 2] : [0, 0], arm: [[41, 42 + y], [39, 43 + y]] }; }
  const [hx, hy] = P.h, A = P.a - P.u, B = P.a + P.l;
  leg(g, P.hip[0] - 1, P.hip[1], ...P.toe[1], 1, k, 1); leg(g, P.hip[0] + 2, P.hip[1], ...P.toe[0], 7, k, 0);
  g.sheet([[P.hip[0] - 5, P.hip[1] - 2], [P.hip[0] - 7, P.hip[1] - 7], [P.hip[0] - 12, P.hip[1] - 8 + (open ? 7 : w)], [P.hip[0] - 10, P.hip[1] - 3]], 3, k.C, { t: 4 });
  tube(g, smooth([P.hip, P.chest, P.nape, P.h]), P.fat, 0, 6, k, { belly: 1, ox: P.hip[0], oy: P.hip[1] });
  // the small front legs, hooves held together under the breastbone, as one stands for a recital
  P.arm.forEach(([x, y], d) => { const sx = P.chest[0] + 3 - d * 3, sy = P.chest[1] + 1; str(g, [[sx, sy], [(sx + x) / 2, Math.max(sy, y) + 2], [x, y]], [4, 3], d ? 5 : 8.5, k.C, { flat: 1, t: d ? 2 : 4 }); g.sheet(rg(x, y, 2.4, 6), d ? 5.2 : 8.7, Z.night, { t: d ? 2 : 3 }); });
  // the dark, and the ribbed roof of it
  const r = 25, D = [[hx, hy]]; for (let i = 0; i <= 6; i++) { const u = i / 6, m = r * (1 - (up ? .5 : .36) * Math.sin(u * Math.PI)); D.push(turn(hx, hy, mx(A, B, u), m, 0)); } g.sheet(D, 8, Z.night, { t: 0, e: 0 });
  g.at(hx, hy, A, g => { if (P.u + P.l > .3) { g.sheet([[2, 0], [28, 0], [24, 4], [8, 4]], 8.2, k.C, { t: x => md(x, 5) < 2 ? 1 : 2, e: 0 }); } });
  g.at(hx, hy, B, g => { if (P.u + P.l > .3) teeth(g, [[13, 4, 4], [22, 5, 4]], -1, 8.4, 2); });
  // the tongue with somebody on it
  const [tx, ty] = P.tip, out = P.out > .4, [ax, ay] = turn(hx, hy, P.a, out ? 20 : 5, out ? 0 : 2), m = out ? [ax + 7, ay + 1] : turn((hx + tx) / 2, (hy + ty) / 2, Math.atan2(ty - hy, tx - hx), 0, -P.bow); str(g, bd([ax, ay], m, [tx, ty]), out ? [4, 3.4] : [6, 4], out ? 12.8 : 9, k.C, { flat: 1, t: 4 }); g.at(tx, ty, 0, g => echo(g, 0, 0, P.ta, P.to, out ? 13.4 : open ? 11 : 9.4, k), { sx: P.back ? -1 : 1 });
  g.at(hx, hy, B, g => { g.sheet([[-5, -3], [4, 0], [14, 1], [24, 0], [29, -4], [31, 1], [26, 6], [13, 8], [0, 8], [-5, 5]], 10, k.L, { t: (x, y) => y > 5.5 ? 2 : x > -2 && x < 26 && y > 2 && y < 4.4 && md(x, 5) < 2.4 ? [k.C, 4] : 3 }); teeth(g, [[8, 4, 4], [19, 6, 5], [28, 8, 4]], -1, 10.5, 5); });
  const [bx, by] = turn(hx, hy, B, 25, 5), low = y => Math.min(60, y), lag = open ? 3 : hit ? -5 : up ? 2 : w * 1.5; g.sheet([[bx - 4, by - 1], [bx + 3, by - 1], [bx + 2 + lag * .4, low(by + 4)], [bx - 2 + lag, low(by + 9)], [bx - 3 + lag * .4, low(by + 4)]], 9.8, k.C, { t: 3 });
  g.at(hx, hy, A, g => { g.sheet([[-6, 3], [-7, -4], [-3, -10], [6, -10], [12, -8], [20, -7], [24, -9], [29, -7], [32, -2], [31, 1], [22, -1], [12, 1], [2, 3]], 12, k.G, { t: (x, y) => y > -.4 ? [k.L, 2] : x > 21 ? [k.G, 4] : skin(k, 3, 0, 3)(x, y) }); teeth(g, [[14, 8, 5], [22, 4, 4], [30, 7, 4]], 1, 12.4, 5); g.sheet([[27, -5], [31, -3], [30, -2], [27, -3]], 12.6, Z.ink, { t: 0, e: 0 });
    // when it is spent even the horns wilt
    for (const d of [1, 0]) g.at(-2 + d * 7, -9 + d, open ? -.6 + w * .15 : 0, g => g.sheet([[-4, 1], [3, -1], [2, -6], [-1, -10], [-6, -12], [-8, -10], [-4, -8], [-3, -4]], 11 - d, Z.cream, { t: d ? 2 : 3 })); });
  eye(g, ...turn(hx, hy, A, 1, -9), A, 13, k, P.lid, P.look); };
}
// the wings: an emperor moth's, and a seahorse behind them. Shut, the two wings are one big calm face with its mouth open. Open, the face splits down the nose
{
FIT.veil = { tuck: 0, wide: 1, tall: 1 };
// a pose of one half, x outward from the middle, y from the heart. F: the front wing (root, brow, ear, tip, cheek, jaw, nose), H: the hind wing, E: where its eye spot lies and how big
const V = {
  shut: { F: [[0, -11], [6, -13], [11, -21], [15, -21], [18, -5], [13, 7], [0, 7]], H: [[0, 4], [12, 4], [16, 9], [13, 17], [6, 22], [0, 23]], E: [8.5, -4, 5.6] },
  open: { F: [[1, -17], [8, -15], [16, -9], [23.9, -1], [17, 6], [10, 12], [1, 8]], H: [[1, 5], [10, 7], [13, 11], [10, 17], [5, 23], [2, 15]], E: [12.5, -2, 4.8] },
  lift: { F: [[1, -11], [6, -20], [13, -25], [22, -24], [21, -9], [14, 6], [1, 8]], H: [[1, 5], [12, 4], [20, 5], [19, 13], [11, 19], [2, 14]], E: [14, -6, 4.8] },
  down: { F: [[1, -13], [9, -14], [18, -6], [23, 9], [16, 11], [10, 13], [1, 8]], H: [[1, 5], [9, 7], [12, 12], [10, 19], [6, 24], [2, 15]], E: [13, -1, 4.8] },
  cross: { F: [[0, -5], [6, -15], [11, -25], [22, -27], [22, -15], [13, 0], [2, 4]], H: [[1, 0], [11, 1], [20, 12], [22, 25], [12, 22], [2, 9]], E: [15.5, -19, 4.4] },
  snap: { F: [[0, -5], [9, -17], [17, -26], [27, -28], [26, -19], [14, -2], [2, 3]], H: [[1, -1], [13, 3], [23, 16], [27, 27], [16, 23], [2, 7]], E: [20, -21, 4.4] },
  wetA: { F: [[1, -9], [7, -12], [13, -8], [17, 2], [18, 15], [14, 11], [11, 17], [6, 12], [2, 8]], H: [[2, 6], [12, 11], [19, 12], [21, 20], [13, 16], [3, 18]], E: [10.5, 0, 4.6] },
  wetB: { F: [[-4, -6], [4, -5], [12, 0], [19, 7], [23, 18], [17, 15], [12, 19], [6, 15], [-3, 12]], H: [[-3, 8], [8, 11], [15, 13], [18, 20], [9, 18], [-3, 19]], E: [14.5, 8.5, 4.6] } };
const mid = (a, b, u) => ["F", "H"].reduce((o, n) => (o[n] = a[n].map((p, i) => [mx(p[0], b[n][i][0], u), mx(p[1], b[n][i][1], u)]), o), { E: a.E.map((v, i) => mx(v, b.E[i], u)) });
// how far a point is from a cut edge, and how far along it
const edge = (P, x, y) => { let m = 1e9, s = 0, run = 0; for (let i = 0; i + 1 < P.length; i++) { const [a, b] = P[i], [c, d] = P[i + 1], l = Math.hypot(c - a, d - b) || 1, u = Math.max(0, Math.min(l, ((x - a) * (c - a) + (y - b) * (d - b)) / l)), q = Math.hypot(x - a - (c - a) * u / l, y - b - (d - b) * u / l); if (q < m) { m = q; s = run + u; } run += l; } return [m, s]; };
// the eye spot: rings in rings. run: the rings travel outward. lid: how far it is shut. look: where the pupil sits
const spot = (g, [x, y, r], z, k, { run, lid = 0, look = [0, 0], wide = 1 }) => { const on = run !== undefined, cut = y - r + lid * 2 * r; g.sheet(rg(x, y, r + 1.3, 14), z, Z.ink, { t: 1, e: 0 });
  g.sheet(rg(x, y, r, 14), z + .1, Z.cream, { e: 0, t: (a, b) => { const d = Math.hypot(a - x, b - y); return lid && b < cut ? (lid > .8 && b > cut - 2 ? [Z.ink, 1] : [k.C, 2]) : on ? md(d / 4 - run * 2, 1) < .5 ? [Z.cream, 5] : [k.C, 3] : d > r - 1.7 ? [k.C, 4] : [Z.cream, 4]; } });
  if (lid < .75) g.sheet(rg(x + look[0], y + look[1] + lid * 1.6, 2.1 * wide, 8), z + .2, Z.ink, { t: 0, e: 0 }); };
const half = (g, d, p, k, o) => g.at(32, o.y, 0, g => { const { F, H, E } = p, z = o.z, hi = d < 0 ? 4 : 3, [ex, ey] = E.map(Math.round), root = [H[0][0], H[0][1] - 2], tip = F[3];
  g.sheet(H, z, k.L, { t: (x, y) => { const [m, s] = edge(H.slice(1), x, y); if (m < 3) return Math.floor(s / 3) & 1 ? [k.C, hi] : [k.L, 1]; for (const i of [2, 3, 4]) if (edge([root, H[i]], x, y)[0] < 1) return [k.L, 5]; return hi - 1; } });
  const sk = skin(k, ex, ey, (x, y) => d < 0 && (x - F[0][0]) * (tip[1] - F[0][1]) - (y - F[0][1]) * (tip[0] - F[0][0]) > 0 ? 4 : 3), rim = F.slice(3, -1);
  g.sheet(F, z + .8, k.G, { t: (x, y) => { const [m, s] = edge(rim, x, y); return m < 2.6 ? Math.floor(s / 3) & 1 ? [Z.cream, 4] : [k.L, 2] : sk(x, y); } });
  // shut: half a nose, half a mouth, two teeth. The rest of the face is only the wing
  if (o.face) { g.sheet([[0, 6], [11, 5], [12, 8], [8, 13], [0, 15]], z + 1, Z.ink, { t: 0, e: 0 }); g.sheet([[0, 11], [5, 11], [4, 14], [0, 15]], z + 1.1, k.C, { t: 3, e: 0 }); g.sheet([[0, 1], [4, 2], [3, 5], [0, 6]], z + 1.6, k.C, { t: hi, e: 0 }); for (const [x, h] of [[3.4, 5], [8, 3.5]]) g.sheet([[x - 1.8, 6], [x + 1.8, 6], [x, 6 + h]], z + 1.4, Z.cream, { t: 5, e: 0 }); }
  spot(g, E, z + 1.6, k, { ...o, look: o.look ? [o.look[0] * d, o.look[1]] : [0, 0] }); }, { sx: d });
// the seahorse: hoops down to a hooked tail, a long pipe of a snout, a crown of three. head: where the neck carries it, wind: how far the tail is wound
const horse = (g, x, y, k, o) => { const { sway = 0, wind = 1, nod = 0, lid = .4, long = 1, z = 5.2, head = [0, -14], bow = [5, -1], limp } = o, T = [x - 2, y + 14 * long], K = limp ? [T, [x - 3, y + 17], [x - 8, y + 18.4], [x - 14, y + 18.4], [x - 18, y + 16 - limp]] : [T]; for (let i = 1; i <= 8 && !limp; i++) { const a = Math.PI - i * .68 * wind, r = i > 5 ? 3.4 : 5; K.push([T[0] + 5 + C1(a) * r + sway * i * .25, T[1] + 3 + S1(a) * r]); }
  str(g, K, [4.4, 2.6], z, k.C, { flat: 1, t: 3 }); hoops(g, bd([x + head[0] - 1, y + head[1] + 1], [x + bow[0], y + bow[1]], T, 9), 8, 4.4, z + .1, k.C, k.L, 9);
  g.at(x + head[0], y + head[1] - 1, nod, g => { g.sheet([[-5, 1], [-10, -2], [-6, -4], [-8, -9], [-2, -7], [0, -12], [3, -7], [5, -3]], z + .3, k.L, { t: a => a > 0 ? 3 : 4 }); g.sheet([[-5, -3], [1, -5], [5, -2], [13, 0], [13, 3], [5, 4], [0, 6], [-5, 3]], z + .5, k.C, { t: (a, b) => b > 2 ? 2 : 4 }); g.sheet([[12, -1.5], [15, -2], [15, 5], [12, 4]], z + .6, k.L, { t: 4 });
    g.sheet(rg(1, 0, 3.2, 9), z + .7, Z.cream, { e: 0, t: (a, b) => b < -3.2 + lid * 6.4 ? (lid > .9 && b > .4 && b < 2.4 ? [Z.ink, 1] : [k.C, 2]) : 5 }); if (lid < .9) g.sheet([.6, -.6, 2.4, 2.6], z + .8, Z.ink, { t: 0, e: 0 }); }); };
// asleep: a leaf on the floor, its stalk a tail. Now and then the leaf looks
const leaf = (g, t, k) => { const b = Math.round(S1(t * TA) * 1.4), A = [13, 58], B = [53, 39 - b], top = bd(A, [17, 24 - b], B, 9), low = bd(B, [48, 65], A, 9), rib = bd(A, [31, 49 - b], B, 9), at = x => rib[Math.max(0, Math.min(9, Math.round((x - 13) / 40 * 9)))][1], X = 27, Y = 43 - b;
  g.sheet([...top, ...low], 4, k.G, { t: skin(k, 32, 46, (x, y) => y < at(x) ? 4 : 2) }); str(g, rib, [3, 2], 4.4, k.L, { flat: 1, t: 5, e: 0 }); for (const x of [23, 31, 39]) str(g, [[x, at(x)], [x + 4, at(x) + 6]], 2, 4.3, k.L, { flat: 1, t: 4, e: 0 });
  g.sheet([[X - 7, Y + 2], [X - 3, Y - 3], [X + 3, Y - 4], [X + 8, Y - 1], [X + 4, Y + 3], [X - 2, Y + 4]], 4.6, k.C, { t: 2, e: 0 }); if (t > .7) { g.sheet([[X - 5, Y + 1], [X, Y - 2], [X + 6, Y - 1], [X + 1, Y + 3]], 4.7, Z.cream, { t: 4, e: 0 }); g.sheet([X - 1, Y - 2, 3, 5], 4.8, Z.ink, { t: 0, e: 0 }); } else str(g, bd([X - 6, Y + 1], [X + 1, Y + 4], [X + 7, Y - 1], 6), 2.2, 4.7, Z.ink, { flat: 1, t: 1, e: 0 });
  str(g, [...bd([16, 57], [6, 61], [8, 50], 6), [10, 47.5], [13, 48.5]], [3.4, 2.4], 3, k.C, { flat: 1, t: 4 }); };
NAHUI.veil = function (g, t, q, k) { const { w, v, up, hit, zz, go, open, j } = st3(t, q); if (zz) return leaf(g, t, k); const f = Math.round(t * STATES[q]); let p, r, o = { z: 4 }, h = {}, y = 30, a = 0, s = 1;
  if (up) { p = mid(V.cross, V.snap, .06 + .1 * j); y = 31; o = { z: 4, run: t, wide: .9 }; s = .8; h = { long: .3, wind: 1.2, lid: 0, head: [0, -7], bow: [4, -2], sway: j * .5 }; }
  else if (hit) { p = [V.snap, mid(V.snap, V.cross, .4), mid(V.snap, V.open, .6), V.down, V.open][f]; o = { z: 4, wide: f < 2 ? 1.5 : 1 }; h = f < 2 ? { long: .7, wind: .15, lid: 0, nod: -.3, head: [0, -10] } : { lid: .2, nod: .1, sway: [0, 0, 2, -1, 0][f] }; }
  else if (open) { y = 40; p = mid(V.wetA, V.wetB, .1 + .1 * w); r = mid(V.wetB, V.wetA, .1 - .1 * w); o = { z: 4, lid: .4, look: [v * 1.6, w * .8] }; h = { long: .9, limp: 1.5 + w * 1.5, nod: 1.15 + .15 * w, lid: .6, head: [9, -11 + Math.round(v)], bow: [-9, -32] }; }
  else if (go) { const u = .5 + .5 * v; p = u > .5 ? mid(V.open, V.lift, u * 2 - 1) : mid(V.down, V.open, u * 2); y = 30 - Math.round(w * 2); a = .14; o = { z: 4, look: [1, 0] }; h = { sway: -2 + v * .8, nod: -.12 }; }
  else { const c = [0, .05, .1, .1, .05, 0, .72, 1, 1, 1, 1, .4][f], shut = c === 1; p = mid(V.open, V.shut, c); y = 29 + Math.round(v * 1.4); o = { z: c > .5 ? 7 : 4, face: shut, lid: f === 9 ? .85 : 0 }; h = { sway: w, nod: -v * .08, lid: f === 3 ? 1 : .4, head: [0, c > .5 ? -8 : -14] }; }
  o.y = y; g.at(32, y, a, g => { g.at(-32, -y, 0, g => { half(g, -1, p, k, o); half(g, 1, r || p, k, o); }); g.at(0, 0, 0, g => horse(g, 0, 0, k, h), { sx: s, sy: s }); }); };
}
return { kinds: Object.keys(NAHUI), states: STATES, frame: nahui, skin: skinOf, card: stand4 };
})();
