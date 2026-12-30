"use strict";
// What an angered house does about you. The rule is in web/toys/hunters.py
{
// One sheet to a thing, and few of them: the soles you walk on, cut out and laid where it will walk; a board folded in as many strips as it still
// takes blows; the two pegs it has driven in; the ribbon of a house. Pale core on the edge that faces the light, a hard shadow on the other side.
const INK = Object.fromEntries(Object.entries({ p: "#f6ebc8", P: "#d5c194", q: "#a98f68", o: "#de7543", O: "#a94432", d: "#5e2321", k: "#1a1016", b: "#c79a4b", B: "#ffe0a0" }).map(([k, v]) => [k, rgb(v)]));
const CUT = {
  sole0: ["..pp......", ".poop.....", ".pooOp....", ".pooO.....", "..oO..pp..", ".poO.poop.", "..O..pooO.", ".....pooO.", "......oO..", ".....poO..", "......O..."],
  peg: ["ppp", "poO", "poO", "poO", "poO", ".oO", ".O."],
  ribbon: ["pppppppppppp", "pooooooooooO", "pooooooooooO", ".OOOOOOOOOO.", "..poO..poO..", "..poO..poO..", "..po....oO..", "..p......O.."],
};
CUT.sole1 = CUT.sole0.map(r => [...r].reverse().join(""));
const strip = ["pppppk", "pPPPPk", "pPPPqk", "pPPPqk", "pPbbqk", "pPbbqk", "pPPPqk", "pPPPqk", "pPPPqk", "pPPPqk", "pPPPqk", "pPPPqk", ".PPPq.", "..Pq.."], dim = { p: "P", P: "q", b: "b", q: "d", k: "k", ".": "." };
for (let n = 1; n < 5; n++) CUT["board" + n] = strip.map(r => Array.from({ length: n }, (_, i) => i % 2 ? [...r].map(c => dim[c]).join("") : r).join(""));
MORE.sprites.push(make => { for (const [name, rows] of Object.entries(CUT)) make("hn" + name, rows[0].length, rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INK[c], .14)))); });

const RED = [1.2, .5, .26], PALE = [1, .92, .74], GOLD = [1, .82, .4], some1 = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
let was = null, box = null;
// the small plain line under the goal: whose country this is, how many rooms of theirs you have taken out of how many they stand for, and who is on the way
function board(d) {
  box = box || make("div", "way houses"); box.style.cssText = "flex-direction:column;gap:0;margin-top:0;font-size:18px;line-height:22px";
  const line = (...kids) => { const e = make("div", "", ...kids); e.style.cssText = "display:flex;align-items:center;gap:4px"; return e; }, h = d.hunter;
  const worst = d.houses.filter(o => !h && (o.owes || o.here && (o.hurts || o.stands))).sort((a, b) => b.here - a.here || b.owes - a.owes || b.hurts / b.need - a.hurts / a.need).slice(0, 1);
  const rows = worst.map(o => line(...Array.from({ length: o.need }, (_, i) => pip(i < o.hurts)), make("span", "long", o.name + (o.owes ? ": owes you one strike" : o.stands ? " stands with you" : o.hurts ? `: ${o.hurts} of ${o.need} before they send somebody` : ""))));
  if (h) { const to = h.here ? h.at : h.door, far = `It follows you through ${h.doors ? some1(h.doors, "more door") : "no more doors"}`;
    rows.push(line(...(h.open && to.length ? [needle(Math.atan2(nigh(to[1] - st.me.y, LY / T / 2), nigh(to[0] - st.me.x, LX / T / 2)))] : []), make("span", "brief", h.here ? `A hunter, ${h.steps}` : h.open ? `A hunter in ${some1(h.left, "turn")}` : ""), make("span", "long", h.here ? `Their ${h.kind} hunter: ${some1(h.steps, "step")} behind you. ${far}` : h.open ? `Their ${h.kind} hunter comes in by that door in ${some1(h.left, "turn")}. ${far}` : "Their hunter does not come in here")));
    if (!st.actors.some(a => a.id === h.id && !a.asleep)) rows.push(line(make("span", "long", h.says))); }      // before it is on you, so that you can choose the ground
  box.replaceChildren(...rows); box.classList.toggle("hunted", !!h?.here || !!h?.open); news("house", box.textContent);
}
// what the card of a creature leaves out: which house it is of, and what it has learned
function cards(d) {
  const put = (id, words) => { const c = document.querySelector(`#foes [data-id="${id}"]`); if (c && !c.querySelector(".house")) { const p = make("p", "trade house", words); c.insertBefore(p, c.querySelector(".how")); } };
  for (const [id, name, odds, stands, goes, helps] of d.strangers) { const own = d.hunter?.here && id === d.hunter.id ? d.hunter.says : name && `Of ${name}${stands ? ", which stands with you" : odds ? ", at odds with this house" : ""}`;
    put(id, [own, helps && `If it hurts you here, ${helps} goes for it`].filter(Boolean).join(". "));
    const c = goes && document.querySelector(`#foes [data-id="${id}"] p`); if (c && c.textContent === "Coming for you") c.textContent = `Going for ${goes}, not for you`; }
  if (d.hunter?.here) put(d.hunter.id, d.hunter.says);
  for (const [id, name] of d.sends) { const c = document.querySelector(`#foes [data-id="${id}"]`); if (c && !c.querySelector(".aid")) c.insertBefore(make("p", "trade aid", `If it brings you to half your life, ${name} sends somebody`), c.querySelector(".how")); }
  for (const id of d.hated) { const a = st.actors.find(a => a.id === id), c = document.querySelector(`#foes [data-id="${id}"] .call`); if (a && c) c.textContent = `Calls ${a.calls} in ${some1(a.calling, "turn")}. They are at odds: whoever comes goes for it`; }
}
const lit = (cx, cy) => (vis[idx(tileX(2 * cx), tileY(2 * cy))] || 0) > .25;

MORE.toys.hunters = (d, light) => {
  if (d !== was) { was = d; board(d); }
  if (box && !box.isConnected) $("goal").append(box);
  cards(d);
  const h = d.hunter, beat = calm ? 1 : .8 + .2 * Math.sin(time * 5);
  // whom it would stop for: a stitched line between two that are at odds
  for (const [a, b, c, e] of d.feuds) { if (!lit(a, b) && !lit(c, e)) continue; const [x, y] = px2([a, b]), [X, Y] = px2([c, e]), dx = nigh(X - x, LX), dy = nigh(Y - y, LY), n = Math.max(3, Math.hypot(dx, dy) / 9 | 0); for (let i = 1; i < n; i++) spr({ w: 5, h: 3 }, x + dx * i / n, y + dy * i / n + 6, { m: 3, z: 2, c: RED, k: 1.5 * (calm ? 1 : .5 + .5 * Math.max(0, Math.sin(time * 6 - i))) }); }
  for (const w of who) w.stands = false;
  // the ribbon of its house, gold when that house stands with you. Whoever would step in for you right here holds it up
  for (const [id, name, odds, stands] of d.strangers) { if (!name) continue; const w = find(id); if (!w || w === me || !lit(w.x / 2 | 0, w.y / 2 | 0) && w.id !== h?.id) continue; const [x, y] = at(w); const up = d.ready.includes(id); w.stands = stands; spr("hnribbon", x, y + 19, { m: 6, z: up ? 58 + (calm ? 0 : 3 * Math.sin(time * 5)) : 0, c: stands ? [1.35, 1.75, .8] : odds ? [1, 1, 1] : [.6, 1.05, .8] }); }
  if (d.aid && !d.aid[4]) MORE.arrives(d.aid[0], d.aid[1], d.aid[2], GOLD);
  if (!h) return;
  if (!h.here) { if (!h.open || !h.door.length) return; const [x, y] = px2(h.door), k = calm ? .5 : time * .8 % 1; spr("hnribbon", x, y + 14, { m: 6, z: 34 }); tagline(String(h.left), x, y, 48, RED.map(v => v * beat)); light(x, y + 4, 14, 80, RED, .4 + .3 * beat); if (!calm) hoop(x, y + 4, 30 * k + 4, 30 * k + 6, .05, RED, { n: 10 }); return; }
  // your own footsteps, from it to you: it will stand on each in turn. The next three stand out
  let from = h.at; h.way.forEach((c, i) => { const dx = nigh((c[0] - from[0]) * 2 * T, LX), dy = nigh((c[1] - from[1]) * 2 * T, LY); from = c; if (i === h.way.length - 1 && c[0] === st.me.x && c[1] === st.me.y) return; const [x, y] = px2(c), near = i < 3, k = near ? 1.25 : .62, far = !calm && (time * 4 | 0) % 12 === i % 12 ? .35 : 0;
    for (const s of dx ? [-1, 1] : [0]) spr("hnsole" + (dx < 0 ? 1 : 0), x + (dx ? s * 7 : 0), y + 7 + (dx ? s * 2 : 0), { m: 5, flip: dy < 0 ? -1 : 1, c: [k + far, k + far, k + far] }); });
  const w = find(h.id); if (!w || w === me) return; w.asleep = false; const [x, y] = at(w);          // on your trail it has not seen you, but it is up
  spr("hnribbon", x, y + 13, { m: 5 }); light(x, y + 4, 16, 70, RED, .35);
  if (h.learned.includes("shove")) for (const s of [-1, 1]) spr("hnpeg", x + s * 13, y + 9, { m: 5, h: 9, w: 5 });
  if (h.learned.includes("burst")) { const busy = w.open > 0 || w.wind; for (const [i, j] of [[0, 1], [1, 0], [0, -1], [-1, 0]]) spr("hnpeg", x + i * 24, y + 5 + j * 22, { m: 5, w: 9, h: 5, c: busy ? [.4, .4, .4] : [1.15, 1.05, .9] }); }      // the ground it keeps clear, dull while it cannot
  if (h.learned.includes("blow") && h.board > 0) { const [i, j] = h.side.length ? h.side : [0, -1], edge = i && !j, n = edge ? Math.min(2, h.board) : h.board; spr("hnboard" + n, x + i * 19, y + 12, { m: 6, c: [1.35, 1.3, 1.15], flip: i < 0 ? -1 : 1, z: (j > 0 ? 20 : j < 0 ? 44 : 9) + (calm ? 0 : Math.abs(Math.sin(time * 2.2))) }); }       // over your hat when you stand below it, over its own head when you stand above
};

const tiny = (x, y, n, c, v = 60) => { for (let i = 0; i < n; i++) { const a = i * 2.4; bit({ x, y, h: 14, vx: Math.cos(a) * v, vy: Math.sin(a) * v * .7, vh: 30 + i % 4 * 14, g: 110, life: .7 + i % 3 * .2, c, k: 1.4 }); } };
MORE.acts.hunt = f => { say({ sent: `${f.house} sends a hunter after you. It comes in by the door you came by, and walks where you walked.`, here: `The hunter of ${f.house} is here. It is in your footsteps.`, lost: `The hunter has lost you. ${f.house} will know how you fight.`, felled: `The hunter of ${f.house} is down. They will think twice.`, "called off": `${f.house} calls its hunter off.`, "talked round": "The hunter has let it go." }[f.how]);
  if (f.how === "here") { alarm = true; run = null; const [x, y] = px2(f.at); hoop(x, y + 4, 40, 5, .5, RED, { n: 44 }); shake = Math.max(shake, 4); } else if (f.how === "sent") run = null; };
MORE.acts.owed = f => { const [x, y] = at(me); cry("owed", x, y, GOLD, 48); hoop(x, y + 4, 40, 8, .5, ELS[f.what], { n: 44 }); };
MORE.acts.called = f => { const [x, y] = px2(f.at), c = ELS[f.what]; stop = .06; shake = Math.max(shake, 8); cry("now", x, y, GOLD, 48); flashes.push({ x, y, c, t: -.12 }); f.tiles.forEach((t, i) => later(i * .012, () => tiny(...px2(t), 5, c, 34))); };
MORE.acts.board = f => { const [x, y] = px2(f.at); shake = Math.max(shake, 3); tiny(x, y, f.left ? 7 : 22, PALE); cry(f.left ? "board" : "in pieces", x, y, PALE, 46); };
MORE.acts.tread = f => { for (const c of f.tiles) { const [x, y] = px2(c); hoop(x, y + 4, 15, 3, .28, PALE, { n: 18 }); } const [x, y] = px2(f.at); cry("trodden out", x, y, PALE, 46); };
MORE.acts.flew = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to), dx = nigh(X - x, LX), dy = nigh(Y - y, LY); shake = Math.max(shake, 4); for (let i = 0; i < 14; i++) later(i * .012, () => bit({ x: x + dx * i / 14, y: y + dy * i / 14 + 5, h: 6 + 12 * Math.sin(i / 14 * Math.PI), g: 0, life: .35, c: PALE, k: 1.5 })); };
MORE.acts.stand = f => { say({ with: `${f.house} stands with you. None of them touches you, until you hurt one.`, over: `${f.house} no longer stands with you.`, sends: `${f.house} sends somebody to stand by you.`, here: `Somebody of ${f.house} is here, and goes for whoever hurt you.`, done: `${f.house} has done what it owed you.`, in: `One of ${f.house} saw that, and goes for whoever hurt you.` }[f.how]);
  if (f.how === "in" || f.how === "here") { const [x, y] = px2(f.at); cry("for you", x, y, GOLD, 50); hoop(x, y + 4, 6, 34, .4, GOLD, { n: 30 }); } };
MORE.acts.quarrel = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to); cry("at odds", x + nigh(X - x, LX) / 2, y + nigh(Y - y, LY) / 2, RED, 50); };

MORE.tips.push((cx, cy) => { const a = st.toys.hunters?.aid; return a && !a[4] && a[0] === cx && a[1] === cy && ["Help comes in here", `Somebody of ${a[3]}, in ${some1(a[2], "turn")}, for as long as whoever hurt you stands. While somebody is on this square they wait.`]; });
MORE.tips.push((cx, cy) => { const h = st.toys.hunters?.hunter; if (!h) return; if (!h.here && h.door[0] === cx && h.door[1] === cy) return ["The hunter comes in here", `In ${some1(h.left, "turn")}. Then it walks where you walked, tile for tile.`]; const n = h.here ? h.way.findIndex(c => c[0] === cx && c[1] === cy) : -1; if (n >= 0) return ["Your own footsteps", `The hunter stands here in ${some1(n + 1, "turn")}, and does not look what is marked there.`]; });
MORE.help.push(() => ["", "The houses", "Every creature is of a house. Take enough rooms of one and it sends a hunter. It walks in your footsteps until it sees you, so where you went is where it goes. It has learned what you use most: go round its board, push off from it if it will not budge, burst things on it while it is busy. Two houses at odds go for each other sooner than for you, but not one you have just struck. Fell three of a house and its rivals on that ground stand with you: a gold ribbon. They leave you be, and go for whoever hurts you in their sight, until you hurt one of them. If a rival of theirs brings you to half your life they send somebody, once: then the favour is spent. Fell the hunter, or do its house a good turn, and it owes you one strike."]);
}
