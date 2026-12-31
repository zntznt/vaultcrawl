"use strict";
// The tilesets. A game tile is 32 pixels each way, and every piece of ground, wall and growth is cut to it: painted once, on a tile,
// and laid down wherever the map asks for it. A tile's own middle is at 32x + 8, so its left edge is at 32x - 8.
//
// TILES[country] = { ground: [three neighbourhoods, each a list of tiles, the first few plain], road: [three, laid over the ground],
// wall: [three lists of faces, the first the plainest], cap: list of tops, room: the floor of a room that has none of its own, trim: seven tones, solid: [three lists of what stands in the way], low: [three lists of what you can step over] }
const CELL = 32, TILES = {}, cellOf = v => (v + 8) >> 5, edgeOf = c => c * CELL - 8;
const tile = f => { const c = new Uint8ClampedArray(CELL * CELL * 3), h = new Float32Array(CELL * CELL), g = new Float32Array(CELL * CELL);
  for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) { const [q, b = 1, k = 0] = f(x, y), i = y * CELL + x; c.set(q, i * 3); h[i] = b; g[i] = k; } return { c, h, g }; };
const sheetOf = (n, f) => Array.from({ length: n }, (_, v) => tile((x, y) => f(x, y, v)));

// ---- how a tile joins the ones round it. like(i, j) says whether the neighbour that way is the same thing. Each quarter of the tile looks at
// its own two sides and its corner, which makes the forty seven pieces of a set. Returns how deep inside the shape a pixel is: under 0 is outside
const depthIn = like => { const n = [[0, -1], [1, 0], [0, 1], [-1, 0], [1, -1], [1, 1], [-1, 1], [-1, -1]].map(([i, j]) => like(i, j));
  return (x, y, inset = 4) => { const W = x < 16, N = y < 16, a = W ? n[3] : n[1], b = N ? n[0] : n[2], d = n[N ? W ? 7 : 4 : W ? 6 : 5], ex = W ? x : 31 - x, ey = N ? y : 31 - y;
    if (a && b) return d ? 16 : Math.max(ex, ey) - inset; if (a) return ey - inset; if (b) return ex - inset; return Math.min(ex, ey, (ex + ey) * .8 - 2) - inset; }; };

// ---- laying them
const cellIs = (x, y) => { const k = y * CW + x; return x < 0 || y < 0 || x >= CW || y >= CH ? 0 : isWall(x, y) ? 1 : WILD.has(k) ? 2 : 3; };      // wall, growth, open
const PAVED = new Set(), ROOMED = new Map();
function survey() { S.places.forEach((p, i) => p.cells.forEach(([x, y]) => ROOMED.set(y * CW + x, i + 1)));
  const pave = (x, y) => { if (cellIs(x, y) === 3) PAVED.add(y * CW + x); }; for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) if (S.rows[y][x] === "░") pave(x, y);
  for (const r of roads) { let was = null; for (let s = 0; s <= r.len; s += 6) { const [x, y] = along(r, s).map(cellOf); if (was && x !== was[0] && y !== was[1]) pave(was[0], y); pave(x, y); was = [x, y]; } } }
function layTiles(L) { if (TILES[HERE.biome].painted) return PAINTED.floor(L); survey(); const set = TILES[HERE.biome], once = (x, y) => [tileX(2 * x) >> 1, tileY(2 * y) >> 1], q = (x, y) => quarterAt(2 * x * T, 2 * y * T);
  const from = (l, x, y, s) => { const r = hash(x, y, s), plain = l.plain || Math.min(3, l.length); return l[r < .84 || l.length === plain ? r * 97 % plain | 0 : plain + (r * 613 % (l.length - plain) | 0)]; };
  for (let cy = 0; cy <= CH; cy++) for (let cx = 0; cx <= CW; cx++) { const [x, y] = once(cx, cy), what = cellIs(x, y); if (!what) continue;
    const mine = q(x, y), room = ROOMED.get(y * CW + x), road = PAVED.has(y * CW + x), under = from(set.ground[0], x, y, 1), own = mine ? from(set.ground[mine], x, y, 2) : null, ownIn = mine ? depthIn((i, j) => q(x + i, y + j) === mine) : null;
    const style = room && M.floors[room - 1], floor = room ? from(FLOORS[style] || set.room, x, y, 3) : null, floorIn = room ? depthIn((i, j) => ROOMED.get((y + j) * CW + x + i) === room || cellIs(x + i, y + j) === 1) : null;
    const way = road ? set.road[mine] : null, top = way ? from(way, x, y, 4) : null, topIn = way ? depthIn((i, j) => PAVED.has((y + j) * CW + x + i)) : null, shade = cellIs(x, y - 1) === 1, sides = [cellIs(x - 1, y) === 1, cellIs(x + 1, y) === 1];
    for (let v = 0; v < CELL; v++) for (let u = 0; u < CELL; u++) { const X = edgeOf(cx) + u, Y = edgeOf(cy) + v; if (X < 0 || Y < 0 || X >= PW || Y >= PH) continue;
      let t = under, k = 1, d; if (own && (d = ownIn(u, v, 3 + (hash(u >> 1, v >> 1, 5) * 3 | 0))) >= 0) { t = own; if (d < 1) k = .7; }
      if (floor) { d = floorIn(u, v, 0); t = floor; if (d < 3) k = d < 1 ? .45 : d < 2 ? 1.5 : .8; }
      if (top && (d = topIn(u, v, way.inset ?? 4)) >= 0) { t = top; k = way.edge ? way.edge(d, u, v) : d < 1 ? .5 : 1; if (Array.isArray(k)) { L.put(X, Y + PAD, k, 1); continue; } } else if (top && d > -2) k *= .6;
      if (shade && v < 7) k *= v < 3 ? .42 : v < 5 || (u + v) & 1 ? .62 : .8; if (sides[0] && u < 3 || sides[1] && u > 28) k *= .7;
      const i = v * CELL + u, c = [t.c[i * 3] * k, t.c[i * 3 + 1] * k, t.c[i * 3 + 2] * k].map(v => Math.min(255, v)), R1 = t.h[v * CELL + Math.min(31, u + 1)] - t.h[v * CELL + Math.max(0, u - 1)], D1 = t.h[Math.min(31, v + 1) * CELL + u] - t.h[Math.max(0, v - 1) * CELL + u];
      L.put(X, Y + PAD, c, 0, clamp(-R1 * .16, -.7, .7), clamp(-D1 * .16, -.7, .7)); if (t.g[i]) L.glow(X, Y + PAD, c, t.g[i]); } } }
// a wall with open ground to the south shows its face; any other shows its top. Both fill the tile, and neither hides the ground behind
function layWalls(L) { if (TILES[HERE.biome].painted) return PAINTED.wall(L); const set = TILES[HERE.biome]; for (let cy = 0; cy < CH; cy++) for (let cx = 0; cx < CW; cx++) { if (cellIs(cx, cy) !== 1) continue; const x = tileX(2 * cx) >> 1, y = tileY(2 * cy) >> 1, w = (i, j) => { const k = cellIs(x + i, y + j); return k === 1 || !k; }, mine = quarterAt(2 * x * T, 2 * (y + 1) * T);
  const face = !w(0, 1), lone = !face && [-1, 0, 1].every(i => [-1, 0, 1].every(j => w(i, j) )), into = depthIn((i, j) => w(i, j) && (j < 1 || !(!w(i, j + 1)) || i === 0)), kind = set.wall[mine], n = hash(x, y, 9);
  for (let v = 0; v < CELL; v++) for (let u = 0; u < CELL; u++) { const X = edgeOf(cx) + u, Y = edgeOf(cy) + v, up = 31 - v; if (X < 0 || Y < 0 || X >= PW || Y >= PH) continue;
    if (lone) { L.put(X, Y + PAD, [9, 8, 14], CELL); continue; }
    if (!face) { const d = into(u, v, 0), t = set.cap[n * set.cap.length | 0], q = (v * CELL + u) * 3, c = d < 1 ? toned(set.trim, .25) : d < 2 ? toned(set.trim, .8) : d < 3 ? toned(set.trim, .55) : d < 5 ? [t.c[q] * .45, t.c[q + 1] * .45, t.c[q + 2] * .45] : [t.c[q], t.c[q + 1], t.c[q + 2]]; L.put(X, Y + PAD, c, CELL, 0, d < 3 ? -.3 : 0); continue; }
    const end = !w(-1, 0) && u < 3 ? 1 : !w(1, 0) && u > 28 ? -1 : 0, t = kind[n > .5 ? 0 : 1 + (n * 2 * (kind.length - 1) | 0)], q = v * CELL + u, lit = up > 28 || end ? 0 : t.g[q], turn = 0, c = up > 28 ? toned(set.trim, up === 31 ? .85 : up === 29 ? .15 : .55) : end ? toned(set.trim, end > 0 ? u === 0 ? .2 : .75 : u === 31 ? .1 : .4) : [t.c[q * 3], t.c[q * 3 + 1], t.c[q * 3 + 2]];
    L.put(X, Y + PAD, up < 2 ? c.map(v => v * .55) : c, up, turn, .92); if (lit) L.glow(X, Y + PAD, c, lit); } } }
// what the note says, cut into the floor: a letter to a quarter of a tile, two lines to a tile
function writeTiles(L) { S.places.forEach((p, n) => { if (!p.text) return; const words = p.text.split(/\s+/); let w = 0; const rows = [...new Set(p.cells.map(c => c[1]))].sort((a, b) => a - b).slice(1);
  for (const y of rows) for (const half of [0, 1]) { const xs = p.cells.filter(c => c[1] === y && cellIs(...c) === 3 && !PAVED.has(c[1] * CW + c[0])).map(c => c[0]).sort((a, b) => a - b); let a = 0; while (a < xs.length) { let b = a; while (xs[b + 1] === xs[b] + 1) b++; const cols = (b - a + 1) * 4 - 2; let line = "";
    if (cols > 9) while (w < words.length && (line + words[w]).length <= cols) line += words[w++] + " "; line = line.trimEnd(); const x0 = edgeOf(xs[a]) + 8 * (((b - a + 1) * 4 - line.length) >> 1);
    [...line].forEach((ch, i) => glyphOf(ch).forEach((bits, gx) => { for (let gy = 0; gy < 8; gy++) if (bits >> gy & 1) { const X = x0 + i * 8 + 1 + gx, Y = edgeOf(y) + half * 16 + 4 + gy + PAD, k = (Y * L.w + X) * 4; L.ink(X, Y, 255); for (let q = 0; q < 3; q++) L.a[k + q] *= .5; } })); a = b + 1; } } }); }

// ---- floors any country may have in its rooms. A tone is picked, never mixed by speckle, and all of them are quiet: what stands on a floor has to win
const toned = (r, t) => r[clamp(Math.round(t * (r.length - 1)), 0, r.length - 1)];
// boards: a joint or two in each row, and whatever runs over the edge of a tile is the same board on both sides
const planking = (r, t = .3) => (x, y, v) => { const n = y >> 3, a = 6 + hash(n, v, 30) * 20 | 0, end = hash(n, v, 32) > .62 && x === a, j = y & 7, tone = t + [0, .05, -.05, .03][n], streak = j > 1 && j < 6 && hash((x + n * 13) >> 4, y, 34) > .8, nail = hash(n, v, 32) > .62 && (x === a - 2 || x === a + 2) && j === 3;
  return [toned(r, j === 7 || end ? t - .17 : nail ? t - .17 : j === 0 && hash(n, 5) > .4 ? tone + .1 : streak ? tone - .12 : tone), j === 7 || end ? 0 : 1]; };
// slabs, n pixels each way
const paving = (r, n, t = .3, by = .08, extra) => (x, y, v) => { const a = x % n, b = y % n, u = x / n | 0, w = y / n | 0, k = t + (hash(u, w, 40 + v) - .5) * 2 * by; if (a === n - 1 || b === n - 1) return [toned(r, t - .24), 0]; const e = extra && extra(a, b, v, u, w); return [toned(r, e !== undefined && e !== false ? k + e : a === 0 || b === 0 ? k + .14 : a === n - 2 || b === n - 2 ? k - .1 : k), 1.2]; };
const FLOORS = { wood: sheetOf(6, planking(DYES.oak)), parchment: sheetOf(4, paving(DYES.bone, 16, .26)), marble: sheetOf(4, paving(DYES.stone, 16, .34, 0, (a, b, v, u, w) => (u + w) & 1 ? (a === 0 || b === 0 ? -.02 : -.16) : false)),
  iron: sheetOf(4, paving(DYES.slate, 32, .28, 0, (a, b, v) => (a === 4 || a === 26) && (b === 4 || b === 26) ? .4 : (a === 5 || a === 27) && (b === 5 || b === 27) ? -.18 : v === 3 && a > 8 && a < 23 && b > 8 && b < 23 && (a + b) % 4 === 0 ? .14 : false)), bone: sheetOf(4, paving(DYES.bone, 8, .24, .09)) };
// a tile painted with form.js
const tileOf = f => { const g = new Form(CELL, CELL); f(g); g.done(); return { c: g.c, h: Float32Array.from(g.d, v => clamp(v, -6, 10) * .35), g: g.k }; };
const tilesOf = (n, f) => Array.from({ length: n }, (_, v) => tileOf(g => f(g, v)));

// a piece of furniture goes to the tile it is nearest to: into the wall if it belongs to the wall, or else on the floor, if it is low and nothing is there
const squared = (o, taken) => { const k = cellOf(o.x), n = o.wall ? (Math.floor(o.y / T) - 1) >> 1 : cellOf(o.y + 6), wide = o.w > 38, key = n * CW + k; if (taken.has(key) || wide && taken.has(key + 1) || cellIs(k, n) !== (o.wall ? 1 : 3) || wide && cellIs(k + 1, n) !== (o.wall ? 1 : 3) || !o.wall && (o.h > 36 || PAVED.has(key))) return null; taken.add(key); if (wide) taken.add(key + 1);
  return { ...o, x: 32 * k + 8 + (wide ? 16 : 0), y: 32 * n + 24 + (o.wall ? .5 : 0), z: o.z ? 6 : 0 }; };

// ---- the gardener, for a country that has a tileset: one thing to a tile, standing square in it
function plantTiles() { const set = TILES[HERE.biome], at_ = (x, y) => cellIs(x, y) === 2, once = (x, y) => tileX(2 * x) === 2 * x && tileY(2 * y) === 2 * y, grove = (l, x, y, n) => l[hash(x / 3 | 0, y / 2 | 0, n) * l.length | 0];
  const put = (name, x, y, i) => { const t = THINGS[name]; grown.push({ t, s: PLOT + name + ".", i: i ?? (t.life ? 0 : hash(x, y, 401) * t.n | 0), x: 32 * x + 8, y: 32 * y + 24, z: 0, m: t.flat ? 5 : t.h > 32 ? 1 : 0, flip: 1, ph: hash(x, y, 403) * 40 }); if (t.h > 32) trunks.push([32 * x + 8, 32 * y + 14, 12]); };
  const kind = (x, y) => { let by = 9; for (let j = -4; j < 5; j++) for (let i = -4; i < 5; i++) if (cellIs(x + i, y + j) === 3) by = Math.min(by, Math.max(Math.abs(i), Math.abs(j))); const all = set.solid[quarterAt(2 * x * T, 2 * y * T)], low = busy.has((tileY(2 * y - 2) >> 1) * CW + x) ? all.filter(n => THINGS[n].h <= 36) : [], l = low.length ? low : all, odd = l.filter(n => THINGS[n].one); return by > 4 ? null : by < 2 && hash(x, y, 411) < .14 && odd.length ? odd[hash(x, y, 412) * odd.length | 0] : grove(l.filter(n => !THINGS[n].one), x, y, 410); };   // what there is only one of stands at the edge, where it is seen; nothing tall stands in front of what you use
  const busy = new Set([[2 * st.me.x, 2 * st.me.y], ...stood, ...chests, ...props.map(p => [cellOf(p.x) * 2, cellOf(p.y - 4) * 2])].map(([a, b]) => (b >> 1) * CW + (a >> 1)));
  for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) { if (!once(x, y)) continue; const c = cellIs(x, y), k = y * CW + x;
    if (c === 2) { const n = kind(x, y); if (!n) continue; const t = THINGS[n]; if (t.run) { const l = at_(x - 1, y) && kind(x - 1, y) === n, r = at_(x + 1, y) && kind(x + 1, y) === n; put(n, x, y, (l ? r ? 2 : 3 : r ? 1 : 0) + t.run * (hash(x, y, 402) * t.n / t.run | 0)); } else put(n, x, y); continue; }
    if (c !== 3 || busy.has(k) || BUILT.has(k)) continue; const g = S.overlay[y][x], much = g !== " " ? .16 : cellIs(x, y - 1) === 1 ? .2 : .03; if (!PAVED.has(k) && hash(x, y, 404) < much) put(set.low[quarterAt(2 * x * T, 2 * y * T)][hash(x, y, 405) * 3 | 0], x, y); } }
