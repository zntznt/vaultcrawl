"""The page's scripts share one room: a name that two of them give away stops the later one before its first line, and nothing is drawn."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parent.parent / "web"


@pytest.mark.skipif(not shutil.which("node"), reason="needs node")
def test_no_two_scripts_of_the_page_claim_the_same_name(tmp_path):
    names = re.findall(r'<script src="([^"]+)"', (WEB / "index.html").read_text(encoding="utf-8")) + ["game.js"]
    assert "people.js" in names and len(names) == len(set(names))
    every = tmp_path / "every.js"
    every.write_text("\n".join((WEB / n).read_text(encoding="utf-8").replace('"use strict";', "", 1) for n in names), encoding="utf-8")
    said = subprocess.run(["node", "--check", str(every)], capture_output=True, text=True)
    assert said.returncode == 0, said.stderr[-600:]


def test_everybody_with_a_face_has_a_drawing():
    from web.folk import PEOPLE
    page = (WEB / "index.html").read_text(encoding="utf-8")
    for name in [*PEOPLE, "porter", *(f"keeper{i}" for i in range(6))]:
        assert f'src="people_{name}.js"' in page and "PEOPLE" in (WEB / f"people_{name}.js").read_text(encoding="utf-8"), name


def test_who_draws_something_that_is_drawn_already_keeps_what_was_there():
    """Two scripts gave the same word to two things that happen, and the page stopped drawing whenever the first of them did."""
    names, first = re.findall(r'<script src="([^"]+)"', (WEB / "index.html").read_text(encoding="utf-8")), {}
    for n in names:
        page = (WEB / n).read_text(encoding="utf-8")
        for act in re.findall(r"MORE\.acts\.(\w+) = ", page):
            assert act not in first or re.search(rf"(= |\()MORE\.acts\.{act}\b(?! = )", page), f"{n} draws over {act} of {first[act]}"
            first.setdefault(act, n)
