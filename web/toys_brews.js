"use strict";
// A few strong things to make out of matter. The rule is in web/toys/brews.py
// The double is your own shape cut out of one plain sheet, so it can be nobody else's. A stitch is thread through the floor, from end to end.
// The other three are over in a moment: what you see of them afterwards is the marks they changed.
{
const CREAM = [1.05, .98, .80], THREAD = [1.25, .34, .52], BRASS = [1.1, .78, .34], INK = Object.fromEntries(Object.entries({ c: "#f8edcc", d: "#d9c594", s: "#a98a5c", b: "#e0b050", g: "#a8742c", r: "#c0478a", q: "#892f72", k: "#180f26" }).map(([k, v]) => [k, rgb(v)]));
// cut and folded, lit from the upper left, dark on the side away from it
const DRAWN = {
  cup: [".....kk........", "....kcdk.......", "...kccddk......", "..kcccdddkkkk..", ".kccccddddsssk.", ".kcccccdddssk..", "..kccccddsssk..", "..kccccddssk...", "...kcccddssk...", "...kccccdsk....", "....kkkkkkk...."],
  weight: ["......kkk......", ".....kbbgk.....", ".....kbggk.....", "......kgk......", "....kkbgkkk....", "...kbbbbbggk...", "..kbbbbbbbggk..", ".kbbbbbbbbgggk.", ".kbbbbbbbggggk.", ".kkkkkkkkkkkkk."],
  string: [".kk.........kk.", "krrk.......krqk", ".krrkkkkkkkrqk.", "..krrrrrrrrqk..", "...kkkrrqkkk...", ".....krrqk.....", "....krrrqqk....", "...krrk.krqk...", "...krqk.krqk...", "....kk...kk...."],
  stitch: ["............kk.", "...........kcdk", "..........kcdk.", ".........kcdk..", "........kcdk...", "..kkk..kcdk....", ".krrqkkcdk.....", ".krkkrqdk......", ".krqkkrqk......", "..krrrqk.......", "...kkkk........"],
};
MORE.sprites.push(make => { for (const [name, rows] of Object.entries(DRAWN)) make("bw" + name, rows[0].length, rows.length, g => rows.forEach((row, y) => [...row].forEach((c, x) => g.p(x, y, INK[c], c === "k" ? 0 : .12)))); });

// ---- in the bar: which thing, and then which tile. What each would do there is said before you choose
PICT.make = ["##........##", ".##......##.", "..##....##..", "...##..##...", "....####....", ".....##.....", "....####....", ".####..####.", "##..#..#..##", "#...#..#...#", "##.##..##.##", ".###....###."];
const mine = () => st.toys.brews, priced = ([, name, price]) => `${name}, ${price} matter`, eight = (dx, dy) => [[-1, 0], [-1, -1], [0, -1], [1, -1], [1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0]][Math.round(Math.atan2(dy, dx) / Math.PI * 4) + 4];
const from = ([, x, y]) => [nigh(x - st.me.x, LX / T / 2), nigh(y - st.me.y, LY / T / 2)], use1 = ([kind, x, y]) => send("use", ["brews", [kind, x, y]]);
function where(made) { const all = mine().ways.filter(w => w[0] === made[0]), ways = {};
  for (const w of all) { const [dx, dy] = from(w), d = dx || dy ? toDir(...eight(dx, dy)) : "Space"; ways[d] ??= { at: [w[1], w[2]], say: d === "Space" ? "Here: " + w[3] : w[3], hot: w[4], way: w }; }      // the best that way: they come best first
  point(`${priced(made)}. Where? Or click a tile.`, d => use1(ways[d].way), ways); aiming.brew = all; }
// a hand that gets to squares further off asks in the same way. `list`: [what to send, [x, y], words, hot, marks], best first. A second thing on the same square has a number
MORE.reach = (title, name, list, go) => { const ways = {}, all = list.map(([arg, at, ...rest]) => Object.assign([name, ...at, ...rest], { go: () => go(arg) }));
  all.forEach((w, i) => { const twice = all.slice(0, i).filter(o => o[1] === w[1] && o[2] === w[2]).length, d = twice ? [1, 2, 3, 4, 5, 6, 7, 8].map(String).find(n => !ways[n]) : from(w).some(v => v) ? toDir(...eight(...from(w))) : "Space"; if (d) ways[d] ??= { at: [w[1], w[2]], say: w[3], hot: w[4], marks: w[5], way: w }; });
  point(`${title} Or click a square.`, d => ways[d].way.go(), ways); aiming.brew = all; };
const from2to = () => { const p = mine().makes.map(m => m[2]).filter(n => n); return `${Math.min(...p)} to ${Math.max(...p)}`; };
function what() { run = null; const { makes, ways } = mine(), able = makes.filter(m => ways.some(w => w[0] === m[0]));
  if (!able.length) return refuse("make", st.matter < Math.min(...makes.map(m => m[2] || 99)) ? `Making takes ${from2to()} matter. You have ${st.matter}.` : "Nothing you can make would help from here. It takes marks on the floor, or a creature that is after you or would hear a crack.");
  const keyed = Object.fromEntries(able.map(m => [String(makes.indexOf(m) + 1), m]));
  point("Make what?", k => where(keyed[k]), Object.fromEntries(Object.entries(keyed).map(([k, m]) => [k, { say: `${priced(m)}: ${m[3].split(". ")[0]}`, hot: ways.some(w => w[0] === m[0] && w[4]) }]))); aiming.brew = []; }
HANDS.splice(4, 0, { id: "make", key: "W", name: "Make", get no() { return `It takes ${from2to()} matter, and marks on the floor or a creature that is after you.`; }, go: what, on: () => mine()?.ways.length, hot: () => mine()?.ways.some(w => w[4]),
  get tip() { return "Make something out of matter and set it down on a tile you choose, up to four away. " + (mine()?.makes || []).map(m => m[4] ? `${m[1]}: comes when ${some(m[4], "more room")} ${m[4] === 1 ? "is" : "are"} lit.` : `${priced(m)}.`).join(" "); } });
// a number picks the thing, Space the tile you stand on, and a click the very tile
addEventListener("keydown", e => { if (!aiming?.brew || e.metaKey || e.ctrlKey || e.altKey) return; const k = e.key === " " ? "Space" : e.key; if (!/^[1-8]$|^Space$/.test(k)) return; e.preventDefault(); e.stopImmediatePropagation(); if (!e.repeat) aim(k); }, true);
addEventListener("pointerdown", e => { if (!aiming?.brew?.length || e.target.id !== "c") return; mouse.x = e.clientX; mouse.y = e.clientY; const [x, y] = cellAt(...toWorld()), w = aiming.brew.find(w => w[1] === x && w[2] === y); if (!w) return; e.stopImmediatePropagation(); unaim(); if (w.go) w.go(); else use1(w); }, true);
LESSONS.push(["make", s => s.can.some(c => c[1] === "use" && c[2]?.[0] === "brews") || s.plain && s.toys.brews?.ways.length, "You can make something", "Press W. A paper double draws an attack to where you put it, and a cup turns one mark into a crystal. Each says what it would do before you make it."]);

// ---- on the floor
const drops = [], dots = (X, Y, n, z) => { for (let i = 0; i < n; i++) spr({ w: 5, h: 5 }, X + (i - (n - 1) / 2) * 8, Y, { m: 3, z, c: [1.2, 1.1, .8], k: 1.8 }); };
function thread1(a, b, n) { const [x, y] = px2(a), [X0, Y0] = px2(b), X = x + nigh(X0 - x, LX), Y = y + nigh(Y0 - y, LY), l = Math.max(1, Math.hypot(X - x, Y - y)), many = Math.max(2, l / 11 | 0), wide = Math.abs(X - x) > Math.abs(Y - y);
  for (let i = 0; i <= many; i++) spr(wide ? { w: 7, h: 3 } : { w: 3, h: 7 }, lerp(x, X, i / many), lerp(y, Y, i / many) + 6, { m: 3, z: 1, c: THREAD, k: 1.5 });
  for (const [u, v] of [[x, y], [X, Y]]) for (const [i, j] of [[-12, -7], [12, -7], [-12, 15], [12, 15]]) for (const k of [-3, 0, 3]) { spr({ w: 3, h: 3 }, u + i + k, v + j + k, { m: 3, z: 1, c: THREAD, k: 1.6 }); if (k) spr({ w: 3, h: 3 }, u + i + k, v + j - k, { m: 3, z: 1, c: THREAD, k: 1.6 }); }
  dots((x + X) / 2, (y + Y) / 2 + 2, n, 8); }
MORE.toys.brews = ({ double, stitch }, light) => {
  if (stitch) thread1(...stitch);
  if (double) { const [cx, cy, left] = double, [x, y] = px2([cx, cy]);
    spr({ w: 18, h: 6 }, x, y + 4, { m: 4 }); spr("you0", x + 2, y + 2, { flip: -1, c: [.34, .28, .24], k: 0 }); spr("you0", x, y + 1, { flip: -1, flash: .72, c: CREAM });      // its own dark side, then the sheet
    spr({ w: 13, h: 3 }, x, y + 4, { m: 3, z: 1, c: CREAM, k: .9 }); dots(x, y + 2, left, 44); light(x, y, 14, 60, [1, .92, .74], .35); }
  if (aiming?.brew) for (const [, x, y, , hot] of aiming.brew) brackets(...px2([x, y]), hot ? [1, .75, .3] : [.42, .38, .34], .8);
  for (let i = drops.length; i--;) { const d = drops[i], u = (time - d.t) / .7; if (u >= 1) { drops.splice(i, 1); continue; } spr("bw" + d.what, d.x, d.y + 6, { m: 6, z: calm ? 8 : 6 + 34 * Math.max(0, 1 - u * 4) }); } };

MORE.acts.made = f => { const [x, y] = px2(f.at); drops.push({ what: f.what, x, y, t: time });
  if (["lure", "mask", "dust"].includes(f.what)) { drops.pop(); MORE.spent(f.what, x, y); return; }
  if (f.what === "double") { drops.pop(); hoop(x, y + 4, 30, 6, .35, CREAM, { n: 40 }); return; }
  if (f.what === "stitch") { const [a, b] = px2(f.me); for (const [u, v] of [[x, y], [a, b]]) hoop(u, v + 4, 6, 22, .3, THREAD, { n: 30 }); return; }
  if (f.what === "cup") { for (let i = 0; i < 3; i++) hoop(x, y + 4, 34 - i * 6, 4, .3 + i * .08, CREAM, { n: 34 }); return; }
  for (const t of f.of) { const [X, Y] = px2(t); if (f.what === "weight") { hoop(X, Y + 4, 14, 22, .4, BRASS, { n: 22 }); continue; }
    const d = .22, dx = nigh(x - X, LX), dy = nigh(y - Y, LY); for (let i = 0; i < 8; i++) later(i * .02, () => bit({ x: X, y: Y + 4, h: 4, vx: dx / d, vy: dy / d, g: 0, life: d, c: THREAD, k: 1.8 })); } };
MORE.acts.torn = f => { const [x, y] = px2(f.at); for (let i = 0; i < 12; i++) { const a = i * 2.4; bit({ x, y, h: 14, vx: Math.cos(a) * 40, vy: Math.sin(a) * 28, vh: 40 + i % 4 * 12, g: 110, life: .7 + i % 3 * .2, c: CREAM, k: 1.3 }); } };
MORE.acts.recipe = f => later(5.2, () => announce(f.name, `W: ${f.line}`));

// ---- said
MORE.tips.push((cx, cy) => { const b = mine(); if (!b) return null;
  const w = aiming?.brew?.find(w => w[1] === cx && w[2] === cy); if (w) return [b.makes.find(m => m[0] === w[0])?.[1] || w[0], w[3][0].toUpperCase() + w[3].slice(1) + "."];
  if (b.double && b.double[0] === cx && b.double[1] === cy) return ["your paper double", `Whoever is after you goes for it. It stands ${some(b.double[2], "more turn")}, or until something goes off on it.`];
  return b.stitch && b.stitch.slice(0, 2).some(([x, y]) => x === cx && y === cy) ? ["sewn together", `What goes off at one end goes off at both, once. ${some(b.stitch[2], "turn")} left.`] : null; });
MORE.help.push(...[0, 1, 2, 3, 4, 5, 6, 7].map(i => () => { const m = mine().makes[i]; return ["w", priced(m), m[3] + (m[4] ? ` Comes when ${some(m[4], "more room")} ${m[4] === 1 ? "is" : "are"} lit.` : "")]; }));
}
