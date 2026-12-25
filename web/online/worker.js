// The rules of the game, in Python, off to one side so that a long thought never stops the candle flickering.
import { loadPyodide } from "./py/pyodide.mjs";
const tell = (step, more) => postMessage({ step, ...more });
let game;
async function begin({ kept, made }) {
  const zip = fetch(`game.zip?${made}`).then(r => { if (!r.ok) throw Error(`game.zip: ${r.status}`); return r.arrayBuffer(); });
  const py = await loadPyodide({ indexURL: new URL("py/", import.meta.url).href }); tell(1);
  py.FS.mkdirTree("/game"); py.unpackArchive(await zip, "zip", { extractDir: "/game" }); tell(2);
  const start = py.runPython(`
import os, shutil, sys
from pathlib import Path
os.chdir("/game"); sys.path.insert(0, "/game")
from web.keep import Kept
def start(kept, told):
    shutil.rmtree(Path.home() / ".vaultcrawl", ignore_errors=True)     # this home is the page's own, and nothing in it outlives the page
    return Kept("world.json", "notes", kept, told)
start`);
  try { game = start(kept, (done, of) => tell(2, { done, of })); }
  catch (e) { if (!kept) throw e; console.warn("The kept run could not be played back.", e); game = start("", () => {}); }
  tell(3);
}
onmessage = ({ data: d }) => {
  if (d.made) return void begin(d).catch(e => tell(-1, { why: String(e) }));
  const t = performance.now(); try { const text = game.reply(d.body); postMessage({ id: d.id, text, kept: game.kept(), ms: performance.now() - t }); } catch (e) { postMessage({ id: d.id, why: String(e) }); }
};
