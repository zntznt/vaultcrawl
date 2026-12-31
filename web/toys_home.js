"use strict";
// At home in one colour: a small pennant with its sign stands at its feet. The rule is web/toys/home.py
{
// The staff is brass, the cloth is of its colour with a notch cut out, and the sign on it is the one the marks have. If what is about to go off under it
// comes to something else for it than the number on the tile, what it will feel is written beside the pennant.
const NEAR = 24, cloth = e => EL[e], all = () => st.toys.home?.list || [];
MORE.sprites.push((make, tri, { dark }) => make("hmflag", 17, 22, g => { const w = [255, 255, 255]; for (let y = 2; y < 14; y++) for (let x = 3; x < 16 - Math.max(0, 3 - Math.abs(y - 7.5)); x++) g.p(x, y, w.map(v => v * (y < 3 || x < 4 ? 1 : y > 12 ? .55 : .74)), .3); g.outline(dark); }));
MORE.sprites.push((make, tri, { dark }) => make("hmstaff", 5, 22, g => { g.r(1, 1, 2, 20, rgb("#dca03a"), .2); g.r(1, 1, 1, 20, rgb("#ffd978"), .2); g.outline(dark); }));
MORE.toys.home = () => { if (!st.alive) return;
  for (const [id, e, , due, felt] of all()) { const w = find(id); if (!w || w.asleep && !near(w)) continue; const [x, y] = at(w), X = x - 25, Y = y + 12 + NEAR;
    spr("hmstaff", X - 8, Y, { m: 6, z: NEAR }); spr("hmflag", X, Y, { m: 6, z: NEAR, c: cloth(e), k: .9 }); spr("sign" + e, X + 1, Y + 1, { m: 6, z: NEAR + 11, c: [1.2, 1.15, 1], k: 1 });
    if (due !== felt) tagline(String(felt), X + 2, Y + 2, NEAR + 25, felt > due ? [1.5, .6, .25] : [.8, .85, .95]); } };
const near = w => Math.max(Math.abs(nigh(w.x - me.x, LX / T)), Math.abs(nigh(w.y - me.y, LY / T))) <= 5, up1 = t => t[0].toUpperCase() + t.slice(1);
const told = tell; tell = () => { told(); if (st.alive) for (const [id, e, f] of all()) $("foes").querySelector(`[data-id="${id}"] p`)?.after(make("p", "trade", `At home in ${e}, which multiplies nothing for it. ${up1(f)} counts twice`)); };
LESSONS.splice(LESSONS.findIndex(l => l[0] === "mix"), 0, ["home", s => (s.toys.home?.list || []).some(([id]) => s.actors.some(a => a.id === id && a.foe && !a.asleep)), "It is at home in a colour", "The pennant at its feet says which. That element multiplies nothing for it, and alone does it no harm. What undoes that element counts twice. Your blows are the same as ever."]);
MORE.help.push(() => ["", "At home", "From danger 3 on a creature is at home in one element: the pennant at its feet. For it that element adds its power and counts as no kind, and what undoes it counts as two. Fire and water undo each other, so do acid and light. Fire undoes ice, and ice undoes charge. So look before you fight, and bring the other one."]);
}
