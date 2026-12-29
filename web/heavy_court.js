"use strict";
// Attended: how it looks, and its sign by the door. The rule is in web/heavy/court.py
{
// Each of them carries a flag of cut paper. From those beside it a string of such flags hangs across to it and before its feet: while it hangs, a hit does nothing. No string, and it stands there bare.
// Where they come in lies a doormat, worn by small feet. By the door outside, the same feet, all going in.
const INK = Object.fromEntries(Object.entries({ p: "#f6ebc8", o: "#d9743f", O: "#8f3a2b", m: "#c79a4b", M: "#7c5a2c", k: "#1a1016" }).map(([k, v]) => [k, rgb(v)]));
const CUT = {
  ctflag: ["pppppp", "pooooO", "po..oO", "pooooO", ".poOO.", "..pO.."],
  ctfoot: ["pk.pk.pk", "kk.kk.kk", "........", ".ppppkk.", ".pkkkkk.", ".pkkkkk.", "..pkkk..", "...kk..."],
  ctmat: ["pppppppppppppppppppppp", "pmmmmmmmmmmmmmmmmmmmmM", "pmMMMMMMMMMMMMMMMMMMmM", "pmMmmkmmmmmmkmmmmmkMmM", "pmMmkkkmmkmkkkmmkkkMmM", "pmMmmkmmkkkmkmmmmkmMmM", "pmMmmmmmmkmmmmmmmmmMmM", "pmMMMMMMMMMMMMMMMMMMmM", "pmmmmmmmmmmmmmmmmmmmmM", "MMMMMMMMMMMMMMMMMMMMMM"],
};
const turn = rows => Array.from({ length: rows[0].length }, (_, x) => rows.map(r => r[x]).reverse().join(""));      // a quarter to the right
for (let i = 1; i < 4; i++) CUT["ctfoot" + i] = turn(CUT[i > 1 ? "ctfoot" + (i - 1) : "ctfoot"]);
MORE.sprites.push(make => { for (const [name, rows] of Object.entries(CUT)) make(name, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INK[c], .14)))); });
const GOLD = [1, .82, .4], RED = [1.2, .5, .26];
const words = (id, t) => { const p = document.querySelector(`#foes [data-id="${id}"] p`); if (p && p.textContent === "Coming for you") p.textContent = t; };
const sway = i => calm ? 0 : Math.sin(time * 3 + i) * .9;
// a flag on a stick over each of them, so that you find it behind the back of the one it belongs to, and a string from there down to the big one's feet
const flag = (X, Y, i, k = 1) => { spr({ w: 2, h: 15 }, X, Y + 12, { m: 3, z: 26, c: [.5, .36, .2], k }); spr("ctflag", X + 7, Y + 12, { m: 6, z: 30 + sway(i), w: 14, h: 13, k: .5 }); };
const string = (x, y, X, Y) => { const dx = nigh(X - x, LX), dy = nigh(Y - y, LY); for (let i = 1; i < 5; i++) { const u = i / 5; spr("ctflag", x + dx * u, y + dy * u + 14, { m: 6, z: 34 * (1 - u) + 6 - 10 * Math.sin(u * 3.1416) + sway(i), w: 9, h: 9, k: .5 }); } };
MORE.heavy.court = {
  draw(o, x, y, light) { const d = o.more; for (const id of d.own) words(id, d.by.includes(id) ? "Stays beside it" : o.asleep ? "Asleep" : d.keeps.includes(id) ? "Keeps the door" : "On its way to it");
    if (d.mat) { const [X, Y] = px2(d.mat); if (Math.abs(nigh(X - x, LX)) < 420) spr("ctmat", X, Y + 13, { m: 5, w: 26, h: 12, k: .3 }); }
    if (o.asleep) return;
    d.own.forEach((id, i) => { const w = who.find(w => w.id === id); if (!w) return; const [X, Y] = at(w); flag(X, Y, i); if (d.by.includes(id)) string(X, Y, x, y); });
    if (d.by.length) for (let i = 0; i < 5; i++) spr("ctflag", x - 22 + i * 11, y + 17, { m: 6, z: 3 - 3 * Math.sin((i + .5) / 5 * 3.1416) + sway(i), w: 11, h: 11, k: .6 });       // hung before its feet: while this is up, a hit does nothing
    if (d.by.length || !o.knows) return;
    brackets(x, y, GOLD, calm ? 1.2 : 1.1 + .3 * Math.sin(time * 6)); light(x, y + 4, 20, 70, GOLD, .4); },       // nobody beside it: this is the moment
  door(o, x, y) { const [i, j] = o.out.to || [0, -1];      // eight small feet, one after the other, over the sill
    for (let n = 0; n < 8; n++) { const u = (n - 3.5) * 3.6, s = n & 1 ? 4 : -4, w = (n * 7 % 5 - 2) * 1.6; spr("ctfoot" + (j < 0 ? "" : j > 0 ? 2 : i > 0 ? 1 : 3), x + i * u + (j ? s : 0) + (j ? w : 0), y + 6 + j * u * .8 + (j ? 0 : s) + (j ? 0 : w), { m: 6, k: .12, c: [1, 1, 1] }); } } };
// you have seen it: the hit went into the string
MORE.acts.court = f => { const [x, y] = px2(f.at); cry("nothing", x, y, GOLD, 50); for (const c of f.by) { const [X, Y] = px2(c); hoop(X, Y + 4, 16, 4, .35, RED, { n: 20 }); for (let i = 0; i < 6; i++) bit({ x: X, y: Y, h: 16, vx: (i - 2.5) * 16, vy: 0, vh: 40, g: 120, life: .7, c: i & 1 ? GOLD : RED, k: 1.3 }); } };
}
