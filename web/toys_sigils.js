"use strict";
// A sigil set down on the ground, and what it does to the marks round it. The rule is in web/toys/sigils.py
// Each is a small paper thing whose shape says what it does, with a brass pin for every blast it can still stand. Cut lines on the floor
// show how far it works, and scraps of paper run from where a mark was laid to where it will go off.
{
const DARK = "#1a1423", tones = { Ward: ["#234a66", "#3f86ab", "#8fd0e2", "#e2f6f2"], Recall: ["#1f4d3c", "#3c8a5e", "#86cd84", "#e6f6cc"], Rally: ["#6e2c1e", "#c05a2c", "#f0a04c", "#ffe6b0"],
  Echo: ["#4b466e", "#7d79ae", "#b8b8dc", "#f4f2fa"], Phase: ["#47286c", "#7a46a8", "#b484dc", "#eedcfa"] };
// a sheet is one colour: its lit face, its shaded face, and the pale edge towards the light
const sheet = (g, tri, pts, c, edge) => { for (let i = 1; i < pts.length - 1; i++) tri(g, pts[0], pts[i], pts[i + 1], c); if (edge) { const [[x0, y0], [x1, y1]] = edge, n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)); for (let i = 0; i <= n; i++) g.p(Math.round(lerp(x0, x1, i / n)), Math.round(lerp(y0, y1, i / n)), g.pale); } };
const CUT = {
  // a screen of two leaves with the fold in the middle: one side is the other, turned about
  Ward(g, tri, [a, b, c]) { sheet(g, tri, [[2, 8], [12, 3], [12, 25], [2, 28]], c, [[2, 8], [12, 3]]); sheet(g, tri, [[13, 3], [23, 8], [23, 28], [13, 25]], a, [[13, 3], [23, 8]]); g.r(5, 14, 4, 4, a); g.r(16, 14, 4, 4, c); g.r(12, 3, 1, 22, b); },
  // a funnel, wide open at the top
  Recall(g, tri, [a, b, c]) { sheet(g, tri, [[1, 5], [24, 5], [15, 19], [10, 19]], b, [[1, 5], [24, 5]]); sheet(g, tri, [[4, 7], [21, 7], [13, 13]], a); sheet(g, tri, [[1, 5], [10, 19], [6, 5]], c); sheet(g, tri, [[10, 19], [15, 19], [17, 28], [8, 28]], c); },
  // a flag that has just been dropped: go
  Rally(g, tri, [a, b, c]) { g.r(5, 2, 3, 26, a); g.r(5, 2, 1, 26, g.pale); sheet(g, tri, [[8, 3], [23, 7], [17, 11], [23, 16], [8, 18]], c, [[8, 3], [23, 7]]); sheet(g, tri, [[8, 11], [17, 11], [23, 16], [8, 18]], b); g.r(2, 26, 9, 3, b); },
  // one card, and the same card again behind it
  Echo(g, tri, [a, b, c]) { sheet(g, tri, [[9, 2], [24, 2], [24, 20], [9, 20]], a, [[9, 2], [24, 2]]); sheet(g, tri, [[2, 9], [17, 9], [17, 28], [2, 28]], c, [[2, 9], [17, 9]]); for (const [x, y, q] of [[13, 7, b], [6, 15, a]]) { g.r(x, y, 7, 7, q); g.r(x + 2, y + 2, 3, 3, q === a ? c : a); } },
  // a turnstile: two leaves on one pin
  Phase(g, tri, [a, b, c]) { g.r(11, 5, 3, 23, a); sheet(g, tri, [[1, 6], [12, 9], [12, 15], [1, 18]], c, [[1, 6], [12, 9]]); sheet(g, tri, [[13, 12], [24, 9], [24, 21], [13, 18]], b, [[13, 12], [24, 9]]); g.r(11, 9, 3, 3, rgb("#e0b04c")); g.r(6, 26, 13, 3, b); },
};
MORE.sprites.push((make, tri) => { for (const [k, draw] of Object.entries(CUT)) make("sg" + k, 27, 31, g => { const t = tones[k].map(rgb); g.pale = t[3]; draw(g, tri, t); g.outline(rgb(DARK)); });
  make("sgpin", 5, 5, g => { g.r(1, 0, 3, 5, rgb("#b07a2c")); g.r(0, 1, 5, 3, rgb("#b07a2c")); g.r(1, 1, 2, 2, rgb("#ffe2a0"), .3); }); });

const hue = k => hueOf(k.toLowerCase()), data = () => st.toys.sigils || { stands: [], ways: [], flow: [], rule: {} };
const scraps = (a, b, c, k) => { const [X0, Y0] = px2(a), [x, y] = px2(b), dx = nigh(x - X0, LX), dy = nigh(y - Y0, LY), n = Math.max(2, Math.hypot(dx, dy) / 11 | 0); for (let i = 0; i <= n; i++) { const u = calm ? i / n : (i / n + time * .5) % 1; spr({ w: 5, h: 3 }, X0 + dx * u, Y0 + dy * u + 6, { m: 3, z: 3 + 9 * Math.sin(u * 3.14), c, k: k * (.5 + .5 * u) }); } };
MORE.toys.sigils = ({ stands, flow }, light) => {
  for (const s of stands) {
    const [x, y] = px2(s.at), c = hue(s.kind), key = new Set(s.near.map(String)), sway = calm ? 0 : Math.sin(time * 2 + x) * .6;
    // the edge of what it reaches, as a line of short cuts
    for (const [cx, cy] of s.near) { const [X, Y] = px2([cx, cy]); for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) if (!key.has([cx + i, cy + j].join())) for (const q of [-9, 0, 9]) spr({ w: j ? 5 : 2, h: j ? 2 : 5 }, X + i * 15 + (j ? q : 0), Y + 3 + j * 15 + (i ? q : 0), { m: 3, c, k: .55 }); }
    spr("sg" + s.kind, x, y + 11 + sway, { m: 1, flip: s.kind === "Phase" && s.swap && !calm && time * 3 % 2 < 1 ? -1 : 1 });
    for (let i = 0; i < Math.min(5, s.left); i++) spr("sgpin", x + (i - (Math.min(5, s.left) - 1) / 2) * 7, y + 16, { m: 6, z: 1, k: s.left === 1 && !calm ? .6 + .4 * Math.abs(Math.sin(time * 5)) : 1 });
    light(x, y + 4, 14, 58, c, .45);
    for (const id of s.lured) { const w = find(id); if (w) scraps([w.x / 2, w.y / 2], s.at, [1, .92, .74], .5); }      // who is after it
    if (s.kind === "Phase" && s.swap) scraps([st.me.x, st.me.y], [2 * s.at[0] - st.me.x, 2 * s.at[1] - st.me.y], c, 1.3);
  }
  for (const [a, b, x, y] of flow) scraps([a, b], [x, y], [1, .92, .74], 1);
};

MORE.acts.setdown = f => { const [x, y] = px2(f.at), c = hue(f.what); hoop(x, y + 4, 8, 78, .4, c, { n: 70 }); burst(x, y, "", 12, [1, .92, .74], .6); };
MORE.acts.tookup = f => { const [x, y] = px2(f.at); hoop(x, y + 4, 50, 5, .3, hue(f.what), { n: 44 }); };
MORE.acts.stood = f => { const [x, y] = px2(f.at), c = hue(f.what); if (!f.broke) return hoop(x, y + 4, 6, 26, .3, c, { n: 30 }); shatter(x, y, c); cry("worn out", x, y, [1, .92, .74], 40); };
MORE.acts.swapped = f => { const [a, b] = px2(f.was), [x, y] = px2(f.to), c = hue("Phase"); hoop(a, b + 4, 30, 4, .35, c, { n: 40 }); hoop(x, y + 4, 4, 30, .35, c, { n: 40 }); };

MORE.tips.push((cx, cy) => { const s = data().stands.find(s => s.at[0] === cx && s.at[1] === cy); return s && [`${s.kind}, set down`, `Two squares round it, ${data().rule[s.kind]}. It stands ${some(s.left, "more blast")}. ${s.lured.length ? "Somebody is after it. " : ""}Step onto it to have it back.`]; });
MORE.help.push(() => ["s", "Set down a sigil", "beside you, and it works two squares round itself. Ward: what is about to go off goes off on its far side. Recall: marks come a square nearer to it each turn. Rally: they go off this turn. Echo: they go off twice. Phase: you change places with a creature straight across it. Creatures go for it when it is nearer than you, and each blast near it wears it down. Two that stand close work together."]);

// S asks which way for the one that would do most good, and S again for the next one you carry
let asked = null, when = -1;
HANDS.splice(HANDS.length - 1, 0, { id: "sigil", key: "S", name: "Set down", tip: "Set a sigil down beside you. It changes the marks two squares round it, whoever laid them. Press S again for the next one you carry.",
  on: () => data().ways.length, hot: () => data().ways.some(w => w[4]), no: "You carry none, or there is no room beside you.",
  go() { const kinds = [...new Set(data().ways.map(w => w[0]))]; run = null; if (!kinds.length) return refuse("sigil", "You carry no sigil, or there is no room beside you. They lie about in dark rooms, and a fabricator makes them."); asked = when === st.turn && kinds.includes(asked) ? kinds[(kinds.indexOf(asked) + 1) % kinds.length] : (data().ways.find(w => w[4]) || data().ways[0])[0]; when = st.turn; const kind = asked;
    point(`Set the ${kind} down where?${kinds.length > 1 ? " S for the next." : ""}`, d => send("use", ["sigils", [kind, d]]), Object.fromEntries(data().ways.filter(w => w[0] === kind).map(([, d, at, say, hot, bad, marks]) => [d, { at, say: say || "nothing yet", hot, bad, marks }]))); } });
PICT.sigil = ["............", "...######...", "..#......#..", "..#.####.#..", "..#.#..#.#..", "..#.####.#..", "..#......#..", "...######...", ".....##.....", ".....##.....", "..########..", ".##########."];
}
