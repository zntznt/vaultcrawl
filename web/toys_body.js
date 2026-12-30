"use strict";
// What you are made of: a paper figure beside the candle, the names of what ails you, the page that came loose, and the blink. The rules are in web/toys/body.py
{
const FIG = ["....hhhhhh....", "...hhhhhhhh...", "...hhhhhhhh...", "...hhhhhhhh...", "....hhhhhh....", "..............", ".aa.tttttt.aa.", ".aa.tttttt.aa.", ".aa.tttttt.aa.", ".aa.tttttt.aa.", ".aa.tttttt.aa.", ".aa.tttttt.aa.", ".aa.tttttt.aa.", "....tttttt....", "..............", "....ll..ll....", "....ll..ll....", "....ll..ll....", "....ll..ll....", "...lll..lll..."];
const WHO = { h: "head", a: "arms", t: "torso", l: "legs" }, HIT = { head: "when you use one of the five arts", arms: "when you strike, shove, throw or make something", torso: "when you stand still", legs: "when you take a step" };
const HUES = { hushed: "#8a93b8", smoulder: "#ff8a3a", loose: "#f6ebc8", stutter: "#ffe25a" }, hue = k => HUES[k] || MORE.ills[k]?.hue || "#5a4030", BIG = 3, cap1 = s => s[0].toUpperCase() + s.slice(1);
const span = Object.fromEntries("hatl".split("").map(k => [k, [FIG.findIndex(r => r.includes(k)), FIG.findLastIndex(r => r.includes(k))]]));
const box = document.getElementById("flesh"), cv = document.createElement("canvas"); cv.width = 14; cv.height = 20; cv.style.width = 14 * BIG + "px"; cv.style.height = 20 * BIG + "px"; box.append(cv);
const mine = () => st.toys.body, words = p => `${p.has} of ${p.most} life${p.most < p.whole ? `, ${p.whole} when it is well` : ""}. A blow finds ${/s$/.test(p.k) ? "them" : "it"} ${HIT[p.k]}.` + (p.ill ? ` ${told(p.ill)}` : "");
const told = ([key, name, takes, gives, ends, bad, word, rooms]) => `${name}, ${word}. ${takes} ${gives} ${bad > 2 ? "Nothing here ends it." : `It ends with ${ends}${rooms ? `, or when ${some(rooms, "more room")} ${rooms === 1 ? "is" : "are"} lit` : ""}.${MORE.ills[key]?.now?.(mine().ills[key]) || ""}`}`;

// what the ground has left on you, and the one thing it puts a price on
const ASKS = { fire: "Standing still costs 1 life.", water: "Throwing, laying or making something costs 1 life.", charge: "Striking costs 1 life.", ice: "A step costs 1 life if you stepped the turn before.", acid: "Picking up, lifting, shoving or pulling costs 1 life.", light: "It costs nothing, but you are seen from further off." };
const WASH = { fire: "Any water puts it out.", water: "Fire dries it off.", charge: "Nothing undoes charge.", ice: "Nothing undoes ice.", acid: "Light undoes it.", light: "Acid undoes it." };
let last = null;
function figure(d) { const g = cv.getContext("2d"); g.clearRect(0, 0, 14, 20);
  FIG.forEach((row, y) => [...row].forEach((k, x) => { const p = d.parts.find(p => p.k === WHO[k]); if (!p) return; const [a, b] = span[k], up = (b - y + .5) / (b - a + 1) * p.whole;      // it empties from the top, as the candle does
    g.fillStyle = up > p.most ? ((x + y) & 1 ? hue(p.ill?.[0]) : "#241820") : up <= p.has ? p.has * 3 <= p.whole ? "#e0704a" : "#f0e0b0" : "#4a3038"; g.fillRect(x, y, 1, 1); }));
  $("ail").replaceChildren(...d.on.map(([e, n, says, , now]) => { const b = make("b", now ? "now" : "", `${cap1(e)} ${n}${now ? "  \u22121" : ""}`); b.style.setProperty("--c", css(EL[e])); b.dataset.name = `${cap1(e)} on you`; b.dataset.tip = `${says} It stays ${some(n, "more turn")}. ${WASH[e]}`; return b; }), ...d.parts.filter(p => p.ill).map(p => { const e = make("b", "", `${p.ill[1]}${p.ill[5] > 1 ? `, ${p.ill[6]}` : ""}`); e.style.setProperty("--c", hue(p.ill[0])); e.dataset.name = cap1(p.k); e.dataset.tip = words(p); return e; }));
  cv.setAttribute("aria-label", d.parts.map(p => `${p.k} ${p.has} of ${p.most}`).join(", ")); cv.setAttribute("role", "img");
  if (slots.body) slots.body.hidden = !d.parts.some(p => p.ill?.[0] === "stutter") && !(d.page?.held && d.page.others.length) && !Object.keys(d.ills).some(k => MORE.ills[k]?.hand); }
cv.addEventListener("pointermove", e => { const r = cv.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 14 | 0, y = (e.clientY - r.top) / r.height * 20 | 0, k = [0, 1, -1].map(i => FIG[y]?.[x + i]).find(k => WHO[k]), p = k && mine()?.parts.find(p => p.k === WHO[k]);
  if (p) { box.dataset.name = cap1(p.k); box.dataset.tip = words(p); uiTip = [box.dataset.name, box.dataset.tip, null]; } });
box.dataset.name = "Your body"; box.dataset.tip = "Your life is in four parts. What you do in a turn says which of them a blow finds.";

// ---- Q: the blink, and which power sleeps
PICT.body = ["....##......", "....##......", "............", "..######....", ".#.####.#...", ".#.####.#...", "...####.....", "...#..#.....", "...#..#..##.", "..##..##.##.", "............", ".#.#.#.#.#.#"];
const blink = () => { const { ways, page } = mine(); point(`Blink two squares, over whatever is between.${page?.held && page.others.length ? " Q for your loose page." : ""}`, d => send("use", ["body", ["blink", d]]), Object.fromEntries(ways.map(([d, at, hurt, ok]) => [d, { at, say: hurt ? `into ${hurt} damage` : ok ? "clear" : "no way out from there", bad: !ok }]))); };
const pick = () => { const { page } = mine(); point(`${page.name} sleeps. Let another sleep in its place?`, d => send("use", ["body", ["pick", page.others[d - 1][0]]]), Object.fromEntries(page.others.slice(0, 8).map(([, name], i) => [String(i + 1), { say: name }]))); aiming.brew = []; };
// all that Q can do now, one after the other when it is pressed again. An injury that reaches further has `hand` in MORE.ills, and sends `ways`
const uses = () => { const d = mine(); return [d.ways.length && blink, ...Object.entries(d.ills).map(([k, o]) => o.ways?.length && (() => MORE.reach(MORE.ills[k].hand, d.parts.find(p => p.ill?.[0] === k).ill[1], o.ways, arg => send("use", ["body", [k, ...arg]])))), d.page?.held && d.page.others.length && pick].filter(f => f); };
let nth = 0, asked = -1;
HANDS.splice(HANDS.length - 1, 0, { id: "body", key: "Q", name: "Body", tip: "What an injury lets you do: blink two squares when your legs stutter, spit ink where you want wet ground, vanish for a turn when you flicker, or choose which of your powers sleeps while its page is loose.", no: "There is nothing for it to do from here.",
  on: () => mine() && uses().length, hot: () => Object.values(mine()?.ills || {}).some(o => o.ways?.some(w => w[3])),
  go() { const d = mine(), all = uses(); run = null; nth = asked === st.turn ? nth + 1 : 0; asked = st.turn; if (all.length) return all[nth % all.length]();
    refuse("body", d.blink ? `You can blink again in ${some(d.blink, "turn")}.` : Object.entries(d.ills).map(([k, o]) => MORE.ills[k]?.no?.(o)).find(t => t) || "Your body does nothing out of the ordinary."); } });

// ---- on the floor, and on you
const LEAF = ["..ppppppppk.", "..pcccccccpk", ".pciiiiiccpk", ".pccccccccpk", ".pciiiicccpk", "pccccccccpk.", "pciiiiiccpk.", "pcccccccpk..", "pciiicccpk..", "pcccccccpk..", ".pppppppk..."], INKS = Object.fromEntries(Object.entries({ p: "#fff6d8", c: "#ecdcae", i: "#6f4a63", k: "#1a1016" }).map(([k, v]) => [k, rgb(v)]));
MORE.sprites.push(make => make("bdleaf", 12, 11, g => LEAF.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INKS[c], c === "k" ? 0 : .14)))));
let shed = 0; const spark = { smoulder: (x, y) => bit({ x: x + (shed++ % 2 ? 9 : -9), y: y + 1, h: 12, vh: 22, g: -8, life: .8, c: [1.5, .6, .2], k: 1.6 }), loose: (x, y) => bit({ x, y: y + 1, h: 16, vx: 14, vh: 16, g: 40, life: 1, c: [1, .94, .76], k: 1.1 }), stutter: (x, y) => bit({ x: x + (shed++ % 3 - 1) * 7, y: y + 3, h: 2, vx: (shed % 2 ? 26 : -26), vh: 10, g: 60, life: .3, c: [1.5, 1.4, .5], k: 2 }), hushed: (x, y) => hoop(x, y - 4, 13, 7, .7, [.45, .5, .68], { n: 16 }) };
let due = 0;
// what has just gone off lies there in scraps of its own colour, a few to a square and always on the floor: fewer when it is nearly gone
const SCRAPS = [[-10, -7, 5, 2], [6, -10, 3, 3], [-3, 1, 4, 2], [9, 3, 4, 2], [-9, 9, 3, 3], [2, 10, 5, 2], [0, -5, 2, 2], [12, -3, 2, 2]];
const scraps = d => { for (const [cx, cy, has, n] of d.fresh) { const [x, y] = px2([cx, cy]), q = cx * 7 + cy * 13 & 3, k = n > 1 ? 1 : .6;
  SCRAPS.slice(0, n > 1 ? 6 : 3).forEach(([a, b, w, h], i) => { const X = x + a * (q & 1 ? -1 : 1), Y = y + b * (q & 2 ? -1 : 1) + 6, c = EL[has[i % has.length]]; spr({ w: w + 2, h: h + 2 }, X, Y + 1, { m: 8, z: 0, seed: -1, c: [.05, .04, .08], k: .7 }); spr({ w, h }, X, Y + 1.2, { m: 8, z: 1, seed: -1, c, k }); });
  has.forEach((e, i) => spr("sign" + e, x + (i - (has.length - 1) / 2) * 10, y + 9, { m: 6, z: 0, c: EL[e], k: k * .8 })); } };
MORE.toys.body = (d, light) => { if (d !== last) { last = d; figure(d); }
  scraps(d);
  for (const [k, o] of Object.entries(d.ills)) MORE.ills[k]?.draw?.(o, light);
  const page = d.page; if (page?.at) { const w = page.who && find(page.id), [x, y] = w ? at(w) : px2(page.at); spr("bdleaf", x, y + (w ? 2 : 8), { m: 6, z: w ? 40 : 0 }); if (!w) { brackets(x, y, page.on > 1 ? [1.2, 1, .6] : [.5, .46, .4], .8); light(x, y, 12, page.on > 1 ? 110 : 40, [1, .92, .7], page.on > 1 ? .5 : .2); if (page.on > 1) tagline("x2", x, y + 6, 26, [1.2, 1.05, .7]); } }
  if (!st.alive || calm || time < due) return; due = time + .45; const ill = d.parts.filter(p => p.ill).map(p => p.ill[0]); if (d.on.length) { const [x, y] = image(...at(me)), e = d.on[shed % d.on.length][0]; for (const s of [-1, 1]) bit({ x: x + s * (5 + (shed & 3) * 2), y: y + 2, h: 20, vh: -6, g: 20, life: .7, c: EL[e], k: 1.5 }); shed += !ill.length; } const airs = ill[shed++ % ill.length]; if (ill.length) (spark[airs] || MORE.ills[airs]?.air)?.(...image(...at(me))); };
MORE.acts.body = f => { const [x, y] = at(me);
  if (f.what === "ill") { later(.5, () => announce(`${f.name}${f.bad > 1 ? `, ${["", "", "serious", "grave"][f.bad]}` : ""}`, f.say)); hoop(x, y, 8, 46, .6, rgb(hue(mine()?.parts.find(p => p.k === f.part)?.ill?.[0])), { n: 50 }); return; }
  if (f.what === "price") { run = null; alarm = true; const c = EL[f.e] || [1.4, .5, .35]; hoop(x, y + 4, 5, 26, .35, c, { n: 30 }); for (let i = 0; i < 8; i++) bit({ x, y: y + 2, h: 12, vx: (i - 3.5) * 14, vh: 24, g: 70, life: .5, c, k: 1.6 }); return; }
  if (f.what === "on") { const c = EL[f.e]; hoop(x, y + 4, 24, 7, .35, c, { n: 30 }); return; }
  if (f.what === "blink") { const [a, b] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - a, LX), dy = nigh(Y - b, LY); for (let i = 0; i < 12; i++) bit({ x: a + dx * i / 12, y: b + dy * i / 12, h: 14, vh: 10, g: 20, life: .3 + i * .03, c: [1.5, 1.4, .6], k: 1.8 }); hoop(X, Y + 4, 30, 6, .3, [1.4, 1.3, .5], { n: 34 }); return; }
  if (f.say) say(f.say); if (f.what === "well") hoop(x, y, 40, 8, .6, [1, .95, .7], { n: 44 }); };

// ---- said
MORE.tips.push((cx, cy) => { const t = !(peek || st.marks).some(m => m[0] === cx && m[1] === cy) && mine()?.fresh.find(t => t[0] === cx && t[1] === cy); if (!t) return null; const wash = { fire: "water", water: "fire", acid: "light", light: "acid" }, on = mine().on.map(o => o[0]);
  return [`${t[2].join(" and ")}, just gone off`, `It hurts nobody now. End a turn here and ${t[2].map(e => on.includes(wash[e]) ? `the ${e} undoes the ${wash[e]} on you` : `${e} is on you: ${{ fire: "standing still", water: "throwing, laying or making something", charge: "striking", ice: "a step straight after a step", acid: "picking up, lifting, shoving or pulling", light: "you are seen from further off" }[e]}${e === "light" ? "" : " costs 1 life"}`).join(". And ")}. It lies ${some(t[3], "more turn")}.`]; });
MORE.tips.push((cx, cy) => { const p = mine()?.page; if (!p?.at || p.at[0] !== cx || p.at[1] !== cy) return null; return p.who ? null : [`the page of ${p.name}`, `Within ${p.near} squares of it that power counts double, and further off it sleeps. A creature that is nearer to it than to you goes for it, and has it if its attack lands there. Step onto it to have it back.`]; });
MORE.of.push(w => mine()?.page?.who && w.id === mine().page.id ? ` It has your page of ${mine().page.name}: fell it, and the page falls.` : "");
LESSONS.push(...Object.keys(ASKS).map(e => ["on" + e, s => s.toys.body?.on.some(o => o[0] === e), `${cap1(e)} is on you`, `You ended a turn where ${e} had just gone off. ${ASKS[e]} ${WASH[e]} The arts and the machines are always free, and it is over once nobody is after you${e === "light" ? " for a while" : ""}.`]), ["rest", s => s.can.some(c => c[3].startsWith("Rest in the light")), "Rest runs out", "A lit room has only so much rest in it, and it does not come back. The next room you light has its own."],
  ["flesh", s => s.toys.body?.parts.some(p => p.has < p.most), "Where a blow finds you", "Your life is in your head, arms, torso and legs. A step puts your legs at risk, your hands your arms, an art your head, and standing still your torso. What comes to nothing is injured."],
  ["ill", s => s.toys.body?.parts.some(p => p.ill), "You are injured", "That part holds less life until it is well, and coming to nothing again makes it worse. Every injury takes something and lets you do something new. Point at its name to read how it ends."]);
MORE.help.push(() => ["", "What is on you", "Ground where something has just gone off leaves its elements on you. Fire: standing still costs 1 life. Water: throwing, laying or making something. Charge: striking. Ice: a second step in a row. Acid: lifting or shoving. Light costs nothing, but you are seen from further off. It is gone when nobody is after you."], () => ["", "Your body", "Four parts: a blow finds your legs when you step, your arms when you use your hands, your head when you use an art, and your torso when you stand still. A part that comes to nothing is injured: light, then serious, then grave."], () => ["q", "What an injury lets you do", "Blink two squares when your legs stutter, or choose which power sleeps while its page is loose."]);
}
