// The rules of the game, in Python, off to one side so that a long thought never stops the candle flickering.
import { loadPyodide } from "./py/pyodide.mjs";
const tell = (step, more) => postMessage({ step, ...more });
let turn;
const ready = (async () => {
  const game = fetch("game.zip").then(r => { if (!r.ok) throw Error(`game.zip: ${r.status}`); return r.arrayBuffer(); });
  const py = await loadPyodide({ indexURL: new URL("py/", import.meta.url).href }); tell(1);
  py.FS.mkdirTree("/game"); py.unpackArchive(await game, "zip", { extractDir: "/game" }); tell(2);
  turn = py.runPython(`
import json, os, sys
os.chdir("/game"); sys.path.insert(0, "/game")
from web.serve import Session
session = Session("examples/world.json", "sample_vault", "exploiter", False)
lambda body: json.dumps(session.reply(json.loads(body)))`);
  tell(3);
})();
ready.catch(e => tell(-1, { why: String(e) }));
onmessage = async ({ data: { id, body } }) => { await ready; const t = performance.now(); try { const text = turn(body); postMessage({ id, text, ms: performance.now() - t }); } catch (e) { postMessage({ id, why: String(e) }); } };
