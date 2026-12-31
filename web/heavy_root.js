"use strict";
// Rooted: how it looks, and its sign by the door. The rule is in web/heavy/root.py
{
// Brown paper, twisted. A knot of it where it slept, a few roots from there along the floor, and a tip standing up on every square where its ground ends:
// that row of tips is the line it has to be got over. Out there two torn ends hang from its feet and feel for the way back.
const BARK = ["#3a2416", "#6b4327", "#a26b3c", "#d9a566"], PALE = [1.0, .92, .74], LIVE = [.62, 1.05, .5];
const ROOT = [".........", "..22333..", "112222233", "000111122", "..0000..."], TIP = ["...3..", "..23..", "..223.", ".122..", "0112..", "00111.", ".0011."];
const KNOT = ["......2333......", "...22222233323..", ".11223322223322.", "1122.112222.1223", "112..0111122.122", "0112..00000..112", ".00111222221110.", "...0000111100..."];
MORE.sprites.push((make, tri, { dark }) => { const S = BARK.map(c => rgb(c));
  for (const [n, rows, q] of [["rtlong", ROOT, 0], ["rtdown", ROOT, 1], ["rttip", TIP, 0], ["rtknot", KNOT, 0]]) { const w = rows[0].length, h = rows.length;
    make(n, (q ? h : w) + 2, (q ? w : h) + 2, g => { rows.forEach((r, y) => [...r].forEach((c, x) => c !== "." && g.p((q ? h - 1 - y : x) + 1, (q ? x : y) + 1, S[+c], .12))); g.outline(dark); }); } });
const feel = (n, a = 2) => calm ? 0 : Math.sin(time * 2.2 + n * 1.7) * a;
MORE.heavy.root = {
  draw(o, x, y) { const d = o.more; if (!d.rim) return;
    const near = c => { const [X, Y] = px2(c); return Math.abs(nigh(X - x, LX)) < 420 && Math.abs(nigh(Y - y, LY)) < 360 && [X, Y]; };
    const k = d.held ? .34 : .1, c = d.held ? [1, 1, 1] : [.62, .6, .62];
    d.roots.forEach((way, n) => way.forEach((t, i) => { const b = way[i + 1], p = b && near(t); if (!p) return; const flat = t[1] === b[1], dx = b[0] - t[0], dy = b[1] - t[1], w = ((t[0] * 5 + t[1] * 3 + n) % 3 - 1) * 2;
      for (const u of [8, 24]) spr(flat ? "rtlong" : "rtdown", p[0] + dx * u + (flat ? 0 : w), p[1] + dy * u + 6 + (flat ? w : 4), { m: 6, c, k, w: flat ? 18 : 7, h: flat ? 7 : 18 }); }));
    for (const [a, b, ways] of d.rim) { const p = near([a, b]); if (p) for (const [i, j] of ways) for (const u of [-10, 1, 11]) { const big = u === 1, sway = Math.max(0, feel(a + b + u, 1.5));
      spr("rttip", p[0] + i * 14 + j * u, p[1] + 9 + j * 12 + i * u, { m: 6, z: 1 + sway, w: big ? 13 : 9, h: big ? 15 : 10, flip: (a + b + u) & 1 ? 1 : -1, c: d.held ? PALE : [.75, .68, .58], k: d.held ? .55 : .2 }); } }
    if (d.bed) { const p = near(d.bed); if (p) spr("rtknot", p[0], p[1] + 15, { m: 6, c, k: k + .1, w: 27, h: 15 }); }
    if (d.held) return; for (const s of [-1, 1]) spr("rttip", x + s * 11 + feel(s), y + 13, { m: 6, z: 2 + Math.abs(feel(s + 3, 3)), flip: s, c: [1.2, .8, .55], k: .5 });
  },
  door(o, x, y) { const [i, j] = o.out.way, n = feel(o.door[0]);
    for (const u of [-9, 3]) spr(j && !i ? "rtdown" : "rtlong", x - 9 + i * u, y + 7 + j * u, { m: 6, k: .3, c: PALE });
    spr("rttip", x - 9 + i * 13, y + 8 + j * 13 + n * .3, { m: 6, z: 2 + Math.abs(n), flip: i < 0 ? -1 : 1, c: LIVE.map(v => v * 1.1), k: .45 }); }
};
// a wound closes: the hoop runs inward, and what came back is written over it
const was = MORE.acts.heavy;
MORE.acts.heavy = f => { was?.(f); if (f.by !== "root") return; const [x, y] = px2(f.at); hoop(x, y + 5, 30, 5, .35, LIVE, { n: 30 }); cry(`+${f.n}`, x, y, LIVE, 46); };
MORE.tips.push((cx, cy) => { const o = st.toys.heavy?.list.find(o => o.kind === "root" && o.more?.rim); if (!o) return null; const is = c => c && c[0] === cx && c[1] === cy;
  return is(o.more.bed) ? ["where it slept", "All its roots start here."] : o.more.rim.some(is) ? ["the edge of its ground", "One step on, and what you do to it stays done."] : null; });
}
