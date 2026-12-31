"use strict";
// What can become of your arms. The rules are in web/ills/arms.py
{
const INKS = Object.fromEntries(Object.entries({ p: "#fff6d8", c: "#ecdcae", s: "#c4a878", m: "#8f3f6e", n: "#5e2850", r: "#e2557f", k: "#1a1016" }).map(([k, v]) => [k, rgb(v)])), PAPER = [1, .93, .76], RIME = [.72, 1.1, 1.3], body = () => st.toys.body;
// a sleeve cut from one sheet, bent at the elbow: the torn seam with its thread hanging out at one end, a cuff and a mitten at the other
const SLEEVE = ["...kkkkkk.............", "r.kppppppkk...........", ".rkpccccccpkk.........", "r.kpccccccccpkk.......", ".rkpcccccccccpkk.kkk..", "r.kpsccccccccccnkmmmk.", ".rkkssccccccccsnmmmmmk", "...kkksssccccssnmmmmmk", "......kkkkssssnkmmmnkk", "..........kkkkk.kknkmk", "..................kkk."];
MORE.sprites.push(make => make("ilsleeve", 22, 11, g => SLEEVE.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p(x, y, INKS[c], c === "k" ? 0 : .14)))));

// ---- on its way: thrown, it turns over in the air
let flight = null;
MORE.acts.arm = f => { const [x, y] = px2(f.at), [a, b] = px2(f.to), X = x + nigh(a - x, LX), Y = y + nigh(b - y, LY); if (f.what === "on") return void hoop(X, Y + 4, 26, 6, .35, PAPER, { n: 30 });
  flight = { x, y, X, Y, t: time, life: f.what === "falls" ? .3 : .2 }; if (f.what === "strikes") later(.2, () => hoop(X, Y, 4, 24, .25, PAPER, { n: 30 }));
  if (f.what === "tosses") later(.2, () => { for (let i = 0; i < 6; i++) bit({ x: X, y: Y, h: 10, vx: (x - X) * 3 + (i - 3) * 6, vy: (y - Y) * 3, vh: 40, g: 160, life: .35, c: PAPER, k: 1.4 }); }); };
MORE.ills.unstitched = { hue: "#e2557f", hand: "Send your arm where?", gone: (o, x) => o.off && x > 9, air: (x, y) => bit({ x: x + 8, y: y + 1, h: 16, vx: 4, vh: 3, g: 50, life: .8, c: INKS.r, k: 1.4 }),
  no: o => o.off ? "Your arm is not on you. Step on it to have it back." : "Nothing two or three squares off for your arm to strike or bring.",
  now: o => !o.off ? " It is on you." : ` It lies ${o.at ? some(Math.max(Math.abs(nigh(o.at[0] - st.me.x, LX / T / 2)), Math.abs(nigh(o.at[1] - st.me.y, LY / T / 2))), "square") + " from you" : o.land ? `in ${o.land}` : "out of sight"}.`,
  draw(o, light) { const f = flight, u = f && (time - f.t) / f.life; if (f && u < 1) return void spr("ilsleeve", lerp(f.x, f.X, u), lerp(f.y, f.Y, u) + 8, { m: 6, z: 14 + Math.sin(u * 3.14) * 12, flip: u * 4 & 1 ? -1 : 1 }); flight = null;
    if (!o.at) return;      // in front of whatever furniture stands there
    const [x, y] = px2(o.at), on = who.some(w => w.x === o.at[0] * 2 && w.y === o.at[1] * 2); spr("ilsleeve", x + (on ? 13 : 0), y + 26, { m: 6, z: 12 }); brackets(x, y, [.62, .3, .42], .8); light(x, y, 12, 50, [1, .8, .8], .25); } };

// what you hold is frozen to your fingers, and its sign shows under whoever a blow of yours would lay it
MORE.ills.frostbound = { hue: "#7cc4ea", air: (x, y) => bit({ x: x - 8, y: y + 2, h: 12, vh: -4, g: 14, life: .8, c: RIME, k: 1.3 }), now: o => o.holds ? ` You hold ${o.holds}.` : " You hold nothing.",
  draw(o) { if (!st.alive || !o.holds) return; const c = EL[o.holds]; for (const t of o.under) { const [x, y] = px2(t); for (const s of [-1, 1]) spr("sign" + o.holds, x + s * 12, y + 27, { m: 6, z: 11, c, k: .7 + (calm ? 0 : Math.sin(time * 5) * .25) }); } } };

MORE.ills.restless = { hue: "#f2c14e", hand: "Reach for what?", no: () => "Nothing exactly two squares off to take, work or pull.", now: o => ` ${o.made} of ${o.of} made.`,
  air: (x, y) => { for (const s of [-1, 1]) bit({ x: x + s * 9, y: y + 2, h: 12, vx: s * 26, vh: 12, g: 60, life: .25, c: [1.4, 1.1, .45], k: 1.6 }); } };

MORE.tips.push((cx, cy) => { const c = body()?.ills?.unstitched?.at; return c && c[0] === cx && c[1] === cy && !aiming ? ["your arm", "Step onto it to have it back. Until then your blows do half."] : null; });
MORE.help.push(() => ["", "Three injuries of the arms", "Unstitched: one arm comes off, and until you step on it your blows do half; on you, send it with Q to strike or fetch two or three squares off. Frostbound: throwing the crystal you hold costs 1 life, but your blows lay its element and it is not used up. Restless Hands: making anything takes 1 matter more, and Q takes, works and pulls what is two squares off."]);
}
