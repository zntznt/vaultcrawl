// The head-up display: what you can do from here, what each thing would do, and why the rest cannot be done yet.
// It decides nothing. The game says what is possible (`can`, `arts`, `safe`, `goal` in serve.py) and this shows it.
// a browser may refuse to remember anything (storage blocked, or full). The game is then only forgetful, never stuck
const safely = f => { try { return f(); } catch { return null; } };
const getKept = k => safely(() => localStorage.getItem(k)), setKept = (k, v) => safely(() => localStorage.setItem(k, v)), delKept = k => safely(() => localStorage.removeItem(k));
const getHere = k => safely(() => sessionStorage.getItem(k)), setHere = (k, v) => safely(() => sessionStorage.setItem(k, v));
const ARROW = { h: "\u2190", l: "\u2192", k: "\u2191", j: "\u2193", y: "\u2196", u: "\u2197", b: "\u2199", n: "\u2198" };
const make = (tag, cls, ...kids) => { const e = document.createElement(tag); if (cls) e.className = cls; e.append(...kids); return e; };
// a letter is shown as it is printed on the key; one that needs Shift says so
const cap = k => ({ " ": "Space" })[k] || (/^[a-z]$/.test(k) ? k.toUpperCase() : /^[A-Z]$/.test(k) ? "\u21e7" + k : k);
const caps = keys => keys.split(" ").filter(Boolean).map(k => { const e = make("kbd", "", ARROW[k] || cap(k)); e.dataset.k = k; return e; });
const short = name => { const n = name.split(" of ")[0]; return n[0].toUpperCase() + n.slice(1); }, some = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const HABIT = { fire: "Fire sets off the marks beside it.", water: "Water stays behind as a puddle.", charge: "Charge runs through all the wet ground it touches.", ice: "Ice makes a mixed tile wait a turn.", acid: "Acid splashes the four corners.", light: "Light makes the rest go off again a turn later." };
const LINE = { Phase: "Change places with a foe. The marks stay where they are, so it can end up on yours.", Rally: "Every mark near you goes off now.", Ward: "The mark under you vanishes, and the others near you swing round to your far side.", Recall: "Every mark near you slides one step, whichever way you point.", Echo: "The last blast is laid again, right where it was." };

// ---- your hand on the desk: paper to point with, brass over what can be pressed
{ const A = ["#", "##", "#o#", "#oo#", "#ooo#", "#oooo#", "#ooooo#", "#oooooo#", "#ooooooo#", "#oooo#####", "#oo#oo#", "#o# #oo#", "##  #oo#", "#    #oo#", "     #oo#", "      ##"];
  for (const [k, fill] of [["arrow", "#f6ebc8"], ["press", "#ffc24a"]]) { const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = 20; c.height = 32; A.forEach((r, y) => [...r].forEach((d, x) => { if (d !== " ") { g.fillStyle = d === "#" ? "#0a0d16" : fill; g.fillRect(x * 2, y * 2, 2, 2); } })); document.documentElement.style.setProperty("--" + k, `url(${c.toDataURL()}) 1 1, ${k === "arrow" ? "default" : "pointer"}`); } }

// ---- small pictures, a letter to a dot
const PICT = {
  change: ["...######...", "..#......#..", ".#..#..#..#.", ".#........#.", ".#.#....#.#.", ".#..####..#.", "..#......#..", "...######...", "....#..#....", "...#....#...", "..#......#..", "............"],
  strike: ["..........##", ".........###", "........###.", ".......###..", "......###...", ".#...###....", ".##.###.....", "..####......", "...##.......", "..####......", ".##..##.....", "##.........."],
  shove: ["............", "##......#...", "##......##..", "##......###.", "##.########.", "##.#########", "##.#########", "##.########.", "##......###.", "##......##..", "##......#...", "............"],
  throw: ["........##..", ".......####.", ".......####.", "........##..", "......#.....", "....#.......", "..#.........", "#....##.....", "...####.....", "..#####.....", ".######.....", "######......"],
  build: ["..#######...", ".#########..", ".####.####..", "....##......", "....##......", "....##......", "....##......", "....##......", "....##......", "############", "############", ".##......##."],
  wait: [".##########.", "..#......#..", "..#......#..", "..##.##.##..", "...######...", "....####....", "....#..#....", "...#.##.#...", "..#..##..#..", "..#.####.#..", "..########..", ".##########."],
  seek: ["............", ".....##.....", "....####....", ".....##.....", "...######...", "..########..", "..##....##..", "..##.##.##..", "..##.##.##..", "..##....##..", "..########..", "...######..."],
  help: ["...######...", "..########..", ".###....###.", ".##......##.", "........###.", "......####..", ".....###....", ".....##.....", ".....##.....", "............", ".....##.....", ".....##....."],
};
function pict(name, color) { const c = document.createElement("canvas"), rows = PICT[name]; if (!rows) { const s = icon("rune" + name.toLowerCase()), x = s.getContext("2d"); x.globalCompositeOperation = "source-in"; x.fillStyle = color; x.fillRect(0, 0, s.width, s.height); return s; }
  c.width = c.height = 12; const x = c.getContext("2d"); x.fillStyle = color; rows.forEach((r, j) => [...r].forEach((d, i) => d === "#" && x.fillRect(i, j, 1, 1))); return c; }
const twice = c => { c.style.width = c.width * UI + "px"; c.style.height = c.height * UI + "px"; return c; }, css = c => `rgb(${c.map(v => Math.min(255, v * 255 | 0))})`;

// ---- the bar: everything your hands can do, always in the same place
const beside = () => st.actors.filter(a => a.foe && Math.max(Math.abs(nigh(a.x - st.me.x, LX / T / 2)), Math.abs(nigh(a.y - st.me.y, LY / T / 2))) === 1);
const dueHere = () => st.marks.find(m => m[0] === st.me.x && m[1] === st.me.y && m[2] === 1 && m[3]);
const art = name => st.arts.find(a => a.name === name), offered = verb => st.can.find(c => c[1] === verb);
const standing = () => st.actors.reduce((n, a) => { const m = a.foe && st.marks.find(m => m[0] === a.x && m[1] === a.y && m[2] === 1); return n + (m ? Math.min(a.hp, m[3]) : 0); }, 0);
const best = a => Object.entries(a.ways).sort(([, p], [, q]) => (q.way - p.way) || (p.me > 0) - (q.me > 0) || q.hurt - p.hurt)[0];
// what using an art now would be worth: damage beyond what is coming anyway, or a way off a tile that is about to go
function worth(a) { const [way, w] = best(a) || []; if (!w || lacks(a)) return null; const more = w.hurt > standing() && !w.me && w.way; return { way, w, saves: (!!dueHere() || st.knot.length > 0) && !w.me && w.way, more }; }
function lacks(a) { if (!a.known && !a.charges) return `It comes to you when ${some(a.need, "room")} ${a.need === 1 ? "is" : "are"} lit. You have lit ${st.score}.`; if (!a.charges && !st.sparks) return "It costs a spark and you have none. Step off a tile just before it goes off to earn one, or catch a foe in a blast of two elements.";
  return Object.keys(a.ways).length ? "" : a.name === "Phase" ? "No foe is close enough." : a.name === "Echo" ? "There has been no blast to repeat." : "No marks are close enough."; }
const HANDS = [
  { id: "strike", key: "\u2190\u2191\u2193\u2192", name: "Strike", tip: "Walk into a creature to strike it. Best when it is open: it has spent its attack and cannot answer.", on: () => beside().length, hot: () => beside().some(a => a.open > 0 || a.asleep), no: "Nothing beside you to strike.", go() { const c = offered("move"); if (c) send("move", c[2]); } },
  { id: "shove", key: "P", name: "Shove", tip: "Push what is beside you, and what stops it decides the rest. A wall costs a creature its turn, another creature is hurt with it, a machine goes off over it. A body or a crystal slides and bursts on whoever it hits. Shift and an arrow does it at once.", on: () => st.shoves.length, hot: () => st.shoves.some(w => w[3]), no: "Nothing beside you to shove.", go: () => which("shove", "Shove what?", st.shoves, "Nothing beside you to shove.") },
  { id: "throw", key: "Z", name: "Throw", tip: "Throw 1 matter at anything in sight, up to six tiles. It hurts a creature a little, and it sets off a body, a crystal or a machine from where you stand.", on: () => st.throws.length, hot: () => st.throws.some(w => w[3]), no: "Nothing in sight to throw at, or no matter.", go: () => which("toss", "Throw scrap at what?", st.throws, st.matter ? "Nothing in sight to throw at." : "You have no matter to throw.") },
  { id: "build", key: "R", name: "Build", tip: "Raise this country's machine beside you for 4 matter. Walk into it to work it: the side you push from is the way it goes.", on: () => st.builds.length, hot: () => false, no: "It takes 4 matter and a clear tile beside you, somewhere that has a machine of its own.", go: () => which("build", "Build it which way?", st.builds, st.matter < 4 ? `It takes 4 matter. You have ${st.matter}.` : "Nothing can stand here.") },
  { id: "wait", key: "Space", name: "Wait", tip: "Let a turn pass. The marks count down and foes act.", on: () => true, hot: () => false, go: () => send("wait") }];
const SIDE = [
  { id: "seek", key: "O", name: "Seek", tip: "Walk to the next dark room by yourself. You stop when something wakes.", on: () => offered("explore"), hot: () => offered("explore"), no: "Not while something is awake near you.", go: () => { run = { do: "explore" }; } },
  { id: "help", key: "?", name: "Help", tip: "Everything you can do, and how marked ground works.", on: () => true, hot: () => false, go: () => help() }];
const CHANGE = { id: "change", key: "E", name: "Change", tip: "", go: () => send("effect") };    // it comes to the desk with the first thing you find to be
const slots = {}; let hover = null, peek = null, peekAt = null, uiTip = null;
function slot(s, color) { const e = make("button", "slot", make("kbd", "", s.key), make("i", "", twice(pict(s.id, color))), make("span", "", s.name), make("b", "")); e.tabIndex = -1; e.dataset.id = s.id; e.style.setProperty("--c", color); { const t = color.match(/\d+/g).map(v => v / 255); for (const k of ["up", "off", "lit", "down"]) e.style.setProperty("--k" + k, keycap(k, t)); } e.onpointerdown = ev => ev.preventDefault(); e.onclick = () => { if (!busy && !ask) s.go(); }; slots[s.id] = e; return e; }
function paint(e, on, hot, badge, tip) { e.className = `slot${on ? " on" : ""}${hot ? " hot" : ""}`; e.lastChild.textContent = badge || ""; e.dataset.tip = tip; e.dataset.name = e.children[2].textContent; e.setAttribute("aria-disabled", !on); }
function bar() { const box = $("bar"); if (!box.firstChild) { const gold = "rgb(255,212,136)", group = (cls, ...k) => box.append(make("div", "group " + cls, ...k)); group("", ...HANDS.map(s => slot(s, gold)));
    group("arts", make("div", "sparks"), ...ORDER.map((n, i) => { const e = slot({ id: n, key: i + 1, name: n, go: () => use(n) }, css(hueOf(n.toLowerCase()))); e.onpointerenter = () => { hover = n; preview(); }; e.onpointerleave = () => { hover = null; preview(); }; return e; })); group("", slot(CHANGE, gold), ...SIDE.map(s => slot(s, gold))); }
  { const e = slots.change; e.hidden = !st.ways.length; paint(e, true, false, "", `${st.worn ? WAYS[st.worn][1] : "You are only yourself."} Press E to be the next thing you have found. Not while something is awake near you.`); e.children[2].textContent = st.worn ? st.worn[0].toUpperCase() + st.worn.slice(1) : "Change"; }
  for (const s of [...HANDS, ...SIDE]) { const on = s.on(), out = st.knot.includes({ throw: "toss" }[s.id] || s.id); paint(slots[s.id], on, out || s.hot(), out ? "safe" : "", on ? s.tip : `${s.tip} ${s.no}`); }
  const sp = box.querySelector(".sparks"); sp.replaceChildren(matches(Math.min(6, st.sparks), Math.min(6, st.most)), make("span", "", some(st.sparks, "spark"))); sp.dataset.name = `Sparks: ${st.sparks} of ${st.most}`; sp.dataset.tip = "A match for each. Every ability burns one. Step off a tile just before it goes off to earn one, or catch a foe in a blast of two elements.";
  for (const a of st.arts) { const no = lacks(a), w = worth(a), known = a.known || a.charges, e = slots[a.name], uses = a.charges ? ` You also carry a sigil that pays for it ${a.charges === 1 ? "once" : a.charges + " times"}.` : "";
    paint(e, !no, w && (w.saves || w.more), !known ? "" : w?.saves ? "safe" : w?.more ? w.w.hurt : "", `${LINE[a.name]} ${no || (w?.saves ? "It would get you clear of what is about to go off." : w?.more ? `Used now it does ${w.w.hurt} to what is standing there.` : "Point at it and the ground shows where the marks would go.")}${known ? uses : ""}`);
    e.classList.toggle("locked", !known); if (known) e.children[2].textContent = a.name; else e.children[2].replaceChildren(pip(false), String(a.need)); e.dataset.name = a.name; if (known) e.removeAttribute("aria-label"); else e.setAttribute("aria-label", `${ORDER.indexOf(a.name) + 1} ${a.name}, comes at ${some(a.need, "room")} lit`); } }
// hovering an ability redraws the ground as it would be
function preview() { const a = hover && !aim && art(hover), w = a && !lacks(a) ? best(a)?.[1] : null; peek = w ? w.marks : null; peekAt = w && hover === "Phase" ? w.at : null; }

// ---- using them
function refuse(id, why) { $("hint").textContent = why; const e = slots[id]; if (e) { e.classList.remove("no"); void e.offsetWidth; e.classList.add("no"); } }
function use(name) { const a = art(name); if (!a) return; run = null; const why = lacks(a), ways = Object.keys(a.ways); if (why) return refuse(name, why);
  if (!AIMED[name] || ways.length === 1) return void send("art", [name, ways[0] || null]);
  point(name === "Phase" ? "Change places with whom?" : "Slide the marks which way?", d => send("art", [name, d]), Object.fromEntries(ways.map(d => { const w = a.ways[d], foe = name === "Phase" && st.actors.find(f => f.x === w.at[0] && f.y === w.at[1]);
    return [d, { say: [foe ? short(foe.name) : "", w.me ? `hits you for ${w.me}` : !w.way ? "no way out" : w.hurt ? `does ${w.hurt}` : dueHere() ? "clear" : ""].filter(Boolean).join(", "), hot: w.hurt > standing() && !w.me && w.way, bad: w.me || !w.way, marks: w.marks, at: foe ? w.at : null }]; }))); }
// shove, throw and build ask the same thing: which way, out of the ways that would do something. Each comes with its own words
function which(verb, title, list, none) { run = null; if (!list.length) return refuse(verb === "toss" ? "throw" : verb, none); if (list.length === 1 && verb !== "build") return void send(verb, list[0][0]);
  point(title, d => send(verb, d), Object.fromEntries(list.map(([d, say, n, hot, at]) => [d, { at, say: say.replace(/^(Shove|Throw scrap at) /, "").replace(", nobody near it", "").replace(/^Build an? (\w+), .*?(: |$)/, (_, k, s) => k + s), hot }]))); }
// ask for a direction. `ways` says what each would do; without it any will do
let aiming = null;
function point(title, go, ways) { aiming = { title, ways: ways || Object.fromEntries("hjklyubn".split("").map(d => [d, { say: "" }])) }; hover = null; peek = null;
  aim = d => { const w = aiming.ways[d]; if (!w) { $("hint").textContent = "Nothing that way."; return; } unaim(); go(d); }; $("hint").textContent = ""; offers(); }
function unaim() { aim = aiming = null; peek = peekAt = null; offers(); }

// ---- right now: the handful of things worth doing from this very tile
function chip(keys, text, cls, go) { const b = make("button", "chip " + cls, ...caps(keys), text); b.tabIndex = -1; b.onpointerdown = e => e.preventDefault(); b.onclick = () => { if (!busy && !ask) go(); }; return b; }
function offers() { const box = $("can"); box.replaceChildren(); if (!st.alive || st.won) return;
  if (aiming) { box.append(make("p", "", aiming.title + " ", make("small", "", "Arrow, click, or Esc"))); for (const [d, w] of Object.entries(aiming.ways).sort(([, p], [, q]) => !!q.hot - !!p.hot || !!p.bad - !!q.bad)) { const c = chip(d, w.say, w.hot ? "hot" : w.bad ? "bad" : "", () => aim(d)); c.onpointerenter = () => { peek = w.marks || null; peekAt = w.at || null; }; c.onpointerleave = () => { peek = peekAt = null; }; box.append(c); } return; }
  // no walk gets you out: say so as soon as it is laid, and what kind of thing would. Which one, and which way, is the puzzle
  const due = dueHere(), knot = st.knot.length; if (knot) box.append(make("p", "warn knot", `You cannot walk out of this. ${st.knot.some(k => k !== "step") ? st.knot.includes("move") ? "The machine beside you can get you out, or what is marked safe." : "What is marked safe below can get you out." : "Take a step first: there is something to use from there."}`));
  else if (due) { const outs = st.safe.map(([x, y]) => toDir(x - st.me.x, y - st.me.y)); box.append(make("p", "warn", `This tile goes off next, for ${Math.min(due[3], st.me.max / 3 | 0)}. `, outs.length ? "Step clear:" : "No clear step from here."), ...outs.map(d => chip(d, "", "safe", () => send("move", d)))); }
  for (const [keys, verb, arg, text, hot] of due ? st.can.filter(c => c[1] === "shove" && c[4]) : st.can) { const c = chip(keys, text, hot ? "hot" : verb === "explore" ? "far" : "", () => verb === "explore" ? run = { do: "explore" } : verb === "goto" ? run = { do: "goto", arg } : send(verb, arg)), w = verb === "move" && st.push[arg]; if (w) { c.onpointerenter = () => { peek = w.marks; }; c.onpointerleave = () => { peek = null; }; } box.append(c); }
  for (const a of st.arts) { const w = worth(a); if (w && (knot ? w.more : w.saves || w.more)) box.append(chip(String(ORDER.indexOf(a.name) + 1), `${a.name}: ${w.saves && !knot ? "gets you clear" : `does ${w.w.hurt}`}${w.saves && w.more && !knot ? `, and does ${w.w.hurt}` : ""}`, "art", () => use(a.name))); } }

// ---- who is up, and what they are about to do
const TIMES = ["once", "double", "triple", "triple"];      // CHAIN in relight.py
const bondOf = a => a.bound && st.actors.find(b => b.id === a.bound);
function foes() { const near = st.actors.filter(a => a.foe && !a.asleep).map(a => [Math.max(Math.abs(nigh(a.x - st.me.x, LX / T / 2)), Math.abs(nigh(a.y - st.me.y, LY / T / 2))), a]).filter(([d]) => d < 12).sort((p, q) => q[1].boss - p[1].boss || (q[1].wind || q[1].open > 0) - (p[1].wind || p[1].open > 0) || p[0] - q[0]).slice(0, 3);
  plans.length = 0; $("foes").replaceChildren(...near.map(([d, a]) => { const life = make("div", "hp", make("s", "")); life.firstChild.style.width = a.hp / a.max * 100 + "%";
    const state = a.open > 0 ? ["open", d < 2 ? "Open. Strike it now" : "Open. Get to it and strike"] : a.wind ? ["wind", a.due ? `Next blast ${a.due === 1 ? "this turn" : `in ${a.due} turns`}` : "Attacking"] : ["", "Coming for you"];
    const how = a.score.map(([s, e]) => { const f = make("figure", "", plan(s, e), make("figcaption", "", e)); f.lastChild.style.color = css(DIPS[e].map(v => v / 420)); f.dataset.name = `${short(e)} ${SHAPED[s]}`; f.dataset.tip = HABIT[e]; return f; });
    const card = make("div", "foe " + state[0], photo(a.id), make("div", "who", make("strong", "", short(a.name)), make("small", "", `${a.hp} of ${a.max} life`), life), make("p", "", state[1]), ...(a.calling ? [make("p", "call", `Calls ${a.calls} in ${some(a.calling, "turn")}. Beat both and the last one gives ${TIMES[a.chain + 1]}`)] : bondOf(a) ? [make("p", "call", `Tied to ${bondOf(a).name.split(" of ")[0]}, which adds ${a.lent}. Last to fall: ${TIMES[Math.max(a.chain, bondOf(a).chain) + 1]}`)] : a.chain ? [make("p", "call", `Its power now counts ${TIMES[a.chain]}`)] : []), ...(how.length ? [make("div", "how", ...how)] : [])); card.dataset.id = a.id; return card; })); }

// ---- what all this is for
function aimline() { const g = st.goal, tag = make("div", "tag", ...Array.from({ length: g.need }, (_, i) => pip(i < g.have)), make("span", "", g.text));
  $("goal").replaceChildren(tag, ...(g.at && g.far ? [make("div", "way", needle(Math.atan2(nigh(g.at[1] - st.me.y, LY / T / 2), nigh(g.at[0] - st.me.x, LX / T / 2))), make("span", "", `${some(g.far, "step")} to ${g.what}`))] : [])); }

// ---- lessons: each once, the first time it matters
const TAUGHT = "vaultcrawl:taught", taught = safely(() => new Set(JSON.parse(getKept(TAUGHT) || "[]"))) || new Set(); let lesson = null, lessonT = 0;
const LESSONS = [
  ["knot", s => s.knot.length, "No way to walk out", "It has closed the ground further than you can walk. There is always an answer, in your hands or in the room. Shove aside whoever blocks you, or burst a crystal that undoes it: water puts out fire, and light and acid undo each other."],
  ["mark", s => s.marks.length && dueHere(), "Get off the marked ground", "Striped tiles are about to go off. The big number is the damage, the dots are the turns left. Step to a tile with green corners. Leaving just in time earns a spark."],
  ["open", s => s.actors.some(a => a.foe && a.open > 0), "It is open", "It has spent its attack. Until it recovers it cannot hurt you: walk into it to strike, and strike again."],
  ["call", s => s.actors.some(a => a.calling), "It is calling for help", "About to fall, a creature calls the holder of a note its own note links to. Fell it before the count over its head runs out and nobody comes. Or let it come: the caller gets all its life back and you face both, but the last to fall gives its power double."],
  ["bound", s => s.actors.some(bondOf), "Two at once, tied together", "Each lends its element to the other's marks, so every blast hits more than twice as hard, them as well as you. Fell either one and the tie snaps: the other loses its attack and stands open, and its power counts double. If it calls again, triple."],
  ["art", s => s.arts.some(a => { const w = worth(a); return w && (w.saves || w.more); }), "An ability would help here", "A glowing key at the bottom means it would do something useful right now. Hover it to see the marks move. Press its number to use it, for one spark."],
  ["body", s => s.shoves.concat(s.throws).some(w => w[3] && /^\w+ (scrap at )?the (body|crystal)/.test(w[1])), "The room is loaded", "Crystals hold an element, and so does a body for a few turns. Shove one with P or hit it with scrap from afar, and it bursts. A blast beside it does the same, and creatures throw them too."],
  ["shove", s => s.shoves.some(w => w[3]), "Shove it into something", "What stops a shove decides what it does: a mark, a wall, another creature, a machine. The words at the bottom say what this one would do. Press P."],
  ["build", s => s.can.some(c => c[1] === "build"), "You can build that here", "Scrap is for more than sigils. Press R to raise a machine beside you for 4 matter, then walk into it to work it."],
  ["rig", s => Object.keys(s.push).length, "This is a machine", "Walk into it to work it. Which side you push from decides which way it goes, and it goes off this turn. A blast beside one sets it off as well."],
  ["mix", s => s.marks.some(m => m[3] && mixOf(m[4]).length > 1), "Two elements on one tile", "Marks on the same tile add up, then multiply by how many elements are there. Point at any marked tile to see the sum."],
  ["kept", s => s.boons.length, "You keep something from every room", "Each lit room gives you a power, and its things stand on your desk. Point at one to read it. Powers work by themselves and stack."],
  ["awake", s => s.actors.some(a => a.foe && !a.asleep), "Something has woken", "Its card says what it is about to do. It will mark the ground first, so you always get to see the blow coming."],
  ["hall", s => s.realm.startsWith("land:hall"), "Pick a door", "Each one leads to a different part of your notes. Walk into it with the arrows, or click it. A plain white door always leads back here."],
  ["start", s => !s.score && s.left, "Win back the dark rooms", "Every dark room is one of your notes, and a creature holds it. In a town they are inside the houses. Strike the creature down and the room lights. Press O to walk to the nearest one."]];
function teach() { if (lesson && (time > lessonT || (lesson === "mark" && !dueHere()) || (lesson === "start" && st.actors.some(a => a.foe && !a.asleep)))) lesson = null; if (!st.alive || ask) return; const next = LESSONS.find(([id, when]) => !taught.has(id) && when(st)); if (next && (!lesson || (lesson !== next[0] && ["mark", "open", "knot"].includes(next[0])))) { lesson = next[0]; lessonT = time + 18; taught.add(lesson); setKept(TAUGHT, JSON.stringify([...taught])); const e = $("lesson"), b = make("button", "", "Got it"); b.onclick = () => { lesson = null; e.classList.remove("on"); reach(); }; const held = e.contains(document.activeElement); e.replaceChildren(make("strong", "", next[2]), make("p", "", next[3]), b); if (held) b.focus(); } $("lesson").classList.toggle("on", !!lesson); reach(); }
// Tab goes to the lesson's button while you can see it, and never when you cannot
function reach() { const b = $("lesson").querySelector("button"); if (b) { if (b.disabled = !!ask || getComputedStyle($("lesson")).pointerEvents === "none") b.blur(); } }

// what is new and matters, for whoever listens to the page instead of looking at it: a danger every turn, a foe only when it changes
const SAID = { k: "up", j: "down", h: "left", l: "right", y: "up and left", u: "up and right", b: "down and left", n: "down and right" }; let told = {}, toldAt = null, toldLife = null;
// every loss, but not each breath you get back: only a lot of it at once, or the last of it
const lifeNews = (was, hp, max, saved) => was === null ? "" : saved ? `That blow would have killed you. You get back up, ${hp} of ${max} life.` : hp === was ? "" : hp < was ? `You lose ${was - hp} life, ${hp} of ${max} left.` : hp === max ? `You have all your life back, ${max}.` : hp - was >= max / 4 ? `You get ${hp - was} life back, ${hp} of ${max}.` : "";
function tell() { const now = st.alive ? [lifeNews(toldLife, st.me.hp, st.me.max, toldAt !== st.turn && st.fx.some(f => f.t === "boon" && f.what === "rack"))].filter(Boolean) : [], due = $("can").querySelector(".warn"); if (due && toldAt !== st.turn) now.push(due.textContent + st.safe.map(([x, y]) => " " + SAID[toDir(x - st.me.x, y - st.me.y)]).join(",") + (st.safe.length ? "." : "")); const fresh = toldAt !== st.turn; toldAt = st.turn; toldLife = st.alive ? st.me.hp : null;
  if (fresh) for (const f of st.fx) if (f.t === "die" && told[f.b]) now.push(`${told[f.b][2]} falls.`);
  if (fresh) for (const f of st.fx) { const a = st.actors.find(a => a.id === f.b), n = a && short(a.name); if (n && f.t === "call" && a.calling) now.push(`${n} calls ${f.what}. Fell it within ${some(a.calling, "turn")}.`); if (n && f.t === "answer") now.push(`${n} answers the call, from ${f.what}. The caller has all its life back.`); if (n && f.t === "snap") now.push(`The tie snaps. ${n} is open, and its power counts ${TIMES[a.chain]}.`); }
  for (const id in told) if (!st.actors.some(a => a.id == id && a.foe && !a.asleep)) delete told[id];
  for (const f of $("foes").children) { const [name, life, does] = ["strong", "small", "p"].map(t => f.querySelector(t).textContent), was = told[f.dataset.id] || []; if (was[0] !== life) now.push(`${name}, ${life}: ${does}.`); else if (was[1] !== does) now.push(`${name}: ${does}.`); told[f.dataset.id] = [life, does, name]; }
  if (now.length) $("say").textContent = now.join(" "); else if (!due && fresh) $("say").textContent = ""; }
function hud() { if (aiming) unaim(); bar(); preview(); offers(); foes(); aimline(); teach(); tell(); }

// ---- on the ground itself: where you can step, what you can hit, who is open
const brackets = (X, Y, c, k = 1) => spr("corners", X, Y + 17, { m: 6, z: 1, c: c.map(v => v * k), k: 1 });
const tagline = (t, x, y, z, c) => [...t].forEach((d, i) => d !== " " && glyph(d.charCodeAt(0), x + (i - (t.length - 1) / 2) * 6, y, { m: 6, z, c, k: 1.3 }));
// a link, strung out as the words of the note it leads to
function thread([x, y], [X, Y], words, c) { const l = Math.hypot(X - x, Y - y), n = l / 7 | 0, w = words + "   ", sag = u => 9 * Math.sin(u * Math.PI); for (let i = 0; i < l / 2; i++) { const u = i * 2 / l, hot = calm ? 1 : .7 + .6 * Math.max(0, Math.sin(time * 6 - i * .22)); spr({ w: 3, h: 3 }, lerp(x, X, u), lerp(y, Y, u), { m: 3, z: 12 - sag(u), c: c.map(v => v * hot), k: 1.5 }); } for (let i = 1; i < n; i++) { const u = i / n, ch = w[(i + (calm ? 0 : time * 5 | 0)) % w.length]; if (ch !== " ") glyph(ch.charCodeAt(0), lerp(x, X, u), lerp(y, Y, u), { m: 6, z: 20 - sag(u) + (calm ? 0 : Math.sin(time * 5 + i * .7)), c: [1.4, .95, 1.25], k: 1.4 }); } }
function overlay() { if (!st.alive) return; const beat = calm ? 1 : .85 + .25 * Math.sin(time * 7);
  for (const w of who) { if (!w.foe || vis[idx(w.x, w.y)] < .3) continue; const [x, y] = at(w), o = w.bound > w.id && find(w.bound);
    if (w.calling) { tagline(`CALLS ${w.calling}`, x, y, w.size + 28, [1.4, .5, 1.1].map(v => v * beat)); }
    if (o) { const [X, Y] = at(o); thread([x, y], [x + nigh(X - x, LX), y + nigh(Y - y, LY)], `${w.title}   ${o.title}`, [1.1, .42, .9]); } }
  for (const c of st.safe) brackets(...px2(c), [.08, .72, .22], beat); if (aiming) for (const w of Object.values(aiming.ways)) if (w.at) brackets(...px2(w.at), w.hot ? [1, .75, .3] : [.55, .5, .45], beat); if (peekAt) brackets(...px2(peekAt), [.5, .25, .95], beat);
  for (const w of who) { if (!w.foe || w.asleep || vis[idx(w.x, w.y)] < .3) continue; const [x, y] = at(w), near = Math.max(Math.abs(nigh(w.x - me.x, LX / T)), Math.abs(nigh(w.y - me.y, LY / T))) <= 2;
    if (w.open > 0) { tagline("OPEN", x, y, w.size + 16 + (calm ? 0 : 2 * Math.sin(time * 6)), [.5, 1.35, .6]); brackets(x, y, [.08, .72, .22], near ? beat : .5); } else if (near) brackets(x, y, [.75, .48, .12], .8); } }

// ---- pointing at things: the bar and the ground explain themselves
addEventListener("pointerover", e => { const t = e.target.closest?.("[data-tip]"); uiTip = t ? [t.dataset.name, t.dataset.tip, t.closest("#deck")] : e.target.closest?.("button,.foe,#lesson,#menu") ? ["", ""] : null; });
function sum(m) { const [, , turns, n, mask, , steam] = m, names = ELEMENTS.filter((_, i) => mask >> i & 1), k = names.length + (names.length > 2 ? st.kinds : 0), when = turns === 1 ? "this turn" : `in ${turns} turns`;
  if (!n) return [steam ? `Steam ${when}` : "It comes to nothing", steam ? "Fire and water undo each other. No damage, and the cloud hides you." : "What is here undoes itself."];
  return [`${n} damage, ${when}`, `${n / k} power${names.length > 1 ? ` \u00d7 ${k} for ${names.length} elements` : ""}. ${names.map(e => HABIT[e]).join(" ")}${n > st.me.max / 3 ? ` You would lose ${st.me.max / 3 | 0} at most.` : ""}`]; }
const ELEMENTS = ["fire", "water", "charge", "ice", "acid", "light"];

// ---- the page behind the question mark
function help() { panel({ title: "What you can do", lines: [], options: [], do: "close" }); menu.classList.add("wide"); const end = menu.lastChild, row = (keys, name, text) => make("div", "row", make("span", "keys", ...caps(keys)), make("div", "", make("strong", "", name), " ", text)), put = (...e) => end.before(...e);
  put(make("div", "cols", make("section", "", make("h3", "", "Always"), row("h k j l", "Walk", "with arrows, by clicking, or with hjkl and yubn for corners."), row("h k j l", "Strike", "by walking into a creature."), row("h k j l", "Work", "a machine by walking into it. The side you push from is the way it goes."), row("p", "Shove", "what is beside you. A wall, a mark, another creature or a machine decides what happens to it. A body bursts on whoever it slides into. Shift and an arrow does it at once."), row("z", "Throw", "1 matter, at anything in sight up to six tiles. It sets off a body, a crystal or a machine from afar."), row("r", "Build", "this country's machine beside you, for 4 matter."), row("Space", "Wait", "a turn. In a lit room it also mends you."), row("o", "Seek", "the next dark room by yourself."), row("v", "See", "the whole map."), make("h3", "", "Less often"), make("div", "more", ...[["t", "talk", "Talk to someone beside you"], ["a", "act", "Use what is under you"], ["c", "cast", "Cast a sigil"], ["f", "forge", "Forge a sigil from matter"], ["e", "effect", "Wear an effect"], ["Q", "quests", "Quests"], ["C", "companions", "Companions"], ["D", "discoveries", "Notes met"], ["m", "log", "What has happened"]].map(([k, v, t]) => chip(k, t, "", () => {})), chip("Z", "Let the game play itself", "", () => {}))),
    make("section", "near", make("h3", "", "For one spark"), ...st.arts.map((a, i) => row(String(i + 1), a.name, LINE[a.name] + (a.known ? "" : ` Comes at ${some(a.need, "room")} lit.`))), make("p", "quiet", "Leave a tile just before it goes off to earn one, or catch a foe in a blast of two elements."), make("h3", "", "Marked ground"), make("p", "", "A striped tile is about to go off on whoever stands there, them or you. The big number is the damage: all the power on the tile, times how many elements are in it. Dots or a small number are the turns left. No blast takes more than a third of your life, and there is always a way through."),
    make("div", "els", ...ELEMENTS.map(e => { const s = make("i", "", twice(icon("sign" + e))); s.style.background = css(DIPS[e].map(v => v / 255)); return make("p", "", s, HABIT[e]); }), make("p", "", "Fire and water make steam. Light and acid cancel.")))),
    make("button", "again", "Show me the lessons again"));
  const more = [...menu.querySelectorAll(".chip,.again")]; more.forEach(b => { b.onclick = () => { const key = b.querySelector("kbd")?.dataset.k; choose(-1); if (!key) { taught.clear(); delKept(TAUGHT); teach(); } else if (key === "Z") run = { do: "dream" }; else send(VERB[key]); }; }); menu.scrollTop = 0; }
