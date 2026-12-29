"use strict";
// After your candle has gone out, if you ask for it: the screen as it stood before your last turn, what you did, and what came of it.
// The page keeps the state it drew then and draws it again, so the marks and warnings are the ones you had. The words are the
// engine's (`did` and `came` in serve.py). It takes nothing back, and it does not say what would have been better.
let before = null, lost = null, over = null, looking = false;
const parting = (was, now) => { before = was; lost = now; };
function redraw(s) { glance = null; run = null; glow(s.lit); take({ ...s, fx: [], log: [], again: true }); for (const o of [me, ...who]) o.mt = 1; cam.set = 0; }
function lookBack() { looking = true; const { life, did, came } = lost.end;
  panel({ do: "look", title: "One turn back", lines: [`The screen as it was. You had ${life} of ${before.me.max} life.`], options: [], back() { looking = false; redraw(lost); panel(over); } });
  menu.classList.add("look"); $("c").classList.remove("back"); menu.lastChild.before(make("h3", "", "What you did"), make("p", "", did), make("h3", "", "What came of it"), ...came.map(l => make("p", "", l)), make("p", "", "Your candle went out."));
  redraw(before); }
// where that turn left you, if it was not where you stood
MORE.each.push(() => { if (!looking || lost.me.x === before.me.x && lost.me.y === before.me.y) return; const [x, y] = px2([lost.me.x, lost.me.y]); brackets(x, y, [1, .95, .8]); tagline("THEN HERE", x, y + 34, 0, [1.3, 1.2, .9]); });
