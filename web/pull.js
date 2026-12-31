"use strict";
// Taking something along when you step away from it. The rule is `hauled` in web/relight.py
{
// A paper strap with its ends sewn on: from what would come, through your square, to where you would stand. It lies there by itself
// when a pull would do harm, and for every pull while Shift is down. One that was pulled stands on four paper claws until it lets go.
const PAPER = [1.0, .92, .74], HOT = [1.25, .55, .25]; let down = false;
addEventListener("keydown", e => { if (e.key === "Shift") down = true; }); addEventListener("keyup", e => { if (e.key === "Shift") down = false; }); addEventListener("blur", () => { down = false; });
MORE.each.push(() => {
  if (!st.alive) return; const [x, y] = at(me);
  for (const [d, words, , hot] of st.shoves) { if (!words.startsWith("Pull") || !(hot || down)) continue; const [i, j] = DIR[d], c = hot ? HOT : PAPER, k = down ? 1.5 : .8;
    for (let n = -7; n <= 7; n++) { const u = calm ? 0 : (time * 2.4) % 1; const s = (n + u) / 7; spr({ w: Math.abs(n) === 7 ? 7 : 5, h: 3 }, x + i * s * 2 * T, y + 5 + j * s * 2 * T, { m: 3, c, k: k * (1 - .35 * Math.abs(s)) }); } }
  for (const w of who) { if (!w.dug) continue; const [X, Y] = at(w); for (const [i, j] of [[-1, -.4], [1, -.4], [-1, .5], [1, .5]]) { spr({ w: 7, h: 3 }, X + i * 13, Y + 5 + j * 9, { m: 3, c: PAPER, k: 1.1 }); spr({ w: 3, h: 5 }, X + i * 17, Y + 6 + j * 9, { m: 3, c: HOT, k: .9 }); } }
});
MORE.acts.pull = f => { const [x, y] = px2(f.at), [X, Y] = px2(f.to); shake = Math.max(shake, 3); for (let i = 0; i < 9; i++) later(i * .016, () => bit({ x: lerp(x, X, i / 8), y: lerp(y, Y, i / 8) + 7, h: 1, g: 0, life: .4, c: PAPER, k: 1.5 })); later(.14, () => hoop(X, Y + 5, 20, 5, .18, PAPER, { n: 20 })); };
}
