"use strict";
// Where a keeper sleeps, and what comes of it when somebody else lies there. The rule is in web/toys/way_bed.py
{
// a blanket folded once, laid flat, and a pillow. Made while it is slept in; turned back at one corner, with a hollow in the pillow, while nobody is in it.
// p: the pale edge to the light, B b: the blanket and its fold, L l: the sheet under it, W w o: the pillow and the hollow in it, k: the shadow
const PAPERS = Object.fromEntries(Object.entries({ p: "#f6ebc8", B: "#6f4a63", b: "#553450", s: "#8a6078", L: "#cdb98c", l: "#a98f68", W: "#e6d8ae", w: "#c0a878", o: "#86704f", k: "#1a1016" }).map(([k, v]) => [k, rgb(v)]));
const CUTS = {
  made: ["pppppppppppppppppppppppppp..", "pLLLLLLLppBBBBBBBBBBBBBBBBk.", "pLpppppwLpBBBBBBBBBBBBBBBBk.", "pLpWWWWwkpBBBBBBBBBBBBBBBBk.", "pLpWWWWwkpBsBBBBBBBBBBBsBBk.", "pLpWWWWwkpBBBBBBBBBBBBBBBBk.", "pLpWWWWwkpBBBBBBBBBBBBBBBBk.", "pLpWWWWwkpBBBBBsBBBBBBBBBBk.", "pLpWWWWwkpbbbbbbbbbbbbbbbbk.", "pLpWWWWwkpbbbbbbbbbbbbbbbbk.", "pLpWWWWwkpbbbbbbbbbbbbsbbbk.", "pLpWWWWwkpbbsbbbbbbbbbbbbbk.", "pLpWWWWwkpbbbbbbbbbbbbbbbbk.", "pLwwwwwwkpbbbbbbbsbbbbbbbbk.", "pLLkkkkkkpbbbbbbbbbbbbbbbbk.", "plllllllkpbbbbbbbbbbbbbbbbk.", ".kkkkkkkkkkkkkkkkkkkkkkkkkk."],
  open: ["pppppppppppppppppppppppppp..", "pLLLLLLLLLLLLLLLLLLppBBBBBk.", "pLpppppwLLLLLLLLLLLpBpBBBBk.", "pLpWWWWwkLLLLLLLLLLpBBpBBBk.", "pLpWoowwkLLLllLLLLLpBBBpBBk.", "pLpWooowkLLlllllLLLpBBBBpBk.", "pLpoooowkLLllllllLLpssssspk.", "pLpWooowkLLlllllLLLkkkkkkBk.", "pLpWoowwkLLLllLLLLpbbbbbbbk.", "pLpWWWWwkLLLLLLLLpbbbbbbbbk.", "pLpWWWWwkLLLLLLLpbbbbbsbbbk.", "pLpWWWWwkLLLLLLpbbbbbbbbbbk.", "pLpWWWWwkLLLLLpbbbbbbbbbbbk.", "pLwwwwwwkLLLLpbbbsbbbbbbbbk.", "pLLkkkkkkLLLpbbbbbbbbbbbbbk.", "pllllllllllpbbbbbbbbbbbbbbk.", ".kkkkkkkkkkkkkkkkkkkkkkkkkk."],
  // what it takes with it: the blanket, rolled up and tied
  roll: ["..pppppppppp..", ".pssBpwBBBpwB.", "pspsBpwBBBpwBk", "psbpBpwBBBpwBk", "pspsbpwbbbpwbk", ".pssbpwbbbpwbk", "..kkkkkkkkkkk."],
};
MORE.sprites.push(make => { for (const [name, rows] of Object.entries(CUTS)) make("wbed" + name, rows[0].length, rows.length, g => rows.forEach((row, y) => [...row].forEach((c, x) => c !== "." && g.p(x, y, PAPERS[c], c === "k" ? 0 : .12)))); });
const WARM = [1.2, .88, .5], DIM = [.7, .62, .55], homeless = w => w.foe && w.bed?.startsWith("It has no home");
MORE.toys.bed = (d, light) => { for (const b of d.beds) { const [x, y] = px2(b.at), on = b.at[0] === st.me.x && b.at[1] === st.me.y;
    spr(b.out ? "wbedopen" : "wbedmade", x, y + 11, { m: 5 });
    if (!b.out) continue; const go = !b.has; if (on || go) brackets(x, y, go ? WARM : DIM, .8);
    // one bead for every turn it takes, and it fills
    if (on && st.alive) for (let i = 0; i < b.of; i++) { const full = i < b.n, X = x + (i - (b.of - 1) / 2) * 10; spr("fttag20", X, y + 7, { m: 6, z: 76, w: 9, h: 9, k: .5 }); spr({ w: 5, h: 5 }, X, y + 7, { m: 6, z: 79, c: full ? WARM : DIM, k: full ? 1.7 + (calm ? 0 : .3 * Math.sin(time * 5)) : .5 }); }
    if (on && b.n) light(x, y, 20, 40 + 30 * b.n, WARM, .3 * b.n); } };
MORE.each.push(() => { for (const w of who) if (homeless(w)) { const [x, y] = at(w); spr("wbedroll", x + 13, y + 13, { m: 6, z: 1 }); } });
MORE.acts.bed = f => { if (f.say) say(f.say[0].toUpperCase() + f.say.slice(1)); const [x, y] = px2(f.at); hoop(x, y + 4, f.what === "felt" ? 6 : 26, f.what === "felt" ? 40 : 8, .5, f.what === "back" ? [1.25, .5, .3] : WARM, { n: 40 }); };
const price = "Light, a lamp and safe ground, but no power and no life: its keeper keeps those and moves in with a neighbour.";
MORE.tips.push((cx, cy) => { const b = st.toys.bed?.beds.find(b => b.at[0] === cx && b.at[1] === cy); if (!b) return null; const far = !b.far ? "" : b.far > 98 ? " It finds no way back here." : ` It is ${some(b.far, "step")} off, and comes home from the first turn you stay.`;
  return [`The bed of ${b.who}`, `${!b.out ? `While it is out and has lost you, stay here ${b.of} turns and ${b.title} lights.` : b.has ? "It has you. As long as it does, its bed counts for nothing." : `Stay ${some(b.of - b.n, "turn")} and ${b.title} lights.${far}`} ${price}`]; });
LESSONS.splice(LESSONS.findIndex(l => l[0] === "mix"), 0,
  ["bed", s => s.toys.bed?.beds.some(b => b.out && !b.has && s.vis.includes(b.at[1] * S.rows[0].length + b.at[0])), "Its bed is empty", `Stay on it for three turns while its keeper is out and does not have you, and the room lights. It feels you from the first turn and comes home. ${price}`],
  ["roll", s => s.actors.some(homeless), "It has no home now", "It carries its bed and the power of its room. It cannot mend, so whatever you do to it stays done. When it has lost you it sleeps in a neighbour's room, beside whoever holds that."]);
MORE.help.push(() => ["", "The bed of a keeper", `Draw it out, lose it, and stay three turns on the square it sleeps on: its room lights without a fight. ${price}`]);
}
