"use strict";
// Everything you see is drawn here, in code: the ground, the bookcase walls, the sprites.
const T = 16, WALL_H = 27, PAD = 48;            // tile, wall height, room above the map (px)

// ---------------------------------------------------------------- numbers and colour
const hash = (x, y = 0, s = 0) => {
  let h = Math.imul(x | 0, 374761393) ^ Math.imul(y | 0, 668265263) ^ Math.imul(s | 0, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1103515245); h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
};
const rngFrom = s => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const lerp = (a, b, t) => a + (b - a) * t, clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v;
const smooth = (a, b, v) => { v = clamp((v - a) / (b - a)); return v * v * (3 - 2 * v); };
const vnoise = (x, y, s = 0) => { const i = Math.floor(x), j = Math.floor(y), u = smooth(0, 1, x - i), v = smooth(0, 1, y - j);
  return lerp(lerp(hash(i, j, s), hash(i + 1, j, s), u), lerp(hash(i, j + 1, s), hash(i + 1, j + 1, s), u), v); };
const fbm = (x, y, s = 0) => vnoise(x, y, s) * .53 + vnoise(x * 2.1, y * 2.1, s + 1) * .29 + vnoise(x * 4.3, y * 4.3, s + 2) * .18;
// the same noise a whole row at a time: the lattice is blended once per row, not once per pixel
const fbmRows = (W, sc, s) => { const out = new Float64Array(W), O = [[1, .53], [2.1, .29], [4.3, .18]].map(([f, w], n) => { const i = new Int32Array(W), u = new Float64Array(W); for (let x = 0; x < W; x++) { const q = x / sc * f; i[x] = q; u[x] = smooth(0, 1, q - i[x]); } return { f, w, s: s + n, i, u, l: new Float64Array(i[W - 1] + 2) }; });
  return y => { out.fill(0); for (const { f, w, s, i, u, l } of O) { const q = y / sc * f, j = Math.floor(q), v = smooth(0, 1, q - j); for (let k = 0; k < l.length; k++) l[k] = lerp(hash(k, j, s), hash(k, j + 1, s), v); for (let x = 0; x < W; x++) { const a = l[i[x]]; out[x] += (a + (l[i[x] + 1] - a) * u[x]) * w; } } return out; }; };
const rgb = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const R = (...h) => h.map(rgb);
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map(v => (v + .5) / 16);
// pick from a ramp, dithering between neighbours so gradients stay pixel art
const ramp = (r, v, x, y) => { v = clamp(v, 0, .9999) * (r.length - 1); const i = Math.floor(v);
  return r[v - i > BAYER[(x & 3) + (y & 3) * 4] * .3 + .35 ? i + 1 : i]; };

const PAL = {
  moss: R("#0e1a20", "#12272a", "#183834", "#235042", "#36694a", "#5a8a52"),
  stone: R("#1b222e", "#2c3542", "#454e58", "#68695f", "#928a72", "#bfb08a"),
  wood: R("#1a1016", "#2c1a1c", "#442821", "#643c29", "#8a5a36", "#b58148"),
  vellum: R("#2b2430", "#51424a", "#84705f", "#b59e79", "#dcc99c", "#f6ebc8"),
  brass: R("#3a2216", "#6b421d", "#a56c25", "#dca03a", "#ffd978"),
  marble: R("#1d2029", "#30343f", "#464b56", "#626770", "#83868a", "#b4b3aa"),
  iron: R("#10141f", "#1c2433", "#2f3a4c", "#4d5b6c", "#7f8f9a"),
  bone: R("#3b3140", "#6e5d64", "#a8947f", "#dccba2", "#fff5d6"),
  rust: R("#210f18", "#431820", "#74272a", "#a94432", "#de7543"),
};
const BOOKS = R("#6d2531", "#8a3a34", "#2d4a5a", "#24594f", "#8c6a35", "#b39a68", "#3c3157", "#54606a", "#a8552f", "#d3c08e", "#1e3346");

// ---------------------------------------------------------------- the classic 5x7 face
const FONT = ("0000000000 00005F0000 0007000700 147F147F14 242A7F2A12 2313086462 3649562050 0008070300 001C224100 0041221C00 2A1C7F1C2A 08083E0808 0080703000 0808080808 0000606000 2010080402 " +
  "3E5149453E 00427F4000 7249494946 2141494D33 1814127F10 2745454539 3C4A494931 4121110907 3649494936 464949291E 0000140000 0040340000 0008142241 1414141414 0041221408 0201590906 3E415D594E " +
  "7C1211127C 7F49494936 3E41414122 7F4141413E 7F49494941 7F09090901 3E41415173 7F0808087F 00417F4100 2040413F01 7F08142241 7F40404040 7F021C027F 7F0408107F 3E4141413E 7F09090906 3E4151215E 7F09192946 2649494932 03017F0103 3F4040403F 1F2040201F 3F4038403F 6314081463 0304780403 6159494D43 " +
  "007F414141 0204081020 004141417F 0402010204 4040404040 0003070800 2054547840 7F28444438 3844444428 384444287F 3854545418 00087E0902 18A4A49C78 7F08040478 00447D4000 2040403D00 7F10284400 00417F4000 7C04780478 7C08040478 3844444438 FC18242418 18242418FC 7C08040408 4854545424 04043F4424 3C4040207C 1C2040201C 3C4030403C 4428102844 4C9090907C 4464544C44").split(" ")
  .map(s => s.match(/../g).map(h => parseInt(h, 16)));
const glyphOf = ch => FONT[ch.charCodeAt(0) - 32] || FONT[0];

// ---------------------------------------------------------------- a small G-buffer painter
// albedo.a is a material: 255 plain, 128 acid, 64 mirror. emit.a is ink that can be read.
class Layer {
  constructor(w, h) { this.w = w; this.h = h; this.a = new Uint8Array(w * h * 4); this.n = new Uint8Array(w * h * 4); this.e = new Uint8Array(w * h * 4); }
  put(x, y, c, h = 0, nx = 0, ny = 0, m = 255) {
    x |= 0; y |= 0; if (x < 0 || y < 0 || x >= this.w || y >= this.h) return;
    const i = (y * this.w + x) * 4;
    this.a[i] = c[0]; this.a[i + 1] = c[1]; this.a[i + 2] = c[2]; this.a[i + 3] = m;
    this.n[i] = nx * 127 + 128; this.n[i + 1] = ny * 127 + 128; this.n[i + 2] = h * 2; this.n[i + 3] = 255;
    this.e[i] = this.e[i + 1] = this.e[i + 2] = this.e[i + 3] = 0;
  }
  glow(x, y, c, k = 1) { const i = ((y | 0) * this.w + (x | 0)) * 4; this.e[i] = c[0] * k; this.e[i + 1] = c[1] * k; this.e[i + 2] = c[2] * k; }
  ink(x, y, v) { const i = ((y | 0) * this.w + (x | 0)) * 4; if (i >= 0 && i < this.e.length) this.e[i + 3] = v; }
  copy() { const l = new Layer(this.w, this.h); l.a.set(this.a); l.n.set(this.n); l.e.set(this.e); return l; }
}

// ---------------------------------------------------------------- the ground
function paintGround(L, M) {
  const W = M.W * T, H = M.H * T, bump = new Float32Array(W * H);
  // Where a plain repeats, the ground of the far side runs on past the seam and gives way to this side's in ragged patches.
  const LAP = LX ? 7 * T : 0, N = fbmRows(W + LAP, 46, 5), F = fbmRows(W + LAP, 9, 9), nu = Math.round(LX / 22) || 1, nv = Math.round(LY / 22) || 1;
  const patch = (x, y, s) => { const u = x / LX * nu, v = y / LY * nv, i = Math.floor(u), j = Math.floor(v), p = (a, b) => hash(a % nu, b % nv, s), t = smooth(0, 1, u - i); return lerp(lerp(p(i, j), p(i + 1, j), t), lerp(p(i, j + 1), p(i + 1, j + 1), t), smooth(0, 1, v - j)); };
  const over = (d, x, y, s) => d < LAP && patch(x, y, s) < (1 - d / LAP) * 1.6 - .3;
  for (let ly = 0; ly < H; ly++) { const y0 = round1(ly, 2 * T, LY), rows = [[N(y0).slice(), F(y0).slice()]]; if (y0 - 2 * T < LAP) rows.push([N(y0 + LY).slice(), F(y0 + LY).slice()]); for (let lx = 0; lx < W; lx++) {
    const x0 = round1(lx, 2 * T, LX), up = LAP && over(y0 - 2 * T, x0, y0, 81) ? 1 : 0, x = LAP && over(x0 - 2 * T, x0, y0, 82) ? x0 + LX : x0, y = up ? y0 + LY : y0, [nr, fr] = rows[up];
    const k = y0 * W + x0, sx = x0 / T | 0, sy = y0 / T | 0, room = M.room[sy * M.W + sx];
    if (M.deep[sy * M.W + sx]) continue;                // solid rock, never seen
    const road = M.roadD[k];
    const n = nr[x], f = fr[x];
    let c, b;
    const land = M.land[clamp((y0 + (f - .5) * 30 + (n - .5) * 60) / T | 0, 0, M.H - 1) * M.W + clamp((x0 + (f - .5) * 30 + (n - .5) * 60) / T | 0, 0, M.W - 1)], soil = SOIL[land] || SOIL.archive;   // borders are ragged
    let g = 0; [c, b, g] = soil(x, y, n, f);
    if (road < 13 + (f - .5) * 13) { const q = (ROADS[land] || ROADS.archive)(x, y, 1 - road / 20, f); if (q) [c, b] = q, g = 0; else { c = c.map(v => v * .55); b = .4; } }
    if (room > 0 && M.floors[room - 1] !== "land") {
      const style = M.floors[room - 1];
      const cx = x, cy = y;
      if (style === "wood") {
        const row = cy / 8 | 0, off = hash(row, 7) * 40 | 0, pl = (cx + off) / 40 | 0, t = hash(pl, row, 31);
        const joint = cy % 8 === 0 || (cx + off) % 40 === 0;
        c = joint ? PAL.wood[0] : ramp(PAL.wood, .26 + t * .2 + (vnoise(cx / 14, cy / 1.6, 33) - .5) * .3, x, y); b = joint ? 0 : 2;
      } else if (style === "parchment") {
        const px = (cx / 24 | 0), py = (cy / 16 | 0), joint = cx % 24 === 0 || cy % 16 === 0, t = hash(px, py, 41);
        c = joint ? PAL.vellum[0] : ramp(PAL.vellum, .16 + t * .1 + (f - .5) * .26, x, y); b = joint ? .4 : 1.8 + t * .4;
      } else if (style === "marble") {
        const d = ((cx / 12 | 0) + (cy / 12 | 0)) & 1, vein = Math.abs(fbm(cx / 22, cy / 22, 51) - .5);
        const joint = cx % 12 === 0 || cy % 12 === 0;
        c = joint ? PAL.marble[0] : ramp(PAL.marble, .2 + d * .16 + (vein < .018 ? .26 : 0) + (f - .5) * .12, x, y); b = joint ? .8 : 2;
      } else if (style === "iron") {
        const mx = cx % 20, my = cy % 20, rivet = (mx === 3 || mx === 17) && (my === 3 || my === 17), joint = !mx || !my;
        c = joint ? PAL.iron[0] : rivet ? PAL.brass[2] : ramp(PAL.iron, .28 + (f - .5) * .5 + hash(cx / 20 | 0, cy / 20 | 0, 61) * .16, x, y); b = joint ? 0 : rivet ? 3 : 1.7;
      } else {                                      // bone: packed earth and pale tiles
        const t = hash(cx / 10 | 0, cy / 10 | 0, 71), joint = cx % 10 === 0 || cy % 10 === 0;
        c = joint ? PAL.bone[0] : ramp(PAL.bone, .06 + t * .2 + (f - .5) * .24, x, y); b = joint ? .5 : 1.6 + t;
      }
      const creep = M.wallD[k] + (n - .5) * 26 + (f - .5) * 10;  // the land comes in from the edges
      g = 0; if (creep < 3) [c, b, g] = soil(x, y, n, f);
    }
    // contact shadow where things meet the ground
    const ao = M.wallD[k]; if (ao < 7) { const q = lerp(.42, 1, ao / 7); c = [c[0] * q, c[1] * q, c[2] * q]; }
    bump[ly * W + lx] = b; const o = ((ly + PAD) * W + lx) * 4; L.a[o] = c[0]; L.a[o + 1] = c[1]; L.a[o + 2] = c[2]; if (g) L.glow(lx, ly + PAD, c, g);
  } }
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const k = y * W + x, dx = (bump[k + 1] ?? 0) - (bump[k - 1] ?? 0), dy = (bump[k + W] ?? 0) - (bump[k - W] ?? 0);
    const o = ((y + PAD) * W + x) * 4; L.a[o + 3] = 255; L.n[o] = clamp(-dx * .16, -.7, .7) * 127 + 128; L.n[o + 1] = clamp(-dy * .16, -.7, .7) * 127 + 128; L.n[o + 3] = 255;
  }
}

// ---------------------------------------------------------------- the notes, written on the floor
function writeFloor(L, M, S) {
  const free = (sx, sy, r) => M.room[sy * M.W + sx] === r && !M.solid[sy * M.W + sx];
  S.places.forEach((p, i) => {
    if (!p.text) return; const words = p.text.split(/\s+/); let w = 0;
    const ys = p.cells.map(c => c[1] * 2), y0 = Math.min(...ys) * T + 24, y1 = (Math.max(...ys) + 1) * T;
    for (let y = y0; y < y1 - 6 && w < words.length; y += 11) {
      const sy = y / T | 0, sy2 = (y + 8) / T | 0;
      let run = null; const runs = [];
      for (let sx = 0; sx <= M.W; sx++) {
        const ok = sx < M.W && free(sx, sy, i + 1) && free(sx, sy2, i + 1);
        if (ok && !run) run = [sx, sx]; if (ok) run[1] = sx; if (!ok && run) { runs.push(run); run = null; }
      }
      for (const [a, b] of runs) {
        const cols = Math.floor(((b - a + 1) * T - 14) / 6); if (cols < 9) continue;
        let line = "";
        while (w < words.length && (line + words[w]).length <= cols) line += words[w++] + " ";
        line = line.trimEnd(); if (!line) continue;
        const x0 = a * T + Math.round(((b - a + 1) * T - line.length * 6) / 2);
        [...line].forEach((ch, n) => glyphOf(ch).forEach((bits, gx) => { for (let gy = 0; gy < 8; gy++) if (bits >> gy & 1) {
          const X = x0 + n * 6 + gx, Y = y + gy + PAD, k = (Y * L.w + X) * 4;
          L.ink(X, Y, 255); for (let q = 0; q < 3; q++) L.a[k + q] *= .5;   // cut into the stone
        } }));
      }
    }
  });
}

// ---------------------------------------------------------------- walls are bookcases
function paintWalls(L, M) {
  const wall = (x, y) => x >= 0 && y >= 0 && x < M.W && y < M.H && M.wall[y * M.W + x];
  // one continuous shelf of spines per row, so books run across tile seams
  const spine = (shelf, x) => { let i = Math.floor(x / 3.4), a = i * 3.4 + hash(i, shelf, 81) * 1.5, b = (i + 1) * 3.4 + hash(i + 1, shelf, 81) * 1.5;
    if (x < a) { i--; b = a; a = i * 3.4 + hash(i, shelf, 81) * 1.5; } return [i, x - a, b - a]; };
  for (let sy = 0; sy < M.H; sy++) for (let sx = 0; sx < M.W; sx++) {
    if (!wall(sx, sy)) continue;
    if (M.deep[sy * M.W + sx]) { for (let py = 0; py < T; py++) for (let px = 0; px < T; px++) L.put(sx * T + px, sy * T + py - WALL_H + PAD, PAL.wood[0], WALL_H); continue; }
    const base = (sy + 1) * T - 1, south = !wall(sx, sy + 1); const land = M.land[sy * M.W + sx], mason = MASON[land], cap = CAPS[land];
    for (let py = 0; py < T; py++) for (let px = 0; px < T; px++) {   // the cap
      const x = sx * T + px, gy = sy * T + py, n = fbm(x / 13, gy / 13, 91), f = hash(x, gy, 92);
      const eW = px < 2 && !wall(sx - 1, sy), eE = px > 13 && !wall(sx + 1, sy), eN = py < 2 && !wall(sx, sy - 1), eS = py > 13 && south;
      let c = ramp(PAL.wood, .2 + (vnoise(x / 9, gy / 2, 93) - .5) * .3, x, gy), nx = 0, ny = 0;
      if (eW || eE || eN || eS) { c = ramp(PAL.brass, .3 + f * .3, x, gy); nx = eW ? -.5 : eE ? .5 : 0; ny = eS ? .6 : eN ? -.4 : 0; }
      if (cap) { c = ramp(cap, (eW || eE || eN || eS ? .62 : .26) + (n - .5) * .7 + (f - .5) * .16, x, gy); nx = eW ? -.5 : eE ? .5 : 0; ny = eS ? .6 : eN ? -.4 : 0; }
      else if (n > .5) { c = ramp(PAL.moss, .3 + (n - .5) * 2.4 + f * .16, x, gy); nx = (f - .5) * .7; ny = (hash(x, gy, 94) - .5) * .7; }
      L.put(x, gy - WALL_H + PAD, c, WALL_H, nx, ny);
    }
    if (!south) continue;
    for (let px = 0; px < T; px++) {
      const x = sx * T + px, vine = Math.pow(vnoise(x / 5, sy, 95), 3) * 34 * (fbm(x / 40, sy * 3, 96) > .42 ? 1 : .25);
      const endW = px < 2 && !wall(sx - 1, sy), endE = px > 13 && !wall(sx + 1, sy);
      for (let h = 0; h < WALL_H; h++) {
        const down = WALL_H - 1 - h; let c, nx = 0, ny = .92, k = 1;
        if (mason) { const [m, turn, lit] = mason(x, h, sy); L.put(x, base - h + PAD, h < 2 ? m.map(v => v * .6) : m, h, turn, ny); if (lit) L.glow(x, base - h + PAD, m, lit); continue; }
        if (h < 3) c = ramp(PAL.wood, .5 - h * .08, x, h);
        else if (h > WALL_H - 4) { c = ramp(PAL.brass, h === WALL_H - 1 ? .75 : .32, x, h); ny = .6; }
        else if (h === 13 || h === 14) { c = PAL.wood[h === 14 ? 4 : 2]; }
        else {
          const shelf = sy * 2 + (h > 14), low = h > 14 ? 15 : 3, [id, off, wide] = spine(shelf, x), tall = 6 + hash(id, shelf, 82) * 4;
          const q = h - low, gone = hash(id, shelf, 83) > .9;
          if (gone || q > tall) { c = PAL.wood[0]; k = .5; ny = .5; }
          else {
            const bc = BOOKS[hash(id, shelf, 84) * BOOKS.length | 0], side = off < 1 ? 1.25 : off > wide - 1 ? .6 : 1;
            c = bc.map(v => Math.min(255, v * side)); nx = (off / wide - .5) * .9;
            if ((q | 0) === 2 || (q | 0) === (tall - 2 | 0)) if (hash(id, shelf, 85) > .45) c = PAL.brass[side < 1 ? 1 : 3];
          }
        }
        if (endW || endE) { c = ramp(PAL.wood, endW ? .7 : .4, x, h); nx = endW ? -.4 : .4; }
        if (down < vine + 2 && hash(x, h, 97) > .12) { c = ramp(PAL.moss, .42 + hash(x >> 1, h >> 1, 98) * .5, x, h); nx = (hash(x, h, 99) - .5); ny = .7; }
        L.put(x, base - h + PAD, c.map(v => v * k), h, nx, ny);
      }
    }
  }
}

// ---------------------------------------------------------------- sprites, packed in an atlas
const ATLAS = 2048;
function buildAtlas(bloom) {
  const A = new Uint8Array(ATLAS * ATLAS * 4), E = new Uint8Array(ATLAS * ATLAS * 4), S = {}; let cx = 1, cy = 1, rowH = 0;
  const make = (name, w, h, draw) => {
    if (cx + w + 1 > ATLAS) { cx = 1; cy += rowH + 1; rowH = 0; }
    const ox = cx, oy = cy; cx += w + 1; rowH = Math.max(rowH, h); S[name] = { u: ox, v: oy, w, h };
    const g = {
      w, h,
      p(x, y, c, glow = 0) { x |= 0; y |= 0; if (x < 0 || y < 0 || x >= w || y >= h || !c) return; const i = ((oy + y) * ATLAS + ox + x) * 4;
        for (let k = 0; k < 3; k++) { A[i + k] = clamp(c[k], 0, 255); E[i + k] = clamp(c[k] * glow, 0, 255); } A[i + 3] = 255; },
      has(x, y) { return x >= 0 && y >= 0 && x < w && y < h && A[((oy + y) * ATLAS + ox + x) * 4 + 3] > 0; },
      r(x, y, ww, hh, c, glow = 0) { for (let j = 0; j < hh; j++) for (let i = 0; i < ww; i++) g.p(x + i, y + j, c, glow); },
      // stacked rows of varying width, shaded left to right: robes, posts, pots
      body(mx, y, widths, r, lo = .15, hi = .85) { widths.forEach((ww, j) => { for (let i = 0; i < ww; i++) { const t = ww < 2 ? .5 : i / (ww - 1);
        g.p(Math.round(mx - ww / 2) + i, y + j, ramp(r, lerp(hi, lo, t) - Math.abs(t - .3) * .2, i, j)); } }); },
      again(name, dx = 0, dy = 0) { const s = S[name]; for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) { const i = ((s.v + y) * ATLAS + s.u + x) * 4, X = x + dx, Y = y + dy, o = ((oy + Y) * ATLAS + ox + X) * 4; if (A[i + 3] && X >= 0 && Y >= 0 && X < w && Y < h) { A.copyWithin(o, i, i + 4); E.copyWithin(o, i, i + 4); } } },   // a drawing that is already there, to add to
      outline(c) { const add = []; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) if (!g.has(x, y) && (g.has(x - 1, y) || g.has(x + 1, y) || g.has(x, y - 1) || g.has(x, y + 1))) add.push([x, y]); add.forEach(q => g.p(q[0], q[1], c)); },
    };
    draw(g);
  };
  const dark = rgb("#0a0d16"), V = PAL.vellum, Br = PAL.brass, Wd = PAL.wood, St = PAL.stone, Bo = PAL.bone;
  const flame = rgb("#ffcf70"), hot = rgb("#fff3c4");

  const tri = (g, a, b, c, col) => { const [x0, x1, y0, y1] = [Math.min(a[0], b[0], c[0]), Math.max(a[0], b[0], c[0]), Math.min(a[1], b[1], c[1]), Math.max(a[1], b[1], c[1])], e = (p, q, x, y) => (q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]);
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const u = e(a, b, x, y), v = e(b, c, x, y), w = e(c, a, x, y); if ((u >= -.5 && v >= -.5 && w >= -.5) || (u <= .5 && v <= .5 && w <= .5)) g.p(x, y, col); } };

  // the wanderer: hood, long coat, a scarf of vellum
  const coat = R("#1a1220", "#38182a", "#642834", "#97413a", "#cf7348");
  // and what else you can be: the same coat, with something other than your head on top of it
  const HEAD = {
    lantern(g, b) { g.r(7, 1 + b, 7, 1, Br[3]); for (let y = 0; y < 8; y++) for (let x = 0; x < 9; x++) if (!((x === 0 || x === 8) && (y === 0 || y === 7))) g.p(6 + x, 2 + b + y, x % 4 === 0 ? Br[3] : y > 1 && y < 7 ? hot : flame, x % 4 === 0 ? .2 : 1.2); g.r(9, b, 3, 1, Br[4]); },
    hush(g, b) { for (const x of [6, 11]) for (let y = 0; y < 9; y++) { g.r(x, y + b - (x > 6 ? 0 : 1), 3, 1, V[5]); if (y > 1) g.p(x + 1, y + b, rgb("#e89aa8")); } g.body(10, 7 + b, [8, 9, 9, 8], V, .5, 1); g.p(9, 8 + b, dark); g.p(12, 8 + b, dark); },
    eyeless(g, b) { for (let y = 0; y < 11; y++) for (let x = 0; x < 13; x++) { const d = Math.hypot((x - 6) / 6.6, (y - 5) / 5.4), q = Math.hypot(x - 7.5, y - 5); if (d < 1) g.p(4 + x, y + b, q < 1.6 ? dark : q < 3.4 ? rgb("#c23a4a") : V[5], q < 3.4 && q >= 1.6 ? .8 : .25); } },
    echo(g, b) { for (let x = 0; x < 11; x++) { const h = 2 + x * .85; for (let y = 0; y < h; y++) g.p(7 + x, 6 + b - h / 2 + y, ramp(Br, .95 - y / h * .6, x, y), .12); } g.r(17, 2 + b, 1, 9, dark); g.r(7, 6 + b, 3, 5, Br[2]); },
    drift(g, b) {},
  };
  for (const as of ["", ...Object.keys(HEAD)]) for (let f = 0; f < 4; f++) make("you" + as + f, as === "drift" ? 34 : 20, as === "drift" ? 40 : 26, g => { if (as === "drift") { const p = g.p; for (let x = 0; x < 32; x++) { const h = Math.sqrt(1 - ((x - 15.5) / 16) ** 2) * 11, rib = x % 8 === 0; for (let y = 0; y < h - (rib ? 0 : 1.5); y++) p(1 + x, 12 - y, ramp(R("#1c2c50", "#35589a", "#7eb0e8", "#d8f0ff"), .35 + y / 18 - (rib ? .2 : 0), x, y)); } for (let y = 12; y < 32; y++) p(23, y, Br[3]); g.p = (x, y, c, k) => p(x + 7, y + 14, c, k); }
    const st = [0, 1, 0, -1][f], bob = f & 1;
    g.r(7 + Math.max(0, st) * 2 - (st < 0 ? 1 : 0), 22, 2, 3, dark); g.r(11 + (st < 0 ? 1 : 0) - Math.max(0, st), 22, 2, 3 - bob, dark);
    g.body(10, 10 + bob, [6, 8, 9, 10, 10, 10, 11, 11, 12, 12, 13, 13], coat, .12, .78);
    for (let j = 0; j < 9; j++) g.p(10 + (j & 1 ? 0 : 0), 13 + bob + j, coat[1]);
    if (as && as !== "drift") HEAD[as](g, bob); else { g.body(10, 2 + bob, [4, 7, 8, 9, 9, 9, 9, 8, 7], coat, .22, .95); g.r(9, 5 + bob, 5, 4, dark); g.p(10, 6 + bob, hot, 1); g.p(12, 6 + bob, hot, 1); }
    g.r(6, 10 + bob, 8, 2, V[4]); g.r(6, 11 + bob, 8, 1, V[3]); g.r(4 - (f === 1 ? 1 : 0), 11 + bob, 2, 4, V[4]); g.p(3, 15 + bob, V[3]); g.p(4, 15 + bob, V[3]);
    g.r(14, 13 + bob, 2, 2, V[3]); g.p(15, 15 + bob, Br[3]);
    g.r(14, 16 + bob, 4, 5, Br[2]); g.r(15, 17 + bob, 2, 3, hot, 1); g.p(14, 16 + bob, Br[4]); g.p(17, 16 + bob, Br[4]);
    g.outline(dark);
  });
  for (let f = 0; f < 4; f++) make("yousmall" + f, 11, 14, g => { const b = f & 1; g.r(4 + (f === 1 ? 1 : 0), 12, 1, 2, dark); g.r(6 + (f === 3 ? 1 : 0), 12, 1, 2, dark); g.body(5, 6 + b, [4, 5, 6, 6, 7, 7], coat, .12, .78); g.body(5, 1 + b, [3, 5, 5, 5, 4], coat, .22, .95); g.r(5, 3 + b, 3, 2, dark); g.p(5, 3 + b, hot, 1); g.p(7, 3 + b, hot, 1); g.r(8, 8 + b, 2, 2, hot, 1); g.outline(dark); });
  // the same six, lying about
  for (const as of Object.keys(HEAD)) if (as !== "drift") make("way" + as, 20, 14, g => HEAD[as](g, 1));
  make("waydrift", 20, 22, g => { for (let x = 0; x < 18; x++) { const h = Math.sqrt(1 - ((x - 8.5) / 9) ** 2) * 9; for (let y = 0; y < h; y++) g.p(1 + x, 10 - y, ramp(R("#1c2c50", "#35589a", "#7eb0e8", "#d8f0ff"), .35 + y / 14 - (x % 5 === 0 ? .2 : 0), x, y), .3); } for (let y = 10; y < 21; y++) g.p(10, y, Br[3]); g.p(11, 21, Br[3]); });
  make("waysmall", 11, 14, g => { g.body(5, 6, [4, 5, 6, 6, 7, 7], coat, .3, 1); g.body(5, 1, [3, 5, 5, 5, 4], coat, .3, 1); g.r(5, 3, 3, 2, dark); g.p(5, 3, hot, 1); g.p(7, 3, hot, 1); g.outline(dark); });
  // somebody. They have no face and they are looking at you
  make("watcher", 18, 66, g => { const pale = R("#2a2c3a", "#6c7086", "#b4b8c8", "#eceef4"); g.body(9, 18, Array.from({ length: 46 }, (_, y) => 6 + (y > 6 ? Math.min(3, y / 12) : 0) + (y > 40 ? 1 : 0)), R("#050609", "#0c0e16", "#171a26", "#262b3c"), .1, .8); for (let y = 0; y < 14; y++) for (let x = 0; x < 9; x++) if (Math.hypot((x - 4) / 4.4, (y - 6.5) / 7) < 1) g.p(5 + x, 3 + y, ramp(pale, .95 - x / 16 - y / 60, x, y), .12); g.r(8, 16, 3, 3, pale[1]); for (let y = 22; y < 46; y++) { g.p(4, y, dark); g.p(14, y, dark); } g.r(4, 46, 2, 3, pale[2]); g.r(13, 46, 2, 3, pale[2]); });
  // a Keeper: tall, paper robes, a mask with one ink mark, a brass crown of quills
  for (let f = 0; f < 2; f++) make("keeper" + f, 24, 36, g => {
    for (const [x, h] of [[6, 6], [8, 9], [12, 11], [16, 9], [18, 6]]) for (let j = 0; j < h; j++) g.p(12 + (x - 12) * (.55 + j / h * .6), 12 - j - f, j > h - 3 ? V[5] : Br[3]);
    g.body(12, 17, [8, 10, 11, 12, 12, 13, 13, 13, 14, 14, 15, 15, 16, 16, 17, 17, 18, 18], V, .1, .82);
    for (let j = 0; j < 15; j++) { g.p(10 - (j > 9), 20 + j, V[1]); g.p(14 + (j > 9), 20 + j, V[1]); }
    for (let j = 0; j < 5; j++) for (let i = 0; i < 4; i++) if (hash(i, j, 5) > .3) g.p(11 + i - 1, 22 + j * 2, PAL.iron[1]);
    g.body(12, 9 - f, [6, 8, 9, 9, 9, 9, 8, 6, 4], Bo, .5, 1);
    g.r(9, 12 - f, 2, 2, dark); g.r(13, 12 - f, 2, 2, dark); g.r(11, 15 - f, 2, 1, PAL.rust[3]);
    g.r(4, 20, 2, 5, V[2]); g.r(18, 20, 2, 5, V[1]); g.outline(dark);
  });
  make("lamp", 14, 36, g => { g.r(6, 12, 2, 22, Br[1]); for (let j = 12; j < 34; j++) g.p(6, j, Br[j % 7 === 0 ? 4 : 2]); g.r(4, 33, 6, 3, Br[1]); g.r(4, 33, 6, 1, Br[3]);
    g.r(3, 3, 8, 9, Br[1]); g.r(4, 4, 6, 7, flame, 1); g.r(5, 6, 4, 4, hot, 1); g.r(6, 4, 1, 7, Br[2]); g.r(2, 2, 10, 1, Br[4]); g.r(4, 1, 6, 1, Br[3]); g.r(6, 0, 2, 1, Br[4]); g.r(3, 11, 8, 1, Br[3]); g.outline(dark); });
  // a tile somebody is about to hit: a scorched frame with the blow already leaning into it
  // a quarter of a marked tile, drawn in white so it can take any element's colour
  for (let q = 0; q < 4; q++) make("threat" + q, 16, 16, g => { const a = [255, 255, 255], b = [170, 170, 170], n = R("#141414", "#2c2c2c", "#4e4e4e"); for (let v = 0; v < 16; v++) for (let u = 0; u < 16; u++) { const x = u + (q & 1) * 16, y = v + (q >> 1) * 16, e = Math.min(x, y, 31 - x, 31 - y), corner = Math.min(x, 31 - x) < 10 && Math.min(y, 31 - y) < 10, d = Math.hypot(x - 15.5, y - 15.5) / 15.5; if (e < 1) continue;
      if (e < 4 && e > 1 && corner) g.p(u, v, a, 1.1); else if (e === 1) g.p(u, v, b, .9); else if ((x + y) % 7 < 2 && hash(x >> 1, y >> 1, 8) > .18) g.p(u, v, b, .75); else if (hash(x, y, 4) < 1.05 - d * .45) g.p(u, v, ramp(n, .75 - d * .6 + hash(x, y, 5) * .3, x, y), .12); } });
  make("slab", 62, 42, g => { for (let y = 0; y < 42; y++) for (let x = 0; x < 62; x++) { const dx = (x - 30.5) / 30, dy = (y - 20.5) / 20, d = Math.hypot(dx, dy), a = Math.atan2(dy, dx); if (d > 1) continue;
      const ring = Math.abs(d - .78) < .035 || Math.abs(d - .34) < .04, ray = d > .38 && d < .74 && Math.abs((a * 8 / 6.283 + 8) % 1 - .5) < .05; g.p(x, y, ring || ray ? St[0] : ramp(St, .62 - dx * .16 - dy * .2 + (hash(x >> 1, y >> 1, 6) - .5) * .22 - (d > .93 ? .3 : 0), x, y)); } });
  make("brazier", 14, 20, g => { g.r(6, 9, 2, 9, Br[1]); g.r(3, 17, 8, 2, Br[1]); g.r(3, 17, 8, 1, Br[3]); g.r(2, 4, 10, 2, Br[3]); g.r(3, 6, 8, 2, Br[2]); g.r(4, 8, 6, 1, Br[1]); g.r(2, 4, 10, 1, Br[4]); g.outline(dark); });
  make("candles", 18, 14, g => { for (const [x, h] of [[2, 5], [5, 8], [9, 4], [12, 7], [15, 3]]) { g.r(x, 13 - h, 2, h, Bo[3]); g.r(x + 1, 13 - h, 1, h, Bo[2]); g.p(x, 12 - h, flame, 1); g.p(x, 11 - h, hot, 1); } g.r(1, 12, 17, 2, Bo[1]); });
  // Journaling: the page is a mirror that talks back
  make("mirror", 34, 42, g => { for (let y = 0; y < 34; y++) for (let x = 0; x < 34; x++) { const d = Math.hypot((x - 16.5) / 13, (y - 17) / 16.5); if (d < 1) g.p(x, y, d > .84 ? ramp(Br, .95 - (x + y) / 60, x, y) : ramp(R("#101c33", "#1d3a5c", "#3a6f8f", "#8fc6cf", "#e9f7ee"), .15 + (34 - y) / 60 + (Math.abs(x - y * .5 - 6) < 2.4 ? .35 : 0), x, y), d > .84 ? 0 : .42); }
    g.r(6, 34, 22, 3, Wd[3]); g.r(6, 34, 22, 1, Br[4]); g.r(9, 37, 4, 5, Wd[2]); g.r(21, 37, 4, 5, Wd[2]); g.outline(dark); });
  // the way home: worn steps up to a door with daylight behind it
  make("stairup", 50, 56, g => { const M5 = PAL.marble, day = R("#6f8fb0", "#c9dbe0", "#fff6dc");
    for (let y = 0; y < 44; y++) for (let x = 6; x < 44; x++) { const r = Math.hypot(x - 24.5, Math.min(0, y - 19)), q = y < 19 ? r : Math.abs(x - 24.5); if (q > 18.5) continue;
      if (q > 12) { const seg = y < 19 ? Math.floor(Math.atan2(19 - y, x - 24.5) * 3) : 20 + (y / 7 | 0), j = y < 19 ? (Math.atan2(19 - y, x - 24.5) * 3) % 1 < .1 : y % 7 === 0; g.p(x, y, j ? M5[0] : ramp(M5, .95 - x / 80 - y / 120 + hash(seg, x > 24, 3) * .16, x, y)); }
      else g.p(x, y, ramp(day, 1 - q / 26 - y / 110, x, y), .55 + .45 * (1 - y / 44)); }
    for (let i = 0; i < 6; i++) { const y = 26 + i * 5, w = 17 + i * 5.4 | 0, x0 = 25 - w / 2; g.r(x0, y, w, 2, i < 2 ? day[1] : M5[5], i < 3 ? .5 - i * .15 : 0); for (let x = 0; x < w; x++) for (let k = 2; k < 5; k++) g.p(x0 + x, y + k, ramp(M5, .5 - x / w * .3 + (hash(x >> 2, i, 4) - .5) * .2, x, k)); }
    for (let i = 0; i < 26; i++) g.p(4 + hash(i, 1, 8) * 42, hash(i, 2, 8) * 50, g.has(4 + hash(i, 1, 8) * 42, hash(i, 2, 8) * 50) ? PAL.moss[3 + (i & 1)] : null); g.outline(dark); });
  // each verb has a mark: line art, tinted when it is drawn
  const RUNES = { recall: (l, a) => { for (let i = 0; i < 90; i++) { const t = i / 90; l(.5 + Math.cos(t * 15.5) * t * .46, .5 + Math.sin(t * 15.5) * t * .46); } },
    phase: (l, a) => { a(.36, .42, .34, 1.57, 4.71); a(.64, .58, .34, -1.57, 1.57); for (let i = 0; i < 20; i++) { l(.36, .08 + i / 20 * .30); l(.64, .62 + i / 20 * .30); } },
    rally: (l, a) => { for (let k = 0; k < 3; k++) { const q = k * 2.094 - 1.57; for (let i = 0; i < 12; i++) l(.5 + Math.cos(q) * (.16 + i / 12 * .3), .54 + Math.sin(q) * (.16 + i / 12 * .3)); a(.5 + Math.cos(q) * .40, .54 + Math.sin(q) * .40, .09, 0, 6.3); } a(.5, .54, .08, 0, 6.3); },
    ward: (l, a) => { for (let i = 0; i <= 24; i++) { const t = i / 24, w = t < .5 ? .40 : .40 * Math.sqrt(Math.max(0, 1 - ((t - .5) * 2) ** 2)); l(.5 - w, .08 + t * .84); l(.5 + w, .08 + t * .84); l(.1 + t * .8, .08); if (t > .2 && t < .8) l(.5, t); if (t > .28 && t < .72) l(t, .38); } },
    echo: (l, a) => { a(.5, .5, .07, 0, 6.3); for (const r of [.22, .34, .46]) { a(.5, .5, r, -.8, .8); a(.5, .5, r, 2.34, 3.94); } },
    enrage: (l, a) => { for (let i = 0; i <= 16; i++) { const t = i / 16; l(.1 + t * .4, .9 - t * .85); l(.9 - t * .4, .9 - t * .85); l(.1 + t * .25, .9 - t * .3); l(.9 - t * .25, .9 - t * .3); l(.35 + t * .15, .6 + t * .3); l(.65 - t * .15, .6 + t * .3); } },
    shield: (l, a) => { a(.5, .5, .44, 0, 6.3); a(.5, .5, .22, 0, 6.3); },
    spit: (l, a) => { a(.3, .7, .2, 0, 6.3); for (let i = 0; i < 14; i++) l(.48 + i / 14 * .4, .52 - i / 14 * .4); a(.86, .36, .06, 0, 6.3); a(.62, .14, .06, 0, 6.3); },
    blink: (l, a) => { for (let i = 0; i <= 30; i++) { const t = i / 30, h = Math.sin(t * 3.14) * .32; l(.04 + t * .92, .5 - h); l(.04 + t * .92, .5 + h); } a(.5, .5, .13, 0, 6.3); l(.5, .5); },
    summon: (l, a) => { for (let i = 0; i <= 20; i++) { const t = i / 20; l(.16, .92 - t * .5); l(.84, .92 - t * .5); l(.16 + t * .68, .92); l(.5, .82 - t * .35); } a(.5, .42, .34, 3.14, 6.29); },
    split: (l, a) => { for (let i = 0; i <= 16; i++) { const t = i / 16; l(.5, .92 - t * .42); l(.5 - t * .36, .5 - t * .4); l(.5 + t * .36, .5 - t * .4); } a(.14, .1, .05, 0, 6.3); a(.86, .1, .05, 0, 6.3); } };
  const MINI = { recall: ".######.#......##.####.##.#..#.##.#.##..#.#.....#..#####", echo: ".#.....#.#..#.#..##.#...#.##.#.#.#.##.#...#.##..#.#..#.#.....#." };   // two that turn to mud when small
  for (const [n, f] of Object.entries(RUNES)) for (const [k, z] of [["rune", 21], ["mini", 9]]) if (k === "mini" && MINI[n]) make(k + n, n === "echo" ? 9 : 8, 7, g => [...MINI[n]].forEach((c, i) => c === "#" && g.p(i % g.w, i / g.w | 0, [255, 255, 255], 1))); else make(k + n, z, z, g => { const p = (x, y) => g.p(x * (z - 1) + .5, y * (z - 1) + .5, [255, 255, 255], 1);
    f(p, (x, y, r, a, b) => { for (let t = a; t < b; t += .4 / (r * z)) p(x + Math.cos(t) * r, y + Math.sin(t) * r); }); });
  // the plate a fallen sigil burns into the ground
  make("seal", 46, 34, g => { for (let y = 0; y < 34; y++) for (let x = 0; x < 46; x++) { const dx = (x - 22.5) / 22, dy = (y - 16.5) / 16, d = Math.hypot(dx, dy), a = Math.atan2(dy, dx); if (d > 1) continue; const tick = Math.abs((a * 24 / 6.283) % 1) < .22;
    if (d > .92 || (d > .60 && d < .66)) g.p(x, y, [255, 255, 255], .5); else if (d > .74 && d < .86 && tick) g.p(x, y, [255, 255, 255], .7); else if (d > .66 && (x + y) & 1) g.p(x, y, [40, 38, 46]); } });
  // a fabricator: hood, hearth, anvil, trough
  make("forge", 58, 52, g => { const br = R("#1a0f16", "#3a1c20", "#5f2f2a", "#8a4a38", "#b87350"), Ir = PAL.iron;
    for (let y = 0; y < 48; y++) for (let x = 0; x < 34; x++) { const w = y < 12 ? 5 : y < 24 ? 5 + (y - 12) * .95 : 16.5; if (Math.abs(x - 17) > w) continue; const row = y / 4 | 0, off = row & 1 ? 4 : 0, j = y % 4 === 0 || (x + off) % 8 === 0; g.p(x + 12, y + 1, j ? br[0] : ramp(br, .82 - (x / 34) * .5 + (hash((x + off) >> 3, row, 5) - .5) * .35, x, y)); }
    g.r(12, 24, 34, 3, Ir[2]); g.r(12, 24, 34, 1, Ir[4]); g.r(17, 1, 24, 2, Ir[3]);
    for (let y = 29; y < 45; y++) for (let x = 17; x < 41; x++) { const r = y < 36 ? Math.hypot(x - 28.5, (y - 36) * 1.5) : Math.abs(x - 28.5); if (r < 11.5) { const h = (y - 28) / 17, f = clamp(h * 1.2 - r / 26 + (hash(x >> 1, y >> 1, 9) - .5) * .5); g.p(x, y, ramp(R("#1c0608", "#6e1810", "#d9481a", "#ffb03e", "#fff3c4"), f, x, y), .35 + f * .65); } }
    g.r(17, 43, 24, 2, Ir[1]); for (let x = 18; x < 40; x += 3) g.r(x, 41, 1, 4, Ir[1]);
    g.r(1, 37, 15, 4, Ir[3]); g.r(1, 37, 15, 1, Ir[4]); g.r(0, 38, 3, 2, Ir[3]); g.r(5, 41, 7, 4, Ir[2]); g.r(3, 45, 11, 6, Wd[2]); g.r(3, 45, 11, 1, Wd[4]); g.r(5, 35, 7, 2, hot, 1);
    g.body(50, 38, [12, 12, 12, 11, 11, 11, 10, 10, 10, 9, 9], Wd, .1, .8); g.r(45, 38, 11, 2, rgb("#5fc0d8"), .25); g.r(44, 42, 12, 1, Br[2]); g.r(52, 26, 1, 14, Wd[4]); g.r(50, 24, 5, 3, Ir[3]); g.outline(dark); });
  // what is left: ink, folded paper, a mask
  for (let s = 0; s < 3; s++) make("pool" + s, 58, 40, g => { for (let y = 0; y < 40; y++) for (let x = 0; x < 58; x++) { const dx = (x - 28.5) / 27, dy = (y - 19.5) / 18, a = Math.atan2(dy, dx), d = Math.hypot(dx, dy) / (.62 + .38 * vnoise(Math.cos(a) * 2.2 + 9, Math.sin(a) * 2.2 + s * 5, s)) + (fbm(x / 4 + s * 9, y / 4, 3) - .5) * .5; const dot = hash(x >> 1, y >> 1, s + 40) > .985 && d < 1.7;
    if (d < 1 || dot) g.p(x, y, d > .86 ? rgb("#2c2442") : hash(x >> 2, y, 8) > .93 && dy < 0 ? rgb("#5a5480") : rgb("#0b0914")); } });
  [[V, 0], [V, 1], [R("#2a1b2e", "#54323f", "#8c4a45", "#d07a55", "#ffc48a", "#ffd9ac"), 2]].forEach(([c, s]) => make("husk" + s, 38, 24, g => {   // a fold come undone, legs in the air
    for (const [x, l] of [[9, 9], [14, 11], [20, 10], [24, 8]]) tri(g, [x - 2, 14], [x + 2, 14], [x + (x > 15 ? 3 : -3), 14 - l], c[x > 15 ? 3 : 1]);
    if (s === 1) { tri(g, [4, 16], [20, 12], [1, 3], c[4]); tri(g, [18, 14], [27, 15], [35, 4], c[3]); }
    tri(g, [3, 17], [19, 11], [14, 22], c[2]); tri(g, [19, 11], [29, 17], [14, 22], c[4]); tri(g, [3, 17], [14, 22], [5, 22], c[1]); tri(g, [27, 14], [37, 20], [26, 21], c[3]); tri(g, [27, 14], [30, 18], [26, 21], c[5]);
    g.r(31, 18, 2, 1, dark); g.p(17, 16, c[1]); g.p(18, 17, c[1]); g.p(19, 18, c[1]); g.outline(dark); }));
  make("mask", 26, 16, g => { g.body(15, 4, [10, 16, 19, 21, 22, 22, 21, 20, 18, 13], V, .1, .7); g.body(7, 5, [6, 8, 8, 8, 7, 5], Bo, .5, 1); g.r(5, 7, 2, 2, dark); g.r(8, 7, 2, 2, dark); for (let i = 0; i < 5; i++) g.p(2 + i * 2, 2 - (i & 1), Br[3]); g.outline(dark); });
  // Second Brain: a table that holds a mind
  make("orrery", 40, 24, g => { for (let y = 0; y < 14; y++) for (let x = 0; x < 40; x++) { const d = Math.hypot((x - 19.5) / 19.5, (y - 7) / 7); if (d < 1) g.p(x, y, d > .86 ? Br[y < 6 ? 4 : 2] : ramp(R("#0b1030", "#1b2358", "#32469a"), .5 + (hash(x, y, 8) > .95 ? .5 : 0) - d * .3, x, y), d > .86 ? 0 : .5); } g.body(20, 14, [16, 10, 7, 6, 6, 8, 12, 18, 22, 22], Br, .1, .8); g.outline(dark); });
  // Discipline: the keystone, set
  make("arch", 46, 46, g => { for (let y = 0; y < 46; y++) for (let x = 0; x < 46; x++) { const dx = x - 22.5, dy = y - 24, r = Math.hypot(dx, dy); const on = y <= 24 ? r < 22 && r > 13 : (Math.abs(dx) < 22 && Math.abs(dx) > 13); if (!on) continue;
      const an = Math.atan2(-dy, dx), key = y <= 24 && Math.abs(an - Math.PI / 2) < .2, seg = y <= 24 ? Math.floor(an * 3.2) : 20 + (y / 8 | 0), joint = y <= 24 ? (an * 3.2) % 1 < .1 : y % 8 === 0;
      g.p(x, y, joint ? St[0] : key ? ramp(Br, .95 - (y / 40), x, y) : ramp(St, .75 - (x / 46) * .45 + hash(seg, x > 22, 9) * .14, x, y), key && !joint ? .7 : 0); } g.outline(dark); });
  // Memento Mori: the hourglass
  make("hourglass", 26, 38, g => { g.r(1, 0, 24, 4, Br[2]); g.r(1, 0, 24, 1, Br[4]); g.r(1, 34, 24, 4, Br[2]); g.r(1, 34, 24, 1, Br[4]); g.r(2, 4, 2, 30, Br[2]); g.r(22, 4, 2, 30, Br[1]);
    for (let y = 4; y < 34; y++) { const q = Math.abs(y - 19) / 15, w = 1 + Math.pow(q, .7) * 8; for (let x = -9; x < 10; x++) if (Math.abs(x) < w) { const sand = (y < 19 && y > 12) || (y > 27 - (4 - Math.abs(x)) && y > 19) || (x === 0 && y >= 19); g.p(13 + x, y, sand ? ramp(R("#8c4fd0", "#d58cff", "#ffe6ff"), hash(x, y, 4) * .6 + .3, x, y) : Math.abs(x) > w - 1.2 ? PAL.marble[4] : rgb("#1b1836"), sand ? .8 : .1); } } g.outline(dark); });
  // Roguelike Project: the maker's table, with a small world on it
  make("bench", 54, 34, g => { g.r(1, 10, 52, 12, Wd[3]); g.r(1, 10, 52, 1, Wd[5]); g.r(1, 20, 52, 3, Wd[1]); g.r(3, 23, 4, 10, Wd[2]); g.r(47, 23, 4, 10, Wd[1]);
    const m = ["##########", "#..#.....#", "#.@#..#..#", "#.....#.>#", "##########"]; m.forEach((r, j) => [...r].forEach((ch, i) => g.r(12 + i * 3, 9 + j * 2, 3, 2, ch === "#" ? rgb("#57b8ff") : ch === "@" ? hot : ch === ">" ? flame : rgb("#0c1b38"), ch === "." ? .15 : ch === "#" ? .38 : 1)));
    g.r(4, 6, 5, 5, BOOKS[0]); g.r(3, 4, 6, 2, BOOKS[3]); g.r(45, 7, 5, 3, V[4]); g.r(46, 5, 5, 2, V[5]); g.outline(dark); });
  // Grocery List: oat milk, lentils, coffee, olive oil, sourdough
  make("groceries", 40, 32, g => { g.r(1, 14, 38, 8, Wd[4]); g.r(1, 14, 38, 1, Wd[5]); g.r(1, 21, 38, 2, Wd[2]); g.r(3, 23, 3, 9, Wd[2]); g.r(34, 23, 3, 9, Wd[1]);
    g.r(4, 5, 6, 11, V[5]); g.r(8, 5, 2, 11, V[3]); g.r(4, 9, 6, 3, rgb("#4f86a8")); g.r(4, 3, 6, 2, V[4]); g.body(15, 9, [5, 7, 8, 8, 8, 7], R("#5a2a18", "#a4522a", "#d9863d"), .1, .9);
    g.r(21, 4, 4, 12, rgb("#5f8f2c"), .25); g.r(22, 1, 2, 3, Wd[1]); g.r(21, 8, 4, 4, V[4]); g.body(32, 10, [6, 9, 11, 11, 10], R("#7a431d", "#c07a34", "#f0bd6b"), .2, .95); g.p(30, 11, V[5]); g.p(33, 11, V[5]); g.outline(dark); });
  make("lectern", 20, 24, g => { g.body(10, 10, [6, 5, 4, 4, 4, 4, 5, 7, 10, 12, 12], Wd, .2, .8); g.r(1, 4, 18, 6, V[4]); g.r(9, 4, 2, 6, V[2]); for (let j = 0; j < 2; j++) { g.r(3, 5 + j * 2, 5, 1, V[1]); g.r(12, 5 + j * 2, 5, 1, V[1]); } g.r(1, 10, 18, 1, Br[3]); g.outline(dark); });
  for (let s = 0; s < 4; s++) make("stack" + s, 18, 22, g => { const n = 3 + s; for (let i = 0; i < n; i++) { const w = 9 + hash(i, s, 3) * 6 | 0, x = 2 + hash(i, s, 4) * (15 - w) | 0, y = 18 - i * 4, c = BOOKS[hash(i, s, 5) * BOOKS.length | 0]; g.r(x, y, w, 4, c.map(v => v * .75)); g.r(x, y, w, 1, c.map(v => v * 1.35)); g.r(x + w - 2, y + 1, 2, 2, V[4]); g.p(x + 2, y + 1, Br[3]); g.p(x + 2, y + 2, Br[2]); } g.outline(dark); });
  for (let s = 0; s < 3; s++) make("rock" + s, 22, 16, g => { const w = 14 + s * 3, h = 9 + s * 2; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const d = Math.hypot((x - w / 2) / (w / 2), (y - h * .6) / (h * .62)) + (hash(x >> 1, y >> 1, s) - .5) * .22; if (d < 1) g.p(x + 1, 15 - h + y, y < h * .34 + hash(x, 1, s) * 3 ? ramp(PAL.moss, .85 - x / w * .5, x, y) : ramp(St, .85 - x / w * .6 - y / h * .25, x, y)); } g.outline(dark); });
  for (let s = 0; s < 3; s++) make("shroom" + s, 14, 14, g => { const c = R("#1c6a62", "#36c9a4", "#b8ffd9"); for (const [x, y, w] of [[3, 7, 5], [9, 9, 4], [6, 3, 6]].slice(0, s + 1)) { g.r(x, y, 1, 13 - y, Bo[3]); for (let i = 0; i < w; i++) { g.p(x - (w >> 1) + i, y, c[1], .8); if (i && i < w - 1) g.p(x - (w >> 1) + i, y - 1, c[2], 1); } } });
  for (let s = 0; s < 6; s++) make("grass" + s, 13, 13, g => { const r = rngFrom(s * 77 + 5); for (let b = 0; b < 6 + s % 3; b++) { const x0 = 2 + r() * 9, l = 4 + r() * 8, lean = (r() - .5) * 5, t = r(); for (let j = 0; j < l; j++) g.p(x0 + lean * (j / l) * (j / l), 12 - j, ramp(PAL.moss, .3 + j / l * .5 + t * .2, 0, j)); } if (s === 4) { g.p(5, 2, V[5], .3); g.p(9, 4, V[5], .3); } });
  for (let s = 0; s < 3; s++) make("fern" + s, 26, 18, g => { for (let b = 0; b < 7; b++) { const a = Math.PI * (.08 + b / 6 * .84), l = 11 + hash(b, s) * 3; for (let j = 0; j < l; j++) { const q = j / l, x = 13 - Math.cos(a) * j, y = 17 - Math.sin(a) * j * 1.2 + q * q * 6; const c = ramp(PAL.moss, .4 + q * .35 + (b > 3 ? -.1 : .1), x, y); g.p(x, y, c); if (j > 2 && j % 2) { g.p(x - 1, y - 1, c); g.p(x + 1, y - 1, c); g.p(x, y + 1, PAL.moss[2]); } } } });
  for (let s = 0; s < 3; s++) make("page" + s, 7, 6, g => { const sh = [[0, 0, 5, 4], [1, 1, 5, 3], [1, 0, 3, 5]][s]; g.r(...sh, V[5]); g.r(sh[0] + 1, sh[1] + 1, sh[2] - 2, 1, V[4]); g.p(sh[0], sh[1] + sh[3] - 1, V[3]); });
  // trees whose leaves are pages
  for (let s = 0; s < 4; s++) make("tree" + s, 92, 104, g => {
    const r = rngFrom(900 + s * 31), bark = R("#120f1c", "#241c2a", "#3d3038", "#6a5650");
    for (let y = 40; y < 104; y++) { const q = (y - 40) / 64, w = 4 + Math.pow(q, 5) * 13 + (1 - q) * 1.5, mx = 46 + Math.sin(q * 3 + s) * 4 * (1 - q); for (let i = -w; i <= w; i++) g.p(mx + i, y, ramp(bark, .72 - (i + w) / (2 * w) * .6 + (hash((i + 40) | 0, y >> 3, s) - .5) * .3, i + 50, y)); }
    const blobs = []; for (let i = 0; i < 13; i++) { const a = r() * 6.28, d = Math.sqrt(r()) * 27; blobs.push([46 + Math.cos(a) * d * 1.05, 34 + Math.sin(a) * d * .78, 11 + r() * 8]); } blobs.push([46, 30, 21]); blobs.sort((a, b) => a[1] - b[1]);
    const leaf = R("#1c1a2c", "#3b2f3c", "#6f5a4a", "#a88d5f", "#dfc282", "#fff0c4");
    for (const [bx, by, br] of blobs) for (let y = -br; y <= br; y++) for (let x = -br; x <= br; x++) {
      const d = Math.hypot(x, y) / br + (hash((bx + x) >> 1, (by + y) >> 1, 7) - .5) * .4; if (d > .86) continue;
      g.p(bx + x, by + y, leaf[hash((bx + x) >> 1, by + y, 3) > .7 ? 1 : 0]); }
    // each leaf is a sheet: lit along its top edge, dark beneath, set at one of four angles
    const sheets = []; for (const [bx, by, br] of blobs) for (let i = 0; i < br * 2.5; i++) { const a = r() * 6.28, d = Math.sqrt(r()) * br * 1.08; sheets.push([bx + Math.cos(a) * d, by + Math.sin(a) * d, .60 - (Math.cos(a) * .40 + Math.sin(a) * .62) * d / br * .44 + (r() - .5) * .30, r() * 4 | 0]); }
    sheets.sort((a, b) => a[1] - b[1]);
    for (const [x, y, v, o] of sheets) { const w = [5, 4, 4, 3][o], h = [4, 5, 4, 5][o], sk = [0, .6, -.7, -.3][o];
      for (let j = 0; j <= h; j++) for (let i = 0; i < w; i++) g.p(x + i + sk * j, y + j, leaf[clamp(Math.round((v + (j === 0 ? .16 : j === h ? -.42 : 0) - (i === w - 1 ? .10 : 0)) * 5), 0, 5)]); }
  });
  // things that grow thick enough to hide in: hedges of leaves, reeds
  const leafy = R("#141a26", "#1d3536", "#2f5648", "#5c7f58", "#a5a86c", "#e6d59a");
  for (let s = 0; s < 4; s++) make("bush" + s, 44, 38, g => { const r = rngFrom(500 + s * 17), P = [];
    for (let i = 0; i < 150; i++) { const a = r() * 6.28, d = Math.sqrt(r()), x = 21 + Math.cos(a) * d * 18, y = 21 + Math.sin(a) * d * 14; P.push([x, y, .62 - Math.sin(a) * d * -.1 - (y - 8) / 60 - (x - 21) / 90 + (r() - .5) * .34, r() * 3 | 0]); }
    P.sort((a, b) => a[1] - b[1]); for (let y = 12; y < 38; y++) for (let x = 5; x < 39; x++) if (Math.hypot((x - 21) / 17, (y - 24) / 13) < 1) g.p(x, y, leafy[0]);
    for (const [x, y, v, o] of P) for (let j = 0; j < 4; j++) for (let i = 0; i < 4 - (o & 1); i++) g.p(x + i + (o - 1) * j * .5, y + j, leafy[clamp(Math.round((v + (j ? j === 3 ? -.3 : 0 : .18)) * 5), 0, 5)]); });
  for (let s = 0; s < 3; s++) make("reed" + s, 26, 34, g => { const r = rngFrom(600 + s * 13); for (let b = 0; b < 11; b++) { const x0 = 3 + r() * 20, l = 16 + r() * 16, lean = (r() - .5) * 7, t = r() * .3; for (let j = 0; j < l; j++) g.p(x0 + lean * (j / l) ** 2, 33 - j, ramp(leafy, .18 + j / l * .5 + t, 0, j)); if (b % 3 === 0) g.r(x0 + lean - .5, 33 - l, 2, 5, Wd[4]); } });
  for (let s = 0; s < 3; s++) make("scrap" + s, 28, 22, g => { const c = PAL.rust, n = 9 + s * 2, X = 13, Y = 11; for (let y = 0; y < 22; y++) for (let x = 0; x < 28; x++) { const d = Math.hypot(x - X, (y - Y) * 1.25), a = Math.atan2(y - Y, x - X), t = 9 + (Math.sin(a * n) > 0 ? 2.6 : 0); if (d < t && d > 3.2 && !(d > 5 && d < 7.4 && Math.abs(Math.sin(a * 2 + s)) > .55)) g.p(x, y, ramp(c, .72 - (x + y) / 62 + hash(x >> 1, y >> 1, s) * .25, x, y)); } g.r(20, 15 + s, 7, 3, PAL.iron[2]); g.r(20, 15 + s, 7, 1, PAL.iron[4]); g.outline(dark); });
  for (let s = 0; s < 3; s++) make("pillar" + s, 16, 40, g => { const top = [1, 12, 24][s]; g.r(1, 35, 14, 4, St[2]); g.r(1, 35, 14, 1, St[4]); for (let y = top; y < 35; y++) for (let x = 3; x < 13; x++) if (y > top + 3 || !s || hash(x >> 1, s) * 5 < y - top) g.p(x, y, ramp(St, .82 - (x - 3) / 12 * .6 + (x % 3 ? 0 : -.16) + hash(x, y >> 2, s) * .08, x, y)); if (!s) { g.r(1, 1, 14, 4, St[3]); g.r(1, 1, 14, 1, St[5]); } for (let i = 0; i < 9; i++) g.p(2 + hash(i, s) * 11, 30 + hash(i, s, 2) * 6, PAL.moss[4]); g.outline(dark); });
  // what the world leaves lying about
  make("chest", 22, 18, g => { g.r(1, 5, 20, 12, Wd[3]); g.r(1, 5, 20, 1, Wd[5]); g.r(1, 9, 20, 1, Wd[0]); g.r(1, 15, 20, 2, Wd[1]); for (const x of [3, 17]) g.r(x, 5, 2, 12, Br[2]); g.r(2, 2, 18, 3, Wd[4]); g.r(3, 1, 16, 1, Wd[5]); g.r(9, 7, 4, 5, Br[4], .5); g.r(10, 9, 2, 2, dark); g.outline(dark); });
  make("tome", 20, 13, g => { g.r(1, 3, 18, 8, BOOKS[1]); g.r(2, 2, 8, 8, V[5], .35); g.r(10, 2, 8, 8, V[4], .35); g.r(9, 2, 2, 9, V[2]); for (let j = 0; j < 3; j++) { g.r(3, 4 + j * 2, 5, 1, V[2]); g.r(12, 4 + j * 2, 5, 1, V[2]); } g.outline(dark); });
  make("scales", 40, 40, g => { g.body(20, 33, [6, 10, 18, 20], Br, .15, .9); g.r(19, 5, 3, 29, Br[2]); g.r(19, 5, 1, 29, Br[4]); g.r(18, 1, 5, 4, Br[4]); for (let x = 3; x < 38; x++) g.p(x, 7 + Math.round((x - 20) * .11), Br[3]);
    for (const [x, y] of [[4, 5], [36, 9]]) { for (let j = 0; j < 14; j++) { g.p(x - j * .42, y + j, Br[1]); g.p(x + j * .42, y + j, Br[1]); } g.body(x, y + 14, [14, 12, 8], Br, .2, .95); } g.r(1, 16, 6, 3, PAL.marble[5], .3); g.r(34, 21, 4, 2, PAL.rust[3]); g.outline(dark); });
  make("grave", 18, 22, g => { for (let y = 1; y < 21; y++) for (let x = 2; x < 16; x++) if (y > 7 || Math.hypot(x - 8.5, y - 8) < 7) g.p(x, y, ramp(St, .8 - x / 30 - y / 60 + hash(x >> 1, y >> 1, 4) * .14, x, y)); g.r(5, 8, 8, 1, St[1]); g.r(6, 11, 6, 1, St[1]); g.r(5, 14, 7, 1, St[1]); g.r(1, 19, 16, 2, PAL.moss[3]); g.outline(dark); });
  make("crystal", 22, 30, g => { for (const [x, w, h, k] of [[6, 5, 15, .1], [11, 7, 27, 0], [16, 4, 12, .2]]) for (let j = 0; j < h; j++) { const q = j > h - 5 ? w * (h - j) / 5 : w; for (let i = 0; i < q; i++) g.p(x - q / 2 + i, 29 - j, ramp(R("#1b2d5c", "#3869b8", "#86d4ff", "#f0ffff"), .9 - i / w * .7 - k, i, j), .5); } g.outline(dark); });
  make("terminal", 22, 28, g => { g.r(2, 2, 18, 14, PAL.iron[2]); g.r(2, 2, 18, 1, PAL.iron[4]); g.r(4, 4, 14, 10, rgb("#0b2a24"), .4); for (let j = 0; j < 4; j++) g.r(5, 5 + j * 2, 4 + hash(j, 3) * 8, 1, rgb("#66ffc0"), .9); g.r(8, 16, 6, 7, PAL.iron[1]); g.r(3, 23, 16, 4, PAL.iron[3]); g.r(3, 23, 16, 1, PAL.iron[4]); g.outline(dark); });
  make("shrine", 26, 34, g => { g.body(13, 14, [10, 9, 8, 8, 8, 8, 8, 9, 10, 11, 12, 14, 16, 18, 20, 20, 20, 20], PAL.marble, .15, .95); g.body(13, 9, [22, 22, 20, 14, 11], PAL.marble, .4, 1); g.r(11, 6, 4, 3, Bo[2]); g.r(12, 2, 2, 4, flame, 1); g.p(12, 1, hot, 1); g.outline(dark); });
// a weed with the vault's commonest word for a name: sprout, stalk, bloom, seed
  for (let s = 0; s < 4; s++) for (let k = 0; k < 2; k++) make("weed" + s + k, 28, 34, g => { const r = rngFrom(s * 91 + k * 37 + 3), n = [2, 4, 4, 5][s], G2 = R("#16302e", "#24594a", "#3f8a58", "#8fc266", "#e4ee9a");
    for (let b = 0; b < n; b++) { const h = [6, 14, 21, 25][s] * (.7 + r() * .4), a = (b - (n - 1) / 2) * 3.4 + r() * 2, cu = (r() - .5) * 5; let x = 14, y = 33;
      for (let j = 0; j < h; j++) { const t = j / h; x = 14 + a * t * 1.25 + Math.sin(t * 3) * cu * .5; y = 33 - j; g.p(x, y, ramp(G2, .3 + t * .4, x, y)); if (j > 3 && j % 4 === b % 4) for (let i = 1; i < 5 - t * 2; i++) { const d = (b + j) & 4 ? 1 : -1; g.p(x + d * i, y - i * .55, ramp(G2, .5 + t * .4 - (d > 0 ? .16 : 0), x + i, y)); g.p(x + d * i, y - i * .55 + 1, G2[1]); } }
      if (s === 1 && !(b & 1)) { g.r(x - 1, y - 2, 3, 2, bloom, .12); g.p(x, y - 3, bloom, .3); g.r(x - 1, y, 3, 1, G2[3]); } if (s > 1) { const R0 = s === 2 ? 3 : 4; for (let q = 0; q < 5; q++) { const an = q * 1.257 - 1.57 + b; for (let i = 1; i <= R0; i++) g.p(x + Math.cos(an) * i, y + Math.sin(an) * i * .8, bloom.map(v => v * (.40 + i / R0 * .42)), .16); } g.p(x, y, hot, .8); } } g.outline(rgb("#0c1618")); });
  make("urn", 14, 16, g => { g.body(7, 2, [6, 8, 6, 8, 11, 12, 12, 11, 10, 8, 6, 7], PAL.rust, .1, .95); g.r(3, 8, 8, 1, Br[3]); g.outline(dark); });
  make("heap", 26, 15, g => { for (let i = 0; i < 26; i++) { const x = 3 + hash(i, 1, 6) * 19, y = 13 - hash(i, 2, 6) * 10 * (1 - Math.abs(x - 12) / 13); g.r(x, y, 3 + hash(i, 3, 6) * 3, 2, [PAL.iron[3], Br[2], PAL.rust[2], St[4], Br[4]][i % 5]); } g.outline(dark); });
  make("trap", 26, 14, g => { for (let i = 0; i < 12; i++) { const a = i / 12 * 6.28, x = 13 + Math.cos(a) * 11, y = 7 + Math.sin(a) * 5; g.p(x, y, PAL.iron[4]); g.p(x + 1, y, PAL.iron[3]); g.p(13 + Math.cos(a) * 8, 7 + Math.sin(a) * 3.4, PAL.rust[4], .7); } g.r(12, 6, 3, 2, PAL.rust[4], 1); });
  // the beasts between the notes were folded, not born
  for (let f = 0; f < 2; f++) {
    make("grazer" + f, 32, 30, g => { const n = f * 2; tri(g, [6, 13], [21, 12], [13, 21], V[3]); tri(g, [6, 13], [13, 21], [5, 20], V[2]); tri(g, [21, 12], [13, 21], [21, 20], V[4]); for (const [x, y] of [[6, 20], [11, 21], [17, 21], [20, 20]]) tri(g, [x - 1, y - 2], [x + 2, y - 2], [x + (f ? 1 : 0), 29], V[x > 10 ? 3 : 1]); tri(g, [19, 13], [23, 14], [25, 5 + n], V[5]); tri(g, [23, 4 + n], [31, 8 + n], [24, 9 + n], V[4]); tri(g, [24, 5 + n], [21, n], [23, 5 + n], Br[3]); tri(g, [25, 5 + n], [27, n], [26, 5 + n], Br[2]); g.p(26, 6 + n, dark); g.outline(dark); });
    make("scavenger" + f, 26, 24, g => { const w = f ? 5 : 15; tri(g, [4, 14], [18, 12], [11, 20], V[3]); tri(g, [6, 14], [15, 13], [8, w - 4], V[5]); tri(g, [10, 14], [16, 13], [14, w - 2], V[4]); tri(g, [0, 11], [5, 13], [5, 16], V[2]); tri(g, [16, 12], [21, 8], [19, 14], V[4]); tri(g, [20, 8], [25, 10], [20, 11], Br[3]); g.p(20, 9, dark); g.r(10, 20, 1, 4, Br[1]); g.r(13, 20, 1, 4, Br[1]); g.outline(dark); });
    make("predator" + f, 36, 26, g => { const c = R("#2a1b2e", "#54323f", "#8c4a45", "#d07a55", "#ffc48a"); tri(g, [6, 9], [24, 8], [14, 18], c[2]); tri(g, [24, 8], [14, 18], [25, 17], c[3]); tri(g, [6, 9], [14, 18], [6, 17], c[1]); tri(g, [6, 10], [0, 4 + f * 3], [5, 14], c[3]); for (const [x, y] of [[7, 17], [12, 17], [20, 17], [24, 16]]) tri(g, [x - 2, y - 3], [x + 2, y - 3], [x + (f ? 2 : -1), 25], c[x > 13 ? 2 : 1]); tri(g, [22, 6], [29, 5], [24, 15], c[4]); tri(g, [27, 5], [35, 11], [26, 13], c[3]); tri(g, [23, 7], [24, 0], [28, 6], c[4]); g.r(28, 7, 2, 1, hot, 1); g.outline(dark); }); }
  // ---- one thing for each kind of note (web/about.py says which)
  const Ir = PAL.iron, Ru = PAL.rust, Mo = PAL.moss, Sea = R("#0b1c38", "#143a63", "#1f6488", "#4fa3b0", "#a9e0d2"), Land = R("#23391f", "#4d6a2c", "#8c9142", "#d2bb6a");
  const disc = (g, cx, cy, rx, ry, f, glow = 0) => { for (let y = Math.floor(cy - ry); y <= cy + ry; y++) for (let x = Math.floor(cx - rx); x <= cx + rx; x++) { const u = (x + .5 - cx) / rx, v = (y + .5 - cy) / ry; if (u * u + v * v < 1) g.p(x, y, typeof f === "function" ? f(x, y, u, v) : f, glow); } };
  const ball = r => (x, y, u, v) => ramp(r, .62 - u * .32 - v * .42, x, y), line = (g, x0, y0, x1, y1, c, k = 0) => { const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1); for (let i = 0; i <= n; i++) g.p(Math.round(lerp(x0, x1, i / n)), Math.round(lerp(y0, y1, i / n)), c, k); };
  const table = (g, x, y, w, h) => { g.r(x, y, w, 4, Wd[3]); g.r(x, y, w, 1, Wd[5]); g.r(x, y + 3, w, 1, Wd[1]); g.r(x + 2, y + 4, 4, h, Wd[2]); g.r(x + w - 6, y + 4, 4, h, Wd[1]); };
  // a layout on a table: hills, a tunnel, a station. The train is drawn on top, running.
  make("railway", 68, 48, g => { g.r(9, 32, 4, 15, Wd[2]); g.r(55, 32, 4, 15, Wd[1]); disc(g, 34, 27, 33, 15, (x, y) => ramp(Wd, y > 32 ? .3 : .75, x, y)); disc(g, 34, 25, 32, 14, (x, y) => ramp(Mo, .62 + (fbm(x / 5, y / 4, 6) - .5) * .9, x, y));
    for (let i = 0; i < 74; i++) { const a = i / 74 * 6.283, c = Math.cos(a), s = Math.sin(a); if (i % 2) for (let k = -2; k < 3; k++) g.p(34 + c * (25 + k), 26 + s * (9.5 + k * .55), Wd[1]); }
    for (let i = 0; i < 220; i++) { const a = i / 220 * 6.283; for (const k of [-1.3, 1.3]) g.p(34 + Math.cos(a) * (25 + k), 26 + Math.sin(a) * (9.5 + k * .8), Ir[4]); }
    for (let y = 2; y < 23; y++) for (let x = 14; x < 46; x++) { const top = 3 + Math.abs(x - 29) * .95 + (vnoise(x / 3, 1, 4) - .5) * 5; if (y > top) g.p(x, y, y < 8 + hash(x, 3) * 3 ? Bo[4] : ramp(St, .75 - (x - 14) / 50 + (fbm(x / 4, y / 3, 2) - .5) * .6, x, y)); }
    for (const x of [15, 42]) { disc(g, x + 1, 19, 4, 5, dark); }
    g.r(48, 13, 11, 7, V[3]); g.r(48, 13, 11, 1, V[5]); tri(g, [46, 13], [60, 13], [53, 8], Ru[2]); for (const x of [50, 53, 56]) g.r(x, 15, 2, 3, flame, 1);
    for (const [x, y] of [[24, 29], [29, 27], [38, 28], [43, 26], [8, 21]]) { tri(g, [x - 3, y], [x + 3, y], [x, y - 7], Mo[3]); g.p(x, y - 6, Mo[5]); g.p(x - 1, y - 3, Mo[5]); g.p(x, y + 1, Wd[1]); } g.outline(dark); });
  make("engine", 12, 9, g => { g.r(1, 3, 8, 4, Ru[3]); g.r(1, 3, 8, 1, Ru[4]); g.r(7, 0, 4, 7, Ru[2]); g.r(8, 1, 2, 2, hot, 1); g.r(2, 1, 2, 2, Ir[1]); g.p(0, 5, hot, 1); g.r(0, 7, 11, 1, Ir[0]); for (const x of [2, 5, 8]) g.p(x, 8, Br[4]); g.outline(dark); });
  make("wagon", 10, 7, g => { g.r(1, 1, 8, 4, rgb("#2f6f7c")); g.r(1, 1, 8, 1, rgb("#7cc4bd")); g.r(2, 2, 1, 1, hot, 1); g.r(5, 2, 1, 1, hot, 1); g.r(1, 5, 8, 1, Ir[0]); g.outline(dark); });
  // a semaphore over a set of points
  make("signal", 36, 50, g => { for (let x = 2; x < 34; x += 4) g.r(x, 44, 2, 5, Wd[2]); g.r(1, 45, 34, 1, Ir[4]); g.r(1, 48, 34, 1, Ir[4]); line(g, 6, 48, 30, 44, Ir[3]);
    g.r(16, 6, 3, 40, St[4]); g.r(16, 6, 1, 40, St[5]); g.r(14, 42, 7, 3, St[3]); disc(g, 17.5, 4, 2.5, 3, Br[4]); for (let y = 12; y < 42; y += 4) g.r(20, y, 3, 1, Ir[3]);
    for (let i = 0; i < 15; i++) g.r(1 + i, 13 - i * .45, 1, 5, i > 2 && i < 6 ? V[5] : Ru[3]); for (let i = 0; i < 14; i++) g.r(2 + i, 25, 1, 5, i > 2 && i < 6 ? V[5] : Ru[3]);
    g.r(19, 8, 6, 7, Ir[1]); disc(g, 22, 11.5, 2, 2.5, rgb("#48ff9a"), 1); g.r(19, 24, 6, 7, Ir[1]); disc(g, 22, 27.5, 2, 2.5, rgb("#ff4a36"), 1); g.outline(dark); });
  make("mast", 36, 60, g => { for (let y = 8; y < 56; y++) { const w = 1.5 + (y - 8) * .2; g.p(18 - w, y, Ir[4]); g.p(18 + w, y, Ir[3]); const t = (y - 8) % 8 / 8; g.p(18 - w + t * w * 2, y, Ir[3]); g.p(18 + w - t * w * 2, y, Ir[2]); if ((y - 8) % 8 === 0) g.r(18 - w, y, w * 2, 1, Ir[4]); }
    g.r(18, 2, 1, 7, Ir[4]); g.r(17, 0, 3, 3, rgb("#ff4a36"), 1); g.r(6, 55, 24, 4, St[3]); g.r(6, 55, 24, 1, St[5]); disc(g, 9, 21, 6.5, 7.5, (x, y, u, v) => ramp(R("#4d5b6c", "#8d9aa3", "#dfe6df"), .7 - u * .5 - v * .3, x, y)); disc(g, 7.5, 21, 3, 4, Ir[2]); line(g, 8, 21, 2, 17, Ir[4]); g.p(2, 17, flame, 1); g.r(22, 30, 7, 9, V[4]); g.r(22, 30, 7, 1, V[5]); g.r(27, 32, 1, 1, rgb("#48ff9a"), 1); g.outline(dark); });
  make("rack", 38, 52, g => { g.r(2, 2, 34, 48, Ir[1]); g.r(2, 2, 34, 2, Ir[4]); g.r(2, 2, 2, 48, Ir[3]); g.r(34, 4, 2, 46, Ir[0]); for (let u = 0; u < 7; u++) { const y = 6 + u * 6, big = u === 4 || u === 5; g.r(6, y, 26, 5, big ? Ir[2] : Ir[3]); g.r(6, y, 26, 1, Ir[4]); g.r(6, y + 4, 26, 1, Ir[0]);
      if (big) for (let i = 0; i < 6; i++) { g.r(7 + i * 4, y + 1, 3, 3, Ir[1]); g.p(9 + i * 4, y + 1, rgb("#5fd0ff"), 1); } else for (let i = 0; i < 9; i++) g.p(8 + i, y + 2 + (i & 1), Ir[0]); }
    for (const [x0, y0, x1, y1, c] of [[30, 8, 33, 26, "#d9a13a"], [31, 14, 33, 38, "#4fa3b0"], [29, 20, 32, 44, "#a94432"]]) line(g, x0, y0, x1, y1, rgb(c)); g.r(4, 48, 5, 3, Ir[0]); g.r(29, 48, 5, 3, Ir[0]); g.outline(dark); });
  make("desk", 56, 46, g => { table(g, 1, 28, 54, 14); g.r(38, 32, 14, 12, Wd[2]); g.r(39, 33, 12, 4, Wd[4]); g.r(39, 38, 12, 4, Wd[4]); g.p(45, 35, Br[4]); g.p(45, 40, Br[4]);
    g.r(13, 3, 28, 21, Bo[1]); g.r(13, 3, 28, 1, Bo[3]); g.r(13, 3, 1, 21, Bo[2]); g.r(20, 24, 14, 3, Bo[1]); g.r(16, 6, 22, 15, rgb("#071a1e"), .8);
    [[0, 5, "#ff9b6a"], [6, 7, "#8fe7ff"], [2, 9, "#8dffb0"], [4, 6, "#ffe08a"], [4, 11, "#8dffb0"], [2, 4, "#ff9b6a"]].forEach(([a, n, c], j) => { for (let i = 0; i < n; i++) if (hash(i, j, 3) > .18) g.p(18 + a + i, 8 + j * 2, rgb(c), 1); });
    g.r(17, 26, 20, 2, V[3]); for (let i = 0; i < 9; i++) g.p(18 + i * 2, 26, V[1]); g.r(45, 22, 5, 6, Ru[3]); g.r(50, 23, 1, 3, Ru[2]); g.r(45, 22, 5, 1, dark); g.r(3, 24, 8, 4, V[4]); g.r(4, 22, 7, 2, Sea[2]); g.outline(dark); });
  make("stove", 46, 54, g => { g.r(33, 0, 5, 24, Ir[2]); g.r(33, 0, 1, 24, Ir[4]); g.r(32, 6, 7, 2, Ir[3]); g.r(3, 24, 40, 24, Ir[1]); g.r(2, 22, 42, 3, Ir[3]); g.r(2, 22, 42, 1, Ir[4]); g.r(3, 25, 1, 23, Ir[3]); g.r(5, 48, 4, 5, Ir[2]); g.r(37, 48, 4, 5, Ir[2]);
    g.r(8, 29, 20, 13, Br[1]); for (let y = 30; y < 41; y++) for (let x = 9; x < 27; x++) { const f = (y - 28) / 13 + (hash(x >> 1, y >> 1, 9) - .5) * .6; g.p(x, y, ramp(R("#2a0a0a", "#8e2412", "#f0641e", "#ffc04e", "#fff3c4"), f, x, y), .3 + clamp(f) * .7); } for (let x = 12; x < 27; x += 4) g.r(x, 29, 1, 13, Ir[0]); for (const y of [30, 35, 40]) g.r(33, y, 5, 2, Br[3]);
    const Cu = R("#3e1a14", "#7c3520", "#c2643a", "#f0a673"); g.body(17, 11, [20, 21, 21, 21, 21, 20, 20, 19, 18, 16], Cu, .1, .95); g.r(6, 10, 22, 2, Cu[3]); disc(g, 17, 10, 9, 2, rgb("#e0a83c")); g.r(3, 13, 4, 2, Cu[1]); g.r(27, 13, 5, 2, Cu[1]); g.p(14, 9, Mo[5]); g.p(19, 10, Ru[3]); g.p(22, 9, Mo[5]); g.outline(dark); });
  const POTS = R("#c23b32", "#e07b2e", "#ecc443", "#6fae3e", "#2f8f7a", "#3f8fd0", "#3a4fae", "#8a47a8", "#d86a95", "#efe6cf", "#8d8f92", "#2b2d38", "#8a5a36", "#b8952f");
  make("paints", 52, 46, g => { g.r(1, 4, 3, 40, Wd[3]); g.r(48, 4, 3, 40, Wd[1]); g.r(1, 4, 50, 2, Wd[5]); for (let j = 0; j < 3; j++) { const y = 17 + j * 12; g.r(4, y - 11, 44, 11, Wd[0]); for (let i = 0; i < 7; i++) { const x = 5 + i * 6, c = POTS[(i + j * 5) % 14], k = c.map(v => v * .55); if (hash(i, j, 12) > .93) continue; g.r(x + 1, y - 9, 3, 2, V[5]); g.r(x, y - 7, 5, 7, c); g.r(x + 4, y - 7, 1, 7, k); g.r(x, y - 1, 5, 1, k); g.r(x, y - 5, 4, 2, V[4]); g.p(x, y - 7, c.map(v => v + 60)); } g.r(1, y, 50, 2, Wd[4]); g.r(1, y + 2, 50, 1, Wd[1]); } g.r(3, 44, 5, 2, Wd[2]); g.r(44, 44, 5, 2, Wd[1]); g.outline(dark); });
  // a painted hero on a cork, under the lamp
  make("figure", 38, 54, g => { g.body(17, 42, [22, 24, 24, 22, 20, 20, 20, 20, 22, 26, 26], Wd, .15, .85); g.r(4, 42, 25, 1, Br[4]); g.r(11, 46, 12, 3, Br[3]); disc(g, 17, 40, 11, 3.5, (x, y) => ramp(St, .5 + (hash(x, y, 3) - .5) * .7, x, y)); g.p(10, 39, Mo[5]); g.p(24, 41, Mo[5]); g.p(23, 40, Mo[4]);
    const Pl = R("#3a0f1a", "#7e1f26", "#c23b32", "#f08a5a"); g.r(24, 5, 2, 34, Br[2]); g.r(26, 6, 9, 14, Sea[2]); g.r(26, 6, 9, 1, Sea[4]); tri(g, [26, 20], [34, 20], [30, 24], Sea[2]); disc(g, 30.5, 13, 3, 3, Br[4]); g.r(30, 11, 1, 5, dark);
    g.r(12, 30, 4, 9, Pl[2]); g.r(19, 30, 4, 9, Pl[1]); g.r(12, 36, 5, 3, Pl[3]); g.r(19, 36, 5, 3, Pl[2]); g.body(17.5, 18, [12, 13, 13, 13, 12, 11, 10, 10, 11, 12, 11, 10], Pl, .15, .95); disc(g, 10.5, 20, 4.5, 4.5, ball(Pl)); disc(g, 23.5, 20, 4, 4.5, ball(Pl)); g.r(14, 21, 7, 2, Br[4]); g.r(16, 20, 3, 4, Br[3]); g.r(12, 28, 11, 2, Br[2]);
    disc(g, 17.5, 14, 4, 4.5, ball(R("#7f8f9a", "#c8d0ce", "#ffffff"))); g.r(15, 14, 6, 1, rgb("#48ff9a"), 1); g.r(17, 6, 2, 5, Pl[3]); g.r(4, 23, 3, 9, Pl[2]); line(g, 5, 30, 5, 8, V[5]); line(g, 4, 28, 4, 9, V[3]); g.r(2, 29, 7, 1, Br[4]); g.outline(dark); });
  // sixty tons, parked
  make("mech", 54, 62, g => { const Ar = R("#1d2a24", "#34493a", "#5b7350", "#93a26c", "#d2cf94"), J = Ir[1];
    for (const [x, s] of [[14, -1], [33, 1]]) { g.r(x + 1, 33, 6, 9, J); g.body(x + 4 + s, 34, [9, 10, 10, 10, 9, 8], Ar, .2, .9); g.r(x + 1 + s * 2, 42, 5, 4, J); g.body(x + 4 + s * 3, 45, [8, 9, 9, 10, 10, 10, 9, 9], Ar, .2, .85); g.r(x - 3 + s * 3, 53, 15, 6, Ar[2]); g.r(x - 3 + s * 3, 53, 15, 1, Ar[4]); g.r(x - 3 + s * 3, 58, 15, 2, J); }
    g.r(19, 29, 16, 6, J); g.body(27, 10, [18, 22, 24, 26, 28, 28, 28, 28, 28, 27, 26, 25, 24, 22, 20, 18, 16, 14, 14], Ar, .12, .95); g.r(20, 14, 14, 6, Ir[0]); g.r(21, 15, 12, 4, rgb("#ffb54a"), 1); g.r(26, 15, 1, 4, Ir[0]); g.r(22, 24, 10, 1, Ir[1]); g.r(22, 26, 10, 1, Ir[1]);
    g.r(3, 3, 13, 12, Ar[2]); g.r(3, 3, 13, 1, Ar[4]); for (let j = 0; j < 3; j++) for (let i = 0; i < 3; i++) { g.r(5 + i * 4, 5 + j * 3, 2, 2, Ir[0]); g.p(5 + i * 4, 5 + j * 3, Ru[3], .5); } g.r(39, 8, 10, 10, Ar[2]); g.r(39, 8, 10, 1, Ar[4]);
    g.r(5, 17, 8, 9, Ar[1]); g.r(6, 26, 6, 12, Ir[3]); g.r(6, 26, 1, 12, Ir[4]); g.r(7, 38, 4, 3, Ir[1]); g.r(42, 19, 8, 9, Ar[1]); g.r(42, 28, 3, 13, Ir[3]); g.r(47, 28, 3, 13, Ir[2]); g.r(42, 21, 7, 3, Ru[3]); g.r(39, 0, 1, 8, Ir[4]); g.p(39, 0, rgb("#ff4a36"), 1); g.r(30, 21, 5, 2, V[5]); g.outline(dark); });
  make("wartable", 70, 44, g => { table(g, 1, 26, 68, 13); for (let y = 6; y < 27; y++) for (let x = 2; x < 68; x++) { const sk = (27 - y) * .25; if (x < 2 + sk || x > 67 - sk) continue; const q = fbm(x / 9, y / 5, 14), riv = Math.abs(x - 34 - Math.sin(y * .5) * 4) < 2.4; g.p(x, y, riv ? Sea[3] : ramp(Mo, .66 + (q - .5) * 1.2, x, y)); }
    for (const [x, y, w] of [[15, 13, 8], [52, 19, 9]]) disc(g, x, y, w, 4, (a, b, u, v) => ramp(Land, .75 - u * .3 - v * .35, a, b)); g.r(40, 8, 8, 6, St[4]); g.r(40, 8, 8, 1, St[5]); g.r(42, 10, 2, 2, dark); g.r(46, 6, 3, 8, St[3]);
    const u = (x, y, c) => { g.r(x, y, 2, 3, c); g.p(x, y - 1, V[5]); g.r(x - 1, y + 3, 4, 1, dark); }; for (const [x, y] of [[9, 20], [14, 21], [19, 19], [12, 16], [24, 22], [17, 11]]) u(x, y, rgb("#e2503c")); for (const [x, y] of [[44, 21], [49, 17], [54, 16], [58, 21], [51, 12], [60, 13]]) u(x, y, rgb("#4aa0f0"));
    for (const [x, y] of [[29, 22], [33, 24]]) { g.r(x, y, 4, 4, V[5]); g.p(x + 1, y + 1, dark); g.p(x + 2, y + 2, dark); } g.outline(dark); });
  make("assembler", 60, 54, g => { const Ye = R("#3a2a12", "#7a5a1c", "#c39a30", "#f0d060"); g.r(8, 8, 44, 32, Ir[2]); g.r(8, 8, 44, 2, Ir[4]); g.r(8, 38, 44, 3, Ir[0]); g.r(8, 8, 2, 32, Ir[3]); for (const x of [10, 47]) for (const y of [11, 34]) g.r(x, y, 2, 2, Br[3]); for (let x = 10; x < 50; x++) g.r(x, 30, 1, 3, (x >> 2) & 1 ? Ye[3] : Ir[0]);
    disc(g, 26, 20, 10, 9.5, Ir[0]); for (let a = 0; a < 8; a++) { const t = a * .785; g.r(26 + Math.cos(t) * 7.4 - 1, 20 + Math.sin(t) * 7 - 1, 3, 3, Ye[2]); } disc(g, 26, 20, 6.5, 6, ball(Ye)); disc(g, 26, 20, 2.2, 2.2, Ir[0]); g.r(40, 13, 8, 7, rgb("#0e2a22"), .7); g.r(41, 17, 1, 2, rgb("#48ff9a"), 1); g.r(43, 15, 1, 4, rgb("#48ff9a"), 1); g.r(45, 14, 1, 5, rgb("#48ff9a"), 1);
    for (const x of [13, 42]) { g.r(x, 0, 6, 9, Ir[3]); g.r(x, 0, 6, 2, Ir[4]); g.r(x + 5, 2, 1, 7, Ir[1]); } g.r(1, 42, 58, 9, Ye[1]); g.r(1, 42, 58, 1, Ye[3]); g.r(1, 50, 58, 2, Ye[0]); g.r(1, 43, 58, 6, Ir[1]); for (let i = 0; i < 8; i++) for (let k = 0; k < 3; k++) { g.p(5 + i * 7 + k, 45 - k + 1, Ye[2]); g.p(5 + i * 7 + k, 45 + k + 1, Ye[2]); }
    line(g, 53, 40, 57, 30, Ye[3]); line(g, 54, 40, 58, 30, Ye[2]); line(g, 57, 30, 52, 26, Ye[3]); g.outline(dark); });
  make("rocket", 38, 66, g => { const Wh = R("#4d5b6c", "#8d9aa3", "#cfd6cf", "#fffdf0"); for (let y = 2; y < 50; y++) { const w = y < 20 ? 8 * Math.sqrt((y - 1) / 19) : y > 42 ? 8 - (y - 42) * .25 : 8; for (let x = -w; x <= w; x++) g.p(19 + x, y, y < 11 ? ramp(Ru, .95 - (x + 8) / 18, x + 9, y) : ramp(Wh, .95 - (x + 8) / 17, x + 9, y)); }
    disc(g, 19, 22, 4, 4, Br[3]); disc(g, 19, 22, 2.8, 2.8, rgb("#8fe7ff"), .9); g.r(11, 33, 16, 2, Ru[3]); g.r(11, 36, 16, 1, Ru[2]); tri(g, [11, 34], [11, 49], [3, 54], Ru[3]); tri(g, [26, 34], [26, 49], [35, 54], Ru[2]); g.r(17, 38, 3, 14, Ru[4]); g.body(19, 50, [8, 9, 10, 11], Ir, .2, .9); g.r(4, 57, 30, 4, Ir[2]); g.r(4, 57, 30, 1, Ir[4]); g.r(7, 61, 4, 4, Ir[1]); g.r(27, 61, 4, 4, Ir[1]); g.r(13, 54, 12, 2, flame, 1); g.outline(dark); });
  make("gramophone", 46, 54, g => { for (let i = 0; i < 26; i++) { const t = i / 25, r = 3 + t * t * 15, cx = 20 + t * 7, cy = 30 - t * 14; disc(g, cx, cy, r * .72, r, (x, y, u, v) => ramp(Br, .72 - v * .45 + Math.cos(Math.atan2(v, u) * 8) * .1, x, y)); } disc(g, 28, 15, 9.5, 13, (x, y, u, v) => ramp(R("#1a0d10", "#4a2416", "#8a5420", "#d79a3a"), Math.hypot(u, v) * .9, x, y)); disc(g, 28, 15, 2.5, 4, dark);
    line(g, 20, 30, 16, 36, Br[3]); line(g, 21, 30, 17, 36, Br[2]); disc(g, 19, 38, 16, 3.5, Ir[0]); disc(g, 19, 37.5, 4, 1.2, Ru[3]); g.r(4, 40, 32, 10, Wd[3]); g.r(4, 40, 32, 1, Wd[5]); g.r(4, 49, 32, 3, Wd[1]); g.r(8, 43, 24, 4, Wd[2]); g.r(18, 44, 4, 2, Br[4]); g.r(36, 44, 5, 1, Ir[4]); g.r(40, 44, 1, 5, Ir[4]); g.outline(dark); });
  make("note", 6, 9, g => { g.r(4, 0, 1, 7, [255, 255, 255], 1); g.r(5, 1, 1, 3, [255, 255, 255], 1); g.r(1, 6, 4, 3, [255, 255, 255], 1); });
  // the world, turning
  for (let f = 0; f < 12; f++) make("globe" + f, 42, 52, g => { disc(g, 20, 20, 15, 15, (x, y, u, v) => { const lon = Math.asin(clamp(u / Math.sqrt(1 - v * v + 1e-6), -1, 1)) + f * 6.283 / 12, q = fbm(Math.cos(lon) * 1.7 + 7, Math.sin(lon) * 1.7 + v * 2.1 + 5, 3), lit = .7 - u * .35 - v * .35; return Math.abs(v) > .86 ? ramp(Bo, lit + .3, x, y) : q > .52 ? ramp(Land, lit + (q - .52) * 1.4, x, y) : ramp(Sea, lit * .9, x, y); }, .28);
    for (let a = -2.2; a < 1.5; a += .03) { g.p(20 + Math.cos(a) * 17.5, 20 + Math.sin(a) * 17.5, Br[a < -.8 ? 4 : 3]); g.p(20 + Math.cos(a) * 18.4, 20 + Math.sin(a) * 18.4, Br[2]); } g.r(9, 3, 3, 3, Br[4]); g.r(19, 37, 3, 6, Br[3]); g.body(20, 43, [8, 12, 18, 24, 26, 26], Wd, .15, .9); g.r(8, 45, 24, 1, Br[4]); g.outline(dark); });
  // a world that came apart, held where it broke
  make("shatter", 50, 58, g => { const Ro = R("#1c1830", "#3a3357", "#6a5f86", "#a99cb8", "#e6d8d8"); disc(g, 25, 24, 9, 9, (x, y, u, v) => ramp(R("#7a1f6a", "#e0459a", "#ffb0d8", "#ffffff"), 1.1 - Math.hypot(u, v), x, y), 1); disc(g, 25, 24, 20, 20, (x, y, u, v) => { const a = Math.atan2(v, u), crack = Math.abs(((a + 3.5 + Math.sin(Math.hypot(u, v) * 7) * .18) * 5 / 6.283) % 1 - .5) < .06 / (Math.hypot(u, v) + .15); return Math.hypot(u, v) < .4 || crack || (u > .25 && v < -.35) ? null : ramp(Ro, .68 - u * .35 - v * .35 + (fbm(x / 4, y / 4, 8) - .5) * .5, x, y); });
    for (const [x, y, s] of [[40, 5, 4], [45, 12, 3], [36, 2, 2]]) tri(g, [x - s, y + s], [x + s, y + 1], [x, y - s], Ro[3]); g.body(25, 48, [10, 14, 20, 24, 26, 26, 28, 28], St, .15, .9); g.r(12, 50, 26, 1, St[5]); g.outline(dark); });
  make("mannequin", 34, 56, g => { const Hd = R("#1b1c26", "#33364a", "#545a78", "#8f97b8"); disc(g, 17, 9, 5, 6, ball(Bo)); g.r(11, 3, 12, 4, Ru[3]); g.r(11, 3, 12, 1, Ru[4]); g.r(21, 6, 6, 2, Ru[2]); g.r(15, 14, 4, 3, Bo[2]); g.body(17, 16, [12, 18, 20, 22, 22, 22, 22, 21, 21, 21, 21, 21, 21, 21, 20], Hd, .1, .95); g.r(5, 20, 4, 12, Hd[2]); g.r(25, 20, 4, 12, Hd[1]); g.r(16, 18, 1, 13, V[4]); g.r(9, 23, 6, 4, flame, .4); g.r(20, 25, 4, 1, V[5]); disc(g, 17, 17, 6, 2.5, Hd[1]);
    g.r(10, 31, 6, 14, rgb("#5d6b52")); g.r(18, 31, 6, 14, rgb("#48543f")); g.r(8, 36, 3, 5, rgb("#6d7c60")); g.r(8, 45, 8, 4, V[5]); g.r(18, 45, 8, 4, V[4]); g.r(8, 48, 8, 1, Ru[3]); g.r(18, 48, 8, 1, Ru[3]); g.body(17, 50, [26, 30, 30, 28], St, .2, .9); g.outline(dark); });
  // things still to do, pinned where you cannot miss them
  make("board", 54, 50, g => { g.r(4, 38, 4, 11, Wd[2]); g.r(46, 38, 4, 11, Wd[1]); g.r(1, 2, 52, 36, Wd[4]); g.r(1, 2, 52, 1, Wd[5]); g.r(1, 37, 52, 1, Wd[1]); for (let y = 5; y < 35; y++) for (let x = 4; x < 50; x++) g.p(x, y, ramp(R("#6b4526", "#9a6a3a", "#b98a50"), .5 + (hash(x, y, 2) - .5) * .8, x, y));
    [[7, 7, 10, 12, V[5]], [20, 6, 12, 9, rgb("#ffe08a")], [36, 8, 11, 13, V[4]], [6, 22, 13, 10, rgb("#a9e0d2")], [22, 18, 10, 14, V[5]], [35, 24, 12, 9, rgb("#ffb0a0")]].forEach(([x, y, w, h, c], n) => { g.r(x + 1, y + 1, w, h, Wd[1]); g.r(x, y, w, h, c); for (let j = 3; j < h - 1; j += 2) { g.p(x + 1, y + j, n & 1 ? Ru[2] : Mo[3]); g.r(x + 3, y + j, w - 4 - hash(n, j) * 3, 1, V[1]); } g.r(x + (w >> 1), y - 1, 2, 2, Ru[3], .4); });
    line(g, 12, 6, 26, 17, Ru[3]); line(g, 27, 17, 41, 7, Ru[3]); g.outline(dark); });
  make("jar", 34, 46, g => { g.r(9, 1, 16, 5, Wd[4]); g.r(9, 1, 16, 1, Wd[5]); g.r(8, 6, 18, 2, Br[3]); for (let y = 8; y < 38; y++) { const w = y < 13 ? 8 + (y - 8) : 13; for (let x = -w; x < w; x++) { const e = Math.min(x + w, w - 1 - x); g.p(17 + x, y, e < 1 ? Sea[4] : e < 2 ? Sea[2] : y > 33 ? Mo[2 + (hash(x, y) > .5)] : ramp(R("#0d1a2c", "#16304a", "#24506a"), y / 50 + (x + w) / 90, x + 14, y), e < 2 ? .2 : .12); } } g.r(8, 14, 2, 14, rgb("#dff6ee"), .5); g.r(8, 30, 1, 3, rgb("#dff6ee"), .4);
    g.body(17, 38, [24, 28, 28, 26, 24, 26, 28], Wd, .15, .9); g.r(3, 39, 28, 1, Br[4]); g.outline(dark); });
  make("sword", 42, 56, g => { const Sw = R("#4d6a86", "#8fb4c8", "#dff2f2", "#ffffff"); for (let y = 34; y < 54; y++) { const w = 9 + (y - 34) * .55 + (vnoise(y / 3, 2, 5) - .5) * 4; for (let x = -w; x <= w; x++) g.p(21 + x, y, ramp(St, .82 - (x + w) / (w * 2.4) + (fbm(x / 4 + 9, y / 3, 6) - .5) * .6, x + 20, y)); } for (let i = 0; i < 26; i++) { const x = 6 + hash(i, 5) * 30, y = 42 + hash(i, 6) * 12; if (g.has(x, y)) g.p(x, y, Mo[4 + (i & 1)]); }
    for (let y = 14; y < 38; y++) { g.r(19, y, 2, 1, Sw[3], .35); g.r(21, y, 2, 1, Sw[1], .2); g.p(20, y, Sw[2], .3); } g.r(13, 12, 16, 2, Br[4]); g.r(13, 13, 16, 1, Br[2]); g.r(12, 11, 2, 4, Br[3]); g.r(28, 11, 2, 4, Br[3]); g.r(19, 4, 4, 8, Ru[2]); for (let y = 5; y < 12; y += 2) g.r(19, y, 4, 1, Ru[3]); disc(g, 21, 3, 3, 3, ball(Br)); g.p(21, 3, rgb("#ff4a36"), 1); g.outline(dark); });
  make("drawers", 48, 46, g => { g.r(2, 3, 44, 40, Wd[2]); g.r(2, 3, 44, 2, Wd[5]); g.r(2, 3, 1, 40, Wd[4]); g.r(45, 5, 1, 38, Wd[0]); g.r(4, 43, 5, 3, Wd[1]); g.r(39, 43, 5, 3, Wd[1]); for (let j = 0; j < 4; j++) for (let i = 0; i < 4; i++) { const x = 5 + i * 10, y = 7 + j * 9; g.r(x, y, 9, 8, Wd[0]); g.r(x, y, 8, 7, Wd[4]); g.r(x, y, 8, 1, Wd[5]); g.r(x + 2, y + 2, 4, 2, V[5]); g.p(x + 4, y + 5, Br[4]); }
    g.r(14, 25, 11, 9, Wd[0]); g.r(13, 28, 12, 9, Wd[4]); g.r(13, 28, 12, 1, Wd[5]); g.r(17, 31, 4, 2, V[5]); g.p(19, 34, Br[4]); for (const [x, c] of [[15, "#48ff9a"], [18, "#ff4a36"], [21, "#5fd0ff"]]) { g.r(x, 23, 2, 4, rgb(c), .8); g.r(x, 27, 1, 1, Ir[4]); } g.r(30, 0, 12, 3, rgb("#1f7a4a")); g.r(32, 0, 3, 2, Ir[0]); g.p(38, 1, Br[4]); g.p(40, 1, Br[4]); g.outline(dark); });
  // glyphs
  FONT.forEach((bits, i) => make("ch" + i, 5, 8, g => bits.forEach((b, x) => { for (let y = 0; y < 8; y++) if (b >> y & 1) g.p(x, y, [255, 255, 255], 1); })));
  make("corners", 34, 34, g => { for (const x of [2, 22]) for (const y of [2, 29]) g.r(x, y, 10, 3, [255, 255, 255], 1); for (const x of [2, 29]) for (const y of [2, 22]) g.r(x, y, 3, 10, [255, 255, 255], 1); g.outline([8, 6, 10]); });
  // a sign for each element, for eyes that cannot go by the color
  Object.entries({ fire: "#..#..#|#..#..#|##.#.##|#######|#######|.#####.|..###..", water: "...#...|..###..|..###..|.#####.|.#.###.|.#..##.|..###..", charge: "....##.|...##..|..##...|.#####.|...##..|..##...|.##....", ice: "#..#..#|.#.#.#.|..###..|#######|..###..|.#.#.#.|#..#..#", acid: ".##....|#..#...|#..#.#.|.##....|....##.|.#.#..#|....##.", light: "...#...|..###..|.##.##.|##...##|.##.##.|..###..|...#..." })
    .forEach(([e, rows]) => make("sign" + e, 9, 9, g => { rows.split("|").forEach((r, y) => [...r].forEach((d, x) => d === "#" && g.r(1 + x, 1 + y, 1, 1, [255, 255, 255], 1))); g.outline([8, 6, 10]); }));
  for (let d = 0; d < 10; d++) make("n" + d, 12, 18, g => { FONT[16 + d].forEach((b, x) => { for (let y = 0; y < 8; y++) if (b >> y & 1) g.r(1 + x * 2, 1 + y * 2, 2, 2, [255, 255, 255], 1); }); g.outline([8, 6, 10]); });
  make("dot", 1, 1, g => g.p(0, 0, [255, 255, 255], 1));
  furnishAtlas(make, tri); for (const more of MORE.sprites) more(make, tri, { dark, flame, hot, S });
  if (cy + rowH > ATLAS) throw Error("the atlas is full");
  return { A, E, S };
}
