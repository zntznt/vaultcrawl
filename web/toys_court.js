"use strict";
// The shared court: a note that belongs to two worlds is a room that belongs to two worlds. The ground is laid in web/patterns/court.py, the rule is in web/toys/court.py
// Two sheets, each a country's own ground, and the one from the west lies over the other with a torn edge. All of it is painted from the corner of the
// room and not from the corner of the map, so the same floor is the same to the pixel from both of its worlds.
{
const W = 11, H = 7, PAPER = R("#8f7a5e", "#c9b48c", "#ead9b0", "#fbf1d8"), of = (x, y) => M.half.get(y * CW + x) || HERE.biome;
// how far a pixel (u, v) of a tile that lies in the east is from the sheet of the west, up to 32
const toWest = (west, x, y, u, v) => { let d = 32; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) if ((i || j) && west(x + i, y + j)) d = Math.min(d, Math.hypot(i < 0 ? u + 1 : i ? 32 - u : 0, j < 0 ? v + 1 : j ? 32 - v : 0)); return d; };
const torn = (a, b) => 4 + vnoise(a / 9, b / 9, 611) * 7 + hash(a >> 1, b >> 1, 612) * 2;      // how far it reaches over
const soil = (b, a, c) => { if (b === "archive") return [PAINTED.page(a, c), 1, 0]; return SOILS[b][0](a, c, fbm(a / 46, c / 46, 5), fbm(a / 9, c / 9, 9)); };
MORE.ground.push((L, up) => { for (const [n, x0, y0] of S.courts) {
  const here = S.places[n].cells, floor = new Set(here.map(([x, y]) => y * CW + x)), first = of(x0, y0 + 3), west = (x, y) => x >= x0 - 1 && x <= x0 + W && y >= y0 - 1 && y <= y0 + H && of(x, y) === first;
  for (let y = y0 - 1; y <= y0 + H; y++) for (let x = x0 - 1; x <= x0 + W; x++) { const open = floor.has(y * CW + x), b = of(x, y), over = !west(x, y);
    if (!up && open) for (let v = 0; v < 32; v++) for (let u = 0; u < 32; u++) { const X = edgeOf(x) + u, Y = edgeOf(y) + v, a = (x - x0) * 32 + u + 1024, c = (y - y0) * 32 + v + 1024; let [q, h, g] = soil(b, a, c), nx = (soil(b, a - 1, c)[1] - soil(b, a + 1, c)[1]) * .16, ny = (soil(b, a, c - 1)[1] - soil(b, a, c + 1)[1]) * .16;
      if (over) { const d = toWest(west, x, y, u, v), e = torn(a, c); if (d < e) { q = ramp(PAPER, .95 - d / e * .5 + (hash(a, c, 613) - .5) * .25, a, c); g = 0; nx = .3; ny = 0; } else if (d < e + 4) { q = q.map(k => k * (.42 + (d - e) * .13)); g = 0; } }
      const s = lerp(.42, 1, Math.min(1, wallAt(X, Y) / 7)); L.put(X, Y + PAD, q.map(k => k * s), 0, clamp(nx, -.7, .7), clamp(ny, -.7, .7)); if (g) L.glow(X, Y + PAD, q, g); }

    else if (up && !open) {      // the wall of the other country, where this one paints its walls in another way; and the torn edge goes on up it
      const face = floor.has((y + 1) * CW + x); if (TILED && b !== "archive") for (let v = 0; v < 32; v++) for (let u = 0; u < 32; u++) { const X = edgeOf(x) + u, Y = edgeOf(y) + v, a = (x - x0) * 32 + u + 1024, h = 31 - v, w = face && h < WALL_H ? MASONS[b][0](a, h, y - y0 + 9) : null;
        if (w) { L.put(X, Y + PAD, h < 2 ? w[0].map(k => k * .6) : w[0], h, w[1], .92); if (w[2]) L.glow(X, Y + PAD, w[0], w[2]); } else L.put(X, Y + PAD, ramp(CAPS[b], .34 + (fbm(a / 13, (y - y0) * 2 + v / 13, 91) - .5) * .7 + (face && h < WALL_H + 2 ? .3 : 0) + (hash(a, v + y * 32, 92) - .5) * .16, a, v), WALL_H); }
      if (face && over && west(x - 1, y)) for (let h = 0; h < WALL_H; h++) { const e = torn(h + 1024, 4000), X = TILED ? edgeOf(x) : x * 32, Y = (TILED ? edgeOf(y) : y * 32) + 31 - h; for (let u = 0; u < e; u++) L.put(X + u, Y + PAD, ramp(PAPER, .95 - u / e * .5 + (hash(u, h, 614) - .5) * .25, u, h), h, .3, .92); } }
  } } });
MORE.tips.push((cx, cy) => { const c = S.courts.find(([, x, y]) => cx >= x && cx < x + W && cy >= y && cy < y + H); if (!c || !st.toys.court) return null; const b = of(cx, cy), k = S.places[c[0]];
  return [k.title || "A court", `${k.title || "This"} lies in two worlds at once, and this half of it is ${b} country. ${st.toys.court.rules[b] || ""}`]; });
MORE.help.push(() => ["", "Courts", "A note with links into two worlds is one room that lies in both. Each half keeps the rule of its own country, and what happens on a tile goes by the half that tile is in. The door on the seam leads into the same room: who is in there with you stays, who is not has to come after you, and the way out is on the other side."]);
}
