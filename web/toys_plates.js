"use strict";
// A plate feels any weight. The rule is web/toys/plates.py
{
// A square of card let into the floor: four flaps folded shut over a colour, which shows in the slits between them, and its sign on the seal where they meet. Four small
// snips beside it show which squares it reaches. Pressed and waiting, the flaps stand open. When it goes they spring up and are gone.
const FLAP = R("#4a3524", "#8a6a44", "#c8a878", "#e8d3a4", "#fbf1d2"), K = rgb("#180f26"), SIZE = 28, all = () => st.toys.plates || [];
MORE.sprites.push(make => { for (const open of [0, 1]) for (const slit of [0, 1]) make(`plcard${open}${slit}`, SIZE + 2, SIZE + 2, g => { const m = SIZE / 2 - .5;
  for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) { const a = x - m, b = y - m, A = Math.abs(a), B = Math.abs(b), d = Math.abs(A - B), r = Math.max(A, B), l = Math.min(A, B), rim = r > m - 1;
    // the gap: the hole the open flaps leave, or the slits. The holes punched in each flap are three small diamonds
    const hole = open ? r < 9 : d < 1 && r > 5 && !rim || Math.abs(r - 10.5) + Math.min(l, Math.abs(l - 5)) < 1.6;
    if (hole) { if (slit) g.p(x + 1, y + 1, [255, 255, 255], 1); else g.p(x + 1, y + 1, K); continue; }
    if (slit) continue;
    const v = rim ? (b < -m + 1 || a < -m + 1 ? 4 : 1) : B > A ? (b < 0 ? 3 : 1) : a < 0 ? 3 : 2; g.p(x + 1, y + 1, FLAP[Math.max(0, v - (!rim && d < 2.6 && (a + b > 0) ? 1 : 0))], .04); } if (!slit) g.outline(K); });
  make("plseal", 15, 15, g => { for (let y = 0; y < 13; y++) for (let x = 0; x < 13; x++) if (Math.hypot(x - 6, y - 6) < 6.4) g.p(x + 1, y + 1, [255, 255, 255].map(v => v * (y < 4 ? 1 : y > 9 ? .5 : .74)), .15); g.outline(K); }); });
MORE.toys.plates = (list, light) => { for (const [cx, cy, e, down] of list) { const [x, y] = px2([cx, cy]), c = EL[e], beat = calm ? 1 : .8 + .25 * Math.sin(time * (down ? 9 : 2) + cx), o = +!!down, under = Object.values(st.aside || {}).flat().concat(st.toys.shy?.goes || []).some(g => g[2][0] === cx && g[2][1] === cy) || (peek || st.marks).some(m => m[0] === cx && m[1] === cy);
  spr(`plcard${o}0`, x, y + SIZE / 2 + 1, { m: 5 }); spr(`plcard${o}1`, x, y + SIZE / 2 + 1.1, { m: 6, c, k: .5 * beat });
  if (!under) { spr("plseal", x, y + 15.3, { m: 6, z: 7.3, c: c.map(v => .25 + v * .6), k: .15 }); spr("sign" + e, x, y + 15.4, { m: 6, z: 10.4, c: [1.25, 1.2, 1.05], k: .9 }); }
  for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) for (const s of [-1, 1]) spr({ w: 3, h: 3 }, x + i * 19 + j * s * 5, y + 1 + j * 19 + i * s * 5, { m: 3, z: 0, c, k: .55 * beat });
  light(x, y + 4, 8, 34, c, .22 * beat); } };
MORE.acts.click = f => { const [x, y] = px2(f.at), c = ELS[f.what]; hoop(x, y + 4, 6, 40, .35, c, { n: 40 }); for (let i = 0; i < 12; i++) { const a = i * .5236; bit({ x: x + Math.cos(a) * 8, y: y + 4 + Math.sin(a) * 6, h: 3, vx: Math.cos(a) * 46, vh: 34, g: 90, life: .55, c: i % 3 ? [.96, .88, .66] : c, k: 1.2 }); } };
MORE.tips.push((cx, cy) => { if ((peek || st.marks).some(m => m[0] === cx && m[1] === cy) || who.some(w => w.x === cx && w.y === cy)) return null; const p = all().find(p => p[0] === cx && p[1] === cy); if (!p) return null;
  return [`A loaded plate, with ${p[2]} folded in it`, p[3] ? "It is down, and unfolds as soon as you have a way out." : `Whatever lands on it or slides over it presses it, you too. ${p[2][0].toUpperCase() + p[2].slice(1)}, ${p[4]} strong, then goes off here and on the four squares beside it, 2 turns later. Once.`]; });
MORE.help.push(() => ["", "Loaded plates", "In some dark rooms a square of the floor is folded card with a colour in it. Whatever lands on it or slides over it presses it: a creature, a body, a crystal, a beast, you. Two turns later that colour goes off there and on the four squares beside it, and the plate is gone. Whoever walks on is not hurt, whoever has to stay is. So press it when somebody beside it is winding up or stands open."]);
}
