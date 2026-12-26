"use strict";
// The engine (web/serve.py) decides what happens. This page asks, then acts out the answer.
const S = window.FIRST.realm, $ = id => document.getElementById(id);
let st = window.FIRST.state;                      // the last thing the engine said
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

// ================================================================ the map, at twice the game's grain
// Walls thin to one tile and rooms open up. A game tile (x, y) is drawn around tile (2x, 2y).
const CW = S.rows[0].length, CH = S.rows.length, M = { W: CW * 2, H: CH * 2 };
// A plain repeats every S.loop tiles, and its outermost tiles are the far side over again. Whatever is looked up is looked up
// in its one true place, and whatever is drawn is drawn wherever a repeat of it is in view, so the camera never has to jump.
const LX = S.loop ? S.loop[0] * 2 * T : 0, LY = S.loop ? S.loop[1] * 2 * T : 0, round1 = (v, o, n) => n ? o + ((v - o) % n + n) % n : v;
const tileX = x => round1(x, 2, LX / T), tileY = y => round1(y, 2, LY / T), nigh = (d, n) => n ? d - n * Math.round(d / n) : d;    // the short way round
const idx = (x, y) => y * M.W + x, inMap = (x, y) => x >= 0 && y >= 0 && x < M.W && y < M.H;
const WILD = new Set(S.wild), edge = (x, y) => WILD.has(y * CW + x);   // under the sky a world ends in whatever grows there, not in a wall
const BUILT = new Set(S.houses.flatMap(([x, y]) => Array.from({ length: 15 }, (_, i) => (y - (i / 5 | 0)) * CW + x + i % 5 - 2)));   // a house front is one drawing, not a wall. What is inside is lower down the map
const rock = (x, y) => (S.rows[y]?.[x] ?? "#") === "#", isWall = (x, y) => S.rows[y]?.[x] === "#" && !edge(x, y) && !BUILT.has(y * CW + x);
M.wall = new Uint8Array(M.W * M.H); M.solid = new Uint8Array(M.W * M.H); M.deep = new Uint8Array(M.W * M.H); M.room = new Uint16Array(M.W * M.H);
for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) if (isWall(x, y)) {
  const e = isWall(x + 1, y), s = isWall(x, y + 1); M.wall[idx(2 * x, 2 * y)] = 1;
  if (e) M.wall[idx(2 * x + 1, 2 * y)] = 1; if (s) M.wall[idx(2 * x, 2 * y + 1)] = 1; if (e && s && isWall(x + 1, y + 1)) M.wall[idx(2 * x + 1, 2 * y + 1)] = 1;
}
const under = (x, y) => [[x >> 1, y >> 1], [(x + 1) >> 1, y >> 1], [x >> 1, (y + 1) >> 1], [(x + 1) >> 1, (y + 1) >> 1]];   // the game tiles a drawn tile touches
{ const own = new Map(); S.places.forEach((p, i) => p.cells.forEach(c => own.set(c[1] * CW + c[0], i + 1)));
  for (let y = 0; y < M.H; y++) for (let x = 0; x < M.W; x++) { const k = idx(x, y); M.solid[k] = M.wall[k] || rock(x >> 1, y >> 1) && rock((x + 1) >> 1, (y + 1) >> 1) ? 1 : 0;
    if (M.wall[k]) { let lone = 1; for (let j = -2; j < 3; j++) for (let i = -2; i < 3; i++) if (inMap(x + i, y + j) && !rock((x + i) >> 1, (y + j) >> 1)) lone = 0; M.deep[k] = lone; continue; }
    const open = under(x, y).filter(([a, b]) => !rock(a, b)).map(([a, b]) => own.get(b * CW + a) || 0); if (open.length && open.every(r => r === open[0])) M.room[k] = open[0]; } }

const LOOK = {   // the sample vault's notes, by hand: a floor, a thing to stand before, a light
  "journaling": { floor: "parchment", prop: "mirror", light: [.42, .82, 1.0], say: "The mirror shows a page, half written, in your hand." },
  "stoicism": { floor: "marble", prop: "scales", light: [.40, 1.0, .86], say: "One brass line divides the room: what is yours, and what is not." },
  "second brain": { floor: "wood", prop: "orrery", light: [.62, .60, 1.0], say: "Small lights find each other over the table. Nobody planned them." },
  "discipline": { floor: "bone", prop: "sword", light: [1.0, .66, .26], say: "The edge is the habit. The hand only follows it." },
  "memento mori": { floor: "bone", prop: "hourglass", light: [.78, .42, 1.0], say: "The sand is not infinite. The trivial loses its grip." },
  "roguelike project": { floor: "iron", prop: "bench", light: [.36, .68, 1.0], say: "On the bench, a very small @ is looking at a very small bench." },
  "grocery list": { floor: "wood", prop: "groceries", light: [1.0, .74, .38], say: "Oat milk, lentils, coffee, olive oil, sourdough. Actually go to the store." },
};
// every other note, by what it is about (web/about.py), or failing that by its place in the graph
const KIND = {   // floor, light
  railway: ["wood", [1, .80, .48]], signal: ["bone", [.46, 1, .62]], mast: ["iron", [.45, .78, 1]], rack: ["iron", [.36, .72, 1]], mech: ["iron", [1, .66, .30]], figure: ["marble", [1, .86, .62]], paints: ["parchment", [1, .84, .66]],
  wartable: ["wood", [1, .74, .42]], rocket: ["iron", [.62, .86, 1]], assembler: ["iron", [1, .78, .28]], gramophone: ["wood", [1, .62, .36]], groceries: ["wood", [1, .74, .38]], stove: ["bone", [1, .58, .26]], mannequin: ["marble", [.86, .66, 1]],
  shatter: ["marble", [1, .42, .82]], globe: ["parchment", [.52, .88, 1]], orrery: ["wood", [.62, .60, 1]], drawers: ["wood", [1, .82, .52]], scales: ["marble", [.40, 1, .86]], jar: ["parchment", [.70, 1, .46]], sword: ["bone", [.66, .90, 1]],
  bench: ["iron", [.36, .68, 1]], desk: ["wood", [.44, 1, .80]], arch: ["bone", [1, .66, .26]], hourglass: ["bone", [.78, .42, 1]], board: ["wood", [1, .80, .50]], mirror: ["parchment", [.42, .82, 1]], lectern: ["parchment", [1, .82, .52]] };
const FLOOR = { corrosive: ["bone", "marble"], charged: ["iron", "wood"], sacred: ["marble", "parchment"], flammable: ["wood", "bone"], wet: ["parchment", "marble"], frozen: ["marble", "iron"], inert: ["wood", "bone"] };
const HUE = { corrosive: [.55, 1, .45], charged: [.42, .70, 1], sacred: [1, .84, .50], flammable: [1, .52, .24], wet: [.36, .74, 1], frozen: [.66, .90, 1], inert: [1, .74, .40] };
const elemOf = p => S.regions.find(r => r.id === p.region)?.element || "inert", seedOf = t => [...t].reduce((h, c) => Math.imul(h, 31) + c.charCodeAt(0) | 0, 7);
const looks = new Map(), look = p => { if (!looks.has(p)) looks.set(p, Object.hasOwn(LOOK, p.id) ? { ...LOOK[p.id], prop: p.about } : { floor: KIND[p.about]?.[0] || (FLOOR[elemOf(p)] || FLOOR.inert)[seedOf(p.id) & 1], prop: p.title ? p.about : null, light: (p.about in { arch: 1, orrery: 1 } ? 0 : KIND[p.about]?.[1]) || HUE[elemOf(p)] || HUE.inert, say: p.text.match(/[^.:]+[.:]?/)?.[0].trim() || "" }); return looks.get(p); };
// every world is one kind of country from end to end. In some of them there is no sky
const HERE = S.regions[S.land], INDOORS = S.depths || HERE.form === "maze" || HERE.id === "hall"; M.land = Array(M.W * M.H).fill(HERE.biome);
const landAt = (x, y) => M.land[idx(clamp(tileX(Math.floor(x / T)), 0, M.W - 1), clamp(tileY(Math.floor(y / T)), 0, M.H - 1))];
M.floors = S.places.map(p => look(p).floor);
for (const [i, b] of S.wrong) { M.floors[i] = "land"; for (let y = 0; y < M.H; y++) for (let x = 0; x < M.W; x++) if (M.room[idx(x, y)] === i + 1) for (let v = -5; v < 6; v++) for (let u = -5; u < 6; u++) if (inMap(x + u, y + v)) M.land[idx(x + u, y + v)] = b; }    // behind this door it is somewhere else

const props = [], lamps = [], tiles = l => l.map(c => [c % CW * 2, (c / CW | 0) * 2]), stood = tiles(S.clear), chests = tiles(S.chests), taken = (x, y, r, l = stood) => l.some(([a, b]) => Math.hypot(x - a, (y - b + 1) * 1.1) < r);   // furniture the game put down: leave it room
const freeSpot = (x, y, ok = () => true) => { for (let r = 0; r < 14; r++) for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) if (Math.max(Math.abs(i), Math.abs(j)) === r && inMap(x + i, y + j) && !M.solid[idx(x + i, y + j)] && ok(x + i, y + j)) return [x + i, y + j]; return [x, y]; };
S.places.forEach((p, i) => {
  // stand the thing where the room is widest, between the rows people walk on, and not behind a shelf
  let best = null, bs = -1e9;
  for (let y = 1; y < M.H; y += 2) for (let x = 0; x < M.W; x += 2) { if (M.room[idx(x, y)] !== i + 1) continue; let r = 0;
    grow: for (; r < 6; r++) for (let j = -r; j <= r; j++) for (let k = -r; k <= r; k++) if (!inMap(x + k, y + j) || M.room[idx(x + k, y + j)] !== i + 1) break grow;
    const v = r * 4 - Math.hypot(x - p.at[0] * 2, y - p.at[1] * 2) * .7 - (taken(x, y, 5) ? 30 : 0) - (taken(x, y, 3.4) ? 30 : 0) - (taken(x, y, 2.6, chests) ? 12 : 0) - (M.wall[idx(x, y + 1)] ? 24 : M.wall[idx(x, Math.min(M.H - 1, y + 2))] ? 9 : 0); if (v > bs) { bs = v; best = [x, y]; } }
  const [x, y] = p.spot = best || freeSpot(p.at[0] * 2, p.at[1] * 2), k = look(p);
  if (k.prop && best && !taken(x, y, 2.6)) props.push({ s: k.prop, x: (x + .5) * T, y: (y + 1) * T - 2, light: k.light, words: p.text, say: k.say, name: p.title, note: p.id, gives: p.gives, dim: !S.depths || p.heart });
});

// ---------------------------------------------------------------- links are roads
function route(a, b, cost) {
  const D = new Float64Array(M.W * M.H).fill(1e9), from = new Int32Array(M.W * M.H).fill(-1), Q = [[0, idx(...a)]]; D[idx(...a)] = 0; const goal = idx(...b);
  while (Q.length) { let m = 0; for (let i = 1; i < Q.length; i++) if (Q[i][0] < Q[m][0]) m = i; const [d, k] = Q[m]; Q[m] = Q[Q.length - 1]; Q.pop();
    if (k === goal) break; if (d > D[k]) continue; const x = k % M.W, y = k / M.W | 0;
    for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { if (!i && !j) continue; const X = x + i, Y = y + j, n = idx(X, Y);
      if (!inMap(X, Y) || (M.solid[n] && n !== goal) || (i && j && (M.solid[idx(X, y)] || M.solid[idx(x, Y)]))) continue;
      const nd = d + (i && j ? 1.42 : 1) * (cost ? cost(X, Y) : 1); if (nd < D[n]) { D[n] = nd; from[n] = k; Q.push([nd, n]); } } }
  if (from[goal] < 0) return null; const p = []; for (let k = goal; k >= 0; k = from[k]) p.push([k % M.W, k / M.W | 0]); return p.reverse();
}
const worn = new Uint8Array(M.W * M.H), near = (x, y) => { let c = 0; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) c += M.solid[idx(x + i, y + j)] || 0; return c; };
const roads = S.links.map(([a, b]) => { const A = S.places.find(p => p.id === a), B = S.places.find(p => p.id === b);
  const p = route(freeSpot(...A.spot), freeSpot(...B.spot), (x, y) => (worn[idx(x, y)] || S.rows[y >> 1][x >> 1] === "\u2591" ? .35 : 1 + vnoise(x / 4, y / 4, 8) * 1.4) + near(x, y) * .8); if (!p) return null;
  p.forEach(q => worn[idx(...q)] = 1);
  let pts = p.map(q => [(q[0] + .5) * T, (q[1] + .5) * T]);
  for (let n = 0; n < 3; n++) { const o = [pts[0]]; for (let i = 0; i < pts.length - 1; i++) { const [p0, p1] = [pts[i], pts[i + 1]]; o.push([lerp(p0[0], p1[0], .25), lerp(p0[1], p1[1], .25)], [lerp(p0[0], p1[0], .75), lerp(p0[1], p1[1], .75)]); } o.push(pts[pts.length - 1]); pts = o; }
  const at = [0]; for (let i = 1; i < pts.length; i++) at.push(at[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  return { a: A, b: B, pts, at, len: at[at.length - 1], lane: 0 }; }).filter(Boolean);
roads.forEach((r, i) => r.lane = [0, 9, -9, 4, -5, 12][i % 6]);
const walk = (r, s) => { let lo = 0, hi = r.at.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; r.at[m] > s ? hi = m : lo = m; } const t = (s - r.at[lo]) / (r.at[hi] - r.at[lo] || 1); return [lerp(r.pts[lo][0], r.pts[hi][0], t), lerp(r.pts[lo][1], r.pts[hi][1], t)]; };

const along = walk;

// ---------------------------------------------------------------- distance fields, in pixels
const PW = M.W * T, PH = M.H * T;
function distance(mask, w, h, unit) { const d = new Float32Array(w * h), a = unit, b = unit * 1.414; for (let i = 0; i < d.length; i++) d[i] = mask[i] ? 0 : 1e6;
  const sweep = (y0, y1, s) => { for (let y = y0; y !== y1; y += s) { const up = y !== y0, r = y * w, p = r - s * w; for (let i = 0, x = s > 0 ? 0 : w - 1; i < w; i++, x += s) { let v = d[r + x], q; if (!v) continue;
    if (i && (q = d[r + x - s] + a) < v) v = q; if (up) { if ((q = d[p + x] + a) < v) v = q; if (x && (q = d[p + x - 1] + b) < v) v = q; if (x < w - 1 && (q = d[p + x + 1] + b) < v) v = q; } d[r + x] = v; } } };
  sweep(0, h, 1); sweep(h - 1, -1, -1);
  return d; }
{ const m = new Uint8Array(PW * PH); for (const r of roads) for (let s = 0; s < r.len; s++) { const [x, y] = along(r, s); m[(y | 0) * PW + (x | 0)] = 1; } for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) if (S.rows[y][x] === "\u2591") for (let j = 0; j < T; j++) m.fill(1, (2 * y * T + j) * PW + 2 * x * T, (2 * y * T + j) * PW + (2 * x + 1) * T); if (S.depths) for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) { const k = idx(x >> 4, y >> 4); if (!M.solid[k] && !M.room[k]) m[y * PW + x] = 1; } M.roadD = distance(m, PW, PH, 1);
  for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) m[y * PW + x] = M.wall[idx(x >> 4, y >> 4)]; M.wallD = distance(m, PW, PH, 1); }
const roadAt = (x, y) => M.roadD[clamp(y | 0, 0, PH - 1) * PW + clamp(x | 0, 0, PW - 1)], wallAt = (x, y) => M.wallD[clamp(y | 0, 0, PH - 1) * PW + clamp(x | 0, 0, PW - 1)];

// ---------------------------------------------------------------- what grows here, exactly where the game grew it
const scenery = [], trunks = [], grow = (s, x, y, sway = 0, mode = 0) => { const g = regrow(s, landAt(x, y), hash(x | 0, y | 0, 9)); if (g) scenery.push({ s: g[0], x, y, mode: g[2] ? 1 : g[0] === s ? mode : 0, sway: g[0].startsWith(s.replace(/\d/, "")) || g[0].startsWith("cypress") || g[0].startsWith("flower") ? sway : 0, c: g[1] || undefined }); };
const tree = (x, y, s) => { grow("tree" + s, x, y, 2.2, 1); trunks.push([x, y - 3, 6]); };
for (const k of WILD) { const x = k % CW, y = k / CW | 0; let by = 9; for (let j = -2; j < 3; j++) for (let i = -2; i < 3; i++) if (S.rows[y + j]?.[x + i] && !rock(x + i, y + j)) by = Math.min(by, Math.max(Math.abs(i), Math.abs(j)));
  if (hash(x, y, 61) < [0, .42, .5][by] || by < 9 && !(x + y * 2 & 3)) tree((2 * x + .5 + hash(x, y, 62) * .9) * T, (2 * y + 1 + hash(x, y, 63) * .8) * T, hash(x, y, 64) * 99 & 3); }
const lampAt = (x, y, road) => { const X = ((x >> 5) * 2 + 1.5) * T, Y = ((y >> 5) * 2 + 1.9) * T, k = idx(X / T | 0, Y / T | 0); if (!M.solid[k] && !taken(X / T - .5, Y / T - .5, 2.9) && !lamps.some(q => Math.hypot(q.x - X, q.y - Y) < 118)) lamps.push({ x: X, y: Y, r: road }); };   // never on a tile anyone can stand on
for (const r of roads) for (let s = 70; s < r.len - 50; s += 128) { const [x, y] = along(r, s), [u, v] = along(r, s + 4), l = Math.hypot(u - x, v - y) || 1, side = hash(s, r.len) > .5 ? 1 : -1; lampAt(x - (v - y) / l * 26 * side, y + (u - x) / l * 26 * side, r); }
if (S.depths) S.places.forEach(p => lampAt((p.at[0] * 2 + 3) * T, (p.at[1] * 2 - 2) * T));
for (let y = 0; y < CH; y++) for (let x = 0; x < CW; x++) { if (rock(x, y) || S.loop && (tileX(2 * x) !== 2 * x || tileY(2 * y) !== 2 * y)) continue; const g = S.overlay[y][x] !== " " ? S.overlay[y][x] : S.rows[y][x], h = n => hash(x, y, n), X = (2 * x + .5) * T, Y = (2 * y + .5) * T + 9, v = h(1);
  const some = (n, s, k, sway) => { for (let i = 0; i < n; i++) { const a = X + (h(i * 3 + 2) - .5) * 34, b = Y + (h(i * 3 + 3) - .6) * 30; if (roadAt(a, b) > 9 && !M.solid[idx(clamp(a / T | 0, 0, M.W - 1), clamp(b / T | 0, 0, M.H - 1))]) grow(s + (h(i * 3 + 4) * k | 0), a, b, sway); } };
  if (BUILT.has(y * CW + x)) continue; if (g === "]" || g === "(") { if (v > .86 && !INDOORS && !M.room[idx(2 * x, 2 * y)]) tree(X + 4, Y + 4, v * 99 & 3); else grow("bush" + (v * 97 & 3), X + (h(2) - .5) * 12, Y + (h(3) - .3) * 10, 1, 1); }
  else if (g === "o") { if (!M.room[idx(2 * x, 2 * y)] && ((x + y) & 1) && !INDOORS) tree(X + (h(2) - .5) * 10, Y + 3, v * 99 & 3); else some(1, v > .5 ? "rock" : "fern", 3, 0); }
  else if (g === "|") { some(2, "reed", 3, 2); some(2, "grass", 6, 1.8); }
  else if (g === "\"") { some(4, "grass", 6, 1.8); if (v > .7) some(1, "fern", 3, 1); }
  else if (g === "'" || g === ",") some(2, "grass", 6, 1.8);
  else if (g === ";") { if (v > .72) some(1, "page", 3, 0); else if (v < .16) some(1, "stack", 4, 0); }
  else if (g === "`") { if (v > .75) some(1, "rock", 3, 0); else if (v > .55) grow("heap", X, Y); }
  else if (g === "[") { if (v > .35) grow("scrap" + (v * 97 % 3 | 0), X + (h(2) - .5) * 14, Y + (h(3) - .5) * 12); }
  else if (g === "I") { if (v > .82) { const a = X + T, b = Y + T; if (!M.solid[idx(a / T | 0, b / T | 0)] && roadAt(a, b) > 12) { grow("pillar" + (v * 97 % 3 | 0), a, b); trunks.push([a, b - 3, 4]); } } }
  else if (g === "=") some(1, "stack", 4, 0);
  else if (g === "!") { if (v > .5) grow("crystal", X + 14, Y + 12); }
  else if (g === ":" || g === "+") grow("pillar2", X + T, Y + 6);
}
for (let y = 1; y < M.H - 1; y++) for (let x = 1; x < M.W - 1; x++) if (tileX(x) === x && tileY(y) === y) for (let q = 0; q < 2; q++) {   // and small things in the corners
  const X = (x + hash(x, y, q * 7 + 1)) * T, Y = (y + hash(x, y, q * 7 + 2)) * T, r = hash(x, y, q * 7 + 3), k = idx(X / T | 0, Y / T | 0); if (M.solid[k]) continue;
  const w = wallAt(X, Y), sown = r * 7919; if (roadAt(X, Y) < 13 && !S.depths) continue;
  if (M.room[k] ? w < 13 && r < .10 : w < 20 && r < .18) grow("grass" + (sown % 6 | 0), X, Y, 1.4);
  else if (!q && w < 26 && r > (S.depths ? .90 : .95)) grow("shroom" + (sown % 3 | 0), X, Y);
}
for (let i = scenery.length; i--;) if (taken(scenery[i].x / T - .5, scenery[i].y / T - .5, scenery[i].mode ? 3.6 : 2.6) || scenery[i].mode && stood.some(([a, b]) => { const y = scenery[i].y / T - .5 - b; return Math.abs(scenery[i].x / T - .5 - a) < 2.8 && y > 0 && y < 6; })) scenery.splice(i, 1);   // nothing tall in front of what you came for
const GLOW = { shroom: [.16, .85, .62], candle: [1, .62, .28], vent: [1, .42, .12], chimney: [1, .45, .14], starpost: [.86, .84, 1], slag: [1, .36, .10], icespike: [.45, .75, 1] }, kindOf = s => s.s.replace(/\d/, "");
const glows = scenery.filter(s => GLOW[kindOf(s)]).filter((s, i, a) => a.findIndex(o => Math.hypot(o.x - s.x, o.y - s.y) < 70) === i);
if (trunks.length) { const { x, y } = st.me, X = (2 * x + .5) * T, Y = (2 * y + .5) * T; for (let i = scenery.length; i--;) if (scenery[i].mode && Math.hypot(scenery[i].x - X, scenery[i].y - Y) < 20) scenery.splice(i, 1); }

// ================================================================ who is here
const TINT = { blade: [1, .55, .28], frost: [.40, .82, 1], arc: [.62, .56, 1], decay: [.66, .92, .36], flame: [1, .46, .16], psychic: [.95, .42, .92], venom: [.46, 1, .48] }, BEAST = { grazer: 1, scavenger: 1, predator: 1 };
const who = [], me = { id: st.me.id, mt: 1, face: 1, flash: 0, lx: 0, ly: 0, lt: 9, step: 0 };
const put = (o, a) => Object.assign(o, a, { x: a.x * 2, y: a.y * 2 });
function meet(a) { const o = put({ mt: 1, face: 1, flash: 0, lx: 0, ly: 0, lt: 9, step: 0, seed: hash(a.id, 7, 3) }, a), note = S.places.find(p => p.id === a.note); o.fx = o.x; o.fy = o.y;
  o.text = (note?.text || a.name).replace(/\s+/g, ""); o.beast = a.name.toLowerCase().split(" ").find(w => BEAST[w]); o.tint = a.side === "companion" ? [1, .80, .42] : a.side === "wild" ? [.70, .78, .90] : TINT[a.dmg] || [1, .62, .34];
  o.faces = { chorus: 3, choir: 3, scribe: 3 }[a.arch] || 1; o.size = a.boss ? 62 : { golem: 46, construct: 40, warden: 42, beast: 38, chorus: 40, swarm: 24, echo: 28 }[a.arch] || 32; if (a.foe) o.size = a.boss ? 58 + a.danger * 3 : a.small ? 19 : Math.round(o.size * (.82 + .09 * a.danger)); o.motes = { myriad: 46, swarm: 54, chorus: 26, construct: 12, golem: 12 }[a.arch] || 20; if (a.small) o.motes = 5; else if (a.lord) o.motes = o.motes * 1.6 | 0; who.push(o); return o; }
const at = (o, t) => { const r = o.ride && carried(o); if (r) return r; const k = o.mt >= 1 ? 1 : 1 - Math.pow(1 - o.mt, 2), l = o.lt < 1 ? Math.sin(o.lt * Math.PI) * 13 : 0; return [(lerp(o.fx, o.x, k) + .5) * T + o.lx * l, (lerp(o.fy, o.y, k) + .5) * T + 5 + o.ly * l, o.mt < 1 ? Math.sin(o.mt * Math.PI) * 3 : 0]; };

// ---------------------------------------------------------------- sight and memory: the game's, softened at the rim
const vis = new Float32Array(M.W * M.H), known = new Float32Array(M.W * M.H), seen = new Float32Array(M.W * M.H), fogTex = new Uint8Array(M.W * M.H * 4), cells = new Uint8Array(CW * CH);
// the outermost tiles show what the far side shows
const rim = (a, w, h, deep, n = 1) => { if (!S.loop) return; const lx = w - deep * 2, ly = h - deep * 2; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { if (y >= deep && y < h - deep && x === deep) x = w - deep; const k = (round1(y, deep, ly) * w + round1(x, deep, lx)) * n, o = (y * w + x) * n; for (let i = 0; i < n; i++) a[o + i] = a[k + i]; } };
const lit = (x, y) => under(x, y).every(([a, b]) => a < CW && b < CH ? cells[b * CW + a] : 1);
function sight() { cells.fill(0); let R = 2; for (const c of st.vis) { cells[c] = 1; R = Math.max(R, Math.abs(nigh(c % CW - st.me.x, LX / T / 2)), Math.abs(nigh((c / CW | 0) - st.me.y, LY / T / 2))); } R = R * 2 + 1.5; rim(cells, CW, CH, 1);
  for (let y = 0; y < M.H; y++) for (let x = 0; x < M.W; x++) seen[idx(x, y)] = lit(x, y) ? clamp((R * 1.12 - Math.hypot(nigh(x - me.x, LX / T), nigh(y - me.y, LY / T))) / 4) : 0;
  for (const a of st.actors) if (a.wind) for (let j = -3; j < 3; j++) for (let i = -2; i < 3; i++) { const x = a.x * 2 + i, y = a.y * 2 + j; if (inMap(x, y) && lit(x, y)) seen[idx(x, y)] = 1; } }   // whoever is about to strike cannot hide in the dark
const spill = new Float32Array(CW * CH * 4), spillTo = new Float32Array(CW * CH * 4), spillTex = new Uint8Array(CW * CH * 4), SPILL = { acid: 0, wet: 1, ice: 2, charged: 3 }; let fires = [], pyres = [], holy = [], ooze = [];
function spillage() { spillTo.fill(0); fires = []; holy = []; const o = [], apart = (l, d) => l.filter((s, i) => l.findIndex(q => Math.hypot(q[0] - s[0], q[1] - s[1]) < d) === i);
  for (const [x, y, v] of st.props) { const X = (2 * x + .5) * T, Y = (2 * y + .5) * T; for (const e of v) { if (e in SPILL) spillTo[(y * CW + x) * 4 + SPILL[e]] = 1; if (e === "fire") fires.push([X, Y]); else if (e === "sacred") holy.push([X, Y]); else if (e === "acid") o.push([X, Y, [.22, .95, .38]]); else if (e === "charged") o.push([X, Y, [.35, .55, 1]]); } }
  ooze = apart(o, 66); pyres = apart(fires, 50); rim(spillTo, CW, CH, 1, 4); }
// what has taken root, and where the weather has been sent away: both spread softly between the game's tiles
const root = new Float32Array(M.W * M.H), rootTo = new Float32Array(M.W * M.H), hush = new Float32Array(M.W * M.H), hushTo = new Float32Array(M.W * M.H); let garden = new Map();
function sow(a, list) { a.fill(0); const on = new Set(list); for (const c of on) { const X = c % CW * 2, Y = (c / CW | 0) * 2; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) { const k = idx(X + i, Y + j); if (!inMap(X + i, Y + j) || M.solid[k]) continue; a[k] = Math.max(a[k], !i && !j ? 1 : (!j && on.has(c + i)) || (!i && on.has(c + j * CW)) ? .95 : i && j ? .34 : .58); } } rim(a, M.W, M.H, 2); }
function rooted(first) { const now = new Map(), burning = new Set(st.props.filter(p => p[2].includes("fire")).map(p => p[1] * CW + p[0]));
  for (const t of st.things) if (t[0] === "plant") { const c = t[2] * CW + t[1]; now.set(c, garden.get(c) ?? (first ? st.turn - 8 - hash(c, 4) * 20 : st.turn)); }
  if (!first) for (const c of garden.keys()) if (!now.has(c) && cells[c]) { const X = (c % CW * 2 + .5) * T, Y = ((c / CW | 0) * 2 + .5) * T + 5; burst(X, Y, burning.has(c) ? "" : S.weed, burning.has(c) ? 40 : 12, burning.has(c) ? [1, .5, .15] : BLOOM, .8); if (!burning.has(c)) burst(X, Y, "", 16, [.35, .7, .3], .6); }
  garden = now; sow(rootTo, now.keys()); sow(hushTo, st.hush); }

// ================================================================ words on the screen
const logEl = $("log"), placeEl = $("place"), tip = $("tip"); let placeT = 0, room = -1, region = "";
function say(t, soft) { const p = document.createElement("p"); p.textContent = t; if (soft) p.className = "soft"; logEl.append(p); while (logEl.children.length > 5) logEl.firstChild.remove(); [...logEl.children].forEach((c, i, a) => c.style.opacity = 1 - (a.length - 1 - i) * .17); setTimeout(() => p.style.opacity = 0, 11000); }
function announce(a, c) { placeEl.innerHTML = ""; const b = document.createElement("b"), i = document.createElement("i"); b.textContent = a; i.textContent = c; placeEl.append(b, i); placeEl.classList.add("on"); clearTimeout(placeT); placeT = setTimeout(() => placeEl.classList.remove("on"), 3400); }
// what lies about: a sprite, a name, what to do about it, a light
const DOORS = { archive: "a book as tall as you, standing open", garden: "an arch cut in a hedge", foundry: "a furnace hatch", marsh: "a boat, stood on its end", catacomb: "the lid of a coffin", observatory: "a door full of stars", spire: "a sheet of ice", wastes: "a tent with nobody in it", hall: "a plain white door" };
const leads = v => S.regions.find(r => r.id === v[0]), DOORLIGHT = { archive: [1, .74, .40], garden: [1, .66, .74], foundry: [1, .46, .16], marsh: [.62, 1, .52], catacomb: [.72, .56, 1], observatory: [.52, .66, 1], spire: [.72, .94, 1], wastes: [1, .80, .44], hall: [.86, .90, 1] };
const THING = {
  watcher: ["", ""], gift: ["", ""],
  door: ["", "a door", "walk into it"],
  gate: ["", ["a way down", "the way up"], ["> to go down", "< to climb"]], grave: ["grave", "a grave marker", "G to read it"], item: ["urn", "something someone dropped"], cache: ["chest", "a sealed cache", "", [1, .74, .34]],
  corpse: ["", ""], plant: ["", S.weed ? `a weed called ${S.weed}` : "a weed", "a to harvest"], lore: ["tome", "a page of older history", "", [1, .84, .50]], mark: ["page", "a note in the margin", "", [.9, .82, .6]],
  locus: ["", "a listening place", "", [.72, .60, 1]], bench: ["", "a fabricator", "stand here with matter to spend, and it forges you a sigil"], terminal: ["terminal", "a terminal", "it speaks to whoever stands on it", [.36, 1, .74]], portal: ["", "a flickering gate", "> to step through", [.70, .46, 1]],
  shrine: ["shrine", "a shrine of renunciation", "a to give something up", [1, .80, .46]], salvage: ["urn", "salvage"], heap: ["heap", "a heap of scrap"], sigil: ["", ""], crystal: ["", "an unstable crystal", "shove it or throw scrap at it"], trap: ["trap", "a trap", "a to disarm it", [1, .36, .18]], scar: ["", ""],
};
// the verbs you can carry: a colour, and what each one does
const RUNE = { recall: [[.42, 1, .58], "it mends you"], phase: [[.68, .48, 1], "changes your place with a foe's"], rally: [[1, .70, .28], "sets off every mark near you"], ward: [[.36, .78, 1], "turns the marks about you"], echo: [[.86, .90, 1], "lays the last blast again"],
  enrage: [[1, .30, .18], "a fallen creature's temper"], shield: [[.60, .80, .90], "a fallen creature's hide"], spit: [[.60, 1, .30], "a fallen creature's reach"], blink: [[.80, .55, 1], "a fallen creature's step"], summon: [[1, .48, .72], "a fallen creature's call"], split: [[.50, 1, .85], "a fallen creature's trick"] };
// ways to be something else: a colour, and what it is like
const WAYS = { lantern: [[1, .74, .34], "Your head is a lamp. You see much further."], drift: [[.55, .80, 1], "You hang from an umbrella. Nothing on the ground can hurt you, except a mark."], hush: [[.90, .88, .96], "You have long ears. Nothing is afraid of you, nothing attacks you, and you strike nobody."],
  eyeless: [[1, .42, .52], "You are mostly an eye. You see the whole of wherever you are."], small: [[.60, 1, .62], "You are very small. Nothing notices you, and you cannot strike."], echo: [[1, .84, .42], "Your head is a horn. The rooms you pass say what is written in them."] };
const hueOf = v => RUNE[v]?.[0] || [1, .8, .4], BLOOM = [[1, .74, .34], [1, .46, .62], [.66, .62, 1], [.46, .92, 1], [1, .92, .62]][Math.abs(seedOf(S.weed)) % 5];
const named = t => { const [k, , , v] = t, q = THING[k][1]; return k === "sigil" ? `${v.name} sigil${v.note ? ` of ${v.note}` : ""}` : k === "door" ? DOORS[leads(v).biome] : k === "gate" ? q[v[0]] + (v[1] ? ` to ${v[1]}` : "") : k === "corpse" ? `what is left of ${v.who || "one of them"}${v.holds ? `, still full of ${v.holds}: shove it or throw scrap at it` : ""}` : k === "trap" ? `a ${v} trap` : q; };
const beyond = v => v[0] === "hall" ? "the way back to the hall" : v[1] ? `${leads(v).name}${v[2] ? ". Nothing there is dark any more" : ""}` : v[3] ? "it was not here before" : "you have not been through it";
const sealed = t => t[0] === "gate" && !t[3][0] && st.lamps.find(l => l[0] === t[1] && l[1] === t[2] && l[2] < l[3]), todo = t => sealed(t) ? (l => `sealed. ${l[3] - l[2]} more of its lamps to light${l[5] ? ": one for each warden below" : ", one for each room here"}`)(sealed(t)) : t[0] === "sigil" ? RUNE[t[3].base.toLowerCase()]?.[1] || "" : t[0] === "door" ? beyond(t[3]) : t[0] === "gate" ? THING.gate[2][t[3][0]] : (t[0] === "crystal" ? `${t[3].holds}. When it bursts, ${BURSTS[t[3].holds]}` : THING[t[0]][2]) || "";
Object.assign(THING, MORE.things);
const NAMED = k => THING[k][1] || k === "sigil" || k === "corpse";
const menu = $("menu"); let ask = null;
function panel(m) { ask = m; menu.hidden = !m; menu.className = ""; $("c").classList.toggle("back", !!m); if (!m) return reach(); held.clear(); run = null; menu.innerHTML = ""; const add = (t, c, k) => { const e = document.createElement(t); e.textContent = c; if (k) e.className = k; menu.append(e); return e; };
  menu.setAttribute("aria-label", m.title); add("h2", m.title); m.lines.forEach(l => l && add("p", l, /^> \w/.test(l) ? "mine" : "")); m.options.forEach((o, i) => { const b = add("button", o); b.dataset.n = "123456789"[i] || ""; b.onclick = () => choose(i); });
  if (m.do !== "new") { const b = add("button", m.options.length ? "Leave it" : "Close", "quiet"); b.onclick = () => choose(-1); } menu.scrollTop = m.do === "talk" || m.title === "What has happened" ? 1e6 : 0; menu.querySelector("button").focus({ preventScroll: true }); reach(); }
function choose(i) { const m = ask; panel(null); if (m.pick) return i >= 0 && m.pick(i); if (i >= 0 || m.do === "talk" || m.do === "act") send(m.do, i); }

// ================================================================ things in the air
const bits = []; let shake = 0, stop = 0, hurt = 0, pulse = null; const flashes = [];
const bit = o => { if (bits.length < 900) bits.push({ vx: 0, vy: 0, vh: 0, h: 0, g: 120, life: 1, t: 0, ch: 0, c: [1, .8, .4], k: 1, ...o }); };
function burst(x, y, text, n, c, pow = 1) { for (let i = 0; i < n; i++) { const a = Math.random() * 6.28, v = (20 + Math.random() * 70) * pow; bit({ x, y, h: 8 + Math.random() * 14, vx: Math.cos(a) * v, vy: Math.sin(a) * v * .7, vh: 30 + Math.random() * 80 * pow, life: .9 + Math.random() * 1.8, ch: text ? text.charCodeAt(i % text.length) : 0, c, k: 1.1 }); } }
const flies = Array.from({ length: INDOORS ? 0 : 60 }, (_, i) => ({ s: i * 13.7, x: hash(i, 1, 9) * PW, y: hash(i, 2, 9) * PH }));
const leaves = Array.from({ length: INDOORS ? 0 : 50 }, (_, i) => ({ s: i * 7.3, x: hash(i, 3, 9) * PW, y: hash(i, 4, 9) * PH }));

// ================================================================ acting it out
let busy = false, soon = [], alarm = false; const later = (t, f) => soon.push([time + t, f]);
const find = id => id === me.id ? me : who.find(w => w.id === id);
async function send(verb, arg) { if (busy) return null; busy = true; let r;
  try { const q = await fetch("/act", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ do: verb, arg, realm: S.id }) }); if (!q.ok) throw 0; r = await q.json(); }
  catch { held.clear(); run = null; say("The archive does not answer. Reload the page to go on from here."); return null; } finally { busy = false; }
  // ponytail: new ground means a fresh page. The engine remembers everything, so nothing is lost but a blink.
  if (r.realm) { busy = true; setHere("strides", strides); document.body.classList.add("dark"); setTimeout(() => location.reload(), calm ? 0 : 480); return null; }
  hear(r.state); if (r.menu) panel(r.menu); return r; }
function move(o, x, y) { const dx = nigh(x - o.x, LX / T), dy = nigh(y - o.y, LY / T); if (dx) o.face = dx > 0 ? 1 : -1; Object.assign(o, { fx: x - dx, fy: y - dy, x, y, mt: 0 }); o.step = (o.step || 0) + 1; }
function blink(o, x, y) { const c = o === me ? [.7, .6, 1] : o.tint; for (const [a, b] of [[o.x, o.y], [x, y]]) burst((a + .5) * T, (b + .5) * T, "", 26, c, .8); Object.assign(o, { x, y, fx: x, fy: y, mt: 1 }); }
const go2 = (o, x, y) => { if (x === o.x && y === o.y) return; Math.max(Math.abs(nigh(x - o.x, LX / T)), Math.abs(nigh(y - o.y, LY / T))) > 4 ? blink(o, x, y) : move(o, x, y); };
// while you only walk, the desk slides away and there is nothing but the place. It comes back when something wakes,
// when you stop and wonder, or when you reach for it
let strides = +(getHere("strides") || 0), stirred = 0;
function quiet() { const q = strides > 3 && !ask && !aim && time - stirred < 9 && !(mouse.on && mouse.y > innerHeight - 130 && time - mouse.at < 3); document.body.classList.toggle("quiet", q); }
function hear(s) { if (!s.fx.some(f => f.t === "door")) return take(s); busy = true; document.body.classList.add("dark");      // through a door: the eye shuts, and opens somewhere else
  setTimeout(() => { busy = false; Object.assign(me, { x: s.me.x * 2, y: s.me.y * 2, fx: s.me.x * 2, fy: s.me.y * 2, mt: 1 }); strides++; stirred = time; if (run?.do === "goto") run = null; take(s); cam.set = 0; document.body.classList.remove("dark"); }, calm ? 0 : 420); }
function take(s) { st = s; alarm = s.fx.some(f => f.t === "hit" && f.b === me.id);
  if (s.me.x * 2 !== me.x || s.me.y * 2 !== me.y) { strides++; stirred = time; } if (s.marks.length || s.me.hp < s.me.max * .6 || s.actors.some(a => a.foe && !a.asleep) || s.fx.some(f => f.t === "hit" || f.t === "relit" || f.t === "open")) strides = 0;
  me.was = at(me); me.ride = null; const ride = !calm && s.fx.find(f => f.t === "ride" && f.me); if (ride) { board(ride); Object.assign(me, { x: s.me.x * 2, y: s.me.y * 2, fx: s.me.x * 2, fy: s.me.y * 2, mt: 1 }); } else go2(me, s.me.x * 2, s.me.y * 2); me.hp = s.me.hp; me.max = s.me.max;
  const here = new Set(s.actors.map(a => a.id)), slain = new Set(s.fx.filter(f => f.t === "die").map(f => f.b));
  for (const a of s.actors) { const w = find(a.id); if (!w) { meet(a); if (a.foe && !met.has(a.id)) { met.add(a.id); alarm = true; } continue; } const { x, y, ...rest } = a; Object.assign(w, rest); go2(w, x * 2, y * 2); }
  for (let i = who.length; i--;) if (!here.has(who[i].id) && !slain.has(who[i].id)) who.splice(i, 1);
  let t = 0; for (const f of s.fx) { if (f.t === "hit") { later(t, () => strike(f)); t += f.a === me.id ? .10 : .07; } else if (f.t === "die") later(t, () => fall(f)); else if (f.t === "bolt") later(t + Math.random() * .2, () => bolt(f)); else if (ACT[f.t]) { const T0 = t; later(t, () => ACT[f.t](f, T0)); if (f.t === "swing") t += .03; } else later(t, () => mark(f)); }
  for (const [m, tag] of s.log) say(m, tag === "ambient");
  sight(); spillage(); rooted(); footing(); carry(); hud();
  if (!s.alive || s.won) { const k = "lit:" + S.world, was = +(getKept(k) || 0), n = s.score, room = c => `${c} room${c === 1 ? "" : "s"}`; if (n > was) setKept(k, n);
    setTimeout(() => panel({ do: "new", title: s.won ? "The archive is lit" : "Your candle goes out", lines: [`You lit ${room(n)}${s.won ? " and the heart of it all" : ""}.`, n > was && was ? `The furthest anyone has come. It was ${was}.` : was > n ? `The furthest anyone has come is ${room(was)}.` : ""], options: ["Begin again"] }), s.won ? 5200 : 1500); } }
function strike(f) { const a = find(f.a), b = find(f.b), [x, y] = b ? at(b) : [(f.at[0] * 2 + .5) * T, (f.at[1] * 2 + .5) * T]; if (!seen[idx(f.at[0] * 2, f.at[1] * 2)]) return;
  if (a) { const dx = f.at[0] * 2 - a.x, dy = f.at[1] * 2 - a.y; a.lx = Math.sign(dx); a.ly = Math.sign(dy); a.lt = 0; if (dx) a.face = Math.sign(dx); }
  if (b) b.flash = 1; if (b === me) { hurt = 1; shake = 5; burst(x, y, "", 9, [1, .25, .15]); return number(x, y, f.n, [1, .34, .22]); }
  const c = b?.tint || [1, .8, .5]; if (a === me) { stop = .05; shake = 4; } burst(x, y, b?.text || "", 14, c); flashes.push({ x, y, c, t: 0 }); number(x, y, f.n, [1, .92, .7]); }
function fall(f) { const w = find(f.b); if (w === me) { hurt = 1; shake = 12; return burst(...at(me).slice(0, 2), S.world.replace(/\s/g, ""), 120, [1, .3, .2], 1.6); } if (!w) return; const [x, y] = at(w); who.splice(who.indexOf(w), 1); if (!seen[idx(w.x, w.y)]) return;
  stop = .1; shake = 9; burst(x, y, w.text, w.boss ? 300 : 150, w.tint, 1.7); burst(x, y, "", 40, [1, .9, .6], 2); flashes.push({ x, y, c: [1, .85, .5], t: -.25 }); }
function mark(f) { const o = find(f.b); if (!o) return; const [x, y] = at(o); if (f.t === "hurt") { if (o === me) { hurt = Math.max(hurt, .45); burst(x, y, "", 5, [.6, 1, .3], .5); } if (seen[idx(o.x, o.y)]) number(x, y, f.n, [.7, 1, .4]); o.flash = .6; }
  else if (f.t === "mend") { if (f.n > 1) for (let i = 0; i < 9; i++) bit({ x: x + (Math.random() - .5) * 20, y, vh: 24, g: 0, life: 1, c: [.5, 1, .7], k: .8 }); }
  else if (f.t === "cast") cast(f.what.toLowerCase(), x, y, f.broke); else if (f.t === "forge") forging(f.what.toLowerCase(), x, y, f.tier);
  else if (f.t === "fray") { const c = hueOf(f.what.toLowerCase()); burst(x, y, "", 12, [.5, .7, 1], .8); if (f.broke) shatter(x, y, c); } }
// ---- the point of it all: words taken, and words brought home
const home = new Set(st.lit), heldNow = new Float32Array(M.W * M.H), heldAt = new Float32Array(M.W * M.H), heldTex = new Uint8Array(M.W * M.H); let glance = null, dusky = true;
for (let k = 0; k < heldNow.length; k++) { const p = S.places[M.room[k] - 1]; heldNow[k] = !p || !p.title || (S.depths && !p.heart) ? .5 : home.has(p.id) ? 1 : 0; heldTex[k] = heldNow[k] * 255; }
function warm(dt) { if (!dusky) return; dusky = false; for (let k = 0; k < heldNow.length; k++) if (heldAt[k]) { dusky = true; if (time < heldAt[k]) continue; heldNow[k] += dt * 1.9; if (heldNow[k] >= 1) { heldNow[k] = 1; heldAt[k] = 0; } heldTex[k] = heldNow[k] * 255; }
  gl.bindTexture(gl.TEXTURE_2D, tx.held); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, M.W, M.H, gl.RED, gl.UNSIGNED_BYTE, heldTex); }
const cry = (w, x, y, c, h = 34) => [...w].forEach((d, i) => d !== " " && bit({ x: x + (i - (w.length - 1) / 2) * 6, y: y + 3, h, vh: 20, g: 12, life: 1.25, ch: d.charCodeAt(0), c, k: 1.4 }));
setTimeout(() => Object.assign(ACT, MORE.acts));
const px2 = ([x, y]) => [(x * 2 + .5) * T, (y * 2 + .5) * T], hueFor = k => KIND[k]?.[1] || [1, .74, .34]; let said = 0;
const ACT = {
  become(f) { const [x, y] = at(me), c = WAYS[f.what]?.[0] || [1, .42, .36]; stop = .06; for (let i = 0; i < 3; i++) hoop(x, y + 4, 40 - i * 8, 4, .5 + i * .12, c, { n: 50 }); burst(x, y, "", 40, c, .9); flashes.push({ x, y, c, t: -.1 }); if (f.what) say(WAYS[f.what][1]); },
  rig(f) { const [x, y] = px2(f.at), c = RIGHUE[f.what], [i, j] = f.way; stop = .05; shake = 7; hoop(x, y + 4, 4, 58, .5, c, { n: 60, z: 12 }); flashes.push({ x, y, c, t: -.15 }); burst(x, y, "", 26, c, 1.2);
    for (let k = 0; k < 44; k++) { const v = 120 + Math.random() * 190, s = (Math.random() - .5) * 60; bit({ x, y, h: 10 + Math.random() * 12, vx: i * v - j * s, vy: (j * v + i * s) * .9, vh: 10 + Math.random() * 30, g: 60, life: .4 + Math.random() * .5, c, k: 1.4 }); } },
  // something slides, or flies, from one tile to another, trailing what it is made of
  shove(f) { const [x, y] = px2(f.at), [X, Y] = px2(f.to), n = Math.max(4, Math.hypot(X - x, Y - y) / 5 | 0), z = f.by ? 34 : 5; shake = Math.max(shake, f.what === "wall" || f.what === "pair" ? 8 : 4); if (f.what === "wall" || f.what === "pair") { stop = .06; hoop(x + f.way[0] * 14, y + f.way[1] * 14, 3, 26, .25, [1.1, .95, .7], { n: 34 }); burst(x + f.way[0] * 14, y + f.way[1] * 14, "", 18, [1, .85, .6], 1); return; }
    for (let i = 0; i < n; i++) later(i / n * .16, () => bit({ x: lerp(x, X, i / n), y: lerp(y, Y, i / n) + 6, h: 4 + z * Math.sin(i / n * Math.PI), g: 0, life: .35, c: [1, .8, .5], k: 1.6 })); },
  throw(f) { const [x, y] = px2(f.at), [X, Y] = px2(f.to), d = .16; for (let i = 0; i < 4; i++) bit({ x, y, h: 14, vx: (X - x) / d, vy: (Y - y) / d, vh: 12, g: 150, life: d + i * .01, c: [1.1, .9, .6], k: 2 }); later(d, () => { burst(X, Y, "", 10, [1, .85, .6], .8); hoop(X, Y, 2, 16, .2, [1, .85, .6], { n: 18 }); }); },
  burst(f) { const [x, y] = px2(f.at), e = ELEMENTS[f.what], c = EL[e]; stop = .04; shake = Math.max(shake, e === "fire" ? 10 : 6); burst(x, y, "", 34, c, 1.3); flashes.push({ x, y, c, t: -.1 });
    if (e === "water") for (let i = 0; i < 4; i++) later(i * .07, () => hoop(x, y, 6, 150, .55, c, { n: 90 }));                       // it goes out
    else if (e === "light") for (let i = 0; i < 4; i++) later(i * .07, () => hoop(x, y, 150, 4, .5, c, { n: 90 }));                  // it comes in
    else if (e === "ice") for (let i = 0; i < 3; i++) hoop(x, y, 4, 40 + i * 32, .3 + i * .12, c, { n: 12, six: 1 });
    else if (e === "acid") for (let i = 0; i < 26; i++) later(hash(i, 3) * .7, () => bit({ x: x + (hash(i, 1) - .5) * 110, y: y + (hash(i, 2) - .5) * 90, h: 2, vh: 34, g: 30, life: .7, c, k: 2 }));
    else if (e === "charge") { for (const o of st.fx.filter(o => o.t === "burst")) { const [X, Y] = px2(o.at), n = Math.hypot(X - x, Y - y) / 4 | 0; for (let i = 0; i < n; i++) bit({ x: lerp(x, X, i / n) + (hash(i, X) - .5) * 14, y: lerp(y, Y, i / n) + (hash(i, Y) - .5) * 14, h: 16, g: 0, life: .22 + hash(i, 7) * .2, c, k: 2.4 }); } hoop(x, y, 4, 60, .25, c, { n: 60 }); }
    else for (let i = 0; i < 2; i++) later(i * .05, () => hoop(x, y, 4, 150, .4, c, { n: 90 })); },
  build(f) { const [x, y] = px2(f.at), c = RIGHUE[f.what]; shake = 6; for (let i = 0; i < 3; i++) later(i * .08, () => hoop(x, y + 8, 34 - i * 8, 6, .3, c, { n: 40 })); burst(x, y, f.what, 24, c, 1); },
  wake(f) { const o = find(f.b); if (!o || !seen[idx(o.x, o.y)]) return; const [x, y] = at(o); alarm = true; run = null; shake = Math.max(shake, 3); cry("!", x, y, [1, .42, .22], 44); hoop(x, y, 6, 46, .5, [1, .36, .2], { n: 70 }); burst(x, y, o.text, 26, o.tint, .9); },
  call(f) { const [x, y] = px2(f.at); alarm = true; run = null; shake = Math.max(shake, 4); for (let i = 0; i < 4; i++) later(i * .12, () => hoop(x, y, 8, 90 + i * 34, .7, [1, .4, .85], { n: 110 })); cry(f.what, x, y, [1, .5, .9], 44); },
  answer(f) { const a = find(f.a), b = find(f.b); if (!b) return; const [x, y] = at(b), c = [1, .4, .85]; shake = 8; stop = .06; for (let i = 0; i < 3; i++) hoop(x, y, 60 + i * 24, 6, .4 + i * .1, c, { n: 90 }); burst(x, y, f.what, 40, c, 1.2); flashes.push({ x, y, c, t: -.1 }); if (a) { const [X, Y] = at(a); for (let i = 0; i < 40; i++) bit({ x: lerp(X, x, i / 40), y: lerp(Y, y, i / 40), h: 14, g: 0, life: .5 + i * .01, c, k: 1.6 }); } },
  snap(f) { const b = find(f.b); if (!b) return; const [x, y] = at(b); stop = .08; shake = 8; cry(TIMES[b.chain] || "snap", x, y, [1, .6, .95], 40); hoop(x, y, 6, 74, .5, [1, .4, .85], { n: 100 }); burst(x, y, b.title || "", 46, [1, .5, .9], 1.4); },
  lay(f) { const a = find(f.a), c = ELS[f.what]; if (a) { const [tx] = f.tiles[0]; a.face = Math.sign(tx * 2 - a.x) || a.face; a.flash = .6; }
    for (const t of f.tiles) later(t[2] * .06, () => { const [x, y] = px2(t); hoop(x, y, 22, 5, .24, c, { n: f.tiles.length > 40 ? 12 : 24 }); if (a && f.tiles.length < 40) { const [ax, ay] = at(a), d = .22; for (let i = 0; i < 4; i++) bit({ x: ax, y: ay, h: 14, vx: (x - ax) / d, vy: (y - ay) / d, g: 100, vh: 8, life: d, c, k: 1.5 }); } }); },
  // it goes off link by link, so you can watch the chain run
  boom(f) { const big = f.tiles.length, per = Math.max(3, Math.min(16, 420 / big | 0)), hot = Math.min(1, 14 / big); for (const [tx, ty, n, mask, link, steam] of f.tiles) later(link * .055, () => { if (!seen[idx(tx * 2, ty * 2)]) return; const [x, y] = px2([tx, ty]), c = mixOf(mask);
      if (steam) for (let i = 0; i < 8; i++) bit({ x: x + (Math.random() - .5) * 24, y: y + (Math.random() - .5) * 16, vh: 26 + Math.random() * 30, g: -6, life: 1.2, c: [.7, .8, .9], k: .6 }); if (!n) return;
      blasts.push({ x, y, c, hot, t: 0, life: .5 }); shake = Math.max(shake, Math.min(9, 3 + n * .1 + big * .05)); c.forEach((e, i) => { hoop(x, y, 3, 19 + i * 6, .26 + i * .05, e, { n: 26 }); burst(x, y, "", Math.max(2, per / c.length | 0), e, .8 + c.length * .3); }); if (big < 12 || (tx + ty * 3) % (1 + big / 6 | 0) === 0) flashes.push({ x, y, c: c[0], t: 0 });
      if (mask & 4) for (const [ux, uy, , m2, l2] of f.tiles) if (l2 === link + 1 && m2 & 4 && Math.abs(ux - tx) + Math.abs(uy - ty) === 1) { const [X, Y] = px2([ux, uy]); for (let i = 0; i < 6; i++) bit({ x: lerp(x, X, i / 6) + (Math.random() - .5) * 6, y: lerp(y, Y, i / 6) + (Math.random() - .5) * 6, h: 5, g: 0, life: .22, c: [1.2, 1.2, .7], k: 2 }); } });
    const deep = Math.max(...f.tiles.map(t => t[4])), kinds = Math.max(...f.tiles.map(t => mixOf(t[3]).length)); if (big > 11 || kinds > 2) later(deep * .055, () => { stop = .09; pulse = { ...(([x, y]) => ({ x, y }))(px2(f.tiles[0])), t: 0, thin: 1 }; }); },
  spark() { const [x, y] = at(me); hoop(x, y, 26, 4, .35, [1, .86, .5], { n: 40 }); const e = document.querySelector(".sparks"); if (e) { e.classList.remove("hit"); void e.offsetWidth; e.classList.add("hit"); } },
  hall(f) { later(6.4, () => announce("The last way down is open", f.new ? "A door stands in the hall. It was not there before" : "It is behind a door in the hall")); },
  learn(f) { later(5.2, () => { announce(f.what, `${ORDER.indexOf(f.what) + 1}: ${f.line}`); const [x, y] = at(me); for (let i = 0; i < 4; i++) hoop(x, y, 4, 40 + i * 26, .6 + i * .15, hueOf(f.what.toLowerCase()), { n: 90 }); }); },
  art(f) { const v = f.what, c = hueOf(v.toLowerCase()), [x, y] = px2(f.at), [a, b] = px2(f.was); stamp(v.toLowerCase(), x, y, c); shake = Math.max(shake, 5); stop = .05;
    if (v === "Phase") { for (let i = 0; i < 9; i++) { ghost(lerp(a, x, i / 8), lerp(b, y, i / 8), c, .4 + i * .08); hoop(lerp(a, x, i / 8), lerp(b, y, i / 8), 3, 11, .3, c, { n: 14 }); } hoop(a, b, 34, 2, .4, c); hoop(x, y, 2, 34, .4, c); }
    else if (v === "Rally") for (let i = 0; i < 4; i++) hoop(x, y, 4, 70 + i * 22, .3 + i * .07, c, { n: 110 });
    else if (v === "Ward") for (let i = 0; i < 3; i++) hoop(x, y, 120 - i * 26, 14, .36 + i * .08, c, { n: 100, six: 1, z: i * 10 });
    else if (v === "Recall") { const d = f.way || [0, 0]; for (let i = 0; i < 60; i++) bit({ x: x + (Math.random() - .5) * 230, y: y + (Math.random() - .5) * 200, h: 4, g: 0, vx: d[0] * 170, vy: d[1] * 170, life: .3, c, k: 1.4 }); }
    else for (const t of st.marks) { const [X, Y] = px2(t); hoop(X, Y, 28, 3, .4, c, { n: 30 }); } },
  boon(f) { const b = st.boons.find(b => b[0] === f.what), el = document.querySelector(`#boons [data-k="${f.what}"]`); if (el) { el.classList.remove("hit"); void el.offsetWidth; el.classList.add("hit"); } if (!b || time - said < .16) return; said = time; const [x, y] = at(me); cry(b[2], x, y - 2, hueFor(f.what), 46); },
  relit(f) { const i = S.places.findIndex(p => p.id === f.note), p = S.places[i], [x0, y0] = px2(f.at), c = hueFor(f.what); if (!p) return void home.add(f.note); const mine = []; for (let k = 0; k < heldNow.length; k++) if (M.room[k] === i + 1) mine.push(k);
    const w = (p.text || p.title).replace(/\s+/g, ""), q = props.find(q => q.note === f.note), [hx, hy] = q ? [q.x, q.y - 8] : px2(p.at), n = f.heart ? 260 : 130;
    for (let j = 0; j < n; j++) { const k = mine[Math.random() * mine.length | 0], tx = (k % M.W + Math.random()) * T, ty = ((k / M.W | 0) + Math.random()) * T, d = .55 + Math.random() * .5; later(.25 + j / n * .55, () => bit({ x: x0, y: y0, h: 14, vx: (tx - x0) / d, vy: (ty - y0) / d, vh: 60 * d - 14 / d, g: 120, life: d, ch: w.charCodeAt(j % w.length), c: [1, .84, .5], k: 1.7 })); }
    later(1.15, () => { home.add(f.note); dusky = true; for (const k of mine) heldAt[k] = time + Math.hypot((k % M.W + .5) * T - hx, ((k / M.W | 0) + .5) * T - hy) / 210 + .001; shake = f.heart ? 14 : 7; stop = .06; for (let r = 0; r < 3; r++) hoop(hx, hy, 6, 70 + r * 46, .7 + r * .22, r ? [1, .76, .36] : c, { n: 110 }); burst(hx, hy, "", 70, c, 1.5); burst(hx, hy, w, 40, [1, .8, .4], 1.2); for (let r = 0; r < 4; r++) flashes.push({ x: hx, y: hy, c: [1, .82, .5], t: -r * .55 }); pulse = { x: hx, y: hy, t: 0 };
      announce(p.title, `${f.name}${f.chain ? `, ${TIMES[f.chain]}` : ""}: ${f.line}`); carry(f.got); });
    const door = st.lamps.find(l => l[6].includes(f.note)); if (door && !S.depths) later(1.9, () => { const [dx, dy] = px2(door), l = Math.hypot(dx - hx, dy - hy) || 1; for (let j = 0; j < 26; j++) later(j * .02, () => bit({ x: hx, y: hy, h: 26, vx: (dx - hx) / l * 300, vy: (dy - hy) / l * 300, vh: 6, g: 4, life: Math.min(1.6, l / 300), c: [1, .74, .3], k: 2 })); }); },
  open(f) { const [x, y] = px2(f.at), key = f.at.join(); shut.add(key); later(3.7, () => shut.delete(key)); later(2.9, () => { if (!st.actors.some(a => a.foe && !a.asleep)) { glance = { x, y, at: time, end: time + 3.4 }; for (let j = -11; j < 12; j++) for (let i = -13; i < 14; i++) { const X = f.at[0] * 2 + i, Y = f.at[1] * 2 + j; if (inMap(X, Y)) seen[idx(X, Y)] = Math.max(seen[idx(X, Y)], clamp((12 - Math.hypot(i, j)) / 4)); } } }); later(3.7, () => { shake = 12; for (let r = 0; r < 60; r++) bit({ x: x + (Math.random() - .5) * 50, y: y + (Math.random() - .5) * 30, h: 4, vx: (Math.random() - .5) * 120, vy: (Math.random() - .5) * 70, vh: 60 + Math.random() * 110, life: .8 + Math.random() * .7, c: [.62, .62, .68], k: 1 }); for (let r = 0; r < 4; r++) hoop(x, y, 8, 60 + r * 40, .8 + r * .2, [1, .74, .34], { n: 110 }); burst(x, y, "", 90, [1, .7, .3], 1.8); for (let r = 0; r < 5; r++) flashes.push({ x, y, c: [1, .78, .44], t: -r * .5 }); beams.push({ x, y, t: 0 }); announce(f.last ? "The last door opens" : "A way down opens", f.name || ""); }); },
  sealed(f) { const [x, y] = px2(f.at); shake = 4; hoop(x, y, 40, 26, .5, [.5, .6, .9], { n: 80 }); $("hint").textContent = "sealed: its lamps are not all lit"; },
};
const SHAPED = { jab: "jab", snare: "all the ground near you", vice: "in a band across you", sweep: "all round it", lance: "in a line", wall: "in a wall", leap: "where you stand, and it follows", cross: "in a cross", swarm: "all about you", answer: "on you, then behind it", spiral: "going round it", flicker: "in a chequer", ripple: "in rings, outward", tread: "down a road at you", cage: "in bars, then inside them", piston: "in a line, then either side", scythe: "in a half circle, hand to hand", beam: "in a line, both ways", script: "in lines, then between them", saltire: "in a slanted cross on you", verse: "in a chequer, then the rest", knights: "at a knight move, and it follows", scent: "along the way you came", star: "in a star, outward", tide: "across the whole room", closing: "from the walls in", opening: "from itself out", hours: "round the room like a clock", tiles: "in great squares, then the rest", rain: "all over the room" }, blasts = [], beams = [], shut = new Set();
// marked ground. What you see is `forecast` from marks.py: the number is what it will do, the dots are how many turns
const EL = { fire: [1.15, .36, .10], water: [.20, .62, 1.2], charge: [1.1, 1.0, .30], ice: [.66, 1.0, 1.15], acid: [.52, 1.15, .16], light: [1.2, .50, 1.05] }, ELS = Object.values(EL), mixOf = m => { const c = ELS.filter((_, i) => m >> i & 1); return c.length ? c : [[.8, .82, .86]]; };
function threats(light) { const here = st.me.x + "," + st.me.y; let lit1 = 0; const step1 = Math.max(1, Math.ceil(st.marks.length / 9));
  (peek || st.marks).forEach(([x, y, turns, n, mask, link, steam], k) => { const [X, Y] = px2([x, y]), c = mixOf(mask), near = turns === 1, dusk = [1.15, .85, .5, .36, .27][Math.min(turns, 5) - 1], beat = near ? .85 + (calm ? 0 : .4 * Math.sin(time * 11 - link * .9)) : (.62 + (calm ? 0 : .1 * Math.sin(time * 4 - turns))) / Math.sqrt(turns), under = x + "," + y === here && near && n;
    for (let q = 0; q < 4; q++) { const e = c[(q + (calm ? 0 : time * (near ? 5 : 1.4) | 0)) % c.length]; spr("threat" + q, X + (q & 1 ? 8 : -8), Y + (q > 1 ? 16 : 0), { m: 5, c: e.map(v => v * dusk), k: beat * (steam && !n ? .5 : 1) }); }
    if (n && turns < 3) { const d = String(n); [...d].forEach((v, i) => spr("n" + v, X + (i - (d.length - 1) / 2) * 11, Y + 33, { m: 6, z: under ? 9 + (calm ? 0 : 3 * Math.abs(Math.sin(time * 9))) : 26, c: near ? [1.3, 1.24, 1.1] : [.66, .64, .62], k: near ? 1.3 : .7 })); }
    if (n) { const es = ELEMENTS.filter((_, i) => mask >> i & 1), gap = Math.min(9, 24 / (es.length - 1 || 1)); es.forEach((e, i) => spr("sign" + e, X + (i - (es.length - 1) / 2) * gap, Y + 34, { m: 6, z: under ? 33 : 19, c: near ? [1.3, 1.24, 1.1] : [.8, .78, .74], k: near ? 1.2 : .7 })); }
    if (!near) if (turns > 2) [...String(turns)].forEach((d, i, a) => glyph(d.charCodeAt(0), X + (i - (a.length - 1) / 2) * 6, Y + 34, { m: 6, z: 36, c: mixOf(mask)[0].map(v => v * (.5 + 1.2 / turns)), k: .9 })); else for (let i = 0; i < turns; i++) spr({ w: 5, h: 5 }, X + (i - (turns - 1) / 2) * 8, Y + 37, { m: 3, z: 46, c: [1.2, 1.1, .8], k: 1.8 });
    if (n && !calm) for (let i = 0; i < Math.min(5, c.length + 1); i++) { const u = (time * (near ? 1.7 : .6) + hash(i, x, y)) % 1; spr({ w: 2, h: 3 }, X + (hash(i, x, 2) - .5) * 26, Y + (hash(i, y, 3) - .5) * 22 + 4, { m: 3, z: 26 * u, c: c[i % c.length], k: (1 - u) * (near ? 1.5 : .7) }); }
    if (near && k % step1 === 0 && lit1++ < 9) light(X, Y, 12, 84, c[k % c.length], .5 * beat); });
  for (const b of blasts) for (let q = 0; q < 4; q++) spr("threat" + q, b.x + (q & 1 ? 8 : -8), b.y + (q > 1 ? 16 : 0), { m: 5, c: b.c[q % b.c.length].map(v => v * 1.3 + (b.t < .09 ? 1.4 * b.hot : 0)), k: (1 + 2 * b.hot) * (1 - b.t / b.life), sway: 0 });
  for (const [x, y, n] of st.steam) { const [X, Y] = px2([x, y]); for (let i = 0; i < 9; i++) { const u = (time * .35 + hash(i, x, y)) % 1; spr({ w: 12 + u * 16, h: 9 + u * 12 }, X + (hash(i, x, 5) - .5) * 28 + Math.sin(time + i) * 3, Y + (hash(i, y, 6) - .5) * 18 + 6, { m: 3, z: u * 26, c: [.72, .80, .88], k: (1 - u) * .34 * Math.min(1, n / 2) }); } }
  for (let i = beams.length; i--;) { const b = beams[i], k = Math.min(1, b.t * 3) * Math.min(1, 3 - b.t); if (b.t > 2.9) { beams.splice(i, 1); continue; } shaft = [b.x, b.y - 4, k * 1.1]; light(b.x, b.y, 50, 230, [1, .74, .36], k * 1.4);
    for (let n = 0; n < 40; n++) { const u = (b.t * (.5 + hash(n, 1) * .5) + hash(n, 2)) % 1; spr({ w: 2, h: 3 }, b.x + (hash(n, 3) - .5) * 46, b.y + (hash(n, 4) - .5) * 26, { m: 3, z: u * 120, c: [1, .78, .4], k: k * (1 - u) * 1.8 }); } } }
function stars() { const o = st.boons.find(b => b[0] === "orrery"); if (o && st.alive && !st.marks.length) { const [x, y] = at(me); for (let i = 0; i < Math.min(3, o[1]); i++) for (let k = 0; k < 7; k++) { const a = time * 2.6 + i * 2.094 - k * .13; spr({ w: 5 - k * .6, h: 5 - k * .6 }, x + Math.cos(a) * 25, y + Math.sin(a) * 16, { m: 3, z: 13, c: [.62, .60, 1], k: 1.5 - k * .2 }); } } }
// what you have been given, kept in the corner as the things themselves
function icon(name) { const s = atlas.S[name] || atlas.S[name + "0"], c = document.createElement("canvas"); c.width = s.w; c.height = s.h; const im = new ImageData(s.w, s.h); for (let y = 0; y < s.h; y++) im.data.set(atlas.A.subarray(((s.v + y) * ATLAS + s.u) * 4, ((s.v + y) * ATLAS + s.u + s.w) * 4), y * s.w * 4); c.getContext("2d").putImageData(im, 0, 0); return c; }
function carry(fresh) { const box = $("boons"), have = new Map([...box.children].map(e => [e.dataset.k, e])); for (const [k, n, name, line] of st.boons) { let e = have.get(k); if (!e) { if (!fresh && box.dataset.on && st.fx.some(f => f.t === "relit" && f.got === k)) continue; e = document.createElement("div"); e.dataset.k = k; e.append(twice(icon(k)), document.createElement("b")); box.append(e); } e.dataset.name = name; e.dataset.tip = line; e.lastChild.textContent = k === "rack" ? st.spare : n > 1 ? n : ""; if (k === fresh) { e.classList.remove("got"); void e.offsetWidth; e.classList.add("got"); } } box.dataset.on = 1; }
// ---- the verbs, acted out
const rings = [], ghosts = [], stamps = [], bolts = [];
const hoop = (x, y, r0, r1, life, c, o = {}) => rings.push({ x, y, r0, r1, life, c, t: 0, n: 60, z: 2, ...o }), stamp = (v, x, y, c, life = 1.2) => stamps.push({ v, x, y, c, t: 0, life }), ghost = (x, y, c, life, o = {}) => ghosts.push({ x, y, c, life, t: 0, face: me.face, vx: 0, ...o });
function shatter(x, y, c) { for (let i = 0; i < 34; i++) { const a = Math.random() * 6.28, v = 50 + Math.random() * 90; bit({ x, y, h: 20, vx: Math.cos(a) * v, vy: Math.sin(a) * v * .6, vh: 40 + Math.random() * 90, life: .7 + Math.random(), c, k: 1.6 }); } }
function cast(v, x, y, broke) { const c = hueOf(v); stamp(v, x, y, c); shake = 4;
  if (v === "ward" || v === "shield") { hoop(x, y, 8, 58, .55, c, { n: 90, six: 1 }); hoop(x, y, 8, 50, .65, c, { n: 90, six: 1, z: 12 }); hoop(x, y, 6, 38, .7, c, { n: 70, six: 1, z: 24 }); pulse = { x, y, t: 0, thin: 1 }; flashes.push({ x, y, c, t: -.2 }); }
  else if (v === "phase" || v === "blink") { const [a, b] = me.was || [x, y]; for (let i = 0; i < 7; i++) ghost(lerp(a, x, i / 6), lerp(b, y, i / 6), c, .45 + i * .11); hoop(a, b, 30, 2, .5, c); hoop(x, y, 2, 30, .5, c); }
  else if (v === "recall") { const w = (S.places[room]?.text || S.world).replace(/\s/g, ""); for (let i = 0; i < 54; i++) { const a = i * .5, r = 26 + i * 1.1; later(i * .008, () => bit({ x: x + Math.cos(a) * r, y: y + Math.sin(a) * r * .7, h: 2, vx: -Math.cos(a) * r * 1.25, vy: -Math.sin(a) * r * .85, vh: 34, g: -14, life: .85, ch: w.charCodeAt(i % w.length), c, k: 1.2 })); } hoop(x, y, 48, 6, .7, c); flashes.push({ x, y, c, t: -.7 }); }
  else if (v === "rally" || v === "summon") { hoop(x, y, 90, 10, .7, c, { n: 100 }); hoop(x, y, 64, 8, .8, c, { n: 80, z: 10 }); flashes.push({ x, y, c, t: -.4 }); }
  else if (v === "echo") { stop = .28; shake = 14; for (let i = 0; i < 6; i++) ghost(x, y, c, 1.5, { vx: (i - 2.5) * 34 }); for (let i = 0; i < 4; i++) hoop(x, y, 4, 60 + i * 34, .7 + i * .25, c, { n: 100 }); flashes.push({ x, y, c: [1, 1, 1], t: -.6 }); }
  else { burst(x, y, "", 50, c, 1.3); hoop(x, y, 4, 40, .5, c); flashes.push({ x, y, c, t: 0 }); }
  if (broke) later(.35, () => shatter(...at(me).slice(0, 2), c)); }
// matter is called in, struck three times, and comes out as a word
function forging(v, x, y, tier = 0) { const c = hueOf(v), M3 = [[1, .8, .4], [.7, .8, .9], [1, .5, .3]], fy = y - 12;
  for (let i = 0; i < 60; i++) { const a = Math.random() * 6.28, r = 40 + Math.random() * 40; later(Math.random() * .3, () => bit({ x: x + Math.cos(a) * r, y: fy + Math.sin(a) * r * .7, h: 1, vx: -Math.cos(a) * r * 2.4, vy: -Math.sin(a) * r * 1.7, vh: 42, g: 0, life: .42, c: M3[i % 3], k: 1.3 })); }
  [.5, .78, 1.06].forEach((t, i) => later(t, () => { stop = .03; shake = 5 + i * 2; flashes.push({ x, y: fy, c: [1, .62, .22], t: -.05 }); hoop(x, fy, 2, 22 + i * 10, .28, [1, .7, .3], { n: 44, z: 14 }); for (let k = 0; k < 26 + i * 10; k++) { const a = Math.random() * 6.28, s = 30 + Math.random() * 110; bit({ x, y: fy, h: 15, vx: Math.cos(a) * s, vy: Math.sin(a) * s * .5, vh: 30 + Math.random() * 110, g: 240, life: .4 + Math.random() * .6, c: [1, .72, .28], k: 1.6 }); } }));
  later(1.3, () => { stamp(v, x, fy, c, 2); hoop(x, fy, 4, 50 + tier * 12, .6, c, { n: 80, z: 14 }); burst(x, fy, "", 24 + tier * 16, c, 1); flashes.push({ x, y: fy, c, t: -.5 }); }); }
const number = (x, y, n, c) => { if (n) [...String(n)].forEach((d, i) => bit({ x: x + (i - (String(n).length - 1) / 2) * 6, y: y + 2, h: 30, vh: 34, g: 34, life: .95, ch: d.charCodeAt(0), c, k: 1.5 })); };
const ring = () => { const [x, y] = at(me); pulse = { x, y, t: 0 }; };
const met = new Set();
// what you are standing on, and where you are
function footing() { const p = S.places[st.room ?? -1]; if ((st.room ?? -1) !== room) { room = st.room ?? -1; if (p?.title) announce(p.title, st.region); } else if (!p && st.region !== region) announce(st.region, st.place[1] || S.world); region = st.region;
  const { x, y } = st.me, t = st.things.find(t => t[1] === x && t[2] === y && NAMED(t[0])), n = st.actors.find(a => !a.foe && Math.max(Math.abs(nigh(a.x - x, LX / T / 2)), Math.abs(nigh(a.y - y, LY / T / 2))) === 1);
  const under = t ? named(t) + (todo(t) ? `: ${todo(t)}` : "") : n ? n.name : ""; if ($("hint").textContent !== under) $("hint").textContent = under;   // the same words set again are read out again
  $("kit").textContent = [[st.matter ? `${st.matter} matter` : "", st.weather].filter(Boolean).join("   "), st.place[1]].filter(Boolean).join("\n"); }
function read() { ring(); const [x, y] = at(me), p = S.places[room]; burst(x, y, (p?.text || st.region).replace(/\s+/g, "").slice(0, 60), 34, [1, .8, .4], .8); send("examine"); }

// ================================================================ hands
const ORDER = ["Phase", "Rally", "Ward", "Recall", "Echo"], AIMED = { Phase: 1, Recall: 1 };
const DIR = { h: [-1, 0], j: [0, 1], k: [0, -1], l: [1, 0], y: [-1, -1], u: [1, -1], b: [-1, 1], n: [1, 1] }, toDir = (x, y) => Object.keys(DIR).find(k => DIR[k][0] === x && DIR[k][1] === y);
const KEYS = { ...DIR, ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0], Home: [-1, -1], PageUp: [1, -1], End: [-1, 1], PageDown: [1, 1] };
const VERB = { ".": "wait", ">": "down", "<": "up", i: "inspect", t: "talk", e: "effect", c: "cast", f: "forge", B: "breakdown", w: "craft", s: "deploy", R: "recover", d: "shield", a: "act", m: "log", Q: "quests", C: "companions", D: "discoveries", G: "grave" };
const held = new Set(); let run = null, wait = 0, aim = null, far = false; const mouse = { x: -1, y: -1, on: 0 };
addEventListener("keydown", e => { if (e.metaKey || e.ctrlKey || e.altKey) return; const k = e.key;
  if (ask) { if (k === "Escape") choose(-1); else if (+k >= 1 && +k <= ask.options.length) choose(k - 1); else if (k === "ArrowDown" || k === "ArrowUp") { const b = [...menu.querySelectorAll("button")]; if (b.length < 2) menu.scrollTop += k === "ArrowDown" ? 66 : -66; else b[(b.indexOf(document.activeElement) + (k === "ArrowDown" ? 1 : b.length - 1)) % b.length].focus(); } else return; return e.preventDefault(); }
  const got = $("lesson").querySelector("button:enabled"); if (got && document.activeElement === got && (k === "Tab" || k === " ")) return;      // pressed, or left, like any button
  if (got && k === "Tab") { e.preventDefault(); run = null; return got.focus(); }
  if (KEYS[k]) { e.preventDefault(); run = null; if (aim) return aim(toDir(...KEYS[k])); if (e.shiftKey && k.startsWith("Arrow")) return void send("shove", toDir(...KEYS[k])); if (!held.has(k)) wait = Math.min(wait, .02); held.add(k); return; }
  if (e.repeat) return; if (aiming) unaim(); const was = run; run = null;
  if (k === " ") { e.preventDefault(); send("wait"); } else if (k === "x") read(); else if (k === "o") run = was?.do === "explore" ? null : { do: "explore" }; else if (k === "Z") run = was?.do === "dream" ? null : { do: "dream" };
  else if (+k >= 1 && +k <= 5) use(ORDER[k - 1]);
  else if (k === "p" || k === "P" || k === "z" || k === "r") HANDS.find(h => h.key === k.toUpperCase()).go(); else if (k === "g" && offered("goto")) send("goto", offered("goto")[2]); else if (k === "g") point("Travel which way?", d => run = { do: "move", arg: d });
  else if (k === "V" || k === "v" || k === "Tab") { e.preventDefault(); far = !far; cam.set = 0; } else if (k === "?") help(); else if (VERB[k]) send(VERB[k]); });
addEventListener("keyup", e => held.delete(e.key)); addEventListener("blur", () => held.clear());
addEventListener("pointermove", e => { mouse.x = e.clientX; mouse.y = e.clientY; mouse.on = 1; mouse.at = time; });
$("c").addEventListener("pointerdown", e => { mouse.x = e.clientX; mouse.y = e.clientY; if (ask) return; if (aim) { const [X, Y] = toWorld(), [x, y] = image(...at(me)), o = Math.round(Math.atan2(Y - y, X - x) / Math.PI * 4); return aim(toDir(...[[-1, 0], [-1, -1], [0, -1], [1, -1], [1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0]][o + 4])); } const [X, Y] = toWorld(), g = cellAt(X, Y);
  const w = who.find(w => { const [x, y] = image(...at(w)); return seen[idx(w.x, w.y)] && Math.hypot(X - x, Y - y + 10) < 16; }); run = { do: "goto", arg: w ? [w.x / 2, w.y / 2] : g, id: w?.id }; if (far) { far = false; cam.set = 0; } });
async function drive(dt) { wait -= dt; if (wait > 0 || busy || ask || !st.alive) return; let dx = 0, dy = 0; for (const k of held) { dx += KEYS[k][0]; dy += KEYS[k][1]; } dx = Math.sign(dx); dy = Math.sign(dy);
  if (dx || dy) { if (dx) me.face = dx; wait = .15; return void send("move", toDir(dx, dy)); }
  if (!run) return; const r = run, was = [me.x, me.y, room]; wait = r.do === "dream" ? .24 : .15;
  if (r.id) { const w = find(r.id); if (!w) { run = null; return; } r.arg = [w.x / 2, w.y / 2]; if (Math.max(Math.abs(nigh(w.x - me.x, LX / T)), Math.abs(nigh(w.y - me.y, LY / T))) <= 2) { run = null; return void (w.foe ? send("goto", r.arg) : send("talk")); } }
  const a = await send(r.do, r.arg); if (run !== r || r.do === "dream") return;
  if (!a || a.arrived || alarm || (r.do === "move" && ((me.x === was[0] && me.y === was[1]) || room !== was[2]))) run = null; }

// ================================================================ the renderer
const cv = $("c"), gl = cv.getContext("webgl2", { antialias: false, alpha: false, powerPreference: "high-performance" });
if (!gl) { say("This view needs WebGL 2."); throw new Error("no webgl2"); }
const hdr = gl.getExtension("EXT_color_buffer_float"); gl.getExtension("OES_texture_float_linear");
function program(v, f) { const p = gl.createProgram(); for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); gl.attachShader(p, o); }
  ["q", "a", "b", "c", "d"].forEach((n, i) => gl.bindAttribLocation(p, i, n)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const nm = gl.getActiveUniform(p, i).name.replace("[0]", ""); u[nm] = gl.getUniformLocation(p, nm); } return { p, u }; }
const texture = (w, h, data, i = gl.RGBA8, f = gl.RGBA, t = gl.UNSIGNED_BYTE, flt = gl.NEAREST) => { const x = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, x); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, i, w, h, 0, f, t, data); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, flt); for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); return x; };
const P = { world: program(GLSL.quad, GLSL.world), sprite: program(GLSL.spriteV, GLSL.spriteF), light: program(GLSL.quad, GLSL.light), blur: program(GLSL.quad, GLSL.blur), final: program(GLSL.quad, GLSL.final) };

const floorL = new Layer(PW, PH + PAD); paintGround(floorL, M);
{ // the one cut: a brass line through Stoicism, one side lit, one side not
  const i = S.places.findIndex(p => p.id === "stoicism"); if (i >= 0) { const X = (S.places[i].spot[0] + .5) * T | 0;
    for (let y = 0; y < PH; y++) for (let x = 0; x < PW; x++) if (M.room[idx(x >> 4, y >> 4)] === i + 1) { const k = ((y + PAD) * PW + x) * 4, q = x > X ? .42 : 1.45; if (Math.abs(x - X) < 2) { floorL.put(x, y + PAD, PAL.brass[4]); floorL.glow(x, y + PAD, [255, 190, 80], .55); } else for (let c = 0; c < 3; c++) floorL.a[k + c] = Math.min(255, floorL.a[k + c] * q); } } }
writeFloor(floorL, M, S); const wallL = floorL.copy(); paintWalls(wallL, M);
const tx = {}; for (const [n, l] of [["w", wallL], ["f", floorL]]) for (const k of "ane") tx[n + k] = texture(PW, PH + PAD, l[k]);
const atlas = buildAtlas(BLOOM.map(v => v * 255)); tx.sA = texture(ATLAS, ATLAS, atlas.A); tx.sE = texture(ATLAS, ATLAS, atlas.E);
{ const w = PW / 2, h = PH / 2, m = new Uint8Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) m[y * w + x] = M.wall[idx(x >> 3, y >> 3)];
  for (const [a, b, r] of [...trunks, ...lamps.map(l => [l.x, l.y - 2, 2])]) for (let j = -r; j <= r; j++) for (let i = -r; i <= r; i++) { const X = round1((a + i) >> 1, T, LX / 2), Y = round1((b + j) >> 1, T, LY / 2); if (i * i + j * j <= r * r && X >= 0 && Y >= 0 && X < w && Y < h) m[Y * w + X] = 1; }
  let round = null; if (LX) { const e = 64, W = w + 2 * e, H = h + 2 * e, big = new Uint8Array(W * H); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) big[y * W + x] = m[round1(y - e, T, LY / 2) * w + round1(x - e, T, LX / 2)]; const d = distance(big, W, H, 2); round = new Float32Array(w * h); for (let y = 0; y < h; y++) round.set(d.subarray((y + e) * W + e, (y + e) * W + e + w), y * w); }
  tx.sdf = texture(w, h, Uint8Array.from(round || distance(m, w, h, 2), v => Math.min(255, v * 2)), gl.R8, gl.RED, gl.UNSIGNED_BYTE, gl.LINEAR); }
tx.held = texture(M.W, M.H, heldTex, gl.R8, gl.RED, gl.UNSIGNED_BYTE, gl.LINEAR); tx.fog = texture(M.W, M.H, fogTex, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, gl.LINEAR); tx.el = texture(CW, CH, spillTex, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, gl.LINEAR);

const quad = gl.createBuffer(), inst = gl.createBuffer(), vao = gl.createVertexArray(), vai = gl.createVertexArray(), MAXI = 20000, buf = new Float32Array(MAXI * 16);
gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
for (const v of [vao, vai]) { gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0); }
gl.bindBuffer(gl.ARRAY_BUFFER, inst); gl.bufferData(gl.ARRAY_BUFFER, buf.byteLength, gl.DYNAMIC_DRAW); for (let i = 1; i < 5; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 64, (i - 1) * 16); gl.vertexAttribDivisor(i, 1); }

let RW, RH, px, G = {};
const target = (...t) => { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); t.forEach((x, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, x, 0)); gl.drawBuffers(t.map((_, i) => gl.COLOR_ATTACHMENT0 + i)); return f; };
function size() { const dpr = devicePixelRatio || 1, w = Math.max(320, innerWidth * dpr | 0), h = Math.max(240, innerHeight * dpr | 0); const z = far ? Math.max(1, Math.min(w / PW, h / (PH + PAD)) | 0) : Math.max(1, Math.round(h / 312)); if (cv.width === w && cv.height === h && z === px && G.g) return; cv.width = w; cv.height = h; px = z; RW = Math.ceil(w / px) + 2; RH = Math.ceil(h / px) + 2;
  for (const k in G) k === k.toUpperCase() || k.startsWith("t") ? gl.deleteTexture(G[k]) : k === "z" ? gl.deleteRenderbuffer(G[k]) : gl.deleteFramebuffer(G[k]);
  const I = hdr ? gl.RGBA16F : gl.RGBA8, Y = hdr ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE, t = (a, b) => texture(a, b, null, I, gl.RGBA, Y, gl.LINEAR), w2 = RW >> 1, h2 = RH >> 1, w4 = RW >> 2, h4 = RH >> 2;
  G = { A: texture(RW, RH, null), N: texture(RW, RH, null), E: texture(RW, RH, null), tl: t(RW, RH), t1: t(w2, h2), t2: t(w2, h2), t3: t(w4, h4), t4: t(w4, h4) };
  G.g = target(G.A, G.N, G.E); G.z = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, G.z); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, RW, RH); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, G.z);
  G.l = target(G.tl); G.b1 = target(G.t1); G.b2 = target(G.t2); G.b3 = target(G.t3); G.b4 = target(G.t4); }
const cam = { x: 0, y: 0, set: 0 }; let camI = [0, 0], camF = [0, 0], ni = 0;
// while the whole map is on show there is one of everything; otherwise, the repeat of it nearest the middle of the screen
const image = (x, y) => far ? [x, y] : [camI[0] + RW / 2 + nigh(x - camI[0] - RW / 2, LX), camI[1] - PAD + RH / 2 + nigh(y - camI[1] + PAD - RH / 2, LY)];
const cellAt = (X, Y) => [[X, LX, CW], [Y, LY, CH]].map(([v, l, n]) => clamp(round1(Math.round((v / T - .5) / 2), 1, l / T / 2), 0, n - 1));
const toWorld = () => { const d = devicePixelRatio || 1; return [mouse.x * d / px + camI[0] + camF[0], mouse.y * d / px + camI[1] + camF[1] - PAD]; };
function spr(s, x, y, o = {}) { const a = typeof s === "string" ? atlas.S[s] : s, w = o.w || a.w, h = o.h || a.h, z = o.z || 0; if (!LX || far) return sprite(a, w, h, x, y, o);
  for (let Y = round1(y, camI[1] - PAD - 4 + z, LY); Y + PAD - h - z <= camI[1] + RH; Y += LY) for (let X = round1(x, camI[0] - w, LX); X - w <= camI[0] + RW; X += LX) sprite(a, w, h, X, Y, o); }
function sprite(a, w, h, x, y, o) { if (ni >= MAXI || x + w < camI[0] || x - w > camI[0] + RW || y + PAD - (o.z || 0) < camI[1] - 4 || y + PAD - h - (o.z || 0) > camI[1] + RH) return;
  const c = o.c || [1, 1, 1], i = ni++ * 16; buf[i] = x; buf[i + 1] = y + PAD; buf[i + 2] = o.z || 0; buf[i + 3] = o.m || 0; buf[i + 4] = w; buf[i + 5] = h; buf[i + 6] = a.u || 0; buf[i + 7] = a.v || 0; buf[i + 8] = c[0]; buf[i + 9] = c[1]; buf[i + 10] = c[2]; buf[i + 11] = o.k ?? 1; buf[i + 12] = o.sway || 0; buf[i + 13] = o.seed || 0; buf[i + 14] = o.flash || 0; buf[i + 15] = o.flip || 1; }
const glyph = (code, x, y, o) => spr("ch" + (code > 32 && code - 32 < FONT.length ? code - 32 : 10), x, y, o);
const bind = (pr, m) => { gl.useProgram(pr.p); Object.entries(m).forEach(([n, t], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(pr.u[n], i); }); };

let last = 0, time = 0;
function frame(now) {
  requestAnimationFrame(frame); let dt = Math.min(.05, (now - last) / 1000 || 0); last = now; size(); step(dt); draw(dt);
}
function step(dt) { quiet();
  drive(dt); if (stop > 0) { stop -= dt; dt *= .08; } time += dt;
  for (let i = 0; i < soon.length; i++) if (soon[i][0] <= time) soon.splice(i--, 1)[0][1]();
  for (const o of [me, ...who]) { o.mt = Math.min(1, o.mt + dt / .16); o.lt += dt * 6; o.flash = Math.max(0, o.flash - dt * 6); }
  shake = Math.max(0, shake - dt * 26); hurt = Math.max(0, hurt - dt * 2.2);
  if (pulse && (pulse.t += dt) > 1.9) pulse = null;
  for (let i = bits.length; i--;) { const b = bits[i]; b.t += dt; if (b.t > b.life) { bits.splice(i, 1); continue; } b.x += b.vx * dt; b.y += b.vy * dt; b.h += b.vh * dt; b.vh -= b.g * dt; if (b.h < 0) { b.h = 0; b.vh *= -.35; b.vx *= .5; b.vy *= .5; } }
  for (let i = flashes.length; i--;) if ((flashes[i].t += dt * 3.2) > 1) flashes.splice(i, 1);
  for (const b of beams) b.t += dt; for (const l of [rings, ghosts, stamps, bolts, blasts]) for (let i = l.length; i--;) if ((l[i].t += dt) > l[i].life) l.splice(i, 1);
  turnSky(dt); warm(dt);
  const e = 1 - Math.exp(-dt * 7); for (let i = 0; i < vis.length; i++) { vis[i] += (seen[i] - vis[i]) * e; if (vis[i] > known[i]) known[i] = vis[i]; const g = 1 - Math.exp(-dt * .8), k = i * 4; root[i] += (rootTo[i] - root[i]) * (rootTo[i] < root[i] ? e : g); hush[i] += (hushTo[i] - hush[i]) * g; fogTex[k] = vis[i] * 255; fogTex[k + 1] = known[i] * 255; fogTex[k + 2] = hush[i] * 255; fogTex[k + 3] = root[i] * 255; }
  const f = 1 - Math.exp(-dt * 3); for (let i = 0; i < spill.length; i++) { spill[i] += (spillTo[i] - spill[i]) * f; spillTex[i] = spill[i] * 255; }
  if (fires.length && Math.random() < dt * 26) { const [x, y] = fires[Math.random() * fires.length | 0]; bit({ x: x + (Math.random() - .5) * 24, y: y + (Math.random() - .5) * 14, vh: 34, vx: 5, g: -14, life: 1.1, c: [1, .55, .16], k: 1.2 }); }
}
function draw(dt) {
  const [ux, uy, mb] = at(me), [mx, my] = image(ux, uy), W = LX && !far ? [2 * T, 2 * T, LX, LY] : [0, 0, 0, 0]; const [wx0, wy0] = toWorld(), lean = mouse.on && !far ? .1 : 0, pin = (v, room, size) => W[2] ? v : size < room ? (size - room) / 2 : clamp(v, 0, size - room);
  if (glance && (time > glance.end || held.size || run)) { glance = null; sight(); } const eye = glance && time > glance.at ? glance : null, [gx, gy] = eye ? image(eye.x, eye.y) : [0, 0], ex = eye ? gx : mx + clamp((wx0 - mx) * lean, -40, 40), ey = eye ? gy : my + clamp((wy0 - my) * lean, -30, 30);
  const cx = pin(ex - RW / 2, RW, PW), cy = pin(ey + PAD - 14 - RH / 2, RH, PH + PAD);
  const k = cam.set ? 1 - Math.exp(-dt * (eye ? 3.2 : 5)) : 1; cam.set = 1; cam.x += (cx - cam.x) * k; cam.y += (cy - cam.y) * k;
  const sh = calm ? 0 : shake, X = cam.x + Math.sin(time * 71) * sh * .5, Y = cam.y + Math.cos(time * 83) * sh * .5; camI = [Math.floor(X), Math.floor(Y)]; camF = [X - camI[0], Y - camI[1]];
  const ptr = mouse.on ? toWorld() : [-999, -999];
  // ---- everything that is not nailed down
  ni = 0; const L = []; const light = (X, Y, z, r, c, k = 1) => { const [x, y] = image(X, Y); if (x + r > camI[0] && x - r < camI[0] + RW && y + PAD + r > camI[1] && y + PAD - r < camI[1] + RH) L.push([x, y, z, r, c[0] * k, c[1] * k, c[2] * k]); };
  const fl = s => .88 + .12 * vnoise(time * 7, s, 1) + .06 * Math.sin(time * 23 + s);
  heavens(light); light(mx + me.face * 7, my + 1, 15, 214, [1.0, .64, .30], (st.alive ? 1.5 : .25) * fl(1));
  if (mouse.on && !ask) light(ptr[0], ptr[1], 20, 78, [.95, .82, .58], .34);
  for (const q of props) { const f = .85 + .15 * Math.sin(time * 1.3 + q.x); const off = q.dim && q.note && !home.has(q.note), turn = off ? 0 : Math.floor(time * 3 + q.x) % 12; spr(q.s === "globe" ? "globe" + turn : q.s, q.x, q.y, { m: 1, seed: 1, ...(off ? { c: [.30, .33, .46], k: 0 } : {}) }); if (off) continue; light(q.x, q.y + 4, 22, 168, q.light, f); extras(q, q.light); }
  shaft = [0, 0, 0]; houses(light); things(light); marks(light);
  for (const l of lamps) { if (l.r && !home.has(l.r.a.id) && !home.has(l.r.b.id)) { spr("lamp", l.x, l.y, { c: [.34, .38, .52], k: 0 }); continue; } spr("lamp", l.x, l.y); light(l.x, l.y + 2, 28, 156, [1.0, .60, .24], 1.15 * fl(l.x)); }
  for (const s of scenery) { const dx = nigh(s.x - ux, LX), push = s.mode ? 0 : Math.max(0, 1 - Math.hypot(dx, nigh(s.y - uy, LY)) / 16); spr(s.s, s.x + (push ? Math.sign(dx) * push * 4 : 0), s.y, { m: s.mode, sway: s.sway, c: s.c }); }
  for (const g of glows) light(g.x, g.y, 7, TALL.has(kindOf(g)) ? 74 : 46, GLOW[kindOf(g)], .5);
  for (const [x, y, c] of ooze) light(x, y, 5, 92, c, .42 + .08 * Math.sin(time + x));
  for (const [x, y] of pyres) light(x, y, 18, 130, [1, .5, .16], 1.0 * fl(x + y));
  for (const [x, y] of fires) for (let i = 0; i < 7; i++) { const t = (time * (1.1 + hash(i, 3) * .7) + hash(x + i, y)) % 1; spr({ w: 6 - t * 4, h: 7 - t * 4 }, x + (hash(i, 1) - .5) * 24, y + (hash(i, 2) - .5) * 14 + 4, { m: 3, z: t * 22, c: [1, .62 - t * .4, .14], k: 1.5 - t }); }
  for (const [x, y] of holy) for (let i = 0; i < 3; i++) { const t = (time * .3 + hash(x + i, y)) % 1; spr({ w: 2, h: 2 }, x + (hash(i, x) - .5) * 30, y + (hash(i, y) - .5) * 24, { m: 3, z: t * 40, c: [1, .9, .5], k: (1 - t) * 1.3 }); }
  const bodies = [];
  for (const w of who) { const [x, y, b] = at(w); if (vis[idx(w.x, w.y)] < .3) continue; bodies.push([...image(x, y), 6, 0]);
    spr({ w: 20, h: 8 }, x, y + 3, { m: 4 });
    if (MORE.body?.(w, x, y, b, light)) continue;
    if (w.beast) { spr(w.beast + ((w.mt < 1 ? w.step : time * .8 + w.seed * 9 | 0) & 1), x, y + 1, { z: b, flip: w.face, flash: w.flash, c: w.side === "companion" ? [1.1, 1, .8] : undefined }); if (w.side === "companion") light(x, y + 4, 14, 80, [1, .74, .36], .5); continue; }
    if (w.side === "npc") { spr("keeper" + (Math.sin(time * 1.6 + x) > 0 ? 1 : 0), x, y, { flash: w.flash }); light(x, y + 6, 26, 90, [1, .8, .5], .42); continue; }
    const wound = w.wind, big = w.size + (wound ? 3 * Math.abs(Math.sin(time * 9)) : 0), jit = wound ? Math.sin(time * 71) * 1.3 : 0; spr({ w: big, h: big + 6 }, x + jit, y + 1, { m: 2, z: b + 1, c: wound ? (EL[w.score[0]?.[1]] || EL.fire).map((v, i) => v * (.75 + .25 * Math.sin(time * 9 + i))) : w.open ? w.tint.map(v => v * .45) : w.tint, k: w.asleep ? 0 : w.faces, seed: w.seed * 9, flash: w.flash }); light(x, y + 4, 14, w.boss ? 130 : 74, w.tint, w.foe ? .5 : .35);
    const kept = w.foe ? Math.ceil(w.motes * w.hp / w.max) : w.motes; for (let i = 0; i < kept; i++) { const s = hash(i, 5) * 6.28, r = big * .47 + hash(i, 6) * 13 + 3 * Math.sin(time * 1.9 + i), a = s + time * (.7 + hash(i, 7) * .9) * (i & 1 ? 1 : -1); glyph(w.text.charCodeAt(i % w.text.length), x + Math.cos(a) * r, y + Math.sin(a) * r * .5, { z: 6 + hash(i, 8) * big * .75 + 3 * Math.sin(time * 2 + i), c: w.tint, k: .55 + .45 * Math.sin(a) }); }
    if (w.hp < w.max || (w.foe && !w.asleep)) { const n = Math.max(1, Math.ceil(w.hp / w.max * 9)); for (let i = 0; i < 9; i++) spr("dot", x - 8 + i * 2, y + 6, { m: 6, c: i < n ? w.tint : [.2, .2, .24], k: i < n ? 1.2 : .3 }); } }
  { bodies.push([mx, my, 5, 0]); spr({ w: 16, h: 7 }, mx, my + 3, { m: 4 }); const f = me.mt < 1 ? (me.step & 1 ? 1 : 3) : 0; if (st.alive && !MORE.you?.(mx, my, mb, light)) spr("you" + (st.worn || "") + f, mx, my + 1, { z: mb + (st.worn === "drift" ? 9 + 3 * Math.sin(time * 2) : 0), flip: me.face, flash: me.flash, sway: 0 });
    if (st.held && st.alive) { spr("crystal", mx + 13, my + 2, { z: mb + 15 + (calm ? 0 : 2 * Math.sin(time * 2.4)), w: 11, h: 15, c: EL[st.held].map(q => .3 + q * .85) }); light(mx + 13, my, 16, 60, EL[st.held], .5); } }
  for (const [k, v] of Object.entries(st.toys)) MORE.toys[k]?.(v, light); for (const f of MORE.each) f(light);
  threats(light); stars(); overlay();
  // the words of each link, walking its road: from a lit room toward the next dark one
  const spoken = []; roads.forEach((r0, ri) => { const A = home.has(r0.a.id), B = home.has(r0.b.id); if (!A && !B) return; const back = B && !A, call = A !== B, r = r0, along = (q, s) => walk(q, back ? q.len - s : s), word = (back ? r.a : r.b).title, n = Math.max(1, Math.round(r.len / 330)); for (let j = 0; j < n; j++) { const head = (time * 15 + (j + ri * .37) * r.len / n) % (r.len + 90), mid = clamp(head - word.length * 3.7, 8, r.len - 8), half = word.length * 3.7, [ax, ay] = along(r, Math.max(0, mid - half)), [bx, by] = along(r, Math.min(r.len, mid + half)), fwd = Math.abs(bx - ax) > Math.abs(by - ay) * .4 ? bx > ax : by > ay;
    const [wx, wy] = along(r, mid), hush = clamp((Math.min(200, ...spoken.map(q => Math.hypot(q[0] - wx, q[1] - wy) - q[2] - word.length * 3.7)) - 8) / 30); if (hush <= 0) continue; spoken.push([wx, wy, word.length * 3.7]);
    for (let i = 0; i < word.length; i++) { if (word[i] === " ") continue; const s = head - (fwd ? word.length - 1 - i : i) * 7.5; if (s < 0 || s > r.len) continue; const [x, y] = along(r, s), f = clamp(Math.min(s, r.len - s) / 46) * hush; if (f > .1) glyph(word.charCodeAt(i), x + r.lane, y + 3, { z: 4 + Math.sin(time * 1.7 + s * .06) * 2, m: 6, c: call ? [1.25 * f, .86 * f, .36 * f] : [.55 * f, .42 * f, .24 * f], k: call ? 1.1 : .5 }); } } });
  for (const f of flies) { if (f.y > S.below * 32) continue; const x = f.x + Math.sin(time * .5 + f.s) * 34 + Math.sin(time * 1.3 + f.s * 2) * 9, y = f.y + Math.cos(time * .43 + f.s) * 24, on = Math.max(0, Math.sin(time * 1.1 + f.s)) * (1 - Math.max(sky.rain, sky.snow, sky.haze, sky.storm)); if (on > .1) { spr({ w: 2, h: 2, u: atlas.S.dot.u, v: atlas.S.dot.v }, x, y, { m: 3, z: 9 + 6 * Math.sin(time * .9 + f.s), c: [.75, 1, .45], k: on * 1.6 }); } }
  for (const f of leaves) { if (f.y > S.below * 32) continue; const t = sky.t * 9 + f.s * 40, z = 74 - (t % 74), x = f.x + Math.sin(time * .9 + f.s) * 15 + (t % 74) * (.35 + sky.storm * 2.4), i = (time * 3 + f.s | 0) % 3; spr("page" + i, x, f.y, { z, flip: i & 1 ? 1 : -1 }); }
  for (const b of bits) { const q = 1 - b.t / b.life, c = b.c.map(v => v * q); b.ch ? glyph(b.ch, b.x, b.y, { z: b.h, c, k: b.k }) : spr({ w: 2, h: 2 }, b.x, b.y, { m: 3, z: b.h, c, k: b.k * q * 1.5 }); }
  for (const f of flashes) light(f.x, f.y + 3, 16, 150, f.c, 1.0 * Math.pow(1 - Math.max(0, f.t), 2));
  const pu = pulse ? [...image(pulse.x, pulse.y), pulse.t * 210, Math.pow(1 - pulse.t / 1.9, 1.2) * (pulse.thin ? .45 : 1)] : [0, 0, 0, 0]; if (pulse) light(pulse.x, pulse.y, 20, 60 + pu[2], [1, .74, .34], pu[3] * .55);
  if (L.length > 32) { L.sort((a, b) => Math.hypot(a[0] - mx, a[1] - my) - Math.hypot(b[0] - mx, b[1] - my)); L.length = 32; }

  // ---- G-buffer
  const span = RH + 700; gl.bindFramebuffer(gl.FRAMEBUFFER, G.g); gl.viewport(0, 0, RW, RH); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.clearDepth(1); gl.clear(gl.DEPTH_BUFFER_BIT);
  gl.bindTexture(gl.TEXTURE_2D, tx.el); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, CW, CH, gl.RGBA, gl.UNSIGNED_BYTE, spillTex);
  bind(P.world, { A: tx.wa, N: tx.wn, E: tx.we, fA: tx.fa, fN: tx.fn, fE: tx.fe, el: tx.el, fog: tx.fog }); gl.uniform2f(P.world.u.map, PW, PH); gl.uniform3f(P.world.u.bloom, ...BLOOM); gl.uniform2f(P.world.u.cells, CW, CH); gl.uniform1f(P.world.u.time, time); gl.uniform2f(P.world.u.cam, ...camI); gl.uniform2f(P.world.u.me, mx, my + PAD); gl.uniform1f(P.world.u.span, span); gl.uniform4f(P.world.u.lap, ...W); gl.bindVertexArray(vao); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  bind(P.sprite, { sA: tx.sA, sE: tx.sE, fog: tx.fog }); let u = P.sprite.u; gl.uniform2f(u.map, PW, PH); gl.uniform2f(u.cam, ...camI); gl.uniform2f(u.res, RW, RH); gl.uniform2f(u.me, mx, my + PAD); gl.uniform1f(u.span, span); gl.uniform1f(u.time, time); gl.uniform4f(u.lap, ...W);
  gl.bindVertexArray(vai); gl.bindBuffer(gl.ARRAY_BUFFER, inst); gl.bufferSubData(gl.ARRAY_BUFFER, 0, buf, 0, ni * 16); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, ni);
  // ---- light
  gl.disable(gl.DEPTH_TEST); gl.bindVertexArray(vao); gl.bindTexture(gl.TEXTURE_2D, tx.fog); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, M.W, M.H, gl.RGBA, gl.UNSIGNED_BYTE, fogTex);
  gl.bindFramebuffer(gl.FRAMEBUFFER, G.l); bind(P.light, { A: G.A, N: G.N, E: G.E, sdf: tx.sdf, fog: tx.fog, held: tx.held }); u = P.light.u;
  gl.uniform2f(u.cam, ...camI); gl.uniform2f(u.map, PW, PH); gl.uniform2f(u.me, mx, my); gl.uniform2f(u.ptr, ...ptr); gl.uniform1f(u.time, time); gl.uniform1f(u.mute, S.depths ? 1 : 0); gl.uniform4f(u.pulse, ...pu); gl.uniform4f(u.sky, sky.rain, sky.snow, sky.haze, sky.gold); gl.uniform3f(u.air, ...sky.air); gl.uniform1f(u.flash, glare); gl.uniform3f(u.shaft, ...image(shaft[0], shaft[1]), shaft[2]); gl.uniform4f(u.lap, ...W);
  const l4 = new Float32Array(128), l3 = new Float32Array(96), b4 = new Float32Array(40); L.forEach((q, i) => { l4.set(q.slice(0, 4), i * 4); l3.set(q.slice(4), i * 3); }); bodies.slice(-10).forEach((q, i) => b4.set(q, i * 4));
  gl.uniform4fv(u.L, l4); gl.uniform3fv(u.C, l3); gl.uniform4fv(u.B, b4); gl.uniform1i(u.nl, L.length); gl.uniform1i(u.nb, Math.min(10, bodies.length)); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  // ---- bloom, then the screen
  const w2 = RW >> 1, h2 = RH >> 1, w4 = RW >> 2, h4 = RH >> 2; u = P.blur.u;
  for (const [src, dst, w, h, dx, dy, cut] of [[G.tl, G.b1, w2, h2, 1 / RW, 0, .62], [G.t1, G.b2, w2, h2, 0, 1 / h2, 0], [G.t2, G.b3, w4, h4, 1.5 / w4, 0, 0], [G.t3, G.b4, w4, h4, 0, 1.5 / h4, 0]]) { gl.bindFramebuffer(gl.FRAMEBUFFER, dst); gl.viewport(0, 0, w, h); bind(P.blur, { A: src }); gl.uniform2f(u.d, dx, dy); gl.uniform1f(u.cut, cut); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, cv.width, cv.height); bind(P.final, { A: G.tl, B1: G.t2, B2: G.t4 }); u = P.final.u; gl.uniform2f(u.res, cv.width, cv.height); gl.uniform2f(u.off, ...camF); gl.uniform2f(u.cam, ...camI); gl.uniform1f(u.px, px); gl.uniform1f(u.hurt, hurt); gl.uniform1f(u.time, time); gl.uniform4f(u.pulse, ...pu); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  words(ptr);
}
// ---- the sky over it all, one weather easing into the next
const WX = { "acrid haze": { haze: 1, air: [.94, 1.02, .80] }, "static storm": { storm: 1, air: [.60, .70, 1.05] }, "rising damp": { rain: 1, air: [.74, .88, 1.02] }, "ember drift": { ember: 1, air: [1.55, .80, .46] }, "cold snap": { snow: 1, air: [1.02, 1.14, 1.32] }, "hallowed calm": { gold: 1, air: [1.10, 1.0, .84] } };
const sky = { t: 0, air: [1, 1, 1], rain: 0, snow: 0, haze: 0, gold: 0, storm: 0, ember: 0 }; let glare = 0, sheet = 4;
function turnSky(dt) { const to = WX[st.weather] || {}, e = time < .2 ? 1 : 1 - Math.exp(-dt * .7); for (const k of ["rain", "snow", "haze", "gold", "storm", "ember"]) sky[k] += ((to[k] || 0) * (S.depths ? .5 : 1) - sky[k]) * e; sky.air = sky.air.map((v, i) => v + ((to.air?.[i] ?? 1) * (AIR[st.place[0]]?.[i] ?? 1) - v) * e);
  sky.t += dt * (1 + sky.storm * 5 + sky.ember); glare = Math.max(0, glare - dt * (glare > .5 ? 6 : 2.6)); if (sky.storm > .5 && (sheet -= dt) < 0) { sheet = 6 + Math.random() * 9; thunder(.34); } }
const thunder = k => { if (calm) k *= .2; glare = Math.max(glare, k); later(.13, () => glare = Math.max(glare, k * .55)); };
function bolt(f) { const x = (f.at[0] * 2 + .5) * T, y = (f.at[1] * 2 + .5) * T + 4; if (!cells[f.at[1] * CW + f.at[0]]) return thunder(.45); bolts.push({ x, y, s: Math.random() * 999, t: 0, life: .42 }); thunder(1); if (!calm) shake = 7; hoop(x, y, 2, 44, .4, [.6, .8, 1]); burst(x, y, "", 46, [.7, .85, 1], 1.4); flashes.push({ x, y, c: [.7, .85, 1.3], t: -.5 }); }
function heavens(light) { const W = RW + 60, H = RH + 150, X0 = camI[0] - 30, Y0 = camI[1] - PAD - 10, wrap = (v, o, n) => o + (((v - o) % n) + n) % n, open = (x, y) => { const a = tileX(Math.floor(x / T)), b = tileY(Math.floor(y / T)); return inMap(a, b) && hush[idx(a, b)] < .5 && vis[idx(a, b)] > .12; };
  const fall = (n, high, speed, f) => { for (let i = 0; i < n; i++) { const u = time * speed * (.8 + hash(i, 1) * .4) / high + hash(i, 2), c = Math.floor(u); f(i, wrap(hash(i, c, 3) * W * 7, X0, W), wrap(hash(i, c, 4) * H * 7, Y0, H), u - c); } };
  const D = DRIFT[st.place[0]]; if (D && st.me.y < S.below) fall(D[0], D[1], D[2], (i, x, y, t) => { if (open(x, y) && landAt(x, y) === st.place[0]) D[3](i, x, y, t); });
  if (sky.rain > .02) fall(460 * sky.rain * (S.depths ? .3 : 1), 116, 340, (i, x, y, t) => { if (!open(x, y)) return; const z = (1 - t) * 116; spr({ w: 1, h: 9 }, x + z * .13, y, { m: 8, z, sway: 1.4, c: [.50, .66, .92], k: .42 }); if (t > .93) for (const s of [-1, 1]) spr({ w: 1, h: 1 }, x + s * (2 + (t - .93) * 40), y, { m: 8, z: 2 + Math.sin((t - .93) * 45) * 3, c: [.7, .85, 1], k: .6 }); });
  if (sky.snow > .02) fall(330 * sky.snow, 104, 27, (i, x, y, t) => { if (open(x, y)) spr({ w: 1 + (i & 1), h: 1 + (i & 1) }, x + Math.sin(time * 1.1 + i) * 9 + t * 22, y, { m: 8, z: (1 - t) * 104, c: [.78, .88, 1], k: .72 }); });
  if (sky.ember > .02) { fall(260 * sky.ember, 88, 20, (i, x, y, t) => { if (open(x, y)) spr({ w: 2, h: 2 }, x + t * 60 + Math.sin(time * 1.7 + i) * 7, y, { m: 3, z: t * 88, c: [1, .62 - t * .35, .18], k: (1 - t) * (1 + .7 * Math.sin(time * 9 + i * 3)) * 1.3 }); }); fall(110 * sky.ember, 96, 13, (i, x, y, t) => { if (open(x, y)) spr({ w: 2, h: 1 }, x + t * 40 + Math.sin(time + i) * 8, y, { m: 8, z: (1 - t) * 96, c: [.36, .33, .34], k: .5 }); }); }
  if (sky.haze > .02) fall(90 * sky.haze, 60, 9, (i, x, y, t) => { if (open(x, y)) spr({ w: 2, h: 2 }, x + Math.sin(time * .7 + i) * 16 + t * 26, y, { m: 3, z: 4 + t * 50, c: [.62, .95, .20], k: Math.sin(t * 3.14) * .75 }); });
  if (sky.gold > .02) fall(110 * sky.gold, 84, 7, (i, x, y, t) => { if (open(x, y)) spr({ w: 2, h: 2 }, x + Math.sin(time * .5 + i) * 11, y, { m: 3, z: (1 - t) * 84, c: [1, .84, .46], k: Math.sin(t * 3.14) * (.5 + .45 * Math.sin(time * 1.6 + i * 2)) }); });
  if (sky.storm > .02) { fall(70 * sky.storm, 60, 130, (i, x, y, t) => { if (open(x, y)) spr({ w: 14 + hash(i, 8) * 16, h: 1 }, x + t * 150 - 60, y, { m: 8, z: 6 + hash(i, 9) * 60, c: [.34, .42, .58], k: .30 * Math.sin(t * 3.14) }); });
    fall(26 * sky.storm, 60, 34, (i, x, y, t) => { if (t > .12 || !open(x, y) || M.solid[idx(clamp(x / T | 0, 0, M.W - 1), clamp(y / T | 0, 0, M.H - 1))]) return; let a = x, z = 1; for (let k = 0; k < 9; k++) { a += hash(k, i, c9(t)) * 6 - 3; z += hash(k, i, 5) * 4; spr("dot", a, y, { z, c: [.6, .8, 1], k: 2 }); } light(x, y, 8, 46, [.4, .6, 1], .5); }); }
  for (const b of bolts) { if (b.t > .07 && b.t < .11) continue; const k = 1 - b.t / b.life, path = z => (vnoise(z / 17, b.s) - .5) * 64 * Math.min(1, z / 90) + z * .22; const run = (z0, z1, lean, q) => { for (let z = z0; z < z1; z += 3) { const dx = path(z) + (z - z0) * lean, step = Math.abs(path(z + 3) - path(z)) + 2; spr({ w: step + 5, h: 5 }, b.x + dx, b.y, { m: 8, z, seed: .4 * k * q, c: [.45, .65, 1.2], k: 1.2 }); spr({ w: step, h: 4 }, b.x + dx, b.y + .1, { m: 8, z, seed: -1, c: [.9, 1, 1.2], k: 2.2 * k * q }); } }; run(0, 330, 0, 1); run(70, 150, -.7, .5); run(130, 230, .8, .45); } }
const c9 = t => t * 60 | 0;
// ---- marks made on the air
function marks(light) {
  for (const r of rings) { const q = r.t / r.life, e = 1 - Math.pow(1 - q, 3), R = lerp(r.r0, r.r1, e); for (let i = 0; i < r.n; i++) { const a = i / r.n * 6.283 + (r.six ? .5 : 0), s = r.six ? .866 / Math.cos((a % 1.0472) - .5236) : 1; spr({ w: 2, h: r.six ? 4 : 2 }, r.x + Math.cos(a) * R * s, r.y + Math.sin(a) * R * s * .8, { m: 8, z: r.z, c: r.c, k: (1 - q) * .85 }); } }
  for (const g of ghosts) spr("you" + (g.t * 9 & 3), g.x + g.vx * Math.sin(Math.min(1, g.t / g.life) * 3.14) * .9, g.y + 1, { m: 6, flip: g.face, seed: (1 - g.t / g.life) * .7 + .01, c: g.c, k: .8 });
  for (const s of stamps) { const q = s.t / s.life; if (atlas.S["rune" + s.v]) spr("rune" + s.v, s.x, s.y + 2, { m: 6, z: 30 + (1 - Math.pow(1 - q, 3)) * 16, seed: q < .5 ? .999 : (1 - q) * 2 + .001, c: s.c.map(v => lerp(1.4, v, Math.min(1, q * 4))), k: .85 }); light(s.x, s.y, 34, 90, s.c, (1 - q) * .8); }
  // you are what you carry: each sigil keeps you company, and the worn ones flicker
  if (st.alive) { const [x, y] = at(me), n = st.sigils.length; st.sigils.forEach((s, i) => { const v = s.base.toLowerCase(), a = time * .8 + i / n * 6.283, on = s.left > 1 || vnoise(time * 9, i, 3) > .42; if (atlas.S["mini" + v]) spr("mini" + v, x + Math.cos(a) * 17, y + Math.sin(a) * 9 + 1, { m: 6, z: 13 + Math.sin(time * 2 + i) * 2, seed: on ? .999 : .35, c: hueOf(v), k: .75 + s.q * .1 }); }); } }
// ---- what lies about, and glows
const RIGHUE = { ladle: EL.fire, cask: EL.water, puffball: EL.acid, urn: EL.ice, lens: EL.light, rod: EL.charge, bellows: [1, .72, .42], press: [1, .84, .56] };
function things(light) { for (const [cx, cy, kind, cool] of st.rigs) { const X = (2 * cx + .5) * T, Y = (2 * cy + .5) * T, c = RIGHUE[kind]; spr("rig" + kind, X, Y + 10, cool ? { c: [.42, .42, .50], k: .12 } : {}); if (cool) continue; light(X, Y + 12, 16, 88, c, .62 + .12 * Math.sin(time * 2.4 + X));
    for (let i = 0; i < 5; i++) { const u = (time * .5 + hash(i, cx, cy)) % 1; spr({ w: 2, h: 2 }, X + (hash(i, cy, 3) - .5) * 26, Y + 9, { m: 3, z: 14 + u * 34, c, k: (1 - u) * 1.2 }); } }
  for (const t of st.things) { const [k, cx, cy, v] = t, X = (2 * cx + .5) * T, Yc = (2 * cy + .5) * T, Y = Yc + 7, q = THING[k], c = q[3], [ix, iy] = image(X, Y);
    if (ix < camI[0] - 90 || ix > camI[0] + RW + 90 || iy < camI[1] - PAD - 90 || iy > camI[1] + RH + 90) continue;
    if (MORE.lies[k]) { MORE.lies[k](X, Yc, v, light, cx, cy); continue; }
    if (q[0]) spr(k === "mark" ? "page" + cx % 3 : q[0], X, k === "trap" ? Y + 2 : Y - (k === "terminal" || k === "shrine" || k === "grave" ? 9 : 0), k === "trap" ? { m: 5 } : {});
    if (LIE[k]) LIE[k](X, Yc, v, light, cx, cy);
    if (c) light(X, Y, 14, 84, c, .5 + .08 * Math.sin(time * 2 + X)); } }
let shaft = [0, 0, 0];
// a house, and a light in its windows once its room is yours
function houses(light) { for (const [cx, cy, id] of S.houses) { const X = (2 * cx + .5) * T, Y = (2 * cy + 1) * T, v = Math.abs(seedOf(id)) % 3, on = home.has(id); spr("house" + v, X, Y, { m: 1 }); if (on) { spr("houselit" + v, X, Y + .1, { m: 1, k: .9 }); light(X, Y + 12, 20, 150, [1, .72, .36], .9 + .08 * vnoise(time * 2, X)); }
  else for (let i = 0; i < 4; i++) { const u = (time * .1 + hash(i, X)) % 1; spr({ w: 2, h: 2 }, X - 9 + hash(i, 2) * 18, Y + 2, { m: 3, z: u * 26, c: [.36, .44, .80], k: Math.sin(u * 3.14) * .5 }); } } }
// still loaded: its element turns over it, and it dims as the last of it goes
function loaded(X, Y, e, light, left = 12, z = 15) { const c = EL[e], k = Math.min(1, .35 + left / 9), up = z + (calm ? 0 : 2 * Math.sin(time * 3 + X)); spr("sign" + e, X, Y + 4, { m: 6, z: up, c, k: 1.25 * k }); light(X, Y + 5, 10, 70, c, .6 * k);
  for (let i = 0; i < 6; i++) { const a = i * 1.047 + (calm ? 0 : time * 2.2); spr({ w: 3, h: 3 }, X + Math.cos(a) * 12, Y + 4 + Math.sin(a) * 7, { m: 3, z: 3, c, k: 1.3 * k }); } }
const LIE = {
  watcher(X, Y) { spr("watcher", X, Y + 6, { flip: nigh(me.x * T - X, LX) > 0 ? 1 : -1, k: 0 }); },
  gift(X, Y, v, light) { const c = WAYS[v][0], z = 16 + 4 * Math.sin(time * .9); spr("way" + v, X, Y + 4, { z, k: 1.1 }); light(X, Y + 4, z + 8, 170, c, 1 + .15 * Math.sin(time * 1.3)); for (let i = 0; i < 20; i++) { const u = (time * .1 + hash(i, 7)) % 1, a = hash(i, 8) * 6.28 + time * .2; spr({ w: 2, h: 2 }, X + Math.cos(a) * (46 - u * 40), Y + 5 + Math.sin(a) * (26 - u * 22), { m: 3, z: u * 26, c, k: Math.sin(u * 3.14) }); } },
  door(X, Y, v, light) { const b = leads(v).biome, c = DOORLIGHT[b], k = v[2] ? .6 : 1; spr("door" + b, X, Y - 6); light(X, Y + 16, 20, v[3] ? 230 : 120, c, (v[3] ? 1.3 + .5 * Math.sin(time * 2.1) : .7 + .1 * Math.sin(time * 1.1 + X)) * k);
    for (let i = 0; i < 12 * k; i++) { const u = (time * .16 + hash(i, X)) % 1; spr({ w: 2, h: 2 }, X - 13 + hash(i, 2) * 26 + Math.sin(time + i) * 3, Y + 9 + u * 18, { m: 3, z: 2 + hash(i, 3) * 30 * (1 - u), c, k: Math.sin(u * 3.14) }); } },
  gate(X, Y, [up, name], light, cx, cy) { const reg = S.regions.find(r => r.name === name), c = up ? [1, .92, .70] : HUE[reg?.element] || [.40, 1, .86];
    if (up) { spr("stairup", X, Y - 5, { m: 1 }); shaft = [X, Y - 6, .34]; for (let i = 0; i < 14; i++) { const u = (time * .13 + hash(i, 4)) % 1; spr({ w: 2, h: 2 }, X - 20 + hash(i, 2) * 40 + Math.sin(time + i) * 4, Y - 2 + hash(i, 3) * 9, { m: 3, z: (1 - u) * 84, c, k: Math.sin(u * 3.14) }); } return light(X, Y + 2, 40, 150, c, .95); }
    const lm = st.lamps.find(l => l[0] * 2 + .5 === X / T && l[1] * 2 + .5 === Y / T); if (lm) for (let i = 0; i < lm[3]; i++) { const a = (i + .5) / lm[3] * 6.283 - 1.571, bx = X + Math.cos(a) * 43, by = Y + 3 + Math.sin(a) * 27, on = i < lm[2] - (shut.has(cx + "," + cy) ? 1 : 0); spr("brazier", bx, by, on ? {} : { c: [.5, .54, .7] }); if (!on) continue; light(bx, by + 2, 20, 74, [1, .62, .24], .7); for (let k = 0; k < 6; k++) { const u = (time * (1 + hash(k, 3) * .6) + hash(k, i)) % 1; spr({ w: 7 - u * 5, h: 8 - u * 5 }, bx + (hash(k, 1) - .5) * 5, by + .5, { m: 3, z: 14 + u * 15, c: [1, .66 - u * .42, .15], k: 1.5 - u }); } }
    if (lm && (lm[2] < lm[3] || shut.has(cx + "," + cy))) return spr("slab", X, Y + 20, { m: 5 });
    spr({ w: 68, h: 46 }, X, Y + 9, { m: 7, c }); const w = (name || "deeper").replace(/\s/g, ""); for (let i = 0; i < w.length; i++) { const u = (time * .09 + i / w.length) % 1, a = u * 7 + 1, r = 1 - u * .15; glyph(w.charCodeAt(i), X + Math.cos(a) * 20 * r, Y - 13 + Math.sin(a) * 11 * r, { z: u * 62, m: 6, c: c.map(q => q * Math.sin(u * 3.14)), k: .8 }); }
    for (let i = 0; i < 9; i++) { const u = (time * .2 + hash(i, 4)) % 1; spr({ w: 2, h: 2 }, X - 15 + hash(i, 2) * 30, Y - 18 + hash(i, 3) * 14, { m: 3, z: u * 50, c, k: 1 - u }); } light(X, Y - 30, 7, 110, c, .34 + .06 * Math.sin(time * 1.4)); },
  bench(X, Y, v, light) { spr("forge", X, Y - 5, { m: 1 }); const f = .8 + .3 * vnoise(time * 8, X); for (let i = 0; i < 12; i++) { const u = (time * (1.2 + hash(i, 3)) + hash(i, X)) % 1; spr({ w: 5 - u * 3, h: 6 - u * 3 }, X - 9 + hash(i, 1) * 18, Y - 4.5, { m: 3, z: 8 + u * 13, c: [1, .66 - u * .42, .16], k: 1.4 - u }); }
    for (let i = 0; i < 10; i++) { const u = (time * .22 + i / 10) % 1; spr({ w: 4 + u * 7, h: 4 + u * 6 }, X + Math.sin(u * 5 + i) * 4 + u * 12, Y - 5, { m: 3, z: 50 + u * 52, c: [.16, .13, .15], k: (1 - u) * .7 }); } for (let i = 0; i < 5; i++) { const u = (time * .7 + hash(i, 8)) % 1; spr("dot", X + (hash(i, Math.floor(time * .7 + hash(i, 8))) - .5) * 30 * u, Y - 4, { z: 16 + u * 40, c: [1, .7, .3], k: 2 * (1 - u) }); } light(X, Y + 4, 16, 150, [1, .50, .18], 1.15 * f); },
  sigil(X, Y, v, light) { const b = v.base.toLowerCase(), c = hueOf(b), w = (v.note || v.base).replace(/\s/g, ""), z = 15 + 3 * Math.sin(time * 1.7 + X); spr("seal", X, Y + 20, { m: 5, c, k: .55 + .2 * Math.sin(time * 1.7 + X) }); if (atlas.S["rune" + b]) spr("rune" + b, X, Y + 5, { m: 6, z, seed: .999, c, k: .85 });
    for (let i = 0; i < w.length; i++) { const a = i / Math.max(w.length, 10) * 6.283 + time * .6; glyph(w.charCodeAt(i), X + Math.cos(a) * 21, Y + 5 + Math.sin(a) * 10, { z: 5, c, k: .55 + .35 * Math.sin(a) }); } for (let i = 0; i < 6 + v.q * 6; i++) { const u = (time * .4 + hash(i, 6)) % 1, a = hash(i, 7) * 6.283; spr({ w: 1, h: 5 }, X + Math.cos(a) * 19, Y + 4 + Math.sin(a) * 13, { m: 8, z: u * 34, seed: 1 - u, c, k: .8 }); } light(X, Y + 6, 18, 104, c, .62 + v.q * .12); },
  plant(X, Y, v, light, cx, cy) { const age = st.turn - (garden.get(cy * CW + cx) ?? 0), h = n => hash(cx, cy, n), g = clamp(age / (7 + h(1) * 5) | 0, 0, 3), push = (x, y) => { const [a, b] = at(me), dx = nigh(x - a, LX), d = Math.max(0, 1 - Math.hypot(dx, nigh(y - b, LY)) / 18); return Math.sign(dx) * d * 5; };
    for (let i = 0; i < 1 + (h(5) > .5); i++) { const x = X + (h(i * 2 + 6) - .5) * 24, y = Y + 5 + (h(i * 2 + 7) - .5) * 20; spr("weed" + Math.max(0, g - (i && h(9) > .4)) + (i & 1), x + push(x, y), y, { sway: 1.6 }); }
    if (g > 1 && h(3) > .35) { light(X, Y + 5, 12, 60, BLOOM, .34); if (S.weed && h(4) > .4) { const u = (time * .12 + h(8)) % 1, w = S.weed; glyph(w.charCodeAt(Math.floor(time * .12 + h(8)) % w.length), X + Math.sin(u * 5 + h(2) * 6) * 9, Y + 4, { z: 20 + u * 34, c: BLOOM.map(q => q * Math.sin(u * 3.14)), k: .9 }); } } },
  crystal(X, Y, v, light) { spr("crystal", X, Y + 7, { c: EL[v.holds].map(q => .3 + q * .85) }); loaded(X, Y + 4, v.holds, light, 12, 36); },
  corpse(X, Y, v, light, cx, cy) { if (v.holds) loaded(X, Y, v.holds, light, v.left); const q = clamp(v.left / 12), s = (cx + cy) % 3, h = n => hash(cx, cy, n), words = ((S.places.find(p => p.id === v.note)?.text || v.who || "") + "").replace(/\s+/g, ""), beast = (v.who || "").toLowerCase().split(" ").find(w => BEAST[w]), c = v.side === "wild" ? [.70, .78, .90] : TINT[v.dmg] || [1, .62, .34], fade = clamp(q * 1.6);
    if (beast || v.side === "wild") { spr("pool" + s, X, Y + 19, { m: 5, seed: .55 + (1 - q) * .45 }); spr("husk" + (beast === "predator" ? 2 : beast === "scavenger" ? 1 : 0), X, Y + 8); } else if (v.side === "npc") { spr("pool" + s, X, Y + 21, { m: 5, seed: .3 + (1 - q) * .7 }); spr("mask", X, Y + 7); }
    else { spr("pool" + s, X, Y + 21, { m: 5, seed: .001 + (1 - q) * .95 }); if (v.arch === "golem" || v.arch === "construct") { spr("scrap" + s, X - 8, Y + 8); spr("rock" + s, X + 10, Y + 4); } if (v.boss) spr("stack3", X + 13, Y + 9); }
    for (let i = 0; i < Math.min(16, words.length); i++) { const a = h(i + 20) * 6.283, r = Math.sqrt(h(i + 50)), live = h(i + 80) < fade; if (live) glyph(words.charCodeAt(i), X + Math.cos(a) * r * 26, Y + 5 + Math.sin(a) * r * 15, { m: 5, c, k: .42 * fade * (.6 + .4 * Math.sin(time * 1.3 + i)) }); }
    for (let i = 0; i < 3 && words; i++) { const u = (time * .16 + i / 3) % 1; glyph(words.charCodeAt((i * 7 + Math.floor(time * .16 + i / 3)) % words.length), X + Math.sin(u * 6 + i * 2) * 7 + (h(i) - .5) * 24, Y + 4, { z: 3 + u * 34, c: c.map(q => q * (1 - u) * fade), k: .8 }); } light(X, Y + 5, 6, 58, c, .34 * fade); },
  portal(X, Y, v, light) { const c = THING.portal[3]; for (let i = 0; i < 40; i++) { const a = i * .157 + time * 1.4, r = 12 + 2 * Math.sin(time * 5 + i); spr("dot", X + Math.cos(a) * r, Y + 4, { z: 22 + Math.sin(a) * r * 1.4, c, k: 1.6 }); } },
  locus(X, Y) { const c = THING.locus[3]; for (let i = 0; i < 9; i++) { const a = i * .698 - time * .35; spr({ w: 3, h: 3 }, X + Math.cos(a) * 15, Y + 3 + Math.sin(a) * 9, { m: 3, z: 1.5 + Math.sin(time * 1.6 + i), c, k: .7 }); } },
};
// ---- the small machinery of each place
const puff = (x, y, z, n, rise, c, wide = 3) => { for (let i = 0; i < n; i++) { const u = (time * .35 + i / n) % 1; spr({ w: 3 + u * 6, h: 3 + u * 6 }, x + Math.sin(u * 5 + i * 2) * wide * u, y + 1, { m: 3, z: z + u * rise, c: c.map(v => v * (1 - u)), k: .5 * (1 - u) }); } };
const MOVES = {
  railway(x, y) { for (let i = 0; i < 4; i++) { const a = time * .8 - i * .40, X = Math.cos(a) * 25, s = Math.sin(a); if (s < .1 && X > -20 && X < 11) continue; spr(i ? "wagon" : "engine", x + X, y + 1 + s * .5, { z: 20 - s * 9.5, flip: s > 0 }); if (!i) puff(x + X, y + 1, 29 - s * 9.5, 3, 14, [.8, .8, .85], 2); } },
  mast(x, y) { for (let i = 0; i < 3; i++) { const u = (time * .5 + i / 3) % 1; for (let k = 0; k < 26; k++) { const a = k * .2417; spr("dot", x + Math.cos(a) * u * 30, y + 1, { z: 57 + Math.sin(a) * u * 15, c: [1, .45, .35].map(v => v * (1 - u)), k: 1.4 }); } } },
  rack(x, y) { for (let i = 0; i < 22; i++) if (hash(i, Math.floor(time * (2 + hash(i, 7) * 7)), 3) > .45) spr("dot", x + 1 + (i % 6) * 2, y + 1, { z: 11 + (i % 7) * 6, c: i % 5 ? [.35, 1, .6] : [1, .6, .2], k: 2 }); },
  desk(x, y) { for (let i = 0; i < 8; i++) { const u = (time * .22 + i / 8) % 1; glyph("{}();<>=".charCodeAt(i), x - 12 + hash(i, 3) * 26, y + 1, { z: 42 + u * 28, c: [.4 * (1 - u), 1 - u, .75 * (1 - u)], k: 1 }); } },
  stove(x, y) { puff(x - 6, y, 44, 7, 26, [.85, .85, .9], 6); puff(x + 13, y, 54, 4, 22, [.45, .45, .5]); },
  wartable(x, y) { for (let i = 0; i < 5; i++) { const u = (time * (.7 + hash(i, 2) * .5) + hash(i, 1)) % 1.6, L = i & 1; if (u > 1) continue; const a = -24 + hash(i, 4) * 14, b = 10 + hash(i, 5) * 16; spr("dot", x + lerp(L ? a : b, L ? b : a, u), y + 1, { z: 22 + hash(i, 6) * 9 + Math.sin(u * 3.14) * 7, c: L ? [1, .5, .3] : [.4, .75, 1], k: 2.4 }); if (u > .86) spr({ w: 7, h: 7 }, x + (L ? b : a), y + 1, { m: 3, z: 21 + hash(i, 6) * 9, c: [1, .7, .3], k: 1.4 }); } },
  mech(x, y) { if (Math.sin(time * .9 + x) > .75) for (const s of [-1, 1]) puff(x + s * 13, y, 8, 3, 12, [.7, .75, .8], 5); spr("dot", x + 12.5, y + 1, { z: 61, c: [1, .2, .15], k: Math.sin(time * 4) > 0 ? 2.6 : 0 }); },
  assembler(x, y) { for (let i = 0; i < 6; i++) { const u = (time * .22 + i / 6) % 1, X = 28 - u * 56; spr({ w: 5, h: 5 }, x + X, y + 1, { m: 3, z: 5, c: X > 0 ? [1, .5, .2] : [.3, 1, .6], k: 1.1 }); } for (const s of [-1, 1]) puff(x + s * 14, y, 54, 3, 20, [.5, .48, .45]); },
  rocket(x, y) { for (const s of [-1, 1]) puff(x + s * 6, y + 2, 6, 5, 9, [.85, .9, 1], s * 16); },
  gramophone(x, y) { for (let i = 0; i < 5; i++) { const u = (time * .28 + i / 5) % 1; spr("note", x + 8 + u * 22 + Math.sin(u * 9 + i) * 4, y + 1, { z: 34 + u * 26, c: [1 - u, .75 * (1 - u), .35 * (1 - u)], k: 1.2 }); } },
  shatter(x, y, c) { for (let i = 0; i < 9; i++) { const a = i * .698 + time * .3, s = Math.sin(a); spr({ w: 3, h: 3 }, x + Math.cos(a) * (24 + i % 3 * 3), y + s * 6, { m: 3, z: 34 + Math.sin(a * 2 + i) * 9, c, k: .8 }); } },
  jar(x, y) { for (let i = 0; i < 9; i++) { const t = time * (.4 + hash(i, 1) * .4) + i * 9; spr({ w: 5, h: 5 }, x + Math.sin(t * 1.3) * 9, y + 1, { m: 3, z: 14 + (Math.sin(t) + 1) * 10, c: [.75, 1, .35], k: .5 + .5 * Math.sin(time * 3 + i * 2) }); } },
  signal(x, y) { const go = Math.sin(time * .7 + x) > 0; spr({ w: 13, h: 13 }, x + 4, y + 1, { m: 3, z: go ? 33 : 17, c: go ? [.25, 1, .55] : [1, .25, .2], k: 1.3 }); },
};
function extras(q, c) { const x = q.x, y = q.y, [ix, iy] = image(x, y); if (ix < camI[0] - 60 || ix > camI[0] + RW + 60 || iy < camI[1] - 110 || iy > camI[1] + RH + 60) return;
  if (q.s === "orrery") { const N = []; for (let i = 0; i < 13; i++) { const a = i * 2.399 + time * (.16 + (i % 3) * .07), r = 7 + (i * 5.3 % 21); N.push([x + Math.cos(a) * r, y - 2 + Math.sin(a) * r * .42, 30 + 9 * Math.sin(i * 1.7 + time * .5)]); }
    N.forEach((n, i) => { spr({ w: 5, h: 5 }, n[0], n[1], { m: 3, z: n[2], c: i % 4 ? [.40, .46, 1] : [1, .66, .25], k: .8 }); for (const j of [(i + 5) % 13, (i + 8) % 13]) { const o = N[j]; for (let s = 1; s < 9; s++) { const t = s / 9, p = (time * .7 + i * .37) % 1; spr("dot", lerp(n[0], o[0], t), lerp(n[1], o[1], t), { z: lerp(n[2], o[2], t) + 2, c: [.45, .5, 1], k: Math.abs(t - p) < .09 ? 2.2 : .42 }); } } }); }
  if (q.s === "hourglass") { for (let i = 0; i < 6; i++) { const t = (time * .9 + i / 6) % 1; spr("dot", x, y, { z: 19 - t * 11, c: [1, .75, 1], k: 1.6 }); } for (const s of [-1, 1]) spr("candles", x + s * 25, y + 6); }
  if (q.s === "bench") for (let i = 0; i < 9; i++) { const t = (time * .4 + i / 9) % 1; glyph("@#.>~+*%$".charCodeAt(i), x - 20 + i * 5, y - 2, { z: 26 + t * 34, c: [.4 * (1 - t), .75 * (1 - t), 1 - t], k: 1.2 }); }
  MOVES[q.s]?.(x, y, c);
  if (["scales", "lectern", "figure", "paints", "sword", "drawers", "board", "mannequin"].includes(q.s)) for (let i = 0; i < 12; i++) { const t = (time * .22 + hash(i, 4)) % 1; spr({ w: 2, h: 2 }, x - 18 + hash(i, 2) * 36, y - 6 + hash(i, 3) * 12, { m: 3, z: t * 56, c: c.map(v => v * (1 - t)), k: 1 - t }); }
  if (q.s === "mirror") { const w = q.words.slice(0, 26), n = Math.floor(time * 3) % 40; [...w].forEach((ch, i) => { if (i < n && ch !== " ") glyph(ch.charCodeAt(0), x - 10 + (i % 5) * 5, y, { z: 28 - (i / 5 | 0) * 6, c: [.9, 1, 1], k: 1 }); }); }
}
// ---- captions: point at a thing and it tells you what it is
function words(ptr) {
  let t = uiTip; if (!t && mouse.on && !ask) { const near = (X, Y, r) => { const [x, y] = image(X, Y); return Math.hypot(ptr[0] - x, (ptr[1] - y) * 1.1) < r; }; const w = who.find(w => { const [x, y] = at(w); return seen[idx(w.x, w.y)] && near(x, y - 14, 18); });
    if (w) t = [w.name, w.foe ? `${w.hp} of ${w.max} life, hits for ${w.hits}${w.asleep ? ". It has not noticed you" : w.open ? ". Wide open" : ""}${w.score.length ? `. ${w.score.map(([s, e]) => `${e} ${SHAPED[s]}`).join(", then ")}` : ""}` : w.look.join(", ")]; else if (t = MORE.tips.map(f => f(...cellAt(ptr[0], ptr[1]))).find(Boolean)); else { const [cx, cy] = cellAt(ptr[0], ptr[1]), hit = (peek || st.marks).find(m => m[0] === cx && m[1] === cy); const o = st.things.find(o => NAMED(o[0]) && near((2 * o[1] + .5) * T, (2 * o[2] + .5) * T, 15)); const p = !o && props.find(p => vis[idx(p.x / T | 0, p.y / T - .5 | 0)] > .5 && near(p.x, p.y - 14, 22)); const rig = st.rigs.find(r => near((2 * r[0] + .5) * T, (2 * r[1] + .5) * T, 17)); if (hit) t = sum(hit); else if (rig) t = [S.rigs[rig[2]][0], rig[3] ? `It needs ${rig[3]} more turn${rig[3] > 1 ? "s" : ""}.` : `Walk into it: ${S.rigs[rig[2]][1]}. A blast beside it sets it off too.`]; else if (o) t = [named(o), todo(o)]; else if (p) t = [p.name, p.dim && p.gives && !home.has(p.note) ? `Dark. Light it for ${p.gives[0]}: ${p.gives[1]}` : p.say]; } }
  if (t && !t[0]) t = null; if (t) { if (tip.dataset.k !== t.join()) { tip.dataset.k = t.join(); tip.innerHTML = "<b></b><span></span>"; tip.firstChild.textContent = t[0]; tip.lastChild.textContent = t[1]; } tip.style.left = Math.min(innerWidth - 260, mouse.x + 22) + "px"; tip.style.top = (t[2] ? $("can").getBoundingClientRect().top - tip.offsetHeight - 10 : mouse.y > innerHeight * .7 ? mouse.y - tip.offsetHeight - 26 : mouse.y + 14) + "px"; }
  tip.style.opacity = t ? 1 : 0; desk();
}
put(me, st.me); me.fx = me.x; me.fy = me.y; for (const a of st.actors) { meet(a); met.add(a.id); }
{ for (const c of S.seen) cells[c] = 1; rim(cells, CW, CH, 1); for (let y = 0; y < M.H; y++) for (let x = 0; x < M.W; x++) known[idx(x, y)] = lit(x, y) ? 1 : 0; }
sight(); spillage(); spill.set(spillTo); rooted(true); root.set(rootTo); hush.set(hushTo); for (let i = 0; i < vis.length; i++) { vis[i] = seen[i]; known[i] = Math.max(known[i], seen[i]); }
footing(); carry(); hud(); for (const [m, tag] of st.log) say(m, tag === "ambient"); if (!st.alive) hear(st);
document.title = `${S.world}: Vaultcrawl`; requestAnimationFrame(t => { frame(t); document.body.classList.remove("dark"); });
