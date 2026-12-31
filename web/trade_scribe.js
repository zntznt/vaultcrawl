"use strict";
// What the Scribe is known for, drawn. See web/trades/scribe.py
{
// Its title stands over it, cut from paper. The sign it wears is large, lifted and bright; a bar lies under the one you stand on, so you can count the steps between.
// The one you stand on lies at your feet too, on the side the numbers leave free, and turns bright when it is the one it wears. If the ground goes off
// there this turn, a thread runs from it to the Scribe: step off now. Nothing else is written on the floor, or there would be too much to read.
// The signs come out of the browser's own fonts, so that any script can be cut. Two sizes of each are painted onto a shelf of the sheet when first wanted.
const BIG = 20, SMALL = 13, CELL = 22, ROW = 32, PLACES = 64, PALE = [.62, .58, .52], WORN = [1.25, 1.02, .55], shelf = new Map();
const SHAPE = {
  ring: (g, s) => { g.lineWidth = s * .24; g.beginPath(); g.arc(s / 2, s / 2, s * .34, 0, 7); g.stroke(); },
  cross: (g, s) => { g.lineWidth = s * .26; g.beginPath(); g.moveTo(s * .16, s * .16); g.lineTo(s * .84, s * .84); g.moveTo(s * .84, s * .16); g.lineTo(s * .16, s * .84); g.stroke(); },
  leaf: (g, s) => { g.beginPath(); g.moveTo(s * .5, s * .02); g.quadraticCurveTo(s * 1.05, s * .5, s * .5, s * .98); g.quadraticCurveTo(-s * .05, s * .5, s * .5, s * .02); g.fill(); },
  step: (g, s) => { g.fillRect(s * .08, s * .64, s * .84, s * .28); g.fillRect(s * .36, s * .36, s * .56, s * .3); g.fillRect(s * .64, s * .08, s * .28, s * .3); } };
MORE.sprites.push(make => { shelf.clear(); make("signs", CELL * ROW, CELL * PLACES / ROW, () => {}); });
// one flat sheet: cream, a pale edge to the upper left, its own dark side to the lower right
function cut(sign, s) {
  const c = document.createElement("canvas"); c.width = c.height = CELL; const g = c.getContext("2d", { willReadFrequently: true }); g.translate(1, 1); g.fillStyle = g.strokeStyle = "#000";
  if (SHAPE[sign]) SHAPE[sign](g, s);
  else { g.font = `900 ${s}px system-ui, sans-serif`; g.textAlign = "left"; g.textBaseline = "alphabetic"; const m = g.measureText(sign), w = m.actualBoundingBoxLeft + m.actualBoundingBoxRight || s, h = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent || s, k = Math.min(1.5, s / w, s / h);      // as large as it goes, whatever its script
    g.translate((s - w * k) / 2, (s - h * k) / 2); g.scale(k, k); g.fillText(sign, m.actualBoundingBoxLeft, m.actualBoundingBoxAscent); }
  const a = g.getImageData(0, 0, CELL, CELL).data, on = (x, y) => x >= 0 && y >= 0 && x < CELL && y < CELL && a[(y * CELL + x) * 4 + 3] > 110, A = new Uint8Array(CELL * CELL * 4), E = new Uint8Array(CELL * CELL * 4);
  for (let y = 0; y < CELL; y++) for (let x = 0; x < CELL; x++) { const q = on(x, y) ? on(x - 1, y) && on(x, y - 1) ? [226, 208, 170] : [255, 246, 220] : on(x - 1, y) || on(x, y - 1) || on(x - 1, y - 1) ? [44, 30, 40] : null; if (!q) continue; const i = (y * CELL + x) * 4; A.set([...q, 255], i); if (q[0] > 99) E.set(q, i); }
  return [A, E];
}
function put(sign, s) {
  const id = "sg" + s + sign; if (shelf.has(id)) return id; if (shelf.size >= PLACES) { for (const old of shelf.keys()) delete atlas.S[old]; shelf.clear(); }
  const n = shelf.size, a = atlas.S.signs, u = a.u + n % ROW * CELL, v = a.v + (n / ROW | 0) * CELL, [A, E] = cut(sign, s); shelf.set(id, n);
  for (const [t, d] of [[tx.sA, A], [tx.sE, E]]) { gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage2D(gl.TEXTURE_2D, 0, u, v, CELL, CELL, gl.RGBA, gl.UNSIGNED_BYTE, d); }
  atlas.S[id] = { u, v, w: s + 2, h: s + 2 }; return id;
}
const beat = (rate, low) => calm ? 1 : low + (1 - low) * (.5 + .5 * Math.sin(time * rate));
const thread = (x, y, X, Y, k) => { const dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.max(2, Math.hypot(dx, dy) / 9 | 0), u = calm ? .5 : time * 2.2 % 1; for (let i = 0; i < n; i++) spr({ w: 5, h: 3 }, x + dx * (i + u) / n, y + dy * (i + u) / n + 4, { m: 3, c: WORN, k }); };
MORE.trades.scribe = {
  pose: (w, q) => w.trade?.held && q !== "h" ? "o" : null,
  draw(w, x, y, light) {
    if (!w.trade) return; const { title, worn, next, door, near, held } = w.trade, nth = who.filter(o => o.arch === "scribe" && o.trade).indexOf(w), wide = 15, on = next === worn;
    title.forEach((s, i) => { const it = i === worn, X = x + (i - (title.length - 1) / 2) * wide + Math.sign(i - worn) * 4;
      spr(put(s, it ? BIG : SMALL), X, y + 2, { m: 6, z: 62 + (it && !calm ? 1 + Math.sin(time * 2) : 0), c: it ? WORN : PALE, k: it ? .8 : .18 });
      if (i === next) spr({ w: 11, h: 3 }, X, y + 2, { m: 3, z: 57, c: on ? WORN : [.9, .86, .78], k: on ? 1.3 : .8 }); });
    if (held) for (let i = 0; i < 3; i++) spr({ w: 26 - i * 6, h: 3 }, x, y + 7 + i * 3, { m: 3, c: WORN, k: 1.1 * beat(12, .5) });      // its own lines have hold of its feet
    // at your feet: the sign you leave when you step off. Two Scribes write on either side of you
    const [mx, my] = at(me), due = (peek || st.marks).some(m => m[0] === st.me.x && m[1] === st.me.y && m[2] === 1 && m[3]);
    spr(put(title[next], on ? BIG : SMALL), mx + (nth ? 17 : -17), my + 9, { m: 6, z: 2, c: on ? WORN : PALE, k: on ? .9 * beat(due ? 10 : 4, .6) : .15 }); if (on && due) thread(mx, my, x, y, 1.2);
    // where it stands next, as the thin paper creature the Echo shows, and on whom else its sign is
    if (door) { const [X, Y] = px2(door), a = atlas.S[w.pose]; if (a) spr(w.pose, X + a.dx * w.face, Y + 7, { m: 6, z: a.dz, flip: w.face, seed: .7, flash: .3, c: WORN, k: .3 }); light(X, Y + 4, 10, 60, WORN, .5 * beat(6, .5)); thread(x, y, X, Y, .8); }
    for (const c of near) { const [X, Y] = px2(c); spr(put(title[worn], SMALL), X + 13, Y + 12, { m: 6, z: 1, c: WORN, k: .6 }); }
  } };
// what went off where you were runs along the thread, and under it
MORE.acts.read = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - x, LX), dy = nigh(Y - y, LY); hoop(x, y + 4, 24, 3, .25, WORN, { n: 40 }); for (let i = 0; i < 14; i++) later(i * .018, () => bit({ x: x + dx * i / 13, y: y + dy * i / 13 + 5, h: 2, g: 0, life: .5, c: WORN, k: 1.6 })); later(.26, () => hoop(X, Y + 5, 4, 24, .3, WORN, { n: 40 })); };
// it has come for its sign
MORE.acts.through = f => { shake = Math.max(shake, 3); for (const [a, b, c, d] of f.who) { const [x, y] = px2([a, b]), [X, Y] = px2([c, d]); hoop(x, y + 4, 28, 3, .3, WORN, { n: 40 }); hoop(X, Y + 4, 3, 28, .3, WORN, { n: 40 }); burst(x, y, "", 8, WORN, .5); } alarm = true; run = null; };
// a blow on it while it is shut
MORE.acts.shut = f => { const [x, y] = px2(f.at); cry("shut", x, y, [1, .92, .74], 44); burst(x, y, "", 6, [1, .92, .74], .5); };
}
