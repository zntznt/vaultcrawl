"use strict";
// How a thing is drawn. A piece is built out of shapes that know how far forward they stand and which way they face; the light is worked
// out from that at the end, the same for everything: it comes from the upper left, what stands forward throws a shadow on what is behind
// it, edges that face the light catch it, and a line is the darkest tone of whatever it goes round. No speckle: a tone is chosen, not shaken.
const DYES = {   // seven tones each, cold and purple in the dark, warm toward the light
  oak: R("#1c0f1d", "#3b1a25", "#5e2c28", "#87452d", "#b06b38", "#d79c55", "#f3cf8c"), dark: R("#120b18", "#24121f", "#3b1d27", "#56302c", "#744735", "#986545", "#bf8c5f"),
  paper: R("#3a2b41", "#66505a", "#937a70", "#c0a488", "#e2cba3", "#f6e8c6", "#fffbea"), brass: R("#331820", "#64331f", "#985a22", "#cc8a2b", "#f0b940", "#ffe07c", "#fff8d0"),
  red: R("#240a1c", "#4a1226", "#78202c", "#a83a35", "#d06043", "#ec9462", "#ffcf9a"), blue: R("#0d1030", "#182150", "#263c74", "#3a6296", "#5b90b4", "#90c0cc", "#d4eee0"),
  green: R("#08182a", "#0f3038", "#1a4c42", "#2f7050", "#5a985a", "#96be6c", "#dbe79a"), plum: R("#170c2a", "#2c1646", "#472862", "#6b4280", "#96669a", "#c496b0", "#ecccc8"),
  slate: R("#0d1022", "#1a2038", "#2c3752", "#48586e", "#708490", "#a2b2b0", "#dbe2d0"), stone: R("#17152a", "#2b2840", "#474258", "#6a6470", "#938c88", "#beb6a4", "#e8e2c8"),
  bone: R("#2c1f38", "#574454", "#867068", "#b49c80", "#d8c49c", "#f1e4c0", "#fffaec"), wax: R("#4a2a3a", "#84544a", "#bb8c64", "#e2bf8c", "#f6e2b4", "#fff4d8", "#ffffff"),
};
class Form extends Pic {
  constructor(w, h) { super(w, h); const n = w * h; this.d = new Float32Array(n).fill(-99); this.t = new Float32Array(n); this.m = new Array(n); this.lit = new Float32Array(n); this.part = new Int16Array(n); this.now = 0; }
  // one pixel of a shape: how far forward, of what, how light (0 to 1)
  at(x, y, z, m, t, lit = 0) { x = Math.floor(x); y = Math.floor(y); if (x < 0 || y < 0 || x >= this.w || y >= this.h) return; const i = y * this.w + x; if (z < this.d[i]) return; this.d[i] = z; this.t[i] = t; this.m[i] = m; this.lit[i] = lit; this.on[i] = 1; this.part[i] = this.now; }
  next() { this.now++; return this; }
  // a flat piece facing you. grain: long streaks, as wood has. f: (x, y) => a change in tone
  slab(x, y, w, h, z, m, t = .5, o = {}) { this.next(); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) this.at(x + i, y + j, z, m, t + (o.grain ? (hash((x + i + (hash(y + j, o.grain) * 9 | 0)) >> 3, y + j, o.grain) > .72 ? -.09 : 0) : 0) + (o.up ? (hash(x + i, (y + j + (hash(x + i, o.up) * 9 | 0)) >> 3, o.up) > .74 ? -.09 : 0) : 0) + (o.f ? o.f(i, j) : 0), o.lit || 0); return this; }
  // a box: its top, d deep, seen from above, and its front
  box(x, y, w, d, h, z, m, t = .5, o = {}) { this.slab(x, y, w, d, z, m, t + .24, o); this.now--; return this.slab(x, y + d, w, h, z + .4, m, t, o); }
  // something turned on a lathe. w(t): how wide it is on its way down
  turned(cx, y0, y1, w, z, m, o = {}) { this.next(); for (let y = y0; y < y1; y++) { const q = Math.round(typeof w === "function" ? w((y - y0) / Math.max(1, y1 - y0 - 1)) : w), a = Math.round(cx - q / 2); for (let i = 0; i < q; i++) { const u = q < 2 ? 0 : i / (q - 1) * 2 - 1; this.at(a + i, y, z + Math.sqrt(Math.max(0, 1 - u * u)) * q * .3, m, (o.t ?? .5) + (u < -.75 ? .02 : u < -.2 ? .26 : u < .35 ? .06 : u < .75 ? -.14 : -.24), o.lit || 0); } } return this; }
  orb(cx, cy, rx, ry, z, m, o = {}) { this.next(); for (let y = Math.floor(cy - ry); y <= cy + ry; y++) for (let x = Math.floor(cx - rx); x <= cx + rx; x++) { const u = (x + .5 - cx) / rx, v = (y + .5 - cy) / ry, r = u * u + v * v; if (r >= 1) continue; const n = Math.sqrt(1 - r), l = -.5 * u - .62 * v + .6 * n; this.at(x, y, z + n * Math.min(rx, ry) * (o.flat ?? 1), m, (o.t ?? .18) + l * .72 + (o.f ? o.f(u, v) : 0), o.lit || 0); } return this; }
  sheet(P, z, m, t, o = {}) { this.next(); const Y = P.map(q => q[1]); for (let y = Math.floor(Math.min(...Y)); y <= Math.max(...Y); y++) { const X = []; for (let i = 0; i < P.length; i++) { const [ax, ay] = P[i], [bx, by] = P[(i + 1) % P.length], q = y + .5; if (ay <= q !== by <= q) X.push(ax + (q - ay) / (by - ay) * (bx - ax)); } X.sort((a, b) => a - b); for (let i = 0; i + 1 < X.length; i += 2) for (let x = Math.round(X[i]); x < Math.round(X[i + 1]); x++) this.at(x, y, z, m, t + (o.f ? o.f(x, y) : 0), o.lit || 0); } return this; }
  rod(x0, y0, x1, y1, w0, w1, z, m, t = .5) { this.next(); const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) * 2) || 1, across = Math.abs(x1 - x0) > Math.abs(y1 - y0); for (let i = 0; i <= n; i++) { const q = i / n, w = Math.max(1, Math.round(lerp(w0, w1, q))); for (let k = 0; k < w; k++) { const u = w < 2 ? 0 : k / (w - 1) - .5; across ? this.at(lerp(x0, x1, q), lerp(y0, y1, q) - w / 2 + k + .5, z + 1 - Math.abs(u), m, t - u * .5) : this.at(lerp(x0, x1, q) - w / 2 + k + .5, lerp(y0, y1, q), z + 1 - Math.abs(u), m, t - u * .5); } } return this; }
  dab(x, y, m, t, lit = 0) { const i = Math.floor(y) * this.w + Math.floor(x); if (x >= 0 && y >= 0 && x < this.w && y < this.h && this.on[i]) { this.m[i] = m; this.t[i] = t; this.lit[i] = lit; } return this; }
  shade(x, y, w, h, by) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const k = (y + j) * this.w + x + i; if (x + i >= 0 && x + i < this.w && y + j >= 0 && y + j < this.h && this.on[k]) this.t[k] += by; } return this; }
  fire(x, y, s = 1) { const F = [[1, 0, 0], [3, 1, 0], [3, 1, 1], [3, 2, 1], [1, 1, 1], [1, 0, 0]], C = [[255, 112, 40], [255, 186, 72], [255, 248, 210]]; this.next(); F.slice(0, 3 + s * 1.5 | 0).forEach(([w, k, c], j) => { for (let i = 0; i < w; i++) { const X = x - (w >> 1) + i, q = i === w >> 1 ? k : 0, I = (y - j) * this.w + X; this.at(X, y - j, 60, [C[q]], 0, 1.5); } }); return this; }
  taper(x, y, h, z, w = 3) { this.turned(x + w / 2, y - h, y, w, z, DYES.wax, { t: .62 }); this.dab(x, y - h + 1, DYES.wax, .95).dab(x + w - 1, y - h, DYES.wax, .3); return this.fire(x + (w >> 1), y - h - 1); }
  // the light. Then the lines
  done() { const { w, h, d, t, m, on, part } = this, T1 = Float32Array.from(t), I = (x, y) => x < 0 || y < 0 || x >= w || y >= h ? -1 : y * w + x;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; if (!on[i] || this.lit[i] > .9) continue; let s = 0; for (let k = 1; k < 5; k++) { const j = I(x - k, y - k), b = I(x, y - k); if (j >= 0 && on[j] && d[j] - d[i] > k * .7) s = Math.max(s, .24 - k * .03); if (b >= 0 && on[b] && d[b] - d[i] > k * .8) s = Math.max(s, .2 - k * .03); } T1[i] -= s;
      const l = I(x - 1, y), u = I(x, y - 1), r = I(x + 1, y), b = I(x, y + 1), low = j => j < 0 ? 0 : on[j] ? d[i] - d[j] : 9; if (!s) { if (low(u) > 1.2 || low(l) > 1.2 && low(l) < 9) T1[i] += .15; if (low(r) > 1.5 || low(b) > 1.5) T1[i] -= .13; } else if (part[i] !== part[u] && low(u) < -1.5) T1[i] -= .1; }
    for (let i = 0; i < w * h; i++) if (on[i]) { const r = m[i], c = r.length === 1 ? r[0] : r[clamp(Math.round(clamp(T1[i], 0, 1) * 6), 0, 6)]; this.c.set(c, i * 3); this.k[i] = this.lit[i]; }
    const line = []; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; if (on[i]) continue; const near = [[0, 1], [1, 0], [-1, 0], [0, -1]].map(([a, b]) => I(x + a, y + b)).find(j => j >= 0 && on[j]); if (near === undefined || this.lit[near] > .9) continue; const r = m[near], q = r.length === 1 ? r[0] : r[0]; line.push([i, q]); } for (const [i, c] of line) { this.c.set(c.map(v => v * .7), i * 3); this.on[i] = 1; this.k[i] = 0; }
    return this; }
}
