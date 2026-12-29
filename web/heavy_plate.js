"use strict";
// Plated: how it looks, and its sign by the door. The rule is in web/heavy/plate.py
{
const NAMES = ["fire", "water", "charge", "ice", "acid", "light"], BARE = [.86, .84, .78], PALE = [1, .95, .82];
// One sheet of plate, cut like a breastplate, with a pale edge to the light and two rivets. The same again as its stain alone, white, to be tinted, and once worn out for the door.
const INK = "#0a0d16", CARD = ["#4c5468", "#8d93a0", "#c3c5c4", "#f4efde"], W = 26, H = 24;
const on = (x, y) => { const u = Math.abs(x + .5 - W / 2) / (W / 2), v = y / H; return y > 0 && y < H - 1 && u < (v < .16 ? .62 + v : v < .62 ? .94 : .94 - (v - .62) * 1.5) && !(v < .14 && u < .3); };
const sheet = (g, torn) => { const hole = (x, y) => torn && Math.hypot((x - 14) * .9, y - 12) < 4.4 + ((x * 7 + y * 5) % 3) * .6;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { if (!on(x, y) || hole(x, y)) continue;
    const seam = y === 8 || y === 15, lip = !on(x - 1, y) || !on(x, y - 1) || y === 9 || y === 16; let c = CARD[lip ? 3 : seam ? 0 : x > 17 ? 1 : 2];
    if (torn && !lip) { if (Math.abs(x - y - 2) < 3) c = "#e0683a"; if (Math.abs(x + y - 26) < 3) c = "#5fb6d8"; if (y > 18) c = "#9cc24a"; }
    g.p(x, y, rgb(c)); }
  for (const x of [5, 20]) g.r(x, 5, 2, 2, rgb(INK)); g.outline(rgb(INK)); };
MORE.sprites.push(make => { make("hvplate", W, H, g => sheet(g)); make("hvtorn", W, H, g => sheet(g, true));
  make("hvstain", W, H, g => { for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (on(x, y) && y > 9 + Math.sin(x * .9) * 1.6 + (x % 5 === 0 ? 2 : 0) && y !== 15 && x > 1 && x < W - 2) g.p(x, y, [255, 255, 255], .25); }); });

const plate = (x, y, z, worn, o = {}) => { spr("hvplate", x, y, { m: 6, z, ...o }); if (worn !== null) spr("hvstain", x, y + .5, { m: 6, z: z + .5, c: EL[NAMES[worn]], ...o }); };

MORE.heavy.plate = {
  draw(o, x, y, ...more) {
    const light = more.at(-1), { worn, bare, lies, off } = o.more;
    if (!bare) { const s = off && !calm ? Math.sin(time * 40) * 1.5 : 0; plate(x + s, y + 16, 34, worn, { w: 34, h: 31 }); if (worn !== null) light(x, y - 20, 14, 40, EL[NAMES[worn]], .35); return; }
    if (!lies) return;
    const [X, Y] = px2(lies), far = Math.hypot(X - x, Y - y) || 1, run = calm ? 0 : time * .8 % 1;
    spr({ w: 34, h: 12 }, X + 3, Y + 8, { m: 3, c: [.03, .03, .06], k: .5 }); plate(X, Y + 6, 0, worn, { w: 40, h: 20 });      // it lies flat
    for (let u = 16 + run * 12; u < far - 14; u += 12) spr({ w: 4, h: 3 }, x + (X - x) / far * u, y + 2 + (Y - y) / far * u, { m: 3, c: PALE, k: .9 });      // and that is where it wants to go
    brackets(X, Y, PALE, .8);
  },
  door(o, x, y) { spr({ w: 28, h: 7 }, x + 5, y + 9, { m: 3, c: [.03, .03, .06], k: .5 }); spr("hvtorn", x, y + 8, { m: 6, w: 32, h: 30 }); },
};
MORE.acts.plate = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to); shake = Math.max(shake, 5); cry("plate off", x, y, PALE, 52); hoop(x, y + 4, 4, 40, .4, BARE, { n: 40 }); if (!calm) { burst(x, y, "", 16, BARE, 1.1); later(.18, () => hoop(X, Y + 5, 26, 4, .25, BARE, { n: 24 })); } };
MORE.acts.plated = f => { const [x, y] = px2(f.at); cry("plate on", x, y, BARE, 48); hoop(x, y + 4, 30, 6, .35, BARE, { n: 30 }); };
}
