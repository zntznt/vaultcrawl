"use strict";
// The creatures at work (alebrijes.js draws them). The coat says what one will do: its ground colour is the element of its attack and
// its pattern the shape. The wardens that have a new body are here too. The others, animals, Keepers and the small ones that are called for are still drawn by beasts.js.
{
const BODY = { echo: "scream", drifter: "coil", colossus: "charge", wisp: "veil", beast: "grasp", hound: "quill", swarm: "many", myriad: "legs", golem: "fists", gloom: "cage", construct: "neck", revenant: "blades", sentinel: "eye", scribe: "beak", chorus: "heads", shade: "ears", warden: "claw", seraph: "fan" };
const { kinds, card, boss } = Alebrijes, great = w => w.boss && boss.kinds.includes(HERE.biome) && !!atlas.S.wardens, by = kind => boss.kinds.includes(kind) ? boss : Alebrijes, FAST = { z: 2, w: 8, o: 6, i: 9 };
const ours = w => (!w.boss || great(w)) && !w.beast && !w.small && w.side !== "npc", coat = w => { const [shape, el] = w.score?.[0] || []; return [great(w) ? HERE.biome : BODY[w.arch] || kinds[Math.abs(seedOf(w.arch || w.name || "")) % kinds.length], shape || "jab", el || "fire"]; };      // a kind nobody has heard of is still somebody
const drawn = ([kind, shape, el], q, i) => { const A = by(kind), k = A.skin(shape, el, kind); return q === "@" ? card(k) : A.frame(kind, i / A.states[q], q, k); };
const box = s => { let x0 = s.w, y0 = s.h, x1 = 0, y1 = 0; for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) if (s.p[(y * s.w + x) * 4 + 3]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } return [x0, y0, x1 - x0 + 1, y1 - y0 + 1]; };
// where whatever is put on its brow goes: how far forward the middle of its upper third is, and how high it is there
const crown = (s, [x0, y0, wide, tall], foot) => { let n = 0, sum = 0, top = y0 + tall; const on = (x, y) => s.p[(y * s.w + x) * 4 + 3]; for (let y = y0; y < y0 + tall / 3; y++) for (let x = x0; x < x0 + wide; x++) if (on(x, y)) { n++; sum += x; } const cx = Math.round(sum / n); for (let x = Math.max(x0, cx - 5); x <= Math.min(x0 + wide - 1, cx + 5); x++) for (let y = y0; y < top; y++) if (on(x, y)) top = y; return [cx + .5 - foot[0], foot[1] - top]; };
// a pixel of its own shadow all round it, so that no carpet can run into it
const lifted = s => { const on = (x, y) => x >= 0 && y >= 0 && x < s.w && y < s.h && s.p[(y * s.w + x) * 4 + 3], p = new Uint8Array(s.p); for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) if (!on(x, y) && (on(x - 1, y) || on(x + 1, y) || on(x, y - 1) || on(x, y + 1))) p.set([24, 18, 38, 255], (y * s.w + x) * 4); return { w: s.w, h: s.h, p }; };
// ---- 43 frames each, in any element and any attack, are far too many for the sheet. So a frame is painted when it is first wanted, into one
// of 140 places, and the one that has gone unseen the longest gives up its own. No more than three in one tick: until then it holds its last
// a warden is larger and has a shelf of its own, on the floors where one lives
const SMALL = { name: "creatures", W: 58, H: 61, across: 35, places: 140, foot: [32, 60], kept: new Map() }, LARGE = { name: "wardens", W: 94, H: 82, across: 21, places: 42, foot: [48, 80], kept: new Map() }; let fresh = 0;
MORE.sprites.push(make => { for (const s of S.depths && boss.kinds.includes(HERE.biome) ? [SMALL, LARGE] : [SMALL]) { s.kept.clear(); make(s.name, s.W * s.across, s.H * s.places / s.across, () => {}); } }); MORE.each.push(() => { fresh = 0; });
function wanted(w, look, q, i) {
  const { name, W, H, across, places, foot, kept: shelf } = by(look[0]) === boss && q !== "@" ? LARGE : SMALL, id = ["al", ...look, q + i].join("|"), held = q === "@" ? "pad" : "pose", old = shelf.get(id); if (old !== undefined) { shelf.delete(id); shelf.set(id, old); return w[held] = id; } if (fresh > 2 && shelf.has(w[held])) return w[held]; fresh++;
  let at = shelf.size; if (at >= places) { const [gone, place] = shelf.entries().next().value; shelf.delete(gone); delete atlas.S[gone]; at = place; }
  const s = q === "@" ? drawn(look, q, i) : lifted(drawn(look, q, i)), [x0, y0, wide, tall] = box(s), A = new Uint8Array(W * H * 4), E = new Uint8Array(W * H * 4), a = atlas.S[name], u = a.u + at % across * W, v = a.v + (at / across | 0) * H;
  for (let y = 0; y < tall; y++) for (let x = 0; x < wide; x++) { const k = ((y + y0) * s.w + x + x0) * 4, j = (y * W + x) * 4; if (!s.p[k + 3]) continue; A[j + 3] = 255; for (let c = 0; c < 3; c++) { A[j + c] = s.p[k + c]; if (q === "w" && s.p[k] > 120) E[j + c] = s.p[k + c] * .1; } }
  for (const [t, d] of [[tx.sA, A], [tx.sE, E]]) { gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texSubImage2D(gl.TEXTURE_2D, 0, u, v, W, H, gl.RGBA, gl.UNSIGNED_BYTE, d); }
  atlas.S[id] = { u, v, w: wide, h: tall, dx: x0 + wide / 2 - foot[0], dz: foot[1] - y0 - tall, crown: crown(s, [x0, y0, wide, tall], foot) }; shelf.set(id, at); return w[held] = id; }
// whoever is coming apart has lost some of its colour, and most of it once its own piece is gone
const pale = w => { const [, own, bare] = st.toys.pieces?.come[w.id] || []; return bare ? [.66, .64, .74] : own ? [.86, .84, .9] : null; };
// ---- on the page. A step takes the game a sixth of a second and a blow no longer: both are held on to a little, or nobody would see them
const rest = MORE.body; MORE.body = (w, x, y, b, light) => { if (!ours(w)) return rest(w, x, y, b, light);
  const look = coat(w), { states } = by(look[0]), t = calm ? 0 : time + w.seed * 9, soon = w.due === 1; if (w.mt < 1) w.went = time; const gone = time - (w.went ?? -9), q0 = w.asleep ? "z" : w.lt < 3 ? "h" : w.wind ? "w" : gone < .5 ? "m" : w.open > 0 ? "o" : "i", trade = w.asleep ? null : MORE.trades[w.arch], q = trade?.pose?.(w, q0) || q0;
  const i = q === "h" ? Math.min(states.h - 1, w.lt / 3 * states.h | 0) : Math.floor(q === "m" ? (calm ? 0 : gone * 16) : t * (q === "w" && soon ? 14 : FAST[q])) % states[q], id = wanted(w, look, q, i), a = atlas.S[id], hot = q === "w" ? EL[look[2]] || EL.fire : null, dim = q === "z", up = w.size = w.boss ? 62 : 46;
  const at = { flip: w.face, z: b + a.dz }, X = x + a.dx * w.face - w.face * w.flash * 5;
  if (!w.foe && w.side === "wild") spr(id, X, y + 2, { ...at, m: 6, seed: .5 + (calm ? 0 : .12 * Math.sin(time * 1.3)), c: w.tint, k: .55 });      // wild, and no harm to you: only half there
  else { if (w.foe) spr(wanted(w, look, "@", 0), x, y + 7, { m: 5, c: dim ? [.6, .6, .7] : [1, 1, 1], k: 0 }); spr(id, X, y + 2, { ...at, m: 9, flash: w.flash * .45, c: dim ? [.78, .78, .9] : pale(w) || [1.06, 1.04, 1.02] }); }       // whoever stands on a card is against you
  trade?.draw?.(w, x, y, light);
  if (w.side === "companion") spr("signlight", x, y, { m: 6, z: up + 14 + (calm ? 0 : Math.sin(time * 2)), c: w.tint, k: .8 });
  light(x, y + 4, 24, (hot ? 96 : 70) * (w.boss ? 1.7 : 1), hot || (w.foe ? [1, .86, .66] : w.tint), hot ? .55 + (calm ? 0 : .25 * Math.sin(time * (soon ? 16 : 9))) : dim ? .1 : .42);
  // the words it is made of leave it by the mouth, a letter at a time, fewer the more it is hurt
  for (let i = 0; i < Math.min(dim ? 1 : 4, Math.ceil(w.motes * w.hp / w.max)); i++) { const u = (t * (.18 + hash(i, 9) * .12) + hash(i, 4)) % 1, k = Math.floor(t * .3 + hash(i, 4)); glyph(w.text.charCodeAt((i + k * 7) % w.text.length), x + w.face * 10 + (hash(i, k, 5) - .5) * 30 + Math.sin(u * 6 + i) * 6, y - 2, { m: 6, z: 30 + u * 34, c: [1, .92, .74].map(v => v * Math.sin(u * Math.PI)), k: .75 }); }
  if (w.foe && !dim && (w.lord || w.danger > 3)) for (let i = 0; i < 5; i++) { const g = i * 1.257 + t * .9; spr({ w: 3, h: 3 }, x + Math.cos(g) * 9, y + Math.sin(g) * 3, { m: 3, z: b + a.dz + a.h + 5, c: hot || w.tint, k: 1.5 }); }       // the worst of them have a ring over them
  if (w.hp < w.max || w.foe && !dim) { const n = Math.max(1, Math.ceil(w.hp / w.max * 9)), s = w.boss ? 4 : 2; for (let i = 0; i < 9; i++) for (let j = 0; j < s; j += 2) spr("dot", x - 4 * s + i * s + j, y + 9, { m: 6, c: i < n ? (w.foe ? [1, .45, .3] : w.tint) : [.2, .2, .24], k: i < n ? 1.2 : .3 }); }
  return true; };
// ---- its likeness, for the card on the desk
const still = Beasts.still; Beasts.still = w => { if (!ours(w)) return still(w); const s = drawn(coat(w), w.asleep ? "z" : "i", 0), [x0, y0, wide, tall] = box(s), w1 = w.boss ? wide : Math.min(wide, 42), h1 = w.boss ? tall : Math.min(tall, 50), l = x0 + (wide - w1 >> 1), px = Array(w1 * h1).fill(null);
  for (let y = 0; y < h1; y++) for (let x = 0; x < w1; x++) { const k = ((y + y0) * s.w + x + l) * 4; if (s.p[k + 3]) px[y * w1 + x] = [s.p[k], s.p[k + 1], s.p[k + 2]]; } return { w: w1, h: h1, px, hi: new Uint8Array(w1 * h1) }; };
}
