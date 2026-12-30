"use strict";
// What can become of your head. The rules are in web/ills/head.py
{
// Three small pieces of cut paper: a slip whose tally has been rubbed out, where the turns would stand; a swatch with no colour on it, where the signs would; and an eye.
const INK = Object.fromEntries(Object.entries({ p: "#f6ebc8", q: "#cdbd92", r: "#a8986f", k: "#1a1016", w: "#fff8e2", y: "#ffc24a", o: "#d9772c", g: "#b9bac0", G: "#8b8c95" }).map(([k, v]) => [k, rgb(v)]));
const CUT = {
  hdslip: ["kkkkkkkkkkk", "kpppppppppk", "kprpprpprpk", "kppprpppppk", "kprpppppprk", "kpppppprppk", "kqqqqqqqqqk", "kkkkkkkkkkk"],
  hdswatch: ["kkkkkkk", "kgggggk", "kggGggk", "kgGgGgk", "kggGggk", "kGGGGGk", "kkkkkkk"],
  hdeye: [".....kkkkkk.....", "...kkwwwwwwkk...", "..kwwwooooowwk..", ".kwwwoyyyyyowwk.", "kwwwooykkkyoowwk", "kwwwooykkkyoowwk", ".kwwwoyyyyyowwk.", "..kqwwooooowqk..", "...kkqqqqqqkk...", ".....kkkkkk....."],
  hdlid: ["................", "................", "................", "...kkkkkkkkkk...", ".kkppppppppppkk.", "kpppppppppppppqk", ".kkqppppppppqkk.", "...kkkkkkkkkk...", "...k..k..k..k...", "................"],
};
MORE.sprites.push(make => { for (const [n, rows] of Object.entries(CUT)) make(n, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INK[c], c === "k" ? 0 : c === "y" ? .5 : .15)))); });

// A mark whose turns nobody told us is sent with 0 of them, one whose elements nobody told us with 64 (UNSEEN in web/ills/__init__.py). The first is as plain to see as any other and
// lies still, because every flicker of the others is a count. The second is drawn as it always is, only grey. A keeper's marks that wait have a look of their own (heavy_gloam.js).
const UNSEEN = 64, at2 = m => m[0] + "," + m[1], waiting = () => new Set((st.toys.heavy?.list || []).flatMap(o => o.more?.waits || []).map(at2));
let drawn = null; MORE.each.push(() => { if (!drawn) { drawn = threats; threats = less; } });
const less = light => { const now = peek || st.marks, lost = now.filter(m => !m[2]), pale = now.filter(m => m[4] === UNSEEN); if (!lost.length && !pale.length) return drawn(light);
  const all = st.marks, p = peek, W = waiting(), told = l => l && l.filter(m => m[2]);
  st.marks = told(all); peek = told(p); try { drawn(light); } finally { st.marks = all; peek = p; }
  for (const m of lost) { if (W.has(at2(m))) continue; const [x, y, , n, mask, , steam] = m, [X, Y] = px2([x, y]), c = mixOf(mask), es = ELEMENTS.filter((_, i) => mask >> i & 1), gap = Math.min(9, 24 / (es.length - 1 || 1));
    for (let q = 0; q < 4; q++) spr("threat" + q, X + (q & 1 ? 8 : -8), Y + (q > 1 ? 16 : 0), { m: 5, c: c[q % c.length].map(v => v * .7), k: steam && !n ? .25 : .5 });
    if (n) es.forEach((e, i) => spr("sign" + e, X + (i - (es.length - 1) / 2) * gap, Y + 34, { m: 6, z: 19, c: [.8, .78, .74], k: .7 }));
    spr("hdslip", X, Y + 34, { m: 6, z: 32, c: [1, .97, .9], k: .3 }); }
  for (const m of pale) { if (W.has(at2(m)) || !m[3]) continue; const [X, Y] = px2(m); spr("hdswatch", X, Y + 34, { m: 6, z: 18, c: [1, 1, 1], k: .3 }); } };
MORE.tips.push((cx, cy) => { const m = (peek || st.marks).find(m => m[0] === cx && m[1] === cy); if (!m || m[2] && m[4] !== UNSEEN) return null;
  const when = m[2] === 1 ? "this turn" : m[2] ? `in ${m[2]} turns` : "", es = ELEMENTS.filter((_, i) => m[4] >> i & 1), near = "Within three squares of it you can.";
  if (!m[2]) return [m[3] ? `${m[3]} damage, and you have lost count of when` : m[6] ? "Steam, and you have lost count of when" : "It comes to nothing", `${es.length ? `${short(es.join(" and "))}. ` : ""}You cannot tell from here how many turns it has left. ${near}`];
  return [m[3] ? `${m[3]} damage, ${when}` : `No damage, ${when}`, `You cannot tell its colours from here. ${near}`]; });

let blink = 0, counted = null; const PALE = [.72, .73, .78], WARM = [1.2, .82, .4];
MORE.ills.lost = { hue: "#c98f6b", now: o => o.n ? ` ${o.n} of ${o.of} so far.` : "",
  air: (x, y) => { for (const i of [-1, 0, 1]) bit({ x: x + i * 6, y: y + 1, h: 30, vx: i * 5, vh: 6, g: 46, life: .8, c: [.95, .8, .55], k: 1.1 }); },
  draw() { if (counted && time < counted[1]) { const [x, y] = at(me); tagline(String(counted[0]), x, y, 44, [1.3, 1.15, .7]); } } };
MORE.ills.pale = { hue: "#b9bac0", now: o => o.n ? ` Held for ${some(o.n, "turn")}.` : "", air: (x, y) => bit({ x: x + (blink++ % 3 - 1) * 8, y: y + 2, h: 24, vx: 3, vh: -4, g: 12, life: 1.1, c: PALE, k: 1 }) };
MORE.ills.stray = { hue: "#7fd0c0", now: o => o.at ? ` It lies ${some(Math.max(Math.abs(nigh(o.at[0] - st.me.x, LX / T / 2)), Math.abs(nigh(o.at[1] - st.me.y, LY / T / 2))), "square")} from you.` : o.away ? " It lies in another world." : "",
  air: (x, y) => { if (!mineEye()?.at) hoop(x, y - 2, 4, 15, .5, [.5, .95, .85], { n: 14, z: 20 }); },
  // it is drawn so near to you that no furniture hides it
  draw(o, light) { if (!o.at) return; const [x, y] = px2(o.at), shut = !calm && (time * .37 + .2) % 1 < .045; spr(shut ? "hdlid" : "hdeye", x, y + 34, { m: 6, z: 28, k: .4 }); brackets(x, y, [.3, .62, .56], .8); light(x, y + 4, 14, 96, WARM, .5); } };
const mineEye = () => st.toys.body?.ills?.stray, acted = MORE.acts.body;
MORE.acts.body = f => { if (f.what === "count") { counted = [f.n, time + 1.3]; const [x, y] = at(me); hoop(x, y + 4, 30, 9, .4, [1.2, .95, .55], { n: 30 }); return; }
  if (f.what === "eye") { const [x, y] = px2(f.at); hoop(x, y + 4, f.say ? 26 : 5, f.say ? 5 : 26, .4, [.5, 1, .9], { n: 30 }); if (f.say) say(f.say); return; } acted(f); };
MORE.tips.unshift((cx, cy) => { const o = mineEye(); return o?.at && o.at[0] === cx && o.at[1] === cy ? ["your eye", `You see ${o.far} squares from here as well, and can throw at what it sees if it is in reach. Nothing sees you through it. Step on it to have it back.`] : null; });
MORE.help.push(() => ["", "What you are not shown", "An injured head may keep something from you: a blank slip on a mark is a count you cannot make out from there, a grey swatch its colours. Go within three squares of it and it is whole. What a deed of yours will do is always said."]);
}
