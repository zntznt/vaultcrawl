"use strict";
// What there is to know about a dark room before you go in. The rule is in web/toys/signs.py
{
// By every door a scrap of whoever lives there, cut out of paper and laid flat on the floor. Two inks belong to its kind, as on the creature itself; the large
// field is the ground of its skin, which is the first colour it strikes with, and the beads beside it are the next. The cuts in the floor are how hard it is.
// p: the pale edge to the light, L l C c: the inks of its kind, k: the shadow, 1 2: its colour, lit and not
const CUT = {
  echo: ["..pppp.......", ".pLLLLpp..pp.", "pL1111LLppLLk", "p1kkkk11LLLk.", "p1kp.pk111k..", "p11k..pkkk...", ".p11p........", "..p111p......", "...p1111p....", ".pp.pp1112...", "p11ppp1112k..", ".p1111122k...", "..kkkkkkk...."],
  drifter: ["....ppppp....", "..pp11111pp..", ".p11kkkkk11p.", "p11k.....k11k", "p1k..ppp..k1k", "p1k.p111p.k1k", "p1k.p1k1k.12k", "p11k.kk1k12k.", ".p11p.p112k..", "..p11112kk...", "...kkkkk..LLk", "..........pLk"],
  colossus: ["...ppp.ppp...", "..p11k.p11k..", ".p111k.p111k.", ".p112k.p112k.", "p1112k.p1112k", "p1112k.p1112k", "p1122k.p1122k", ".p122k.p122k.", "..kkk...kkk..", ".pLk.....pLk.", ".pLk.....pLk."],
  wisp: ["ppppppp......", "pLLLLLLppp...", "pL111111LLpp.", "pL11ppp111LLk", "p11pCCCp111Lk", "p11pCkCk112k.", "p11pCCCk12k..", "p111kkk12k...", "pL11112kk....", ".pL12kk......", "..pLk........", "...k........."],
  beast: [".pp..pp..pp..", "p11kp11kp11k.", "p11kp11kp11k.", ".pk..pk..pk..", ".pLp.pLp.pLp.", "..pLppLpLLk..", "pp.pLLLLLk...", "p11kLLLLLk...", "p11kpLLLLk...", ".kk..pLLk....", "......kk....."],
  hound: ["pp....p....pp", "p1k..p1k..p1k", "p1k..p1k..p1k", ".p1k.p1k.p1k.", ".p1k.p1k.p1k.", ".pLLkpLLpLLk.", "..p1kp1kp1k..", "..p1kp1kp1k..", "...pLkLkLk...", "...pLkLkLk...", "....pCCCk....", ".....kkk....."],
  swarm: ["p.ppp........", "1p111k.......", "p111k1k..p.pp", "1k111k...1p11", "k.kkk....p11k", "..pp.p...1k11", "pp11p1k..k.kk", "1C111kk......", "p11k1k.ppp.p.", ".kk.k.p111p1k", "......1C111kk", "......p111k1k", ".......kkk.k."],
  myriad: ["pk.........pk", "p1k.pLLk..p1k", ".pk.pLLk.pk..", "..pkpLLkp1k..", ".p1kpCCkpk...", "pk..pLLk..pk.", "p1k.pLLk.p1k.", ".pk.pCCkpk...", "..pkpLLkp1k..", ".p1kpLLkpk...", "pk..pCCk.....", "....kkkk....."],
  golem: [".............", ".ppp.....ppp.", "p111kpppp111k", "p111p111p111k", "p11kp111kp12k", "pLLkp111kpLLk", "pLlkpLLLkpLlk", ".kkkpLLlk.kk.", "p1k..kkkk.p1k", "p1kp1kp1k.p1k", ".kkp1kp1k.kk.", "....kk.kk...."],
  gloom: ["C...........C", "pp.........pp", ".p1p.....p1k.", "..p1p...p1k..", "C..p1ppp1k..C", "ppppp1C1ppppp", "...p1kkk1p...", "..p1k...p1p..", ".p1k.....p1p.", "C.k...p...k.C", "......p......", "......C......"],
  construct: ["....pppppppp.", "...p1111111k.", "..pLkkkkkkk..", "...pLLLLLLp..", "....kkkkk11p.", "...p1111111k.", "..pLkkkkkkk..", "...pLLLLLLp..", "....kkkkk11p.", "...p1111111k.", "..pCkkkkkkk..", "...pCCCCk....", "....kkkk....."],
  revenant: ["..........pp.", ".pp......p1k.", "pCCp....p11k.", "pCCk...p11k..", ".pLp..p11k...", "..pLpp111k...", "...pL111k....", "....p111k....", "...p1112k....", "..p1112k.....", ".p1112k......", ".p112k.......", "..kkk........"],
  sentinel: ["....ppppp....", "..pp11111pp..", ".p111111111k.", "p111ppppp111k", "p11pCCCCCp11k", "p11pCkkkCk11k", "p11pCkpkCk11k", "p11pCkkkCk12k", "p111kCCCk112k", ".p111kkk112k.", "..p1111122k..", "...pp222kk...", ".....kkk....."],
  scribe: ["p1p1p.p1p1pp.", "1k1k1k1k1k11k", ".k.k.k.k.k.k.", "p1pp1p1p.p1p.", "1k1k1k1k1k1k.", ".k.k.k.k.k...", ".p1p1p.p1p...", ".1k1k1k1k1k..", "..........pp.", "pppCppp..pCCk", "CCCkkCCCpCCk.", "kkk...kkkkk.."],
  chorus: ["p..p..p......", "1p.1.p1k.....", ".1p1p1k..p.p.", "..111k..pLkLk", "..p1k...Lk.kk", "...1k...pLLp.", "...k...pLLLLk", "........LLLLk", ".........kkk.", ".pppp...pppp.", "pCCCCp.pCCCCk", "Ckkk.CpCkkkk.", "k....kCk....."],
  shade: [".pp......pp..", "p11k....p11k.", "p11k....p11k.", "p11k....p11k.", "p11k....p11k.", "p1Lk....p1Lk.", "pLLk....pLLk.", ".kk......kk..", ".............", "....pp.......", "...pCCk.pp...", "...pCCkpCCk..", "....kk.pCCk.."],
  warden: ["...pppp......", ".pp11111p....", "p111kkp11p...", "p11k...p1k...", "p11k..pk.....", "p111ppp11p...", ".p1111111k.pp", "..p111112kpL.", "...pp122k.pLk", "....pLLk.p.Lk", "....pLLk.pLLk", ".....kk...kk."],
  seraph: ["....ppppp....", "..pp11111pp..", ".p111111111k.", "p11LLLLLLL11k", "p1LLLLLLLLL1k", "p1kLLLLLLLk1k", "p11kkkkkkk12k", ".p1Ck1C1kC2k.", "..p1111122k..", "....ppk......", ".....pCk.....", "......pCk....", "......pCk...."],
};
// the inks are the ones the creature wears (web/alebrijes.js), so that a scrap and whoever lost it match
const BODY = { echo: "scream", drifter: "coil", colossus: "charge", wisp: "veil", beast: "grasp", hound: "quill", swarm: "many", myriad: "legs", golem: "fists", gloom: "cage", construct: "neck", revenant: "blades", sentinel: "eye", scribe: "beak", chorus: "heads", shade: "ears", warden: "claw", seraph: "fan" };
const PIN = ["..p..", ".p11k", "p111k", ".122k", "..kk."], SLIT = ["kk.", "kkp", "kkp", "kkp", "kkp", ".kp"];
MORE.sprites.push(make => {
  const lay = (name, rows, ink) => make(name, Math.max(...rows.map(r => r.length)), rows.length, g => rows.forEach((r, y) => [...r].forEach((c, x) => ink[c] && g.p(x, y, ink[c], c === "k" ? 0 : .1))));
  for (const el of ELEMENTS) { const G = Alebrijes.skin("", el, "").G, own = { 1: G[3], 2: G[2], p: G[5], k: rgb("#20172a") };
    lay("trkpin" + el, PIN, own);
    for (const [kind, rows] of Object.entries(CUT)) { const { L, C } = Alebrijes.skin("", el, BODY[kind]); lay(`trk${kind}_${el}`, rows, { ...own, L: L[3], l: L[2], C: C[3], c: C[2] }); } }
  lay("trkcut", SLIT, { k: rgb("#20172a"), p: rgb("#b3a48c") });      // any darker, and the floor takes it for wet ink
  for (let r = 0; r < 4; r++) make("trkear" + r, 9 + r * 9, 5 + r * 4, g => { const R = 5 + r * 4.5, X = (9 + r * 9 - 1) / 2; for (let y = 0; y < 5 + r * 4; y++) for (let x = 0; x < 9 + r * 9; x++) { const d = Math.hypot(x - X, y - R - 1) - R; if (Math.abs(x - X) < (R - y + 1) * 1.1 && Math.abs(d) < 1.3) g.p(x, y, d < 0 ? rgb("#a98f68") : rgb("#f6ebc8"), .5); } });
});
const all = () => st.toys.signs || [], EAR = [1, .92, .74]; let was = null;
// what stands about for its looks alone is not put in front of a scrap
const clear = list => { for (const { at: c } of list) { const [x, y] = px2(c); for (let i = grown.length; i--;) { const g = grown[i]; if (g.t.mark || Math.abs(g.x - x) > 16 || g.y < y - 9 || g.y > y + 39) continue; grown.splice(i, 1); const k = glows.indexOf(g); if (k >= 0) glows.splice(k, 1); } } };
MORE.toys.signs = (list, light) => { if (list !== was) clear(was = list);
  for (const { at: c, e, kind, hard, ear } of list) { const [x, y] = px2(c);
    spr(`trk${CUT[kind] ? kind : "echo"}_${ELEMENTS[e[0]]}`, x - 4, y + 6, { m: 5 });
    e.slice(1).forEach((v, i) => spr("trkpin" + ELEMENTS[v], x + 8, y - 1 + i * 7, { m: 5 }));
    for (let i = 0; i < hard; i++) spr("trkcut", x - (hard - 1) * 3 + i * 6, y + 15, { m: 5 });
    // what is heard is drawn: one more arc over your head for every turn you have stood still
    if (ear) { const [X, Y] = at(me); for (let i = 0; i < Math.min(4, ear); i++) spr("trkear" + i, X, Y + 2, { m: 6, z: 47 + i * 3.5, c: EAR.map(v => v * (calm ? 1 : .8 + .2 * Math.sin(time * 4 - i))) }); } }
};
MORE.acts.signs = f => { if (f.say) say(f.say); const [x, y] = px2(f.at); hoop(x, y + 4, 20, 5, .4, EAR, { n: 30 }); };
MORE.tips.push((cx, cy) => { const o = all().find(o => o.at[0] === cx && o.at[1] === cy); return o && [o.name, o.says]; });
MORE.help.push(() => ["", "What lies by a dark door", "Whoever holds a dark room has left something outside it: the shape is its kind, the large colour what it strikes with first, the beads what comes next, the cuts in the floor how hard it is. Once you have met a kind you can read it everywhere. Stand still at the door for two turns and you hear who it is, for four and you hear what is odd about it. Whoever shows you the inside of a room from afar tells you as much."]);
}
