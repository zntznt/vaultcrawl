"use strict";
// What stands in a dark room and still has its power in it. The rule is in web/toys/way_gift.py
{
// The thing in the middle of a room has its colours for as long as its power is in it, on a small mat that says which square is meant. Lifted, it is as grey as all the rest.
// Near a sleeper a thread is sewn round every square on which it would notice you if your next step took you there: with one that hears, it draws in when you stand still.
const MAT = ["..p.p.p.p.p.p.p.p.p.p.p.p..", ".ppppppppppppppppppppppppp.", "ppoLLLLLLLLLLLLLLLLLLLLLopp", ".pLLLrLLLrLLLrLLLrLLLrLLLp.", "ppLLrrrLrrrLrrrLrrrLrrrLLpp", ".pLLLrLLLrLLLrLLLrLLLrLLLp.", "ppLLLLLLLLLLLLLLLLLLLLLLLpp", ".pLLLrLLLrLLLrLLLrLLLrLLLp.", "ppoLrrrLrrrLrrrLrrrLrrrLopp", ".ppppprpppprppppprpppprpppp", "..p.p.p.p.p.p.p.p.p.p.p.p.."];
MORE.sprites.push(make => { for (const [n, L, r] of [["gfmat", "#c9b48a", "#a5342f"], ["gfbare", "#6d6878", "#4a4558"]]) make(n, 27, MAT.length, g => MAT.forEach((row, y) => [...row].forEach((c, x) => c !== "." && g.p(x, y, rgb({ p: n === "gfmat" ? "#f6ebc8" : "#8d8799", L, r, o: "#1a1016" }[c]), .08)))); });
const all = () => st.toys.way_gift?.list || [], of = n => all().find(o => o.note === n), SEWN = [1.05, .95, .72], MISS = [1.3, .62, .3];
MORE.keeps = q => !!of(q.note)?.full;
// on its keeper, too
MORE.about = (was => w => { const o = w.asleep && all().find(o => o.id === w.id); return (was?.(w) || "") + (!o ? "" : o.full ? `. While it does not know you are there you can lift ${o.name}` : ". You have robbed it: it is a step harder"); })(MORE.about);
const sew = (cells, k) => { const own = new Set(cells.map(c => c.join())); for (const [cx, cy] of cells) { const [x, y] = px2([cx, cy]);
  for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { if (own.has([cx + i, cy + j].join()) || rock(cx + i, cy + j)) continue; for (const s of [-10, 0, 10]) spr(i ? { w: 2, h: 5 } : { w: 5, h: 2 }, x + i * 15 + (i ? 0 : s), y + j * 15 + (i ? s : 0) + 2, { m: 3, z: 1, c: SEWN, k }); } } };
MORE.toys.way_gift = (d, light) => { if (!st.alive) return;
  for (const o of d.list) { const [x, y] = px2(o.at), q = props.find(q => q.note === o.note); spr(o.full ? "gfmat" : "gfbare", x, y + 18, { m: 5 }); if (o.full && q) { light(x, y + 10, 20, 84, q.light, .75); const said = (q.words || "").replace(/\s+/g, ""); for (let i = 0; i < 4 && said; i++) { const u = calm ? (i + .5) / 4 : (time * .16 + i / 4) % 1, n = said.charCodeAt((i * 7 + (calm ? 0 : time * .16 + i / 4 | 0) * 5) % said.length); glyph(n, x + Math.sin(u * 7 + i * 1.9) * 11, y + 18, { z: 14 + u * 34, c: q.light.map(v => v * Math.sin(u * 3.14)), k: 1.4 }); } }      // its own words, that would go home if they could
    const w = o.due && find(o.id); if (w) { const [X, Y] = at(w); spr("fttag20", X, Y + 24, { m: 6, z: 76, k: .4 }); tagline(String(o.due), X, Y + 25, 80, MISS); } }
  if (d.near) { if (d.near.loud.length) sew(d.near.loud, .3); sew(d.near.now, 1.15); } };
MORE.acts.wits = (was => f => { was?.(f); if (f.what !== "misses" || !f.pin) return; const w = find(f.b), [x, y] = px2(f.pin); if (w) { const [X, Y] = at(w); cry("!?", X, Y, MISS, 48); } if (there(f.pin)) hoop(x, y + 4, 30, 6, .5, MISS, { n: 40 }); })(MORE.acts.wits);
const there = ([cx, cy]) => (known[idx(2 * cx, 2 * cy)] || 0) > .5;

// ---- said: what it goes by in its sleep, and what helps afterwards
const HOW = { sight: ["Asleep it sees 4 squares, along a clear line.", "Then have a wall between you."], hear: ["Asleep it hears a run at 4 squares and a step at 2: stand still between steps.", "Then stand still."],
  smell: ["Asleep it notices you at 2 squares.", "Then it follows the way you went: go over wet ground."], life: ["Asleep it feels you at 4 squares, along a clear line.", "Then only distance helps: more than nine squares."] };
HOW.mind = HOW.life;
MORE.tips.unshift((cx, cy) => { const o = all().find(o => o.at[0] === cx && (o.at[1] === cy || o.at[1] === cy + 1)); if (!o || !there(o.at)) return null;
  if (!o.full) return ["Its power is gone", `You have it. Win the room and it still gives light, lamp and life. ${o.due ? `In ${some(o.due, "turn")} its keeper finds out. ${HOW[o.by][1]}` : ""}`];
  return [`${o.name} is still in it`, `${o.line[0].toUpperCase()}${o.line.slice(1)}. Win the room and you have it, with light, lamp and life. Or lift only this, from beside it, while its keeper does not know you are there. ${o.up ? "Its keeper is up." : o.quiet ? HOW[o.by][0] : "No way there on foot goes unnoticed: it takes steam, or a noise elsewhere."}`]; });
const d1 = () => st.toys.way_gift;
// at the door, once you know who lives there: what its room asks of a quiet hand
MORE.tips.unshift((cx, cy) => { const s = (st.toys.signs || []).find(s => s.at[0] === cx && s.at[1] === cy), kind = s?.sure && (d1()?.kinds || {})[s.kind]; return kind ? [s.name, `${s.says} What stands in there can be lifted without a fight. ${HOW[kind][0]}`] : null; });
LESSONS.splice(LESSONS.findIndex(l => l[0] === "mix"), 0, ["gift", s => s.toys.way_gift?.near, "It is still in there", "The thing in this dark room has its colours, so its power is in it. The thread shows where the sleeper would notice you. Go round it, stand beside the thing and press E: the power is yours, once. The room stays dark, and its keeper comes looking, harder than before."]);
MORE.help.push(() => ["E", "Lift a power", "A thing that has its colours in a dark room still has its power. Beside it, while its keeper sleeps or has lost you, you can lift it: only the power, only once. The room stays dark and burns no lamp, and a few turns later its keeper goes to that square to look for you, and is a step harder from then on. Felled later, the room gives everything but what you took."]);
}
