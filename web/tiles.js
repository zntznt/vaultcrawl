"use strict";
// The tilesets. A game tile is 32 pixels each way, and every piece of ground, wall and growth is cut to it: painted once, on a tile,
// and laid down wherever the map asks for it. A tile's own middle is at 32x + 8, so its left edge is at 32x - 8.
//
// TILES[country] = { ground: [three neighbourhoods, each a list of tiles, the first few plain], road: [three, laid over the ground],
// wall: [three], cap: ramp, trim: ramp, solid: [three lists of what stands in the way], low: [three lists of what you can step over] }
const CELL = 32, TILES = {}, cellOf = v => (v + 8) >> 5, edgeOf = c => c * CELL - 8;
const tile = f => { const c = new Uint8ClampedArray(CELL * CELL * 3), h = new Float32Array(CELL * CELL), g = new Float32Array(CELL * CELL);
  for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) { const [q, b = 1, k = 0] = f(x, y), i = y * CELL + x; c.set(q, i * 3); h[i] = b; g[i] = k; } return { c, h, g }; };
const set = (n, f) => Array.from({ length: n }, (_, v) => tile((x, y) => f(x, y, v)));
// noise that comes out the same at the edge of every tile, whichever of them it is, so that any two of them join
const weave = (x, y, s, v = 0, step = 8) => { const n = CELL / step, i = Math.floor(x / step), j = Math.floor(y / step), a = smooth(0, 1, x / step - i), b = smooth(0, 1, y / step - j);
  const p = (i, j) => { i %= n; j %= n; return hash(i, j, s + (i && j ? v * 7 : 0)); }; return lerp(lerp(p(i, j), p(i + 1, j), a), lerp(p(i, j + 1), p(i + 1, j + 1), a), b); };
const grain = (x, y, s, v) => weave(x, y, s, v) * .6 + weave(x, y, s + 1, v, 4) * .4;

// ---- how a tile joins the ones round it. like(i, j) says whether the neighbour that way is the same thing. Each quarter of the tile looks at
// its own two sides and its corner, which makes the forty seven pieces of a set. Returns how deep inside the shape a pixel is: under 0 is outside
const joined = like => { const n = [[0, -1], [1, 0], [0, 1], [-1, 0], [1, -1], [1, 1], [-1, 1], [-1, -1]].map(([i, j]) => like(i, j));
  return (x, y, inset = 4) => { const W = x < 16, N = y < 16, a = W ? n[3] : n[1], b = N ? n[0] : n[2], d = n[N ? W ? 7 : 4 : W ? 6 : 5], ex = W ? x : 31 - x, ey = N ? y : 31 - y;
    if (a && b) return d ? 16 : Math.max(ex, ey) - inset; if (a) return ey - inset; if (b) return ex - inset; return Math.min(ex, ey, (ex + ey) * .8 - 2) - inset; }; };

// ---- laying them
const cellIs = (x, y) => { const k = y * CW + x; return x < 0 || y < 0 || x >= CW || y >= CH ? 0 : isWall(x, y) ? 1 : WILD.has(k) ? 2 : 3; };      // wall, growth, open
const PAVED = new Set(), ROOMED = new Map();
function survey() { S.places.forEach((p, i) => p.cells.forEach(([x, y]) => ROOMED.set(y * CW + x, i + 1)));
  const pave = (x, y) => { if (cellIs(x, y) === 3) PAVED.add(y * CW + x); }; for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) if (S.rows[y][x] === "░") pave(x, y);
  for (const r of roads) { let was = null; for (let s = 0; s <= r.len; s += 6) { const [x, y] = along(r, s).map(cellOf); if (was && x !== was[0] && y !== was[1]) pave(was[0], y); pave(x, y); was = [x, y]; } } }
function layTiles(L) { survey(); const set = TILES[HERE.biome], once = (x, y) => [tileX(2 * x) >> 1, tileY(2 * y) >> 1], q = (x, y) => quarterAt(2 * x * T, 2 * y * T);
  const from = (l, x, y, s) => { const r = hash(x, y, s), plain = l.plain || Math.min(3, l.length); return l[r < .84 || l.length === plain ? r * 97 % plain | 0 : plain + (r * 613 % (l.length - plain) | 0)]; };
  for (let cy = 0; cy <= CH; cy++) for (let cx = 0; cx <= CW; cx++) { const [x, y] = once(cx, cy), what = cellIs(x, y); if (!what) continue;
    const mine = q(x, y), room = ROOMED.get(y * CW + x), road = PAVED.has(y * CW + x), under = from(set.ground[0], x, y, 1), own = mine ? from(set.ground[mine], x, y, 2) : null, ownIn = mine ? joined((i, j) => q(x + i, y + j) === mine) : null;
    const style = room && M.floors[room - 1], floor = room ? from(FLOORS[style] || set.ground[mine], x, y, 3) : null, floorIn = room ? joined((i, j) => ROOMED.get((y + j) * CW + x + i) === room || cellIs(x + i, y + j) === 1) : null;
    const way = road ? set.road[mine] : null, top = way ? from(way, x, y, 4) : null, topIn = way ? joined((i, j) => PAVED.has((y + j) * CW + x + i)) : null, shade = cellIs(x, y - 1) === 1, sides = [cellIs(x - 1, y) === 1, cellIs(x + 1, y) === 1];
    for (let v = 0; v < CELL; v++) for (let u = 0; u < CELL; u++) { const X = edgeOf(cx) + u, Y = edgeOf(cy) + v; if (X < 0 || Y < 0 || X >= PW || Y >= PH) continue;
      let t = under, k = 1, d; if (own && (d = ownIn(u, v, 3 + (hash(u >> 1, v >> 1, 5) * 3 | 0))) >= 0) { t = own; if (d < 1) k = .7; }
      if (floor) { d = floorIn(u, v, 0); t = floor; if (d < 3) k = d < 1 ? .45 : d < 2 ? 1.5 : .8; }
      if (top && (d = topIn(u, v, way.inset ?? 4)) >= 0) { t = top; k = way.edge ? way.edge(d, u, v) : d < 1 ? .5 : 1; if (Array.isArray(k)) { L.put(X, Y + PAD, k, 1); continue; } } else if (top && d > -2) k *= .6;
      if (shade && v < 7) k *= v < 3 ? .42 : v < 5 || (u + v) & 1 ? .62 : .8; if (sides[0] && u < 3 || sides[1] && u > 28) k *= .7;
      const i = v * CELL + u, c = [t.c[i * 3] * k, t.c[i * 3 + 1] * k, t.c[i * 3 + 2] * k].map(v => Math.min(255, v)), R1 = t.h[v * CELL + Math.min(31, u + 1)] - t.h[v * CELL + Math.max(0, u - 1)], D1 = t.h[Math.min(31, v + 1) * CELL + u] - t.h[Math.max(0, v - 1) * CELL + u];
      L.put(X, Y + PAD, c, 0, clamp(-R1 * .16, -.7, .7), clamp(-D1 * .16, -.7, .7)); if (t.g[i]) L.glow(X, Y + PAD, c, t.g[i]); } } }
// a wall with open ground to the south shows its face; any other shows its top. Both fill the tile, and neither hides the ground behind
function layWalls(L) { const set = TILES[HERE.biome]; for (let cy = 0; cy < CH; cy++) for (let cx = 0; cx < CW; cx++) { if (cellIs(cx, cy) !== 1) continue; const x = tileX(2 * cx) >> 1, y = tileY(2 * cy) >> 1, w = (i, j) => { const k = cellIs(x + i, y + j); return k === 1 || !k; }, mine = quarterAt(2 * x * T, 2 * (y + 1) * T);
  const face = !w(0, 1), lone = !face && [-1, 0, 1].every(i => [-1, 0, 1].every(j => w(i, j) )), into = joined((i, j) => w(i, j) && (j < 1 || !(!w(i, j + 1)) || i === 0)), kind = set.wall[mine], n = hash(x, y, 9);
  for (let v = 0; v < CELL; v++) for (let u = 0; u < CELL; u++) { const X = edgeOf(cx) + u, Y = edgeOf(cy) + v, up = 31 - v; if (X < 0 || Y < 0 || X >= PW || Y >= PH) continue;
    if (lone) { L.put(X, Y + PAD, [9, 8, 14], CELL); continue; }
    if (!face) { const d = into(u, v, 0), c = d < 1 ? set.trim[1] : d < 3 ? ramp(set.trim, .8, u, v) : d < 4 ? set.cap[0] : ramp(set.cap, .3 + (grain(u, v, 60, n * 9 | 0) - .5) * .5, u, v); L.put(X, Y + PAD, c, CELL, 0, d < 3 ? -.3 : 0); continue; }
    const end = !w(-1, 0) && u < 3 ? 1 : !w(1, 0) && u > 28 ? -1 : 0, [c, turn = 0, lit = 0] = up > 28 ? [ramp(set.trim, up === 31 ? .9 : up === 29 ? .2 : .6, u, v)] : end ? [ramp(set.cap, end > 0 ? .95 : .5, u, v), end * -.5] : kind(u, up, n * 1e4 | 0);
    L.put(X, Y + PAD, up < 2 ? c.map(v => v * .55) : c, up, turn, .92); if (lit) L.glow(X, Y + PAD, c, lit); } } }
// what the note says, cut into the floor: a letter to a quarter of a tile, two lines to a tile
function writeTiles(L) { S.places.forEach((p, n) => { if (!p.text) return; const words = p.text.split(/\s+/); let w = 0; const rows = [...new Set(p.cells.map(c => c[1]))].sort((a, b) => a - b).slice(1);
  for (const y of rows) for (const half of [0, 1]) { const xs = p.cells.filter(c => c[1] === y && cellIs(...c) === 3 && !PAVED.has(c[1] * CW + c[0])).map(c => c[0]).sort((a, b) => a - b); let a = 0; while (a < xs.length) { let b = a; while (xs[b + 1] === xs[b] + 1) b++; const cols = (b - a + 1) * 4 - 2; let line = "";
    if (cols > 9) while (w < words.length && (line + words[w]).length <= cols) line += words[w++] + " "; line = line.trimEnd(); const x0 = edgeOf(xs[a]) + 8 * (((b - a + 1) * 4 - line.length) >> 1);
    [...line].forEach((ch, i) => glyphOf(ch).forEach((bits, gx) => { for (let gy = 0; gy < 8; gy++) if (bits >> gy & 1) { const X = x0 + i * 8 + 1 + gx, Y = edgeOf(y) + half * 16 + 4 + gy + PAD, k = (Y * L.w + X) * 4; L.ink(X, Y, 255); for (let q = 0; q < 3; q++) L.a[k + q] *= .5; } })); a = b + 1; } } }); }

// ---- floors any country may have in its rooms
const FLOORS = {
  wood: set(5, (x, y, v) => { const r = y >> 3, off = [0, 20, 8, 28][r], joint = y % 8 === 7 || x === off, t = hash(r, x < off ? 0 : 1, 30 + v); return [joint ? PAL.wood[1] : ramp(PAL.wood, .34 + t * .16 + (hash(x >> 2, y, 31 + v) > .8 ? .1 : 0) + (y % 8 === 0 ? .1 : 0), x, y), joint ? 0 : 2]; }),
  parchment: set(4, (x, y, v) => { const t = hash(x >> 4, y >> 4, 32 + v), j = x % 16 === 15 || y % 16 === 15; return [j ? PAL.vellum[0] : ramp(PAL.vellum, .2 + t * .1 + (x % 16 === 0 || y % 16 === 0 ? .12 : 0) + (grain(x, y, 33, v) - .5) * .2, x, y), j ? .4 : 2]; }),
  marble: set(4, (x, y, v) => { const d = ((x >> 4) + (y >> 4)) & 1, j = x % 16 === 15 || y % 16 === 15, vein = Math.abs(grain(x, y, 34, v) - .5) < .03; return [j ? PAL.marble[0] : ramp(PAL.marble, .22 + d * .2 + (vein ? .2 : 0) + (x % 16 === 0 || y % 16 === 0 ? .1 : 0), x, y), j ? .8 : 2]; }),
  iron: set(4, (x, y, v) => { const j = x === 31 || y === 31, r = (x === 4 || x === 26) && (y === 4 || y === 26), tread = ((x + y) >> 2 & 1) ^ ((x - y + 32) >> 2 & 1); return [j ? PAL.iron[0] : r ? PAL.brass[3] : ramp(PAL.iron, .34 + (x === 0 || y === 0 ? .2 : 0) + (v === 3 && tread ? .14 : 0) + (grain(x, y, 35, v) - .5) * .24, x, y), j ? 0 : r ? 3 : 1.7]; }),
  bone: set(4, (x, y, v) => { const j = x % 8 === 7 || y % 8 === 7, t = hash(x >> 3, y >> 3, 36 + v); return [j ? PAL.bone[0] : ramp(PAL.bone, .1 + t * .2 + (x % 8 === 0 || y % 8 === 0 ? .08 : 0), x, y), j ? .5 : 1.6 + t]; }),
};

// a piece of furniture goes to the tile it is nearest to: into the wall if it belongs to the wall, or else on the floor, if it is low and nothing is there
const squared = (o, taken) => { const k = cellOf(o.x), n = o.wall ? (Math.floor(o.y / T) - 1) >> 1 : cellOf(o.y + 6), wide = o.w > 38, key = n * CW + k; if (taken.has(key) || wide && taken.has(key + 1) || cellIs(k, n) !== (o.wall ? 1 : 3) || wide && cellIs(k + 1, n) !== (o.wall ? 1 : 3) || !o.wall && (o.h > 36 || PAVED.has(key))) return null; taken.add(key); if (wide) taken.add(key + 1);
  return { ...o, x: 32 * k + 8 + (wide ? 16 : 0), y: 32 * n + 24 + (o.wall ? .5 : 0), z: o.z ? 6 : 0 }; };

// ================================================================ the archive
{ const Wd = PAL.wood, V = PAL.vellum, Br = PAL.brass, Bo = PAL.bone, Lf = TONE.leaf, dark = INKED, RED = R("#2a0c12", "#5a1a1e", "#93302c", "#cf5a40"), GREEN = R("#0c2a20", "#145a3c", "#2f9a5c", "#8fe08a", "#e6ffc0");
  const LEAVES = Array.from({ length: 9 }, (_, v) => Array.from({ length: v < 4 ? [9, 5, 12, 3][v] : 4 }, (_, i) => [4 + hash(i, v, 40) * 24, 4 + hash(i, v, 41) * 24, hash(i, v, 42) > .5 ? 1 : -1, .5 + hash(i, v, 43) * .4]));
  // trodden earth, and single leaves lying on it
  const litter = (x, y, v) => { for (const [X, Y, d, k] of LEAVES[v]) { const a = x - X, b = y - Y, u = a + b * d, w = a - b * d; if (Math.abs(u) < 4 && Math.abs(w) < 2) return [ramp(Lf, w > 0 ? k - .16 : k, 0, 0), 2]; if (Math.abs(u - 1) < 4 && Math.abs(w + 2) < 2) return [Lf[0], 0]; } return [Lf[hash(x >> 1, y >> 1, 44) > .86 ? 2 : 1], 1]; }, page = (x, y, X, Y, w, h, lean = 0) => { const u = x - X - ((y - Y) * lean | 0), q = y - Y; return u >= 0 && q >= 0 && u < w && q < h ? [ramp(V, u === 0 || q === 0 ? .96 : q % 3 === 2 && u > 1 && u < w - 3 && hash(u >> 1, q, 42) > .3 ? .44 : .74 - u / 60, x, y), 2.4] : null; };
  const boards = (x, y, v) => { const d = ((x >> 4) + (y >> 4)) & 1, a = d ? y : x, b = d ? x : y, j = a % 4 === 3 || b % 16 === 15, t = hash(a >> 2, (b >> 4) * 2 + d, 43 + v), gone = v === 4 && a >> 2 === 5 && b < 16; return gone ? [Wd[0], 0] : [j ? Wd[1] : ramp(Wd, .36 + t * .18 + d * .06, x, y), j ? .4 : 2]; };
  const sheet = (x, y, v) => { const e = Math.min(x, y, 31 - x, 31 - y), word = y % 6 < 3 && y > 4 && y < 28 && x > 4 && x < 28 - hash(y / 6 | 0, v, 44) * 12 && hash(x >> 2, y / 6 | 0, 45 + v) > .22, fold = v === 3 && x + y > 50; return [!e ? Lf[1] : fold ? ramp(V, x + y > 52 ? .5 : .2, x, y) : ramp(V, (e === 1 ? .62 : .46) - (word ? .2 : 0) + (grain(x, y, 46, v) - .5) * .18, x, y), e ? 1.6 : 0]; };
  const carpet = Object.assign(set(3, (x, y, v) => { const d = Math.abs(x % 16 - 7.5) + Math.abs(y % 16 - 7.5), worn = grain(x, y, 47, v) > .72; return [worn ? ramp(Lf, .3, x, y) : ramp(RED, d > 6 && d < 8 ? .86 : d < 2 ? .95 : .52 + (y & 1) * .06, x, y), 1.6]; }), { inset: 3, edge: (d, x, y) => d < 1 ? dark : d < 3 ? ramp(Br, .7 + ((x + y) & 1) * .1, x, y) : d < 4 ? RED[0] : 1 });
  const cobble = Object.assign(set(4, (x, y, v) => { const r = y >> 3, o = r & 1 ? 5 : 0, i = ((x + o) % 32) / 11 | 0, a = ((x + o) % 32) - i * 11, b = y % 8, j = a > 9 || b > 6 || (a + b < 1) || (a > 8 && b > 5), t = hash(i, r, 48 + v); return [j ? PAL.stone[0] : ramp(PAL.stone, .34 + t * .26 + (b < 1 || a < 1 ? .16 : 0) - (b > 5 ? .1 : 0), x, y), j ? 0 : 2]; }), { inset: 4 });
  const flags = Object.assign(set(3, (x, y, v) => { const j = x % 16 === 15 || y % 16 === 15, t = hash(x >> 4, y >> 4, 49 + v); return [j ? Lf[0] : ramp(V, .3 + t * .14 + (x % 16 === 0 || y % 16 === 0 ? .14 : 0), x, y), j ? 0 : 2]; }), { inset: 3 });
  const books = (x, h, n, lo, room) => { let a = 0, i = 0; while (a < 30) { const w = 3 + (hash(i, n, 50 + lo) * 3 | 0), t = room - 1 - (hash(i, n, 51 + lo) * 4 | 0), u = x - 1 - a; if (u < 0) return Wd[1]; if (u < w) { if (h - lo > t || hash(i, n, 52 + lo) > .93) return dark; const c = BOOKS[hash(i, n, 53 + lo) * BOOKS.length | 0], q = h - lo; return (q === 2 || q === t - 1) && hash(i, n, 54) > .5 ? Br[3] : c.map(v => Math.min(255, v * (u === 0 ? 1.35 : u === w - 1 ? .6 : 1))); } a += w; i++; } return dark; };
  TILES.archive = { trim: Br, cap: Wd,
    ground: [Object.assign(set(9, (x, y, v) => v === 4 && page(x, y, 7, 9, 14, 11, .2) || v === 5 && page(x, y, 12, 5, 11, 15, -.15) || v === 6 && (page(x, y, 4, 15, 12, 9) || page(x, y, 15, 7, 12, 14, .1)) || v === 7 && page(x, y, 9, 13, 16, 8, .4) || litter(x, y, v)), { plain: 4 }), Object.assign(set(5, boards), { plain: 4 }), Object.assign(set(5, sheet), { plain: 3 })],
    road: [cobble, carpet, flags],
    wall: [(x, h, n) => [h < 3 ? Wd[3] : h === 15 || h === 16 ? Wd[h === 16 ? 5 : 2] : books(x, h, n, h < 15 ? 3 : 17, 12)],
      (x, h, n) => { const a = x % 8, b = (h + 4) % 8, k = a > 2 && a < 5 && b === 3; return [!a || !b ? Wd[0] : k ? Br[4] : a === 1 || b === 7 ? Wd[5] : a > 2 && a < 6 && b === 5 ? V[4] : ramp(Wd, .5 + hash(x >> 3, (h + 4) >> 3, n) * .16, x, h)]; },
      (x, h, n) => { const r = h >> 3, o = r & 1 ? 8 : 0, X = (x + o) % 32, a = X % 16, b = h % 8; return [!a || !b ? Wd[0] : a > 6 && a < 9 ? RED[2] : ramp(V, .34 + hash(X >> 4, r, n) * .24 + (b & 1) * .12 + (b === 7 ? .16 : 0), x, h)]; }],
    solid: [["tshelf", "tfold", "ttower", "tclock"], ["tshelf", "tcabinet", "tclock", "tlamp"], ["tfold", "tcabinet", "ttower", "tworld"]],
    low: [["tbooks", "tsheets", "tbook"], ["tbooks", "tcandles", "tchair"], ["tsheets", "tink", "tbook"]] };
  // what stands in the way: 32 wide, 32 or 64 tall. `run`: pictures 0 to 3 are for standing alone, at the left end, in the middle and at the right end of a row
  const T4 = (n, tall, looks, draw, o) => Thing(n, 32, tall ? 64 : 32, looks, draw, { rim: .2, ...o });
  const case_ = (g, f) => { const L = f === 0 || f === 1, Q = f === 0 || f === 3; g.face(0, 4, 32, 58, Wd, .5, { dx: .1 }); g.r(0, 2, 32, 3, Wd[5]); g.r(0, 2, 32, 1, Br[4]); g.r(0, 5, 32, 1, Wd[1]); g.r(0, 60, 32, 3, Wd[3]); const a = L ? 3 : 0, b = Q ? 29 : 32; if (L) g.r(2, 5, 1, 55, Wd[1]); if (Q) g.r(29, 5, 1, 55, Wd[1]); return [a, b]; };
  T4("tshelf", 1, 8, (g, i) => { const [a, b] = case_(g, i & 3); for (let k = 0; k < 4; k++) { const y = 7 + k * 13; g.r(a, y, b - a, 12, dark); g.books(a, y, b - a, 11, i * 9 + k, .1); g.r(a, y + 12, b - a, 1, Wd[4]); } if (i > 3) { g.r(a + 8, 33, 12, 12, dark); g.ball(a + 14, 40, 4, 4, Bo); g.r(a + 12, 43, 5, 2, Bo[3]); } }, { run: 4 });
  T4("tcabinet", 1, 4, (g, f) => { const [a, b] = case_(g, f); for (let j = 0; j < 6; j++) for (let x = 0; x < 32; x += 8) { const l = Math.max(a, x), r = Math.min(b, x + 8); g.r(l, 8 + j * 9, r - l, 8, Wd[0]); g.face(l, 8 + j * 9, r - l - 1, 7, Wd, .66); if (r - l > 5) { g.r(l + 2, 10 + j * 9, 3, 2, V[4]); g.p(l + 3, 13 + j * 9, Br[4]); } } }, { run: 4 });
  T4("tfold", 1, 2, (g, s) => { g.r(14, 50, 4, 13, Wd[2]); g.r(14, 50, 1, 13, Wd[4]); [[1, 9], [13, 12], [26, 14.5], [39, 15.5]].forEach(([y, w], i) => { const m = 16 + (i & 1 ? 1 : -1) * (s ? -1 : 1), h = 16; g.poly([[m, y], [16 - w, y + h], [m, y + h - 4]], (a, b) => ramp(V, .96 - (b - y) / 70, a, b)); g.poly([[m, y], [m, y + h - 4], [16 + w, y + h]], (a, b) => ramp(V, .5 - (b - y) / 60, a, b)); for (let q = 7; q < h - 2; q += 3) g.line(16 - w * q / h + 3, y + q, m - 2, y + q - 2, V[2]); }); });
  T4("ttower", 1, 3, (g, s) => { let y = 63, n = 0; while (y > 10 + s * 7) { const h = 4 + (hash(n, s, 2) * 3 | 0), w = 28 - (63 - y) * .14 - hash(n, s, 1) * 5, x = Math.round(16 - w / 2 + Math.sin(n * .8 + s) * 2), c = BOOKS[hash(n, s, 4) * BOOKS.length | 0]; y -= h; g.r(x, y, w, h, c.map(v => v * .75)); g.r(x, y, w, 1, c.map(v => Math.min(255, v * 1.4))); g.r(x, y + h - 1, w, 1, dark); g.r(x + w - 4, y + 1, 3, h - 2, V[4]); if (hash(n, s, 5) > .6) g.r(x + 4, y + 1, 2, h - 2, Br[3]); n++; } if (!s) g.candle(14, y, 5); });
  T4("tclock", 1, 4, (g, f) => { g.poly([[2, 14], [16, 2], [30, 14]], (x, y) => ramp(Wd, .85 - x / 60, x, y)); g.face(4, 13, 24, 22, Wd, .68); g.ball(16, 24, 9, 9, Bo, { v: .85, flat: .3 }); g.ring(16, 24, 9, 9, 1.6, Br); for (let i = 0; i < 12; i++) g.p(16 + Math.cos(i * .5236) * 6.8, 24 + Math.sin(i * .5236) * 6.8, dark); g.line(16, 24, 16, 19, dark); g.line(16, 24, 20, 26, dark); g.face(7, 35, 18, 21, Wd, .5); g.r(9, 37, 14, 17, dark); const a = [-3, 0, 3, 0][f]; g.line(16, 37, 16 + a, 48, Br[3]); g.ball(16 + a, 49, 2.6, 2.6, Br, { glow: .2 }); g.face(3, 56, 26, 7, Wd, .72); }, { life: "tick", fps: 2 });
  T4("tlamp", 1, 1, g => { g.turned(16, 58, 63, t => 14 + t * 6, Br); g.r(15, 20, 2, 39, Br[3]); g.r(15, 20, 1, 39, Br[5] || Br[4]); g.poly([[8, 22], [12, 7], [21, 7], [25, 22]], (x, y) => ramp(GREEN, .55 + (y - 7) / 30 - (x - 8) / 70, x, y), .8); g.r(8, 22, 18, 1, GREEN[4], 1); g.r(14, 23, 5, 3, [255, 240, 190], 1.2); g.line(22, 23, 22, 29, Br[4]); }, { light: [[.7, 1, .6], 92, 30] });
  T4("tworld", 1, 4, (g, f) => { g.turned(16, 54, 63, t => 8 + t * 14, Wd); g.r(15, 44, 3, 11, Br[3]); g.ring(16, 30, 14, 14, 1.8, Br, { v: .7 }); g.ball(16, 30, 11.5, 11.5, R("#12314a", "#1f5a74", "#4a93a0", "#a6d8c8")); for (let y = 19; y < 42; y++) for (let x = 5; x < 28; x++) if (Math.hypot(x - 16, y - 30) < 11 && vnoise((x + f * 4) / 5.2, y / 4.6, 12) > .55) g.p(x, y, ramp(Lf, .95 - (x - 5) / 40, x, y)); }, { life: "turn", fps: 1 });
  // what you can step over: low, and clear of the middle of the tile's top
  T4("tbooks", 0, 4, (g, s) => { for (let i = 0, y = 29; i < 2 + (s & 1); i++, y -= 5) { const c = BOOKS[hash(i, s, 11) * BOOKS.length | 0], w = 18 - i * 3, x = 6 + (hash(i, s, 6) * 6 | 0) + (s > 1 ? 2 : 0); g.r(x, y - 4, w, 5, c.map(v => v * .75)); g.r(x, y - 4, w, 1, c.map(v => Math.min(255, v * 1.4))); g.r(x + w - 3, y - 3, 3, 3, V[4]); } });
  T4("tsheets", 0, 3, (g, s) => { for (let i = 0; i < 2 + s; i++) { const x = 3 + hash(i, s, 3) * 15 | 0, y = 8 + hash(i, s, 4) * 12 | 0; g.r(x, y, 11, 9, V[4 - (i & 1)]); g.r(x, y, 11, 1, V[5] || V[4]); g.lines(x + 2, y + 2, 7, 3, V[1], 2, i + s); } }, { flat: 1 });
  T4("tbook", 0, 1, g => { g.face(3, 24, 26, 5, [BOOKS[0], BOOKS[1], BOOKS[8]], .5); g.poly([[4, 25], [6, 17], [16, 20], [16, 27]], (x, y) => ramp(V, .96, x, y), .1); g.poly([[28, 25], [26, 17], [16, 20], [16, 27]], (x, y) => ramp(V, .76, x, y), .1); g.lines(7, 20, 7, 2, V[1]); g.lines(18, 20, 7, 2, V[1], 2, 3); });
  T4("tcandles", 0, 1, g => { g.candle(8, 30, 9); g.candle(15, 30, 14); g.candle(21, 30, 7); }, { light: [[1, .72, .34], 60, 14] });
  T4("tchair", 0, 2, (g, s) => { g.face(9, 5, 14, 14, Wd, .7); g.r(9, 5, 14, 1, Wd[5]); g.cut(12, 9, 2, 8); g.cut(17, 9, 2, 8); g.face(7, 18, 18, 4, RED, .8); for (const x of [7, 22]) g.r(x, 22, 3, 8, Wd[3]); if (s) { g.r(10, 14, 12, 4, BOOKS[3]); g.r(10, 14, 12, 1, V[4]); } });
  T4("tink", 0, 1, g => { g.ball(11, 25, 6, 5, R("#0c1430", "#1c2c5c", "#3a5494", "#8aa8e0")); g.r(8, 18, 6, 3, Br[3]); g.limb(12, 20, 23, 5, 1, 3, V); g.r(19, 27, 8, 2, [16, 18, 34]); });
}
// ---- the gardener, for a country that has a tileset: one thing to a tile, standing square in it
function plantTiles() { const set = TILES[HERE.biome], at_ = (x, y) => cellIs(x, y) === 2, once = (x, y) => tileX(2 * x) === 2 * x && tileY(2 * y) === 2 * y, grove = (l, x, y, n) => l[hash(x / 3 | 0, y / 2 | 0, n) * l.length | 0];
  const put = (name, x, y, i) => { const t = THINGS[name]; grown.push({ t, s: PLOT + name + ".", i: i ?? (t.life ? 0 : hash(x, y, 401) * t.n | 0), x: 32 * x + 8, y: 32 * y + 24, z: 0, m: t.flat ? 5 : t.h > 32 ? 1 : 0, flip: 1, ph: hash(x, y, 403) * 40 }); if (t.h > 32) trunks.push([32 * x + 8, 32 * y + 14, 12]); };
  const kind = (x, y) => { let by = 9; for (let j = -4; j < 5; j++) for (let i = -4; i < 5; i++) if (cellIs(x + i, y + j) === 3) by = Math.min(by, Math.max(Math.abs(i), Math.abs(j))); return by > 4 ? null : grove(set.solid[quarterAt(2 * x * T, 2 * y * T)], x, y, 410); };
  const busy = new Set([...stood, ...chests, ...props.map(p => [cellOf(p.x) * 2, cellOf(p.y - 4) * 2])].map(([a, b]) => (b >> 1) * CW + (a >> 1)));
  for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) { if (!once(x, y)) continue; const c = cellIs(x, y), k = y * CW + x;
    if (c === 2) { const n = kind(x, y); if (!n) continue; const t = THINGS[n]; if (t.run) { const l = at_(x - 1, y) && kind(x - 1, y) === n, r = at_(x + 1, y) && kind(x + 1, y) === n; put(n, x, y, (l ? r ? 2 : 3 : r ? 1 : 0) + t.run * (hash(x, y, 402) * t.n / t.run | 0)); } else put(n, x, y); continue; }
    if (c !== 3 || busy.has(k) || BUILT.has(k)) continue; const g = S.overlay[y][x], much = g !== " " ? .16 : cellIs(x, y - 1) === 1 ? .2 : .03; if (!PAVED.has(k) && hash(x, y, 404) < much) put(set.low[quarterAt(2 * x * T, 2 * y * T)][hash(x, y, 405) * 3 | 0], x, y); } }
