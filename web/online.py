"""Build the game as plain files that any web host can serve, with no server behind them.

    python3 -m web.online OUT --pyodide DIR

The page in OUT runs Python itself, in a worker, by way of Pyodide (DIR is its unpacked npm package). The game
sits in a frame, so stepping into another world reloads the frame and not the Python that remembers the run.
Only the invented notes in web/online/notes go in: a folder anyone can fetch is no place for your own.
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import tempfile
import zipfile
from pathlib import Path

from vaultcrawl import bake

ROOT = Path(__file__).resolve().parent.parent
RUNS = ("pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json")
# in the frame, what would have been asked of the server is asked of the page around it
ASK = '<script>window.fetch = (_, o) => parent.ask(o.body).then(t => ({ ok: true, json: () => JSON.parse(t) }));</script>\n'


NOTES = ROOT / "web" / "online" / "notes"


def packed() -> dict:
    """All that the rules read: the code, its tables, the invented notes and the world baked from them."""
    code = [p for d in ("runtime", "vaultcrawl", "web") for p in (ROOT / d).rglob("*") if p.suffix in (".py", ".json")]
    files = {str(p.relative_to(ROOT)): p.read_bytes() for p in code}
    files.update((f"notes/{p.relative_to(NOTES)}", p.read_bytes()) for p in NOTES.rglob("*.md"))
    with tempfile.TemporaryDirectory() as t:
        bake.main([str(NOTES), "-q", "-o", f"{t}/world.json"])
        files["world.json"] = Path(t, "world.json").read_bytes()
    return dict(sorted(files.items()))


def build(out: Path, pyodide: Path) -> None:
    (out / "room").mkdir(parents=True, exist_ok=True)
    (out / "py").mkdir(exist_ok=True)
    with zipfile.ZipFile(out / "game.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name, held in packed().items():        # a fixed date, so the same game is the same file
            z.writestr(zipfile.ZipInfo(name), held, zipfile.ZIP_DEFLATED)
    made = hashlib.sha256((out / "game.zip").read_bytes()).hexdigest()[:12]      # a run is only played back in the game it was played in
    for name in RUNS:
        shutil.copyfile(pyodide / name, out / "py" / name)
    shutil.copyfile(ROOT / "web" / "online" / "worker.js", out / "worker.js")
    (out / "index.html").write_text((ROOT / "web" / "online" / "index.html").read_text(encoding="utf-8").replace('"MADE"', f'"{made}"'), encoding="utf-8")
    for p in (ROOT / "web").glob("*.js"):
        shutil.copyfile(p, out / "room" / p.name)
    page = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    first = '<script src="art.js">'
    assert page.count(first) == 1
    (out / "room" / "index.html").write_text(page.replace(first, ASK + first), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build the game as files any web host can serve.")
    ap.add_argument("out", type=Path)
    ap.add_argument("--pyodide", type=Path, required=True, help="the unpacked pyodide npm package")
    a = ap.parse_args()
    build(a.out, a.pyodide)
    print(f"{a.out}: {sum(p.stat().st_size for p in a.out.rglob('*') if p.is_file()) / 1e6:.1f} MB")
