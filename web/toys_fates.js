"use strict";
// Hurt alike, one fate. The rule is web/toys/fates.py
{
// While something is up, what each has lost is written small beside its feet, yours too: that is the number to aim for. Where two are the same,
// both numbers get a paper frame, and a sewn thread runs from one to the other: long stitch, short stitch. From you it runs one way, with little arrowheads.
const PAPER = [1.0, .92, .74], SEWN = [.42, 1.0, .95], HOT = [1.25, .55, .25], lines = d => d.on.flatMap(([, ids, you, n, each]) => { const all = ids.map(find).filter(Boolean); return [...(each ? all.slice(1).map((b, i) => [all[i], b, 0, n.some(Boolean)]) : []), ...(you ? all.map(b => [me, b, 1, n.some(Boolean)]) : [])]; });
const number = (w, c, framed) => { const [x, y] = at(w), t = `-${w.max - w.hp}`, X = x + 23, Y = y + 9, W = t.length * 6 + 6; tagline(t, X, Y, 3, c); if (framed) { for (const s of [-1, 1]) { spr({ w: W, h: 1 }, X, Y + s * 6, { m: 3, z: 3, c, k: 1.1 }); spr({ w: 1, h: 12 }, X + s * W / 2, Y, { m: 3, z: 3, c, k: 1.1 }); } } };
MORE.each.push(() => { if (!st.alive || !st.actors.some(a => a.foe && !a.asleep)) return; const d = st.toys.fates, on = new Set(d ? d.on.flatMap(([, ids, you]) => you ? [me.id, ...ids] : ids) : []);
  for (const w of [me, ...who]) if (w.hp < w.max && w.hp > 0 && (w === me || !w.asleep && (w.foe || w.side === "companion") && seen[idx(w.x, w.y)])) number(w, on.has(w.id) ? SEWN : PAPER.map(v => v * .7), on.has(w.id)); });
MORE.toys.fates = d => { if (!st.alive) return;
  for (const [a, b, way, n] of lines(d)) { const [x, y] = at(a), [X, Y] = at(b), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), l = Math.hypot(dx, dy), m = Math.max(3, l / 8 | 0), c = n ? HOT : SEWN;
    for (let i = 1; i < m; i++) { const u = i / m, sag = 7 * Math.sin(u * Math.PI), big = i % 2, k = n && !calm ? .8 + .5 * Math.max(0, Math.sin(time * 7 - i)) : .9; spr({ w: big ? 5 : 2, h: 2 }, x + dx * u, y + dy * u + 4, { m: 3, z: 14 - sag, c, k });
      if (way && i % 4 === 3) for (const s of [-1, 1]) spr({ w: 2, h: 2 }, x + dx * u - dx / l * 3 - dy / l * 3 * s, y + dy * u + 4 - dy / l * 3 + dx / l * 3 * s, { m: 3, z: 14 - sag, c, k }); } } };
// what one felt runs along the thread to the other
MORE.acts.fate = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - x, LX), dy = nigh(Y - y, LY); for (let i = 0; i <= 10; i++) later(i * .014, () => bit({ x: x + dx * i / 10, y: y + dy * i / 10 + 4, h: 12, g: 0, life: .35, c: SEWN, k: 1.6 })); later(.16, () => { hoop(x + dx, y + dy + 5, 16, 5, .2, SEWN, { n: 18 }); burst(x + dx, y + dy, "", 8, SEWN, .5); }); };
// and a line on the card of each
const told = tell; tell = () => { told(); const d = st.toys.fates; if (!d || !st.alive) return;
  for (const [, ids, you, n, each] of d.on) for (const id of ids) { const card = $("foes").querySelector(`[data-id="${id}"]`); if (!card) continue; const own = st.actors.find(a => a.id === id), rest = [...new Set(ids.filter(o => o !== id).map(o => st.actors.find(a => a.id === o)).filter(Boolean).map(a => a.name.split(" of ")[0]).map(n => n === own.name.split(" of ")[0] ? n.replace(/^the /i, "the other ") : n))].join(" and ");
    card.querySelector("p").after(make("p", "trade", [each && `As hurt as ${rest}: what one feels, the other loses too`, you && "As hurt as you: what you feel, it loses too"].filter(Boolean).join(". ") + (n[ids.indexOf(id)] ? `. This turn: ${n[ids.indexOf(id)]}` : ""))); } };
LESSONS.splice(-3, 0, ["fates", s => s.toys.fates?.on.some(o => o[4]), "Hurt alike, one fate", "These have lost the same amount of life, so a thread joins them: what one feels, the other loses too, whatever it is doing. It lasts until one of them gets life back."],
  ["fatesyou", s => s.toys.fates?.on.some(o => o[2]), "As hurt as you", "It has lost as much life as you. Whatever you feel now, it loses too. What it feels does not come back to you."]);
MORE.help.push(() => ["", "Hurt alike", "The small number beside each is the life it has lost. Two with the same number are joined: what one feels, the other loses too. With you it goes one way: what you feel, it loses. A small hit can be the right one."]);
}
