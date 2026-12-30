"use strict";
// Where everything that is added to the picture plugs in, so that each kind of thing lives in a file of its own. Loaded right
// after art.js. The files after it fill these in; whatever they leave empty is drawn the way it always was.
const MORE = {
  folk: {},                          // by name: what is drawn with one of the ten people, (what the engine says, x, y, light, where they are between two turns)
  sprites: [],        // (make, tri, tools) => void     more drawings for the atlas. See `make` in art.js
  body: null,         // (w, x, y, b, light) => true    a creature: w is one of `who`, x y its feet in pixels, b how high its hop is
  you: null,          // (x, y, b, light) => true       you
  lies: {},           // kind: (X, Y, v, light, cx, cy)  what lies about: put before LIE in game.js, and before THING's plain sprite
  things: {},         // kind: [sprite, name, what to do, glow]      as THING in game.js
  acts: {},           // kind: (fx, at) => void         something that happened, acted out. Put before ACT in game.js
  toys: {},           // name: (data, light) => void    what web/toys/ sends as state().toys[name], drawn every frame
  trades: {},         // archetype: { pose(w, q) => state, draw(w, x, y, light) }  what a kind is known for; w.trade is what web/trades/ sends
  heavy: {},          // burden: { draw(o, x, y, light), door(o, x, y, light) }   what makes a keeper too much for you, on it and by its room: see toys_heavy.js
  ills: {},           // key: { hue, air(x, y), draw(o, light), now(o), gone(o, x, y), hand, no(o) }   an injury of web/ills/: its colour on the figure, what comes off you now and then, and what is drawn every frame; o is what it sends.
                      // `now` says, after a space, how far it is from ending; `gone` which pixels of the figure are missing; `hand` is what Q asks if it sends `ways` ([what to send, [x, y], words, hot], best first), and `no` why there are none
  puzzles: {},        // name: { draw(o, light), tip(o, cx, cy) => [title, words] or nothing }   a thing to work out: o is what web/puzzles/ sends. See toys_puzzles.js
  ground: [],         // (layer, up) => void        once: the floor has been painted, or if `up` the walls on it, and here is what else belongs on them
  each: [],           // (light) => void                anything else, every frame, after the things on the ground
  tips: [],           // (cx, cy) => [title, words]     what is under the pointer, by game tile. Asked first
  of: [],             // (w) => words               what else to say of a creature the pointer is on, after the rest
  help: [],           // () => [keys, name, words]      rows for the page behind the question mark
};
